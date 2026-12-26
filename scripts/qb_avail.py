"""Will he start? QB starter certainty and availability, point-in-time. Standard library only.

For any QB on a team in (season, week), from what was known before kickoff (the
depth chart as it stood, that week's injury report with final practice, and
earlier games):

  role          "starter" (qb_context's expected starter), "backup" (next man on the
                chart, or the last game's other QB) or "other"
  team          the team he is expected to play for: a QB listed first on ANOTHER team's
                pre-kickoff chart (traded or signed, e.g. Flacco to CIN in 2025 Week 6)
                is that team's expected starter, though his last game was elsewhere
  p_start       chance he starts (takes the most dropbacks)
  p_field       chance he takes a snap: the board's chance of playing for a QB
  p_start_if_on chance he started, given he took a snap: what a projection "if he plays"
                should weigh (a backup who plays is usually either a surprise starter
                or a mop-up/kneel-down appearance)
  p_full        chance a starter plays the whole game (no in-game exit or blowout pull)

The rates are learned from every earlier team-week since 2020: the expected
starter's report status x final practice x whether he started the team's last game,
and for appearances off the bench, the spread (blowouts). Each cell is shrunk toward
its status-level rate.

    start_prob(U, season, week, gsis, team) -> dict as above
    starter_team(U, season, week, gsis, team) -> team he is expected to start for, or None
    expected_if_on(U, season, week, gsis, team, full_pts) -> the matrix's "qb_av" factor:
        p_start_if_on x his full-game projection + (1 - p_start_if_on) x what backups who came
        on without starting scored (mean, the three seasons before)

See reports/qb_rushing.md.
"""
from __future__ import annotations

from collections import defaultdict

import status as AV

FIRST = 2020
K_CELL = 10.0        # shrink strength of a status x practice x continuity cell toward its status rate
K_STATUS = 20.0      # status rate toward the overall rate
BLOWOUT = 10.0       # |spread| at or above this: backups get mop-up snaps more often


class Avail:
    """ctx: qb_context.QBContext (depth charts, statuses, expected starter);
    games: {(s, w, team): {gsis: (dropbacks, plays)}} who took the snaps (qb_rush pbp);
    practice: {(s, w, gsis): practice status}; spreads: {(s, w, team): team spread (+ = favoured)};
    cleared: {(s, w): gsis ids} whose live mid-week line is not read (matrix.midweek_lines, filled
    by the live week_rows; shared, so a cached Avail sees each build's set)."""

    def __init__(self, ctx, games: dict, practice: dict, spreads: dict, cleared: dict | None = None):
        self.ctx, self.games, self.practice, self.spreads = ctx, games, practice, spreads
        self.cleared = cleared if cleared is not None else {}
        self.weeks = sorted({(s, w) for s, w, _ in games})
        self._tables = {}
        self._cases = None

    # ---- who was who in a team-week ----------------------------------------
    def roles(self, team: str, s: int, w: int) -> tuple[str | None, str | None]:
        """(expected starter, his backup) before kickoff."""
        e, _ = self.ctx.expected_starter(team, s, w)
        order, _ = self.ctx.depth_order(team, s, w)
        b = next((g for g in order if g != e and not AV.expected_out(self.ctx.status.get((s, w, g)))), None)
        if b is None:
            hist = self.ctx.team_history(team, s, w, 1)
            if hist:
                qbs = self.ctx.games.get((hist[0][0], hist[0][1], team)) or {}
                b = next((g for g in sorted(qbs, key=lambda x: -qbs[x]["db"]) if g != e), None)
        return e, b

    def key(self, e: str | None, team: str, s: int, w: int) -> tuple[str, str, str]:
        st = self.ctx.status.get((s, w, e)) if e else None
        stg = "Questionable" if AV.is_questionable(st) else "none" if not st else "other"
        hist = self.ctx.team_history(team, s, w, 1)
        last = self.ctx.game_starter(hist[0][0], hist[0][1], team) if hist else None
        cont = "cont" if last == e else "new"
        pr = None if e in self.cleared.get((s, w), ()) else self.practice.get((s, w, e))
        return stg, AV.practice(pr), cont

    def starter_team(self, gsis: str, team: str, s: int, w: int) -> str | None:
        """A QB listed first on another team's pre-kickoff chart (and not ruled out) is
        expected to start there."""
        if self.ctx.expected_starter(team, s, w)[0] == gsis:
            return team
        if not hasattr(self, "_teams"):
            self._teams = defaultdict(list)
            for (ks, kw, t) in self.ctx.kickoffs:
                self._teams[(ks, kw)].append(t)
        for t in self._teams.get((s, w), []):
            if t == team:
                continue
            if self.ctx.expected_starter(t, s, w)[0] == gsis:
                return t
        return None

    def game_starter(self, s: int, w: int, team: str, qbs: dict) -> str:
        """Who started a played team-game: most dropbacks, then most plays. A tie on both (2020 W5
        SF, 2021 W5 SEA, 2024 W5 LV: the starter hurt or benched at half time) goes to the man who
        dropped back first (qb_context.game_starter reads the play-by-play in order), then to the
        lower gsis id: never to the order of a set, which follows the process's hash seed."""
        first = self.ctx.game_starter(s, w, team)
        return max(sorted(qbs), key=lambda g: (qbs[g][0], qbs[g][1], g == first))   # max keeps the first of equals

    # ---- learning from earlier team-weeks ---------------------------------------
    def cases(self) -> list[tuple]:
        """Every played team-week since FIRST: (s, w, key, e_started, e_on, e_full,
        b_started, b_on, blowout, other_started, other_on, n_other)."""
        if self._cases is None:
            out = []
            for (s, w, team), qbs in self.games.items():
                if s < FIRST or not qbs:
                    continue
                e, b = self.roles(team, s, w)
                if e is None:
                    continue
                starter = self.game_starter(s, w, team, qbs)
                tot_db = sum(v[0] for v in qbs.values()) or 1.0
                e_on = e in qbs
                e_full = e == starter and qbs[e][0] / tot_db >= 0.9
                others = [g for g in self.ctx.depth_order(team, s, w)[0] if g not in (e, b)]
                sp = self.spreads.get((s, w, team))
                out.append((s, w, self.key(e, team, s, w), e == starter, e_on, e_full,
                            b == starter, b in qbs if b else False, abs(sp or 0.0) >= BLOWOUT,
                            sum(1 for g in others if g == starter), sum(1 for g in others if g in qbs), len(others)))
            self._cases = out
        return self._cases

    def tables(self, s: int, w: int) -> dict:
        """Rates learned from team-weeks before (s, w)."""
        if (s, w) in self._tables:
            return self._tables[(s, w)]
        cs = [c for c in self.cases() if c[0] < s or c[0] == s and c[1] < w]

        def rate(xs, pick, k=None, prior=None):
            n = len(xs)
            a = sum(1 for x in xs if pick(x))
            if prior is None:
                return a / n if n else 0.0
            return (a + k * prior) / (n + k)

        overall = {"e_start": rate(cs, lambda c: c[3]), "e_on": rate(cs, lambda c: c[4]),
                   "e_full": rate([c for c in cs if c[3]], lambda c: c[5])}
        by_status, by_cell = defaultdict(list), defaultdict(list)
        for c in cs:
            by_status[c[2][0]].append(c)
            by_cell[c[2]].append(c)
        st_rate = {g: {k: rate(xs, f, K_STATUS, overall[k]) for k, f in
                       (("e_start", lambda c: c[3]), ("e_on", lambda c: c[4]))} for g, xs in by_status.items()}
        cell = {}
        for kk, xs in by_cell.items():
            pr = st_rate.get(kk[0], overall)
            cell[kk] = {k: rate(xs, f, K_CELL, pr[k]) for k, f in (("e_start", lambda c: c[3]), ("e_on", lambda c: c[4]))}
        # When the expected starter doesn't start, the backup usually does.
        not_e = [c for c in cs if not c[3]]
        b_given_not_e = rate(not_e, lambda c: c[6]) if not_e else 0.8
        # Backups coming on when the starter starts: by blowout.
        relief = {}
        for bl in (False, True):
            xs = [c for c in cs if c[3] and c[8] == bl]
            relief[bl] = rate(xs, lambda c: c[7], 20, 0.1)
        full = {}
        for bl in (False, True):
            xs = [c for c in cs if c[3] and c[8] == bl]
            full[bl] = rate(xs, lambda c: c[5], 20, overall["e_full"])
        n_oth = sum(c[11] for c in cs) or 1
        # third-stringers and below: starts, and snaps off the bench (on the field without starting)
        other = {"start": sum(c[9] for c in cs) / n_oth, "relief": max(sum(c[10] - c[9] for c in cs) / n_oth, 0.0)}
        out = {"overall": overall, "status": st_rate, "cell": cell, "b_given_not_e": b_given_not_e,
               "relief": relief, "full": full, "other": other, "n": len(cs)}
        self._tables[(s, w)] = out
        return out

    # ---- one QB ------------------------------------------------------------------
    def start_prob(self, gsis: str, team: str, s: int, w: int) -> dict:
        t = self.tables(s, w)
        new = self.starter_team(gsis, team, s, w)
        moved = bool(new and new != team)
        if moved:
            team = new
        e, b = self.roles(team, s, w)
        if e is None:
            return {"role": "unknown", "team": team, "p_start": 0.5, "p_field": 0.6, "p_start_if_on": 0.8,
                    "p_full": t["overall"].get("e_full", 0.9), "expected_starter": None}
        k = self.key(e, team, s, w)
        c = t["cell"].get(k) or t["status"].get(k[0]) or t["overall"]
        sp = self.spreads.get((s, w, team))
        bl = abs(sp or 0.0) >= BLOWOUT
        pe_start, pe_on = c["e_start"], max(c["e_on"], c["e_start"])
        if gsis == e:
            role, p_start, p_field = "starter", pe_start, pe_on
        elif gsis == b:
            role = "backup"
            p_start = (1 - pe_start) * t["b_given_not_e"]
            p_field = p_start + pe_start * t["relief"][bl] + (1 - pe_start) * (1 - t["b_given_not_e"]) * 0.3
        else:
            role = "other"
            p_start = max(t["other"]["start"], (1 - pe_start) * (1 - t["b_given_not_e"]) * 0.5)
            p_field = p_start + (1 - p_start) * t["other"]["relief"]
        p_field = min(max(p_field, p_start, 1e-3), 1.0)
        return {"role": role, "team": team, "moved": moved,
                "p_start": round(p_start, 4), "p_field": round(p_field, 4),
                "p_start_if_on": round(min(p_start / p_field, 1.0), 4),
                "p_full": round(t["full"][bl], 4), "expected_starter": e, "key": "|".join(k)}


    def relief_mean(self, s: int, seasons: int = 3) -> float:
        """Mean fantasy points of QBs who came on without starting (and weren't the expected
        starter), the `seasons` seasons before s. ~1-2 points: kneel-downs and mop-up."""
        if not hasattr(self, "_relief"):
            self._relief = {}
        if s not in self._relief:
            pts = []
            for (gs, gw, t), qbs in self.ctx.games.items():
                if not s - seasons <= gs < s:
                    continue
                st = self.ctx.game_starter(gs, gw, t)
                e = self.ctx.expected_starter(t, gs, gw)[0]
                pts.extend(v.get("fpts", 0.0) for q, v in qbs.items() if q not in (st, e))
            self._relief[s] = sum(pts) / len(pts) if pts else 1.0
        return self._relief[s]

    def expected_if_on(self, gsis: str, team: str, s: int, w: int, full_pts: float) -> float:
        p = self.start_prob(gsis, team, s, w)["p_start_if_on"]
        return p * full_pts + (1 - p) * self.relief_mean(s)


# ---------------------------------------------------------------------------
# From the Universe (matrix.Universe)
# ---------------------------------------------------------------------------
def games_from_qbproj(pbp: dict) -> dict:
    """{(s, w, team): {gsis: (dropbacks, plays)}} from qb_proj's play-by-play aggregate
    (plays = dropbacks + runs, kneel-downs included): who took the QB snaps."""
    games = {}
    for s, agg in pbp.items():
        for key in sorted(set(agg["qb"]) | set(agg["run"])):   # sorted: dict order never follows the hash seed
            wk, team = key.split("|")
            qb, run = agg["qb"].get(key, {}), agg["run"].get(key, {})
            m = {}
            for q in sorted(set(qb) | set(run)):
                db = qb[q][0] if q in qb else 0.0
                plays = db + (run[q][0] if q in run else 0.0)
                if plays > 0:
                    m[q] = (db, plays)
            games[(s, int(wk), team)] = m
    return games


def build(ctx, games: dict, injuries: dict, schedule: list[dict], cleared: dict | None = None) -> Avail:
    """games: games_from_qbproj(qb_proj pbp aggregates); injuries: {season: nflverse injury rows};
    cleared: Avail's."""
    from sources import num
    practice = {}
    for s, rows in injuries.items():
        for r in rows:
            if r.get("position") == "QB" and r.get("practice_status"):
                practice[(s, int(r["week"]), r["gsis_id"])] = r["practice_status"]
    spreads = {}
    for g in schedule:
        s, w = int(g["season"]), int(g["week"])
        sp = num(g.get("spread_line"), None)
        spreads[(s, w, g["home_team"])] = sp
        spreads[(s, w, g["away_team"])] = None if sp is None else -sp
    return Avail(ctx, games, practice, spreads, cleared)


_CACHE: dict = {}


def avail_for(U) -> Avail:
    import obj_cache   # keyed by U's identity, dropped when U is freed (a reused id never reads it)

    def make():
        import qb_context
        import qb_proj
        pbp = {}
        for s in U.raw:
            try:
                pbp[s] = qb_proj.pbp_games(U.f, s, U.current)   # the same cached aggregate qb_proj uses
            except Exception:  # noqa: BLE001 - a missing season has no history
                continue
        return build(qb_context.context_for(U), games_from_qbproj(pbp),
                     {s: U.raw[s]["injuries"] for s in U.raw}, U.schedule,
                     getattr(U, "midweek_cleared", None))
    return obj_cache.get(_CACHE, U, make)


def start_prob(U, season: int, week: int, gsis: str, team: str) -> dict:
    """Chance this QB starts, takes a snap, started given he took one, and (as a starter)
    plays the whole game; the team he is expected to play for. See the module docstring."""
    return avail_for(U).start_prob(gsis, team, season, week)


def starter_team(U, season: int, week: int, gsis: str, team: str) -> str | None:
    return avail_for(U).starter_team(gsis, team, season, week)


def expected_if_on(U, season: int, week: int, gsis: str, team: str, full_pts: float) -> float:
    """The "qb_av" factor: his full-game projection (as the starter of start_prob's team)
    weighed by the chance he started given he took a snap, the rest at relief level."""
    return avail_for(U).expected_if_on(gsis, team, season, week, full_pts)
