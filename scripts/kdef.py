"""Kicker and team-defense projections, fitted on 2020 onward with the
current season weighted most (model.SEASON_SHARE). Scored with the league's
own settings: distance-weighted field goals and points-allowed tiers."""
from __future__ import annotations

import statistics
from collections import defaultdict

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
        spread, total, _ = d.lines(team, week)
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
                "terms": ["intercept", "implied team points", "dome"]}


class DefenseModel:
    """Defense points = a + b*opponent implied points + c*the defense's recent
    sacks + takeaways per game (last eight games that season)."""

    def __init__(self, ctx: Ctx):
        self.ctx = ctx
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
                X.append([1.0, g["total"] / 2 - g["spread"] / 2, pressure])
                y.append(defense_points(row, opp_row, sc[1], s))
                tags.append((d.season,))
        self.n = len(X)
        self.coef = wls(X, y, season_weights(tags, cur)) or [12.0, -0.3, 0.5]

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
        spread, total, _ = d.lines(team, week)
        opp_implied = (total or 44.0) / 2 - (spread or 0.0) / 2
        pressure = self._pressure(d, team, min(d.week, week))
        if pressure is None:
            pressure = 3.0
        return self.coef[0] + self.coef[1] * opp_implied + self.coef[2] * pressure

    def ros(self, team: str, start: int) -> dict:
        weekly = {w: self.project(team, w) for w in range(start, LAST_REG_WEEK + 1)}
        out = self.ctx.ros(weekly)
        out["weekly"] = {w: (None if v is None else round(v, 1)) for w, v in weekly.items()}
        return out

    def summary(self) -> dict:
        return {"coef": [round(c, 3) for c in self.coef], "games": self.n,
                "terms": ["intercept", "opponent implied points", "sacks+takeaways per game"]}
