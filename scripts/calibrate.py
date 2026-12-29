"""How well does the matrix predict, every week of every season, and what
would make it better? (offline; numpy OK; not run in CI)

    python scripts/calibrate.py backtest     # 1. walk-forward every week 2021-2026: MAE, bias, rank corr, calibration
    python scripts/calibrate.py thresholds   # 2. rolling-origin meta-test of promotion gates (0.5-2 SE) and all-in ridge
    python scripts/calibrate.py weights      # 3. rolling-origin search over season / recency weighting
    python scripts/calibrate.py draft        # 4. draft-capital factor prototype (2025, 2026)
    python scripts/calibrate.py all
    python scripts/calibrate.py summary     # re-derive headline tables from the saved results

Writes reports/calibration.json (each command updates its own section).

Engine. `fit_np` reproduces matrix.fit exactly (the same season shares,
recency weights, weighted standardisation and ridge penalty; checked against
matrix.Models in tests/test_calibrate.py), only vectorised, so thousands of
walk-forward refits take minutes. Every week is predicted from a model
fitted only on rows from earlier weeks (point-in-time). Every comparison is
on identical rows: played, actual known, and Sleeper, our base model or the
last-4 average at 3+ points (the rows matrix.evaluate grades). Standard
errors are paired and clustered by team-game (stats.paired_diff).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
from model import SEASON_SHARE  # noqa: E402
from sources import CACHE, ROOT, _get  # noqa: E402
from stats import cluster_mean, game_cluster, paired_diff  # noqa: E402

OUT = ROOT / "reports" / "calibration.json"
CURRENT = 2026
LAST_WEEK = {2026: 12}            # weeks graded so far this season (complete in the cache)
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
FLOOR = 0.005                     # a promotion must also gain >= 0.5% of the error
DRAFT_URL = "https://github.com/nflverse/nflverse-data/releases/download/draft_picks/draft_picks.csv"


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_rows(current: int = CURRENT) -> list[dict]:
    import derived_qbstat
    derived_qbstat.check_packs()        # the packs' qb_own is made under one switch state, unstamped
    rows = []
    for y in range(2020, current):
        rows.extend(json.loads(gzip.decompress((ROOT / "data" / "training" / f"rows_{y}.json.gz").read_bytes())))
    for w in range(2, LAST_WEEK.get(current, 18) + 1):
        p = CACHE / f"matrix_rows_{current}_{w:02d}.json"
        if p.exists():
            rows.extend(json.loads(p.read_text()))
    return rows


def opponents() -> dict:
    out = {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] == "REG":
                s, w = int(g["season"]), int(g["week"])
                out[(s, w, g["home_team"])] = g["away_team"]
                out[(s, w, g["away_team"])] = g["home_team"]
    return out


class Data:
    """Rows as arrays, with each factor column built once (matrix._vector's fallbacks)."""

    def __init__(self, rows: list[dict], opp: dict | None = None):
        self.rows = rows
        self.n = len(rows)
        self.season = np.array([r["season"] for r in rows])
        self.week = np.array([r["week"] for r in rows])
        self.pos = np.array([r["pos"] for r in rows])
        self.actual = np.array([r["actual"] if r.get("actual") is not None else np.nan for r in rows], float)
        self.trainable = np.array([bool(r.get("played")) and r.get("actual") is not None for r in rows])
        self.sleeper = np.array([r["sleeper"] if r.get("sleeper") is not None else np.nan for r in rows], float)
        self.base = np.array([(M.base_value(r) if M.base_value(r) is not None else np.nan) for r in rows], float)
        self.recent = np.array([r["recent"] if r.get("recent") is not None else np.nan for r in rows], float)
        opp = opp or {}
        self.cluster = np.array([game_cluster(r["season"], r["week"], r["team"], opp.get((r["season"], r["week"], r["team"])))
                                 for r in rows])
        lvl = np.fmax(np.fmax(np.nan_to_num(self.sleeper), np.nan_to_num(self.base)), np.nan_to_num(self.recent))
        self.graded = self.trainable & (lvl >= 3)
        # qb_proj.own_value (the "own" QB designs' hook): a QB who isn't the expected
        # starter (qb_start == 0) gets qb_own as is.
        self.qb_backup = np.array([r["pos"] == "QB" and r.get("qb_start", 1.0) == 0.0 and r.get("qb_own") is not None
                                   for r in rows])
        self.qb_own_raw = np.array([max(float(r["qb_own"]), 0.0) if r.get("qb_own") is not None else np.nan
                                    for r in rows])
        self._cols: dict[str, np.ndarray] = {}
        self.extra: dict[str, np.ndarray] = {}

    def col(self, name: str) -> np.ndarray:
        if name in self.extra:
            return self.extra[name]
        if name not in self._cols:
            self._cols[name] = np.array([M._vector(r, [name])[0] for r in self.rows], float)
        return self._cols[name]

    def X(self, names: list[str], idx: np.ndarray) -> np.ndarray:
        if not names:
            return np.zeros((int(idx.sum()) if idx.dtype == bool else len(idx), 0))
        return np.column_stack([self.col(n)[idx] for n in names])

    def raw(self, field: str) -> np.ndarray:
        """raw_sleeper (falls back to our base) or raw_model, floored at 0 as matrix.Models does."""
        v = np.where(np.isnan(self.sleeper), self.base, self.sleeper) if field == "sleeper" else self.base
        return np.maximum(v, 0.0)


# ---------------------------------------------------------------------------
# Weighting schemes
# ---------------------------------------------------------------------------
class Scheme:
    """How the training rows are weighted. Default = matrix.fit with model.SEASON_SHARE."""

    def __init__(self, shares=None, half_life=None, ramp_k=None, name="default", live_ramp=False):
        self.shares = list(shares) if shares is not None else list(SEASON_SHARE)
        self.half_life, self.ramp_k, self.name = half_life, ramp_k, name
        self.live_ramp = live_ramp  # exactly model.ramp_share, as matrix.fit uses it

    def share(self, back: np.ndarray, cur_weeks: int) -> np.ndarray:
        if self.live_ramp:
            from model import ramp_share
            return np.array([ramp_share(100 - int(b), 100, cur_weeks) for b in back])
        s = np.array([self.shares[b] if 0 <= b < len(self.shares) else 0.0 for b in range(10)])
        if self.ramp_k is not None:
            # Current season's share grows with the weeks it has: c x n / (n + k);
            # the rest is spread over past seasons in the scheme's proportions.
            c = self.shares[0] * cur_weeks / (cur_weeks + self.ramp_k)
            past = s[1:] / s[1:].sum() if s[1:].sum() else s[1:]
            s = np.concatenate([[c], (1 - c) * past])
        return s[np.clip(back, 0, 9)] * (back < 10)

    @staticmethod
    def geometric(current: float, ratio: float, seasons: int = 7, **kw) -> "Scheme":
        past = np.array([ratio ** k for k in range(seasons - 1)])
        past = (1 - current) * past / past.sum()
        name = kw.pop("name", f"cur {current:.2f}, decay {ratio:.2f}")
        return Scheme([current] + [round(x, 4) for x in past], name=name, **kw)


FIXED = Scheme(name="fixed 50/20/12/8/5/3/2")      # the data policy before the ramp
DEFAULT = Scheme(name="default", live_ramp=M.SEASON_RAMP) if M.SEASON_RAMP else Scheme()  # = matrix.fit


def fit_np(D: Data, train: np.ndarray, positions: tuple, current: int, names: list[str],
           scheme: Scheme = DEFAULT, ridge: float = 1.0) -> dict | None:
    """matrix.fit, vectorised. `train` is a boolean mask of rows known before the target week."""
    idx = train & D.trainable & np.isin(D.pos, positions)
    n = int(idx.sum())
    if n < 30:
        return None
    X = D.X(names, idx)
    y = D.actual[idx]
    seas, wk = D.season[idx], D.week[idx]
    cur = seas == current
    latest = int(wk[cur].max()) if cur.any() else 0
    rec = np.ones(n)
    if scheme.half_life is not None:
        rec[cur] = 0.5 ** ((latest - wk[cur]) / scheme.half_life)
    norm = defaultdict(float)
    for s_, k in zip(seas, rec):
        norm[s_] += k
    cur_weeks = len(set(wk[cur].tolist()))
    w = scheme.share(current - seas, cur_weeks) * rec / np.array([norm[s_] for s_ in seas])
    tw = w.sum()
    if tw <= 0:
        return None
    mu = (w[:, None] * X).sum(0) / tw
    sd = np.sqrt((w[:, None] * (X - mu) ** 2).sum(0) / tw)
    sd[sd == 0] = 1.0
    Z = np.hstack([np.ones((n, 1)), (X - mu) / sd])
    lam = ridge * tw / n
    P = np.eye(Z.shape[1]) * lam
    P[0, 0] = 0.0
    beta = np.linalg.solve(Z.T @ (w[:, None] * Z) + P, Z.T @ (w * y))
    return {"names": names, "mu": mu, "sd": sd, "beta": beta, "n": n}


def predict_np(D: Data, m: dict | None, idx: np.ndarray) -> np.ndarray:
    k = int(idx.sum()) if idx.dtype == bool else len(idx)
    if m is None:
        return np.full(k, np.nan)
    X = D.X(m["names"], idx)
    return np.maximum(m["beta"][0] + ((X - m["mu"]) / m["sd"]) @ m["beta"][1:], 0.0)


# ---------------------------------------------------------------------------
# Walk-forward
# ---------------------------------------------------------------------------
def weeks_of(season: int) -> list[int]:
    return list(range(2, LAST_WEEK.get(season, 18) + 1))


GROUP_POS = {g: tuple(p for p, gg in M.GROUPS.items() if gg == g) for g in ("skill", "QB", "K", "DEF")}


def walk(D: Data, season: int, models: dict, scheme: Scheme = DEFAULT, ridge: float | None = None,
         weeks: list[int] | None = None) -> dict[str, np.ndarray]:
    """Walk-forward predictions for `season`. `models` maps a label to a function
    pos -> ("raw", field) or (positions, names[, ridge[, calibrate]]). Returns
    label -> array over D's rows (NaN outside the graded rows of this season).
    calibrate=True adds matrix.CALIBRATE_OWN's median offset per projection bin
    (the "own" designs), from the training rows only."""
    out = {k: np.full(D.n, np.nan) for k in models}
    for w in weeks or weeks_of(season):
        test_all = D.graded & (D.season == season) & (D.week == w)
        if not test_all.any():
            continue
        train = (D.season < season) | ((D.season == season) & (D.week < w))
        cache, offs = {}, {}
        for label, spec_fn in models.items():
            for pos in POSITIONS:
                test = test_all & (D.pos == pos)
                if not test.any():
                    continue
                sp = spec_fn(pos)
                if sp is None:
                    continue
                if sp[0] == "raw":
                    out[label][test] = D.raw(sp[1])[test]
                    continue
                positions, names = sp[0], sp[1]
                # no ridge given: the one matrix.fit reads (matrix.ridge: RIDGE, or derived_calib's per position)
                lam = sp[2] if len(sp) > 2 and sp[2] is not None else (M.ridge(positions) if ridge is None else ridge)
                key = (positions, tuple(names), lam)
                if key not in cache:
                    cache[key] = fit_np(D, train, positions, season, list(names), scheme, lam)
                pred = predict_np(D, cache[key], test)
                if len(sp) > 3 and sp[3] and cache[key] is not None:
                    if key not in offs:
                        offs[key] = median_offsets(D, train, cache[key], positions, season)
                    pred = apply_offsets(D, pred, test, offs[key])
                    if pos == "QB" and QB_BACKUP_HOOK and (len(sp) < 5 or sp[4]):
                        pred = np.where(D.qb_backup[test], D.qb_own_raw[test], pred)
                out[label][test] = pred
    return out


CALIB_EDGES = np.array(M.CALIB_EDGES, float)
# matrix.Models.predict: inside the "own" designs' calibration step, a QB who isn't the
# expected starter takes qb_proj.own_value (his backup share of a full game) as is.
QB_BACKUP_HOOK = True


def median_offsets(D: Data, train: np.ndarray, m: dict, positions: tuple, current: int) -> dict:
    """matrix.Models.offsets, vectorised: median(actual - prediction) per (position,
    projection bin) over training rows of this season and last; bins under 30 rows: none."""
    idx = train & D.trainable & np.isin(D.pos, positions) & (D.season >= current - 1)
    if not idx.any():
        return {}
    v = predict_np(D, m, idx)
    res = D.actual[idx] - v
    b = np.searchsorted(CALIB_EDGES, v, side="right")
    pos = D.pos[idx]
    out = {}
    for p in np.unique(pos):
        for k in np.unique(b[pos == p]):
            sel = (pos == p) & (b == k)
            if sel.sum() >= 30:
                out[(str(p), int(k))] = float(np.median(res[sel]))
    return out


def apply_offsets(D: Data, pred: np.ndarray, idx: np.ndarray, offs: dict) -> np.ndarray:
    if not offs:
        return pred
    b = np.searchsorted(CALIB_EDGES, pred, side="right")
    off = np.array([offs.get((str(p), int(k)), 0.0) for p, k in zip(D.pos[idx], b)])
    return np.where(off != 0, np.maximum(pred + off, 0.0), pred)


def design_fn(design: str, helped: dict | None = None, extra: dict | None = None, swap: dict | None = None):
    """matrix.spec as a walk() model, the "own" designs median-calibrated as
    matrix.Models does (CALIBRATE_OWN). `extra` adds factors per group and `swap`
    replaces factor names (both for prototypes: e.g. a role variant of "vol")."""
    calib = M.CALIBRATE_OWN and design.split("+")[0] in ("own", "own_split")

    def fn(pos):
        sp = M.spec(design, pos, helped)
        if sp[0] == "raw":
            return ("raw", sp[1])
        g = M.group_of(pos)
        names = [(swap or {}).get(n, n) for n in sp[2]] + [n for n in (extra or {}).get(g, []) if n not in sp[2]]
        own = design.split("+")[0] in ("own", "own_split")
        return (sp[1], tuple(names), None, calib or (M.CALIBRATE_OWN and pos in M.CALIBRATE_POS), own)
    return fn


def chosen_fn(choice: dict, helped: dict):
    def fn(pos):
        return design_fn(choice.get(pos, "all"), helped)(pos)
    return fn


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def spearman(a: np.ndarray, b: np.ndarray) -> float | None:
    if len(a) < 5:
        return None
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    if ra.std() == 0 or rb.std() == 0:
        return None
    return float(np.corrcoef(ra, rb)[0, 1])


def summary(D: Data, pred: np.ndarray, mask: np.ndarray) -> dict:
    m = mask & ~np.isnan(pred)
    if not m.any():
        return {"n": 0}
    e = D.actual[m] - pred[m]
    b = cluster_mean(e.tolist(), D.cluster[m].tolist())
    rc, wsum = 0.0, 0
    for s in np.unique(D.season[m]):
        for w in np.unique(D.week[m & (D.season == s)]):
            for p in np.unique(D.pos[m & (D.season == s) & (D.week == w)]):
                k = m & (D.season == s) & (D.week == w) & (D.pos == p)
                r = spearman(pred[k], D.actual[k])
                if r is not None:
                    rc += r * k.sum(); wsum += int(k.sum())
    return {"n": int(m.sum()), "mae": round(float(np.abs(e).mean()), 4), "bias": round(b["mean"], 3),
            "bias_se": None if b["se"] is None else round(b["se"], 3),
            "rank_corr": round(rc / wsum, 4) if wsum else None}


def compare(D: Data, a: np.ndarray, b: np.ndarray, mask: np.ndarray) -> dict:
    """Is B more accurate than A on these rows? (+ = B better), clustered by team-game."""
    m = mask & ~np.isnan(a) & ~np.isnan(b)
    if not m.any():
        return {"n": 0}
    d = paired_diff((a[m] - D.actual[m]).tolist(), (b[m] - D.actual[m]).tolist(), D.cluster[m].tolist())
    return {"n": d["n"], "mae_a": round(d["loss_a"], 4), "mae_b": round(d["loss_b"], 4),
            "gain": round(d["mean"], 4), "se": None if d["se"] is None else round(d["se"], 4),
            "z": None if d["z"] is None else round(d["z"], 2),
            "pct": round(d["mean"] / d["loss_a"], 4) if d["loss_a"] else None}


BINS = [0, 3, 6, 9, 12, 15, 20, 25, 99]


def calibration_bins(D: Data, pred: np.ndarray, mask: np.ndarray) -> list[dict]:
    out = []
    m = mask & ~np.isnan(pred)
    for lo, hi in zip(BINS, BINS[1:]):
        k = m & (pred >= lo) & (pred < hi)
        if k.sum() >= 20:
            e = D.actual[k] - pred[k]
            c = cluster_mean(e.tolist(), D.cluster[k].tolist())
            out.append({"bin": f"{lo}-{hi}", "n": int(k.sum()), "pred": round(float(pred[k].mean()), 2),
                        "actual": round(float(D.actual[k].mean()), 2), "median_actual": round(float(np.median(D.actual[k])), 2),
                        "bias": round(c["mean"], 2), "se": None if c["se"] is None else round(c["se"], 2)})
    return out


# ---------------------------------------------------------------------------
# 1. All-weeks backtest
# ---------------------------------------------------------------------------
WEEK_PHASES = {"Weeks 2-4": (2, 4), "Weeks 5-8": (5, 8), "Weeks 9-12": (9, 12), "Weeks 13-18": (13, 18)}


def backtest(D: Data, seasons=range(2021, CURRENT + 1)) -> dict:
    choice, helped = M.load_selection()
    models = {"chosen": chosen_fn(choice, helped), "own": design_fn("own"), "sleeper": design_fn("raw_sleeper"),
              "last4": lambda pos: None}
    preds = {k: np.full(D.n, np.nan) for k in models}
    for s in seasons:
        t = time.time()
        got = walk(D, s, {k: v for k, v in models.items() if k != "last4"})
        for k, v in got.items():
            sel = ~np.isnan(v)
            preds[k][sel] = v[sel]
        print(f"backtest {s}: {time.time() - t:.0f}s", flush=True)
    graded = D.graded & np.isin(D.season, list(seasons))
    preds["last4"] = np.where(graded, np.maximum(np.nan_to_num(D.recent, nan=0.0), 0), np.nan)
    common = graded & ~np.isnan(preds["chosen"]) & ~np.isnan(preds["own"]) & ~np.isnan(preds["sleeper"])
    out = {"choice": choice, "by_season_pos": {}, "overall": {}, "by_phase": {}, "calibration": {},
           "chosen_vs_sleeper": {}, "own_vs_sleeper": {}, "by_level": {}}
    for k in preds:
        out["overall"][k] = summary(D, preds[k], common)
    for s in seasons:
        for p in POSITIONS + ("ALL",):
            m = common & (D.season == s) & ((D.pos == p) if p != "ALL" else True)
            out["by_season_pos"][f"{s}|{p}"] = {k: summary(D, preds[k], m) for k in preds}
            out["chosen_vs_sleeper"][f"{s}|{p}"] = compare(D, preds["sleeper"], preds["chosen"], m)
            out["own_vs_sleeper"][f"{s}|{p}"] = compare(D, preds["sleeper"], preds["own"], m)
    for name, (lo, hi) in WEEK_PHASES.items():
        for p in POSITIONS + ("ALL",):
            m = common & (D.week >= lo) & (D.week <= hi) & ((D.pos == p) if p != "ALL" else True)
            out["by_phase"][f"{name}|{p}"] = {k: summary(D, preds[k], m) for k in ("chosen", "own", "sleeper")}
    for p in POSITIONS:
        m = common & (D.pos == p)
        out["calibration"][p] = {k: calibration_bins(D, preds[k], m) for k in ("chosen", "own", "sleeper")}
    # Systematic gaps: bias of the chosen projection by projection level x position.
    for p in POSITIONS:
        m = common & (D.pos == p)
        out["by_level"][p] = calibration_bins(D, preds["chosen"], m)
    return out


# ---------------------------------------------------------------------------
# 2. Promotion-threshold meta-test (rolling origin)
# ---------------------------------------------------------------------------
GATES = [("0.5 SE", 0.5, FLOOR), ("1 SE", 1.0, FLOOR), ("1.5 SE", 1.5, FLOOR), ("2 SE", 2.0, FLOOR),
         ("1 SE, no floor", 1.0, 0.0), ("0 SE, no floor", 0.0, 0.0)]
RIDGES = [0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0]
START = {"skill": ["sleeper"], "QB": ["sleeper"], "K": ["model"], "DEF": ["model"]}
RAW = {"skill": "sleeper", "QB": "sleeper", "K": "base", "DEF": "base"}


def _group_walk(D, seasons, group, names, ridge=1.0, positions=None):
    pos = positions or GROUP_POS[group]
    fn = lambda p: (pos, tuple(names), ridge) if p in pos else None  # noqa: E731
    pred = np.full(D.n, np.nan)
    for s in seasons:
        v = walk(D, s, {"m": fn})["m"]
        sel = ~np.isnan(v)
        pred[sel] = v[sel]
    return pred


def forward_path(D, sel_seasons, group, max_steps=12):
    """Greedy forward selection on the selection seasons: from START, add the
    factor with the largest paired z each step. Returns the path with each
    step's z and gain, so every gate can cut it at its own threshold."""
    mask = D.graded & np.isin(D.season, sel_seasons) & np.isin(D.pos, GROUP_POS[group])
    names = list(START[group])
    cur = _group_walk(D, sel_seasons, group, names)
    path = []
    pool = [n for n in M.FACTORS[group] if n not in names]
    for _ in range(max_steps):
        best = None
        for c in pool:
            p = _group_walk(D, sel_seasons, group, names + [c])
            d = compare(D, cur, p, mask)
            if d.get("z") is not None and (best is None or d["z"] > best[1]["z"]):
                best = (c, d, p)
        if best is None or best[1]["gain"] <= 0:
            break
        c, d, p = best
        path.append({"factor": c, "z": d["z"], "gain": d["gain"], "pct": d["pct"], "mae": d["mae_b"]})
        names.append(c); pool.remove(c); cur = p
    return path


def gated_names(group, path, gate, floor):
    names = list(START[group])
    for step in path:
        if step["z"] > gate and (step["pct"] or 0) >= floor:
            names.append(step["factor"])
        else:
            break
    return names


def per_position_design(D, sel_seasons, group, names, gate, floor, ridge=1.0):
    """For each position: raw projection, the group model, or a per-position
    model with the same factors. A fitted model replaces raw only if it beats it
    on the selection seasons by the gate; then the better of the two fitted ones.
    gate=None: no gate, simply the lowest error of the three."""
    out = {}
    grp = _group_walk(D, sel_seasons, group, names, ridge)
    for p in GROUP_POS[group]:
        mask = D.graded & np.isin(D.season, sel_seasons) & (D.pos == p)
        raw = np.where(mask, D.raw(RAW[group]), np.nan)
        split = _group_walk(D, sel_seasons, group, names, ridge, positions=(p,)) if len(GROUP_POS[group]) > 1 else grp
        options = []
        for label, pr in (("group", grp), ("split", split)):
            d = compare(D, raw, pr, mask)
            if gate is None:
                options += [(d["mae_a"], "raw"), (d["mae_b"], label)]
            elif d.get("z") is not None and d["z"] > gate and (d["pct"] or 0) >= floor:
                options.append((d["mae_b"], label))
        out[p] = min(options)[1] if options else "raw"
    return out


def score_variant(D, season, designs: dict, names: dict, ridge: dict | None = None) -> np.ndarray:
    """Walk-forward predictions on `season` for a per-position design choice."""
    ridge = ridge or {}

    def fn(p):
        g = M.group_of(p)
        d = designs[p]
        if d == "raw":
            return ("raw", RAW[g])
        positions = GROUP_POS[g] if d == "group" else (p,)
        return (positions, tuple(names[g]), ridge.get(g, 1.0))
    return walk(D, season, {"v": fn})["v"]


def thresholds(D: Data, targets=range(2022, CURRENT + 1)) -> dict:
    res = {"variants": {}, "paths": {}, "choices": {}, "false_promotions": {}}
    labels = [g[0] for g in GATES] + ["2 SE, two seasons", "1 SE, two seasons", "all-in, ridge tuned"]
    preds = {lab: np.full(D.n, np.nan) for lab in labels + ["sleeper raw", "production"]}
    for Y in targets:
        t = time.time()
        for sel_label, sel_seasons, gates in (("one", [Y - 1], GATES),
                                              ("two", [Y - 2, Y - 1], [("2 SE, two seasons", 2.0, FLOOR),
                                                                       ("1 SE, two seasons", 1.0, FLOOR)])):
            paths = {g: forward_path(D, sel_seasons, g) for g in START}
            res["paths"][f"{Y}|{sel_label}"] = paths
            for lab, gate, floor in gates:
                names = {g: gated_names(g, paths[g], gate, floor) for g in START}
                designs = {}
                for g in START:
                    designs.update(per_position_design(D, sel_seasons, g, names[g], gate, floor))
                res["choices"][f"{Y}|{lab}"] = {"names": names, "designs": designs}
                v = score_variant(D, Y, designs, names)
                sel = ~np.isnan(v)
                preds[lab][sel] = v[sel]
                # False promotions: promoted factors whose removal helps on Y (out of sample).
                fp = []
                for g in START:
                    promoted = names[g][len(START[g]):]
                    used = [p for p in GROUP_POS[g] if designs[p] != "raw"]
                    if not promoted or not used:
                        continue
                    mask = D.graded & (D.season == Y) & np.isin(D.pos, used)
                    for f in promoted:
                        drop = {g2: [n for n in names[g2] if not (g2 == g and n == f)] for g2 in names}
                        v2 = score_variant(D, Y, designs, drop)
                        d = compare(D, v2, v, mask)       # + = keeping f helps on Y
                        fp.append({"group": g, "factor": f, "gain_on_Y": d.get("gain"), "z": d.get("z")})
                res["false_promotions"][f"{Y}|{lab}"] = fp
        # All factors in, ridge strength chosen on Y-1.
        sel_seasons = [Y - 1]
        ridge, designs = {}, {}
        names_all = {g: list(M.FACTORS[g]) for g in START}
        for g in START:
            mask = D.graded & np.isin(D.season, sel_seasons) & np.isin(D.pos, GROUP_POS[g])
            maes = {}
            for lam in RIDGES:
                p = _group_walk(D, sel_seasons, g, names_all[g], lam)
                maes[lam] = float(np.nanmean(np.abs(p[mask] - D.actual[mask])))
            ridge[g] = min(maes, key=maes.get)
            res["paths"][f"{Y}|ridge|{g}"] = {str(k): round(v, 4) for k, v in maes.items()}
            designs.update(per_position_design(D, sel_seasons, g, names_all[g], None, None, ridge[g]))
        res["choices"][f"{Y}|all-in, ridge tuned"] = {"ridge": ridge, "designs": designs}
        v = score_variant(D, Y, designs, names_all, ridge)
        sel = ~np.isnan(v)
        preds["all-in, ridge tuned"][sel] = v[sel]
        ys = D.graded & (D.season == Y)
        preds["sleeper raw"][ys] = D.raw("sleeper")[ys]
        if Y == CURRENT:
            choice, helped = M.load_selection()
            v = walk(D, Y, {"c": chosen_fn(choice, helped)})["c"]
            preds["production"][~np.isnan(v)] = v[~np.isnan(v)]
        print(f"thresholds {Y}: {time.time() - t:.0f}s", flush=True)
    common = D.graded & np.isin(D.season, list(targets))
    for lab in preds:
        common &= ~np.isnan(preds[lab]) | (lab == "production")
    for lab in labels + ["sleeper raw"]:
        for Y in list(targets) + ["ALL"]:
            for p in POSITIONS + ("ALL",):
                m = common & ((D.season == Y) if Y != "ALL" else True) & ((D.pos == p) if p != "ALL" else True)
                res["variants"][f"{lab}|{Y}|{p}"] = {**summary(D, preds[lab], m),
                                                     "vs_2SE": compare(D, preds["2 SE"], preds[lab], m),
                                                     "vs_sleeper": compare(D, preds["sleeper raw"], preds[lab], m)}
    m = common & (D.season == CURRENT)
    res["variants"][f"production|{CURRENT}|ALL"] = {**summary(D, preds["production"], m),
                                                    "vs_2SE": compare(D, preds["2 SE"], preds["production"], m)}
    res["summary"] = threshold_summary(res, targets)
    return res


# ---------------------------------------------------------------------------
# 3. Season and recency weights (rolling origin)
# ---------------------------------------------------------------------------
def schemes() -> list[Scheme]:
    out = [Scheme(name="default (0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02)")]
    for c in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
        for r in (0.5, 0.7, 0.9):
            out.append(Scheme.geometric(c, r))
    # Ramp: the current season earns its share as its weeks accumulate.
    for c, k in ((0.4, 6), (0.5, 6), (0.6, 3), (0.6, 6), (0.6, 10), (0.6, 16), (0.8, 3), (0.8, 6), (0.8, 10), (0.8, 16)):
        out.append(Scheme.geometric(c, 0.7, ramp_k=k, name=f"ramp: cur {c} x n/(n+{k}), decay 0.70"))
    out.append(Scheme.geometric(0.6, 0.5, ramp_k=10, name="ramp: cur 0.6 x n/(n+10), decay 0.50"))
    out.append(Scheme.geometric(0.6, 0.9, ramp_k=10, name="ramp: cur 0.6 x n/(n+10), decay 0.90"))
    for hl in (4, 8):
        out.append(Scheme(half_life=hl, name=f"default + recency half-life {hl} wk"))
        out.append(Scheme.geometric(0.6, 0.7, half_life=hl, name=f"cur 0.60, decay 0.70 + half-life {hl} wk"))
    return out


WEIGHT_MODELS = {"all": "all", "own": "own"}


def weights(D: Data, seasons=range(2021, CURRENT + 1)) -> dict:
    sch = schemes()
    preds = {}
    for k, s in enumerate(sch):
        t = time.time()
        for mlabel, design in WEIGHT_MODELS.items():
            arr = np.full(D.n, np.nan)
            for y in seasons:
                v = walk(D, y, {"m": design_fn(design)}, scheme=s)["m"]
                arr[~np.isnan(v)] = v[~np.isnan(v)]
            preds[(s.name, mlabel)] = arr
        print(f"weights {k + 1}/{len(sch)} {s.name}: {time.time() - t:.0f}s", flush=True)
    res = {"schemes": [{"name": s.name, "shares": [round(x, 3) for x in s.shares], "half_life": s.half_life,
                        "ramp_k": s.ramp_k} for s in sch], "mae": {}, "rolling": {}}
    base = sch[0].name
    for mlabel in WEIGHT_MODELS:
        for s in sch:
            for y in seasons:
                m = D.graded & (D.season == y) & ~np.isnan(preds[(base, mlabel)])
                d = compare(D, preds[(base, mlabel)], preds[(s.name, mlabel)], m)
                res["mae"][f"{mlabel}|{s.name}|{y}"] = d
        # Rolling origin: choose the scheme with the lowest MAE on Y-1, score it on Y.
        for y in [x for x in seasons if x - 1 in seasons]:
            prev = {s.name: res["mae"][f"{mlabel}|{s.name}|{y - 1}"]["mae_b"] for s in sch}
            pick = min(prev, key=prev.get)
            res["rolling"][f"{mlabel}|{y}"] = {"picked": pick, "on_Y": res["mae"][f"{mlabel}|{pick}|{y}"]}
        # Pooled over 2022-2026 for each scheme (the stability view).
        for s in sch:
            m = D.graded & np.isin(D.season, [x for x in seasons if x >= 2022]) & ~np.isnan(preds[(base, mlabel)])
            res["mae"][f"{mlabel}|{s.name}|2022-{CURRENT}"] = compare(D, preds[(base, mlabel)], preds[(s.name, mlabel)], m)
    return res


# ---------------------------------------------------------------------------
# 5. Rolling-origin protocol (scripts/protocol.py holds the rules)
# ---------------------------------------------------------------------------
PROTO_LAST = 17   # fantasy weeks: Week 18 (rested starters) is trained on, never graded


def proto_weeks(season: int) -> list[int]:
    return list(range(2, min(PROTO_LAST, LAST_WEEK.get(season, 18)) + 1))


def walk_seasons(D: Data, models, seasons, scheme: Scheme = DEFAULT) -> dict[str, np.ndarray]:
    """walk() over several seasons, merged. `models` is a walk() model dict, or a
    function season -> model dict (e.g. "helped" with each season's own factors)."""
    out = {}
    for s in seasons:
        ms = models(s) if callable(models) else models
        got = walk(D, s, ms, scheme, weeks=proto_weeks(s))
        for k, v in got.items():
            arr = out.setdefault(k, np.full(D.n, np.nan))
            sel = ~np.isnan(v)
            arr[sel] = v[sel]
    return out


def by_season(D: Data, a: np.ndarray, b: np.ndarray, mask: np.ndarray, seasons) -> dict:
    """{season: compare(a, b)} (gain + = b better), each on its season's rows of `mask`."""
    return {s: compare(D, a, b, mask & (D.season == s)) for s in seasons}


def group_mask(D: Data, group_or_pos: str) -> np.ndarray:
    pos = GROUP_POS.get(group_or_pos, (group_or_pos,))
    return D.graded & np.isin(D.pos, pos)


def factor_stage(D: Data, seasons, log=print) -> dict:
    """Leave-one-out per factor on each season, walk-forward: {season: {"g.n": {...}}}.
    helps_by = MAE without the factor - MAE with it (+ = the factor helps)."""
    base = walk_seasons(D, {"all": design_fn("all")}, seasons)["all"]
    out = {s: {} for s in seasons}
    for g, names in M.FACTORS.items():
        pos = GROUP_POS[g]
        for n in names:
            t = time.time()
            keep = tuple(x for x in names if x != n)
            pr = walk_seasons(D, {"m": lambda p, keep=keep, pos=pos: (pos, keep) if p in pos else None}, seasons)["m"]
            mask = group_mask(D, g) & ~np.isnan(base)
            for s, d in by_season(D, pr, base, mask, seasons).items():
                if d.get("n"):
                    out[s][f"{g}.{n}"] = {"mae_with": d["mae_b"], "mae_without": d["mae_a"], "helps_by": d["gain"],
                                          "se": d["se"], "z": d["z"], "n": d["n"]}
            log(f"factor {g}.{n}: " + ", ".join(f"{s} {out[s].get(f'{g}.{n}', {}).get('helps_by')}" for s in seasons)
                + f" ({time.time() - t:.0f}s)")
    return out


def helped_for(by_season_res: dict, Y: int, pooling=None) -> dict:
    """The factors kept for season Y, chosen only on seasons before Y (protocol.keep_factor)."""
    import protocol as P
    sel = P.selection_seasons(Y, by_season_res)
    out = {}
    for key in {k for s in by_season_res.values() for k in s}:
        hs = {s: by_season_res[s][key]["helps_by"] for s in sel if key in by_season_res.get(s, {})}
        out[key] = P.keep_factor(hs, sel, Y, pooling)
    return out


def helped_last_season(by_season_res: dict, Y: int) -> dict:
    """The old protocol: kept when dropping it cost TOL+ on last season alone."""
    import protocol as P
    prev = by_season_res.get(Y - 1, {})
    return {k: {"keep": v["helps_by"] >= P.TOL, "helps_by": v["helps_by"]} for k, v in prev.items()}


def design_tables(D: Data, preds: dict, seasons, designs) -> dict:
    """Per position: mae[d][s], beats[(a, b)][s] on identical rows (all designs present)."""
    out = {}
    for p in POSITIONS:
        mask = D.graded & (D.pos == p)
        for d in designs:
            mask &= ~np.isnan(preds[d])
        mae = {d: {} for d in designs}
        n = {}
        for s in seasons:
            m = mask & (D.season == s)
            if not m.any():
                continue
            n[s] = int(m.sum())
            for d in designs:
                mae[d][s] = float(np.abs(preds[d][m] - D.actual[m]).mean())
        beats = {}
        for a in designs:
            for b in designs:
                if a != b:
                    beats[(a, b)] = by_season(D, preds[a], preds[b], mask, [s for s in seasons if s in n])
        out[p] = {"mae": mae, "beats": beats, "n": n, "mask": mask}
    return out


def splice(D: Data, preds: dict, choice_by_season: dict) -> np.ndarray:
    """One prediction array: season s, position p from preds[choice_by_season[s][p]]."""
    out = np.full(D.n, np.nan)
    for s, ch in choice_by_season.items():
        for p, d in ch.items():
            k = (D.season == s) & (D.pos == p)
            out[k] = preds[d][k]
    return out


# ---------------------------------------------------------------------------
# 4. Draft capital
# ---------------------------------------------------------------------------
def draft_table() -> dict[str, tuple[int, int, int]]:
    """gsis id -> (draft season, round, overall pick). Only draft facts (no career stats)."""
    path = CACHE / "calib_draft_picks.csv"
    if not path.exists():
        body, _ = _get(DRAFT_URL)
        rows = list(csv.DictReader(body.decode("utf-8").splitlines()))
        with path.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["season", "round", "pick", "gsis_id", "position"])
            for r in rows:
                if int(r["season"]) >= 2010:
                    w.writerow([r["season"], r["round"], r["pick"], r["gsis_id"], r["position"]])
    out = {}
    with path.open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["gsis_id"] not in ("", "NA"):
                out[r["gsis_id"]] = (int(r["season"]), int(r["round"]), int(r["pick"]))
    return out


def sleeper_to_gsis() -> dict[str, str]:
    out = {}
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA"):
                out[r["sleeper_id"]] = r["gsis_id"]
    return out


def draft_features(D: Data, picks: dict, ids: dict) -> dict[str, np.ndarray]:
    """Point-in-time: the draft is in April, before every row it touches.
    young     1 in a player's first two seasons (drafted or not; undrafted
              players count from their first season in the data)
    capital   log(260 / overall pick) in the first two seasons (0 undrafted / veterans)
    cap_few   capital when he has played fewer than 4 games this season before this week
    cap_prior expected points a game for that position, pick band and year, learned
              only from earlier seasons' young players (shrunk to the band mean)"""
    n = D.n
    first_seen = {}
    for r in sorted(D.rows, key=lambda r: (r["season"], r["week"])):
        first_seen.setdefault(str(r.get("sleeper_id")), r["season"])
    games_before = np.zeros(n)
    seen = defaultdict(int)
    order = sorted(range(n), key=lambda i: (D.rows[i]["season"], D.rows[i]["week"]))
    for i in order:
        r = D.rows[i]
        key = (str(r.get("sleeper_id")), r["season"])
        games_before[i] = seen[key]
        if r.get("played"):
            seen[key] += 1
    year = np.full(n, 9)
    pick = np.full(n, 260)
    for i, r in enumerate(D.rows):
        if r["pos"] not in ("QB", "RB", "WR", "TE"):
            continue
        g = ids.get(str(r.get("sleeper_id")))
        if g in picks:
            year[i] = r["season"] - picks[g][0]
            pick[i] = picks[g][2]
        else:
            year[i] = r["season"] - first_seen.get(str(r.get("sleeper_id")), r["season"])
            # Undrafted / unmapped players who were already in the 2020 data are treated as veterans.
            if first_seen.get(str(r.get("sleeper_id"))) == 2020:
                year[i] = 9
    young = ((year >= 0) & (year <= 1)).astype(float)
    capital = young * np.log(260.0 / np.clip(pick, 1, 260))
    few = (games_before < 4).astype(float)
    # Learned prior by position x pick band x year (0/1), from earlier seasons only.
    band = np.digitize(pick, [11, 33, 65, 101, 151, 260])
    prior = np.zeros(n)
    for s in np.unique(D.season):
        past = (D.season < s) & D.trainable & (young == 1)
        cur = (D.season == s) & (young == 1)
        for p in ("QB", "RB", "WR", "TE"):
            for b in range(7):
                for yr in (0, 1):
                    k = past & (D.pos == p) & (band == b) & (year == yr)
                    t = cur & (D.pos == p) & (band == b) & (year == yr)
                    if not t.any():
                        continue
                    allp = past & (D.pos == p) & (year == yr)
                    mean_all = float(D.actual[allp].mean()) if allp.any() else 0.0
                    kk = int(k.sum())
                    prior[t] = ((D.actual[k].sum() if kk else 0.0) + 20 * mean_all) / (kk + 20)
    return {"young": young, "capital": capital, "cap_few": capital * few, "cap_prior": prior,
            "prior_few": prior * few, "_year": year, "_pick": pick, "_games_before": games_before}


def draft(D: Data, seasons=(2025, CURRENT)) -> dict:
    feats = draft_features(D, draft_table(), sleeper_to_gsis())
    for k, v in feats.items():
        if not k.startswith("_"):
            D.extra[k] = v
    young, few = feats["young"] == 1, feats["_games_before"] < 4
    variants = {"own": [], "own + capital": ["young", "capital", "cap_few"],
                "own + learned prior": ["young", "cap_prior", "prior_few"],
                "all": None, "all + capital": ["young", "capital", "cap_few"]}
    res = {"coverage": {}, "variants": {}}
    sk = D.graded & np.isin(D.pos, ("RB", "WR", "TE", "QB"))
    for s in seasons:
        m = sk & (D.season == s)
        res["coverage"][str(s)] = {"rows": int(m.sum()), "young": int((m & young).sum()),
                                   "young_few_games": int((m & young & few).sum())}
    for s in seasons:
        preds = {}
        for lab, extra in variants.items():
            base = "all" if lab.startswith("all") else "own"

            def fn(p, base=base, extra=extra):
                if p in ("K", "DEF"):
                    return None
                sp = M.spec(base, p)
                return (sp[1], tuple(list(sp[2]) + list(extra or [])))
            preds[lab] = walk(D, s, {"v": fn})["v"]
        preds["sleeper"] = np.where(D.graded & (D.season == s), D.raw("sleeper"), np.nan)
        for subset, mask in (("all players", np.ones(D.n, bool)), ("first two seasons", young),
                             ("first two seasons, <4 games this season", young & few)):
            for p in ("ALL", "QB", "RB", "WR", "TE"):
                m = sk & (D.season == s) & mask & ((D.pos == p) if p != "ALL" else True)
                key = f"{s}|{subset}|{p}"
                res["variants"][key] = {lab: {**summary(D, preds[lab], m),
                                              "gap_vs_sleeper": compare(D, preds["sleeper"], preds[lab], m)}
                                        for lab in variants}
                res["variants"][key]["own + capital vs own"] = compare(D, preds["own"], preds["own + capital"], m)
                res["variants"][key]["own + learned prior vs own"] = compare(D, preds["own"], preds["own + learned prior"], m)
                res["variants"][key]["all + capital vs all"] = compare(D, preds["all"], preds["all + capital"], m)
    return res


def threshold_summary(res: dict, targets=range(2022, CURRENT + 1)) -> dict:
    """Headline: pooled MAE and gain vs the 2 SE gate, seasons won/lost, and
    false promotions (promoted on Y-1, no help or harm on Y)."""
    out = {}
    labels = sorted({k.split("|")[0] for k in res["variants"]})
    for lab in labels:
        pooled = res["variants"].get(f"{lab}|ALL|ALL")
        if not pooled:
            continue
        seasons = [res["variants"][f"{lab}|{y}|ALL"]["vs_2SE"] for y in targets]
        fp = [x for y in targets for x in res["false_promotions"].get(f"{y}|{lab}", [])]
        out[lab] = {"mae": pooled["mae"], "vs_2SE": pooled["vs_2SE"], "vs_sleeper": pooled["vs_sleeper"],
                    "seasons_better": sum(1 for d in seasons if (d.get("z") or 0) > 1),
                    "seasons_worse": sum(1 for d in seasons if (d.get("z") or 0) < -1),
                    "promoted": len(fp), "false_promotions": sum(1 for x in fp if (x["gain_on_Y"] or 0) <= 0),
                    "harmful_promotions_z_below_-1": sum(1 for x in fp if (x["z"] or 0) < -1)}
    return out


def summary_cmd(D=None) -> None:
    out = json.loads(OUT.read_text())
    if "thresholds" in out:
        out["thresholds"]["summary"] = threshold_summary(out["thresholds"])
    OUT.write_text(json.dumps(out, indent=1, default=str))


# ---------------------------------------------------------------------------
def save(section: str, data) -> None:
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    out[section] = data
    OUT.write_text(json.dumps(out, indent=1, default=str))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["backtest", "thresholds", "weights", "draft", "all", "summary"])
    a = ap.parse_args()
    if a.cmd == "summary":   # re-derive the headline tables from saved results
        summary_cmd()
        return
    t = time.time()
    D = Data(load_rows(), opponents())
    print(f"{D.n} rows loaded ({time.time() - t:.0f}s)", flush=True)
    steps = ["backtest", "thresholds", "weights", "draft"] if a.cmd == "all" else [a.cmd]
    for step in steps:
        res = {"backtest": backtest, "thresholds": thresholds, "weights": weights, "draft": draft}[step](D)
        save(step, res)
        print(f"{step} done ({time.time() - t:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
