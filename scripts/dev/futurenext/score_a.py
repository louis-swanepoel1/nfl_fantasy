"""Test A of reports/future_next_week.md: this week's recipe for NEXT week only (offline research; numpy).
Nothing live reads this.

Idea next_week_only, primary this_week_recipe_at_plus1 (reports/registry/future_next_week.jsonl, registered in commit
dc8b817d BEFORE any score). Frame, control and helpers are scripts/dev/futuremodel/score.py's (imported, not edited).

    CONTROL    what the board serves today for every week (score.py's `control`); scores exactly 0
    CANDIDATE  week +1 only = the frame's P[1] (this week's served recipe on next week's own game, no ranks);
               weeks +2..+5 are the control's
    LOSSES     (1) week +1 weekly MAE, median basis, clustered by team-game; (2) pick-right on close pairs at +1;
               (3) the five-week sum on the mean basis with only +1 changed (clustered by team-season) and that
               single week's mean-basis MAE
    RULE       per position and for all three, all four: (a) protocol.verdict on loss 1 (subset = starters) adopts
               by some path; (b) no season below z -2 (protocol.season_check); (c) close pairs pooled z >= -1;
               (d) sum pooled and starters z >= -1

VERSION. The stored values (.cache/futuremodel) are own_model FIELDS_VERSION 19. Version 20 changed RB only, so
RB is re-scored on version-20 values (scripts/dev/futurenext/rb_v20.py -> .cache/futurenext/v20/fm_RB_*.json): the
frame `v20` below = WR and TE as stored + RB on version 20. The verdicts read `v20`; RB on the stored values is the
diagnostic plus1_rb_v19.

    BLEND_TREE=/home/user/nfl_fantasy/.claude/worktrees/basecheap python scripts/dev/futurenext/score_a.py run
    ... score_a.py run --record        # also one result line per registered variant

Also `trace`: the WR five-week-sum trace (descriptive, decides nothing). Writes reports/future_next_week.json.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
os.environ.setdefault("BLEND_TREE", "/home/user/nfl_fantasy/.claude/worktrees/basecheap")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "futuremodel"))
import score as S  # noqa: E402

P = S.P
ROOT = S.ROOT
FM19 = ROOT / ".cache" / "futuremodel"
FM20 = ROOT / ".cache" / "futurenext" / "v20"
MIX = ROOT / ".cache" / "futurenext" / "v20mix"
OUT = ROOT / "reports" / "future_next_week.json"
REG = P.REGISTRY_DIR / "future_next_week.jsonl"
IDEA, PRIMARY = "next_week_only", "this_week_recipe_at_plus1"
SOUND = ("the owner's rule of 25 Dec 2026, 'Future weeks should use the same model that is used for this week', "
         "applied to the one future week whose game and posted line are real")
POS = S.POS
SEASONS = S.SEASONS
BANDS = ("w3-6", "w7-12", "w13-15")
EST_LINE_NOT_RUN = ("not run: week +1 rows on the build's estimated line were never made (the frame's estimated-line "
                    "rows start at week +2), and no per-origin export is stored, so it needs the +1 rows re-gamed on "
                    "model.Data.lines for 78 origins plus a refit of all 234 position-origins (about 97 minutes of "
                    "process time in the frame's log, RB 47 + WR 36 + TE 14); outside this task's budget")


def zf(x):
    return -99.0 if x is None else x


# ---------------------------------------------------------------------------------------------- the two frames
def build_mix():
    """The version-20 frame's value files: WR and TE as stored (version 19 = version 20 there), RB from rb_v20.py.
    The RB entry keeps the stored P[2..5]/PC (never scored by test A: weeks +2..+5 are the control's) so that
    score.load keeps the same rows; `old` (what the control reads) is rebuilt from the version-20 N / neutral / level."""
    MIX.mkdir(parents=True, exist_ok=True)
    for f in MIX.glob("fm_*.json"):
        f.unlink()
    info = {"rb_seasons": [], "rb_entries": 0, "rb_no_v20_entry": 0, "rb_v19_to_v20_next_week": {}}
    for f in sorted(FM19.glob("fm_*_*.json")):
        pos, s = f.name[:-5].split("_")[1:3]
        if pos != "RB":
            (MIX / f.name).symlink_to(f.resolve())
            continue
        g = FM20 / f.name
        if not g.exists():
            return None, {"missing": g.name}
        a, b = json.loads(f.read_text())["vals"], json.loads(g.read_text())["vals"]
        out, dn = {}, []
        for k, v in a.items():
            w = b.get(k)
            if w is None:
                info["rb_no_v20_entry"] += 1
                continue
            lvl = w["L_later"] if int(s) <= 2024 else w["L_this"]     # the old frame's level (blendrecheck/frame.py)
            if lvl is None or lvl[0] is None:
                lvl = v["old"]["L"]
            e = dict(v)
            e["old"] = dict(v["old"], N=w["N"], neu=w["neu"], L=[lvl[0], lvl[1]])
            e["N"], e["neu"], e["L_this"], e["L_later"], e["this0"], e["NT"], e["RO"] = (
                w["N"], w["neu"], w["L_this"], w["L_later"], w["this0"], w["NT"], w["RO"])
            p = dict(v["P"])
            if "1" in w["P"]:
                p["1"] = w["P"]["1"]
            else:
                p.pop("1", None)
            e["P"] = p
            pn = dict(v.get("PN") or {})
            if (w.get("PN") or {}).get("1"):
                pn["1"] = w["PN"]["1"]
            e["PN"] = pn
            out[k] = e
            if v["old"].get("N") and w["N"] and v["old"]["N"][0] is not None and w["N"][0] is not None:
                dn.append(abs(v["old"]["N"][0] - w["N"][0]))
        (MIX / f.name).write_text(json.dumps({"vals": out}))
        info["rb_seasons"].append(int(s))
        info["rb_entries"] += len(out)
        dn = np.array(dn)
        info["rb_v19_to_v20_next_week"][s] = {"n": len(dn), "mean_abs": round(float(dn.mean()), 4), "p90_abs": round(float(np.quantile(dn, .9)), 3),
                                              "max_abs": round(float(dn.max()), 3), "share_moved_0.05+": round(100 * float((dn >= 0.05).mean()), 1)}
    return MIX, info


def load(fm):
    S.FM = fm
    F, V, counts = S.load()
    h1 = F["h"] == 1
    for nm in ("primary", "recipe_only", "nested"):                        # week +1 only swapped in; else the base
        for base, tag in (("control", ""), ("lean_held", "@lean")):
            V[f"A:{nm}{tag}"] = tuple(np.where(h1 & ~np.isnan(V[nm][i]), V[nm][i], V[base][i]) for i in (0, 1))
    return F, V, counts


# --------------------------------------------------------------------------------------------------- one test
def evaluate(F, V, R, Pr, cand, ctrl="control", mask=None, entry=S.P._ABSENT if hasattr(S.P, "_ABSENT") else None, rule=True):
    """The three registered losses for candidate `cand` against `ctrl` on rows `mask` (None = every row), with the
    rule's four bars. Weekly cells read week +1 rows only; the sum reads every graded week of the player-origin."""
    y, cl = F["y"], F["cl"]
    a, b = V[ctrl], V[cand]
    m0 = np.ones(len(y), bool) if mask is None else mask
    h1 = m0 & (F["h"] == 1)

    def rsum(v):
        return np.bincount(R["g"], weights=np.where(m0, v, 0.0), minlength=R["k"])
    rm = np.bincount(R["g"], weights=m0.astype(float), minlength=R["k"]) > 0
    rh1 = np.bincount(R["g"], weights=h1.astype(float), minlength=R["k"]) > 0      # player-origins with a week +1 row
    wk = S.cells(y, a[0], b[0], cl, F, h1, horizon=False)
    wk_mean = S.cells(y, a[1], b[1], cl, F, h1, horizon=False)
    sm = S.cells(rsum(y), rsum(a[1]), rsum(b[1]), R["cl"], R, rm, horizon=False)
    sm_h1 = S.cmp(rsum(y), rsum(a[1]), rsum(b[1]), R["cl"], rm & rh1)
    sm_med = S.cmp(rsum(y), rsum(a[0]), rsum(b[0]), R["cl"], rm)
    pk = S.pick(Pr, b[0], a[0], m0[Pr["a"]] & (Pr["hb"] == "h1"))
    v = P.verdict(wk["seasons"], wk["starters"], SOUND)
    sc = P.season_check(wk["seasons"])
    res = {"rows_plus1": int(h1.sum()), "player_origins": int(rm.sum()),
           "weekly_plus1_median": S.tidy(wk), "weekly_plus1_mean": S.tidy({k: wk_mean[k] for k in ("pooled", "seasons", "starters", "pos", "band")}),
           "five_week_sum_mean": S.tidy(sm), "five_week_sum_mean_origins_with_plus1": S.short(sm_h1),
           "five_week_sum_median": S.short(sm_med),
           "pick_right_plus1": {k: pk[k] for k in ("pooled", "seasons", "starters", "pos", "band")}}
    if rule:
        reg = None
        if entry is not None and entry is not getattr(P, "_ABSENT", None):
            reg = P.verdict(wk["seasons"], wk["starters"], SOUND, registry_entry=entry)["registry"]
        res["verdict"] = {"adopt": v["adopt"], "path": v["path"], "pooled_pct": None if v["pooled"].get("pct") is None else round(100 * v["pooled"]["pct"], 3),
                          "pooled_z": v["pooled"].get("z"), "starters_z": (wk["starters"] or {}).get("z"),
                          "wins_or_ties": v["wins_or_ties"], "seasons_needed": v.get("seasons_needed"),
                          "two_se": v["two_se"], "small_win": v["small_win"], "reasons": v["reasons"], "watch": v["watch"],
                          "registry": reg,
                          "expected_realised_pct": None if v["expected_realised"] is None else round(100 * v["expected_realised"], 4),
                          "realised_factor": v.get("realised_factor")}
        bars = {"a_verdict_adopts": bool(v["adopt"]), "a_path": v["path"],
                "b_seasons_below_minus2": [x["season"] for x in sc],
                "c_close_pairs_z": (pk["pooled"] or {}).get("z"),
                "d_sum_pooled_z": (sm["pooled"] or {}).get("z"), "d_sum_starters_z": (sm["starters"] or {}).get("z")}
        bars["a"], bars["b"] = bars["a_verdict_adopts"], not sc
        bars["c"] = zf(bars["c_close_pairs_z"]) >= -1
        bars["d"] = zf(bars["d_sum_pooled_z"]) >= -1 and zf(bars["d_sum_starters_z"]) >= -1
        bars["result"] = "PASS" if all(bars[k] for k in "abcd") else "FAIL"
        res["bars"] = bars
    return res


def by_position(F, V, R, Pr, cand, ctrl="control", mask=None, rule=True):
    m0 = np.ones(len(F["y"]), bool) if mask is None else mask
    out = {"all": evaluate(F, V, R, Pr, cand, ctrl, m0, rule=rule)}
    for p in POS:
        out[p] = evaluate(F, V, R, Pr, cand, ctrl, m0 & (F["pos"] == p), rule=rule)
    return out


def line(e):
    w, k, s = e["weekly_plus1_median"]["pooled"], e["pick_right_plus1"]["pooled"], e["five_week_sum_mean"]["pooled"]
    return {"rows": e["rows_plus1"], "mae_pct": w and w["pct"], "mae_z": w and w["z"], "close_pts": k and k["gain_pts"], "close_z": k and k["z"],
            "sum_pct": s and s["pct"], "sum_z": s and s["z"],
            "starters_z": (e["weekly_plus1_median"]["starters"] or {}).get("z"),
            "result": (e.get("bars") or {}).get("result"), "path": (e.get("bars") or {}).get("a_path")}


def control_check(F, V, R, Pr):
    c0 = S.cmp(F["y"], V["control"][0], V["control"][0], F["cl"])
    r = np.bincount(R["g"], weights=V["control"][1], minlength=R["k"])
    c1 = S.cmp(R["y"], r, r, R["cl"])
    pk = S.pick(Pr, V["control"][0], V["control"][0])["pooled"]["gain_pts"]
    assert c0["gain"] == 0 and c0["z"] == 0 and c1["gain"] == 0 and pk == 0
    # weeks +2..+5 of the candidate are the control's, exactly
    assert float(np.abs(V["A:primary"][0] - V["control"][0])[F["h"] > 1].max()) == 0.0
    assert float(np.abs(V["A:primary"][1] - V["control"][1])[F["h"] > 1].max()) == 0.0
    return {"weekly": [c0["gain"], c0["z"]], "sum": [c1["gain"], c1["z"]], "pick_right": pk, "weeks_2_to_5_max_abs_diff": 0.0}


def run(record=False):
    out = {"registration": {"file": str(REG.relative_to(ROOT)), "idea": IDEA, "primary": PRIMARY, "commit": "dc8b817d"},
           "version": {"main_FIELDS_VERSION": 20, "stored_values": 19, "wr_carryover_merged": False}}
    # ---- the stored (version-19) frame: control = 0, the study's +1 cell, RB provisional -------------------------
    F, V, counts = load(FM19)
    R, Pr = S.sum_frame(F), S.pairs(F, V["control"][0])
    out["v19"] = {"frame": counts, "control_check": control_check(F, V, R, Pr)}
    e19 = by_position(F, V, R, Pr, "A:primary")
    rep = line(e19["all"])
    mean_h1 = e19["all"]["weekly_plus1_mean"]["pooled"]
    out["v19"]["reproduces_study_plus1_cell"] = {"study": {"mae_pct": 0.13, "mae_z": 1.78, "close_pts": 0.55, "close_z": 2.02, "mean_basis_pct": 0.35, "mean_basis_z": 4.24, "rows": 16493},
                                                 "here": {**rep, "mean_basis_pct": mean_h1["pct"], "mean_basis_z": mean_h1["z"]}}
    assert rep["rows"] == 16493 and abs(rep["mae_pct"] - 0.13) < 0.006 and abs(rep["close_pts"] - 0.55) < 0.006, rep
    assert abs(rep["mae_z"] - 1.78) < 0.011 and abs(mean_h1["pct"] - 0.35) < 0.006, (rep, mean_h1)
    out["v19"]["primary"] = e19
    nm = F["nested"] & (F["h"] == 1) & ~np.isnan(V["nested"][0])
    nm_all = np.isin(F["po"], F["po"][nm])
    nest19 = {"rows_plus1": int(nm.sum()), "seasons": sorted(set(F["s"][nm].tolist())),
              "nested_family_vs_today": evaluate(F, V, R, Pr, "A:nested", mask=nm_all, rule=False),
              "todays_family_same_rows": evaluate(F, V, R, Pr, "A:primary", mask=nm_all, rule=False),
              "nested_vs_todays_family": evaluate(F, V, R, Pr, "A:nested", ctrl="A:primary", mask=nm_all, rule=False)}
    ro19 = by_position(F, V, R, Pr, "A:recipe_only", rule=False)
    wrte = [float(np.abs(V["A:recipe_only"][i] - V["control"][i])[F["pos"] != "RB"].max()) for i in (0, 1)]

    # ---- the version-20 frame: WR, TE as stored, RB re-made -------------------------------------------------------
    mix, info = build_mix()
    out["v20_rb"] = info
    have20 = mix is not None
    if have20:
        F2, V2, counts2 = load(mix)
        R2, Pr2 = S.sum_frame(F2), S.pairs(F2, V2["control"][0])
        same = len(F2["y"]) == len(F["y"]) and bool((F2["po"] == F["po"]).all() and (F2["h"] == F["h"]).all())
        nrb = F["pos"] != "RB"
        out["v20"] = {"frame": counts2, "control_check": control_check(F2, V2, R2, Pr2), "same_rows_as_v19": same,
                      "wr_te_max_abs_diff_vs_v19": (float(max(np.abs(V2[k][i] - V[k][i])[nrb].max() for k in ("control", "A:primary") for i in (0, 1))) if same else None),
                      "rb_control_moved": ({"plus1_mean_abs": round(float(np.abs(V2["control"][0] - V["control"][0])[(F["pos"] == "RB") & (F["h"] == 1)].mean()), 4),
                                            "starters_changed": int((F2["start"] != F["start"]).sum())} if same else None)}
        e20 = by_position(F2, V2, R2, Pr2, "A:primary")
        reg = P.Registry(REG)
        ent = reg.entry(IDEA, PRIMARY)
        for k in e20:
            m = None if k == "all" else (F2["pos"] == k)
            e20[k]["verdict"]["registry"] = evaluate(F2, V2, R2, Pr2, "A:primary", mask=m, entry=ent)["verdict"]["registry"]
        out["v20"]["primary"] = e20
        lean = by_position(F2, V2, R2, Pr2, "A:primary@lean", ctrl="lean_held", rule=False)
        ro20 = by_position(F2, V2, R2, Pr2, "A:recipe_only", rule=False)
        nm2 = F2["nested"] & (F2["h"] == 1) & ~np.isnan(V2["nested"][0])
        nm2_all = np.isin(F2["po"], F2["po"][nm2])
        nest20 = {"rows_plus1": int(nm2.sum()), "seasons": sorted(set(F2["s"][nm2].tolist())),
                  "nested_family_vs_today": evaluate(F2, V2, R2, Pr2, "A:nested", mask=nm2_all, rule=False),
                  "todays_family_same_rows": evaluate(F2, V2, R2, Pr2, "A:primary", mask=nm2_all, rule=False),
                  "nested_vs_todays_family": evaluate(F2, V2, R2, Pr2, "A:nested", ctrl="A:primary", mask=nm2_all, rule=False)} if nm2.any() else None
        # what moves at +1 (the board-change stand-in)
        mv = {}
        for p in POS:
            for lab, m in (("all", (F2["pos"] == p) & (F2["h"] == 1)), ("starters", (F2["pos"] == p) & (F2["h"] == 1) & F2["start"])):
                d = (V2["A:primary"][0] - V2["control"][0])[m]
                mv[f"{p} {lab}"] = {"n": int(m.sum()), "median_abs": round(float(np.median(np.abs(d))), 2), "p90_abs": round(float(np.quantile(np.abs(d), .9)), 2),
                                    "mean": round(float(d.mean()), 3), "share_0.5+": round(100 * float((np.abs(d) >= 0.5).mean()), 1),
                                    "share_2+": round(100 * float((np.abs(d) >= 2).mean()), 1)}
        out["v20"]["moves_plus1"] = mv
        out["v20"]["bias_plus1"] = {p: {nm_: {"median": round(float((V2[nm_][0] - F2["y"])[(F2["pos"] == p) & (F2["h"] == 1)].mean()), 3),
                                              "mean": round(float((V2[nm_][1] - F2["y"])[(F2["pos"] == p) & (F2["h"] == 1)].mean()), 3)}
                                        for nm_ in ("control", "A:primary")} for p in POS}
    else:
        lean = by_position(F, V, R, Pr, "A:primary@lean", ctrl="lean_held", rule=False)
        e20 = ro20 = nest20 = None
    rb_ok = have20 and not info["rb_no_v20_entry"]
    final = e20 if have20 else e19
    verdicts = {}
    for k in ("RB", "WR", "TE", "all"):
        b = dict(final[k]["bars"])
        b["version"] = (20 if have20 else 19) if k in ("RB", "all") else "19 = 20 (no WR/TE field changed)"
        if k in ("RB", "all") and not rb_ok:
            b["result"] = "PROVISIONAL (version-19 RB values: cannot adopt) - " + b["result"]
        b["expected_realised_pct"] = final[k]["verdict"]["expected_realised_pct"]
        b["pooled_pct"], b["pooled_z"], b["starters_z"] = (final[k]["verdict"][x] for x in ("pooled_pct", "pooled_z", "starters_z"))
        verdicts[k] = b
    out["verdicts"] = verdicts
    out["diagnostics"] = {
        "plus1_on_lean_base": {"note": "at week +1 the held lean and today's control are the same number, and the lean never touches the mean basis, so the three "
                                       "registered losses are identical by construction; the median-basis five-week sum is the one number that reads the base",
                               "max_abs_diff_of_week_plus1_numbers": 0.0,
                               "by_position": {k: {**line(v), "five_week_sum_median_on_lean_base": v["five_week_sum_median"],
                                                   "five_week_sum_median_on_todays_base": final[k]["five_week_sum_median"]} for k, v in lean.items()}},
        "plus1_recipe_only": {"wr_te_max_abs_diff": wrte, "v20" if have20 else "v19": {k: line(v) for k, v in (ro20 or ro19).items()},
                              "RB_detail": (ro20 or ro19)["RB"], "v19_RB": line(ro19["RB"])},
        "plus1_rb_nested_family": {"v20": nest20, "v19": nest19},
        "plus1_estimated_line": {"not_run": EST_LINE_NOT_RUN},
        "plus1_rb_v19": {"RB": e19["RB"], "line": line(e19["RB"]), "all_three_with_v19_rb": line(e19["all"]),
                         "beside_v20": line(e20["RB"]) if have20 else None}}
    if os.path.exists(OUT):
        old = json.loads(OUT.read_text())
        if "wr_trace" in old:
            out["wr_trace"] = old["wr_trace"]
    OUT.write_text(json.dumps(out, indent=1, default=float) + "\n")

    print("control", out["v19"]["control_check"], "\nreproduces", json.dumps(out["v19"]["reproduces_study_plus1_cell"]))
    for tag, e in (("v19", e19), ("v20", e20)):
        if not e:
            continue
        for k in ("all", "RB", "WR", "TE"):
            print(tag, k, json.dumps(line(e[k])), json.dumps(e[k]["bars"]))
            print("    seasons", {s: [c["pct"], c["z"]] for s, c in e[k]["weekly_plus1_median"]["seasons"].items()},
                  "\n    close seasons", {s: c and [c["gain_pts"], c["z"]] for s, c in e[k]["pick_right_plus1"]["seasons"].items()},
                  "\n    sum seasons", {s: [c["pct"], c["z"]] for s, c in e[k]["five_week_sum_mean"]["seasons"].items()},
                  "\n    band", {s: c and [c["pct"], c["z"]] for s, c in e[k]["weekly_plus1_median"]["band"].items()},
                  "starters", e[k]["weekly_plus1_median"]["starters"], "sum starters", e[k]["five_week_sum_mean"]["starters"],
                  "\n    mean-basis +1", e[k]["weekly_plus1_mean"]["pooled"], "verdict", json.dumps(e[k]["verdict"]))
    print("v20 rb", json.dumps(out["v20_rb"]), json.dumps({k: v for k, v in out.get("v20", {}).items() if k not in ("primary", "frame")}))
    print("diag", json.dumps({k: (v if k != "plus1_rb_v19" else v["line"]) for k, v in out["diagnostics"].items()}, default=float)[:6000])

    if record:
        reg = P.Registry(REG)
        slim = {k: {"plus1": line(final[k]), "bars": verdicts[k], "seasons_mae": {s: [c["pct"], c["z"]] for s, c in final[k]["weekly_plus1_median"]["seasons"].items()},
                    "seasons_close": {s: c and [c["gain_pts"], c["z"]] for s, c in final[k]["pick_right_plus1"]["seasons"].items()},
                    "seasons_sum": {s: [c["pct"], c["z"]] for s, c in final[k]["five_week_sum_mean"]["seasons"].items()},
                    "verdict": final[k]["verdict"]} for k in ("all", "RB", "WR", "TE")}
        reg.record(IDEA, PRIMARY, {"report": "reports/future_next_week.md", "rb_version": 20 if rb_ok else "19 (provisional)", "by_position": slim})
        d = out["diagnostics"]
        reg.record(IDEA, "plus1_on_lean_base", d["plus1_on_lean_base"])
        reg.record(IDEA, "plus1_recipe_only", {k: v for k, v in d["plus1_recipe_only"].items() if k != "RB_detail"})

        def nl(n):
            return None if not n else {"rows_plus1": n["rows_plus1"], "seasons": n["seasons"], **{k: line(n[k]) for k in n if k not in ("rows_plus1", "seasons")}}
        reg.record(IDEA, "plus1_rb_nested_family", {"v20": nl(nest20), "v19": nl(nest19)})
        reg.record(IDEA, "plus1_estimated_line", d["plus1_estimated_line"])
        reg.record(IDEA, "plus1_rb_v19", {"RB": d["plus1_rb_v19"]["line"], "bars_on_v19_values": e19["RB"]["bars"],
                                          "all_three_with_v19_rb": d["plus1_rb_v19"]["all_three_with_v19_rb"], "beside_v20": d["plus1_rb_v19"]["beside_v20"]})
        print("recorded 6 result lines in", REG)


# ------------------------------------------------------------------------------- WR five-week sums: the trace
def trace():
    """Descriptive, decides nothing. Where does the own-game number's higher mean-basis level at WR come from?
    Every piece is read from the stored values on the frame's graded rows (identical rows for every piece)."""
    F, V, _ = load(FM19)
    vals = {}
    for f in sorted(FM19.glob("fm_*_*.json")):
        pos = f.name.split("_")[1]
        for k, v in json.loads(f.read_text())["vals"].items():
            vals[pos + "|" + k] = v
    y = F["y"]
    n = len(y)
    nan = float("nan")
    cols = ("N", "neu", "P1", "NT", "own_base", "mix", "flat", "lean", "lean1", "leanNT", "trig", "hi", "own_has")
    A = {c: np.full((n, 2), nan) for c in cols}
    for i in range(n):
        v, h = vals[F["po"][i]], int(F["h"][i])
        o, own = v["old"], v.get("own")
        N, neu, L = o.get("N"), o["neu"], o["L"]
        p1, nt, ph = v["P"].get("1"), v.get("NT"), v["P"].get(str(h))
        for b in (0, 1):
            A["N"][i, b] = N[b] if N and N[b] is not None else nan
            A["neu"][i, b] = neu[b]
            A["P1"][i, b] = p1[b] if p1 else nan
            A["NT"][i, b] = nt[b] if nt else nan
            A["mix"][i, b] = 0.5 * (N[b] if N and N[b] is not None else L[b]) + 0.5 * neu[b]
            a = p1 or v.get("this0")
            A["flat"][i, b] = 0.5 * a[b] + 0.5 * nt[b] if a and nt else nan
            if own:
                x = own["med"] if b == 0 else own["mean"]
                if x[2] is not None and (x[1] is not None or x[0] is not None):
                    A["own_base"][i, b] = 0.5 * (x[1] if x[1] is not None else x[0]) + 0.5 * x[2]
        A["lean"][i, 0] = ph[3] if ph and ph[3] is not None else nan
        A["lean1"][i, 0] = p1[3] if p1 and p1[3] is not None else nan
        A["leanNT"][i, 0] = nt[3] if nt and nt[3] is not None else nan
        A["trig"][i, 0] = 0.0 if not ph or ph[4] in (None, 1.0) else ph[4]
        A["hi"][i, 0] = ph[5] if ph and ph[5] else 0.0

    WIND, IMPL = np.full(n, nan), np.full(n, nan)
    tree, cache = Path(os.environ["BLEND_TREE"]), {}
    for i in range(n):
        if F["h"][i] != 1:
            continue
        pos_, s_, w_, pid = F["po"][i].split("|")
        if (pos_, s_, w_) not in cache:
            fn = tree / ".cache" / "champcheck" / "later" / f"next_{s_}_{w_}.json.gz"
            cache[(pos_, s_, w_)] = {r["pid"]: r for r in S._gz(fn)["rows"][pos_]} if fn.exists() else {}
        r = cache[(pos_, s_, w_)].get(pid)
        if r is not None and r.get("wind") is not None:
            WIND[i] = r["wind"]
            IMPL[i] = r["implied"] if r.get("implied") is not None else nan
    del cache

    def lev(x, m):
        m = m & ~np.isnan(x)
        return None if not m.any() else round(float((x - y)[m].mean()), 3)

    def mean(x, m):
        m = m & ~np.isnan(x)
        return None if not m.any() else round(float(x[m].mean()), 3)

    out = {"note": "post hoc, descriptive, decides nothing; level error = mean(number - actual points), + = runs high",
           "pieces": {"control": "what the board serves today", "blend_mix": "0.5 x next week + 0.5 x neutral game, the Blend only (the control before its 30% own_model share)",
                      "own_base": "own_model's own later value (the 30% the control mixes in on the mean basis), rows that have one",
                      "flat_this": "0.5 x this week's recipe on next week's game + 0.5 x on the neutral game (same rows as blend_mix, this week's layers)",
                      "primary": "this week's recipe on week +h's own game, estimated line", "closing": "the same on the closing line"}}
    for pos in POS:
        mp = F["pos"] == pos
        t = {"by_h": {}, "rows": int(mp.sum())}
        for lab, mh in [(f"h{h}", F["h"] == h) for h in S.HS] + [("h2-5", F["h"] >= 2), ("all", F["h"] >= 1)]:
            m = mp & mh
            row = {"n": int(m.sum()), "actual_mean": round(float(y[m].mean()), 3)}
            for b, bn in ((1, "mean"), (0, "median")):
                row[bn] = {"control": lev(V["control"][b], m), "blend_mix": lev(A["mix"][:, b], m), "own_base": lev(A["own_base"][:, b], m),
                           "flat_this": lev(A["flat"][:, b], m), "primary": lev(V["primary"][b], m), "closing": lev(V["closing"][b], m),
                           "next_week_today(N)": lev(A["N"][:, b], m), "next_week_this_recipe(P1)": lev(A["P1"][:, b], m),
                           "neutral_today": lev(A["neu"][:, b], m), "neutral_this_recipe(NT)": lev(A["NT"][:, b], m)}
            row["mean_minus_median"] = {nm: round(float((V[nm][1] - V[nm][0])[m].mean()), 3) for nm in ("control", "primary", "closing")}
            row["mean_minus_median"]["blend_mix"] = mean(A["mix"][:, 1] - A["mix"][:, 0], m)
            row["mean_minus_median"]["flat_this"] = mean(A["flat"][:, 1] - A["flat"][:, 0], m)
            row["mean_minus_median"]["actual_minus_control_median"] = round(float((y - V["control"][0])[m].mean()), 3)
            t["by_h"][lab] = row
        # the steps from the control to the primary, mean basis, weeks +2..+5, rows with every piece
        m = mp & (F["h"] >= 2) & ~np.isnan(A["flat"][:, 1]) & ~np.isnan(A["mix"][:, 1])
        d = lambda a_, b_: round(float((a_ - b_)[m].mean()), 3)      # noqa: E731
        t["steps_h2_5_mean_basis"] = {
            "n": int(m.sum()), "control_level": lev(V["control"][1], m), "primary_level": lev(V["primary"][1], m),
            "1_drop_the_30pct_own_model_share (blend_mix - control)": d(A["mix"][:, 1], V["control"][1]),
            "2_this_weeks_layers_on_the_same_two_rows (flat_this - blend_mix)": d(A["flat"][:, 1], A["mix"][:, 1]),
            "  of which on next week's row (0.5 x (P1 - N))": round(0.5 * float((A["P1"][:, 1] - A["N"][:, 1])[m & ~np.isnan(A["P1"][:, 1]) & ~np.isnan(A["N"][:, 1])].mean()), 3),
            "  of which on the neutral row (0.5 x (NT - neutral))": round(0.5 * float((A["NT"][:, 1] - A["neu"][:, 1])[m].mean()), 3),
            "3_each_weeks_own_game_estimated_line (primary - flat_this)": d(V["primary"][1], A["flat"][:, 1]),
            "  closing line instead (closing - flat_this)": d(V["closing"][1], A["flat"][:, 1]),
            "total (primary - control)": d(V["primary"][1], V["control"][1]),
            "same three steps, median basis": [d(A["mix"][:, 0], V["control"][0]), d(A["flat"][:, 0], A["mix"][:, 0]), d(V["primary"][0], A["flat"][:, 0])],
            "own_base_level (rows with one)": lev(A["own_base"][:, 1], m), "blend_mix_level": lev(A["mix"][:, 1], m),
            "share_of_rows_with_own_model_number": round(100 * float((~np.isnan(A["own_base"][:, 1]))[m].mean()), 1)}
        # the primary's level by the layer that fired, weeks +2..+5 and week +1
        lay = {}
        for lab, mh in (("h1", F["h"] == 1), ("h2-5", F["h"] >= 2)):
            m = mp & mh
            ln, tr, hi = A["lean"][:, 0], A["trig"][:, 0], A["hi"][:, 0]
            cuts = {"lean 0.30": m & (ln <= 0.3001), "lean 0.30-0.35": m & (ln > 0.3001) & (ln <= 0.35), "lean above 0.35": m & (ln > 0.35),
                    "lean 0": m & (ln == 0), "recency trigger fired": m & (tr != 0), "no trigger": m & (tr == 0),
                    "high-line lift": m & (hi != 0), "no lift": m & (hi == 0)}
            lay[lab] = {k: {"n": int(c.sum()), "primary": lev(V["primary"][1], c), "control": lev(V["control"][1], c),
                            "flat_this": lev(A["flat"][:, 1], c), "closing": lev(V["closing"][1], c),
                            "primary_minus_control": None if not c.any() else round(float((V["primary"][1] - V["control"][1])[c].mean()), 3)}
                        for k, c in cuts.items() if c.any()}
            lay[lab]["mean_lean"] = {"own_game": mean(ln, m), "next_week_row": mean(A["lean1"][:, 0], m), "neutral_row": mean(A["leanNT"][:, 0], m)}
        t["by_layer"] = lay
        # weather: the future rows (+2..+5) carry wind 0 and cold 0 (no forecast); week +1 rows carry the game's wind.
        # How much does this week's recipe move with wind? Week +1 rows, by that game's wind (own game - neutral game).
        m1 = mp & (F["h"] == 1) & ~np.isnan(WIND) & ~np.isnan(A["NT"][:, 1])
        if m1.any():
            D = A["P1"] - A["NT"]
            D0 = A["N"] - A["neu"]
            wb = {}
            for lab, c in (("wind 0 (dome or calm)", m1 & (WIND == 0)), ("wind 0-5", m1 & (WIND > 0) & (WIND <= 5)), ("wind 5-10", m1 & (WIND > 5) & (WIND <= 10)),
                           ("wind 10+", m1 & (WIND > 10)), ("all", m1)):
                wb[lab] = {"n": int(c.sum()), "this_recipe_own_minus_neutral": [mean(D[:, 1], c), mean(D[:, 0], c)],
                           "todays_recipe_own_minus_neutral": [mean(D0[:, 1], c), mean(D0[:, 0], c)],
                           "implied_points": mean(IMPL, c),
                           "level_this_recipe": lev(A["P1"][:, 1], c), "level_today": lev(A["N"][:, 1], c), "actual": round(float(y[c].mean()), 3)}
            d0, da = wb["wind 0 (dome or calm)"]["this_recipe_own_minus_neutral"][0], wb["all"]["this_recipe_own_minus_neutral"][0]
            t["wind"] = {"note": "[mean basis, median basis]; implied points differ between the bins, so this is an upper reading of the wind effect",
                         "mean_wind_plus1": mean(WIND, m1), "share_wind_0_plus1": round(100 * float((WIND[m1] == 0).mean()), 1),
                         "by_wind_of_the_plus1_game": wb,
                         "predicted_rise_of_a_wind_0_row_over_flat (D at wind 0 - 0.5 x D all)": None if d0 is None else round(d0 - 0.5 * da, 3)}
        # by the size of the player: level and the gap, weeks +2..+5
        m = mp & (F["h"] >= 2)
        t["by_player_size_h2_5"] = {}
        for lab, c in (("starters (top 24)", m & F["start"]), ("rest", m & ~F["start"]),
                       ("control under 5", m & (V["control"][1] < 5)), ("control 5-10", m & (V["control"][1] >= 5) & (V["control"][1] < 10)),
                       ("control 10+", m & (V["control"][1] >= 10))):
            t["by_player_size_h2_5"][lab] = {"n": int(c.sum()), "control": lev(V["control"][1], c), "blend_mix": lev(A["mix"][:, 1], c),
                                             "flat_this": lev(A["flat"][:, 1], c), "primary": lev(V["primary"][1], c),
                                             "own_base": lev(A["own_base"][:, 1], c)}
        out[pos] = t
    full = json.loads(OUT.read_text()) if OUT.exists() else {}
    if "row_inputs_plus1_vs_plus2" in full.get("wr_trace", {}):
        out["row_inputs_plus1_vs_plus2"] = full["wr_trace"]["row_inputs_plus1_vs_plus2"]
    full["wr_trace"] = out
    OUT.write_text(json.dumps(full, indent=1, default=float) + "\n")
    w = out["WR"]
    print(json.dumps(w["steps_h2_5_mean_basis"], indent=1))
    for lab, r in w["by_h"].items():
        print(lab, r["n"], "mean", r["mean"], "\n    median", r["median"], "\n    mean-median", r["mean_minus_median"])
    print(json.dumps(w["by_layer"], indent=0)[:5000])
    print(json.dumps(w["by_player_size_h2_5"]))
    for p in POS:
        print(p, "wind", json.dumps(out[p].get("wind")))
    for p in ("RB", "TE"):
        print(p, json.dumps(out[p]["steps_h2_5_mean_basis"]))


def rowdiff(pos="WR", origins=((2022, 5), (2022, 11), (2023, 8), (2024, 6), (2024, 12), (2025, 9))):
    """Descriptive: which inputs differ between the week +1 row (the old frame's next-week row, which does NOT run
    high) and the week +2 row (the frame's future row, which does), for the same player-origins. Store columns only
    (the champion's columns come from week w0's matrix row on both). Per column: how often each is empty, and the
    paired shift where both have a number, in SDs of the +1 value."""
    tree = Path(os.environ["BLEND_TREE"])
    acc = {}
    npairs = 0
    for s, w in origins:
        nx = S._gz(tree / ".cache" / "champcheck" / "later" / f"next_{s}_{w}.json.gz")["rows"][pos]
        fu = S._gz(FM19 / "rows" / f"fut_{s}_{w}.json.gz")["h"].get("2")
        if not fu:
            continue
        a = {r["pid"]: r for r in nx}
        for r2 in fu["est"][pos]:
            r1 = a.get(r2["pid"])
            if r1 is None:
                continue
            npairs += 1
            for c in set(r1) | set(r2):
                x, z = r1.get(c), r2.get(c)
                if isinstance(x, (str, bool)) or isinstance(z, (str, bool)):
                    continue
                acc.setdefault(c, []).append((nan_(x), nan_(z)))
    rows = []
    for c, xs in acc.items():
        m = np.array(xs, float)
        n1, n2 = np.isnan(m[:, 0]).mean(), np.isnan(m[:, 1]).mean()
        ok = ~np.isnan(m).any(1)
        sd = m[ok, 0].std() if ok.sum() > 20 else 0
        sh = float((m[ok, 1] - m[ok, 0]).mean() / sd) if sd else None
        ch = float((np.abs(m[ok, 1] - m[ok, 0]) > 1e-9).mean()) if ok.any() else None
        rows.append({"col": c, "empty_plus1": round(100 * float(n1), 1), "empty_plus2": round(100 * float(n2), 1),
                     "shift_sd": None if sh is None else round(sh, 3), "share_changed": None if ch is None else round(100 * ch, 1),
                     "mean_plus1": round(float(m[ok, 0].mean()), 4) if ok.any() else None, "mean_plus2": round(float(m[ok, 1].mean()), 4) if ok.any() else None})
    res = {"pos": pos, "origins": list(origins), "player_origins": npairs, "columns": len(rows),
           "columns_identical": sum(1 for r in rows if r["empty_plus1"] == r["empty_plus2"] and not r["share_changed"]),
           "empty_only_on_plus2": sorted([r for r in rows if r["empty_plus2"] - r["empty_plus1"] > 5], key=lambda r: r["empty_plus1"] - r["empty_plus2"])[:60],
           "empty_only_on_plus1": sorted([r for r in rows if r["empty_plus1"] - r["empty_plus2"] > 5], key=lambda r: r["empty_plus2"] - r["empty_plus1"])[:60],
           "largest_shifts": sorted([r for r in rows if r["shift_sd"] is not None and abs(r["shift_sd"]) >= 0.05], key=lambda r: -abs(r["shift_sd"]))[:60]}
    full = json.loads(OUT.read_text()) if OUT.exists() else {}
    full.setdefault("wr_trace", {})["row_inputs_plus1_vs_plus2"] = res
    OUT.write_text(json.dumps(full, indent=1, default=float) + "\n")
    print({k: v for k, v in res.items() if not isinstance(v, list) or k == "origins"})
    for k in ("empty_only_on_plus2", "empty_only_on_plus1", "largest_shifts"):
        print(k, len(res[k]))
        for r in res[k][:45]:
            print("  ", r["col"], r["empty_plus1"], r["empty_plus2"], r["shift_sd"], r["share_changed"], r["mean_plus1"], r["mean_plus2"])


def nan_(x):
    return float("nan") if x is None else float(x)


if __name__ == "__main__":
    {"run": lambda: run("--record" in sys.argv), "trace": trace, "rowdiff": rowdiff}[sys.argv[1]]()
