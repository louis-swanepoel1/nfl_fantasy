"""Block moves: what a drop (or a claim) gives the team I play (owner, 17 Dec 2026, on Daniels: "if he picks
him up on waivers today, I gave him that player. So, keeping him could have been a nice block move").

Block value of a player X for my team this week, in my lineup points on DropCost's weights (rule 8):

    weight(week) x h2h_share x P(they can and would add X) x X's gain to their best lineup this week

- The team: this week's head-to-head opponent (Sleeper's matchups; a playoff week's bracket game, which
  build_board.playoff_matchups writes into the same matchups). No opponent (a bracket bye): 0.
- weight: bid_value.week_weights for this week, the table DropCost and the rows read: 1 in a regular week;
  in a playoff week 1.5 x (title x P(title game) + avoid_last x P(last-place game)), 0 for a bye, a place
  game or a season over. A point the opponent gains moves our margin exactly as a point I lose does, so
  the win slope is the same on both sides and the block is priced in lineup points directly.
- h2h_share: a regular week with the league's median game (`league_average_match`) decides two results and
  X reaches only the head-to-head one, so the block counts H2H_SHARE_MEDIAN (0.5, a judgment: the two games
  weigh alike in the standings); 1 in a week without a median game (every playoff week).
- P(can and would add): 0 when he can't be added before his game this week (his kickoff before the next
  claim run and no game-day free add, waivers.addable_before), when they can't pay the league's minimum
  bid, or when he has no game. Else min(1, gain / FULL_GAIN): a QB who'd start for them by FULL_GAIN
  (2.0) points or more is added for sure, less in proportion (a judgment; QB isn't measured). RB/WR/TE read
  the derived 112 (derived_r6, owner 23 Dec 2026; reports/redo_r6_sweep.md): a team that would gain 2+ added
  the player only 3-8% of the time, so a block needs about 7.5 points handed over in a playoff week.
- Their gain: their best lineup (lineup.py on the league's slots) with X minus without, on this week's
  values (ctx.matrix_values: our number x his chance of playing), QB/RB/WR/TE only (BLOCK_POS: K and DEF
  have no league-wide numbers here). They make room by dropping their worst bench player, which leaves
  their lineup as it is.
- Later weeks are left out: next week's opponent can add him at the next week's runs like anyone else,
  and in the playoffs the later opponents are not known yet.
"""
from __future__ import annotations

import derived_r6
import lineup as LU

FULL_GAIN = 2.0           # a player who'd start for them by this many points is added for sure (judgment)
H2H_SHARE_MEDIAN = 0.5    # a regular week with a median game: the head-to-head game is half of what it decides
BLOCK_POS = ("QB", "RB", "WR", "TE")
MIN_NET = 0.5             # rule 8's bar: a pure block row needs 0.5 points after its drop's cost
BLOCK_ROWS = 3            # pure block rows shown at most


def full_gain(pos: str | None = None) -> float:
    """FULL_GAIN, or the derived value for `pos` (RB/WR/TE 112; owner, 23 Dec 2026: "Derived for RB/WR/TE, QB
    stays"); QB and an unknown position keep 2.0."""
    return float(derived_r6.value("FULL_GAIN", FULL_GAIN, pos))


def p_add(gain: float, pos: str | None = None) -> float:
    """The chance a team that can add him would: min(1, gain / full_gain(pos)), 0 for no gain."""
    return 0.0 if gain <= 0 else min(1.0, gain / full_gain(pos))


def opponent(matchups: list[dict] | None, roster_id) -> dict | None:
    """This week's matchup entry of the roster I play (same matchup_id), else None (a bye, no matchups)."""
    mine = next((m for m in matchups or [] if m.get("roster_id") == roster_id), None)
    mid = (mine or {}).get("matchup_id")
    if mid is None:
        return None
    return next((m for m in matchups if m.get("matchup_id") == mid and m.get("roster_id") != roster_id), None)


def lineup_gain(slots, roster: list[tuple[str, float]], pos: str, val: float) -> float:
    """Their best lineup's points with a player (pos, val) added, minus without (lineup.py)."""
    if not val or val <= 0:
        return 0.0
    ps = [p for p, _ in roster]
    vs = [float(v) for _, v in roster]
    return round(LU.best_total(slots, ps + [pos], vs + [float(val)]) - LU.best_total(slots, ps, vs), 2)


class Block:
    """The block values on one board: my opponent this week, his roster's values and this week's weight.
    value(pid) is the block value in my weighted lineup points; DropCost adds it to a drop's cost."""

    def __init__(self, slots, opp_team: str | None, opp_roster: list[tuple[str, float]], weight: float,
                 h2h_share: float = 1.0, can_pay: bool = True, info=None, addable=None):
        self.slots = list(slots)
        self.team = opp_team
        self.roster = list(opp_roster)
        self.weight = max(0.0, float(weight or 0.0))
        self.share = float(h2h_share)
        self.can_pay = can_pay
        self.info = info or (lambda pid: None)            # pid -> (pos, this week's value) or None
        self.addable = addable or (lambda pid: True)      # pid -> can be added before his game this week
        self._v = {}

    def gain(self, pid) -> float:
        x = self.info(pid)
        if not x or x[0] not in BLOCK_POS:
            return 0.0
        if not x[1] or x[1] <= 0:
            return 0.0
        if getattr(self, "_base", None) is None:
            self._base = LU.best_total(self.slots, [p for p, _ in self.roster], [float(v) for _, v in self.roster])
        ps = [p for p, _ in self.roster] + [x[0]]
        vs = [float(v) for _, v in self.roster] + [float(x[1])]
        return round(LU.best_total(self.slots, ps, vs) - self._base, 2)

    def value(self, pid) -> float:
        if pid in self._v:
            return self._v[pid]
        v = 0.0
        if self.team and self.weight > 0 and self.can_pay and self.addable(pid):
            g = self.gain(pid)
            v = round(self.weight * self.share * p_add(g, (self.info(pid) or (None,))[0]) * g, 2)
        self._v[pid] = v
        return v

    def mark(self, name: str | None) -> str:
        from suggestions import last_name
        return f"Block: keeps {last_name(name)} from {self.team}"


def from_inputs(ctx, inp, slots, tm, now, weight: float, playoff_week: bool) -> Block | None:
    """The board's Block from this week's matchups, the rosters and our values; None without an opponent."""
    import waivers as W
    w = inp.waiver or {}
    opp = opponent(inp.matchups, inp.roster_id)
    if opp is None:
        return None
    roster = next((r for r in w.get("rosters") or [] if r.get("roster_id") == opp.get("roster_id")), None)
    if roster is None:
        return None
    names = {u["user_id"]: (u.get("metadata") or {}).get("team_name") or u.get("display_name") for u in w.get("users") or []}
    team = names.get(roster.get("owner_id")) or f"Roster {roster['roster_id']}"
    sps = inp.sleeper_players or {}
    mv = getattr(ctx, "matrix_values", None) or {}

    def info(pid):
        sp = sps.get(pid) or {}
        m = mv.get(pid)
        if not m or m.get("healthy") is None:
            return None
        v = m["value"] if m.get("value") is not None else m["healthy"] * (m.get("p_play") or 1.0)
        return sp.get("position"), float(v or 0.0)
    gone = set(roster.get("reserve") or []) | set(roster.get("taxi") or [])
    their = [x for pid in roster.get("players") or [] if pid not in gone and (x := info(pid)) and x[0] in BLOCK_POS]
    settings = inp.league.get("settings", {}) or {}
    left = float(settings.get("waiver_budget") or 0) - float((roster.get("settings") or {}).get("waiver_budget_used") or 0)
    can_pay = left >= float(settings.get("waiver_bid_min") or 0)
    wk = inp.week
    playoff_week = playoff_week or wk >= int(settings.get("playoff_week_start") or 99)
    median = bool(settings.get("league_average_match")) and not playoff_week

    def addable(pid):
        g = ctx.cur.games.get(((sps.get(pid) or {}).get("team"), wk))
        return bool(g and g.get("kickoff")) and W.addable_before(g["kickoff"], now, tm)
    return Block(slots, team, their, weight, H2H_SHARE_MEDIAN if median else 1.0, can_pay, info, addable)


def block_rows(blk: Block | None, free_agents: list[tuple[str, str]], drop_cost, skip=(), dpp: float = 0.0,
               faab_left: float = 0.0, n: int = BLOCK_ROWS, min_bid: float = 0.0) -> list[dict]:
    """Pure block claims: a free agent (id, name) I'd not start, whose block value clears MIN_NET after his
    drop's cost. drop_cost() -> (drop row or None, its cost in the same points). skip: rows that play for me
    (they carry their block value as a mark instead) and the plan's adds. Bid: the net points at the rows'
    dollars a point (bid_value.dollars_per_point), at least the league's minimum bid (Sleeper's
    `waiver_bid_min`, $0 here: a $0 claim is legal), capped at my FAAB; FAAB under the minimum is no claim."""
    if blk is None or not blk.team or faab_left < min_bid:
        return []
    drop, cost = drop_cost()
    if drop is None:
        return []
    out = []
    for pid, name in free_agents:
        if pid in skip:
            continue
        bv = blk.value(pid)
        net = round(bv - cost, 2)
        if bv <= 0 or net < MIN_NET:
            continue
        bid = int(min(faab_left, max(min_bid, round(net * dpp))))
        x = blk.info(pid) or (None, None)
        out.append({"player_id": pid, "name": name, "pos": x[0], "block": bv, "block_net": net, "bid": bid,
                    "drop": {"player_id": drop.get("player_id"), "name": drop.get("name"), "pos": drop.get("pos")},
                    "mark": blk.mark(name), "opp_team": blk.team})
    out.sort(key=lambda r: (-r["block_net"], r["name"] or ""))
    return out[:n]
