"""Rules engine: turns Sleeper + nflverse data into the weekly board.

Each block is tagged with the CLAUDE.md decision rule it implements.

Data from 2020 onward feeds every fitted model, but the current season always
carries the most weight (see SEASON_SHARE).
"""
from __future__ import annotations

import json
import os
import statistics
from collections import defaultdict
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus

import derived_r6
import gameclock as GC
import line_estimate as LE
import lineup as LU
import own_model as OM
import playoff_weight
import team_weight
import status as AV
import healthy_share as HS
import derived_keyrole as _DKR
from sources import iso, kickoff_utc, nflverse_team, norm_name, num, sast

HEALTHY_FLOOR = 0.20       # a game is healthy at 20%+ snaps and 60%+ of his usual share
HEALTHY_REL = 0.60
SHARE_WINDOW = 4           # rule 1: last four healthy games
SHARE_WEIGHTS = [4, 3, 2, 1]  # most recent first
PREV_SEASON_FACTOR = 0.5   # last season's games, used only to fill a thin window
TEAM_WINDOW = 5            # rule 1: last five games for team/matchup context
MATCHUP_CAP = 0.10         # rule 1: the matchup nudge is capped at +/-10%


def share_weights() -> list:
    """The role window's weights, most recent first (derived value behind derived_keyrole, off)."""
    return _DKR.get("model.SHARE_WEIGHTS", SHARE_WEIGHTS)


def team_window() -> int:
    """Games of team and matchup context (derived value behind derived_keyrole, off)."""
    return _DKR.get("model.TEAM_WINDOW", TEAM_WINDOW)


def matchup_cap() -> float:
    """The cap on rule 1's matchup nudge (derived value behind derived_keyrole, off)."""
    return _DKR.get("rule1.MATCHUP_CAP", MATCHUP_CAP)
BIG_PASS_GAME = 45         # rule 3
BIG_FAVOURITE = 7.0        # rule 2


def volume_risk_spread(spread) -> bool:
    """Rule 2: is his team favoured by enough for the depth flag? (derived cut behind derived_keyrole, off)"""
    return spread is not None and not spread < _DKR.get("model.BIG_FAVOURITE", BIG_FAVOURITE)


INACTIVES_BEFORE = timedelta(minutes=90)
LAST_REG_WEEK = 17         # fantasy season ends with Week 17
PLAYOFF_WEEKS = (15, 16, 17)
PLAYOFF_WEIGHT = playoff_weight.flat()   # rest-of-season value counts playoff weeks 1.5x (Stage 9: measured 0.97, wired off)
SKILL = ("RB", "WR", "TE")

# Share of total weight each season gets in a fitted model, by years back.
# The current season always gets the most, however few games it has so far.
SEASON_SHARE = [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]


def season_share(season: int, current: int) -> float:
    back = current - season
    return SEASON_SHARE[back] if 0 <= back < len(SEASON_SHARE) else 0.0


# The decision matrix's fit ramps the current season up as its weeks come in
# (reports/calibration.md: better in every season 2021-2026). With n weeks so far
# the current season gets RAMP_MAX * n / (n + RAMP_K); past seasons share the
# rest, each RAMP_DECAY of the one after it. Week 4: 10%; week 11: 31%; week 18: 37%.
RAMP_MAX, RAMP_K, RAMP_DECAY = 0.6, 10, 0.7


# Which past seasons a fitted model keeps, and how their weight is normalised: data/fit_seasons.json, read through
# fit_seasons() alone (one method). Defaults = today's rule (ramp_cut on, ramp_renorm off); an unreadable file
# keeps them and returns a page warning (model.build_board appends it to inp.warnings).
FIT_SEASONS_FILE = Path(__file__).resolve().parent.parent / "data" / "fit_seasons.json"
FIT_SEASONS_DEFAULT = {"ramp_cut": True, "ramp_renorm": False}
FIRST_FIT_SEASON = 2020    # = sources.FIRST_SEASON: the data policy's first fit season (a wide-window fit passes its own)
_FIT_SEASONS: dict | None = None


def fit_seasons(path: Path | str | None = None, reload: bool = False) -> dict:
    """{"ramp_cut": bool, "ramp_renorm": bool, "warning": str | None}, read once a process (cached) from
    data/fit_seasons.json or `path`. A missing or unreadable file, or a switch that isn't true/false, keeps today's
    rule and sets "warning"."""
    global _FIT_SEASONS
    if _FIT_SEASONS is not None and not reload and path is None:
        return _FIT_SEASONS
    p = Path(path) if path is not None else FIT_SEASONS_FILE
    out = dict(FIT_SEASONS_DEFAULT, warning=None)
    try:
        raw = json.loads(p.read_text())
        for key in FIT_SEASONS_DEFAULT:
            if key in raw:
                if not isinstance(raw[key], bool):
                    raise ValueError(f"{key} is not true or false")
                out[key] = raw[key]
    except Exception as e:  # noqa: BLE001  (fail soft: today's rule, said on the page)
        out = dict(FIT_SEASONS_DEFAULT,
                   warning=f"Fit seasons file unreadable ({type(e).__name__}); today's six-season weights kept")
    _FIT_SEASONS = out
    return out


def ramp_share(season: int, current: int, weeks: int, first: int | None = None) -> float:
    """A season's share of a fit's weight (the data policy's ramp). `first` = the fit's first season (default
    FIRST_FIT_SEASON); it matters only with a switch on. data/fit_seasons.json:
    - ramp_cut on (today): a season more than six back gets 0; ramp_cut off: it keeps 0.7 a season, unless it is
      before `first`. Seasons up to six back are never touched by this switch.
    - Z, the past seasons' normaliser, is the sum of RAMP_DECAY**k for k < n: n = 6 with the cut (today), else
      max(6, current - first) (= 6, so identical, for every current season up to 2026 with first 2020; 7 in 2027).
    - ramp_renorm on: n is capped at the past seasons that exist from `first` (current - first), so a 2021-25 fit's
      weights sum to 1; seasons before `first` get 0. Off (today): six terms however few seasons exist."""
    back = current - season
    if back < 0:
        return 0.0
    cfg = fit_seasons()
    cut, renorm = cfg["ramp_cut"], cfg["ramp_renorm"]
    first = FIRST_FIT_SEASON if first is None else int(first)
    six = len(SEASON_SHARE) - 1
    if back > six and (cut or season < first):
        return 0.0
    if renorm and season < first:
        return 0.0
    cur = RAMP_MAX * weeks / (weeks + RAMP_K)
    if back == 0:
        return cur
    n = six if cut else max(six, current - first)
    if renorm:
        n = min(n, current - first)
    past = [RAMP_DECAY ** k for k in range(n)]
    return (1 - cur) * past[back - 1] / sum(past)


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------
@dataclass
class Inputs:
    season: int
    week: int
    league: dict
    roster_name: str
    roster_id: int
    roster_players: list[str]          # Sleeper ids
    starters: list[str]                # Sleeper ids in roster_positions order
    reserve: list[str]
    sleeper_players: dict
    player_weeks: list[dict]           # nflverse, current season
    team_weeks: list[dict]
    snaps: list[dict]
    injuries: list[dict]
    schedule: list[dict]               # all seasons from 2020
    injury_source: str                 # "sleeper" (live) or "nflverse" (replay)
    history: dict = field(default_factory=dict)   # season -> {player_weeks, team_weeks, snaps, injuries}
    waiver: dict | None = None         # league-wide context for the waivers view
    refreshed: dict = field(default_factory=dict)
    now: datetime | None = None
    warnings: list = field(default_factory=list)   # non-fatal problems shown on the page
    # Sleeper's schedule feed ({(week, home, away) nflverse codes: status}, gameclock.sleeper_status), read
    # once a build; None when the fetch failed or wasn't made. The schedule rows carry it (gameclock.stamp).
    game_status: dict | None = None
    id_map: dict = field(default_factory=dict)     # Sleeper id -> gsis id
    matrix: object | None = None                   # matrix.Universe: enables the decision matrix
    signals: dict = field(default_factory=dict)    # live-only: Sleeper trending adds, news; ranks for the ledger only
    callers: dict | None = None                    # the play-caller list (caller_changes.fetch): the display-only alert
    wrap: dict | None = None                       # weekly wrap of the last finished week (wrap.py)
    matchups: list | None = None                   # Sleeper /matchups/{week}: every roster's starters
    team_names: dict = field(default_factory=dict) # roster_id -> team name
    matchups_by_week: dict = field(default_factory=dict)  # week -> Sleeper matchups (regular season, then playoff weeks so far)
    rosters: list | None = None                    # Sleeper /rosters (records, points for)
    keeper_inputs: dict | None = None              # draft picks + season points for keepers.py
    trade_inputs: dict | None = None               # league history for trades.py (drafts, trades, traded picks)
    season_state: dict | None = None               # off-season mode (season_state.detect); None in season
    # Every league member's board (scripts/league_boards.py): the owner's is the primary one (the
    # ledger, the trade chart's history); all_teams shares league-wide work across boards.
    primary: bool = True
    all_teams: bool = False
    trade_budget: float | None = None              # seconds for the trade search (None: trade_tools' default)
    users: list | None = None                      # Sleeper /users (team and owner names for every board)
    wrap_fn: object | None = None                  # () -> the wrap with every team's part (league_boards)
    # The prediction ledger's entries for this week ({Sleeper id: entry}, scripts/ledger.py): a
    # player whose game has kicked off shows the projection published before kickoff.
    published: dict = field(default_factory=dict)
    # The live Wrap (scripts/wrap_live.py): the week it covers (set from its first kickoff, build_board.
    # wrap_week), Sleeper's stat lines this week ({pid: stats}) and earlier weeks ({week: {pid: stats}}),
    # and the matchup odds published before the first lock (the ledger's decisions; the owner's only).
    wrap_live_week: int | None = None
    live_lines: dict | None = None
    prior_lines: dict = field(default_factory=dict)
    pregame_matchup: dict | None = None
    # Playoff weeks: Sleeper's winners and losers brackets ({"winners": [...], "losers": [...]},
    # scripts/bracket.py), fetched by build_board.playoff_matchups; empty before the playoffs.
    brackets: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# One season of data, cut at a week
# ---------------------------------------------------------------------------
class Data:
    def __init__(self, season: int, week: int, player_weeks, team_weeks, snaps, injuries, schedule):
        self.season, self.week = season, week
        self.pw = [r for r in player_weeks if r["season_type"] == "REG" and int(r["week"]) < week]
        self.tw = [r for r in team_weeks if r["season_type"] == "REG" and int(r["week"]) < week]
        self.sn = [r for r in snaps if r["game_type"] == "REG" and int(r["week"]) < week]
        self._core = {}

        self.games = {}   # (team, week) -> that team's view of the game
        self.score = {}   # (team, week) -> (points for, points against), played games only
        for g in schedule:
            if int(g["season"]) != season:
                continue
            wk = int(g["week"])
            ko = kickoff_utc(g)
            spread, total = num(g["spread_line"], None), num(g["total_line"], None)
            hs, as_ = num(g["home_score"], None), num(g["away_score"], None)
            for side, opp, home in ((g["home_team"], g["away_team"], True),
                                    (g["away_team"], g["home_team"], False)):
                # nflverse spread_line is from the home side: positive = home favoured.
                team_spread = None if spread is None else (spread if home else -spread)
                self.games[(side, wk)] = {
                    "game_id": g["game_id"], "opp": opp, "home": home, "kickoff": ko,
                    "weekday_et": g["weekday"], "spread": team_spread, "total": total,
                    "dome": g.get("roof") in ("dome", "closed"),
                    "confirmed": GC.confirmed_of(g),   # a feed says the game is over (gameclock.state)
                }
                if hs is not None and as_ is not None and wk < week:
                    self.score[(side, wk)] = (hs, as_) if home else (as_, hs)

        self.team = {}  # (team, week) -> team totals
        self.team_rows = {}
        for r in self.tw:
            key = (r["team"], int(r["week"]))
            self.team[key] = {"att": num(r["attempts"]), "tgt": num(r["targets"]), "car": num(r["carries"])}
            self.team_rows[key] = r

        self.rows = defaultdict(dict)  # gsis -> week -> row
        self.by_team_week = defaultdict(list)
        self.name_index = defaultdict(list)  # (norm name, pos) -> [gsis]
        last_team = {}
        for r in self.pw:
            gid, wk = r["player_id"], int(r["week"])
            self.rows[gid][wk] = r
            self.by_team_week[(r["team"], wk)].append(r)
            key = (norm_name(r["player_display_name"]), r["position"])
            if gid not in self.name_index[key]:
                self.name_index[key].append(gid)
            if wk >= last_team.get(gid, (0, ""))[0]:
                last_team[gid] = (wk, r["team"])
        self.last_team = {g: t for g, (_, t) in last_team.items()}

        self.id_map: dict[str, str] = {}
        self.reported = {(norm_name(r["full_name"]), r["team"], int(r["week"]))
                         for r in injuries if r.get("report_status") and int(r["week"]) <= week}
        # Fully healthy games (healthy_share.py): weeks before this one he was listed hurt, and who is listed hurt now
        # (the nflverse report of this week; a live build adds Sleeper's statuses: matrix.week_rows, build_board).
        self.hurt, self.listed_now = HS.hurt_weeks(injuries, week)
        self.snap = {}  # (norm name, team, week) -> offense pct
        for r in self.sn:
            self.snap[(norm_name(r["player"]), r["team"], int(r["week"]))] = num(r["offense_pct"])

    # Sleeper id -> nflverse gsis id: the ID map first, then name + position,
    # with team as a tie-break.
    def gsis_for(self, sp: dict) -> str | None:
        mapped = self.id_map.get(sp.get("player_id")) or (sp.get("gsis_id") or "").strip() or None
        if mapped and mapped in self.rows:
            return mapped
        # The map can lag (new signings): a name match with stats wins over a
        # mapped id with none; otherwise keep the mapped id.
        named = self._name_match(sp)
        if named and named in self.rows:
            return named
        return mapped or named

    def _name_match(self, sp: dict) -> str | None:
        cands = self.name_index.get((norm_name(sp.get("full_name", "")), sp.get("position")), [])
        if len(cands) == 1:
            return cands[0]
        team = nflverse_team(sp.get("team"))
        for c in cands:
            if self.last_team.get(c) == team:
                return c
        return cands[0] if cands else None

    # ---- lines, or a proxy when the book hasn't posted them --------------
    def _ppg(self, team: str, before: int, idx: int) -> float | None:
        vals = [self.score[(team, w)][idx] for w in range(before - 1, 0, -1) if (team, w) in self.score][:8]
        return statistics.mean(vals) if len(vals) >= 2 else None

    def lines(self, team: str, week: int) -> tuple[float | None, float | None, bool]:
        """(team spread, total, is_proxy). Future weeks have no lines yet, so we
        estimate from each side's points scored and allowed this season."""
        g = self.games.get((team, week))
        if g is None:
            return None, None, False
        if g["spread"] is not None and g["total"] is not None:
            return g["spread"], g["total"], False
        cut = min(self.week, week)
        mine = [self._ppg(team, cut, 0), self._ppg(g["opp"], cut, 1)]
        theirs = [self._ppg(g["opp"], cut, 0), self._ppg(team, cut, 1)]
        if None in mine + theirs:
            return 0.0, 44.0, True
        pf, pa = statistics.mean(mine), statistics.mean(theirs)
        return round(pf - pa, 1), round(pf + pa, 1), True


# ---------------------------------------------------------------------------
# Player history (rules 1, 3 and 4)
# ---------------------------------------------------------------------------
def player_games(d: Data, gsis: str | None, name: str, team: str, before: int | None = None) -> list[dict]:
    """Every team game before `before`, most recent first."""
    out = []
    for wk in range((before or d.week) - 1, 0, -1):
        row = d.rows.get(gsis, {}).get(wk) if gsis else None
        tm = row["team"] if row else team
        if (tm, wk) not in d.team:
            continue  # bye, or not on a team that played
        snap = d.snap.get((norm_name(name), tm, wk))
        tt = d.team[(tm, wk)]
        tgts = num(row["targets"]) if row else 0.0
        cars = num(row["carries"]) if row else 0.0
        out.append({
            "season": d.season, "week": wk, "team": tm, "row": row, "snap": snap,
            "played": (snap > 0) if snap is not None else row is not None,
            "targets": tgts, "carries": cars,
            "team_att": tt["att"], "team_tgt": tt["tgt"], "team_car": tt["car"],
            "share": tgts / tt["tgt"] if tt["tgt"] else 0.0,
            "carry_share": cars / tt["car"] if tt["car"] else 0.0,
        })
    # Healthy = a normal workload for him, so part-time roles still count.
    snaps = [g["snap"] for g in out if g["snap"]]
    cut = max(HEALTHY_FLOOR, HEALTHY_REL * statistics.median(snaps)) if snaps else HEALTHY_FLOOR
    for g in out:
        g["healthy"] = g["played"] and (g["snap"] is None or g["snap"] >= cut)
    # Rule 4: a low-snap game followed by a missed game or an injury-report
    # listing is most likely a game he left hurt, not his healthy role.
    for i, g in enumerate(out):
        if not g["healthy"] or g["snap"] is None or g["snap"] >= 0.75 * statistics.median(snaps):
            continue
        nxt = out[i - 1] if i > 0 else None
        listed = (norm_name(name), g["team"], g["week"] + 1) in d.reported
        if listed or (nxt is not None and not nxt["played"]):
            g["healthy"], g["left_injured"] = False, True
    return out


RB_CORE_SHARE = 0.30      # a back whose absence can inflate another's carries
CORE_MIN_GAMES = 3        # games with the team before a teammate counts as core
NOISE_WEIGHT = 0.5        # weight of a noisy game in the role window (0 = left out, as before)
# Rule 3 by reason (a 45+ pass game weighted by how much of it came while trailing) was tested and
# dropped, Dec 2026: reports/research_noise_reason.md, scripts/research_noise_reason.py.
SEASON_SHARE_BLEND = 0.75  # WR/TE target share: this much season-to-date, the rest the recent window
# Rule 1's split, derived as a function of the player's games this season (owner, 22 Dec 2026: "Re-derive it";
# 23 Dec: "It must be derived from data"; reports/research_share_games.md, after research_share_split.md). Off: 75/25
# from the first game (WR/TE targets; a back's shares the window alone). Measured on the next
# healthy game's share, rolling origin 2021-26: the season share earns its weight only once the season has games the
# window does not already hold. Targets (WR, TE and RB pooled; no position 2 SE apart): the window alone, then 0.75
# season from the 3rd healthy game (RB from the 4th, where from-the-3rd misses the games-1-3 bar): WR +1.15% of the
# share error (z 6.3), TE +0.75% (z 3.6), RB +2.79% (z 6.4). RB carries: 0.35 season from the 6th game, +0.80%
# (z 3.4). Points (Base refits) are level. On changes `vol`, `share`, `carry_share` and `exp_targets` on RB, WR and TE
# rows: a FIELDS_VERSION bump and the Blend's stores rebuilt first (tests/test_share_split.py refuses on at the
# measured version); the owner's word.
# ON at WR and TE (owner, 23 Dec 2026, option card: "WR/TE on, check RB"; FIELDS_VERSION 19, the Blend's stores rebuilt:
# reports/share_split_r4_rebuild.md, which also holds RB's served check on three tree seeds).
# ON at RB too (owner, 25 Dec 2026: "I believe the rb split must go on since only in one season it was different";
# FIELDS_VERSION 20, the Blend's stores rebuilt: reports/rb_split_on.md, reports/season_guard.md section 4).
SHARE_SPLIT_TUNED = True
SHARE_SPLIT_POS = ("WR", "TE", "RB")    # the positions the switch covers (RB since FIELDS_VERSION 20)
SEASON_SHARE_BY_GAMES = {"WR": (0.75, 3), "TE": (0.75, 3), "RB": (0.75, 4)}   # target share: (season weight, from game)
SEASON_CARRY_BY_GAMES = {"RB": (0.35, 6)}                                    # carry share
# Rule 1's carry-over (owner, 25 Dec 2026: "I believe recent targets matter"; reports/wr_carryover_share.md, registry
# reports/registry/wr_carryover_share.jsonl): from a WR's 3rd healthy game, each of last season's healthy games (his
# last team's, latest first, at most L, the games and noise weights the window's fill takes) sits inside this season's
# target share at c of a game, fading as f = (k + 1 - n) / (k - 2) with n his healthy games this season:
#   season share = (sum q_g s_g + f c sum_j q_j P_j) / (sum q_g + f c sum_j q_j),  share = 0.25 window + 0.75 that.
# Measured at stage 1 (nested picks, rolling origin): next game's WR target share +1.40% of the share error on 2022-26
# (z +4.0), every season positive; the Base WR number level (MAE +0.004%, z +0.4). A WR with no game last season,
# n < 3 or n > k is unchanged; TE, RB and every carry share untouched. On changes `vol`, `share` and `exp_targets` on
# WR rows: FIELDS_VERSION 20 -> 21 and the WR Blend store and walk-forward rebuilt first (tests/test_wr_carry.py
# refuses on at version 20); the owner's word.
# ON (owner, 26 Dec 2026 option card: "Switch on, push when ready (Recommended)"), FIELDS_VERSION 21, the WR store
# and walk-forward rebuilt on blend-train 7ae4847d; switch-on check (registry wr_carry_on_20261226.jsonl): served WR
# MAE 4.4590 -> 4.4588 (+0.005%, z +0.44), sound path, no season below z -2, close pairs level (reports/wr_carry_on.md).
WR_CARRY_ON = True
WR_CARRY_POS = ("WR",)
WR_CARRY_FORM = {"from_game": 3, "c": 0.4, "k": 24, "last": 17}     # F* = (p) c 0.4, fade to game 24, last 17 games
RANK_RATIO = 0.9          # only a teammate used at least about as much as him inflates his role
RB_INFLATED_JUMP = 0.10   # carry share at least this much over his usual (and 1.5x) to count as inflated


def rb_core_share() -> float:
    """A core back's median carry share (derived value behind derived_keyrole, off)."""
    return _DKR.get("model.RB_CORE_SHARE", RB_CORE_SHARE)


def core_min_games() -> int:
    """Games with the team before a teammate counts as core (derived value behind derived_keyrole, off)."""
    return _DKR.get("model.CORE_MIN_GAMES", CORE_MIN_GAMES)


def rank_ratio() -> float:
    """The absent teammate's usual share against the player's (derived value behind derived_keyrole, off)."""
    return _DKR.get("model.RANK_RATIO", RANK_RATIO)


def rb_inflated_jump() -> float:
    """A back's carry-share jump that counts as inflated (derived value behind derived_keyrole, off)."""
    return _DKR.get("model.RB_INFLATED_JUMP", RB_INFLATED_JUMP)
# Rule 3, conditional (Nov 2026): an inflated-role game is noise only while the absent
# teammate is expected back this week. When he is out again (his gsis is in `out_now`,
# or d.out_now set by the caller), that game is the current role and counts fully.
# False keeps the old rule: every inflated-role game down-weighted. True needs the caller to set
# d.out_now (matrix.week_rows: rows_out_now, p_play_roles < 0.5; build_board: out_now_from_statuses).
# On since 27 Nov 2026 for RB and WR, on the sound-and-not-harmful path (reports/own_model_exp2.json:
# level pooled, not worse on the rows it changes); TE stays on the old rule (with the other
# adopted TE changes it was worse, z -2.4).
NOISE_IF_BACK_ONLY = True
NOISE_IF_BACK_ONLY_POS = ("RB", "WR")
# Rule 3 by his own usage (owner, 16 Dec 2026: "It can't be a flat rule. Big target game shows he gets
# used"; reports/research_noise_by_usage.md). For a position listed here, a game that is noise ONLY
# because his team threw 45+ passes counts fully when his own share in it (carry share for an RB,
# target share otherwise) is at or above the median of his other healthy games (2+ of them); a
# role inflated by an absent teammate stays at NOISE_WEIGHT. OFF: the quick check is level at every
# position (sound path, |effect| 0.00%), and turning it on changes `vol` and `vacated`, which the
# Blend's stores hold, so it needs a FIELDS_VERSION step and the stores rebuilt first.
# (The FIELDS_VERSION 17 step of 16 Dec, reports/wr_fix.md, did not take it: `vol` and `vacated` are in the packed
# training rows too, which need a repack from raw.)
NOISE_OWN_USAGE_POS: tuple = ()


def out_now_from_statuses(inp, d: "Data", hurt: dict | None = None) -> set:
    """Rule 3's out_now for the board, by the one definition (status.out_now): gsis ids of players
    whose status this week rules them out or is Doubtful (Sleeper's statuses live; the nflverse
    report in a replay), plus, live, players no longer on the team they last played for this season
    (traded or released: gone for good; the `gone` argument).
    hurt: {gsis: chance} for whom hurt_pending holds (hurt_pending_gsis): Sleeper's Out is left over from
    the game, not a ruling, so they count by that chance (status.likely_out(None, p): out under
    OUT_NOW_P), as matrix.rows_out_now reads them for the matrix rows (reports/research_teammate_doubt.md,
    the leak; one reading per build, review 7 Dec 2026)."""
    hurt = hurt or {}
    if getattr(inp, "injury_source", None) == "sleeper":
        entries, moved = [], set()
        idm = getattr(inp, "id_map", None) or getattr(d, "id_map", None) or {}
        # Last team each player played for this season: a teammate now on another team, or on
        # none (traded, released), is gone for good, so games his absence inflated are now the
        # player's real role (rule 3), like a teammate who is out again.
        last = {}
        for (team, wk), rows in getattr(d, "by_team_week", {}).items():
            for r in rows:
                gid = r.get("player_id")
                if gid and wk >= last.get(gid, (0, None))[0]:
                    last[gid] = (wk, team)
        for sid, sp in (inp.sleeper_players or {}).items():
            g = idm.get(sid) or sp.get("gsis_id")
            if not g:
                continue
            entries.append((g, None, hurt[g]) if g in hurt else (g, sp.get("injury_status"), None))
            if g in last and (nflverse_team(sp.get("team")) if sp.get("team") else None) != last[g][1]:
                moved.add(g)
        return AV.out_now(entries, gone=moved)
    return AV.out_now((r.get("gsis_id"), r.get("report_status"), None) for r in inp.injuries or []
                      if int(r.get("week") or 0) == inp.week)


def core_receivers(d: Data, team: str, before: int | None = None) -> dict[str, str]:
    """Teammates with a 15%+ target share in the games they played: their
    absence can inflate someone else's role (rule 3)."""
    before = before or d.week
    if (team, before) in d._core:
        return d._core[(team, before)]
    per = defaultdict(list)
    names = {}
    for wk in range(1, before):
        tt = d.team.get((team, wk))
        if not tt or not tt["tgt"]:
            continue
        for r in d.by_team_week.get((team, wk), []):
            if num(r["targets"]) > 0:
                per[r["player_id"]].append(num(r["targets"]) / tt["tgt"])
                names[r["player_id"]] = r["player_display_name"]
    out = {g: names[g] for g, s in per.items() if len(s) >= core_min_games() and statistics.mean(s) >= 0.15}
    usual_share(d)[("tgt", team, before)] = {g: statistics.mean(per[g]) for g in out}
    d._core[(team, before)] = out
    return out


def usual_share(d: Data) -> dict:
    """Usual share of the core teammates (rule 3), by (kind, team, before)."""
    if not hasattr(d, "_usual"):
        d._usual = {}
    return d._usual


def absent_core(d: Data, team: str, wk: int, core: dict[str, str], exclude: str | None) -> list[str]:
    out = []
    for gid, name in core.items():
        if gid == exclude:
            continue
        row = d.rows.get(gid, {}).get(wk)
        snap = d.snap.get((norm_name(name), team, wk))
        if (row is None or row["team"] != team) and (snap is None or snap < 0.1):
            # Only count it if he was on this team before that week.
            weeks = [w for w, r in d.rows.get(gid, {}).items() if r["team"] == team]
            if weeks and min(weeks) < wk:
                out.append(name)
    return out


def _mark_noise(d: Data, games: list[dict], gsis: str | None, team: str, before: int,
                out_now: set | None = None) -> None:
    """Rule 3. A running back's role is his carries, so his inflated-role check uses
    carry share and the team's other backs; a receiver's uses target share and the
    team's core pass catchers (a receiver being out doesn't make an RB's week noise).

    out_now: gsis ids of teammates expected out for the week being projected (Out,
    Doubtful, or an off-report absence); defaults to d.out_now when the caller set it.
    With NOISE_IF_BACK_ONLY, a game inflated by absences that all continue this week
    is not noise (g["inflated_out_again"] names them). None = nobody known out."""
    pos = next((g["row"].get("position") for g in games if g.get("row")), None)
    rb = pos == "RB"
    core = core_backs(d, team, before) if rb else core_receivers(d, team, before)
    key, jump = ("carry_share", rb_inflated_jump()) if rb else ("share", 0.06)
    healthy = [g for g in games if g["healthy"]]
    # Only a teammate ranked at or above him counts: a WR1 out makes the WR2's week
    # (Lamb out, Pickens soars); a WR2 or WR3 out barely moves the WR1.
    usual = usual_share(d).get(("car" if rb else "tgt", team, before), {})
    mine = statistics.median([h[key] for h in healthy]) if healthy else 0.0
    core = {g: n for g, n in core.items() if usual.get(g, 0.0) >= rank_ratio() * mine}
    if out_now is None:
        out_now = getattr(d, "out_now", None)
    out_now = set(out_now or ()) if (NOISE_IF_BACK_ONLY and pos in NOISE_IF_BACK_ONLY_POS) else set()
    by_name = {n: gid for gid, n in core.items()}
    for g in games:
        g["noise"] = []
        if g["team_att"] >= BIG_PASS_GAME:
            g["noise"].append(f"team threw {int(g['team_att'])} passes")
        if not g["healthy"]:
            continue
        missing = absent_core(d, g["team"], g["week"], core, gsis)
        if missing:
            others = [h[key] for h in healthy if h is not g]
            if len(others) >= 2:
                med = statistics.median(others)
                if g[key] > 1.5 * med and g[key] - med >= jump:
                    if any(by_name.get(n) not in out_now for n in missing):
                        g["noise"].append(f"role inflated with {', '.join(missing)} out")
                    else:   # every absent teammate is out again: this is his current role
                        g["inflated_out_again"] = list(missing)
    if pos in NOISE_OWN_USAGE_POS:
        for g in healthy:
            others = [h[key] for h in healthy if h is not g]
            if g["noise"] == [f"team threw {int(g['team_att'])} passes"] and len(others) >= 2:
                med = statistics.median(others)
                g["own_usage_high"] = med > 0 and g[key] >= med


def core_backs(d: Data, team: str, before: int | None = None) -> dict[str, str]:
    """Running backs with a 30%+ median carry share in the games they played for
    this team: their absence can inflate another back's role (rule 3)."""
    before = before or d.week
    per, names = defaultdict(list), {}
    for wk in range(1, before):
        tt = d.team.get((team, wk))
        if not tt or not tt["car"]:
            continue
        for r in d.by_team_week.get((team, wk), []):
            if r.get("position") == "RB" and num(r["carries"]) > 0:
                per[r["player_id"]].append(num(r["carries"]) / tt["car"])
                names[r["player_id"]] = r["player_display_name"]
    out = {g: names[g] for g, v in per.items() if len(v) >= core_min_games() and statistics.median(v) >= rb_core_share()}
    usual_share(d)[("car", team, before)] = {g: statistics.median(per[g]) for g in out}
    return out


def noise_weight(g: dict, pos: str | None = None) -> float:
    """A game's weight in the role window (rule 3): 1 when clean, else NOISE_WEIGHT. pos is kept
    for research variants that patch this function (scripts/research_noise_reason.py)."""
    if g.get("own_usage_high") and pos in NOISE_OWN_USAGE_POS:
        return 1.0          # the high share in a 45+ pass game was his own (NOISE_OWN_USAGE_POS)
    return NOISE_WEIGHT if g.get("noise") else 1.0


def season_share_blend(pos: str | None, games: int | None = None, kind: str = "targets") -> float:
    """The season-to-date weight in a share (rule 1); the rest is the recent window. Off (SHARE_SPLIT_TUNED):
    SEASON_SHARE_BLEND in a WR/TE target share from his first game, 0 elsewhere (a back's shares and every carry
    share read the window alone). On: the derived weight by `games`, his healthy games this season, the window alone
    until the table's game count (SEASON_SHARE_BY_GAMES, SEASON_CARRY_BY_GAMES; positions in SHARE_SPLIT_POS, any
    other keeps today's); games None reads the full weight."""
    if not SHARE_SPLIT_TUNED or pos not in SHARE_SPLIT_POS:
        return SEASON_SHARE_BLEND if kind == "targets" and pos in ("WR", "TE") else 0.0
    weight, start = (SEASON_SHARE_BY_GAMES if kind == "targets" else SEASON_CARRY_BY_GAMES).get(pos, (0.0, 0))
    return weight if games is None or games >= start else 0.0


def role(d: Data, gsis: str | None, name: str, team: str, before: int | None = None,
         prev: Data | None = None, out_now: set | None = None) -> dict:
    """Weighted target and carry shares over the last four healthy, non-noise
    games. Only if this season has fewer than four, last season's games fill
    the window, at half weight. out_now: teammates (gsis) expected out this week,
    default d.out_now (rule 3: see _mark_noise)."""
    before = before or d.week
    games = player_games(d, gsis, name, team, before)
    _mark_noise(d, games, gsis, team, before, out_now)
    healthy = [g for g in games if g["healthy"]]
    pos = next((g["row"].get("position") for g in games if g.get("row")), None)
    prev_hurt = (getattr(prev, "hurt", None) or {}).get(gsis, ()) if prev is not None else ()

    def carry_share(season_share, season_games, sw, fully):
        """WR_CARRY_FORM: last season's games inside this season's share, fading by n (unchanged outside 3..k or
        with no game last season)."""
        F, n = WR_CARRY_FORM, len(season_games)
        if prev is None or not gsis or n < F["from_game"] or n > F["k"]:
            return season_share
        pteam = prev.last_team.get(gsis, team)
        pg = player_games(prev, gsis, name, pteam)
        _mark_noise(prev, pg, gsis, pteam, prev.week, set())   # last season's: always noise, as the fill
        last = [g for g in pg if g["healthy"] and (NOISE_WEIGHT > 0 or not g["noise"])
                and not (fully and g["week"] in prev_hurt)][:F["last"]]
        q = [noise_weight(g, pos) for g in last]
        if sum(q) <= 0:
            return season_share
        fc = F["c"] * (F["k"] + 1 - n) / (F["k"] - 2)
        num = sum(w * g["share"] for w, g in zip(sw, season_games))
        return (num + fc * sum(a * g["share"] for a, g in zip(q, last))) / (sum(sw) + fc * sum(q))

    def shares(healthy, fully=False):
        if NOISE_WEIGHT > 0:
            # Noisy games (45+ passes, an inflated role) stay in the window at a low
            # weight: they happened, but they shouldn't drive the average (rule 3).
            window = healthy[:SHARE_WINDOW]
            factors = [noise_weight(g, pos) for g in window]
        else:
            clean = [g for g in healthy if not g["noise"]]
            window = clean[:SHARE_WINDOW]
            if len(window) < 2:  # too little clean data: fall back to noisy healthy games
                window = healthy[:SHARE_WINDOW]
            factors = [1.0] * len(window)
        if len(window) < SHARE_WINDOW and prev is not None and gsis:
            pteam = prev.last_team.get(gsis, team)
            pg = player_games(prev, gsis, name, pteam)
            _mark_noise(prev, pg, gsis, pteam, prev.week, set())   # last season's: always noise, as before
            fill = [g for g in pg if g["healthy"] and (NOISE_WEIGHT > 0 or not g["noise"])
                    and not (fully and g["week"] in prev_hurt)][:SHARE_WINDOW - len(window)]
            window = window + fill
            factors += [PREV_SEASON_FACTOR * noise_weight(g, pos) for g in fill]
        weights = [w * f for w, f in zip(share_weights(), factors)]
        wsum = sum(weights) or 1
        share = sum(w * g["share"] for w, g in zip(weights, window)) / wsum
        cshare = sum(w * g["carry_share"] for w, g in zip(weights, window)) / wsum
        # Rule 1 (Nov 2026): a receiver's target share is mostly his own and survives a QB
        # change, so WR/TE share blends his whole season so far with the recent window.
        # reports/qb_change.md: +2.8% targets, +2.0% points, all six seasons 2021-26.
        season_games = [g for g in healthy if g["season"] == d.season]
        blend = season_share_blend(pos, len(season_games))
        if season_games and blend > 0:
            sw = [noise_weight(g, pos) for g in season_games]
            season_share = sum(w * g["share"] for w, g in zip(sw, season_games)) / (sum(sw) or 1)
            if WR_CARRY_ON and pos in WR_CARRY_POS:
                season_share = carry_share(season_share, season_games, sw, fully)
            share = (1 - blend) * share + blend * season_share
        cblend = season_share_blend(pos, len(season_games), "carries")      # 0 unless SHARE_SPLIT_TUNED
        if season_games and cblend > 0:
            sw = [noise_weight(g, pos) for g in season_games]
            cshare = (1 - cblend) * cshare + cblend * sum(w * g["carry_share"] for w, g in zip(sw, season_games)) / (sum(sw) or 1)
        return window, weights, share, cshare

    window, weights, share, cshare = shares(healthy)
    # Fully healthy games (owner, 16 Dec 2026; healthy_share.py, off unless the position's switch is on): a player
    # not listed now reads the games he played off the injury report; few of them shrink toward every game, and
    # the window (expected points, red zone, snaps, recent points) follows only with MIN_WINDOW of them.
    hs = None
    hurt = (getattr(d, "hurt", None) or {}).get(gsis, ()) if gsis else ()
    listed = (gsis in (getattr(d, "listed_now", None) or ())) if before == d.week else (before in hurt)
    if HS.on(pos) and gsis and not listed:
        for g in games:
            if g["played"] and g["week"] in hurt:
                g["played_hurt"] = True
        fully = [g for g in healthy if not g.get("played_hurt")]
        n = len(fully)
        if 0 < n < len(healthy):
            hw, hwt, hshare, hcshare = shares(fully, True)
            hs = {"n": n, "hurt_weeks": sorted(g["week"] for g in healthy if g.get("played_hurt")),
                  "share_all": share, "carry_share_all": cshare, "share_healthy": hshare,
                  "carry_share_healthy": hcshare, "window": n >= HS.MIN_WINDOW}
            share, cshare = HS.shrink(n, hshare, share), HS.shrink(n, hcshare, cshare)
            if n >= HS.MIN_WINDOW:
                window, weights = hw, hwt
    plain = statistics.mean([g["share"] for g in window]) if window else 0.0
    return {
        "games": games, "window": window, "weights": weights, "share": share,
        "carry_share": cshare, "share_l4": plain,
        "healthy_share": hs,     # None: every game read (off, listed now, or no played-hurt game)
        "used_prev_season": any(g["season"] != d.season for g in window),
        "excluded": [{"week": g["week"], "reason": "; ".join(g["noise"])}
                     for g in games if g["healthy"] and g["noise"]],
        # rule 3, conditional: inflated by a teammate who is out again this week (counts fully)
        "counted": [{"week": g["week"], "reason": f"role with {', '.join(g['inflated_out_again'])} out; "
                     "out again this week, so it counts fully"}
                    for g in games if g["healthy"] and g.get("inflated_out_again")],
        "missed": [g["week"] for g in games if not g["played"]],
    }


# ---------------------------------------------------------------------------
# Weighted least squares (tiny systems, no numpy)
# ---------------------------------------------------------------------------
def wls(rows: list[list[float]], ys: list[float], ws: list[float]) -> list[float] | None:
    if not rows:
        return None  # nothing to fit on (e.g. Week 2 with no history): callers use defaults
    n = len(rows[0])
    a = [[sum(w * r[i] * r[j] for r, w in zip(rows, ws)) for j in range(n)] for i in range(n)]
    b = [sum(w * r[i] * y for r, y, w in zip(rows, ys, ws)) for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[p][c]) < 1e-12:
            return None
        a[c], a[p], b[c], b[p] = a[p], a[c], b[p], b[c]
        for r in range(n):
            if r != c:
                f = a[r][c] / a[c][c]
                a[r] = [x - f * y for x, y in zip(a[r], a[c])]
                b[r] -= f * b[c]
    return [b[i] / a[i][i] for i in range(n)]


def season_weights(samples: list[tuple], current: int) -> list[float]:
    """samples: (season, ...). Each season's samples share that season's weight."""
    count = defaultdict(int)
    for s in samples:
        count[s[0]] += 1
    return [season_share(s[0], current) / count[s[0]] for s in samples]


# ---------------------------------------------------------------------------
# Team projection (rule 2) and matchup nudge (rule 1)
# ---------------------------------------------------------------------------
def recent_team(d: Data, team: str, before: int, key: str) -> float | None:
    vals = [d.team[(team, w)][key] for w in range(before - 1, 0, -1) if (team, w) in d.team]
    if key == "att":
        clean = [v for v in vals if v < BIG_PASS_GAME]
        vals = clean if len(clean) >= 3 else vals
    vals = vals[:team_window()]
    return statistics.mean(vals) if vals else None


class TeamModel:
    """Pass attempts (and carries) = a + b*last-five avg + c*spread + d*total,
    fitted on 2020 onward with the current season weighted most. Favourites
    throw less once they're ahead."""

    FALLBACK = {"att": [0.0, 1.0, -0.45, 0.1], "car": [0.0, 1.0, 0.45, 0.05]}

    def __init__(self, seasons: list[Data], current: int):
        self.cur = next(d for d in seasons if d.season == current)
        self.coef, self.fit_n = {}, {}
        for key in ("att", "car"):
            X, y, tags = [], [], []
            for d in seasons:
                for (team, wk), tt in d.team.items():
                    g = d.games.get((team, wk))
                    base = recent_team(d, team, wk, key)
                    if g is None or base is None or g["spread"] is None or g["total"] is None:
                        continue
                    if len([w for w in range(1, wk) if (team, w) in d.team]) < 2:
                        continue
                    X.append([1.0, base, g["spread"], g["total"] - 44.0])
                    y.append(tt[key])
                    tags.append((d.season,))
            sol = wls(X, y, season_weights(tags, current)) if len(X) >= 40 else None
            self.coef[key] = sol or self.FALLBACK[key]
            self.fit_n[key] = len(X) if sol else 0

    def project(self, team: str, week: int) -> dict:
        d = self.cur
        before = min(d.week, week)
        out = {"att": None, "car": None, "tgt": None, "proxy_lines": False,
               "base_att": recent_team(d, team, before, "att"),
               "base_car": recent_team(d, team, before, "car")}
        if (team, week) not in d.games or out["base_att"] is None:
            return out
        spread, total, proxy = LE.lines(d, team, week, "volume", getattr(self, "ctx", None))   # Data.lines unless on
        out["proxy_lines"] = proxy
        for key, base in (("att", out["base_att"]), ("car", out["base_car"])):
            a, b, c, dd = self.coef[key]
            out[key] = max(15.0, a + b * base + c * (spread or 0.0) + dd * ((total or 44.0) - 44.0))
        recent = [d.team[(team, w)] for w in range(before - 1, 0, -1) if (team, w) in d.team][:team_window()]
        ratio = (sum(t["tgt"] for t in recent) / sum(t["att"] for t in recent)) if recent else 0.95
        out["tgt"] = out["att"] * ratio
        return out


class Matchups:
    """Opponent's targets allowed to a position over its last five games,
    relative to the league. Capped at +/-10%: matchup only nudges (rule 1)."""

    def __init__(self, d: Data):
        self.d = d
        self.allowed = defaultdict(lambda: defaultdict(float))  # (defence, pos) -> week -> targets
        for r in d.pw:
            self.allowed[(r["opponent_team"], r["position"])][int(r["week"])] += num(r["targets"])
        self.played = defaultdict(set)
        for (team, wk) in d.team:
            g = d.games.get((team, wk))
            if g:
                self.played[g["opp"]].add(wk)
        self._avg = {}

    def factor(self, opp: str, pos: str) -> float:
        if pos not in self._avg:
            vals = [self.allowed[(t, pos)][w] for t in self.played for w in self.played[t]]
            self._avg[pos] = statistics.mean(vals) if vals else 0.0
        avg = self._avg[pos]
        weeks = sorted(self.played.get(opp, []), reverse=True)[:team_window()]
        if not weeks or not avg:
            return 1.0
        ratio = statistics.mean([self.allowed[(opp, pos)][w] for w in weeks]) / avg
        cap = matchup_cap()      # 1 - 0.10 == 0.9 and 1 + 0.10 == 1.1 exactly: today's cap, to the bit
        return max(1 - cap, min(1 + cap, 1 + 0.5 * (ratio - 1)))


# ---------------------------------------------------------------------------
# League scoring
# ---------------------------------------------------------------------------
def rec_points(r: dict, s: dict, pos: str) -> float:
    rec = num(r["receptions"])
    pts = s.get("rec", 0) * rec + s.get("rec_yd", 0) * num(r["receiving_yards"]) \
        + s.get("rec_td", 0) * num(r["receiving_tds"]) + s.get("rec_2pt", 0) * num(r["receiving_2pt_conversions"])
    if pos == "TE":
        pts += s.get("bonus_rec_te", 0) * rec
    return pts


def rush_points(r: dict, s: dict) -> float:
    return s.get("rush_yd", 0) * num(r["rushing_yards"]) + s.get("rush_td", 0) * num(r["rushing_tds"]) \
        + s.get("rush_2pt", 0) * num(r["rushing_2pt_conversions"])


def return_points(r: dict, s: dict) -> float:
    """This league scores return yards (1 point per 15) and return TDs."""
    return s.get("kr_yd", 0) * num(r["kickoff_return_yards"]) + s.get("pr_yd", 0) * num(r["punt_return_yards"]) \
        + s.get("st_td", 0) * num(r["special_teams_tds"])


def bonus_points(r: dict, s: dict) -> float:
    """This league's bonuses visible in weekly stats: 40+ yard plays, sacks
    taken, and 200/400-yard games. (Long-TD and pick-six bonuses need
    play-by-play; they're small and left out of projections.)"""
    rec, rush, pas = num(r["receiving_yards"]), num(r["rushing_yards"]), num(r["passing_yards"])
    pts = (s.get("rec_40p", 0) * num(r.get("receiving_40")) + s.get("rush_40p", 0) * num(r.get("rushing_40"))
           + s.get("pass_cmp_40p", 0) * num(r.get("passing_40")) + s.get("pass_sack", 0) * num(r.get("sacks_suffered")))
    for key, val, line in (("bonus_rec_yd_100", rec, 100), ("bonus_rec_yd_200", rec, 200),
                           ("bonus_rush_yd_100", rush, 100), ("bonus_rush_yd_200", rush, 200),
                           ("bonus_rush_rec_yd_100", rec + rush, 100), ("bonus_rush_rec_yd_200", rec + rush, 200),
                           ("bonus_pass_yd_300", pas, 300), ("bonus_pass_yd_400", pas, 400)):
        if val >= line:
            pts += s.get(key, 0)
    return pts


def total_points(r: dict, s: dict, pos: str) -> float:
    return (rec_points(r, s, pos) + rush_points(r, s) + return_points(r, s) + bonus_points(r, s)
            + s.get("pass_yd", 0) * num(r["passing_yards"]) + s.get("pass_td", 0) * num(r["passing_tds"])
            + s.get("pass_int", 0) * num(r["passing_interceptions"])
            + s.get("pass_2pt", 0) * num(r["passing_2pt_conversions"])
            + s.get("fum_lost", 0) * num(r["fumbles_lost_total"]))


def position_rates(seasons: list[Data], s: dict, current: int) -> dict:
    """Points per target / per carry by position, 2020 onward, season-weighted."""
    tot = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for d in seasons:
        per = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
        for r in d.pw:
            t = per[r["position"]]
            t[0] += rec_points(r, s, r["position"]); t[1] += num(r["targets"])
            t[2] += rush_points(r, s); t[3] += num(r["carries"])
        w = season_share(d.season, current)
        for pos, t in per.items():
            # Weight each season's rate, not its raw volume.
            if t[1]:
                tot[pos][0] += w * t[0] / t[1]; tot[pos][1] += w
            if t[3]:
                tot[pos][2] += w * t[2] / t[3]; tot[pos][3] += w
    return {p: (t[0] / t[1] if t[1] else 1.5, t[2] / t[3] if t[3] else 0.6) for p, t in tot.items()}


# ---------------------------------------------------------------------------
# Shared projection context (roster board and waivers)
# ---------------------------------------------------------------------------
class Ctx:
    def __init__(self, inp: Inputs, cache: dict | None = None):
        """cache: optional {season: Data} for past seasons, reused across
        backtest weeks (past seasons don't change week to week)."""
        self.inp = inp
        self.s = inp.league.get("scoring_settings", {})
        self.cur = Data(inp.season, inp.week, inp.player_weeks, inp.team_weeks, inp.snaps,
                        inp.injuries, inp.schedule)
        self.seasons = [self.cur]
        for yr in sorted(inp.history, reverse=True):
            if cache is not None and yr in cache:
                self.seasons.append(cache[yr])
                continue
            h = inp.history[yr]
            d = Data(yr, 99, h["player_weeks"], h["team_weeks"], h["snaps"], h["injuries"], inp.schedule)
            if cache is not None:
                cache[yr] = d
            self.seasons.append(d)
        for d in self.seasons:
            d.id_map = inp.id_map
        self.prev = next((d for d in self.seasons if d.season == inp.season - 1), None)
        self.tm = TeamModel(self.seasons, inp.season)
        self.tm.ctx = self          # line_estimate's page warnings (inp.warnings)
        self.matchups = Matchups(self.cur)
        self.prior = position_rates(self.seasons, self.s, inp.season)
        self._profiles = {}

    def profile(self, pid: str, sp: dict) -> dict | None:
        """Role and per-touch scoring for a skill player (cached)."""
        if pid in self._profiles:
            return self._profiles[pid]
        pos = sp.get("position")
        team = nflverse_team(sp.get("team"))
        gsis = self.cur.gsis_for(sp)
        if (gsis is None or gsis not in self.cur.rows) and self.prev is not None:
            gsis = gsis or self.prev.gsis_for(sp)
        if not team or pos not in SKILL + ("QB",):
            self._profiles[pid] = None
            return None
        r = role(self.cur, gsis, sp.get("full_name", pid), team, prev=self.prev)
        w = r["window"]
        rp = sum(rec_points(x["row"], self.s, pos) for x in w if x["row"])
        rt = sum(x["targets"] for x in w)
        up = sum(rush_points(x["row"], self.s) for x in w if x["row"])
        uc = sum(x["carries"] for x in w)
        ppt0, ppc0 = self.prior.get(pos, (1.5, 0.6))
        # matched = we know who he is in nflverse (even if he has no games yet).
        matched = bool(gsis)
        prof = {
            "gsis": gsis, "team": team, "pos": pos, "role": r, "matched": matched,
            "ppt": (rp + ppt0 * 15) / (rt + 15), "ppc": (up + ppc0 * 25) / (uc + 25),
            # Return points are real in this league but swingy: shrink toward zero
            # with two games' worth of nothing.
            "ret": sum(return_points(x["row"], self.s) for x in w if x["row"]) / (len(w) + 2),
            "recent_pts": (round(statistics.mean([total_points(x["row"], self.s, pos) for x in w if x["row"]]), 1)
                           if any(x["row"] for x in w) else None),
        }
        self._profiles[pid] = prof
        return prof

    def skill_week(self, prof: dict, week: int) -> dict | None:
        """Expected targets, carries and points for one week (None on a bye)."""
        team, pos, r = prof["team"], prof["pos"], prof["role"]
        g = self.cur.games.get((team, week))
        if g is None:
            return None
        proj = self.tm.project(team, week)
        if proj["tgt"] is None:
            return {"exp_targets": 0.0, "exp_carries": 0.0, "exp_pts": 0.0, "proxy_lines": True}
        mf = self.matchups.factor(g["opp"], pos)
        et = r["share"] * proj["tgt"] * mf
        ec = r["carry_share"] * proj["car"]
        return {
            "exp_targets": et, "exp_carries": ec, "matchup": mf,
            "exp_pts": et * prof["ppt"] + ec * prof["ppc"] + prof["ret"],
            "team_pass_att": proj["att"], "team_pass_att_recent": proj["base_att"],
            "proxy_lines": proj["proxy_lines"],
        }

    def ros(self, weekly: dict[int, float | None]) -> dict:
        """Rest-of-season summary from a {week: points or None for bye} map."""
        reg = [v for w, v in weekly.items() if w not in PLAYOFF_WEEKS and v is not None]
        po = [v for w, v in weekly.items() if w in PLAYOFF_WEEKS and v is not None]
        pw = team_weight.flat_weight()     # 1.0 (MODE "flat", owner 23 Dec 2026); "today": rule 8's 1.5
        n = len([w for w in weekly if w not in PLAYOFF_WEEKS]) + pw * len([w for w in weekly if w in PLAYOFF_WEEKS])
        value = (sum(reg) + pw * sum(po)) / n if n else 0.0
        return {"value": round(value, 2),
                "playoff_avg": round(statistics.mean(po), 1) if po else None,
                "byes": [w for w, v in weekly.items() if v is None]}

    def skill_ros(self, prof: dict, start: int, k: float = 1.0) -> dict:
        """k: the decision matrix's view of this player relative to the volume
        model this week, carried into later weeks (see matrix.scale)."""
        weekly = {}
        for w in range(start, LAST_REG_WEEK + 1):
            x = self.skill_week(prof, w)
            weekly[w] = None if x is None else x["exp_pts"] * k
        out = self.ros(weekly)
        out["weekly"] = {w: (None if v is None else round(v, 1)) for w, v in weekly.items()}
        return out

    def live_values(self, pid: str, team: str | None) -> tuple[dict | None, dict | None, dict | None]:
        """Our model's values for one player as (this, now, nxt), each None without a row for him:
          this  what this week's entry shows: the value known before kickoff once his team's game has
                kicked off (pregame_values; point-in-time or nothing: Strange, Week 12 of 2026, was
                hurt in the game and ruled out), else today's
          now   what we know now (matrix_values), for the weeks still to come
          nxt   our model on next week's game (next_values)"""
        get = lambda name: getattr(self, name, None) or {}  # noqa: E731
        now = get("matrix_values").get(pid)
        locked = team is not None and team in (getattr(self, "locked_teams", None) or ())
        pre = get("pregame_values").get(pid) if locked else None
        return pre or now, now or pre, get("next_values").get(pid)

    def base_later(self, pid: str, basis: str = "median") -> dict:
        """{week: own_model's (the Base's) number for that week's own game} for the weeks after next, on `basis`
        ("median": healthy; "mean"), from base_later_values. Empty while later_weeks.DERIVED_BASE is off (nothing
        was run), on a fast build with no full build's copy, and for a week he has no row in (a bye)."""
        i = 0 if basis == "median" else 1
        out = {}
        for w, vals in (getattr(self, "base_later_values", None) or {}).items():
            e = vals.get(pid)
            if e and e[i] is not None:
                out[int(w)] = float(e[i])
        return out

    def base_own(self, pid: str, basis: str = "median") -> tuple:
        """own_model's (the Base's) own (next week, neutral game, this week's level) for one player on `basis`, as
        matrix.live gave them before the model blend (base_raw_values: this week's pass and next week's, the two
        every build already holds; a fast build's next week is the full build's copy). What
        later_weeks.base_own_value mixes. (None, None, None) while later_weeks.base_own_wanted() is false (the cheap
        Base share and R1's flat share both off)."""
        raw = getattr(self, "base_raw_values", None) or {}
        m, nv = (raw.get("live") or {}).get(pid) or {}, (raw.get("next") or {}).get(pid) or {}
        if basis == "median":
            return nv.get("healthy"), m.get("neutral_med"), m.get("healthy")
        return nv.get("mean", nv.get("healthy")), m.get("neutral"), m.get("mean", m.get("healthy"))

    def season_points(self, prof: dict, before: int) -> list[float]:
        """His league-scoring points in each game he played this season before week `before` (nflverse stat lines,
        any team; a bye or a missed game has no line and is left out). What later_weeks.stack_member averages."""
        rows = self.cur.rows.get(prof.get("gsis")) or {}
        return [total_points(r, self.s, prof.get("pos")) for wk, r in sorted(rows.items()) if int(wk) < before]

    def skill_ros_live(self, prof: dict, pid: str, start: int, basis: str = "mean") -> dict:
        """An RB/WR/TE's rest of season as the board publishes it, the same for a rostered player, a
        free agent and a trade target, so a waiver target and the drop he'd replace (or two sides of a
        trade) are compared like for like (owner, 1 Dec 2026: Sampson for Etienne came from a free
        agent valued by the volume model's weeks x k against a rostered back valued on our own model's
        next week).
          this week   our model's mean, as known before kickoff once his game has kicked off
                      (live_values; the volume model without a row for him)
          next week   our model on that week's game (next_values: its lines are out a week ahead).
                      Without it (he's missing from next_values, or a fast build with no full build's
                      copy to reuse) the tested stand-in for a week we can't run, later_value(None,
                      neutral, this week's level): never the volume model's week x k, the method
                      later_weeks.py found worst (code review 30 Nov 2026, BM-5 / INF-7)
          later weeks (next week + our model on a neutral game) / 2, held flat; byes stay empty
                      (scripts/later_weeks.py, reports/research_later_weeks.md: +0.91% vs the volume
                      model's weeks x k, z 6.3, all six seasons 2021-26)
        Without any value from our model (no matrix) the volume model's weeks stand, as before.
        basis "median" (week_value.card_weeks: the per-week number This week's basis shows, owner 14 Dec
        2026): the same weeks on our median (healthy, and the neutral game's median "neutral_med"; the
        later-weeks rule was tested on the median, reports/research_later_weeks.md). Sums keep "mean"."""
        import later_weeks as LW
        from matrix import scale
        this, m, nv = self.live_values(pid, prof.get("team"))
        mean = lambda x: x.get("mean", x["healthy"])  # noqa: E731
        k = scale(m["base"], mean(m)) if m else 1.0
        if basis == "median":
            mean = lambda x: x["healthy"]  # noqa: E731
        ros = self.skill_ros(prof, start, k)
        if not m and not nv:
            return ros
        weekly = dict(ros["weekly"])
        if this and weekly.get(start) is not None:
            weekly[start] = round(mean(this), 1)
        next_1 = mean(nv) if nv else None           # next week's own number (what Future lineups shows)
        # Weeks after next read TODAY's next-week number: with next week on this week's recipe (blend_live,
        # data/next_week_switch.json, WR on, TE off) the entry keeps it beside the new one (later_healthy / later_mean)
        next_v = later_next_value(nv, basis) if nv else None
        neutral, level = (m.get("neutral_med" if basis == "median" else "neutral"), mean(m)) if m else (None, None)
        if weekly.get(start + 1) is not None:
            v1 = next_1 if next_1 is not None else LW.later_value(None, neutral, level, prof.get("pos"))
            weekly[start + 1] = round(v1, 1)
        # The rest-of-season stack (later_weeks.DERIVED_STACK, OFF: None): his season average joins the later weeks of
        # the mean basis only (the sums: value, drop cost, waivers, trades), never the median basis's shown weeks.
        savg = (LW.stack_member(self.season_points(prof, start), level)
                if LW.DERIVED_STACK and basis == "mean" else None)
        # The Base share (later_weeks.DERIVED_BASE, OFF: nothing is read): own_model's number for each later week's game.
        # The cheap Base share (later_weeks.DERIVED_BASE_CHEAP, OFF: nothing is read): own_model's own next-week /
        # neutral mix on this basis, the same for "median" (the shown weeks) and "mean" (the sums), each with its share.
        # R1's flat share (later_weeks.DERIVED_R1_FLAT, ON for RB and WR on the mean and median bases:
        # later_weeks.R1_FLAT_POS, R1_FLAT_BASES) reads the same number (later_weeks.base_own_wanted).
        weekly = LW.weekly(weekly, start, next_v=next_v, neutral_v=neutral, level_v=level, pos=prof.get("pos"),
                           season_avg=savg, base_weeks=self.base_later(pid, basis) if LW.DERIVED_BASE else None,
                           basis=basis,
                           base_own=LW.base_own_value(*self.base_own(pid, basis)) if LW.base_own_wanted() else None)
        out = self.ros(weekly)
        out.update(weekly=weekly, next_direct=next_1 is not None, later="own_neutral",
                   k=round(k, 3))
        return out

    def ros_live(self, pid: str, sp: dict | None = None, wk: int | None = None, basis: str = "mean") -> dict | None:
        """ANY player's rest of season as the board publishes it: one method per position, the same
        for my roster, another team's, a free agent and a trade target (code review 30 Nov 2026,
        Phase 2: one method per quantity).
          RB/WR/TE  skill_ros_live
          QB        qb_ros (our model's next week as the anchor; a QB on his bye has later weeks too)
          K/DEF     waivers.kdef_ros_live on our K/DEF model's weeks (kdef.py)
        pid: Sleeper id (a team code for a DEF); sp: his Sleeper record (looked up when left out);
        wk: the first week (this board's week when left out).
        Returns {"value", "playoff_avg", "byes", "weekly": {week: points, None on a bye or without a
        value}, ...}, or None when we have nothing for him (no team, no profile, a QB our model has
        no row for this week or next).
        basis: "mean" (the default: sums, values, bids, trades) or "median" (week_value.card_weeks: each
        week's number as This week shows one; K/DEF only their next week, our matrix's healthy)."""
        sp = self.inp.sleeper_players.get(pid, {}) if sp is None else sp
        wk = self.inp.week if wk is None else wk
        pos = sp.get("position") or ("DEF" if pid.isalpha() else None)
        team = nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        if pos in SKILL:
            prof = self.profile(pid, sp)
            return self.skill_ros_live(prof, pid, wk, basis) if prof else None
        if pos == "QB":
            if self.inp.matrix is None or not team:
                return None
            this, m, nv = self.live_values(pid, team)
            return qb_ros(self, self.inp.matrix, self.inp.season, wk, {"id": pid, "team": team}, m, nv, this=this,
                          basis=basis)
        if pos in ("K", "DEF") and team:
            import kdef
            import waivers
            km, dm = shared(self, "kdef", lambda: (kdef.KickerModel(self), kdef.DefenseModel(self)))
            base = km.ros(pid, sp, team, wk) if pos == "K" else dm.ros(team, wk)
            return waivers.kdef_ros_live(self, pid, base["weekly"], wk, basis)
        return None


QB_WEEK_CLIP = (0.75, 1.30)   # a later week's opponent and game move a QB at most this much


def qb_weekly(level: float, comp: dict[int, float | None], wk: int, byes: set[int],
              anchor: tuple[int, float] | None = None) -> dict[int, float | None]:
    """A QB's later weeks: a level from our own model, times how our component projection
    (scripts/qb_proj.py: his rates x that opponent's allowed rates, the game's lines or, further
    out, each side's scoring) rates that week against the level's week, clipped. None on a bye.
    - anchor (week, value): our own model run directly on that week (next week, whose lines are
      out). Later weeks scale from it. Owner, 30 Nov: scaling from this week carried Williams's
      56.5-total shootout boost into Week 13 (21.9 vs Daniels 20.8); run on Week 13 itself our
      model has Daniels 21.3, Williams 19.0.
    - without one, this week's level (tested: +0.94% vs flat, z 2.55, reports/research_2026_11_30.md)."""
    base_w, base_v = anchor if anchor else (wk, level)
    ref = comp.get(base_w)
    out = {}
    for w, c in comp.items():
        if w in byes:
            out[w] = None
        elif w == wk:
            out[w] = level
        elif w == base_w:
            out[w] = base_v
        elif w < base_w or not ref or c is None:
            out[w] = base_v
        else:
            out[w] = base_v * min(max(c / ref, QB_WEEK_CLIP[0]), QB_WEEK_CLIP[1])
    return out


def qb_out_starter(U, season: int, wk: int, gsis: str, team: str) -> bool:
    """True for a QB who is ruled out or doubtful this week (status.expected_out: the report, or
    Sleeper's live status) but is his team's starter when healthy: the depth chart's first man with
    his own status left out, or the expected starter (not as an injury fill-in) of the team's last
    game he wasn't ruled out for. The rule itself is qb_context.out_starter (one method: the matrix
    asks it too, for this week's value of a starter hurt in the game just played). A backup who is
    out is not one. False without the QB context (no depth charts or play-by-play)."""
    try:
        import qb_context as QC
        return QC.out_starter(QC.context_for(U), season, wk, gsis, team)
    except Exception:  # noqa: BLE001  (no QB context: his rows stand as they are)
        return False


def _qb_backup_row(v: dict | None) -> bool:
    """Our model's row for a QB who isn't that week's expected starter: the matrix replaced the
    design's value with his backup share (factor "qb_backup"), or the row carries a ruled-out status."""
    return bool(v) and (any(c.get("factor") == "qb_backup" for c in v.get("factors") or ())
                        or AV.expected_out(v.get("status")))


def qb_ros(ctx: "Ctx", U, season: int, wk: int, p: dict, m: dict | None, nxt: dict | None = None,
           this: dict | None = None, basis: str = "mean") -> dict | None:
    """players[].ros for ANY QB (mine, another team's, a free agent: Ctx.ros_live); p needs "id" and
    "team". m: our model's value for him now, nxt: on next week's game, this: the value this week's
    entry shows (pre-kickoff once his game has kicked off; m when left out).
      this week   our model's mean; empty on his bye, or when our model has no row for him
      later weeks qb_weekly: anchored on next week's value, else scaled from this week's level
    A QB on his bye has no row this week (m None) but still gets later weeks from next week's value
    (code review 30 Nov 2026, BM-3: he was worth 0 in trades and missing from Future lineups).
    A starter who is ruled out or doubtful now (qb_out_starter) has a backup's row this week (the
    matrix gives anyone but the expected starter his backup share, about 1 point), and next week's
    too while his status is carried into that run. The one exception is this week's row of a
    starter hurt in the game just played whose report has not ruled (matrix.hurt_this_week): it is
    already his row as the starter, at the family's chance, so this week reads the same level as
    the weeks after it. His later weeks are anchored on his healthy
    starter level instead: the component model's projection of him as the starter (qb_proj
    as_starter, the full game matrix.qb_avail_factors already uses) in his team's next game. How
    likely he is to be back is not priced here: waivers.priced_ros prices it once for every view,
    his card included (the measured return by status when Out or Doubtful, 0 on a reserve list:
    waivers.absent_share). A backup who is out stays a backup.
    None when there is neither a level nor an anchor.
    basis "median": the same weeks on our median (healthy), as the rule was tested (research_qbros.py: the
    level is own_model's projection, graded on MAE); the per-week number week_value.card_weeks shows."""
    import qb_proj as QP
    gsis = U.id_map.get(p["id"])
    team = nflverse_team(p.get("team")) if p.get("team") else None
    if not gsis or not team:
        return None
    mean = (lambda x: x["healthy"]) if basis == "median" else (lambda x: x.get("mean", x["healthy"]))  # noqa: E731
    byes = {w for w in range(wk, LAST_REG_WEEK + 1) if (team, w) not in ctx.cur.games}
    anchor = (wk + 1, mean(nxt)) if nxt and wk + 1 <= LAST_REG_WEEK and (wk + 1) not in byes else None
    if not m and not anchor:
        return None
    pj = QP.projector_for(U)
    comp = {}
    for w in range(wk, LAST_REG_WEEK + 1):
        r = None if w in byes else pj.project(gsis, team, season, w, as_starter=True)
        comp[w] = None if not r else r.get("pts")
    # The starter is ruled out: this week's row is a backup's, so it is not the level later weeks
    # scale from, and next week's is not the anchor while it is a backup's too.
    healthy_anchor = False
    if (not anchor or _qb_backup_row(nxt)) and qb_out_starter(U, season, wk, gsis, team):
        first = next((w for w in sorted(comp) if w > wk and comp[w] is not None), None)
        if first is not None:
            anchor, healthy_anchor = (first, comp[first]), True
    weekly = qb_weekly(mean(m) if m else None, comp, wk, byes, anchor)
    if wk in comp and wk not in byes and (this or m):   # wk in comp: no week after the fantasy season
        weekly[wk] = mean(this or m)
    out = ctx.ros(weekly)
    if healthy_anchor:
        out["healthy_anchor"] = True   # later weeks: his level as the starter, before availability
    out["byes"] = sorted(byes)   # a week without a value isn't a bye
    out["weekly"] = {w: (None if v is None else round(v, 1)) for w, v in weekly.items()}
    out["component"] = {w: (None if v is None else round(v, 1)) for w, v in comp.items()}
    return out


# ---------------------------------------------------------------------------
# Board
# ---------------------------------------------------------------------------
def accuracy_block(season: int, root: Path | None = None) -> dict | None:
    """Our projection against Sleeper's, per position, for the small note under every
    number: the design in use, our own projection without Sleeper's input, and
    Sleeper's projection as is, all on the same games, on this season's weeks that
    were never used to choose anything (reports/design_selection.json). None without it."""
    root = root or Path(__file__).resolve().parent.parent / "reports"
    try:
        sel = json.loads((root / "design_selection.json").read_text())
    except (OSError, ValueError):
        return None
    conf, choice = sel.get("confirm") or {}, sel.get("choice") or {}
    import matrix as M
    out = {}
    for pos, design in choice.items():
        mae = lambda d: (conf.get(d) or {}).get(pos, {}).get("mae")  # noqa: E731
        ours, sl = mae(design), mae("raw_sleeper")
        if ours is None or sl is None:
            continue
        own = min((m for m in (mae("own"), mae("own_split")) if m is not None), default=None)
        out[pos] = {"n": (conf.get(design) or {}).get(pos, {}).get("n"), "ours_mae": ours, "sleeper_mae": sl,
                    "pct_better": round(100 * (sl - ours) / sl, 1) if sl else None,
                    "own_mae": own, "own_pct_better": round(100 * (sl - own) / sl, 1) if own and sl else None,
                    "design": M.DESIGN_NOTES.get(design.split("+")[0], design),
                    "uses_sleeper": design.split("+")[0] in ("raw_sleeper", "sleeper")}
    # Our own projection with no Sleeper input (scripts/own_model.py), rolling origin
    # 2021-26 against Sleeper's projection on identical rows (reports/own_model.json).
    try:
        om = json.loads((root / "own_model.json").read_text())
        tab = (om.get("tables") or {}).get("own_model_vs_sleeper") or {}
        for pos, a in out.items():
            t = tab.get(pos) or {}
            cur = (t.get("seasons") or {}).get(str(season)) or {}
            if t.get("pooled"):
                a["own_model_pct"] = round(100 * cur["pct"], 1) if cur.get("pct") is not None else None
                a["own_model_pct_pooled"] = round(100 * t["pooled"]["pct"], 1)
                a["own_model_z_pooled"] = t["pooled"].get("z")
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {"season": sel.get("confirm_season") or season, "weeks": sel.get("confirm_weeks", "2-10"),
            "source": "untouched weeks", "positions": out} if out else None


def _report_row(inp: Inputs, sp: dict, gsis: str | None) -> dict | None:
    """His row on this week's nflverse injury report (by gsis id, else name and team), or None. With more
    than one row (a mid-week trade or release), the row for his current team, else the file's last."""
    team = nflverse_team(sp.get("team"))
    rep = None
    for r in inp.injuries:
        if int(r["week"]) == inp.week and (r["gsis_id"] == gsis or (
                norm_name(r["full_name"]) == norm_name(sp.get("full_name", ""))
                and r["team"] == team)):
            # More than one row (he changed team this week): his current team's row wins.
            if rep is None or r["team"] == team or rep["team"] != team:
                rep = r
    return rep


def _status(inp: Inputs, sp: dict, gsis: str | None, rep: dict | None = None) -> dict:
    """Injury status from Sleeper (live) or the nflverse report (replay)."""
    rep = rep if rep is not None else _report_row(inp, sp, gsis)
    if inp.injury_source == "sleeper":
        status = sp.get("injury_status")
        body = sp.get("injury_body_part") or (rep or {}).get("report_primary_injury")
    else:
        status = (rep or {}).get("report_status") or None
        body = (rep or {}).get("report_primary_injury") or None
    return {
        "status": status or None, "body_part": body or None,
        "practice": (rep or {}).get("practice_status") or None,
        "source": "Sleeper" if inp.injury_source == "sleeper" else "nflverse report",
    }


# ---- which day's practice line the card shows (owner, 5 Dec 2026, on Etienne) -------------------
# nflverse's current-week injury file holds one line a player: the latest practice day posted. It has
# no date column in 2026, so the day comes from the file's last refresh (its Last-Modified time,
# Fetcher.refreshed): a day's practice report is out by the evening (ET), and nflverse refreshes the
# file early the next morning (about 07:00 UTC), so a refresh holds the report of the ET day that
# ended PRACTICE_LINE_LAG before it. No refresh time (a replay, a test): no day is named.
PRACTICE_LINE_LAG = timedelta(hours=16)
# ET hours [from, to) in which teams post the day's report (West-coast teams until about 19:00-20:00 ET). A
# refresh in them (a hand-started nflverse run) holds today's line for some teams and yesterday's for the
# rest, so no day is named (review D1, reports/practice_note_review.md).
REPORT_WINDOW_ET = (15, 21)
INJURY_FILE_LABEL = "nflverse injury reports"     # Fetcher.refreshed's key for the file (build_board)
_DAY = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_PRACTICE_WORD = {"dnp": "DNP", "limited": "Limited", "full": "Full"}


def final_report_day(kickoff: datetime):
    """The ET date of the final injury report (game statuses) before a game, by the league's rule:
    the day before a Thursday game, else two days before (Friday for Sunday, Saturday for Monday)."""
    from sources import ET
    day = kickoff.astimezone(ET).date()
    return day - timedelta(days=1 if day.weekday() == 3 else 2)


def practice_line_day(updated_at: datetime | None, kickoff: datetime | None, final: bool):
    """The ET date of the practice line the current-week file holds for a team playing at `kickoff`,
    or None when it can't be told. updated_at: the file's last refresh (UTC). A refresh after the
    team's final report holds that report's line; a day before the team's first report of the week
    (three practice days up to the final one) or after its final one while the file has not ruled
    for the team (final False) is not a day we can name."""
    if updated_at is None or kickoff is None:
        return None
    from sources import ET
    et = updated_at.astimezone(ET)
    if REPORT_WINDOW_ET[0] <= et.hour < REPORT_WINDOW_ET[1]:
        return None        # refreshed while the day's reports are still coming in: lines from two days mix
    fin = final_report_day(kickoff)
    day = (et - PRACTICE_LINE_LAG).date()
    if day.weekday() == 0 and kickoff.astimezone(ET).weekday() == 3:
        return None        # a Thursday team's Monday line is usually an estimate, and the file doesn't say so
    if final:
        return fin if day >= fin else None
    return day if fin - timedelta(days=2) <= day < fin else None


def practice_note(practice: str | None, reason: str | None, final: bool, cleared: bool,
                  day=None, final_day=None, today=None) -> str | None:
    """One short line on the card for his practice line, or None. practice: nflverse's text;
    reason: its practice reason; final: the file holds his team's final report (game statuses);
    cleared: a mid-week line the chance does not read (matrix.midweek_lines, U.midweek_cleared);
    day / final_day / today: ET dates (None: not named).
      final:    "Final report: DNP Friday"
      mid-week: "DNP Thursday; final report Friday"
      cleared:  "DNP Thursday, not injury related: not counted; final report Friday"
    A full practice with no listing says nothing (as before); `reason` is named only when it is no
    injury (matrix.non_injury)."""
    word = _PRACTICE_WORD.get(AV.practice(practice))
    if word is None:
        return None
    line = word + (f" {_DAY[day.weekday()]}" if day is not None else "")
    if final:
        return f"Final report: {line}"
    if cleared:
        from matrix import non_injury
        line += (", not injury related" if non_injury(reason) else "") + ": not counted"
    if final_day is not None and (today is None or today <= final_day):
        line += f"; final report {_DAY[final_day.weekday()]}"
    return line


class PracticeLines:
    """This board's practice notes (practice_note), with the week's report, kickoffs and refresh read once."""

    def __init__(self, inp: Inputs, week_games: dict, week: int):
        import returns as RT
        from sources import ET
        self.inp, self.week, self.RT = inp, week, RT
        self.kickoffs = {t: g["kickoff"] for t, g in week_games.items() if g and g.get("kickoff")}
        self.rep = RT.Reports([r for r in inp.injuries or [] if int(r["week"]) == week])
        upd = None
        if inp.injury_source == "sleeper":     # live: the file is this week's; a replay names no day
            raw = ((inp.refreshed or {}).get(INJURY_FILE_LABEL) or {}).get("source_updated_at")
            try:
                upd = datetime.fromisoformat(raw.replace("Z", "+00:00")) if raw else None
            except ValueError:
                upd = None
        self.updated = upd
        U = inp.matrix
        self.cleared = set((getattr(U, "midweek_cleared", None) or {}).get((inp.season, week), ()))
        self.today = inp.now.astimezone(ET).date() if inp.now else None

    def note(self, rep: dict | None, gsis: str | None, status: str | None) -> str | None:
        if not rep:
            return None
        practice = rep.get("practice_status")
        lvl = AV.practice(practice)
        if lvl == "none" or (lvl == "full" and not status):
            return None
        team = rep.get("team")
        ko = self.kickoffs.get(team)
        # The file holds the final report: a game status for his team, or a team playing the same date.
        final = not self.RT.report_pending(self.rep, team, self.week, None, ko, self.kickoffs)
        cleared = bool(gsis) and gsis in self.cleared     # only while the report is pending: never final
        day = practice_line_day(self.updated, ko, final)
        return practice_note(practice, rep.get("practice_primary_injury") or rep.get("report_primary_injury"),
                             final, cleared, day, final_report_day(ko) if ko else None, self.today)


PUBLISHED_KEYS = ("exp_pts", "healthy_pts", "mean_pts", "p_play", "vol_pts", "sleeper_pts", "own_pts", "adjustments",
                  "matrix")
# Made by the model behind the projection. An entry that lacks them (recorded before they were
# frozen) gets none, rather than this build's model beside the published projection: the "Why"
# table must add up to healthy_pts, and sums must use the published model's mean.
MODEL_KEYS = ("mean_pts", "adjustments", "matrix")


def use_published(p: dict, entry: dict | None) -> bool:
    """A player whose game has kicked off shows what the board published before kickoff: the
    prediction ledger's entry (scripts/ledger.py), if it was published before his kickoff. His
    projection, chance of playing and range are replaced; the points he scores stand as scored.
    Returns whether the entry was used."""
    import ledger
    e = ledger.pregame(entry)
    if not e or e.get("exp_pts") is None:
        return False
    ranked = bool(p.get("matrix"))
    for k in PUBLISHED_KEYS:
        if k in e and (e[k] is not None or k in ("sleeper_pts", "own_pts")):
            p[k] = e[k]
        elif k in MODEL_KEYS:
            p.pop(k, None)
    if ranked and not p.get("matrix"):
        # Still ranked on the matrix's number (model._score), with no factors to show.
        p["matrix"] = {"factors": None, "intercept": None}
    elif isinstance(p.get("matrix"), dict) and p["matrix"].get("factors"):
        # an entry frozen before rank_safe (7-13 Dec 2026) may hold a rank input's value: never back on the board
        p["matrix"] = dict(p["matrix"], factors=OM.rank_safe(p["matrix"]["factors"]))
    if "sleeper_pts" not in e:
        # Not recorded (before 1 Dec 2026): Sleeper's file as served now isn't point-in-time (it
        # strips a player ruled out after the game), so no Sleeper number rather than a wrong one.
        p["sleeper_pts"] = None
    p["pregame"] = {"source": "ledger", "published_at": e.get("published_at")}
    if e.get("range"):
        p["pregame"]["range"] = p["range"] = e["range"]
    pp = e.get("p_play")
    p["flags"] = [f for f in p.get("flags") or [] if f.get("code") != "p_play"]
    if pp is not None and 0 < pp < AV.in_doubt_p(p.get("pos")):
        p["flags"].append({"code": "p_play", "level": "medium",
                           "text": f"{to_play(pp)}, as published before kickoff: "
                                   f"{healthy_words(e.get('healthy_pts'))}"})
    return True


def hurt_pending(p: dict) -> bool:
    """Hurt in the game just played and not ruled on yet: his chance this week comes from the hurt
    family (matrix.hurt_this_week, p_basis "hurt") and is above 0. His Out or Doubtful is left over
    from that game, not a ruling, so every lineup rule reads him as a player in doubt (one rule, any
    chance and any position): the lineup ranks him on his expected points like anyone else (he starts
    when nobody who fits his slot is worth more, an empty slot included), rule 5 gives him an auto-sub
    or a late swap, and he is nobody's sound sub or backup. Once the report rules (or he is inactive)
    p_basis is gone and his status counts again."""
    return p.get("p_basis") == "hurt" and (p.get("p_play") or 0) > 0


def player_in_doubt(p: dict) -> bool:
    """status.in_doubt on a board player (his listing, chance of playing and hurt_pending): the
    one rule the page's asterisk (players[].in_doubt), rule 5's auto-subs and late swaps and the
    "check news" suggestion read. A starter at 92% with no listing is in doubt everywhere."""
    return AV.in_doubt((p.get("injury") or {}).get("status"), p.get("p_play"), hurt_pending(p), p.get("pos"))


_in_doubt = player_in_doubt     # the planner's name for it (rule 5)


def _st(p: dict):
    return (p.get("injury") or {}).get("status")


def chance_recalibrated(p: dict) -> bool:
    """His chance of playing is play_calib's (the report's own number kept in p["matrix"]["p_play_report"]): only
    then does the slight-miss cut re-derived on that scale (0.70 with PLAY_CALIB_CUTS) apply; QB, K, rows the layer
    skips and non-live builds keep today's 0.10 (status.slight_doubt's `calibrated`)."""
    return isinstance(p.get("matrix"), dict) and isinstance(p["matrix"].get("p_play_report"), (int, float))


def slight_doubt(p: dict) -> bool:
    """status.slight_doubt on a board player: unlisted and under the slight-miss cut to miss (the star only)."""
    return AV.slight_doubt(_st(p), p.get("p_play"), hurt_pending(p), chance_recalibrated(p), p.get("pos"))


def sub_sound(p: dict) -> bool:
    """status.sub_sound on a board player: a sound auto-sub or late-swap backup."""
    return AV.sub_sound(_st(p), p.get("p_play"), hurt_pending(p))


def miss_gain(q: dict, sub: dict | None) -> float:
    """Rule 5's priority for the allowance (review, 5 Dec 2026: a Questionable 80% starter before an
    unlisted 93% one). With no sub: what his miss puts at stake, (1 - his chance) x his value. With a
    sub: what that sub wins back, (1 - his chance) x the sub's expected points (the spot is worth
    p x his value + (1 - p) x the sub's; without a sub, p x his value)."""
    p = q.get("p_play")
    p = 0.5 if p is None else p
    if sub is None:
        return (1 - p) * (q.get("healthy_pts") or q.get("exp_pts") or 0)
    return (1 - p) * (sub.get("exp_pts") or 0)


def _available(p: dict) -> bool:
    return not p["bye"] and not p["on_ir"] and not p.get("inactive") \
        and (not AV.expected_out(p["injury"]["status"]) or hurt_pending(p))


def player_name(pid: str, sp: dict) -> str:
    if sp.get("position") == "DEF" or pid.isalpha():
        from display import def_name
        return def_name(sp, pid)   # the nickname: "Buccaneers" (owner, 4 Dec 2026)
    return sp.get("full_name") or pid


def shared(ctx: Ctx, key, fn):
    """League-wide work (models, matrix values, league odds, ...) computed once per build and
    reused by every team's board built on the same Ctx (scripts/league_boards.py). A failure
    isn't cached: the next board tries again."""
    sh = ctx.__dict__.setdefault("_shared", {})
    if key not in sh:
        sh[key] = fn()
    return sh[key]


NEXT_CACHE_STALE = timedelta(hours=30)   # full builds run at least daily: an older copy is said on the page


def later_next_value(nv: dict, basis: str = "mean") -> float:
    """The next-week number the weeks after next are made from (later_weeks.weekly's next_v): today's next-week
    recipe's. With next week on this week's recipe (blend_live, data/next_week_switch.json) the entry carries
    today's number as later_healthy / later_mean beside the new one; otherwise it is next week's own number."""
    key, own = ("later_healthy", "healthy") if basis == "median" else ("later_mean", "mean")
    v = nv.get(key)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return nv["healthy"] if basis == "median" else nv.get("mean", nv["healthy"])


def next_week_values(inp: Inputs, wk: int, now: datetime) -> tuple[dict, list[str]]:
    """Our own model run on next week's game, {Sleeper id: values as matrix.live gives them}, and
    the board warnings that go with it. It costs about as much again as this week's pass (37 s
    on the cached data, 30 Nov 2026), and a team-news build must finish before kickoff, so:
      full build  runs it and keeps a copy in the Fetcher's cache (next_values_<season>_<week>.json)
      fast build  (FAST_BUILD=1) reads the last full build's copy: the same values, so how fast a
                  build is never changes the model (code review 30 Nov 2026, BM-5 / INF-7)
    A full build whose run fails reads the copy too. Only with no copy do next week and later
    weeks stand on this week's level (Ctx.skill_ros_live, qb_weekly), and a warning says so.
    A replay always runs it and keeps no copy (its statuses are that week's report, not today's)."""
    import matrix as M
    live = inp.injury_source == "sleeper"
    cache_dir = getattr(getattr(inp.matrix, "f", None), "cache_dir", None)
    path = Path(cache_dir) / f"next_values_{inp.season}_{wk:02d}.json" if live and cache_dir else None
    notes, why = [], "Fast build"
    if not (live and os.environ.get("FAST_BUILD") == "1"):
        try:
            vals, _ = M.live(inp.matrix, inp.season, wk + 1, inp.sleeper_players if live else None)
        except Exception as e:  # noqa: BLE001
            why = f"Next week's projections failed ({type(e).__name__}: {e})"
        else:
            if path:
                try:   # written whole, then moved into place: a fast build never reads half a file
                    tmp = path.with_suffix(".tmp")
                    tmp.write_text(json.dumps({"season": inp.season, "week": wk, "saved_at": iso(now), "values": vals},
                                              separators=(",", ":")))
                    os.replace(tmp, path)
                except Exception as e:  # noqa: BLE001
                    notes.append(f"Next week's projections not kept for the fast builds ({type(e).__name__})")
            return vals, notes
    try:
        kept = json.loads(path.read_text()) if path else None
        saved = datetime.fromisoformat(kept["saved_at"].replace("Z", "+00:00"))
        ok = (kept["season"], kept["week"]) == (inp.season, wk) and isinstance(kept["values"], dict)
    except Exception:  # noqa: BLE001  (no copy, or one we can't read)
        ok = False
    if not ok:
        return {}, [f"{why}: no full build's next-week projections to reuse, so Week {wk + 1} and later "
                    f"weeks stand on this week's level"]
    if why != "Fast build" or now - saved > NEXT_CACHE_STALE:
        notes.append(f"{why}: Week {wk + 1} projections are from the full build of {sast(saved)} SAST")
    return kept["values"], notes


def base_later_values(inp: Inputs, wk: int, now: datetime) -> tuple[dict, list[str]]:
    """own_model (the Base: matrix.live before the blend) on each week after next's own game, RB/WR/TE only:
    {week: {Sleeper id: [median, mean]}} and the board warnings. Called only with later_weeks.DERIVED_BASE on
    (reports/later_weeks_base_avg.md). Each week is a matrix.live pass on that week's game (lines estimated where
    none are posted, as model.Data.lines does for every later week), so like next_week_values:
      full build  runs weeks wk + 2 .. 17 and keeps a copy (base_later_<season>_<week>.json)
      fast build  reads the last full build's copy
      replay      nothing (a later week's inputs would hold games played after the replayed week)
    A week that fails, or no copy, leaves those weeks on today's value (later_weeks.with_base), and says so."""
    import later_weeks as LW
    import matrix as M
    live = inp.injury_source == "sleeper"
    if not live:
        return {}, []
    cache_dir = getattr(getattr(inp.matrix, "f", None), "cache_dir", None)
    path = Path(cache_dir) / f"base_later_{inp.season}_{wk:02d}.json" if cache_dir else None
    notes = []
    if os.environ.get("FAST_BUILD") != "1":
        only = {sid for sid, sp in (inp.sleeper_players or {}).items() if (sp or {}).get("position") in LW.POSITIONS}
        out, failed = {}, []
        for w in range(wk + 2, LAST_REG_WEEK + 1):
            try:
                vals, _ = M.live(inp.matrix, inp.season, w, inp.sleeper_players, only=only)
            except Exception as e:  # noqa: BLE001  (that week keeps today's later value)
                failed.append(f"{w} ({type(e).__name__})")
                continue
            out[w] = {sid: [v.get("healthy"), v.get("mean", v.get("healthy"))] for sid, v in vals.items()
                      if sid in only and isinstance(v, dict) and v.get("healthy") is not None}
        if failed:
            notes.append(f"Later weeks: no Base number for Week {', '.join(failed)}; those weeks keep today's value")
        if path and out:
            try:
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps({"season": inp.season, "week": wk, "saved_at": iso(now), "values": out},
                                          separators=(",", ":")))
                os.replace(tmp, path)
            except Exception as e:  # noqa: BLE001
                notes.append(f"Later weeks' Base numbers not kept for the fast builds ({type(e).__name__})")
        return out, notes
    try:
        kept = json.loads(path.read_text())
        ok = (kept["season"], kept["week"]) == (inp.season, wk) and isinstance(kept["values"], dict)
    except Exception:  # noqa: BLE001
        ok = False
    if not ok:
        return {}, ["Fast build: no full build's later-week Base numbers to reuse, so weeks after next keep today's value"]
    return {int(w): v for w, v in kept["values"].items()}, notes


def plays_hurt_values(res: tuple, inp: Inputs, wk: int, live: bool) -> tuple:
    """The plays-hurt discount on this week's values (scripts/plays_hurt.py; OFF: derived_r6 PLAYS_HURT, read only
    with PLAY_CALIB): a listed RB/WR/TE's number if he plays x (1 - d), live builds only (the recalibrated chance it
    pairs with is live-only), this week's and the pre-kickoff values, never next week's. Off, or on any failure,
    `res` comes back as it was."""
    try:
        import plays_hurt as PH
        if not (live and PH.is_on()):
            return res
        sp = inp.sleeper_players or {}

        def pos_of(sid):
            return (sp.get(sid) or {}).get("position")
        mv, pv = (PH.apply(v, pos_of, inp.season, wk) for v in res[:2])
        return (mv, pv) + tuple(res[2:])
    except Exception:  # noqa: BLE001  (owner first: the values stay as the blend left them)
        return res


def blend_values(ctx: Ctx, inp: Inputs, wk: int, now: datetime, locked_teams: set, warnings: list) -> None:
    """The model blend (scripts/blend_live.py; switch data/blend_switch.json, per position RB/WR/TE): each
    switched position's value if he plays, this week (before kickoff where his game is under way), next week and
    on a neutral game, put into ctx.matrix_values, pregame_values and next_values, the values every view reads.
    Once per build on the shared Ctx. Any failure leaves own_model's values and says so; with every position
    off nothing is loaded and the values are untouched."""
    if inp.matrix is None or not (ctx.matrix_values or ctx.next_values):
        return
    import blend_live as BL
    live = inp.injury_source == "sleeper"
    mv0, pv0, nv0 = ctx.matrix_values, ctx.pregame_values, ctx.next_values

    def run():
        try:
            res = BL.apply(
                inp.matrix, inp.season, wk, now, locked_teams, mv0, pv0, nv0,
                sleeper_players=inp.sleeper_players, live=live, fast=live and os.environ.get("FAST_BUILD") == "1",
                cache_dir=getattr(getattr(inp.matrix, "f", None), "cache_dir", None), schedule=inp.schedule,
                published=getattr(inp, "published", None))
        except Exception as e:  # noqa: BLE001  (owner first: never fails the board; cached, so no team re-runs it)
            on = [p for p, v in BL.load_switch().items() if v] or list(BL.POSITIONS)
            res = (mv0, pv0, nv0, [BL.fallback_line(on, "failed")], {"error": f"{type(e).__name__}: {e}",
                                                                     "fallback": on})
        return plays_hurt_values(res, inp, wk, live)
    mv, pv, nv, notes, summary = shared(ctx, ("blend", wk), run)
    ctx.matrix_values, ctx.pregame_values, ctx.next_values = mv, pv, nv
    ctx.blend_summary = summary
    warnings.extend(w for w in notes if w not in warnings)
    w = neutral_median_warning(mv)
    if w and w not in warnings:
        warnings.append(w)


NO_NEUTRAL_MEDIAN = ("Future lineups: the saved blend copy has no neutral-game median, so RB/WR/TE weeks after next "
                     "hold next week's number until a full build.")


def neutral_median_warning(values: dict | None) -> str | None:
    """The plain warning (inp.warnings, shown in How this works) when the blend served a neutral game's mean but no
    median beside it: a fast build reading a blend copy saved before the median was kept. Its later weeks on This
    week's basis then hold next week's median flat (later_weeks.later_value with no neutral; week_value.card_weeks),
    which the page would otherwise not say. Own_model's entries carry both or neither."""
    for e in (values or {}).values():
        if (isinstance(e, dict) and e.get("recipe") and e.get("neutral") is not None
                and "neutral_med" in e and e["neutral_med"] is None):
            return NO_NEUTRAL_MEDIAN
    return None


def _shows_healthy(p: dict) -> bool:
    """A row in doubt shows his healthy number (index.html shownPts reads players[].in_doubt)."""
    return player_in_doubt(p)


def hurt_pending_gsis(ctx: Ctx, inp: Inputs) -> dict:
    """{gsis: his chance} for players hurt_pending holds for on this build's values (p_basis "hurt", chance
    above 0): model.out_now_from_statuses reads them by that chance (their Out is left over from the game)."""
    idm = getattr(getattr(inp, "matrix", None), "id_map", None) or getattr(inp, "id_map", None) or {}
    return {idm[pid]: v["p_play"] for pid, v in (getattr(ctx, "matrix_values", None) or {}).items()
            if isinstance(v, dict) and hurt_pending(v) and idm.get(pid)}


def _raw_values(ctx: Ctx, key) -> dict:
    """matrix.live's values for a shared key (("live", wk) or ("next", wk)), before the model blend:
    the pass the with/without what-ifs come from, so the mix moves the row in own_model's units."""
    got = ctx.__dict__.get("_shared", {}).get(key)
    return got[0] if isinstance(got, tuple) and got and isinstance(got[0], dict) else {}


def _ww_on(ctx: Ctx, inp: Inputs, values) -> bool:
    import with_without as WW
    return WW.MIX and inp.matrix is not None and inp.injury_source == "sleeper" and bool(values)


def _mix_pos(inp: Inputs, pid: str) -> bool:
    """A row the mix moves (with_without.MIX_POS: RB/WR/TE, the tested rows); a QB keeps today's number."""
    import with_without as WW
    return (inp.sleeper_players.get(pid) or {}).get("position") in WW.MIX_POS


def with_without_raw(ctx: Ctx, inp: Inputs, wk: int, locked_teams: set) -> dict:
    """{Sleeper id: with_without entries} this week, once per build on the shared Ctx (with_without.compute:
    matrix.live with the teammate forced Out and forced in). The doubts read the served values (after the
    model blend, before the mix): his chance is his p_play after matrix.hurt_this_week."""
    import matrix as M
    import with_without as WW
    mv = ctx.matrix_values
    return shared(ctx, ("with_without", wk), lambda: WW.compute(
        lambda force, only: M.live(inp.matrix, inp.season, wk, inp.sleeper_players, only=only, force=force)[0],
        ctx.cur, inp.sleeper_players, mv, inp.matrix.id_map, wk, frozenset(locked_teams)))


def teammate_doubt_mix(ctx: Ctx, inp: Inputs, wk: int, locked_teams: set, warnings: list) -> None:
    """A key teammate in doubt (BACKLOG plan row 4, reports/research_teammate_doubt.md): this week's value
    of everyone on his team is the chance-weighted mix of "he sits" and "he plays" (with_without.mix, p =
    the teammate's served p_play). Replaces ctx.matrix_values once, right after the model blend and before
    anything reads it (row, lineup, auto-subs, matchup and league odds, waivers, trades). Shared by every
    board on the Ctx, so it is mixed once. Live only; locked teams are not in the doubts (their players
    keep pregame_values); a failure keeps the values and says so."""
    import with_without as WW
    if not _ww_on(ctx, inp, ctx.matrix_values):
        return
    try:
        raw = with_without_raw(ctx, inp, wk, locked_teams)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Teammates in doubt not priced this week ({type(e).__name__}: {e})")
        return
    if not raw:
        return
    mv, base = ctx.matrix_values, _raw_values(ctx, ("live", wk))

    def chance(e):
        return (mv.get(e["teammate_id"]) or {}).get("p_play")

    ctx.matrix_values = shared(ctx, ("ww_mix", wk), lambda: {
        pid: (WW.mix(v, raw[pid], chance, base.get(pid)) if pid in raw and _mix_pos(inp, pid) else v)
        for pid, v in mv.items()})


NEXT_WW_FILE = "next_ww_{season}_{week:02d}.json"   # next week's what-ifs, kept beside next_values_*


def next_week_doubts(inp: Inputs, wk: int, now: datetime, by_team: dict) -> tuple[dict, list[str]]:
    """Next week's with/without entries for this week's teammates in doubt (with_without.compute on
    week + 1, by_team from this week), and warnings. Kept like next_week_values: a full build runs and
    writes them to the Fetcher's cache; a fast team-news build (FAST_BUILD=1) reads the last full build's
    copy and mixes on read (next_doubt_mix), so the cache never holds a mixed number and how fast a build
    is never changes the model. No copy: next week is left unmixed and a warning says so."""
    import matrix as M
    import with_without as WW
    cache_dir = getattr(getattr(inp.matrix, "f", None), "cache_dir", None)
    path = Path(cache_dir) / NEXT_WW_FILE.format(season=inp.season, week=wk) if cache_dir else None
    if os.environ.get("FAST_BUILD") != "1":
        ent = WW.compute(
            lambda force, only: M.live(inp.matrix, inp.season, wk + 1, inp.sleeper_players, only=only, force=force)[0],
            None, inp.sleeper_players, {}, inp.matrix.id_map, wk + 1, by_team=by_team)
        notes = []
        if path:
            try:
                tmp = path.with_suffix(".tmp")
                keep = ("p_play",) + WW.MIX_FIELDS     # all the mix reads
                small = {pid: [{**{k: e[k] for k in ("teammate_id", "teammate", "chance")},
                                **{st: {f: e[st].get(f) for f in keep} for st in ("sits", "plays")}} for e in es]
                         for pid, es in ent.items()}
                tmp.write_text(json.dumps({"season": inp.season, "week": wk, "saved_at": iso(now), "entries": small},
                                          separators=(",", ":")))
                os.replace(tmp, path)
            except Exception as e:  # noqa: BLE001
                notes.append(f"Next week's teammate-in-doubt numbers not kept for the fast builds ({type(e).__name__})")
        return ent, notes
    try:
        kept = json.loads(path.read_text()) if path else None
        ok = (kept["season"], kept["week"]) == (inp.season, wk) and isinstance(kept["entries"], dict)
    except Exception:  # noqa: BLE001
        ok = False
    if not ok:
        return {}, [f"Fast build: no full build's Week {wk + 1} numbers for teammates in doubt, so they are not priced there"]
    return kept["entries"], []


def next_doubt_mix(ctx: Ctx, inp: Inputs, wk: int, now: datetime, ret, warnings: list) -> None:
    """Future lineups' next week (ctx.next_values) with the same mix (with_without.mix), p = the teammate's
    chance of being back by that week (ros.p_back from waivers.ros_priced, the weeks his card reads; no
    p_back and not expected out: 1). An Out or Doubtful teammate with no curve keeps today's reading.
    Weeks after next are unchanged (later_weeks: a neutral game). Once per build on the shared Ctx."""
    import waivers
    import with_without as WW
    from weekkeys import wk_get
    import with_without as WW
    if not WW.MIX_NEXT or not _ww_on(ctx, inp, ctx.next_values) or ret is None:
        return
    raw = ctx.__dict__.get("_shared", {}).get(("with_without", wk))
    if not raw:
        return
    by_team = {}
    for pid, ents in raw.items():
        for e in ents:
            sp = inp.sleeper_players.get(pid) or {}
            by_team.setdefault(nflverse_team(sp.get("team")), {})[e["teammate_id"]] = e
    if not by_team:
        return
    mates = {}      # {team: [mate as doubts() gives it]} in the order this week used
    for team, ms in by_team.items():
        idm = inp.matrix.id_map
        mates[team] = [{"pid": m, "gsis": idm.get(m), "name": e["teammate"], "chance": e["chance"]}
                       for m, e in ms.items() if idm.get(m)]
    try:
        ent, notes = shared(ctx, ("next_ww", wk), lambda: next_week_doubts(inp, wk, now, mates))
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Teammates in doubt not priced for Week {wk + 1} ({type(e).__name__}: {e})")
        return
    warnings.extend(n for n in notes if n not in warnings)
    if not ent:
        return
    nv, base = ctx.next_values, _raw_values(ctx, ("next", wk))

    def p_back(mate):
        sp = inp.sleeper_players.get(mate) or {}
        try:
            r = waivers.ros_priced(ctx, inp, mate, sp, ret)
        except Exception:  # noqa: BLE001
            return None
        pb = wk_get((r or {}).get("p_back"), wk + 1)
        if pb is not None:
            return pb
        return None if AV.expected_out(sp.get("injury_status")) else 1.0

    def run():
        chances = {m: p_back(m) for es in ent.values() for m in {e["teammate_id"] for e in es}}
        return {pid: (WW.mix(v, ent[pid], lambda e: chances.get(e["teammate_id"]), base.get(pid))
                      if pid in ent and _mix_pos(inp, pid) else v) for pid, v in nv.items()}
    ctx.next_values = shared(ctx, ("next_ww_mix", wk), run)


def with_without_rows(ctx: Ctx, inp: Inputs, wk: int, players: list[dict], locked_teams: set, warnings: list) -> None:
    """The card's line (scripts/with_without.py): a player whose key teammate is in doubt gets his
    this-week number if that teammate sits and if he plays (players[].with_without), in the unit his
    row shows. The row's own number is their chance-weighted mix (teammate_doubt_mix); the entries are
    the ones the mix used (shared on the Ctx)."""
    if inp.matrix is None or inp.injury_source != "sleeper" or not ctx.matrix_values:
        return
    import blend_live as BL
    import with_without as WW
    try:
        raw = with_without_raw(ctx, inp, wk, locked_teams)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"With/without lines unavailable ({type(e).__name__}: {e})")
        return
    for p in players:
        if p["id"] not in raw or p["team"] in locked_teams or p.get("bye") or "healthy_pts" not in p:
            continue
        healthy = _shows_healthy(p)
        d = BL.shift(ctx.matrix_values.get(p["id"]))   # own_model's what-ifs moved to the blend's number (0 off)
        rows = WW.rows_for(raw[p["id"]], lambda v: BL.shifted(v, d, healthy))
        if rows:
            p["with_without"] = rows


def private_asset_paths() -> list[Path]:
    """The private asset files (scripts/assets.py MANIFEST) this build reads, at the path each reader reads them
    from (read at call time, so a reader's constant is the one checked). The blend exports (data/models) are not
    here: blend_live's own fallback line names them ("wasn't fetched from the private assets"). A file read only
    behind a switch (sim_params_tuned, range_spread, line_estimate_params, play_calib, play_calib_qbk, plays_hurt,
    next_week_band) counts only while that switch is on."""
    import blend_live
    import ecr_hist
    import keepers
    import play_calib
    import plays_hurt
    import qb_quality
    import returns
    import script_adj
    import sim
    out = [sim.PARAMS_PATH, sim.RANGE_PATH, returns.PARAMS_PATH, keepers.PARAMS_PATH, keepers.CARRY_PARAMS_PATH,
           qb_quality.UPGRADE_PARAMS, script_adj.TABLE, ecr_hist.TRAINING]
    gated = [(sim.tune_on, sim.TUNED_PATH), (sim.range_spread_on, sim.RANGE_SPREAD_PATH),
             (lambda: any(LE.load_switch().values()), LE.PARAMS), (play_calib.is_on, play_calib.PARAMS_PATH),
             (play_calib.qbk_on, play_calib.QBK_PARAMS_PATH), (plays_hurt.is_on, plays_hurt.PARAMS_PATH),
             (lambda: any(blend_live.load_next_switch().values()), blend_live.NEXT_BAND)]
    for on, path in gated:      # read only while its switch is on: off, a missing file changes nothing (no line)
        try:
            if on():
                out.append(path)
        except Exception:  # noqa: BLE001  (a switch that can't be read: the reader's own rule; no asset line)
            pass
    return [Path(p) for p in out]


def private_asset_warnings() -> list[str]:
    """One line per private asset file this build reads that isn't there ('<file> missing: private assets not
    fetched (scripts/assets.py fetch)'). Each reader already serves its own default when its file is absent
    (an empty table, the report's chance, no ranks): nothing here changes a number. Never a public copy."""
    import assets
    return list(dict.fromkeys(assets.missing_reason(p) for p in private_asset_paths() if not p.is_file()))


def build_board(inp: Inputs, ctx: Ctx | None = None) -> dict:
    import kdef
    import waivers

    ctx = ctx or Ctx(inp)
    d = ctx.cur
    wk = inp.week
    slots = LU.starting_slots(inp.league["roster_positions"])
    # One list for this board: sections called below (waivers, trades ...) append to inp.warnings, and a
    # private copy here lost every one of them (code review 30 Nov 2026). Each team has its own Inputs
    # and its own list (league_boards.team_inputs), so nothing leaks between boards.
    warnings = inp.warnings = list(inp.warnings)
    fs_warning = fit_seasons().get("warning")   # data/fit_seasons.json unreadable: today's weights, said
    if fs_warning and fs_warning not in warnings:
        warnings.append(fs_warning)
    # Private assets not fetched (scripts/assets.py): one line per missing file, once per board.
    warnings.extend(w for w in private_asset_warnings() if w not in warnings)
    # ---- decision matrix: every free signal, weighted by what has worked -------
    ctx.matrix_values = {}
    # Games already kicked off (point-in-time or nothing): their players keep the projection, chance
    # of playing and range known before kickoff. Sleeper's statuses now can carry what happened in
    # the game (Strange, Week 12 of 2026: hurt in the game, ruled out, shown as 0 projected).
    now_ = inp.now or datetime.now(timezone.utc)
    locked_teams = {t for (t, w), g in d.games.items() if w == wk and g["kickoff"] <= now_}
    ctx.pregame_values = {}
    if inp.matrix is not None and inp.injury_source == "sleeper" and locked_teams:
        import matrix as M
        try:   # before live(): the QB context keeps the most serious status it has seen
            ctx.pregame_values = shared(ctx, ("pregame", wk), lambda: M.live_pregame(
                inp.matrix, inp.season, wk, inp.sleeper_players, locked_teams))
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Pre-kickoff projections for games under way unavailable ({type(e).__name__}: {e})")
    if inp.matrix is not None:
        import matrix as M
        try:
            # Sleeper's statuses are today's: only a live board may use them. A replay
            # of a past week reads that week's nflverse report (point-in-time).
            ctx.matrix_values, msum = shared(ctx, ("live", wk), lambda: M.live(
                inp.matrix, inp.season, wk, inp.sleeper_players if inp.injury_source == "sleeper" else None))
            ctx.matrix_summary = msum
            # a median-fit position served by the mean fit + shift on this build (own_model.FIT_FALLBACK)
            warnings.extend(w for w in (msum.get("own_fit_warnings") or []) if w not in warnings)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Decision matrix unavailable ({type(e).__name__}: {e}); using the volume model alone")
    if getattr(d, "out_now", None) is None:   # rule 3: teammates out this week (before any profile)
        try:   # after the matrix pass: a player hurt in the game just played is not out (hurt_pending)
            d.out_now = out_now_from_statuses(inp, d, hurt_pending_gsis(ctx, inp))
        except Exception:  # noqa: BLE001  (no statuses: the old rule)
            d.out_now = None
    if HS.any_on() and getattr(inp, "injury_source", None) == "sleeper":   # listed now, live: Sleeper's statuses too
        idm = getattr(inp, "id_map", None) or getattr(d, "id_map", None) or {}
        d.listed_now = set(d.listed_now) | {idm.get(sid) or sp.get("gsis_id") for sid, sp in (inp.sleeper_players or {}).items()
                                            if HS.hurt_line(sp.get("injury_status"), None)}
    try:
        km, dm = shared(ctx, "kdef", lambda: (kdef.KickerModel(ctx), kdef.DefenseModel(ctx)))
    except Exception as e:  # noqa: BLE001 - one section must not take the board down
        km = dm = None
        warnings.append(f"Kicker and defense projections unavailable: {type(e).__name__}: {e}")

    week_games = [g for (t, w), g in d.games.items() if w == wk]
    first_lock = min(g["kickoff"] for g in week_games) if week_games else None

    current_slot = {}
    for i, pid in enumerate(inp.starters):
        if pid and pid != "0" and i < len(slots):
            current_slot[pid] = slots[i]

    players = []
    role_cache = {}
    report_rows = {}     # {pid: (his nflverse report row, gsis)}: the practice note (PracticeLines)
    for pid in inp.roster_players:
        sp = inp.sleeper_players.get(pid, {})
        pos = sp.get("position") or ("DEF" if pid.isalpha() else "?")
        name = player_name(pid, sp)
        team = nflverse_team(sp.get("team") or (pid if pos == "DEF" else None))
        prof = ctx.profile(pid, sp) if pos in SKILL + ("QB",) else None
        gsis = prof["gsis"] if prof else None
        g = d.games.get((team, wk))
        spread, total, proxy = d.lines(team, wk) if g else (None, None, False)
        rep_row = _report_row(inp, sp, gsis)
        report_rows[pid] = (rep_row, gsis)
        p = {
            "id": pid, "name": name, "pos": pos, "team": team,
            "slot": current_slot.get(pid, "IR" if pid in inp.reserve else "BN"),
            "on_ir": pid in inp.reserve, "bye": g is None,
            "opp": g["opp"] if g else None, "home": g["home"] if g else None,
            "game_id": g["game_id"] if g else None,
            "kickoff_utc": iso(g["kickoff"]) if g else None,
            "kickoff_sast": sast(g["kickoff"]) if g else None,
            "weekday_et": g["weekday_et"] if g else None,
            "spread": spread, "total": total,
            "implied": (round(total / 2 + spread / 2, 1) if g and total is not None and spread is not None else None),
            "injury": _status(inp, sp, gsis, rep_row),
            "news_url": "https://news.google.com/search?q=" + quote_plus(f"{name} {team or ''} NFL"),
            "flags": [], "exp_targets": None, "exp_carries": None, "exp_pts": None,
            "share_l4": None, "weighted_share": None, "recent_pts": None, "ros": None,
            "_ko": g["kickoff"] if g else None,
            "_conf": g.get("confirmed") if g else None,
        }
        if g is None:
            p["flags"].append({"code": "bye", "level": "high", "text": f"Bye in Week {wk}"})

        if prof:
            r = prof["role"]
            role_cache[pid] = r
            p["share_l4"] = round(r["share_l4"], 3)
            p["weighted_share"] = round(r["share"], 3)
            p["window_weeks"] = [x["week"] if x["season"] == inp.season else f"{x['season']} W{x['week']}"
                                 for x in r["window"]]
            p["window_weights"] = [round(w, 3) for w in r["weights"]]
            p["excluded_games"] = r["excluded"]
            p["recent_pts"] = prof["recent_pts"]
            recent = r["games"][:4]
            if not prof["matched"]:
                # Never bench someone just because his name didn't match the stats.
                p["flags"].append({"code": "unmatched", "level": "medium",
                                   "text": "Couldn't match him to nflverse stats: no projection, so check him by hand"})
            elif recent and not any(x["played"] for x in recent):
                last = next((x["week"] for x in r["games"] if x["played"]), None)
                p["inactive"] = True
                p["flags"].append({"code": "inactive", "level": "high",
                                   "text": f"Hasn't played since Week {last}" if last else "No games this season"})
            if r["used_prev_season"]:
                p["flags"].append({"code": "prev_season", "level": "info",
                                   "text": "Fewer than four healthy games this season: last season's games fill the window at half weight"})
            # Rule 3's half-weight games (r["excluded"]) are not flagged: they count at NOISE_WEIGHT, not left out
            # (owner, 4 Dec 2026). The data stays on r for the share code.
            if pos in SKILL:
                x = ctx.skill_week(prof, wk) if g else None
                if x:
                    p.update({
                        "exp_targets": round(x["exp_targets"], 1), "exp_carries": round(x["exp_carries"], 1),
                        "exp_pts": round(x["exp_pts"], 1), "matchup": round(x.get("matchup", 1.0), 2),
                        "team_pass_att": round(x["team_pass_att"], 1) if x.get("team_pass_att") else None,
                        "team_pass_att_recent": round(x["team_pass_att_recent"], 1) if x.get("team_pass_att_recent") else None,
                    })
                p["ros"] = ctx.skill_ros(prof, wk)
        elif pos == "K" and team and km:
            x = km.project(pid, sp, team, wk)
            p["exp_pts"] = x and round(x, 1)
            p["ros"] = km.ros(pid, sp, team, wk)
        elif pos == "DEF" and team and dm:
            x = dm.project(team, wk)
            p["exp_pts"] = x and round(x, 1)
            p["ros"] = dm.ros(team, wk)
        players.append(p)

    # Next week from our own model run on that week's game (its lines are out a week ahead): the
    # future view's next week and the anchor for later weeks. A fast team-news build reads the last
    # full build's copy instead of running it (next_week_values), so the model is the same either way.
    ctx.next_values = {}
    if inp.matrix is not None and wk < LAST_REG_WEEK:
        ctx.next_values, notes = shared(ctx, ("next", wk), lambda: next_week_values(inp, wk, now_))
        warnings.extend(notes)
    ctx.base_later_values = {}      # later_weeks.DERIVED_BASE (OFF: nothing runs): own_model on each later week's game
    import later_weeks as _LW
    if _LW.DERIVED_BASE and inp.matrix is not None and wk + 1 < LAST_REG_WEEK:
        ctx.base_later_values, notes = shared(ctx, ("base_later", wk), lambda: base_later_values(inp, wk, now_))
        warnings.extend(n for n in notes if n not in warnings)
    # later_weeks.DERIVED_BASE_CHEAP (OFF) or DERIVED_R1_FLAT (ON, RB and WR, mean and median bases; later_weeks.base_own_wanted: True):
    # own_model's values before the blend replaces them, the two passes every build already made (this week's with its
    # neutral game, and next week's). No extra pass.
    ctx.base_raw_values = ({"live": _raw_values(ctx, ("live", wk)), "next": _raw_values(ctx, ("next", wk))}
                           if _LW.base_own_wanted() and inp.matrix is not None else {})
    blend_values(ctx, inp, wk, now_, locked_teams, warnings)
    teammate_doubt_mix(ctx, inp, wk, locked_teams, warnings)   # the row's number: once, on the shared Ctx
    ctx.locked_teams = locked_teams   # Ctx.live_values: this week's entry is the pre-kickoff value
    # Return timelines (scripts/returns.py), league-wide, made once for every board on this Ctx
    # (after locked_teams: who has played this week's game reads them).
    try:
        ret = waivers.shared_returns(ctx, inp)
    except Exception as e:  # noqa: BLE001
        ret = None
        warnings.append(f"Return timelines unavailable ({type(e).__name__}: {e})")
    next_doubt_mix(ctx, inp, wk, now_, ret, warnings)   # next week's rows, by the mate's ros.p_back
    absence_flags = {}
    import start_sit as SS
    import week_value as WV
    report_idx = SS.report_index(inp)
    for p in players:
        m_now = ctx.matrix_values.get(p["id"])
        # This week's numbers: before kickoff for a game under way or over; later weeks use what we know now.
        pre = ctx.pregame_values.get(p["id"]) if p["team"] in locked_teams else None
        m = pre or m_now
        # Rest of season: the one function every roster, free agent and trade target goes through
        # (Ctx.ros_live), priced once for an absence (waivers.ros_priced / price_card: returns.py's
        # curve, else the curve by status, any position), so his card, Future lineups, Coming
        # weeks, bids, drops and trades read the same weeks. Before the bye `continue`: a QB, K or
        # DEF on his bye has later weeks too.
        if p["ros"] or (p["pos"] == "QB" and inp.matrix is not None):
            sp_ = inp.sleeper_players.get(p["id"], {})
            try:
                r = waivers.ros_priced(ctx, inp, p["id"], sp_, ret)
                if r is None and p["ros"]:
                    # No weeks from Ctx.ros_live: the card's own fallback weeks, under the same rule
                    # and the same status (injury_of), as trades.ros_weekly would price them.
                    r = waivers.priced_ros(ctx, ret, p["id"], sp_, p["ros"], wk, *waivers.injury_of(ctx, inp, sp_))
                if r:
                    p["ros"] = {**r, "weekly": dict(r["weekly"])}
            except Exception as e:  # noqa: BLE001
                warnings.append(f"Later weeks unavailable for {p['name']} ({type(e).__name__})")
            flag = waivers.card_flag(p["ros"])
            if flag:
                absence_flags[p["id"]] = flag     # after the injury flag (rule 4, below)
        # Each later week on This week's basis (owner, 14 Dec 2026): median x chance, the number Start/Sit shows
        # for the same player and week (week_value.card_weeks). Future lineups shows and picks on it; sums
        # (ros.weekly, each week's total) keep the mean. Before the bye `continue`, as ros.
        if p.get("team"):
            try:
                sp_ = inp.sleeper_players.get(p["id"], {})
                st_ = SS.listing(inp, p["id"], sp_, nflverse_team(sp_.get("team") or p["team"]), report_idx)[0]
                shown = WV.card_weeks(ctx, p["id"], sp_, wk, p.get("ros"), st_)
                if shown:
                    p["weeks_shown"] = shown
            except Exception as e:  # noqa: BLE001  (Future lineups then reads the card's own weeks)
                warnings.append(f"Later weeks' numbers unavailable for {p['name']} ({type(e).__name__})")
        if not m or p["bye"]:
            continue
        p["vol_pts"] = p["exp_pts"]
        p["healthy_pts"] = round(m["healthy"], 1)
        p["mean_pts"] = round(m.get("mean", m["healthy"]), 1)   # for sums: team totals, ranges
        p["p_play"] = m["p_play"]
        if m.get("p_basis"):
            p["p_basis"] = m["p_basis"]      # where the chance comes from ("hurt": hurt_pending)
        # Rule 4: before inactives, rank on value x chance of playing.
        p["exp_pts"] = round(m["value"], 1)
        # the factor table without any rank input's value or rank label (own_model.rank_safe); the
        # adjustments below read the full table in process
        p["matrix"] = {"factors": OM.rank_safe(m["factors"]), "intercept": m["intercept"], "base": m["base"]}
        if m.get("fit"):
            p["matrix"]["fit"] = m["fit"]    # how our number was fitted (own_model.fit_label), for the ledger
        for k in ("p_play_report", "plays_hurt", "p_play_served", "bench"):
            # the report's chance before play_calib recalibrated it (chance_recalibrated reads it) and the plays-hurt
            # discount d: the ledger's, inside matrix so display.public_board strips them with it; "bench": the
            # matrix design's number where our own model serves the position (the season guard's 'off', ledger)
            if isinstance(m.get(k), (int, float)):
                p["matrix"][k] = m[k]
        if m.get("recipe"):
            p["matrix"]["recipe"] = m["recipe"]   # the model blend's recipe (blend_live), for the ledger
            if m.get("lean") is not None:         # its line lean's weight and the median before it (ledger)
                p["matrix"]["lean"], p["matrix"]["median_raw"] = m["lean"], m.get("median_raw")
            if m.get("trig") is not None:         # triggered recency's factor on the leaned number (ledger)
                p["matrix"]["trig"] = m["trig"]
            if m.get("hi_line"):                  # the high-line lift after the lean (blend_model.HI_LINE_POS)
                p["matrix"]["hi_line"] = m["hi_line"]
        p["sleeper_pts"] = None if m.get("sleeper") is None else round(m["sleeper"], 1)
        p["own_pts"] = None if m.get("own") is None else round(m["own"], 1)
        p["adjustments"] = adjustments(m["factors"], m["healthy"], m)
        if 0 < m["p_play"] < AV.in_doubt_p(p["pos"]):
            # QBs: the chance he takes a snap from starter certainty (scripts/qb_avail.py), so a
            # healthy backup reads low too; others: status x final practice.
            # A chance from the hurt family says so: his status is left over from the game.
            basis = ("players hurt in their last game, 2020+" if m.get("p_basis") == "hurt"
                     else "depth chart, status and practice, 2020+" if p["pos"] == "QB"
                     else "status and practice, 2020+ reports")
            p["flags"].append({"code": "p_play", "level": "medium",
                               "text": f"{to_play(m['p_play'])} ({basis}): {healthy_words(p['healthy_pts'])}"})
        if p["team"] in locked_teams:
            # recomputed: the pre-game report and Sleeper's pre-kickoff line; "now": that failed,
            # so today's statuses (a warning says so)
            p["pregame"] = {"source": "recomputed" if (pre or inp.injury_source != "sleeper") else "now"}
    with_without_rows(ctx, inp, wk, players, locked_teams, warnings)
    # A QB our model has no value for while it values others ranks under them (_score): say so.
    for p in players:
        if (p["pos"] == "QB" and ctx.matrix_values and not p.get("matrix") and _available(p)
                and p["team"] not in locked_teams and not any(f["code"] == "unmatched" for f in p["flags"])):
            p["flags"].append({"code": "no_projection", "level": "medium",
                               "text": "No projection from our model this week: check him by hand"})
    # The ledger's number, where it holds one published before his kickoff, is what we showed.
    for p in players:
        if p["team"] in locked_teams:
            use_published(p, inp.published.get(p["id"]))

    # QB context (scripts/qb_context.py): display only. Tested 2020-2026, no QB
    # factor beat the matrix by 2 SE out of sample (reports/qb_context.md).
    qc = {}
    if inp.matrix is not None:
        try:
            import qb_context

            def _qc():
                if inp.injury_source == "sleeper":   # live: Sleeper's QB statuses now (no-op if the matrix applied them)
                    qb_context.apply_live(inp.matrix, inp.season, wk, inp.sleeper_players)
                return qb_context.qb_context(inp.matrix, inp.season, wk)
            qc = shared(ctx, "qb_context", _qc)
            for p in players:
                q = qc.get(p["team"] or "")
                if q and p["pos"] in SKILL + ("QB",):
                    p["qb"] = {"starter": q.get("starter"), "new_qb": bool(q.get("new_qb")),
                               "starts": q.get("starts_last6"),
                               "quality": round(q.get("qb_quality") or 1.0, 2), "source": q.get("source")}
        except Exception as e:  # noqa: BLE001
            warnings.append(f"QB context unavailable ({type(e).__name__})")
        # How good his QB is and what that's worth to him (scripts/qb_quality.py):
        # display only. Real and large (top-5 vs bottom-5 QB ~ +2.7 PPR a game for a
        # 25%-share WR), but it didn't improve projections 2021-26 because recent
        # numbers and Sleeper already carry it (reports/qb_quality.md). A challenger.
        try:
            import qb_quality
            for p in players:
                if p["pos"] not in SKILL or p["bye"] or not p.get("team") or p["id"] not in role_cache:
                    continue
                prof = ctx.profile(p["id"], inp.sleeper_players.get(p["id"], {}))
                if not prof:
                    continue
                r = role_cache[p["id"]]
                qq = qb_quality.receiver_qb(inp.matrix, inp.season, wk, p["team"], p.get("exp_targets"), prof.get("ppt"),
                                            window=[(g["season"], g["week"], g["team"]) for g in r["window"]],
                                            share=r.get("share"))
                if qq:
                    p["qb"] = {**(p.get("qb") or {}), **qq}
        except Exception as e:  # noqa: BLE001
            warnings.append(f"QB quality unavailable ({type(e).__name__})")

    # QB vs the defense he faces (scripts/def_absences.py): display only. Defensive
    # absences, sack interaction and script-dependent rushing were tested and none
    # beat the bar on 2025 (reports/qb_defense.md).
    if inp.matrix is not None:
        try:
            import def_absences
            inp.matrix.sleeper_players = inp.sleeper_players
            for p in players:
                if p["pos"] != "QB" or p["bye"] or not p.get("team"):
                    continue
                gsis = ctx.cur.gsis_for(inp.sleeper_players.get(p["id"], {}))
                blk = def_absences.qb_matchup(inp.matrix, inp.season, wk, gsis, p["team"]) if gsis else None
                if blk:
                    blk["sleeper_pts"] = p.get("sleeper_pts")
                    p["qb_matchup"] = blk
        except Exception as e:  # noqa: BLE001
            warnings.append(f"QB matchup unavailable ({type(e).__name__})")
        # Defense built from its components (scripts/def_components.py): expected sacks,
        # INTs, fumbles, TDs and the points-allowed tier, with the opposing QB's sack and INT
        # rates and line starters out. Display only: it doesn't beat our DEF model by the
        # bar over 2021-26 (reports/def_components.md).
        try:
            import def_components
            defs = [p for p in players if p["pos"] == "DEF" and not p["bye"] and p.get("team")]
            cards = def_components.board_cards(inp.matrix, inp.season, wk, [p["team"] for p in defs],
                                               inp.sleeper_players)
            for p in defs:
                if cards.get(p["team"]):
                    p["def_card"] = cards[p["team"]]
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Defense components unavailable ({type(e).__name__})")

    # Team situation (scripts/team_state.py): display only. 232 tests 2020-2026,
    # none earned weight (reports/team_state.md); late-season effects are challengers.
    if inp.matrix is not None:
        try:
            import team_state
            ts = shared(ctx, "team_state", lambda: team_state.team_state(inp.matrix, inp.season, wk))
            ctx.team_state = ts
            for p in players:
                t = ts.get(p["team"] or "")
                if t:
                    p["team_state"] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in t.items()
                                       if k in ("playoff_prob", "division_prob", "eliminated", "clinched",
                                                "seed_locked", "draft_slot_proj", "tank_signal", "form", "bother")}
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Team situation unavailable ({type(e).__name__})")

    # ---- rule 2: depth on a big favourite -----------------------------------
    for p in players:
        if p["pos"] not in ("WR", "TE") or not volume_risk_spread(p["spread"]):
            continue
        rank, ahead = _depth_rank(inp, ctx, p, role_cache)
        p["depth_rank"] = rank
        limit = 3 if p["pos"] == "WR" else 2
        if rank >= limit:
            label = {3: "third", 4: "fourth", 5: "fifth"}.get(rank, f"#{rank}") if p["pos"] == "WR" \
                else {2: "second", 3: "third"}.get(rank, f"#{rank}")
            p["flags"].append({
                "code": "volume_risk", "level": "high",
                "text": (f"Volume risk: {label} {p['pos']} (behind {', '.join(ahead)}) on a "
                         f"{p['spread']:g}-point favourite; favourites throw less once ahead"),
            })

    # ---- rule 4: injuries ---------------------------------------------------
    # Which day's practice line the card shows, and whether the chance reads it (owner, 5 Dec 2026).
    try:
        plines = PracticeLines(inp, {t: g for (t, w), g in d.games.items() if w == wk}, wk)
        for p in players:
            rep_row, gsis_p = report_rows.get(p["id"], (None, None))
            note = plines.note(rep_row, gsis_p, p["injury"]["status"])
            if note:
                p["injury"]["practice_note"] = note
    except Exception as e:  # noqa: BLE001 - a display line must not take the board down
        warnings.append(f"Practice-line days unavailable ({type(e).__name__})")
    for p in players:
        st = p["injury"]["status"]
        if st:
            # Hurt in his last game, not ruled on yet: "Listed Out", in the in-doubt colour (as his chip).
            lvl = "high" if AV.expected_out(st) and not hurt_pending(p) else "medium"
            txt = injury_words(p)
            if p["injury"].get("practice_note"):
                txt += f"; {p['injury']['practice_note']}"
            elif p["injury"]["practice"]:
                txt += f"; practice: {p['injury']['practice']}"
            if AV.is_questionable(st):     # the table's word, or a listing nobody has named: in doubt
                txt += ". Ranked on his healthy role; check inactives 90 min before kickoff"
            p["flags"].append({"code": "injury", "level": lvl, "text": txt})
        # No re-aggravation flag (owner, 4 Dec 2026: "remove re-aggravation note from player lineup").
        if p["id"] in absence_flags:      # the rule that priced his later weeks (waivers.card_flag)
            p["flags"].append(absence_flags[p["id"]])

    # ---- games already played: lock, show what they scored ----------------------
    # A player whose game has kicked off is locked in Sleeper: he stays where I set him,
    # and his points (live, then final) come from Sleeper's matchup for my roster. His projection,
    # chance of playing and range stay as before kickoff (locked_teams, above).
    mine_m = next((m for m in (inp.matchups or []) if m.get("roster_id") == inp.roster_id), {}) or {}
    live_pts = mine_m.get("players_points") or {}
    lock_played(players, live_pts, now_)
    # ---- lineup ---------------------------------------------------------------
    by_id = {p["id"]: p for p in players}
    locked_ids = {p["id"] for p in players if p.get("locked")}
    fixed = {i: pid for i, pid in enumerate(inp.starters or []) if i < len(slots) and pid in locked_ids}
    exclude = {pid for pid in locked_ids if pid not in set(fixed.values())}   # locked on my bench: stays there
    # Rule 5: late swaps are planned within the locks above; adopted ones shape the lineup.
    # With Sleeper's auto-subs (league settings "max_subs") a starter in doubt gets one instead, and
    # his slot is valued with the sub behind him (_plan_week, slot_value).
    reshapes = []      # the switches the planner weighed (derivation logging; board "derive_log", ledger only)
    swaps, lineup = _plan_week(players, slots, inp.starters, first_lock, inp.league.get("settings"),
                               fixed=fixed, exclude=exclude, now=now_, log=reshapes)
    attach_slot_values(players, swaps, now_)
    # The same planner, for views that ask what this week is worth after a move (waivers, rule 8).
    inp.week_plan = week_planner(slots, inp.starters, first_lock, inp.league.get("settings"),
                                 fixed=fixed, exclude=exclude, now=now_)
    started = {pid for _, pid in lineup if pid}
    for p in players:
        p["suggested"] = "start" if p["id"] in started else "bench"

    # ---- rule 6: byes and playoffs -------------------------------------------
    starter_set = started | {pid for pid in inp.starters if pid in by_id}
    byes = _bye_grid(d, players, wk, starter_set)

    # ---- rule 8: waivers ------------------------------------------------------
    wv = None
    if inp.waiver and km and dm:
        try:
            wv = waivers.build(ctx, km, dm, players, starter_set, inp)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Waivers view unavailable: {type(e).__name__}: {e}")
    elif inp.waiver:
        warnings.append("Waivers view unavailable: kicker/defense models failed")
    if wv:   # benchmark check against the free agents Sleeper projects highest (scripts/fa_check.py)
        try:
            import fa_check
            wv["fa_check"] = fa_check.build(ctx, inp, players, wv, now_)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Free-agent check unavailable: {type(e).__name__}: {e}")
    if wv:   # return-yard note on every suggested player (display only; scripts/ret_note.py)
        try:
            import ret_note
            ret_note.annotate(ctx, inp, wv)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Return-yard note unavailable: {type(e).__name__}: {e}")

    # QB changes (scripts/qb_changes.py): a team whose expected starter this week isn't its last
    # game's starter, when one of my players is on it or my DEF plays against it. Nothing else.
    qb_changes = []
    if qc:
        try:
            import qb_changes as QC
            live_ch = {}
            for c in (getattr(inp.matrix, "qb_live_changes", {}) or {}).get((inp.season, wk), []):
                live_ch.setdefault(c.get("team"), []).append(c)
            kos = {t: iso(g["kickoff"]) for (t, w_), g in d.games.items() if w_ == wk and g.get("kickoff")}
            qb_changes = QC.rows(qc, players, opponents={t: g["opp"] for (t, w_), g in d.games.items() if w_ == wk},
                                 sleeper_qb1=QC.sleeper_qb1(inp.sleeper_players, nflverse_team) if inp.injury_source == "sleeper" else None,
                                 live_changes=live_ch, kickoffs=kos, now_iso=iso(now_))
        except Exception as e:  # noqa: BLE001
            warnings.append(f"QB-change alert unavailable ({type(e).__name__}: {e})")
    # New play caller (scripts/caller_changes.py; display only, reports/research_coach_change.md): a team whose
    # offensive play caller or head coach for its coming game isn't its first game's, 5 or fewer games in. The
    # league-wide part runs once per build (shared); each board adds its own players and the card note.
    caller_changes = []
    if inp.callers:
        try:
            import caller_changes as CCH
            import suggestions as SG

            def _league_callers():
                gs = {}
                for sid, g in (inp.id_map or {}).items():
                    gs.setdefault(g, sid)
                for sid, sp in (inp.sleeper_players or {}).items():
                    if sp.get("gsis_id"):
                        gs.setdefault(sp["gsis_id"].strip(), sid)
                rostered = {pid for r in (inp.rosters or (inp.waiver or {}).get("rosters") or [])
                            for pid in (r.get("players") or [])}
                return CCH.league_rows(inp.callers, inp.schedule, inp.player_weeks, inp.season, wk, snaps=inp.snaps,
                                       sleeper_ids=gs, sleeper_players=inp.sleeper_players, rostered=rostered,
                                       nfl_team=nflverse_team)
            caller_changes = CCH.rows(shared(ctx, ("caller_changes", wk), _league_callers), players)
            built = {"generated_at": iso(now_)}
            CCH.annotate(players, (wv or {}).get("spikes"), caller_changes, played=lambda p: SG.played(p, built))
        except Exception as e:  # noqa: BLE001
            warnings.append(f"New play caller alert unavailable ({type(e).__name__}: {e})")
    if wv:
        wv.pop("_fa_pool", None)
        wv.pop("_fa_gain", None)
    for p in players:
        p.pop("_ko", None)
        p.pop("_conf", None)
    for sw in swaps:
        sw.pop("lineup", None)
        sw.pop("apply", None)

    board = {
        "season": inp.season, "week": wk,
        "generated_at": iso(now_),                  # = board.clock.built
        "league": {"name": inp.league.get("name"), "roster_positions": inp.league["roster_positions"]},
        "team": {"name": inp.roster_name, "roster_id": inp.roster_id},
        "first_lock_utc": iso(first_lock), "first_lock_sast": sast(first_lock) if first_lock else None,
        "sources": inp.refreshed,
        "model": {
            "seasons": [x.season for x in ctx.seasons],
            "season_share": {str(x.season): season_share(x.season, inp.season) for x in ctx.seasons},
            "pass_att_coef": [round(x, 3) for x in ctx.tm.coef["att"]], "fit_games": ctx.tm.fit_n["att"],
            "kicker": km.summary() if km else None, "defense": dm.summary() if dm else None,
            "matrix": getattr(ctx, "matrix_summary", None),
        },
        "accuracy": accuracy_block(inp.season),
        "players": players,
        "lineup": [{"slot": sl, "player_id": pid} for sl, pid in lineup],
        "late_swap": swaps,
        # Derivation logging (reports/redo_r6_sweep.md section 9): the wide ledger reads it from the full board;
        # display.public_board strips it, so no published board carries it.
        "derive_log": {"reshapes": reshapes, "bar": slot_switch_min()},
        "byes": byes,
        "waivers": wv,
        "qb_changes": qb_changes,
        "caller_changes": caller_changes,
        "wrap": inp.wrap,
        "warnings": warnings,
    }
    nr = (getattr(ctx, "blend_summary", None) or {}).get("next_recipe")
    if nr:      # next week on this week's recipe (blend_live; WR on): for the ledger, stripped from published boards
        board["next_week_recipe"] = dict(nr)
    # Playoff weeks: what each week left is for this team (scripts/bracket.py: game, bye, game not
    # set yet, or out; title, last place or a place game). Future lineups, Coming weeks and the
    # waiver plan read it; the page can name the bracket and the stakes from it.
    if inp.brackets:
        import bracket
        bw = bracket.season_weeks(inp.brackets, inp.roster_id, wk, (inp.league or {}).get("settings"))
        if bw:
            board["bracket"] = {"weeks": bw, "now": bw.get(wk)}
            # No game this week (a bye, or out of the bracket): no lineup to set, so no auto-sub or late swap
            # (the page shows no lineup card; suggestions already drop them, NoLineupAdviceWithoutAGame).
            if (bw.get(wk) or {}).get("state") in ("bye", "out"):
                board["late_swap"] = []
    # Ranges (10th-90th) for every player and the matchup win odds from simulated
    # weeks (scripts/sim.py). Needs this week's Sleeper matchups.
    if inp.matchups:
        try:
            import sim
            tune_error = sim.load_params().get("tune_error")     # switch on, candidate file unusable: fitted values serve
            if tune_error and tune_error not in inp.warnings:
                inp.warnings.append(tune_error)
            range_error = sim.load_range_params().get("range_spread_error")   # same for the card range's spread
            if range_error and range_error not in inp.warnings:
                inp.warnings.append(range_error)
            # Every team's players in games under way: the numbers known before kickoff.
            board["matchup"] = sim.matchup_block(
                board, inp.matchups, {**(getattr(ctx, "matrix_values", {}) or {}),
                                      **(getattr(ctx, "pregame_values", {}) or {})}, inp.sleeper_players,
                team_opp={t: g["opp"] for (t, w), g in d.games.items() if w == wk}, names=inp.team_names,
                done_teams={t for (t, w), g in d.games.items() if w == wk
                            and GC.game_over(g.get("kickoff"), now_, g.get("confirmed"))},
                # Every team's kickoff, so a starter whose game is under way uses his points so far.
                kickoffs={t: g["kickoff"] for (t, w), g in d.games.items() if w == wk and g.get("kickoff")},
                now=now_,
                # Slots and AutoSub settings: every team's starter who may sit is covered from its bench.
                league=inp.league)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Matchup odds unavailable ({type(e).__name__}: {e})")
    # Fantasy league playoff, bye and title odds (scripts/league_sim.py).
    if inp.matchups_by_week and inp.rosters:
        try:
            import league_sim
            import sim
            teams = {t for (t, w) in d.games}

            def _odds():
                now = now_
                return league_sim.league_block(
                    # Current values (later weeks need today's statuses); games under way use their
                    # points so far and the clock (started_teams), finished games their score.
                    inp.league, inp.matchups_by_week, getattr(ctx, "matrix_values", {}) or {}, inp.sleeper_players,
                    team_byes={t: {w for w in range(1, 19) if (t, w) not in d.games} for t in teams},
                    week=wk, my_roster_id=inp.roster_id, rosters=inp.rosters, names=inp.team_names,
                    team_opp={t: g["opp"] for (t, w), g in d.games.items() if w == wk},
                    played_teams={t for (t, w), g in d.games.items() if w == wk
                                  and GC.game_over(g.get("kickoff"), now, g.get("confirmed"))},
                    # Games under way: points so far plus the share of the game left, by the clock.
                    started_teams={t: sim.game_left(g["kickoff"], now) for (t, w), g in d.games.items()
                                   if w == wk and GC.state(g.get("kickoff"), now, g.get("confirmed")) == GC.LIVE},
                    all_views=inp.all_teams,
                    # Playoff weeks: the brackets played out (bracket_odds.py).
                    brackets=inp.brackets)
            if inp.all_teams:   # one simulation for every team's board, each with its own swing and path
                board["league_odds"] = league_sim.league_view(shared(ctx, "league_odds", _odds), inp.roster_id)
            else:
                board["league_odds"] = _odds()
            import bracket as _BR
            if board.get("league_odds") is None and inp.brackets and _BR.round_of(wk, (inp.league or {}).get("settings")) == 1:
                warnings.append(f"League odds wait for Sleeper to score Week {wk - 1} and set the brackets")
        except Exception as e:  # noqa: BLE001
            warnings.append(f"League odds unavailable ({type(e).__name__}: {e})")
    # The Wrap during the week under way (scripts/wrap_live.py): from this week's first kickoff the
    # Wrap's week is this one, against the numbers published before each kickoff (ranges are set
    # above); the finished week's wrap stays as board["wrap"]["prev"].
    import wrap_live
    wrap_live.attach(board, inp, {**(getattr(ctx, "matrix_values", {}) or {}), **(getattr(ctx, "pregame_values", {}) or {})},
                     {t: g["kickoff"] for (t, w), g in d.games.items() if w == wk and g.get("kickoff")},
                     now_, first_lock, warnings)
    # Weigh each waiver move by what this week's matchup is worth (scripts/stakes.py): a point
    # now vs points later, in title and playoff odds, and wait for the run after the drop's
    # game when the target wouldn't start this week anyway.
    if (board.get("waivers") or {}).get("plan"):
        try:
            import stakes
            try:  # the owner's goals (config.json "goals"): playoffs, title, avoid last place
                board["goals"] = {**stakes.GOALS, **(json.loads((Path(__file__).resolve().parent.parent / "config.json")
                                                                .read_text()).get("goals") or {})}
            except (OSError, ValueError):
                board["goals"] = dict(stakes.GOALS)
            stakes.weigh_plan(board, players, now_,
                              (getattr(inp, "signals", None) or {}).get("trending"), sast)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Move stakes unavailable ({type(e).__name__}: {e})")
    # Keeper stashes (waivers.keeper_stash): each drop priced in this season's odds, the week values above.
    if (board.get("waivers") or {}).get("keeper_stash"):
        try:
            import waivers as WV
            WV.price_stashes(board)
        except Exception as e:  # noqa: BLE001
            for r in board["waivers"]["keeper_stash"].get("rows") or []:
                r.pop("_loss_weeks", None)
            warnings.append(f"Keeper stash odds unavailable ({type(e).__name__}: {e})")
    # Keeper values for next season (scripts/keepers.py).
    if inp.keeper_inputs and inp.rosters:
        try:
            import keepers
            board["keepers"] = keepers.keepers_block(
                inp.season, inp.rosters, inp.keeper_inputs["picks"], (inp.waiver or {}).get("transactions", []),
                inp.keeper_inputs["season_points"], inp.sleeper_players, inp.roster_id, names=inp.team_names,
                **keepers.league_args(inp),
                pick_trades=[t for s_ in (inp.trade_inputs or {}).get("seasons", {}).values()
                             for t in s_.get("trades") or []],
                cache=shared(ctx, "keeper_rows", dict))      # every team's rows and count: once a build
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Keeper values unavailable ({type(e).__name__}: {e})")
    try:   # the experts' price beside the cost on every keeper row (scripts/adp.py; display only)
        import adp as ADP
        ADP.attach_inputs(board, inp)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Experts' keeper prices unavailable ({type(e).__name__})")
    # Next season's draft board (More; scripts/draft_board.py). Never raises: a failure warns and skips the key.
    import draft_board
    d_ = draft_board.build(ctx, inp)
    if d_:
        board["draft"] = d_

    # Trades tab (scripts/trades.py): value chart, keepers, offers. Needs league odds and
    # waivers on the board already.
    if inp.trade_inputs is not None and inp.rosters:
        try:
            import trades
            board["trades"] = trades.trades_block(inp, ctx, players, km, dm, board, inp.trade_inputs,
                                                  write_history=inp.primary, tools_budget=inp.trade_budget)
            if board.get("keepers"):
                import keepers
                keepers.attach_market(board["keepers"], board["trades"].get("keeper_market"))
        except Exception as e:  # noqa: BLE001
            warnings.append(f"Trades unavailable ({type(e).__name__}: {e})")
    # The schedule, shown (scripts/sched_view.py): each later week's opponent and its rank against
    # the player's position. One table a build, on the shared Ctx; display only. Coming weeks and
    # Future lineups read it for their own rows (sched_view.cell).
    import sched_view
    try:
        board["sched"] = shared(ctx, "sched", lambda: sched_view.table(ctx))
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Schedule view unavailable ({type(e).__name__}: {e})")
    # Coming weeks (scripts/coming.py): what each position needs week by week from byes
    # and injuries, plus the Weeks 15-17 opponents.
    try:
        import coming
        board["coming"] = coming.coming_block(board)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Future weeks unavailable ({type(e).__name__}: {e})")
    cap_flags(board.get("players"))      # the cap is a rule for every flag, whoever wrote its words
    stamp_in_doubt(board.get("players"))  # the page and the suggestions read the flag; the planner asks the same rule
    board["in_doubt_p"] = AV.in_doubt_cuts()  # the cut by position, for the page's fallback on a row without the flag
    # Future weeks (scripts/future.py): the lineup I'd set each coming week and what to do about it.
    try:
        import future
        board["future"] = future.future_block(board)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Future weeks unavailable ({type(e).__name__}: {e})")
    # Start/sit (scripts/start_sit.py): every player our model values this week, with the number the
    # lineup ranks him on, so the page can compare any two. League-wide, made once on the shared Ctx.
    import start_sit
    start_sit.attach(board, ctx, inp, now_)
    # The game clock (gameclock.board_clock: build time, week, every team's kickoff, game length, last
    # kickoff), the one place board.clock is written. Before the suggestions, which time each item by it.
    board["clock"] = GC.board_clock(inp.schedule, inp.season, board.get("week", inp.week), now_,
                                    feed="sleeper" if getattr(inp, "game_status", None) is not None else None)
    # A game final by the clock alone (no feed spoke, or Sleeper's wait ran out): one warning.
    fb_note = GC.fallback_warning(inp.schedule, inp.season, board.get("week", inp.week), now_,
                                  getattr(inp, "game_status", None) is not None)
    if fb_note and fb_note not in warnings:
        warnings.append(fb_note)
    # When the schedule makes the next build (scripts/build_due.py; the page's build status). Another member's
    # board gets the crons that rebuild other teams instead (league_boards.build_others). Left out on failure.
    try:
        import build_due
        build_due.stamp(board, inp.schedule, warnings=warnings)
    except Exception as e:  # noqa: BLE001
        board.pop("build_due_utc", None)
        warnings.append(f"Build-due time unavailable ({type(e).__name__}: {e})")
    # Suggestions on each view (scripts/suggestions.py): at most three short calls per
    # view, each with its reason, read from the finished board.
    try:
        import suggestions
        board["suggestions"] = suggestions.suggestions(board)
        # The matchup's state on the board itself (review L1), from the function the matchup
        # suggestion uses, so the page hero needn't guess when the 3-item cap drops that suggestion.
        if isinstance(board.get("matchup"), dict):
            board["matchup"]["matchup_state"] = suggestions.matchup_state(board)
            # Settled or over: the result from Sleeper's points and the line on it (owner, 21 Dec 2026).
            st = board["matchup"]["matchup_state"]
            board["matchup"]["result"] = suggestions.matchup_result(board) if st in ("settled", "over") else None
            board["matchup"]["outcome_line"] = suggestions.outcome_line(board, st)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Suggestions unavailable ({type(e).__name__}: {e})")
    # The team score (scripts/team_score.py; owner, 28 Dec 2026: "Is should be pulled from one source"): the one
    # total every view prints, mine from the board's lineup rows, the opponent's from his Sleeper starters with
    # the values the matchup simulation was given. The simulation's mean feeds only win %, odds and bars.
    try:
        import team_score
        me_m = next((m for m in inp.matchups or [] if m.get("roster_id") == inp.roster_id), None)
        opp_m = next((m for m in inp.matchups or [] if me_m and me_m.get("matchup_id") is not None
                      and m.get("matchup_id") == me_m["matchup_id"] and m.get("roster_id") != inp.roster_id), None)
        them = team_score.opponent_side(
            opp_m.get("starters"), opp_m.get("players_points"),
            {**(getattr(ctx, "matrix_values", {}) or {}), **(getattr(ctx, "pregame_values", {}) or {})},
            inp.sleeper_players, {t: g["kickoff"] for (t, w), g in d.games.items() if w == wk and g.get("kickoff")},
            now_) if opp_m else None
        board["score"] = team_score.board_score(board, them)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Team score unavailable ({type(e).__name__}: {e})")
    # Coming weeks' "N of your M starters have played" reads that score's count (one count, coming.score_note).
    try:
        import coming
        coming.score_note(board)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Future weeks unavailable ({type(e).__name__}: {e})")
    # The schedule on the cards and the waiver rows (sched_view.annotate): added last, and it only
    # adds keys, so no number, plan or suggestion above can read it.
    try:
        sched_view.annotate(board)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Schedule view unavailable ({type(e).__name__}: {e})")
    return board


ADJ_GROUPS = {
    "Game script": ("li", "spread", "total"),
    "Matchup": ("opp_allowed",),
    "Injuries around him": ("vacated", "rec_out"),
    "Weather": ("wind", "cold", "om_w15"),     # om_w15: own_model.WIND15_POS (off; absent from every table)
    "QB change": ("qb_change",),
}


TEAMMATES_OUT_SHOWN = 3   # owner, 16 Dec 2026: only the ones that move him most


def _teammates_out(m: dict | None) -> list[dict]:
    """The teammates the injuries-around-him factors counted (matrix.vacated_who, carried on the
    value as `vac_out`, largest share first), as {name, pos, status in words}: no shares."""
    out = []
    for x in (m or {}).get("vac_out") or []:
        if not isinstance(x, dict) or not x.get("name") or not AV.expected_out(x.get("status")):
            continue
        words = AV.reason(x.get("status"))
        out.append({"name": str(x["name"]), "pos": str(x.get("pos") or ""), "status": words[:1].upper() + words[1:]})
    return out


def adjustments(factors: list[dict], healthy: float, m: dict) -> list[dict]:
    """The matrix's situational factors as percentages of the projection
    without them, e.g. "Game script +9% (shootout: total 55.5)"."""
    pts = {f["factor"]: f["points"] for f in factors}
    vals = {f["factor"]: f["value"] for f in factors}
    out = []
    for label, keys in ADJ_GROUPS.items():
        p = sum(pts.get(k, 0.0) for k in keys)
        if label == "Injuries around him":
            # Measured against nobody out, not the average input: the factors' points less their points
            # at input 0 (matrix.zero_points, carried as `inj_zero`). Display only: the projection and
            # its factor table are unchanged. So a teammate out with a small share never reads as a cost
            # for being below the average vacancy. Without that reference the group isn't shown.
            zero = (m or {}).get("inj_zero")
            if not isinstance(zero, dict):
                continue
            p -= sum(zero.get(k, 0.0) for k in keys)
        base = healthy - p
        if base <= 0 or abs(p) < 0.05 or not any(k in pts for k in keys):
            continue
        if label == "Injuries around him" and not any(vals.get(k) for k in keys):
            continue      # nobody counted out: a fitted offset, not teammates out (owner, 6 Dec 2026)
        detail, extra = "", {}
        if label == "Game script":
            tot, spr = vals.get("total"), vals.get("spread")
            bits = []
            if tot is not None:
                bits.append(f"total {tot + 44:.1f}")
            if spr is not None:
                bits.append(f"favoured by {spr:g}" if spr > 0 else f"underdog by {-spr:g}" if spr < 0 else "pick'em")
            kind = "shootout" if (tot or 0) >= 5 else ""   # no "low total" (owner, 4 Dec: the total is in his projection)
            if spr is not None and spr >= 7:
                kind = "likely blowout"
            detail = ", ".join(([kind] if kind else []) + bits)
        elif label == "Matchup" and "opp_allowed" in vals:
            detail = f"opponent allows {vals['opp_allowed']:.2f}x average to the position"
        elif label == "Injuries around him":
            detail = f"{p:+.1f} pts from teammates out"
            named = _teammates_out(m)     # who they are (owner, 6 Dec 2026); none named: the text alone
            if named:
                extra["out"] = named[:TEAMMATES_OUT_SHOWN]
                if len(named) > TEAMMATES_OUT_SHOWN:
                    extra["out_more"] = len(named) - TEAMMATES_OUT_SHOWN
        elif label == "QB change":
            detail = next((f["label"] for f in factors if f["factor"] == "qb_change"), "")
        elif label == "Weather" and "wind" in vals:
            detail = f"wind {vals['wind']:.0f} mph"
        pct = round(100 * p / base, 1)
        if int(round(pct)) == 0:
            continue      # the page shows a whole percent: no "0%" chip, names included (display.public_board)
        out.append({"label": label, "pct": pct, "points": round(p, 1), "detail": detail, **extra})
        if label == "Weather" and (m or {}).get("wind_dir_deg") is not None:
            # Where the wind comes from (degrees, 0 = north; Open-Meteo): the page draws the arrow.
            out[-1]["wind_dir_deg"] = int(round(m["wind_dir_deg"])) % 360
    return out


def _depth_rank(inp: Inputs, ctx: Ctx, p: dict, role_cache: dict) -> tuple[int, list[str]]:
    """Rank among the team's available players at the position by weighted share."""
    d = ctx.cur
    team, pos = p["team"], p["pos"]
    seen = {}
    for (t, w), rows in d.by_team_week.items():
        if t == team and w >= inp.week - 6:
            for r in rows:
                if r["position"] == pos and d.last_team.get(r["player_id"]) == team:
                    seen[r["player_id"]] = r["player_display_name"]
    out_names = _unavailable_names(inp, team)
    shares = []
    for gid, name in seen.items():
        if norm_name(name) in out_names:
            continue
        r = role(d, gid, name, team)
        if r["window"]:
            shares.append((r["share"], name))
    mine = role_cache[p["id"]]["share"] if p["id"] in role_cache else 0.0
    ahead = sorted([n for sh, n in shares if sh > mine and norm_name(n) != norm_name(p["name"])])
    return len(ahead) + 1, ahead


def _unavailable_names(inp: Inputs, team: str) -> set[str]:
    out = set()
    if inp.injury_source == "sleeper":
        for sp in inp.sleeper_players.values():
            if nflverse_team(sp.get("team")) == team and AV.player_out_now(sp):
                out.add(norm_name(sp.get("full_name", "")))
    for r in inp.injuries:
        if int(r["week"]) == inp.week and r["team"] == team and AV.is_out_now(r["report_status"]):
            out.add(norm_name(r["full_name"]))
    return out


KDEF_KEEP = 0.5   # a rostered K/DEF must project this much more to bench Sleeper's starter
SWAP_CLOSE = 0.85  # _swap_plan: a questionable bench player this close to the weakest starter is a close call


def kdef_keep() -> float:
    """KDEF_KEEP, or round 2's derived bar when waivers.DERIVED_R2 is on (0: any higher number starts; a tie
    still keeps Sleeper's starter). reports/redo_r2_bars_rungs.md."""
    import waivers
    return waivers.derived_r2("KDEF_KEEP", KDEF_KEEP) or 1e-6


def swap_close() -> float:
    """SWAP_CLOSE, or the page's close-call ratio when waivers.DERIVED_R2 is on (derived 0.905, both populations)."""
    import waivers
    return waivers.derived_r2("SWAP_CLOSE", SWAP_CLOSE)


def _score(p: dict, current: set[str], keep_qbs: set[str] = frozenset()) -> float:
    """keep_qbs: the QBs without a value from our model who keep Sleeper's order (_keep_qbs)."""
    if p["pos"] in SKILL or (p["pos"] == "QB" and p.get("matrix")):
        return p["exp_pts"] or 0.0
    if p["pos"] in ("K", "DEF"):
        # Two rostered at K or DEF: start the one we project higher; keep Sleeper's
        # starter when they're within KDEF_KEEP points (noise). Adding one is a waiver move (rule 8).
        return 1000.0 + ((p.get("exp_pts") or 0.0) + (kdef_keep() if p["id"] in current else 0.0)) / 100
    # A QB our model has no value for (an ID-map lag, a row that failed): Sleeper's starter first
    # among them. He ranks under every player we do value (code review 30 Nov 2026, BM-4: he used
    # to start over a QB projected 21) unless he's one of keep_qbs.
    order = (1.0 if p["id"] in current else 0.0) + (p.get("exp_pts") or p.get("recent_pts") or 0) / 100
    return (1000.0 if p["id"] in keep_qbs else -1000.0) + order


def _keep_qbs(pool: list[dict], current: set[str]) -> set[str]:
    """The QBs without a value who still go by "keep Sleeper's starter" (never benched just because
    we couldn't match him): all of them when our model values no available QB; otherwise only
    Sleeper's own starter, and only while no QB we do value is a Sleeper starter too."""
    qbs = [p for p in pool if p["pos"] == "QB"]
    valued = {p["id"] for p in qbs if p.get("matrix")}
    blind = {p["id"] for p in qbs} - valued
    if not valued:
        return blind
    return set() if valued & current else blind & current


def _fill(players: list[dict], slots: list[str], current: set[str],
          fixed: dict[int, str] | None = None, exclude: set[str] = frozenset(),
          value: dict[str, float] | None = None) -> list[tuple[str, str | None]]:
    """value: {id: points} in place of a player's own number (_plan_week: a slot with an auto-sub)."""
    fixed = fixed or {}
    value = value or {}
    pool = [p for p in players if _available(p) and p["id"] not in exclude
            and p["id"] not in fixed.values()]
    keep = _keep_qbs(pool, current)
    ids = LU.best_lineup(slots, pool, lambda p: value[p["id"]] if p["id"] in value else _score(p, current, keep),
                         fixed=fixed)   # the one lineup rule
    return list(zip(slots, ids))


def _lineup_total(lineup, by_id) -> float:
    """A lineup's projected points over every slot, whatever the position (rule 5's swap cost)."""
    return sum(by_id[pid]["exp_pts"] or 0 for _, pid in lineup if pid)


SWAP_MAX_COST = 1.0   # rule 5: a late-swap rearrangement is adopted only at this many projected points or less
# Stage 7 of reports/constants_inventory.md (reports/stage7_decision_bars.md): 1.0 has no replay (kickoff order and
# the day's listings are not in the cache). From measured parts, holding a later spot pays up to about
# (chance he sits) x (the backup's points) = 0.20 x 10.4 = 2.1 points for a Questionable starter (20% sat, 381
# events; the best fitting bench player scored 10.4; a projected point of lineup gain realised 0.99), and 1.0 is the
# break-even for a starter about 90% to play. The derived value is wired off: the bar is rule 5's text, so only
# the owner's word turns it on.
SWAP_COST_DERIVED = 2.0
SWAP_COST_TUNED = False


def swap_max_cost() -> float:
    """Rule 5's bar on a late-swap rearrangement: today's 1.0, or Stage 7's derived value when the owner turns it on."""
    return SWAP_COST_DERIVED if SWAP_COST_TUNED else SWAP_MAX_COST


def _swap_plan(q, players, slots, current, lineup, fixed, exclude, by_id,
               reserved: set[str] = frozenset(), worth: dict[str, float] | None = None) -> dict | None:
    """Rule 5 for one questionable player: the cheapest later-kickoff backup and the slot
    that lets him replace q, planned within `fixed` (locked starters, earlier adopted swaps)
    and `exclude` (locked bench players, adopted swaps' backups). `reserved` players are
    held as other plans' backups: not offered as backups, but still free to start.
    A backup who already starts is only named when the swap is adopted (benching him to hold
    costs SWAP_MAX_COST or less); otherwise a bench player is, or nobody (plan["starter_hold"]).
    A starter's backup is named only when his swap is adopted: a rearrangement over SWAP_MAX_COST is
    not the lineup the page shows, so "X is your late swap at FLEX" could not be made from it
    (review, 2 Dec 2026); plan["no_fit"] then says no bench player fits his slot.
    worth: {starter id: his slot's worth with an auto-sub behind him} (slot_value). A bench close
    call is measured against the weakest slot, not the bare number of a starter who is covered.
    Any position (audit 4 Dec 2026, P3): a backup is anyone who could cover q's slot (could_sub, the
    auto-sub path's rule, with his game no earlier than q's), the close call is against the weakest
    starter in a slot q could take (lineup.can_start, the page's rule), and a swap's cost is the
    whole lineup's points (_lineup_total).
    None when q needs no plan."""
    if q["id"] in exclude:
        return None  # locked on the bench, or held as an adopted swap's backup
    started = [pid for _, pid in lineup if pid]
    worth = worth or {}
    could_take = [x for sl, x in lineup if x and LU.can_start(q["pos"], sl)]   # starters he could replace
    weakest = min((worth.get(x, by_id[x]["exp_pts"] or 0) for x in could_take), default=0)
    is_starter = q["id"] in started
    # A late swap plans for the case where he IS active, so compare his
    # value if he plays, not the value discounted for the injury.
    q_val = q.get("healthy_pts") or q["exp_pts"] or 0
    close_call = bool(could_take) and q_val >= swap_close() * weakest
    if not is_starter and not close_call:
        return None
    base = _lineup_total(lineup, by_id)
    taken = set(fixed.values()) | set(exclude) | set(reserved)
    options = []
    for n, b in enumerate(players):
        if b["id"] in taken:
            continue
        if not sub_sound(b):
            continue  # can't be counted on himself (listed, or under 50%): never a backup
        for i, sl in enumerate(slots):
            if i in fixed:
                continue  # a locked starter or an earlier adopted swap holds this slot
            # Fits the slot, expected to play, game no earlier than q's (else it locks before we
            # learn whether q is active): the auto-sub path's rule, for any position.
            if LU.can_start(q["pos"], sl) and could_sub(q, b, sl, not_first=True):
                lu = _fill(players, slots, current, fixed={**fixed, i: q["id"]}, exclude=set(exclude) | {b["id"]})
                cost = base - _lineup_total(lu, by_id)
                options.append((round(cost, 1), -(b["exp_pts"] or 0), n, i, b, sl, lu))  # ties: roster order
    plan = {"is_starter": is_starter, "q_val": q_val, "weakest": weakest, "option": None, "apply": False,
            "was_started": set(started), "starter_hold": None, "no_fit": False}
    best = min(options, key=lambda o: o[:4]) if options else None
    if best and best[4]["id"] in started and not (is_starter and best[0] <= swap_max_cost()):
        # The cheapest cover is a player who already starts, and benching him to hold costs more than
        # a swap may: he is not a backup to name. "Start Smith; if he's inactive swap in Pickens" was
        # shown with Pickens in the lineup (owner, 1 Dec 2026). A bench player is named if one
        # qualifies; otherwise the entry says no bench player is left and why the starter isn't held.
        plan["starter_hold"] = {"b": best[4], "cost": best[0]}
        bench = [o for o in options if o[4]["id"] not in started]
        best = min(bench, key=lambda o: o[:4]) if bench else None
    if best and is_starter and best[0] > swap_max_cost():
        # Rule 5 adopts a rearrangement only at SWAP_MAX_COST or less. One that is not adopted is not
        # in the lineup the page shows: its backup is not named as the swap (the cheapest costs too
        # much, so every other one does too).
        plan["no_fit"] = True
        best = None
    if best:
        cost, _, _, i, b, sl, lu = best
        plan["option"] = {"cost": cost, "i": i, "b": b, "slot": sl, "lineup": lu}
        plan["apply"] = is_starter and cost <= swap_max_cost()
        plan["starter_hold"] = None
    return plan


def _late_swaps(players, slots, lineup, starters, first_lock,
                fixed: dict[int, str] | None = None, exclude: set[str] = frozenset(),
                skip: set[str] = frozenset(), worth: dict[str, float] | None = None):
    """Rule 5: for each questionable starter (or close-call bench player), a
    later-kickoff backup and the slot to put him in so that backup can replace him.

    Plans respect the main lineup's locks (`fixed` starters keep their slots, `exclude`d
    bench players stay benched). Several questionable players are planned one after another,
    latest kickoff first: a later player's possible backups are a subset of an earlier
    player's, so the most constrained one chooses first. Each adopted swap fixes its player
    in his slot and reserves its backup, until no further swap is adopted. The rest are then
    planned against the final lineup, still latest first, and never share a backup.
    worth: given by _auto_subs only ({starter id: his slot's worth with his auto-sub}; {} when no
    auto-sub is set). A bench close call is then measured against slot worth, and never talks of
    holding a starter out (the manual plan's words: the planner has already priced that switch).
    Returns (entries in roster order, final lineup)."""
    by_id = {p["id"]: p for p in players}
    current = set(starters)
    fixed, exclude = dict(fixed or {}), set(exclude)
    cands = sorted((q for q in players if _in_doubt(q) and q["_ko"]
                    and _available(q) and not q.get("locked") and q["id"] not in skip),
                   key=lambda q: (-q["_ko"].timestamp(), -(q.get("healthy_pts") or q["exp_pts"] or 0), q["id"]))
    adopted: dict[str, dict] = {}
    holder: dict[str, str] = {}   # backup id -> the questionable player he's held for
    while True:  # adopt a free (or near-free) rearrangement, one swap at a time
        new = False
        for q in cands:
            if q["id"] in adopted:
                continue
            plan = _swap_plan(q, players, slots, current, lineup, fixed, exclude, by_id, worth=worth)
            if plan and plan["apply"]:
                o = plan["option"]
                adopted[q["id"]] = plan
                fixed[o["i"]] = q["id"]
                exclude.add(o["b"]["id"])
                holder[o["b"]["id"]] = q["name"]
                lineup = o["lineup"]
                new = True
        if not new:
            break
    # Adopted swaps are fixed in the final lineup; the rest are planned against it (none of
    # them qualifies for adoption any more, or the loop above would have taken it), and each
    # one's backup is held from the plans after it so no player is named twice.
    plans: dict[str, dict | None] = {}
    reserved: set[str] = set()
    for q in cands:
        plan = adopted.get(q["id"]) or _swap_plan(q, players, slots, current, lineup, fixed, exclude, by_id,
                                                  reserved=reserved, worth=worth)
        plans[q["id"]] = plan
        if plan and plan["option"] and q["id"] not in adopted:
            reserved.add(plan["option"]["b"]["id"])
            holder[plan["option"]["b"]["id"]] = q["name"]
    unlocked_kos = [p["_ko"] for p in players if p["_ko"] and not p.get("locked")]
    nm = _names(players)
    out = []
    for q in players:
        plan = plans.get(q["id"])
        if plan is None:
            continue
        is_starter, q_val, weakest, o = plan["is_starter"], plan["q_val"], plan["weakest"], plan["option"]
        entry = {
            "player_id": q["id"], "name": q["name"], "kickoff_utc": q["kickoff_utc"],
            "in_suggested_lineup": is_starter, "kickoff_sast": q["kickoff_sast"],
            "hours_after_first_lock": round((q["_ko"] - first_lock).total_seconds() / 3600, 1),
            "inactives_sast": sast(q["_ko"] - INACTIVES_BEFORE),
            "backup": None, "apply": plan["apply"], "later_starter": None,
        }
        if plan.get("no_fit"):
            entry["no_fit"] = True     # a bench player plays later, but not from the lineup shown
        if o:
            b, sl, cost = o["b"], o["slot"], o["cost"]
            entry["backup"] = {
                "player_id": b["id"], "name": b["name"], "slot": sl,
                "kickoff_sast": b["kickoff_sast"], "weekday_et": b["weekday_et"],
                "game_id": b["game_id"], "cost_pts": max(cost, 0.0),
            }
            qs, bs = nm(q["name"]), nm(b["name"])
            swap = f"swap in {bs} ({b['exp_pts'] or 0:.1f}, {_when(b['_ko'])})"
            # A backup who'd otherwise start is benched to hold him; say so plainly.
            hold = ((f"benching {bs} costs {cost:.1f}" if b["id"] in plan["was_started"] else
                     f"that lineup costs {cost:.1f}") if cost > 0.05 else None)
            if is_starter:
                entry["text"] = _say(f"Start {qs} at {sl}", f"if he sits, {swap}", hold, _odds(q, nm))
            else:
                call = f"Close call: {qs} {healthy_words(q_val)}"
                entry["text"] = _say([f"{call} vs {weakest:.1f} for your weakest starter", call],
                                     f"if started at {sl}, {swap} if he sits", extra=hold)
        else:
            # Later players who are already held as another plan's backup.
            held = [p for p in players if p["id"] != q["id"] and p["id"] in holder and p["_ko"]
                    and p["_ko"] >= q["_ko"] and LU.share_slot(p["pos"], q["pos"], slots)]
            hold = plan.get("starter_hold")
            qs = nm(q["name"])
            lead, why = ("no bench player can cover him" if plan.get("no_fit") else "no later bench cover"), None
            if held:
                names = ", ".join(nm(p["name"]) for p in held)
                for_whom = ", ".join(dict.fromkeys(nm(holder[p["id"]]) for p in held))
                lead = "no late swap left"
                why = _Named(f"{names} cover{'s' if len(held) == 1 else ''} {for_whom}")
            elif hold and worth is None:
                # The only later cover already starts: say so, and what holding him out would cost.
                hb, hcost = hold["b"], max(hold["cost"], 0.0)
                entry["later_starter"] = {"player_id": hb["id"], "name": hb["name"], "cost_pts": hcost}
                why = f"holding {nm(hb['name'])} out costs {hcost:.1f}"
            entry["no_cover"] = lead      # the suggestion's title says the same words (suggestions.week_late_swap)
            # The deadline is the next lock that hasn't passed: after it, an earlier bench
            # player can no longer come in for him.
            deadline = min(unlocked_kos, default=q["_ko"])
            if is_starter:
                # The decision first (review, 2 Dec 2026: "Decide by" did not say what): start him
                # or an earlier bench player, by the next lock.
                act = f"Start or sit {qs} by {_when(deadline)}"
                entry["text"] = _say([f"{act}: {lead}", act], _odds(q, nm), why)
            else:
                # A close call on the bench has no slot to lock: keep the close-call lead-in, and
                # say what starting him would risk (integration review, 1 Dec 2026).
                entry["text"] = _say(f"Close call: {qs} {healthy_words(q_val)} vs {weakest:.1f} for your weakest starter",
                                     f"{lead} if you start him", why)
        out.append(entry)
    return out, lineup


# ---- Rule 5 with Sleeper's Player AutoSubs -------------------------------------------------
# Sleeper's help article "How does Player AutoSubs work?": a commissioner sets how many AutoSubs a
# team may use a week (league settings "max_subs"; 0 or missing = none). Any starter may have one;
# if he's inactive, his sub moves into the lineup by himself. The sub must qualify for the slot the
# starter sits in, each sub covers one starter, both players' games must be still to come when it
# is set, and once either of them kicks off the pair is locked. Set only in Sleeper's mobile app.


def auto_subs_allowed(settings: dict | None) -> int:
    """How many AutoSubs a team may use this week (0: the league has none)."""
    try:
        return max(0, int(float((settings or {}).get("max_subs") or 0)))
    except (TypeError, ValueError):
        return 0


def sub_must_not_play_first(settings: dict | None) -> bool:
    """The optional league rule "Require AutoSub To Not Play Before Starter": the sub's game must
    kick off at the same time as the starter's or later. OUR READING of Sleeper's undocumented key
    "sub_start_time_eligibility": 0 or missing = no such rule (the sub may play first); any other
    value = same or later only. One line to flip if Sleeper's meaning turns out otherwise."""
    return bool(num((settings or {}).get("sub_start_time_eligibility"), 0))


def _names(players: list[dict]):
    """Short names for one roster's words: the last name ("Travis Etienne Jr." -> "Etienne"), or the
    first and last when two players on the roster share it (suggestions.short_names, the one place)."""
    from suggestions import short_names
    return short_names(p.get("name") for p in players)


# Rule 5's words are for seasoned fantasy managers (owner, 1 Dec 2026: "Concise with maybe some data
# to back it up, not a article"): the decision in one sentence, then the numbers behind it. Never
# how auto-subs, late swap or Sleeper work.
SAY_MAX = 140      # characters; and at most two sentences (tests/test_auto_sub.py holds every variant to it)


class _Named(str):
    """A clause that opens with a player's name: _say leaves its first letter alone."""


def _when(dt: datetime) -> str:
    """A kickoff or deadline as day and time in SAST ("Sun 20:00")."""
    t = sast(dt)
    return f"{t[:3]} {t[-5:]}"


def pct(p: float) -> str:
    """A chance as the page writes it: a whole per cent ("46%")."""
    return f"{round(100 * float(p))}%"


def to_play(p: float, week: int | None = None) -> str:
    """The one wording for a chance of playing, wherever a card, flag, note, Coming weeks or Future
    lineups states it: "46% to play"; with the week where it is not plainly this one ("46% to play
    Week 13"). Never "about 1 in 2" beside it: one number, one wording (owner review, 2 Dec 2026)."""
    return f"{pct(p)} to play" + ("" if week is None else f" Week {week}")


def back_by(p: float, week) -> str:
    """The one wording for a chance of being back by a week: "67% back by Week 15" (week: its number,
    or words such as "the game after")."""
    return f"{pct(p)} back by " + (week if isinstance(week, str) else f"Week {week}")


def injury_words(p: dict) -> str:
    """The listing on a card's injury flag: "Out (Knee)". Hurt in his last game and not ruled on yet
    (hurt_pending): "Listed Out (knee)", as his chip says, never a plain "Out" beside a chance to
    play. The page's opened row says the same (index.html injuryWords)."""
    st, body = p["injury"]["status"], (p["injury"].get("body_part") or "")
    if hurt_pending(p) and AV.expected_out(st):
        from returns import body_words
        return f"Listed {st}" + (f" ({body_words(None, body)})" if body else "")
    return f"{st}" + (f" ({body})" if body else "")


def _doubt_word(b: dict) -> str:
    """Beside the name of a sub in doubt himself: his listing, or "in doubt" when the listing is left
    over from the game he was hurt in (hurt_pending: "Out" would read as ruled out). Never a number:
    an auto-sub line carries none but its deadline (owner, 5 Dec 2026; tests/smoke.mjs)."""
    return "in doubt" if hurt_pending(b) else str(b["injury"]["status"])


HEALTHY = "healthy"   # the one word for a player's number if he plays, wherever a text needs that number


def healthy_words(val) -> str:
    """"12.1 healthy": his value if he plays, in the one wording every built text uses (the page marks
    a player in doubt with an asterisk on his number; no text says "if active" or "if he plays")."""
    return f"{val:.1f} {HEALTHY}" if isinstance(val, (int, float)) else f"{val} {HEALTHY}"


def _odds(q: dict, nm=None, named: bool = True) -> str:
    """The numbers behind a starter in doubt: "Smith 72% to play, 12.1 healthy" (nm: the roster's
    short names, _names; healthy_words)."""
    pp, val = q.get("p_play"), q.get("healthy_pts") or q.get("exp_pts") or 0
    bits = [to_play(pp)] if pp is not None and 0.005 <= pp < 0.995 else []
    bits += [healthy_words(val)] if val else []
    text = ", ".join(bits) or f"listed {q['injury']['status']}"
    return _Named(f"{(nm or _names([q]))(q['name'])} {text}") if named else text


def _say(lead, *data, extra: str | None = None) -> str:
    """One decision sentence, then one sentence of numbers ("; " between them), within SAY_MAX
    characters. `lead` may list shorter forms: with long names the longer lead gives way first,
    then the last numbers. `extra` is one more number, added only when everything else fits."""
    leads = [lead] if isinstance(lead, str) else list(lead)
    data = [d for d in data if d]
    for n in range(len(data), -1, -1):
        rest = "; ".join(data[:n])
        if rest and not isinstance(data[0], _Named):
            rest = rest[0].upper() + rest[1:]
        for i, ld in enumerate(leads):
            text = f"{ld}. {rest}." if rest else f"{ld}."
            if len(text) <= SAY_MAX:
                if extra and i == 0 and n == len(data):          # nothing was given up: room for one more?
                    more = f"{text[:-1]}; {extra}." if rest else f"{text} {extra[0].upper()}{extra[1:]}."
                    if len(more) <= SAY_MAX:
                        return more
                return text
    return _cut(leads[-1], True)


# Words a line never ends on when it is cut, and full stops that belong to a name.
_JOINERS = frozenset("and or vs at for to the a an of with by in on over from is are as than".split())
_NAME_STOPS = frozenset(("Jr.", "Sr.", "St.", "vs.", "Mr.", "Dr."))


def _tidy(text: str) -> str:
    """A cut line without the joining words and punctuation left hanging at its end ("bench Gordon,
    Watson and" -> "bench Gordon, Watson")."""
    words = text.rstrip(" ,;:(–-").split(" ")
    while len(words) > 1 and words[-1].lower().strip(",;:(") in _JOINERS:
        words.pop()
    return " ".join(words).rstrip(" ,;:(–-")


def _cut(text: str, stop: bool) -> str:
    """The last resort, when one clause alone is over SAY_MAX: cut at a word, tidied (_tidy)."""
    room = SAY_MAX - (1 if stop else 0)
    t = text[:room]
    if len(text) > room and not text[room].isspace() and " " in t[room // 2:]:
        t = t[:t.rindex(" ")]
    return _tidy(t).rstrip(".") + ("." if stop else "")


def _sentences(text: str) -> list[str]:
    """A text's sentences, each without its closing full stop. A full stop inside a name ("Jr.",
    "A.J.", an initial) or a number never ends one."""
    out, cur = [], []
    words = str(text or "").split()
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else ""
        name = w in _NAME_STOPS or (w.endswith(".") and (
            ("." in w[:-1] and any(c.isalpha() for c in w)) or (len(w) == 2 and w[0].isupper())))
        if nxt and w[-1] in ".!?" and not name and (nxt[0].isupper() or nxt[0].isdigit() or nxt[0] in "(~<>#+"):
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return [s[:-1] if s.endswith(".") else s for s in out]


def say_cap(*sentences: str, stop: bool | None = None) -> str:
    """The cap as a rule for words written elsewhere (a why, a flag, a note): at most two sentences
    and SAY_MAX characters. A text within the cap comes back as it is. Over it, the last numbers
    give way: a third sentence, then the last sentence's "; " clauses from the end, then that
    sentence; one clause still too long is cut at a word (_cut). `stop`: close with a full stop
    (default: as the text was given). _say composes a card from parts; this holds everything else
    to the same cap, so there is one SAY_MAX and one way to shrink (suggestions.item, future.py,
    cap_flags)."""
    given = " ".join(x.strip() for x in sentences if x and x.strip())
    if not given:
        return ""
    if stop is None:
        stop = given[-1] in ".!?"
    s = [x.split("; ") for arg in sentences if arg and arg.strip() for x in _sentences(arg)][:2]

    def join(parts):
        t = " ".join(c if c[-1:] in "!?" else c + "." for c in ("; ".join(x) for x in parts))
        return t if stop or t[-1] != "." else t[:-1]
    while True:
        text = join(s)
        if len(text) <= SAY_MAX or (len(s) == 1 and len(s[0]) == 1):
            break
        s[-1].pop()
        if not s[-1]:
            s.pop()
    return text if len(text) <= SAY_MAX else _cut(text, stop)


def say_fit(*forms: str, stop: bool | None = None) -> str:
    """The first of these wordings, fullest first, that is within the cap (two sentences, SAY_MAX
    characters); none fits: the last one, capped (say_cap). For a line whose important part would
    be the first to go if it were only cut."""
    forms = [f for f in forms if f and f.strip()]
    if not forms:
        return ""
    return next((f for f in forms if len(f) <= SAY_MAX and len(_sentences(f)) <= 2), None) or say_cap(forms[-1], stop=stop)


def stamp_in_doubt(players: list[dict] | None) -> None:
    """players[].in_doubt (status.in_doubt via player_in_doubt), so the page and the suggestions
    read the rule the planner used instead of keeping a threshold of their own."""
    for p in players or []:
        p["in_doubt"] = player_in_doubt(p)


def cap_flags(players: list[dict]) -> None:
    """Every card's flags within the cap (say_cap), in place: no exception (the note for a player
    hurt in the game just played is composed within it, returns.hurt_text)."""
    for p in players or []:
        for f in p.get("flags") or []:
            if isinstance(f.get("text"), str):
                f["text"] = say_cap(f["text"])


def _sub_pool(players, lineup_ids, used, exclude):
    """Bench players who could be an auto-sub: not in the lineup, not on IR, expected to play,
    not on bye, projected above 0, game still to come, not locked, not already someone's sub."""
    return [b for b in players
            if b["id"] not in lineup_ids and b["id"] not in used and b["id"] not in exclude
            and _available(b) and b["_ko"] and not b.get("locked") and (b.get("exp_pts") or 0) > 0]


AUTO_SUB_SEARCH = 20000   # nodes; the first leaf is the greedy plan, so a cut-off still has one


def _auto_subs(players, slots, lineup, starters, first_lock, settings,
               fixed: dict[int, str] | None = None, exclude: set[str] = frozenset(), now=None):
    """Rule 5 when the league has auto-subs: each starter in doubt gets the best bench player
    Sleeper would accept as his auto-sub, in the slot that makes that sub best, at most max_subs
    of them. Subs are chosen jointly (review, 1 Dec 2026: one at a time left a starter uncovered
    when both could be): most starters covered, then the most valuable ones (his value if he
    plays), then sound subs, then sub points, then the fewest moves. He may trade places with
    another starter to get his slot (both eligible for each other's slot, neither locked): the
    lineup's players and total stay exactly as they were. A sub in doubt himself is used only when
    no sound one fits.
    A bench player whose game has kicked off is never anyone's auto-sub (owner, 26 Dec 2026:
    "Already played players aren't allowed to be selected as auto subs"): the pool and every fit
    read only players still to play (_sub_pool), and we never assume a pair was set.
    Starters left without one (nobody eligible, or no auto-subs left) and questionable bench
    players get the manual late-swap plan (_late_swaps), planned around the auto-subs.
    Returns (entries in roster order, final lineup)."""
    allowed = auto_subs_allowed(settings)
    not_first = sub_must_not_play_first(settings)
    fixed = dict(fixed or {})
    lineup = list(lineup)
    by_id = {p["id"]: p for p in players}
    order = {p["id"]: n for n, p in enumerate(players)}
    in_lineup = {pid for _, pid in lineup if pid}
    cands = sorted((q for q in players if q["id"] in in_lineup and _in_doubt(q)
                    and q["_ko"] and not q.get("locked") and _available(q)),
                   key=lambda q: (-miss_gain(q, None), q["id"]))   # the biggest expected miss first
    pool = _sub_pool(players, in_lineup, set(), exclude)

    def sound(b):
        return sub_sound(b)

    def bkey(b):
        return (sound(b), round(b.get("exp_pts") or 0, 1))

    def fits(q, sl, src):
        return [b for b in src if LU.can_start(b["pos"], sl) and not (not_first and b["_ko"] < q["_ko"])]

    def places(q, lu, pinned):
        """(slot index, the starter he'd trade places with) for each slot he may sit in."""
        a = next(i for i, (_, pid) in enumerate(lu) if pid == q["id"])
        out = []
        for j, sl in enumerate(slots):
            if not LU.can_start(q["pos"], sl):
                continue
            r = None
            if j != a:
                if j in pinned or a in pinned:
                    continue
                r = by_id.get(lu[j][1])
                if r is not None and (r.get("locked") or not LU.can_start(r["pos"], slots[a])):
                    continue
            out.append((a, j, r))
        return out

    def options(q, lu, pinned, used):
        """Every (slot, sub) he could have, best first (sound, points, no move, earlier slot)."""
        out = []
        for a, j, r in places(q, lu, pinned):
            for b in fits(q, slots[j], pool):
                if b["id"] not in used:
                    out.append(((*bkey(b), j == a, -j, -order[b["id"]]), a, j, r, b))
        out.sort(key=lambda o: o[0], reverse=True)
        return out

    # A bench player who has kicked off is never a sub (owner, 26 Dec 2026): the pool holds only
    # players still to play, so a starter whose best bench player has played gets the next live one,
    # else the manual plan or the no-cover card.
    pinned0 = set(fixed)
    free = cands
    room = allowed

    # Joint choice: a small depth-first search (rosters are tiny), best options first.
    best = {"score": None, "plan": {}}
    nodes = [0]

    def score(plan):
        gain = round(sum(miss_gain(s["q"], s["b"]) for s in plan.values()), 3)   # who gets the allowance
        return (len(plan), sum(sound(s["b"]) for s in plan.values()), gain,
                round(sum(round(s["b"].get("exp_pts") or 0, 1) for s in plan.values()), 1),
                sum(s["from"] is None for s in plan.values()))

    def dfs(k, lu, pinned, used, plan):
        nodes[0] += 1
        if k == len(free) or len(plan) >= room:
            sc = score(plan)
            if best["score"] is None or sc > best["score"]:
                best["score"], best["plan"] = sc, {qid: dict(s, lineup=list(lu)) for qid, s in plan.items()}
                best["lineup"] = list(lu)
            return
        q = free[k]
        for _, a, j, r, b in options(q, lu, pinned, used):
            if nodes[0] > AUTO_SUB_SEARCH:
                break
            nlu = list(lu)
            if j != a:   # trade places: the same players, the same total
                nlu[j], nlu[a] = (lu[j][0], q["id"]), (lu[a][0], r["id"] if r else None)
            dfs(k + 1, nlu, pinned | {j}, used | {b["id"]},
                {**plan, q["id"]: {"q": q, "slot": slots[j], "from": slots[a] if j != a else None, "with": r, "b": b}})
        dfs(k + 1, lu, pinned, used, plan)

    dfs(0, lineup, pinned0, set(), {})
    subs = best["plan"]
    lineup = best.get("lineup", lineup)
    used = {s["b"]["id"] for s in subs.values()}
    holder = {s["b"]["id"]: s["q"]["name"] for s in subs.values()}
    full, none = set(), {}       # starters left to the manual plan: no auto-subs left / nobody eligible
    pinned1 = pinned0 | {i for i, (_, pid) in enumerate(lineup) if pid in subs}
    for q in free:
        if q["id"] in subs:
            continue
        could = {o[4]["id"]: o[4] for o in options(q, lineup, pinned1, set())}   # in the final lineup
        if could and len(subs) >= room:
            full.add(q["id"])
        else:   # who would fit, but covers another
            none[q["id"]] = [b for b in players if b["id"] in could and b["id"] in used]
    # Starters left over, and questionable bench players: the manual plan, around the auto-subs
    # (each auto-subbed starter keeps his slot, each sub stays on the bench and backs nobody else).
    keep = set(subs)
    started0 = {pid for _, pid in lineup if pid}      # for the words only: a backup benched to be held
    rest, lineup = _late_swaps(players, slots, lineup, starters, first_lock,
                               fixed={**fixed, **{i: pid for i, (_, pid) in enumerate(lineup) if pid in keep}},
                               exclude=set(exclude) | used, skip=keep,
                               worth={s["q"]["id"]: slot_value(s["q"], s["b"], now)["pts"] for s in subs.values()})
    n_used = len(subs)
    nm = _names(players)
    named = ", ".join(nm(q["name"]) for q in cands if q["id"] in keep)
    for e in rest:
        e["kind"] = "late_swap"
        e["auto_subs_allowed"], e["auto_subs_used"] = allowed, n_used
        qn = nm(e["name"])
        q, bk = by_id[e["player_id"]], e["backup"]
        if e["in_suggested_lineup"] and not bk:
            # No bench player can cover him at all. Say that plainly: never the manual "X plays later
            # but already starts" or "decide before the next lock" text (owner, 1 Dec 2026: "No. Just no.").
            e["later_starter"] = None
        if not e["in_suggested_lineup"]:   # a close call on the bench (a manual swap may have benched him)
            continue
        if bk and e["player_id"] not in full and e["player_id"] not in none:
            continue   # he came into the lineup through a manual swap (never weighed for an auto-sub): its words stand
        # The action first, then his numbers, then why he has no auto-sub (review, 2 Dec 2026: the
        # finding led and the action came last, the first thing a long name dropped).
        why = None
        if e["player_id"] in full:
            e["auto_sub"] = "none_left"
            why = f"auto-subs used on {named}"
        elif e["player_id"] in none:
            e["auto_sub"] = "none_eligible"
            held = none[e["player_id"]]
            if held:   # one sub can cover only one starter
                why = _Named(", ".join(f"{nm(b['name'])} covers {nm(holder[b['id']])}" for b in held))
        late = " without playing first" if not_first else ""     # the league's game-time rule
        if not why and e.get("no_fit") and "auto_sub" not in e:
            why = "no bench player can cover him"   # never weighed for an auto-sub: only what the manual plan found
        # One wording for "nobody on the bench can cover him", in the card's why and the suggestion's
        # title alike (review, 2 Dec 2026: title "no later backup on your bench", why "no bench sub fits").
        nobody = "no bench player can cover him"
        if not bk:
            e["no_cover"] = ("no auto-sub left" if e["player_id"] in full else
                             "his bench cover is taken" if why and e["player_id"] in none else nobody)
        if bk:
            b = by_id[bk["player_id"]]
            bs = nm(b["name"])
            cost = ((f"benching {bs} costs" if e["apply"] and b["id"] in started0 else "that lineup costs")
                    + f" {bk['cost_pts']:.1f}") if bk["cost_pts"] > 0.05 else None
            e["text"] = _say(f"Late-swap {bs} ({b['exp_pts'] or 0:.1f}, {_when(b['_ko'])}) for {qn} at {bk['slot']}",
                             cost, _odds(q, nm), why or f"no auto-sub fits{late}")   # the cost is never the part dropped
        elif e["player_id"] in full or len(subs) >= room:      # no auto-sub left for a free agent either
            # No numbers on an auto-sub league's card (owner, 5 Dec 2026: "Remove the numbers of the auto sub").
            e["text"] = _say(f"Add a later free agent to late-swap for {qn}", why or f"{nobody}{late}")
        else:
            e["text"] = _say(f"Auto-sub a free agent for {qn} by {_when(q['_ko'])}", why or f"{nobody}{late}")

    def base(q):
        return {
            "kind": "auto_sub", "player_id": q["id"], "name": q["name"], "pos": q["pos"],
            "kickoff_utc": q["kickoff_utc"], "kickoff_sast": q["kickoff_sast"], "in_suggested_lineup": True,
            "hours_after_first_lock": (round((q["_ko"] - first_lock).total_seconds() / 3600, 1)
                                       if first_lock else None),
            "inactives_sast": sast(q["_ko"] - INACTIVES_BEFORE),
            "auto_subs_allowed": allowed, "auto_subs_used": n_used, "sub_not_before_starter": not_first,
            "settings": {k: (settings or {}).get(k) for k in
                         ("max_subs", "sub_start_time_eligibility", "sub_lock_if_starter_active")},
            "backup": None, "apply": False, "later_starter": None,
        }

    def sub_card(b):
        return {"player_id": b["id"], "name": b["name"], "pos": b["pos"], "exp_pts": round(b.get("exp_pts") or 0, 1),
                "kickoff_utc": b["kickoff_utc"], "kickoff_sast": b["kickoff_sast"], "in_doubt": not sound(b)}

    auto = {}
    for qid, s in subs.items():
        q, b, r = s["q"], s["b"], s["with"]
        ends = [q["_ko"], b["_ko"]] + ([r["_ko"]] if r is not None and r.get("_ko") else [])
        deadline = min(ends)   # the pair locks at the earlier kickoff; a move, at the partner's too
        doubt = not sound(b)
        qs, bs = nm(q["name"]), nm(b["name"])
        # One action (the sub and the deadline: the pair's earlier kickoff), then the data. No points
        # for the sub here (owner, 4 Dec 2026): his row and the slot's worth already show them.
        sub = bs + (f" ({_doubt_word(b)})" if doubt else "")
        by = f"by {_when(deadline)}"
        if s["from"]:
            lead = ([f"Move {qs} to {s['slot']}, {nm(r['name'])} to {s['from']}; auto-sub {sub} {by}"] if r is not None
                    else []) + [f"Move {qs} to {s['slot']}; auto-sub {sub} {by}"]
        else:
            lead = f"Auto-sub {sub} for {qs} {by}"
        # Just the recommendation and the deadline (owner, 5 Dec 2026: "How can you add two scores to
        # determine the outcome? Two different players. Remove the numbers of the auto sub. Just
        # recommend an auto sub."): no chance, healthy number or spot's worth on the card.
        text = _say(lead, "no sound sub fits" if doubt else None)
        auto[qid] = {**base(q), "slot": s["slot"], "from_slot": s["from"],
                     "swap_with": {"player_id": r["id"], "name": r["name"], "pos": r["pos"]} if r is not None else None,
                     "sub": {**sub_card(b), "in_doubt": doubt},
                     "deadline_utc": iso(deadline), "deadline_sast": sast(deadline), "text": text}
    rest_by = {e["player_id"]: e for e in rest}
    out = [auto.get(p["id"]) or rest_by.get(p["id"]) for p in players]
    return [e for e in out if e], lineup


def _plan_late(players, slots, lineup, starters, first_lock, settings,
               fixed: dict[int, str] | None = None, exclude: set[str] = frozenset(), now=None):
    """Rule 5: auto-subs where the league has them (_auto_subs), else the manual late-swap plan.
    A slight doubt (unlisted, under 10% to miss: status.slight_doubt) keeps only the star: no card
    unless he has an auto-sub or an adopted late swap (review, 5 Dec 2026)."""
    if auto_subs_allowed(settings) > 0:
        out, lineup = _auto_subs(players, slots, lineup, starters, first_lock, settings, fixed=fixed,
                                 exclude=exclude, now=now)
    else:
        out, lineup = _late_swaps(players, slots, lineup, starters, first_lock, fixed=fixed, exclude=exclude)
        for e in out:
            e["kind"] = "late_swap"
    by_id = {p["id"]: p for p in players}
    return [e for e in out if not (e["player_id"] in by_id and slight_doubt(by_id[e["player_id"]])
                                   and e["kind"] != "auto_sub"
                                   and not (e.get("in_suggested_lineup") and e.get("backup") and e.get("apply", True)))], lineup


# ---- A lineup slot's worth with an auto-sub behind its starter -------------------------------
# Sleeper puts the auto-sub in when his starter is inactive, so the SLOT is worth
#   chance he plays x his value if he plays + (1 - chance) x the sub's number
# (the sub's number already carries his own chance). Every view that compares or sums a starter's
# this-week number uses this one function: the lineup choice and its change line and close calls,
# waiver lineup importance and this week's matchup odds. Later weeks, trades, rest of season and the
# league odds beyond this week don't: an auto-sub is a this-week thing.
SLOT_SWITCH_MIN = 0.5   # a lineup reshaped around a possible auto-sub must gain this much over the plain one


def slot_switch_min() -> float:
    """SLOT_SWITCH_MIN, or the derived bar when derived_r6 switches it on (0 reads as any real gain: 1e-6, so a
    level reshape never churns the lineup)."""
    return max(1e-6, float(derived_r6.value("SLOT_SWITCH_MIN", SLOT_SWITCH_MIN)))


def _chance(p: dict) -> float:
    """His chance of playing: the model's, else what his value says (value / value if he plays)."""
    pp = p.get("p_play")
    if pp is None:
        h, e = p.get("healthy_pts"), p.get("exp_pts")
        pp = (e or 0.0) / h if h else 1.0
    return max(0.0, min(1.0, float(pp)))


def lock_played(players: list[dict], live_pts: dict, now: datetime) -> None:
    """Every row whose game has kicked off (gameclock): locked, "live" then "final" GC.GAME_LENGTH
    after kickoff once a feed confirms it (the row's `_conf`, gameclock.state), with Sleeper's points so far. Pre-game matchup context (QB vs defense, the defense
    card: who is out, expected sacks and takeaways) describes a game now under way, so a played row
    doesn't publish it; nothing else reads it (week timing audit D10)."""
    for p in players:
        ko = p.get("_ko")
        if GC.kicked_off(ko, now):
            p["locked"] = True
            p["game_state"] = GC.state(ko, now, p.get("_conf"))
            p.pop("qb_matchup", None)
            p.pop("def_card", None)
            if p["id"] in live_pts:
                p["actual_pts"] = round(float(live_pts[p["id"]] or 0.0), 2)


def known_pts(b: dict, now=None, mean: bool = False) -> float:
    """A player's this-week number as a sub: his projection (median, or mean x chance for sums);
    once his game has kicked off, what is known of him (CLAUDE.md "Games under way or over"):
    final, his points; under way, his points so far plus the unplayed share of his projection."""
    proj = ((b.get("mean_pts") or b.get("healthy_pts") or b.get("exp_pts") or 0.0) * _chance(b) if mean
            else (b.get("exp_pts") or 0.0))
    if b.get("actual_pts") is None or not (b.get("locked") or b.get("game_state")):
        return float(proj)
    import sim   # the one clock for a game under way
    left = 0.0 if b.get("game_state") == "final" else sim.game_left(b.get("kickoff_utc"), now)
    return float(b["actual_pts"]) + left * float(proj)


def slot_value(q: dict, sub: dict | None, now=None) -> dict:
    """The lineup slot q starts in, this week: with an auto-sub, chance x his value if he plays +
    (1 - chance) x the sub's number; without one, his own number. "pts" for the lineup choice (the
    median, CLAUDE.md "Median, not mean"), "mean" where sums are taken."""
    if sub is None:
        mean = (q.get("mean_pts") or q.get("healthy_pts") or q.get("exp_pts") or 0.0) * _chance(q)
        return {"pts": q.get("exp_pts") or 0.0, "mean": mean, "p_play": _chance(q), "sub_id": None}
    pp = _chance(q)
    h = q.get("healthy_pts") or q.get("exp_pts") or 0.0
    m = q.get("mean_pts") or h
    return {"pts": pp * h + (1 - pp) * known_pts(sub, now),
            "mean": pp * m + (1 - pp) * known_pts(sub, now, mean=True),
            "p_play": pp, "sub_id": sub["id"]}


SLOT_SAID_MIN = 0.05   # the slot's worth is said (and counted as a gain) from this many points over his own number


def auto_sub_of(entries) -> dict[str, str]:
    """{starter id: his auto-sub's id} from the rule-5 entries (kind "auto_sub")."""
    return {e["player_id"]: e["sub"]["player_id"] for e in entries or []
            if e.get("kind") == "auto_sub" and (e.get("sub") or {}).get("player_id")}


def lineup_worth(lineup, entries, by_id, now=None) -> float:
    """This week's lineup by slot value (slot_value): what the lineup choice maximises."""
    subs = auto_sub_of(entries)
    return sum(slot_value(by_id[pid], by_id.get(subs.get(pid)), now)["pts"] for _, pid in lineup if pid)


def _valued(p: dict) -> bool:
    """A player the lineup ranks on his points (_score): skill players and QBs our model values."""
    return p["pos"] in SKILL or (p["pos"] == "QB" and bool(p.get("matrix")))


RESHAPE_LOG_ROWS = 8     # derivation logging: the switches kept per round of _plan_week (largest gain first)


def _plan_week(players, slots, starters, first_lock, settings, fixed=None, exclude=frozenset(), now=None, log=None):
    """The lineup and the rule-5 plan, with each slot valued as Sleeper will score it.

    Pass 1 is the plain lineup (each player's own number) and its plan. Without auto-subs that is
    all (byte-identical to the plain lineup). With them, the lineup and the plan depend on each other
    (the sub comes from the bench, and a benched starter is a sub too), so pass 2 asks one question
    of every bench player and every starter, whatever their positions: would starting the one for
    the other, planned by the same rule 5 (_plan_late), make the lineup worth more by slot value
    (lineup_worth)? The best such switch is kept when it gains SLOT_SWITCH_MIN, and the question is
    asked again of the new lineup. Nothing is guessed (review, 2 Dec 2026: valuing a benched player
    in doubt with a third bench player behind him missed his natural sub, the starter he displaces,
    and never worked for a QB): every candidate is the planner's own lineup, plan and total. So it
    covers a bench player in doubt with the starter he displaces behind him, and a sound starter
    worth more as another starter's sub than in his own slot. It ends: each kept switch adds
    SLOT_SWITCH_MIN, and there are never more rounds than slots.
    Rule 5's manual plan can change who starts by itself (a backup benched to be held for a late
    swap); that lineup is then planned once as it stands, because the benched backup may be the
    auto-sub.
    Who may change sides: anyone the lineup ranks on points (not a QB our model can't value:
    _keep_qbs decides him) whose game is still to come; _fill holds the locks (fixed, exclude).
    A switch is only tried when the new lineup has a starter in doubt to cover; without one every
    slot is its own number and the plain lineup is already best.
    log (a list, the board's own call only): each round's switches considered, for the derivation logging
    (ledger_wide "derive", reports/redo_r6_sweep.md section 9): [ids in, ids out, slot-worth gain, kept 0/1], the
    RESHAPE_LOG_ROWS largest gains a round and always the kept one (the current starters re-planned as they stand
    read [], []). Reading it changes nothing."""
    fixed = dict(fixed or {})
    plain = _fill(players, slots, set(starters), fixed=fixed, exclude=exclude)
    swaps, lineup = _plan_late(players, slots, list(plain), starters, first_lock, settings, fixed=fixed,
                               exclude=exclude, now=now)
    if auto_subs_allowed(settings) <= 0:
        return swaps, lineup
    by_id = {p["id"]: p for p in players}
    free = {p["id"] for p in players if not p.get("locked") and p.get("_ko") and _available(p)
            and (_valued(p) or p["pos"] != "QB")}
    doubt = {pid for pid in free if _in_doubt(by_id[pid])}

    def tried(keep):
        """(worth, plan, lineup) with exactly `keep` starting, or None when they don't fit the slots."""
        lu = _fill(players, slots, set(starters), fixed=fixed, exclude=set(exclude) | (set(by_id) - keep))
        if {pid for _, pid in lu if pid} != keep:
            return None
        sw, lu = _plan_late(players, slots, lu, starters, first_lock, settings, fixed=fixed, exclude=exclude,
                            now=now)
        return lineup_worth(lu, sw, by_id, now), sw, lu

    worth = lineup_worth(lineup, swaps, by_id, now)
    planned = {pid for _, pid in plain if pid}
    for _ in slots:
        ids = [pid for _, pid in lineup if pid]
        # The plan's own late swap may have changed who starts (a backup benched to be held): that
        # lineup is planned once as it stands, since the benched backup may now be an auto-sub.
        keeps = [set(ids)] if set(ids) != planned else []
        keeps += [(set(ids) - {y}) | {x["id"]} for x in players if x["id"] in free and x["id"] not in ids
                  for y in ids if y in free]
        best = None
        seen = []
        for keep in keeps:
            got = tried(keep) if doubt & keep else None
            if got and log is not None:     # the re-planned current lineup too ([], []): it can be the kept one
                seen.append((sorted(keep - set(ids)), sorted(set(ids) - keep), round(got[0] - worth, 2), keep))
            if got and got[0] >= worth + slot_switch_min() and (best is None or got[0] > best[0][0]):
                best = (got, keep)
        if log is not None and seen:
            seen.sort(key=lambda x: (-x[2], x[0], x[1]))
            rows = [[i, o, g, int(best is not None and k == best[1])] for i, o, g, k in seen]
            log.append(rows[:RESHAPE_LOG_ROWS] + [x for x in rows[RESHAPE_LOG_ROWS:] if x[3]])
        if best is None:
            break
        (worth, swaps, lineup), planned = best
    return swaps, lineup


def could_sub(q: dict, x: dict, slot: str | None, not_first: bool) -> bool:
    """Whether x, from the bench, could be the auto-sub of q sitting in `slot` (the planner's own
    rule, _sub_pool and _auto_subs.fits; the manual late swap's backups too, with not_first):
    expected to play, game still to come, projected above 0, fits the slot, and (where the league
    says so, and always for a manual late swap) kicks off no earlier than q."""
    return bool(x["id"] != q["id"] and _available(x) and x.get("_ko") and not x.get("locked")
                and (x.get("exp_pts") or 0) > 0 and slot and LU.can_start(x["pos"], slot)
                and not (not_first and q.get("_ko") and x["_ko"] < q["_ko"]))


def attach_slot_values(players, entries, now=None) -> None:
    """Each starter with an auto-sub gets his slot's worth (players[].slot_value, the entry's slot_pts
    and slot_mean). The card's words already say it, inside the numbers sentence (_auto_subs,
    no numbers on the card since 5 Dec 2026), so no text is touched here.
    slot_value["subs_ok"]: everyone else on the roster who could be his auto-sub instead (could_sub),
    so a view that asks "what if the sub started somewhere?" knows who would take over the cover."""
    by_id = {p["id"]: p for p in players}
    for e in entries or []:
        sid = (e.get("sub") or {}).get("player_id") if e.get("kind") == "auto_sub" else None
        q, b = by_id.get(e.get("player_id")), by_id.get(sid)
        if q is None or b is None:
            continue
        sv = slot_value(q, b, now)
        sv = q["slot_value"] = {"pts": round(sv["pts"], 1), "mean": round(sv["mean"], 1),
                                "p_play": round(sv["p_play"], 3), "sub_id": b["id"], "sub_name": b["name"],
                                "subs_ok": [x["id"] for x in players if x["id"] != b["id"]
                                            and could_sub(q, x, e.get("slot"), bool(e.get("sub_not_before_starter")))]}
        e["slot_pts"], e["slot_mean"] = sv["pts"], sv["mean"]


def week_planner(slots, starters, first_lock, settings, fixed=None, exclude=frozenset(), now=None):
    """The board's own lineup choice and rule-5 plan as a function of the roster, for a view that asks
    what this week is worth after a move (waivers.WeekMoves, rule 8). None without auto-subs: every
    slot is then its player's own number and the plain best lineup answers.
    plan(players, also_set=()) runs _plan_week on that roster with this board's slots, locks and
    clock and returns {"worth": lineup_worth, "lineup": [(slot, id)], "entries": the rule-5 entries,
    "subs": {starter id: his auto-sub's id}, "slots": {that starter's id: his slot's worth}}. also_set: ids counted as set in Sleeper's lineup, for
    the tie-breaks that keep Sleeper's starter (a pickup is compared as if I had set him).
    It only reads the players; the board's own call above is not touched by it."""
    if auto_subs_allowed(settings) <= 0:
        return None
    fixed, exclude, starters = dict(fixed or {}), set(exclude or ()), list(starters or [])

    def plan(players, also_set=()):
        ids = {p["id"] for p in players}
        entries, lineup = _plan_week(players, slots, starters + [x for x in also_set if x not in starters],
                                     first_lock, settings, fixed={i: pid for i, pid in fixed.items() if pid in ids},
                                     exclude=exclude & ids, now=now)
        by_id, subs = {p["id"]: p for p in players}, auto_sub_of(entries)
        return {"worth": lineup_worth(lineup, entries, by_id, now), "lineup": lineup, "entries": entries, "subs": subs,
                "slots": {q: slot_value(by_id[q], by_id[b], now)["pts"] for q, b in subs.items()
                          if q in by_id and b in by_id}}
    return plan


def planner_player(pid, name, pos, team, exp_pts, game, injury=None, healthy_pts=None, mean_pts=None,
                   p_basis=None) -> dict:
    """A player who is not on the roster (a waiver pickup), in the shape the planner reads: his
    number this week (chance of playing x value), his value if he plays, his listing and his team's
    game this week (Data.games' entry, None on a bye), as the roster's own players carry them.
    He is on the bench of the roster he is added to; the planner decides the rest."""
    g = game or {}
    ko = g.get("kickoff")
    exp = float(exp_pts or 0.0)
    h = float(healthy_pts or 0.0) if (healthy_pts or 0.0) >= exp else exp
    return {"id": pid, "name": name, "pos": pos, "team": team, "slot": "BN", "on_ir": False,
            "bye": ko is None, "inactive": False, "locked": False,
            "opp": g.get("opp"), "home": g.get("home"), "game_id": g.get("game_id"),
            "kickoff_utc": iso(ko) if ko else None, "kickoff_sast": sast(ko) if ko else None,
            "weekday_et": g.get("weekday_et"),
            "injury": {"status": None, "body_part": None, "practice": None, **(injury or {})},
            "exp_pts": exp, "healthy_pts": h, "mean_pts": mean_pts, "p_play": (exp / h if h else 1.0),
            "p_basis": p_basis, "matrix": {"value": exp}, "flags": [], "_ko": ko}


def _bye_grid(d: Data, players: list[dict], week: int, starters: set[str]) -> dict:
    weeks = list(range(week, LAST_REG_WEEK + 1))
    rows, clashes = [], []
    for p in players:
        cells = []
        for w in weeks:
            g = d.games.get((p["team"], w)) if p["team"] else None
            cells.append({"week": w, "bye": g is None,
                          "opp": None if g is None else (g["opp"] if g["home"] else "@" + g["opp"])})
        rows.append({"player_id": p["id"], "name": p["name"], "pos": p["pos"], "team": p["team"],
                     "starter": p["id"] in starters, "cells": cells,
                     "playoffs": [c for c in cells if c["week"] >= 15]})
    for i, w in enumerate(weeks):
        out = [r for r in rows if r["starter"] and r["cells"][i]["bye"]]
        if len(out) >= 2:
            clashes.append({"week": w, "players": [r["name"] for r in out],
                            "text": f"Week {w}: {', '.join(r['name'] for r in out)} share a bye"})
    return {"weeks": weeks, "rows": rows, "clashes": clashes}
