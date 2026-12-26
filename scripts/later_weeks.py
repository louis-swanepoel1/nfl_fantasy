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

from weekkeys import wk_get

POSITIONS = ("RB", "WR", "TE")
NEXT_WEIGHT = 0.5            # next week's value vs a neutral game's (tested 0.25 / 0.5 / 0.75)
# The derived weights (reports/derive_next_weight.md, 23 Dec 2026; reports/derivation_protocol.md), behind a switch,
# OFF: a switch changes only on the owner's word. One weight is flat around 0.5 (pooled optimum 0.50, plateau
# 0.30-0.60 on a 0.05 grid, 60,517 graded weeks 2021-26), but the TE cell differs from the pooled optimum by more
# than 2 SE (optimum 0.0, z -4.4): a TE's next-week game says little about his later weeks. By the protocol's cell
# rule TE takes its own plateau centre and RB/WR share the centre of the rows left. Walk-forward against 0.5:
# +0.00% of MAE (z 0.3), 2026 z +1.8, starters z +0.5 (sound path). Measured on own_model's values, not the Blend's.
# RE-CHECKED ON THE BLEND, 23 Dec 2026 (reports/later_weeks_blend_recheck.md): DOES NOT HOLD. On the Blend's point-in-time
# next-week and neutral numbers (what the board serves at RB/WR/TE) these weights score -0.02% (z -1.1), starters
# z -1.3, and the TE cell is gone (TE optimum 0.40, 0.4 SE from the pooled 0.45; plateau 0.40-0.55). The rule re-run
# there splits no position and returns 0.475 for all three: NEXT_WEIGHT 0.5 is the Blend's answer. Leave this OFF.
DERIVED_NEXT = False
DERIVED_WEIGHTS = {"RB": 0.625, "WR": 0.625, "TE": 0.10}
# The rest-of-season stack (reports/derive_ros_stack.md, 23 Dec 2026), behind a switch, OFF: a switch changes only on
# the owner's word. On the MEAN basis (the board's sums: ros.weekly, value, drop cost, waivers, trades) a later week
# = a x next week + b x neutral game + c x his season average (league-scoring points a game in the games he played
# before this week; byes and missed games left out; under STACK_MIN_GAMES games this week's level stands in).
# Weights: the registered rule (plateau value on the rest-of-season sum's MAE, 21,752 player-origins 2021-26, mean
# basis), rounded to 0.005. Walk-forward against 0.5 / 0.5: ROS sum +0.21% (z 1.4), 6 of 6 seasons won or tied, 2026
# z 0.0, starters z -0.5 (sound path; expected realised about +0.03%); pick-right on close pairs +0.7 points (z 2.6).
# Mean basis only: on the served median the season average (a mean) mostly lifts the level, and weekly MAE for
# starters fell (z -1.3), so model.skill_ros_live passes it for basis "mean" and never for "median". While this is
# on, a stacked week doesn't read DERIVED_NEXT's weights (the stack carries its own next : neutral split).
# RE-CHECKED ON THE BLEND, 23 Dec 2026 (reports/later_weeks_blend_recheck.md): DOES NOT HOLD. On the Blend's mean these
# weights score +0.13% on the ROS sum (z 1.0) but starters lose 0.46% (z -1.7): it fails the starters bar. Re-fitted
# there (0.255 / 0.65 / 0.095 in sample) it fails the same bar (walk-forward starters z -1.6); starters and TEs want no
# season average at all (c = 0.0, interaction z -3.6 and -2.3). Leave this OFF.
DERIVED_STACK = False
STACK_WEIGHTS = (0.335, 0.515, 0.15)       # next week, neutral game, season average
STACK_MIN_GAMES = 2
# The Base share (reports/later_weeks_base_avg.md, 24 Dec 2026), behind a switch, OFF: a switch changes only on the
# owner's word. A week after next = (1 - b) x today's later value + b x own_model's (the Base's) number for that
# week's own game (matrix.live on that week: its estimated line, opponent and volume as known today;
# model.base_later_values). b per position = the registered rule's 2021-26 plateau centre on the Blend frame (55,658
# graded weeks; RB plateau 0.35-0.55, WR 0.25-0.40, TE 0.10-0.35). Walk-forward against today's value: weekly MAE
# +0.30% (z 4.9; 2026 -0.01%, z -0.1; starters +0.21%, z 1.9), ROS sum +0.83% (z 5.6; starters +1.16%, z 4.0),
# pick-right on close pairs +2.2 points (z 5.6). It is model averaging, not the later game: the same share of
# own_model's own next-week/neutral mix scores +0.27% (z 4.5), and the game alone +0.03% (z 1.5). The same averaging
# on THIS week's served number does nothing (-0.02%, z -1.7): this week already carries its Base share
# (blend_model.R1_DERIVED), later weeks carry none. Measured on the median basis only, so BASE_BASES holds only that
# (the mean basis, the sums, needs its own frame first). A week without a Base number (his bye, no row, a fast build
# with no full build's copy) keeps today's value. Costs a matrix.live pass per week after next on every full build.
DERIVED_BASE = False
BASE_SHARE = {"RB": 0.45, "WR": 0.325, "TE": 0.225}
BASE_BASES = ("median",)
# The cheap Base share (reports/later_weeks_base_cheap.md, 24 Dec 2026), behind a switch, OFF: a switch changes only
# on the owner's word. A week after next = (1 - b) x today's later value + b x own_model's (the Base's) OWN later
# value on the same basis, 0.5 x its next week + 0.5 x its neutral game: both are on every build before the blend
# (matrix.live's this-week entries carry the neutral game, next_week_values the next week; a fast build reads the
# same copies), so nothing extra runs. b per position and basis = the registered rule's 2021-26 plateau centre
# (55,658 graded weeks, 20,228 player-origins): the median basis on weekly MAE (plateaus RB 0.35-0.55, WR 0.30-0.40,
# TE 0.05-0.25), the mean basis on the rest-of-season sum's MAE (RB 0.45-0.75, WR 0.40-0.60, TE 0.00-0.45). Nested
# walk-forward against today's value: median weekly +0.27% (z 4.5; 2026 -0.06%, z -0.3; starters +0.17%, z 1.6),
# its ROS sum +0.73% (z 5.0); mean ROS sum +0.80% (z 4.1; 2026 -0.14%, z -0.3; starters +0.37%, z 1.1), its weekly
# +0.45% (z 5.9); pick-right on close pairs +2.1 points on both (z 5.2, 5.3). Sound path on both. A flat 0.30 at
# RB/WR and none at TE (R1's share of this week's row) scores the same or better with nothing fitted (median
# +0.32%, mean +0.88%): later weeks lack the Base share this week already has. When this is on, DERIVED_BASE's
# per-week share is not added on top (one Base share, never two). Without a Base number the week keeps today's value.
DERIVED_BASE_CHEAP = False
CHEAP_SHARE = {"median": {"RB": 0.45, "WR": 0.35, "TE": 0.15},
               "mean": {"RB": 0.60, "WR": 0.50, "TE": 0.225}}
# R1's flat Base share, RB and WR, mean and median bases: ON by the owner's word, 24 Dec 2026 on the mean basis ("RB
# and WR for 2027 (Recommended)", which replaced the same day's "WR-only on for 2027"; reports/later_weeks_r1_flat.md,
# "Round 2 of the switch-on: RB and WR, 24 Dec 2026"), and on the median basis 26 Dec 2026 (25 Dec "Apply to median
# too"; 26 Dec "Today's method + lean + 2 tests (Recommended)"; reports/later_median.md); a switch changes only on the
# owner's word. What it does: an RB's or a WR's week after next (and every week after it), on the mean basis (the
# sums: value, drop cost, waivers, trades) and on the median basis (the shown weeks), is 0.70 x today's Blend later
# value + 0.30 x own_model's own later value on the same basis (base_own_value: 0.5 its next week + 0.5 its neutral
# game). TE, QB, K and DEF are unchanged on both bases, and this week and next week never move. Without an own_model number the week keeps today's value. The mechanism is the
# cheap Base share's (base_own_value, with_cheap_base) with nothing fitted: b = 0.30, R1's derived share of THIS
# week's row (blend_model.R1_DERIVED["lean"][pos]["base"], pinned by tests/test_r1_flat.py).
# Evidence, round 1's rows, every season 2021-26 (55,658 graded weeks, 20,228 player-origins;
# reports/later_weeks_r1_flat_wr.json "round1_rbwr_rerun", mean leg): the rest-of-season sum's MAE 9.424 -> 9.336,
# +0.88% pooled (z 6.98; 2-SE path), better in 6 of 6 seasons (2021 +0.95%, 2022 +1.14%, 2023 +1.32%, 2024 +0.93%,
# 2025 +0.75%, 2026 +0.17%); pick-right on close pairs +2.50 points (z 6.3; RB pairs +2.41, WR +3.02).
# Median basis, the registered primary median_flat_030_rbwr (reports/later_median.md, same rows): weekly MAE
# 4.780 -> 4.763, +0.32% (z 6.0; small-win path, 6 of 6 seasons won or tied; 2026 +0.05%, z 0.4); pick-right on close
# pairs +2.29 points (z 5.6); RB 2026 cell z -1.64 (above protocol.season_check's -2 cut, so it no longer blocks), WR
# lowest season z 1.28; its ROS sum +0.84% (z 6.2). The future-same-model frame's lean_only_held: +0.27% (z 6.2),
# close calls +1.20 points (z 7.0).
# Honesty: every figure was seen before the switch-on (round 1's rows, reports/later_weeks_r1_flat.md; the median leg
# 24-26 Dec), so the only fresh evidence is weeks graded after switch-on. 2026 has no week after next left (Week 16
# on), so the median basis first touches builds from Week 1 of 2027.
# On its bases it takes precedence over the other two Base switches: a week here takes R1_FLAT_SHARE once, never
# CHEAP_SHARE's table or DERIVED_BASE's per-week share as well (one Base share, never two). A basis not in
# R1_FLAT_BASES keeps what the other switches say.
DERIVED_R1_FLAT = True
R1_FLAT_SHARE = {"RB": 0.30, "WR": 0.30}
R1_FLAT_BASES = ("mean", "median")
# The positions R1's flat share reaches while DERIVED_R1_FLAT is on: ("RB", "WR"), the owner's setting (24 Dec 2026,
# round 2 of the switch-on; it was ("WR",) earlier that day). Read only while the switch is on. On a basis in
# R1_FLAT_BASES a position outside this set (TE) gets no flat share, and neither CHEAP_SHARE's table nor
# DERIVED_BASE's per-week share on that basis (one Base share, never two): its later weeks keep today's value there.
R1_FLAT_POS = ("RB", "WR")
CHEAP_NEXT = 0.5             # the Base's own later value as it was measured: 0.5 next week + 0.5 neutral game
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


def base_share(pos: str | None = None, basis: str = "median") -> float:
    """The Base's share of a week after next: 0 while DERIVED_BASE is off, for a position without a derived share
    and for a basis the share was not measured on (BASE_BASES)."""
    if not DERIVED_BASE or basis not in BASE_BASES:
        return 0.0
    return float(BASE_SHARE.get(pos, 0.0))


def with_base(value: float | None, base_v, pos: str | None = None, basis: str = "median") -> float | None:
    """One later week with the Base share: (1 - b) x value + b x base_v (own_model on that week's own game).
    Off, no share, or no Base number for the week: `value`, untouched."""
    b = base_share(pos, basis)
    x = _num(base_v)
    if value is None or x is None or not b:
        return value
    return (1.0 - b) * value + b * x


def r1_flat(basis: str = "median") -> bool:
    """True when R1's flat share decides this basis's Base share (DERIVED_R1_FLAT on and basis in R1_FLAT_BASES)."""
    return bool(DERIVED_R1_FLAT) and basis in R1_FLAT_BASES


def base_own_wanted() -> bool:
    """Whether a build keeps and reads own_model's own later numbers (base_own_value's inputs): a switch that uses
    them is on (DERIVED_BASE_CHEAP or DERIVED_R1_FLAT). Both off: nothing is kept or read."""
    return bool(DERIVED_BASE_CHEAP) or bool(DERIVED_R1_FLAT)


def cheap_share(pos: str | None = None, basis: str = "median") -> float:
    """The cheap Base share of a week after next: with DERIVED_R1_FLAT on and a basis in R1_FLAT_BASES, R1's flat
    share (R1_FLAT_SHARE) for a position in R1_FLAT_POS, 0 for any other (TE), whatever
    DERIVED_BASE_CHEAP says; else 0 while DERIVED_BASE_CHEAP is off and for a position or basis without a derived
    share. R1_FLAT_POS is never read while DERIVED_R1_FLAT is off."""
    if r1_flat(basis):
        return float(R1_FLAT_SHARE.get(pos, 0.0)) if pos in R1_FLAT_POS else 0.0
    if not DERIVED_BASE_CHEAP:
        return 0.0
    return float((CHEAP_SHARE.get(basis) or {}).get(pos, 0.0))


def base_own_value(next_v, neutral_v, level_v=None) -> float | None:
    """own_model's own later value, as the share was measured: CHEAP_NEXT x its next week (its level on his bye or
    without a next-week number) + the rest x its neutral game. None without a neutral game or without either of the
    other two: the week then keeps today's value. Never reads the other later-weeks switches."""
    n, u, lv = _num(next_v), _num(neutral_v), _num(level_v)
    first = n if n is not None else lv
    if first is None or u is None:
        return None
    return CHEAP_NEXT * first + (1.0 - CHEAP_NEXT) * u


def with_cheap_base(value: float | None, base_own, pos: str | None = None, basis: str = "median") -> float | None:
    """One later week with the cheap Base share: (1 - b) x value + b x base_own (base_own_value). Off, no share,
    or no Base number: `value`, untouched."""
    b = cheap_share(pos, basis)
    x = _num(base_own)
    if value is None or x is None or not b:
        return value
    return (1.0 - b) * value + b * x


def stack_member(points, level_v: float | None = None) -> float | None:
    """The stack's third member, or None while DERIVED_STACK is off (later_value then ignores it). points: his
    league-scoring points in each game he played this season before this week (a bye or a missed game is not in the
    list: neither a zero nor a game). Their mean with STACK_MIN_GAMES or more; under that, this week's level."""
    if not DERIVED_STACK:
        return None
    pts = [float(x) for x in (points or ()) if _num(x) is not None]
    if len(pts) >= STACK_MIN_GAMES:
        return sum(pts) / len(pts)
    return level_v


def later_value(next_v: float | None, neutral_v: float | None, level_v: float | None = None,
                pos: str | None = None, season_avg: float | None = None) -> float | None:
    """One later week's value. next_v: our model on next week's game (None on his bye or a fast build:
    this week's level stands in). neutral_v: our model on this week's row with a neutral game. pos: his
    position, read only by the derived weights (next_weight). season_avg: stack_member's value, read only
    with DERIVED_STACK on and both other members present (mean basis only: see STACK_WEIGHTS)."""
    base = next_v if next_v is not None else level_v
    if base is None:
        return neutral_v
    if neutral_v is None:
        return base
    if DERIVED_STACK and season_avg is not None:
        a, b, c = STACK_WEIGHTS
        return a * base + b * neutral_v + c * season_avg
    w = next_weight(pos)
    return w * base + (1.0 - w) * neutral_v


def weekly(current: dict, week: int, next_v: float | None, neutral_v: float | None,
           level_v: float | None = None, pos: str | None = None, season_avg: float | None = None,
           base_weeks: dict | None = None, basis: str = "median", base_own: float | None = None) -> dict:
    """players[].ros.weekly with the later weeks replaced. current: {week: value, None on a bye} from
    the board (weeks `week` .. 17; keys may be str after JSON). This week and next keep their values
    (next week is our model run on that game); every week after next gets later_value, rounded to 0.1;
    byes stay None. Without any value to use, the board's weeks are returned unchanged. base_weeks: {week:
    own_model's number for that week's own game on `basis`}, read only with DERIVED_BASE on (with_base).
    base_own: own_model's own later value on `basis` (base_own_value), read only with DERIVED_BASE_CHEAP on
    (with_cheap_base), or with DERIVED_R1_FLAT on a basis in R1_FLAT_BASES (R1's flat share in its place, for a
    position in R1_FLAT_POS); a week that takes it doesn't take base_weeks' share as well, and a basis R1's flat share
    decides takes no base_weeks share at all (a position outside R1_FLAT_POS then keeps today's value there)."""
    v = later_value(next_v, neutral_v, level_v, pos, season_avg)
    cheap = v is not None and _num(base_own) is not None and cheap_share(pos, basis) > 0
    if cheap:
        v = with_cheap_base(v, base_own, pos, basis)
    share = not cheap and not r1_flat(basis) and bool(base_weeks) and base_share(pos, basis) > 0
    out = {}
    for w, x in current.items():
        wi = int(w)
        if x is None or v is None or wi <= week + 1:
            out[w] = x
        else:
            out[w] = round(with_base(v, wk_get(base_weeks, wi), pos, basis) if share else v, 1)
    return out
