"""The evaluation protocol: rolling origin over every season (stdlib only).

Every rule that decides what the board uses lives here, so there is one place
to read or change it.

Rolling origin
    Every season Y from FIRST_SCORED (2021) to the current one is predicted
    walk-forward: each week from a model fitted only on earlier weeks. Anything
    chosen for Y (factors, design) is chosen ONLY on seasons before Y
    (`selection_seasons`). The current season is scored the same way, untouched
    by its own selection. 2020 is a warm-up: walked forward it has no earlier
    season to learn from, unlike every live board, so it is used only to select
    for 2021, when nothing else exists.

Selection (`choose`)
    Among the candidates, the one with the lowest error pooled over the
    selection seasons (each season equal weight: POOLING; the data-policy
    weights were tested too, reports/protocol.md), that is NOT beaten in a
    majority of those seasons. "Beaten" in a season means another candidate is
    more accurate there by more than TIE_SE standard errors (paired, clustered
    by team-game). If every candidate is beaten in a majority, the lowest pooled
    error wins.

Adoption (`adopt`): any change to what the board uses (a factor, a design, a
    role rule, a challenger) must, scored rolling-origin over ADOPT_SEASONS:
      1. win pooled by more than SE_BAR standard errors and by MIN_PCT of the error,
      2. win or tie (within TIE_SE) in at least MIN_SEASONS of those seasons,
      3. not be worse on the current season (mean gain >= 0).

The owner's rule: a design that is only Sleeper's number (raw_sleeper,
sleeper) is scored as the benchmark but never chosen (SLEEPER_ONLY).
"""
from __future__ import annotations

import math

FIRST_SEASON = 2020
FIRST_SCORED = 2021
CURRENT = 2026
WARMUP = 2020
ADOPT_SEASONS = tuple(range(FIRST_SCORED, CURRENT + 1))   # 2021-2026

SE_BAR = 2.0         # pooled gain must exceed this many standard errors
MIN_PCT = 0.005      # ... and 0.5% of the error
TIE_SE = 1.0         # within this many SE of zero counts as a tie
MIN_SEASONS = 4      # wins or ties in at least 4 of the 6 seasons
POOLING = "equal"    # "equal" (each season the same weight) or "policy" (each past season 0.7 of the next)
POLICY_DECAY = 0.7

SLEEPER_ONLY = {"raw_sleeper", "sleeper"}
TOL = 0.002          # factor selection: dropping a factor must cost >= this many points of MAE


def selection_seasons(Y: int, available=None) -> list[int]:
    """Seasons whose results may choose anything for season Y: every scored
    season before Y (2021 on), or the 2020 warm-up when there is none."""
    avail = set(available) if available is not None else set(range(FIRST_SEASON, CURRENT + 1))
    sel = [s for s in range(FIRST_SCORED, Y) if s in avail]
    if not sel and WARMUP < Y and WARMUP in avail:
        sel = [WARMUP]
    return sel


def season_weights(seasons, Y: int | None = None, pooling: str | None = None) -> dict[int, float]:
    """Weights that sum to 1. "equal": every season the same. "policy": the
    data policy's past-season decay, each season 0.7 of the one after it."""
    seasons = list(seasons)
    if not seasons:
        return {}
    pooling = pooling or POOLING
    if pooling == "equal":
        return {s: 1.0 / len(seasons) for s in seasons}
    top = (Y - 1) if Y is not None else max(seasons)
    raw = {s: POLICY_DECAY ** (top - s) for s in seasons}
    tot = sum(raw.values())
    return {s: v / tot for s, v in raw.items()}


def pooled(per_season: dict, weights: dict | None = None) -> dict:
    """Pool per-season paired comparisons ({season: {gain, se, mae_a, mae_b, n}};
    gain + = B better). Seasons share no team-games, so they are independent:
    gain = sum w*g, se = sqrt(sum w^2 se^2)."""
    rows = {s: d for s, d in per_season.items() if d and d.get("n")}
    if weights is None:
        weights = season_weights(rows)
    rows = {s: d for s, d in rows.items() if weights.get(s)}
    if not rows:
        return {"gain": 0.0, "se": None, "z": None, "pct": None, "mae_a": None, "mae_b": None, "n": 0, "seasons": 0}
    tw = sum(weights[s] for s in rows)
    w = {s: weights[s] / tw for s in rows}
    gain = sum(w[s] * d["gain"] for s, d in rows.items())
    mae_a = sum(w[s] * d["mae_a"] for s, d in rows.items())
    mae_b = sum(w[s] * d["mae_b"] for s, d in rows.items())
    if any(d.get("se") is None for d in rows.values()):
        se = None
    else:
        se = math.sqrt(sum((w[s] * d["se"]) ** 2 for s, d in rows.items()))
    if se is None:
        z = None
    elif se == 0:
        z = 0.0 if gain == 0 else None
    else:
        z = gain / se
    return {"gain": round(gain, 4), "se": None if se is None else round(se, 4),
            "z": None if z is None else round(z, 2), "pct": round(gain / mae_a, 4) if mae_a else None,
            "mae_a": round(mae_a, 4), "mae_b": round(mae_b, 4), "n": sum(d["n"] for d in rows.values()),
            "seasons": len(rows)}


def _z(d: dict | None) -> float | None:
    if not d or not d.get("n"):
        return None
    if d.get("z") is not None:
        return d["z"]
    if d.get("se") == 0:
        return 0.0 if d.get("gain") == 0 else None
    return None


def wins_or_ties(d: dict | None) -> bool:
    """B is better in this season, or within TIE_SE standard errors of A."""
    z = _z(d)
    return z is not None and z >= -TIE_SE


def adopt(per_season: dict, current: int = CURRENT, seasons=ADOPT_SEASONS, pooling: str | None = None) -> dict:
    """The adoption rule for any change (B replaces A). `per_season` maps each
    season to a paired comparison of A and B on identical rows (gain + = B better).
    Returns {"adopt": bool, "reasons": [...], "pooled": {...}, "wins_or_ties": k, ...}."""
    have = {s: per_season.get(s) for s in seasons if per_season.get(s) and per_season[s].get("n")}
    weights = season_weights(have, current + 1, pooling)
    p = pooled(have, weights)
    reasons = []
    if p["z"] is None or p["z"] <= SE_BAR:
        reasons.append(f"pooled gain not above {SE_BAR:g} SE (z {p['z']})")
    if p["pct"] is None or p["pct"] < MIN_PCT:
        reasons.append(f"pooled gain under {100 * MIN_PCT:g}% of the error ({None if p['pct'] is None else round(100 * p['pct'], 2)}%)")
    k = sum(1 for s in have if wins_or_ties(have[s]))
    need = MIN_SEASONS if len(seasons) >= MIN_SEASONS else len(seasons)
    if k < need:
        reasons.append(f"wins or ties in {k} of {len(seasons)} seasons (needs {need})")
    cur = per_season.get(current)
    if not cur or not cur.get("n"):
        reasons.append(f"no {current} rows")
    elif cur["gain"] < 0:
        reasons.append(f"worse on {current} ({cur['gain']:+.4f})")
    return {"adopt": not reasons, "reasons": reasons, "pooled": p, "wins_or_ties": k,
            "seasons": {s: {"gain": d["gain"], "se": d.get("se"), "z": _z(d), "pct": d.get("pct"), "n": d["n"]}
                        for s, d in sorted(have.items())}}


def choose(mae: dict, beats: dict, seasons, candidates, Y: int | None = None, pooling: str | None = None) -> dict:
    """The selection rule.
    mae[design][season] = mean absolute error on that season's common rows;
    beats[(a, b)][season] = paired comparison of a and b (gain + = b better).
    Only `candidates` can be chosen (never a Sleeper-only design)."""
    seasons = [s for s in seasons if all(mae.get(d, {}).get(s) is not None for d in candidates)]
    cands = [d for d in candidates if d not in SLEEPER_ONLY]
    if not seasons or not cands:
        return {"choice": cands[0] if cands else None, "pooled": {}, "beaten": {}, "seasons": seasons}
    w = season_weights(seasons, Y, pooling)
    pool = {d: sum(w[s] * mae[d][s] for s in seasons) for d in cands}
    beaten = {}
    for d in cands:
        k = 0
        for s in seasons:
            if any((_z(beats.get((d, c), {}).get(s)) or 0) > TIE_SE for c in cands if c != d):
                k += 1
        beaten[d] = k
    order = sorted(cands, key=lambda d: (pool[d], cands.index(d)))
    ok = [d for d in order if beaten[d] <= len(seasons) / 2]
    pick = ok[0] if ok else order[0]
    return {"choice": pick, "pooled": {d: round(v, 4) for d, v in pool.items()}, "beaten": beaten,
            "seasons": seasons, "weights": {s: round(v, 3) for s, v in w.items()},
            "fallback": not ok}


def keep_factor(helps_by_season: dict, seasons, Y: int | None = None, pooling: str | None = None) -> dict:
    """Factor selection for season Y: keep a factor when dropping it costs at least
    TOL points of MAE pooled over the selection seasons, and dropping it doesn't
    help in a majority of them."""
    seasons = [s for s in seasons if helps_by_season.get(s) is not None]
    if not seasons:
        return {"keep": False, "helps_by": None, "seasons_hurt": 0, "seasons": []}
    w = season_weights(seasons, Y, pooling)
    h = sum(w[s] * helps_by_season[s] for s in seasons)
    hurt = sum(1 for s in seasons if helps_by_season[s] < 0)
    return {"keep": h >= TOL and hurt <= len(seasons) / 2, "helps_by": round(h, 4), "seasons_hurt": hurt,
            "seasons": seasons}
