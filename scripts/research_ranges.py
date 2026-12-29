"""Are the published ranges truthful? Coverage and pinball loss of the p10-p90 range (offline; numpy).

    python scripts/research_ranges.py prep  --work DIR    # rolling-origin rows (a few minutes), cached in DIR
    python scripts/research_ranges.py score --work DIR    # tables, candidates, verdicts -> reports/research_ranges.json
    python scripts/research_ranges.py ownrows --work DIR  # only the rows `params` reads (one walk; reserve lists out)
    python scripts/research_ranges.py params --work DIR   # write data/range_params.json (adopted: candidate E)

What is measured. For every row the board would publish, 2021-26, rolling origin:
  * the projection is our own model's mean (own_model without its median offset, the number
    sim.board_player hands the range), fitted only on earlier weeks;
  * the range is sim.player_quantiles with the distributions sim.fit learns from weeks before
    it (the decision matrix's walk-forward projections, as data/sim_params.json was built) and
    the live spread; the chance of playing is the row's point-in-time p_play.
Rows ("published"): calibrate.Data.graded's level (someone projected 3+), 2021-26, either played
with a known score, or expected to play and didn't: not played, chance of playing > 0, not ruled
out or on a reserve list (status.category), a Sleeper id, and not a replaced kicker
(sim_fit.attach's rule). Those score 0.

Scored on pinball loss at 0.1 and 0.9 (a range is a pair of quantiles; the median, and so MAE,
is untouched by every candidate), with coverage beside it. Row by row on identical rows, paired
SEs clustered by team-game, seasons pooled with equal weights (protocol.pooled), verdicts by
own_model.adopt_verdict. The factor tables (A-D) are fitted on earlier seasons only; E's
distributions on earlier weeks (sim.fit before each week, from 2022: our own projections start in
2021). So 2021 scores exactly 0 for every candidate, and the no-change control scores exactly 0.
"""
from __future__ import annotations

import argparse
import gzip
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_views as V  # noqa: E402
import protocol as P  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402
import status as AV  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402
from stats import cluster_mean  # noqa: E402

OUT = ROOT / "reports" / "research_ranges.json"
TAUS = sim.RANGE_TAUS
POS = sim.POSITIONS
SKILL = ("RB", "WR", "TE")
KGRID = np.round(np.arange(0.40, 2.51, 0.02), 2)
SHRINK_N = 400.0        # rows of the position's factor in a cell's factor
SOUND = ("a published 10th-90th percentile range must hold 80% of results; a width that depends on how "
         "steady his role is models something real and measured")


# ---------------------------------------------------------------------------
# prep: rolling-origin rows
# ---------------------------------------------------------------------------
def role_spread(hist, g, s, w, pos):
    """SD and SD / mean of his share (RB: of RB carries; else of targets) and SD of his snap share
    over his last 4 games (this season or last), strictly before (s, w). None with under 3."""
    if not g or pos not in SKILL:
        return None, None, None
    past = [(k, gm) for k, gm in hist.before(g, s, w) if k[0] >= s - 1][-4:]
    if len(past) < 3:
        return None, None, None
    sh = [OM._share(hist, k[0], k[1], gm, pos) for k, gm in past]
    sn = [hist.extra.get((g, k[0], k[1]), {}).get("snap") for k, _ in past]
    sn = [x for x in sn if x is not None]
    m = statistics.mean(sh)
    return (statistics.pstdev(sh), statistics.pstdev(sh) / m if m >= 0.02 else None,
            statistics.pstdev(sn) if len(sn) >= 3 else None)


def reserve_out(rows, reserve) -> "np.ndarray":
    """Each row's point-in-time chance of playing, 0 on a reserve list that week (sim_fit.on_reserve)."""
    return np.array([0.0 if SF.on_reserve(r, reserve) else 1.0 if r.get("p_play") is None else float(r["p_play"])
                     for r in rows])


def own_rows(rows, mean, pp_row, reserve) -> list[dict]:
    """sim.fit rows on our own model's walk-forward mean (no Sleeper input). `actual` and `played` are the
    outcome only; a reserve-list row carries chance 0 and `reserve`."""
    kicked = {(r["season"], r["week"], r["team"]) for r in rows if r["pos"] == "K" and r.get("played")}
    out = []
    for i, r in enumerate(rows):
        if np.isnan(mean[i]) or not r.get("sleeper_id"):
            continue
        if r["pos"] == "K" and not r.get("played") and (r["season"], r["week"], r["team"]) in kicked:
            continue
        pl = bool(r.get("played")) and r.get("actual") is not None
        out.append({"season": r["season"], "week": r["week"], "pos": r["pos"], "proj": float(mean[i]),
                    "p_play": float(pp_row[i]), "played": bool(r.get("played")),
                    "actual": float(r.get("actual") or 0.0) if pl else 0.0, "src": "own",
                    **({"reserve": True, "p0": 1.0 if r.get("p_play") is None else float(r["p_play"])}
                       if SF.on_reserve(r, reserve) else {})})      # p0: the packed chance, for before/after checks
    return out


def own_only(work: Path, log=print) -> list[dict]:
    """ownrows.json.gz alone (what `params` reads), without prep's range replay: one walk of our own model."""
    rows = E.augmented_rows(log)
    for r in rows:
        r["sleeper"] = None              # no Sleeper number can reach the mean (it is no input; this keeps it so)
    D = C.Data(rows, C.opponents())
    D.graded = np.isin(D.season, E.TARGETS) & np.isin(D.pos, POS)
    mean = E.walk(D, E.Cols(D), lambda p: OM.FEATURES[p], calib=False)
    reserve = SF.reserve_status()
    ownrows = own_rows(rows, mean, reserve_out(rows, reserve), reserve)
    work.mkdir(parents=True, exist_ok=True)
    (work / "ownrows.json.gz").write_bytes(gzip.compress(json.dumps(ownrows).encode(), 6))
    log(f"wrote {work / 'ownrows.json.gz'}: {len(ownrows)} rows, {sum(1 for r in ownrows if r.get('reserve'))} on a reserve list")
    return ownrows


def prep(work: Path, log=print, proj_dir: Path | None = None):
    t0 = time.time()
    rows = E.augmented_rows(log)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    n = D.n
    in_t = np.isin(D.season, E.TARGETS) & np.isin(D.pos, POS)
    graded0 = D.graded.copy()
    D.graded = in_t                      # predict every row, not only the played ones
    med = E.walk(D, cols, lambda p: OM.FEATURES[p])
    mean = E.walk(D, cols, lambda p: OM.FEATURES[p], calib=False)
    D.graded = graded0
    log(f"own model walked twice ({time.time() - t0:.0f}s)")
    lvl = np.fmax(np.fmax(np.nan_to_num(D.sleeper), np.nan_to_num(D.base)), np.nan_to_num(D.recent))
    kicked = {(r["season"], r["week"], r["team"]) for r in rows if r["pos"] == "K" and r.get("played")}
    reserve = SF.reserve_status()
    # a player on a reserve list that week is ruled out, as a live board rules him out on Sleeper's status: he
    # is no "expected to play and didn't" row and no "no listing, sat" sample (reports/sim_params_refit.md)
    pp_row = reserve_out(rows, reserve)
    cat = [AV.category(r.get("status")) for r in rows]
    played = D.trainable
    exp_zero = np.array([(not r.get("played")) and pp_row[i] > 0 and bool(r.get("sleeper_id"))
                         and cat[i] in (AV.HEALTHY, AV.QUESTIONABLE, AV.DOUBTFUL)
                         and not (r["pos"] == "K" and (r["season"], r["week"], r["team"]) in kicked)
                         for i, r in enumerate(rows)])
    pub = in_t & (lvl >= 3) & ~np.isnan(mean) & (played | exp_zero)
    actual = np.where(played, np.nan_to_num(D.actual), 0.0)

    # the simulator's distributions, as the live file is built: from the matrix's walk-forward projection
    # (pre-kickoff projections only: sim_fit.attach refuses the old sim_proj.json, which read Sleeper's
    # projection as stored after the game)
    simrows = SF.attach(rows, SF.pregame_projections(rows, proj_dir or work)["proj"], reserve)
    ownrows = own_rows(rows, mean, pp_row, reserve)     # candidate E: the same fit on our own model's mean
    work.mkdir(parents=True, exist_ok=True)
    (work / "ownrows.json.gz").write_bytes(gzip.compress(json.dumps(ownrows).encode(), 6))
    spread = sim.load_params().get("spread", {})
    Q = np.full((n, len(TAUS)), np.nan)
    QE = np.full((n, len(TAUS)), np.nan)
    QE2 = np.full((n, len(TAUS)), np.nan)   # E's spread, the simulator's chance that a healthy-looking player sits
    ppub = np.full(n, np.nan)
    by_sw = defaultdict(list)
    for i in np.where(pub)[0]:
        by_sw[(int(D.season[i]), int(D.week[i]))].append(i)
    for (s, w), idx in sorted(by_sw.items()):
        params = sim.fit(simrows, s, w)
        params["spread"] = spread
        pe = sim.fit(ownrows, s, w, ranges=True) if s >= 2022 else None
        for i in idx:
            r = sim.player_quantiles(D.pos[i], float(mean[i]), float(pp_row[i]), params, TAUS)
            if r is None:
                continue
            Q[i], ppub[i] = r["q"], r["p_play"]
            if pe is not None:
                re_ = sim.player_quantiles(D.pos[i], float(mean[i]), float(pp_row[i]), pe, TAUS)
                if re_ is not None:
                    QE[i] = re_["q"]
                    QE2[i] = sim.player_quantiles(D.pos[i], float(mean[i]), float(pp_row[i]), pe, TAUS, sits=params)["q"]
        log(f"ranges {s} W{w}: {len(idx)} rows ({time.time() - t0:.0f}s)")
    pub &= ~np.isnan(Q[:, 0])

    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    sd = np.full(n, np.nan)
    cv = np.full(n, np.nan)
    snsd = np.full(n, np.nan)
    ev = {k: np.zeros(n, bool) for k in V.EVENTS}
    for i in np.where(pub)[0]:
        r = rows[i]
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        a, b, c = role_spread(hist, g, r["season"], r["week"], r["pos"])
        sd[i] = np.nan if a is None else a
        cv[i] = np.nan if b is None else b
        snsd[i] = np.nan if c is None else c
        for k, v in V.events(r).items():
            ev[k][i] = v
    k = np.where(pub)[0]
    work.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        work / "ranges_prep.npz", season=D.season[k], week=D.week[k], pos=D.pos[k], cluster=D.cluster[k],
        actual=actual[k], played=played[k], p_play=pp_row[k], pp=ppub[k], mean=mean[k], med=med[k], Q=Q[k], QE=QE[k],
        QE2=QE2[k], sleeper=np.nan_to_num(D.sleeper[k]),
        sd=sd[k], cv=cv[k], snsd=snsd[k], quest=np.array([cat[i] == AV.QUESTIONABLE for i in k]),
        doubt=np.array([cat[i] == AV.DOUBTFUL for i in k]), graded=graded0[k],
        relevant=np.array([sim.relevant(D.pos[i], float(mean[i])) for i in k]),
        name=np.array([rows[i].get("name") or "" for i in k]), **{"ev_" + a: b[k] for a, b in ev.items()})
    log(f"prep done: {len(k)} published rows ({time.time() - t0:.0f}s)")


# ---------------------------------------------------------------------------
# scoring
# ---------------------------------------------------------------------------
class Rows:
    def __init__(self, work: Path):
        z = np.load(work / "ranges_prep.npz", allow_pickle=False)
        for k in z.files:
            setattr(self, k, z[k])
        self.n = len(self.actual)
        # E (adopted form): the refit spread with the simulator's chance that a healthy-looking player
        # sits. E_sits: the refit's own chance of sitting as well.
        self.QE, self.QE_sits = self.QE2, self.QE
        self.state = {
            "healthy": ~self.quest & ~self.doubt & ~self.ev_returner & ~self.ev_teammate_out & ~self.ev_qb_change
                       & (self.p_play >= 0.99),
            "questionable": self.quest, "returner": self.ev_returner, "teammate_out": self.ev_teammate_out,
            "qb_change": self.ev_qb_change, "new_team": self.ev_new_team,
            "other_doubt": ~self.quest & (self.p_play < 0.99)}


def _sub(self, keep):
    o = Rows.__new__(Rows)
    for k, v in self.__dict__.items():
        if isinstance(v, np.ndarray):
            setattr(o, k, v[keep])
    o.n = int(keep.sum())
    o.state = {k: v[keep] for k, v in self.state.items()}
    return o


Rows.sub = _sub


def pinball(y, q, tau):
    d = y - q
    return np.where(d >= 0, tau * d, (tau - 1) * d)


def widen(Q, k_lo, k_hi):
    """The published quantiles with the floor side scaled by k_lo and the ceiling side by k_hi
    around the published median (sim.adjust_quantiles on arrays). k_*: scalars, per-row arrays, or
    {tau index: per-row array}."""
    out = Q.copy()
    p50 = Q[:, 2]
    for j, tau in enumerate(TAUS):
        if tau == 0.5:
            continue
        k = k_lo if tau < 0.5 else k_hi
        if isinstance(k, dict):
            k = k[j]
        x = p50 + k * (Q[:, j] - p50)
        out[:, j] = np.where(Q[:, j] >= 0, np.maximum(x, 0.0), x) if tau < 0.5 else x
    out[:, 1] = np.clip(out[:, 1], out[:, 0], p50)
    out[:, 3] = np.clip(out[:, 3], p50, out[:, 4])
    return out


def loss_of(R, Q):
    return pinball(R.actual, Q[:, 0], 0.1), pinball(R.actual, Q[:, 2], 0.5), pinball(R.actual, Q[:, 4], 0.9)


def cover(R, Q, m) -> dict:
    """Coverage and pinball loss on rows m, SEs clustered by team-game."""
    if not m.any():
        return {"n": 0}
    y, cl = R.actual[m], R.cluster[m].tolist()
    below = (y < Q[m, 0] - 1e-9)
    above = (y > Q[m, 4] + 1e-9)
    inside = ~below & ~above
    mid = (y >= Q[m, 1] - 1e-9) & (y <= Q[m, 3] + 1e-9)
    ci = cluster_mean(inside.astype(float).tolist(), cl)
    cb = cluster_mean(below.astype(float).tolist(), cl)
    ca = cluster_mean(above.astype(float).tolist(), cl)
    l10, l50, l90 = (x[m] for x in loss_of(R, Q))
    return {"n": int(m.sum()), "below": round(cb["mean"], 4), "below_se": _r(cb["se"]),
            "inside": round(ci["mean"], 4), "inside_se": _r(ci["se"]),
            "above": round(ca["mean"], 4), "above_se": _r(ca["se"]),
            "inside_25_75": round(float(mid.mean()), 4),
            "under_p50": round(float((y < Q[m, 2] - 1e-9).mean()), 4),
            "at_or_under_p10": round(float((y <= Q[m, 0] + 1e-9).mean()), 4),
            "at_p10_tie": round(float((np.abs(y - Q[m, 0]) <= 1e-9).mean()), 4),
            "pin10": round(float(l10.mean()), 4), "pin50": round(float(l50.mean()), 4),
            "pin90": round(float(l90.mean()), 4), "width": round(float((Q[m, 4] - Q[m, 0]).mean()), 2)}


def _r(x, k=4):
    return None if x is None else round(x, k)


def paired(R, la, lb, m) -> dict:
    """Per-row loss a minus loss b on rows m (+ = b better), clustered by team-game."""
    if not m.any():
        return {"n": 0}
    d = cluster_mean((la[m] - lb[m]).tolist(), R.cluster[m].tolist())
    a = float(la[m].mean())
    return {"n": d["n"], "mae_a": round(a, 5), "mae_b": round(float(lb[m].mean()), 5), "gain": round(d["mean"], 5),
            "se": None if d["se"] is None else round(d["se"], 5), "z": None if d["z"] is None else round(d["z"], 2),
            "pct": round(d["mean"] / a, 4) if a else None}


def thirds(x, m):
    """Low / mid / high labels of x within rows m (NaN: 'n/a'); edges from rows m."""
    lab = np.full(len(x), "n/a", dtype=object)
    ok = m & ~np.isnan(x)
    if ok.sum() < 30:
        return lab, None
    e = np.quantile(x[ok], [1 / 3, 2 / 3])
    lab[ok & (x <= e[0])] = "low"
    lab[ok & (x > e[0]) & (x <= e[1])] = "mid"
    lab[ok & (x > e[1])] = "high"
    return lab, [float(v) for v in e]


def within_pos(R, x, base):
    """Thirds of x within each position (labels pooled across positions)."""
    lab = np.full(R.n, "n/a", dtype=object)
    for p in POS:
        l, _ = thirds(x, base & (R.pos == p))
        k = base & (R.pos == p)
        lab[k] = l[k]
    return lab


def today(R, Q, keep=None) -> dict:
    """The main table: reliability of the range (rows `keep`; default all)."""
    if keep is not None:
        R = R.sub(keep)
        Q = Q[keep]
    all_ = np.ones(R.n, bool)
    out = {"overall": {"all": cover(R, Q, all_), "played_only": cover(R, Q, R.played),
                       "floor_above_0": cover(R, Q, Q[:, 0] > 0), "floor_at_0": cover(R, Q, Q[:, 0] <= 0),
                       "expected_but_sat": cover(R, Q, ~R.played),
                       "fantasy_relevant": cover(R, Q, R.relevant),
                       "graded_set": cover(R, Q, R.graded)}}
    out["position"] = {p: cover(R, Q, R.pos == p) for p in POS}
    out["position_relevant"] = {p: cover(R, Q, (R.pos == p) & R.relevant) for p in POS}
    out["season"] = {int(s): cover(R, Q, R.season == s) for s in sorted(set(R.season.tolist()))}
    lv = within_pos(R, R.mean, all_)
    out["level"] = {k: cover(R, Q, lv == k) for k in ("low", "mid", "high")}
    out["level_by_position"] = {p: {k: cover(R, Q, (lv == k) & (R.pos == p)) for k in ("low", "mid", "high")}
                                for p in POS}
    out["state"] = {k: cover(R, Q, m) for k, m in R.state.items()}
    sk = np.isin(R.pos, SKILL)
    out["state_skill"] = {k: cover(R, Q, m & sk) for k, m in R.state.items()}
    for name, x in (("stability_share_cv", R.cv), ("stability_share_sd", R.sd), ("stability_snap_sd", R.snsd)):
        lab = within_pos(R, x, sk)
        out[name] = {k: cover(R, Q, sk & (lab == k)) for k in ("low", "mid", "high", "n/a")}
        out[name + "_relevant"] = {k: cover(R, Q, sk & R.relevant & (lab == k)) for k in ("low", "mid", "high", "n/a")}
    lab = within_pos(R, R.cv, sk)
    out["stability_by_position"] = {p: {k: cover(R, Q, (R.pos == p) & (lab == k)) for k in ("low", "mid", "high", "n/a")}
                                    for p in SKILL}
    return out


# -- candidates ---------------------------------------------------------------------------
def best_k(R, Q, m, js, k0=None, shrink=SHRINK_N):
    """The factor (KGRID) that minimises the pinball loss of quantiles `js` on rows m; shrunk toward
    k0 by n / (n + shrink) when k0 is given."""
    if m.sum() < 30:
        return 1.0 if k0 is None else k0
    y, p50 = R.actual[m], Q[m, 2]
    best, bk = None, 1.0
    for k in KGRID:
        tot = 0.0
        for j in js:
            x = p50 + k * (Q[m, j] - p50)
            if TAUS[j] < 0.5:
                x = np.where(Q[m, j] >= 0, np.maximum(x, 0.0), x)
            tot += pinball(y, x, TAUS[j]).sum()
        if best is None or tot < best - 1e-12:
            best, bk = tot, float(k)
    if k0 is None:
        return bk
    n = float(m.sum())
    return round(k0 + (bk - k0) * n / (n + shrink), 3)


def fit_table(R, Q, train, kind) -> dict:
    """One candidate's table from rows `train`."""
    t = {"kind": kind, "pos": {}}
    for p in POS:
        m = train & (R.pos == p)
        if kind == "A":
            k = best_k(R, Q, m, (0, 4))
            t["pos"][p] = {"lo": k, "hi": k}
        else:
            t["pos"][p] = {"lo": best_k(R, Q, m, (0,)), "hi": best_k(R, Q, m, (4,))}
        if kind == "B":
            lab, e = thirds(R.mean, m)
            t["pos"][p]["level_edges"] = e
            if e is not None:
                for side, j in (("lo", 0), ("hi", 4)):
                    t["pos"][p][side + "_level"] = {c: best_k(R, Q, m & (lab == c), (j,), t["pos"][p][side])
                                                    for c in ("low", "mid", "high")}
        if kind in ("C", "C1", "CS") and p in SKILL and kind != "CS":
            lab, e = thirds(R.cv, m)
            t["pos"][p]["cv_edges"] = e
            if e is not None:
                for side, j in (("lo", 0), ("hi", 4)):
                    t["pos"][p][side + "_cv"] = {c: best_k(R, Q, m & (lab == c), (j,), t["pos"][p][side])
                                                 for c in ("low", "mid", "high", "n/a")}
    if kind in ("C", "CS"):
        klo, khi = table_k(R, t)
        Qt = widen(Q, klo, khi)
        t["state"] = {}
        for st, pos_ok in (("questionable", POS), ("returner", SKILL), ("teammate_out", SKILL)):
            m = train & R.state[st] & np.isin(R.pos, pos_ok)
            t["state"][st] = {"lo": best_k(R, Qt, m, (0,), 1.0), "hi": best_k(R, Qt, m, (4,), 1.0)}
    return t


def _cell(edges, x):
    lab = np.full(len(x), "n/a", dtype=object)
    ok = ~np.isnan(x)
    lab[ok & (x <= edges[0])] = "low"
    lab[ok & (x > edges[0]) & (x <= edges[1])] = "mid"
    lab[ok & (x > edges[1])] = "high"
    return lab


def table_k(R, t, with_state=True):
    """Per-row floor-side and ceiling-side factors from a table."""
    klo, khi = np.ones(R.n), np.ones(R.n)
    for p, tp in t["pos"].items():
        m = R.pos == p
        klo[m], khi[m] = tp["lo"], tp["hi"]
        for key, x in (("level", R.mean), ("cv", R.cv)):
            e = tp.get(key + "_edges")
            if e is None:
                continue
            lab = _cell(e, x)
            for c, v in tp["lo_" + key].items():
                klo[m & (lab == c)] = v
            for c, v in tp["hi_" + key].items():
                khi[m & (lab == c)] = v
    if with_state:
        for st, v in (t.get("state") or {}).items():
            pos_ok = POS if st == "questionable" else SKILL
            m = R.state[st] & np.isin(R.pos, pos_ok)
            klo[m] *= v["lo"]
            khi[m] *= v["hi"]
    return klo, khi


def qr_fit(X, y, tau, iters=60, eps=1e-3):
    """Linear quantile regression by iteratively reweighted least squares."""
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(iters):
        r = y - X @ b
        w = np.where(r >= 0, tau, 1 - tau) / np.maximum(np.abs(r), eps)
        A = X.T @ (w[:, None] * X) + 1e-8 * np.eye(X.shape[1])
        b = np.linalg.solve(A, X.T @ (w * y))
    return b


def qr_design(R, Q, j, m, cvz):
    d = (Q[m, j] - Q[m, 2])
    return np.column_stack([d, d * cvz[m], d * R.state["questionable"][m], d * R.state["returner"][m],
                            d * R.state["teammate_out"][m], d * np.log(np.maximum(R.mean[m], 1.0) / 8.0)])


def cand_D(R, Q, train, test, cvz):
    """(d) each quantile regressed directly: y - p50 on the published distance to p50 times
    (1, role spread, Questionable, returner, teammate out, log level), per position."""
    out = Q.copy()
    for p in POS:
        tr, te = train & (R.pos == p), test & (R.pos == p)
        if tr.sum() < 200 or not te.any():
            continue
        for j, tau in enumerate(TAUS):
            if tau == 0.5:
                continue
            b = qr_fit(qr_design(R, Q, j, tr, cvz), R.actual[tr] - Q[tr, 2], tau)
            x = Q[te, 2] + qr_design(R, Q, j, te, cvz) @ b
            if tau < 0.5:
                x = np.minimum(np.where(Q[te, j] >= 0, np.maximum(x, 0.0), x), Q[te, 2])
            else:
                x = np.maximum(x, Q[te, 2])
            out[te, j] = x
    out[:, 1] = np.clip(out[:, 1], out[:, 0], out[:, 2])
    out[:, 3] = np.clip(out[:, 3], out[:, 2], out[:, 4])
    return out


def pinned(R, Q, QE=None):
    """Candidate E with the published median kept: the floor and ceiling quantiles of the
    distributions refitted on our own model's projection, today's p50, order enforced."""
    QE = R.QE if QE is None else QE
    out = Q.copy()
    m = ~np.isnan(QE[:, 0])
    out[m] = QE[m]
    out[m, 2] = Q[m, 2]
    out[:, 1] = np.minimum(out[:, 1], out[:, 2])
    out[:, 0] = np.minimum(out[:, 0], out[:, 1])
    out[:, 3] = np.maximum(out[:, 3], out[:, 2])
    out[:, 4] = np.maximum(out[:, 4], out[:, 3])
    return out


def family(R, Q, ok, kinds=("A", "A2", "B", "C1", "CS", "C", "D")) -> tuple[dict, dict]:
    """{kind: published quantiles} on base Q, each season's table fitted on earlier seasons' rows
    `ok`; and the tables by season."""
    seasons = sorted(set(R.season.tolist()))
    cvz = np.nan_to_num((R.cv - np.nanmean(R.cv)) / np.nanstd(R.cv))
    out = {k: Q.copy() for k in kinds}
    tabs = {}
    for s in seasons:
        test, train = (R.season == s) & ok, (R.season < s) & ok
        if not train.any() or not test.any():
            continue
        for kind in kinds:
            if kind == "D":
                out["D"][test] = cand_D(R, Q, train, test, cvz)[test]
                continue
            t = fit_table(R, Q, train, kind)
            klo, khi = table_k(R, t)
            out[kind][test] = widen(Q, klo, khi)[test]
            tabs.setdefault(kind, {})[int(s)] = t
    return out, tabs


def candidates(R, Q) -> tuple[dict, dict]:
    """{name: published quantiles}; the tables fitted on earlier seasons, by season."""
    has_e = ~np.isnan(R.QE[:, 0])
    out, tabs = family(R, Q, np.ones(R.n, bool))
    out = {"control": Q.copy(), **out}
    out["E_raw"] = np.where(has_e[:, None], R.QE, Q)      # E with its own p50 (the median moves)
    QP = pinned(R, Q)
    out["E"] = QP
    out["E_sits"] = pinned(R, Q, R.QE_sits)
    fe, te = family(R, QP, has_e)
    for k, v in fe.items():
        out["E+" + k] = v
        tabs["E+" + k] = te.get(k, {})
    return out, tabs


def judge(R, Q0, Q1, targeted=None) -> dict:
    """Paired verdict of Q1 against Q0 on pinball(0.1) + pinball(0.9), and each side on its own."""
    a10, a50, a90 = loss_of(R, Q0)
    b10, b50, b90 = loss_of(R, Q1)
    la, lb = a10 + a90, b10 + b90
    seasons = sorted(set(R.season.tolist()))
    per = {int(s): paired(R, la, lb, R.season == s) for s in seasons}
    sub = paired(R, la, lb, targeted) if targeted is not None else None
    v = OM.adopt_verdict(per, sub, SOUND)
    two = OM.adopt_verdict(per, sub, None)
    all_ = np.ones(R.n, bool)

    def pool(xa, xb, m=all_):
        return P.pooled({int(s): paired(R, xa, xb, m & (R.season == s)) for s in seasons})

    return {"pooled": v["pooled"], "seasons": {s: {"pct": d.get("pct"), "z": d.get("z"), "gain": d.get("gain")}
                                               for s, d in per.items()},
            "wins_or_ties": v["wins_or_ties"], "adopt_2se": two["adopt"], "two_se_reasons": two["two_se"],
            "adopt_sound": v["adopt"], "path": v["path"], "reasons": v["reasons"], "targeted": sub,
            "pin10": pool(a10, b10), "pin90": pool(a90, b90), "pin50": pool(a50, b50),
            "p50_unchanged": bool(np.array_equal(Q0[:, 2], Q1[:, 2])),
            "by_position": {p: pool(la, lb, R.pos == p) for p in POS},
            "coverage": cover(R, Q1, all_), "coverage_2022_26": cover(R, Q1, R.season >= 2022),
            "coverage_2026": cover(R, Q1, R.season == 2026),
            "coverage_position_2022_26": {p: cover(R, Q1, (R.season >= 2022) & (R.pos == p)) for p in POS}}


def score(work: Path, log=print) -> dict:
    R = Rows(work)
    Q = R.Q
    res = {"protocol": __doc__.split("What is measured.")[1].strip(), "rows": R.n, "today": today(R, Q)}
    cands, tabs = candidates(R, Q)
    sk = np.isin(R.pos, SKILL)
    hi_cv = within_pos(R, R.cv, sk) == "high"
    targ = {"C": R.state["questionable"] | R.state["returner"] | R.state["teammate_out"] | hi_cv,
            "C1": hi_cv, "CS": R.state["questionable"] | R.state["returner"] | R.state["teammate_out"]}
    res["candidates"] = {k: judge(R, Q, q, targ.get(k)) for k, q in cands.items()}
    # each richer candidate against the simplest fix, on the same rows
    res["over_A2"] = {k: judge(R, cands["A2"], cands[k], targ.get(k)) for k in ("B", "C1", "CS", "C", "D", "E")}
    res["over_A"] = {k: judge(R, cands["A"], cands[k]) for k in ("A2",)}
    res["over_E"] = {k: judge(R, cands["E"], cands[k], targ.get(k[2:])) for k in cands if k.startswith("E+")}
    res["over_E"]["E_raw"] = judge(R, cands["E"], cands["E_raw"])
    res["over_E"]["E_sits"] = judge(R, cands["E"], cands["E_sits"])
    strict = R.played | (R.sleeper >= 3)       # sat although Sleeper projected 3+: evaluation filter only
    res["subsets"] = {}
    for nm, m in (("all", np.ones(R.n, bool)), ("played_only", R.played), ("strict_expected", strict),
                  ("fantasy_relevant", R.relevant), ("strict_relevant", strict & R.relevant)):
        Rs = R.sub(m)
        res["subsets"][nm] = {"n": int(m.sum()), "sat": int((m & ~R.played).sum()),
                              "E": judge(Rs, Q[m], cands["E"][m]), "E_sits": judge(Rs, Q[m], cands["E_sits"][m]),
                              "E_sits_over_E": judge(Rs, cands["E"][m], cands["E_sits"][m]),
                              "cover_today": cover(Rs, Q[m], Rs.season >= 2022),
                              "cover_E": cover(Rs, cands["E"][m], Rs.season >= 2022),
                              "cover_E_sits": cover(Rs, cands["E_sits"][m], Rs.season >= 2022)}
    # the median tick as the row's number: for a player expected to play (chance of playing 0.9+),
    # p50 = the board's median x his chance of playing (exp_pts), clipped into E's [p25, p75]
    QM = cands["E"].copy()
    exp = (R.p_play >= sim.EXPECTED_P) & ~np.isnan(R.med)
    QM[exp, 2] = np.clip((R.med * R.p_play)[exp], QM[exp, 1], QM[exp, 3])
    res["median_tick"] = {}
    for nm, m in (("all", np.ones(R.n, bool)), ("expected_to_play", exp), ("played_startable", R.played & R.relevant),
                  ("played_startable_expected", R.played & R.relevant & exp), ("played", R.played)):
        Rs = R.sub(m)
        j = judge(Rs, cands["E"][m], QM[m])
        res["median_tick"][nm] = {"n": int(m.sum()), "pin50": j["pin50"], "tails": j["pooled"],
                                  "pin50_by_position": {p: P.pooled({int(y): paired(Rs, loss_of(Rs, cands["E"][m])[1], loss_of(Rs, QM[m])[1],
                                                                                 (Rs.pos == p) & (Rs.season == y))
                                                                     for y in sorted(set(Rs.season.tolist()))}) for p in POS},
                                  "under_p50_before": round(float((Rs.actual < cands["E"][m][:, 2]).mean()), 4),
                                  "under_p50_after": round(float((Rs.actual < QM[m][:, 2]).mean()), 4),
                                  "clipped": round(float(((QM[m][:, 2] != (Rs.med * Rs.p_play)) & exp[m]).mean()), 4)}
    # where E's gain sits on rows that were played
    Rp = R.sub(R.played)
    Qp, Ep = Q[R.played], cands["E"][R.played]
    jp = judge(Rp, Qp, Ep)
    a10, _, a90 = loss_of(Rp, Qp)
    b10, _, b90 = loss_of(Rp, Ep)
    ys = sorted(set(Rp.season.tolist()))
    late = Rp.season >= 2024
    res["played"] = {"pooled": jp["pooled"], "by_position": jp["by_position"],
                     "floor_by_position": {p: P.pooled({int(y): paired(Rp, a10, b10, (Rp.pos == p) & (Rp.season == y)) for y in ys}) for p in POS},
                     "ceiling_by_position": {p: P.pooled({int(y): paired(Rp, a90, b90, (Rp.pos == p) & (Rp.season == y)) for y in ys}) for p in POS},
                     "2024_26": P.pooled({int(y): paired(Rp, a10 + a90, b10 + b90, Rp.season == y) for y in ys if y >= 2024}),
                     "seasons": jp["seasons"]}
    sat = ~R.played
    res["sat"] = {"n": int(sat.sum()), "returner": round(float(R.ev_returner[sat].mean()), 4),
                  "questionable_or_doubt": round(float((R.quest | R.doubt)[sat].mean()), 4),
                  "chance_under_0.9": round(float((R.p_play[sat] < 0.9).mean()), 4),
                  "sleeper_3plus": int((sat & (R.sleeper >= 3)).sum()),
                  "startable": int((sat & R.relevant).sum())}
    res["after_E_sits"] = today(R, cands["E_sits"], R.season >= 2022)
    res["after_E"] = today(R, cands["E"], R.season >= 2022)
    res["today_2022_26"] = today(R, Q, R.season >= 2022)
    # the board's own median (our model with its median offset, x 1 if he plays) against the range's p50
    hm = R.played & (R.p_play >= 0.99) & ~np.isnan(R.med)
    res["median_check"] = {p: {"n": int((hm & (R.pos == p)).sum()),
                               "under_board_median": round(float((R.actual < R.med)[hm & (R.pos == p)].mean()), 4),
                               "under_range_p50": round(float((R.actual < Q[:, 2])[hm & (R.pos == p)].mean()), 4),
                               "pin50_board": round(float(pinball(R.actual, R.med, 0.5)[hm & (R.pos == p)].mean()), 4),
                               "pin50_range": round(float(pinball(R.actual, Q[:, 2], 0.5)[hm & (R.pos == p)].mean()), 4),
                               "pin50_E_raw": round(float(pinball(R.actual, cands["E_raw"][:, 2], 0.5)[hm & (R.pos == p) & (R.season >= 2022)].mean()), 4),
                               "pin50_range_2022": round(float(pinball(R.actual, Q[:, 2], 0.5)[hm & (R.pos == p) & (R.season >= 2022)].mean()), 4)}
                           for p in POS}
    res["control_zero"] = all(res["candidates"]["control"]["seasons"][s]["gain"] == 0
                              for s in res["candidates"]["control"]["seasons"])
    res["tables_2026"] = {k: v.get(2026) for k, v in tabs.items()}
    res["tables_by_season"] = {k: {s: {p: [tp["lo"], tp["hi"]] for p, tp in t["pos"].items()} for s, t in v.items()}
                               for k, v in tabs.items() if k in ("A", "A2", "E+A2")}
    OUT.write_text(json.dumps(res, indent=1, default=str))
    return res


def write_params(work: Path, log=print) -> dict:
    """data/range_params.json: sim.fit on our own model's walk-forward mean (every row prep
    predicted, 2021 on), data-policy season shares, no spread and no correlations."""
    ownrows = json.loads(gzip.decompress((work / "ownrows.json.gz").read_bytes()))
    season = max(r["season"] for r in ownrows)
    last = max(r["week"] for r in ownrows if r["season"] == season)
    SF.require_pregame(ownrows)          # rows written before the reserve-list fix carry no source: refused
    p = sim.fit(ownrows, season, last + 1, ranges=True)   # the card range's season weights
    out = {"version": 1, "season": season, "week": last + 1, "marginals": p["marginals"],
           "fitted": {"season": season, "through_week": last, "rows": len(ownrows), "from_season": min(r["season"] for r in ownrows),
                      "projection": "own_model mean, rolling origin (scripts/research_ranges.py prep or ownrows)",
                      "reserve_out": sum(1 for r in ownrows if r.get("reserve")),
                      "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}}
    sim.RANGE_PATH.write_text(json.dumps(out, separators=(",", ":")))
    log(f"wrote {sim.RANGE_PATH} ({season} through W{last}, {len(ownrows)} rows)")
    import assets
    assets.note_written(sim.RANGE_PATH)
    return out


def row(label, c):
    if not c or not c.get("n"):
        return f"| {label} | 0 | | | | | | | |"
    return (f"| {label} | {c['n']:,} | {100 * c['below']:.1f} | {100 * c['inside']:.1f} ± {100 * (c['inside_se'] or 0):.1f} "
            f"| {100 * c['above']:.1f} | {100 * c['under_p50']:.1f} | {c['pin10']:.3f} | {c['pin50']:.3f} | {c['pin90']:.3f} |")


def show(res):
    print("| Rows | n | under p10 % | inside % ± SE | over p90 % | under p50 % | pinball .1 | .5 | .9 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for sec in ("overall", "position", "position_relevant", "season", "level", "state", "state_skill",
                "stability_share_cv", "stability_share_cv_relevant", "stability_share_sd", "stability_snap_sd"):
        for k, c in res["today"][sec].items():
            print(row(f"{sec}: {k}", c))
    for p, d in res["today"]["level_by_position"].items():
        for k, c in d.items():
            print(row(f"{p} level {k}", c))
    for p, d in res["today"]["stability_by_position"].items():
        for k, c in d.items():
            print(row(f"{p} share cv {k}", c))
    print("\ncontrol exactly 0:", res["control_zero"])
    for sec in ("position", "state", "level", "stability_share_cv", "stability_share_sd", "stability_snap_sd"):
        for k in res["after_E"][sec]:
            print(row(f"2022-26 today | {sec}: {k}", res["today_2022_26"][sec][k]))
            print(row(f"2022-26 E     | {sec}: {k}", res["after_E"][sec][k]))
    for k in ("all", "floor_above_0", "floor_at_0", "fantasy_relevant"):
        for nm in ("today", "today_2022_26", "after_E"):
            c = res[nm]["overall"][k]
            print(row(f"{nm} {k} (at or under p10 {100 * c['at_or_under_p10']:.1f})", c))
    print("median check (healthy, played):", json.dumps(res["median_check"]))
    print("median tick:", json.dumps(res["median_tick"]))
    print("played:", json.dumps(res["played"]))
    print("sat:", json.dumps(res["sat"]))
    for nm, d in res["subsets"].items():
        print(f"subset {nm}: n {d['n']} (sat {d['sat']})")
        for k in ("E", "E_sits", "E_sits_over_E"):
            v = d[k]
            print(f"   {k}: gain {100 * (v['pooled']['pct'] or 0):+.2f}% z {v['pooled']['z']} | pin.1 {100 * (v['pin10']['pct'] or 0):+.2f} "
                  f"({v['pin10']['z']}) pin.9 {100 * (v['pin90']['pct'] or 0):+.2f} ({v['pin90']['z']}) | 2026 {v['seasons'].get(2026)} "
                  f"| w/t {v['wins_or_ties']} | by pos { {p: (round(100 * (x['pct'] or 0), 2), x['z']) for p, x in v['by_position'].items()} }")
        for k in ("cover_today", "cover_E", "cover_E_sits"):
            print(row(f"   {k}", d[k]))
    for title, key in (("vs today", "candidates"), ("vs A2", "over_A2"), ("vs A", "over_A"), ("vs E", "over_E")):
        print(f"\n{title}\n| Cand | pin.1+.9 gain % | z | pin.1 % (z) | pin.9 % (z) | seasons w/t | 2026 % (z) | targeted z "
              "| inside 22-26 | under | over | 2026 inside | 2-SE | sound | p50 same |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|")
        for k, v in res[key].items():
            p, s26, c, c26 = v["pooled"], v["seasons"].get(2026, {}), v["coverage_2022_26"], v["coverage_2026"]
            tz = (v.get("targeted") or {}).get("z")
            print(f"| {k} | {100 * (p['pct'] or 0):+.2f} | {p['z']} | {100 * (v['pin10']['pct'] or 0):+.2f} ({v['pin10']['z']}) "
                  f"| {100 * (v['pin90']['pct'] or 0):+.2f} ({v['pin90']['z']}) | {v['wins_or_ties']}/6 "
                  f"| {100 * (s26.get('pct') or 0):+.2f} ({s26.get('z')}) | {tz} | {100 * c['inside']:.1f} | {100 * c['below']:.1f} "
                  f"| {100 * c['above']:.1f} | {100 * c26['inside']:.1f} | {v['adopt_2se']} | {v['adopt_sound']} | {v['p50_unchanged']} |")
    print("\nby position, pin.1+.9 gain % (z):")
    for k, v in res["candidates"].items():
        print(k, {p: f"{100 * (d['pct'] or 0):+.2f} ({d['z']})" for p, d in v["by_position"].items()})
    print("\ntables fitted on 2021-25 (live for 2026):")
    for k, t in res["tables_2026"].items():
        print(k, json.dumps(t))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep", "ownrows", "score", "show", "params"])
    ap.add_argument("--proj", help="folder holding sim_proj_pregame.json (default: --work)")
    ap.add_argument("--work", default=str(CACHE / "research_ranges"))
    a = ap.parse_args()
    log = lambda *x: print(*x, flush=True)  # noqa: E731
    if a.cmd == "prep":
        prep(Path(a.work), log, Path(a.proj) if a.proj else None)
    elif a.cmd == "ownrows":
        own_only(Path(a.work), log)
    elif a.cmd == "params":
        write_params(Path(a.work), log)
    elif a.cmd == "score":
        show(score(Path(a.work), log))
    else:
        show(json.loads(OUT.read_text()))


if __name__ == "__main__":
    main()
