"""Rolling-origin evaluation of our own projection (scripts/own_model.py) (offline; numpy).

    python scripts/own_model_eval.py            # ~1 minute: writes reports/own_model.json
    python scripts/own_model_eval.py --quick    # skip the leave-one-group-out table

Every season 2021-2026 is predicted week by week, each week from a model fitted only
on earlier weeks (rows of earlier seasons and this season's earlier weeks). The model
never reads Sleeper's projection: its rows go through own_model.clean_row, and its inputs
and settings were chosen on 2021-2025 without Sleeper's number anywhere in the fit.

Compared on identical rows (calibrate.Data.graded: played, actual known, someone
projected 3+), paired and clustered by team-game (stats.paired_diff), with
protocol.pooled (equal season weights):
  (a) the live designs, each season the design the protocol chose for it before it
      started (reports/design_selection.json "rolling"), median offsets as live;
  (b) Sleeper's projection as is (benchmark only);
  (c) the existing own designs ("own", "own_split", matrix.py).

Engine. fit_np is own_model.fit vectorised (same ramp weights, standardisation, ridge
penalty and median offsets); tests/test_own_model.py checks they agree.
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

import calibrate as C  # noqa: E402
import matrix as M  # noqa: E402
import own_model as OM  # noqa: E402
import protocol as P  # noqa: E402
import sources  # noqa: E402
from sources import CACHE, ROOT, PLAYER_POSITIONS  # noqa: E402

OUT_JSON = ROOT / "reports" / "own_model.json"
POSITIONS = OM.POSITIONS
TARGETS = list(range(P.FIRST_SCORED, P.CURRENT + 1))
SEASONS = list(range(P.FIRST_SEASON, P.CURRENT + 1))


# ---------------------------------------------------------------------------
# Rows: packed matrix rows + the om_* fields (own_model.add_fields)
# ---------------------------------------------------------------------------
LEAGUE = "league"


def history_from_cache(scoring=LEAGUE) -> OM.History:
    """The History of the cached nflverse files, scored on the league's settings as the live build's (the cached
    league file, fs_facts.league_scoring: the labels' scoring). scoring: a scoring_settings dict, or None for the
    history before league points (nflverse PPR, no om_ret; research controls)."""
    keep = OM.HIST_COLS
    seasons = {}
    for s in SEASONS:
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            seasons[s] = [{k: r.get(k, "") for k in keep} for r in csv.DictReader(fh)
                          if r["position"] in PLAYER_POSITIONS]
    with (CACHE / "games.csv").open(newline="") as fh:
        sched = [g for g in csv.DictReader(fh) if g["game_type"] == "REG" and int(g["season"]) >= P.FIRST_SEASON]
    snaps = {}   # the live rule (sources.Fetcher.snaps): the same labels, so tests see what the board sees
    for s in SEASONS:
        p = CACHE / f"snap_counts_{s}.csv"
        if p.exists():
            with p.open(newline="") as fh:
                snaps[s] = [{k: r.get(k) for k in ("player", "team", "week", "game_type", "offense_pct")}
                            for r in csv.DictReader(fh) if sources.snap_label_kept(r.get("position"))]
    if scoring == LEAGUE:
        import fs_facts
        scoring = fs_facts.league_scoring(CACHE)
    h = OM.History(seasons, sched, OM.load_draft(CACHE / "db_playerids.csv"), snaps, scoring=scoring)
    import news
    h.news = news.News.from_cache(CACHE, SEASONS)   # injury reports + weekly rosters (scripts/news.py)
    return h


def sleeper_to_gsis() -> dict:
    out = {}
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA"):
                out[r["sleeper_id"]] = r["gsis_id"]
    return out


def augmented_rows(log=print) -> list[dict]:
    path = CACHE / "own_model_rows.json.gz"
    rows = C.load_rows()
    # The fields' code is part of the key: a switch flipped in own_model.py at the same FIELDS_VERSION (the v17
    # round's PART_POS with RB, then without) must not reuse rows made under the other setting
    # (reports/rain_switch_build.md, review).
    import hashlib
    src = hashlib.sha256(b"".join((Path(__file__).resolve().parent / f).read_bytes()
                                  for f in ("own_model.py", "news.py", "status.py"))).hexdigest()[:16]
    sig = (f"{len(rows)}|{sum(1 for r in rows if r.get('actual') is not None)}|{OM.NEW_FIELDS}|{OM.FIELDS_VERSION}"
           f"|{src}")
    import derived_kdef
    sig += derived_kdef.state() and f"|kdef:{derived_kdef.state()}"   # "" while off: today's key unchanged
    import derived_qbstat
    sig += derived_qbstat.stamp() and f"|qbstat:{derived_qbstat.stamp()}"   # "" while off: today's key unchanged
    if path.exists():
        got = json.loads(gzip.decompress(path.read_bytes()))
        if got.get("sig") == sig:
            return got["rows"]
    t = time.time()
    hist = history_from_cache()
    ids = sleeper_to_gsis()
    derived_qbstat.overlay(rows, CACHE, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    by_sw = defaultdict(list)
    for r in rows:
        by_sw[(r["season"], r["week"])].append(r)
    for (s, w), rs in sorted(by_sw.items()):
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    log(f"om_* fields added ({time.time() - t:.0f}s)")
    path.write_bytes(gzip.compress(json.dumps({"sig": sig, "rows": rows}).encode(), 6))
    return rows


# ---------------------------------------------------------------------------
# Engine: own_model.fit, vectorised
# ---------------------------------------------------------------------------
class Cols:
    def __init__(self, D: C.Data):
        self.D = D
        self.cache: dict[str, np.ndarray] = {}
        self.clean = [OM.clean_row(r) for r in D.rows]

    def col(self, name: str) -> np.ndarray:
        if name not in self.cache:
            self.cache[name] = np.array([OM.value(r, name) for r in self.clean], float)
        return self.cache[name]

    def X(self, names, idx):
        return np.column_stack([self.col(n)[idx] for n in names])

    def present(self, names) -> np.ndarray:
        """Rows where every one of `names` is in the row (not None): own_model.NEEDS."""
        key = ("__present",) + tuple(names)
        if key not in self.cache:
            self.cache[key] = np.array([all(r.get(n) is not None for n in names) for r in self.clean], bool)
        return self.cache[key]

    def ranked(self, names) -> np.ndarray:
        """Rows that run on the model with `names`' NEEDS inputs: every one present and the scrape fresh
        (own_model.uses_ranks, the freshness gate at RB/WR)."""
        key = ("__ranked",) + tuple(names)
        if key not in self.cache:
            self.cache[key] = np.array([OM.uses_ranks(r, names) for r in self.clean], bool)
        return self.cache[key]


def fit_gated(D, cols, train, pos, current, names, ridge=1.0, calib=True, opts=None):
    """own_model.OwnModels' two models for `names`: (with the NEEDS inputs, fitted on rows that have every one;
    without them, fitted on every row), both on the position's FIT_MODE. The first is None when `names` has no
    NEEDS input or it can't be fitted."""
    need = [n for n in names if n in OM.NEEDS]
    m1 = fit_np(D, cols, train & cols.present(need), pos, current, names, ridge, calib, opts) if need else None
    m0 = fit_np(D, cols, train, pos, current, [n for n in names if n not in OM.NEEDS], ridge, calib, opts)
    return m1, m0


def predict_gated(D, cols, pair, test, pos, names) -> np.ndarray:
    """Predictions on `test` rows from fit_gated's pair: rows that pass own_model.uses_ranks take the model with
    the NEEDS inputs, the others (and all rows when it is None) the model without them. NaN where neither fits."""
    m1, m0 = pair
    out = np.full(D.n, np.nan)
    t1 = test & cols.ranked(names) if m1 is not None else np.zeros(D.n, bool)
    if t1.any():
        out[t1] = predict_np(D, cols, m1, t1, pos)
    rest = test & ~t1
    if m0 is not None and rest.any():
        out[rest] = predict_np(D, cols, m0, rest, pos)
    return out[test]


def ramp_weights(D, idx, current, first=None):
    """model.ramp_share per row, split evenly within a season. first: the fit's first season (the wide window's
    pre-2021 fits, fit option ramp_first); None = model.ramp_share's default, exactly as before."""
    from model import ramp_share
    seas, wk = D.season[idx], D.week[idx]
    cur_weeks = len(set(wk[seas == current].tolist()))
    w = np.zeros(len(seas))
    for s in np.unique(seas):
        k = seas == s
        share = ramp_share(int(s), current, cur_weeks) if first is None else ramp_share(int(s), current, cur_weeks,
                                                                                        first=first)
        w[k] = share / k.sum()
    return w


def _tier(cols, opts, idx):
    """Calibration tier of each row (fit option calib_tier: a 0/1 input column), else zeros."""
    t = (opts or {}).get("calib_tier")
    return (cols.col(t)[idx] > 0.5).astype(int) if t else np.zeros(int(idx.sum()), int)


def _edges(opts):
    return np.array((opts or {}).get("calib_edges") or OM.CALIB_EDGES, float)


def equal_count_edges(vals, n: int) -> tuple:
    """Edges that cut `vals` into n bins of equal count (n - 1 edges, duplicates dropped; n = 1: no edge)."""
    if n <= 1 or len(vals) == 0:
        return ()
    return tuple(sorted(set(float(x) for x in np.quantile(np.asarray(vals, float), [i / n for i in range(1, n)]))))


class calib_edges_as:
    """own_model.CALIB_EDGES replaced for the duration of one calibration fit (experiments only)."""

    def __init__(self, edges):
        self.edges = tuple(edges)

    def __enter__(self):
        self.saved = OM.CALIB_EDGES
        OM.CALIB_EDGES = self.edges
        return self

    def __exit__(self, *a):
        OM.CALIB_EDGES = self.saved
        return False


def fit_np(D, cols: Cols, train, pos, current, names, ridge=1.0, calib=True, opts=None, plain=False):
    """opts (experiments only; None = own_model.fit exactly): calib_bins n (the monotone modes: n equal-count
    bins of the calibration rows' ridge values instead of own_model.CALIB_EDGES), calib_edges [..], calib_tier (a 0/1
    column: offsets per projection bin and tier), calib_back (seasons of offset rows, default 1),
    calib_max (no offset at or above this projection), ridge_mult, calib_mode (own_model.CALIB_MODES;
    default own_model.CALIB_MODE; the monotone modes use own_model.CALIB_EDGES, and calib_tier
    keeps the step offsets), ramp_first (the fit's first season for model.ramp_share: the wide window)."""
    opts = opts or {}
    ridge = ridge * opts.get("ridge_mult", 1.0)
    idx = train & D.trainable & (D.pos == pos)
    n = int(idx.sum())
    if n < 30:
        return None
    X = cols.X(names, idx)
    y = D.actual[idx]
    w = ramp_weights(D, idx, current) if opts.get("ramp_first") is None else \
        ramp_weights(D, idx, current, first=opts["ramp_first"])
    tw = w.sum()
    mu = (w[:, None] * X).sum(0) / tw
    sd = np.sqrt((w[:, None] * (X - mu) ** 2).sum(0) / tw)
    sd[sd == 0] = 1.0
    Z = np.hstack([np.ones((n, 1)), (X - mu) / sd])
    lam = ridge * tw / n
    Pm = np.eye(Z.shape[1]) * lam
    Pm[0, 0] = 0.0
    beta = np.linalg.solve(Z.T @ (w[:, None] * Z) + Pm, Z.T @ (w * y))
    # plain: the mean fit + shift whatever the position's FIT_MODE (research walkers)
    if calib and (opts.get("fit_mode") or (OM.FIT_MODE.get(pos, "mean_shift") if not plain else "mean_shift")) == "median":
        # own_model.fit_median vectorised: the shown number is the direct median fit, no shift on top.
        # calib=False asks for the mean (the range table, mean_pts), which is the ridge fit in every mode.
        for _ in range(OM.LAD_ITERS):
            a = w / np.maximum(np.abs(y - Z @ beta), OM.LAD_EPS)
            beta = np.linalg.solve(Z.T @ (a[:, None] * Z) + Pm * (a.sum() / tw), Z.T @ (a * y))
        return {"names": list(names), "mu": mu, "sd": sd, "beta": beta, "offsets": {}, "opts": opts}
    m = {"names": list(names), "mu": mu, "sd": sd, "beta": beta, "offsets": {}, "opts": opts}
    mode = opts.get("calib_mode") or OM.CALIB_MODE
    if calib and pos in OM.CALIB_POS and mode != "step" and not opts.get("calib_tier"):
        k = idx & (D.season >= current - opts.get("calib_back", 1))
        if k.any():   # own_model.calib_fit (the monotone modes): shared with the live fit
            rv = _ridge(cols, m, k)
            if opts.get("calib_bins"):   # experiments: equal-count bins of these rows' ridge values (default: off)
                with calib_edges_as(equal_count_edges(rv, int(opts["calib_bins"]))):
                    m["calib"] = OM.calib_fit(rv.tolist(), D.actual[k].tolist(), mode)
            else:
                m["calib"] = OM.calib_fit(rv.tolist(), D.actual[k].tolist(), mode)
    elif calib and pos in OM.CALIB_POS:
        k = idx & (D.season >= current - opts.get("calib_back", 1))
        if k.any():
            v = _ridge(cols, m, k)
            b = np.searchsorted(_edges(opts), v, side="right")
            t = _tier(cols, opts, k)
            res = D.actual[k] - v
            for bb in np.unique(b):
                sel = b == bb
                if sel.sum() >= OM.CALIB_MIN:
                    m["offsets"][int(bb)] = float(np.median(res[sel]))
                for tt in (np.unique(t[sel]) if opts.get("calib_tier") else ()):
                    st = sel & (t == tt)
                    if st.sum() >= OM.CALIB_MIN:
                        m["offsets"][(int(bb), int(tt))] = float(np.median(res[st]))
    return m


def _ridge(cols, m, idx):
    X = cols.X(m["names"], idx)
    return np.maximum(m["beta"][0] + ((X - m["mu"]) / m["sd"]) @ m["beta"][1:], 0.0)


def predict_np(D, cols, m, idx, pos):
    v = _ridge(cols, m, idx)
    if m.get("calib"):
        cal = m["calib"]
        off = np.array([OM.calib_value(cal, float(x)) for x in v]) - v
        if (m.get("opts") or {}).get("calib_max") is not None:
            off = np.where(v >= m["opts"]["calib_max"], 0.0, off)
        v = np.where(off != 0, np.maximum(v + off, 0.0), v)
    elif m["offsets"]:
        opts = m.get("opts") or {}
        b = np.searchsorted(_edges(opts), v, side="right")
        t = _tier(cols, opts, idx)
        off = np.array([m["offsets"].get((int(x), int(y)), m["offsets"].get(int(x), 0.0)) for x, y in zip(b, t)])
        if opts.get("calib_max") is not None:
            off = np.where(v >= opts["calib_max"], 0.0, off)
        v = np.where(off != 0, np.maximum(v + off, 0.0), v)
    if LAYER and pos in OM.QB_LAYER_POS:   # own_model.predict's QB-downgrade layer
        import qb_quality as Q
        prm = OM.layer_params()
        for j, i in enumerate(np.where(idx)[0]):
            v[j] *= Q.qb_upgrade_adj(pos, float(v[j]), D.rows[i], prm)[0]
    if pos == "QB":
        v = np.where(D.qb_backup[idx], D.qb_own_raw[idx], v)
    return v


LAYER = True   # False: own_model without its QB layer (the Part A experiments' control)


def walk(D, cols, names_fn, seasons=TARGETS, ridge=None, calib=True, positions=POSITIONS, opts=None) -> np.ndarray:
    """Walk-forward predictions over `seasons` (NaN outside graded rows). opts: fit_np's options."""
    out = np.full(D.n, np.nan)
    for s in seasons:
        for w in C.proto_weeks(s):
            test_all = D.graded & (D.season == s) & (D.week == w)
            if not test_all.any():
                continue
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for pos in positions:
                test = test_all & (D.pos == pos)
                names = names_fn(pos)
                if not test.any() or not names:
                    continue
                # own_model.OwnModels: the model with the NEEDS inputs (expert ranks) on rows that have them
                # and a fresh scrape (uses_ranks), the model without them on the rest; both median fits
                pair = fit_gated(D, cols, train, pos, s, names, (ridge.get(pos, 1.0) if ridge else OM.ridge(pos)), calib, opts)
                out[test] = predict_gated(D, cols, pair, test, pos, names)
    return out


# ---------------------------------------------------------------------------
# The wide adoption window (longer history; opt in: window=history_window.Window("wide"))
# ---------------------------------------------------------------------------
LONGHIST = CACHE / "longhist"
WIDE_ROW_SEASONS = tuple(range(2012, 2021))   # rows built by scripts/dev/longhist/rows.py (2020: history from 2012)
REBUILT_SEASONS = tuple(range(2020, 2026))    # rows_rebuilt_2020_25: today's row code (diagnostic, flag only)


def _load_gz(p: Path) -> list[dict]:
    return json.loads(gzip.decompress(Path(p).read_bytes()))


def wide_rows(rows_dir: Path | None = None) -> list[dict]:
    """The wide window's pre-2021 rows (2012-2020), each marked "_wide" (never trained on for 2021+)."""
    d = Path(rows_dir or LONGHIST)
    out = []
    for y in WIDE_ROW_SEASONS:
        p = d / f"rows_{y}.json.gz"
        if not p.exists():
            raise FileNotFoundError(f"{p} missing: run python scripts/dev/longhist/rows.py all")
        for r in _load_gz(p):
            r["_wide"] = True
            out.append(r)
    import derived_qbstat   # the switched-on qb_own (keyed on its state; nothing while off)
    if derived_qbstat.ON:
        ids = sleeper_to_gsis()
        derived_qbstat.overlay(out, CACHE, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    return out


def window_rows(window=None, rows_source: str = "packs", log=print) -> list[dict]:
    """Today's rows (augmented_rows: the committed 2020-25 packs + this season), then the wide rows when the window
    is wide. rows_source "rebuilt": 2020-25 from .cache/longhist/rebuilt (today's row code) instead of the packs
    (diagnostic rows_rebuilt_2020_25; never the default). Today's rows come first and keep their order, so a fit on
    them is the six-season harness's to the bit."""
    rows = augmented_rows(log)
    if rows_source == "rebuilt":
        keep = [r for r in rows if r["season"] not in REBUILT_SEASONS]
        rows = [r for y in REBUILT_SEASONS for r in _load_gz(LONGHIST / "rebuilt" / f"rows_{y}.json.gz")] + keep
    elif rows_source != "packs":
        raise ValueError(f"rows_source {rows_source!r}: packs or rebuilt")
    if window is not None and window.wide:
        rows = list(rows) + wide_rows()
    return rows


def window_data(window=None, rows_source: str = "packs", log=print):
    """(Data, Cols, rows) for a window; Data.is_wide marks the wide rows."""
    rows = window_rows(window, rows_source, log)
    D = C.Data(rows, C.opponents())
    D.is_wide = np.array([bool(r.get("_wide")) for r in rows])
    return D, Cols(D), rows


def scored_rows(D, window=None) -> np.ndarray:
    """Rows a window scores: every row (six-season window, or a Data without wide rows); in the wide window the wide
    rows before 2021 and today's rows from 2021 (today's 2020 pack rows train 2021+ only)."""
    wide = getattr(D, "is_wide", None)
    if window is None or not window.wide or wide is None:
        return np.ones(D.n, bool)
    return (wide & (D.season < window_first_scored())) | (~wide & (D.season >= window_first_scored()))


def window_first_scored() -> int:
    import history_window as HW
    return HW.POOLED_ONLY_BEFORE


class lifted_cut:
    """model.ramp_share with the six-season cut lifted for the duration (the wide window's pre-2021 fits); the
    renorm switch stays as the file has it."""

    def __enter__(self):
        import model
        self.saved = model.fit_seasons()
        model._FIT_SEASONS = dict(self.saved, ramp_cut=False, warning=None)
        return self

    def __exit__(self, *a):
        import model
        model._FIT_SEASONS = self.saved
        return False


def walk_window(D, cols, names_fn, window=None, ridge=None, calib=True, positions=POSITIONS, opts=None) -> np.ndarray:
    """walk() over a window's scored seasons. window None or six: walk() itself. Wide: seasons from 2021 exactly as
    walk() (training on today's rows only: the same rows in the same order, so the same fits to the bit); a season
    before 2021 at each position from history_window.ADOPT_FROM, fitted on the wide rows from FIT_FROM with
    model.ramp_share(first=FIT_FROM) and its six-season cut lifted, tested on the wide rows."""
    if window is None or not window.wide:
        return walk(D, cols, names_fn, ridge=ridge, calib=calib, positions=positions, opts=opts)
    wide = D.is_wide
    first_scored = window_first_scored()
    out = np.full(D.n, np.nan)
    seasons = window.all_seasons(positions)
    for s in seasons:
        early = s < first_scored
        src = wide if early else ~wide
        for w in C.proto_weeks(s):
            test_all = D.graded & src & (D.season == s) & (D.week == w)
            if not test_all.any():
                continue
            train = src & ((D.season < s) | ((D.season == s) & (D.week < w)))
            for pos in positions:
                if s not in window.seasons_for(pos):
                    continue
                test = test_all & (D.pos == pos)
                names = names_fn(pos)
                if not test.any() or not names:
                    continue
                r = (ridge.get(pos, 1.0) if ridge else OM.ridge(pos))
                if early:
                    f = window.fit_from(pos)
                    with lifted_cut():
                        pair = fit_gated(D, cols, train & (D.season >= f), pos, s, names, r, calib,
                                         {**(opts or {}), "ramp_first": f})
                        out[test] = predict_gated(D, cols, pair, test, pos, names)
                else:
                    pair = fit_gated(D, cols, train, pos, s, names, r, calib, opts)
                    out[test] = predict_gated(D, cols, pair, test, pos, names)
    return out


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def by_pos_season(D, a, b, positions=POSITIONS, mask=None, window=None):
    """gain of b over a (+ = b better), per position and pooled, each season and pooled. window (wide): each
    position's own scored seasons (history_window), pooled with equal weights over all of them; None: 2021-26."""
    if window is not None and window.wide:
        return _by_pos_season_window(D, a, b, positions, mask, window)
    out = {}
    for p in positions + ("ALL",):
        m = D.graded & np.isin(D.season, TARGETS) & ~np.isnan(a) & ~np.isnan(b)
        m &= (D.pos == p) if p != "ALL" else np.isin(D.pos, positions)
        if mask is not None:
            m &= mask
        per = C.by_season(D, a, b, m, TARGETS)
        out[p] = {"seasons": {Y: per[Y] for Y in TARGETS if per[Y].get("n")},
                  "pooled": P.pooled({Y: d for Y, d in per.items() if d.get("n")})}
    return out


def _by_pos_season_window(D, a, b, positions, mask, window):
    out = {}
    use = D.graded & scored_rows(D, window) & ~np.isnan(a) & ~np.isnan(b)
    if mask is not None:
        use = use & mask
    for p in positions + ("ALL",):
        if p == "ALL":
            seas = window.all_seasons(positions)
            m = use & np.zeros(D.n, bool)
            for q in positions:
                m |= use & (D.pos == q) & np.isin(D.season, window.seasons_for(q))
        else:
            seas = window.seasons_for(p)
            m = use & (D.pos == p) & np.isin(D.season, seas)
        per = C.by_season(D, a, b, m, seas)
        out[p] = {"seasons": {Y: per[Y] for Y in seas if per[Y].get("n")},
                  "pooled": P.pooled({Y: d for Y, d in per.items() if d.get("n")})}
    return out


def fmt(tab, label):
    lines = [f"--- {label} (% of MAE, + = second better)"]
    for p, d in tab.items():
        s = " ".join(f"{Y % 100}:{100 * (v.get('pct') or 0):+5.1f}" for Y, v in d["seasons"].items())
        pl = d["pooled"]
        lines.append(f"{p:4s} {s} | pooled {100 * (pl['pct'] or 0):+5.2f}% z {pl['z']}  ({pl['mae_a']} -> {pl['mae_b']})")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Baselines: live designs (rolling), Sleeper as is, the existing own designs
# ---------------------------------------------------------------------------
def baselines(D, log=print) -> dict:
    import select_factors as SF
    fsel = SF.load()
    roll = {**{s: {} for s in SEASONS}, **fsel["rolling"]}
    fixed = ["all", "split", "own", "own_split", "raw_sleeper", "raw_model"]
    t = time.time()
    preds = C.walk_seasons(D, {d: C.design_fn(d) for d in fixed}, SEASONS)
    preds["helped"] = C.walk_seasons(D, lambda s: {"helped": C.design_fn("helped", roll[s])}, SEASONS)["helped"]
    sel = json.loads(M.SELECTION.read_text())
    rolling = {int(Y): v for Y, v in sel["rolling"].items()}
    preds["live"] = C.splice(D, preds, rolling)
    log(f"baselines walked ({time.time() - t:.0f}s); live designs by season: {rolling}")
    return {"preds": preds, "rolling": rolling}


def slices(D, cols, a, b):
    """Where our projection wins and loses against `a` (gain + = b better), pooled 2021-26."""
    out = {}
    g, back, rook = cols.col("om_g"), cols.col("om_back"), cols.col("om_rookie")
    defs = {"projected under 6": b < 6, "projected 6-12": (b >= 6) & (b < 12), "projected 12+": b >= 12,
            "returning from an absence": back == 1, "under 4 games this season": g < 4,
            "4+ games this season": g >= 4, "rookies": rook == 1, "Weeks 2-4": D.week <= 4}
    for pos in ("QB", "RB", "WR", "TE"):
        for name, k in defs.items():
            m = D.graded & np.isin(D.season, TARGETS) & (D.pos == pos) & ~np.isnan(a) & ~np.isnan(b) & k
            if m.sum() < 100:
                continue
            per = C.by_season(D, a, b, m, TARGETS)
            pl = P.pooled({Y: d for Y, d in per.items() if d.get("n")})
            out[f"{pos}|{name}"] = {"n": int(m.sum()), "gain": pl["gain"], "se": pl["se"], "z": pl["z"],
                                    "pct": pl["pct"]}
    return out


def under_share(D, pred):
    """Share of graded results under the projection, per position (the median: about 50%)."""
    out = {}
    for pos in POSITIONS:
        m = D.graded & np.isin(D.season, TARGETS) & (D.pos == pos) & ~np.isnan(pred)
        if m.any():
            out[pos] = round(float((D.actual[m] < pred[m]).mean()), 3)
    return out


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="skip the leave-one-group-out table")
    a = ap.parse_args()
    t = time.time()
    rows = augmented_rows()
    D = C.Data(rows, C.opponents())
    cols = Cols(D)
    print(f"{D.n} rows ({time.time() - t:.0f}s)", flush=True)
    base = baselines(D)
    preds = base["preds"]
    preds["own_model"] = walk(D, cols, lambda p: OM.FEATURES[p])
    print(f"own_model walked ({time.time() - t:.0f}s)", flush=True)
    om = preds["own_model"]
    tabs = {"own_model_vs_live": by_pos_season(D, preds["live"], om),
            "own_model_vs_sleeper": by_pos_season(D, preds["raw_sleeper"], om),
            "own_model_vs_own": by_pos_season(D, preds["own"], om),
            "own_model_vs_own_split": by_pos_season(D, preds["own_split"], om),
            "live_vs_sleeper": by_pos_season(D, preds["raw_sleeper"], preds["live"]),
            "own_vs_sleeper": by_pos_season(D, preds["raw_sleeper"], preds["own"])}
    for k, v in tabs.items():
        print(fmt(v, k))
    verdicts = {}
    for pos in POSITIONS:
        verdicts[pos] = OM.switch_verdict(tabs["own_model_vs_live"][pos]["seasons"])
        print(f"switch {pos}: {'YES' if verdicts[pos]['switch'] else 'no'} {verdicts[pos]['reasons']}")
    groups = {}
    if not a.quick:
        for name, drop in (("history", set(OM._HIST)), ("availability components", set(OM._CTX))):
            x = walk(D, cols, lambda p, drop=drop: [n for n in OM.FEATURES[p] if n not in drop])
            groups[name] = by_pos_season(D, x, om, positions=("RB", "WR", "TE"))
            print(fmt(groups[name], f"value of {name}"))
    mae = {}
    keys = ("live", "raw_sleeper", "own", "own_split", "own_model")
    for pos in POSITIONS:
        m = D.graded & np.isin(D.season, TARGETS) & (D.pos == pos)
        for k in keys:
            m &= ~np.isnan(preds[k])
        mae[pos] = {k: {Y: round(float(np.abs(preds[k] - D.actual)[m & (D.season == Y)].mean()), 3) for Y in TARGETS}
                    for k in keys}
        mae[pos]["n"] = {Y: int((m & (D.season == Y)).sum()) for Y in TARGETS}
    out = {
        "protocol": ("rolling origin 2021-2026: each week predicted from a model fitted only on earlier weeks; "
                     "identical graded rows; paired SEs clustered by team-game; seasons pooled with equal weights"),
        "model": {"features": OM.FEATURES, "ridge": {p: OM.ridge(p) for p in OM.RIDGE}, "calibrated": OM.CALIB_POS,
                  "calib_edges": OM.CALIB_EDGES, "never_reads": sorted(OM.SLEEPER_FIELDS)},
        "live_designs": base["rolling"], "mae": mae, "tables": tabs,
        "switch_rule": {"max_pooled_loss_pct": OM.SWITCH_MAX_LOSS, "min_pooled_z": OM.SWITCH_Z,
                        "min_seasons": P.MIN_SEASONS, "tie_se": P.TIE_SE},
        "switch": verdicts,
        "slices_vs_live": slices(D, cols, preds["live"], om),
        "slices_vs_sleeper": slices(D, cols, preds["raw_sleeper"], om),
        "share_under_projection": {k: under_share(D, preds[k]) for k in ("own_model", "live", "raw_sleeper")},
        "groups": groups,
    }
    OUT_JSON.write_text(json.dumps(_clean(out), indent=1))
    print(f"wrote {OUT_JSON} ({time.time() - t:.0f}s)")


if __name__ == "__main__":
    main()
