"""Go for it: a free agent our model would start, the first time he qualifies this season (standard library).

Owner, 13 Dec 2026: "Every season, sometimes multiple times a season, a player not drafted becomes the guy
to get. Massive faab is normally dumped on him ... This app should have suggested I go aggressively for
them." Research and the rule chosen: reports/research_faab_breakouts.md (sections 4, 6 and 7).

The trigger ("a free agent we'd start"): his value this week on our model (the board's own number,
ctx.matrix_values, never Sleeper's projection) ranks as a starter at his position in this league (RB/WR/TE
only), and he has not qualified in an earlier week of this season.
  - How many starters a position has comes from the league's live roster_positions and team count
    (starter_counts): each slot that takes one skill position counts in full for it; a flex slot is split
    evenly between RB and WR, and TE only when neither can fill it (a TE rarely holds a flex); a slot a QB
    can fill (superflex) goes to the QB. 12 teams, RB WR WR TE FLEX FLEX: RB 24, WR 36, TE 12, the research
    cut. Ten teams or two RB slots change it.
  - "First time" is read from our own model's rows for this season's earlier weeks (every player who had a
    game, each row's inputs dated before that game; the fit is today's, so a past week's rank is ours as
    of now on what was known then). The prediction ledger starts in Week 12 of 2026 and holds only rostered
    players and the free agents a board showed, so it can't say whether a deep free agent qualified before;
    the board's saved history is a single week. A Week 1 build has no earlier week: everyone is new.
Measured (league-wide 2021-26, first firing; corrected 14 Dec 2026, reports/research_go_big_tier.md: the earlier
free-agent proxy counted rostered stars in Weeks 2-3): held a starter's workload in 3 of his next 4 games 57% of
the time (RB 58%, WR/TE 57%), a season-long starter 18% (RB 17%, WR/TE 18%); about 4 in 10 lose the role within a
month (RATE below).

Go big research (owner, 14 Dec 2026: "The go big is where you put in a lot of faab"; reports/research_go_big_tier.md):
nothing dated picks the rare season-long star, so there is no automatic $100+ tier. Three things instead:
  - Rookie upside mark: a Go for it row on a rookie (his first NFL season) is marked "Higher ceiling", sorts
    first, and its bid is the 90th percentile of the class claims (price()["chase"]) instead of the 75th, under
    the same rule (starts for me now, worth $1+, capped at my FAAB). 1 in 3 rookie flags scored like a top
    starter for the rest of the season (7 of 21; other flags 1 in 8). Display with a measured rate, not 2-SE.
  - Reserve-list heir line: an RB whose key teammate (40%+ of the backs' carries) is on a reserve list gets
    "The league has paid up to $X for backs like this; 1 in 25 became a top-12 back": X the top winning bid on
    this league's past heir claims (heir_claim), the rate the research's (1 Go big outcome in 25 league-wide).
  - All in: the owner's own call, never an amount. The record of this league's claims over a quarter of the
    FAAB budget (all_in_record: how many, how many became season-long starters) and his FAAB left. No tier is
    set from a price (owner, 16 Dec 2026: "Name it, show the record (Recommended)").
  - Stud down, one heir (stud_down; reports/research_all_in_heir.md section 4): a top-12 lead back with 40%+ of
    his team's backs' carries ruled out long-term in Weeks 1-10 and one healthy heir: the heir's rows carry
    the label and the research's record (13 since 2016, 1 kept the job). Display only; the bid stays as it is.

Price to win: the winning bids on this league's past claims of the same class (position group: RB, or
WR/TE), recomputed each build from the claim history the board already fetches (build_board.league_claims,
waivers' w["history"]). A class claim is the winning claim on a player at the waiver run before the first
week he qualified that season (the same rows and the same cut, earlier seasons included). The 75th
percentile is the suggested bid, the 90th "if several teams will chase", both capped at my FAAB left.
Fewer than MIN_CLAIMS such claims: every claim at the group on a player our model rated a starter that
week; still too few: no price (the row says so and the bid is left as it was).

Bids (bid_value.go_for_it_bid): a Go for it player who would start for me now (bid_value's "starter now" class)
and is worth something to my goals may bid up to the price to win; every other bid is unchanged.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timezone

POSITIONS = ("RB", "WR", "TE")
GROUP = {"RB": "RB", "WR": "WR/TE", "TE": "WR/TE"}
GROUP_WORDS = {"RB": "RBs", "WR/TE": "Receivers"}
FLEX_SHARE_POS = ("RB", "WR")      # a flex slot is split between these when either can fill it
MIN_CLAIMS = 8                     # class claims needed before a price is quoted from them
BID_Q, CHASE_Q = 0.75, 0.90
# reports/research_faab_breakouts.md section 4 (league-wide 2021-26, the first week it fires for a player):
# held = a starter's workload in 3 of his next 4 games; season = startable in half the rest of the season.
# Corrected 14 Dec 2026 (reports/research_go_big_tier.md, "Side finding"): the old proxy counted rostered stars.
RATE = {"RB": {"held": 0.58, "season": 0.17}, "WR/TE": {"held": 0.57, "season": 0.18}}
# Rookie upside (reports/research_go_big_tier.md section 2: 7 of 21 rookie flags a Go big outcome, z 2.7).
ROOKIE_Q = CHASE_Q                 # a rookie's bid: the 90th percentile of the class claims (price()["chase"])
ROOKIE_MARK = "Higher ceiling"
ROOKIE_TEXT = "1 in 3 like him scored like a top starter for the rest of the season."
# Reserve-list heir (section 2, "The market's own class": 1 Go big outcome in 25 league-wide, 2021-26).
HEIR_RATE = "1 in 25 became a top-12 back"
HEIR_SHARE = 0.40                  # the lead back's share of his team's backs' carries (KEY_SHARE["RB"])
# All in (section 4.5): claims over this share of the league's FAAB budget ($63 of $250, the research's line).
ALL_IN_SHARE = 0.25
LAST_WEEK = 17                     # the outcome counts games to Week 17 (the research's window)
MIN_LEFT = 3                       # a season-long starter: startable in max(3, half) of his team's games left
# Used only when the build can't grade the claims (no game history): the research's count, 2023-26.
ALL_IN_RESEARCH = {"n": 5, "m": 1, "since": 2023, "over": 63, "source": "research"}
LOSE_ROLE = ""        # said once, as the held rate; its opposite ("4 in 10 lose the role") was the same fact twice (owner, 16 Dec 2026)
# The research's "starter's workload" by snaps alone (the role games carry snap share, not counts).
WORKLOAD_SNAP = {"RB": 0.50, "WR": 0.75, "TE": 0.70}
KEY_SHARE = {"RB": 0.40, "WR": 0.20, "TE": 0.20}   # spikes.KEY_SHARE: a teammate with a key role


# ---------------------------------------------------------------------------
# The cut: how many starters each position has in this league
# ---------------------------------------------------------------------------
def starter_counts(roster_positions: list[str], teams: int) -> dict[str, float]:
    """{pos: league-wide starters} for RB/WR/TE from the league's live slots (lineup.starting_slots,
    lineup.eligible: one rule for slot names)."""
    import lineup as LU
    out = {p: 0.0 for p in POSITIONS}
    for s in LU.starting_slots(roster_positions):
        el = set(LU.eligible(s))
        if "QB" in el or not el & set(POSITIONS):
            continue                       # QB, K, DEF, or a superflex (it goes to the QB)
        fits = [p for p in POSITIONS if p in el]
        share = [p for p in fits if p in FLEX_SHARE_POS] or fits
        for p in share:
            out[p] += teams / len(share)
    return out


def ranks(values: list[tuple], counts: dict[str, float]) -> dict[str, int]:
    """{pid: rank at his position} for every player who ranks as a starter. values: [(pid, pos, value)];
    rank 1 is the highest value; a value of 0 or less never qualifies."""
    by = defaultdict(list)
    for pid, pos, v in values:
        if pos in POSITIONS and v is not None and v > 0:
            by[pos].append((v, str(pid)))
    out = {}
    for pos, xs in by.items():
        cut = int(math.floor(counts.get(pos, 0) + 1e-9))
        for i, (_, pid) in enumerate(sorted(xs, key=lambda x: (-x[0], x[1]))[:cut]):
            out[pid] = i + 1
    return out


def week_ranks(rows: list[dict], value_of, counts: dict[str, float], seasons=None) -> dict[tuple, dict]:
    """{(season, week): {sleeper id: rank}} from our own model's rows (value_of(row) -> value or None).
    seasons: only these (None: all)."""
    by = defaultdict(list)
    for r in rows:
        if r.get("pos") not in POSITIONS or not r.get("sleeper_id"):
            continue
        if seasons is not None and r.get("season") not in seasons:
            continue
        v = value_of(r)
        if v is not None:
            by[(int(r["season"]), int(r["week"]))].append((str(r["sleeper_id"]), r["pos"], v))
    return {k: ranks(v, counts) for k, v in by.items()}


def first_weeks(wr: dict[tuple, dict]) -> dict[tuple, int]:
    """{(season, sleeper id): the first week he ranked as a starter}."""
    out = {}
    for (s, w) in sorted(wr):
        for pid in wr[(s, w)]:
            out.setdefault((s, pid), w)
    return out


def own_value(own_models):
    """value_of for week_ranks: our model's value if he plays x his chance of playing on that row."""
    def f(r: dict):
        try:
            v, _ = own_models.predict(r)
        except Exception:  # noqa: BLE001  (a row the model can't read doesn't rank)
            return None
        if v is None:
            return None
        p = r.get("p_play")
        return v * (1.0 if p is None else float(p))
    return f


# ---------------------------------------------------------------------------
# Price to win, from this league's claim history
# ---------------------------------------------------------------------------
def quantile(xs: list[float], q: float) -> float | None:
    """The research's percentile (triggers.q): the value at index floor(q x n) of the sorted list."""
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def _ms_dt(ms) -> datetime | None:
    try:
        return datetime.fromtimestamp(float(ms) / 1000.0, tz=timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def claim_week(c: dict, kickoffs: dict | None) -> int:
    """The week a claim was for: the first of the player's weeks whose game kicks off after the claim was
    processed (kickoffs: {(season, sleeper id): {week: kickoff UTC}}), else Sleeper's leg."""
    leg = int(c.get("leg") or 0)
    ks = (kickoffs or {}).get((int(c["season"]), str(c["player_id"])))
    t = _ms_dt(c.get("processed"))
    if ks and t is not None:
        later = [w for w, ko in ks.items() if ko is not None and ko > t]
        if later:
            return min(later)
    return leg


def class_bids(claims: list[dict], pos_of, wr: dict[tuple, dict], kickoffs: dict | None = None,
               current: int | None = None, week: int | None = None) -> dict[str, dict]:
    """{group: {"bids": [...], "basis": "first"|"starter"}}: the winning bids of past claims in the class.
    first: the claim for the first week he qualified that season (one per player-season, the top bid);
    starter: any claim for a week he qualified (the fallback when first has under MIN_CLAIMS).
    Only claims before this build's week count (point in time: a claim this week is not history yet)."""
    first = first_weeks(wr)
    best_first, best_any = {}, {}
    for c in claims:
        pid, s = str(c.get("player_id")), int(c.get("season") or 0)
        g = GROUP.get(pos_of(pid))
        if g is None:
            continue
        w = claim_week(c, kickoffs)
        if current is not None and week is not None and (s, w) >= (current, week):
            continue
        bid = float(c.get("bid") or 0)
        if pid in (wr.get((s, w)) or {}):
            k = (s, pid, w)
            best_any[k] = (g, max(bid, best_any.get(k, (g, -1.0))[1]))
            if first.get((s, pid)) == w:
                best_first[(s, pid)] = (g, max(bid, best_first.get((s, pid), (g, -1.0))[1]))
    out = {}
    for g in set(GROUP.values()):
        f = [b for gg, b in best_first.values() if gg == g]
        if len(f) >= MIN_CLAIMS:
            out[g] = {"bids": f, "basis": "first"}
        else:
            a = [b for gg, b in best_any.values() if gg == g]
            out[g] = {"bids": a, "basis": "starter"} if len(a) >= MIN_CLAIMS else {"bids": [], "basis": None}
    return out


def bid_q() -> float:
    """BID_Q, or round 2's derived quantile when bid_value.DERIVED_R2 is on (0.80: the price that won 3 in 4)."""
    import bid_value
    return bid_value.derived_r2("GO_BID_Q", BID_Q)


def price(entry: dict | None) -> dict | None:
    """{"median", "bid", "chase", "n", "basis"} from a class's bids, or None with too few."""
    bids = (entry or {}).get("bids") or []
    if len(bids) < MIN_CLAIMS:
        return None
    return {"median": int(round(quantile(bids, 0.5))), "bid": int(round(quantile(bids, bid_q()))),
            "chase": int(round(quantile(bids, CHASE_Q))), "n": len(bids), "basis": entry.get("basis")}


def capped(pr: dict, faab_left: float) -> tuple[int, int]:
    """(bid, chase) capped at my FAAB left (whole dollars)."""
    cap = int(math.floor(max(0.0, faab_left or 0.0)))
    return min(pr["bid"], cap), min(max(pr["chase"], pr["bid"]), cap)


# ---------------------------------------------------------------------------
# Go big research: rookie mark, reserve-list heirs, the all-in record (reports/research_go_big_tier.md)
# ---------------------------------------------------------------------------
def is_rookie(sp: dict | None, season: int, draft_year: int | None = None) -> bool:
    """His first NFL season: Sleeper's rookie_year (player metadata) is this season; without one, his draft year
    (the DynastyProcess ID map: own_model's om_rookie, the research's rookie) is."""
    ry = ((sp or {}).get("metadata") or {}).get("rookie_year")
    try:
        if ry not in (None, ""):
            return int(ry) == int(season)
    except (TypeError, ValueError):
        pass
    try:   # the ID map gives some undrafted second-years next year's draft year: Sleeper's years_exp 1+ is no rookie
        if int((sp or {}).get("years_exp") or 0) > 0:
            return False
    except (TypeError, ValueError):
        pass
    try:
        return draft_year is not None and int(draft_year) == int(season)
    except (TypeError, ValueError):
        return False


def heir_mate(pos: str, mates: list[dict] | None) -> dict | None:
    """The key teammate a reserve-list heir inherits from: an RB's teammate with HEIR_SHARE+ of the backs' carries
    who is on a reserve list or away from the team (spikes.mates_out's "reserve" rows; never one in doubt or one
    traded or released)."""
    if pos != "RB":
        return None
    key = [m for m in mates or [] if not m.get("doubt") and (m.get("share") or 0) >= HEIR_SHARE]
    if not key:
        return None
    m = max(key, key=lambda x: x.get("share") or 0)     # the teammate reason() names
    return m if m.get("reserve") else None


class _Games:
    """Point lookups on own_model.History: {gsis: {(season, week): game}}, built once."""

    def __init__(self, hist):
        self.h = hist
        self.at = {g: dict(v) for g, v in getattr(hist, "games", {}).items()}
        self.last = {}                   # season -> the latest week with any published team game
        for (_, s, w), tw in getattr(hist, "team_week", {}).items():
            if tw.get("played"):
                self.last[s] = max(self.last.get(s, 0), w)
        self._cut = {}

    def team(self, g: str, s: int, w: int) -> str | None:
        """His team for a claim in (s, w): his first game at or after w that season, else his last before it."""
        ks = sorted(k for k in self.at.get(g, {}) if k[0] == s)
        after = [k for k in ks if k[1] >= w]
        k = after[0] if after else (ks[-1] if ks else None)
        return self.at[g][k].get("team") if k else None

    def cut(self, s: int, w: int, pos: str, counts: dict) -> float:
        """The points of the last startable player at pos in (s, w) (RB 24th, WR 36th, TE 12th here)."""
        if s not in self._cut:
            by = defaultdict(list)
            for v in self.at.values():
                for (ss, ww), gm in v.items():
                    if ss == s and gm.get("pos") in POSITIONS:
                        by[(ww, gm["pos"])].append(float(gm.get("pts") or 0.0))
            self._cut[s] = by
        xs = sorted(self._cut[s].get((w, pos)) or [], reverse=True)
        n = int(math.floor(counts.get(pos, 0) + 1e-9))
        if not xs or n < 1:
            return float("inf")
        return xs[min(n, len(xs)) - 1]


def season_outcome(G: _Games, g: str | None, pos: str, s: int, w: int, counts: dict) -> bool | None:
    """The research's season-long starter: from the claim's week to Week 17, his points ranked startable at his
    position in at least max(3, half) of his team's games. need counts the whole window as scheduled, so a claim
    whose window is still being played is decided only once the games so far settle it: True when he has already
    started need games, False when the games left can no longer get him there (or the window is over), None (too
    early to call) otherwise. A window under 3 games is False, as in the research's count ("too late to grade")."""
    team = G.team(g, s, w) if g else None
    if team is None:
        return False                      # never played that season after the claim
    last = G.last.get(s, 0)
    tg = [k for k in G.h.team_games.get((team, s), []) if w <= k <= LAST_WEEK]
    need = max(MIN_LEFT, (len(tg) + 1) // 2)
    played = [k for k in tg if k < last or (k == last and G.h.team_week.get((team, s, k), {}).get("played"))]
    mine = G.at.get(g, {})
    start = sum(1 for k in played if (s, k) in mine and (mine[(s, k)].get("pts") or 0) > 0
                and mine[(s, k)]["pts"] >= G.cut(s, k, pos, counts))
    if start >= need:
        return True
    if start + (len(tg) - len(played)) < need:
        return False
    return None


def season_starter(G: _Games, g: str | None, pos: str, s: int, w: int, counts: dict) -> bool:
    """season_outcome, decided now (an undecided claim is not a hit)."""
    return season_outcome(G, g, pos, s, w, counts) is True


def _past(c: dict, kickoffs, current, week) -> tuple[int, int] | None:
    s = int(c.get("season") or 0)
    w = claim_week(c, kickoffs)
    if current is not None and week is not None and (s, w) >= (current, week):
        return None                       # a claim this week is not history yet
    return s, w


def heir_bids(claims: list[dict], pos_of, gsis_of, hist, reserve, kickoffs: dict | None = None,
              current: int | None = None, week: int | None = None) -> list[float]:
    """Winning bids on this league's past reserve-list heir claims: an RB claimed while a teammate with HEIR_SHARE+
    of the team's backs' carries (that season's earlier weeks) was on a reserve list that week (reserve(s, w, gsis):
    nflverse's weekly roster says RES). hist: own_model.History."""
    G = hist if isinstance(hist, _Games) else _Games(hist)
    out = []
    for c in claims:
        pid = str(c.get("player_id"))
        if pos_of(pid) != "RB":
            continue
        sw = _past(c, kickoffs, current, week)
        if sw is None:
            continue
        s, w = sw
        g = gsis_of(pid)
        team = G.team(g, s, w) if g else None
        if team is None:
            continue
        car = defaultdict(float)
        total = 0.0
        for k in range(1, w):
            total += float((G.h.team_week.get((team, s, k)) or {}).get("rb_car") or 0.0)
            for m in G.h.team_players.get((team, s, k)) or ():
                gm = G.at.get(m, {}).get((s, k))
                if gm and gm.get("pos") == "RB" and gm.get("team") == team:
                    car[m] += float(gm.get("car") or 0.0)
        if total <= 0:
            continue
        if any(m != g and v / total >= HEIR_SHARE and reserve(s, w, m) for m, v in car.items()):
            out.append(float(c.get("bid") or 0))
    return out


def all_in_record(claims: list[dict], pos_of, gsis_of, hist, counts: dict, budget: float,
                  kickoffs: dict | None = None, current: int | None = None, week: int | None = None) -> dict:
    """{"n", "m", "since", "over", "source"}: this league's winning claims on undrafted RB/WR/TE (not picked in that
    season's league draft: the claim's "drafted", build_board.league_claims) over ALL_IN_SHARE of the FAAB budget
    before this week (n), how many became season-long starters (m, season_outcome), since the first season
    of the claim history; a claim this season whose window can't be graded yet is left out of both (pending). Without game history (hist None) the research's count stands (ALL_IN_RESEARCH)."""
    over = int(math.ceil(float(budget or 0) * ALL_IN_SHARE))   # the figure the panel says: a claim over it counts
    if hist is None or not over:
        return dict(ALL_IN_RESEARCH)
    G = hist if isinstance(hist, _Games) else _Games(hist)
    seasons = [int(c["season"]) for c in claims if c.get("season")]
    n = m = pending = 0
    for c in claims:
        pid = str(c.get("player_id"))
        pos = pos_of(pid)
        if pos not in POSITIONS or float(c.get("bid") or 0) <= over or c.get("drafted"):
            continue                      # a player picked in that season's draft is not the free-agent frenzy
        sw = _past(c, kickoffs, current, week)
        if sw is None:
            continue
        out = season_outcome(G, gsis_of(pid), pos, sw[0], sw[1], counts)
        if out is None:                   # this season's claim, its window still being played: not graded yet
            pending += 1
            continue
        n += 1
        m += out
    return {"n": n, "m": m, "since": min(seasons) if seasons else current, "over": over,
            "source": "claims", "pending": pending}


_WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def _count(n: int) -> str:
    return _WORDS[n] if 0 <= n < len(_WORDS) else str(n)


def heir_text(max_bid: float | None) -> str | None:
    if max_bid is None:
        return None
    return f"The league has paid up to ${int(round(max_bid))} for backs like this; {HEIR_RATE}."


def all_in_text(rec: dict | None, faab_left: float, bid: int | None = None, shown: str = "") -> dict | None:
    """The all-in panel's words: the record and my FAAB left. Never an amount to bid: the owner decides. A dollar
    figure already on the row (shown: its other words; bid: its bid) is not said again."""
    if not rec:
        return None
    import re
    seen = set(re.findall(r"\$\d+", shown or ""))
    cap = int(math.floor(max(0.0, faab_left or 0.0)))
    over = f"${rec['over']}"
    if over in seen or (bid is not None and over == f"${bid}"):
        over = "a quarter of the budget"
    n, m = int(rec.get("n") or 0), int(rec.get("m") or 0)
    since = rec.get("since")
    p = int(rec.get("pending") or 0)
    if n == 0 and p:
        record = (f"Since {since}, {_count(p)} claim{'s' if p != 1 else ''} over {over} in this league, "
                  + ("this season and too early to call." if p == 1 else "all this season and too early to call."))
        p = 0
    elif n == 0:
        record = f"Since {since}, no claim in this league has gone over {over}."
    else:
        record = (f"Since {since}, {_count(n)} claim{'s' if n != 1 else ''} over {over} in this league; "
                  + ("none became a season-long starter." if m == 0 else
                     f"{_count(m)} became {'a season-long starter' if m == 1 else 'season-long starters'}."))
    if p:
        record += (f" {_count(p).capitalize()} more this season {'is' if p == 1 else 'are'} too early to call.")
    if bid is not None and bid == cap:
        faab = "That bid is all the FAAB you have left."
    elif f"${cap}" in seen or f"${cap}" == over:
        faab = "Your FAAB left is the figure above."
    else:
        faab = f"You have ${cap}."
    return {"record": record, "faab": faab, "call": "How much is your call.",
            "source": rec.get("source")}


# ---------------------------------------------------------------------------
# Stud down, one heir (owner, 16 Dec 2026: "Name it, show the record (Recommended)"). Display only: a label and
# the research's record on the heir's rows; no bid, price, plan step or order reads it. The trigger is the live,
# point-in-time form of reports/research_all_in_heir.md section 4's registered primary
# (reports/registry/stud_down_heir_20261226.jsonl).
# ---------------------------------------------------------------------------
STUD_RANK = 12          # research_all_in_heir.md section 4: the lead ranks top 12 RB on points a game ...
STUD_WINDOW = 4         # ... over his last 4 played games before the week (this season, then last season's)
STUD_MIN_GAMES = 3      # ... with 3+ games in that window
STUD_LAST_WEEK = 10     # section 4: the week he is ruled out long-term is Week 10 or earlier
HEIR_OTHER_MAX = 0.15   # section 4: every other healthy back has under 15% of the backs' carries ...
HEIR_OTHER_REL = 0.5    # ... and under half the heir's share
STUD_LABEL = "Stud down, one heir"
STUD_RECORD = {"n": 13, "m": 1, "since": 2016}   # section 1-3: 13 primary cases since 2016, 1 held a starting job


def stud_heir_text() -> dict:
    """The heir's label and the research's record line (no other number; within model.SAY_MAX)."""
    r = STUD_RECORD
    return {"label": STUD_LABEL, "record": f"{r['n']} since {r['since']}: {r['m']} kept the job"}


def _healthy_back(b: dict) -> bool:
    return not (b.get("long_term") or b.get("out") or b.get("doubtful") or b.get("gone"))


def stud_down(backs: list[dict], week: int) -> dict | None:
    """One NFL team's backs -> {"lead", "heir", "lead_share", "heir_share", "route"} or None (pure, no I/O).
    backs: [{"id", "name", "rank" (points a game over his last STUD_WINDOW played games, rank among RBs; None
    under STUD_MIN_GAMES), "lead_car" (his share of his team's backs' carries in his own last STUD_WINDOW played
    games, lead_share: the lead's 40% test, as the research measures it), "car"/"tgt" (share of the team's backs'
    carries/targets over the team's last 4 games: the heir's and the other backs' measure),
    "long_term" (reserve list or not with the team), "out" (listed Out), "doubtful", "pending" (hurt-pending:
    never ruled out), "gone" (traded or released), "missed" (straight team games missed, spikes.games_missed),
    "games" (the team's games this season before the week: a lead who has played none of them, missed >= games,
    was never the lead this season, as the research requires a game played before the week),
    "earlier" (already ruled out long-term in an earlier week of this season)}.
    Lead: week <= STUD_LAST_WEEK, rank <= STUD_RANK, lead_car >= KEY_SHARE["RB"], ruled out long-term (on a reserve
    list having played one of the team's last 3 games, or listed Out for a third straight game), not doubtful,
    not hurt-pending, not gone, not earlier. Heir: the healthy back with the most carries (ties: targets, id),
    every other healthy back under HEIR_OTHER_MAX and under HEIR_OTHER_REL x the heir's share."""
    if week > STUD_LAST_WEEK:
        return None
    leads = []
    for b in backs:
        rank, missed = b.get("rank"), b.get("missed")
        if rank is None or rank > STUD_RANK or (b.get("lead_car") or 0.0) < KEY_SHARE["RB"]:
            continue
        if b.get("gone") or b.get("earlier") or b.get("doubtful") or b.get("pending") or missed is None:
            continue
        if missed >= (b.get("games") or 0):
            continue
        if b.get("long_term") and missed <= 2:
            route = "reserve"
        elif b.get("out") and missed == 2:
            route = "out3"
        else:
            continue
        leads.append((b, route))
    if not leads:
        return None
    lead, route = max(leads, key=lambda x: (x[0].get("lead_car") or 0.0, x[0].get("tgt") or 0.0, str(x[0].get("id"))))
    healthy = [b for b in backs if b is not lead and _healthy_back(b)]
    if not healthy:
        return None
    healthy.sort(key=lambda b: (-(b.get("car") or 0.0), -(b.get("tgt") or 0.0), str(b.get("id"))))
    heir, hs = healthy[0], healthy[0].get("car") or 0.0
    if hs <= 0:
        return None
    for b in healthy[1:]:
        s = b.get("car") or 0.0
        if s >= HEIR_OTHER_MAX or s >= HEIR_OTHER_REL * hs:
            return None
    return {"lead": lead.get("id"), "heir": heir.get("id"), "lead_share": lead.get("lead_car"), "heir_share": hs,
            "route": route}


def backs_shares(d, team: str, week: int) -> dict:
    """{gsis: (carry share, target share)} of the team's backs' (RB) carries and targets over the team's last 4
    games before `week` (spikes.team_shares' window, backs only as the research counts them)."""
    weeks = [w for w in range(week - 1, 0, -1) if (team, w) in d.team][:STUD_WINDOW]
    car, tgt = defaultdict(float), defaultdict(float)
    for w in weeks:
        for r in d.by_team_week.get((team, w), []):
            if r.get("position") == "RB":
                car[r["player_id"]] += float(r.get("carries") or 0)
                tgt[r["player_id"]] += float(r.get("targets") or 0)
    tc, tt = sum(car.values()) or 1.0, sum(tgt.values()) or 1.0
    return {g: (car[g] / tc, tgt[g] / tt) for g in set(car) | set(tgt)}


def team_games(d, team: str, week: int) -> int:
    """The team's games this season before `week` (spikes.games_missed's weeks)."""
    return sum(1 for w in range(1, week) if (team, w) in (getattr(d, "team", None) or {}))


def lead_share(G: _Games, g: str, season: int, week: int) -> float:
    """His share of his team's backs' carries in his own last STUD_WINDOW played games before `week` (this
    season, then last season's to LAST_WEEK: rb_ranks' games), as the research's primary measures the lead
    (all_in_heir.py events). Not the team's last 4 games: a lead listed Out for a third straight game missed two
    of those, which would halve his share."""
    gs = G.at.get(g) or {}
    cur = sorted((k for k in gs if k[0] == season and k[1] < week), reverse=True)
    prev = sorted((k for k in gs if k[0] == season - 1 and k[1] <= LAST_WEEK), reverse=True)
    tw = getattr(G.h, "team_week", None) or {}
    num = den = 0.0
    for k in (cur + prev)[:STUD_WINDOW]:
        num += float(gs[k].get("car") or 0.0)
        den += float((tw.get((gs[k].get("team"), k[0], k[1])) or {}).get("rb_car") or 0.0)
    return num / den if den else 0.0


def rb_ranks(G: _Games, season: int, week: int) -> dict[str, int]:
    """{gsis: rank} among RBs on points a game over each one's last STUD_WINDOW played games before `week`
    (this season, then last season's to LAST_WEEK; STUD_MIN_GAMES+ games), the same measure for every RB: the
    pool is RBs with a game this season before the week, or (Weeks 1-4) last season."""
    vals = []
    for g, gs in G.at.items():
        cur = sorted(((k, v) for k, v in gs.items() if k[0] == season and k[1] < week), reverse=True)
        prev = sorted(((k, v) for k, v in gs.items() if k[0] == season - 1 and k[1] <= LAST_WEEK), reverse=True)
        pool = cur if cur else (prev if week <= 4 else [])
        if not pool or pool[0][1].get("pos") != "RB":
            continue
        last = [v for _, v in (cur + prev)[:STUD_WINDOW]]
        if len(last) >= STUD_MIN_GAMES:
            vals.append((-sum(float(v.get("pts") or 0.0) for v in last) / len(last), g))
    vals.sort()
    return {g: i + 1 for i, (_, g) in enumerate(vals)}


def earlier_ruled(team_weeks: list[int], played: set, week: int, reserve, report) -> bool:
    """Was he already ruled out long-term in an earlier week of this season (the research's first such week)?
    team_weeks: the team's game weeks this season; played: the weeks he played for the team; reserve(w) / report(w):
    his dated weekly-roster reserve flag and injury-report status for week w (None when not known)."""
    tw = sorted(w for w in team_weeks if w < week)
    for i, w in enumerate(tw):
        if w < 2 or w in played:
            continue
        before = tw[:i]
        if not any(x in played for x in before):
            continue
        if reserve(w) and any(x in played for x in before[-3:]):
            return True
        if (len(before) >= 2 and before[-1] not in played and before[-2] not in played and report(w) == "Out"
                and (len(before) < 3 or before[-3] in played)):
            return True
    return False


# ---------------------------------------------------------------------------
# Words
# ---------------------------------------------------------------------------
def reason(pos: str, rank: int, games: list[dict] | None, mates: list[dict] | None,
           spike_texts: list[str] | None = None, week: int | None = None, kicked: bool = False) -> str:
    """Why he's flagged, in words: a key teammate out, his first starter's workload, a snap or usage
    step-up (spikes.triggers' words), else our model's rank. The rank is this week's number: once his
    game this week has kicked off (kicked) it names the week ("for Week 14"), never "this week" for a
    game that is under way or over (owner, 14 Dec 2026: no view shows a played game as to come)."""
    key = [m for m in mates or [] if not m.get("doubt") and (m.get("share") or 0) >= KEY_SHARE.get(pos, 1)]
    if key:
        m = max(key, key=lambda x: x.get("share") or 0)
        gone = "gone" if "team" in str(m.get("status") or "") or "released" in str(m.get("status") or "") else "out"
        return f"Starter's role with {m['name']} {gone}"
    played = [g for g in games or [] if g.get("played")]
    snap = WORKLOAD_SNAP.get(pos)
    if played and snap is not None and (played[0].get("snap") or 0) >= snap \
            and not any((g.get("snap") or 0) >= snap for g in played[1:]):
        return "First starter's workload of his season"
    if spike_texts:
        return spike_texts[0]
    if kicked and week is not None:
        return f"Our numbers had him {pos}{rank} for Week {week}"
    return f"Our numbers have him {pos}{rank} this week"


def rate_text(pos: str) -> str:
    g = GROUP[pos]
    r = RATE[g]
    return (f"{GROUP_WORDS[g]} like this held a starter's workload in 3 of their next 4 games "
            f"{round(100 * r['held'])}% of the time; {round(100 * r['season'])}% became season-long starters.")


def price_bid(pr: dict, rookie: bool = False) -> int:
    """The price to win for his row: the 75th percentile of the class claims, the 90th for a rookie (ROOKIE_Q)."""
    return max(pr["chase"], pr["bid"]) if rookie else pr["bid"]


TIERS = ("best_add", "go_for_it")   # owner, 16 Dec 2026: the price-based all_in tier gave way to "Stud down, one heir"


def bid_text(pr: dict | None, faab_left: float, bid: int | None, starts: bool, free: bool,
             rookie: bool = False, from_week: int | None = None) -> tuple[str, int | None]:
    """(words, chase) for the band. bid: his Best adds bid after the Go for it rule (bid_value.go_for_it_bid), or
    None when he doesn't start for me now or isn't worth a bid to my goals. Each number appears once. A rookie's
    price is already the 90th percentile: no "if others chase" figure above it."""
    if free:
        return "Free to add now", None
    if pr is None:
        return "Too few claims like this here to price him", None
    target = price_bid(pr, rookie)
    if from_week is not None:
        # He starts for me only from a later week: his ordinary bid, no price to win (the raise is for now).
        lead = f"Starts for you from Week {from_week}"
        return (f"{lead}; bid ${bid}" if bid else f"{lead}; goes for about ${target}"), None
    if bid is None:
        why = "he wouldn't start for you now" if not starts else "not worth a bid to your season now"
        return f"Goes for about ${target}; {why}", None
    cap = int(math.floor(max(0.0, faab_left or 0.0)))
    if bid <= 0:
        return "No FAAB left to bid", None
    txt = f"Bid ${bid}" + (" (all your FAAB)" if bid >= cap and bid < target else "")
    if rookie:
        return txt, None
    chase = min(max(pr["chase"], pr["bid"]), cap)
    if chase > bid:
        txt += f"; ${chase} if others chase"
        return txt, chase
    return txt, None


def basis_text(pr: dict | None, pos: str, shown: str = "", rookie: bool = False) -> str | None:
    """Where the price comes from, in words; the median only when the band doesn't already say that figure
    (shown: the band's bid words), so no dollar figure appears twice."""
    if not pr:
        return None
    g = GROUP[pos]
    what = "the week they first ranked as starters" if pr["basis"] == "first" else "a week our model rated them starters"
    txt = f"Price from {pr['n']} {'RBs' if g == 'RB' else 'receivers'} claimed here in {what}"
    import re
    if f"${pr['median']}" not in re.findall(r"\$\d+", shown):
        txt += f": half went for ${pr['median']} or less"
    if rookie:
        txt += "; a rookie's price is what 9 in 10 of them went for or less"
    return txt + "."


# ---------------------------------------------------------------------------
# This week's rows
# ---------------------------------------------------------------------------
def find(free_agents: list[dict], week_values: list[tuple], counts: dict[str, float],
         earlier: dict[tuple, int], season: int, prices: dict[str, dict | None], faab_left: float,
         targets: dict[str, dict] | None = None, bid_of=None, heir_max: float | None = None,
         all_in: dict | None = None, stud: dict | None = None) -> list[dict]:
    """This week's Go for it rows: rookies first (the higher-ceiling mark), then RBs.
    free_agents: [{"player_id", "name", "pos", "team", "games", "mates", "spikes", "availability", "rookie"}]
    (RB/WR/TE free agents; anything else is ignored); week_values: [(pid, pos, value)] for every player this week
    (the cut is among all players, rostered or not); earlier: first_weeks of this season's earlier weeks; prices:
    {group: price()}; targets: {pid: his Best adds row} (whether he starts for me now, and the drop);
    bid_of(pid, price to win) -> his Best adds bid after the Go for it rule, or None (waivers.go_for_it_rows: it
    applies bid_value.go_for_it_bid to his row). Without bid_of, a starter-now row bids the capped price.
    A rookie's price to win is the 90th percentile (price_bid). heir_max: the top winning bid on this league's
    past reserve-list heir claims (heir_bids), for an RB heir's line; all_in: all_in_record (the panel's facts);
    stud: {player_id: stud_heir_text()} for this build's triggered heirs (display only: "stud_heir" on his row).
    A row's tier is always "go_for_it" (never set from a price)."""
    rk = ranks(week_values, counts)
    out = []
    for fa in free_agents:
        pid, pos = str(fa["player_id"]), fa.get("pos")
        if pos not in POSITIONS or pid not in rk or (season, pid) in earlier:
            continue
        row = (targets or {}).get(pid) or {}
        # Go for it only when he'd play for me (owner, 16 Dec 2026: "can't be go for it when they wouldn't start
        # for me. Then they're just the top add"): a week left where he is in my best lineup (his Best adds
        # row's weeks_in_lineup, rule 8's test). Anyone else stays an ordinary Best add.
        in_weeks = [x["week"] for x in row.get("weeks_in_lineup") or [] if x.get("in")]
        if not in_weeks:
            continue
        starts = (row.get("importance") or {}).get("class") == "starter now"
        free = ((fa.get("availability") or row.get("availability") or {}).get("status") == "free_agent")
        rookie = bool(fa.get("rookie"))
        pr = prices.get(GROUP[pos])
        bid = None
        if pr is not None and not free:
            target = price_bid(pr, rookie)
            if starts:
                bid = bid_of(pid, target) if bid_of is not None else min(target, int(math.floor(max(0.0, faab_left or 0.0))))
            elif bid_of is not None:
                bid = bid_of(pid, target)      # a later starter: his Best adds bid as it stands (never raised)
        words, chase = bid_text(pr, faab_left, bid, starts, free, rookie, from_week=None if starts else in_weeks[0])
        heir = heir_text(heir_max) if heir_mate(pos, fa.get("mates")) else None
        basis = basis_text(pr, pos, " ".join(x for x in (words, heir) if x), rookie)
        shown = " ".join(x for x in (words, heir, basis) if x)
        why = reason(pos, rk[pid], fa.get("games"), fa.get("mates"), fa.get("spikes"), fa.get("week"), fa.get("played"))
        # The words once his game kicks off, for a page read after the build (index.html goForItBand, the page's clock)
        after = reason(pos, rk[pid], fa.get("games"), fa.get("mates"), fa.get("spikes"), fa.get("week"), True)
        out.append({
            "player_id": pid, "name": fa.get("name"), "pos": pos, "team": fa.get("team"), "rank": rk[pid],
            "why": why, **({"why_after": after, "week_ko": fa.get("week_ko")} if after != why and fa.get("week_ko") else {}),
            "rate": rate_text(pos), "risk": LOSE_ROLE, "starts_for_me": starts, "free": free,
            "price": pr, "bid": bid, "chase": chase, "bid_text": words, "basis": basis,
            "rookie": rookie, "mark": ROOKIE_MARK if rookie else None, "upside": ROOKIE_TEXT if rookie else None,
            "heir": heir, "all_in": all_in_text(all_in, faab_left, bid, shown),
            "drop": (row.get("drop") or {}).get("name"),
            "weeks_in_lineup": row.get("weeks_in_lineup"),
            "tier": "go_for_it",
            "kickoff_utc": (fa.get("availability") or row.get("availability") or {}).get("kickoff_utc"),
        })
        if pid in (stud or {}):
            out[-1]["stud_heir"] = stud[pid]
    # Rookies first (the higher ceiling), then RBs (the class the league fights over), then how far inside his
    # position's cut he ranks
    out.sort(key=lambda r: (not r["rookie"], r["pos"] != "RB", r["rank"] / max(1.0, counts.get(r["pos"], 1.0))))
    return out
