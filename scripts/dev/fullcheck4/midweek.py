"""Full check after 4 graded weeks, the TE blend's midweek-builds leg (te_blend_midweek_refit).

    python scripts/dev/fullcheck4/midweek.py register     # the registry line, before any score
    LEDGER_DIR=<copy of the ledger branch> python scripts/dev/fullcheck4/midweek.py score

The fresh checker's gap 1: te_blend_midweek had no rolling-origin result because its spec said "do not refit".
This variant is the same test as reports/foundation_wirein.md "Midweek (Wednesday) ranks, TE"
(scripts/dev/bakeoff/wirein.py midweek), rebuilt on this check's frame: the rank member R3m (points on the weekly
rank alone: a LAD line on the log rank's spline, harness.r3_basis, lam 3.0) is refitted each week on the fresh
rank columns from the rows before it, then scored on the ranks a Wednesday build reads (the latest scrape dated
strictly before min(game date, the Wednesday before the week's first Sunday)). The other members (champion, L2,
M1) and E6 are the walk-forward series of the training job's store (origin/blend-train, read only). Deterministic
(a linear LAD fit; no trees or boosted models): no seeds. Research only: nothing live reads this file.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rolling as R  # noqa: E402  (sets calibrate.LAST_WEEK to 16 in this process only)

BK = R.SCRIPTS / "dev" / "bakeoff"
sys.path.append(str(BK))
sys.path.append(str(BK / "ranks"))

VAR = "te_blend_midweek_refit"
OUT = R.ROOT / "reports" / "full_check_2026_wk16_midweek.json"
EXACT = 0.01      # points: the refit "reproduces" the stored member when no row differs by more
SPEC = (
    "DIAGNOSTIC (never the verdict of the primary; added by the PM review to close the fresh checker's gap 1: "
    "te_blend_midweek's spec forbade a refit, so the TE blend's 'midweek builds' leg had no rolling-origin result). "
    "The TE blend on a Wednesday build, as reports/foundation_wirein.md 'Midweek (Wednesday) ranks, TE' "
    "(scripts/dev/bakeoff/wirein.py midweek): the rank member R3m (LAD on harness.r3_basis of the weekly rank, lam "
    "3.0, ramp weights) refitted each week on the FRESH rank columns of the graded TE rows before it and scored on "
    "the ranks a Wednesday build reads (feats.row_features with the date min(game date, Wednesday before the week's "
    "first Sunday); the packed history plus the ledger's scrapes). R3_wed = (champion + L2 + M1 + R3m_wed) / 4 from "
    "the store's walk-forward series (origin/blend-train, read only); Wednesday ship = R3_wed + the fresh R3's "
    "walk-forward median shift where a Wednesday rank exists, else E6 + its shift; no lean, high-line lift or "
    "triggered recency (recipe and shift only, as wirein). R3m_wed: the refit's own number if the control (refit "
    "on fresh ranks against the stored R3m, graded frame rows) is within 0.01 on every row; otherwise the stored "
    "R3m plus the refit's Wednesday-minus-fresh difference, and the control's size is reported. ARM a = the store's "
    "champion series (the rank-free own_model, te_blend_all's arm a); arm b = the Wednesday ship; + = the blend "
    "better. Same graded TE rows as te_blend_all, rolling origin 2021-26 through 2026 Week 16, paired MAE against "
    "actual fantasy points, SEs clustered by team-game, seasons equal. Also reported, none of them the word: "
    "Wednesday ship vs E6+shift (does the stale rank still earn its place), vs the fresh ship (the cost of "
    "staleness), top 12 and 24 a week by the champion's number, QB-change rows, pick-right on close pairs, 2026 "
    "Weeks 13-16 beside 2021-25. WORD (sound path, fixed now): HOLDS = pooled z >= -1 vs the champion and top 12 "
    "and QB-change z >= -1 and no season z < -2; WEAKENED = pooled or one of those views in [-2, -1), or exactly "
    "one season z < -2; REVERSED = pooled z < -2 or two or more seasons z < -2. Deterministic linear fit: no seeds. "
    "Adoption reference: Wednesday ship vs champion +1.30% (z 4.5), vs E6+s +0.37% (z 2.2), vs fresh -0.51% (z -3.4)."
)


def register():
    reg = R.P.Registry(R.REG)
    if reg.entry(R.IDEA, VAR) is None:
        reg.register(R.IDEA, VAR, SPEC, primary=False)
        print("registered", VAR)
    else:
        print("already registered", VAR)


def game_days():
    """(season, week, team) -> game date, and (season, week) -> the Wednesday before the week's first Sunday."""
    day, dates = {}, {}
    with (R.CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g.get("game_type") != "REG" or not g.get("gameday") or int(g["season"]) < 2020:
                continue
            k = (int(g["season"]), int(g["week"]))
            for t in (g["home_team"], g["away_team"]):
                day[k + (t,)] = g["gameday"]
            dates.setdefault(k, []).append(dt.date.fromisoformat(g["gameday"]))
    wed = {}
    for k, ds in dates.items():
        ds = sorted(ds)
        sun = next((d for d in ds if d.weekday() == 6), ds[0])
        wed[k] = (sun - dt.timedelta(days=4)).isoformat()
    return day, wed


def score():
    import data as BD
    import engines as EN
    import feats as F
    import harness as H
    import train_blend as TB
    reg = R.P.Registry(R.REG)
    assert reg.entry(R.IDEA, VAR) is not None, "register first"
    rows, meta = R.rebuilt_rows()
    D = R.C.Data(rows, R.C.opponents())
    ids = R.E.sleeper_to_gsis()
    keyof = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "") or r.get("sleeper_id") or r.get("name")   # noqa: E731
    wf, exp, run, head = R.store()
    Fr, info = R.te_frame(D, keyof, wf)
    S = wf["series"]
    n = D.n
    te = D.pos == "TE"
    ok = Fr["ok"]
    y = D.actual
    key = [keyof(r) for r in D.rows]
    arr = {k: np.full(n, np.nan) for k in ("champ", "E6", "R3", "R3m", "L2", "M1")}
    for i in np.where(te)[0]:
        k = f"{int(D.season[i])}|{int(D.week[i])}|{key[i]}"
        for name in arr:
            v = S[name].get(k)
            if v is not None:
                arr[name][i] = v
    # rank columns, fresh and as a Wednesday build reads them
    led = os.environ.get("LEDGER_DIR")
    src = F.source(ledger_dir=Path(led) if led else None)
    day, wed = game_days()
    cols = F.columns("TE")
    Rf = np.full((n, len(cols)), np.nan)
    Rm = np.full((n, len(cols)), np.nan)
    no_day = 0
    for i in np.where(te)[0]:
        r = D.rows[i]
        k = (int(D.season[i]), int(D.week[i]))
        gd = day.get(k + (r.get("team"),))
        if not gd or k not in wed:
            no_day += 1
            continue
        g = float(r.get("om_g") or 0.0)
        for A, before in ((Rf, gd), (Rm, min(gd, wed[k]))):
            f = F.row_features(src, str(key[i]), "TE", k[0], before, g)
            A[i] = [np.nan if f.get(c) is None else f[c] for c in cols]
    Xf, Xs = H.r3_basis(Rf, cols, "TE", False), H.r3_basis(Rm, cols, "TE", False)
    hf, hs = te & ~np.isnan(Xf[:, 0]), te & ~np.isnan(Xs[:, 0])
    graded = D.graded & te
    rm_f, rm_w = np.full(n, np.nan), np.full(n, np.nan)
    fits = 0
    for s in R.E.TARGETS:
        for w in sorted(set(D.week[graded & (D.season == s)].tolist())):
            tst = graded & (D.season == s) & (D.week == w)
            tr = graded & hf & ((D.season < s) | ((D.season == s) & (D.week < w)))
            if tr.sum() < 50:
                continue
            wt = EN.norm_w(BD.ramp_weights(D.season[tr], D.week[tr], s))
            Pp = EN.Prep(Xf[tr], wt)
            m = EN.lad(Pp.Z, y[tr], wt, [3.0], EN.ridge(Pp.Z, y[tr], wt, [12.0]))[0]
            fits += 1
            for X, has, out in ((Xf, hf, rm_f), (Xs, hs, rm_w)):
                kk = tst & has
                if kk.any():
                    out[kk] = np.maximum(EN.lin(m, Pp.apply(X[kk])), 0.0)
    both = ok & ~np.isnan(rm_f) & ~np.isnan(arr["R3m"])
    cd = np.abs(rm_f - arr["R3m"])[both]
    exact = bool(len(cd) and float(cd.max()) <= EXACT)
    delta = rm_w - rm_f
    used = rm_w if exact else np.where(~np.isnan(arr["R3m"]) & ~np.isnan(delta), arr["R3m"] + delta, rm_w)
    used = np.maximum(used, 0.0)
    r3_w = (arr["champ"] + arr["L2"] + arr["M1"] + used) / 4.0
    r3_ctrl = (arr["champ"] + arr["L2"] + arr["M1"] + arr["R3m"]) / 4.0
    r3d = np.abs(r3_ctrl - arr["R3"])[ok & ~np.isnan(r3_ctrl) & ~np.isnan(arr["R3"])]
    # walk-forward median shifts, as rolling.te_frame
    order = D.season * 100 + D.week
    c3, c6 = np.zeros(n), np.zeros(n)
    for o in np.unique(order[ok]):
        wk, past = ok & (order == o), ok & (order < o)
        k3, k6 = past & ~np.isnan(arr["R3"]), past & ~np.isnan(arr["E6"])
        if k3.sum() > TB.SHIFT_MIN:
            c3[wk] = float(np.median((y - arr["R3"])[k3]))
        if k6.sum() > TB.SHIFT_MIN:
            c6[wk] = float(np.median((y - arr["E6"])[k6]))
    fresh_simple = np.where(ok, np.maximum(np.where(Fr["ranked"], arr["R3"] + c3, arr["E6"] + c6), 0.0), np.nan)
    sd = np.abs(fresh_simple - Fr["simple"])[ok]
    has_w = ok & ~np.isnan(r3_w)
    ship = np.where(ok, np.maximum(np.where(has_w, r3_w + c3, arr["E6"] + c6), 0.0), np.nan)
    e6s = np.where(ok, np.maximum(arr["E6"] + c6, 0.0), np.nan)
    mask = te & ok
    ev_all = [R.V.events(r) for r in D.rows]
    ev = {k: np.array([e[k] for e in ev_all]) for k in R.V.EVENTS}

    def items(a, b):
        def fn():
            return [{"key": key[i], "name": D.rows[i].get("name"), "season": int(D.season[i]), "week": int(D.week[i]),
                     "actual": float(y[i]), "a": float(a[i]), "b": float(b[i])} for i in np.where(ok)[0]]
        return fn

    full = R.full_score(D, Fr["champ"], ship, mask, ev, items(Fr["champ"], ship), "TE", tops=(12, 24),
                        sound_reason=R.TE_REASON, top_num=Fr["champ"])
    tz = {"top12": full["top"]["top12"]["pooled"]["z"], "qb_change": full["events"]["qb_change"].get("z")}
    word = R.sound_word(full["pooled"]["z"], tz, full["season_check_clearly_worse"])

    def brief(a, b, m):
        t = R.season_table(D, a, b, m)
        t.pop("_raw")
        return {"pooled": t["pooled"], "season_z": {Y: d["z"] for Y, d in t["seasons"].items()},
                "season_pct": {Y: d["pct"] for Y, d in t["seasons"].items()},
                "pick_right": R.pick_right(D, a, b, m & ~np.isnan(a))}

    late = mask & np.isin(D.week, R.LATE)
    other = {"wednesday_ship_vs_E6_shift": brief(e6s, ship, mask),
             "wednesday_ship_vs_fresh_ship": brief(Fr["simple"], ship, mask),
             "fresh_ship_vs_champion_same_rows": brief(Fr["champ"], Fr["simple"], mask),
             "top12_vs_E6_shift": brief(e6s, ship, R.top_mask(D, Fr["champ"], mask, 12)),
             "weeks_13_16_vs_champion": brief(Fr["champ"], ship, late)}
    res = {"variant": VAR, "store_commit": head[0][:8], "seeds": "none (linear LAD refit, deterministic)",
           "weekly_fits": fits, "te_rows_without_a_game_date": no_day, "ledger_scrapes_read": bool(led),
           "rank_sources": list(getattr(src, "sources", []))[-8:],
           "controls": {"refit_on_fresh_vs_stored_R3m": {"rows": int(both.sum()), "max": round(float(cd.max()), 4) if len(cd) else None,
                                                          "mean_abs": round(float(cd.mean()), 4) if len(cd) else None,
                                                          "share_within_0.05": round(float((cd <= 0.05).mean()), 4) if len(cd) else None,
                                                          "exact": exact},
                        "R3_rebuilt_from_members_vs_stored_max": round(float(r3d.max()), 5) if len(r3d) else None,
                        "fresh_ship_rebuilt_vs_te_frame_simple_max": round(float(sd.max()), 5),
                        "member_used": "the refit's own Wednesday number" if exact else
                                       "stored R3m + (refit on Wednesday ranks - refit on fresh ranks)",
                        "frame_rows_ranked_fresh_by_store": int((ok & Fr["ranked"]).sum()),
                        "frame_rows_ranked_fresh_by_my_columns": int((ok & hf).sum())},
           "ranked_share": {"wednesday": round(float(has_w[ok].mean()), 4), "fresh": round(float(Fr["ranked"][ok].mean()), 4)},
           "wednesday_vs_fresh_member_mean_abs_change": round(float(np.nanmean(np.abs(delta[ok]))), 4),
           "vs_champion": {k: full[k] for k in ("pooled", "seasons", "seasons_won", "season_check_clearly_worse", "still_holds",
                                                "pick_right", "weeks_13_16") if k in full},
           "top12": full["top"]["top12"]["pooled"], "top24": full["top"]["top24"]["pooled"],
           "qb_change": full["events"]["qb_change"], "registered_targeted_z": tz, "verdict_word": word, "other": other}
    res = R.E._clean(res)
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True))
    reg.record(R.IDEA, VAR, {"file": str(OUT.relative_to(R.ROOT)), "pooled": res["vs_champion"]["pooled"],
                             "seasons": {Y: {"pct": d["pct"], "z": d["z"], "n": d["n"]} for Y, d in res["vs_champion"]["seasons"].items()},
                             "seasons_won": res["vs_champion"].get("seasons_won"), "still_holds": res["vs_champion"].get("still_holds"),
                             "season_check_clearly_worse": res["vs_champion"].get("season_check_clearly_worse"),
                             "registered_targeted_z": res["registered_targeted_z"], "verdict_word": word,
                             "controls": res["controls"], "ranked_share": res["ranked_share"],
                             "vs_E6_shift": res["other"]["wednesday_ship_vs_E6_shift"]["pooled"],
                             "vs_fresh_ship": res["other"]["wednesday_ship_vs_fresh_ship"]["pooled"],
                             "top12": res["top12"], "top24": res["top24"], "pick_right": res["vs_champion"].get("pick_right"),
                             "seeds": "none (linear LAD refit, deterministic)"})
    print(json.dumps({k: res[k] for k in ("controls", "ranked_share", "verdict_word", "registered_targeted_z", "top12", "top24",
                                           "qb_change", "wednesday_vs_fresh_member_mean_abs_change", "weekly_fits",
                                           "te_rows_without_a_game_date", "rank_sources")}, indent=1))
    v = res["vs_champion"]
    print("VS CHAMPION", v["pooled"], "won", v.get("seasons_won"), "still_holds", v.get("still_holds"),
          {Y: (d["pct"], d["z"]) for Y, d in v["seasons"].items()})
    print("pick_right", v.get("pick_right"))
    print("wk13-16", json.dumps(v.get("weeks_13_16"))[:600])
    for k2, o in other.items():
        print(k2, o["pooled"], o["season_z"])


if __name__ == "__main__":
    {"register": register, "score": score}[sys.argv[1]]()
