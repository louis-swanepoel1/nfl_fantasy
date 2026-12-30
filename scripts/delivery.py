"""Delivery factor: the share of his published later-week number a player goes on to score
(stdlib only). WIRED (2 Dec 2026) in ONE place, waivers.priced_ros, beside the absence rule: every card's
later weeks (rostered or free agent) are counted at delivery(), the POOLED horizon factor, for QB, RB,
WR, TE and K. A DEF counts in full, and a card priced by an absence rule keeps its return curve (never
both). The position, state and returner cells below are kept for the record and NOT served: the
review showed they rank players worse (reports/research_delivery.md). cell() reads them for research.

The board prices a later week at what a player scores in a week he plays in his current role
(RB/WR/TE: next week our model on that game, weeks after (next week + a neutral game) / 2,
scripts/later_weeks.py; QB/K/DEF: the level). Every later week then counts in full, though he
misses games, loses the role or gets hurt. The factor is

    d(position, horizon, state) = points scored h weeks on (0 when he doesn't play) / points published

a ratio of sums, so it is a factor on the MEAN (the later weeks are means). Fitted as a small table
with shrinkage: state cell -> the position's horizon -> every position's horizon, each step with
PRIOR published points of weight on the parent.

States are point-in-time (known before this week's kickoff), in this order:
  returner      one of his first RETURN_GAMES team games after missing one (own_model's om_back)
  questionable  listed Questionable for this week's game
  starter       snap share of his last four games at or over STARTER_SNAP (QB: the expected starter;
                K, DEF: always)
  backup        everyone else
The population (derived settings on since 29 Dec 2026, owner: "Switch on anyway"; scripts/derived_later.py,
reports/derived_later.md) is level 12+, any chance of playing, NOT priced by an absence rule (Out, Doubtful, a
reserve list: the return curve owns those, returns.py); measured to 15 weeks out, the 15th standing beyond. Pooled
(refit 29 Dec 2026): 0.940, 0.910, 0.883, 0.856, 0.848 for one to five weeks out, ... 0.715 fifteen weeks out.
Served (reports/delivery_on.json, primary served_switch_on_walkforward): weekly miss size +1.06% (z 9.2), rest-of-season
sums 1.49% worse (z -2.6), pick-right 0 (one factor per horizon never reorders a same-horizon pair); job 7's
cell-table arm read +0.63% / -2.69%. Season guard on rest-of-season totals, 2023/2024 (data/season_guard.json later_delivery). Off (or a
population name held), the settings read today's (level 3+, chance 0.5+, 5 horizons) and TABLE is TABLE_TODAY.

    python scripts/research_delivery.py params     # refits TABLE below on every season (DELIVERY_CACHE: the rows)
"""
from __future__ import annotations

import derived_later                # job 7's switch (ON, owner 29 Dec 2026): the derived values; reports/derived_later.md

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
HORIZONS = derived_later.get("delivery.HORIZONS", (1, 2, 3, 4, 5))   # weeks ahead; measured to 15 (on), the last stands in beyond
STATES = ("starter", "backup", "questionable", "returner")
PRIOR = derived_later.get("delivery.PRIOR", 3000.0)   # published points of weight on the parent (on: 100000)
STARTER_SNAP = derived_later.get("delivery.STARTER_SNAP", {"RB": 0.5, "WR": 0.65, "TE": 0.6})
RETURN_GAMES = derived_later.get("delivery.RETURN_GAMES", 3)   # a returner for his first N team games back (on: 16)
MIN_LEVEL = derived_later.get("delivery.MIN_LEVEL", 3.0)       # level from which a row is fitted (on: 12)
MIN_P_PLAY = derived_later.get("delivery.MIN_P_PLAY", 0.5)     # chance of playing from which a row is fitted (on: 0)


def starter(position: str, snap4=None, qb_start=None) -> bool:
    """Starter or backup, from what's known before the game."""
    if position in ("K", "DEF"):
        return True
    if position == "QB":
        return qb_start == 1.0 or qb_start is True
    try:
        return float(snap4) >= STARTER_SNAP[position]
    except (TypeError, ValueError, KeyError):
        return False


def state_of(listed, returner: bool, is_starter: bool) -> str:
    """One state per player-week, in priority order (a returner listed Questionable is a returner)."""
    if returner:
        return "returner"
    if listed == "Questionable":
        return "questionable"
    return "starter" if is_starter else "backup"


def fit(cells, before: int | None = None, prior: float = PRIOR) -> dict:
    """The table from cells (season, position, horizon, state, published, scored): sums are enough,
    one cell a player-week or any aggregate of them. before: only seasons earlier than it are read
    (point-in-time: the season predicted and later ones never enter).
    Returns {"pooled": {h: d}, position: {h: {"all": d, state: d}}}; a horizon nobody has is 1.0."""
    tot, pos_t, st_t = {}, {}, {}
    for season, pos, h, state, pub, act in cells:
        if before is not None and season >= before:
            continue
        if h not in HORIZONS or pos not in POSITIONS or pub is None or act is None:
            continue
        for d, k in ((tot, h), (pos_t, (pos, h)), (st_t, (pos, h, state))):
            a = d.setdefault(k, [0.0, 0.0])
            a[0] += act
            a[1] += pub
    table = {"pooled": {}}
    for h in HORIZONS:
        a, b = tot.get(h, (0.0, 0.0))
        table["pooled"][h] = a / b if b > 0 else 1.0
    for pos in POSITIONS:
        table[pos] = {}
        for h in HORIZONS:
            a, b = pos_t.get((pos, h), (0.0, 0.0))
            d_pos = (a + prior * table["pooled"][h]) / (b + prior) if b + prior > 0 else table["pooled"][h]
            row = {"all": d_pos}
            for st in STATES:
                a, b = st_t.get((pos, h, st), (0.0, 0.0))
                row[st] = (a + prior * d_pos) / (b + prior) if b + prior > 0 else d_pos
            table[pos][h] = row
    return table


SERVED = ("QB", "RB", "WR", "TE", "K")   # a defence plays every week: exactly 1.0


def delivery(position: str, horizon: int) -> float:
    """The factor the board serves on a later-week mean: the POOLED horizon factor (TABLE["pooled"])
    for QB, RB, WR, TE and K, whatever the position or state; a DEF and an unknown position 1.0.
    horizon: calendar weeks ahead of the board's week (0 or less, the current week: 1.0, it is
    priced by his chance of playing). Beyond the last measured horizon the last one stands."""
    if position not in SERVED or horizon is None or horizon <= 0:
        return 1.0
    pooled = TABLE["pooled"]
    return float(pooled[min(int(horizon), max(pooled))])


def if_plays(ros: dict | None) -> dict:
    """A rest of season's weeks "if he plays" (before the delivery factor): what a row shows for a
    week and what a later week's lineup is chosen on. The delivered weeks are ros["weekly"]."""
    ros = ros or {}
    w = ros.get("weekly_if_plays")
    return w if w is not None else (ros.get("weekly") or {})


def deliver(ros: dict | None, position: str, wk: int, summary) -> dict | None:
    """ros (a HEALTHY player's rest of season: the caller keeps absence-priced cards away) with its
    later weeks counted at delivery(). Returns a NEW dict:
      weekly           the delivered weeks (week wk unchanged), what totals, gains, bids and trades read
      weekly_if_plays  the weeks as they came in (what a row shows, what a later lineup is chosen on)
      delivery         {week: factor} for the later weeks (its own key: never p_back, he is not absent)
      value, playoff_avg   on the delivered weeks (summary: model.Ctx.ros); value_if_plays and
                           playoff_avg_if_plays keep the ones that came in
    The same object back when there is nothing to do: no weeks, a DEF, or delivered already (never twice)."""
    if not ros or not ros.get("weekly") or "delivery" in ros or position not in SERVED:
        return ros
    raw = {int(w): v for w, v in ros["weekly"].items()}
    fac = {w: delivery(position, w - wk) for w in raw if w > wk}
    weekly = {w: (v if v is None or w not in fac else round(v * fac[w], 2)) for w, v in raw.items()}
    return {**ros, **summary(weekly), "weekly": weekly, "weekly_if_plays": raw, "delivery": fac,
            "value_if_plays": ros.get("value"), "playoff_avg_if_plays": ros.get("playoff_avg")}


def cell(position: str, horizon: int, state: str | None = None, table: dict | None = None) -> float:
    """RESEARCH ONLY (not served): the fitted cell. An unknown state reads the position's horizon;
    an unknown position 1.0; the current week 1.0."""
    table = TABLE if table is None else table
    if horizon is None or horizon <= 0:
        return 1.0
    by_h = table.get(position)
    if not by_h:
        return 1.0
    h = min(int(horizon), max(int(x) for x in by_h))
    row = by_h.get(h) or by_h.get(str(h))
    if not row:
        return 1.0
    v = row.get(state) if state else None
    return float(row["all"] if v is None else v)


def rounded(table: dict, nd: int = 3) -> dict:
    return {k: ({h: round(v, nd) for h, v in t.items()} if k == "pooled"
                else {h: {s: round(x, nd) for s, x in row.items()} for h, row in t.items()})
            for k, t in table.items()}


# --- fitted table: research_delivery.py params (do not edit by hand) ---
TABLE = {'pooled': {1: 0.94,
            2: 0.91,
            3: 0.883,
            4: 0.856,
            5: 0.848,
            6: 0.829,
            7: 0.822,
            8: 0.803,
            9: 0.801,
            10: 0.791,
            11: 0.79,
            12: 0.79,
            13: 0.778,
            14: 0.766,
            15: 0.715},
 'QB': {1: {'all': 0.925, 'starter': 0.925, 'backup': 0.925, 'questionable': 0.924, 'returner': 0.912},
        2: {'all': 0.896, 'starter': 0.893, 'backup': 0.896, 'questionable': 0.896, 'returner': 0.885},
        3: {'all': 0.871, 'starter': 0.87, 'backup': 0.871, 'questionable': 0.869, 'returner': 0.864},
        4: {'all': 0.844, 'starter': 0.842, 'backup': 0.844, 'questionable': 0.843, 'returner': 0.834},
        5: {'all': 0.835, 'starter': 0.831, 'backup': 0.835, 'questionable': 0.835, 'returner': 0.827},
        6: {'all': 0.817, 'starter': 0.812, 'backup': 0.817, 'questionable': 0.816, 'returner': 0.811},
        7: {'all': 0.809, 'starter': 0.803, 'backup': 0.809, 'questionable': 0.808, 'returner': 0.803},
        8: {'all': 0.79, 'starter': 0.783, 'backup': 0.79, 'questionable': 0.789, 'returner': 0.785},
        9: {'all': 0.789, 'starter': 0.783, 'backup': 0.789, 'questionable': 0.789, 'returner': 0.786},
        10: {'all': 0.78, 'starter': 0.774, 'backup': 0.78, 'questionable': 0.779, 'returner': 0.778},
        11: {'all': 0.78, 'starter': 0.774, 'backup': 0.78, 'questionable': 0.78, 'returner': 0.779},
        12: {'all': 0.783, 'starter': 0.777, 'backup': 0.783, 'questionable': 0.782, 'returner': 0.782},
        13: {'all': 0.772, 'starter': 0.766, 'backup': 0.772, 'questionable': 0.771, 'returner': 0.772},
        14: {'all': 0.761, 'starter': 0.757, 'backup': 0.761, 'questionable': 0.761, 'returner': 0.761},
        15: {'all': 0.713, 'starter': 0.712, 'backup': 0.713, 'questionable': 0.713, 'returner': 0.713}},
 'RB': {1: {'all': 0.948, 'starter': 0.96, 'backup': 0.948, 'questionable': 0.946, 'returner': 0.944},
        2: {'all': 0.918, 'starter': 0.927, 'backup': 0.918, 'questionable': 0.918, 'returner': 0.917},
        3: {'all': 0.892, 'starter': 0.9, 'backup': 0.892, 'questionable': 0.891, 'returner': 0.89},
        4: {'all': 0.861, 'starter': 0.866, 'backup': 0.861, 'questionable': 0.862, 'returner': 0.861},
        5: {'all': 0.854, 'starter': 0.862, 'backup': 0.854, 'questionable': 0.854, 'returner': 0.853},
        6: {'all': 0.837, 'starter': 0.846, 'backup': 0.837, 'questionable': 0.838, 'returner': 0.835},
        7: {'all': 0.828, 'starter': 0.836, 'backup': 0.828, 'questionable': 0.829, 'returner': 0.826},
        8: {'all': 0.809, 'starter': 0.817, 'backup': 0.809, 'questionable': 0.809, 'returner': 0.807},
        9: {'all': 0.808, 'starter': 0.817, 'backup': 0.808, 'questionable': 0.809, 'returner': 0.806},
        10: {'all': 0.798, 'starter': 0.805, 'backup': 0.797, 'questionable': 0.798, 'returner': 0.797},
        11: {'all': 0.795, 'starter': 0.801, 'backup': 0.795, 'questionable': 0.795, 'returner': 0.794},
        12: {'all': 0.794, 'starter': 0.8, 'backup': 0.794, 'questionable': 0.794, 'returner': 0.794},
        13: {'all': 0.783, 'starter': 0.788, 'backup': 0.783, 'questionable': 0.783, 'returner': 0.783},
        14: {'all': 0.769, 'starter': 0.772, 'backup': 0.769, 'questionable': 0.77, 'returner': 0.769},
        15: {'all': 0.716, 'starter': 0.717, 'backup': 0.716, 'questionable': 0.716, 'returner': 0.716}},
 'WR': {1: {'all': 0.95, 'starter': 0.953, 'backup': 0.951, 'questionable': 0.95, 'returner': 0.956},
        2: {'all': 0.918, 'starter': 0.919, 'backup': 0.919, 'questionable': 0.918, 'returner': 0.924},
        3: {'all': 0.889, 'starter': 0.892, 'backup': 0.888, 'questionable': 0.891, 'returner': 0.892},
        4: {'all': 0.863, 'starter': 0.866, 'backup': 0.864, 'questionable': 0.862, 'returner': 0.865},
        5: {'all': 0.855, 'starter': 0.861, 'backup': 0.855, 'questionable': 0.854, 'returner': 0.858},
        6: {'all': 0.836, 'starter': 0.841, 'backup': 0.837, 'questionable': 0.834, 'returner': 0.837},
        7: {'all': 0.83, 'starter': 0.835, 'backup': 0.831, 'questionable': 0.829, 'returner': 0.833},
        8: {'all': 0.811, 'starter': 0.817, 'backup': 0.811, 'questionable': 0.811, 'returner': 0.814},
        9: {'all': 0.806, 'starter': 0.81, 'backup': 0.806, 'questionable': 0.807, 'returner': 0.808},
        10: {'all': 0.797, 'starter': 0.799, 'backup': 0.798, 'questionable': 0.798, 'returner': 0.799},
        11: {'all': 0.793, 'starter': 0.795, 'backup': 0.794, 'questionable': 0.794, 'returner': 0.794},
        12: {'all': 0.792, 'starter': 0.794, 'backup': 0.792, 'questionable': 0.792, 'returner': 0.793},
        13: {'all': 0.78, 'starter': 0.781, 'backup': 0.78, 'questionable': 0.78, 'returner': 0.78},
        14: {'all': 0.767, 'starter': 0.768, 'backup': 0.767, 'questionable': 0.768, 'returner': 0.767},
        15: {'all': 0.716, 'starter': 0.716, 'backup': 0.715, 'questionable': 0.717, 'returner': 0.716}},
 'TE': {1: {'all': 0.94, 'starter': 0.941, 'backup': 0.94, 'questionable': 0.94, 'returner': 0.94},
        2: {'all': 0.911, 'starter': 0.913, 'backup': 0.911, 'questionable': 0.911, 'returner': 0.911},
        3: {'all': 0.883, 'starter': 0.883, 'backup': 0.883, 'questionable': 0.882, 'returner': 0.882},
        4: {'all': 0.857, 'starter': 0.859, 'backup': 0.857, 'questionable': 0.857, 'returner': 0.857},
        5: {'all': 0.849, 'starter': 0.85, 'backup': 0.849, 'questionable': 0.848, 'returner': 0.848},
        6: {'all': 0.829, 'starter': 0.829, 'backup': 0.829, 'questionable': 0.828, 'returner': 0.828},
        7: {'all': 0.822, 'starter': 0.823, 'backup': 0.822, 'questionable': 0.822, 'returner': 0.821},
        8: {'all': 0.803, 'starter': 0.805, 'backup': 0.803, 'questionable': 0.803, 'returner': 0.803},
        9: {'all': 0.801, 'starter': 0.802, 'backup': 0.801, 'questionable': 0.802, 'returner': 0.801},
        10: {'all': 0.791, 'starter': 0.791, 'backup': 0.791, 'questionable': 0.792, 'returner': 0.791},
        11: {'all': 0.79, 'starter': 0.79, 'backup': 0.79, 'questionable': 0.79, 'returner': 0.79},
        12: {'all': 0.79, 'starter': 0.79, 'backup': 0.79, 'questionable': 0.79, 'returner': 0.79},
        13: {'all': 0.779, 'starter': 0.779, 'backup': 0.779, 'questionable': 0.778, 'returner': 0.779},
        14: {'all': 0.765, 'starter': 0.764, 'backup': 0.765, 'questionable': 0.765, 'returner': 0.765},
        15: {'all': 0.716, 'starter': 0.716, 'backup': 0.716, 'questionable': 0.716, 'returner': 0.716}},
 'K': {1: {'all': 0.94, 'starter': 0.94, 'backup': 0.94, 'questionable': 0.94, 'returner': 0.94},
       2: {'all': 0.91, 'starter': 0.91, 'backup': 0.91, 'questionable': 0.91, 'returner': 0.91},
       3: {'all': 0.883, 'starter': 0.883, 'backup': 0.883, 'questionable': 0.883, 'returner': 0.883},
       4: {'all': 0.856, 'starter': 0.856, 'backup': 0.856, 'questionable': 0.856, 'returner': 0.856},
       5: {'all': 0.848, 'starter': 0.848, 'backup': 0.848, 'questionable': 0.848, 'returner': 0.848},
       6: {'all': 0.829, 'starter': 0.829, 'backup': 0.829, 'questionable': 0.829, 'returner': 0.829},
       7: {'all': 0.822, 'starter': 0.822, 'backup': 0.822, 'questionable': 0.822, 'returner': 0.822},
       8: {'all': 0.803, 'starter': 0.803, 'backup': 0.803, 'questionable': 0.803, 'returner': 0.803},
       9: {'all': 0.801, 'starter': 0.801, 'backup': 0.801, 'questionable': 0.801, 'returner': 0.801},
       10: {'all': 0.791, 'starter': 0.791, 'backup': 0.791, 'questionable': 0.791, 'returner': 0.791},
       11: {'all': 0.79, 'starter': 0.79, 'backup': 0.79, 'questionable': 0.79, 'returner': 0.79},
       12: {'all': 0.79, 'starter': 0.79, 'backup': 0.79, 'questionable': 0.79, 'returner': 0.79},
       13: {'all': 0.778, 'starter': 0.778, 'backup': 0.778, 'questionable': 0.778, 'returner': 0.778},
       14: {'all': 0.766, 'starter': 0.766, 'backup': 0.766, 'questionable': 0.766, 'returner': 0.766},
       15: {'all': 0.715, 'starter': 0.715, 'backup': 0.715, 'questionable': 0.715, 'returner': 0.715}},
 'DEF': {1: {'all': 0.939, 'starter': 0.938, 'backup': 0.939, 'questionable': 0.939, 'returner': 0.939},
         2: {'all': 0.91, 'starter': 0.909, 'backup': 0.91, 'questionable': 0.91, 'returner': 0.91},
         3: {'all': 0.882, 'starter': 0.881, 'backup': 0.882, 'questionable': 0.882, 'returner': 0.882},
         4: {'all': 0.856, 'starter': 0.855, 'backup': 0.856, 'questionable': 0.856, 'returner': 0.856},
         5: {'all': 0.848, 'starter': 0.848, 'backup': 0.848, 'questionable': 0.848, 'returner': 0.848},
         6: {'all': 0.829, 'starter': 0.829, 'backup': 0.829, 'questionable': 0.829, 'returner': 0.829},
         7: {'all': 0.821, 'starter': 0.82, 'backup': 0.821, 'questionable': 0.821, 'returner': 0.821},
         8: {'all': 0.803, 'starter': 0.803, 'backup': 0.803, 'questionable': 0.803, 'returner': 0.803},
         9: {'all': 0.801, 'starter': 0.801, 'backup': 0.801, 'questionable': 0.801, 'returner': 0.801},
         10: {'all': 0.791, 'starter': 0.791, 'backup': 0.791, 'questionable': 0.791, 'returner': 0.791},
         11: {'all': 0.79, 'starter': 0.79, 'backup': 0.79, 'questionable': 0.79, 'returner': 0.79},
         12: {'all': 0.79, 'starter': 0.79, 'backup': 0.79, 'questionable': 0.79, 'returner': 0.79},
         13: {'all': 0.778, 'starter': 0.778, 'backup': 0.778, 'questionable': 0.778, 'returner': 0.778},
         14: {'all': 0.766, 'starter': 0.766, 'backup': 0.766, 'questionable': 0.766, 'returner': 0.766},
         15: {'all': 0.715, 'starter': 0.715, 'backup': 0.715, 'questionable': 0.715, 'returner': 0.715}}}
# --- end fitted table ---

# The table above is the refit for the derived population (level 12+, any chance of playing, 15 horizons; owner,
# 29 Dec 2026: "Switch on anyway"). TABLE_TODAY is main's table before the switch (level 3+, chance 0.5+, 5 horizons),
# kept so that switching off (derived_later.ON = False, or any population name HELD, as the season guard's remedy
# would) brings back exactly today's served numbers, never the refit flattened at 5 horizons.
# research_delivery.py params writes the table for the settings in force: run it with the switch on.
TABLE_TODAY = {'pooled': {1: 0.919, 2: 0.896, 3: 0.875, 4: 0.854, 5: 0.847},
 'QB': {1: {'all': 0.894, 'starter': 0.914, 'backup': 0.899, 'questionable': 0.867, 'returner': 0.755},
        2: {'all': 0.865, 'starter': 0.874, 'backup': 0.866, 'questionable': 0.887, 'returner': 0.776},
        3: {'all': 0.842, 'starter': 0.85, 'backup': 0.837, 'questionable': 0.822, 'returner': 0.783},
        4: {'all': 0.814, 'starter': 0.825, 'backup': 0.812, 'questionable': 0.817, 'returner': 0.714},
        5: {'all': 0.801, 'starter': 0.812, 'backup': 0.803, 'questionable': 0.807, 'returner': 0.693}},
 'RB': {1: {'all': 0.921, 'starter': 0.943, 'backup': 0.937, 'questionable': 0.893, 'returner': 0.827},
        2: {'all': 0.899, 'starter': 0.905, 'backup': 0.917, 'questionable': 0.911, 'returner': 0.838},
        3: {'all': 0.873, 'starter': 0.874, 'backup': 0.89, 'questionable': 0.868, 'returner': 0.832},
        4: {'all': 0.85, 'starter': 0.846, 'backup': 0.865, 'questionable': 0.839, 'returner': 0.831},
        5: {'all': 0.848, 'starter': 0.845, 'backup': 0.871, 'questionable': 0.833, 'returner': 0.813}},
 'WR': {1: {'all': 0.906, 'starter': 0.924, 'backup': 0.898, 'questionable': 0.878, 'returner': 0.856},
        2: {'all': 0.877, 'starter': 0.89, 'backup': 0.866, 'questionable': 0.866, 'returner': 0.848},
        3: {'all': 0.851, 'starter': 0.862, 'backup': 0.841, 'questionable': 0.868, 'returner': 0.813},
        4: {'all': 0.832, 'starter': 0.848, 'backup': 0.826, 'questionable': 0.814, 'returner': 0.785},
        5: {'all': 0.827, 'starter': 0.84, 'backup': 0.829, 'questionable': 0.796, 'returner': 0.782}},
 'TE': {1: {'all': 0.943, 'starter': 0.961, 'backup': 0.907, 'questionable': 0.932, 'returner': 0.952},
        2: {'all': 0.923, 'starter': 0.944, 'backup': 0.903, 'questionable': 0.916, 'returner': 0.901},
        3: {'all': 0.904, 'starter': 0.923, 'backup': 0.901, 'questionable': 0.885, 'returner': 0.875},
        4: {'all': 0.887, 'starter': 0.898, 'backup': 0.899, 'questionable': 0.889, 'returner': 0.857},
        5: {'all': 0.868, 'starter': 0.888, 'backup': 0.875, 'questionable': 0.854, 'returner': 0.822}},
 'K': {1: {'all': 0.943, 'starter': 0.945, 'backup': 0.943, 'questionable': 0.948, 'returner': 0.943},
       2: {'all': 0.915, 'starter': 0.918, 'backup': 0.915, 'questionable': 0.909, 'returner': 0.915},
       3: {'all': 0.901, 'starter': 0.903, 'backup': 0.901, 'questionable': 0.911, 'returner': 0.901},
       4: {'all': 0.873, 'starter': 0.876, 'backup': 0.873, 'questionable': 0.87, 'returner': 0.873},
       5: {'all': 0.866, 'starter': 0.87, 'backup': 0.866, 'questionable': 0.863, 'returner': 0.866}},
 'DEF': {1: {'all': 0.968, 'starter': 0.974, 'backup': 0.968, 'questionable': 0.968, 'returner': 0.968},
         2: {'all': 0.973, 'starter': 0.983, 'backup': 0.973, 'questionable': 0.973, 'returner': 0.973},
         3: {'all': 0.984, 'starter': 1.0, 'backup': 0.984, 'questionable': 0.984, 'returner': 0.984},
         4: {'all': 0.968, 'starter': 0.986, 'backup': 0.968, 'questionable': 0.968, 'returner': 0.968},
         5: {'all': 0.975, 'starter': 0.997, 'backup': 0.975, 'questionable': 0.975, 'returner': 0.975}}}
TABLE_REFIT = TABLE
REFIT_SERVED = (MIN_LEVEL, MIN_P_PLAY, tuple(HORIZONS)) == tuple(
    derived_later.DERIVED[n] for n in ("delivery.MIN_LEVEL", "delivery.MIN_P_PLAY", "delivery.HORIZONS"))
TABLE = TABLE_REFIT if REFIT_SERVED else TABLE_TODAY
