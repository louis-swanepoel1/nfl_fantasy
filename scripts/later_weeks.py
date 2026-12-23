"""RB/WR/TE later weeks: players[].ros.weekly beyond next week (stdlib only).

Tested rolling origin over 2021-26 (scripts/research_later_weeks.py, reports/research_later_weeks.md):
from every origin week, weeks +2 .. +5 of every RB/WR/TE, graded on the points he scored in the
weeks he played for the same team.

- The live method (model.Ctx.skill_ros x matrix.scale: the volume model's week x the matrix's view of
  him this week over the volume model's, bounded 0.5-1.5) was the worst of the methods tried that use
  our own model. The volume model's week-to-week moves (estimated lines, the opponent's last five
  games) made later weeks LESS accurate than holding the level flat.
- A later week's game is barely known: books post lines a week ahead, so weeks after next run on
  lines estimated from each side's scoring. What helps is next week's value (our own model on next
  week's real lines, the board's wk+1) averaged with our own model on a neutral game.

    later week = NEXT_WEIGHT x next week's value + (1 - NEXT_WEIGHT) x a neutral game's value

  2021-26, weeks +2 .. +5 (59,606 graded rows): +0.91% of MAE against the live method (z 6.3, better in
  all six seasons, 2026 +0.29%); RB +1.47% (2026 -0.85%, z -1.0: the one soft spot), WR +0.59%, TE +0.70%;
  +0.29% (z 6.1) over holding next week's value flat. Adding our model on week w's estimated lines
  ("tri") gained +0.06% (z 1.8) and a fitted stack with his season average +0.29% (z 3.5): both under
  the 0.5% floor, so later weeks are held flat (byes stay empty). Next-week weights 0.25 / 0.75: -0.02% /
  -0.09%.

A neutral game: no lines (spread 0, total 44, implied 22 points), an average opponent (points allowed
to the position 1.0), and everything that's built from the team's implied points rescaled to 22.
Everything else in the row is kept, including this week's volume-model value (`vol`), weather and rest.
Run on this week's row (what's known now), it is the player without this week's game.
"""
from __future__ import annotations

import math

POSITIONS = ("RB", "WR", "TE")
NEXT_WEIGHT = 0.5            # next week's value vs a neutral game's (tested 0.25 / 0.5 / 0.75)
# The derived weights (reports/derive_next_weight.md, 23 Dec 2026; reports/derivation_protocol.md), behind a switch,
# OFF: a switch changes only on the owner's word. One weight is flat around 0.5 (pooled optimum 0.50, plateau
# 0.30-0.60 on a 0.05 grid, 60,517 graded weeks 2021-26), but the TE cell differs from the pooled optimum by more
# than 2 SE (optimum 0.0, z -4.4): a TE's next-week game says little about his later weeks. By the protocol's cell
# rule TE takes its own plateau centre and RB/WR share the centre of the rows left. Walk-forward against 0.5:
# +0.00% of MAE (z 0.3), 2026 z +1.8, starters z +0.5 (sound path). Measured on own_model's values, not the Blend's.
DERIVED_NEXT = False
DERIVED_WEIGHTS = {"RB": 0.625, "WR": 0.625, "TE": 0.10}
NEUTRAL_IMPLIED = 22.0       # 44 / 2: no spread, the league's usual total
NEUTRAL_TOTAL = 44.0
# own_model / matrix inputs built as (something) x the team's implied points (matrix.week_rows,
# own_model.add_fields): rescaled to the neutral game's implied points.
IMP_SCALED = ("opp_x_imp", "om_xpts_imp", "om_xpts_imp_c", "om_xpts_imp_q", "om_xpts_imp_cq", "om_opp_x_imp")


def _num(v) -> float | None:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) else x


def neutral_row(row: dict) -> dict:
    """The factor row with a neutral game in place of this week's (a copy; the row is unchanged).
    Matrix rows store `total` as total - 44 and `li` as log(implied / that week's average implied)."""
    r = dict(row)
    imp0 = _num(row.get("implied"))
    li0 = _num(row.get("li"))
    week_avg = imp0 / math.exp(li0) if imp0 is not None and imp0 >= 5 and li0 is not None else NEUTRAL_IMPLIED
    r.update(implied=NEUTRAL_IMPLIED, opp_implied=NEUTRAL_TOTAL - NEUTRAL_IMPLIED, spread=0.0,
             total=0.0, li=math.log(NEUTRAL_IMPLIED / week_avg), opp_allowed=1.0)
    snap4 = _num(row.get("snap4"))
    if snap4 is not None:
        r["snap_x_imp"] = snap4 * NEUTRAL_IMPLIED
    for n in IMP_SCALED:
        v = _num(row.get(n))
        if v is not None:
            r[n] = v * NEUTRAL_IMPLIED / imp0 if imp0 else v
    return r


def next_weight(pos: str | None = None) -> float:
    """Next week's share of a later week: NEXT_WEIGHT, or with DERIVED_NEXT on his position's derived weight
    (a position without one, or no position given, keeps NEXT_WEIGHT)."""
    return DERIVED_WEIGHTS.get(pos, NEXT_WEIGHT) if DERIVED_NEXT else NEXT_WEIGHT


def later_value(next_v: float | None, neutral_v: float | None, level_v: float | None = None,
                pos: str | None = None) -> float | None:
    """One later week's value. next_v: our model on next week's game (None on his bye or a fast build:
    this week's level stands in). neutral_v: our model on this week's row with a neutral game. pos: his
    position, read only by the derived weights (next_weight)."""
    base = next_v if next_v is not None else level_v
    if base is None:
        return neutral_v
    if neutral_v is None:
        return base
    w = next_weight(pos)
    return w * base + (1.0 - w) * neutral_v


def weekly(current: dict, week: int, next_v: float | None, neutral_v: float | None,
           level_v: float | None = None, pos: str | None = None) -> dict:
    """players[].ros.weekly with the later weeks replaced. current: {week: value, None on a bye} from
    the board (weeks `week` .. 17; keys may be str after JSON). This week and next keep their values
    (next week is our model run on that game); every week after next gets later_value, rounded to 0.1;
    byes stay None. Without any value to use, the board's weeks are returned unchanged."""
    v = later_value(next_v, neutral_v, level_v, pos)
    out = {}
    for w, x in current.items():
        wi = int(w)
        if x is None or v is None or wi <= week + 1:
            out[w] = x
        else:
            out[w] = round(v, 1)
    return out
