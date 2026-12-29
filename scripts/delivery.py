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
  returner      one of his first three team games after missing one (own_model's om_back)
  questionable  listed Questionable for this week's game
  starter       snap share of his last four games at or over STARTER_SNAP (QB: the expected starter;
                K, DEF: always)
  backup        everyone else
The population is players expected to play this week (chance of playing 0.5+), level 3+, NOT priced
by an absence rule (Out, Doubtful, a reserve list: the return curve owns those, returns.py).

    python scripts/research_delivery.py params     # refits TABLE below on every season
"""
from __future__ import annotations

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
HORIZONS = (1, 2, 3, 4, 5)          # weeks ahead; measured to 5, the last one stands in beyond
STATES = ("starter", "backup", "questionable", "returner")
PRIOR = 3000.0                      # published points of weight on the parent (about 300 player-weeks)
STARTER_SNAP = {"RB": 0.5, "WR": 0.65, "TE": 0.6}
RETURN_GAMES = 3                    # a returner for his first three team games back
MIN_LEVEL = 3.0                     # the house's graded rows
MIN_P_PLAY = 0.5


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
    return float(TABLE["pooled"][min(int(horizon), HORIZONS[-1])])


def if_plays(ros: dict | None) -> dict:
    """A rest of season's weeks "if he plays" (before the delivery factor): what a row shows for a
    week and what a later week's lineup is chosen on. The delivered weeks are ros["weekly"]."""
    ros = ros or {}
    w = ros.get("weekly_if_plays")
    return w if w is not None else (ros.get("weekly") or {})


def shown(card: dict | None, key: str = "value"):
    """The rest of season a row SHOWS for one key (audit row 7, "The page shows if-plays per week"; owner,
    28 Dec 2026: "Is should be pulled from one source"): the card's <key>_if_plays, else its <key>, the
    page's rosOf rule on players[].ros. A card an absence rule priced (no delivery, no twin) and DEF keep
    their own number. Display only: totals, gains, bids and drops read the delivered key."""
    if not card:
        return None
    v = card.get(key + "_if_plays")
    return v if v is not None else card.get(key)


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
    h = min(int(horizon), HORIZONS[-1])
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
TABLE = {'pooled': {1: 0.919, 2: 0.896, 3: 0.875, 4: 0.854, 5: 0.847},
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
# --- end fitted table ---
