"""This week's model on future weeks: the point-in-time values every registered variant needs (offline; numpy, LightGBM).

Idea future_same_model (reports/registry/future_same_model.jsonl, registered in commit 8c1222af; report
reports/future_same_model.md). Owner, 25 Dec 2026: "Future weeks should use the same model that is used for 'this
week'". This script scores NOTHING against actual points (Task 2 does); it only makes the values.

It extends scripts/dev/blendrecheck/frame.py (the Blend frame): for every origin (season 2021-26, build week w0 =
3..15) and RB/WR/TE, the Blend export is refitted as of (season, w0) by train_blend.fit and scored through
blend_live.healthy, the live function. BLEND_TREE names the checkout whose code AND caches are used (a v19 tree:
own_model FIELDS_VERSION 19; main is 20, said in the registration). Nothing is written outside this worktree's
.cache/futuremodel/.

Two stages.

  rows <season>     week w0+h's own-game rows, h = 2..5 (to Week 17), for every origin of a season:
                    .cache/futuremodel/rows/fut_<season>_<w0>.json.gz. For each h
      store columns   fs_live.live_rows for week w0+h on the facts cut at w0 (Facts.truncated) plus week w0+h's
                      schedule, play callers and bios (live_replay.next_facts with h in place of 1). The player rows
                      are the store's own rows of that week (fs_live.stored_week); the champion's group is not
                      computed (its columns come from week w0's row, below), so no champion row of a later week is
                      read; the id rows get the game's kickoff time, as the champion path's carry it (p_age reads it). `verify` rows: once a season the same week through the full champion path, compared
                      column for column.
      lines           est: the schedule record's spread and total replaced by model.Data.lines' estimate (each side's
                      points scored and allowed in its last 8 games before w0, the function the live build uses for
                      a week with no posted line), moneylines and odds removed. cl: the real closing lines (the
                      upper-bound diagnostic own_game_closing_lines only; not point-in-time).
      champion cols   every column of the champion's group from week w0's matrix row (as known at w0), then the
                      game re-set as review.regame does: implied, li, spread, total from the line, short_rest from
                      the store's row, wind and cold 0 (no weather), rain none, opp_allowed = the new opponent's as of
                      w0, and the history-x-implied products rescaled. The x_ formulas are then re-run on the row.
  score <POS> [s,..] refit + score every origin: .cache/futuremodel/fm_<POS>_<season>.json, per player-origin
      old     the existing frame's numbers (vals_<POS>_<season>.json), copied: Task 2's control reads these
      N, neu  today's Blend next week / neutral game re-made here (recipe "later"); they must reproduce `old`
      L_this, L_later  his own row, recipe this_week (ranked where the row has a rank) / later, no serve-time layer
      this0   blend_live.healthy(kind "this", no ranks) on his own week-w0 row
      P       {h: [median, mean, recipe, lean, trig, hi_line]} the PRIMARY: healthy(kind "this", no ranks) on week
              w0+h's own game; h = 1 the existing frame's next-week row, h >= 2 the est rows above
      PC      the same on the closing-line rows, h >= 2 (own_game_closing_lines)
      NT      healthy(kind "this", no ranks) on the neutral row (same_model_flat's other half; its first half is P[1])
      RO      {"N", "neu"}: this_week's rank-free recipe with today's layers (recipe_only)
      PN      P with the stored (nested) RB family where it differs and fits (rb_nested_family; RB 2025)
      own     own_model's own [level, next week, neutral] on the median and mean bases, from the existing caches
              (research_later_weeks_rows / research_ros_stack_mean), for the control's 0.30 share and lean_only_held
    RB family: train_blend.picks("RB", 2026) in every season (the registration's stated, non-nested choice).

    BLEND_TREE=... python scripts/dev/futuremodel/frame.py rows 2026
    BLEND_TREE=... python scripts/dev/futuremodel/frame.py score TE 2025,2026
    BLEND_TREE=... python scripts/dev/futuremodel/frame.py summary
"""
import gzip
import json
import math
import os
import sys
import time
import types
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve()
TREE = Path(os.environ["BLEND_TREE"]).resolve()
S = TREE / "scripts"
sys.path[:0] = [str(S), str(S / "dev" / "bakeoff"), str(S / "dev")]
OUT = HERE.parents[3] / ".cache" / "futuremodel"
ROWS = OUT / "rows"
MAT = TREE / ".cache" / "blend" / "mat"
OLD = TREE / ".cache" / "blend_recheck"
NEXT = TREE / ".cache" / "champcheck" / "later"
W0, W1 = 3, 15
LAST_WEEK = 17
HS = (1, 2, 3, 4, 5)
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
POS = ("RB", "WR", "TE")
FAMILY_SEASON = 2026                       # RB: today's served family, in every season (the registration)
ODDS = ("away_moneyline", "home_moneyline", "away_spread_odds", "home_spread_odds", "under_odds", "over_odds")
GAME = ("implied", "li", "spread", "total", "short_rest", "wind", "cold")       # = review.GAME_LEGACY
VERIFY_W0, VERIFY_H = 8, 2


def _gz(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def _put(path, obj):
    tmp = Path(str(path) + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj).encode(), 5) if str(path).endswith(".gz") else json.dumps(obj).encode())
    os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------ lines
def est_lines(trunc, target, season, w0, week):
    """{team: (team spread, total, is_proxy)} for week `week` from model.Data.lines, the live build's own estimate
    for a week with no posted line (scripts/model.py, Data.lines and Data._ppg), called on the facts cut at w0:
    `score` holds only games before w0, the target week's games carry no line."""
    import model as MD
    sched = {g["game_id"]: g for g in trunc.rows("schedule") if g.get("season") == season}
    score = {}
    for r in trunc.rows("results"):
        g = sched.get(r.get("game_id"))
        if g is None or not isinstance(g.get("week"), int) or g["week"] >= w0:
            continue
        hs, as_ = r.get("home_score"), r.get("away_score")
        if hs is None or as_ is None:
            continue
        score[(g["home"], g["week"])] = (float(hs), float(as_))
        score[(g["away"], g["week"])] = (float(as_), float(hs))
    games = {}
    for g in target:
        games[(g["home"], week)] = {"opp": g["away"], "spread": None, "total": None}
        games[(g["away"], week)] = {"opp": g["home"], "spread": None, "total": None}
    obj = types.SimpleNamespace(week=w0, score=score, games=games)
    obj._ppg = lambda team, before, idx: MD.Data._ppg(obj, team, before, idx)
    return {t: MD.Data.lines(obj, t, week) for (t, _w) in games}


def closing_lines(target):
    out = {}
    for g in target:
        sp, tot = g.get("spread"), g.get("total")
        out[g["home"]] = (sp, tot, False)
        out[g["away"]] = (None if sp is None else -sp, tot, False)
    return out


def game_legacy(lines):
    """{team: {"implied", "li", "spread", "total"}} in the champion's (matrix) units: spread = the team's (positive
    = favoured), total = total - 44, li = log(implied / the week's mean implied). Checked against the champion's
    own next-week rows at h = 1 (`rows`' "legacy_check")."""
    imp = {t: (tot + sp) / 2.0 for t, (sp, tot, _p) in lines.items() if sp is not None and tot is not None}
    avg = sum(imp.values()) / len(imp) if imp else None
    return {t: {"implied": v, "spread": lines[t][0], "total": lines[t][1] - 44.0,
                "li": math.log(v / avg) if v > 0 and avg else None} for t, v in imp.items()}


# ------------------------------------------------------------------------------------------------ stage 1: rows
def rows(season):
    import blend_live as BL
    import fs_build
    import fs_live as L
    import live_replay as LR
    import review as RV
    import train_blend as TB
    ROWS.mkdir(parents=True, exist_ok=True)
    todo = [w for w in range(W0, W1 + 1) if not (ROWS / f"fut_{season}_{w}.json.gz").exists()]
    if not todo:
        return
    reg = L.registry()
    champ = sorted({n for f in reg.by(table="pw") if "champ" in (f.sources or ()) for n in f.names})
    groups = {f.group for tb in ("pw", "tw", "gm") for f in reg.by(table=tb)} - \
        {f.group for f in reg.by(table="pw") if "champ" in (f.sources or ())}
    I = {p: TB.Inputs(p, MAT) for p in POS}
    flags = {p: list(getattr(I[p].M, "flag_names", ())) for p in POS}
    cols = {p: sorted(set(LR.keep_cols(p)) | set(I[p].M.legacy) | set(flags[p]) | set(BL.ROW_KEEP)) for p in POS}
    row_keep_gap = {p: [c for c in BL.ROW_KEEP if c in champ and c not in I[p].M.legacy] for p in POS}
    print("champion columns", len(champ), "ROW_KEEP champion columns not in the matrix:", row_keep_gap, flush=True)
    t = time.time()
    facts = fs_build.load([season], fetch=False)
    print(season, "facts", round(time.time() - t, 1), "s", flush=True)
    for w0 in todo:
        t0 = time.time()
        now = LR.sunday_now(facts, season, w0)
        trunc = facts.truncated(season, w0)
        wrow, oa = {}, {}
        for p in POS:
            M = I[p].M
            for back in (0, 1, 2):          # the opponent's points allowed as of w0 (a team idle at w0: its last value)
                idx = np.where((M.season == season) & (M.week == w0 - back))[0]
                for i, d in zip(idx, TB.hist_rows(I[p], idx)):
                    if back == 0:
                        wrow[(p, d["pid"])] = d
                    if d.get("opp_allowed") is not None:
                        oa.setdefault((p, str(M.opp[i])), (d["opp_allowed"], back))
        # champion columns the scorer keeps (blend_live.ROW_KEEP) that the matrix row lacks: the store's own week-w0 value
        sw = L.stored_week(season, w0, tables=("pw",))["pw"]
        gap = {p: {} for p in POS}
        for j, r in enumerate(sw["rows"]):
            if r.get("pos") in gap and row_keep_gap[r["pos"]]:
                gap[r["pos"]][r["pid"]] = {c: sw["cols"][c][j] for c in row_keep_gap[r["pos"]] if c in sw["cols"]}
        meta = {"season": season, "w0": w0, "now": now.isoformat(), "h": {},
                "gap_nonnull": {p: sum(1 for d in gap[p].values() for v in d.values() if v is not None) for p in POS}}
        out = {"meta": meta, "h": {}, "gap0": gap}
        del sw
        for h in HS[1:]:
            wk = w0 + h
            target = {n: [r for r in facts.rows(n) if r["known"] == (season, wk)] for n in LR.NEXT_KNOWN}
            if wk > LAST_WEEK or not target["schedule"]:
                continue
            th = time.time()
            lines = {"est": est_lines(trunc, target["schedule"], season, w0, wk), "cl": closing_lines(target["schedule"])}
            est_sched = [dict(g, spread=lines["est"][g["home"]][0], total=lines["est"][g["home"]][1],
                              **{k: None for k in ODDS if k in g}) for g in target["schedule"]]

            def facts_h(sched):
                f = L.overlay(trunc)
                for name in LR.NEXT_KNOWN:
                    src = facts._src.get(name)
                    if src:
                        f.add(name, src["cls"], trunc.rows(name) + (sched if name == "schedule" else target[name]),
                              src["index"])
                return f
            ko = {g["game_id"]: g.get("kickoff_utc") for g in target["schedule"]}     # as the champion path's id rows
            pw_rows = [dict(r, kickoff_utc=ko.get(r.get("game_id"))) for r in
                       L.stored_week(season, wk, tables=("pw",))["pw"]["rows"]]
            f_est, f_cl = facts_h(est_sched), facts_h(target["schedule"])
            res = L.live_rows(None, season, wk, None, facts=f_est, reg=reg, now=now, pw_rows=pw_rows, groups=groups)
            lf = L.live_facts(L.overlay(f_cl), season, wk, None, None, now, {r["pid"]: r["team"] for r in pw_rows})
            R = L.week_universe(lf, season, wk, pw_rows)
            tcl = {tb: {"rows": R[tb], "cols": L._compute(lf, [f for f in reg.by(table=tb) if f.group in groups],
                                                           R[tb], tb)} for tb in ("tw", "gm")}
            res_cl = dict(res, tables=dict(res["tables"], **tcl))
            info = {"lines_proxy_default": sum(1 for v in lines["est"].values() if v[:2] == (0.0, 44.0)),
                    "teams": len(lines["est"]), "pw_rows": len(pw_rows)}
            if w0 == VERIFY_W0 and h == VERIFY_H:      # the short cuts against the plain calls, column for column
                full = L.live_rows(L.cache_universe(), season, wk, None, facts=f_cl, reg=reg, now=now)
                mine = L.live_rows(None, season, wk, None, facts=f_cl, reg=reg, now=now, pw_rows=pw_rows, groups=groups)
                v = {"pw_cols_differ_est_vs_cl": sum(1 for n, c in mine["tables"]["pw"]["cols"].items()
                                                     if any(not L._num_eq(a, b) for a, b in
                                                            zip(c, res["tables"]["pw"]["cols"][n])))}
                for p in POS:
                    a = {r["pid"]: r for r in L.join(full, p, reg)}
                    b = {r["pid"]: r for r in L.join(mine, p, reg)}
                    c = {r["pid"]: r for r in L.join(res_cl, p, reg)}
                    both = [k for k in a if k in b]
                    store = [n for n in cols[p] if n not in champ and not n.startswith("x_")]
                    v[p] = {"rows_full": len(a), "rows_mine": len(b), "shared": len(both), "store_cols": len(store),
                            "cols_differ_full_vs_stored_universe": sorted(
                                n for n in store if any(not L._num_eq(a[k].get(n), b[k].get(n)) for k in both))[:30],
                            "cols_differ_two_pass_vs_one": sum(
                                1 for n in store if any(not L._num_eq(b[k].get(n), c[k].get(n)) for k in b if k in c))}
                meta["verify"] = v
                print("verify", season, w0, h, json.dumps(v), flush=True)
                del full, mine
            gl = {k: game_legacy(v) for k, v in lines.items()}
            hout = {"lines": {t: [lines["est"][t][0], lines["est"][t][1], lines["cl"][t][0], lines["cl"][t][1]]
                              for t in lines["est"]}, "est": {}, "cl": {}}
            for p in POS:
                je = L.join(res, p, reg)
                jc = {r["pid"]: r for r in L.join(res_cl, p, reg)}
                er, cr, n_oa = [], [], 0
                for st in je:
                    w = wrow.get((p, st["pid"]))
                    if w is None:
                        continue
                    o = oa.get((p, st.get("opp")))
                    n_oa += o is None or o[1] > 0
                    pair = []
                    for kind, src in (("est", st), ("cl", jc[st["pid"]])):
                        g = gl[kind].get(st.get("team"))
                        r = dict(src)
                        for k in champ:
                            r[k] = w.get(k)
                        r.update(gap[p].get(st["pid"]) or {})
                        for k in flags[p]:
                            r[k] = None                      # no rain: a later week has no forecast
                        g2 = dict(g or {}, short_rest=None if src.get("t_g_short_rest") is None
                                  else float(src["t_g_short_rest"]), wind=0.0, cold=0.0)
                        for k in GAME:
                            if k in w:
                                r[k] = g2.get(k)
                        if "opp_allowed" in w:
                            r["opp_allowed"] = o[0] if o else 1.0
                        i0, i1 = w.get("implied"), g2.get("implied")
                        for k in RV.IMP_PRODUCTS:
                            x = w.get(k)
                            if x is not None:
                                r[k] = x * i1 / i0 if i0 and i1 else x
                        L.formulas(r, reg)
                        pair.append({k: r.get(k) for k in ("season", "week", "pid", "team", "opp", "game_id", "pos",
                                                           "kickoff_utc")} | {c: r.get(c) for c in cols[p]})
                    er.append(pair[0])
                    cr.append({k: x for k, x in pair[1].items() if not L._num_eq(x, pair[0].get(k))})
                hout["est"][p], hout["cl"][p] = er, cr
                info[p] = {"target_rows": len(je), "with_w0_row": len(er), "opp_allowed_fallback": n_oa}
            if h == 2:      # the legacy units, checked where the champion's own row exists: h = 1 on the closing line
                fn = NEXT / f"next_{season}_{w0}.json.gz"
                if fn.exists():
                    nx = _gz(fn)
                    t1 = [r for r in facts.rows("schedule") if r["known"] == (season, w0 + 1)]
                    g1 = game_legacy(closing_lines(t1))
                    d = {k: 0.0 for k in ("implied", "li", "spread", "total")}
                    for r in nx["rows"]["WR"]:
                        for k in d:
                            a, b = r.get(k), (g1.get(r.get("team")) or {}).get(k)
                            if a is not None and b is not None:
                                d[k] = max(d[k], abs(a - b))
                    sr = sum(1 for r in nx["rows"]["WR"] if r.get("short_rest") is not None
                             and r.get("t_g_short_rest") is not None and float(r["short_rest"]) != float(r["t_g_short_rest"]))
                    info["legacy_check_h1"] = {"max_abs": {k: round(v, 6) for k, v in d.items()}, "short_rest_differs": sr}
            info["s"] = round(time.time() - th, 1)
            meta["h"][h] = info
            out["h"][h] = hout
            del res, res_cl, lf, f_est, f_cl
        meta["s"] = round(time.time() - t0, 1)
        meta["peak_gb"] = round(LR.peak_gb(), 2)
        _put(ROWS / f"fut_{season}_{w0}.json.gz", out)
        print(json.dumps(meta), flush=True)
        del trunc


# ------------------------------------------------------------------------------------------------ stage 2: score
def own_values():
    """{"s|w0|pid": {"med": [L, N, neutral], "mean": [...]}}: own_model's own numbers per player-origin, as
    scripts/dev/basecheap/base_cheap.py loads them (the origins with a graded week +2..+5)."""
    rs = _gz(TREE / ".cache" / "tridirect" / "frame" / "research_later_weeks_rows.json.gz")
    om = _gz(TREE / ".cache" / "research_ros_stack_mean.json.gz")
    out = {}
    for r in rs:
        k = f"{r['s']}|{r['w0']}|{r['key']}"
        if k not in out and str(r["i0"]) in om:
            o = om[str(r["i0"])]
            out[k] = {"med": list(r["own"][:3]), "mean": [o[0], o[1], o[2]]}
    return out


def score(pos, seasons=SEASONS):
    import blend_live as BL
    import blend_model as BM
    import fs_live as L
    import review as RV
    import train_blend as TB
    OUT.mkdir(parents=True, exist_ok=True)
    reg = L.registry()
    I = TB.Inputs(pos, MAT)
    M = I.M
    RV.LEGACY = tuple(M.legacy)
    tmp = OUT / f"export_{pos}_{seasons[0]}.json.gz"
    stored = TB.picks
    TB.guards = lambda *a, **k: {}          # the live drift guards' profiles: not read by the scorer
    own = own_values()
    xcols = tuple(BM.QB_LEAN_COLS) + tuple(BL.TRIG_ROW_COLS) + ("implied",) + tuple(BL.SPLIT_COLS)

    def fin(e):
        return [e["median"], e["mean"], e["recipe"], e["lean"], e.get("trig"), e.get("hi_line")]

    def recipe_only(e, kind):               # this_week's rank-free recipe, the layers `kind` gets today
        o = model.from_members(e["_m"], e["_cm"], e["_x"], "this_week", ranked_rule=lambda row: False,   # no ranks
                               implied=e["_x"].get(BM.LEAN_COL) if kind in BL.LEAN_KINDS else None)
        med, mean = o["median"], o["mean"]
        return None if med is None else [med, mean if mean is not None else med, f"{o['this_week']['series']}+s",
                                         o["recipe"]]

    def fut_rows(F, h, kind):
        if F is None or str(h) not in F["h"]:
            return []
        est = F["h"][str(h)]["est"][pos]
        return est if kind == "est" else [dict(r, **d) for r, d in zip(est, F["h"][str(h)]["cl"][pos])]

    for s in seasons:
        f_out = OUT / f"fm_{pos}_{s}.json"
        if f_out.exists():
            continue
        old = json.loads((OLD / f"vals_{pos}_{s}.json").read_text())["vals"]
        nested = pos == "RB" and stored(pos, s) != stored(pos, FAMILY_SEASON) and all(n in TB.FITTERS for n in stored(pos, s))
        out, info = {}, {"family": stored(pos, FAMILY_SEASON) if pos == "RB" else None,
                         "nested_family": stored(pos, s) if nested else None}
        for w in range(W0, W1 + 1):
            fn, ff = NEXT / f"next_{s}_{w}.json.gz", ROWS / f"fut_{s}_{w}.json.gz"
            for _ in range(960):             # this origin's future rows may still be building
                if ff.exists():
                    break
                time.sleep(30)
            idx = np.where((M.season == s) & (M.week == w))[0]
            if not len(idx) or not fn.exists():
                print("skip", pos, s, w, len(idx), fn.exists(), flush=True)
                continue
            t = time.time()
            TB.picks = lambda p, season: stored(p, FAMILY_SEASON)
            exp, _ = TB.fit(pos, s, w, I=I)
            model = BM.load(TB.write(exp, tmp), build=(s, w))
            N = _gz(fn)
            F = _gz(ff) if ff.exists() else None
            wrow = {}
            for i, d in zip(idx, TB.hist_rows(I, idx)):
                d["opp"] = str(M.opp[i])
                wrow[d["pid"]] = d
            oa = {}
            for d in wrow.values():
                if d.get("opp_allowed") is not None:
                    oa.setdefault(d["opp"], d["opp_allowed"])
            nxt = {r["pid"]: r for r in N["rows"][pos]}
            both = [p for p in wrow if p in nxt]
            rg = [dict(RV.regame(nxt[p], wrow[p], oa.get(nxt[p].get("opp"))), pid=p, pos=pos) for p in both]
            ne = [dict(L.neutral(wrow[p], N["league"], reg), pid=p, pos=pos) for p in wrow]
            warn = []
            h1 = BL.healthy(model, BL.no_rain(rg, "next"), "next", warnings=warn)          # control
            h0 = BL.healthy(model, BL.no_rain(ne, "neutral"), "neutral", warnings=warn)    # control
            lt = model.score(list(wrow.values()), recipe="this_week", series=False)
            ll = model.score(list(wrow.values()), recipe="later", series=False)
            t0 = BL.healthy(model, list(wrow.values()), "this", warnings=warn)
            # the candidate: kind "this" with no rank scrape (the rows above carry no rain after no_rain)
            g0 = (F or {}).get("gap0", {}).get(pos, {})     # week w0's value of the kept champion columns (see rows)
            P = {1: BL.healthy(model, [dict(r, **(g0.get(r["pid"]) or {})) for r in rg], "this", warnings=warn)}
            PC, xnull, miss = {}, {}, {}
            for h in HS[1:]:
                re_, rc = fut_rows(F, h, "est"), fut_rows(F, h, "cl")
                P[h] = BL.healthy(model, re_, "this", warnings=warn) if re_ else {}
                PC[h] = BL.healthy(model, rc, "this", warnings=warn) if rc else {}
                if re_:
                    miss[h] = len(BL.missing_cols(model, set().union(*(set(k for k, v in r.items() if v is not None)
                                                                         for r in re_))))
            nt = BL.healthy(model, ne, "this", warnings=warn)
            for h in HS:
                es = list(P[h].values())
                xnull[h] = {c: sum(1 for e in es if e["_x"].get(c) is None) for c in xcols} if es else {}
                xnull[h]["rows"] = len(es)
                xnull[h]["lean>0"] = sum(1 for e in es if e["lean"])
                xnull[h]["trig"] = sum(1 for e in es if e.get("trig") not in (None, 1.0))
                xnull[h]["hi_line"] = sum(1 for e in es if e.get("hi_line"))
                xnull[h]["recipe"] = sorted({e["recipe"] for e in es})
            PN = {}
            if nested:
                TB.picks = stored
                exp2, _ = TB.fit(pos, s, w, I=I)
                m2 = BM.load(TB.write(exp2, tmp), build=(s, w))
                PN = {1: BL.healthy(m2, [dict(r, **(g0.get(r["pid"]) or {})) for r in rg], "this")}
                for h in HS[1:]:
                    re_ = fut_rows(F, h, "est")
                    PN[h] = BL.healthy(m2, re_, "this") if re_ else {}
            dmax = 0.0
            for p in wrow:
                a, b = h1.get(p), h0.get(p)
                if b is None:
                    continue
                k = f"{s}|{w}|{p}"
                o = old.get(k)
                if o:
                    for x, y in ((a and a["median"], o["N"] and o["N"][0]), (a and a["mean"], o["N"] and o["N"][1]),
                                 (b["median"], o["neu"][0]), (b["mean"], o["neu"][1])):
                        if (x is None) != (y is None):
                            dmax = float("inf")
                        elif x is not None:
                            dmax = max(dmax, abs(x - y))
                c1, c2 = lt.get(p), ll.get(p)
                out[k] = {
                    "old": o, "N": [a["median"], a["mean"], a["median_raw"]] if a else None,
                    "neu": [b["median"], b["mean"]],
                    "L_this": [c1.get("median"), c1.get("mean"), c1.get("recipe")] if c1 else None,
                    "L_later": [c2.get("median"), c2.get("mean")] if c2 else None,
                    "this0": fin(t0[p]) if p in t0 else None,
                    "P": {h: fin(P[h][p]) for h in HS if p in P[h]},
                    "PC": {h: fin(PC[h][p]) for h in PC if p in PC[h]},
                    "NT": fin(nt[p]) if p in nt else None,
                    "RO": {"N": recipe_only(a, "next") if a else None, "neu": recipe_only(b, "neutral")},
                    "PN": {h: fin(PN[h][p]) for h in PN if p in PN[h]},
                    "own": own.get(k), "team0": wrow[p].get("team"), "team1": nxt[p].get("team") if p in nxt else None}
            info[w] = {"rows": len(wrow), "next": len(h1), "neutral": len(h0), "primary": {h: len(P[h]) for h in HS},
                       "closing": {h: len(PC[h]) for h in PC}, "old_keys": sum(1 for p in wrow if f"{s}|{w}|{p}" in old),
                       "control_max_abs_diff": dmax, "x": xnull, "missing_cols_est": miss,
                       "warnings": sorted(set(warn))[:5], "s": round(time.time() - t, 1)}
            print(pos, s, w, json.dumps({k: info[w][k] for k in ("rows", "next", "primary", "control_max_abs_diff", "s")}),
                  json.dumps(xnull[2]) if w == W0 else "", flush=True)
        _put(f_out, {"info": info, "vals": out})


def summary():
    tot = {}
    for pos in POS:
        for s in SEASONS:
            f = OUT / f"fm_{pos}_{s}.json"
            if not f.exists():
                print("MISSING", f.name)
                continue
            d = json.loads(f.read_text())
            ws = [v for k, v in d["info"].items() if k.isdigit()]
            row = {"origins": len(ws), "player_origins": len(d["vals"]),
                   "control_max_abs_diff": max((w["control_max_abs_diff"] for w in ws), default=None),
                   "old_keys": sum(w["old_keys"] for w in ws),
                   "primary": {h: sum(1 for v in d["vals"].values() if str(h) in v["P"] or h in v["P"]) for h in HS},
                   "closing": {h: sum(1 for v in d["vals"].values() if str(h) in v["PC"]) for h in HS[1:]},
                   "nested": sum(1 for v in d["vals"].values() if v["PN"]),
                   "own": sum(1 for v in d["vals"].values() if v["own"]),
                   "recipes": sorted({r for w in ws for h in w["x"].values() for r in h.get("recipe", [])}),
                   "fit_s": round(sum(w["s"] for w in ws))}
            tot[f"{pos}_{s}"] = row
            print(pos, s, json.dumps(row))
    _put(OUT / "summary.json", tot)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "rows":
        for x in sys.argv[2].split(","):
            rows(int(x))
    elif cmd == "score":
        score(sys.argv[2], tuple(int(x) for x in sys.argv[3].split(",")) if len(sys.argv) > 3 else SEASONS)
    else:
        summary()
