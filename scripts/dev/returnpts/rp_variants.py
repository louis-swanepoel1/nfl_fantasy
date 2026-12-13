"""Treatments of return history on the served number, by the adoption rules (offline; numpy).
reports/research_return_points.md, section 3.

    RP_MAT=... RP_WF=... python3 scripts/dev/returnpts/rp_variants.py POS [--json OUT]

Base = the served number (the Blend, as the live build serves it) and, as a second block, the Base model (the
champion column). Rolling origin 2021-26: a fitted variant's constants for week W come only from graded rows of
earlier weeks (fit_before), 0 until MIN_FIT earlier rows with a return history exist. Identical rows, paired, SE
clustered by team-game, seasons pooled equally (bakeoff score.compare); the control is the base against itself.

Variants (r = return points a game this season before the row, last season's where he has no game yet;
t = last 4 games minus season):
    control        the base itself (must score exactly 0)
    shrink25/50    base - 0.25 r / - 0.5 r: return history counted 25% / 50% lighter (the owner's read)
    add_fit        base + b r, b fitted by least absolute error on earlier rows with r > 0
    add_fit_role   base + b r + c t (the role trend), fitted the same way
    lean50         returners (r >= 1): halfway to the Base model, the weight a QB change takes (Blend block only)
    lean_ramp      weight 0.5 x clip(r / 2.67, 0, 1) toward the Base model (2.67 = 40 return yards a game)
    lean_fit       weight w x clip(r / 2.67, 0, 1), w fitted on earlier rows
Targeted rows: returners, 20+ return yards a game this season before the row (as reports/league_points_build.md).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rp_common as RC  # noqa: E402

C = RC.C
MIN_FIT = 400
FULL = 40.0 / 15.0
GRID_B = np.round(np.arange(-0.5, 1.0001, 0.05), 2)
GRID_C = np.round(np.arange(-0.5, 0.5001, 0.1), 2)
GRID_W = np.round(np.arange(0.0, 1.0001, 0.1), 2)


def weeks_of(M, k):
    return sorted(set(zip(M.season[k].tolist(), M.week[k].tolist())))


def fit_before(M, k, base, make, grid, use):
    """Walk forward: for each week, the grid point with the least absolute error on earlier rows in `use`.
    make(theta) -> candidate array. Returns (candidate, {(season, week): theta})."""
    cands = [np.maximum(make(th), 0.0) for th in grid]
    errs = np.column_stack([np.abs(c - M.y) for c in cands])
    out = base.copy()
    chosen = {}
    zero = next(i for i, th in enumerate(grid) if np.allclose(th, 0.0))
    for s, w in weeks_of(M, k):
        rows = (M.season == s) & (M.week == w)
        past = k & use & ((M.season < s) | ((M.season == s) & (M.week < w)))
        j = zero if past.sum() < MIN_FIT else int(np.argmin(errs[past].sum(axis=0)))
        out[rows] = cands[j][rows]
        chosen[(s, w)] = grid[j]
    return out, chosen


def build(M, base, champ, k, H, blend):
    r, t = H["s"], H["l4"] - H["s"]
    ramp = np.clip(r / FULL, 0.0, 1.0)
    V, picks = {}, {}
    V["control"] = base.copy()
    V["shrink25"] = np.maximum(base - 0.25 * r, 0.0)
    V["shrink50"] = np.maximum(base - 0.5 * r, 0.0)
    V["add_fit"], picks["add_fit"] = fit_before(M, k, base, lambda b: base + b * r, list(GRID_B), r > 0)
    g2 = [(b, c) for b in GRID_B for c in GRID_C]
    V["add_fit_role"], picks["add_fit_role"] = fit_before(M, k, base, lambda th: base + th[0] * r + th[1] * t, g2, r > 0)
    if blend:
        V["lean50"] = np.where(r >= 1.0, base + 0.5 * (champ - base), base)
        V["lean_ramp"] = base + 0.5 * ramp * (champ - base)
        V["lean_fit"], picks["lean_fit"] = fit_before(M, k, base, lambda w: base + w * ramp * (champ - base),
                                                      list(GRID_W), r > 0)
    return V, picks


def events(M):
    out = {"QB change": C.affected(M, "qb_change")}
    for name, col in (("a key teammate out", "a_mate_key_out"), ("back from an absence", "om_back"),
                      ("a new team", "a_ros_team_chg")):
        if col in M.ci:
            out[name] = np.nan_to_num(C.col(M, col)) > 0
        elif col in M.legacy:
            out[name] = np.nan_to_num(M.L[:, list(M.legacy).index(col)].astype(float)) > 0
    return out


def season_view(M, k, a, b):
    import own_views as OV
    items = [{"key": str(M.pid[i]), "season": int(M.season[i]), "week": int(M.week[i]), "actual": float(M.y[i]),
              "a": float(a[i]), "b": float(b[i])} for i in np.where(k)[0]]
    v = OV.player_season_view(items, "a", "b")
    return {s: {"late_gain": v[s]["late_gain"], "late_z": v[s]["late_z"]} for s in ("over", "under")}


def run(M, pos, label, base, champ, k, H, blend, out):
    V, picks = build(M, base, champ, k, H, blend)
    ret = RC.L.ret_yards_s(M) >= 20
    ev = events(M)
    print(f"\n### {pos}, base = {label}: rows {int(k.sum())}, returners (20+ yd a game) {int((k & ret).sum())}\n")
    print("| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Returners | Returner starters | Top 12 | Top 24 | "
          + " | ".join(ev) + " | Player-seasons: over / under late gain (z) | Rows moved > 0.5 | 2-SE | Sound |")
    print("|---|---|---|---|---|---|---|---|---|" + "---|" * len(ev) + "---|---|---|---|")
    res = {}
    for n, cs in V.items():
        e = C.evaluate(M, pos, base, cs, k, ret)
        f = e["pooled"]
        s26 = f["seasons"].get(2026, {})
        seas = " ".join(f"{100 * d['pct']:+.2f}" for d in f["seasons"].values())
        evc = [C.fmt(C.cmp(M, base, cs, k & m)) for m in ev.values()]
        sv = season_view(M, k, base, cs)
        psv = " / ".join(f"{sv[s]['late_gain']:+.2f} ({sv[s]['late_z'] if sv[s]['late_z'] is not None else 0:+.1f})"
                         for s in ("over", "under"))
        moved = int((k & (np.abs(cs - base) > 0.5)).sum())
        if n == "control":
            assert f["gain"] == 0 and moved == 0, "the control must score exactly 0"
        print(f"| {n} | {C.fmt(f)} | {f['won_or_tied']}/{len(f['seasons'])} | {seas} | {100 * s26.get('pct', 0):+.2f}% "
              f"(z {s26.get('z') or 0:+.1f}) | {C.fmt(e['targeted'])} | {C.fmt(e['targeted_st'])} | {C.fmt(e['top12'])} | "
              f"{C.fmt(e['top24'])} | " + " | ".join(evc) + f" | {psv} | {moved} | "
              f"{'pass' if e['two_se'] else 'fail'} | {'pass' if e['sound'] else 'fail'} |")
        res[n] = {"pct": f.get("pct"), "z": f.get("z"), "won_or_tied": f.get("won_or_tied"),
                  "seasons": {int(s): d["pct"] for s, d in f["seasons"].items()},
                  "2026": [s26.get("pct"), s26.get("z")],
                  "returners": [e["targeted"].get("pct"), e["targeted"].get("z"), e["targeted"].get("n")],
                  "returner_starters": [e["targeted_st"].get("pct"), e["targeted_st"].get("z"), e["targeted_st"].get("n")],
                  "top12": [e["top12"].get("pct"), e["top12"].get("z")], "two_se": e["two_se"], "sound": e["sound"],
                  "events": dict(zip(ev, evc)), "player_seasons": sv, "moved": moved}
    for n, p in picks.items():
        last = {}
        for (s, w), th in sorted(p.items()):
            last[s] = th
        print(f"\n{n}: constants at the end of each season: "
              + "; ".join(f"{s} {tuple(float(x) for x in np.atleast_1d(th))}" for s, th in last.items()))
        res[n]["constants"] = {int(s): [float(x) for x in np.atleast_1d(th)] for s, th in last.items()}
    # what is left: the share over the median on returners, base and each variant
    big = k & (H["s"] >= FULL)
    print("\nShare of 40+ yd returners scoring over the number: "
          + "; ".join(f"{n} {100 * np.mean(M.y[big] > cs[big]):.1f}%" for n, cs in V.items()))
    out[label] = res
    return V


def main(pos):
    M, sv, raw, champ, k = RC.load(pos)
    H = RC.hist(M, RC.scoring())
    out = {}
    V = run(M, pos, "the served number (Blend)", sv, champ, k, H, True, out)
    run(M, pos, "the Base model", champ, champ, k, H, False, out)
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1, default=float))
    if "--save" in sys.argv:
        d = Path(sys.argv[sys.argv.index("--save") + 1])
        np.savez(d / f"variants_{pos}.npz", **V)


if __name__ == "__main__":
    main(sys.argv[1])
