"""League points history, phase 2: the Blend's served number before and after the build (offline; numpy).
reports/league_points_build.md, "Blend".

    .cache/venv/bin/python scripts/dev/lpts/blend_check.py POS OLD_MAT OLD_WF NEW_MAT NEW_WF

Before: the training branch's walk-forward file (OLD_WF, as blend-train holds it) on the matrix built before the
build (OLD_MAT: FIELDS_VERSION 13 om_* columns and champion). After: the walk-forward file rebuilt from scratch
(rebuild_wf.py / rebuild_rb.py) on the rebuilt matrix (NEW_MAT: league-scored om_* columns, om_ret in WR's legacy
block, the FIELDS_VERSION 14 champion). Each is served as the live build serves it (WR/TE blend_model.lean_weight_for,
RB lean_weight: blendfix2 final_eval.served / common2.lean_series) with its own champion column. Rows matched by
(season, week, player); identical graded rows 2021-26, paired, SE by team-game, seasons pooled equally (score.compare).
Targeted rows as phase 1 (lpts_common): returners 20+ return yards a game this season before the row, bonus-heavy
0.25+ 40-yard plays a game.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(HERE.parents[0] / "blendfix2"))
sys.path.insert(0, str(HERE))

import common2 as C  # noqa: E402
import lpts_common as L  # noqa: E402


def series(pos, mat, wf):
    import train_blend as TB
    I = TB.Inputs(pos, root=mat, wf_dir=wf)
    M = I.M
    S = TB.stored_numbers(I)
    raw = np.asarray(S["ship"], float)
    champ = np.asarray(S["champ"], float)
    if pos == "RB":
        sv = C.lean_series(pos, raw, champ, M.L[:, list(M.legacy).index("implied")].astype(float))
    else:
        from final_eval import served
        sv = served(pos, raw, champ, M, None)
    return M, raw, champ, sv


def main(pos, old_mat, old_wf, new_mat, new_wf):
    M0, raw0, ch0, sv0 = series(pos, old_mat, old_wf)
    M, raw1, ch1, sv1 = series(pos, new_mat, new_wf)
    idx = {(int(s), int(w), str(p)): i for i, (s, w, p) in enumerate(zip(M0.season, M0.week, M0.pid))}
    j = np.array([idx.get((int(s), int(w), str(p)), -1) for s, w, p in zip(M.season, M.week, M.pid)])
    take = lambda a: np.where(j >= 0, a[np.maximum(j, 0)], np.nan)  # noqa: E731
    sv0m, ch0m, raw0m = take(sv0), take(ch0), take(raw0)
    y0 = take(M0.y)
    k = M.graded & np.isin(M.season, C.T) & ~np.isnan(sv0m) & ~np.isnan(sv1) & ~np.isnan(ch1)
    assert np.allclose(y0[k], M.y[k]), "the label differs between the matrices"
    ret = L.ret_yards_s(M) >= 20
    bonus = L.bonus_plays(M) >= 0.25
    out = {"rows": int(k.sum()), "unmatched_new_rows": int((j < 0).sum()), "returners": int((k & ret).sum()),
           "bonus_heavy": int((k & bonus).sum())}
    print(f"### {pos}: served Blend number, after vs before, rows {out['rows']} (returners {out['returners']}, "
          f"bonus-heavy {out['bonus_heavy']})\n")
    print("| Comparison | Pooled | W/T | 2021 .. 2026 % | 2026 | Returners | Returner starters | Bonus-heavy | Top 12 | "
          "Top 24 | 2-SE | Sound |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name, a, b in (("control (before vs before)", sv0m, sv0m),
                       ("served: after vs before", sv0m, sv1),
                       ("unleaned members: after vs before", raw0m, raw1),
                       ("champion: after vs before", ch0m, ch1)):
        kk = k & ~np.isnan(a) & ~np.isnan(b)
        ra = C.evaluate(M, pos, a, b, kk, ret)
        rb = C.evaluate(M, pos, a, b, kk, bonus)
        f = ra["pooled"]
        s26 = f["seasons"].get(2026, {})
        z = lambda r: (r.get("z") or 0.0) if r.get("n") else 0.0  # noqa: E731
        sound = bool(f.get("z") is not None and f["z"] >= -1 and (s26.get("z") or 0) >= -1
                     and min(z(ra["targeted"]), z(rb["targeted"])) >= -1)
        seas = " ".join(f"{100 * d['pct']:+.2f}" for d in f["seasons"].values())
        print(f"| {name} | {C.fmt(f)} | {f['won_or_tied']}/{len(f['seasons'])} | {seas} | "
              f"{100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f}) | {C.fmt(ra['targeted'])} | "
              f"{C.fmt(ra['targeted_st'])} | {C.fmt(rb['targeted'])} | {C.fmt(ra['top12'])} | {C.fmt(ra['top24'])} | "
              f"{'pass' if ra['two_se'] else 'fail'} | {'pass' if sound else 'fail'} |")
        out[name] = {"pct": f.get("pct"), "z": f.get("z"), "won_or_tied": f.get("won_or_tied"),
                     "seasons": {int(s): d["pct"] for s, d in f["seasons"].items()},
                     "2026": [s26.get("pct"), s26.get("z")], "returners": [ra["targeted"].get("pct"), ra["targeted"].get("z")],
                     "bonus_heavy": [rb["targeted"].get("pct"), rb["targeted"].get("z")],
                     "two_se": ra["two_se"], "sound": sound}
    d = np.abs(sv1 - sv0m)[k]
    out["moved_rows"] = {"over_0.5": int((d > 0.5).sum()), "over_1": int((d > 1).sum()), "max": float(d.max())}
    print(f"\nrows moved > 0.5 points: {out['moved_rows']['over_0.5']}, > 1: {out['moved_rows']['over_1']}, "
          f"max {out['moved_rows']['max']:.2f}")
    dest = ROOT / "reports" / "league_points_build" / f"blend_{pos}.json"
    dest.write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main(*sys.argv[1:6])
