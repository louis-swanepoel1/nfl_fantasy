"""League odds in the fantasy playoff weeks, from Sleeper's real brackets (standard library only).

From playoff_week_start, the regular-season simulation (league_sim.simulate) has nothing left to
simulate: the seeds are set and Sleeper serves both brackets (scripts/bracket.py reads their shape).
This module plays out what is left of them, n times:
- A game Sleeper has decided (`w` and `l` set) is fixed. A game of an earlier week that Sleeper hasn't
  processed yet is decided by the points it scored (that week's matchups), the higher score going on
  in the winners bracket and the lower in the toilet bowl.
- Every other game is drawn from the same team-score distributions the regular season uses
  (league_sim.team_dist, the form blend and the season-strength offset), and this week's from what's
  scored so far (league_sim.live_dist: no blend, no offset) once its games are under way.
- Slots follow the bracket's own links (`t1_from` / `t2_from`: the winner `w` or loser `l` of an
  earlier game). A slot with neither a team nor a link is filled after the earlier round, as Sleeper
  does: the main path's open slots take the teams that went on, the place games' the teams that went
  out. With playoff_seed_type 1 (re-seed) the best seed left plays the worst; otherwise the fixed
  bracket order (league_sim._fixed_order). In the toilet bowl the "best seed" is the worst record
  (it has the bye), so the worst record left plays the best record left.
- Seeds come from Sleeper's records (rosters' wins, ties, points for); in a league with divisions the
  division winners come first (this league: in 2026 roster 7 has the 2nd seed's bye at 17 wins over
  roster 3's 19; in 2025 the three division winners held seeds 1-3).

Out, per team: title_prob (winner of the winners bracket's final), last_prob (the team the toilet
bowl's final sends on: Sleeper's `w` of the losers bracket's p=1 game), playoff_prob and bye_prob (1
or 0: the brackets are set), and per remaining week the chance it plays a title game and a last-place
game (`week_goal`: what bids weigh). Per team with a view (`my`, `views`), `playoff_swing`: per
remaining week, the chance it plays, its chance to win, and its title and last-place odds if it wins
and if it loses that week's game, by the exact counterfactual (only its result flips; every other
game is replayed on the same scores), so stakes.week_values reads it unchanged.

    bracket_odds.seed_order(rosters, settings) -> [roster ids, best seed first]
    bracket_odds.simulate(brackets, seeds, score_dists, settings, week, ...) -> {"teams", "views", ...}
"""
from __future__ import annotations

import random

KINDS = ("winners", "losers")


def seed_order(rosters: list[dict], settings: dict | None) -> list:
    """Every roster, best seed first: wins (ties half), then points for; with divisions, each
    division's best record first (Sleeper seeds division winners at the top)."""
    def rec(r):
        s = r.get("settings") or {}
        return (-(float(s.get("wins") or 0) + 0.5 * float(s.get("ties") or 0)),
                -(float(s.get("fpts") or 0) + float(s.get("fpts_decimal") or 0) / 100.0), r["roster_id"])
    rs = sorted(rosters, key=rec)
    if int((settings or {}).get("divisions") or 0) > 0 and rs and \
            all((r.get("settings") or {}).get("division") for r in rs):
        first, seen = [], set()
        for r in rs:
            d = r["settings"]["division"]
            if d not in seen:
                seen.add(d)
                first.append(r)
        rs = first + [r for r in rs if r not in first]
    return [r["roster_id"] for r in rs]


def _stakes(kind: str, g: dict) -> str:
    p = g.get("p")
    if p in (None, 1):
        return "title" if kind == "winners" else "last"
    return "place"


def members(games: list[dict]) -> set:
    return {t for g in games for t in (g.get("t1"), g.get("t2"), g.get("w"), g.get("l")) if isinstance(t, int)}


def _fixed_positions(rank: list) -> dict:
    """Each team's position in the fixed bracket order (seed 1 at 0, its first opponent at 1, ...)."""
    import league_sim
    size = 1
    while size < len(rank):
        size *= 2
    return {rank[s - 1]: i for i, s in enumerate(league_sim._fixed_order(size)) if s <= len(rank)}


class Bracket:
    """One of Sleeper's brackets, ready to play out. rank: its teams, best seed first (in the toilet
    bowl the worst record first: it holds the bye, as the best seed does in the winners bracket)."""

    def __init__(self, kind: str, games: list[dict], rank: list, reseed: bool):
        self.kind = kind
        self.games = sorted((g for g in games if g.get("r") is not None and g.get("m") is not None),
                            key=lambda g: (g["r"], g["m"]))
        self.rounds = sorted({g["r"] for g in self.games})
        self.by_round = {r: [g for g in self.games if g["r"] == r] for r in self.rounds}
        self.rank = {t: i for i, t in enumerate(rank)}
        self.pos = _fixed_positions(rank)
        self.reseed = reseed
        self.final = next((g["m"] for g in self.games if g.get("p") == 1), None)

    def _r(self, t) -> int:
        return self.rank.get(t, len(self.rank))

    def _pair(self, r: int, open_games: list, pool: list, slots: dict, main: bool) -> None:
        """Fill the open slots of round r's games from pool (teams, any order)."""
        pool = sorted(pool, key=self._r)
        one = sorted((g for g in open_games if any(t is not None for t in slots[g["m"]])),
                     key=lambda g: min(self._r(t) for t in slots[g["m"]] if t is not None))
        for g in one:
            s = slots[g["m"]]
            if not pool:
                break
            have = next(t for t in s if t is not None)
            pick = None
            if main and not self.reseed and have in self.pos:
                # The fixed bracket: his opponent comes from the part of the bracket next to his.
                near = [t for t in pool if t in self.pos and self.pos[t] >> r == self.pos[have] >> r]
                pick = near[0] if len(near) == 1 else None
            pick = pick if pick is not None else pool[-1]
            pool.remove(pick)
            s[s.index(None)] = pick
        for g in open_games:
            s = slots[g["m"]]
            if s[0] is None and s[1] is None and len(pool) >= 2:
                s[0], s[1] = pool.pop(0), pool.pop()

    def _compile(self) -> None:
        """Each round's games as tuples, read once: (id, main path?, sides, Sleeper's result or None),
        a side being (team or None, (2 for "w" / 3 for "l", earlier game id) or None)."""
        self.plan = []
        for r in self.rounds:
            gs = []
            for g in self.by_round[r]:
                sides = []
                for side in ("t1", "t2"):
                    t = g.get(side) if isinstance(g.get(side), int) else None
                    link = None
                    for how, m in (g.get(f"{side}_from") or {}).items():
                        link = (2 if how == "w" else 3, m)
                    sides.append((t, link))
                done = (g["w"], g["l"]) if isinstance(g.get("w"), int) and isinstance(g.get("l"), int) else None
                gs.append((g["m"], _stakes(self.kind, g) != "place", tuple(sides), done))
            opens = {main: [x for x in gs if x[1] == main and any(t is None and lk is None for t, lk in x[2])]
                     for main in (True, False)}
            prev = [g["m"] for g in self.by_round.get(r - 1, []) if _stakes(self.kind, g) != "place"]
            self.plan.append((r, gs, opens, prev))

    def play(self, decide, force: dict | None = None) -> dict:
        """{game id: (team 1, team 2, went on, went out)} for the whole bracket.
        decide(r, a, b) -> the team with the higher score; force {(team, round): won}: that team's
        result that round (won = the higher score) whatever the scores say, unless Sleeper has it."""
        if not hasattr(self, "plan"):
            self._compile()
        res = {}
        winners = self.kind == "winners"
        f = force or {}
        for r, gs, opens, prev in self.plan:
            slots = {}
            for m, _main, sides, _done in gs:
                s = [None, None]
                for j, (t, link) in enumerate(sides):
                    if t is None and link is not None:
                        p = res.get(link[1])
                        t = p[link[0]] if p else None
                    s[j] = t
                slots[m] = s
            if opens[True] or opens[False]:
                placed = {t for v in slots.values() for t in v if t is not None}
                prev_res = [res[m] for m in prev if m in res]
                for main in (True, False):
                    opn = [{"m": x[0]} for x in opens[main] if None in slots[x[0]]]
                    if opn:
                        pool = [p[2 if main else 3] for p in prev_res]
                        self._pair(r, opn, [t for t in pool if t is not None and t not in placed], slots, main)
            for m, _main, _sides, done in gs:
                a, b = slots[m]
                if done:
                    res[m] = (a if a is not None else done[0], b if b is not None else done[1], done[0], done[1])
                    continue
                if a is None or b is None:
                    res[m] = (a, b, a if b is None else b, None)
                    continue
                if f and (a, r) in f:
                    hi = a if f[(a, r)] else b
                elif f and (b, r) in f:
                    hi = b if f[(b, r)] else a
                else:
                    hi = decide(r, a, b)
                lo = b if hi == a else a
                res[m] = (a, b, hi, lo) if winners else (a, b, lo, hi)
        return res

    def games_of(self, res: dict) -> list:
        """[(round, team 1, team 2, stakes, fixed by Sleeper, the team with the higher score)] of a
        played-out bracket."""
        return [(g["r"], res[g["m"]][0], res[g["m"]][1], _stakes(self.kind, g),
                 isinstance(g.get("w"), int) and isinstance(g.get("l"), int),
                 res[g["m"]][2] if self.kind == "winners" else res[g["m"]][3])
                for g in self.games if g["m"] in res]

    def winner(self, res: dict):
        """The team the final sends on: the champion, or in the toilet bowl last place."""
        return (res.get(self.final) or (None, None, None))[2] if self.final is not None else None


def simulate(brackets: dict, seeds: list, dists: dict, settings: dict, week: int, n: int = 10000,
             seed: int = 7, tau: float = 0.0, live: dict | None = None, points: dict | None = None,
             my=None, views: list | None = None) -> dict | None:
    """brackets: {"winners": [...], "losers": [...]} (Sleeper). seeds: every roster, best first
    (seed_order). dists: {week: {roster id: (mean, sd)}} for the playoff weeks still to play (already
    blended). live: {roster id: (mean, sd)} this week, from what's scored (drawn as is). points:
    {week: {roster id: points}} for earlier playoff weeks (a game Sleeper hasn't processed yet).
    Returns None without a winners bracket."""
    st = settings or {}
    start = int(st.get("playoff_week_start") or 15)
    reseed = int(st.get("playoff_seed_type") or 0) == 1
    games = {k: [g for g in (brackets or {}).get(k) or [] if isinstance(g, dict)] for k in KINDS}
    if not games["winners"]:
        return None
    mem = {k: members(games[k]) for k in KINDS}
    rank_w = [t for t in seeds if t in mem["winners"]] + sorted(mem["winners"] - set(seeds))
    rank_l = [t for t in reversed(seeds) if t in mem["losers"]] + sorted(mem["losers"] - set(seeds))
    br = {"winners": Bracket("winners", games["winners"], rank_w, reseed)}
    if games["losers"]:
        br["losers"] = Bracket("losers", games["losers"], rank_l, reseed)
    rounds = sorted({r for b in br.values() for r in b.rounds})
    last_round = rounds[-1]
    teams = list(dict.fromkeys(list(seeds) + sorted(mem["winners"] | mem["losers"])))
    rng = random.Random(seed)
    rng_cf = random.Random(seed * 7919 + 1)    # counterfactual draws: the simulation is unchanged by them
    offset = {t: [rng.gauss(0.0, tau) for _ in range(n)] if tau > 0 else None for t in teams}
    mys = list(dict.fromkeys(([my] if my is not None else []) + list(views or [])))
    T = {t: {"title": 0, "last": 0} for t in teams}
    R = {t: {r: {"play": 0, "win": 0, "title": 0, "last": 0, "opp": {}} for r in rounds} for t in teams}
    CF = {t: {r: [0, 0.0, 0.0, 0.0, 0.0] for r in rounds} for t in mys}   # plays, title|win, title|loss, last|win, last|loss
    lw = live or {}
    pts = points or {}
    for s in range(n):
        cache = {}

        def score(r, t, gen):
            key = (r, t)
            if key not in cache:
                w = start + r - 1
                if w < week and t in (pts.get(w) or {}):
                    cache[key] = float(pts[w][t])
                elif w == week and t in lw:
                    mu, sd = lw[t]
                    cache[key] = mu + sd * gen.gauss(0.0, 1.0)
                else:
                    mu, sd = (dists.get(w) or {}).get(t, (0.0, 1.0))
                    off = offset[t][s] if offset.get(t) else 0.0
                    cache[key] = mu + off + sd * gen.gauss(0.0, 1.0)
            return cache[key]

        def run(force=None, only=None, base=None):
            """Both brackets played out; with `only`, that bracket replayed (force: one result
            flipped) and the other's outcome kept from `base` (champion, last)."""
            gen = rng_cf if force else rng
            dec = lambda r, a, b: a if score(r, a, gen) >= score(r, b, gen) else b  # noqa: E731
            out = {k: b.play(dec, force) for k, b in br.items() if only is None or k == only}
            champ = br["winners"].winner(out["winners"]) if "winners" in out else base[0]
            if "losers" in out:
                last = br["losers"].winner(out["losers"])
            elif only is None and "losers" not in br:
                last = rank_l[0] if rank_l else None
            else:
                last = base[1] if base else None
            return out, champ, last

        out, champ, last = run()
        if champ in T:
            T[champ]["title"] += 1
        if last in T:
            T[last]["last"] += 1
        for k, b in br.items():
            for r, a, b2, stake, fixed, hi in b.games_of(out[k]):
                if a is None or b2 is None:
                    continue
                for me_, op in ((a, b2), (b2, a)):
                    if me_ not in R:
                        continue
                    c = R[me_][r]
                    c["play"] += 1
                    c["opp"][op] = c["opp"].get(op, 0) + 1
                    if stake in ("title", "last"):
                        c[stake] += 1
                    won = hi == me_
                    c["win"] += 1 if won else 0
                    if me_ in CF:
                        acc = CF[me_][r]
                        acc[0] += 1
                        res_ = {}
                        for want in (True, False):
                            if fixed or want == won:
                                res_[want] = (champ, last)
                            else:
                                _, ch2, la2 = run({(me_, r): want}, only=k, base=(champ, last))
                                res_[want] = (ch2, la2)
                        acc[1] += res_[True][0] == me_
                        acc[2] += res_[False][0] == me_
                        acc[3] += res_[True][1] == me_
                        acc[4] += res_[False][1] == me_
    rows = {}
    for t in teams:
        wk_goal = {}
        for r in rounds:
            w = start + r - 1
            if w >= week:
                wk_goal[w] = {"title": round(R[t][r]["title"] / n, 4), "last": round(R[t][r]["last"] / n, 4)}
        rows[t] = {"title_prob": round(T[t]["title"] / n, 4), "last_prob": round(T[t]["last"] / n, 4),
                   "playoff_prob": 1.0 if t in mem["winners"] else 0.0,
                   "bye_prob": 1.0 if t in mem["winners"] and not any(
                       t in (g.get("t1"), g.get("t2")) for g in br["winners"].by_round[rounds[0]]) else 0.0,
                   "bracket": "winners" if t in mem["winners"] else "losers" if t in mem["losers"] else None,
                   "week_goal": wk_goal}

    def swing(t):
        out = []
        base_t, base_l = rows[t]["title_prob"], rows[t]["last_prob"]
        for r in rounds:
            w = start + r - 1
            if w < week:
                continue
            c, acc = R[t][r], CF[t][r]
            if not c["play"]:
                out.append({"week": w, "round": r, "p_play": 0.0, "win_prob": 0.5, "p_title_game": 0.0,
                            "p_last_game": 0.0, "title_if_win": base_t, "title_if_lose": base_t,
                            "last_if_win": base_l, "last_if_lose": base_l, "opponent": None})
                continue
            k = acc[0] or 1
            opp = next(iter(c["opp"])) if len(c["opp"]) == 1 and c["play"] == n else None
            out.append({"week": w, "round": r, "p_play": round(c["play"] / n, 4),
                        "win_prob": round(c["win"] / c["play"], 3),
                        "p_title_game": round(c["title"] / n, 4), "p_last_game": round(c["last"] / n, 4),
                        "title_if_win": round(acc[1] / k, 4), "title_if_lose": round(acc[2] / k, 4),
                        "last_if_win": round(acc[3] / k, 4), "last_if_lose": round(acc[4] / k, 4),
                        "opponent": opp})
        return out
    return {"teams": rows, "views": {t: swing(t) for t in mys}, "n": n, "seed": seed, "tau": tau,
            "last_week": start + last_round - 1, "toilet_bowl": "losers" in br}
