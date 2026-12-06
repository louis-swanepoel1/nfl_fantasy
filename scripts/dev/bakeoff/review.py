"""Phase 4 review follow-up (offline; numpy): starter subsets and trailing-window median shifts.

    .cache/venv/bin/python scripts/dev/bakeoff/review.py subsets   # -> .cache/champcheck/review_subsets.json
    .cache/venv/bin/python scripts/dev/bakeoff/review.py trail     # -> .cache/champcheck/review_trail.json

subsets  Gain on the champion (team-game clusters) on the rows a lineup turns on: each week's top 12 and top 24 at
         the position by the champion or the candidate (union, graded), and at RB the lead backs (om_lead >= 0.5).
trail    The walk-forward median shift with three windows of earlier graded rows, named before running:
           expanding  every earlier row (Phase 4's shift, champcheck.shift)
           last2      only rows inside the last two seasons before the week: season s-2 from week w on, all of
                      season s-1, season s before week w
           decay1     every earlier row, weighted median with weight 0.5 ** (age in seasons), age =
                      (s - s_row) + (w - w_row) / 18 (half-life one season)
         Each is scored against the champion and against the unshifted candidate (pooled, seasons, 2026) with the
         share of results under the number.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import champcheck as C  # noqa: E402
import data as D  # noqa: E402

T = D.TARGETS
SUBSET_CANDS = {"RB": ("E3", "E3+s", "E6", "E6+s"), "WR": ("E4", "E4+s", "E3"), "TE": ("E6", "E6+s", "E1")}
WINDOWS = ("expanding", "last2", "decay1")
SEASON_WEEKS = 18.0


def _cmp(M, a, b, mask=None):
    import score as S
    c = S.compare(M, a, b, mask)
    if not c.get("n"):
        return {"n": 0}
    return {"n": c["n"], "pct": 100 * c["pct"], "z": c["z"], "won_or_tied": c["won_or_tied"],
            "positive": sum(1 for d in c["seasons"].values() if d["gain"] > 0),
            "seasons": {int(s): [100 * d["pct"], d["z"]] for s, d in c["seasons"].items()}}


def subsets():
    import engines as E
    out = {}
    for pos, cands in SUBSET_CANDS.items():
        M = C.team_game(D.Mat(pos))
        P = C.candidates(pos, M)
        lead = None
        if pos == "RB":
            V, _ = E.legacy_values(M, ["om_lead"])
            lead = V["om_lead"] >= 0.5
        r = {}
        for c in cands:
            r[c] = {"all": _cmp(M, M.champ, P[c])}
            for n in (12, 24):
                m = C.decision_rows(M, [M.champ, P[c]], {pos: n})
                r[c][f"top{n}"] = _cmp(M, M.champ, P[c], m)
            if lead is not None:
                r[c]["lead"] = _cmp(M, M.champ, P[c], lead)
            print(pos, c, {k: (round(v["pct"], 2), round(v["z"], 2), round(v["seasons"].get(2026, [0, 0])[0], 2))
                           for k, v in r[c].items()}, flush=True)
        out[pos] = r
    (C.CC / "review_subsets.json").write_text(json.dumps(out, indent=1))
    return out


def _wmedian(x, w):
    o = np.argsort(x)
    x, w = x[o], w[o]
    cw = np.cumsum(w)
    return float(x[np.searchsorted(cw, 0.5 * cw[-1])])


def wshift(M, p, window, min_rows=C.SHIFT_MIN_ROWS):
    """champcheck.shift with a window over the earlier graded rows (see the module doc)."""
    k = M.graded & np.isin(M.season, T) & ~np.isnan(p)
    res = M.y - p
    out = p.copy()
    const = np.zeros(M.n)
    t_row = M.season + (M.week - 1) / SEASON_WEEKS
    for s, w in sorted(set(zip(M.season[k].tolist(), M.week[k].tolist()))):
        rows = (M.season == s) & (M.week == w) & ~np.isnan(p)
        past = k & ((M.season < s) | ((M.season == s) & (M.week < w)))
        if window == "last2":
            past &= (M.season > s - 2) | ((M.season == s - 2) & (M.week >= w))
        if past.sum() <= min_rows:
            continue
        if window == "decay1":
            age = (s + (w - 1) / SEASON_WEEKS) - t_row[past]
            c = _wmedian(res[past], 0.5 ** age)
        else:
            c = float(np.median(res[past]))
        out[rows] = np.maximum(p[rows] + c, 0.0)
        const[rows] = c
    return out, const


def trail():
    out = {}
    for pos, cands in (("RB", ("E6", "E3")), ("WR", ("E4", "E3")), ("TE", ("E6", "E1"))):
        M = C.team_game(D.Mat(pos))
        P = C.candidates(pos, M)
        k = M.graded & np.isin(M.season, T)
        r = {}
        for base in cands + ("champ",):
            p0 = M.champ if base == "champ" else P[base]
            for wdw in WINDOWS:
                ps, const = wshift(M, p0, wdw)
                kk = k & ~np.isnan(ps)
                cs = {int(s): [float(np.min(const[kk & (M.season == s)])), float(np.max(const[kk & (M.season == s)]))]
                      for s in T}
                r[f"{base}/{wdw}"] = {
                    "vs_champ": _cmp(M, M.champ, ps), "vs_unshifted": _cmp(M, p0, ps),
                    "under": float((M.y[kk] < ps[kk]).mean()),
                    "under_2026": float((M.y[kk & (M.season == 2026)] < ps[kk & (M.season == 2026)]).mean()),
                    "const_range": cs}
                if wdw != "expanding":
                    pe, _ = wshift(M, p0, "expanding")
                    r[f"{base}/{wdw}"]["vs_expanding"] = _cmp(M, pe, ps)
                x = r[f"{base}/{wdw}"]
                print(pos, base, wdw, "vs champ %+.3f%% z %.2f | vs unshifted %+.3f%% z %.2f | 2026 %+.2f | under %.3f/%.3f"
                      % (x["vs_champ"]["pct"], x["vs_champ"]["z"], x["vs_unshifted"]["pct"], x["vs_unshifted"]["z"],
                         x["vs_unshifted"]["seasons"][2026][0], x["under"], x["under_2026"]),
                      ("| vs expanding %+.3f%% z %.2f" % (x["vs_expanding"]["pct"], x["vs_expanding"]["z"])
                       if "vs_expanding" in x else ""), flush=True)
        out[pos] = r
    (C.CC / "review_trail.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    {"subsets": subsets, "trail": trail}[sys.argv[1]]()
