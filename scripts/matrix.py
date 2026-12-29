"""Decision matrix: every free signal, weighted by what has actually worked.

For each player-week from 2020 on, record each factor as it stood before
kickoff (features.py) and what he actually scored (Sleeper's own stat lines,
league scoring). Then, per position group, fit weights by ridge regression,
season-weighted so the current season counts most (model.SEASON_SHARE).

A player's value = chance he plays x (intercept + sum of weight x factor),
and the board shows each factor's contribution, so every ranking can be read.

    python scripts/matrix.py build 2020-2026        # cache training rows
    python scripts/matrix.py pack 2020-2025         # commit finished seasons to data/training
    python scripts/matrix.py evaluate --weeks 2-10  # walk-forward on this season, every design
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import coverage as COV  # noqa: E402
import features as F  # noqa: E402
import script_adj  # noqa: E402
import status as AV
import healthy_share as HS  # noqa: E402
import kdef  # noqa: E402
import later_weeks  # noqa: E402
import play_calib as PC  # noqa: E402
from actuals import played, score, week_stats  # noqa: E402
from model import ADJ_GROUPS, SKILL, Ctx, Inputs, ramp_share, season_share  # noqa: E402
from sources import FIRST_SEASON, ROOT, SLEEPER_TO_NFLVERSE_TEAM, Fetcher, kickoff_utc, num  # noqa: E402

NFLVERSE_TO_SLEEPER_TEAM = {v: k for k, v in SLEEPER_TO_NFLVERSE_TEAM.items() if k in ("LAR",)}

# Factors per position group. Each is "known before kickoff".
FACTORS = {
    "skill": ["vol", "sleeper", "recent", "xfp", "rz", "gl", "implied", "coach", "depth1", "depth3p",
              "short_rest", "wind", "cold", "committee", "yac", "broken", "drops",
              "li", "spread", "total", "opp_allowed", "vacated",
              # Usage (reports/own_gap.md): playing time and team volume, both pre-kickoff.
              "snap4", "snap_x_imp", "opp_x_imp"],
    "QB": ["recent", "sleeper", "xfp", "implied", "coach", "wind", "short_rest",
           "li", "spread", "total", "opp_allowed", "rec_out",
           # Our own component QB projection (scripts/qb_proj.py) and whether he is the
           # expected starter (scripts/qb_context.py): both point-in-time.
           "qb_own", "qb_start"],
    "K": ["model", "sleeper", "implied", "dome", "wind", "cold"],
    "DEF": ["model", "sleeper", "opp_implied", "wind"],
}
LABELS = {
    "qb_good": "QB rating (his index)", "qb_good_delta": "QB vs the QB behind his recent numbers",
    "qb_good_pts": "QB quality: points per target effect", "qb_vol_pts": "QB quality: volume effect",
    "qb_up": "QB upgrade", "qb_up_pts": "QB upgrade: points effect",
    "vol": "Volume model (targets/carries x team plays)", "sleeper": "Sleeper projection",
    "recent": "Last 4 healthy games", "xfp": "Expected fantasy points (usage)", "rz": "Red-zone touches/game",
    "gl": "Goal-line touches/game", "implied": "Team implied points", "coach": "Coach pass lean",
    "depth1": "Depth chart: starter", "depth3p": "Depth chart: 3rd or lower", "short_rest": "Short week",
    "wind": "Wind (mph)", "cold": "Freezing", "committee": "RB committee (1A/1B)", "model": "Our K/DEF model",
    "dome": "Dome", "opp_implied": "Opponent implied points",
    "yac": "Rush yards after contact/carry", "broken": "Broken tackles/game", "drops": "Drops/game",
    "li": "Team implied vs week average (log)", "spread": "Spread (+ = favoured)", "total": "Game total vs 44",
    "opp_allowed": "Opponent's points allowed to position (x avg)", "vacated": "Vacated targets/carries (pts)",
    "rec_out": "Share of team targets out injured",
}
LABELS.update({
    "snap4": "Snap share (last 4 healthy games)", "snap_x_imp": "Snap share x team implied points",
    "opp_x_imp": "Opportunity share x team implied points",
    "form_ratio": "Form: last 2 vs last 6 games", "form_x_opp": "Form x opponent allowed",
    "tgt_slope": "Target-share trend (per game)", "snap_slope": "Snap-share trend (per game)",
    "rz_slope": "Red-zone trend (per game)", "cov_edge": "Man/zone matchup (pts)",
    "calib": "Median calibration",
    "qb_own": "Our QB projection (components)", "qb_start": "Expected starter",
    "playoff_prob": "Team playoff odds", "late_cold": "Freezing, Week 14+",
    "elim_late": "Team eliminated, Week 13+", "rookie_late": "Rookie, Week 10+",
    "qb_ps": "Chance he starts when he plays", "qb_av": "Our QB projection x chance he starts",
})
# Challenger variable groups (scripts/challengers.py): not in the champion's
# factors until one beats it walk-forward by the promotion rule.
CHALLENGER_GROUPS = {
    # The user's: recent form against the coming matchup, usage trends, man/zone.
    "form": {"positions": ("RB", "WR", "TE"), "factors": ["form_ratio", "form_x_opp"]},
    "trend": {"positions": ("RB", "WR", "TE"), "factors": ["tgt_slope", "snap_slope", "rz_slope"]},
    # How good his QB is (reports/qb_quality.md): real effect, but no accuracy gain 2021-26.
    "qb_quality": {"positions": ("RB", "WR", "TE"), "factors": ["qb_good_pts", "qb_vol_pts"]},
    "qb_up": {"positions": ("WR",), "factors": ["qb_up", "qb_up_pts"]},
    "coverage": {"positions": ("RB", "WR", "TE"), "factors": ["cov_edge"]},
    # Team situation leads (reports/team_state.md): biased vs our baseline, not yet earned.
    "contender": {"positions": ("QB",), "factors": ["playoff_prob"]},
    "late_cold": {"positions": ("K",), "factors": ["late_cold"]},
    "elim_late": {"positions": ("DEF",), "factors": ["elim_late"]},
    "rookie_late": {"positions": ("WR",), "factors": ["rookie_late"]},
    # QB starter certainty (scripts/qb_avail.py, reports/qb_rushing.md): +0.8% alone, nothing
    # measurable on top of qb_proj's backup hook (2021-2026). Tracked weekly.
    "qb_avail": {"positions": ("QB",), "factors": ["qb_ps", "qb_av"]},
}
# "own" designs predict the conditional median (MAE rewards it; fringe players'
# points are skewed): an offset per projection bin, from training rows only.
CALIBRATE_OWN = True
# We're scored on mean absolute error, which the median minimises: the live designs at
# these positions predict the median too (reports/architecture.md: +1.43% of MAE pooled
# 2021-26, 6 of 6 seasons). Sums (team totals, rest of season) use the mean ("mean").
CALIBRATE_POS = ("QB", "RB", "WR", "TE")
CALIB_EDGES = (3, 5, 7, 9, 12, 15, 20)
SNAP_DEFAULT = 0.6  # no snap data for the window (name mismatch): a typical skill-player share
RIDGE = 1.0


def ridge(positions) -> float:
    """The ridge a fit reads: RIDGE, or a single position's derived value behind derived_calib's switch
    (off: today's RIDGE)."""
    import derived_calib
    return derived_calib.get("matrix.RIDGE", RIDGE, positions[0]) if len(positions) == 1 else RIDGE
# Training switches the weekly wrap experiments with (see wrap.py). Off by default.
RECENCY_HALF_LIFE: float | None = None   # weeks: within the current season, recent weeks count more
SEASON_SHARE_OVERRIDE: list | None = None  # replaces model.SEASON_SHARE for fitting
SEASON_RAMP = True   # current season's share grows with its weeks (model.ramp_share); False = fixed SEASON_SHARE
GROUPS = {"RB": "skill", "WR": "skill", "TE": "skill", "QB": "QB", "K": "K", "DEF": "DEF"}


def group_of(pos: str) -> str | None:
    return GROUPS.get(pos)


# ---------------------------------------------------------------------------
# Loading everything once
# ---------------------------------------------------------------------------
class Universe:
    def __init__(self, f: Fetcher, current: int, league: dict):
        self.f, self.current, self.league = f, current, league
        self.scoring = league["scoring_settings"]
        self.schedule = f.schedule_all()
        self.id_map = f.id_map()
        self.to_sleeper = {g: s for s, g in self.id_map.items()}
        self.raw = {}
        for s in range(FIRST_SEASON, current + 1):
            self.raw[s] = {"player_weeks": f.player_weeks(s, current), "team_weeks": f.team_weeks(s, current),
                           "snaps": f.snaps(s, current), "injuries": f.injuries(s, current)}
        self.pbp = {s: F.pbp_aggregates(f, s, current, need_i10=bool(rz10_pos())) for s in self.raw}
        self.xfp = {s: F.xfp(f, s, current) for s in self.raw}
        try:
            pfr_map = f.pfr_map()
        except Exception:  # noqa: BLE001
            pfr_map = {}
        self.pfr = {s: F.pfr_advanced(f, s, current, pfr_map) for s in self.raw}
        self.cache = {}
        self._depth, self._pplay = {}, {}
        self.midweek_cleared = {}   # {(s, w): gsis ids}: live mid-week lines not read (midweek_lines; qb_avail)
        self._cov = None
        self._draft = None

    def draft_year(self, gsis: str | None) -> int | None:
        """Draft year by gsis id (DynastyProcess ID map), for rookie flags."""
        if self._draft is None:
            import csv
            self._draft = {}
            path = self.f.cache_dir / "db_playerids.csv"
            if path.exists():
                with path.open(newline="") as fh:
                    for r in csv.DictReader(fh):
                        if r.get("gsis_id") not in (None, "", "NA") and r.get("draft_year") not in (None, "", "NA"):
                            self._draft[r["gsis_id"]] = int(float(r["draft_year"]))
        return self._draft.get(gsis) if gsis else None

    @property
    def cov(self) -> COV.Coverage:
        """Man/zone coverage (2023+; seasons without participation data are neutral)."""
        if self._cov is None:
            data = {}
            for s in range(COV.FIRST, self.current + 1):
                try:
                    data[s] = COV.aggregates(self.f, s, self.current)
                except Exception:  # noqa: BLE001  (a missing season only removes the signal)
                    data[s] = {"available": False}
            self._cov = COV.Coverage(data)
        return self._cov

    def depth(self, s):
        if s not in self._depth:
            self._depth[s] = F.DepthCharts(self.f, s, self.current)
        return self._depth[s]

    def pplay(self, season: int) -> F.PlayProbability:
        """Learned from seasons before `season` (and that season's earlier weeks
        don't matter much): point-in-time."""
        if season not in self._pplay:
            data = {}
            for s in range(FIRST_SEASON, season):
                snaps = {(r["player"], r["team"], int(r["week"])) for r in self.raw[s]["snaps"] if num(r["offense_pct"]) > 0}
                names = {(r["player_id"], int(r["week"])) for r in self.raw[s]["player_weeks"]}
                played_keys = set(names)
                for r in self.raw[s]["injuries"]:
                    if (r["full_name"], r["team"], int(r["week"])) in snaps:
                        played_keys.add((r["gsis_id"], int(r["week"])))
                data[s] = (self.raw[s]["injuries"], played_keys)
            self._pplay[season] = F.PlayProbability(data, self.current)
        return self._pplay[season]

    def inputs(self, s: int, w: int) -> Inputs:
        r = self.raw[s]
        return Inputs(season=s, week=w, league=self.league, roster_name="", roster_id=0, roster_players=[],
                      starters=[], reserve=[], sleeper_players={}, player_weeks=r["player_weeks"],
                      team_weeks=r["team_weeks"], snaps=r["snaps"], injuries=r["injuries"], schedule=self.schedule,
                      injury_source="nflverse", history={y: self.raw[y] for y in self.raw if y < s},
                      id_map={})


# ---------------------------------------------------------------------------
# Factor rows for one week
# ---------------------------------------------------------------------------
def _window_mean(table: dict, gsis: str, window: list[dict], season: int, prev: dict | None) -> float | None:
    vals = []
    for g in window:
        src = table if g["season"] == season else (prev or {})
        v = src.get(f"{gsis}|{g['week']}")
        if v is not None:
            vals.append(v)
    return statistics.mean(vals) if vals else None


# Red-zone and goal-line touches a game should count a game without one as 0 (reports/research_rz_window.md). The
# play-by-play tables (features.pbp_aggregates) hold a player-week only when he had a touch there, so the plain
# window mean above skips his empty games and reads "touches a game in the games he had one" (3.0 for a back with
# 9 touches in 3 of his 4 games; the truth is 2.25). The positions listed here read the true mean: all three, on
# the owner's word (15 Dec 2026: "On for all three now", a fact fix). Rolling origin 2021-26 on the Base model it
# is level: RB +0.06% (z 1.3), TE -0.03% (z -0.7), WR -0.03% (z -0.9; changed rows z -1.3). A change here changes
# rz and gl in every row: bump own_model.FIELDS_VERSION, repack data/training and rebuild the Blend's stores (the
# legacy columns carry both). Never a silent flip.
RZ_ZERO_FILL_POS: tuple = ("RB", "WR", "TE")


def rz_zero_fill(pos: str) -> bool:
    return pos in RZ_ZERO_FILL_POS


def pbp_published(agg: dict | None, team: str, week) -> bool:
    """Play-by-play for the team's game is in the aggregates: it had a neutral-situation or a red-zone play there.
    Stat lines arrive before play-by-play, so a played game can still be missing here; that game is unknown, not 0."""
    key = f"{team}|{week}"
    return bool(agg) and (key in (agg.get("proe") or {}) or key in (agg.get("team_rz") or {}))


RZ10_KEYS = {"RB": ("c10", "team_c10"), "WR": ("t10", "team_t10"), "TE": ("t10", "team_t10")}


def rz10_pos() -> tuple:
    """The positions whose rows carry rz10: own_model.RZ10_POS (off: empty)."""
    import own_model
    return tuple(own_model.RZ10_POS)


def inside10_share(pbp: dict, pos: str, gsis: str, window: list[dict]) -> float | None:
    """His share of his team's work inside the 10 over `window` (games he played): carries for an RB, targets for
    a WR or TE; his sum over his team's sum, so a game without one of his counts 0 against the team's plays. A
    game whose play-by-play isn't published, or whose aggregates predate the inside-10 keys, is skipped (unknown,
    never 0). None when no window game is known; 0 when the team had no such play. reports/research_rz_weight.md."""
    keys = RZ10_KEYS.get(pos)
    if not keys:
        return None
    me = tm = 0
    known = False
    for g in window:
        agg = pbp.get(g["season"]) or {}
        if keys[0] not in agg or keys[1] not in agg or not pbp_published(agg, g.get("team"), g["week"]):
            continue
        known = True
        me += agg[keys[0]].get(f"{gsis}|{g['week']}", 0)
        tm += agg[keys[1]].get(f"{g.get('team')}|{g['week']}", 0)
    if not known:
        return None
    return me / tm if tm else 0.0


def touch_window_mean(pbp: dict, key: str, gsis: str, window: list[dict], zero_fill: bool = False) -> float | None:
    """His red-zone (key "rz") or goal-line ("gl") touches a game over the role window (model.role: games he
    played, each with a published stat line). A window game whose play-by-play is published and holds no touch
    of his counts 0; one whose play-by-play isn't out yet is skipped, as is every game outside the window (not
    played). None when no window game has play-by-play. zero_fill False is the old reading (empty games skipped), kept for
    positions outside RZ_ZERO_FILL_POS; week_rows passes rz_zero_fill(pos)."""
    vals = []
    for g in window:
        agg = pbp.get(g["season"]) or {}
        v = (agg.get(key) or {}).get(f"{gsis}|{g['week']}")
        if v is None and zero_fill and pbp_published(agg, g.get("team"), g["week"]):
            v = 0
        if v is not None:
            vals.append(v)
    return statistics.mean(vals) if vals else None


def _pfr_window(U: "Universe", gsis: str, window: list[dict], season: int) -> dict:
    """Efficiency over the role window: yards after contact per carry, broken
    tackles and drops per game."""
    yac = car = brk = drp = n = 0.0
    for g in window:
        d = U.pfr.get(g["season"], {}).get(f"{gsis}|{g['week']}")
        if not d:
            continue
        n += 1
        yac += d.get("rushing_yards_after_contact", 0.0)
        car += d.get("carries", 0.0)
        brk += d.get("rushing_broken_tackles", 0.0) + d.get("receiving_broken_tackles", 0.0)
        drp += d.get("receiving_drop", 0.0)
    if not n:
        return {}
    return {"yac": yac / car if car else 0.0, "broken": brk / n, "drops": drp / n}


ALLOWED_WINDOW = 5    # games behind "opponent allowed": each defence's last five (rule 1's window)
ALLOWED_K = 3.0       # games of league-average evidence the ratio is shrunk with


def allowed_recent(d, scoring: dict, week: int, with_kdef: bool = False) -> tuple[dict, dict]:
    """The one measure of a defence against a position (the model's input and the schedule view's
    rank, scripts/sched_view.py): {(defence, pos): the fantasy points, in league scoring, it allowed
    to the position in each of its last five games before `week`, newest first} and {pos: the
    league's average game}. Point-in-time: only games with published stat lines count (d is cut at
    its week), so a scheduled, unplayed game is not there.

    with_kdef adds K and DEF on the same definition, for display only (no model reads them): the
    kicker points a team allowed, and for "DEF" the points an OFFENCE gave up to the defences it
    faced (the key is the offence). Both count every team game with published team stats, so a game
    without a kicker's line counts 0."""
    from model import total_points
    per = defaultdict(lambda: defaultdict(float))   # (defense, pos) -> week -> points
    for r in d.pw:
        pos = r["position"]
        if pos in SKILL + ("QB",):
            per[(r["opponent_team"], pos)][int(r["week"])] += total_points(r, scoring, pos)
    if with_kdef:
        for (team, wk), row in d.team_rows.items():
            g, sc = d.games.get((team, wk)), d.score.get((team, wk))
            if not g:
                continue
            per[(g["opp"], "K")][wk] += 0.0
            if sc is not None:
                per[(g["opp"], "DEF")][wk] += kdef.defense_points(row, d.team_rows.get((g["opp"], wk)), sc[1], scoring)
        for r in d.pw:
            g = d.games.get((r["team"], int(r["week"]))) if r["position"] == "K" else None
            if g:
                per[(g["opp"], "K")][int(r["week"])] += kdef.kicker_points(r, scoring)
    league = defaultdict(list)
    for (dfn, pos), wk in per.items():
        league[pos].extend(wk.values())
    avg = {pos: statistics.mean(v) for pos, v in league.items() if v}
    recent = {key: [wk[w] for w in sorted(wk, reverse=True) if w < week][:ALLOWED_WINDOW] for key, wk in per.items()}
    return recent, avg


def allowed_ratio(recent: list, a: float, k: float = ALLOWED_K) -> float:
    """Points allowed over those games relative to the league average game `a`, shrunk toward 1
    with k games of average evidence. >1 = soft against that position (e.g. 1.15 = 15% more)."""
    return (sum(recent) + k * a) / ((len(recent) + k) * a)


def opp_allowed(d, scoring: dict, week: int, k: float = ALLOWED_K) -> dict:
    """Fantasy points each defense allowed to each position over its last five
    games, relative to the league average, shrunk toward 1 with k games of
    average evidence. >1 = soft against that position (e.g. 1.15 = 15% more)."""
    recent, avg = allowed_recent(d, scoring, week)
    return {key: allowed_ratio(r, avg[key[1]], k) for key, r in recent.items() if avg.get(key[1])}


def vacated(d, report: dict, week: int, hurt: dict | None = None) -> dict:
    """Share of each team's targets and carries (last four team games) that
    belonged to players expected out this week (status.py: ruled out or Doubtful).
    hurt: {gsis: chance} (hurt_chances): read by that chance, not the left-over status."""
    out = {}
    hurt = hurt or {}
    teams = {t for (t, _w) in d.games if _w == week}
    absent = [g for g, (st, _) in report.items()     # asked once, not per team
              if (AV.likely_out(None, hurt[g]) if g in hurt else AV.expected_out(st))]
    for team in teams:
        weeks = [w for w in range(week - 1, 0, -1) if (team, w) in d.team][:4]
        tt = sum(d.team[(team, w)]["tgt"] for w in weeks) or 1.0
        tc = sum(d.team[(team, w)]["car"] for w in weeks) or 1.0
        tg = defaultdict(float); ca = defaultdict(float)
        for w in weeks:
            for r in d.by_team_week.get((team, w), []):
                tg[r["player_id"]] += num(r["targets"]); ca[r["player_id"]] += num(r["carries"])
        gone = [g for g in absent if d.last_team.get(g) == team]
        out[team] = (min(0.6, sum(tg[g] for g in gone) / tt), min(0.6, sum(ca[g] for g in gone) / tc), gone)
    return out


def zero_points(m: dict | None, names=ADJ_GROUPS["Injuries around him"]) -> dict:
    """Display only (model.adjustments): each of these linear inputs' points at input 0, i.e. with
    nobody out, in the fitted model `m` (beta, mu, sd per name). {} without a fitted model."""
    if not m or not m.get("names"):
        return {}
    return {n: m["beta"][i + 1] * (0.0 - m["mu"][i]) / m["sd"][i]
            for i, n in enumerate(m["names"]) if n in names and m["sd"][i]}


def vacated_who(d, report: dict, week: int, team: str, gone: list, live_status=None) -> list[dict]:
    """Display only (no model reads it): the teammates `vacated` counted for `team` (its `gone`), each
    with name, position, status and the share of the team's targets and carries he held over the
    same four team games; only those who held some. live_status(gsis): Sleeper's status now, or None.
    The status shown is the more serious of the report's and Sleeper's (status.more_serious), Sleeper's
    on a tie (newer and more specific: "IR" where the report says "Out")."""
    weeks = [w for w in range(week - 1, 0, -1) if (team, w) in d.team][:4]
    tt = sum(d.team[(team, w)]["tgt"] for w in weeks) or 1.0
    tc = sum(d.team[(team, w)]["car"] for w in weeks) or 1.0
    tg, ca, who = defaultdict(float), defaultdict(float), {}
    for w in weeks:
        for r in d.by_team_week.get((team, w), []):
            if r["player_id"] in gone:
                tg[r["player_id"]] += num(r["targets"]); ca[r["player_id"]] += num(r["carries"])
                who[r["player_id"]] = (r.get("player_display_name") or "", r.get("position") or "")
    out = []
    for g in gone:
        if g not in who or (tg[g] <= 0 and ca[g] <= 0):
            continue
        st = AV.more_serious(live_status(g) if live_status else None, (report.get(g) or (None, None))[0])
        out.append({"gsis": g, "name": who[g][0], "pos": who[g][1], "status": st, "tgt": tg[g] / tt, "car": ca[g] / tc})
    return out


VAC_MIN_SHARE = 0.10


def vac_named(who: list[dict], gsis: str, pos: str, exp_targets: float = 0.0, exp_carries: float = 0.0) -> list[dict]:
    """Display only: the counted teammates (vacated_who) behind a row's vacated and rec_out, as
    {name, pos, status} (no shares), the row's own player left out, ordered by the volume each frees
    for him: his expected targets x the teammate's target share + carries x carry share (targets
    count at least a little, so a back with no expected targets still names a receiver out). A QB's
    list (rec_out) reads the targets out only; a teammate who frees nothing for him isn't named."""
    if pos == "QB":
        et, ec = 1.0, 0.0
    else:
        et, ec = max(exp_targets or 0.0, 1e-6), max(exp_carries or 0.0, 0.0)
    # Only the significant ones (owner, 16 Dec 2026): a teammate who held under VAC_MIN_SHARE of the team's targets
    # and of its carries isn't named; the numbers still count him (this list is display only).
    rel = [(x["tgt"] * et + x["car"] * ec, x) for x in who if x.get("gsis") != gsis
           and max(x.get("tgt") or 0.0, x.get("car") or 0.0) >= VAC_MIN_SHARE]
    rel = sorted([(k, x) for k, x in rel if k > 0], key=lambda t: -t[0])
    return [{"name": x["name"], "pos": x["pos"], "status": x["status"]} for _k, x in rel]


def committee(ctx: Ctx, team: str, week: int) -> float:
    """1 when the team's top RB has under 55% of RB carries over its last four games."""
    d = ctx.cur
    tot = defaultdict(float)
    weeks = [w for w in range(week - 1, 0, -1) if (team, w) in d.team][:4]
    for w in weeks:
        for r in d.by_team_week.get((team, w), []):
            if r["position"] == "RB":
                tot[r["player_id"]] += num(r["carries"])
    allc = sum(tot.values())
    return 1.0 if allc and max(tot.values()) / allc < 0.55 else 0.0


def _slope(vals: list[float]) -> float:
    """Least-squares slope per game, oldest to newest; 0 with under 3 games."""
    n = len(vals)
    if n < 3:
        return 0.0
    mx = (n - 1) / 2
    my = sum(vals) / n
    den = sum((i - mx) ** 2 for i in range(n))
    return sum((i - mx) * (v - my) for i, v in enumerate(vals)) / den


def usage_form(U: Universe, prof: dict, gsis: str, s: int, scoring: dict) -> dict:
    """Point-in-time usage, form and trend factors from the role window (the
    last four healthy games: games he left hurt and inflated roles are already
    left out by model.role) and this season's healthy games."""
    from model import total_points
    win = prof["role"]["window"]
    snaps = [g["snap"] for g in win if g.get("snap") is not None]
    opp = sum(g["targets"] + g["carries"] for g in win)
    team = sum(g["team_tgt"] + g["team_car"] for g in win)
    chron = list(reversed(win))
    rz_of = lambda g: (U.pbp.get(g["season"], {}).get("rz") or {}).get(f"{gsis}|{g['week']}", 0)  # noqa: E731
    pts = [total_points(g["row"], scoring, prof["pos"]) for g in prof["role"]["games"]
           if g.get("healthy") and g.get("row") and g["season"] == s]
    if len(pts) >= 3:
        l2, l6 = sum(pts[:2]) / 2, sum(pts[:6]) / len(pts[:6])
        ratio = max(0.5, min(2.0, (l2 + 2.0) / (l6 + 2.0)))
    else:
        ratio = 1.0
    return {"snap4": sum(snaps) / len(snaps) if snaps else SNAP_DEFAULT,
            "opp_share": opp / team if team else 0.0, "form_ratio": ratio,
            "tgt_slope": _slope([g["share"] for g in chron]),
            "snap_slope": _slope([g["snap"] for g in chron if g.get("snap") is not None]),
            "rz_slope": _slope([float(rz_of(g)) for g in chron])}


def off_report_absences(ctx: Ctx, report: dict):
    """f(gsis, team) -> chance he is back this week, for a player missing games
    while off the injury report (returns.py's "IR" state), else None."""
    try:
        import returns as RT
        params = RT.load_params()
        if not params:
            return lambda g, t: None
        ret = RT.Returns(ctx, params)
    except Exception:  # noqa: BLE001  (no return model: p_play stays from the report)
        return lambda g, t: None

    def f(gsis: str, team: str) -> float | None:
        try:
            st = ret.state(gsis, team)
        except Exception:  # noqa: BLE001
            return None
        if not st or st["status"] != "IR":
            return None
        return round(ret.model.curve(st)[0], 3)
    return f


def qb_factors(U: Universe, s: int, w: int, gsis: str, team: str, recent: float | None) -> dict:
    """qb_own: our component projection (falls back to his last-4 average when it
    can't be built); qb_start: 1 when he is the expected starter."""
    own = start = None
    try:
        import qb_proj
        v = qb_proj.qb_value(U, s, w, gsis, team)
        own = v.get("pts") if v else None
    except Exception:  # noqa: BLE001  (missing play-by-play: fall back)
        own = None
    try:
        import qb_context
        start = 1.0 if qb_context.context_for(U).expected_starter(team, s, w)[0] == gsis else 0.0
    except Exception:  # noqa: BLE001
        start = None
    out = {"qb_own": own if own is not None else recent, "qb_start": start if start is not None else 1.0}
    out.update(qb_avail_factors(U, s, w, gsis, team, out["qb_own"]))
    return out


def qb_avail_factors(U: Universe, s: int, w: int, gsis: str, team: str, own: float | None) -> dict:
    """Starter certainty (scripts/qb_avail.py, point-in-time): qb_ps = chance he started given
    he took a snap; qb_pfield = chance he takes a snap (the QB's p_play); qb_av = qb_ps x his
    full game as the starter + (1 - qb_ps) x relief points. Challenger factors (CHALLENGER_GROUPS
    "qb_avail"): on top of qb_proj's backup hook they added nothing (reports/qb_rushing.md)."""
    try:
        import qb_avail
        import qb_proj
        a = qb_avail.start_prob(U, s, w, gsis, team)
        full = qb_proj.qb_value(U, s, w, gsis, team, as_starter=True)
        fpts = full["pts"] if full else (own or 0.0)
        return {"qb_ps": a["p_start_if_on"], "qb_pfield": a["p_field"],
                "qb_av": round(qb_avail.expected_if_on(U, s, w, gsis, team, fpts), 3)}
    except Exception:  # noqa: BLE001  (no play-by-play or depth chart: neutral values)
        return {"qb_ps": 1.0, "qb_pfield": None, "qb_av": own}


def _nflverse_status(U: Universe, s: int, w: int, gsis: str) -> str | None:
    try:
        import qb_context
        return qb_context.context_for(U).status.get((s, w, gsis))
    except Exception:  # noqa: BLE001
        return None


def qb_moved(U: Universe, s: int, w: int, gsis: str, team: str) -> str | None:
    """The team a QB is expected to START for this week when that isn't his last team: listed
    first on its depth chart before kickoff (a trade or signing, e.g. Flacco to CIN in 2025 Week 6)."""
    try:
        import qb_avail
        t = qb_avail.starter_team(U, s, w, gsis, team)
    except Exception:  # noqa: BLE001
        return None
    return t if t and t != team else None


def _hurt_qb_starter(U, r: dict) -> tuple[bool, float | None]:
    """(his team's starter when healthy, his full game as the starter) for a QB row in the hurt
    state. The starter test is the one his later weeks use (qb_context.out_starter, through
    model.qb_out_starter): asked with his own status left out, so nobody's expected starter moves.
    The level is the component model's projection of him as the starter this week (qb_proj
    as_starter: the anchor model.qb_ros puts under an absent starter's later weeks), else his
    last-4 average (qb_factors' own fallback); None when neither exists.
    (False, None) without U or the QB context: he is read as a backup, as before."""
    if U is None or r.get("season") is None or r.get("week") is None:
        return False, None
    try:
        import qb_context
        if not qb_context.out_starter(qb_context.context_for(U), r["season"], r["week"], r["gsis"], r["team"]):
            return False, None
    except Exception:  # noqa: BLE001  (no depth charts or play-by-play)
        return False, None
    try:
        import qb_proj
        full = qb_proj.qb_value(U, r["season"], r["week"], r["gsis"], r["team"], as_starter=True)
        pts = full.get("pts") if full else None
    except Exception:  # noqa: BLE001  (no play-by-play: his recent level)
        pts = None
    return True, pts if pts is not None else r.get("recent")


def hurt_returns(ctx: Ctx, sleeper_players: dict):
    """returns.Returns for the hurt family on a live pass, or None (no parameters, no return model):
    built once per week_rows and shared by hurt_chances (teammates' roles) and the hook."""
    try:
        import returns as RT
        params = RT.load_params()
        if not params:
            return None
        return RT.Returns(ctx, params, RT.live_statuses(ctx, sleeper_players))
    except Exception:  # noqa: BLE001  (no return model: the chance stays the report's)
        return None


def hurt_chances(ctx: Ctx, cands, sleeper_players: dict, ret=None) -> dict:
    """{gsis: the hurt family's chance he plays his team's next game} for the candidates in the state
    (returns.Returns.this_week_hurt; Out or Doubtful by the row's merged status, RB/WR/TE/QB).
    cands: dicts with gsis, team, pos, sleeper_id, status (a row, or a recent player before his row).
    The one reader of the chance: the hook (his own p_play) and, before the rows, his teammates' roles
    (week_rows: p_play_roles, rows_out_now, vacated; reports/research_teammate_doubt.md, the leak)."""
    cand = [r for r in cands if r.get("pos") in SKILL + ("QB",) and r.get("gsis")
            and AV.category(r.get("status")) in (AV.OUT, AV.DOUBTFUL)]
    if not cand:
        return {}
    ret = ret if ret is not None else hurt_returns(ctx, sleeper_players)
    if ret is None:
        return {}
    out = {}
    for r in cand:
        sp = sleeper_players.get(r.get("sleeper_id") or "") or {}
        try:
            p = ret.this_week_hurt(r["gsis"], r["team"], r["pos"], sp.get("injury_status"),
                                   sp.get("injury_body_part"), sp.get("injury_notes"))
        except Exception:  # noqa: BLE001
            p = None
        if p is not None:
            out[r["gsis"]] = p
    return out


def hurt_this_week(ctx: Ctx, rows: list[dict], sleeper_players: dict, qb_field: dict | None = None,
                   U: Universe | None = None, ret=None) -> int:
    """Live boards only, the one hook: this week's chance of playing for a player hurt in the game
    just played whose week's injury report has not ruled yet (returns.HURT), whatever the injury and
    position the family is served for (returns.HurtServed: the fit's table, adopted on calibration).
    Sleeper's left-over Out or Doubtful is not a ruling, but it made his chance 0 (merge_live_report,
    features.PlayProbability); it becomes the family's chance that he plays his team's next game
    (returns.Returns.this_week_hurt: the state his later weeks read). His status stays as it is;
    the lineup reads him as a player in doubt (model.hurt_pending).
    The chance multiplies his value IF HE PLAYS, so that value must be the one he plays at. For an
    RB, WR or TE the row already is. A QB's row is not: qb_context skips a ruled-out QB, so the row
    is a backup's (qb_start 0: his backup share, about 1 point). So, for any QB in the state:
      his team's starter when healthy (_hurt_qb_starter)  the row becomes his row as the starter
          (qb_start 1, qb_own his full game) and the chance is the family's as it stands: the
          number the same game got as next week's game (waivers' fallback), so one game has one
          chance across builds. Nobody else's row moves; his receivers still read the expected
          starter (qb_context). With no starter level to give him he is held out of the hook:
          Out this week, as before, which is what his card then says;
      anyone else (a backup who is out)  his row stays a backup's and his chance keeps the cap of
          his chance of taking a snap (qb_field: his qb_pfield).
    2020-26, QBs who left their last game early and are on the next report (102): the 40 who
    started that game played the next one 38% of the time (the family says 40%), always as the
    starter, for 13.7 points against a level of 14.7; the others played 19%.
    The chance keeps the curve's 4 decimals, so this week's chance of being back, to 2 decimals, is
    never above the next game's (returns.week_only_curve joins at the same 4).
    Marks the row p_basis "hurt". Returns how many rows moved.
    Never called for history, replays or the training rows (week_rows with live=False), so no
    learned table moves; graded as a probability in reports/returns.md ("This week's chance").
    The chance itself is hurt_chances' (ret: week_rows' shared returns.Returns); teammates' roles
    read the same chance before the rows are built (week_rows)."""
    chances = hurt_chances(ctx, rows, sleeper_players, ret)
    n = 0
    for r in rows:
        p = chances.get(r.get("gsis")) if r.get("gsis") else None
        if p is None or AV.category(r.get("status")) not in (AV.OUT, AV.DOUBTFUL) \
                or r.get("pos") not in SKILL + ("QB",):
            continue
        if r["pos"] == "QB":
            starter, full = _hurt_qb_starter(U, r)
            if starter and full is None:
                continue                      # held: no starter level to multiply the chance by
            if starter:
                r["qb_start"], r["qb_own"] = 1.0, full
            else:
                pf = (qb_field or {}).get(r["gsis"])
                p = min(p, pf) if pf is not None else p
        r["p_play"] = round(p, 4)
        r["p_basis"] = "hurt"
        n += 1
    return n


def merge_live_report(report: dict, sleeper_players: dict, id_map: dict, reasons: dict | None = None) -> dict:
    """Live boards: {gsis: (report status, practice)} with Sleeper's current statuses merged in
    (in place). The nflverse report isn't out until Thursday/Friday, and game-day downgrades and
    inactives reach Sleeper first, so Sleeper's status counts for anyone the report doesn't list,
    or when it's more serious (Questionable on Friday, Out on Sunday). The practice status is kept.
    Stored in the report's terms (status.py): every status that rules him out this week (IR, PUP,
    NFI, suspended, COV, NA, DNR) is "Out", a string nobody has listed is "Questionable", and a
    healthy word ("Active", "Probable", "Note") is no listing: it adds nothing.
    reasons ({gsis: the nflverse line's reason}, in place): a status Sleeper raises drops that line's
    reason, which is older than Sleeper's news, so his chance reads the pooled cell, not a reason cell
    (reports/noninjury_review.md)."""
    for sid, sp in sleeper_players.items():
        g = id_map.get(sid)
        if not g:
            continue
        old, prac = report.get(g, (None, None))
        new = AV.merge(old, sp.get("injury_status"))
        if AV.severity(new) > AV.severity(old):
            report[g] = (new, prac)
            if reasons is not None:
                reasons.pop(g, None)
    return report


NON_INJURY = AV.NON_INJURY
non_injury = AV.non_injury      # one reader of a report line's reason (status.py)


def midweek_lines(report: dict, inj_rows: list, week: int, kickoffs: dict, now) -> set:
    """Live boards: a non-injury practice line with no game status, before his team's final
    report, is not read (in place: its practice is cleared, so the chance is the no-listing one).
    Returns the gsis ids cleared.
    nflverse's current-week file is refreshed daily through the week and carries the latest day's
    practice line (Wednesday's or Thursday's for a Sunday game), with no game status: statuses come
    only with the final report. The chance table (features.PlayProbability) is fitted on final
    lines, where a DNP with no status mixes players resting or away (90% play) with injured ones the
    team left unlisted (29%). Mid-week a rest or personal day is not news: it reads no listing
    (reports/research_midweek_practice.md). A limited or full line with no status is cleared too
    (its final cells are 0.92-0.94, so little moves). An injured DNP with no status keeps today's
    reading. The final report has ruled for a team as returns.report_pending says: a game status
    for any player of his team, or of a team playing on the same date, that week on the nflverse
    report, or the day before his game (kickoff - returns.FINAL_REPORT_LEAD). From then on, and for
    any listed status (Questionable included), today's rule applies.
    report: {gsis: (status, practice)} after Sleeper's merge; inj_rows: the season's nflverse
    report rows; kickoffs: {nflverse team: kickoff (UTC datetime)}; now: UTC datetime."""
    import returns as RT
    rows = [r for r in inj_rows if int(r["week"]) == week]
    rep = RT.Reports(rows)
    by_g = {r["gsis_id"]: r for r in rows if r.get("gsis_id")}
    cleared = set()
    for g, (st, pr) in list(report.items()):
        lvl = AV.practice(pr)
        if st or lvl == "none" or g not in by_g:
            continue
        r = by_g[g]
        if lvl == "dnp" and not non_injury(r.get("practice_primary_injury") or r.get("report_primary_injury")):
            continue
        team = r.get("team")
        kick = kickoffs.get(team)
        if kick is None:
            continue
        if RT.report_pending(rep, team, week, now, kick, kickoffs):
            report[g] = (None, None)
            cleared.add(g)
    return cleared


def rows_out_now(recent_players: dict, report: dict, pplay, absent, hurt: dict | None = None) -> set:
    """Rule 3's "out this week" for the matrix rows: the gsis ids expected to miss this week.
    One definition (status.out_now): a status that rules him out, else a chance of playing under
    AV.OUT_NOW_P (Doubtful, Questionable after no practice). A player off the report who is
    missing games goes in with his chance of being back (`absent`: off_report_absences).
    recent_players: {gsis: his last stat row}; report: {gsis: (status, practice)};
    pplay: features.PlayProbability, read as teammates' roles read it (`p_roles`: the pooled cell, not
    the reason split that prices his own chance; reports/research_noninjury_reasons.md, "Own chance only").
    hurt: {gsis: chance} for players hurt in the game just played (hurt_chances): their left-over status
    is not a ruling, so they count by that chance (status.likely_out(None, p))."""
    hurt = hurt or {}

    def chance(g, last):
        if g in hurt:
            return g, None, hurt[g]
        st, pr = report.get(g, (None, None))
        p = pplay.p_roles(st, pr)
        back = absent(g, last["team"]) if st is None and p >= AV.OUT_NOW_P else None
        return g, st, p if back is None else min(p, back)
    return AV.out_now(chance(g, last) for g, last in recent_players.items())


def week_rows(U: Universe, s: int, w: int, sleeper_players: dict | None = None,
              only: set[str] | None = None, live: bool = False, force: dict | None = None) -> list[dict]:
    """One row per projectable player for (season, week): factors + actual.
    force: {gsis: "Out" | None} sets those players' report entries after Sleeper's merge, for the
    page's with/without line (scripts/with_without.py): "Out" rules him out, None clears his
    listing (he plays). The board's values are the chance-weighted mix of the two (with_without.mix,
    model.teammate_doubt_mix); a forced player keeps his forced state for his teammates' roles."""
    inp = U.inputs(s, w)
    inp.id_map = U.id_map
    ctx = Ctx(inp, cache=U.cache)
    rz10_on = rz10_pos()
    km, dm = kdef.KickerModel(ctx), kdef.DefenseModel(ctx)
    d = ctx.cur
    games = {k[0]: g for k, g in d.games.items() if k[1] == w}
    if not games:
        return []
    # A live board refetches this week's file (news moves it); a replay (no Sleeper statuses) keeps the cache.
    sl_proj = F.sleeper_week_proj(U.f, s, w, live=live and bool(sleeper_players))
    stats = {} if live else week_stats(U.f, s, w, final=s < U.current)
    lean = F.coach_lean(U.pbp, U.schedule, s, w, U.current)
    depth = U.depth(s)
    pplay = U.pplay(s)
    game_row = {}
    for g in U.schedule:
        if int(g["season"]) == s and int(g["week"]) == w:
            game_row[g["home_team"]] = (g, True)
            game_row[g["away_team"]] = (g, False)
    report, reasons = {}, {}
    for r in U.raw[s]["injuries"]:
        if int(r["week"]) == w:
            report[r["gsis_id"]] = (r["report_status"] or None, r["practice_status"] or None)
            reasons[r["gsis_id"]] = F.reason_of(r)
    midweek = set()
    if live and sleeper_players:
        merge_live_report(report, sleeper_players, U.id_map, reasons)
        midweek = midweek_lines(report, U.raw[s]["injuries"], w,
                                {t: kickoff_utc(g) for t, (g, _) in game_row.items()}, datetime.now(timezone.utc))
    if live and hasattr(U, "midweek_cleared"):
        U.midweek_cleared[(s, w)] = midweek
    for g, st in (force or {}).items():
        if st is None:
            report.pop(g, None)
        else:
            report[g] = (st, None)
    prev_xfp = U.xfp.get(s - 1)
    try:  # team situation before this week (scripts/team_state.py); neutral if unavailable
        import team_state as TS
        tstate = TS.team_state(U, s, w)
    except Exception:  # noqa: BLE001
        tstate = {}
    allowed = opp_allowed(d, U.scoring, w)
    # Hurt in the game just played (live only): his left-over Out or Doubtful is not a ruling, so his
    # teammates' roles read the hurt family's chance (rule 3's out_now, vacated, p_play_roles), the
    # number his own row gets from the hook below. RB/WR/TE (the tested rows); a QB's receivers read
    # qb_context. A teammate forced for the with/without line keeps the forced state.
    recent_players = {}
    for gsis, by_wk in d.rows.items():
        # Any game this season: players back from a long injury (e.g. DeVonta Smith,
        # Weeks 4-10) still get a row; whether he plays comes from the injury report.
        wks = [k for k in by_wk if k < w]
        if not wks:
            continue
        last = by_wk[max(by_wk)]
        if last["position"] in SKILL + ("QB",):
            recent_players[gsis] = last
    hurt_ret, hurt = None, {}
    if live and sleeper_players:
        hurt_ret = hurt_returns(ctx, sleeper_players)
        hurt = hurt_chances(ctx, [{"gsis": g, "team": last["team"], "pos": last["position"],
                                   "sleeper_id": U.to_sleeper.get(g), "status": report.get(g, (None, None))[0]}
                                  for g, last in recent_players.items()
                                  if last["position"] in SKILL and g not in (force or {})],
                            sleeper_players, hurt_ret) if hurt_ret is not None else {}
    vac = vacated(d, report, w, hurt)
    who_cache = {}

    def vac_out(team, gsis, pos, exp_targets=0.0, exp_carries=0.0):
        """Live display: vac_named on the team's counted teammates (vacated_who), once per team."""
        if team not in who_cache:
            def sl_status(g):
                return (sleeper_players or {}).get(U.to_sleeper.get(g) or "", {}).get("injury_status")
            who_cache[team] = vacated_who(d, report, w, team, vac.get(team, (0, 0, []))[2], sl_status)
        return vac_named(who_cache[team], gsis, pos, exp_targets, exp_carries)
    absent = off_report_absences(ctx, report) if not live else (lambda g, t: None)
    implied_all = []
    for t in games:
        sp_, to_, _ = d.lines(t, w)
        implied_all.append((to_ or 44) / 2 + (sp_ or 0) / 2)
    week_avg = statistics.mean(implied_all) if implied_all else 22.0

    def common(team, row):
        g, home = game_row[team]
        x = games[team]
        spread, total, _ = d.lines(team, w)
        wx = F.game_weather(g, live)
        rest = F.rest_days(g, home)
        imp = (total or 44) / 2 + (spread or 0) / 2
        pos = row.get("pos")
        return {"implied": imp, "opp_implied": (total or 44) / 2 - (spread or 0) / 2,
                # Game script, scale-free: log of team implied vs that week's average,
                # spread (+ = favoured; blowouts lean run) and total (shootouts).
                "li": math.log(max(imp, 5) / week_avg), "spread": spread or 0.0, "total": (total or 44.0) - 44.0,
                "opp_allowed": allowed.get((x["opp"], pos), 1.0) if pos in SKILL + ("QB",) else 1.0,
                "rec_out": vac.get(team, (0, 0, []))[0],
                "wind": wx["wind"], "wind_dir_deg": wx.get("wind_dir_deg"),   # the direction is display only
                # Where the wind came from (features.game_weather): "default" is the 8.0 stand-in, not a value.
                "wind_src": wx.get("source"),
                **F.rain_row(g, wx, live),      # rain_mm, only while a rain switch is on (off: no key)
                "cold": 1.0 if wx["temp_f"] < 32 else 0.0, "dome": 1.0 if x["dome"] else 0.0,
                "short_rest": 1.0 if rest is not None and rest < 6 else 0.0, "coach": lean.get(team, 0.0),
                "kickoff": kickoff_utc(g).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "playoff_prob": (tstate.get(team) or {}).get("playoff_prob", 0.5),
                "elim_late": 1.0 if (w >= 13 and (tstate.get(team) or {}).get("eliminated")) else 0.0,
                "late_cold": 1.0 if (w >= 14 and wx["temp_f"] < 32) else 0.0,
                "rookie_late": 1.0 if (w >= 10 and row.get("gsis") and U.draft_year(row.get("gsis")) == s) else 0.0,
                **row}

    rows = []
    qb_field = {}
    # Skill players and QBs: everyone with a game in the last four team weeks (recent_players, above).
    # Rule 3, conditional (model.NOISE_IF_BACK_ONLY): teammates expected out this week, set
    # before any role is computed.
    d.out_now = rows_out_now(recent_players, report, pplay, absent, hurt)
    if HS.any_on():   # fully healthy games (healthy_share.py): who is listed hurt now, Sleeper's statuses merged live
        d.listed_now = HS.listed(report, reasons)
    for gsis, last in recent_players.items():
        team, pos = last["team"], last["position"]
        moved_from = None
        if pos == "QB":
            # A QB first on another team's pre-kickoff chart starts for that team this week.
            new = qb_moved(U, s, w, gsis, team)
            if new and new in games:
                moved_from, team = team, new
        if team not in games:
            continue
        spid = U.to_sleeper.get(gsis)
        if only is not None and spid not in only:
            continue
        sp = {"player_id": "gsis:" + gsis, "gsis_id": gsis, "full_name": last["player_display_name"],
              "position": pos, "team": moved_from or team}   # his own games: the team he played for
        prof = ctx.profile("gsis:" + gsis, sp)
        if not prof or not prof["role"]["window"]:
            continue
        win = prof["role"]["window"]
        st_proj = sl_proj.get(spid) if spid else None
        status, practice = report.get(gsis, (None, None))
        row = {"season": s, "week": w, "gsis": gsis, "sleeper_id": spid, "name": last["player_display_name"],
               "pos": pos, "team": team,
               "sleeper": score(st_proj, U.scoring) if st_proj else None,
               "recent": prof["recent_pts"],
               "xfp": _window_mean(U.xfp[s], gsis, win, s, prev_xfp),
               "rz": touch_window_mean(U.pbp, "rz", gsis, win, rz_zero_fill(pos)) or 0.0,
               "gl": touch_window_mean(U.pbp, "gl", gsis, win, rz_zero_fill(pos)) or 0.0,
               **({"rz10": inside10_share(U.pbp, pos, gsis, win) or 0.0} if pos in rz10_on else {}),
               **_pfr_window(U, gsis, win, s),
               "status": status, "practice": practice,
               # His own chance reads the line's reason (rest vs injured); teammates' roles (own_model's
               # shares, its QB starter) read p_play_roles, the pooled cell (PlayProbability.p_roles).
               "p_play": pplay.p(status, practice, reasons.get(gsis) if practice else None),
               "p_play_roles": hurt[gsis] if gsis in hurt else pplay.p_roles(status, practice)}
        if gsis in midweek:
            row["practice_midweek"] = True       # a mid-week line, not read (midweek_lines)
        if status is None:
            # Missing games while off the weekly report: a reserve-list (IR) absence,
            # not a healthy player (scripts/returns.py; point-in-time).
            back = absent(gsis, team)
            if back is not None:
                row.update(status="IR (off report)", p_play=back, p_play_roles=back)
        if pos in SKILL:
            x = ctx.skill_week(prof, w)
            if not x:
                continue
            rk = depth.rank(gsis, w, kickoff_utc(game_row[team][0]))
            vt, vc, gone = vac.get(team, (0.0, 0.0, []))
            vt_mine = vt if gsis not in gone else 0.0
            vc_mine = vc if gsis not in gone else 0.0
            # Vacated volume, shared out pro rata: expected extra points if the
            # missing teammates' targets/carries spread across those left.
            share = prof["role"]["share"]; cshare = prof["role"]["carry_share"]
            boost = (x["exp_targets"] * (1 / (1 - vt_mine) - 1) * prof["ppt"]
                     + x["exp_carries"] * (1 / (1 - vc_mine) - 1) * prof["ppc"]) if (share or cshare) else 0.0
            row.update(vol=x["exp_pts"], vacated=boost, depth1=1.0 if rk == 1 else 0.0, depth3p=1.0 if (rk or 2) >= 3 else 0.0,
                       committee=committee(ctx, team, w) if pos == "RB" else 0.0, depth_rank=rk,
                       exp_targets=x["exp_targets"], share=prof["role"]["share"],
                       **usage_form(U, prof, gsis, s, U.scoring),
                       cov_edge=U.cov.edge(gsis, games[team]["opp"], s, w, x["exp_targets"]))
            try:  # QB quality for his receivers (scripts/qb_quality.py): a challenger group
                import qb_quality
                row.update(qb_quality.factors(
                    U, s, w, {"pos": pos, "team": team, "exp_targets": x["exp_targets"], "share": prof["role"]["share"]},
                    window=[(g["season"], g["week"], g["team"]) for g in prof["role"]["window"]],
                    targets=[g["targets"] for g in prof["role"]["window"]], ppt=prof["ppt"]))
            except Exception:  # noqa: BLE001  (play-by-play missing: factors left out)
                pass
        if row["recent"] is None and pos == "QB":
            continue
        if live and pos in SKILL + ("QB",):     # display only: who the injuries-around-him factors counted
            row["vac_out"] = (vac_out(team, gsis, pos, x["exp_targets"], x["exp_carries"]) if pos in SKILL
                              else vac_out(team, gsis, pos))   # a QB: rec_out, the targets out
        if pos == "QB":
            row.update(qb_factors(U, s, w, gsis, team, row["recent"]))
            if moved_from:
                row["moved_from"] = moved_from
            # Chance he takes a snap (qb_avail: starter certainty; a healthy backup rarely
            # plays): Brier 0.04-0.13 against 0.23-0.30 for the status x practice table,
            # 2021-2026. Out stays 0. A live status from Sleeper the nflverse report doesn't
            # have yet (qb_avail can't see it) caps it at the status table's value.
            pf = row.pop("qb_pfield", None)
            if live:
                qb_field[gsis] = pf      # for the hurt-this-week hook (hurt_this_week)
            if pf is not None and row["p_play"] > 0:
                capped = row["status"] == "IR (off report)" or (
                    live and status and status != _nflverse_status(U, s, w, gsis))
                row["p_play"] = round(min(pf, row["p_play"]) if capped else pf, 3)
                row["p_play_roles"] = round(min(pf, row["p_play_roles"]) if capped else pf, 3)
                row["qb_pfield"] = row["p_play"]
        row = common(team, row)
        if pos in SKILL:
            # Products need the game's implied points and the opponent, set by common().
            row["snap_x_imp"] = row["snap4"] * row["implied"]
            row["opp_x_imp"] = row.pop("opp_share") * row["implied"]
            row["form_x_opp"] = row["form_ratio"] * row["opp_allowed"]
        rows.append(row)

    # Kickers and defenses
    kickers = {}
    for gsis, by_wk in d.rows.items():
        last = by_wk[max(by_wk)]
        if last["position"] == "K" and max(by_wk) >= w - 3:
            kickers[gsis] = last
    # Live: a kicker Sleeper lists as his team's kicker without a recent kick for it (newly signed
    # after the old one was ruled out, released or left: kdef.team_kickers) gets a row on his new
    # team, valued by the same K model from his career kicks (km.project's residual, own_model.add_k's
    # om_k_ppa) and that team's game. He replaces any row from an old team.
    newcomers = {}
    if live and sleeper_players:
        kw = kdef.kick_weeks(d)
        team_k = kdef.team_kickers(sleeper_players, w, kw, km._gsis)
        fresh = kdef.newcomers(team_k, sleeper_players, w, kw, km._gsis)
        for spid, team in sorted(team_k.items()):
            sp = sleeper_players.get(spid) or {}
            g = km._gsis(sp)
            if g in kickers and kickers[g]["team"] == team:
                continue                      # kicked for this team recently: today's row
            kickers.pop(g, None)
            newcomers[spid] = (g, team, sp)
    for gsis, last in kickers.items():
        team = last["team"]
        if team not in games:
            continue
        spid = U.to_sleeper.get(gsis)
        if only is not None and spid not in only:
            continue
        sp = {"player_id": "gsis:" + gsis, "gsis_id": gsis, "full_name": last["player_display_name"], "position": "K", "team": team}
        m = km.project("gsis:" + gsis, sp, team, w)
        st_proj = sl_proj.get(spid) if spid else None
        # A kicker who didn't kick his team's latest game (cut or replaced) rarely plays: learned
        # from 2020+ (see KickerModel.p_active). Live, one ruled out (Sleeper's status merged into the
        # report) doesn't kick: 0, so his team's game isn't counted twice beside a new kicker.
        # Live, one Sleeper lists elsewhere or as a free agent no longer kicks for this team (review,
        # 15 Dec 2026): 0, or a team that signed a newcomer would count its game twice.
        out_k = AV.is_out_now(report.get(gsis, (None, None))[0]) or (
            bool(sleeper_players) and kdef.gone_from(sleeper_players.get(spid or ""), team))
        p_k = 0.0 if live and out_k else km.p_active(gsis, team, w)
        rows.append(common(team, {"season": s, "week": w, "gsis": gsis, "sleeper_id": spid, "name": last["player_display_name"],
                                  "pos": "K", "team": team, "model": m,
                                  "sleeper": score(st_proj, U.scoring) if st_proj else None,
                                  "p_play": p_k}))
    for spid, (gsis, team, sp) in newcomers.items():
        if team not in games or (only is not None and spid not in only):
            continue
        st_proj = sl_proj.get(spid)
        name = sp.get("full_name") or f"{sp.get('first_name', '')} {sp.get('last_name', '')}".strip()
        rows.append(common(team, {"season": s, "week": w, "gsis": gsis, "sleeper_id": spid, "name": name,
                                  "pos": "K", "team": team, "model": km.project(spid, {**sp, "player_id": spid}, team, w),
                                  "sleeper": score(st_proj, U.scoring) if st_proj else None,
                                  "p_play": km.p_active(gsis, team, w, newcomer=spid in fresh)}))
    for team in games:
        spid = NFLVERSE_TO_SLEEPER_TEAM.get(team, team)
        if only is not None and spid not in only:
            continue
        st_proj = sl_proj.get(spid)
        try:   # the opponent's expected starter (qb_context: depth chart + Sleeper's live status)
            import qb_context
            opp_qb = qb_context.context_for(U).expected_starter(games[team]["opp"], s, w)[0]
        except Exception:  # noqa: BLE001  (own_model.add_fields falls back to the QB rows)
            opp_qb = None
        rows.append(common(team, {"season": s, "week": w, "gsis": None, "sleeper_id": spid, "name": f"{team} DEF",
                                  "pos": "DEF", "team": team, "model": dm.project(team, w),
                                  "sleeper": score(st_proj, U.scoring) if st_proj else None, "p_play": 1.0,
                                  "opp_qb": opp_qb}))

    # Our own projection's inputs (scripts/own_model.py): history and availability-adjusted
    # components, point-in-time. Never Sleeper's projection.
    try:
        import own_model
        own_model.add_fields(rows, own_model.history_for(U))
    except Exception:  # noqa: BLE001  (no history: own_model falls back to stand-ins)
        pass
    if live and sleeper_players:
        # After own_model's inputs: his own chance (his teammates read the same chance, hurt_chances above).
        hurt_this_week(ctx, rows, sleeper_players, qb_field, U, hurt_ret)
    if live and PC.is_on():
        # Off by default (derived_r6 PLAY_CALIB): his own chance recalibrated for regulars; roles read p_play_roles.
        PC.apply(rows, {g for g, by_wk in d.rows.items() if w - 1 in by_wk or w - 2 in by_wk}, s, w)
    if live and PC.qbk_on():
        # Off (derived_r6 PLAY_CALIB_QBK; reports/play_calib_qb_k.md): a kicker's own chance, his position's layer.
        PC.apply_qbk(rows, {g for g, by_wk in d.rows.items() if w - 1 in by_wk or w - 2 in by_wk}, s, w)
    for r in rows:
        st = stats.get(r["sleeper_id"] or "", {})
        r["actual"] = score(st, U.scoring) if st else None
        r["played"] = played(st) if st else (False if not live else None)
    return rows


def cached_rows(U: Universe, s: int, w: int) -> list[dict]:
    path = U.f.cache_dir / f"matrix_rows_{s}_{w:02d}.json"
    age = 30 * 86400 if s < U.current else 6 * 3600
    import derived_qbstat as _DQ
    st = _DQ.stamp()
    if path.exists() and time.time() - path.stat().st_mtime < age:
        rows = json.loads(path.read_text())
        # qb_own made under another derived_qbstat state is re-made (the cache keys on derived_qbstat.state())
        if all(r.get(_DQ.QB_STAMP_FIELD, "") == st for r in rows if r.get("pos") == "QB"):
            return rows
    rows = week_rows(U, s, w)
    if st:
        for r in rows:
            if r.get("pos") == "QB":
                r[_DQ.QB_STAMP_FIELD] = st
    path.write_text(json.dumps(rows))
    return rows


# ---------------------------------------------------------------------------
# Fitting
# ---------------------------------------------------------------------------
def _vector(r: dict, names: list[str]) -> list[float] | None:
    x = []
    for n in names:
        v = r.get(n)
        if v is None:
            if n == "sleeper":
                v = r.get("vol") if r.get("vol") is not None else (r.get("model") if r.get("model") is not None else r.get("recent"))
            elif n in ("xfp", "recent"):
                v = r.get("vol") if r.get("vol") is not None else r.get("recent") or r.get("sleeper")
            if v is None:
                v = 0.0
        x.append(float(v))
    return x


DESIGNS = ["all", "split", "sleeper", "helped", "raw_sleeper", "raw_model", "own", "own_split"]
DESIGN_NOTES = {
    "all": "every factor; RB/WR/TE share one model",
    "split": "every factor; its own model for this position",
    "sleeper": "Sleeper's projection, recalibrated",
    "helped": "only factors that helped on the seasons before",
    "raw_sleeper": "Sleeper's projection as is",
    "raw_model": "our own model as is",
    "own": "our own projection: every factor except Sleeper's",
    "own_split": "our own projection, a model per position",
    "own_model": "our own projection with no Sleeper input (scripts/own_model.py)",
}
SELECTION = ROOT / "reports" / "design_selection.json"


def design_note(design: str) -> str:
    base, *groups = design.split("+")
    note = DESIGN_NOTES.get(base, base)
    return note + "".join(f" + {g}" for g in groups)


def base_value(r: dict) -> float | None:
    g = group_of(r["pos"])
    return r.get("vol") if g == "skill" else r.get("model") if g in ("K", "DEF") else r.get("recent")


def load_selection() -> tuple[dict, dict]:
    """Design per position and the factors that helped, as chosen by select_design.py."""
    if SELECTION.exists():
        sel = json.loads(SELECTION.read_text())
        return sel.get("choice", {}), sel.get("helped", {})
    return {}, {}


def spec(design: str, pos: str, helped: dict | None = None):
    """(model key, positions it is fitted on, factor names), or ("raw", field)."""
    g = group_of(pos)
    members = tuple(p for p, gg in GROUPS.items() if gg == g)
    if "+" in design:
        # A design plus challenger groups, e.g. "all+form" or "own+coverage+trend".
        # A raw design (Sleeper as is) gains groups as Sleeper recalibrated + the groups.
        base, *groups = design.split("+")
        sp = spec(base, pos, helped)
        if sp[0] == "raw":
            sp = spec("sleeper", pos, helped)
        key, mem, names = sp
        for grp in groups:
            names = names + [n for n in CHALLENGER_GROUPS.get(grp, {}).get("factors", []) if n not in names]
        return (key + tuple("+" + g for g in groups), mem, names)
    if design == "raw_sleeper":
        return ("raw", "sleeper")
    if design == "raw_model":
        return ("raw", "base")
    if design == "split":
        return (("split", pos), (pos,), FACTORS[g])
    if design == "own":
        return (("own", g), members, [n for n in FACTORS[g] if n != "sleeper"])
    if design == "own_split":
        return (("own_split", pos), (pos,), [n for n in FACTORS[g] if n != "sleeper"])
    if design == "sleeper":
        return (("sleeper", g), members, ["sleeper"])
    if design == "helped":
        names = [n for n in FACTORS[g] if (helped or {}).get(f"{g}.{n}", {}).get("keep")] or ["sleeper"]
        return (("helped", g), members, names)
    return (("all", g), members, FACTORS[g])


def calib_bin(v: float) -> int:
    return sum(1 for e in CALIB_EDGES if v >= e)


def fit(rows: list[dict], positions: tuple, current: int, names: list[str]) -> dict:
    """Ridge on standardised factors, rows weighted so each season gets its
    share of the total (model.ramp_share: the current season's grows with its weeks). Healthy model: only
    rows where the player played."""
    from model import wls
    data = [(r, _vector(r, names)) for r in rows
            if r["pos"] in positions and r.get("played") and r.get("actual") is not None]
    if len(data) < 30:
        return {}
    count = defaultdict(int)
    for r, _ in data:
        count[r["season"]] += 1
    shares = SEASON_SHARE_OVERRIDE

    cur_weeks = len({r["week"] for r, _ in data if r["season"] == current})

    def share(season):
        if shares is None:
            return ramp_share(season, current, cur_weeks) if SEASON_RAMP else season_share(season, current)
        back = current - season
        return shares[back] if 0 <= back < len(shares) else 0.0

    latest = max((r["week"] for r, _ in data if r["season"] == current), default=0)

    def recency(r):
        if RECENCY_HALF_LIFE is None or r["season"] != current:
            return 1.0
        return 0.5 ** ((latest - r["week"]) / RECENCY_HALF_LIFE)

    rec = [recency(r) for r, _ in data]
    norm = defaultdict(float)
    for (r, _), k in zip(data, rec):
        norm[r["season"]] += k
    wts = [share(r["season"]) * k / norm[r["season"]] for (r, _), k in zip(data, rec)]
    tw = sum(wts)
    mu = [sum(w * x[i] for (_, x), w in zip(data, wts)) / tw for i in range(len(names))]
    sd = [math.sqrt(sum(w * (x[i] - mu[i]) ** 2 for (_, x), w in zip(data, wts)) / tw) or 1.0 for i in range(len(names))]
    X = [[1.0] + [(x[i] - mu[i]) / sd[i] for i in range(len(names))] for _, x in data]
    y = [r["actual"] for r, _ in data]
    # Ridge: extra rows of sqrt(lambda) * I (no penalty on the intercept).
    lam = ridge(positions) * tw / len(data)
    for i in range(len(names)):
        row = [0.0] * (len(names) + 1)
        row[i + 1] = 1.0
        X.append(row); y.append(0.0); wts.append(lam)
    beta = wls(X, y, wts)
    if beta is None:
        return {}
    return {"names": names, "mu": mu, "sd": sd, "beta": beta, "n": len(data)}


class Models:
    """Fitted models for the designs in use, fitted lazily and shared."""

    def __init__(self, rows: list[dict], current: int, helped: dict | None = None, drop: dict | None = None):
        self.rows, self.current, self.helped, self.drop = rows, current, helped or {}, drop or {}
        self.fitted = {}
        self._offsets = {}

    @staticmethod
    def _raw(m: dict, r: dict) -> tuple[float, list[dict]]:
        x = _vector(r, m["names"])
        contrib, val = [], m["beta"][0]
        for i, n in enumerate(m["names"]):
            c = m["beta"][i + 1] * (x[i] - m["mu"][i]) / m["sd"][i]
            val += c
            contrib.append({"factor": n, "label": LABELS.get(n, n), "value": round(x[i], 2), "points": round(c, 2)})
        return max(val, 0.0), contrib

    def offsets(self, key, m: dict, positions: tuple) -> dict:
        """Median of (actual - prediction) per (position, projection bin) on the
        training rows of this season and last (point-in-time: rows are all before
        the predicted week). Bins with under 30 rows get no offset."""
        if key not in self._offsets:
            res = defaultdict(list)
            for r in self.rows:
                if (r["season"] >= self.current - 1 and r["pos"] in positions and r.get("played")
                        and r.get("actual") is not None):
                    v, _ = self._raw(m, r)
                    res[(r["pos"], calib_bin(v))].append(r["actual"] - v)
            self._offsets[key] = {k: statistics.median(v) for k, v in res.items() if len(v) >= 30}
        return self._offsets[key]

    def model_of(self, r: dict, design: str) -> dict | None:
        """The fitted model `predict` ran this row on (None for a raw design or before a fit)."""
        sp = spec(design, r["pos"], self.helped)
        if sp[0] == "raw":
            return None
        key, _positions, names = sp
        names = [n for n in names if n not in self.drop.get(group_of(r["pos"]), set())]
        return self.fitted.get((key, tuple(names)))

    def predict(self, r: dict, design: str) -> tuple[float | None, list[dict], float]:
        """(value if he plays, factor contributions, intercept)."""
        sp = spec(design, r["pos"], self.helped)
        if sp[0] == "raw":
            v = r.get("sleeper") if sp[1] == "sleeper" else None
            v = v if v is not None else base_value(r)
            if v is None:
                return None, [], 0.0
            label = "Sleeper projection" if sp[1] == "sleeper" and r.get("sleeper") is not None else "Our model"
            return max(v, 0.0), [{"factor": sp[1], "label": label, "value": round(v, 2), "points": round(v, 2)}], 0.0
        key, positions, names = sp
        names = [n for n in names if n not in self.drop.get(group_of(r["pos"]), set())]
        key = (key, tuple(names))
        if key not in self.fitted:
            self.fitted[key] = fit(self.rows, positions, self.current, names)
        m = self.fitted[key]
        if not m:
            return None, [], 0.0
        val, contrib = self._raw(m, r)
        own = design.split("+")[0] in ("own", "own_split")
        if CALIBRATE_OWN and (own or r["pos"] in CALIBRATE_POS):
            off = self.offsets(key, m, positions).get((r["pos"], calib_bin(val)), 0.0)
            if off:
                contrib = contrib + [{"factor": "calib", "label": LABELS["calib"], "value": round(off, 2),
                                      "points": round(max(val + off, 0.0) - val, 2)}]
                val = max(val + off, 0.0)
            if r["pos"] == "QB" and own:
                # Not the expected starter: his backup share of a full game as is (the
                # ridge, fitted mostly on starters, can't take him near zero).
                # reports/qb_passing.md: +1.4% pooled 2021-2026, every season.
                import qb_proj
                new = qb_proj.own_value(r, val)
                if new != val:
                    contrib = contrib + [{"factor": "qb_backup", "label": "Not the expected starter: backup share",
                                          "value": round(new, 2), "points": round(new - val, 2)}]
                    val = new
        return val, contrib, round(m["beta"][0], 2)

    def importance(self, choice: dict) -> dict:
        """Points moved by a one-standard-deviation change in each factor, per position."""
        out = {}
        for pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
            sp = spec(choice.get(pos, "all"), pos, self.helped)
            if sp[0] == "raw":
                out[pos] = {"design": DESIGN_NOTES.get(choice.get(pos), choice.get(pos)), "factors": []}
                continue
            m = self.fitted.get((sp[0], tuple(sp[2])))
            if m:
                out[pos] = {"design": design_note(choice.get(pos, "all")), "factors": sorted(
                    [{"factor": n, "label": LABELS.get(n, n), "points_per_sd": round(m["beta"][i + 1], 2)}
                     for i, n in enumerate(m["names"])], key=lambda x: -abs(x["points_per_sd"]))}
        return out


# ---------------------------------------------------------------------------
# Walk-forward evaluation
# ---------------------------------------------------------------------------
def evaluate(U: Universe, weeks: list[int], drop: dict | None = None, verbose: bool = True,
             season: int | None = None, designs: list[str] | None = None, choice: dict | None = None) -> dict:
    """Walk-forward: for each week, fit on everything before it, predict it.
    Returns {design: {pos: {mae, n}}} plus "sleeper" and "old" baselines on the
    same players. With `choice`, also scores the per-position chosen design as "chosen"."""
    s = season or U.current
    designs = designs or ["all"]
    _, helped = load_selection()
    past = []
    for y in range(FIRST_SEASON, s):
        for w in range(2, 19):
            past.extend(cached_rows(U, y, w))
    res = defaultdict(lambda: defaultdict(list))
    for w in weeks:
        models = Models(past + [r for x in range(2, w) for r in cached_rows(U, s, x)], s, helped, drop)
        for r in cached_rows(U, s, w):
            if not r.get("played") or r.get("actual") is None:
                continue
            preds = {d: models.predict(r, d)[0] for d in designs}
            if choice:
                preds["chosen"] = models.predict(r, choice.get(r["pos"], "all"))[0]
            if any(v is None for v in preds.values()):
                continue
            base = base_value(r)
            if max(list(preds.values()) + [r.get("sleeper") or 0, base or 0]) < 3:
                continue
            for d, v in preds.items():
                res[d][r["pos"]].append((v, r["actual"]))
            res["sleeper"][r["pos"]].append((r["sleeper"] if r.get("sleeper") is not None else base or 0, r["actual"]))
            res["old"][r["pos"]].append((base or 0, r["actual"]))
    out = {d: {pos: {"n": len(v), "mae": round(statistics.mean(abs(a - b) for a, b in v), 3)}
               for pos, v in by.items()} for d, by in res.items()}
    if verbose:
        for d, by in out.items():
            print(d, {p: v["mae"] for p, v in sorted(by.items())})
    return out


def use_numpy() -> bool:
    """Offline scripts only (selection, backtests, challengers CLI): solve the
    same normal equations with numpy when it is installed. Runtime stays stdlib."""
    try:
        import numpy as np
    except ImportError:
        return False
    import model

    def wls(rows, ys, ws):
        if not rows:
            return None
        X, y, w = np.asarray(rows, float), np.asarray(ys, float), np.asarray(ws, float)
        A = (X * w[:, None]).T @ X
        try:
            return [float(v) for v in np.linalg.solve(A, (X * w[:, None]).T @ y)]
        except np.linalg.LinAlgError:
            return None
    model.wls = wls
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "evaluate", "pack"])
    ap.add_argument("seasons", nargs="?", default=None)
    ap.add_argument("--weeks", default="2-10")
    ap.add_argument("--rebuild", action="store_true", help="build: ignore cached rows")
    args = ap.parse_args()
    use_numpy()
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = Universe(f, int(league["season"]), league)
    if args.cmd == "pack":
        a, _, b = (args.seasons or f"{FIRST_SEASON}-{U.current - 1}").partition("-")
        for s in range(int(a), int(b or a) + 1):
            pack(U, s)
        return
    if args.cmd == "build":
        a, _, b = (args.seasons or f"{FIRST_SEASON}-{U.current}").partition("-")
        for s in range(int(a), int(b or a) + 1):
            last = 18 if s < U.current else max(int(g["week"]) for g in U.schedule if int(g["season"]) == s
                                                 and kickoff_utc(g).timestamp() < time.time() - 4 * 3600)
            for w in range(2, last + 1):
                t = time.time()
                if args.rebuild:
                    (f.cache_dir / f"matrix_rows_{s}_{w:02d}.json").unlink(missing_ok=True)
                rows = cached_rows(U, s, w)
                print(f"{s} W{w}: {len(rows)} rows ({time.time() - t:.0f}s)", flush=True)
        return
    a, _, b = args.weeks.partition("-")
    weeks = list(range(int(a), int(b or a) + 1))
    choice, _ = load_selection()
    evaluate(U, weeks, designs=DESIGNS, choice=choice or None)


# ---------------------------------------------------------------------------
# Live use (the board)
# ---------------------------------------------------------------------------
PACKED = ROOT / "data" / "training"


def training_rows(U: Universe, season: int, week: int) -> list[dict]:
    """Every row known before (season, week): all earlier seasons, then this
    season's earlier weeks. Past seasons come from data/training when packed."""
    rows = []
    for y in range(FIRST_SEASON, season):
        packed = PACKED / f"rows_{y}.json.gz"
        if packed.exists():
            import gzip
            import derived_qbstat
            derived_qbstat.check_packs()        # the packs' qb_own is made under one switch state, unstamped
            rows.extend(json.loads(gzip.decompress(packed.read_bytes())))
        else:
            for w in range(2, 19):
                rows.extend(cached_rows(U, y, w))
    for w in range(2, week):
        rows.extend(cached_rows(U, season, w))
    return rows


PACK_KEYS = ("season", "week", "sleeper_id", "pos", "team", "name", "actual", "played", "p_play", "p_play_roles", "status",
             "practice", "vol", "sleeper", "recent", "xfp", "rz", "gl", "implied", "opp_implied", "coach",
             "depth1", "depth3p", "short_rest", "wind", "wind_src", "cold", "dome", "committee", "model", "depth_rank",
             "yac", "broken", "drops", "li", "spread", "total", "opp_allowed", "vacated", "rec_out",
             "snap4", "snap_x_imp", "opp_x_imp", "form_ratio", "form_x_opp", "tgt_slope", "snap_slope",
             "rz_slope", "cov_edge", "playoff_prob", "elim_late", "late_cold", "rookie_late", "qb_own", "qb_start",
             "qb_ps", "qb_av", "qb_pfield", "moved_from",
             "qb_good", "qb_good_delta", "qb_good_pts", "qb_vol_pts", "qb_up", "qb_up_pts",
             # scripts/own_model.py (our projection without Sleeper's input)
             "om_ppg", "om_g", "om_ppg_prev", "om_shr", "om_l2", "om_ntd", "om_td", "om_miss", "om_back",
             "om_rookie", "om_pick", "om_yrs", "om_csh", "om_tsh", "om_xcar", "om_xtgt", "om_xpts",
             "om_xpts_imp", "om_lead",
             # the Blend's flag-only rain column (blend_model.FLAG_ONLY; present only while a rain switch is on)
             "rain_mm")


def pack(U: Universe, season: int) -> None:
    """Write a finished season's rows to data/training (committed: past seasons
    never change, so CI doesn't rebuild them every run)."""
    import gzip
    raw = [r for w in range(2, 19) for r in cached_rows(U, season, w)]
    try:  # fill own_model's fields on rows cached before it existed
        import own_model
        own_model.ensure_fields(raw, own_model.history_for(U),
                                lambda r: r.get("gsis") or U.id_map.get(r.get("sleeper_id") or ""))
    except Exception:  # noqa: BLE001
        pass
    rows = [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k in PACK_KEYS and v is not None}
            for r in raw]
    PACKED.mkdir(parents=True, exist_ok=True)
    (PACKED / f"rows_{season}.json.gz").write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), 9))
    print(f"packed {season}: {len(rows)} rows")


def _live_models(U: Universe, season: int, week: int, helped: dict):
    """(models, own_models, own switch) fitted on every row before (season, week): kept on the
    Universe, so a second pass of the same build (live_pregame, then live) doesn't refit them."""
    memo = U.__dict__.setdefault("_live_models", {})
    key = (season, week, SELECTION.stat().st_mtime if SELECTION.exists() else None)
    if key in memo:
        return memo[key]
    train = training_rows(U, season, week)
    models = Models(train, U.current, helped)
    # Our own projection with no Sleeper input (scripts/own_model.py). Shown as own_pts;
    # it replaces the matrix's design only where data/own_switch.json turns a position on.
    own_models, switch = None, {}
    try:
        import own_model
        switch = own_model.load_switch()
        own_model.ensure_fields(train, own_model.history_for(U),
                                lambda r: r.get("gsis") or U.id_map.get(r.get("sleeper_id") or ""))
        from sources import CACHE
        # Median fits (own_model.FIT_MODE) are made once per training set and kept in the cache; a
        # fast team-news build only reads them (own_model.OwnModels._median).
        # The player effect's residual history (own_model.PLAYER_EFFECT): the packed walk, keyed by gsis.
        own_models = own_model.OwnModels(train, U.current, cache_dir=CACHE,
                                         fast=os.environ.get("FAST_BUILD") == "1",
                                         residuals=own_model.Residuals.load(),
                                         key_of=lambda r: r.get("gsis") or U.id_map.get(r.get("sleeper_id") or ""))
    except Exception:  # noqa: BLE001  (no history: own_pts falls back to the matrix's own design)
        own_models, switch = None, {}
    memo[key] = (models, own_models, switch)
    return memo[key]


def live(U: Universe, season: int, week: int, sleeper_players: dict | None = None,
         only: set | None = None, force: dict | None = None) -> tuple[dict, dict]:
    """Matrix values for every projectable player this week, keyed by Sleeper id,
    using the design chosen per position by select_design.py. only: just these Sleeper ids."""
    choice, helped = load_selection()
    try:  # Sleeper's QB statuses now, before the nflverse report has them (scripts/qb_context.py)
        import qb_context
        qb_context.apply_live(U, season, week, sleeper_players)
    except Exception:  # noqa: BLE001  (the report's statuses stand)
        pass
    models, own_models, switch = _live_models(U, season, week, helped)
    if own_models is not None:
        import own_model
    out = {}
    for r in week_rows(U, season, week, sleeper_players=sleeper_players, live=True, only=only,
                       force=force):
        if not r.get("sleeper_id"):
            continue
        design = choice.get(r["pos"], "all")
        om_v = None
        if own_models is not None:
            try:
                om_v, om_contrib = own_models.predict(r)
            except Exception:  # noqa: BLE001
                om_v = None
        switched = bool(switch.get(r["pos"])) and om_v is not None
        # Our own model on a neutral game (no lines, an average opponent), mean scale: the other half
        # of an RB/WR/TE's weeks after next (scripts/later_weeks.py, reports/research_later_weeks.md).
        # Its median (nv_, the number own_model shows) is kept beside it as "neutral_med": the later weeks of
        # Future lineups on This week's basis (week_value.card_weeks; owner, 14 Dec 2026).
        neutral = neutral_med = None
        if own_models is not None and om_v is not None and r["pos"] in later_weeks.POSITIONS:
            try:
                nv_, nc_ = own_models.predict(later_weeks.neutral_row(r))
                neutral = None if nv_ is None else own_models.mean_for(later_weeks.neutral_row(r), nv_, nc_)
                neutral_med = nv_
            except Exception:  # noqa: BLE001  (later weeks then hold next week's value)
                neutral = neutral_med = None
        if switched:
            # Scored rolling-origin without the TE script layer, so it doesn't apply. The QB-downgrade
            # layer (TE's side too) is inside own_model.predict for RB/WR/TE (own_model.QB_LAYER_POS).
            m_ = own_models.model_for(r)
            v, intercept = om_v, round(m_["beta"][0], 2) if m_ else 0.0
            # The board's usual factor labels where own_model reuses a matrix factor.
            contrib = [{**c, "label": LABELS.get(c["factor"], c.get("label") or c["factor"])}
                       if c.get("label") in (None, c["factor"]) else c for c in om_contrib]
            design = "own_model"
        else:
            v, contrib, intercept = models.predict(r, design)
        if v is None:
            continue
        if not switched:
            v, contrib = _layers(r, v, contrib)
        # Shown beside our number (ours is the headline): our own projection without
        # Sleeper's input, and Sleeper's own projection.
        own = om_v if om_v is not None else (models.predict(r, "own")[0] if not design.startswith("own") else v)
        # Only the positions moved to the median get a separate mean;
        # K/DEF keep their values exactly as before (DEF's own design was already calibrated).
        med_pos = CALIBRATE_POS if not switched else ("QB", "RB", "WR", "TE", "DEF")
        calib_pts = sum(c["points"] for c in contrib if c["factor"] == "calib") if r["pos"] in med_pos else 0.0
        # the player effect moves the shown number only, never the mean (own_model.PLAYER_EFFECT)
        pe_pts = sum(c["points"] for c in contrib if c["factor"] == "player_effect")
        mean_v = max(v - calib_pts - pe_pts, 0.0)
        if switched and r["pos"] in med_pos:
            mean_v = own_models.mean_for(r, v, contrib)   # the QB layer's multiplier kept; a median fit's own mean
        out[r["sleeper_id"]] = {
            "healthy": round(v, 2), "p_play": r["p_play"], "value": round(v * r["p_play"], 2),
            "mean": round(mean_v, 2),   # before the median offset: for sums
            "own": None if own is None else round(own, 2),
            "neutral": None if neutral is None else round(neutral, 2),
            "neutral_med": None if neutral is None or neutral_med is None else round(max(neutral_med, 0.0), 2),
            "sleeper": None if r.get("sleeper") is None else round(r["sleeper"], 2),
            "base": base_value(r), "factors": sorted(contrib, key=lambda c: -abs(c["points"])),
            "intercept": intercept, "design": design_note(design), "status": r.get("status"),
            "practice": r.get("practice"), "depth_rank": r.get("depth_rank"), "wind": r.get("wind"),
            "wind_dir_deg": r.get("wind_dir_deg"),
            "committee": r.get("committee"), "coach": r.get("coach"),
            # Expected volume, known before kickoff: the live Wrap's "got vs expected" (scripts/wrap_live.py).
            "vol": {"snap": r.get("snap4"), "tgt": r.get("exp_targets"), "car": r.get("om_xcar"),
                    "td": r.get("om_td")},
        }
        if r.get("p_basis"):
            out[r["sleeper_id"]]["p_basis"] = r["p_basis"]    # hurt_this_week: the chance's source
        if r.get("p_play_report") is not None:
            # play_calib recalibrated his chance (the report's own number kept): the 0.70 slight-miss cut reads only
            # such a chance (status.slight_doubt's `calibrated`); private, carried in the board player's matrix
            out[r["sleeper_id"]]["p_play_report"] = r["p_play_report"]
        if r.get("p_play_served") is not None:
            # play_calib's QB/K layer moved his chance (the number before it, for the ledger; private like the above)
            out[r["sleeper_id"]]["p_play_served"] = r["p_play_served"]
        if r.get("vac_out"):
            out[r["sleeper_id"]]["vac_out"] = r["vac_out"]    # display: teammates out (model.adjustments)
        try:   # display: the injuries-around-him inputs' points with nobody out (model.adjustments)
            out[r["sleeper_id"]]["inj_zero"] = zero_points(m_ if switched else models.model_of(r, design))
        except Exception:  # noqa: BLE001  (no reference: the chip is left out)
            pass
        if switched:
            out[r["sleeper_id"]]["fit"] = own_model.fit_label(m_)   # the ledger's own_fit
    rows = sum(m.get("n", 0) for m in models.fitted.values() if m)
    return out, {"rows": rows, "importance": models.importance(choice), "choice": choice,
                 "own_switch": {p: bool(v) for p, v in switch.items()},
                 "own_fit": dict(own_model.FIT_MODE) if own_models is not None else {},
                 "own_player_effect": dict(own_model.PLAYER_EFFECT) if own_models is not None else {},
                 "own_fit_warnings": list(own_models.warnings) if own_models is not None else []}


def without_statuses(sleeper_players: dict, teams: set) -> dict:
    """Sleeper's player table with today's injury statuses removed for players on `teams`:
    those whose game has kicked off, so what Sleeper says now (hurt in the game, ruled out
    afterwards) can't reach the projection published for that game."""
    from sources import nflverse_team
    drop = ("injury_status", "injury_body_part", "injury_notes")
    return {sid: ({k: v for k, v in sp.items() if k not in drop}
                  if nflverse_team(sp.get("team") or (sid if sid.isalpha() else None)) in teams else sp)
            for sid, sp in (sleeper_players or {}).items()}


def live_pregame(U: Universe, season: int, week: int, sleeper_players: dict, locked_teams: set) -> dict:
    """Matrix values for the players whose game has kicked off, as known before kickoff (point-in-time
    or nothing): their Sleeper statuses are left out, so the week's nflverse report (the pre-game
    report) stands, and Sleeper's projection is the line served before kickoff (actuals.pregame_records).
    Run before live(): the QB context keeps the most serious status it has seen for a week."""
    from sources import nflverse_team
    only = {sid for sid, sp in (sleeper_players or {}).items()
            if nflverse_team(sp.get("team") or (sid if sid.isalpha() else None)) in locked_teams}
    only |= {NFLVERSE_TO_SLEEPER_TEAM.get(t, t) for t in locked_teams}      # their defenses
    vals, _ = live(U, season, week, without_statuses(sleeper_players, set(locked_teams)), only=only)
    return {sid: v for sid, v in vals.items() if sid in only}


def _layers(r: dict, v: float, contrib: list[dict]) -> tuple[float, list[dict]]:
    """The layers applied on top of the matrix's design (not on own_model's)."""
    # Game-script layer (scripts/script_adj.py): a multiplier applied only
    # where it beat the matrix by >2 SE in holdout (currently TEs only).
    mult, parts = script_adj.adjust(r["pos"], v, r.get("li"), r.get("spread"), r.get("total"),
                                    r.get("opp_allowed"))
    if mult != 1.0:
        contrib = contrib + [{"factor": "script_layer", "label": "Game-script layer (TE)",
                              "value": round(mult, 3), "points": round(v * (mult - 1), 2)}]
        v = v * mult
    # QB downgrade layer (scripts/qb_quality.py, reports/qb_upgrade.md): our board
    # over-projects RBs and WRs after a QB downgrade (0.90x / 0.94x); upgrades are
    # already absorbed. Shrunk by its evidence; RB/WR downgrades only.
    try:
        import qb_quality
        qmult, qd = qb_quality.qb_upgrade_adj(r["pos"], v, r)
        if qmult != 1.0:
            contrib = contrib + [{"factor": "qb_change", "label": qd["label"], "value": round(qmult, 3),
                                  "points": qd["points"]}]
            v = v * qmult
    except Exception:  # noqa: BLE001  (no QB data: no layer)
        pass
    return v, contrib


def scale(base: float | None, healthy: float) -> float:
    """How much the matrix trusts this player relative to the base model,
    bounded so one week can't swing rest-of-season values wildly."""
    if not base or base <= 0:
        return 1.0
    return max(0.5, min(1.5, healthy / base))


if __name__ == "__main__":
    main()
