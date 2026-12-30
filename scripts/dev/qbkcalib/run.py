"""QB and K chance of playing, recalibrated: the scores (registered in reg.py before this ran). Research only (numpy).

    python scripts/dev/qbkcalib/run.py <out folder> [--record] [--params]
    --params writes data/play_calib_qbk.json: the primary fitted on every in-scope row of the frame.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("pcalib_run", ROOT / "scripts" / "dev" / "pcalib" / "run.py")
PR = importlib.util.module_from_spec(_spec)   # pcalib's irls, boot_z, slope, reliability: PR 128's arithmetic
_spec.loader.exec_module(PR)
irls, logit, boot_z, slope = PR.irls, PR.logit, PR.boot_z, PR.slope

POS = ("QB", "K")
MIN_ROWS = 300
MIN_F = 100
GRID = np.arange(0.5, 1.31, 0.01)
TERMS = {"QB": ("b0", "b1", "active", "starter", "unlisted"), "K": ("b0", "b1", "active")}


def in_scope(r):
    return r["pos"] in POS and 0 < r["p"] < 1 and r["status"] != "IR (off report)"


def top(r):
    return bool(r["st"]) if r["pos"] == "QB" else bool(r["last"])


def feats(r, variant):
    x = [1.0, float(logit(r["p"]))]
    if variant == "platt_only":
        return x
    x.append(1.0 if r["act"] else 0.0)
    if r["pos"] == "QB" or variant == "platt_pooled":
        x += [1.0 if r["st"] else 0.0, 0.0 if r["listed"] else 1.0]
    if variant == "platt_pooled":
        x.append(1.0 if r["pos"] == "K" else 0.0)
    return x


def walk(rows, variant):
    weeks = sorted({(r["s"], r["w"]) for r in rows})
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[(r["s"], r["w"])].append(i)
    q = np.array([r["p"] for r in rows], float)
    y = np.array([r["y"] for r in rows], float)
    X = np.array([feats(r, variant) for r in rows])
    done, coefs = [], {}
    for wk in weeks:
        if len(done) >= MIN_ROWS:
            b = irls(X[done], y[done])
            coefs[wk] = b
            q[by[wk]] = 1 / (1 + np.exp(-(X[by[wk]] @ b)))
        done.extend(by[wk])
    return q, coefs, irls(X, y)


def median_scale(A, by_level=False, key="vs"):
    """vs = v x f, f = the median of scored / v over the position's earlier rows that played (walk-forward).
    by_level (the amendment's diagnostic): one f per position and level (top level / the rest), as `vl`."""
    for pos, lv in [(p, l) for p in POS for l in ((True, False) if by_level else (None,))]:
        rs = sorted([r for r in A if r["pos"] == pos and (lv is None or top(r) == lv)], key=lambda r: (r["s"], r["w"]))
        seen, cur, pend, f = [], None, [], 1.0
        for r in rs:
            if (r["s"], r["w"]) != cur:
                seen.extend(pend)
                cur, pend = (r["s"], r["w"]), []
                f = float(np.median(seen)) if len(seen) >= MIN_F else 1.0
            v = r["v"] if pos == "QB" else r["model"]
            r["v0"] = float(v or 0.0)
            r[key] = r["v0"] * f
            if r["y"] and r["p"] > 0 and r["v0"] > 0:
                pend.append(r["a"] / r["v0"])


def legs(rows, d):
    cl = [(r["s"], r["w"], r["team"]) for r in rows]
    S = np.array([r["s"] for r in rows])
    t = np.array([top(r) for r in rows])
    li = np.array([r["listed"] for r in rows])
    out = {"pooled": boot_z(d, cl)}
    for s in sorted(set(S.tolist())):
        out[str(s)] = boot_z(d[S == s], [c for c, k in zip(cl, S == s) if k])
    for name, m in (("targeted", t), ("rest", ~t), ("listed", li), ("unlisted", ~li), ("targeted_2026", t & (S == 2026))):
        if m.sum() >= 20:
            out[name] = boot_z(d[m], [c for c, k in zip(cl, m) if k])
    return out


def verdict(r):
    b, m = r["brier_gain"], r["mae_gain"]
    seasons = [k for k in b if k.isdigit()]
    won = sum(1 for k in seasons if b[k]["mean"] >= 0)
    c = {"brier_pooled_over_2se": b["pooled"]["z"] > 2, "brier_2026_z_ge_-1": b["2026"]["z"] >= -1,
         "brier_targeted_z_ge_-1": b["targeted"]["z"] >= -1, "seasons_won_or_tied": f"{won} of {len(seasons)}",
         "seasons_ok": won >= 4, "points_pooled_z_ge_-1": m["pooled"]["z"] >= -1, "points_2026_z_ge_-1": m["2026"]["z"] >= -1,
         "points_targeted_z_ge_-1": m["targeted"]["z"] >= -1}
    c["adopt"] = all(v for k, v in c.items() if isinstance(v, bool))
    return c


def bands(rows, p, y, mask):
    return PR.reliability(rows, p, y, mask)


def score(rows, variant):
    p = np.array([r["p"] for r in rows])
    y = np.array([r["y"] for r in rows], float)
    a = np.array([r["a"] for r in rows])
    vs = np.array([r["vs"] for r in rows])
    v0 = np.array([r["v0"] for r in rows])
    vl = np.array([r["vl"] for r in rows])
    t = np.array([top(r) for r in rows])
    q, coefs, full = walk(rows, variant)
    r = {"n": len(rows), "rows_changed": int((q != p).sum()),
         "brier_before": float(((p - y) ** 2).mean()), "brier_after": float(((q - y) ** 2).mean()),
         "brier_gain": legs(rows, (p - y) ** 2 - (q - y) ** 2),
         "mae_before": float(np.abs(p * vs - a).mean()), "mae_after": float(np.abs(q * vs - a).mean()),
         "mae_gain": legs(rows, np.abs(p * vs - a) - np.abs(q * vs - a)),
         "mae_gain_level_median": legs(rows, np.abs(p * vl - a) - np.abs(q * vl - a)),
         "mae_gain_unscaled": legs(rows, np.abs(p * v0 - a) - np.abs(q * v0 - a)),
         "pick_right_before": float(((p >= 0.5) == (y > 0)).mean()), "pick_right_after": float(((q >= 0.5) == (y > 0)).mean()),
         "pick_right_gain": legs(rows, ((q >= 0.5) == (y > 0)).astype(float) - ((p >= 0.5) == (y > 0)).astype(float)),
         "slope_before": slope(p, y), "slope_after": slope(q, y),
         "reliability_before_targeted": bands(rows, p, y, t), "reliability_after_targeted": bands(rows, q, y, t),
         "reliability_before_rest": bands(rows, p, y, ~t), "reliability_after_rest": bands(rows, q, y, ~t),
         "coef_full": [round(float(x), 4) for x in full],
         "coef_by_season_end": {str(s): [round(float(x), 3) for x in coefs[max(k for k in coefs if k[0] == s)]]
                                for s in sorted({k[0] for k in coefs})}}
    cells = defaultdict(list)
    for i, rr in enumerate(rows):
        cells[f"{rr['status'] or 'no status'} | {rr['prac'] or 'no practice line'} | {'top' if top(rr) else 'active' if rr['act'] else 'rest'}"].append(i)
    r["cells"] = {c: {"n": len(ix), "served": round(float(100 * p[ix].mean()), 1), "recal": round(float(100 * q[ix].mean()), 1),
                      "played": round(float(100 * y[ix].mean()), 1)} for c, ix in sorted(cells.items(), key=lambda x: -len(x[1])) if len(ix) >= 20}
    r["verdict"] = verdict(r)
    return r, q


def flags(rows, key):
    """Not ruled out, unlisted: flagged in doubt (chance < 0.95) and how often they sat, all and top level."""
    out = {}
    for name, f in (("all", lambda r: True), ("top_level", top), ("top_level_2026", lambda r: top(r) and r["s"] == 2026)):
        un = [r for r in rows if not r["listed"] and r[key] > 0 and f(r)]
        fl = [r for r in un if r[key] < 0.95]
        ok = [r for r in un if r[key] >= 0.95]
        out[name] = {"unlisted": len(un), "flagged": len(fl), "flagged_pct": round(100 * len(fl) / max(1, len(un)), 1),
                     "flagged_sat_pct": round(100 * sum(1 - r["y"] for r in fl) / max(1, len(fl)), 1),
                     "unflagged_sat_pct": round(100 * sum(1 - r["y"] for r in ok) / max(1, len(ok)), 1)}
    return out


def plays_hurt(A):
    rs = [r for r in A if r["pos"] == "QB" and r["y"] and in_scope(r) and r["vs"] > 0]
    def stat(sub):
        if not sub:
            return {"n": 0}
        v = np.array([r["vs"] for r in sub]); a = np.array([r["a"] for r in sub])
        return {"n": len(sub), "above_pct": round(100 * float((a > v).mean()), 1), "median_diff": round(float(np.median(a - v)), 2),
                "c": round(float(GRID[np.argmin([np.abs(c * v - a).mean() for c in GRID])]) - 1, 2)}
    out = {}
    for lv, f in (("starter_level", lambda r: r["st"]), ("all", lambda r: True)):
        li = [r for r in rs if f(r) and r["cat"] in ("questionable", "doubtful")]
        un = [r for r in rs if f(r) and not r["listed"]]
        d = {"listed": stat(li), "unlisted": stat(un)}
        if li and un:
            both = li + un
            x = np.array([1.0 if r["a"] > r["vs"] else 0.0 for r in both]); isl = np.array([1.0] * len(li) + [0.0] * len(un))
            ids = {}
            ix = np.array([ids.setdefault((r["s"], r["w"], r["team"]), len(ids)) for r in both])
            dr = PR.RNG.integers(0, len(ids), (1000, len(ids)))
            def agg(w):
                return np.bincount(ix, weights=w, minlength=len(ids))[dr].sum(1)
            diff = agg(x * isl) / np.maximum(agg(isl), 1) - agg(x * (1 - isl)) / np.maximum(agg(1 - isl), 1)
            d["gap_points_of_share"] = round(d["listed"]["above_pct"] - d["unlisted"]["above_pct"], 1)
            d["gap_z"] = round(float((x[isl == 1].mean() - x[isl == 0].mean()) / diff.std()), 1)
        out[lv] = d
    n = out["all"]["listed"]["n"]
    out["discount_tested"] = bool(n >= 100 and out["all"].get("gap_z", 0) <= -2)
    return out


def cuts(A):
    out = {}
    for pos in POS:
        act = [r for r in A if r["pos"] == pos and r["act"] and r["q"] > 0 and r["status"] != "IR (off report)"]
        un = [r for r in act if not r["listed"]]
        d = {"in_doubt_0.95": {}}
        for key in ("p", "q"):
            fl = [r for r in un if r[key] < 0.95]; ok = [r for r in un if r[key] >= 0.95]
            d["in_doubt_0.95"][key] = {"flagged": len(fl), "sat_pct": round(100 * sum(1 - r["y"] for r in fl) / max(1, len(fl)), 1),
                                       "unflagged": len(ok), "unflagged_sat_pct": round(100 * sum(1 - r["y"] for r in ok) / max(1, len(ok)), 1)}
        bandsd = {}
        for lo, hi in ((0, .02), (.02, .05), (.05, .10), (.10, .30), (.30, .50), (.50, .70), (.70, 1.01)):
            x = [r for r in un if lo <= 1 - r["q"] < hi]
            if x:
                bandsd[f"{lo:.2f}-{min(hi, 1):.2f}"] = {"n": len(x), "sat_pct": round(100 * sum(1 - r["y"] for r in x) / len(x), 1)}
        d["unlisted_by_recal_miss_band"] = bandsd
        li = [r for r in act if r["cat"] == "questionable"]
        d["questionable"] = {"n": len(li), "sat_pct": round(100 * sum(1 - r["y"] for r in li) / max(1, len(li)), 1)}
        lt = [r for r in li if r["st"]]
        d["questionable_starter_level"] = {"n": len(lt), "sat_pct": round(100 * sum(1 - r["y"] for r in lt) / max(1, len(lt)), 1)}
        out[pos] = d
    return out


def main():
    outp = Path(sys.argv[1])
    A = json.loads((outp / "frame.json").read_text())
    A = [r for r in A if r["pos"] in POS]
    median_scale(A)
    median_scale(A, by_level=True, key="vl")
    res = {}
    for r in A:
        r["q"] = r["p"]
    for pos in POS:
        rows = sorted([r for r in A if r["pos"] == pos and in_scope(r)], key=lambda r: (r["s"], r["w"], r["team"], r["id"]))
        for variant in ("platt_level", "platt_only"):
            r, q = score(rows, variant)
            res[f"{variant}|{pos}"] = r
            if variant == "platt_level":
                for rr, x in zip(rows, q):
                    rr["q"] = float(x)
    rows = sorted([r for r in A if in_scope(r)], key=lambda r: (r["s"], r["w"], r["team"], r["id"]))
    r, _ = score(rows, "platt_pooled")
    res["platt_pooled|QB+K"] = r
    res["flags"] = {pos: {"served": flags([r for r in A if r["pos"] == pos], "p"), "recalibrated": flags([r for r in A if r["pos"] == pos], "q")} for pos in POS}
    res["plays_hurt_qb"] = plays_hurt(A)
    res["cuts"] = cuts(A)
    (outp / "scores.json").write_text(json.dumps(res, indent=1))
    (outp / "frame_q.json").write_text(json.dumps(A))
    for k, r in res.items():
        if "|" not in k:
            continue
        print(f"== {k}: n {r['n']} changed {r['rows_changed']}; Brier {r['brier_before']:.4f} -> {r['brier_after']:.4f}; MAE {r['mae_before']:.3f} -> {r['mae_after']:.3f}; "
              f"pick-right {100 * r['pick_right_before']:.1f} -> {100 * r['pick_right_after']:.1f}; slope {r['slope_before']} -> {r['slope_after']}")
        for what in ("brier_gain", "mae_gain", "mae_gain_level_median", "mae_gain_unscaled", "pick_right_gain"):
            print("  " + what + ": " + "  ".join(f"{a} {1e4 * x['mean'] if what == 'brier_gain' else x['mean']:+.3f} (z {x['z']:+.1f}, n {x['n']})" if x.get("z") is not None else f"{a} thin" for a, x in r[what].items()))
        print("  coef", r["coef_full"], r["coef_by_season_end"], "\n  verdict", r["verdict"])
        if k.startswith("platt_level"):
            for kk in ("reliability_before_targeted", "reliability_after_targeted", "reliability_before_rest", "reliability_after_rest"):
                print("  ", kk, [(x["band"], x["n"], x["served"], x["played"]) for x in r[kk]])
            for c, x in r["cells"].items():
                print("    ", c, x)
    for k in ("flags", "plays_hurt_qb", "cuts"):
        print(k, json.dumps(res[k], indent=1))
    if "--record" in sys.argv:
        import protocol
        _s = importlib.util.spec_from_file_location("qbk_reg", Path(__file__).resolve().parent / "reg.py")
        QR = importlib.util.module_from_spec(_s)
        _s.loader.exec_module(QR)
        R = QR.register()
        slim = lambda r: {a: x for a, x in r.items() if not a.startswith("reliability") and a != "cells"}  # noqa: E731
        R.record("play_calib_qb_k", "platt_level", {pos: slim(res[f"platt_level|{pos}"]) for pos in POS} | {"flags": res["flags"]})
        R.record("play_calib_qb_k", "platt_only", {pos: slim(res[f"platt_only|{pos}"]) for pos in POS})
        R.record("play_calib_qb_k", "platt_pooled", slim(res["platt_pooled|QB+K"]))
        R.record("amendment_qb_k", "points_level_median", {pos: res[f"platt_level|{pos}"]["mae_gain_level_median"] for pos in POS})
        R.record("plays_hurt_qb", "measure", res["plays_hurt_qb"])
        R.record("cuts_on_recalibrated_qb_k", "read", res["cuts"])
        print("recorded")
    if "--params" in sys.argv:
        last = max((r["s"], r["w"]) for r in A)
        ok = [pos for pos in POS if res[f"platt_level|{pos}"]["verdict"]["adopt"]]
        out = {"version": 1, "coef": {pos: dict(zip(TERMS[pos], res[f"platt_level|{pos}"]["coef_full"])) for pos in ok},
               "not_served": {pos: dict(zip(TERMS[pos], res[f"platt_level|{pos}"]["coef_full"])) for pos in POS if pos not in ok},
               "fitted": {"season": last[0], "through_week": last[1], "from_season": 2021,
                          "rows": {pos: res[f"platt_level|{pos}"]["n"] for pos in POS}},
               "note": "scripts/dev/qbkcalib/run.py --params; reports/play_calib_qb_k.md"}
        (ROOT / "data" / "play_calib_qbk.json").write_text(json.dumps(out, indent=1) + "\n")
        print("wrote data/play_calib_qbk.json", out["coef"])
        import assets
        assets.note_written(ROOT / "data" / "play_calib_qbk.json")


if __name__ == "__main__":
    main()
