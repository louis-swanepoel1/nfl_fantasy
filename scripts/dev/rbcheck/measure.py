#!/usr/bin/env python3
"""measure.py: steps 1-2 of the RB check-downs research, the registered diagnostic "gate_measure" (reg.py).

  python3 scripts/dev/rbcheck/flags.py build && python3 scripts/dev/rbcheck/measure.py [--record]

Step 1: do backs get more of the team's targets, and more receiving points, in a new QB's starts 1-4?
Step 2: does the number we serve (the Blend), or its Base member (own_model), miss low there? And the floor.
Then the gate, exactly as registered. No correction is scored here. Research only; cache and scratch arm read-only.
Writes reports/rb_checkdowns.json (key "measure"); --record appends the result to the registry."""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "rainx"), str(HERE)]
import flags as FL  # noqa: E402
import fs_facts  # noqa: E402
import protocol as P  # noqa: E402
import rainx as RX  # noqa: E402
import reg as R  # noqa: E402

WF = FL.SCRATCH / "splitrebuild/res/HRB/wf"
OUT = ROOT / "reports" / "rb_checkdowns.json"
THIN = 300
BASE_GAMES = 6
TSH_BANDS = (0.05, 0.10, 0.15)             # the matched baseline's expected-share bands
SERVED_BANDS = ((0, 6), (6, 10), (10, 14), (14, 99))


def stat(v, cl):
    """Mean with an SE clustered by cl."""
    v = np.asarray(v, float)
    n = len(v)
    if n < 2:
        return {"n": int(n), "mean": float(v.mean()) if n else None, "se": None, "z": None}
    m = v.mean()
    u, inv = np.unique(np.asarray(cl), return_inverse=True)
    sums = np.bincount(inv, weights=v - m)
    se = math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
    return {"n": int(n), "clusters": int(len(u)), "mean": float(m), "median": float(np.median(v)), "se": se,
            "z": (float(m / se) if se else None), "thin": bool(n < THIN)}


def diff(v, d, cl):
    """Mean of v on d rows minus on the rest, SE clustered (both groups share the clusters)."""
    a, b = stat(v[d], cl[d]), stat(v[~d], cl[~d])
    if a["se"] is None or b["se"] is None:
        return {"n": a["n"], "diff": None, "z": None}
    se = math.hypot(a["se"], b["se"])
    return {"n": a["n"], "n_rest": b["n"], "d": a["mean"], "rest": b["mean"], "diff": a["mean"] - b["mean"], "se": se,
            "z": (a["mean"] - b["mean"]) / se if se else None, "thin": a["n"] < THIN}


def g1(hist, tw, by_starter=False):
    """Per spell: RB share of team targets in the D games minus in the team's 6 played games before start 1."""
    def share(team, games):
        t = sum(hist.team_week[(team, s, w)].get("tgt", 0.0) for s, w in games)
        return (sum(hist.team_week[(team, s, w)].get("tgt_RB", 0.0) for s, w in games) / t) if t else None
    spells = defaultdict(list)
    for r in tw:
        if r["D"] and hist.played(r["team"], r["season"], r["week"]):
            spells[r["spell"]].append(r)
    rows = []
    for sid, rs in spells.items():
        t, a = rs[0]["team"], rs[0]["anchor"]
        base = FL.team_seq(hist, t, a[0], a[1])[-BASE_GAMES:]
        b = share(t, base)
        d = share(t, [(r["season"], r["week"]) for r in rs])
        if b is None or d is None or len(base) < 3:
            continue
        first = rs[0]["career"] < R.FIRST_CAREER_MAX and not rs[0]["censored"]
        started = [r for r in rs if hist.team_qbs.get((t, r["season"], r["week"]), {}).get(r["qb"], 0.0) >= R.QB_ATT]
        ds = share(t, [(r["season"], r["week"]) for r in started]) if started else None
        rows.append(dict(spell=sid, team=t, season=rs[0]["season"], cl=f"{t}-{rs[0]['season']}", n_games=len(rs), base=b,
                         d=d, diff=d - b, first=first, diff_started=(ds - b) if ds is not None else None,
                         by_start={r["k"] + 1: share(t, [(r["season"], r["week"])]) for r in rs},
                         cross=a[0] != rs[0]["season"] or base[0][0] != a[0]))
    v = np.array([r["diff"] for r in rows])
    cl = np.array([r["cl"] for r in rows])
    fi = np.array([r["first"] for r in rows])
    se_ = np.array([r["season"] for r in rows])
    cross = np.array([r["cross"] for r in rows])
    out = {"all": stat(v, cl), "mean_base_share": float(np.mean([r["base"] for r in rows])),
           "mean_d_share": float(np.mean([r["d"] for r in rows])),
           "first_career": stat(v[fi], cl[fi]), "veteran": stat(v[~fi], cl[~fi]),
           "baseline_same_season": stat(v[~cross], cl[~cross]), "baseline_reaches_last_season": stat(v[cross], cl[cross]),
           "by_season": {str(s): stat(v[se_ == s], cl[se_ == s]) for s in FL.SEASONS}, "by_start": {}}
    st = [r for r in rows if r["diff_started"] is not None]
    out["games_he_threw_10plus"] = stat(np.array([r["diff_started"] for r in st]), np.array([r["cl"] for r in st]))
    for j in (1, 2, 3, 4):
        q = [(r["by_start"][j] - r["base"], r["cl"]) for r in rows if r["by_start"].get(j) is not None]
        out["by_start"][str(j)] = stat(np.array([a for a, _ in q]), np.array([b for _, b in q])) if q else {"n": 0}

    def spell_thin(d):      # a spell-level cell is thin under about 30 team-seasons (derivation_protocol.md), not 300 rows
        if isinstance(d, dict):
            if "thin" in d:
                d["thin"] = bool(d.get("clusters", 0) < 30)
            for v in d.values():
                spell_thin(v)
    spell_thin(out)
    return out


def actual_starter_tw(hist, pre):
    """Hindsight sensitivity (not the flag): the same spells on the QB who then started (History.starter_of), every
    week including Week 1, which the frame and the stored rows do not hold."""
    starters = {(t, s, w): hist.starter_of(t, s, w) for (t, s) in hist.team_games if s in FL.SEASONS
                for w in hist.team_games[(t, s)] if hist.played(t, s, w)}
    return FL.team_weeks(hist, {k: v for k, v in starters.items() if v}, pre)


def main(record=False):
    z = np.load(FL.OUT, allow_pickle=True)
    F = RX.frame("RB", FL.MAT, WF)
    M = F["M"]
    assert list(F["key"]) == list(z["key"]), "flags.npz does not match the frame's rows: rebuild flags"
    hist, f = FL.load_hist()
    pre = FL.pre_career(f)
    sc = fs_facts.league_scoring()
    ok, y, sv, ch, cl, season = F["ok"], F["y"], F["served"], M.champ, F["cl"], M.season
    D, k, first, cens, src = z["D"], z["k"], z["first_career"], z["censored"], z["src"]
    assert not (ok & ~src & D).any()
    tsh, lead, xt = RX.x_of(M, "om_tsh_c"), RX.x_of(M, "om_lead"), RX.x_of(M, "om_xtgt_cq")
    pc = tsh >= R.PASS_BACK_TSH
    ttgt = np.array([hist.team_week.get((str(t), int(s), int(w)), {}).get("tgt", 0.0) for t, s, w in zip(M.team, M.season, M.week)])
    tg = M.part("y_tgt")
    ash = np.where(ttgt > 0, tg / np.where(ttgt > 0, ttgt, 1), np.nan)
    recpts = (M.part("y_rec") * sc.get("rec", 0.0) + M.part("y_rec_yd") * sc.get("rec_yd", 0.0)
              + M.part("y_rec_td") * sc.get("rec_td", 0.0))
    base = ok & src & ~np.isnan(ash) & ~np.isnan(tsh)       # the measured rows (a stored expected starter)
    res = {"rows": {"graded_2021_26": int(ok.sum()), "with_expected_starter": int((ok & src).sum()),
                    "D": int((ok & D).sum()), "D_pass_catching": int((ok & D & pc).sum()),
                    "D_by_season": {str(s): int((ok & D & (season == s)).sum()) for s in FL.SEASONS},
                    "D_pc_by_season": {str(s): int((ok & D & pc & (season == s)).sum()) for s in FL.SEASONS},
                    "spells_by_season": {str(s): len(set(z["spell"][ok & D & (season == s)])) for s in FL.SEASONS},
                    "start_no": {str(j + 1): int((ok & D & (k == j)).sum()) for j in range(4)},
                    "first_career": int((ok & first).sum()), "veteran": int((ok & D & ~first).sum()),
                    "career_count_censored": int((ok & D & cens).sum()),
                    "start1_and_om_newqb": int((ok & D & (k == 0) & (z["om_newqb"] == 1)).sum()),
                    "om_newqb": int((ok & (z["om_newqb"] == 1)).sum()),
                    "om_newqb_and_D": int((ok & D & (z["om_newqb"] == 1)).sum())},
           "scoring": {q: sc.get(q) for q in ("rec", "rec_yd", "rec_td")}}

    # ---- G1 (team level) ----
    tw = [dict(team=str(a), season=int(b), week=int(c), qb=str(q), D=bool(d), k=int(kk), spell=str(sp),
               anchor=(int(x), int(w2)), career=int(ca), censored=bool(ce))
          for a, b, c, q, d, kk, sp, x, w2, ca, ce in zip(z["tw_team"], z["tw_season"], z["tw_week"], z["tw_qb"], z["tw_D"],
                                                           z["tw_k"], z["tw_spell"], z["tw_anchor_s"], z["tw_anchor_w"],
                                                           z["tw_career"], z["tw_censored"])]
    res["G1"] = g1(hist, tw)
    res["G1_actual_starter_hindsight"] = g1(hist, actual_starter_tw(hist, pre))

    # ---- player level: matched baseline = the non-D mean of the same season x expected-share band ----
    band = np.digitize(tsh, TSH_BANDS)
    strat = season * 10 + band

    def excess(v):
        e = np.full(M.n, np.nan)
        for q in np.unique(strat[base]):
            m = base & (strat == q)
            ref = m & ~D
            if ref.sum() >= 30:
                e[m] = v[m] - v[ref].mean()
        return e
    cells = {"all": np.ones(M.n, bool), "start 1": k == 0, "start 2": k == 1, "start 3": k == 2, "start 4": k == 3,
             "first-career QB": first, "veteran QB": ~first, "lead only": (lead == 1) & ~pc,
             "pass-catching only": (lead != 1) & pc, "lead and pass-catching": (lead == 1) & pc,
             "neither": (lead != 1) & ~pc, "pass-catching (all)": pc,
             "pass-catching, first-career QB": pc & first, "pass-catching, veteran QB": pc & ~first}
    for s in FL.SEASONS:
        cells[str(s)] = season == s
        cells[f"pass-catching {s}"] = pc & (season == s)
    e_sh, e_rp, e_tg = excess(ash - tsh), excess(recpts), excess(tg)
    pl = {}
    for name, c in cells.items():
        m = base & D & c & ~np.isnan(e_sh)
        pl[name] = {"share_minus_expected": stat(e_sh[m], cl[m]), "targets": stat(e_tg[m], cl[m]),
                    "rec_points": stat(e_rp[m], cl[m]),
                    "raw": {"share": float(np.nanmean(ash[m])) if m.any() else None,
                            "expected_share": float(tsh[m].mean()) if m.any() else None,
                            "rec_points": float(recpts[m].mean()) if m.any() else None}}
    res["player"] = pl
    res["player_note"] = ("each value is the D rows' mean over the non-D mean of the same season and expected-share band "
                          f"(om_tsh_c cut at {TSH_BANDS}); SE clustered by team-game")

    # ---- G2 and residuals ----
    rs, rc = y - sv, y - ch
    e_rs, e_rc = excess(rs), excess(rc)
    okc = ok & ~np.isnan(ch)
    r2 = {}
    for name, c in cells.items():
        m, mc = ok & D & c, okc & D & c
        nd, ndc = ok & ~D & c if name not in ("start 1", "start 2", "start 3", "start 4", "first-career QB", "veteran QB",
                                              "pass-catching, first-career QB", "pass-catching, veteran QB") else None, None
        r2[name] = {"served": stat(rs[m], cl[m]), "base": stat(rc[mc], cl[mc]),
                    "served_mae": float(np.abs(rs[m]).mean()) if m.any() else None,
                    "base_mae": float(np.abs(rc[mc]).mean()) if mc.any() else None,
                    "served_vs_matched_nonD": stat(e_rs[m & ~np.isnan(e_rs)], cl[m & ~np.isnan(e_rs)]),
                    "base_vs_matched_nonD": stat(e_rc[mc & ~np.isnan(e_rc)], cl[mc & ~np.isnan(e_rc)])}
        if nd is not None:
            r2[name]["nonD_served"] = stat(rs[nd], cl[nd])
            r2[name]["nonD_base"] = stat(rc[nd & okc], cl[nd & okc])
            r2[name]["nonD_served_mae"] = float(np.abs(rs[nd]).mean())
            r2[name]["nonD_base_mae"] = float(np.abs(rc[nd & okc]).mean())
            mm = ok & c
            r2[name]["served_D_minus_nonD"] = diff(rs[mm], D[mm], cl[mm])
    res["residuals"] = r2
    G2 = stat(rs[ok & D & pc], cl[ok & D & pc])
    res["G2"] = G2

    # ---- the floor ----
    fl = {}
    for lo, hi in SERVED_BANDS:
        for tag, c in (("all", np.ones(M.n, bool)), ("pass-catching", pc)):
            m = ok & c & (sv >= lo) & (sv < hi)
            a, b = m & D, m & ~D
            u = (y < 5).astype(float)
            fl[f"served {lo}-{hi if hi < 99 else '+'} {tag}"] = {
                "D_n": int(a.sum()), "D_under5": float(u[a].mean()) if a.any() else None, "nonD_n": int(b.sum()),
                "nonD_under5": float(u[b].mean()) if b.any() else None, "diff": diff(u[m], D[m], cl[m]),
                "D_mean_served": float(sv[a].mean()) if a.any() else None,
                "nonD_mean_served": float(sv[b].mean()) if b.any() else None}
    for tag, c in (("all", np.ones(M.n, bool)), ("pass-catching", pc)):
        m = ok & c
        fl[f"every number {tag}"] = {"D_under5": float((y < 5)[m & D].mean()), "D_number_under5": float((sv < 5)[m & D].mean()),
                                     "nonD_under5": float((y < 5)[m & ~D].mean()),
                                     "nonD_number_under5": float((sv < 5)[m & ~D].mean())}
    res["floor"] = fl

    # ---- placebo rows, described only (no score) ----
    pb = z["placebo"]
    res["placebo_rows"] = {"n": int((ok & pb).sum()), "served": stat(rs[ok & pb], cl[ok & pb]),
                           "pass_catching_served": stat(rs[ok & pb & pc], cl[ok & pb & pc])}

    a, b = res["G1"]["all"], G2
    p1 = bool(a["mean"] > 0 and a["z"] is not None and a["z"] >= 2)
    p2 = bool(b["mean"] > 0 and b["z"] is not None and b["z"] >= 2)
    res["gate"] = {"G1": {"value": a["mean"], "se": a["se"], "z": a["z"], "n_spells": a["n"], "clusters": a["clusters"], "pass": p1},
                   "G2": {"value": b["mean"], "se": b["se"], "z": b["z"], "n_rows": b["n"], "median": b["median"], "pass": p2},
                   "gate": bool(p1 or p2), "rule": "G1 > 0 with z >= 2, or G2 > 0 with z >= 2 (reg.py)"}
    nd = r2["pass-catching (all)"]
    res["gate"]["G2_context"] = {"nonD_pass_catching_mean_resid": nd["nonD_served"]["mean"], "nonD_z": nd["nonD_served"]["z"],
                                 "D_minus_nonD": nd["served_D_minus_nonD"]["diff"], "D_minus_nonD_z": nd["served_D_minus_nonD"]["z"],
                                 "vs_matched_nonD": nd["served_vs_matched_nonD"]["mean"],
                                 "vs_matched_nonD_z": nd["served_vs_matched_nonD"]["z"]}
    doc = json.loads(OUT.read_text()) if OUT.exists() else {}
    doc["measure"] = res
    OUT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    if record:
        P.Registry(R.REG).record(R.IDEA, "gate_measure", {
            "gate": res["gate"]["gate"], "G1": res["gate"]["G1"], "G2": res["gate"]["G2"], "G2_context": res["gate"]["G2_context"],
            "counts": res["rows"], "flags": str(FL.OUT), "tables": "reports/rb_checkdowns.json (measure)"})
    show(res)
    return res


def _c(s, pct=False):
    if not s or s.get("mean") is None:
        return "n/a"
    k = 100 if pct else 1
    zz = f"{s['z']:+.1f}" if s.get("z") is not None else "n/a"
    return f"{k * s['mean']:+.2f} (z {zz}, n {s['n']}{', thin' if s.get('thin') else ''})"


def show(res):
    print(json.dumps(res["rows"]))
    print("GATE", json.dumps(res["gate"], indent=1))
    for kq in ("G1", "G1_actual_starter_hindsight"):
        g = res[kq]
        print(f"\n{kq}: spells' RB target share, D games minus the 6 before, percentage points; base {100 * g['mean_base_share']:.1f}% D {100 * g['mean_d_share']:.1f}%")
        for name in ("all", "games_he_threw_10plus", "first_career", "veteran", "baseline_same_season", "baseline_reaches_last_season"):
            print(f"  {name:32s} {_c(g[name], True)}")
        for j, v in g["by_start"].items():
            print(f"  start {j:26s} {_c(v, True)}")
        for s, v in g["by_season"].items():
            print(f"  {s:32s} {_c(v, True)}")
    print("\nplayer level v matched non-D: share - expected (pp) | targets | receiving points")
    for name, v in res["player"].items():
        print(f"  {name:32s} {_c(v['share_minus_expected'], True):34s} {_c(v['targets']):34s} {_c(v['rec_points'])}")
    print("\nresiduals actual - number: served D | Base D | served non-D | served D v matched non-D | MAE served D / non-D")
    for name, v in res["residuals"].items():
        print(f"  {name:32s} {_c(v['served']):30s} med {v['served'].get('median', float('nan')):+.2f} | {_c(v['base']):30s} | "
              f"{_c(v.get('nonD_served')):30s} | {_c(v['served_vs_matched_nonD']):28s} | "
              f"{v['served_mae'] or float('nan'):.3f} / {v.get('nonD_served_mae') or float('nan'):.3f}")
    print("\nfloor: share under 5 points")
    for name, v in res["floor"].items():
        print(" ", name, json.dumps({a: (round(b, 4) if isinstance(b, float) else (round(b["diff"], 4), round(b["z"], 2)) if isinstance(b, dict) and b.get("diff") is not None else b) for a, b in v.items()}))
    print("placebo rows", res["placebo_rows"]["n"], _c(res["placebo_rows"]["served"]), "pass-catching", _c(res["placebo_rows"]["pass_catching_served"]))


if __name__ == "__main__":
    main(record="--record" in sys.argv)
