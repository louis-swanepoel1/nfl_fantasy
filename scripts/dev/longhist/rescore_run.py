"""Longer history, step 6: the scoring behind rescore.py (research only; numpy). See rescore.py for the commands.

Unrounded per-season comparisons (stats.paired_diff, clustered by team-game) feed protocol.verdict (six seasons)
and the patched protocol's verdict (wide; pre-2021 seasons pooled only). The harness's own rounded tables
(own_model_eval.by_pos_season) are computed beside them for the two acceptance checks: the control against itself
is exactly 0 in every scored season, and the 2021-26 seasons inside the wide window equal the six-season table.
"""
from __future__ import annotations

import gzip
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rescore import ARM_H, OUT, RB_OFF, RES, ROOT, SIX, log

import calibrate as C  # noqa: E402
import history_window as HW  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import pairwise as PW  # noqa: E402
import patched  # noqa: E402
import protocol as P  # noqa: E402
from stats import paired_diff  # noqa: E402

W = HW.Window("wide")
SPLIT_FIELDS = ("vol", "vacated", "qb_good_pts", "qb_vol_pts", "qb_up_pts")   # every field the RB split moves
BARS = {"RB": 0.95, "WR": 0.95, "TE": 0.95, "QB": 0.80, "K": 0.80, "DEF": 0.80}
PREDICTED = {"RB": 0.87, "WR": 0.87, "TE": 0.87, "QB": 0.67, "K": 0.67, "DEF": 0.67}
RB_SOUND = ("a back's target share has a long memory and his carry share a short one; the share itself is predicted "
            "better (reports/research_share_games.md)")


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, float) and math.isnan(o):
        return None
    return o


def save(key: str, res: dict) -> None:
    got = json.loads(RES.read_text()) if RES.exists() else {}
    got[key] = _clean(res)
    RES.write_text(json.dumps(got, indent=1, sort_keys=True) + "\n")


# ----------------------------------------------------------------------------- comparisons (unrounded)
def cmp_rows(D, a, b, m) -> dict:
    m = m & ~np.isnan(a) & ~np.isnan(b)
    if not m.any():
        return {"n": 0}
    d = paired_diff((a[m] - D.actual[m]).tolist(), (b[m] - D.actual[m]).tolist(), D.cluster[m].tolist())
    return {"n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"], "gain": d["mean"], "se": d["se"], "z": d["z"],
            "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}


def per_season(D, a, b, m, seasons) -> dict:
    out = {}
    for s in seasons:
        c = cmp_rows(D, a, b, m & (D.season == s))
        if c.get("n"):
            out[s] = c
    return out


def pool(per: dict, weights: dict | None = None) -> dict:
    """Equal weights (or `weights`, normalised) over independent seasons: gain = sum w g, SE = sqrt(sum w^2 SE^2)."""
    ss = sorted(per)
    w = {s: (weights[s] if weights else 1.0) for s in ss}
    tw = sum(w.values())
    gain = sum(w[s] * per[s]["gain"] for s in ss) / tw
    mae = sum(w[s] * per[s]["mae_a"] for s in ss) / tw
    se = math.sqrt(sum((w[s] * per[s]["se"]) ** 2 for s in ss)) / tw
    return {"gain": gain, "se": se, "z": (gain / se if se else (0.0 if gain == 0 else None)), "pct": gain / mae,
            "pct_se": se / mae, "mae_a": mae, "mae_b": sum(w[s] * per[s]["mae_b"] for s in ss) / tw,
            "n": sum(per[s]["n"] for s in ss), "seasons": len(ss),
            "effective_seasons": tw ** 2 / sum(v ** 2 for v in w.values())}


def season_rows(per: dict) -> dict:
    return {s: {"pct": d["pct"], "z": d["z"], "n": d["n"], "gain": d["gain"], "se": d["se"],
                "win_or_tie": bool(P.wins_or_ties(d))} for s, d in sorted(per.items())}


def pick_right(D, pred, control, m, seasons, top=24) -> dict:
    """scripts/pairwise.py on the control's top `top` rows of each week (the same rows for every arm)."""
    rows = []
    idx = np.where(m & np.isin(D.season, seasons) & ~np.isnan(pred) & ~np.isnan(control))[0]
    groups = {}
    for i in idx:
        groups.setdefault((int(D.season[i]), int(D.week[i])), []).append(i)
    for g, ii in groups.items():
        ii = sorted(ii, key=lambda i: (-control[i], i))[:top]
        rows += [(g, float(pred[i]), float(D.actual[i])) for i in ii]
    h = PW.hit_rate(rows)
    return {"pairs": h["pairs"], "hit": h["hit"], "close_pairs": h["close_pairs"], "close_hit": h["close_hit"]}


def paths(per: dict, pos: str, subset6=None, subsetw=None, sound=None) -> dict:
    """The verdict on both windows, and the three window diagnostics, from one per-season table."""
    PP = patched.load()
    seas = [s for s in W.seasons_for(pos) if s in per]
    six = {s: per[s] for s in SIX if s in per}
    pre = W.pooled_only(seas)
    v6 = P.verdict(six, subset=subset6, sound=sound)
    vw = PP.verdict({s: per[s] for s in seas}, subset=subsetw, sound=sound, seasons=tuple(seas), pooled_only=pre)
    vall = PP.verdict({s: per[s] for s in seas}, subset=subsetw, sound=sound, seasons=tuple(seas), pooled_only=[])
    pw, p6 = pool({s: per[s] for s in seas}), pool(six)
    k_all = sum(1 for s in seas if P.wins_or_ties(per[s]))
    need_all = P.seasons_needed(len(seas))
    block6 = [s for s in six if P.clearly_worse(six[s]["z"])]
    z, pct = pw["z"], pw["pct"]
    count_ok = k_all >= need_all
    sub_ok = subsetw is None or subsetw.get("z") is None or subsetw["z"] >= P.SOUND_Z
    if block6:
        path_c = None
    elif z is not None and z > P.SE_BAR and pct >= P.MIN_PCT and count_ok:
        path_c = "2-SE"
    elif z is not None and z > P.SE_BAR and count_ok:
        path_c = "small win"
    elif sound and z is not None and z >= P.SOUND_Z and sub_ok:
        path_c = "sound"
    else:
        path_c = None
    dec = {s: P.POLICY_DECAY ** (max(seas) - s) for s in seas}
    pd_ = pool({s: per[s] for s in seas}, dec)
    brief = lambda v: {"path": v["path"], "adopt": v["adopt"], "wins_or_ties": v["wins_or_ties"],      # noqa: E731
                       "seasons_needed": v.get("seasons_needed"), "watch": v.get("watch"),
                       "season_block": [b["season"] for b in v.get("season_block") or []],
                       "two_se": v["two_se"], "small_win": v["small_win"], "reasons": v["reasons"]}
    return {"six": dict(brief(v6), pooled=p6), "wide": dict(brief(vw), pooled=pw, pooled_only=pre),
            "se_ratio": pw["se"] / p6["se"] if p6["se"] else None,
            "pct_se_ratio": pw["pct_se"] / p6["pct_se"] if p6["pct_se"] else None,
            "se_ratio_bar": BARS[pos], "se_ratio_predicted": PREDICTED[pos],
            "se_ratio_ok": bool(p6["se"] and pw["se"] / p6["se"] <= BARS[pos]),
            "seasons": season_rows({s: per[s] for s in seas}),
            "diag": {"wide_all_seasons_block": dict(brief(vall), blocks_pre2021=[b["season"] for b in vall.get("season_block") or []
                                                                                 if b["season"] < HW.POOLED_ONLY_BEFORE]),
                     "wide_pre2021_in_count": {"wins_or_ties": k_all, "of": len(seas), "needed": need_all,
                                               "count_ok": count_ok, "path": path_c,
                                               "wins_or_ties_2021_on": vw["wins_or_ties"],
                                               "needed_2021_on": vw.get("seasons_needed")},
                     "wide_decay_0.7": {"pooled": pd_, "se_vs_wide_equal": pd_["se"] / pw["se"] if pw["se"] else None,
                                        "se_vs_six_equal": pd_["se"] / p6["se"] if p6["se"] else None}}}


def harness_checks(D, a, b, pos, mask=None) -> dict:
    """Control exactly 0 in every scored season of the wide window; the wide table's 2021-26 seasons equal the
    six-season harness's table (own_model_eval.by_pos_season, window None) on the same predictions."""
    ctl = E.by_pos_season(D, b, b, positions=(pos,), mask=mask, window=W)[pos]
    zero = all(v["gain"] == 0 and v["se"] == 0 for v in ctl["seasons"].values()) and ctl["pooled"]["gain"] == 0 \
        and ctl["pooled"]["se"] == 0
    tw = E.by_pos_season(D, a, b, positions=(pos,), mask=mask, window=W)[pos]["seasons"]
    today = ~D.is_wide
    a6, b6 = np.where(today, a, np.nan), np.where(today, b, np.nan)
    t6 = E.by_pos_season(D, a6, b6, positions=(pos,), mask=mask)[pos]["seasons"]
    return {"control_zero_every_season": bool(zero), "control_seasons": sorted(ctl["seasons"]),
            "six_equals_wide_2021_26": {s: tw.get(s) for s in SIX} == {s: t6.get(s) for s in SIX}}


def events(D, rows, a, b, m, pos) -> dict:
    """scripts/own_views.py's event subsets on both windows (paired, clustered by team-game)."""
    import own_views as V
    ev = {i: V.events(rows[i]) for i in np.where(m & (D.pos == pos) & ~np.isnan(a) & ~np.isnan(b))[0]}
    out = {}
    for name in ("qb_change", "teammate_out", "returner", "new_team"):
        k = np.zeros(D.n, bool)
        k[[i for i, e in ev.items() if e[name]]] = True
        out[name] = {}
        for label, seas in (("six", SIX), ("wide", W.seasons_for(pos))):
            c = cmp_rows(D, a, b, k & np.isin(D.season, seas))
            out[name][label] = {x: c.get(x) for x in ("n", "pct", "z")}
    return out


def control_pred(D, pos, n_today):
    """Today's Base on the wide window at one position, re-walked here and checked against the saved wide control
    (wide_check.py control) and, on 2021-26, against the six-season harness's own walk (default_new.npz)."""
    cols = E.Cols(D)
    t = time.time()
    on = E.walk_window(D, cols, lambda p: OM.FEATURES[p], W, positions=(pos,))
    secs = time.time() - t
    saved = np.load(OUT / "pred_wide_control.npy")
    k = D.pos == pos
    six = np.load(OUT / "default_new.npz", allow_pickle=False)["base"]
    k6 = k[:n_today] & np.isin(D.season[:n_today], SIX)
    chk = {"equals_saved_wide_control": bool(np.array_equal(on[k], saved[k], equal_nan=True)),
           "equals_six_season_walk_2021_26": bool(np.array_equal(on[:n_today][k6], six[k6], equal_nan=True)),
           "walk_seconds": round(secs, 1)}
    log(pos, "control", chk)
    return on, chk


# ----------------------------------------------------------------------------- 1. RB share split, Base alone
def _key(r):
    return (r["season"], r["week"], str(r.get("sleeper_id") or ""), r["pos"], r.get("name"), r.get("team"))


def _wkey(r):
    return (r["season"], r["week"], r.get("gsis") or r.get("sleeper_id") or r.get("team"), r["pos"], r.get("name"))


def rb_off_rows(rows) -> tuple[list, dict]:
    """The window's rows with the RB share split off: every RB row from 2018 takes SPLIT_FIELDS from the off arm
    (2020-26 today's rows: the 25 Dec run's arm H packs and 2026 cache; 2018-20 wide rows: rebuilt with
    model.SHARE_SPLIT_POS = WR, TE). Nothing else differs between the arms (checked on the wide rebuilds: only
    these five fields move, on RB rows only, and no om_* field)."""
    H = {}
    for y in range(2020, 2026):
        for r in json.loads(gzip.decompress((ARM_H / "data" / "training" / f"rows_{y}.json.gz").read_bytes())):
            if r["pos"] == "RB":
                H[_key(r)] = r
    weeks26 = []
    for f in sorted((ARM_H / ".cache").glob("matrix_rows_2026_*.json")):
        weeks26.append(int(f.stem[-2:]))
        for r in json.loads(f.read_text()):
            if r["pos"] == "RB":
                H[_key(r)] = r
    Hw = {}
    footprint = {}
    for y in (2018, 2019, 2020):
        off = json.loads(gzip.decompress((RB_OFF / f"rows_{y}.json.gz").read_bytes()))
        on = json.loads(gzip.decompress((OUT / f"rows_{y}.json.gz").read_bytes()))
        assert [_wkey(r) for r in off] == [_wkey(r) for r in on], f"{y}: off and on rebuilds hold different rows"
        for ra, rb in zip(off, on):
            for q in set(ra) | set(rb):
                if ra.get(q) != rb.get(q):
                    footprint[f"{ra['pos']}.{q}"] = footprint.get(f"{ra['pos']}.{q}", 0) + 1
            if ra["pos"] == "RB":
                Hw[_wkey(ra)] = ra
    assert all(k.split(".")[0] == "RB" and k.split(".")[1] in SPLIT_FIELDS for k in footprint), footprint
    out, st = [], {"moved": 0, "rb_rows": 0, "no_off_row": 0, "other_fields_differ_in_arm_H": {},
                   "arm_H_2026_weeks": weeks26, "footprint_wide_2018_20": footprint}
    missing = np.zeros(len(rows), bool)
    for i, r in enumerate(rows):
        if r["pos"] != "RB" or r["season"] < 2018:
            out.append(r)
            continue
        h = Hw.get(_wkey(r)) if r.get("_wide") else H.get(_key(r))
        st["rb_rows"] += 1
        if h is None:
            st["no_off_row"] += 1
            missing[i] = True
            out.append(r)
            continue
        if not r.get("_wide"):
            for q in set(h) | set(r):
                if q not in SPLIT_FIELDS and not q.startswith("om_") and q in h and q in r and h[q] != r[q]:
                    st["other_fields_differ_in_arm_H"][q] = st["other_fields_differ_in_arm_H"].get(q, 0) + 1
        x = dict(r)
        for q in SPLIT_FIELDS:
            if q in h:
                x[q] = h[q]
            else:
                x.pop(q, None)
        st["moved"] += x != r
        out.append(x)
    st["missing_by_season"] = {int(s): int((missing & (np.array([r["season"] for r in rows]) == s)).sum())
                               for s in sorted({r["season"] for r, m in zip(rows, missing) if m})}
    return out, st, missing


def rb() -> dict:
    pos = "RB"
    D, cols, rows = E.window_data(W)
    n_today = int((~D.is_wide).sum())
    on, chk = control_pred(D, pos, n_today)
    off_rows, st, missing = rb_off_rows(rows)
    log("off rows", {k: v for k, v in st.items() if k != "footprint_wide_2018_20"})
    Doff = C.Data(off_rows, C.opponents())
    Doff.is_wide = D.is_wide
    off = E.walk_window(Doff, E.Cols(Doff), lambda p: OM.FEATURES[p], W, positions=(pos,))
    np.save(OUT / "rescore_rb_off.npy", off)
    np.save(OUT / "rescore_rb_on.npy", on)
    m = D.graded & Doff.graded & E.scored_rows(D, W) & (D.pos == pos) & ~missing
    seas = W.seasons_for(pos)
    per = per_season(D, off, on, m, seas)
    moved = np.abs(D.col("vol") - Doff.col("vol")) >= 0.05
    early = cols.col("om_g") < 4
    sub = {name: {"six": cmp_rows(D, off, on, m & k & np.isin(D.season, SIX)),
                  "wide": cmp_rows(D, off, on, m & k & np.isin(D.season, seas))}
           for name, k in (("vol_moved_0.05", moved), ("first_four_games", early))}
    res = paths(per, pos, sub["vol_moved_0.05"]["six"], sub["vol_moved_0.05"]["wide"], RB_SOUND)
    res.update(
        what=("Base (own_model) alone at RB, split off (A) against on (B, today's rows). The recorded decision was "
              "scored on the Blend's served number; the Blend cannot be scored before 2020, so this is its Base "
              "member only."),
        control=chk, checks=harness_checks(D, off, on, pos, mask=Doff.graded & ~missing), off_rows=st,
        subsets=sub,
        pick_right={arm: {win: pick_right(D, p, on, m, ss) for win, ss in (("six", SIX), ("wide", seas))}
                    for arm, p in (("off", off), ("on", on))},
        events=events(D, rows, off, on, m, pos),
        recorded={"blend_served": {"pct": -8.256e-05, "z": -0.595, "n": 7967, "path": "sound"},
                  "base_member_alone": {"pct": -6.488e-05, "z": -0.408, "n": 7717,
                                        "seasons_z": {"2021": -0.11, "2022": -0.87, "2023": -0.90, "2024": 0.27,
                                                      "2025": -0.55, "2026": 1.91}},
                  "source": "reports/rb_split_on.md (blend frame, 2021 to 2026 Week 15)"})
    save("rescore_rb_split", res)
    show("rescore_rb_split", res)
    return res


# ----------------------------------------------------------------------------- 3. QB own model
class WideScheme(C.Scheme):
    """matrix.fit's season weights for a pre-2021 fit: model.ramp_share from the wide window's first fit season,
    six-season cut lifted (as own_model_eval.walk_window weights the Base's pre-2021 fits)."""

    def __init__(self, current: int, first: int):
        super().__init__(name=f"wide {first}", live_ramp=True)
        self.current, self.first = current, first

    def share(self, back, cur_weeks):
        from model import ramp_share
        with E.lifted_cut():
            return np.array([ramp_share(self.current - int(b), self.current, cur_weeks, first=self.first)
                             for b in back])


def matrix_own_early(D, pos="QB", design="own") -> np.ndarray:
    """calibrate.walk's own steps (fit, median offsets, the backup-QB hook) for the wide window's pre-2021 seasons:
    the matrix design fitted on the wide rows from the position's first fit season."""
    out = np.full(D.n, np.nan)
    wide = D.is_wide
    sp = C.design_fn(design)(pos)
    positions, names = sp[0], list(sp[1])
    f = W.fit_from(pos)
    for s in [y for y in W.seasons_for(pos) if y < HW.POOLED_ONLY_BEFORE]:
        sch = WideScheme(s, f)
        for w in C.proto_weeks(s):
            test = D.graded & wide & (D.season == s) & (D.week == w) & (D.pos == pos)
            if not test.any():
                continue
            train = wide & (D.season >= f) & ((D.season < s) | ((D.season == s) & (D.week < w)))
            m = C.fit_np(D, train, positions, s, names, sch, 1.0)
            pred = C.predict_np(D, m, test)
            if sp[3] and m is not None:
                pred = C.apply_offsets(D, pred, test, C.median_offsets(D, train, m, positions, s))
                if pos == "QB" and C.QB_BACKUP_HOOK and sp[4]:
                    pred = np.where(D.qb_backup[test], D.qb_own_raw[test], pred)
            out[test] = pred
    return out


def qb() -> dict:
    pos = "QB"
    D, cols, rows = E.window_data(W)
    n_today = int((~D.is_wide).sum())
    om, chk = control_pred(D, pos, n_today)
    # the six-season harness, as own_model_eval.main runs it (today's rows only)
    D6 = C.Data(rows[:n_today], C.opponents())
    t = time.time()
    base = E.baselines(D6, log=log)
    live6, own6 = base["preds"]["live"], base["preds"]["own"]
    log(f"baselines {time.time() - t:.0f}s; live QB designs {({y: v.get('QB') for y, v in base['rolling'].items()})}")
    om6 = om[:n_today]
    t_live = E.by_pos_season(D6, live6, om6, positions=(pos,))[pos]
    sv = OM.switch_verdict(t_live["seasons"])
    rec = json.loads((ROOT / "reports" / "own_model.json").read_text())
    rec_live = rec["tables"]["own_model_vs_live"][pos]
    rec_own = rec["tables"]["own_model_vs_own"][pos]
    t_own6 = E.by_pos_season(D6, own6, om6, positions=(pos,))[pos]
    # wide: matrix "own" (no Sleeper factor) against own_model, 2013-2026
    own = np.full(D.n, np.nan)
    own[:n_today] = own6
    early = matrix_own_early(D, pos, "own")
    own[D.is_wide] = early[D.is_wide]
    np.save(OUT / "rescore_qb_matrix_own.npy", own)
    live = np.full(D.n, np.nan)
    live[:n_today] = live6
    m = D.graded & E.scored_rows(D, W) & (D.pos == pos)
    seas = W.seasons_for(pos)
    per = per_season(D, own, om, m, seas)
    per_live = per_season(D, live, om, m, SIX)
    res = paths(per, pos)
    sv_own6 = OM.switch_verdict({s: per[s] for s in SIX})
    pw = res["wide"]["pooled"]
    k21 = sum(1 for s in SIX if P.wins_or_ties(per[s]))
    wide_switch = {"pooled_loss_ok": pw["pct"] >= -OM.SWITCH_MAX_LOSS, "pooled_z_ok": pw["z"] >= OM.SWITCH_Z,
                   "wins_or_ties_2021_on": k21, "needed": P.MIN_SEASONS,
                   "season_block_2021_on": [s for s in SIX if P.clearly_worse(per[s]["z"])]}
    wide_switch["switch"] = bool(wide_switch["pooled_loss_ok"] and wide_switch["pooled_z_ok"] and k21 >= P.MIN_SEASONS
                                 and not wide_switch["season_block_2021_on"])
    res.update(
        what=("QB. The live design reads Sleeper's projection in 2021 (helped) and 2023-26 (all), so it cannot be "
              "fitted before 2020. Scored instead on both windows: the matrix 'own' design (the same factors without "
              "Sleeper's, median-calibrated, backup-QB hook) (A) against own_model (B). The live design itself is "
              "reproduced on six seasons only."),
        control=chk, checks=harness_checks(D, own, om, pos),
        six_live_design={"reproduced": {"pooled": pool(per_live), "table_pooled": t_live["pooled"],
                                        "seasons": season_rows(per_live),
                                        "switch": sv["switch"], "reasons": sv["reasons"],
                                        "wins_or_ties": sv["wins_or_ties"]},
                         "recorded": {"pooled": rec_live["pooled"], "switch": rec["switch"][pos]["switch"],
                                      "source": "reports/own_model.json tables.own_model_vs_live"},
                         "table_equals_recorded": _clean(t_live["seasons"]) == {str(k): v for k, v in rec_live["seasons"].items()}
                         or {str(k): v for k, v in _clean(t_live["seasons"]).items()} == rec_live["seasons"],
                         "pick_right": {arm: pick_right(D, p, om, m, SIX) for arm, p in (("live", live), ("own_model", om))}},
        six_own_design_recorded={"pooled": rec_own["pooled"], "table_pooled": t_own6["pooled"],
                                 "table_equals_recorded": {str(k): v for k, v in _clean(t_own6["seasons"]).items()} == rec_own["seasons"]},
        switch_rule={"six_own_design": {"switch": sv_own6["switch"], "reasons": sv_own6["reasons"],
                                        "wins_or_ties": sv_own6["wins_or_ties"]},
                     "wide_own_design": wide_switch},
        pick_right={arm: {win: pick_right(D, p, om, m, ss) for win, ss in (("six", SIX), ("wide", seas))}
                    for arm, p in (("matrix_own", own), ("own_model", om))},
        events=events(D, rows, own, om, m, pos))
    save("rescore_qb_own", res)
    show("rescore_qb_own", res)
    return res


def show(name, r):
    f = lambda p: f"{100 * p['pct']:+.3f}% SE {100 * p['pct_se']:.3f} z {p['z']:+.2f} n {p['n']}"    # noqa: E731
    log(name, "| six", f(r["six"]["pooled"]), "path", r["six"]["path"], "| wide", f(r["wide"]["pooled"]), "path",
        r["wide"]["path"], "| SE ratio", round(r["se_ratio"], 3), "bar", r["se_ratio_bar"], "| checks", r["checks"])
    log(" seasons", {s: (round(100 * d["pct"], 3), round(d["z"], 2)) for s, d in r["seasons"].items()})
    log(" pick-right", r.get("pick_right"))
    log(" diag", json.dumps(_clean(r["diag"]))[:900])


# ----------------------------------------------------------------------------- window checks, saved tables, registry
EXTRA = ("se_ratio_ridge_x2",
         "Diagnostic, added 26 Dec before reading it: the pooled SE ratio wide / 2021-26 at each position for the "
         "harness-check arm of section 2 (the control with every ridge penalty doubled; no decision, never "
         "adoptable), from the saved predictions .cache/longhist/pred_wide_control.npy and pred_wide_alt.npy. It "
         "shows whether a comparison that moves every row meets the primary's SE bars (0.95 RB/WR/TE, 0.80 "
         "QB/K/DEF) where the four decisions cannot all be scored.")


def _reg():
    return P.Registry(P.REGISTRY_DIR / "longer_history.jsonl")


def _synthetic(z_bad: float, where: int) -> dict:
    per = {}
    for s in range(2019, 2027):
        g = 0.02 if s != where else z_bad * 0.005
        per[s] = {"gain": g, "se": 0.005, "z": g / 0.005, "mae_a": 5.0, "mae_b": 5.0 - g, "n": 1200, "pct": g / 5.0}
    return per


def _saved_verdict(seasons: dict, subset=None, sound=None) -> dict:
    v = P.verdict(seasons, subset=subset, sound=sound)
    p = v["pooled"]
    return {"path": v["path"], "adopt": v["adopt"], "wins_or_ties": v["wins_or_ties"], "pooled_pct": p["pct"],
            "pooled_z": p["z"], "pooled_se": p["se"], "season_block": [b["season"] for b in v["season_block"]],
            "z_by_season": {s: P._z(d) for s, d in seasons.items()}}


def diag() -> dict:
    PP = patched.load()
    reg = _reg()
    if reg.entry("longer_history", EXTRA[0]) is None:
        reg.register("longer_history", EXTRA[0], EXTRA[1], primary=False)
    D, cols, rows = E.window_data(W)
    base, alt = np.load(OUT / "pred_wide_control.npy"), np.load(OUT / "pred_wide_alt.npy")
    # condition 1: the control against itself, every scored season, every position
    ctl = E.by_pos_season(D, base, base, window=W)
    c1 = {p: {"seasons": sorted(ctl[p]["seasons"]),
              "zero": all(v["gain"] == 0 and v["se"] == 0 for v in ctl[p]["seasons"].values())
              and ctl[p]["pooled"]["gain"] == 0 and ctl[p]["pooled"]["se"] == 0} for p in E.POSITIONS}
    # condition 2: 2021-26 inside the wide window equals the six-season harness (the ridge x2 arm, every position)
    today = ~D.is_wide
    tw = E.by_pos_season(D, base, alt, window=W)
    t6 = E.by_pos_season(D, np.where(today, base, np.nan), np.where(today, alt, np.nan))
    c2 = {p: {s: tw[p]["seasons"].get(s) for s in SIX} == {s: t6[p]["seasons"].get(s) for s in SIX}
          for p in E.POSITIONS}
    res = json.loads(RES.read_text())
    c2["rescore_rb_split"] = res["rescore_rb_split"]["checks"]["six_equals_wide_2021_26"]
    c2["rescore_qb_own"] = res["rescore_qb_own"]["checks"]["six_equals_wide_2021_26"]
    # the extra diagnostic: SE ratio of an arm that moves every row
    ridge = {}
    for p in E.POSITIONS:
        m = D.graded & E.scored_rows(D, W) & (D.pos == p)
        per = per_season(D, base, alt, m, W.seasons_for(p))
        pw, p6 = pool(per), pool({s: per[s] for s in SIX})
        ridge[p] = {"se_six": p6["se"], "se_wide": pw["se"], "se_ratio": pw["se"] / p6["se"],
                    "pct_se_ratio": pw["pct_se"] / p6["pct_se"], "bar": BARS[p], "predicted": PREDICTED[p],
                    "ok": pw["se"] / p6["se"] <= BARS[p], "six_pct": p6["pct"], "six_z": p6["z"], "wide_pct": pw["pct"],
                    "wide_z": pw["z"], "se_by_season": {s: per[s]["se"] for s in per},
                    "n_by_season": {s: per[s]["n"] for s in per}}
    # condition 4: a synthetic pre-2021 season at z < -2 never blocks alone; the same season at 2021+ does
    seas = tuple(range(2019, 2027))
    c4 = {}
    for where in (2019, 2020, 2021, 2023, 2026):
        per = _synthetic(-3.0, where)
        v = PP.verdict(per, seasons=seas, pooled_only=W.pooled_only(seas))
        c4[where] = {"blocks": [b["season"] for b in PP.season_check(per, pooled_only=W.pooled_only(seas))],
                     "path": v["path"]}
    c4_ok = all((not c4[s]["blocks"]) == (s < HW.POOLED_ONLY_BEFORE) for s in c4)
    # the two decisions that cannot be re-walked before 2021: their saved six-season tables through today's rule
    td = json.loads((ROOT / "reports" / "research_teammate_doubt.json").read_text())
    hm = td["hurt"]["hurt_mix"]["ALL"]
    hs = {int(s): dict(d, mae_a=d["gain"] / d["pct"] if d["pct"] else 4.6, mae_b=0.0) for s, d in hm["seasons"].items()}
    qd = td["mix"]["mix_p_play"]["ALL"]
    mate = {"hurt_mix_saved": {"pooled": hm["pooled"], "targeted": hm["targeted"], "recorded_path": hm["verdict"]["path"],
                               "todays_rule_on_saved_table": _saved_verdict(hs, subset=hm["targeted"])},
            "doubt_mix_saved": {"pooled": qd["pooled"]}}
    lw = json.loads((ROOT / "reports" / "later_weeks_r1_flat_wr.json").read_text())
    leg = lw["decision"]["legs"]["mean"]
    ls = {int(s): {"gain": v[0], "se": v[0] / v[1], "z": v[1], "mae_a": 100.0, "mae_b": 100.0 - v[0], "n": 1,
                   "pct": v[0] / 100.0} for s, v in leg["seasons"].items()}
    later = {"saved_mean_leg": {k: leg.get(k) for k in ("loss", "path", "pooled_pct", "pooled_z", "mae_pts",
                                                        "wins_or_ties", "seasons")},
             "todays_rule_on_saved_table": _saved_verdict(ls)}
    out = {"condition_1_control_zero": c1, "condition_2_six_equal": c2, "condition_4_synthetic": c4,
           "condition_4_ok": c4_ok, "se_ratio_ridge_x2": ridge, "mate_doubt": mate, "later_lean": later}
    save("diag", out)
    log("c1", {p: v["zero"] for p, v in c1.items()}, "c2", c2, "c4", c4, c4_ok)
    log("ridge", {p: (round(v["se_ratio"], 3), round(v["pct_se_ratio"], 3)) for p, v in ridge.items()})
    log("mate", json.dumps(_clean(mate))[:900])
    log("later", json.dumps(_clean(later))[:900])
    return out


def _brief(r: dict) -> dict:
    f = lambda w: {"pct": r[w]["pooled"]["pct"], "pct_se": r[w]["pooled"]["pct_se"], "se_pts": r[w]["pooled"]["se"],   # noqa: E731
                   "z": r[w]["pooled"]["z"], "n": r[w]["pooled"]["n"], "path": r[w]["path"],
                   "wins_or_ties": r[w]["wins_or_ties"], "season_block": r[w]["season_block"]}
    return {"what": r["what"], "six": f("six"), "wide": dict(f("wide"), pooled_only=r["wide"]["pooled_only"]),
            "se_ratio": r["se_ratio"], "se_ratio_bar": r["se_ratio_bar"], "se_ratio_predicted": r["se_ratio_predicted"],
            "se_ratio_ok": r["se_ratio_ok"],
            "seasons_pct_z": {s: [d["pct"], d["z"]] for s, d in r["seasons"].items()},
            "pick_right": r["pick_right"], "checks": r["checks"], "control": r["control"]}


def record() -> dict:
    """Every registered variant gets its result (or its 'not computable', with the reason)."""
    res = json.loads(RES.read_text())
    rb_, qb_, dg = res["rescore_rb_split"], res["rescore_qb_own"], res["diag"]
    reg = _reg()
    R = lambda v, x: reg.record("longer_history", v, _clean(x))     # noqa: E731
    nb = ("not computable before 2021: the candidate is (1 - b) x the Blend's later week + b x Base, and the Blend "
          "(feature store from 2019, ranks from 2020, served 2021 on) has no number before 2021; no Base-only "
          "analogue exists because the decision is the share between the two. Six seasons not re-walked here: the "
          "frame's inputs (.cache/blend_recheck) are not in this worktree.")
    nm = ("not re-walked. Wide: the adopted part (hurt-pending mate) needs the hurt family's chance of playing, fitted "
          "on earlier seasons of returns data that start in 2020 (returns_fit.FIRST_SEASON), so its first chance is "
          "for 2021: 2019-20 cannot be scored. The Questionable/Doubtful part could go back to 2019 (p_play exists) "
          "but was not run: it needs every week 2019-26 rebuilt with each key teammate forced out and in "
          "(research_teammate_doubt.py rows, no saved copy; about 20 minutes plus a wide version of its walk). Six "
          "seasons: the saved per-season table through today's rule.")
    out = {
        "rescore_rb_split": R("rescore_rb_split", dict(_brief(rb_), subsets=rb_["subsets"], recorded=rb_["recorded"],
                                                         off_rows=rb_["off_rows"], events=rb_["events"])),
        "rescore_qb_own": R("rescore_qb_own", dict(_brief(qb_), six_live_design=qb_["six_live_design"],
                                                     six_own_design_recorded=qb_["six_own_design_recorded"],
                                                     switch_rule=qb_["switch_rule"], events=qb_["events"])),
        "rescore_later_lean": R("rescore_later_lean", dict(dg["later_lean"], status=nb)),
        "rescore_mate_doubt": R("rescore_mate_doubt", dict(dg["mate_doubt"], status=nm)),
        "six_season_control": R("six_season_control", {
            "base_control_equals_six_season_walk_2021_26": {"RB": rb_["control"], "QB": qb_["control"]},
            "tables_2021_26_equal_inside_wide": dg["condition_2_six_equal"],
            "rb_split": {"reproduced_base_alone": [rb_["six"]["pooled"]["pct"], rb_["six"]["pooled"]["z"], rb_["six"]["pooled"]["n"]],
                         "recorded_base_member": rb_["recorded"]["base_member_alone"], "path": rb_["six"]["path"],
                         "trace": "recorded on the Blend frame's rows (7,717, to 2026 Week 15, the training job's "
                                  "weekly champion); here own_model_eval's graded rows (6,885). Same sign and size."},
            "qb_live_design": qb_["six_live_design"],
            "qb_own_design": qb_["six_own_design_recorded"],
            "later_lean": dg["later_lean"], "mate_doubt": dg["mate_doubt"]}),
        "wide_all_seasons_block": R("wide_all_seasons_block", {
            "rb_split": rb_["diag"]["wide_all_seasons_block"], "qb_own": qb_["diag"]["wide_all_seasons_block"],
            "pooled_only_rule": {"rb_split": rb_["wide"]["path"], "qb_own": qb_["wide"]["path"]}}),
        "wide_pre2021_in_count": R("wide_pre2021_in_count", {
            "rb_split": rb_["diag"]["wide_pre2021_in_count"], "qb_own": qb_["diag"]["wide_pre2021_in_count"]}),
        "wide_decay_0.7": R("wide_decay_0.7", {
            "rb_split": rb_["diag"]["wide_decay_0.7"], "qb_own": qb_["diag"]["wide_decay_0.7"]}),
        "se_ratio_ridge_x2": R("se_ratio_ridge_x2", dg["se_ratio_ridge_x2"]),
    }
    c1 = all(v["zero"] for v in dg["condition_1_control_zero"].values())
    c2 = all(dg["condition_2_six_equal"].values())
    c3 = {"rescore_rb_split": {"se_ratio": rb_["se_ratio"], "bar": 0.95, "ok": rb_["se_ratio_ok"]},
          "rescore_qb_own": {"se_ratio": qb_["se_ratio"], "bar": 0.80, "ok": qb_["se_ratio_ok"]},
          "rescore_later_lean": {"se_ratio": None, "ok": None, "why": "not computable before 2021 (needs the Blend)"},
          "rescore_mate_doubt": {"se_ratio": None, "ok": None, "why": "not re-walked (hurt family from 2020)"}}
    prim = {"passes": False, "condition_1_control_zero_every_season_every_position": c1,
            "condition_2_2021_26_equal_six_season_harness": c2, "condition_3_se_ratio": c3,
            "condition_3": False, "condition_4_pre2021_never_blocks_alone": dg["condition_4_ok"],
            "why": "condition 3 fails: the RB share split's pooled SE is 1.14 times the six-season SE (bar 0.95), and "
                   "two of the four decisions cannot be scored before 2021. QB meets its bar (0.77 against 0.80).",
            "reported_no_bar": {"rb_split": _brief(rb_), "qb_own": _brief(qb_)}}
    out["wide_equal_pooled_only"] = R("wide_equal_pooled_only", prim)
    log("recorded", sorted(out))
    return out


def main(cmd: str):
    {"rb": rb, "qb": qb, "diag": diag, "record": record}[cmd]()
