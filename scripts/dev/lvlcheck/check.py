#!/usr/bin/env python3
"""Full check of WR's median shift by level (blend_model.LEVEL_SHIFT_POS; offline research, numpy).
reports/level_shift_full_check.md; registry reports/registry/level_shift_full_check.jsonl.

    check.py register                      # the registrations, before any score
    check.py score FRAME_DIR [--record]    # FRAME_DIR/cuts_WR.npz from `scripts/dev/stage6/cuts.py frame WR ...`
    check.py reconcile FRAME_DIR WF...     # the same comparison on older walk-forward files (label=path.json.gz)
    check.py replay WEEK                   # the saved build state of 2026 WEEK, WR rows with the switch on and off

a = the constant shift (the switch off), b = the level table (the switch on, today). + = the table is better.
The served number is Stage 6's frame (blend_model.from_members' order: recipe + shift -> lean -> triggered recency).
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS / "dev" / "stage6"), str(SCRIPTS)]

import cuts as C  # noqa: E402  (Stage 6's frame and serving path; it sets the bake-off paths)
import blend_model as BM  # noqa: E402
import protocol as P  # noqa: E402
import lean as L3  # noqa: E402
import own_views as OV  # noqa: E402
import pairwise as PW  # noqa: E402

REG = ROOT / "reports" / "registry" / "level_shift_full_check.jsonl"
IDEA = "level_shift_full_check"
SOUND = ("the median miss changes with the level of the number: one constant leaves the top of the board a little "
         "low and the bottom a little high")
SPECS = {
    "table_vs_constant": (True,
        "PRIMARY. Full check of blend_model.LEVEL_SHIFT_POS = ('WR',) (on since 16 Dec 2026). Served WR MAE, this "
        "week's number as blend_model.from_members orders it, with the walk-forward level table "
        "(train_blend.shift_table, edges 0/4/7/10/13, 200+ rows a band, slope guard) against the walk-forward "
        "constant (train_blend.shift_const) it replaced. Rolling origin 2021-26 on today's FIELDS_VERSION 18 "
        "walk-forward file (.cache/blend/wf/WR.json.gz, md5 88a6feee), identical graded rows, paired SEs clustered "
        "by team-game, seasons at equal weight; the control (the table against itself) scores exactly 0. Targeted "
        "rows: each week's top 24 WR by the constant-served number (the adoption's targeted rows). Verdict: "
        "protocol.verdict and the owner's rule for layers he ordered (on unless pooled or targeted-rows z < -2)."),
    "views": (False,
        "Secondary views of the primary, never adopted alone: 2026; top 12/24/36; served under 4; rank-served and "
        "not; weeks 2-4; rows by kickoff day (Thursday, Saturday, Sunday, Monday); event subsets "
        "(own_views.events: QB change, teammate out, returner, new team; lean and triggered-recency rows); the "
        "player-season view (own_views.player_season_view); the share scoring above the number."),
    "pick_right": (False,
        "Secondary: pick-right (scripts/pairwise.py): pairs of each week's top 24 and top 36 and the top-36 close "
        "calls, constant -> table, pooled and 2026."),
    "reconcile": (False,
        "Diagnostic: the adoption's own script (scripts/dev/mccgap) and this scorer re-run on the walk-forward "
        "files in git history (0565752 the adoption's, fcadcb8 rank member on om_ret, 7b64861 FIELDS_VERSION 17, "
        "today's 18), and today's numbers shifted by a table learned on the adoption file's series (a stale table)."),
    "own_rows_table": (False,
        "Diagnostic: each recipe's table learned only on earlier rows that recipe served (rank-served rows for R3, "
        "the rest for E4) instead of every earlier row of the series."),
    "top_only": (False, "Diagnostic: the table only where it raises the number (max(table, constant))."),
    "replay": (False, "Diagnostic: the latest saved build state's WR rows scored with the switch on and off."),
}


def register():
    reg = P.Registry(REG)
    for v, (prim, spec) in SPECS.items():
        if reg.entry(IDEA, v) is None:
            reg.register(IDEA, v, spec + (" Sound reason: " + SOUND + "." if prim else ""), primary=prim)
    print(P.registry_table(REG))


# ------------------------------------------------------------------------------------------------------- frame
def load(d):
    z = np.load(Path(d) / "cuts_WR.npz", allow_pickle=False)
    return {k: z[k] for k in z.files}


def clusters(F):
    return np.array([f"{s}-{w}-{t}" for s, w, t in zip(F["season"], F["week"], F["team"])])


def serve(F, shift):
    G = dict(F)
    G["shift_x"] = shift
    return C.served(G, "WR", ls="x")


def top_mask(F, num, n):
    return C.top_mask({"WR": F}, "WR", num, n)


def weekdays(F):
    day = {}
    with (ROOT / ".cache" / "games.csv").open() as fh:
        for r in csv.DictReader(fh):
            if r["game_type"] == "REG" and int(r["season"]) >= 2021:
                for t in (r["home_team"], r["away_team"]):
                    day[(int(r["season"]), int(r["week"]), t)] = r["weekday"]
    alias = {"LA": "LA", "LAR": "LA", "OAK": "LV", "SD": "LAC", "STL": "LA"}
    return np.array([day.get((int(s), int(w), t)) or day.get((int(s), int(w), alias.get(t, t))) or "?"
                     for s, w, t in zip(F["season"], F["week"], F["team"])])


def event_cols(F, mat, wf):
    """own_views.events' columns from the matrix, in the frame's row order."""
    import importlib.util
    import train_blend as TB
    sp = importlib.util.spec_from_file_location("trigrec_score", SCRIPTS / "dev" / "trigrec" / "score.py")
    TR = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(TR)
    I = TB.Inputs("WR", Path(mat), Path(wf))
    M = I.M
    key = {(int(s), int(w), str(p)): i for i, (s, w, p) in enumerate(zip(M.season, M.week, M.pid))}
    ix = np.array([key[(int(s), int(w), str(p))] for s, w, p in zip(F["season"], F["week"], F["pid"])])
    out = {}
    for c in ("om_newqb", "om_qchg", "qb_good_delta", "om_mate_out", "om_back", "om_newteam"):
        v = TR.colv(M, c)
        out[c] = None if v is None else v[ix]
    # the export's table for the latest week must be the one the scorer learns (same recipe, earlier rows only)
    s, w = int(M.season[M.graded].max()), None
    return out, I, TB


def own_rows_shift(F):
    """Diagnostic: the table learned on the rows the recipe served (walk-forward), else the constant."""
    sw = F["season"] * 100 + F["week"]
    out = F["const"].copy()
    for q in np.unique(sw):
        for sel in (F["ranked"], ~F["ranked"]):
            tr, te = (sw < q) & sel, (sw == q) & sel
            if tr.sum() <= 300 or not te.any():
                continue
            t = BM.level_shift_table(F["u"][tr].tolist(), F["y"][tr].tolist())
            if t:
                xs, ss = zip(*t)
                out[te] = np.interp(F["u"][te], xs, ss)
    return out


def cell(c):
    return L3.cell(c)


def y26(c):
    return C.y26(c) if c else "n/a"


def above(F, num, m):
    d = (F["y"] - num)[m]
    return f"{100 * float((d > 0).mean()):.1f}% (median miss {float(np.median(d)):+.2f})"


def score(frame_dir, record=False, mat=".cache/blend/mat", wf=".cache/blend/wf"):
    F = load(frame_dir)
    reg = P.Registry(REG)
    assert reg.entry(IDEA, "table_vs_constant") is not None, "register first"
    y, season, cl = F["y"], F["season"], clusters(F)
    a, b = C.served(F, "WR", ls="const"), C.served(F, "WR", ls="today")
    assert float(np.max(np.abs(b - F["ref"]))) < 1e-9, "the table-served number is not blend_model's own"
    cmp = lambda x, m=None, base=a: L3.compare(y, base, x, season, cl, m)  # noqa: E731
    ctl = cmp(b, None, b)
    assert ctl["gain"] == 0.0
    res = {}
    print("## Primary\n")
    c = cmp(b)
    t24 = top_mask(F, a, 24)
    t = cmp(b, t24)
    v = P.verdict(c["per"], subset=C.tosub(t), sound=SOUND, registry_entry=reg.entry(IDEA, "table_vs_constant"))
    off = L3.compare(y, b, a, season, cl)
    off24 = L3.compare(y, b, a, season, cl, t24)
    v_off = P.verdict(off["per"], subset=C.tosub(off24), sound=None)
    print(f"- rows {len(y)}; served MAE constant {np.abs(a - y).mean():.4f}, table {np.abs(b - y).mean():.4f}; "
          f"rows moved {int((np.abs(a - b) > 1e-12).sum())}, mean |move| {np.abs(a - b).mean():.3f}, "
          f"top 24 mean move {(b - a)[t24].mean():+.3f}, largest {(b - a).max():+.2f} / {(b - a).min():+.2f}")
    print(f"- control (the table against itself): {ctl['gain']:.1f}")
    print(f"- table against the constant, all WRs: {cell(c)}; seasons 2021..2026 %: {L3.seas(c)}; "
          f"2026 {y26(c)}; per-season z: " + " ".join(f"{c['per'][s]['z']:+.1f}" for s in L3.SEASONS))
    print(f"- targeted rows (top 24 by the constant-served number): {cell(t)}; seasons {L3.seas(t)}; 2026 {y26(t)}")
    print(f"- protocol.verdict (the table as the change): adopt {v['adopt']}, path {v['path']}, wins or ties "
          f"{v['wins_or_ties']}; 2-SE: {v['two_se']}; small win: {v['small_win']}; sound: {v['reasons']}")
    print(f"- protocol.verdict (switching it off as the change, constant against table): adopt {v_off['adopt']}, "
          f"path {v_off['path']}, wins or ties {v_off['wins_or_ties']}; pooled {cell(off)}; small win: "
          f"{v_off['small_win']}; expected realised {v_off.get('expected_realised')}")
    rule = (c["z"] is not None and c["z"] < -2) or (t["z"] is not None and t["z"] < -2)
    print(f"- owner's rule (on unless pooled or targeted-rows z < -2): pooled z {c['z']:+.2f}, targeted z "
          f"{t['z']:+.2f} -> {'OFF' if rule else 'stays on'}")
    res["primary"] = {"pooled": C.tosub(c), "pct": c["pct"], "per": c["per"], "top24": C.tosub(t),
                      "top24_pct": t["pct"], "verdict_path": v["path"], "adopt": v["adopt"], "owner_rule_off": rule,
                      "off_verdict": {"adopt": v_off["adopt"], "path": v_off["path"]}}

    # ------------------------------------------------------------------------------------------------ views
    ev, I, TB = event_cols(F, mat, wf)
    g = lambda k: np.nan_to_num(ev[k]) if ev.get(k) is not None else np.zeros(len(y))  # noqa: E731
    E = {"qb_change": (g("om_newqb") == 1) | (g("om_qchg") == 1) | (np.abs(g("qb_good_delta")) >= OV.QB_DELTA),
         "teammate_out": g("om_mate_out") == 1, "returner": g("om_back") == 1, "new_team": g("om_newteam") == 1}
    for k in ("om_qchg", "om_mate_out", "om_back", "om_newteam"):
        if ev.get(k) is None:
            print(f"(note: column {k} is not in the matrix; its event reads empty)")
    wd = weekdays(F)
    w_lean = np.where(np.isnan(F["implied"]), 0.0, BM.LEAN_MAX * np.clip((np.abs(F["implied"] - BM.LEAN_CENTRE) - BM.LEAN_DEAD) / BM.LEAN_SPAN, 0, 1))
    views = [("all WR rows", None), ("top 12 (by the constant number)", top_mask(F, a, 12)), ("top 24", t24),
             ("top 36", top_mask(F, a, 36)), ("outside the top 36", ~top_mask(F, a, 36)),
             ("served under 4", a < 4), ("served 4 to 10", (a >= 4) & (a < 10)), ("served 10+", a >= 10),
             ("rank served", F["ranked"]), ("rank not served", ~F["ranked"]), ("weeks 2-4", F["week"] <= 4),
             ("weeks 13+", F["week"] >= 13)]
    views += [(f"{d} games", wd == d) for d in ("Thursday", "Saturday", "Sunday", "Monday")]
    views += [("Saturday or Monday", (wd == "Saturday") | (wd == "Monday"))]
    views += [(f"event: {k}", m) for k, m in E.items()]
    views += [("line lean applied", w_lean > 0), ("QB-change lean (0.5)", F[f"qb_{C.QD_TODAY:g}"]),
              ("triggered recency fired", F[f"trig_{C.QD_TODAY:g}"] != 1.0)]
    print("\n## Views (table against the constant; + = the table is better)\n")
    print("| Rows | n | Pooled | 2021 .. 2026 % | 2026 | Above the number: constant | table |")
    print("|---|---|---|---|---|---|---|")
    res["views"] = {}
    for name, m in views:
        mm = np.ones(len(y), bool) if m is None else m
        k = cmp(b, m)
        if k is None:
            print(f"| {name} | {int(mm.sum())} | too few | | | | |")
            continue
        print(f"| {name} | {k['n']} | {cell(k)} | {L3.seas(k)} | {y26(k)} | {above(F, a, mm)} | {above(F, b, mm)} |")
        res["views"][name] = {"n": k["n"], "pct": k["pct"], "z": k["z"],
                              "pct_2026": k["per"].get(2026, {}).get("pct"), "z_2026": k["per"].get(2026, {}).get("z")}
    print("\nTop 24 by season, share scoring above the number (constant -> table):")
    for s in L3.SEASONS:
        m = t24 & (season == s)
        print(f"- {s}: {above(F, a, m)} -> {above(F, b, m)}")

    # ---------------------------------------------------------------------------------------- player seasons
    items = [{"key": str(p), "season": int(s), "week": int(w), "actual": float(yy), "const": float(x), "table": float(z)}
             for p, s, w, yy, x, z in zip(F["pid"], season, F["week"], y, a, b)]
    ps = OV.player_season_view(items, "const", "table")
    print("\n## Player-season view (own_views.player_season_view; 8+ graded games, top and bottom 10% of residuals)\n")
    print(f"- player-seasons: {ps['player_seasons']}")
    for side in ("over", "under"):
        d = ps[side]
        print(f"- {side}: late-season |residual| gain (+ = the table closer) {d['late_gain']:+.3f} "
              f"(se {d['late_se']}, z {d['late_z']}); catch-up constant {json.dumps(d['const'])}; table {json.dumps(d['table'])}")
    res["player_season"] = {s: {k: ps[s][k] for k in ("late_gain", "late_se", "late_z")} for s in ("over", "under")}

    # ---------------------------------------------------------------------------------------------- pick-right
    print("\n## Pick-right (scripts/pairwise.py; constant -> table)\n")
    print("| Pairs | Seasons | n | Constant | Table | z (by week) |")
    print("|---|---|---|---|---|---|")
    res["pick_right"] = {}
    for label, pool, close in (("top 24", 24, None), ("top 36", 36, None), (f"top 36 close calls (within {PW.CLOSE:g})", 36, PW.CLOSE)):
        for sn, ss in (("2021-26", None), ("2026", 2026)):
            n, hb, ha, z = L3.pick_right(F, a, b, pool, close, ss)
            print(f"| {label} | {sn} | {n} | {100 * hb:.2f}% | {100 * ha:.2f}% | {z:+.1f} |")
            res["pick_right"][f"{label}|{sn}"] = {"n": n, "const": hb, "table": ha, "z": z}

    # --------------------------------------------------------------------------------------------- diagnostics
    print("\n## Diagnostics (never adopted)\n")
    print("| Variant | All WRs | 2021 .. 2026 % | 2026 | Top 24 | 2026 top 24 |")
    print("|---|---|---|---|---|---|")
    res["diagnostics"] = {}
    for name, sh in (("own_rows_table", own_rows_shift(F)), ("top_only", np.maximum(F["shift_today"], F["shift_const"]))):
        x = serve(F, sh)
        k, kt = cmp(x), cmp(x, t24)
        print(f"| {name} | {cell(k)} | {L3.seas(k)} | {y26(k)} | {cell(kt)} | {y26(kt)} |")
        res["diagnostics"][name] = {"pct": k["pct"], "z": k["z"], "top24_pct": kt["pct"], "top24_z": kt["z"]}

    # --------------------------------------------------- the table: earlier rows only, the recipe it is served on
    print("\n## The table the export carries\n")
    exp = json.loads((ROOT / "data" / "models" / "blend_WR" / "export.json").read_text())
    s, w = exp["season"], exp["week"]
    for nm, series in (("ranked", "R3"), ("unranked", "E4")):
        sp = exp["recipes"]["this_week"][nm]
        mine = TB.shift_table(I, series, s, w)
        same = sp.get("shift_table") is not None and np.allclose(np.array(mine), np.array(sp["shift_table"]), atol=1e-9)
        c0 = TB.shift_const(I, series, s, w)
        print(f"- export ({exp['as_of']}) {nm} recipe ({series}): table {[[round(x, 2), round(z, 2)] for x, z in sp.get('shift_table') or []]}, "
              f"constant {sp['shift']:+.3f} on {sp['shift_rows']} rows; re-learned here from today's walk-forward "
              f"file's rows before {s} week {w}: {'identical' if same else 'DIFFERENT ' + str(mine)}; constant "
              f"{'identical' if abs(c0[0] - sp['shift']) < 1e-9 else 'DIFFERENT'}")
        if nm == "ranked":
            print(f"  rank weight in the export: {sp['rank_weight']}")
    if record:
        reg.record(IDEA, "table_vs_constant", res["primary"])
        reg.record(IDEA, "views", {"views": res["views"], "player_season": res["player_season"]})
        reg.record(IDEA, "pick_right", res["pick_right"])
        for k in ("own_rows_table", "top_only"):
            reg.record(IDEA, k, res["diagnostics"][k])
    return res


# --------------------------------------------------------------------------------------------------- reconcile
def series_of(path, F):
    W = json.load(gzip.open(path))
    S = W["series"]
    keys = [f"{s}|{w}|{p}" for s, w, p in zip(F["season"], F["week"], F["pid"])]
    get = lambda n: np.array([S[n].get(k, float("nan")) for k in keys], float)  # noqa: E731
    return {n: get(n) for n in ("E4", "R3", "R3m", "champ")}, W["inputs"].get("fields")


def walk(F, S, learn=None):
    """Walk-forward constant and table per row (train_blend.shift_const / shift_table's rows: every earlier graded
    row of the series). learn: the series the table and constant are learned on (default: the served ones)."""
    learn = learn or S
    sw = F["season"] * 100 + F["week"]
    ranked = F["ranked"] & ~np.isnan(S["R3"]) & ~np.isnan(S["R3m"])
    u = np.where(ranked, S["R3"], S["E4"])
    const, lvl = np.zeros(len(sw)), np.zeros(len(sw))
    y = F["y"]
    for q in np.unique(sw):
        te = sw == q
        for name, sel in (("R3", te & ranked), ("E4", te & ~ranked)):
            p = learn[name]
            tr = (sw < q) & ~np.isnan(p)
            if tr.sum() <= 300:
                continue
            c = float(np.median((y - p)[tr]))
            const[sel] = c
            t = BM.level_shift_table(p[tr].tolist(), y[tr].tolist())
            lvl[sel] = np.interp(u[sel], *zip(*t)) if t else c
    return u, const, lvl, ranked


def reconcile(frame_dir, files, record=False):
    F = load(frame_dir)
    y, season, cl = F["y"], F["season"], clusters(F)
    out = {}
    S0 = None
    print("| Walk-forward file | Fields | Served MAE (constant) | Table vs constant, all WRs | 2021 .. 2026 % | 2026 | "
          "Top 24 | 2026 top 24 | Rank served | Not rank served | Top 24 above the constant number | Implied rank weight 2021-24 / 2025-26 | SD of the number |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    last = None
    for spec in files:
        label, path = spec.split("=", 1)
        S, fields = series_of(path, F)
        u, const, lvl, ranked = walk(F, S)
        G = dict(F, u=u, champ=S["champ"])
        a, b = serve(G, const), serve(G, lvl)
        t24 = top_mask(F, a, 24)
        k, kt = L3.compare(y, a, b, season, cl), L3.compare(y, a, b, season, cl, t24)
        kr, kn = L3.compare(y, a, b, season, cl, ranked), L3.compare(y, a, b, season, cl, ~ranked)
        den = S["R3m"] - S["E4"]
        ok = ranked & (np.abs(den) > 0.5)
        wimp = (S["R3"] - S["E4"])[ok] / den[ok]
        w1, w2 = float(np.median(wimp[season[ok] <= 2024])), float(np.median(wimp[season[ok] >= 2025]))
        print(f"| {label} | {fields} | {np.abs(a - y).mean():.4f} | {cell(k)} | {L3.seas(k)} | {y26(k)} | {cell(kt)} | "
              f"{y26(kt)} | {cell(kr)} | {cell(kn)} | {above(F, a, t24)} | {w1:.2f} / {w2:.2f} | {float(np.std(a)):.3f} |")
        out[label] = {"pct": k["pct"], "z": k["z"], "top24_pct": kt["pct"], "top24_z": kt["z"], "fields": fields,
                      "w_early": w1, "w_late": w2}
        if S0 is None:
            S0 = S
        else:
            d = {n: float(np.nanmax(np.abs(S[n] - S0[n]))) for n in ("E4", "R3", "R3m", "champ")}
            print(f"|  ↳ largest change against the first file | | | E4 {d['E4']:.3f}, R3 {d['R3']:.3f}, rank member {d['R3m']:.3f}, Base {d['champ']:.3f} | | | | | | | | | |")
        last = (label, S, u, const, lvl, ranked, a, b, t24)
    # a stale table: today's numbers, the table and constant learned on the first file's series
    label, S, u, const, lvl, ranked, a, b, t24 = last
    _, c_old, l_old, _ = walk(F, S, learn=S0)
    G = dict(F, u=u, champ=S["champ"])
    stale = serve(G, np.where(l_old == c_old, const, l_old))
    k = L3.compare(y, a, stale, season, cl)
    kt = L3.compare(y, a, stale, season, cl, t24)
    print(f"\n- stale table (today's numbers shifted by the table learned on the first file's series) against today's "
          f"constant: {cell(k)}; seasons {L3.seas(k)}; top 24 {cell(kt)}. Today's own table: {cell(L3.compare(y, a, b, season, cl))}.")
    out["stale"] = {"pct": k["pct"], "z": k["z"]}
    # the last table of each recipe, first file against the last
    sw = F["season"] * 100 + F["week"]
    for nm, SS in (("first file", S0), (label, S)):
        for series in ("R3", "E4"):
            t = BM.level_shift_table(SS[series].tolist(), y.tolist())
            print(f"- {nm}, {series}, every graded row: table {[[round(x, 2), round(z, 2)] for x, z in t]}, constant "
                  f"{float(np.median(y - SS[series])):+.3f}")
    if record:
        P.Registry(REG).record(IDEA, "reconcile", out)


# ------------------------------------------------------------------------------------------------------ replay
def replay(week, record=False):
    import blend_live as BL
    d = json.load(open(ROOT / ".cache" / f"blend_live_2026_{week}.json"))
    base = {str(r.get("sleeper_id")): r for r in json.load(open(ROOT / ".cache" / f"matrix_rows_2026_{week:02d}.json"))
            if r.get("pos") == "WR"}
    model = BM.load(BM.model_path("WR", None), build=None)
    print(f"- saved state: 2026 week {d['week']}, saved {d.get('saved_at')}; export {model.exp.get('as_of')}")
    rows = []
    on_pos = BM.LEVEL_SHIFT_POS
    for sid, rec in sorted(d["this"].items()):
        if rec.get("pos") != "WR" or sid not in base:
            continue
        m, x = rec["m"], rec["x"]
        got = {}
        for name, posv in (("on", ("WR",)), ("off", ())):
            BM.LEVEL_SHIFT_POS = posv
            try:
                f = BL.finish(model, dict(m), rec.get("cm"), x, "this")
            finally:
                BM.LEVEL_SHIFT_POS = on_pos
            got[name] = None if f is None else f["median"]
            rec_name = None if f is None else f["recipe"]
        if got["on"] is None or got["off"] is None:
            continue
        b = base[sid]
        rows.append(dict(sid=sid, name=b.get("name"), team=b.get("team"), on=got["on"], off=got["off"],
                         d=got["on"] - got["off"], actual=b.get("actual") if b.get("played") else None, recipe=rec_name))
    n = len(rows)
    mv = [r for r in rows if abs(r["d"]) > 1e-9]
    top = sorted(rows, key=lambda r: (-r["off"], r["sid"]))[:24]
    print(f"- WR rows {n}; moved {len(mv)}; mean |move| {sum(abs(r['d']) for r in rows) / n:.3f}; top 24 mean move "
          f"{sum(r['d'] for r in top) / 24:+.3f}; recipes {sorted(set(r['recipe'] for r in rows))}")
    g = [r for r in rows if r["actual"] is not None]
    if g:
        mae = lambda k, rs: sum(abs(r[k] - r["actual"]) for r in rs) / len(rs)  # noqa: E731
        gt = [r for r in top if r["actual"] is not None]
        print(f"- graded rows {len(g)}: MAE on {mae('on', g):.4f}, off {mae('off', g):.4f}; top 24 ({len(gt)} graded): "
              f"on {mae('on', gt):.4f}, off {mae('off', gt):.4f}")
    flips = 0
    for i in range(len(top)):
        for j in range(i + 1, len(top)):
            if (top[i]["on"] - top[j]["on"]) * (top[i]["off"] - top[j]["off"]) < 0:
                flips += 1
    print(f"- pairs of the top 24 whose order changes: {flips} of {24 * 23 // 2}")
    print("\n| Player | Off (constant) | On (table) | Move | Scored |\n|---|---|---|---|---|")
    for r in sorted(rows, key=lambda r: (-abs(r["d"]), r["sid"]))[:12]:
        sc = "n/a" if r["actual"] is None else f"{r['actual']:.1f}"
        print(f"| {r['name']} ({r['team']}) | {r['off']:.2f} | {r['on']:.2f} | {r['d']:+.2f} | {sc} |")
    if record:
        P.Registry(REG).record(IDEA, "replay", {"week": week, "rows": n, "moved": len(mv), "flips_top24": flips})


if __name__ == "__main__":
    cmd = sys.argv[1]
    rec = "--record" in sys.argv
    args = [x for x in sys.argv[2:] if x != "--record"]
    if cmd == "register":
        register()
    elif cmd == "score":
        score(args[0], rec)
    elif cmd == "reconcile":
        reconcile(args[0], args[1:], rec)
    elif cmd == "replay":
        replay(int(args[0]), rec)
    else:
        raise SystemExit(__doc__)
