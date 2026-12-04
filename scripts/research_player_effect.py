"""A point-in-time player effect on today's champion: full check (offline; numpy).
Writes reports/research_player_effect.json (the report is reports/research_player_effect.md).

    python scripts/research_player_effect.py          # the full check
    python scripts/research_player_effect.py pack     # the runtime's residual history (own_model.PE_PACK)
    python scripts/research_player_effect.py banded   # pe30_lt8, pre-registered: reports/registry/player_effect_banded.json

Research only: nothing here is read at runtime. Background: reports/research_model_structure.md (eb30)
and reports/research_model_types.md (mix_int, mix_slope) found a heavily shrunk per-player effect at WR
against the OLD champion (mean fit + shift). The champion now fits the median directly at RB, WR and TE
(own_model.FIT_MODE), so the effect is re-tested on it.

THE VARIANT, named before any run (one variant; nothing is tuned on results):
  pe30   shown number = max(champion + effect, 0), where for a row at origin (season S, week W)
           effect = n / (n + K) x (player's weighted mean residual - position's weighted mean residual)
           residual = actual - the champion's walk-forward shown number (own_model_eval.walk: each
                      week predicted by a model fitted only on earlier weeks), graded rows only
           games used: the player's graded games strictly before (S, W), in season S (weight 1) and
                      season S-1 (weight PAST_W = 0.7: the champion's past-season weight, model.RAMP_DECAY
                      = protocol.POLICY_DECAY); older games weight 0
           n = the sum of those weights; K = 30 games (as eb30)
           position's mean residual: the same weights over every graded row of the position before
                      (S, W). It is subtracted because the champion shows a median, so the mean residual
                      is above 0 for everyone; the effect is the player against his position.
           no history: effect 0. A QB shown at his backup value (qb_backup) gets no effect.
  Primary cell: WR. Secondary cells, named now and not selected afterwards: RB, TE, QB (same rule).
Named diagnostics (report only, never adopted):
  pe15, pe60   K = 15 and K = 60, to show K isn't tuned
  pe_input     the K = 30 effect as one more INPUT to the champion's fit (column "pe", every row of the
               position, 0 without history) instead of added after

Full check: rows rebuilt from raw data (research_full_checks.rebuilt_rows(False)) and compared with
the cached rebuilt rows; rolling origin 2021-26; identical graded rows; paired SEs clustered by
team-game; seasons pooled with equal weights; the no-change control must be exactly 0 and a second
champion walk must equal the first. Judged by protocol.verdict with no sound-path reason (so only the
2-SE and small-win paths can adopt). Views: own_views event subsets, the player-season view, projection
bands, and the matrix benchmark (own_model.switch_verdict).

Leak audit (in the JSON under "leak_audit"):
  1. for every row, the latest (season, week) of any residual used is strictly before the row's;
  2. poison test: every actual at or after an origin is replaced by +100 points, the champion is
     walked again for that season, and its predictions before the origin and the effects AT the origin
     must be unchanged.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import model as M  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_views as V  # noqa: E402
import research_full_checks as FC  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_player_effect.json"
PRED = CACHE / "research_player_effect_preds.npz"
PRIMARY = "WR"
SECONDARY = ("RB", "TE", "QB")
CELLS = (PRIMARY,) + SECONDARY
K = 30.0
K_DIAG = (15.0, 60.0)
PAST_W = M.RAMP_DECAY          # 0.7: a previous-season game against a current-season one
POISON = ((2026, 8), (2023, 10))
BANDS = ((0, 5), (5, 9), (9, 12), (12, 15), (15, 99))


def log(*a):
    print(*a, flush=True)


def effect(D, base, keys, k, positions=CELLS, actual=None):
    """The effect for every row of `positions` (0 without history) and, per row, the latest
    (season * 100 + week) of any residual it used (0: none)."""
    actual = D.actual if actual is None else actual
    e = np.zeros(D.n)
    last = np.zeros(D.n, int)
    for pos in positions:
        ii = np.where(D.pos == pos)[0]
        ii = ii[np.lexsort((D.week[ii], D.season[ii]))]
        hist = defaultdict(list)                  # player -> [(season, week, residual)]
        tot = defaultdict(lambda: [0.0, 0])       # season -> [sum, n] of the position's residuals seen
        pend, cur = [], None
        for i in ii:
            s, w = int(D.season[i]), int(D.week[i])
            if (s, w) != cur:                     # only weeks before this one are known
                for kk, ss, ww, rr in pend:
                    hist[kk].append((ss, ww, rr))
                    tot[ss][0] += rr
                    tot[ss][1] += 1
                pend, cur = [], (s, w)
            if D.graded[i] and not np.isnan(base[i]):
                pend.append((keys[i], s, w, float(actual[i] - base[i])))
            if (pos == "QB" and D.qb_backup[i]) or not keys[i]:
                continue
            sw = sn = 0.0
            for ss, ww, rr in hist.get(keys[i], ()):
                wt = 1.0 if ss == s else (PAST_W if ss == s - 1 else 0.0)
                if wt:
                    sw += wt * rr
                    sn += wt
                    last[i] = max(last[i], ss * 100 + ww)
            if not sn:
                continue
            pn = tot[s][1] + PAST_W * tot[s - 1][1]
            pm = (tot[s][0] + PAST_W * tot[s - 1][0]) / pn if pn else 0.0
            e[i] = sn / (sn + k) * (sw / sn - pm)
    return e, last


def apply(base, e):
    return np.where(np.isnan(base), np.nan, np.maximum(base + e, 0.0))


def band_table(D, a, b, pos):
    """b against a by the champion's projection band (the bands are a's)."""
    m = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(a) & ~np.isnan(b)
    out = {}
    for lo, hi in BANDS:
        d = C.compare(D, a, b, m & (a >= lo) & (a < hi))
        out[f"{lo}-{hi}" if hi < 99 else f"{lo}+"] = {x: d.get(x) for x in ("n", "pct", "z", "mae_a", "mae_b")}
    return out


def describe(D, e, base, pos):
    m = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(base)
    x = e[m]
    return {"rows": int(m.sum()), "nonzero": int((x != 0).sum()), "mean": round(float(x.mean()), 3),
            "sd": round(float(x.std()), 3), "mean_abs": round(float(np.abs(x).mean()), 3),
            "p05": round(float(np.percentile(x, 5)), 2), "p95": round(float(np.percentile(x, 95)), 2),
            "min": round(float(x.min()), 2), "max": round(float(x.max()), 2),
            "moved_0.3": int((np.abs(x) >= 0.3).sum()), "moved_1.0": int((np.abs(x) >= 1.0).sum())}


def full(lab, a, b, pos):
    """FC.score + the whole player-season view + bands."""
    s = FC.score(lab, a, b, pos)
    ps = V.player_season_view(lab.items({"champion": a, "variant": b}, pos=(pos,)), "champion", "variant")
    s["player_season_full"] = ps
    s["bands"] = band_table(lab.D, a, b, pos)
    return s


def line(name, s):
    p, v = s["pooled"], s["verdict"]
    ss = " ".join(f"{Y % 100}:{100 * (d['pct'] or 0):+.2f}({d['z']})" for Y, d in s["seasons"].items())
    ps = s["player_season"]
    return (f"{name:10s} {s['pos']} {100 * (p['pct'] or 0):+.3f}% z {p['z']} W/T {v['wins_or_ties']} path {v['path']} "
            f"exp {v['expected_realised']} | {ss} | late over {ps['over']['late_gain']} (z {ps['over']['late_z']}) "
            f"under {ps['under']['late_gain']} (z {ps['under']['late_z']})")


def leak_audit(lab, base, keys, e, last):
    D = lab.D
    row_sw = D.season * 100 + D.week
    used = last > 0
    res = {"rows_with_history": int(used.sum()),
           "rows_using_a_residual_not_strictly_earlier": int((used & (last >= row_sw)).sum()),
           "smallest_gap_weeks_code": int((row_sw - last)[used].min()) if used.any() else None,
           "poison": []}
    saved = D.actual.copy()
    for s0, w0 in POISON:
        try:
            at_or_after = (D.season > s0) | ((D.season == s0) & (D.week >= w0))
            D.actual[at_or_after & ~np.isnan(D.actual)] += 100.0
            again = E.walk(D, lab.cols, lambda p: OM.FEATURES[p], seasons=[s0], positions=CELLS)
            poisoned_base = base.copy()
            k = ~np.isnan(again)
            poisoned_base[k] = again[k]
            before = np.isin(D.pos, CELLS) & (D.season == s0) & (D.week < w0) & ~np.isnan(base)
            at = np.isin(D.pos, CELLS) & (D.season == s0) & (D.week == w0)
            e2, _ = effect(D, poisoned_base, keys, K)
            res["poison"].append({
                "origin": [s0, w0], "actuals_poisoned": int((at_or_after & ~np.isnan(saved)).sum()),
                "champion_rows_before_origin": int(before.sum()),
                "champion_max_abs_change_before_origin": float(np.abs(again[before] - base[before]).max()),
                "champion_rows_changed_from_origin_on": int((np.abs(np.nan_to_num(again) - np.nan_to_num(base))
                                                             [np.isin(D.pos, CELLS) & (D.season == s0)
                                                              & (D.week > w0)] > 1e-9).sum()),
                "effect_rows_at_origin": int(at.sum()), "effect_nonzero_at_origin": int((e[at] != 0).sum()),
                "effect_max_abs_change_at_origin": float(np.abs(e2[at] - e[at]).max()),
                "effect_rows_changed_after_origin": int((np.abs(e2 - e)[(D.season == s0) & (D.week > w0)
                                                                         & np.isin(D.pos, CELLS)] > 1e-9).sum())})
        finally:
            D.actual[:] = saved
    return res


def main():
    t0 = time.time()
    old_hash = hashlib.sha256(gzip.decompress(FC.ROWS.read_bytes())).hexdigest() if FC.ROWS.exists() else None
    rows = FC.rebuilt_rows(False)
    new_hash = hashlib.sha256(json.dumps({"rows": rows}).encode()).hexdigest()
    E.augmented_rows = lambda log=print: rows
    import own_model_exp2 as X2
    lab = X2.Lab(lambda *x: None)
    D, base = lab.D, lab.R.base
    keys = lab.key
    again = E.walk(D, lab.cols, lambda p: OM.FEATURES[p])
    res = {"variant": {"name": "pe30", "k": K, "past_season_weight": PAST_W, "primary": PRIMARY,
                       "secondary": list(SECONDARY), "diagnostics": ["pe15", "pe60", "pe_input"]},
           "champion": {"fit_mode": dict(OM.FIT_MODE), "calib_mode": OM.CALIB_MODE, "fields_version": OM.FIELDS_VERSION,
                        "features": {p: list(OM.FEATURES[p]) for p in CELLS}},
           "rows": {"n": len(rows), "rebuilt_from_raw": True, "sha256_rebuilt": new_hash,
                    "sha256_cached_before": old_hash, "identical_to_cached": new_hash == old_hash,
                    "vs_quick_rows": FC.rows_vs_cache(rows)},
           "checks": {"second_walk_max_abs_diff": float(np.nanmax(np.abs(again - base))),
                      "second_walk_nan_pattern_equal": bool((np.isnan(again) == np.isnan(base)).all())}}
    log(f"rows {len(rows)} identical to cached: {new_hash == old_hash}; champion walked twice "
        f"(max diff {res['checks']['second_walk_max_abs_diff']}) ({time.time() - t0:.0f}s)")
    ctrl = {p: FC.score(lab, base, base.copy(), p)["pooled"] for p in CELLS}
    res["checks"]["control"] = {p: {"gain": d["gain"], "z": d["z"]} for p, d in ctrl.items()}
    assert all(d["gain"] == 0 for d in ctrl.values()), ctrl
    log("control", res["checks"]["control"])

    preds = {"base": base}
    e30, last = effect(D, base, keys, K)
    preds["pe30"] = apply(base, e30)
    res["leak_audit"] = leak_audit(lab, base, keys, e30, last)
    log("leak audit", json.dumps(res["leak_audit"]))
    res["cells"], res["effect"] = {}, {}
    for pos in CELLS:
        s = full(lab, base, preds["pe30"], pos)
        res["cells"][pos] = s
        res["effect"][pos] = describe(D, e30, base, pos)
        log(line("pe30", s))
        log("   events", json.dumps(s["events"]), "bands", json.dumps(s["bands"]))
        log("   effect", json.dumps(res["effect"][pos]))
    res["diagnostics"] = {}
    for k in K_DIAG:
        ek, _ = effect(D, base, keys, k)
        name = f"pe{int(k)}"
        preds[name] = apply(base, ek)
        res["diagnostics"][name] = {}
        for pos in CELLS:
            s = FC.score(lab, base, preds[name], pos)
            res["diagnostics"][name][pos] = s
            log(line(name, s))
    # the effect as an input: one more column in the champion's fit
    cols = E.Cols.__new__(E.Cols)
    cols.D, cols.clean, cols.cache = lab.cols.D, lab.cols.clean, dict(lab.cols.cache)
    cols.cache["pe"] = e30
    got = E.walk(D, cols, lambda p: list(OM.FEATURES[p]) + ["pe"], positions=CELLS)
    pin = base.copy()
    kk = np.isin(D.pos, CELLS) & ~np.isnan(got)
    pin[kk] = got[kk]
    preds["pe_input"] = pin
    res["diagnostics"]["pe_input"] = {}
    for pos in CELLS:
        s = FC.score(lab, base, pin, pos)
        res["diagnostics"]["pe_input"][pos] = s
        log(line("pe_input", s))
        s2 = FC.score(lab, pin, preds["pe30"], pos)     # added after against as an input
        res["diagnostics"].setdefault("pe30_vs_pe_input", {})[pos] = {"pct": s2["pooled"]["pct"], "z": s2["pooled"]["z"]}
    log("pe30 vs pe_input", res["diagnostics"]["pe30_vs_pe_input"])
    # the matrix benchmark
    live = E.baselines(D, lambda *a: None)["preds"]["live"]
    res["vs_matrix"] = {}
    for name in ("base", "pe30"):
        tab = E.by_pos_season(D, live, preds[name], positions=CELLS)
        res["vs_matrix"][name] = {}
        for pos in CELLS:
            v = OM.switch_verdict(tab[pos]["seasons"])
            res["vs_matrix"][name][pos] = {"pct": tab[pos]["pooled"]["pct"], "z": tab[pos]["pooled"]["z"],
                                           "switch": v["switch"], "reasons": v["reasons"]}
        log("vs matrix", name, res["vs_matrix"][name])
    np.savez_compressed(PRED, e30=e30, last=last, **preds)
    res["seconds"] = round(time.time() - t0)
    OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    log(f"wrote {OUT} ({time.time() - t0:.0f}s)")


def pack():
    """Write own_model.PE_PACK: the champion's walk-forward residuals (before the effect) of this season
    and last, by position and gsis, for own_model.Residuals. Then check the runtime's effect against
    this script's on every current-season row. Run after each week's results and after any model change."""
    t0 = time.time()
    rows = FC.rebuilt_rows(True)
    E.augmented_rows = lambda log=print: rows
    import own_model_exp2 as X2
    lab = X2.Lab(lambda *x: None)
    D, base = lab.D, lab.R.base
    gsis = [r.get("gsis") or lab.ids.get(r.get("sleeper_id") or "") or None for r in D.rows]
    resid = {p: defaultdict(list) for p in CELLS}
    through, skipped = (0, 0), 0
    for i in np.where(D.graded & np.isin(D.pos, CELLS) & ~np.isnan(base) & (D.season >= P_CURRENT - 1))[0]:
        if not gsis[i]:
            skipped += 1
            continue
        s, w = int(D.season[i]), int(D.week[i])
        resid[str(D.pos[i])][gsis[i]].append([s, w, round(float(D.actual[i] - base[i]), 3)])
        through = max(through, (s, w))
    doc = {"what": "actual - the champion's walk-forward shown number, before the player effect (graded rows)",
           "made_by": "scripts/research_player_effect.py pack", "through": list(through),
           "cfg": {p: OM.pe_cfg(p) for p in CELLS}, "resid": {p: dict(sorted(d.items())) for p, d in resid.items()}}
    OM.PE_PACK.write_bytes(gzip.compress(json.dumps(doc, separators=(",", ":")).encode(), 9, mtime=0))
    res = OM.Residuals.load()
    e30, _ = effect(D, base, lab.key, K)
    worst, n, nokey = 0.0, 0, 0
    for i in np.where(np.isin(D.pos, CELLS) & (D.season == P_CURRENT))[0]:
        if not gsis[i]:
            nokey += 1
            continue
        if str(D.pos[i]) == "QB" and D.qb_backup[i]:
            continue
        worst = max(worst, abs(res.effect(str(D.pos[i]), gsis[i], int(D.season[i]), int(D.week[i]))[0] - e30[i]))
        n += 1
    out = {"file": str(OM.PE_PACK.relative_to(ROOT)), "bytes": OM.PE_PACK.stat().st_size, "through": list(through),
           "players": {p: len(d) for p, d in resid.items()}, "graded_rows_without_gsis_skipped": skipped,
           "runtime_vs_offline": {"season": P_CURRENT, "rows_compared": n, "rows_without_gsis": nokey,
                                  "max_abs_difference": round(worst, 5)}}
    log(json.dumps(out), f"({time.time() - t0:.0f}s)")
    if OUT.exists():
        d = json.loads(OUT.read_text())
        d["pack"] = out
        OUT.write_text(json.dumps(d, indent=1, default=str))


REGISTRY = ROOT / "reports" / "registry" / "player_effect_banded.json"
BANDED_OUT = ROOT / "reports" / "research_player_effect_banded.json"
BANDED_BANDS = ((0, 5), (5, 8), (8, 99), (8, 15))


def banded_apply(base, e, cut):
    """pe30 only where the champion's shown number (before the effect) is under `cut`; other rows unchanged."""
    return np.where(~np.isnan(base) & (base < cut), apply(base, e), base)


def banded():
    """The pre-registered banded WR test (REGISTRY): the same rebuilt rows, champion walk, effect() and
    scorer as main(); only the rows the effect touches differ. Primary pe30_lt8; pe30_lt6 diagnostic."""
    t0 = time.time()
    reg = json.loads(REGISTRY.read_text())
    cut, pos = float(reg["primary"]["cut"]), reg["position"]
    rows = FC.rebuilt_rows(False)
    E.augmented_rows = lambda log=print: rows
    import own_model_exp2 as X2
    lab = X2.Lab(lambda *x: None)
    D, base = lab.D, lab.R.base
    ctrl = FC.score(lab, base, base.copy(), pos)["pooled"]
    assert ctrl["gain"] == 0, ctrl
    e30, _ = effect(D, base, lab.key, K)
    graded = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos) & ~np.isnan(base)

    def bands(a, b):
        out = {}
        for lo, hi in BANDED_BANDS:
            d = C.compare(D, a, b, graded & (a >= lo) & (a < hi))
            out[f"{lo}-{hi}" if hi < 99 else f"{lo}+"] = {x: d.get(x) for x in ("n", "pct", "z", "mae_a", "mae_b")}
        return out

    res = {"registry": str(REGISTRY.relative_to(ROOT)), "rows": len(rows),
           "control": {"gain": ctrl["gain"], "z": ctrl["z"]}, "variants": {}}
    for name, c in (("pe30_lt8", cut), ("pe30_lt6", 6.0), ("pe30", 1e9)):
        b = banded_apply(base, e30, c)
        s = FC.score(lab, base, b, pos)
        above = (D.pos == pos) & ~np.isnan(base) & (base >= c)
        v = {"pooled": s["pooled"], "seasons": s["seasons"], "verdict": s["verdict"], "events": s["events"],
             "player_season": s["player_season"], "bands": bands(base, b),
             "rows_at_or_above_cut": int(above.sum()),
             "max_abs_diff_at_or_above_cut": float(np.abs(b[above] - base[above]).max()) if above.any() else 0.0,
             "rows_moved": int((np.abs(np.nan_to_num(b) - np.nan_to_num(base)) > 0)[graded].sum())}
        p, seas = s["pooled"], s["seasons"]
        last = seas[max(seas)]
        v["bars"] = {
            "a_pooled": bool(p["z"] is not None and p["z"] > 2 and s["verdict"]["wins_or_ties"] >= 4
                             and (last["pct"] or 0) >= 0),
            "b_identity": v["max_abs_diff_at_or_above_cut"] == 0.0,
            "c_start_sit": bool(v["bands"]["8-15"]["n"] and (v["bands"]["8-15"]["pct"] or 0) == 0
                                and (v["bands"]["5-8"]["z"] or 0) >= -1)}
        v["bars"]["all"] = all(v["bars"].values())
        v["role"] = "primary" if name == "pe30_lt8" else ("diagnostic, never adoptable" if name == "pe30_lt6"
                                                          else "reference: the unbanded pe30 already reported")
        res["variants"][name] = v
        log(line(name, dict(s, pos=pos)))
        log("   bands", json.dumps(v["bands"]))
        log("   events", json.dumps(s["events"]), "bars", v["bars"], "moved", v["rows_moved"])
    res["seconds"] = round(time.time() - t0)
    BANDED_OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    log(f"wrote {BANDED_OUT} ({time.time() - t0:.0f}s)")


P_CURRENT = E.TARGETS[-1]

if __name__ == "__main__":
    {"pack": pack, "banded": banded}.get((sys.argv[1:] or ["main"])[0], main)()
