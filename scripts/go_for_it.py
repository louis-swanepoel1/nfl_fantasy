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
Measured (league-wide 2021-26, first firing): held a starter's workload in 3 of his next 4 games 58% of the
time against 8% for all free agents (RB 60%, WR/TE 58%), a season-long starter 21% (RB 23%, WR/TE 20%);
about 4 in 10 lose the role within a month (RATE below).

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
RATE = {"RB": {"held": 0.60, "season": 0.23}, "WR/TE": {"held": 0.58, "season": 0.20}}
LOSE_ROLE = "About 4 in 10 lose the role within a month."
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


def price(entry: dict | None) -> dict | None:
    """{"median", "bid", "chase", "n", "basis"} from a class's bids, or None with too few."""
    bids = (entry or {}).get("bids") or []
    if len(bids) < MIN_CLAIMS:
        return None
    return {"median": int(round(quantile(bids, 0.5))), "bid": int(round(quantile(bids, BID_Q))),
            "chase": int(round(quantile(bids, CHASE_Q))), "n": len(bids), "basis": entry.get("basis")}


def capped(pr: dict, faab_left: float) -> tuple[int, int]:
    """(bid, chase) capped at my FAAB left (whole dollars)."""
    cap = int(math.floor(max(0.0, faab_left or 0.0)))
    return min(pr["bid"], cap), min(max(pr["chase"], pr["bid"]), cap)


# ---------------------------------------------------------------------------
# Words
# ---------------------------------------------------------------------------
def reason(pos: str, rank: int, games: list[dict] | None, mates: list[dict] | None,
           spike_texts: list[str] | None = None) -> str:
    """Why he's flagged, in words: a key teammate out, his first starter's workload, a snap or usage
    step-up (spikes.triggers' words), else our model's rank."""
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
    return f"Our numbers have him {pos}{rank} this week"


def rate_text(pos: str) -> str:
    g = GROUP[pos]
    r = RATE[g]
    return (f"{GROUP_WORDS[g]} like this held a starter's workload in 3 of their next 4 games "
            f"{round(100 * r['held'])}% of the time; {round(100 * r['season'])}% became season-long starters.")


def bid_text(pr: dict | None, faab_left: float, bid: int | None, starts: bool, free: bool) -> tuple[str, int | None]:
    """(words, chase) for the band. bid: his Best adds bid after the Go for it rule (bid_value.go_for_it_bid), or
    None when he doesn't start for me now or isn't worth a bid to my goals. Each number appears once."""
    if free:
        return "Free to add now", None
    if pr is None:
        return "Too few claims like this here to price him", None
    if bid is None:
        why = "he wouldn't start for you now" if not starts else "not worth a bid to your season now"
        return f"Goes for about ${pr['bid']}; {why}", None
    cap = int(math.floor(max(0.0, faab_left or 0.0)))
    if bid <= 0:
        return "No FAAB left to bid", None
    chase = min(max(pr["chase"], pr["bid"]), cap)
    txt = f"Bid ${bid}" + (" (all your FAAB)" if bid >= cap and bid < pr["bid"] else "")
    if chase > bid:
        txt += f"; ${chase} if others chase"
        return txt, chase
    return txt, None


def basis_text(pr: dict | None, pos: str, shown: str = "") -> str | None:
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
    return txt + "."


# ---------------------------------------------------------------------------
# This week's rows
# ---------------------------------------------------------------------------
def find(free_agents: list[dict], week_values: list[tuple], counts: dict[str, float],
         earlier: dict[tuple, int], season: int, prices: dict[str, dict | None], faab_left: float,
         targets: dict[str, dict] | None = None, bid_of=None) -> list[dict]:
    """This week's Go for it rows, RBs first.
    free_agents: [{"player_id", "name", "pos", "team", "games", "mates", "spikes", "availability"}] (RB/WR/TE
    free agents; anything else is ignored); week_values: [(pid, pos, value)] for every player this week (the
    cut is among all players, rostered or not); earlier: first_weeks of this season's earlier weeks; prices:
    {group: price()}; targets: {pid: his Best adds row} (whether he starts for me now, and the drop);
    bid_of(pid, price to win) -> his Best adds bid after the Go for it rule, or None (waivers.go_for_it_rows: it
    applies bid_value.go_for_it_bid to his row). Without bid_of, a starter-now row bids the capped price."""
    rk = ranks(week_values, counts)
    out = []
    for fa in free_agents:
        pid, pos = str(fa["player_id"]), fa.get("pos")
        if pos not in POSITIONS or pid not in rk or (season, pid) in earlier:
            continue
        row = (targets or {}).get(pid) or {}
        starts = (row.get("importance") or {}).get("class") == "starter now"
        free = ((fa.get("availability") or row.get("availability") or {}).get("status") == "free_agent")
        pr = prices.get(GROUP[pos])
        bid = None
        if pr is not None and starts and not free:
            bid = bid_of(pid, pr["bid"]) if bid_of is not None else capped(pr, faab_left)[0]
        words, chase = bid_text(pr, faab_left, bid, starts, free)
        out.append({
            "player_id": pid, "name": fa.get("name"), "pos": pos, "team": fa.get("team"), "rank": rk[pid],
            "why": reason(pos, rk[pid], fa.get("games"), fa.get("mates"), fa.get("spikes")),
            "rate": rate_text(pos), "risk": LOSE_ROLE, "starts_for_me": starts, "free": free,
            "price": pr, "bid": bid, "chase": chase, "bid_text": words, "basis": basis_text(pr, pos, words),
            "drop": (row.get("drop") or {}).get("name"),
            "kickoff_utc": (fa.get("availability") or row.get("availability") or {}).get("kickoff_utc"),
        })
    # RBs first (the class the league fights over), then how far inside his position's cut he ranks
    out.sort(key=lambda r: (r["pos"] != "RB", r["rank"] / max(1.0, counts.get(r["pos"], 1.0))))
    return out
