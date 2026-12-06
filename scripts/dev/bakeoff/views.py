"""Bake-off views for named variants (offline): event subsets, where the ranks used to help, calibration, ordering,
the player-season view, the champion's own grading set, benchmarks.

    .cache/venv/bin/python scripts/dev/bakeoff/views.py RB L2 E1      # prints markdown; writes .cache/bakeoff/views_RB.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "fsg"))
import data as D  # noqa: E402
import score as S  # noqa: E402

_ROWS = None


def champ_rows():
    """The champion's rows by (season, week, pid): event fields the legacy group does not carry."""
    global _ROWS
    if _ROWS is None:
        import champ as CH
        import own_model_eval as OE
        rows = OE.augmented_rows(log=lambda *a: None)
        CH.Champion().keyed(rows)
        _ROWS = {(r["season"], r["week"], r["pid"]): r for r in rows}
    return _ROWS


def masks(M):
    import own_views as OV
    rows = champ_rows()
    rs = [rows[(int(s), int(w), p)] for s, w, p in zip(M.season, M.week, M.pid)]
    ev = [OV.events(r) for r in rs]

    def f(k, d=0.0):
        return np.array([float(r.get(k) or d) for r in rs])
    lvl = np.array([max(float(r.get("sleeper") or 0), float(r.get("recent") or 0)) for r in rs])
    out = {e: np.array([x[e] for x in ev]) for e in ("qb_change", "teammate_out", "returner", "new_team")}
    out.update({"weeks_2_4": M.week <= 4, "champ_under_6": M.champ < 6, "starters_champ_10+": M.champ >= 10,
                "weeks_2_17_projected_3+": (M.week <= 17) & (lvl >= 3)})
    if M.pos != "QB":
        out.update({"not_lead": f("om_lead") < 0.5, "under_4_games": f("om_g") < 4, "rookies": f("om_rookie") == 1})
    return out


def cell(c):
    if not c.get("n"):
        return "n 0"
    return f"{100 * c['pct']:+.2f}% (z {c['z']:+.1f}, n {c['n']})" if c.get("z") is not None else f"{100 * c['pct']:+.2f}% (n {c['n']})"


def under_share(M, p, k):
    return float((M.y[k] < p[k]).mean())


def rank_corr(M, p, k):
    """Mean Spearman correlation within position-week."""
    out = []
    key = M.season * 100 + M.week
    for g in np.unique(key[k]):
        i = np.where(k & (key == g))[0]
        if len(i) >= 8:
            a, b = np.argsort(np.argsort(p[i])), np.argsort(np.argsort(M.y[i]))
            out.append(np.corrcoef(a, b)[0, 1])
    return float(np.mean(out))


def player_season(M, a, b, k):
    import own_views as OV
    items = [{"key": M.pid[i], "season": int(M.season[i]), "week": int(M.week[i]), "actual": float(M.y[i]),
              "a": float(a[i]), "b": float(b[i])} for i in np.where(k)[0]]
    try:
        return OV.player_season_view(items, "a", "b")
    except Exception as e:  # noqa: BLE001
        return {"error": repr(e)}


def main(pos, names):
    M = D.Mat(pos)
    mk = masks(M)
    k = M.graded & np.isin(M.season, D.TARGETS)
    out = {}
    lines = [f"### {pos}: views", "", "| View | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    P = {n: S.preds_of(n, pos, M) for n in names}
    res = {n: {v: S.compare(M, M.champ, P[n], m) for v, m in mk.items()} for n in names}
    for v in mk:
        lines.append(f"| {v} | " + " | ".join(cell(res[n][v]) for n in names) + " |")
    for s_ in D.TARGETS[-1:]:
        lines.append(f"| {s_} alone | " + " | ".join(cell(S.compare(M, M.champ, P[n], M.season == s_)) for n in names) + " |")
    for bm in ("sleeper", "matrix"):
        b = S.preds_of(bm, pos, M)
        lines.append(f"| against {bm} (rows with one; + = variant better) | "
                     + " | ".join(cell(S.compare(M, b, P[n], ~np.isnan(b))) for n in names) + " |")
    lines.append("| share of results under the number (champion "
                 f"{under_share(M, M.champ, k):.3f}) | " + " | ".join(f"{under_share(M, P[n], k):.3f}" for n in names) + " |")
    for lo, hi in ((0, 6), (6, 12), (12, 99)):
        lines.append(f"| ... number {lo}-{hi} | " + " | ".join(
            f"{under_share(M, P[n], k & (P[n] >= lo) & (P[n] < hi)):.3f}" for n in names) + " |")
    lines.append(f"| rank correlation within week (champion {rank_corr(M, M.champ, k):.3f}) | "
                 + " | ".join(f"{rank_corr(M, P[n], k):.3f}" for n in names) + " |")
    for n in names:
        ps = player_season(M, M.champ, P[n], k)
        out[n] = {"views": {v: {x: c.get(x) for x in ("n", "pct", "z", "mae_a", "mae_b")} for v, c in res[n].items()},
                  "player_season": ps}
        def side(k):
            d = ps.get(k) or {}
            a, b = d.get("a") or {}, d.get("b") or {}
            return (f"{k}-performers ({a.get('n')} player-seasons): late abs residual {a.get('late_abs')} -> {b.get('late_abs')}, "
                    f"games to halve {a.get('halves_median')} -> {b.get('halves_median')}")
        lines.append(f"| player-season view ({n}; champion -> variant) | " + "; ".join(side(k) for k in ("over", "under")) + " |")
    (D.OUT / f"views_{pos}.json").write_text(json.dumps(out, default=float))
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
