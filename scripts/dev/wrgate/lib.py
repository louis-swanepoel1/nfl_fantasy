"""Rank freshness gate research: shared scoring (offline; numpy). Used by score_base.py and score_blend.py.

Scoring is research_ranks_back.compare: identical rows, d = |today's miss| - |variant's miss| (+ = variant better),
SE clustered by team-game (season|week|team), seasons pooled with equal weights. CLAUDE.md's two adoption paths are
research_ranks_back.paths with the targeted rows given.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
for _p in (SCRIPTS, SCRIPTS / "dev" / "bakeoff", SCRIPTS / "dev" / "bakeoff" / "ranks", SCRIPTS / "dev" / "wrrank"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)
TODAY = 3                       # own_model.RANK_FRESH_DAYS as measured against
GATES = (0, 1, 2, 3, 4, 5, 6, 99)   # 0: never (rank-free); 99: no gate (any usable scrape)
BUCKETS = (("1-2", 1, 2), ("3", 3, 3), ("4-5", 4, 5), ("6+", 6, 99))
MIN_ROWS = 200                  # a learned weight needs this many earlier rows in its bucket, else today's rule


def gate_name(g):
    return {0: "never (rank-free)", 99: "no gate"}.get(g, f"{g} day{'s' if g != 1 else ''}") + (" (today)" if g == TODAY else "")


def open_at(age, has, g):
    """Rows served the rank under a g-day gate: a usable scrape 1..g days before the game's date."""
    return has & (age >= 1) & (age <= g)


def compare(y, a, b, season, clus, mask=None):
    import research_ranks_back as RB
    return RB.compare(y, a, b, season, clus, mask, TARGETS)


def paths(c, targeted=None):
    import research_ranks_back as RB
    return RB.paths(c, targeted)


def cell(c, s=None):
    if c is None:
        return "n/a"
    if s is None:
        z = "n/a" if c["z"] is None else f"{c['z']:.1f}"
        return f"{100 * c['pct']:+.2f}% (z {z})"
    v = c["seasons"].get(s)
    if v is None:
        return "n/a"
    return f"{100 * v[0]:+.2f}% (z {v[1]:.1f})" if v[1] is not None else f"{100 * v[0]:+.2f}%"


HEAD = ("| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|")


def row(name, c, targeted=None):
    if c is None:
        return f"| {name} | n/a | | | | | | | | 0 | |"
    two, sound = paths(c, targeted)
    return (f"| {name} | {cell(c)} | {c['won']}/{c['of']} | " + " | ".join(cell(c, s) for s in TARGETS)
            + f" | {c['n']} | {'pass' if two else 'fail'} / {'pass' if sound else 'fail'} |")


def weeks_of(season, week):
    return sorted(set(zip(season.tolist(), week.tolist())))


def before(season, week, s, w):
    return (season < s) | ((season == s) & (week < w))


def rolling_gate(y, season, week, preds: dict, start=TODAY):
    """The rolling-origin rule: each week is served the gate with the lowest mean absolute error over every earlier
    walk-forward row (seasons weighted equally, as the pooled score); `start` until a full season is behind it.
    Returns (number, [(season, week, gate chosen)])."""
    out = np.full(len(y), np.nan)
    picks = []
    err = {g: np.abs(p - y) for g, p in preds.items()}
    for s, w in weeks_of(season, week):
        te = (season == s) & (week == w)
        past = before(season, week, s, w)
        g = start
        if len(set(season[past].tolist())) >= 2:           # at least one full season behind this week
            def loss(q):
                return float(np.mean([err[q][past & (season == t)].mean() for t in sorted(set(season[past].tolist()))]))
            best = min(preds, key=lambda q: (round(loss(q), 9), abs(q - start)))
            g = best
        out[te] = preds[g][te]
        picks.append((s, w, g))
    return out, picks


def bucket_of(age):
    b = np.full(len(age), -1)
    for i, (_, lo, hi) in enumerate(BUCKETS):
        b[(age >= lo) & (age <= hi)] = i
    return b


def learned_weights(y, season, week, p0, p1, age, has, grid=None, min_rows=MIN_ROWS):
    """The continuous alternative, free form: the number is p0 + lam[bucket of scrape age] x (p1 - p0), each
    bucket's lam on a grid, refitted each week on the earlier walk-forward rows of that bucket (mean absolute
    error); a bucket under `min_rows` earlier rows keeps today's rule (1 at 1-3 days, 0 older).
    Returns (number, {bucket: [lam by week]})."""
    grid = np.round(np.arange(0.0, 1.0001, 0.1), 2) if grid is None else grid
    b = bucket_of(age)
    d = np.where(has, np.nan_to_num(p1) - p0, 0.0)
    default = [1.0, 1.0, 0.0, 0.0]
    out = p0.copy()
    track = {n: [] for n, _, _ in BUCKETS}
    for s, w in weeks_of(season, week):
        te = (season == s) & (week == w)
        past = before(season, week, s, w) & has
        for i, (n, _, _) in enumerate(BUCKETS):
            k = past & (b == i)
            lam = default[i]
            if k.sum() >= min_rows:
                lam = float(min(grid, key=lambda v: (round(float(np.abs(y[k] - np.maximum(p0[k] + v * d[k], 0.0)).mean()), 9),
                                                     abs(v - default[i]))))
            track[n].append(lam)
            m = te & has & (b == i)
            out[m] = np.maximum(p0[m] + lam * d[m], 0.0)
    return out, track


def decay_weights(y, season, week, p0, p1, age, has, taus=(0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 1e9)):
    """The continuous alternative, one parameter: lam(age) = exp(-max(age - 2, 0) / tau), tau refitted each week on
    every earlier walk-forward row with a scrape (tau 0: a 2-day gate; tau huge: no gate). A 3-day gate is not in
    this family, so it starts from tau 0 until a full season is behind the week. Returns (number, [tau by week])."""
    d = np.where(has, np.nan_to_num(p1) - p0, 0.0)
    ex = np.maximum(np.nan_to_num(age, nan=99.0) - 2.0, 0.0)

    def lam(t):
        return np.where(ex == 0, 1.0, 0.0) if t == 0 else np.exp(-ex / t)
    preds = {t: np.maximum(p0 + lam(t) * d, 0.0) for t in taus}
    out = np.full(len(y), np.nan)
    track = []
    for s, w in weeks_of(season, week):
        te = (season == s) & (week == w)
        past = before(season, week, s, w) & has
        t = taus[0]
        if len(set(season[past].tolist())) >= 2:
            t = min(taus, key=lambda q: round(float(np.abs(y[past] - preds[q][past]).mean()), 9))
        out[te] = preds[t][te]
        track.append((s, w, t))
    return out, track


def player_seasons(pid, season, week, y, today, variant):
    """own_views.player_season_view on (today, variant): the decile player-seasons' late-season residual."""
    import own_views as OV
    items = [{"key": p, "season": int(s), "week": int(w), "actual": float(a), "today": float(t), "variant": float(v)}
             for p, s, w, a, t, v in zip(pid, season, week, y, today, variant) if not (np.isnan(t) or np.isnan(v))]
    return OV.player_season_view(items, "today", "variant")


def ps_line(name, v):
    o, u = v["over"], v["under"]
    f = lambda d: (f"{d['today']['late_abs']} -> {d['variant']['late_abs']} (gain {d['late_gain']:+.3f}, "
                   f"z {d['late_z'] if d['late_z'] is not None else 'n/a'}; halves in {d['today']['halves_median']} -> "
                   f"{d['variant']['halves_median']} games)")
    return f"| {name} | {v['player_seasons']} | {f(o)} | {f(u)} |"


PS_HEAD = ("| Variant | Player-seasons | Over-performers: late residual, today -> variant | Under-performers |\n"
           "|---|---|---|---|")
