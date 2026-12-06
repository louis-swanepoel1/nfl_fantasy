"""Phase 4 review follow-up (offline; numpy): starter subsets and trailing-window median shifts.

    .cache/venv/bin/python scripts/dev/bakeoff/review.py subsets   # -> .cache/champcheck/review_subsets.json
    .cache/venv/bin/python scripts/dev/bakeoff/review.py trail     # -> .cache/champcheck/review_trail.json

subsets  Gain on the champion (team-game clusters) on the rows a lineup turns on: each week's top 12 and top 24 at
         the position by the champion or the candidate (union, graded), and at RB the lead backs (om_lead >= 0.5).
later    Rolling-origin later weeks, 2021-26 (needs live_replay.py later rows; restartable):
           export   members fitted before each build week w as export_live does (L2 weekly, M1 at its block's refit,
                    the champion), one file a (position, season, week) under .cache/champcheck/later/
           score    next week = the members on week w + 1's row as a build at w makes it: the store columns from
                    next_week_rows (point-in-time), the champion's legacy columns from week w's own row with
                    week w + 1's game (lines, rest, weather from w + 1; the opponent's points allowed as of w;
                    the x-implied products rescaled); neutral = fs_live.neutral on week w's row; later weeks
                    (w + 2 .. w + 5, same team) = (next + neutral) / 2. Graded on the points scored, paired with
                    the champion through the same path, clustered by target team-week, seasons at equal weight.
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


LATER = C.CC / "later"
LATER_CANDS = {"RB": "E6", "WR": "E4", "TE": "E6"}
GAME_LEGACY = ("implied", "li", "spread", "total", "short_rest", "wind", "cold")   # week w + 1's game
IMP_PRODUCTS = ("snap_x_imp", "opp_x_imp", "om_opp_x_imp", "om_xpts_imp_cq")       # history x implied
LAST_WEEK = 17
HORIZONS = (2, 3, 4, 5)


def later_export(positions=("RB", "WR", "TE"), seasons=T, w0=2, w1=16):
    import export_live as X
    import engines as E
    import own_model as OM
    import gzip
    LATER.mkdir(parents=True, exist_ok=True)
    for pos in positions:
        M = D.Mat(pos)
        V, rows = E.legacy_values(M, sorted(set(OM.FEATURES[pos]) | {"qb_own"}))
        cand = C.candidates(pos, M)
        c = LATER_CANDS[pos]
        _, const = C.shift(M, cand[c], return_const=True)
        m1s = {}
        for s in seasons:
            for w in range(w0, w1 + 1):
                f = LATER / f"export_{pos}_{s}_{w}.json.gz"
                if f.exists() or not M.test(s, w).any():
                    continue
                l2, _ = X.fit_l2(M, s, w)
                fw = max(x for x in X.R.REFIT_4W if x <= w)
                if (s, fw) not in m1s:
                    m1s = {(s, fw): X.fit_m1(M, s, w)[0]}
                ch, _ = X.fit_champ(M, s, w, V, rows)
                k = (M.season == s) & (M.week == w)
                blob = {"pos": pos, "season": s, "week": w, "l2": l2, "m1": m1s[(s, fw)], "champ": ch,
                        "candidates": [c], "shift": {c: float(const[k][0])}}
                f.write_bytes(gzip.compress(json.dumps(blob).encode()))
                print(pos, s, w, "exported", flush=True)


def _row(M, i, names):
    return {c: (None if np.isnan(v) else float(v)) for c, v in zip(names, M.X[i])}


def regame(next_row, w_row, oa_asof):
    """Week w's row with week w + 1's game (see the module doc). next_row: the w + 1 row from next_week_rows (the
    store columns); w_row: week w's Mat row (store + legacy); oa_asof: the opponent's points allowed as of w."""
    r = dict(next_row)
    for k in LEGACY:
        if k in w_row:
            r[k] = w_row[k]
    for k in GAME_LEGACY:
        if k in next_row:
            r[k] = next_row[k]
    if "opp_allowed" in r:
        r["opp_allowed"] = oa_asof if oa_asof is not None else next_row.get("opp_allowed")
    i0, i1 = w_row.get("implied"), next_row.get("implied")
    for k in IMP_PRODUCTS:
        v = w_row.get(k)
        if k in r and v is not None:
            r[k] = v * i1 / i0 if i0 and i1 else v
    return r


LEGACY = ()


def later_score(positions=("RB", "WR", "TE")):
    import gzip
    import fs_live as L
    import live_score as LS
    global LEGACY
    reg = L.registry()
    out = {}
    for pos in positions:
        M = D.Mat(pos)
        LEGACY = tuple(M.legacy)
        names = list(M.cols)
        lgi = {c: j for j, c in enumerate(M.legacy)}
        c = LATER_CANDS[pos]
        key = {(int(s), int(w), str(p)): i for i, (s, w, p) in enumerate(zip(M.season, M.week, M.pid))}
        recs = []
        for s in T:
            for w in range(2, LAST_WEEK):
                fe, fn = LATER / f"export_{pos}_{s}_{w}.json.gz", LATER / f"next_{s}_{w}.json.gz"
                if not (fe.exists() and fn.exists()):
                    continue
                exp = json.loads(gzip.decompress(fe.read_bytes()))
                N = json.loads(gzip.decompress(fn.read_bytes()))
                wk = np.where((M.season == s) & (M.week == w))[0]
                wrow = {}
                for i in wk:
                    d = _row(M, i, names)
                    d.update({k: (None if np.isnan(M.L[i, j]) else float(M.L[i, j])) for k, j in lgi.items()})
                    d.update(pos=pos, team=str(M.team[i]), opp=str(M.opp[i]))
                    wrow[str(M.pid[i])] = d
                oa = {}
                for d in wrow.values():
                    if d.get("opp_allowed") is not None:
                        oa.setdefault(d["opp"], d["opp_allowed"])
                nxt = {r["pid"]: r for r in N["rows"][pos]}
                pids = [p for p in nxt if p in wrow]
                rg = [regame(nxt[p], wrow[p], oa.get(nxt[p].get("opp"))) for p in pids]
                ne = [L.neutral(wrow[p], N["league"], reg) for p in pids]
                sc_rg = LS.score_week(exp, [dict(r, pid=p) for r, p in zip(rg, pids)])
                sc_lk = LS.score_week(exp, [nxt[p] for p in pids])
                sc_ne = LS.score_week(exp, [dict(r, pid=p) for r, p in zip(ne, pids)])
                for p in pids:
                    team1 = nxt[p].get("team")
                    vals = {}
                    for m in ("champ", c, c + "+s"):
                        vals[m] = (sc_rg[p][m], sc_ne[p][m], sc_lk[p][m])
                    for h in (1,) + HORIZONS:
                        i = key.get((s, w + h, p))
                        if i is None or w + h > LAST_WEEK or not M.graded[i] or str(M.team[i]) != team1:
                            continue
                        rec = {"s": s, "w": w, "h": h, "pid": p, "y": float(M.y[i]), "cl": f"{s}-{w + h}-{M.team[i]}"}
                        for m, (n1, n0, lk) in vals.items():
                            rec[m] = n1 if h == 1 else 0.5 * (n1 + n0)
                            rec[m + "|leaky"] = lk if h == 1 else 0.5 * (lk + n0)
                            rec[m + "|flat"] = n1
                        recs.append(rec)
                print(pos, s, w, len(pids), "of", len(nxt), "next rows have a week-w row", flush=True)
        (LATER / f"recs_{pos}.json").write_text(json.dumps(recs))
        out[pos] = later_table(pos, recs, c)
    (C.CC / "review_later.json").write_text(json.dumps(out, indent=1))
    return out


def _paired(recs, a, b):
    import score as S
    per = {}
    for s in T:
        rs = [r for r in recs if r["s"] == s]
        if not rs:
            continue
        y = np.array([r["y"] for r in rs])
        ea = np.abs(np.array([r[a] for r in rs]) - y)
        eb = np.abs(np.array([r[b] for r in rs]) - y)
        g, se = S.cluster_mean(ea - eb, np.array([r["cl"] for r in rs]))
        per[s] = (g, se, ea.mean(), len(rs))
    if not per:
        return None
    g = np.mean([v[0] for v in per.values()])
    se = np.sqrt(sum(v[1] ** 2 for v in per.values())) / len(per)
    mae = np.mean([v[2] for v in per.values()])
    return {"n": sum(v[3] for v in per.values()), "mae_a": float(mae), "pct": float(100 * g / mae), "z": float(g / se),
            "positive": sum(1 for v in per.values() if v[0] > 0),
            "seasons": {int(s): [float(100 * v[0] / v[2]), float(v[0] / v[1])] for s, v in per.items()}}


def later_table(pos, recs, c):
    out = {}
    for label, hs in (("next week", (1,)), ("later weeks (w+2..w+5)", HORIZONS), ("w+2", (2,))):
        rs = [r for r in recs if r["h"] in hs]
        out[label] = {"cand": _paired(rs, "champ", c), "cand+s": _paired(rs, "champ", c + "+s"),
                      "leaky cand+s (section 6 rows)": _paired(rs, "champ|leaky", c + "+s|leaky"),
                      "flat next, cand+s": _paired(rs, "champ|flat", c + "+s|flat") if hs != (1,) else None}
        x = out[label]["cand+s"]
        if x:
            print(pos, c + "+s", label, "n", x["n"], "%+.2f%% z %.2f pos %d 2026 %+.2f%%" % (
                x["pct"], x["z"], x["positive"], x["seasons"].get(2026, [0])[0]), flush=True)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "later":
        pos = tuple(sys.argv[3].split(",")) if len(sys.argv) > 3 else ("RB", "WR", "TE")
        {"export": later_export, "score": later_score}[sys.argv[2]](pos)
    else:
        {"subsets": subsets, "trail": trail}[sys.argv[1]]()
