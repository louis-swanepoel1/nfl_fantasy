"""Kicker and team-defense projections, fitted on 2020 onward with the
current season weighted most (model.SEASON_SHARE). Scored with the league's
own settings: distance-weighted field goals and points-allowed tiers."""
from __future__ import annotations

import statistics
from collections import defaultdict

import derived_kdef as DK
import line_estimate as LE
from model import LAST_REG_WEEK, Ctx, season_share, season_weights, wls
from sources import num

PTS_TIERS = [(0, 0, "pts_allow_0"), (1, 6, "pts_allow_1_6"), (7, 13, "pts_allow_7_13"),
             (14, 20, "pts_allow_14_20"), (21, 27, "pts_allow_21_27"), (28, 34, "pts_allow_28_34"),
             (35, 999, "pts_allow_35p")]
YDS_TIERS = [(0, 99, "yds_allow_0_100"), (100, 199, "yds_allow_100_199"), (200, 299, "yds_allow_200_299"),
             (300, 349, "yds_allow_300_349"), (350, 399, "yds_allow_350_399"), (400, 449, "yds_allow_400_449"),
             (450, 499, "yds_allow_450_499"), (500, 549, "yds_allow_500_549"), (550, 9999, "yds_allow_550p")]


def kicker_points(r: dict, s: dict) -> float:
    return (s.get("fgm_0_19", 0) * num(r["fg_made_0_19"]) + s.get("fgm_20_29", 0) * num(r["fg_made_20_29"])
            + s.get("fgm_30_39", 0) * num(r["fg_made_30_39"]) + s.get("fgm_40_49", 0) * num(r["fg_made_40_49"])
            + s.get("fgm_50p", 0) * (num(r["fg_made_50_59"]) + num(r["fg_made_60_"]))
            + s.get("fgmiss", 0) * num(r["fg_missed"])
            + s.get("xpm", 0) * num(r["pat_made"]) + s.get("xpmiss", 0) * num(r["pat_missed"]))


def _tier(value: float, tiers, s: dict) -> float:
    for lo, hi, key in tiers:
        if lo <= value <= hi:
            return s.get(key, 0.0)
    return 0.0


def defense_points(row: dict, opp_row: dict | None, pa: float, s: dict) -> float:
    pts = (s.get("sack", 0) * num(row["def_sacks"]) + s.get("int", 0) * num(row["def_interceptions"])
           + s.get("fum_rec", 0) * num(row["fumble_recovery_opp"]) + s.get("ff", 0) * num(row["def_fumbles_forced"])
           + s.get("def_td", 0) * num(row["def_tds"]) + s.get("def_st_td", 0) * num(row["special_teams_tds"])
           + s.get("safe", 0) * num(row["def_safeties"])
           + s.get("blk_kick", 0) * (num(row["def_punt_blocks"]) + num(row["def_fg_blocks"])))
    pts += _tier(pa, PTS_TIERS, s)
    if opp_row is not None:
        pts += _tier(num(opp_row["passing_yards"]) + num(opp_row["rushing_yards"]), YDS_TIERS, s)
    return pts


def kicks_by_team(pw: list[dict]) -> dict:
    """team -> week -> kickers (gsis) with a stat line for that team that week."""
    out = defaultdict(lambda: defaultdict(set))
    for r in pw:
        if r["position"] == "K":
            out[r["team"]][int(r["week"])].add(r["player_id"])
    return out


def kicker_status(by_team: dict, gsis: str, team: str, week: int) -> str | None:
    """'incumbent' if he kicked his team's latest game before `week`,
    'displaced' if someone else did, None with no team game to go on."""
    weeks = [w for w in by_team.get(team, {}) if w < week]
    if not weeks:
        return None
    return "incumbent" if gsis in by_team[team][max(weeks)] else "displaced"


RECENT_WEEKS = 3   # a kicker who kicked for his team within this many weeks is its kicker (today's window)


def kick_weeks(d) -> dict:
    """{gsis: {week: team}} of every kicker's stat lines in a season's Data (d.rows)."""
    out = {}
    for g, by_wk in (getattr(d, "rows", None) or {}).items():
        ks = {int(w): r.get("team") for w, r in by_wk.items() if r.get("position") == "K"}
        if ks:
            out[g] = ks
    return out


def team_kickers(sleeper_players: dict, week: int, kicks: dict, gsis_of) -> dict:
    """{Sleeper id: nflverse team} of every kicker who counts as his team's kicker in `week`
    (owner, 15 Dec 2026: "If they switch kickers, it's done. This new guy's playing").
    Candidates: kickers Sleeper lists Active on a team and not ruled out (status.player_out_now).
    One counts when he kicked for that team in the last RECENT_WEEKS weeks, or Sleeper's depth chart
    lists him first, or the team has no candidate who kicked recently: then the only candidate, else
    the depth chart's first, then the latest kick for the team, then the Sleeper id (a stable key).
    So a newly signed kicker replaces a ruled-out, released or departed one; a healthy kicking
    starter's backup doesn't count. kicks: kick_weeks(ctx.cur); gsis_of(sp) -> gsis or None."""
    import status as AV
    from sources import nflverse_team
    by_team = defaultdict(list)
    for sid, sp in (sleeper_players or {}).items():
        if (sp or {}).get("position") != "K" or sp.get("status") != "Active" or not sp.get("team"):
            continue
        if AV.player_out_now(sp):
            continue
        team = nflverse_team(sp["team"])
        g = gsis_of(sp)
        last = max((w for w, t in (kicks.get(g) or {}).items() if t == team), default=None) if g else None
        by_team[team].append((str(sid), sp.get("depth_chart_order") == 1, last))
    out = {}
    for team, cands in by_team.items():
        recent = [c for c in cands if c[2] is not None and c[2] >= week - DK.get("kdef.RECENT_WEEKS", RECENT_WEEKS)]
        keep = recent + [c for c in cands if c[1]]
        if not recent:
            keep.append(min(cands, key=lambda c: (not c[1], -(c[2] or 0), c[0])))
        for c in keep:
            out[c[0]] = team
    return out


def recent_for(kicks: dict, gsis: str | None, team: str, week: int) -> bool:
    """Did he kick for `team` in the RECENT_WEEKS weeks before `week`?"""
    return bool(gsis) and any(t == team and w >= week - DK.get("kdef.RECENT_WEEKS", RECENT_WEEKS) for w, t in (kicks.get(gsis) or {}).items())


def gone_from(sp: dict | None, team: str) -> bool:
    """Live: Sleeper lists this kicker on another team or as a free agent, so he no longer kicks for
    `team` (a fact, not a chance: CLAUDE.md "Traded or released players are gone"). Unknown to Sleeper:
    False (no evidence)."""
    if not sp:
        return False
    from sources import nflverse_team
    return not sp.get("team") or nflverse_team(sp["team"]) != team


def newcomers(team_k: dict, sleeper_players: dict, week: int, kicks: dict, gsis_of) -> set:
    """Sleeper ids in team_k (team_kickers) that read the incumbent's chance as newly signed: no recent
    kick for his team, and nobody team_k counts for that team kicked for it recently. A depth-chart
    first beside a sound kicker who kicks (a starter back from a reserve list while the fill-in is
    still on the roster, or a stale depth chart) keeps the learned "displaced" rate, so no team's
    game is counted twice at the incumbent's rate (review, 15 Dec 2026)."""
    recent = {sid: recent_for(kicks, gsis_of((sleeper_players or {}).get(sid) or {}), team, week)
              for sid, team in team_k.items()}
    kicking = {team_k[sid] for sid, r in recent.items() if r}
    return {sid for sid, team in team_k.items() if not recent[sid] and team not in kicking}


def active_events(pw: list[dict], games: dict) -> list[tuple[str, int]]:
    """(status, kicked) for every kicker the board would have projected in each
    week of `pw`: kicked within the previous three weeks, for a team that played
    that week (and whose game has kicking data)."""
    by_team = kicks_by_team(pw)
    by_kicker = defaultdict(dict)
    for r in pw:
        if r["position"] == "K":
            by_kicker[r["player_id"]][int(r["week"])] = r["team"]
    last = max((w for wk in by_kicker.values() for w in wk), default=0)
    out = []
    for w in range(2, last + 1):
        for g, wk in by_kicker.items():
            before = [x for x in wk if x < w]
            if not before or max(before) < w - 3:
                continue
            team = wk[max(before)]
            if (team, w) not in games or w not in by_team.get(team, {}):
                continue
            status = kicker_status(by_team, g, team, w)
            if status:
                out.append((status, 1 if w in wk else 0))
    return out


def _relative(season: int, current: int) -> float:
    return season_share(season, current) / season_share(current, current)


class KickerModel:
    """Team kicker points = a + b*implied team points + c*dome, plus the
    kicker's own shrunk residual (accuracy and leg for long field goals)."""

    SHRINK = 6.0  # games of league-average evidence added to each kicker

    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        s, cur = ctx.s, ctx.inp.season
        X, y, tags, keyed = [], [], [], []
        for d in ctx.seasons:
            team_pts = defaultdict(float)
            kickers = defaultdict(list)
            for r in d.pw:
                if r["position"] == "K":
                    k = (r["team"], int(r["week"]))
                    team_pts[k] += kicker_points(r, s)
                    kickers[k].append(r["player_id"])
            for (team, wk), pts in team_pts.items():
                g = d.games.get((team, wk))
                if not g or g["spread"] is None or g["total"] is None:
                    continue
                X.append([1.0, g["total"] / 2 + g["spread"] / 2, 1.0 if g["dome"] else 0.0])
                y.append(pts)
                tags.append((d.season,))
                keyed.append((d.season, kickers[(team, wk)]))
        self.n = len(X)
        self.coef = wls(X, y, season_weights(tags, cur)) or [2.0, 0.3, 0.5]
        # Each kicker's residual, recent seasons weighted more.
        acc = defaultdict(lambda: [0.0, 0.0])
        for x, yy, (season, ks) in zip(X, y, keyed):
            if len(ks) != 1:
                continue
            res = yy - sum(c * v for c, v in zip(self.coef, x))
            w = _relative(season, cur)
            acc[ks[0]][0] += w * res
            acc[ks[0]][1] += w
        self.resid = {k: a / (wt + self.SHRINK) for k, (a, wt) in acc.items()}
        self._wt = {k: wt for k, (_, wt) in acc.items()}  # evidence behind each residual
        self._cur_kicks = kicks_by_team(ctx.cur.pw)
        self.active = self._learn_active()

    # ---- Is he still his team's kicker? -----------------------------------
    # Kickers are rarely on an injury report: they get cut or replaced instead.
    # A kicker whose team's latest game was kicked by someone else seldom kicks
    # the next one. The rate is learned from 2020 on: each season's rate shrunk
    # toward the pooled one, then weighted by the data policy (current season 50%).
    ACTIVE_PRIOR = 10.0  # pseudo-rows of the pooled rate added to each season

    def _learn_active(self) -> dict:
        cur = self.ctx.inp.season
        counts = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # status -> season -> [kicked, n]
        for d in self.ctx.seasons:
            for status, kicked in active_events(d.pw, d.games):
                c = counts[status][d.season]
                c[0] += kicked
                c[1] += 1
        out = {}
        for status, by_season in counts.items():
            k = sum(c[0] for c in by_season.values())
            n = sum(c[1] for c in by_season.values())
            pooled = k / n if n else 1.0
            num_ = den = 0.0
            for season in range(min(by_season), cur + 1):
                kk, nn = by_season.get(season, [0, 0])
                wt = season_share(season, cur)
                num_ += wt * (kk + self.ACTIVE_PRIOR * pooled) / (nn + self.ACTIVE_PRIOR)
                den += wt
            out[status] = {"rate": num_ / den if den else pooled, "n": n}
        return out

    def p_active(self, gsis: str | None, team: str, week: int, newcomer: bool = False) -> float:
        """Chance he kicks for `team` in `week`, from who kicked its latest game
        before `week` (point-in-time: ctx.cur only holds earlier weeks). newcomer: the team's
        kicker by team_kickers without a recent kick for it (newly signed): the incumbent's rate."""
        status = None if newcomer else kicker_status(self._cur_kicks, gsis, team, week) if gsis else None
        return round(self.active.get(status or "incumbent", {}).get("rate", 1.0), 3)

    def _gsis(self, sp: dict) -> str | None:
        g = self.ctx.cur.gsis_for(sp)
        if g is None and self.ctx.prev is not None:
            g = self.ctx.prev.gsis_for(sp)
        return g

    def project(self, pid: str, sp: dict, team: str, week: int) -> float | None:
        d = self.ctx.cur
        g = d.games.get((team, week))
        if g is None:
            return None
        spread, total, _ = LE.lines(d, team, week, "K", self.ctx)      # Data.lines unless its switch is on
        implied = (total or 44.0) / 2 + (spread or 0.0) / 2
        base = self.coef[0] + self.coef[1] * implied + self.coef[2] * (1.0 if g["dome"] else 0.0)
        return base + self.resid.get(self._gsis(sp), 0.0)

    def ros(self, pid: str, sp: dict, team: str, start: int) -> dict:
        weekly = {w: self.project(pid, sp, team, w) for w in range(start, LAST_REG_WEEK + 1)}
        out = self.ctx.ros(weekly)
        out["weekly"] = {w: (None if v is None else round(v, 1)) for w, v in weekly.items()}
        return out

    def summary(self) -> dict:
        return {"coef": [round(c, 3) for c in self.coef], "games": self.n,
                "terms": ["intercept", "implied team points", "dome"],
                "p_active": {k: round(v["rate"], 3) for k, v in self.active.items()}}


class DefenseModel:
    """Defense points = a + b*opponent implied points + c*the defense's recent
    sacks + takeaways per game (last eight games that season).

    `extra` (optional, off by default) adds challenger terms: a callable
    (season, week, team) -> {name: value} known before that week's kickoff,
    for the names in `extra_names`. Each becomes one more fitted column. Tested
    and not adopted (reports/kdef_qb.md): the opposing QB's quality, EPA, new or
    backup starter, projected sacks and turnovers, and the team being eliminated
    in Week 13+ (pending confirmation on 2026 Weeks 13-17).

    `components` (optional, off by default): a callable (team, week) -> points or None,
    e.g. the component projection (scripts/def_components.py). When it returns a number,
    `project` uses it instead of the fitted line; None falls back to the line. Tested
    rolling-origin 2021-2026 and not adopted (reports/def_components.md)."""

    def __init__(self, ctx: Ctx, extra=None, extra_names: tuple = (), components=None):
        self.ctx = ctx
        self.components = components
        self.extra, self.extra_names = (extra, tuple(extra_names)) if extra else (None, ())
        s, cur = ctx.s, ctx.inp.season
        X, y, tags = [], [], []
        for d in ctx.seasons:
            for (team, wk), row in d.team_rows.items():
                g = d.games.get((team, wk))
                sc = d.score.get((team, wk))
                if not g or sc is None or g["spread"] is None or g["total"] is None:
                    continue
                pressure = self._pressure(d, team, wk)
                if pressure is None:
                    continue
                opp_row = d.team_rows.get((g["opp"], wk))
                X.append([1.0, g["total"] / 2 - g["spread"] / 2, pressure] + self._extra(d.season, wk, team))
                y.append(defense_points(row, opp_row, sc[1], s))
                tags.append((d.season,))
        self.n = len(X)
        self.coef = wls(X, y, season_weights(tags, cur)) or [12.0, -0.3, 0.5] + [0.0] * len(self.extra_names)

    def _extra(self, season: int, week: int, team: str) -> list[float]:
        if not self.extra:
            return []
        vals = self.extra(season, week, team) or {}
        return [float(vals.get(n, 0.0) or 0.0) for n in self.extra_names]

    @staticmethod
    def _pressure(d, team: str, before: int) -> float | None:
        vals = []
        for w in range(before - 1, 0, -1):
            r = d.team_rows.get((team, w))
            if r is not None:
                vals.append(num(r["def_sacks"]) + num(r["def_interceptions"]) + num(r["fumble_recovery_opp"]))
            if len(vals) == 8:
                break
        return statistics.mean(vals) if len(vals) >= 3 else None

    def project(self, team: str, week: int) -> float | None:
        d = self.ctx.cur
        if (team, week) not in d.games:
            return None
        if self.components is not None:
            v = self.components(team, week)
            if v is not None:
                return v
        spread, total, _ = LE.lines(d, team, week, "DEF", self.ctx)    # Data.lines unless its switch is on
        opp_implied = (total or 44.0) / 2 - (spread or 0.0) / 2
        pressure = self._pressure(d, team, min(d.week, week))
        if pressure is None:
            pressure = 3.0
        x = [opp_implied, pressure] + self._extra(self.ctx.inp.season, week, team)
        return self.coef[0] + sum(c * v for c, v in zip(self.coef[1:], x))

    def ros(self, team: str, start: int) -> dict:
        weekly = {w: self.project(team, w) for w in range(start, LAST_REG_WEEK + 1)}
        out = self.ctx.ros(weekly)
        out["weekly"] = {w: (None if v is None else round(v, 1)) for w, v in weekly.items()}
        return out

    def summary(self) -> dict:
        return {"coef": [round(c, 3) for c in self.coef], "games": self.n,
                "terms": ["intercept", "opponent implied points", "sacks+takeaways per game", *self.extra_names]}
