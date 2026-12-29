"""K/DEF priors, task 3: SIGMA's served reach (step 3) and the job's registered primary, kdef_priors /
joint_nested_served (reports/research_kdef_priors.md, "The joint primary").

    python scripts/dev/kdefpriors/joint.py register     # SIGMA's served follow-up, before its score
    python scripts/dev/kdefpriors/joint.py sigma        # elim_late re-made, the served DEF number scored
    python scripts/dev/kdefpriors/joint.py joint        # the primary and its registered diagnostics, K and DEF
    python scripts/dev/kdefpriors/joint.py switch       # derived_kdef.ON patched on: the rows it makes = the arm's
    KDP_OUT=<scratch> python scripts/dev/kdefpriors/joint.py minus-two   # calib-season round 3: the switch as it
        ships (owner, 28 Dec 2026: "On, minus the two shaky ones"), idea kdef_on_minus_two
    KDP_OUT=<scratch> python scripts/dev/kdefpriors/joint.py minus-two-switch   # its switch_end_to_end diagnostic

Research only (numpy offline); no build loads this. The walk is kd_walk's (own_model_eval.walk_window).

THE DERIVED ARM. Every constant that reaches the served K or DEF number and whose own primary passed, each at its
nested value for the season, together:
  K    own_model.K_DECAY, own_model.K_TEAM_GAMES (k_priors.joint_arm);
  DEF  own_model.NQ_VET_STARTS (def_nq_late re-made, def_priors.nq_col) and team_state.SIGMA (elim_late re-made on
       today's rows 2020-26 from ts_priors' simulations; the wide rows 2013-2020 keep the stored field).
kdef.RECENT_WEEKS, def_absences.* and def_components.* reach no served number and are not in the arm.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import def_priors as DP  # noqa: E402
import k_priors as KP  # noqa: E402
import kd_walk as KD  # noqa: E402
import mod_score as MS  # noqa: E402
import ts_priors as TP  # noqa: E402

P = KD.P
REG, RES = MS.REG, MS.RES
ELIM = "elim_late"
SIG = TP.idea("SIGMA")
SERVED = "served_def_nested"
brief = KP.brief


def res():
    return json.loads(RES.read_text())


def sigma_picks(key="picks_by_season"):
    x = res()["team_state"]["constants"]["SIGMA"]
    src = x["picks_by_season"] if key == "picks_by_season" else x["six_season_only"]["picks"]
    return {int(y): float(v) for y, v in src.items()}


def elim_cols(lab):
    """{arm name: (elim_late column with only the flipped rows changed, flipped-row mask)} plus the control check."""
    if hasattr(lab, "_elim"):
        return lab._elim
    got = json.loads((KD.OUT / "ts" / "elim.json").read_text())
    stored = np.nan_to_num(lab.cols.col(ELIM))
    out, chk = {}, {"rows": 0, "today_equals_stored": 0}
    arms = sorted({k.split("|")[2] for k in got} - {"today"})
    cols = {a: lab.cols.col(ELIM).copy() for a in arms}
    for i, r in enumerate(lab.rows):
        if r.get("_wide") or r["week"] < 13 or r["season"] not in TP.FLIP_SEASONS:
            continue
        t = got.get(f"{r['season']}|{r['week']}|today")
        team = TP.OLD.get(r.get("team"), r.get("team"))
        if t is None or team not in t:
            continue
        if r.get("pos") == "DEF":
            chk["rows"] += 1
            chk["today_equals_stored"] += int(float(t[team]) == stored[i])
        for a in arms:
            b = got[f"{r['season']}|{r['week']}|{a}"][team]
            if b != t[team]:
                cols[a][i] = 1.0 if b else 0.0
    d = lab.D.pos == "DEF"
    for a in arms:
        out[a] = (cols[a], d & (np.nan_to_num(cols[a]) != stored))
    lab._elim = (out, chk)
    return lab._elim


def sig_name(v):
    return f"SIGMA {v:g}"


def def_arm(lab, nq, sig, predict_only=False, ridge=None):
    """The served DEF number with def_nq_late at NQ_VET_STARTS = nq and elim_late at SIGMA = sig (None = today's)."""
    cols, _ = elim_cols(lab)
    if sig is not None and (sig == TP.TODAY["SIGMA"] or not cols[sig_name(sig)][1].any()):
        sig = None
    if sig is None:
        if nq == DP.TODAY and not predict_only:
            return lab.control("DEF") if ridge is None else lab.predict("DEF", patch=lambda l: {}, tag="ctl", ridge=ridge)
        return DP.predict(lab, nq, predict_only=predict_only, ridge=ridge)

    def patch(l):
        o = {ELIM: cols[sig_name(sig)][0]}
        if nq != DP.TODAY:
            o[DP.FIELD] = DP.nq_col(l, nq)
        return o
    return lab.predict("DEF", patch=patch, tag=f"nq{nq}_sig{sig:g}", predict_only=predict_only, ridge=ridge)


def splice(lab, pos, by_season: dict, fn):
    out = np.full(lab.D.n, np.nan)
    for s in P.seasons_for(pos, wide=True):
        k = lab.D.season == s
        out[k] = fn(by_season.get(s))[k]
    return out


# ---------------------------------------------------------------------- step 3: SIGMA on the served DEF number
def register():
    reg = P.Registry(REG)
    if reg.entry(SIG, SERVED) is None:
        reg.register(SIG, SERVED, "Step 3 follow-up (registered in the SIGMA spec): the served DEF number with elim_late "
                     "re-made under SIGMA at its nested value for the season (2021: 10, 2022-24: 10.25, 2025-26: 10; "
                     "today's rows 2020-26 re-made from 2,000 simulations with the build's seed, only the rows whose "
                     "flag flips changed; wide rows keep the stored field), against today's, fitted and predicted on the "
                     "re-made rows, seasons 2021-26, scored as the job's primary (MAE, close-pair pick-right, "
                     "protocol.verdict sound path with the season check). Targeted rows = the DEF rows whose elim_late "
                     "flips; under 300 of them the reading is thin and cannot adopt on the served number alone (SIGMA's "
                     "own primary, win-probability log loss, decides it). Also recorded: the same with each value held.",
                     primary=False)
    return reg


def sigma(lab):
    reg = register()
    cols, chk = elim_cols(lab)
    base, D = lab.control("DEF"), lab.D
    picks = {s: v for s, v in sigma_picks().items() if s >= 2021}
    arm = splice(lab, "DEF", picks, lambda v: def_arm(lab, DP.TODAY, v))
    six = lab.mask("DEF", KD.SIX)
    flip = np.zeros(D.n, bool)
    for s, v in picks.items():
        if v != TP.TODAY["SIGMA"]:
            flip |= cols[sig_name(v)][1] & (D.season == s)
    sc = KD.score(lab, "DEF", base, arm, seasons=KD.SIX)
    out = {"control_check": chk, "picks": picks, "flipped_def_rows_scored": int((flip & six).sum()),
           "flipped_def_rows_by_value": {a: int((m & six).sum()) for a, (_, m) in cols.items()},
           "thin": bool((flip & six).sum() < 300), **brief(sc),
           "on_flipped_rows": KD.compare(D, base, arm, flip & six) if (flip & six).any() else {"n": 0},
           "fixed": {a: brief(KD.score(lab, "DEF", base, def_arm(lab, DP.TODAY, float(a.split()[1])), seasons=KD.SIX, boot=0))["pooled"]
                     for a in cols}}
    out = KD.clean(out)
    reg.record(SIG, SERVED, out)
    allres = res()
    allres["team_state"].setdefault("sigma", {})[SERVED] = out
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")
    KD.log("sigma served DEF", chk, "flipped", out["flipped_def_rows_scored"], "pooled", out["pooled"]["pct"], out["pooled"]["z"],
           "flipped rows", out["on_flipped_rows"], "pick-right", out["pick_right"].get("diff"), out["pick_right"].get("z"))


# ---------------------------------------------------------------------- the primary
def k_six():
    ps = {}
    for c, x in res()["k"]["constants"].items():
        if x["outcome"] == "DERIVED-OFF":
            g = {KP.lab_of(v): v for v in KP.grid(c)}
            ps[c] = {"picks": {int(y): g[v] for y, v in x["six_season_only"]["picks"].items()}, "next": None}
    return ps


def k_arm(lab, passers=None, predict_only=False):
    passers = passers or KP.k_passers()
    base = lab.control("K")
    out = np.full(lab.D.n, np.nan)
    for s in P.seasons_for("K", wide=True):
        st = {}
        for c, x in passers.items():
            v = x["picks"].get(s, KP.CONSTS[c]["today"])
            if v != KP.CONSTS[c]["today"]:
                st.update(KP.settings(c, v))
        k = lab.D.season == s
        out[k] = (lab.predict("K", st, predict_only=predict_only) if st else base)[k]
    return out


def full(lab, pos, base, arm):
    """The registered scoring with the verdict's expected realised gain and any season guard."""
    sc = KD.score(lab, pos, base, arm)
    tg = sc["targeted"]
    sub = {k: tg[k] for k in ("gain", "se", "z", "n", "pct")} if tg.get("n") else None
    v = P.verdict(sc["seasons"], subset=sub, sound=KD.SOUND, seasons=tuple(sorted(sc["seasons"])),
                  pooled_only=P.pooled_only_seasons(tuple(sc["seasons"])))
    out = brief(sc)
    out["expected_realised"], out["realised_factor"] = v.get("expected_realised"), v.get("realised_factor")
    out["guard"], out["season_block"] = v.get("guard"), v.get("season_block")
    return out


def joint(lab):
    reg = P.Registry(REG)
    D, r = lab.D, res()
    cols, chk = elim_cols(lab)
    nq = {int(y): int(v) for y, v in r["def"]["served"]["NQ_VET_STARTS"]["picks_by_season"].items()}
    nq6 = {int(y): int(v) for y, v in r["def"]["served"]["NQ_VET_STARTS"]["six_season_only"]["picks"].items()}
    nq100 = {int(y): int(v) for y, v in r["def"]["served"]["NQ_VET_STARTS"]["def_ridge_100"]["picks"].items()}
    sg = {s: v for s, v in sigma_picks().items() if s >= 2021}
    sg6 = sigma_picks("six")
    kp = KP.k_passers()
    arms = {"K": {"constants": {c: {"picks": {y: KP.lab_of(v) for y, v in x["picks"].items()}, "2027": KP.lab_of(x["next"])} for c, x in kp.items()}},
            "DEF": {"constants": {"own_model.NQ_VET_STARTS": {"picks": nq, "2027": 1},
                                  "team_state.SIGMA": {"picks": sg, "2027": 10.0,
                                                       "note": "elim_late re-made on today's rows only; 2013-2020 rows keep the stored field"}}}}
    base = {"K": lab.control("K"), "DEF": lab.control("DEF")}

    def d_arm(nqp, sgp, **k):
        return splice(lab, "DEF", {s: (nqp.get(s, DP.TODAY), sgp.get(s)) for s in P.seasons_for("DEF", wide=True)},
                      lambda p: def_arm(lab, p[0], p[1], **k))
    arm = {"K": k_arm(lab, kp), "DEF": d_arm(nq, sg)}
    late = np.nan_to_num(lab.cols.col(DP.FIELD)) == 1.0
    car = lab.k_career()
    bands = {"weeks 1-6": D.week <= 6, "weeks 7-12": (D.week >= 7) & (D.week <= 12), "weeks 13+": D.week >= 13}
    cells = {"K": {**bands, "under 20 career tries": car < 20, "20+ career tries": car >= 20},
             "DEF": {**bands, "facing a new late starter": late, "the rest": ~late}}
    out = {"arms": arms, "elim_control_check": chk}
    st27 = {}
    for c, x in kp.items():
        st27.update(KP.settings(c, x["next"]))
    b100 = def_arm(lab, DP.TODAY, None, ridge=DP.RIDGE100)
    diag = {
        "six_season_only": {"K": brief(KD.score(lab, "K", base["K"], k_arm(lab, k_six()), seasons=KD.SIX)),
                            "DEF": brief(KD.score(lab, "DEF", base["DEF"], d_arm(nq6, sg6), seasons=KD.SIX))},
        "pick_right_close1": {p: KD.clean(KD.pick_right(D, base[p], arm[p], lab.mask(p), close=1.0)) for p in ("K", "DEF")},
        "predict_only": {"K": brief(KD.score(lab, "K", base["K"], k_arm(lab, kp, predict_only=True))),
                         "DEF": brief(KD.score(lab, "DEF", base["DEF"], d_arm(nq, sg, predict_only=True)))},
        "def_ridge_100": {"DEF": brief(KD.score(lab, "DEF", b100, d_arm(nq100, sg, ridge=DP.RIDGE100))),
                          "note": "today against derived, both with own_model.RIDGE DEF = 100; NQ_VET_STARTS at the "
                                  "picks its walk makes under that ridge, SIGMA at its own picks; K has no such ridge"},
        "fixed_grid": {"K": brief(KD.score(lab, "K", base["K"], lab.predict("K", st27))),
                       "DEF": brief(KD.score(lab, "DEF", base["DEF"], def_arm(lab, 1, 10.0))),
                       "note": "the 2027 values the switch holds, held for every season (in sample): what "
                               "derived_kdef.ON would have served"},
        "cells": {},
    }
    for p in ("K", "DEF"):
        out[p] = full(lab, p, base[p], arm[p])
        ctl = KD.score(lab, p, base[p], base[p], boot=0)["pooled"]
        out[p]["control"] = {"gain": ctl["gain"], "exactly_zero": bool(ctl["gain"] == 0)}
        for n, m in cells[p].items():
            sc = KD.score(lab, p, base[p], arm[p], mask=m, boot=0)
            diag["cells"].setdefault(p, {})[n] = {"rows": sc.get("rows"), "moved_rows": sc.get("moved_rows"),
                                                 "thin": bool((sc.get("moved_rows") or 0) < 300), "pooled": sc.get("pooled")}
        x = out[p]
        out[p]["decision"] = ("pass: this position's part of the switch is put to the owner (wired, off)" if x["passes"] else
                              "fail: this position's part is not proposed")
        KD.log("JOINT", p, "pooled", x["pooled"]["pct"], x["pooled"]["z"], "six", x["pooled_2021_26"]["pct"], x["pooled_2021_26"]["z"],
               "pick-right", x["pick_right"].get("diff"), x["pick_right"].get("z"), "targeted", x["targeted"].get("n"), x["targeted"].get("z"),
               x["verdict"]["verdict"], x["passes"], "realised", x["expected_realised"], "guard", x["guard"],
               {y: round(d["z"], 2) if d["z"] is not None else None for y, d in x["seasons"].items()})
    out["diagnostics"] = diag = KD.clean(diag)
    out = KD.clean(out)
    reg.record("kdef_priors", "joint_nested_served", {k: out[k] for k in ("arms", "K", "DEF", "elim_control_check")})
    for d in ("six_season_only", "pick_right_close1", "predict_only", "def_ridge_100", "cells"):
        reg.record("kdef_priors", d, diag[d])
    reg.record("kdef_priors", "fixed_grid", {"joint_2027_values_held": diag["fixed_grid"],
                                             "per_constant": "each constant's own 'fixed <value>' variants in this registry"})
    for d in ("six_season_only", "pick_right_close1", "predict_only", "def_ridge_100", "fixed_grid"):
        for p in ("K", "DEF"):
            x = diag[d].get(p)
            if x:
                KD.log(d, p, (x.get("pooled") or {}).get("pct"), (x.get("pooled") or {}).get("z"), x.get("diff"), x.get("z"),
                       (x.get("pick_right") or {}).get("diff"), (x.get("pick_right") or {}).get("z"), x.get("passes"))
    allres = res()
    allres["joint"] = out
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")


# ---------------------------------------------------------------------- the switch, end to end
def switch(lab):
    """derived_kdef.ON patched on (this process only): the fields the code then makes are the fixed-2027 arm's."""
    import derived_kdef as DK
    import own_model as OM
    kp = KP.k_passers()
    st = {}
    for c, x in kp.items():
        st.update(KP.settings(c, x["next"]))
    want_k = lab.k_col(st)
    f = DP._facts(lab)
    saved = OM.NQ_VET_STARTS
    try:
        OM.NQ_VET_STARTS = DK.DERIVED["own_model.NQ_VET_STARTS"]
        want_nq = [OM.qb_tier(pick, starts) == "late" for _, starts, pick, found, _, _ in f if found]
    finally:
        OM.NQ_VET_STARTS = saved
    ch = TP.Chain()

    class U:
        schedule = ch.live
    got = json.loads((KD.OUT / "ts" / "elim.json").read_text())
    weeks = [(2025, w) for w in (13, 14, 15, 16, 17, 18)] + [(2023, 15), (2021, 17)]
    off_state = {sw: TP.TS.team_state(U, *sw, cache=False, epa=False) for sw in weeks[:2]}
    DK.ON = True
    try:
        on_k = lab.k_col({})
        on_nq = [OM.qb_tier(pick, starts) == "late" for _, starts, pick, found, _, _ in f if found]
        elim_ok = all(TP.TS.team_state(U, s, w, cache=False, epa=False)[t]["eliminated"] == got[f"{s}|{w}|SIGMA 10"][t]
                      for s, w in weeks for t in TP.TS.TEAMS)
    finally:
        DK.ON = False
    off_ok = all(off_state[(s, w)][t]["eliminated"] == got[f"{s}|{w}|today"][t] for s, w in weeks[:2] for t in TP.TS.TEAMS)
    cached = {}
    for s, w in weeks[:2]:
        p = KD.E.CACHE / f"team_state_{s}_{w:02d}.json"
        if p.exists():
            c = json.loads(p.read_text())
            cached[f"{s}-{w}"] = all(c[t]["playoff_prob"] == off_state[(s, w)][t]["playoff_prob"] for t in TP.TS.TEAMS)
    off_k = lab.k_col({})
    out = {"on_om_k_ppa_equals_fixed_2027_arm": bool(np.array_equal(on_k, want_k, equal_nan=True)),
           "on_def_nq_late_equals_arm": on_nq == want_nq, "new_starter_rows_checked": len(want_nq),
           "on_eliminated_equals_sigma_10_arm": bool(elim_ok), "team_weeks_checked": len(weeks) * 32,
           "off_om_k_ppa_equals_stored": bool(np.array_equal(off_k, lab.cols.col(KD.K_FIELD), equal_nan=True)),
           "off_eliminated_equals_today": bool(off_ok), "off_playoff_odds_equal_the_builds_cached_state": cached,
           "switch_is_off_after": DK.ON is False}
    KD.log("switch", out)
    allres = res()
    allres.setdefault("joint", {})["switch_end_to_end"] = out
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")


# ---------------------------------------------------------------------- calib-season round 3: on, minus two
R3 = KD.ROOT / "reports" / "registry" / "calib_season_r3_20261228.jsonl"
R3_IDEA = "kdef_on_minus_two"


def nq_def(lab, nq, **k):
    """The served DEF number at NQ_VET_STARTS = nq, elim_late as stored (team_state.SIGMA stays out)."""
    return DP.predict(lab, nq, **k)


def minus_two(lab):
    """The registered primary joint_nested_served_minus_two and its diagnostics: K arm K_DECAY and K_TEAM_GAMES,
    DEF arm NQ_VET_STARTS alone (elim_late as stored), each at its nested value for the season (already derived,
    nothing tuned again); own_model.ridge as on this branch (QB 1000, DEF 100) in both arms (ridge=None reads it).
    Run with KDP_OUT on a fresh folder: the shared .cache/kdefpriors control was fitted at DEF ridge 1."""
    import own_model as OM
    reg = P.Registry(R3)
    D, r = lab.D, res()
    srv = r["def"]["served"]["NQ_VET_STARTS"]
    nq = {int(y): int(v) for y, v in srv["picks_by_season"].items()}
    nq6 = {int(y): int(v) for y, v in srv["six_season_only"]["picks"].items()}
    kp = KP.k_passers()
    base = {"K": lab.control("K"), "DEF": lab.control("DEF")}

    def d_arm(picks):
        return splice(lab, "DEF", {s: picks.get(s, DP.TODAY) for s in P.seasons_for("DEF", wide=True)},
                      lambda v: nq_def(lab, v))
    arm = {"K": k_arm(lab, kp), "DEF": d_arm(nq)}
    out = {"ridge": {p: OM.ridge(p) for p in ("K", "DEF", "QB")},
           "arms": {"K": {c: {"picks": {y: KP.lab_of(v) for y, v in x["picks"].items()}, "2027": KP.lab_of(x["next"])}
                          for c, x in kp.items()},
                    "DEF": {"own_model.NQ_VET_STARTS": {"picks": nq, "2027": 1},
                            "elim_late": "the stored field (team_state.SIGMA out)"}}}
    for p in ("K", "DEF"):
        ctl = KD.score(lab, p, base[p], base[p], boot=0)["pooled"]
        if ctl["gain"] != 0:
            raise AssertionError(f"control {p} scored {ctl['gain']}, not exactly 0")
        x = full(lab, p, base[p], arm[p])
        x["control"] = {"gain": ctl["gain"], "exactly_zero": True}
        pr = x.get("pick_right") or {}
        x["pick_right_stop"] = bool(pr.get("z") is not None and pr["z"] < -2)
        below = sorted(y for y, d in x["seasons"].items()
                       if int(y) >= P.POOLED_ONLY_BEFORE and d.get("z") is not None and d["z"] < -2)
        path = (x.get("verdict") or {}).get("path")
        x["seasons_below_minus_2"] = below
        x["ship"] = ("off: to the owner" if (not path or len(below) >= 2 or x["pick_right_stop"]) else
                     "on with a season guard" if below else "on")
        out[p] = x
        KD.log("MINUS-TWO", p, "pooled", x["pooled"]["pct"], x["pooled"]["z"], "six", x["pooled_2021_26"]["pct"],
               x["pooled_2021_26"]["z"], "pick-right", pr.get("diff"), pr.get("z"), "targeted", x["targeted"].get("n"),
               x["targeted"].get("z"), path, below, x["ship"])
    st27 = {}
    for c, x in kp.items():
        st27.update(KP.settings(c, x["next"]))
    diag = {"held_2027_values": {"K": brief(KD.score(lab, "K", base["K"], lab.predict("K", st27))),
                                 "DEF": brief(KD.score(lab, "DEF", base["DEF"], nq_def(lab, 1)))},
            "six_season_only": {"K": brief(KD.score(lab, "K", base["K"], k_arm(lab, k_six()), seasons=KD.SIX)),
                                "DEF": brief(KD.score(lab, "DEF", base["DEF"], d_arm(nq6), seasons=KD.SIX))},
            "pick_right_close1": {p: KD.clean(KD.pick_right(D, base[p], arm[p], lab.mask(p), close=1.0))
                                  for p in ("K", "DEF")}}
    out, diag = KD.clean(out), KD.clean(diag)
    reg.record(R3_IDEA, "joint_nested_served_minus_two", out)
    for d, x in diag.items():
        reg.record(R3_IDEA, d, x)
        for p in ("K", "DEF"):
            y = x.get(p) or {}
            KD.log(d, p, (y.get("pooled") or {}).get("pct"), (y.get("pooled") or {}).get("z"), y.get("diff"), y.get("z"),
                   (y.get("pick_right") or {}).get("diff"), (y.get("pick_right") or {}).get("z"))
    (Path(KD.OUT) / "minus_two.json").write_text(json.dumps({"primary": out, "diagnostics": diag}, indent=1,
                                                            sort_keys=True, default=str) + "\n")


def minus_two_switch(lab):
    """switch_end_to_end (registered diagnostic): with the shipped switch on, the code's own om_k_ppa and def_nq_late
    are the held-2027 arm's; SIGMA and RECENT_WEEKS readers hand back today's very object; today's rows 2020-26 made
    by own_model.add_fields on (FIELDS_VERSION 22) against the version-21 rows made off: only om_k_ppa on K rows,
    def_nq_late and def_nq_r1 on DEF rows and the row version field differ; elim_late and playoff_prob are the stored
    fields; the data/training packs carry none of the fields that move (a repack is the committed packs, byte for byte)."""
    import copy
    import gzip as gz
    import derived_kdef as DK
    import kdef
    import own_model as OM
    import team_state as TSm
    sys.path.insert(0, str(KD.ROOT / "scripts" / "dev" / "stage11"))
    import calibrate as C
    kp = KP.k_passers()
    st = {}
    for c, x in kp.items():
        st.update(KP.settings(c, x["next"]))
    want_k = lab.k_col(st)
    f = DP._facts(lab)
    saved = OM.NQ_VET_STARTS
    try:
        OM.NQ_VET_STARTS = 1
        want_nq = [OM.qb_tier(pick, starts) == "late" for _, starts, pick, found, _, _ in f if found]
    finally:
        OM.NQ_VET_STARTS = saved
    before = json.loads(gz.decompress((Path(KD.OUT) / "rows_v21_off.json.gz").read_bytes()))
    assert f"|{21}|" in before["sig"], before["sig"][:80]
    rows0 = C.load_rows()
    hist, ids = KD.E.history_from_cache(), KD.E.sleeper_to_gsis()

    def made(on):
        rows, by = copy.deepcopy(rows0), {}
        for r in rows:
            by.setdefault((r["season"], r["week"]), []).append(r)
        DK.ON = on
        try:
            for _, rs in sorted(by.items()):
                OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
        finally:
            DK.ON = False
        return rows
    DK.ON = True
    try:
        on_k = lab.k_col({})
        on_nq = [OM.qb_tier(pick, starts) == "late" for _, starts, pick, found, _, _ in f if found]
        readers = {"team_state.SIGMA": DK.get("team_state.SIGMA", TSm.SIGMA) is TSm.SIGMA,
                   "kdef.RECENT_WEEKS": DK.get("kdef.RECENT_WEEKS", kdef.RECENT_WEEKS) is kdef.RECENT_WEEKS}
    finally:
        DK.ON = False
    on, off = made(True), made(False)
    old = before["rows"]
    assert len(on) == len(off) == len(old)
    diff_on_off, diff_on_v21, moved = {}, {}, {}
    for a, b, o in zip(on, off, old):
        assert (a["season"], a["week"], a.get("pos"), a.get("name")) == (o["season"], o["week"], o.get("pos"), o.get("name"))
        for k in set(a) | set(b):
            if a.get(k) != b.get(k):
                diff_on_off[f"{a.get('pos')}:{k}"] = diff_on_off.get(f"{a.get('pos')}:{k}", 0) + 1
        for k in set(a) | set(o):
            if a.get(k) != o.get(k):
                diff_on_v21[f"{a.get('pos')}:{k}"] = diff_on_v21.get(f"{a.get('pos')}:{k}", 0) + 1
    for r in on:
        if r.get("pos") in ("K", "DEF"):
            moved.setdefault(r.get("pos"), {"rows": 0})["rows"] += 1
    packs = {}
    for s in range(2020, 2026):
        pk = json.loads(gz.decompress((KD.ROOT / "data" / "training" / f"rows_{s}.json.gz").read_bytes()))
        keys = set().union(*[set(r) for r in pk])
        packs[s] = {"rows": len(pk), "carries": sorted(keys & {"om_k_ppa", "def_nq_late", "def_nq_r1", OM.FIELDS_VERSION_ROW})}
    elim = {k: sum(1 for a, o in zip(on, old) if a.get(k) != o.get(k)) for k in ("elim_late", "playoff_prob")}
    out = {"on_om_k_ppa_equals_held_2027_arm": bool(np.array_equal(on_k, want_k, equal_nan=True)),
           "on_def_nq_late_equals_arm": on_nq == want_nq, "new_starter_rows_checked": len(want_nq),
           "readers_hand_back_todays_object": readers, "fields_version": OM.FIELDS_VERSION,
           "rows_on_vs_off_fields_differing": diff_on_off, "rows_on_v22_vs_v21_off_fields_differing": diff_on_v21,
           "elim_late_playoff_prob_rows_differing_from_stored": elim, "kdef_rows": moved,
           "packs_carry_moving_fields": packs, "switch_is_off_after": DK.ON is False}
    KD.log("minus-two switch", out)
    P.Registry(R3).record(R3_IDEA, "switch_end_to_end", KD.clean(out))
    (Path(KD.OUT) / "minus_two_switch.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    else:
        L = KD.Lab()
        {"sigma": sigma, "joint": joint, "switch": switch, "minus-two": minus_two, "minus-two-switch": minus_two_switch}[cmd](L)
