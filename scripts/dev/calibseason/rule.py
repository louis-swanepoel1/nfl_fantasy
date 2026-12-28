"""The registered selection rule R for the calib-season derivation (standard library only).

reports/registry/calib_season_20261227.jsonl, ideas base_calib and side_fit_season_share:

  R(S): the pooled loss curve over the seasons S (seasons at equal weight).
    - plateau = the grid values whose loss is within 1 SE of the best (the SE of the paired difference to the best);
    - the whole grid in the plateau: INERT, today's value stands;
    - half the grid or more in the plateau: FLAT, the pick is the plateau centre (the median of the plateau's grid
      values; with an even count, the middle value nearer the best, the lower one on a tie);
    - otherwise the pick is the value with the lowest loss.
  A pick at a grid edge is not an answer: the grid is extended one step past it (at most twice).
  Nested path: season Y is scored at R(scored seasons before Y); the first scored season at today's value.

Not read by any build."""
from __future__ import annotations

TOL_SE = 1.0          # "within 1 SE of the best"
FLAT_SHARE = 0.5      # "half the grid or more"
MAX_EXTEND = 2        # "at most twice"


def pooled_curve(loss_by_season: dict, seasons) -> dict:
    """{value: mean over `seasons` of loss_by_season[season][value]} (each season the same weight). A value
    missing in any of the seasons is left out."""
    seasons = list(seasons)
    if not seasons:
        return {}
    vals = [v for v in loss_by_season[seasons[0]] if all(v in loss_by_season[s] for s in seasons)]
    return {v: sum(loss_by_season[s][v] for s in seasons) / len(seasons) for v in vals}


def best_of(grid, curve):
    """The grid value with the lowest loss (the earlier grid value on an exact tie)."""
    return min(grid, key=lambda v: (curve[v], grid.index(v)))


def plateau(grid, curve, se_to_best) -> list:
    """Grid values within TOL_SE standard errors of the best. se_to_best(best, v) -> the SE of the paired
    difference between v and the best (None or 0: only an exactly equal loss is within)."""
    b = best_of(grid, curve)
    out = []
    for v in grid:
        gap = curve[v] - curve[b]
        se = 0.0 if v == b else (se_to_best(b, v) or 0.0)
        if gap <= TOL_SE * se or gap <= 0:
            out.append(v)
    return out


def centre(values, best, grid):
    """The median of `values` in grid order; an even count takes the middle value nearer the best (lower on a tie)."""
    vs = sorted(values, key=grid.index)
    n = len(vs)
    if n % 2:
        return vs[n // 2]
    lo, hi = vs[n // 2 - 1], vs[n // 2]
    bi = grid.index(best)
    return lo if abs(grid.index(lo) - bi) <= abs(grid.index(hi) - bi) else hi


def pick(grid, curve, se_to_best, today):
    """R on one curve. Returns {"pick", "best", "plateau", "flat", "inert", "edge", "kind"}; kind is "inert"
    (pick = today), "plateau centre" or "lowest". edge: the pick is the first or last grid value (extend)."""
    grid = list(grid)
    b = best_of(grid, curve)
    pl = plateau(grid, curve, se_to_best)
    inert = len(pl) == len(grid)
    flat = len(pl) >= FLAT_SHARE * len(grid)
    if inert:
        p, kind = today, "inert"
    elif flat:
        p, kind = centre(pl, b, grid), "plateau centre"
    else:
        p, kind = b, "lowest"
    return {"pick": p, "best": b, "plateau": pl, "flat": bool(flat), "inert": bool(inert), "kind": kind,
            "edge": (not inert) and is_edge(grid, p)}


def is_edge(grid, value) -> bool:
    return len(grid) > 1 and value in (grid[0], grid[-1])


def extend(grid, value, step) -> list | None:
    """The grid with one more value past the edge `value` sits on (step(grid, "low" | "high") -> the new value, or
    None when there is nothing past it). None when value is not an edge or nothing can be added."""
    grid = list(grid)
    if not is_edge(grid, value):
        return None
    side = "low" if value == grid[0] else "high"
    new = step(grid, side)
    if new is None or new in grid:
        return None
    return [new] + grid if side == "low" else grid + [new]


def nested(seasons, grid, loss_by_season, se_for, today) -> dict:
    """{Y: {"value", "from"...}}: season Y at R(seasons before Y); the first scored season at today's value.
    se_for(S) -> se_to_best for the seasons S."""
    seasons = sorted(seasons)
    out = {}
    for i, y in enumerate(seasons):
        before = seasons[:i]
        if not before:
            out[y] = {"value": today, "kind": "first season: today's", "seasons": []}
            continue
        r = pick(grid, pooled_curve(loss_by_season, before), se_for(before), today)
        out[y] = {"value": r["pick"], "kind": r["kind"], "seasons": before, "best": r["best"],
                  "plateau": r["plateau"]}
    return out


def passes(*, adopt: bool, derived, today, edge: bool, inert: bool, fixed_gain, pick_right_z, guards: int = 0):
    """The registered pass rule for a cell. Returns (passed, [reasons it stands])."""
    why = []
    if inert:
        why.append("inert: the whole grid is within 1 SE of the best")
    if derived == today:
        why.append("the derived value is today's")
    if edge:
        why.append("the derived value is a grid edge after the allowed extensions")
    if not adopt:
        why.append("the nested path does not pass the sound path")
    if guards > 1:
        why.append(f"{guards} seasons clearly worse")
    if fixed_gain is None or fixed_gain < 0:
        why.append("the derived value held for every season is worse than today's")
    if pick_right_z is not None and pick_right_z < -1.0:
        why.append(f"close-pair pick-right worse (z {pick_right_z:.2f})")
    return (not why), why
