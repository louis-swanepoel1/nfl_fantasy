"""Next week's WR number on this week's model, re-scored on own_model FIELDS_VERSION 21 (offline research; numpy).
Nothing live reads this.

Idea next_week_only_wr_v21, primary this_week_recipe_at_plus1_wr_v21 (reports/registry/next_week_wr_on_20261226.jsonl,
registered in commit bc7d52b9 BEFORE any version-21 score). A confirmation of test A of reports/future_next_week.md
at WR only. Frame, control, candidate and losses are score_a.py's `evaluate` and score.py's `load`, imported and
unedited; this file only points them at version-21 WR values and applies the registered bar (b)
(protocol.season_guard: one season below z -2 is a guard, two block).

    VALUES   .cache/futurenext/v21mix: RB and TE linked from .cache/futurenext/v20mix (not judged; they complete the
             frame); WR = the stored entry with every number test A reads replaced by the version-21 one
             (.cache/futurenext/v21/fm_WR_<season>.json, scripts/dev/futurenext/wr_v21.py): `old` (what the control
             reads) = version-21 N / neutral / level, P["1"], this0, NT, RO, L_this, L_later and `own` (own_model's
             own later-week numbers behind the control's 0.30 share in weeks +2..+5). The stored P[2..5] / PC stay
             (never scored by test A: weeks +2..+5 are the control's) so that score.load keeps the same rows.
    LEVEL    the control's level (read only when next week's number is missing: his bye) is L_this at WR in every
             season: that is what the stored WR `old` holds on all 13,586 entries (score_a.build_mix's season rule,
             L_later to 2024, is the RB frame's and would not reproduce the stored WR control). `selfbuild` proves it:
             this file's build on the stored version-20 values gives the stored entries back exactly.
    ORDER    1. diagnostic wr_v20_stored_reproduces (stops on any difference), 2. the version-21 score, 3. the other
             two diagnostics.

    python scripts/dev/futurenext/score_a21.py run            # numbers only -> reports/next_week_wr_on.json
    python scripts/dev/futurenext/score_a21.py run --record   # also one registry result line per variant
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
sys.path.insert(0, str(HERE.parent))
import score_a as A  # noqa: E402

S, P, ROOT = A.S, A.P, A.ROOT
STORED = ROOT / ".cache" / "futuremodel"                 # the version-19 (= 20 at WR) frame values
V20MIX = ROOT / ".cache" / "futurenext" / "v20mix"       # the first run's frame: WR, TE stored + RB on version 20
V21 = ROOT / ".cache" / "futurenext" / "v21"             # wr_v21.py's version-21 WR values
V21MIX = ROOT / ".cache" / "futurenext" / "v21mix"
SELF = ROOT / ".cache" / "futurenext" / "v21mix_selfbuild"
OUT = ROOT / "reports" / "next_week_wr_on.json"
REG = P.REGISTRY_DIR / "next_week_wr_on_20261226.jsonl"
IDEA, PRIMARY = "next_week_only_wr_v21", "this_week_recipe_at_plus1_wr_v21"
V20_WANT = {"rows": 7943, "mae_pct": 0.344, "mae_z": 3.67, "close_pts": 0.994, "close_z": 2.51, "sum_pct": 0.216, "sum_z": 4.32}
SEASONS = A.SEASONS


def build(dst, wr_src, level="L_this"):
    """The frame's value folder with WR from `wr_src` (a folder of fm_WR_<season>.json), RB and TE linked from v20mix."""
    dst.mkdir(parents=True, exist_ok=True)
    for f in dst.glob("fm_*.json"):
        f.unlink()
    info = {"wr_entries": 0, "wr_no_new_entry": 0, "wr_extra_new_entries": 0, "level_fallback": 0, "own_lost": [], "own_gained": 0, "level": level}
    for f in sorted(V20MIX.glob("fm_*_*.json")):
        pos = f.name.split("_")[1]
        if pos != "WR":
            (dst / f.name).symlink_to(f.resolve())
            continue
        a, b = json.loads((STORED / f.name).read_text())["vals"], json.loads((wr_src / f.name).read_text())["vals"]
        info["wr_extra_new_entries"] += len(set(b) - set(a))
        out = {}
        for k, v in a.items():
            w = b.get(k)
            if w is None:
                info["wr_no_new_entry"] += 1
                continue
            lvl = w[level]
            if lvl is None or lvl[0] is None:
                lvl = v["old"]["L"]
                info["level_fallback"] += 1
            e = dict(v)
            e["old"] = dict(v["old"], N=w["N"], neu=w["neu"], L=[lvl[0], lvl[1]])
            for key in ("N", "neu", "L_this", "L_later", "this0", "NT", "RO", "own"):
                e[key] = w[key]
            p = dict(v["P"])
            if "1" in w["P"]:
                p["1"] = w["P"]["1"]
            else:
                p.pop("1", None)
            e["P"] = p
            if v.get("own") and not w.get("own"):
                info["own_lost"].append(k)
            if w.get("own") and not v.get("own"):
                info["own_gained"] += 1
            out[k] = e
        (dst / f.name).write_text(json.dumps({"vals": out}))
        info["wr_entries"] += len(out)
    return info


def selfbuild():
    """build() on the stored version-20 WR values must give the stored entries back, every field."""
    info = build(SELF, STORED)
    n = bad = 0
    for f in sorted(SELF.glob("fm_WR_*.json")):
        a, b = json.loads((STORED / f.name).read_text())["vals"], json.loads(f.read_text())["vals"]
        n += len(a)
        bad += sum(1 for k in a if a[k] != b.get(k)) + len(set(b) - set(a))
    for f in SELF.glob("fm_*.json"):
        f.unlink()
    SELF.rmdir()
    return {"entries": n, "entries_that_differ": bad, "level_fallback": info["level_fallback"]}


def frame(fm):
    F, V, counts = A.load(fm)
    return F, V, counts, S.sum_frame(F), S.pairs(F, V["control"][0])


def raw_weekly(F, V, m):
    """Loss 1's raw cells (untidied), for protocol.verdict / season_check / season_guard."""
    return S.cells(F["y"], V["control"][0], V["A:primary"][0], F["cl"], F, m & (F["h"] == 1), horizon=False)


def stats(d):
    d = np.abs(d)
    return {"n": int(len(d)), "mean_abs": round(float(d.mean()), 4), "p90_abs": round(float(np.quantile(d, .9)), 3), "max_abs": round(float(d.max()), 3),
            "share_0.05+": round(100 * float((d >= 0.05).mean()), 1), "share_0.5+": round(100 * float((d >= 0.5).mean()), 1)}


def seasons_of(e):
    return {"miss_size": {str(s): [c["pct"], c["z"], c["n"]] for s, c in e["weekly_plus1_median"]["seasons"].items()},
            "close_pairs": {str(s): c and [c["gain_pts"], c["z"], c["pairs"]] for s, c in e["pick_right_plus1"]["seasons"].items()},
            "five_week_sum": {str(s): [c["pct"], c["z"], c["n"]] for s, c in e["five_week_sum_mean"]["seasons"].items()}}


def run(record=False):
    out = {"registration": {"file": str(REG.relative_to(ROOT)), "idea": IDEA, "primary": PRIMARY, "commit": "bc7d52b9"},
           "rule": P.RULE, "version": 21}
    reg = P.Registry(REG)
    ent = reg.entry(IDEA, PRIMARY)
    assert ent and ent["primary"] and ent["result"] is None or not record, "the primary already has a result"

    # ---- 1. diagnostic wr_v20_stored_reproduces: the same code on the first run's frame -----------------------------
    F0, V0, c0, R0, Pr0 = frame(V20MIX)
    w0 = F0["pos"] == "WR"
    chk0 = A.control_check(F0, V0, R0, Pr0)
    e20 = A.evaluate(F0, V0, R0, Pr0, "A:primary", mask=w0, entry=None)
    l20 = A.line(e20)
    got = {k: l20[k] for k in V20_WANT}
    sb = selfbuild()
    rep = {"want": V20_WANT, "got": got, "exact": all(round(got[k], 3 if "pct" in k or "pts" in k else 2) == V20_WANT[k] for k in V20_WANT),
           "control_check": chk0, "build_on_stored_values": sb}
    out["wr_v20_stored_reproduces"] = rep
    print("v20 reproduces", json.dumps(rep))
    if not rep["exact"] or sb["entries_that_differ"]:
        OUT.write_text(json.dumps(out, indent=1, default=float) + "\n")
        raise SystemExit("STOP: the stored version-20 WR result does not reproduce")

    # ---- 2. the version-21 frame ------------------------------------------------------------------------------------
    info = build(V21MIX, V21)
    F, V, c1, R, Pr = frame(V21MIX)
    wr = F["pos"] == "WR"
    h1 = wr & (F["h"] == 1)
    same = len(F["y"]) == len(F0["y"]) and bool((F["po"] == F0["po"]).all() and (F["h"] == F0["h"]).all() and (F["y"] == F0["y"]).all())
    chk = A.control_check(F, V, R, Pr)                    # control exactly 0; weeks +2..+5 of the candidate = the control's
    nw = ~wr
    out["v21_frame"] = {"build": info, "frame": c1, "control_check": chk, "same_rows_as_v20_run": same,
                        "rows_v20": {"all": int(len(F0["y"])), "wr_plus1": int((w0 & (F0["h"] == 1)).sum()), "wr_all_weeks": int(w0.sum())},
                        "rows_v21": {"all": int(len(F["y"])), "wr_plus1": int(h1.sum()), "wr_all_weeks": int(wr.sum())},
                        "rows_lost": 0 if same else None, "rows_gained": 0 if same else None,
                        "rb_te_max_abs_diff_vs_v20_run": (float(max(np.abs(V[k][i] - V0[k][i])[nw].max() for k in ("control", "A:primary") for i in (0, 1))) if same else None),
                        "wr_candidate_weeks_2_to_5_equal_control": bool((V["A:primary"][0] == V["control"][0])[wr & (F["h"] > 1)].all()
                                                                        and (V["A:primary"][1] == V["control"][1])[wr & (F["h"] > 1)].all())}
    assert same, "the version-21 frame's rows differ from the first run's"
    assert int(h1.sum()) == V20_WANT["rows"]
    # the two player-origins that lose own_model's own number on version 21: their rows stay, the control reads
    # today's value there (score.values: no own number -> the 0.70 part alone)
    lost = set("WR|" + k for k in info["own_lost"])
    lm = np.isin(F["po"], sorted(lost)) if lost else np.zeros(len(F["y"]), bool)
    out["v21_frame"]["rows_of_origins_that_lose_own"] = {"player_origins": sorted(info["own_lost"]), "rows_plus1": int((lm & (F["h"] == 1)).sum()),
                                                         "rows_weeks_2_to_5": int((lm & (F["h"] > 1)).sum())}

    e21 = A.evaluate(F, V, R, Pr, "A:primary", mask=wr, entry=ent)
    wk = raw_weekly(F, V, wr)
    v = P.verdict(wk["seasons"], wk["starters"], A.SOUND, registry_entry=ent)
    sc = P.season_check(wk["seasons"])
    g = P.season_guard(sc)
    assert bool(v["adopt"]) == e21["bars"]["a_verdict_adopts"] and v["path"] == e21["bars"]["a_path"]
    bars = dict(e21["bars"])
    strict_b = bars["b"]
    reg_b = g["state"] != "blocked"
    own_remade = True            # reports/next_week_wr_on.md "Version-21 inputs" item 3: own_model's own numbers re-made on version 21
    d_ok = bool(bars["d"])
    if not own_remade:
        result = "NOT_CONFIRMED"
    elif bars["a"] and reg_b and bars["c"] and d_ok:
        result = "PASS_WITH_GUARD" if g["state"] == "guard" else "PASS"
    else:
        result = "FAIL"
    out["result"] = result
    out["guard"] = g["guard"]
    out["bars"] = {"a": bars["a"], "a_path": bars["a_path"], "a_verdict": v["verdict"], "a_registry": v["registry"],
                   "b_registered_season_guard": {"state": g["state"], "guard": g["guard"], "fails": g["fails"], "ok": reg_b},
                   "b_score_a_strict_any_season_blocks": {"ok": strict_b, "seasons_below_minus2": bars["b_seasons_below_minus2"]},
                   "c": bars["c"], "c_close_pairs_z": bars["c_close_pairs_z"],
                   "d": d_ok, "d_sum_pooled_z": bars["d_sum_pooled_z"], "d_sum_starters_z": bars["d_sum_starters_z"],
                   "d_own_numbers_remade_on_v21": own_remade, "score_a_result": bars["result"]}
    out["verdict"] = {**e21["verdict"], "verdict": v["verdict"], "season_guard": v["season_guard"], "guard": v["guard"],
                      "season_count_ok": v["season_count_ok"], "rule": v["rule"],
                      "pooled_equal_seasons": {k: v["pooled"].get(k) for k in ("gain", "se", "z", "pct")}}
    out["v21"] = {"line": A.line(e21), "seasons": seasons_of(e21), "detail": e21}
    out["v20"] = {"line": l20, "seasons": seasons_of(e20), "bars": e20["bars"], "verdict": e20["verdict"],
                  "starters": {"miss_size": e20["weekly_plus1_median"]["starters"], "close_pairs": e20["pick_right_plus1"]["starters"],
                               "five_week_sum": e20["five_week_sum_mean"]["starters"]},
                  "band": {"miss_size": e20["weekly_plus1_median"]["band"], "close_pairs": e20["pick_right_plus1"]["band"]},
                  "mean_basis_plus1": e20["weekly_plus1_mean"]["pooled"]}
    print("RESULT", result, "guard", g, "\nv21", json.dumps(A.line(e21)), "\nbars", json.dumps(out["bars"]), "\nverdict", json.dumps(out["verdict"], default=float))
    for tag, e in (("v20", e20), ("v21", e21)):
        print(tag, json.dumps(seasons_of(e)), "\n   starters", e["weekly_plus1_median"]["starters"], e["pick_right_plus1"]["starters"], e["five_week_sum_mean"]["starters"],
              "\n   band", e["weekly_plus1_median"]["band"], "\n   mean-basis +1", e["weekly_plus1_mean"]["pooled"])

    # ---- 3a. diagnostic wr_v21_minus_v20_moves ------------------------------------------------------------------------
    st = h1 & F["start"]
    sw = (V["A:primary"][0] - V["control"][0])
    sw0 = (V0["A:primary"][0] - V0["control"][0])
    po_first = np.unique(F["po"][wr], return_index=True)[1]
    s21, s20 = F["start"][wr][po_first], F0["start"][wr][po_first]
    moves = {"graded_rows": "the 7,943 graded WR week +1 rows (median basis, points)",
             "control_plus1": stats((V["control"][0] - V0["control"][0])[h1]), "candidate_plus1": stats((V["A:primary"][0] - V0["A:primary"][0])[h1]),
             "control_plus1_starters": stats((V["control"][0] - V0["control"][0])[st]), "candidate_plus1_starters": stats((V["A:primary"][0] - V0["A:primary"][0])[st]),
             "control_weeks_2_to_5_mean_basis": stats((V["control"][1] - V0["control"][1])[wr & (F["h"] > 1)]),
             "starter_flags": {"player_origins": int(len(po_first)), "starters_v21": int(s21.sum()), "starters_v20": int(s20.sum()),
                               "changed": int((s21 != s20).sum()), "rows_plus1_changed": int((F["start"] != F0["start"])[h1].sum())},
             "switch_moves_v21": {"share_0.5+": round(100 * float((np.abs(sw[h1]) >= 0.5).mean()), 1), "share_2+": round(100 * float((np.abs(sw[h1]) >= 2).mean()), 1),
                                  "median_abs": round(float(np.median(np.abs(sw[h1]))), 2), "p90_abs": round(float(np.quantile(np.abs(sw[h1]), .9)), 2),
                                  "mean": round(float(sw[h1].mean()), 3), "starters_share_0.5+": round(100 * float((np.abs(sw[st]) >= 0.5).mean()), 1)},
             "switch_moves_v20": {"share_0.5+": round(100 * float((np.abs(sw0[h1]) >= 0.5).mean()), 1), "mean": round(float(sw0[h1].mean()), 3)},
             "close_pairs": {"v21": int((Pr["pos"] == "WR").sum() and ((Pr["pos"] == "WR") & (Pr["hb"] == "h1")).sum()),
                             "v20": int(((Pr0["pos"] == "WR") & (Pr0["hb"] == "h1")).sum())},
             "bias_plus1_v21": {nm: {"median": round(float((V[nm][0] - F["y"])[h1].mean()), 3), "mean": round(float((V[nm][1] - F["y"])[h1].mean()), 3)} for nm in ("control", "A:primary")},
             "bias_plus1_v20": {nm: {"median": round(float((V0[nm][0] - F0["y"])[h1].mean()), 3), "mean": round(float((V0[nm][1] - F0["y"])[h1].mean()), 3)} for nm in ("control", "A:primary")},
             "mae_control_plus1": {"v21": round(float(np.abs(V["control"][0] - F["y"])[h1].mean()), 4), "v20": round(float(np.abs(V0["control"][0] - F0["y"])[h1].mean()), 4)},
             "mae_candidate_plus1": {"v21": round(float(np.abs(V["A:primary"][0] - F["y"])[h1].mean()), 4), "v20": round(float(np.abs(V0["A:primary"][0] - F0["y"])[h1].mean()), 4)}}
    out["wr_v21_minus_v20_moves"] = moves
    print("moves", json.dumps(moves))

    # ---- 3b. diagnostic wr_v21_on_lean_base ---------------------------------------------------------------------------
    lean = A.evaluate(F, V, R, Pr, "A:primary@lean", ctrl="lean_held", mask=wr, rule=False)
    lean0 = A.evaluate(F0, V0, R0, Pr0, "A:primary@lean", ctrl="lean_held", mask=w0, rule=False)
    ld = {"note": "at week +1 the held lean and today's control are the same number and the lean never touches the mean basis, so the three registered "
                  "losses are identical by construction; the five-week sum on the median basis is the one number that reads the base",
          "max_abs_diff_of_week_plus1_numbers": float(np.abs(V["lean_held"][0] - V["control"][0])[h1].max()),
          "v21": {**A.line(lean), "five_week_sum_median_on_lean_base": lean["five_week_sum_median"], "five_week_sum_median_on_todays_base": e21["five_week_sum_median"]},
          "v20": {**A.line(lean0), "five_week_sum_median_on_lean_base": lean0["five_week_sum_median"], "five_week_sum_median_on_todays_base": e20["five_week_sum_median"]}}
    out["wr_v21_on_lean_base"] = ld
    print("lean", json.dumps(ld))

    # ---- sensitivity (not registered, decides nothing): the control's level read as score_a.build_mix reads RB's ------
    build(SELF, V21, level="L_later")
    Fs, Vs, _, Rs, Prs = frame(SELF)
    es = A.evaluate(Fs, Vs, Rs, Prs, "A:primary", mask=Fs["pos"] == "WR", entry=None)
    out["sensitivity_level_L_later"] = {"note": "not registered, decides nothing: the control's bye-week level read from L_later instead of L_this",
                                        "line": A.line(es), "bars": es["bars"]}
    for f in SELF.glob("fm_*.json"):
        f.unlink()
    SELF.rmdir()
    print("sensitivity L_later", json.dumps(out["sensitivity_level_L_later"]["line"]))

    OUT.write_text(json.dumps(out, indent=1, default=float) + "\n")
    if record:
        slim = {"summary": None, "report": "reports/next_week_wr_on.md", "result": result, "guard": g["guard"], "version": 21, "rows_plus1": int(h1.sum()),
                "same_rows_as_v20": same, "plus1": A.line(e21), "seasons": seasons_of(e21), "bars": out["bars"], "verdict": out["verdict"],
                "starters": {"miss_size": e21["weekly_plus1_median"]["starters"], "close_pairs": e21["pick_right_plus1"]["starters"],
                             "five_week_sum": e21["five_week_sum_mean"]["starters"]},
                "v20_beside": l20, "control_check": chk}
        ln = A.line(e21)
        slim["summary"] = (f"{result}: WR on version 21, {ln['rows']} rows, miss size {ln['mae_pct']:+.3f}% (z {ln['mae_z']}), close pairs {ln['close_pts']:+.3f} pts "
                           f"(z {ln['close_z']}), five-week sum {ln['sum_pct']:+.3f}% (z {ln['sum_z']}), starters z {ln['starters_z']}; path {bars['a_path']}; "
                           f"season guard {g['state']}; v20 was {l20['mae_pct']:+.3f}% (z {l20['mae_z']})")
        reg.record(IDEA, PRIMARY, slim)
        reg.record(IDEA, "wr_v20_stored_reproduces", {"summary": f"exact: {got['rows']} rows, miss size {got['mae_pct']:+.3f}% (z {got['mae_z']}), close pairs "
                                                                 f"{got['close_pts']:+.3f} (z {got['close_z']}), sum {got['sum_pct']:+.3f}% (z {got['sum_z']}); build on stored "
                                                                 f"values: {sb['entries_that_differ']} of {sb['entries']} entries differ", **rep})
        m = moves
        reg.record(IDEA, "wr_v21_minus_v20_moves", {"summary": f"control +1 moved mean {m['control_plus1']['mean_abs']}, p90 {m['control_plus1']['p90_abs']}, max {m['control_plus1']['max_abs']} "
                                                               f"({m['control_plus1']['share_0.05+']}% by 0.05+); candidate mean {m['candidate_plus1']['mean_abs']}, p90 {m['candidate_plus1']['p90_abs']}, "
                                                               f"max {m['candidate_plus1']['max_abs']} ({m['candidate_plus1']['share_0.05+']}%); starter flags changed {m['starter_flags']['changed']} of "
                                                               f"{m['starter_flags']['player_origins']} player-origins; the switch moves {m['switch_moves_v21']['share_0.5+']}% of v21 next-week numbers by 0.5+", **m})
        reg.record(IDEA, "wr_v21_on_lean_base", {"summary": f"five-week sum, median basis: {ld['v21']['five_week_sum_median_on_lean_base']['pct']:+.3f}% (z {ld['v21']['five_week_sum_median_on_lean_base']['z']}) "
                                                            f"on the lean base, {ld['v21']['five_week_sum_median_on_todays_base']['pct']:+.3f}% (z {ld['v21']['five_week_sum_median_on_todays_base']['z']}) on today's; "
                                                            "the three registered losses are identical by construction", **ld})
        print("recorded 4 result lines in", REG)
    return out


if __name__ == "__main__":
    {"run": lambda: run("--record" in sys.argv)}[sys.argv[1]]()
