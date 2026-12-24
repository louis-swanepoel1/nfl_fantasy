"""Playoff, bye and title odds for the fantasy league (standard library only).

Simulates the rest of the regular season week by week, then the playoffs:
- Each team's score in a week is drawn from its projected lineup: the best
  lineup its current roster can field that week (byes removed), each player's
  mean and variance from his own distribution (sim.py), plus the covariance of
  teammates and opponents in the same NFL game. A team total is the sum of nine
  such players, so it is drawn as a normal with that mean and variance (the
  matchup backtest showed team totals inside their 10-90 range ~85-90% of the
  time; see reports/sim_calibration.md).
- A team's strength for the rest of the season is itself uncertain (injuries,
  trades, waiver pickups): each simulated season draws one offset per team,
  N(0, TAU^2) points a week, shared by all its weeks. TAU was chosen on
  2023-2024 league seasons (scripts/league_backtest.py) and measured on
  2023-26 (reports/stage4_league_odds.md: level between 24 and 60).
- Head-to-head games from Sleeper's schedule (matchup_id pairs); with
  league_average_match every team also plays the league median each week.
- Standings: wins (ties half), then points for (Sleeper's tiebreakers).
  The top playoff_teams make the bracket; with 6 teams the top 2 get byes.
  Rounds are one week each from playoff_week_start, re-seeded after each round
  when playoff_seed_type is 1 (top seed plays the lowest left), otherwise the
  fixed bracket (1 v winner of 4/5, 2 v winner of 3/6).

    league_sim.simulate(teams, schedule, results, dists, settings, n=10000, seed=7, my=11)
    league_sim.league_block(...)   # for model.build_board
"""
from __future__ import annotations

import bisect
import json
import math
import random
from collections import defaultdict

import lineup as LU
import sim
import status as AV

TAU = 48.0              # points a week: season-long strength uncertainty. Measured (Stage 4, 22 Dec 2026,
                        # reports/stage4_league_odds.md): level between 24 and 60 on this league 2023-26; stays.
BLEND = 0.5             # share of the gap between scoring so far and projection kept (see blend_form).
                        # Measured (Stage 4): level between 0 and 0.75 at TAU 36+; stays.
# The coming week drawn as the matchup card does: no strength offset and no form blend in the first week of
# the schedule (a week under way already is: `live`). Off = today. Stage 4's SWL-3 variant: this week's
# median-game Brier 0.2357 v 0.2412 (z 2.0), head to head 0.2353 v 0.2400 (z 1.0), season odds level.
# A diagnostic in that run, so it changes only on the owner's word.
NOW_AS_CARD = False
# Redo R3 (owner, 23 Dec 2026: "It must be derived from data"; reports/redo_r3_odds_keepers.md,
# reports/derivation_protocol.md). Off = today's odds exactly. On, the three derived settings serve together:
#   TAU 30 and BLEND 0.125: the pooled optimum on this league's 2023-25 (also the pick of 2023-25 for 2026 and the
#   median of the bootstrap optima; 68% TAU 18-54, BLEND 0-0.375). Against 48 / 0.5: season odds +0.7 points of
#   skill (z 0.5), 2026 playoff odds z 1.0, this week's games Brier 0.2367 v 0.2408 (z 3.3): sound path.
#   The card form through Week 12 (CARD_LAST_WEEK_R3): the coming week drawn with no offset and no form blend,
#   Brier -0.0031 (z 1.8) on weeks 1-12; in Weeks 13-14 it is worse (+0.0103, z -1.8; the cell differs by 2.3 SE),
#   so from Week 13 the week is drawn as today. Playoff weeks (bracket_block) take the two constants only.
# A switch changes only on the owner's word.
# ON (owner, 23 Dec 2026, option card: "Switch on"; reports/redo_r3_odds_keepers.md).
DERIVED_R3 = True
TAU_R3 = 30.0
BLEND_R3 = 0.125
CARD_LAST_WEEK_R3 = 12


def odds_tau() -> float:
    return TAU_R3 if DERIVED_R3 else TAU


def odds_blend() -> float:
    return BLEND_R3 if DERIVED_R3 else BLEND


def card_now(week) -> bool:
    """Is a schedule starting at `week` drawn with its first week as the matchup card?"""
    return bool(NOW_AS_CARD or (DERIVED_R3 and week is not None and int(week) <= CARD_LAST_WEEK_R3))


# ---------------------------------------------------------------------------
# A team's score distribution in one week
# ---------------------------------------------------------------------------
def player_moments(pos: str, proj: float, p_play: float, params: dict,
                   dnp_factor: float = 1.0) -> tuple[float, float]:
    """Mean and variance of a player's points, including the zero if he sits.

    The raw chance of playing by default: best_lineup is the manager, so a ruled-out player is
    benched there, not discounted again. dnp_factor (params["lineup_dnp_factor"]) is only for a
    starter set in Sleeper (live_dist): fitted on final lineups, so it holds until he scores."""
    pc = _pieces(pos, proj, p_play, params)
    if pc is None:
        return 0.0, 0.0
    pp, e1, e2 = pc
    pp = 1.0 - (1.0 - pp) * dnp_factor
    mean = pp * e1
    return mean, max(pp * e2 - mean * mean, 0.0)


def _pieces(pos: str, proj: float, p_play: float, params: dict) -> tuple[float, float, float] | None:
    """(chance he takes the field, mean and second moment of his points if he plays), or None."""
    m = sim._marginal(pos, params)
    if m is None or proj is None:
        return None
    q = m.healthy(proj)
    return sim.play_prob(p_play, m.dnp(proj)), sum(q) / len(q), sum(x * x for x in q) / len(q)


def covered_moments(starters: list[tuple], bench: list[tuple], params: dict,
                    settings: dict | None = None, free_agents: list[tuple] | None = None) -> list[tuple[float, float]]:
    """Each starter slot's (mean, variance) with his cover (sim.cover_plan, the one rule): in the
    share of the draws where he sits that managers don't leave him in (1 - lineup_dnp_factor), his
    best sound bench player's points; else 0.
    starters: [(slot, pos, proj, chance of playing, locked)]; bench: sound candidates
    [(pos, proj, chance of playing, locked)]. A locked starter gets no cover; a starter without a
    distribution gets None. free_agents: the last resort, in the same form (sound, addable before
    their game: the caller's filter): a starter with no bench cover takes the best one who fits his
    slot (sim.fa_cover_plan), in sim.fa_share of the draws where he sits."""
    share = max(0.0, 1.0 - params.get("lineup_dnp_factor", 1.0))
    pieces = [_pieces(pos, proj, pp, params) for _, pos, proj, pp, _ in starters]
    st = [{"key": i, "slot": s[0], "sit": 1.0 - pc[0], "locked": s[4]}
          for i, (s, pc) in enumerate(zip(starters, pieces)) if pc is not None and share > 0]
    bm = [player_moments(pos, proj, pp, params) for pos, proj, pp, _ in bench]
    bn = [{"key": j, "pos": b[0], "worth": bm[j][0], "locked": b[3]} for j, b in enumerate(bench)]
    plan = sim.cover_plan(st, bn, settings) if st and bn else {}
    fplan, fm = {}, []
    if free_agents and st:
        fm = [player_moments(pos, proj, pp, params) for pos, proj, pp, _ in free_agents]
        left = [{**x, "out_now": starters[x["key"]][3] == 0} for x in st if x["key"] not in plan]
        fa = [{"key": j, "pos": f[0], "worth": fm[j][0]} for j, f in enumerate(free_agents) if not f[3]]
        fplan = sim.fa_cover_plan(left, fa)
    fshare = sim.fa_share(params)
    out = []
    for i, pc in enumerate(pieces):
        if pc is None:
            out.append(None)          # no distribution: the caller's own numbers stand
            continue
        pp, e1, e2 = pc
        mean, m2 = pp * e1, pp * e2
        if i in plan or i in fplan:
            mb, vb = bm[plan[i]] if i in plan else fm[fplan[i]]
            w = (1.0 - pp) * (share if i in plan else fshare)
            mean += w * mb
            m2 += w * (vb + mb * mb)
        out.append((mean, max(m2 - mean * mean, 0.0)))
    return out


_OUT_LATER: dict = {}      # status string -> status.expected_out, asked once each (league odds: a hot loop)


def week_play_prob(p: dict, week: int, current: int) -> float:
    """This week: the injury-report chance. Later weeks: a player listed out or
    doubtful now counts half (return date unknown); everyone else is expected back."""
    if week == current:
        return p.get("p_play", 1.0)
    st = p.get("status")
    try:
        out = _OUT_LATER[st]
    except KeyError:
        out = AV.expected_out(st)
        if len(_OUT_LATER) < 256:
            _OUT_LATER[st] = out
    except TypeError:          # not a string at all: the table's answer, not remembered
        out = AV.expected_out(st)
    return 0.5 if out or p.get("p_play", 1.0) < 0.3 else 1.0


def best_lineup(players: list[dict], slots: list[str], week: int, byes: dict, current: int,
                params: dict, settings: dict | None = None, locked: set | None = None,
                cover: bool = True, free_agents: list[dict] | None = None) -> list[tuple[dict, float, float]]:
    """The highest-expected lineup this roster can field in `week`:
    [(player, mean, variance)] in seating order (the one lineup rule, lineup.pick: the most
    restrictive slot first). Only players worth more than 0 that week are candidates.
    With cover (the default), each starter's mean and variance include his cover in the draws
    where he sits (covered_moments): the best sound bench player who fits his slot. This week a
    sound sub has no listing and a 50%+ chance (status.sub_sound); in later weeks, nobody listed
    out or doubtful now. locked: teams whose game this week has kicked off (this week only).
    free_agents: players on no roster (as `players`), the last-resort cover for a starter with no
    bench cover: sound by the same rule as the bench, not on bye, and this week not kicked off."""
    cand = []
    for p in players:
        if p.get("team") is None or week in byes.get(p["team"], ()):
            continue
        wpp = week_play_prob(p, week, current)
        mean, var = player_moments(p["pos"], p["proj"], wpp, params)
        if mean > 0:
            cand.append((p, mean, var, wpp))
    picks = LU.pick(slots, [c[0]["pos"] for c in cand], [c[1] for c in cand])   # the index form: a hot loop
    order = [j for j in LU.fill_order(slots) if picks[j] >= 0]
    if not cover:
        return [cand[picks[j]][:3] for j in order]
    lk = set(locked or ()) if week == current else set()
    on = {picks[j] for j in order}
    bench = [(c[0]["pos"], c[0]["proj"], c[3], c[0]["team"] in lk) for k, c in enumerate(cand) if k not in on
             and (AV.sub_sound(c[0].get("status"), c[3]) if week == current else c[3] >= 1.0)]
    fas = []
    for p in free_agents or ():
        if p.get("team") is None or week in byes.get(p["team"], ()) or p["team"] in lk:
            continue
        wpp = week_play_prob(p, week, current)
        if AV.sub_sound(p.get("status"), wpp) if week == current else wpp >= 1.0:
            fas.append((p["pos"], p["proj"], wpp, False))
    mom = covered_moments([(slots[j], cand[picks[j]][0]["pos"], cand[picks[j]][0]["proj"], cand[picks[j]][3],
                            cand[picks[j]][0]["team"] in lk) for j in order], bench, params, settings, fas)
    return [cand[picks[j]][:3] if mv is None else (cand[picks[j]][0], mv[0], mv[1]) for j, mv in zip(order, mom)]


def team_dist(players: list[dict], slots: list[str], week: int, byes: dict, current: int,
              params: dict, team_opp: dict | None = None, settings: dict | None = None,
              locked: set | None = None, free_agents: list[dict] | None = None) -> tuple[float, float]:
    """(mean, sd) of a team's total in `week`, with same-game covariance and each starter's cover
    (best_lineup). settings: the league's "settings" (AutoSubs); locked: teams kicked off this week;
    free_agents: the last-resort cover (best_lineup)."""
    lu = best_lineup(players, slots, week, byes, current, params, settings=settings, locked=locked,
                     free_agents=free_agents)
    corr = params.get("corr", {})
    mean = sum(m for _, m, _ in lu)
    var = sum(v for _, _, v in lu)
    opp = team_opp or {}
    for i in range(len(lu)):
        for j in range(i + 1, len(lu)):
            a, b = lu[i][0], lu[j][0]
            k = sim.pair_key({**a, "opp": opp.get(a["team"])}, {**b, "opp": opp.get(b["team"])})
            if k and k in corr:
                var += 2 * corr[k] * math.sqrt(lu[i][2] * lu[j][2])
    return mean, math.sqrt(max(var, 1.0))


def live_dist(m: dict, by_id: dict, played: set, params: dict, sleeper_players: dict | None = None,
              started: set | dict | None = None, fallback: dict | None = None, slots: list | None = None,
              settings: dict | None = None, free_agents: list[dict] | None = None) -> tuple[float, float] | None:
    """This week's (mean, sd) for a team from its Sleeper matchup once games have started: points
    already scored by starters whose NFL game is over (`played`) are fixed, the rest are projected.
    Owner, 30 Nov: the season odds had Week 12 a 46% coin flip while the live matchup was 99.9%.

    Every starter's points count once his game is over, with or without a matrix value (his team
    from by_id, else sleeper_players). A starter whose game has kicked off (`started`: teams, or
    {team: share of the game left} as sim.game_left gives it) is locked: his points so far count,
    plus the unplayed share of his distribution, nothing more if Sleeper now lists him out (the
    same rule as sim.simulate_matchup). With a plain set of teams the clock is unknown, so the
    share left is what his healthy mean still lacks over his points so far. Starters still to
    play: valued ones from their distribution with lineup_dnp_factor; unvalued ones at fallback
    points ({Sleeper id: points}), else 0. Points already scored are never dropped.
    slots (the league's starting slots, as Sleeper's starters follow them) and settings: valued
    starters still to play are covered from the bench (covered_moments, the rule simulate_matchup
    follows through sim.attach_covers): their raw chance, and in the draws where they sit the
    best sound bench player whose game hasn't kicked off (or 0) for 1 - lineup_dnp_factor of them;
    with no bench cover, the best sound free agent (free_agents, as by_id's values) whose game
    hasn't kicked off, for sim.fa_share of them."""
    raw = list(m.get("starters") or [])
    slot_of = {x: sl for x, sl in zip(raw, slots or []) if x and x != "0"} if slots and len(raw) == len(slots) else {}
    starters = [x for x in raw if x and x != "0"]
    pts = m.get("players_points") or {}
    if not starters or not played:
        return None
    sps = sleeper_players or {}
    clock = started if isinstance(started, dict) else {}
    under_way = set(started or ()) - set(played)
    dnp_factor = params.get("lineup_dnp_factor", 1.0)
    fb = fallback or {}
    mean, var, fixed = 0.0, 0.0, 0
    pending = []                 # valued starters still to play, with a slot: covered from the bench
    for pid in starters:
        p = by_id.get(pid)
        sp = sps.get(pid) or {}
        team = p.get("team") if p else sim.nflverse_team(sp.get("team") or (pid if pid.isalpha() else None))
        so_far = float(pts.get(pid) or 0.0)
        if team in played or (team is None and so_far):     # no team known: his points say he played
            mean += so_far
            fixed += 1
            continue
        if team in under_way:
            fixed += 1
            if AV.is_out_now(sp.get("injury_status")):
                mean += so_far                                  # ruled out after kickoff: no more points
                continue
            mk = sim._marginal(p["pos"], params) if p else None
            if mk is None or p.get("proj") is None:
                full = float(fb.get(pid) or 0.0)
                left = clock.get(team)
                mean += so_far + (full * left if left is not None else max(0.0, full - so_far))
                continue
            q = mk.healthy(p["proj"])
            e1 = sum(q) / len(q)
            e2 = sum(x * x for x in q) / len(q)
            left = clock.get(team)
            if left is None:
                left = max(0.0, 1.0 - so_far / e1) if e1 > 0 else 0.0
            left = min(1.0, max(0.0, left))
            if so_far:
                pp = 1.0                                        # he has scored, so he's playing
            else:
                pp = 1.0 - (1.0 - sim.play_prob(p.get("p_play", 1.0), mk.dnp(p["proj"]))) * dnp_factor
            # A DEF's live score isn't cumulative: it moves from his distribution to the live score.
            base = so_far * (1.0 - left) if p["pos"] == "DEF" else so_far
            mu = pp * (base + left * e1)
            mean += mu
            var += max(pp * (base * base + 2 * base * left * e1 + left * left * e2) - mu * mu, 0.0)
        elif p and pid in slot_of:
            pending.append(p)                                   # covered below, all at once
        elif p:
            mu, v = player_moments(p["pos"], p["proj"], p.get("p_play", 1.0), params, dnp_factor)
            mean += mu
            var += v
        else:
            mean += float(fb.get(pid) or 0.0)
    if not fixed:
        return None
    if pending:
        on, gone = set(starters), set(played) | under_way
        bench = [(b["pos"], b["proj"], b.get("p_play", 1.0), b.get("team") in gone) for b in by_id.values()
                 if b["id"] not in on and b.get("team") and b.get("proj") is not None
                 and AV.sub_sound(AV.more_serious(b.get("status"), (sps.get(b["id"]) or {}).get("injury_status")),
                                  b.get("p_play", 1.0))]
        fas = [(f["pos"], f["proj"], f.get("p_play", 1.0), False) for f in free_agents or ()
               if f.get("team") and f["team"] not in gone and f.get("proj") is not None
               and AV.sub_sound(AV.more_serious(f.get("status"), (sps.get(f["id"]) or {}).get("injury_status")),
                                f.get("p_play", 1.0))]
        for mv in covered_moments([(slot_of[p["id"]], p["pos"], p["proj"], p.get("p_play", 1.0), False)
                                      for p in pending], bench, params, settings, fas):
            if mv is not None:
                mean += mv[0]
                var += mv[1]
    return mean, math.sqrt(max(var, 1.0))


# ---------------------------------------------------------------------------
# Simulating the season
# ---------------------------------------------------------------------------
def standings(results: list[dict], teams: list, median: bool) -> tuple[dict, dict]:
    """Wins and points for from finished weeks: [{"pairs": [(a, b)], "points": {rid: pts}}]."""
    wins = {t: 0.0 for t in teams}
    pf = {t: 0.0 for t in teams}
    for wk in results:
        pts = wk["points"]
        for t in teams:
            pf[t] += pts.get(t, 0.0)
        for a, b in wk["pairs"]:
            pa, pb = pts.get(a, 0.0), pts.get(b, 0.0)
            wins[a] += 1.0 if pa > pb else 0.5 if pa == pb else 0.0
            wins[b] += 1.0 if pb > pa else 0.5 if pa == pb else 0.0
        if median and pts:
            vals = sorted(pts.get(t, 0.0) for t in teams)
            k = len(vals)
            med = (vals[(k - 1) // 2] + vals[k // 2]) / 2
            for t in teams:
                wins[t] += 1.0 if pts.get(t, 0.0) > med else 0.0
    return wins, pf


def _fixed_order(size: int) -> list[int]:
    """Standard bracket order of seeds, e.g. 8 -> [1, 8, 4, 5, 2, 7, 3, 6]."""
    order = [1]
    while len(order) < size:
        m = len(order) * 2
        order = [x for s in order for x in (s, m + 1 - s)]
    return order


def playoffs(seeds: list, scores, s: int, reseed: bool, log: list | None = None) -> tuple[object, list]:
    """Champion and who played round 1. scores(round_index, team, s) -> points.
    log: if given, each game is appended as (round_index, a, b, winner)."""
    def play(rnd, a, b):
        w = a if scores(rnd, a, s) >= scores(rnd, b, s) else b
        if log is not None:
            log.append((rnd, a, b, w))
        return w

    n = len(seeds)
    size = 1
    while size < n:
        size *= 2
    seed_of = {t: i + 1 for i, t in enumerate(seeds)}
    rnd = 0
    if reseed:
        byes = size - n
        alive = list(seeds[:byes])
        first = seeds[byes:]
        # Round 1: the non-bye seeds, high v low.
        winners = []
        lo = list(first)
        while lo:
            a, b = lo.pop(0), lo.pop() if len(lo) else None
            if b is None:
                winners.append(a)
                continue
            winners.append(play(rnd, a, b))
        alive += winners
        rnd += 1
        while len(alive) > 1:
            alive.sort(key=seed_of.get)
            nxt = []
            while alive:
                a = alive.pop(0)
                b = alive.pop() if alive else None
                nxt.append(a if b is None else play(rnd, a, b))
            alive = nxt
            rnd += 1
        return alive[0], first
    slots = [seeds[x - 1] if x <= n else None for x in _fixed_order(size)]
    first = [t for i in range(0, size, 2) for t in slots[i:i + 2] if slots[i] and slots[i + 1]]
    while len(slots) > 1:
        nxt = []
        for i in range(0, len(slots), 2):
            a, b = slots[i], slots[i + 1]
            if a is None or b is None:
                nxt.append(a or b)
            else:
                nxt.append(play(rnd, a, b))
        slots = nxt
        rnd += 1
    return slots[0], first


def blend_form(teams: list, results: list[dict], dists: dict, blend: float) -> dict:
    """Move each team's projected strength part of the way toward how it has
    actually scored: relative to the league, mean += blend x (points a week so
    far - projected points a week). Rosters frozen at today miss what the
    standings already show (who manages actively, who is hurt)."""
    if not blend or not results:
        return dists
    so_far = {t: sum(wk["points"].get(t, 0.0) for wk in results) / len(results) for t in teams}
    proj = {t: [d[t][0] for d in dists.values() if t in d] for t in teams}
    proj = {t: sum(v) / len(v) if v else 0.0 for t, v in proj.items()}
    lo, lp = sum(so_far.values()) / len(teams), sum(proj.values()) / len(teams)
    shift = {t: blend * ((so_far[t] - lo) - (proj[t] - lp)) for t in teams}
    return {w: {t: (mu + shift.get(t, 0.0), sd) for t, (mu, sd) in d.items()} for w, d in dists.items()}


CF_KEYS = ("playoff", "title", "last")


def _extras(my, schedule: list[dict], my_week: dict, my_made: list, my_title: list, my_last: list,
            my_po: list, my_wins: list, w_now: float, n: int, start: int, median: bool,
            my_med: dict | None = None, cf: dict | None = None) -> dict:
    """One team's view of a simulation: its win path, what each remaining week's game does to
    its playoff, title and last-place odds, and the same for its playoff-week games."""
    out = {"path": win_path(my_wins, w_now, my_made, my_last, len(schedule) * (2 if median else 1))}
    swing = []
    for wk in schedule:
        if wk["week"] not in my_week:
            continue
        opp, res = my_week[wk["week"]]
        nw = sum(res)
        nl = n - nw

        def cond(flags, want):
            k = sum(f for f, r in zip(flags, res) if r == want)
            return round(k / (nw if want else nl), 4) if (nw if want else nl) else None
        swing.append({"week": wk["week"], "opponent": opp, "win_prob": round(nw / n, 3),
                      "playoff_if_win": cond(my_made, 1.0), "playoff_if_lose": cond(my_made, 0.0),
                      "title_if_win": cond(my_title, 1.0), "title_if_lose": cond(my_title, 0.0),
                      "last_if_win": cond(my_last, 1.0), "last_if_lose": cond(my_last, 0.0)})
        # What one win point that week does to my odds, by the exact counterfactual (simulate's cf).
        g = (cf or {}).get(wk["week"]) or {}
        if "h" in g:
            swing[-1]["gap_h"] = {k_: round(v / n, 4) for k_, v in zip(CF_KEYS, g["h"])}
        mres = (my_med or {}).get(wk["week"])
        if mres:                         # my chance of beating that week's league median (stakes)
            swing[-1]["median_prob"] = round(sum(mres) / n, 3)
            if "m" in g:
                swing[-1]["gap_m"] = {k_: round(v / n, 4) for k_, v in zip(CF_KEYS, g["m"])}
    out["swing"] = swing
    # Playoff weeks: how often I play (either bracket) and what a win or loss does to my
    # title and last-place odds (the toilet bowl's loser advances toward last).
    po = []
    for r in range(3):
        res = my_po[r]
        idx_w = [k for k, x in enumerate(res) if x == 1.0]
        idx_l = [k for k, x in enumerate(res) if x == 0.0]
        if not idx_w and not idx_l:
            continue
        c = lambda flags, ids: round(sum(flags[k] for k in ids) / len(ids), 4) if ids else None  # noqa: E731
        po.append({"week": start + r, "p_play": round((len(idx_w) + len(idx_l)) / n, 4),
                   "win_prob": round(len(idx_w) / max(len(idx_w) + len(idx_l), 1), 3),
                   "title_if_win": c(my_title, idx_w), "title_if_lose": c(my_title, idx_l),
                   "last_if_win": c(my_last, idx_w), "last_if_lose": c(my_last, idx_l)})
    out["playoff_swing"] = po
    return out


def simulate(teams: list, schedule: list[dict], results: list[dict], dists: dict, settings: dict,
             n: int = 10000, seed: int = 7, my=None, tau: float | None = None, blend: float | None = None,
             toilet: bool = True, live: dict | None = None, views: list | None = None,
             now_as_card: bool | None = None) -> dict:
    """teams: roster ids. schedule: remaining regular weeks [{"week", "pairs"}].
    results: finished weeks. dists: {week: {rid: (mean, sd)}} for remaining
    regular weeks and playoff weeks. settings: Sleeper league settings.
    live: {week: {rid: (mean, sd)}} for a week already under way (live_dist): drawn as is, with no
    form blend and no team-strength offset, since part of it is already scored.
    views: more roster ids that get my-style extras (path, swing, playoff_swing) in out["views"]
    (one simulation for every team's board; the draws don't depend on who is "my").
    now_as_card (default NOW_AS_CARD, off): the schedule's first week is drawn from its own distribution,
    with no form blend and no team-strength offset, as the matchup card and a live week are."""
    tau = odds_tau() if tau is None else tau
    blend = odds_blend() if blend is None else blend
    now_as_card = card_now(schedule[0]["week"] if schedule else None) if now_as_card is None else now_as_card
    card_week = schedule[0]["week"] if now_as_card and schedule else None
    card_dist = dists.get(card_week, {}) if card_week is not None else {}
    dists = blend_form(teams, results, dists, blend)
    rng = random.Random(seed)
    median = bool(settings.get("league_average_match"))
    n_po = int(settings.get("playoff_teams") or 6)
    start = int(settings.get("playoff_week_start") or 15)
    reseed = int(settings.get("playoff_seed_type") or 0) == 1
    w0, pf0 = standings(results, teams, median)
    T = len(teams)
    idx = {t: i for i, t in enumerate(teams)}
    offset = [[rng.gauss(0.0, tau) for _ in range(n)] for _ in teams] if tau > 0 else [[0.0] * n for _ in teams]
    wins = [[w0[t]] * n for t in teams]
    pf = [[pf0[t]] * n for t in teams]
    mys = list(dict.fromkeys(([my] if my is not None else []) + [t for t in (views or []) if t in idx]))
    my_week = {t: {} for t in mys}  # team -> week -> (opponent, head-to-head result per sim)
    my_med = {t: {} for t in mys}   # team -> week -> beat the league median, per sim
    for wk in schedule:
        d = dists.get(wk["week"], {})
        sc = []
        lw = (live or {}).get(wk["week"]) or {}
        for t in teams:
            if t in lw:
                mu, sd = lw[t]
                sc.append([mu + sd * rng.gauss(0.0, 1.0) for s in range(n)])
                continue
            if wk["week"] == card_week:
                mu, sd = card_dist.get(t, (0.0, 1.0))
                sc.append([mu + sd * rng.gauss(0.0, 1.0) for s in range(n)])
                continue
            mu, sd = d.get(t, (0.0, 1.0))
            off = offset[idx[t]]
            sc.append([mu + off[s] + sd * rng.gauss(0.0, 1.0) for s in range(n)])
        for i in range(T):
            pf[i] = [x + y for x, y in zip(pf[i], sc[i])]
        for a, b in wk["pairs"]:
            ia, ib = idx[a], idx[b]
            res = [1.0 if x > y else 0.0 for x, y in zip(sc[ia], sc[ib])]
            wins[ia] = [w + r for w, r in zip(wins[ia], res)]
            wins[ib] = [w + 1.0 - r for w, r in zip(wins[ib], res)]
            for m_ in mys:
                if m_ in (a, b):
                    my_week[m_][wk["week"]] = (b if m_ == a else a, res if m_ == a else [1.0 - r for r in res])
        if median:
            lo, hi = (T - 1) // 2, T // 2
            meds = []
            for s in range(n):
                col = sorted(sc[i][s] for i in range(T))
                med = (col[lo] + col[hi]) / 2
                meds.append(med)
                for i in range(T):
                    if sc[i][s] > med:
                        wins[i][s] += 1.0
            for m_ in mys:
                if m_ in idx:
                    sm = sc[idx[m_]]
                    my_med[m_][wk["week"]] = [1.0 if x > m else 0.0 for x, m in zip(sm, meds)]
    # Playoff scores, drawn lazily per (round, team, sim).
    po_weeks = [start + r for r in range(8)]
    cache = {}

    def scores(rnd, t, s):
        key = (rnd, t, s)
        if key not in cache:
            mu, sd = dists.get(po_weeks[rnd], {}).get(t, (0.0, 1.0))
            cache[key] = mu + offset[idx[t]][s] + sd * rng.gauss(0.0, 1.0)
        return cache[key]

    made = [0] * T
    bye = [0] * T
    title = [0] * T
    last = [0] * T                       # last in the regular-season standings
    seed_sum = [0.0] * T
    my_made = {t: [0] * n for t in mys}
    my_title = {t: [0] * n for t in mys}
    my_last = {t: [0] * n for t in mys}
    my_po = {t: [[None] * n for _ in range(3)] for t in mys}   # playoff-week games (either bracket): 1 won, 0 lost
    # Counterfactual draws (a bracket the real standings never produced) come from their own
    # stream, so the simulation itself is unchanged by them.
    rng_cf = random.Random(seed * 7919 + 1)

    def scores_cf(rnd, t, s):
        key = (rnd, t, s)
        if key not in cache:
            mu, sd = dists.get(po_weeks[rnd], {}).get(t, (0.0, 1.0))
            cache[key] = mu + offset[idx[t]][s] + sd * rng_cf.gauss(0.0, 1.0)
        return cache[key]

    def finish(order, s, sc_fn, games=None):
        """Seeds, champion, round-1 teams and the last-place team from a final standings order."""
        seeds = order[:n_po]
        champ, first = playoffs(seeds, sc_fn, s, reseed, games)
        # Toilet bowl: the rest play a mirror bracket where the LOSER advances (Sleeper's
        # losers_bracket). The worst records get its byes; the loser of its final is last.
        bottom = order[n_po:]
        if toilet and len(bottom) >= 2:
            tgames = [] if games is not None else None
            loser, _ = playoffs(list(reversed(bottom)), lambda r, t, s_: -sc_fn(r, t, s_), s, reseed, tgames)
            if games is not None:
                # In the toilet a "win" in the log is the lower score: flip to my real result.
                games += [(r, a, b, b if w == a else a) for r, a, b, w in tgames]
        else:
            loser = order[-1]
        return seeds, champ, first, loser

    # cf[team][week] = {"h": [Δplayoff, Δtitle, Δlast] summed over sims, "m": the same}: one win
    # point that week, by the exact counterfactual. In each sim only my result that week flips
    # (head to head: my opponent's flips with it; median: mine alone), the standings are
    # re-ranked (tiebreaks included) and the brackets replayed on the same scores. Conditioning
    # on outcomes instead would pick sims where I'm strong all season (the strength offset).
    cf = {t: {w: ({"h": [0.0, 0.0, 0.0], "m": [0.0, 0.0, 0.0]} if median else {"h": [0.0, 0.0, 0.0]})
              for w in my_week[t]} for t in mys}
    for s in range(n):
        order = sorted(teams, key=lambda t: (-wins[idx[t]][s], -pf[idx[t]][s]))
        games = [] if mys else None
        seeds, champ, first, loser = finish(order, s, scores, games)
        firsts = set(first)
        if mys:
            memo = {tuple(order): (seeds, champ, loser)}
            keys = [(-wins[idx[t]][s], -pf[idx[t]][s]) for t in order]

            def flags(m_, adj):
                # Re-rank only the teams whose wins change (the rest keep their order).
                o, ks = list(order), list(keys)
                for t, dv in adj.items():
                    j = o.index(t)
                    k0 = ks.pop(j)
                    o.pop(j)
                    k1 = (k0[0] - dv, k0[1])
                    j = bisect.bisect_right(ks, k1) if dv < 0 else bisect.bisect_left(ks, k1)
                    ks.insert(j, k1)
                    o.insert(j, t)
                key = tuple(o)
                if key not in memo:
                    sd_, ch_, _, lo_ = finish(o, s, scores_cf)
                    memo[key] = (sd_, ch_, lo_)
                sd_, ch_, lo_ = memo[key]
                return (1.0 if m_ in sd_ else 0.0, 1.0 if ch_ == m_ else 0.0, 1.0 if lo_ == m_ else 0.0)
            for m_ in mys:
                base = (1.0 if m_ in seeds else 0.0, 1.0 if champ == m_ else 0.0, 1.0 if loser == m_ else 0.0)
                for w_, acc in cf[m_].items():
                    opp, res = my_week[m_][w_]
                    won = res[s] == 1.0
                    d = -1.0 if won else 1.0
                    alt = flags(m_, {m_: d, opp: -d})
                    hi, lo2 = (base, alt) if won else (alt, base)
                    for j in range(3):
                        acc["h"][j] += hi[j] - lo2[j]
                    if "m" in acc:
                        mwon = my_med[m_][w_][s] == 1.0
                        alt = flags(m_, {m_: -1.0 if mwon else 1.0})
                        hi, lo2 = (base, alt) if mwon else (alt, base)
                        for j in range(3):
                            acc["m"][j] += hi[j] - lo2[j]
        for k, t in enumerate(seeds):
            i = idx[t]
            made[i] += 1
            seed_sum[i] += k + 1
            if t not in firsts:
                bye[i] += 1
        title[idx[champ]] += 1
        last[idx[loser]] += 1
        for m_ in mys:
            my_made[m_][s] = 1 if m_ in seeds else 0
            my_title[m_][s] = 1 if champ == m_ else 0
            my_last[m_][s] = 1 if loser == m_ else 0
        if mys:
            for r, a, b, w in games:
                if a in my_po:
                    my_po[a][r][s] = 1.0 if w == a else 0.0
                if b in my_po:
                    my_po[b][r][s] = 1.0 if w == b else 0.0
        if len(cache) > 200000:
            cache.clear()
    out = {"teams": {}, "n": n, "seed": seed, "tau": tau, "blend": blend}
    extras = {t: _extras(t, schedule, my_week[t], my_made[t], my_title[t], my_last[t], my_po[t], wins[idx[t]],
                         w0[t], n, start, median, my_med[t], cf[t]) for t in mys}
    if my is not None:
        out.update(extras[my])
    if views:
        out["views"] = extras
    games0 = {t: sum((1 if any(t in p for p in wk["pairs"]) else 0) + (1 if median and wk["points"] else 0)
                     for wk in results) for t in teams}
    for t in teams:
        i = idx[t]
        out["teams"][t] = {"wins": round(sum(wins[i]) / n, 2), "points_for": round(sum(pf[i]) / n, 1),
                           "playoff_prob": round(made[i] / n, 4), "bye_prob": round(bye[i] / n, 4),
                           "title_prob": round(title[i] / n, 4), "last_prob": round(last[i] / n, 4),
                           "wins_now": w0[t], "losses_now": games0[t] - w0[t], "points_for_now": round(pf0[t], 2)}
    return out


# ---------------------------------------------------------------------------
# Inputs from Sleeper
# ---------------------------------------------------------------------------
def win_path(my_wins: list[float], now: float, made: list[int], last: list[int], most: int) -> dict:
    """Owner, 30 Nov: "rather something like, 3 win points over the next 6 likely goes to playoffs".
    My remaining win points (a head-to-head win, and a win over the median where the league plays
    one) across the simulations: the chance of each total, and my playoff and last-place odds at
    each total. Other teams' results are in the spread, so the odds at a total aren't 0 or 1."""
    n = len(my_wins)
    by = {}
    for s in range(n):
        k = int(round(my_wins[s] - now))
        b = by.setdefault(k, [0, 0, 0])
        b[0] += 1
        b[1] += made[s]
        b[2] += last[s]
    rows = [{"points": k, "p": round(c / n, 4), "playoffs": round(m / c, 4), "last": round(l / c, 4)}
            for k, (c, m, l) in sorted(by.items())]
    # The fewest win points that make the playoffs likely (75%+), and near-certain (95%+).
    likely = next((r["points"] for r in rows if r["playoffs"] >= 0.75 and r["p"] >= 0.005), None)
    safe = next((r["points"] for r in rows if r["playoffs"] >= 0.95 and r["p"] >= 0.005), None)
    banked = min(by) if by else 0          # in every simulation: a week under way already won
    return {"most": most, "rows": rows, "likely": likely, "safe": safe, "banked": banked}


SETTLED = 0.995     # playoff odds at every remaining total this sure: the race is settled for me


def path_state(path: dict | None) -> str | None:
    """"in" when every total I can still reach makes the playoffs (99.5%+), "out" when none does
    (0.5% or less), else None (the race is open)."""
    rows = (path or {}).get("rows") or []
    if not rows:
        return None
    if all(r["playoffs"] >= SETTLED for r in rows):
        return "in"
    if all(r["playoffs"] <= 1 - SETTLED for r in rows):
        return "out"
    return None


def path_exact(path: dict | None) -> bool:
    """Every reachable total's playoff odds are exactly 1 (in) or exactly 0 (out): a settled race, not a near one."""
    rows = (path or {}).get("rows") or []
    return bool(rows) and (all(r["playoffs"] >= 1.0 for r in rows) or all(r["playoffs"] <= 0.0 for r in rows))


def path_text(path: dict | None, median: bool = True) -> str | None:
    """One line: how many of my remaining win points make the playoffs likely. A settled race says
    so instead ("0 of the 2 left gets you in about 100%" and "even all of them ... 0%" read as a
    race still on)."""
    if not path or not path.get("rows"):
        return None
    settled = path_state(path)
    # Certain words only when every reachable total is certain in the draws (owner, 21 Dec 2026: "100% accurate");
    # 99.5% is "all but".
    exact = path_exact(path)
    if settled == "in":
        return ("You're in the playoffs whatever happens in the weeks left" if exact
                else "You're all but in the playoffs whatever happens in the weeks left")
    if settled == "out":
        return ("Out of the playoff race: the toilet bowl decides last place" if exact
                else "All but out of the playoff race: the toilet bowl likely decides last place")
    rows = {r["points"]: r for r in path["rows"]}
    banked = path.get("banked") or 0
    most = (path.get("most") or 0) - banked          # still to play for
    unit = "win points" if median else "wins"        # what a win point is: How this works, not this line
    head = f"{banked} {'win point is' if banked == 1 else 'win points are'} in hand this week; " if banked else ""
    k = path.get("likely")
    if k is None:
        top = max(path["rows"], key=lambda r: r["points"])
        return (f"{head}{most} {unit} left; even all of them make the playoffs only "
                f"{round(100 * top['playoffs'])}% likely")
    bits = [f"{head}{k - banked} of the {most} {unit} left gets you in about {round(100 * rows[k]['playoffs'])}% of the time"]
    lower = rows.get(k - 1)
    if lower and k - 1 >= banked:
        bits.append(f"{k - 1 - banked} about {round(100 * lower['playoffs'])}%")
    safe = path.get("safe")
    if safe is not None and safe != k:
        bits.append(f"{safe - banked}+ about {round(100 * rows[safe]['playoffs'])}%")
    return "; ".join(bits)


def schedule_from_matchups(by_week: dict, current: int, last_regular: int) -> tuple[list, list]:
    """Finished weeks (before `current`, with points) and remaining regular weeks."""
    results, remaining = [], []
    for w in sorted(by_week):
        if w > last_regular:
            continue
        ms = by_week[w] or []
        groups = defaultdict(list)
        for m in ms:
            if m.get("matchup_id"):
                groups[m["matchup_id"]].append(m["roster_id"])
        pairs = [tuple(v) for v in groups.values() if len(v) == 2]
        if w < current:
            results.append({"week": w, "pairs": pairs,
                            "points": {m["roster_id"]: float(m.get("points") or 0.0) for m in ms}})
        else:
            remaining.append({"week": w, "pairs": pairs})
    return results, remaining


def league_block(league: dict, matchups_by_week: dict, values: dict, sleeper_players: dict, team_byes: dict,
                 week: int, my_roster_id, rosters: list[dict], names: dict | None = None,
                 team_opp: dict | None = None, params: dict | None = None, n: int = 10000,
                 seed: int = 7, played_teams: set | None = None, all_views: bool = False,
                 started_teams: set | dict | None = None, brackets: dict | None = None) -> dict | None:
    """board["league_odds"]: standings now, projected wins and playoff/bye/title
    odds per team, and my team's swing for each remaining week.

    league: /league/{id}. matchups_by_week: {week: /league/{id}/matchups/{week}} for weeks
    1..playoff_week_start-1 (finished weeks give results, later ones the schedule).
    values: matrix values by Sleeper id ({"healthy", "p_play", "status"}). sleeper_players:
    /players/nfl. team_byes: {nflverse team: {bye weeks}}. rosters: /league/{id}/rosters.
    team_opp: {team: opponent} this week (for same-game covariance).
    played_teams: teams whose game this week is over; started_teams: whose game has kicked off,
    as a set or {team: share of the game left} (sim.game_left), for live_dist.
    all_views: also every other team's swing and path (block["views"], read by league_view): the
    same simulation, so every team's board comes from one run.
    brackets: Sleeper's {"winners": [...], "losers": [...]}. From playoff_week_start the block is
    the brackets played out (bracket_block: title and last-place odds, each week's playoff_swing);
    without them, None. matchups_by_week may then also hold the playoff weeks so far (this week's
    points for live_dist, an earlier week's for a game Sleeper hasn't processed yet)."""
    params = params if params is not None else sim.load_params()
    if not params.get("marginals"):
        return None
    st = league.get("settings") or {}
    start = int(st.get("playoff_week_start") or 15)
    playoff = week >= start
    if playoff:
        import bracket as BR
        rounds = [g.get("r") for g in (brackets or {}).get("winners") or [] if isinstance(g, dict) and g.get("r")]
        if BR.round_of(week, st) is None or not rounds or week > start + max(rounds) - 1:
            return None
        # Round 1 is a projection until the last regular week is scored (bracket.first_round_final):
        # no odds from it. There are no regular weeks left to simulate either, so no block until then.
        if BR.round_of(week, st) == 1 and not BR.first_round_final(matchups_by_week.get(week), brackets, st):
            return None
    slots = LU.starting_slots(league.get("roster_positions"))
    teams = [r["roster_id"] for r in rosters]
    results, remaining = schedule_from_matchups(matchups_by_week, week, start - 1)
    if not remaining and not playoff:
        return None
    dists, live = {}, {}
    # The last-resort cover: the best valued players on no roster (sim.top_free_agents), today's values.
    rostered = {pid for r in rosters for pid in (r.get("players") or []) if pid}
    fa_cands = []
    for pid, v in (values or {}).items():
        if pid in rostered or not v:
            continue
        sp = sleeper_players.get(pid, {})
        pos = sp.get("position") or ("DEF" if str(pid).isalpha() else None)
        team = sim.nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        if team and pos and v.get("mean", v.get("healthy")) is not None:
            fa_cands.append({"id": pid, "pos": pos, "team": team, "proj": v.get("mean", v["healthy"]),
                             "p_play": v.get("p_play", 1.0), "status": v.get("status") or sp.get("injury_status")})
    free_agents = sim.top_free_agents(fa_cands, params)
    for r in rosters:
        players = []
        for pid in (r.get("players") or []):
            if pid in (r.get("reserve") or []):
                continue
            v = values.get(pid)
            sp = sleeper_players.get(pid, {})
            if not v:
                continue
            pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
            team = sim.nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
            players.append({"id": pid, "pos": pos, "team": team, "proj": v.get("mean", v["healthy"]),
                            "p_play": v.get("p_play", 1.0), "status": v.get("status") or sp.get("injury_status")})
        for w in ([x["week"] for x in remaining] + list(range(start, start + 3)) if not playoff
                  else range(week, start + max(rounds))):
            dists.setdefault(w, {})[r["roster_id"]] = team_dist(players, slots, w, team_byes, week, params,
                                                              team_opp if w == week else None, settings=st,
                                                              locked=set(started_teams or ()) | set(played_teams or ()),
                                                              free_agents=free_agents)
        # This week, once games have kicked off: points scored count as scored.
        mine_m = next((m for m in matchups_by_week.get(week) or [] if m.get("roster_id") == r["roster_id"]), None)
        if mine_m and played_teams:
            ld = live_dist(mine_m, {p["id"]: p for p in players}, played_teams, params,
                           sleeper_players=sleeper_players, started=started_teams, slots=slots, settings=st,
                           free_agents=free_agents)
            if ld:
                live.setdefault(week, {})[r["roster_id"]] = ld
    if playoff:
        return bracket_block(league, brackets, results, matchups_by_week, dists, live, week, my_roster_id,
                             rosters, names, n, seed, all_views)
    res = simulate(teams, remaining, results, dists, st, n=n, seed=seed, my=my_roster_id, live=live,
                   views=teams if all_views else None)
    names = names or {}
    rows = []
    for t, x in res["teams"].items():
        rows.append({"roster_id": t, "team": names.get(t, f"Roster {t}"), "me": t == my_roster_id, **x})
    rows.sort(key=lambda x: (-x["wins_now"], -x["points_for_now"]))
    for i, x in enumerate(rows):
        x["rank_now"] = i + 1
    for v in [res] + list((res.get("views") or {}).values()):
        for sw in v.get("swing", []):
            sw["opponent_name"] = names.get(sw["opponent"], f"Roster {sw['opponent']}")
    return {"week": week, "teams": rows, "swing": res.get("swing", []), "playoff_swing": res.get("playoff_swing", []),
            "path": res.get("path"),
            "toilet_bowl": True,
            "n": n, "seed": seed, "tau": res["tau"], "blend": res["blend"],
            "playoff_teams": int(st.get("playoff_teams") or 6), "playoff_week_start": start,
            "median_game": bool(st.get("league_average_match")), "backtest": backtest_summary(),
            **({"views": res["views"]} if all_views else {})}


def bracket_block(league: dict, brackets: dict, results: list[dict], matchups_by_week: dict, dists: dict,
                  live: dict, week: int, my_roster_id, rosters: list[dict], names: dict | None, n: int, seed: int,
                  all_views: bool) -> dict | None:
    """league_block in a playoff week: the rest of both brackets played out (scripts/bracket_odds.py).
    The same keys as the regular season's block, so the page, stakes and bids read it unchanged:
    teams (standings as they are, title and last-place odds, playoff and bye odds 1 or 0), swing []
    (no regular weeks left), playoff_swing (my weeks: p_play, win_prob, title and last-place odds
    with a win and a loss), path None; plus "bracket": True and each team's week_goal (the chance
    it plays a title or a last-place game each week: bids weigh those weeks, bid_value.week_weights)."""
    import bracket_odds as BO
    st = league.get("settings") or {}
    start = int(st.get("playoff_week_start") or 15)
    teams = [r["roster_id"] for r in rosters]
    median = bool(st.get("league_average_match"))
    dists = blend_form(teams, results, dists, odds_blend())
    pts = {w: {m["roster_id"]: float(m.get("points") or 0.0) for m in matchups_by_week.get(w) or []}
           for w in range(start, week)}
    res = BO.simulate(brackets, BO.seed_order(rosters, st), dists, st, week, n=n, seed=seed, tau=odds_tau(),
                      live=live.get(week), points=pts, my=my_roster_id, views=teams if all_views else None)
    if res is None:
        return None
    w0, pf0 = standings(results, teams, median)
    games0 = {t: sum((1 if any(t in p for p in wk["pairs"]) else 0) + (1 if median and wk["points"] else 0)
                     for wk in results) for t in teams}
    names = names or {}
    rows = []
    for t in teams:
        x = res["teams"].get(t) or {"title_prob": 0.0, "last_prob": 0.0, "playoff_prob": 0.0, "bye_prob": 0.0,
                                    "bracket": None, "week_goal": {}}
        rows.append({"roster_id": t, "team": names.get(t, f"Roster {t}"), "me": t == my_roster_id,
                     "wins": w0[t], "points_for": round(pf0[t], 1), **x,
                     "wins_now": w0[t], "losses_now": games0[t] - w0[t], "points_for_now": round(pf0[t], 2)})
    rows.sort(key=lambda x: (-x["wins_now"], -x["points_for_now"]))
    for i, x in enumerate(rows):
        x["rank_now"] = i + 1
    for sws in res["views"].values():
        for sw in sws:
            sw["opponent_name"] = names.get(sw["opponent"], f"Roster {sw['opponent']}") if sw.get("opponent") else None
    views = {t: {"swing": [], "playoff_swing": v, "path": None} for t, v in res["views"].items()}
    return {"week": week, "teams": rows, "swing": [], "playoff_swing": res["views"].get(my_roster_id, []),
            "path": None, "bracket": True, "toilet_bowl": res["toilet_bowl"],
            "n": n, "seed": seed, "tau": res["tau"], "blend": odds_blend(),
            "playoff_teams": int(st.get("playoff_teams") or 6), "playoff_week_start": start,
            "last_week": res["last_week"], "median_game": median, "backtest": backtest_summary(),
            **({"views": views} if all_views else {})}


def league_view(block: dict | None, roster_id) -> dict | None:
    """One team's league odds from a block built with all_views: the same standings and odds,
    with "me", swing, playoff_swing and path for that team."""
    if not block:
        return block
    out = {k: v for k, v in block.items() if k != "views"}
    out["teams"] = [{**t, "me": t["roster_id"] == roster_id} for t in block["teams"]]
    v = (block.get("views") or {}).get(roster_id) or {}
    out["swing"], out["playoff_swing"], out["path"] = v.get("swing", []), v.get("playoff_swing", []), v.get("path")
    return out


BACKTEST_PATH = sim.ROOT / "data" / "league_backtest.json"


def backtest_summary() -> dict | None:
    """Brier skill vs naive odds on 2023-2025 (written by league_backtest.py)."""
    try:
        return json.loads(BACKTEST_PATH.read_text())
    except (OSError, ValueError):
        return None
