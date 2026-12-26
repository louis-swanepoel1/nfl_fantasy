"""Test B, step 1: point-in-time line estimates for weeks with no posted line, scored against the closing line
(offline; numpy). Idea line_estimate of reports/registry/future_next_week.jsonl (registered in dc8b817d); report
reports/future_next_week.md, "Test B". Scores no fantasy points; nothing live reads this file.

Data: the repo's cached nflverse schedule (.cache/games.csv, the file scripts/sources.py's "nflverse schedule and
lines" loader keeps), regular seasons 2015-26: scores, spread_line (+ = home favoured), total_line. The file has no
dated or opening line (see LOOKAHEAD), so the look-ahead candidate is not available and is never back-filled.

For every (season, build week w0 = 3..15, game in week w0 + h, h = 2..5, to Week 17) each candidate is made from
facts before week w0's kickoff only:

  E0      today's: model.Data.lines / Data._ppg (each side's points scored and allowed over its last 8 games this
          season, before w0; (0, 44) under 2 games). The control.
  R_pts   ridge rating. y = mu + off[team] - def[opp] + e * edge, e = +1 at home, -1 away; mu (league mean) and the
          home edge are fitted on last season's games plus this season's before w0; off and def minimise the squared
          error on this season's games before w0 plus lam * (rating - carry * last season's final rating)^2.
          y = points scored.
  R_mkt   the same rating with y = the POSTED line's implied points (total / 2 +/- spread / 2) of games before w0.
  R_mix   the average of R_pts and R_mkt, each at its own setting.
  R_mkti  diagnostic mkt_incl_current_week: R_mkt also reading week w0's and w0 + 1's lines (closing lines stand in
          for the line posted at build: not strictly point-in-time).
  each R: implied = mu + s^h * (off[team] - def[opp]) + e * edge (the pull to the league mean grows with h).

Grids (derivation_protocol section 3): lam x2 steps, carry 0.1 steps, s 0.025 steps; `run` adds half steps around
the pooled optimum and fails if an optimum sits on a grid edge. Nested pick: season Y takes the candidate and
settings with the lowest implied-points MAE on seasons 2016..Y-1 only.

    python scripts/dev/futurenext/lines.py run        # table + .cache/futurenext/lines_b.json(.gz) for frame_b.py
    python scripts/dev/futurenext/lines.py check      # point-in-time check + E0 against the frame's stored lines
"""
import csv
import gzip
import json
import math
import os
import statistics
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
CACHE = ROOT / ".cache"
OUT = CACHE / "futurenext"
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as _P  # noqa: E402

# 2015 only seeds the prior; line error is scored 2016..LAST. LAST follows protocol.CURRENT (2026 when this was
# scored), so the weekly job's feed (train_weekly le_* steps) covers the season in play and its nested pick.
FIRST, LAST = 2015, int(_P.CURRENT)
SCORED = tuple(range(2016, LAST + 1))
FRAME = tuple(range(2021, LAST + 1))
W0, W1, LAST_WEEK = 3, 15, 17
HS = (2, 3, 4, 5)
MOVED = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
LAMS = [2.0 ** k for k in range(-5, 7)]
CARRY = [round(0.1 * k, 2) for k in range(0, 13)]
SHRINK = [round(0.70 + 0.025 * k, 3) for k in range(0, 15)]
KINDS = ("pts", "mkt", "mkti")
LOOKAHEAD = ("not available: the nflverse schedule file (games.csv) carries one spread_line and one total_line per "
             "game, the closing line, with no post time, no opening line and no history of moves; no dated "
             "look-ahead line exists in the repo's sources, so none is scored and none is back-filled from closing lines")


def load():
    """{season: [game]} regular season, team names as today's."""
    out = {}
    with open(CACHE / "games.csv", newline="") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames
        for r in rd:
            s = int(r["season"])
            if r["game_type"] != "REG" or not FIRST <= s <= LAST:
                continue

            def num(k):
                try:
                    return float(r[k])
                except (TypeError, ValueError):
                    return None
            out.setdefault(s, []).append({
                "id": r["game_id"], "week": int(r["week"]), "home": MOVED.get(r["home_team"], r["home_team"]),
                "away": MOVED.get(r["away_team"], r["away_team"]), "hs": num("home_score"), "as": num("away_score"),
                "spread": num("spread_line"), "total": num("total_line")})
    return out, cols


def teams_of(G):
    return sorted({t for gs in G.values() for g in gs for t in (g["home"], g["away"])})


# ------------------------------------------------------------------------------------------------ E0
def e0(games, w0, week):
    """{team: (spread, total)} for week `week`'s games: model.Data.lines on the facts before w0 (the same arithmetic,
    checked against the frame's stored estimate in `check`)."""
    score = {}
    for g in games:
        if g["week"] < w0 and g["hs"] is not None and g["as"] is not None:
            score[(g["home"], g["week"])] = (g["hs"], g["as"])
            score[(g["away"], g["week"])] = (g["as"], g["hs"])

    def ppg(team, idx):
        vals = [score[(team, w)][idx] for w in range(w0 - 1, 0, -1) if (team, w) in score][:8]
        return statistics.mean(vals) if len(vals) >= 2 else None
    out = {}
    for g in games:
        if g["week"] != week:
            continue
        for t, o in ((g["home"], g["away"]), (g["away"], g["home"])):
            mine = [ppg(t, 0), ppg(o, 1)]
            theirs = [ppg(o, 0), ppg(t, 1)]
            if None in mine + theirs:
                out[t] = (0.0, 44.0)
            else:
                pf, pa = statistics.mean(mine), statistics.mean(theirs)
                out[t] = (round(pf - pa, 1), round(pf + pa, 1))
    return out


# ------------------------------------------------------------------------------------------------ ratings
def obs(games, before, kind):
    """[(team, opp, e, y)] from games in weeks < before: scores (pts) or posted lines (mkt)."""
    out = []
    for g in games:
        if g["week"] >= before:
            continue
        if kind == "pts":
            a, b = g["hs"], g["as"]
        else:
            a = b = None
            if g["spread"] is not None and g["total"] is not None:
                a, b = g["total"] / 2 + g["spread"] / 2, g["total"] / 2 - g["spread"] / 2
        if a is None or b is None:
            continue
        out.append((g["home"], g["away"], 1.0, a))
        out.append((g["away"], g["home"], -1.0, b))
    return out


def rating(games, prev_games, w0, kind, lam, carry, prior, T):
    """(mu, edge, off, dfn) as known before week w0's kickoff. `prior` = last season's final (off, dfn) or None.
    kind mkti reads lines through week w0 + 1 (the diagnostic)."""
    k = "pts" if kind == "pts" else "mkt"
    cur = obs(games, w0 + (2 if kind == "mkti" else 0), k)
    base = cur + (obs(prev_games, 99, k) if prev_games else [])
    hy = [y for _t, _o, e, y in base if e > 0]
    ay = [y for _t, _o, e, y in base if e < 0]
    mu = (sum(hy) + sum(ay)) / (len(hy) + len(ay))
    edge = (sum(hy) / len(hy) - sum(ay) / len(ay)) / 2
    n = len(T)
    A = np.zeros((2 * n, 2 * n))
    b = np.zeros(2 * n)
    for t, o, e, y in cur:
        i, j = T[t], n + T[o]
        r = y - mu - e * edge
        A[i, i] += 1
        A[j, j] += 1
        A[i, j] -= 1
        A[j, i] -= 1
        b[i] += r
        b[j] -= r
    p = np.zeros(2 * n) if prior is None else carry * np.concatenate(prior)
    th = np.linalg.solve(A + lam * np.eye(2 * n), b + lam * p)
    return mu, edge, th[:n], th[n:]


def chain(G, T, kind, lam, carry):
    """{(season, w0): (mu, edge, off, dfn)} for every scored origin; last season's FINAL rating (all its games,
    its own prior carried the same way) is the prior."""
    out, prior, prev = {}, None, None
    for s in range(FIRST, LAST + 1):
        gs = G.get(s, [])
        for w0 in range(W0, W1 + 1):
            if s > FIRST:
                out[(s, w0)] = rating(gs, prev, w0, kind, lam, carry, prior, T)
        _mu, _e, off, dfn = rating(gs, prev, 99, "pts" if kind == "pts" else "mkt", lam, carry, prior, T)
        prior, prev = (off, dfn), gs
    return out


# ------------------------------------------------------------------------------------------------ targets
def targets(G, T):
    """One row per (season, w0, h, game) with a closing line: index arrays for the vectorised scoring."""
    R = {k: [] for k in ("s", "w0", "h", "gi", "home", "away", "sp", "tot", "e0sp", "e0tot")}
    ids = []
    for s in SCORED:
        gs = G[s]
        for w0 in range(W0, W1 + 1):
            for h in HS:
                wk = w0 + h
                if wk > LAST_WEEK:
                    continue
                est = e0(gs, w0, wk)
                for g in gs:
                    if g["week"] != wk or g["spread"] is None or g["total"] is None:
                        continue
                    R["s"].append(s), R["w0"].append(w0), R["h"].append(h)
                    R["home"].append(T[g["home"]]), R["away"].append(T[g["away"]])
                    R["sp"].append(g["spread"]), R["tot"].append(g["total"])
                    R["e0sp"].append(est[g["home"]][0]), R["e0tot"].append(est[g["home"]][1])
                    if g["id"] not in ids:
                        ids.append(g["id"])
                    R["gi"].append(ids.index(g["id"]) if len(ids) < 2 or ids[-1] != g["id"] else len(ids) - 1)
    R = {k: np.array(v, dtype=float if k in ("sp", "tot", "e0sp", "e0tot") else int) for k, v in R.items()}
    # cluster = the target game (the same game is estimated from up to four origins)
    key = {}
    R["gi"] = np.array([key.setdefault((int(s), int(w + h), int(a)), len(key))
                        for s, w, h, a in zip(R["s"], R["w0"], R["h"], R["home"])])
    return R


def predict(R, ch, s):
    """(home implied, away implied) for every target row at shrink s."""
    n = len(R["s"])
    hi, ai = np.empty(n), np.empty(n)
    for key in set(zip(R["s"].tolist(), R["w0"].tolist())):
        m = (R["s"] == key[0]) & (R["w0"] == key[1])
        mu, edge, off, dfn = ch[key]
        f = s ** R["h"][m]
        hi[m] = mu + f * (off[R["home"][m]] - dfn[R["away"][m]]) + edge
        ai[m] = mu + f * (off[R["away"][m]] - dfn[R["home"][m]]) - edge
    return hi, ai


def errs(R, hi, ai):
    """per target row: (implied-points abs error, mean of the two sides; spread abs error; total abs error)."""
    ch, ca = R["tot"] / 2 + R["sp"] / 2, R["tot"] / 2 - R["sp"] / 2
    return (np.abs(hi - ch) + np.abs(ai - ca)) / 2, np.abs((hi - ai) - R["sp"]), np.abs((hi + ai) - R["tot"])


def e0_pred(R):
    return R["e0tot"] / 2 + R["e0sp"] / 2, R["e0tot"] / 2 - R["e0sp"] / 2


class Grid:
    """Implied-points error of every (lam, carry, s) for one kind; chains cached so half steps can be added."""

    def __init__(self, G, T, R, kind):
        self.G, self.T, self.R, self.kind = G, T, R, kind
        self.ch, self.err = {}, {}

    def add(self, lams, carries, shrinks):
        for lam in lams:
            for c in carries:
                if (lam, c) not in self.ch:
                    self.ch[(lam, c)] = chain(self.G, self.T, self.kind, lam, c)
                for s in shrinks:
                    if (lam, c, s) not in self.err:
                        self.err[(lam, c, s)] = errs(self.R, *predict(self.R, self.ch[(lam, c)], s))[0].astype(np.float32)

    def best(self, mask):
        keys = list(self.err)
        m = np.array([self.err[k][mask].mean() for k in keys])
        i = int(m.argmin())
        return keys[i], float(m[i])

    def pred(self, key):
        return predict(self.R, self.ch[key[:2]], key[2])


def refine(g, mask):
    """Half steps around the optimum; extend any axis whose optimum sits on its edge. Returns the optimum."""
    lams, cs, ss = list(LAMS), list(CARRY), list(SHRINK)
    g.add(lams, cs, ss)
    for _ in range(8):
        (lam, c, s), _m = g.best(mask)
        grew = False
        if lam == max(lams):
            lams.append(lam * 2), g.add([lam * 2], cs, ss)
            grew = True
        if lam == min(lams):
            lams.append(lam / 2), g.add([lam / 2], cs, ss)
            grew = True
        if c == max(cs):
            cs.append(round(c + 0.1, 2)), g.add(lams, [cs[-1]], ss)
            grew = True
        if s == max(ss):
            ss.append(round(s + 0.025, 3)), g.add(lams, cs, [ss[-1]])
            grew = True
        if s == min(ss):
            ss.append(round(s - 0.025, 3)), g.add(lams, cs, [ss[-1]])
            grew = True
        if not grew:
            break
    (lam, c, s), _m = g.best(mask)
    half_l = [lam * math.sqrt(2), lam / math.sqrt(2)]
    half_c = [round(c + 0.05, 2)] + ([round(c - 0.05, 2)] if c >= 0.05 else [])
    half_s = [round(s + 0.0125, 4), round(s - 0.0125, 4)]
    g.add(half_l, [c] + half_c, [s] + half_s)
    g.add([lam], half_c, [s] + half_s)
    g.add([lam], [c], half_s)
    g.axes = (sorted(set(lams)), sorted(set(cs)), sorted(set(ss)))
    return g.best(mask)


def cl_se(d, gi):
    """SE of the mean of d with rows clustered by target game."""
    n = int(gi.max()) + 1
    sums = np.bincount(gi, weights=d, minlength=n)
    cnt = np.bincount(gi, minlength=n)
    keep = cnt > 0
    sums, k = sums[keep] - d.mean() * cnt[keep], keep.sum()
    return float(math.sqrt(k / (k - 1) * (sums ** 2).sum()) / len(d))


def profile(g, best, mask, axis):
    """[(value, MAE, within 1 SE of the best)] along one axis at the others' optimum, and the plateau centre."""
    R = g.R
    out = []
    for k in sorted(g.err):
        if all(k[i] == best[i] for i in range(3) if i != axis):
            d = (g.err[k] - g.err[best])[mask].astype(float)
            out.append((k[axis], float(g.err[k][mask].mean()), bool(d.mean() <= cl_se(d, R["gi"][mask]) or k == best)))
    inside = [v for v, _m, ok in out if ok]
    return out, statistics.median(inside)


def bootstrap(g, mask, n=300, seed=7):
    """Pooled optimum re-picked on resampled target games: 2.5-97.5% of each setting."""
    R = g.R
    keys = list(g.err)
    gi = R["gi"][mask]
    ng = int(gi.max()) + 1
    S = np.stack([np.bincount(gi, weights=g.err[k][mask], minlength=ng) for k in keys])      # config x game sums
    rng = np.random.default_rng(seed)
    picks = []
    for _ in range(n):
        w = np.bincount(rng.integers(0, ng, ng), minlength=ng)
        picks.append(keys[int((S @ w).argmin())])
    P = np.array(picks)
    return {nm: [float(np.percentile(P[:, i], 2.5)), float(np.percentile(P[:, i], 97.5))]
            for i, nm in enumerate(("lam", "carry", "shrink"))}


def table(R, pred, mask):
    """MAE of implied points, spread, total: all h and by h."""
    e = errs(R, *pred)
    out = {"all": [round(float(x[mask].mean()), 3) for x in e], "n": int(mask.sum())}
    for h in HS:
        m = mask & (R["h"] == h)
        out[f"h{h}"] = [round(float(x[m].mean()), 3) for x in e]
    return out


def run():
    G, cols = load()
    T = {t: i for i, t in enumerate(teams_of(G))}
    R = targets(G, T)
    allm = np.ones(len(R["s"]), bool)
    grids = {k: Grid(G, T, R, k) for k in KINDS}
    res = {"lookahead": LOOKAHEAD, "schedule_columns": cols, "rows": int(len(R["s"])),
           "target_games": int(R["gi"].max()) + 1, "seasons": list(SCORED), "grid": {}, "pooled": {}, "nested": {}}
    pooled = {}
    for k in KINDS:
        best, m = refine(grids[k], allm)
        pooled[k] = best
        axes = grids[k].axes
        prof = {}
        for i, nm in enumerate(("lam", "carry", "shrink")):
            pr, centre = profile(grids[k], best, allm, i)
            prof[nm] = {"curve": [[round(v, 4), round(mm, 4), ok] for v, mm, ok in pr], "plateau_centre": centre,
                        "edge": best[i] in (min(axes[i]), max(axes[i])) and not (nm == "carry" and best[i] == 0)}
            assert not prof[nm]["edge"], (k, nm, best)
        res["pooled"][k] = {"lam": best[0], "carry": best[1], "shrink": best[2], "mae_implied": round(m, 4),
                            "bootstrap_95": bootstrap(grids[k], allm), "profile": prof}
        res["grid"][k] = {"lam": axes[0], "carry": axes[1], "shrink": axes[2], "points": len(grids[k].err)}
        print(k, "pooled best", best, round(m, 4), res["pooled"][k]["bootstrap_95"],
              {nm: prof[nm]["plateau_centre"] for nm in prof}, flush=True)

    P0 = e0_pred(R)

    def mix(a, b):
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    # nested pick: season Y on 2016..Y-1 only
    npred = (np.full(len(allm), np.nan), np.full(len(allm), np.nan))
    for Y in SCORED[1:]:
        before = R["s"] < Y
        assert not (before & (R["s"] >= Y)).any()
        bk = {k: grids[k].best(before)[0] for k in ("pts", "mkt")}
        cand = {"E0": P0, "R_pts": grids["pts"].pred(bk["pts"]), "R_mkt": grids["mkt"].pred(bk["mkt"])}
        cand["R_mix"] = mix(cand["R_pts"], cand["R_mkt"])
        maes = {c: float(errs(R, *p)[0][before].mean()) for c, p in cand.items()}
        win = min(maes, key=maes.get)
        m = R["s"] == Y
        npred[0][m], npred[1][m] = cand[win][0][m], cand[win][1][m]
        res["nested"][Y] = {"picked": win, "settings": {k: list(bk[k]) for k in bk},
                            "mae_before": {c: round(v, 4) for c, v in maes.items()},
                            "mae_in_season": {c: round(float(errs(R, *p)[0][m].mean()), 4) for c, p in cand.items()}}
        print(Y, win, res["nested"][Y]["settings"], res["nested"][Y]["mae_before"], res["nested"][Y]["mae_in_season"],
              flush=True)
    # the variants fed to the models (frame seasons): pooled-best settings, with and without the pull
    V = {"e0": P0, "pick": npred}
    for k, nm in (("pts", "pts"), ("mkt", "mkt"), ("mkti", "mkti")):
        V[nm] = grids[k].pred(pooled[k])
        grids[k].add([pooled[k][0]], [pooled[k][1]], [1.0])
        V[nm + "0"] = grids[k].pred((pooled[k][0], pooled[k][1], 1.0))
    V["mix"], V["mix0"] = mix(V["pts"], V["mkt"]), mix(V["pts0"], V["mkt0"])
    # mkt_incl nested too (descriptive)
    ni = (np.full(len(allm), np.nan), np.full(len(allm), np.nan))
    for Y in SCORED[1:]:
        p = grids["mkti"].pred(grids["mkti"].best(R["s"] < Y)[0])
        m = R["s"] == Y
        ni[0][m], ni[1][m] = p[0][m], p[1][m]
    V["mkti_nested"] = ni
    scored = R["s"] >= SCORED[1]
    res["line_error"] = {"columns": ["implied points", "spread", "total"], "seasons": "2017-26 (the nested pick's)",
                         "variants": {v: table(R, p, scored) for v, p in V.items()},
                         "frame_seasons_2021_26": {v: table(R, p, R["s"] >= 2021) for v, p in V.items()},
                         "all_2016_26_non_nested": {v: table(R, p, allm) for v, p in V.items() if v not in ("pick", "mkti_nested")},
                         "by_season_implied": {int(Y): {v: round(float(errs(R, *p)[0][R["s"] == Y].mean()), 3)
                                                        for v, p in V.items()} for Y in SCORED[1:]}}
    d = (errs(R, *V["pick"])[0] - errs(R, *P0)[0])[scored]
    res["line_error"]["pick_vs_e0"] = {"gain": round(float(-d.mean()), 4), "se": round(cl_se(d, R["gi"][scored]), 4)}
    for v in ("e0", "pick", "pts", "mkt", "mix", "mkti", "mkti_nested"):
        print(v, res["line_error"]["variants"][v], flush=True)
    # lines for frame_b.py: {season: {w0: {h: {team: {variant: [team spread, total]}}}}}, rounded as Data.lines rounds
    inv = {i: t for t, i in T.items()}
    feed = {}
    for i in np.where(R["s"] >= FRAME[0])[0]:
        d = feed.setdefault(int(R["s"][i]), {}).setdefault(int(R["w0"][i]), {}).setdefault(int(R["h"][i]), {})
        for v, (hi, ai) in V.items():
            if v in ("e0", "mkti_nested"):
                continue
            sp, tot = round(float(hi[i] - ai[i]), 1), round(float(hi[i] + ai[i]), 1)
            d.setdefault(inv[int(R["home"][i])], {})[v] = [sp, tot]
            d.setdefault(inv[int(R["away"][i])], {})[v] = [-sp, tot]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "lines_b.json.gz").write_bytes(gzip.compress(json.dumps(feed).encode(), 5))
    (OUT / "lines_b_result.json").write_text(json.dumps(res, sort_keys=True))
    print("wrote", OUT / "lines_b.json.gz", flush=True)
    return res


def check():
    """(1) a rating for week w0 does not move when any game at or after w0 is altered (mkti: after w0 + 1);
    (2) E0 here equals the estimate the frame stored (model.Data.lines on the facts cut at w0)."""
    G, _c = load()
    T = {t: i for i, t in enumerate(teams_of(G))}
    rng = np.random.default_rng(3)
    worst = 0.0
    for kind in KINDS:
        for (s, w0) in ((2019, 3), (2022, 8), (2024, 15), (2026, 10)):
            a = chain(G, T, kind, 2.0, 0.5)[(s, w0)]
            cut = w0 + (2 if kind == "mkti" else 0)
            G2 = {y: [dict(g) for g in gs] for y, gs in G.items()}
            for y, gs in G2.items():
                for g in gs:
                    if (y, g["week"]) >= (s, cut):
                        for k in ("hs", "as", "spread", "total"):
                            g[k] = float(rng.integers(0, 60))
            b = chain(G2, T, kind, 2.0, 0.5)[(s, w0)]
            worst = max(worst, abs(a[0] - b[0]), abs(a[1] - b[1]), float(np.abs(a[2] - b[2]).max()),
                        float(np.abs(a[3] - b[3]).max()))
            G3 = {y: [dict(g) for g in gs] for y, gs in G.items()}       # the control of the check: a game BEFORE moves it
            for g in G3[s]:
                if g["week"] == w0 - 1:
                    g["hs"], g["spread"] = (g["hs"] or 0) + 20, (g["spread"] or 0) + 9
            c = chain(G3, T, kind, 2.0, 0.5)[(s, w0)]
            assert float(np.abs(a[2] - c[2]).max()) > 1e-6, "an earlier game must move the rating"
    assert worst == 0.0, worst
    n = bad = 0
    for s in FRAME:
        for w0 in range(W0, W1 + 1):
            f = CACHE / "futuremodel" / "rows" / f"fut_{s}_{w0}.json.gz"
            F = json.loads(gzip.decompress(f.read_bytes()))
            for h, d in F["h"].items():
                est = e0(G[s], w0, w0 + int(h))
                for t, (sp, tot, _a, _b) in d["lines"].items():
                    n += 1
                    bad += est.get(t) != (sp, tot)
            # E0 must not move when later games change either
            est2 = e0([dict(g, hs=1.0, **{"as": 2.0}) if g["week"] >= w0 else g for g in G[s]], w0, w0 + 2)
            assert est2 == e0(G[s], w0, w0 + 2)
    assert bad == 0, (bad, n)
    print(json.dumps({"point_in_time_max_change": worst, "e0_vs_frame_lines": {"team_games": n, "differ": bad}}))
    return {"point_in_time_max_change": worst, "e0_team_games": n, "e0_differ": bad}


if __name__ == "__main__":
    {"run": run, "check": check}[sys.argv[1]]()
