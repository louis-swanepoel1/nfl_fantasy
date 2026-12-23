"""What a later week's point counts against this week's, per team: one switch for every regular-season reader.

Owner, 23 Dec 2026 (option card after reports/redo_r5_team_weight.md): "Flat now, log per-team (Recommended)".

MODE (only the owner's word changes it):
  "today"  rule 8's old weights: waivers, drops and bids 1.5 x my playoff chance on Weeks 15-17
           (bid_value.week_weights), rest of season and trades a flat 1.5 (model.Ctx.ros, trades.week_weight).
  "flat"   in a regular-season week every week left counts 1.0 (playoff_weight.FLAT_DERIVED: Stage 9 measured
           0.97; R5's replay: +0.00 +/- 0.03 goal points a decision against today, 2026 z +1.7, targeted z +0.8).
  "team"   each team's own weight from stakes.week_values (U'(week) / U'(this week), R5 section 1). It failed R5's
           replay on the targeted rows (contenders z -1.7): it is computed for the private wide ledger only
           (week_table, plan_alt; ledger_wide.weights_entry) and never serves a decision. SERVE_MODES says so.
Playoff weeks never read MODE: the brackets set the weights (stakes.bracket_week_shares, this week first; owner,
16 Dec 2026), in every mode. Standard library only.
"""
from __future__ import annotations

import math

import playoff_weight

MODE = "flat"
MODES = ("today", "flat", "team")
SERVE_MODES = ("today", "flat")      # "team" is logged, never served (R5: fails the targeted rows)
PLAYOFF_WEEKS = (15, 16, 17)
LAST_WEEK = 17


def serving() -> str:
    """The mode decisions read: MODE, or "flat" if MODE is one that is only logged."""
    return MODE if MODE in SERVE_MODES else "flat"


def flat_regular() -> bool:
    """True when a regular-season week's readers count every week left the same (1.0)."""
    return serving() == "flat"


def flat_weight() -> float:
    """A playoff week's weight in the flat forms (model.Ctx.ros, trades.week_weight): rule 8's 1.5 today, else 1.0."""
    return playoff_weight.flat() if serving() == "today" else playoff_weight.FLAT_DERIVED


def by_chance_weight() -> float | None:
    """The waiver form's playoff multiplier (x my playoff chance): rule 8's 1.5 today; None when flat (every week 1)."""
    return playoff_weight.by_chance() if serving() == "today" else None


# --- the tables (one per mode), read by the ledger's logging and by tests ---------------------------------------
def _me(board: dict) -> dict:
    return next((t for t in ((board.get("league_odds") or {}).get("teams") or []) if t.get("me")), {}) or {}


def _playoff_start(board: dict) -> int:
    return int((board.get("league_odds") or {}).get("playoff_week_start") or PLAYOFF_WEEKS[0])


def bracket_table(board: dict, last: int = LAST_WEEK) -> dict[int, float] | None:
    """In a playoff week: today's bracket weights (bid_value.week_weights on stakes.bracket_week_shares), the same
    in every mode; None in a regular-season week."""
    import bid_value
    import stakes
    wk = int(board.get("week") or 0)
    if wk < _playoff_start(board):
        return None
    sh = stakes.bracket_week_shares(_me(board).get("week_goal"), stakes.goals(board))
    return bid_value.week_weights(wk, sh, last=last)


def team_table(board: dict, last: int = LAST_WEEK) -> dict[int, float]:
    """R5's per-team weight: stakes.week_values' utility a point (later weeks on league odds' spread, later_sd),
    floored at 0, over this week's; this week 0 -> over the first week above 0; nothing above 0 -> all 0 (keeper
    value only, as an eliminated team). Dead weeks (a bye, a place game, a season over) are 0."""
    import stakes
    wk = int(board.get("week") or 0)
    vals = stakes.week_values(board, later_sd=True)
    dead = stakes.dead_weeks(board)
    u = {w: (0.0 if w in dead else max(0.0, float((vals.get(w) or {}).get("utility") or 0.0)))
         for w in range(wk, last + 1)}
    base = next((u[w] for w in sorted(u) if u[w] > 0), 0.0)
    out = {w: (v / base if base > 0 else 0.0) for w, v in u.items()}
    assert all(out[w] == 0.0 for w in dead if w in out)
    return out


def table(board: dict, mode: str | None = None, last: int = LAST_WEEK) -> dict[int, float]:
    """{week: weight} from the board's week to the last, under mode (default MODE)."""
    mode = mode or MODE
    if mode not in MODES:
        raise ValueError(f"team_weight mode {mode!r}")
    if mode == "team":
        return team_table(board, last)
    br = bracket_table(board, last)
    if br is not None:
        return br
    wk = int(board.get("week") or 0)
    if mode == "flat":
        return {w: playoff_weight.FLAT_DERIVED for w in range(wk, last + 1)}
    p = _me(board).get("playoff_prob")
    p = 0.5 if p is None else max(0.0, min(1.0, float(p)))
    return {w: (playoff_weight.TODAY * p if w in PLAYOFF_WEEKS else 1.0) for w in range(wk, last + 1)}


def _row_score(r: dict, tab: dict[int, float]) -> float | None:
    """A waiver row's weighted lineup points under a table: sum of weight x the week's gain (importance.weeks)."""
    weeks = (r.get("importance") or {}).get("weeks") or []
    if not weeks:
        return None
    return sum(tab.get(int(x["week"]), 0.0) * float(x.get("gain") or 0.0) for x in weeks if x.get("week") is not None)


def plan_alt(board: dict, tables: dict[str, dict[int, float]]) -> dict[str, dict | None]:
    """{mode: {"add": id, "drop": id, "score": weighted points}} the top QB/RB/WR/TE add under each table, from the
    rows the board carries (Best adds and the plan's claim; each with the drop the board pairs it with). The bid's
    $ scale is the same for every row, so the order is the weighted gain's. Logging only."""
    wv = board.get("waivers") or {}
    rows = [r for r in wv.get("targets") or [] if isinstance(r, dict) and not r.get("stash")]
    out = {}
    for mode, tab in tables.items():
        best = None
        for r in rows:
            s = _row_score(r, tab)
            if s is None or s <= 0:
                continue
            key = (s, str(r.get("player_id")))
            if best is None or key > best[0]:
                best = (key, r)
        out[mode] = None if best is None else {
            "add": str(best[1].get("player_id")), "drop": str(((best[1].get("drop") or {}).get("player_id"))),
            "score": round(best[0][0], 2)}
    return out


def ledger_entry(board: dict) -> dict | None:
    """{"week_table": {week: weight} under "team", "plan_alt": {mode: top add and drop}} for the wide ledger (R5
    section 4: the per-team weight graded on the real planner next season). None without league odds."""
    if not (board.get("league_odds") or {}).get("teams") or board.get("week") is None:
        return None
    tabs = {m: table(board, m) for m in MODES}
    return {"mode": MODE, "week_table": {str(w): round(v, 3) for w, v in sorted(tabs["team"].items())},
            "plan_alt": plan_alt(board, tabs)}


def later_sd(sd: float, tau: float) -> float:
    """A later week's head-to-head margin SD: this week's card spread plus both teams' season-strength doubt
    (R5 section 3, k2: sqrt(sd^2 + 2 tau^2); no new constant, tau is league odds' own)."""
    return math.sqrt(sd * sd + 2 * tau * tau)
