"""Our own projection: built without Sleeper's projection anywhere (stdlib only).

The owner's goal (Nov 2026): stop depending on Sleeper in model training, so that in
time the board runs only on our projection. This module never reads Sleeper's
projection: not as a factor, not in a prior, not in calibration and not in selection
(`clean_row` strips every field named or derived from it before the model sees a row;
tests/test_own_model.py poisons those fields to prove it). Sleeper's number stays on
the board only as a display-only benchmark.

Structure, per position (QB, RB, WR, TE, K, DEF each fitted on its own rows):
  1. Inputs, all known before kickoff:
     - the matrix's own factors (volume model, last-4, expected points from usage, red
       zone and goal line, snaps, implied points, spread/total, opponent allowed,
       vacated volume, coach lean, depth chart, weather, PFR efficiency, QB components);
     - history (`History`, nflverse weekly stats): this season's and last season's
       points a game with their game counts, a shrunk blend of the two, the last two
       games, non-touchdown points and touchdowns a game, games missed in a row before
       this week (returners), and draft capital and years in the league (low-history
       players and rookies);
     - availability-adjusted components (`team_context`): each back's expected share of
       his team's RB carries, and each receiver's share of its targets, renormalised
       over the teammates expected to play (each weighted by his chance of playing), x
       team volume, x his own points per carry and per target. A teammate listed Out
       moves volume to those left; a starter coming back takes it back.
  2. Ridge regression on standardised inputs (the data policy's ramp weights, only
     games the player played), as matrix.fit.
  3. The median: an offset per projection bin from training rows of this season and
     last (MAE is minimised by the median; fantasy points are skewed). CALIB_MODE picks
     the step offsets or a monotone mode; live is "interp" (reports/research_offsets.md).
  4. QB: a QB who isn't the expected starter gets his backup share (qb_proj.own_value).

Value = chance of playing x (ridge + median offset). Every input's points are shown.

    own = OwnModels(training_rows, current)        # rows from matrix.week_rows (+ add_fields)
    v, contrib = own.predict(row)                 # value if he plays, factor points

Switch (`data/own_switch.json`, every position off by default): when a position is on,
the board uses this model's value for that position (see `use_own`).
"""
from __future__ import annotations

import bisect
import gzip
import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

import derived_calib as _DC
import derived_kdef as DK
import healthy_share as HS
import status as AV

ROOT = Path(__file__).resolve().parent.parent
SWITCH = ROOT / "data" / "own_switch.json"

# Fields named or derived from Sleeper's projection. clean_row drops all of them, and
# any key containing "sleeper" other than the id (a key, not a number).
SLEEPER_FIELDS = {"sleeper", "sleeper_pts", "sleeper_proj", "sl_proj", "proj_sleeper"}
ID_FIELDS = {"sleeper_id"}

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
SKILL = ("RB", "WR", "TE")

# --- inputs per position (no Sleeper) ---------------------------------------
_SKILL_BASE = ["vol", "recent", "xfp", "rz", "gl", "implied", "coach", "depth1", "depth3p", "short_rest",
               "wind", "cold", "committee", "yac", "broken", "drops", "li", "spread", "total", "opp_allowed",
               "vacated", "snap4", "snap_x_imp", "opp_x_imp"]
_HIST = ["om_ppg", "om_g", "om_ppg_prev", "om_shr", "om_l2", "om_ntd", "om_td", "om_miss", "om_back",
         "om_rookie", "om_pick", "om_yrs"]
_CTX = ["om_csh", "om_tsh", "om_xcar", "om_xtgt", "om_xpts", "om_xpts_imp", "om_lead"]
# Adopted 27 Nov 2026 on the sound-and-not-harmful path (reports/own_model_exp2.json, greedy per
# position): conditional shares when a core teammate is out (_c), QB-specific team volume and catch
# rate (_q; both: _cq), QB-quality inputs at RB.
_CTX_CQ = ["om_csh_c", "om_tsh_c", "om_xcar_cq", "om_xtgt_cq", "om_xpts_cq", "om_xpts_imp_cq", "om_lead"]
_CTX_Q = ["om_csh", "om_tsh", "om_xcar_q", "om_xtgt_q", "om_xpts_q", "om_xpts_imp_q", "om_lead"]
_QB_IN = ["qb_good", "qb_good_delta", "qb_up", "om_qbdown", "om_newqb"]
# Part B (27 Nov 2026, sound path, greedy per position; reports/own_model_breakout.json): snap share
# step-up (all), RB usage step-up, efficiency and Kalman levels of points and opportunities, WR Kalman
# opportunities, acclimation ramp, team pass-rate shift and hot form (trigger x size).
_TR_RB = ["om_b_snap_step", "om_b_step", "om_b_kal", "om_b_eff", "om_b_kalo", "om_b_kalo_ad"]
_TR_WR = ["om_b_snap_step", "om_b_kalo", "om_b_kalo_ad", "om_b_new_ramp", "om_b_rook_ramp",
          "om_t_pass_rate", "om_t_pass_rate_x", "om_t_form_hot", "om_t_form_hot_x"]
_TR_TE = ["om_b_snap_step"]
# FantasyPros expert ranks, dated (research 29 Nov 2026, reports/research_2026_11_29.md; scripts/ecr_hist.py):
# weekly (log rank, its square, 1/rank, unranked), rest of season (the same) and preseason (log rank,
# unranked, faded by games played). Adopted on the 2-SE path, the set per position chosen rolling-origin:
# RB/WR all three, TE weekly. A row without a usable scrape runs on the model without them (NEEDS).
# Restored 7 Dec 2026 (owner: "Include it then. Everywhere it helps"; reports/research_ranks_back.md) with a
# freshness gate: at RB and WR the ranks are used only when the weekly scrape is at most RANK_FRESH_DAYS days
# before his game's date (a midweek build reads last week's scrape, and served that way every ungated form loses:
# RB -2.27%, WR -1.87%); TE is ungated (its ranks still gain a week old). Gated: RB +1.55% (z 5.7), WR +1.44%
# (z 7.1); TE ungated +1.66% (z 6.1), rolling origin 2021-26.
_ECR_WK = ["ecr_wk_l", "ecr_wk_l2", "ecr_wk_inv", "ecr_wk_na"]
_ECR_ROS = ["ecr_ros_l", "ecr_ros_l2", "ecr_ros_inv", "ecr_ros_na"]
_ECR_PRE = ["ecr_pre_l", "ecr_pre_na", "ecr_pre_fade"]
_ECR = _ECR_WK + _ECR_ROS + _ECR_PRE
ECR_AGE = "ecr_wk_age"          # days from the weekly scrape to his game's date (a row field, never an input)
RANK_FRESH_DAYS = 3             # the freshness gate: a weekly scrape at most this many days before the game
RANK_GATED_POS = frozenset({"RB", "WR"})   # positions whose rank model needs a fresh scrape (TE: any usable one)
# Dated news (research 1 Dec 2026, reports/research_2026_12_01.md; scripts/news.py, add_news): a returner
# whose absence was an injury (nflverse injury reports and weekly rosters say so) and that x his level.
# Adopted at RB and WR on the sound path (RB +0.08%, WR +0.15% z 2.8; returners +2.5% / +1.6%); TE level.
_NEWS_IN = ["nw_r_inj", "nw_r_inj_shr"]
# The backfield (research Dec 2026, reports/research_rb_2026_12.md; scripts/research_rb.py): the experts'
# view of the team's backs this week (his share of the backs' 1/weekly rank) and last game's snap jump
# (0 for a returner). RB's gap to the matrix is in ranking the backups, not their level.
_RB_IN = ["om_rb_esh", "om_b_snap_jump"]
# Return points a game (league points history, reports/league_points_build.md): WR only, beside the league-scored
# history (+1.68% with it, +1.29% without; RB gains nothing more, TE level).
_WR_IN = ["om_ret"]
FEATURES = {
    "RB": _SKILL_BASE + _HIST + _CTX_CQ + _QB_IN + ["om_qvol", "om_qcr"] + _TR_RB + _ECR + _NEWS_IN + _RB_IN,
    "WR": _SKILL_BASE + _HIST + _CTX_CQ + _TR_WR + _ECR + _NEWS_IN + _WR_IN,
    "TE": _SKILL_BASE + _HIST + _CTX_Q + _TR_TE + _ECR_WK,
    # QB: the matrix's own QB inputs. History made QBs worse (-0.6% to -0.8% pooled 2021-26):
    # qb_proj's components already carry it.
    "QB": ["recent", "xfp", "implied", "coach", "wind", "short_rest", "li", "spread", "total", "opp_allowed",
           "rec_out", "qb_own", "qb_start"],
    # K: + expected points a field-goal try and implied squared (research Dec 2026, sound path; add_k)
    "K": ["model", "implied", "dome", "wind", "cold", "om_k_imp2", "om_k_ppa"],   # om_k_*: _K_IN
    "DEF": ["model", "opp_implied", "wind", "def_nq_late"],
}
# Strong wind as a step (research, 16 Dec 2026; reports/research_strong_wind.md): OFF. om_w15 = 1 when the row's
# wind is W15_MPH or more (derived in value() from `wind`, so no stored field and no FIELDS_VERSION change; a dome
# or closed roof reads wind 0). On the served numbers the mean in outdoor wind 15+ is 1.9 points high at QB (z -2.0)
# and 1.0 low at DEF (z 2.1) given the number; the linear `wind` input does not carry it. Registered primaries
# (qb_w15, def_w15), rolling origin 2021-26: QB +0.02% (z 0.2), wind rows +1.25% (z 1.7); DEF +0.02% (z 0.2), wind
# rows +0.38% (z 0.5): level, the sound path only. A switch changes on the owner's word: WIND15_POS = ("QB", "DEF")
# turns it on (the first build after must be a full one: cached fits carry the old input list).
W15 = "om_w15"
W15_MPH = 15.0
WIND15_POS: tuple = ()


def wind15_features(features: dict, on=None) -> dict:
    """`features` with om_w15 appended at the positions in `on` (default: the switch, WIND15_POS)."""
    on = WIND15_POS if on is None else on
    return {p: (list(n) + [W15] if p in on and W15 not in n else n) for p, n in features.items()}


FEATURES = wind15_features(FEATURES)
# Share of the team's work inside the 10 (research, 18 Dec 2026; reports/research_rz_weight.md; owner, 15 Dec 2026:
# "Goal line/red zone work/targets need to be in the model, but likely as a small-ish input. The weight should be
# investigated/determined"). `rz10`: an RB's share of his team's inside-10 carries, a WR's or TE's of its inside-10
# targets (matrix.inside10_share). OFF. Rolling origin 2021-26 as a Base input beside rz and gl: RB +0.03% (z 0.5),
# heavy users +0.10% (z 1.0), weight +1.27 points per unit of share; TE 0.00% (z 0.2), +0.92; both sound path only.
# WR is worse (-0.06%, z -2.5): never list WR without a new test. A position listed here needs, before the first
# build: FIELDS_VERSION bumped, the play-by-play aggregates refetched with the inside-10 keys, data/training
# repacked with rz10 and the Blend's stores rebuilt (the champion member reads the Base inputs). The tested window
# was his last 8 played games; week_rows passes the role window (about 4), so re-test on it before switching on.
RZ10 = "rz10"
RZ10_POS: tuple = ()


def rz10_features(features: dict, on=None) -> dict:
    """`features` with rz10 appended at the positions in `on` (default: the switch, RZ10_POS)."""
    on = RZ10_POS if on is None else on
    return {p: (list(n) + [RZ10] if p in on and RZ10 not in n else n) for p, n in features.items()}


FEATURES = rz10_features(FEATURES)
# Time of season (research, 16 Dec 2026; reports/research_time_of_season.md): ON at DEF (owner, 16 Dec 2026:
# "Switch on now. Rescore in January"). The one phase effect with a
# usable live form: a defence whose team is eliminated scores about 1.2 under the number in Weeks 13-17 (z -2.2).
# `elim_late` is the matrix's stored row field (Week 13+ and team_state "eliminated"), so no new field, no
# FIELDS_VERSION change and no Blend store rebuild (DEF is not a Blend position). As a Base input, rolling origin
# 2021-26: +0.16% (z 0.9), eliminated rows +4.05% (z 2.2, n 189), 2026 z -0.5 (no late 2026 rows graded yet): a
# registered diagnostic, sound path by the letter. A switch changes on the owner's word: ELIM_LATE_POS = ("DEF",)
# (the first build after must be a full one: cached fits carry the old input list).
ELIM_LATE = "elim_late"
ELIM_LATE_POS: tuple = ("DEF",)


def elim_late_features(features: dict, on=None) -> dict:
    """`features` with elim_late appended at the positions in `on` (default: the switch, ELIM_LATE_POS)."""
    on = ELIM_LATE_POS if on is None else on
    return {p: (list(n) + [ELIM_LATE] if p in on and ELIM_LATE not in n else n) for p, n in features.items()}


FEATURES = elim_late_features(FEATURES)
# The Base WR model without its red-zone inputs (research, 22 Dec 2026; reports/research_wr_fit_tests.md; first seen
# as a diagnostic in research_rz_weight.md): OFF. Registered primary, rolling origin 2021-26: WR's Base number is
# better without rz and gl, +0.05% (z 2.1), every season won or tied, 2026 +0.04% (z 1.6): the small-win path
# (expected realised +0.007%); rz takes the wrong sign at WR and the role is read through expected points and
# touchdown history. The served WR number is level (-0.00%, z -0.3): the Base model reaches it only through the
# leans. No stored field changes (rz and gl stay on the rows; RB, TE and the Blend's members read them), so no
# FIELDS_VERSION change by itself, but the walk-forward file's WR champion numbers were made with them: before a
# switch-on rebuild them (and the WR starters' flags they rank) and push to `blend-train` on the owner's word. A
# switch changes on the owner's word: WR_NO_RZ = True (the first build after must be a full one: cached fits carry
# the old input list).
WR_NO_RZ = False
NO_RZ_DROPS = ("rz", "gl")


def no_rz_features(features: dict, on=None) -> dict:
    """`features` with WR's rz and gl left out when `on` (default: the switch, WR_NO_RZ); other positions as given."""
    on = WR_NO_RZ if on is None else on
    return {p: ([x for x in n if x not in NO_RZ_DROPS] if on and p == "WR" else n) for p, n in features.items()}


FEATURES = no_rz_features(FEATURES)
LABELS = {
    "om_ppg": "Points a game this season", "om_g": "Games this season", "om_ppg_prev": "Points a game last season",
    "om_shr": "Points a game, this and last season (shrunk)", "om_l2": "Last two games",
    "om_ntd": "Non-touchdown points a game (last 6)", "om_td": "Touchdowns a game (last 8)",
    "om_miss": "Games missed in a row", "om_back": "Back from an absence", "om_rookie": "Rookie",
    "om_pick": "Draft capital (log pick)", "om_yrs": "Years in the league",
    "om_csh": "Share of RB carries among those expected to play", "om_tsh": "Share of targets among those expected to play",
    "om_xcar": "Expected carries (availability-adjusted)", "om_xtgt": "Expected targets (availability-adjusted)",
    "om_xpts": "Component points (carries x pts/carry + targets x pts/target)",
    "om_xpts_imp": "Component points x team implied", "om_lead": "Lead back/receiver among those expected to play",
    "player_effect": "His own results against our number so far",
    "calib": "Median calibration", "qb_backup": "Not the expected starter: backup share",
    "def_nq_late": "Opponent's new starter: no career start, a late pick",
    "ecr_wk_l": "Expert rank this week (log)", "ecr_wk_l2": "Expert rank this week (log, squared)",
    "ecr_wk_inv": "Expert rank this week (1/rank)", "ecr_wk_na": "Not in this week's expert ranks",
    "ecr_ros_l": "Expert rest-of-season rank (log)", "ecr_ros_l2": "Expert rest-of-season rank (log, squared)",
    "ecr_ros_inv": "Expert rest-of-season rank (1/rank)", "ecr_ros_na": "Not in the rest-of-season ranks",
    "ecr_pre_l": "Preseason expert rank (log)", "ecr_pre_na": "Not in the preseason ranks",
    "ecr_pre_fade": "Preseason expert rank, fading with games",
    "nw_r_inj": "Back from an injury absence (report or reserve list)",
    "nw_r_inj_shr": "Back from injury x his level",
    "om_k_ppa": "Expected points a field-goal try (distance mix x his accuracy)",
    "om_k_imp2": "Team implied points, squared",
    "om_w15": "Wind 15 mph or more",
    "elim_late": "Team eliminated, Week 13 on",
    "om_rb_esh": "Experts' share of the backfield (1/weekly rank among his team's backs)",
    "om_b_snap_jump": "Snap share last game minus the 3 before",
    "om_ret": "Kick and punt return points a game",
}
# Inputs a row must have for the model that uses them; without them (no dated scrape, or at RB/WR a scrape
# older than RANK_FRESH_DAYS: rank_fresh) the row is predicted by the same model fitted without those inputs.
# Only rows with every one of them train the model with them (any usable scrape, fresh or not).
NEEDS = frozenset(_ECR + ["om_rb_esh"])
# Other people's rankings (FantasyPros weekly, rest-of-season, preseason, and anything built from them): an input
# only through NEEDS, so a row without a fresh scrape never reads one. Checked at import and in the tests.
RANK_FIELDS = frozenset(_ECR + ["om_rb_esh"])
assert all((RANK_FIELDS & set(v)) <= NEEDS for v in FEATURES.values()), "a rank input outside NEEDS"
# How a rank input reads in a factor table that leaves the model (the board, the ledger, the wrap): its
# points stay so the table still sums to the number, its value and the rank in its label never (owner's
# rule: expert ranks are model inputs, shown nowhere on the page and never as a number outside the Draft board).
RANK_LABEL = "Expert view"


def rank_safe(factors):
    """A copy of a factor table ([{"factor", "label", "value", "points"}, ...]) with every rank input's
    value dropped and its label plain (RANK_LABEL); every other row, and every row's points, unchanged.
    None stays None."""
    if factors is None:
        return None
    return [{k: v for k, v in c.items() if k != "value"} | {"label": RANK_LABEL}
            if isinstance(c, dict) and c.get("factor") in RANK_FIELDS else c for c in factors]


def rank_free(pos: str) -> list[str]:
    """The position's inputs without the NEEDS ranks: the model every row without a fresh scrape runs on, and the
    only champion the feature store can hold (its audit bans rank names; the blend's export champion)."""
    return [n for n in FEATURES.get(pos, []) if n not in NEEDS]
# Defaults when a value is missing (never a Sleeper fallback).
DEFAULTS = {"snap4": 0.6, "opp_allowed": 1.0, "om_pick": math.log(260), "om_yrs": 3.0,
            "om_k_ppa": 2.97}   # om_k_ppa: the league's mean points a try, 2021-26 (no kick history)
# Fill chains: a missing input takes the first present one (all ours).
FALLBACK = {"xfp": ("vol", "recent", "om_shr"), "recent": ("vol", "om_shr"), "qb_own": ("recent",),
            "om_ppg": ("om_shr",), "om_ppg_prev": ("om_shr",), "om_l2": ("recent", "om_shr"),
            "opp_x_imp": ("om_opp_x_imp",)}

RIDGE = {"QB": 1.0, "RB": 1.0, "WR": 1.0, "TE": 1.0, "K": 1.0, "DEF": 1.0}


def ridge(pos: str) -> float:
    """The ridge a position's fit reads: RIDGE[pos], or the derived value behind derived_calib's switch
    (off: today's). Fits and every cache fingerprint read this, never RIDGE directly."""
    return _DC.get("own_model.RIDGE", RIDGE.get(pos, 1.0), pos)
# How each position's shown number is fitted (the mean, mean_pts, is the ridge fit in every mode):
#   "mean_shift"  ridge on squared error, then the median shift (CALIB_MODE);
#   "median"      a direct median fit: least absolute deviation on the same inputs with the same ridge
#                 structure (fit_median), no shift on top.
# RB, WR and TE are on the median fit, adopted on the sound path (owner, 3 Dec 2026: we are graded on
# absolute error, so fit absolute error; reports/research_median_fit.md). The evidence, as it is:
#   - the three together +0.36% (z 3.4, all six seasons); expect about +0.3% realised;
#   - TE +0.67% (z 2.5), but TE was selected on the same rows as the probe: 2024-26 alone +0.35%
#     (z 1.0), and the gain is on tight ends projected under 6, not among starters;
#   - RB +0.39% (z 1.8; 2026 z -0.7), WR +0.24% (z 1.8); every event subset z >= -1.
# QB stays (-0.24%, z -1.1 fails the path); K and DEF are level and stay.
# A median position's two models (with and without its NEEDS inputs) are both the median fit (since 5 Dec
# 2026 the rank-free median fit is level or better than the mean fit + shift; reports/research_ranks_back.md).
# Watch: rows where the median number is 3+ points under the mean (top of the range).
FIT_MODES = ("mean_shift", "median")
FIT_MODE = {"QB": "mean_shift", "RB": "median", "WR": "median", "TE": "median", "K": "mean_shift",
            "DEF": "mean_shift"}
LAD_EPS = 0.25      # points: a miss smaller than this counts as this size in the working weight
LAD_ITERS = 30      # reweighting passes from the ridge solution (the tested count; last-pass moves < 0.01)
# Player effect (reports/research_player_effect.md, 3 Dec 2026): after everything else, the shown number
# of a switched position moves by n / (n + PE_K) x (the player's mean residual - his position's), where
# a residual is actual - the champion's walk-forward shown number (before this effect) in a graded game
# strictly before the row's week, this season (weight 1) or last (PE_PAST_W); n is the sum of the
# weights. Residuals come from the packed walk (PE_PACK; research_player_effect.py pack, numpy,
# offline). No pack, a pack made under another model, or no games for the player: no effect (0).
# WR passed protocol.verdict on the small-win path (+0.30%, z 2.8, six of six seasons; expect about
# +0.05% realised); RB, TE and QB were pre-named secondary cells and did not pass.
# The mean (mean_pts), the ranges and the neutral-game value are NOT moved: the test was the shown
# number's absolute error (mean_of takes the effect back out).
# Every position is OFF (owner, 4 Dec 2026: "Not immediate adoption. Just testing for now"): WR is under
# test, including a pre-registered banded version (reports/registry/player_effect_banded.json).
PLAYER_EFFECT = {"QB": False, "RB": False, "WR": False, "TE": False, "K": False, "DEF": False}
PE_K = 30.0          # games of "no effect" in the shrinkage (as eb30; 15 and 60 were diagnostics, not choices)
PE_PAST_W = 0.7      # a last-season game against a this-season one (the data policy's past-season weight)
PE_FACTOR = "player_effect"
PE_PACK = ROOT / "data" / "training" / "player_effect.json.gz"
FIT_FALLBACK = "mean_shift_fallback"   # the label of a median position served by the mean fit + shift
CALIB_EDGES = (3, 5, 7, 9, 12, 15, 20)
CALIB_POS = ("QB", "RB", "WR", "TE", "DEF")   # median offsets (MAE); K: none (see report)
CALIB_MIN = 30
# How the median offset depends on the ridge value (code review OM-4; reports/research_offsets.md):
#   "step"      one offset per CALIB_EDGES bin (a jump at each edge can reverse two players' order);
#   "interp"    the bins' calibrated medians (bin centre + median offset, made non-decreasing by
#               pool-adjacent-violators) joined by straight lines;
#   "isotonic"  L1 isotonic regression of actual points on the ridge value (pool-adjacent-violators
#               on block medians, blocks of CALIB_ISO_BLOCK rows or more), joined by straight lines.
# Every mode but "step" is non-decreasing in the ridge value: a higher raw value never ends lower.
# Outside the first and last knot the offset is held flat (slope 1).
# Not adopted (2 Dec 2026, reports/research_offsets.md): no mode passes the 2-SE path at any
# position; "interp" would pass the sound path only if the owner accepts its reason. The live
# default stayed "step" until the owner accepted it on 2 Dec; live is now "interp" (below).
CALIB_MODES = ("step", "interp", "isotonic")
CALIB_MODE = "interp"   # adopted on the sound path (owner, 2 Dec 2026; reports/research_offsets.md)
CALIB_ISO_BLOCK = CALIB_MIN    # rows in each starting block of the isotonic mode

# History constants
SHRINK_K = 3.0                 # games of position prior in om_shr
PREV_W = 0.5                   # last season's games count half
PRIOR_PPG = {"QB": 10.0, "RB": 5.0, "WR": 5.0, "TE": 4.0}
FORM_HL = (1, 2, 3, 4)         # half-lives (games) of the exponentially weighted form inputs
PPC_PRIOR, PPT_PRIOR = {"RB": 0.6, "WR": 0.7, "TE": 0.6, "QB": 0.6}, {"RB": 1.5, "WR": 1.8, "TE": 1.6, "QB": 1.0}

# Derived priors (redo R4, owner 23 Dec 2026: "It must be derived from data"; reports/redo_r4_base_priors.md): ON.
# Each prior read per position on rolling-origin walks (2021-25, 2026 held out), by cell; R4_VALUES holds the values
# that passed the sound path, per constant and position (PRIOR_PPG, PPC_PPT and COND_CORE as a scale on today's numbers). On,
# a row of that position reads its value everywhere the constant is read (r4); a position not listed, and every
# position while off, reads the constants above, so the fields are unchanged key for key. RB, WR and TE values change
# fields the Blend's stores read: switching on needs a FIELDS_VERSION bump and rebuilt stores first (the owner's
# word), and fsg/player.py's own reads of SHRINK_K and PREV_W moved to r4. K's PREV_W touches only the Base K model.
DERIVED_R4 = True     # owner, 23 Dec 2026 (option card: "Fold into current rebuild"); FIELDS_VERSION 19, reports/share_split_r4_rebuild.md
R4_VALUES: dict = {
    # TE's two derived values (SHRINK_K 2, PREV_W 0.625) are NOT served (owner, 23 Dec 2026: "Drop TE's two values"):
    # level on the Base model, but the served TE number lost 0.06% with them (z -2.4, 1 of 6 seasons; with the share
    # split -0.04%, z -1.5: under the sound path's bar). reports/share_split_r4_rebuild.md. TE reads today's 3 and 0.5.
    "SHRINK_K": {},                                         # games of position prior in om_shr (today 3)
    "PREV_W": {"RB": 0.3125},                               # last season's games (today 0.5)
    "PPC_PPT": {"RB": 0.75},                                # x today's points a carry / a target priors
    "COND_K": {"WR": 0.75},                                 # games of pro-rata share (today 3)
    "COND_CORE": {"WR": 1.25},                              # x today's core-teammate bars (10% targets, 30% carries)
    "PART_N": {"WR": 12},                                   # team's last games in the share denominator (today 4)
}


def r4(name: str, pos: str | None, on: bool | None = None):
    """The prior `name` for a row of `pos`: its derived value when the switch is on and one is listed, else today's
    constant (PRIOR_PPG, PPC_PPT and COND_CORE: the scale, 1.0 today)."""
    v = R4_VALUES.get(name, {}).get(pos) if (DERIVED_R4 if on is None else on) else None
    if v is not None:
        return v
    return 1.0 if name in ("PRIOR_PPG", "COND_CORE", "PPC_PPT") else globals()[name]

# Derived input shapes (derive-input-shapes, owner 23 Dec 2026: "It must be derived from data";
# reports/derive_input_shapes.md): OFF. Windows and caps that build om_* inputs, each read per position on
# rolling-origin walks 2021-26 (nested walk-forward path, registry reports/registry/derive_input_shapes_20270102.jsonl);
# SHAPES_VALUES holds the values whose registered primary passed the sound path (none is a measured gain: Base MAE
# moved -0.04% to +0.01%). On, a row of a listed position reads its value (shape); every other position, and every
# position while off, reads the constants below, so the fields are unchanged key for key. Every value changes fields
# the Blend's stores read: switching on needs a FIELDS_VERSION bump, rebuilt stores and the owner's word
# (tests/test_derived_shapes.py refuses ON at FIELDS_VERSION 22). USAGE_WINDOW passed too (RB 3, WR 8, TE 7) but is
# not wired: it sets the team's usage denominator, so a per-position window mixes values no walk measured.
NTD_WINDOW = 6          # games in om_ntd (non-touchdown points)
TD_WINDOW = 8           # games in om_td (touchdowns)
TREND_L3_WINDOW = 3     # trend()'s recent games (b_step, b_snap_step and the other b_* "last 3" inputs)
MISS_CAP = 8            # om_miss: games missed in a row, capped
YRS_CAP = 12            # om_yrs: years since his draft, capped
DERIVED_SHAPES = False
SHAPES_VALUES: dict = {
    "NTD_WINDOW": {"RB": 4, "WR": 16, "TE": 18},
    "TD_WINDOW": {"TE": 10},
    "TREND_L3_WINDOW": {"WR": 4},               # season guard if on: 2026, z -2.24
    "MISS_CAP": {"WR": 9, "TE": 3},             # season guard if on: TE 2025, z -2.33
    "YRS_CAP": {"RB": 9},
}


def shape(name: str, pos: str | None, on: bool | None = None):
    """The input shape `name` for a row of `pos`: its derived value when DERIVED_SHAPES is on and one is listed, else
    today's constant."""
    v = SHAPES_VALUES.get(name, {}).get(pos) if (DERIVED_SHAPES if on is None else on) else None
    return globals()[name] if v is None else v

# QB-specific team volume and catch rate (History.qb_index): who throws changes how much the
# team throws and how often his targets are caught (Richardson's IND: 27 passes a game, TEs
# caught 45%; Jones's: 32 and 67%).
QB_MIN_ATT = 10          # a start: 10+ attempts ...
QB_START_SHARE = 0.8     # ... and 80%+ of the team's attempts (as qb_quality.START_SHARE)
QB_K = 8.0               # starts of the prior in his volume indices
QB_K_CR = 120.0          # expected catches of the prior in his catch-rate index (~185 targets)
# Expected catches of his overall rate in his rate by position. Adopted (27 Nov 2026, sound path):
# RB by position; WR and TE on his overall rate (TE's own rate was worse: own_model_exp2.json).
QB_K_POS = {"RB": 40.0, "WR": 1e9, "TE": 1e9}
QB_DECAY = 0.75          # weight of a start a season earlier
QB_MAX_STARTS = 50
QB_PRIOR_STARTS = 8      # the prior: what QBs did in their first 8 starts, by draft group
QB_CAP = {"vol": (0.75, 1.30), "cr": (0.75, 1.25)}
# Derived QB priors (owner, 22-23 Dec 2026: "It must be derived from data"; reports/derive_qb_priors.md): OFF.
# Each prior above read on rolling-origin walks of the Base model (RB, WR and TE together, 2021-25, 2026 held out),
# by cell (QB-change weeks, new QB against veteran, week bands, starters, position). QB_VALUES holds the values that
# passed the sound path. On, History's QB readers (_all_starts, qb_prior, qb_index) read them through qbv(); off,
# and for a constant not listed, today's constant above, so every field is unchanged key for key. The values move
# om_qvol, om_qcr and the om_x*_q / _cq fields at RB, WR and TE: Base inputs, and fields the Blend's stores read,
# so switching on needs a FIELDS_VERSION bump and rebuilt stores first (the owner's word). QB rows read none.
DERIVED_QB = False
QB_VALUES: dict = {
    "QB_K": 6.0,          # starts of the prior in his volume indices (today 8): the plateau centre, 1 to 16 level
}


def qbv(name: str, on: bool | None = None):
    """The QB prior `name`: its derived value when the switch is on and one is listed, else today's constant."""
    v = QB_VALUES.get(name) if (DERIVED_QB if on is None else on) else None
    return globals()[name] if v is None else v
# Usage behind the availability-adjusted shares: exponentially weighted with this half-life
# (games), else the last-6 mean. Adopted 27 Nov 2026 for RB and TE (sound path; WR's 2026 was worse).
USAGE_HL = {"RB": 6, "TE": 6}
# The QB-downgrade layer (qb_quality.qb_upgrade_adj, TE's fitted side applied too) on our
# projection: adopted 27 Nov 2026 for RB, WR and TE (sound path; own_model_exp2.json).
QB_LAYER_POS = ("RB", "WR", "TE")


# ---------------------------------------------------------------------------
# No Sleeper
# ---------------------------------------------------------------------------
def is_sleeper_field(k: str) -> bool:
    return k in SLEEPER_FIELDS or ("sleeper" in k.lower() and k not in ID_FIELDS)


def clean_row(r: dict) -> dict:
    """The row as this model may see it: every Sleeper-projection field removed."""
    return {k: v for k, v in r.items() if not is_sleeper_field(k)}


def _num(v, default=0.0) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return default if math.isnan(x) else x


def _p_roles(r: dict) -> float:
    """A row's chance of playing as teammates' roles read it: p_play_roles (the pooled report cell,
    features.PlayProbability.p_roles), else p_play (rows built before the field, where they are equal).
    His own p_play may read the line's reason; roles never do (reports/research_noninjury_reasons.md)."""
    return _num(r.get("p_play_roles", r.get("p_play")), 1.0)


# ---------------------------------------------------------------------------
# History (nflverse weekly stats): point-in-time per (season, week, player)
# ---------------------------------------------------------------------------
# League scoring in the points history (reports/league_points_build.md; research reports/research_league_points.md):
# a game's points are the league's own (model.total_points on the live scoring_settings, never hard-coded) where the
# position's switch is on, else nflverse's standard PPR. RB +1.01% (z 6.3, 6/6 seasons) and WR, with om_ret, +1.68%
# (z 9.1, 6/6) on the 2-SE path; TE level (2026 z -1.1): kept on PPR. QB, K and DEF don't read the history's points.
LEAGUE_PTS = {"RB": True, "WR": True, "TE": False}
# The weekly-stat columns model.total_points reads (a missing column counts 0).
_PTS_COLS = ("receptions", "receiving_yards", "receiving_tds", "receiving_2pt_conversions", "rushing_yards",
             "rushing_tds", "rushing_2pt_conversions", "kickoff_return_yards", "punt_return_yards",
             "special_teams_tds", "passing_yards", "passing_tds", "passing_interceptions",
             "passing_2pt_conversions", "fumbles_lost_total", "receiving_40", "rushing_40", "passing_40",
             "sacks_suffered")

# The weekly-stat columns an offline History keeps (own_model_eval.history_from_cache, fsg/champ.py): what _game,
# KickIndex and the snap-name join read.
HIST_COLS = tuple(dict.fromkeys((
    "player_id", "position", "season", "week", "season_type", "team", "carries", "rushing_yards", "rushing_tds",
    "targets", "receptions", "receiving_yards", "receiving_tds", "fantasy_points_ppr", "passing_tds", "attempts",
    "completions", "sacks_suffered", "air_yards_share", "wopr", "player_display_name", "fg_made_list",
    "fg_missed_list", "fg_blocked_list") + _PTS_COLS))


def _scored(r: dict) -> dict:
    """The row with every column total_points indexes (a missing one as 0)."""
    if all(k in r for k in _PTS_COLS):
        return r
    d = dict(r)
    for k in _PTS_COLS:
        d.setdefault(k, 0)
    return d


def league_points(r: dict, scoring: dict, pos: str | None = None) -> float:
    """One nflverse weekly row's points on the league's scoring_settings (model.total_points, the one function the
    matrix, qb_context and returns_fit use)."""
    import model
    return model.total_points(_scored(r), scoring, pos or r.get("position"))


def return_points(r: dict, scoring: dict) -> float:
    """Kick and punt return yards and return TDs on the league's scoring (model.return_points)."""
    import model
    return model.return_points(_scored(r), scoring)


def _game(r: dict, scoring: dict | None = None) -> dict:
    """One game of the history. pts: the league's points (league_points) when `scoring` is given and the game's
    position is switched on (LEAGUE_PTS), else nflverse's fantasy_points_ppr; ntd from the same pts. ret: return
    points on the league's scoring (None without it)."""
    car, tgt = _num(r.get("carries")), _num(r.get("targets"))
    rush = 0.1 * _num(r.get("rushing_yards")) + 6 * _num(r.get("rushing_tds"))
    rec = _num(r.get("receptions")) + 0.1 * _num(r.get("receiving_yards")) + 6 * _num(r.get("receiving_tds"))
    tds = _num(r.get("rushing_tds")) + _num(r.get("receiving_tds"))
    pos = r.get("position")
    if scoring and LEAGUE_PTS.get(pos):
        pts = league_points(r, scoring, pos)
    else:
        pts = _num(r.get("fantasy_points_ppr"))
    return {"team": r.get("team"), "pos": pos, "pts": pts, "car": car, "tgt": tgt,
            "rush": rush, "rec": rec, "tds": tds, "ntd": pts - 6 * tds - 4 * _num(r.get("passing_tds")),
            "att": _num(r.get("attempts")), "cmp": _num(r.get("completions")),
            "sk": _num(r.get("sacks_suffered", r.get("sacks"))), "recs": _num(r.get("receptions")),
            "ays": _num(r.get("air_yards_share")), "wopr": _num(r.get("wopr")),
            "ret": return_points(r, scoring) if scoring else None}


def _ew(vals: list[float], hl: float, wts: list[float] | None = None, prior: float = 0.0, k: float = 0.0) -> float | None:
    """Exponentially weighted mean of vals (oldest first): the latest game weighs 1, a game
    n games back 0.5^(n / hl); wts multiply (last season's games count PREV_W). k games of
    `prior` shrink a short history."""
    n = len(vals)
    if not n and not k:
        return None
    ws = [0.5 ** ((n - 1 - i) / hl) * (wts[i] if wts else 1.0) for i in range(n)]
    return (sum(w * v for w, v in zip(ws, vals)) + k * prior) / (sum(ws) + k)


class History:
    """Every player's games, 2020 on, from nflverse weekly player stats (regular season).

    seasons: {season: [player-week rows]} (matrix.Universe.raw[s]["player_weeks"]).
    schedule: nflverse games (for the team games a player missed).
    draft: {gsis: (draft_year, overall pick)} (DynastyProcess ID map; optional)."""

    def __init__(self, seasons: dict, schedule: list[dict] | None = None, draft: dict | None = None,
                 snaps: dict | None = None, scoring: dict | None = None):
        self.games = defaultdict(list)       # gsis -> [((season, week), game)] sorted
        # The league's scoring_settings for the games' points (_game, LEAGUE_PTS) and om_ret: live from the league
        # (history_for), offline from the cached league file (fs_facts.league_scoring). None: nflverse PPR, no om_ret.
        self.scoring = dict(scoring) if scoring else None
        self.kicks = KickIndex(seasons)      # field-goal tries by distance (K inputs, add_k)
        self.k_scoring = None                # the league's scoring_settings (history_for); K_PTS without
        # (gsis, season, week) -> {"snap": offense share, ...} (snap counts by name, team and week;
        # own_model_breakout adds PFR broken tackles here for its tests)
        self.extra: dict = {}
        names = {}
        self.team_week = defaultdict(lambda: defaultdict(float))  # (team, s, w) -> totals
        self.team_players = defaultdict(set)   # (team, s, w) -> gsis with a stat line for the team
        self.team_qbs = defaultdict(dict)      # (team, s, w) -> {QB gsis: pass attempts}
        for s, rows in seasons.items():
            for r in rows:
                if r.get("season_type", "REG") != "REG":
                    continue
                w = int(r["week"])
                g = _game(r, self.scoring)
                self.games[r["player_id"]].append(((int(s), w), g))
                if snaps and r.get("player_display_name"):
                    names[(norm_name(r["player_display_name"]), g["team"], int(s), w)] = r["player_id"]
                self.team_players[(g["team"], int(s), w)].add(r["player_id"])
                if g["pos"] == "QB":
                    self.team_qbs[(g["team"], int(s), w)][r["player_id"]] = g["att"]
                tw = self.team_week[(g["team"], int(s), w)]
                if g["pos"] == "RB":
                    tw["rb_car"] += g["car"]
                if g["pos"] in SKILL:
                    tw["tgt"] += g["tgt"]
                    # by position: targets, catches and receiving points (the QB x position catch rate)
                    tw["tgt_" + g["pos"]] += g["tgt"]
                    tw["recs_" + g["pos"]] += g["recs"]
                    tw["recs"] += g["recs"]
                if g["pos"] == "QB":
                    tw["db"] += g["att"] + g["sk"]       # dropbacks (attempts + sacks), all QBs
                    tw["qb_car"] += g["car"]
                tw["played"] = 1.0
        for v in self.games.values():
            v.sort(key=lambda x: x[0])
        self.keys = {g: [k for k, _ in v] for g, v in self.games.items()}
        # Team games the snap counts have published (snap_published): snap counts come out days
        # after the stats, so a played game can have stats and no snaps yet.
        self.snap_tw: set = set()
        self.snap_last = None                # the latest (season, week) with any snap count
        for s, rows in (snaps or {}).items():
            for r in rows:
                if r.get("game_type", "REG") != "REG":
                    continue
                key = (int(s), int(r["week"]))
                self.snap_tw.add((r.get("team"), key[0], key[1]))
                if self.snap_last is None or key > self.snap_last:
                    self.snap_last = key
                g = names.get((norm_name(r.get("player")), r.get("team"), int(s), int(r["week"])))
                if g:
                    self.extra.setdefault((g, int(s), int(r["week"])), {})["snap"] = _num(r.get("offense_pct"))
        self.team_games = defaultdict(list)  # (team, season) -> sorted weeks with a game
        self.opp: dict = {}                  # (team, season, week) -> opponent
        self.gameday: dict = {}              # (team, season, week) -> game date (ET, YYYY-MM-DD)
        for g in schedule or []:
            if g.get("game_type", "REG") != "REG":
                continue
            s, w = int(g["season"]), int(g["week"])
            for t in (g["home_team"], g["away_team"]):
                self.team_games[(t, s)].append(w)
            self.opp[(g["home_team"], s, w)] = g["away_team"]
            self.opp[(g["away_team"], s, w)] = g["home_team"]
            if g.get("gameday"):
                self.gameday[(g["home_team"], s, w)] = self.gameday[(g["away_team"], s, w)] = g["gameday"]
        for v in self.team_games.values():
            v.sort()
        self.draft = draft or {}
        self.usage_hl = None   # None: USAGE_HL by position; a number: EW usage with that half-life for all
        self.news = None       # scripts/news.News (injury reports + weekly rosters), set by history_for
        self._qbi: dict = {}
        self._qprior: dict = {}
        self._starts = None

    def before(self, gsis: str, season: int, week: int) -> list[tuple]:
        """Games strictly before (season, week), oldest first."""
        ks = self.keys.get(gsis)
        if not ks:
            return []
        return self.games[gsis][:bisect.bisect_left(ks, (season, week))]

    def played(self, team: str, season: int, week: int) -> bool:
        """True when the team's (season, week) game has stats: a scheduled game without them
        (unplayed, or not yet published) is no game at all for windows and missed games."""
        return bool(self.team_week.get((team, season, week), {}).get("played"))

    def snap_published(self, team: str, season: int, week: int) -> bool:
        """True when the snap counts have published the team's (season, week) game: they hold a
        record of it, or of a later week (the source has caught up past it; a game with no record
        then is a true gap). Without any snap counts, every game counts as published. Read by
        snap_pending only: the snap inputs themselves skip a game without his snap record, as in
        training (reports/snapjump_round.md, review fixes)."""
        if self.snap_last is None:
            return True
        return (team, season, week) in self.snap_tw or (season, week) < self.snap_last

    def snap_pending(self, gsis: str | None, season: int, week: int) -> bool:
        """True when his last played game before (season, week) has stats but its snap counts are
        not out yet (snap_published). Point-in-time; never true on a finished week, where every
        game is published. Such a row serves no snap jump (0, the missing value: training never
        reads a jump from a game before his last one) and a snap step over two of its three
        games; SNAP_PENDING_ROW marks it on the row so a check of those columns can leave it out.
        Not a model input."""
        past = self.before(gsis, season, week) if gsis else []
        if not past:
            return False
        (s, w), gm = past[-1]
        return not self.snap_published(gm.get("team"), s, w)

    def news_week(self, team: str | None, season: int, week: int) -> int:
        """The week a row's news is read as of: the team's first game after its last one with
        stats (the game it plays next), never later than `week`. A row built ahead of an unplayed
        week reads the same absence as that week's row."""
        tg = self.team_games.get((team, season), []) if team else []
        last = max((w for w in tg if w < week and self.played(team, season, w)), default=0)
        return min(next((w for w in tg if w > last), week), week)

    def team_recent(self, team: str, season: int, week: int, n: int = 4) -> dict:
        """Team RB carries and RB/WR/TE targets a game over its last n games this season
        (last season's when it has none yet)."""
        for s in (season, season - 1):
            weeks = [w for w in self.team_games.get((team, s), []) if (s < season or w < week)
                     and self.played(team, s, w)]
            if weeks:
                ws = weeks[-n:]
                return {k: statistics.mean(self.team_week[(team, s, w)].get(k, 0.0) for w in ws)
                        for k in ("rb_car", "tgt")}
        return {"rb_car": 22.0, "tgt": 33.0}

    def part(self, gsis: str | None, team: str | None, season: int, week: int, n: int | None = None) -> float:
        """How much of a teammate's usage a share's denominator counts (PART_POS; reports/wr_fix.md): of his team's
        last n played games this season before the week, the share he has a stat line in. Left out of the count:
        games before his first one with this team this season, and games he missed while on the injury report (a
        game status, or a limited or missed practice) or on a reserve list, so a man back from injury counts in
        full. 1.0 when nothing can be judged: no id, no game with this team this season, no report for the season,
        or no game left to count. His per-game usage is over the games he played; a depth player's then reads as
        if he had that role every week, and a roster's usage adds to more than the team throws."""
        n = n or PART_N
        if not gsis or not team or self.news is None or season not in self.news.seasons_rep:
            return 1.0
        mine = {w for (s, w), g in self.before(gsis, season, week) if s == season and g.get("team") == team}
        if not mine:
            return 1.0
        first = min(mine)
        tw = [w for w in self.team_games.get((team, season), []) if first <= w < week and self.played(team, season, w)][-n:]
        cnt = hit = 0
        for w in tw:
            if w in mine:
                cnt += 1
                hit += 1
                continue
            rep = self.news.report(season, w, gsis)
            ros = self.news.ros.get((season, w, gsis))
            if (rep and (rep[0] or rep[1] in ("limited", "dnp"))) or (ros and ros[0] in PART_RESERVE):
                continue
            cnt += 1
        return hit / cnt if cnt else 1.0

    def cond_usage(self, gsis: str, team: str, season: int, week: int, without: set, n: int = 16,
                   pos: str | None = None) -> dict:
        """His games for `team` among his last n before (season, week) in which none of
        `without` (teammates out this week) played for the team: his targets and carries
        and the team's RB/WR/TE targets and RB carries in those games (point-in-time)."""
        out = {"n": 0, "tgt": 0.0, "car": 0.0, "team_tgt": 0.0, "team_car": 0.0}
        if not without:
            return out
        for (s, w), g in self.before(gsis, season, week)[-n:]:
            if g["team"] != team or s < season - 1:
                continue
            if self.team_players.get((team, s, w), set()) & without:
                continue
            tw = self.team_week.get((team, s, w), {})
            wt = 1.0 if s == season else r4("PREV_W", pos)
            out["n"] += wt
            out["tgt"] += wt * g["tgt"]
            out["car"] += wt * g["car"]
            out["team_tgt"] += wt * tw.get("tgt", 0.0)
            out["team_car"] += wt * tw.get("rb_car", 0.0)
        return out

    def new_qb(self, qb: str | None, team: str, season: int, week: int, n: int = 6, att: float = 10.0) -> float:
        """1 when `qb` (the team's expected starter) has no game with `att`+ passes for the team
        in its last n games before (season, week): his first start for them (CLAUDE.md "Held")."""
        if not qb:
            return 0.0
        weeks = [(season, w) for w in self.team_games.get((team, season), []) if w < week
                 and self.played(team, season, w)]
        if len(weeks) < n:
            weeks = [(season - 1, w) for w in self.team_games.get((team, season - 1), [])
                     if self.played(team, season - 1, w)] + weeks
        recent = weeks[-n:]
        if not recent:
            return 0.0
        return 0.0 if any(self.team_qbs.get((team, s, w), {}).get(qb, 0.0) >= att for s, w in recent) else 1.0

    # -- QB-specific team volume and catch rate ---------------------------------------
    def starter_of(self, team: str, season: int, week: int) -> str | None:
        """The QB with the most pass attempts for `team` in that (played) game."""
        q = self.team_qbs.get((team, season, week))
        if not q:
            return None
        g, a = max(q.items(), key=lambda x: (x[1], x[0]))
        return g if a > 0 else None

    def window(self, team: str, season: int, week: int, n: int = 4) -> list[tuple]:
        """The team games behind team_recent: its last n played games this season before
        `week` (last season's when it has none yet), as (season, week)."""
        for s in (season, season - 1):
            weeks = [w for w in self.team_games.get((team, s), []) if (s < season or w < week)
                     and self.played(team, s, w)]
            if weeks:
                return [(s, w) for w in weeks[-n:]]
        return []

    def new_starter(self, qb: str | None, team: str, season: int, week: int, n: int = 6) -> bool:
        """True when `qb` started (most pass attempts) none of the team's last n played games
        before (season, week): his first start for them, a relief appearance included."""
        if not qb:
            return False
        prev = {self.starter_of(team, a, b) for a, b in self.window(team, season, week, n)}
        return bool(prev) and qb not in prev

    def _all_starts(self):
        """Every clean start (QB_START_SHARE+ of the team's attempts, QB_MIN_ATT+ attempts):
        {qb: [((season, week), team, ratios)]}, ratios against that week's league means."""
        if self._starts is not None:
            return self._starts
        lg = defaultdict(lambda: defaultdict(float))
        for (t, s, w), tw in self.team_week.items():
            if not tw.get("played") or not self.team_qbs.get((t, s, w)):
                continue
            L = lg[(s, w)]
            L["n"] += 1
            for k in ("tgt", "rb_car", "db", "recs", "tgt_RB", "tgt_WR", "tgt_TE", "recs_RB", "recs_WR", "recs_TE"):
                L[k] += tw.get(k, 0.0)
        out = defaultdict(list)
        for (t, s, w), q in self.team_qbs.items():
            tot = sum(q.values())
            g = self.starter_of(t, s, w)
            if not g or q[g] < qbv("QB_MIN_ATT") or q[g] < qbv("QB_START_SHARE") * tot:
                continue
            tw, L = self.team_week[(t, s, w)], lg[(s, w)]
            if not L["n"] or not L["tgt"]:
                continue
            n = L["n"]
            x = {"tgt": tw.get("tgt", 0.0) / (L["tgt"] / n), "rb_car": tw.get("rb_car", 0.0) / max(L["rb_car"] / n, 1.0),
                 "db": tw.get("db", 0.0) / max(L["db"] / n, 1.0), "qb_car": tw.get("qb_car", 0.0)}
            # catch rate: his receptions against the league rate on his targets (expected catches)
            x["recs"], x["exp"] = tw.get("recs", 0.0), tw.get("tgt", 0.0) * L["recs"] / L["tgt"]
            for p in SKILL:
                lt = L["tgt_" + p]
                x["recs_" + p] = tw.get("recs_" + p, 0.0)
                x["exp_" + p] = tw.get("tgt_" + p, 0.0) * (L["recs_" + p] / lt if lt else 0.0)
            out[g].append(((s, w), t, x))
        for v in out.values():
            v.sort(key=lambda z: z[0])
        self._starts = out
        self._skeys = {g: [k for k, _, _ in v] for g, v in out.items()}
        return out

    def qb_group(self, g: str | None) -> str:
        """Draft group for the prior (as qb_quality): r1, r23, late (later or undrafted)."""
        d = self.draft.get(g or "")
        pick = d[1] if d and d[1] else 999
        return "r1" if pick <= 32 else "r23" if pick <= 100 else "late"

    def qb_prior(self, g: str | None, season: int) -> dict:
        """What a QB with little history did, by draft group: the mean of the start ratios of
        QBs with under QB_PRIOR_STARTS earlier starts, over seasons before `season` (point-in-time;
        league average, 1.0, when there is none)."""
        grp = self.qb_group(g)
        key = (grp, season)
        if key not in self._qprior:
            acc = defaultdict(float)
            for q, v in self._all_starts().items():
                if self.qb_group(q) != grp:
                    continue
                for i, ((s, _w), _t, x) in enumerate(v):
                    if s >= season or i >= qbv("QB_PRIOR_STARTS"):
                        break
                    acc["n"] += 1
                    for k in ("tgt", "rb_car", "db"):
                        acc[k] += x[k]
                    acc["recs"] += x["recs"]
                    acc["exp"] += x["exp"]
            n = acc["n"]
            pr = {k: (acc[k] / n if n >= 20 else 1.0) for k in ("tgt", "rb_car", "db")}
            pr["cr"] = acc["recs"] / acc["exp"] if (n >= 20 and acc["exp"]) else 1.0
            self._qprior[key] = pr
        return self._qprior[key]

    def qb_index(self, g: str | None, season: int, week: int) -> dict:
        """His shrunk indices from his starts strictly before (season, week), on any team (last
        season's at QB_DECAY, older at QB_DECAY^years): team RB/WR/TE targets, RB carries and
        dropbacks a game against the league that week, and the catch rate of his targets (overall
        and by position, against the league's rate). Shrunk toward qb_prior by QB_K starts (catch
        rate: QB_K_CR expected catches; by position toward his overall by QB_K_POS)."""
        key = (g, season, week)
        if key in self._qbi:
            return self._qbi[key]
        pr = self.qb_prior(g, season)
        starts = self._all_starts().get(g or "", [])
        ks = self._skeys.get(g or "", [])
        past = starts[:bisect.bisect_left(ks, (season, week))] if g else []
        acc = defaultdict(float)
        k_vol, k_cr = qbv("QB_K"), qbv("QB_K_CR")
        for (s, _w), _t, x in past[-int(qbv("QB_MAX_STARTS")):]:
            wt = qbv("QB_DECAY") ** max(season - s, 0)
            acc["w"] += wt
            for k in ("tgt", "rb_car", "db", "qb_car"):
                acc[k] += wt * x[k]
            for k in ("recs", "exp") + tuple(f"{a}_{p}" for a in ("recs", "exp") for p in SKILL):
                acc[k] += wt * x[k]
        out = {k: (acc[k] + k_vol * pr[k]) / (acc["w"] + k_vol) for k in ("tgt", "rb_car", "db")}
        out["cr"] = (acc["recs"] + k_cr * pr["cr"]) / (acc["exp"] + k_cr)
        for p in SKILL:
            kp = QB_K_POS.get(p, 40.0) if isinstance(QB_K_POS, dict) else QB_K_POS
            out["cr_" + p] = (acc["recs_" + p] + kp * out["cr"]) / (acc["exp_" + p] + kp)
        out["qb_car"] = acc["qb_car"] / acc["w"] if acc["w"] else None
        out["starts"] = len(past)
        self._qbi[key] = out
        return out

    def played_hurt(self, gsis: str | None, season: int, week: int) -> bool:
        """He was listed hurt on that week's injury report (healthy_share.hurt_line: a game status, or a limited or
        did-not-practise line for an injury). The report of week w is published before week w's games; no later
        report is read. False without the reports."""
        rep = self.news.report(season, week, gsis) if (self.news is not None and gsis) else None
        return bool(rep) and HS.hurt_line(rep[0], rep[1], rep[2])

    def features(self, gsis: str | None, season: int, week: int, pos: str, team: str | None,
                 listed: bool | None = None) -> dict:
        prior = PRIOR_PPG.get(pos, 4.0) * r4("PRIOR_PPG", pos)
        PREV_W, SHRINK_K = r4("PREV_W", pos), r4("SHRINK_K", pos)      # this row's (today's unless DERIVED_R4)
        past = self.before(gsis, season, week) if gsis else []
        cur = [g for (s, _), g in past if s == season]
        prev = [g for (s, _), g in past if s == season - 1]
        sc, sp = sum(g["pts"] for g in cur), sum(g["pts"] for g in prev)
        shr = (sc + PREV_W * sp + SHRINK_K * prior) / (len(cur) + PREV_W * len(prev) + SHRINK_K)
        last = [g for _, g in past]
        l2 = last[-2:]
        l6, l8 = last[-shape("NTD_WINDOW", pos):], last[-shape("TD_WINDOW", pos):]
        # Games missed in a row: his team's games this season after his last one. Only a game
        # the team has stats for counts: a scheduled game not yet played (next week's rows are
        # built while this week is unplayed) or not yet published is not a game he missed.
        tgames = self.team_games.get((team, season), []) if team else []
        last_wk = max((w for (s, w), _ in past if s == season), default=0)
        miss = sum(1 for w in tgames if last_wk < w < week and self.played(team, season, w))
        dy = self.draft.get(gsis) if gsis else None
        pick = dy[1] if dy and dy[1] else 260
        out = {
            "om_g": float(len(cur)), "om_ppg": sc / len(cur) if cur else None,
            "om_ppg_prev": sp / len(prev) if prev else None, "om_shr": shr,
            "om_l2": statistics.mean(g["pts"] for g in l2) if l2 else None,
            "om_ntd": (sum(g["ntd"] for g in l6) + 2 * 0.6 * prior) / (len(l6) + 2),
            "om_td": (sum(g["tds"] for g in l8) + 2 * 0.25) / (len(l8) + 2),
            "om_miss": float(min(miss, shape("MISS_CAP", pos))), "om_back": 1.0 if miss >= 1 and last else 0.0,
            "om_rookie": 1.0 if dy and dy[0] == season else 0.0,
            "om_pick": math.log(max(1, min(pick, 260))),
            "om_yrs": float(min(max(season - dy[0], 0), shape("YRS_CAP", pos))) if dy and dy[0] else DEFAULTS["om_yrs"],
        }
        # Return points a game (kick and punt return yards and return TDs on the league's scoring): this season and
        # last at PREV_W, one game of 0 as prior; games strictly before the week. Needs the league's scoring.
        if self.scoring is not None and pos in SKILL:
            out["om_ret"] = ((sum(g["ret"] for g in cur) + PREV_W * sum(g["ret"] for g in prev))
                             / (len(cur) + PREV_W * len(prev) + 1.0))
        # Form (the owner's "purple patch"): exponentially weighted points and usage over the
        # last 16 games (last season's at PREV_W), several half-lives; the last two against
        # his shrunk level; a streak count over the last three games. Earlier games only.
        r16 = past[-16:]
        wts = [1.0 if s == season else PREV_W for (s, _), _g in r16]
        pts = [g["pts"] for _, g in r16]
        for hl in FORM_HL:
            out[f"om_ewp{hl}"] = _ew(pts, hl, wts, prior, 1.0)
            out[f"om_ewt{hl}"] = _ew([g["tgt"] for _, g in r16], hl, wts, 0.0, 1.0)
            out[f"om_ewc{hl}"] = _ew([g["car"] for _, g in r16], hl, wts, 0.0, 1.0)
        out["om_dev2"] = (out["om_l2"] - shr) if out["om_l2"] is not None else 0.0
        o_all = [g["tgt"] + g["car"] for _, g in r16]
        o_l2 = statistics.mean(o_all[-2:]) if o_all else 0.0
        o_lvl = statistics.mean(o_all) if o_all else 0.0
        out["om_odev2"] = o_l2 - o_lvl
        out["om_hot"] = float(sum((1 if g["pts"] > shr else -1) for _, g in past[-3:])) if past else 0.0
        out.update(level_fields(past, season, pos))
        # Per-game usage and per-touch points (for team_context): the last 6 games this season
        # (last season's when none), or with usage_hl an exponentially weighted mean.
        u = [g for (s, _), g in past if s == season][-6:] or [g for (s, _), g in past if s == season - 1][-6:]
        hl = self.usage_hl if self.usage_hl is not None else USAGE_HL.get(pos)
        if hl and u:
            uu = [g for (s, _), g in past if s == season][-16:] or u
            out["_car"] = _ew([g["car"] for g in uu], hl)
            out["_tgt"] = _ew([g["tgt"] for g in uu], hl)
        else:
            out["_car"] = statistics.mean(g["car"] for g in u) if u else 0.0
            out["_tgt"] = statistics.mean(g["tgt"] for g in u) if u else 0.0
        # Fully healthy games (owner, 16 Dec 2026; healthy_share.py, off unless the position's switch is on): a player
        # not listed hurt now reads his usage over the games he played off the injury report, shrunk toward every
        # game by SHRINK_K games. listed None (the caller doesn't know): every game, as before.
        if HS.on(pos) and listed is False and gsis and self.news is not None:
            src = [(k, g) for k, g in past if k[0] == season]
            src = (src[-16:] if hl else src[-6:]) or [(k, g) for k, g in past if k[0] == season - 1][-6:]
            hu = [g for (s_, w_), g in src if not self.played_hurt(gsis, s_, w_)]
            if hu and len(hu) < len(src):
                hu = hu if hl else hu[-6:]
                hc = _ew([g["car"] for g in hu], hl) if hl else statistics.mean(g["car"] for g in hu)
                ht = _ew([g["tgt"] for g in hu], hl) if hl else statistics.mean(g["tgt"] for g in hu)
                out["_hs_n"] = float(len(hu))
                out["_car"], out["_tgt"] = HS.shrink(len(hu), hc, out["_car"]), HS.shrink(len(hu), ht, out["_tgt"])
        l16 = last[-16:]
        car, tgt = sum(g["car"] for g in l16), sum(g["tgt"] for g in l16)
        eff = r4("PPC_PPT", pos)
        out["_ppc"] = (sum(g["rush"] for g in l16) + PPC_PRIOR.get(pos, 0.6) * eff * 20) / (car + 20)
        out["_ppt"] = (sum(g["rec"] for g in l16) + PPT_PRIOR.get(pos, 1.5) * eff * 15) / (tgt + 15)
        return out


# Level fields (research 28 Nov 2026, reports/research_2026_11_28.md): tested as inputs and
# calibration tiers for the big-season problem; computed, not inputs (none passed).
LEVEL_K = 1.0                                        # games of prior in the proven level
LEVEL_PPO_PRIOR = {"RB": 0.8, "WR": 1.7, "TE": 1.5}  # points per opportunity, 10 opportunities
HIUE = {"RB": (14.6, 0.79), "WR": (6.25, 1.67), "TE": (4.6, 1.68)}   # opp a game (P70), pts/opp (P50)
LEVEL_TOP = {"RB": 11.9, "WR": 11.2, "TE": 8.3}      # P80 of om_shr (graded rows 2021-26)


def level_fields(past: list, season: int, pos: str) -> dict:
    """The proven level and its reliability, from games strictly before the week:
      om_pl     points a game over his last 16 (last season's at PREV_W), LEVEL_K games of prior
      om_car    career level: his last 40 games, each season back at half weight, 2 games of prior
      om_o16    opportunities (targets + carries) a game over the same 16; om_ppo points per opportunity
      om_rel    reliability: effective games / (+4) x usage stability (last 4 against the 16)
      om_pl_rel om_pl x om_rel;  om_top  max(0, om_pl - LEVEL_TOP)
      om_hiue   1 when both usage (om_o16) and efficiency (om_ppo) are high (HIUE), 4+ games."""
    prior = PRIOR_PPG.get(pos, 4.0) * r4("PRIOR_PPG", pos)
    r16 = past[-16:]
    wts = [1.0 if k[0] == season else r4("PREV_W", pos) for k, _ in r16]
    ne = sum(wts)
    pts = sum(wt * g["pts"] for wt, (_, g) in zip(wts, r16))
    opp = sum(wt * (g["tgt"] + g["car"]) for wt, (_, g) in zip(wts, r16))
    o16 = opp / ne if ne else 0.0
    l4 = past[-4:]
    o4 = statistics.mean(g["tgt"] + g["car"] for _, g in l4) if l4 else 0.0
    ppo = (pts + 10 * LEVEL_PPO_PRIOR.get(pos, 1.5)) / (opp + 10)
    r40 = past[-40:]
    cw = [0.5 ** max(season - k[0], 0) for k, _ in r40]
    pl = (pts + LEVEL_K * prior) / (ne + LEVEL_K)
    stab = max(0.0, 1.0 - abs(o4 / o16 - 1.0)) if o16 > 0 else 0.0
    rel = ne / (ne + 4.0) * stab
    u, e = HIUE.get(pos, (99.0, 99.0))
    return {"om_pl": pl, "om_car": (sum(w * g["pts"] for w, (_, g) in zip(cw, r40)) + 2 * prior) / (sum(cw) + 2),
            "om_o16": o16, "om_ppo": ppo, "om_rel": rel, "om_pl_rel": pl * rel,
            "om_top": max(0.0, pl - LEVEL_TOP.get(pos, 99.0)),
            "om_hiue": 1.0 if (o16 >= u and ppo >= e and ne >= 4) else 0.0}


def norm_name(n: str | None) -> str:
    import re
    n = re.sub(r"[^a-z ]", "", (n or "").lower())
    return re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", n).strip()


# ---------------------------------------------------------------------------
# Trend inputs: in-season changes (owner, 27 Nov 2026; reports/own_model_breakout.json)
# ---------------------------------------------------------------------------
TREND = {"usage": {"RB": 0.15, "WR": 0.07, "TE": 0.07}, "pass_rate": 0.05, "form": 0.30}
KAL_RATIOS = (0.02, 0.05, 0.15)   # process / observation variance of the local-level filter
KAL_SEASON = 4.0      # the off-season adds this many games' worth of process variance
OBS_VAR = {"RB": 45.0, "WR": 45.0, "TE": 25.0}
BRK_K = 60.0          # carries of the league rate in a back's broken-tackle rate (tested, not an input)


def kalman(vals, prior, var0, r, ratio, seasons=None, adaptive=False):
    """Filtered local level before the next game (oldest first). seasons: each game's season
    (a new season adds KAL_SEASON x q). adaptive: when the last 3 innovations share a sign and
    average over one observation SD, the level's variance is tripled (a change point)."""
    lvl, P, q = prior, var0, ratio * r
    innov = []
    prev_s = None
    for i, y in enumerate(vals):
        if seasons is not None and prev_s is not None and seasons[i] != prev_s:
            P += KAL_SEASON * q
        prev_s = seasons[i] if seasons is not None else None
        P += q
        if adaptive and len(innov) >= 3:
            last = innov[-3:]
            if (all(x > 0 for x in last) or all(x < 0 for x in last)) and abs(statistics.mean(last)) > math.sqrt(r):
                P *= 3.0
        K = P / (P + r)
        innov.append(y - lvl)
        lvl += K * (y - lvl)
        P *= (1 - K)
    return lvl


def _share(hist, s, w, gm, pos):
    tw = hist.team_week.get((gm["team"], s, w), {})
    if pos == "RB":
        return gm["car"] / tw["rb_car"] if tw.get("rb_car") else 0.0
    return gm["tgt"] / tw["tgt"] if tw.get("tgt") else 0.0


def trend(hist, g, s, w, pos, team, shr) -> dict:
    """Point-in-time trend inputs (only games strictly before (s, w)), keys b_*:
      b_step       share of team targets (RB: of RB carries), last 3 games minus his earlier share
                   (earlier this season + last season at PREV_W);  b_ays_step, b_wopr_step likewise
      b_snap_step  offensive snap share, last 3 minus earlier;  b_l3_sh, b_l3_ppr, b_form (l3 - shr)
      b_eff        PPR per opportunity, last 4 against his prior (shrunk), - 1
      b_brk, b_yaco (RB) broken tackles / yards after contact per carry, last 16 (when hist.extra has PFR)
      b_pr_shift   team pass rate (dropbacks / plays) over its recent games minus last season's
      b_kal*       a Kalman local level of points; b_kalo(_ad) of opportunities (targets + carries)
      b_gwt, b_gnfl games with this team / in the league before this week."""
    ex = hist.extra
    past = hist.before(g, s, w) if g else []
    cur = [(k, gm) for k, gm in past if k[0] == s and gm["team"] == team] or [(k, gm) for k, gm in past if k[0] == s]
    prev = [(k, gm) for k, gm in past if k[0] == s - 1]
    out = {}
    n3 = shape("TREND_L3_WINDOW", pos)
    if len(cur) >= n3:
        l3, early = cur[-n3:], cur[:-n3]
        base = early + prev
        pw = [1.0] * len(early) + [r4("PREV_W", pos)] * len(prev)
        sh3 = statistics.mean(_share(hist, k[0], k[1], gm, pos) for k, gm in l3)
        if base:
            pri = sum(wt * _share(hist, k[0], k[1], gm, pos) for wt, (k, gm) in zip(pw, base)) / sum(pw)
            out["b_step"] = sh3 - pri
            out["b_prior_sh"] = pri
            if pos != "RB":
                pa = sum(wt * gm.get("ays", 0.0) for wt, (k, gm) in zip(pw, base)) / sum(pw)
                out["b_ays_step"] = statistics.mean(gm.get("ays", 0.0) for _, gm in l3) - pa
                po = sum(wt * gm.get("wopr", 0.0) for wt, (k, gm) in zip(pw, base)) / sum(pw)
                out["b_wopr_step"] = statistics.mean(gm.get("wopr", 0.0) for _, gm in l3) - po
            sn_w = [(wt, ex.get((g, k[0], k[1]), {}).get("snap")) for wt, (k, gm) in zip(pw, base)]
            sn_w = [(a, b) for a, b in sn_w if b is not None]
            l3sn = [ex.get((g, k[0], k[1]), {}).get("snap") for k, _ in l3]
            l3sn = [x for x in l3sn if x is not None]
            if sn_w and l3sn:
                out["b_snap_step"] = statistics.mean(l3sn) - sum(a * b for a, b in sn_w) / sum(a for a, _ in sn_w)
        out["b_l3_sh"] = sh3
        out["b_l3_ppr"] = statistics.mean(gm["pts"] for _, gm in l3)
        out["b_form"] = out["b_l3_ppr"] - shr
    if len(past) >= 6:
        l4, bef = past[-4:], past[-20:-4]
        o4 = sum(gm["tgt"] + gm["car"] for _, gm in l4)
        ob = sum((gm["tgt"] + gm["car"]) * (1.0 if k[0] == s else r4("PREV_W", pos)) for k, gm in bef)
        pb = sum(gm["pts"] * (1.0 if k[0] == s else r4("PREV_W", pos)) for k, gm in bef)
        if o4 >= 15 and ob >= 20:
            e_prior = (pb + 0.8 * 20) / (ob + 20)
            out["b_eff"] = (sum(gm["pts"] for _, gm in l4) / o4) / e_prior - 1.0
    if pos == "RB":
        l16 = past[-16:]
        brk = sum(ex.get((g, k[0], k[1]), {}).get("brk", 0.0) for k, _ in l16)
        car = sum(ex.get((g, k[0], k[1]), {}).get("pcar", 0.0) for k, _ in l16)
        out["b_brk"] = (brk + BRK_K * 0.075) / (car + BRK_K)
        yac = sum(ex.get((g, k[0], k[1]), {}).get("yaco", 0.0) for k, _ in l16)
        out["b_yaco"] = (yac + BRK_K * 1.6) / (car + BRK_K)
    win = hist.window(team, s, w)
    if win and win[0][0] == s:
        def rate(keys):
            db = sum(hist.team_week.get((team, a, b), {}).get("db", 0.0) for a, b in keys)
            ru = sum(hist.team_week.get((team, a, b), {}).get("rb_car", 0.0)
                     + hist.team_week.get((team, a, b), {}).get("qb_car", 0.0) for a, b in keys)
            return db / (db + ru) if db + ru else None
        a, b = rate(win), rate([(s - 1, x) for x in hist.team_games.get((team, s - 1), [])])
        if a is not None and b is not None:
            out["b_pr_shift"] = a - b
    r24 = past[-24:]
    if r24:
        vals = [gm["pts"] for _, gm in r24]
        ss = [k[0] for k, _ in r24]
        prior = PRIOR_PPG.get(pos, 4.0) * r4("PRIOR_PPG", pos)
        ov = OBS_VAR.get(pos, 45.0)
        for ratio in KAL_RATIOS:
            out[f"b_kal{ratio}"] = kalman(vals, prior, ov, ov, ratio, ss)
        out["b_kal_ad"] = kalman(vals, prior, ov, ov, 0.05, ss, adaptive=True)
        opp = [gm["tgt"] + gm["car"] for _, gm in r24]
        out["b_kalo"] = kalman(opp, 5.0, 16.0, 16.0, 0.10, ss)
        out["b_kalo_ad"] = kalman(opp, 5.0, 16.0, 16.0, 0.10, ss, adaptive=True)
    # last game's offensive snap share minus his mean over the (up to) 3 games before it, this
    # season and last (research Dec 2026, reports/research_rb_2026_12.md)
    l4 = [k for k, _ in past if k[0] >= s - 1][-4:]
    if l4:
        sn = [ex.get((g, k[0], k[1]), {}).get("snap") for k in l4]
        pri = [x for x in sn[:-1] if x is not None]
        if sn[-1] is not None and pri:
            out["b_snap_jump"] = sn[-1] - statistics.mean(pri)
    out["b_gwt"] = float(sum(1 for _, gm in past if gm["team"] == team))
    out["b_gnfl"] = float(len(past))
    return out


def trend_fields(f: dict, r: dict, pos: str) -> dict:
    """The om_* trend inputs from trend()'s b_* values (missing = 0, as the tests scored them)."""
    v = lambda k: f.get(k) or 0.0  # noqa: E731
    shr = _num(r.get("om_shr"))
    hot = v("b_form") >= max(3.0, TREND["form"] * shr)
    pr = v("b_pr_shift") >= TREND["pass_rate"]
    ok = r["season"] >= 2021    # history starts in 2020: a new team can't be seen before 2021
    newt = ok and v("b_gwt") < 8 and v("b_gnfl") > v("b_gwt") + 3
    rook = ok and r.get("om_rookie") == 1.0 and v("b_gnfl") < 8
    return {"om_b_step": v("b_step"), "om_b_snap_step": v("b_snap_step"), "om_b_eff": v("b_eff"),
            "om_b_kal": v("b_kal0.02"), "om_b_kalo": v("b_kalo"), "om_b_kalo_ad": v("b_kalo_ad"),
            "om_b_form": v("b_form"), "om_b_pr_shift": v("b_pr_shift"),
            "om_t_form_hot": 1.0 if hot else 0.0, "om_t_form_hot_x": v("b_form") if hot else 0.0,
            "om_t_pass_rate": 1.0 if pr else 0.0, "om_t_pass_rate_x": v("b_pr_shift") if pr else 0.0,
            "om_b_new_ramp": math.log1p(8.0) - math.log1p(v("b_gwt")) if newt else 0.0,
            "om_b_rook_ramp": math.log1p(8.0) - math.log1p(v("b_gnfl")) if rook else 0.0,
            # a returner's last game is before his absence (often the one he got hurt in): no jump
            "om_b_snap_jump": 0.0 if r.get("om_back") == 1.0 else v("b_snap_jump")}


def load_draft(path: Path) -> dict:
    """gsis -> (draft year, overall pick) from DynastyProcess's db_playerids.csv."""
    import csv
    out = {}
    if not path.exists():
        return out
    with path.open(newline="") as fh:
        for r in csv.DictReader(fh):
            g = r.get("gsis_id")
            if g in (None, "", "NA"):
                continue
            try:
                yr = int(float(r["draft_year"])) if r.get("draft_year") not in (None, "", "NA") else None
                pk = int(float(r["draft_ovr"])) if r.get("draft_ovr") not in (None, "", "NA") else None
            except ValueError:
                continue
            out[g] = (yr, pk)
    return out


def history_for(U) -> History:
    """History from a matrix.Universe (cached on it)."""
    h = getattr(U, "_own_history", None)
    if h is None:
        seasons = {s: U.raw[s]["player_weeks"] for s in U.raw}
        snaps = {s: U.raw[s].get("snaps") or [] for s in U.raw}
        # the league's live scoring_settings: the points history (LEAGUE_PTS) and om_ret
        h = History(seasons, U.schedule, load_draft(U.f.cache_dir / "db_playerids.csv"), snaps,
                    scoring=getattr(U, "scoring", None))
        try:   # dated injury and roster news (research 1 Dec 2026); without it the news inputs are 0
            import news
            h.news = news.News.from_fetcher(U.f, sorted(U.raw), U.current,
                                            {s: U.raw[s].get("injuries") or [] for s in U.raw})
        except Exception:  # noqa: BLE001
            h.news = None
        h.k_scoring = getattr(U, "scoring", None)   # the league's kicker points (add_k)
        U._own_history = h
    return h


# ---------------------------------------------------------------------------
# New row fields (call from matrix.week_rows once the week's rows are built)
# ---------------------------------------------------------------------------
# The share's denominator counts each teammate by how often he has played lately (History.part; owner, 16 Dec 2026,
# on McConkey: "We are either missing significant stats and signals, or weighing them wrong"; reports/wr_fix.md).
# Each man's usage is his targets (carries) a game over the games he played, so a roster's usage adds to more than
# the team throws (a depth player's games are the ones he had a role in) and every share read low: by more on a
# team with more rotation. PART_POS: the positions whose rows read the weighted denominator; () is the old reading.
# RB is off: on the Base model its rows were worse on 2026 (-0.10%, z -1.9; rows whose carry share rose -0.13%,
# z -1.3), so it fails the sound path; WR and TE are level (reports/wr_fix.md). An RB teammate's targets are still
# counted this way in a WR's or TE's denominator.
PART_POS: tuple = ("WR", "TE")
PART_N = 4             # the team's last games counted (History.team_recent's window)
PART_RESERVE = frozenset({"RES"})   # weekly-roster status: a reserve list (news.RESERVE)
COND_K = 3.0          # games of the pro-rata share that a conditional share is shrunk toward
COND_CORE_TGT = 0.10  # a teammate out counts for conditional shares with 10%+ of team targets ...
COND_CORE_CAR = 0.30  # ... or, for a back, 30%+ of team RB carries
_FORM = [f"om_{k}{h}" for k in ("ewp", "ewt", "ewc") for h in FORM_HL] + ["om_dev2", "om_odev2", "om_hot"]
_COND = ["om_tsh_c", "om_csh_c", "om_xtgt_c", "om_xcar_c", "om_xpts_c", "om_xpts_imp_c", "om_cond_n", "om_cond_dx"]
_QBCH = ["om_newqb", "om_qbdown"]
# QB-specific team volume and catch rate (inputs where adopted; see FEATURES)
_QBV = ["om_qvol", "om_qcar", "om_qcr", "om_xtgt_q", "om_xcar_q", "om_xpts_q", "om_xpts_imp_q", "om_qchg", "om_qstarts",
        "om_xtgt_cq", "om_xcar_cq", "om_xpts_cq", "om_xpts_imp_cq"]
# Event flags: evaluation subsets only (own_views.events), never inputs
_EVENTS = ["om_mate_out", "om_newteam"]
# In-season trend inputs (trend_fields)
_TREND = ["om_b_snap_jump", "om_b_step", "om_b_snap_step", "om_b_eff", "om_b_kal", "om_b_kalo", "om_b_kalo_ad", "om_b_form",
          "om_b_pr_shift", "om_t_form_hot", "om_t_form_hot_x", "om_t_pass_rate", "om_t_pass_rate_x",
          "om_b_new_ramp", "om_b_rook_ramp"]
_LEVEL = ["om_pl", "om_car", "om_o16", "om_ppo", "om_rel", "om_pl_rel", "om_top", "om_hiue"]
_DEFQB = ["def_nq", "def_nq_late", "def_nq_r1", "def_opp_starts"]   # DEF rows (def_fields)
# Dated news (research 1 Dec 2026, reports/research_2026_12_01.md; scripts/news.py): a returner whose
# absence was an injury (the report or a reserve list says so), and that x his level
_NEWS = ["nw_r_inj", "nw_r_inj_shr"]
_K_IN = ["om_k_imp2", "om_k_ppa"]   # K rows (add_k)
_BACKFIELD = ["om_rb_esh"]
NEW_FIELDS = tuple(_HIST + _CTX + _FORM + _COND + _QBCH + _QBV + _EVENTS + _TREND + _LEVEL + _DEFQB + _ECR + _NEWS
                   + _K_IN + _WR_IN
                   + _BACKFIELD + [ECR_AGE])
# A row flag, not a field: his last played game's snap counts aren't out yet (History.snap_pending).
# Not in NEW_FIELDS, FEATURES or any export column list; the blend's column guard reads it.
SNAP_PENDING_ROW = "snap_pending"
FIELDS_VERSION = 22  # bump when a field's definition changes (offline caches key on it); 13: rank fields left (5 Dec 2026);
#                      14: points history on league scoring at RB/WR, om_ret (7 Dec 2026);
#                      15: expert ranks back with their scrape age, ecr_wk_age (owner, 7 Dec 2026)
#                      16: rz and gl count a played game without a red-zone touch as 0 at RB/WR/TE
#                          (matrix.RZ_ZERO_FILL_POS; owner, 15 Dec 2026, reports/research_rz_window.md)
#                      17: a share's denominator counts each teammate by how often he has played lately
#                          (PART_POS, History.part; owner, 16 Dec 2026, reports/wr_fix.md)
#                      18: the Blend's WR and TE stores carry rain_mm, a flag-only column (blend_model.FLAG_ONLY;
#                          owner, 19 Dec 2026, reports/rain_switch_build.md); no om_* field changes
#                      19: rule 1's share split by games played at WR and TE (model.SHARE_SPLIT_TUNED: vol, vacated)
#                          and the derived Base priors (DERIVED_R4: om_* fields at RB, WR and TE; the store's
#                          p_lvl_* and p_form_* through r4); owner, 23 Dec 2026, reports/share_split_r4_rebuild.md
#                      20: the share split by games at RB too (targets 0.75 season from the 4th healthy game, carries
#                          0.35 from the 6th: vol, share, carry_share at RB); owner, 25 Dec 2026, reports/rb_split_on.md
#                      21: rule 1's carry-over at WR (model.WR_CARRY_ON: last season's games inside a WR's season
#                          target share from his 3rd healthy game: vol, share, exp_targets at WR); owner, 26 Dec 2026,
#                          reports/wr_carry_on.md
#                      22: job 3's derived K/DEF priors on (derived_kdef.ON; owner, 28 Dec 2026: "On, minus the two
#                          shaky ones"): om_k_ppa (K_DECAY 0.45, K_TEAM_GAMES 6), def_nq_late and def_nq_r1
#                          (NQ_VET_STARTS 1); reports/research_kdef_priors.md. Task 3 of calib-season round 3 may
#                          add the WR shrink and QB_K under the same number
#                          and covers the QB row field qb_own under derived_qbstat on (owner, 28 Dec 2026: "Switch
#                          on all six"; this branch's unmerged bump to 22; qb_own's caches key on derived_qbstat.state())
# The FIELDS_VERSION a skill/QB row's om_* fields were made under (add_fields writes it): a row cached under another
# version (e.g. matrix_rows_<season>_<week>.json written before a bump) is refilled by ensure_fields. Not a field.
FIELDS_VERSION_ROW = "om_fv"


def add_fields(rows: list[dict], hist: History, gsis_of=None) -> list[dict]:
    """Adds the om_* history and availability-adjusted component fields to one
    (season, week)'s rows in place. Point-in-time: history uses only games before the
    week; availability uses each teammate's pre-kickoff chance of playing as roles read it (_p_roles).
    gsis_of(row) -> gsis (defaults to row["gsis"])."""
    gsis_of = gsis_of or (lambda r: r.get("gsis"))
    by_team = defaultdict(list)
    starter = {}
    for r in rows:
        if r.get("pos") not in SKILL + ("QB",):
            continue
        g = gsis_of(r)
        # listed hurt now (fully healthy games, healthy_share.py): the row's status and practice line, live statuses merged
        listed = HS.hurt_line(r.get("status"), r.get("practice"), (hist.news.report(r["season"], r["week"], g) or
                                                                   (None, None, None))[2] if hist.news is not None else None)
        f = hist.features(g, r["season"], r["week"], r["pos"], r.get("team"), listed=listed)
        r.update({k: v for k, v in f.items() if not k.startswith("_")})
        if r["pos"] in SKILL:
            r.update(trend_fields(trend(hist, g, r["season"], r["week"], r["pos"], r.get("team"),
                                        _num(r.get("om_shr"))), r, r["pos"]))
            r[SNAP_PENDING_ROW] = hist.snap_pending(g, r["season"], r["week"])
        r["_f"] = f
        r["_g"] = g
        r[FIELDS_VERSION_ROW] = FIELDS_VERSION
        if r["pos"] in SKILL:
            by_team[r.get("team")].append(r)
        elif r.get("qb_start") == 1.0 and g:
            if r.get("team") not in starter or _p_roles(r) > starter[r["team"]][1]:
                starter[r.get("team")] = (g, _p_roles(r))
    qctx = {}
    for team, mates in by_team.items():
        s, w = mates[0]["season"], mates[0]["week"]
        tv = hist.team_recent(team, s, w)
        core = _core_roles(mates)
        rb = [m for m in mates if m["pos"] == "RB"]
        car_den = sum(m["_f"]["_car"] * _p_roles(m) for m in rb)
        tgt_den = sum(m["_f"]["_tgt"] * _p_roles(m) for m in mates)
        # ... and with each teammate counted by how often he has played lately (PART_POS, History.part)
        part = {id(m): (hist.part(m["_g"], team, s, w) if PART_POS and hasattr(hist, "part") else 1.0) for m in mates}
        car_den_p = sum(m["_f"]["_car"] * _p_roles(m) * part[id(m)] for m in rb)
        tgt_den_p = sum(m["_f"]["_tgt"] * _p_roles(m) * part[id(m)] for m in mates)
        # DERIVED_R4: a position with its own PART_N reads every teammate over that window (off: none, as above)
        part_n = {}
        for n in sorted({r4("PART_N", p) for p in PART_POS} - {PART_N}) if hasattr(hist, "part") else ():
            pt = {id(m): hist.part(m["_g"], team, s, w, n) for m in mates}
            part_n[n] = (pt, sum(m["_f"]["_car"] * _p_roles(m) * pt[id(m)] for m in rb),
                         sum(m["_f"]["_tgt"] * _p_roles(m) * pt[id(m)] for m in mates))
        best_c = max((m["_f"]["_car"] for m in rb if _p_roles(m) >= AV.OUT_NOW_P), default=0.0)
        best_t = defaultdict(float)
        for m in mates:
            if _p_roles(m) >= AV.OUT_NOW_P:
                best_t[m["pos"]] = max(best_t[m["pos"]], m["_f"]["_tgt"])
        for m in mates:
            f = m["_f"]
            # His share if he plays: his usage over the usage of those expected to play,
            # himself counted fully (the value is "if he plays").
            pp = _p_roles(m)
            if m["pos"] in PART_POS:
                pt, cdp, tdp = part_n.get(r4("PART_N", m["pos"]), (part, car_den_p, tgt_den_p))
                cden = cdp - f["_car"] * pp * pt[id(m)] + f["_car"]
                tden = tdp - f["_tgt"] * pp * pt[id(m)] + f["_tgt"]
            else:
                cden = car_den - f["_car"] * pp + f["_car"]
                tden = tgt_den - f["_tgt"] * pp + f["_tgt"]
            csh = f["_car"] / cden if (m["pos"] == "RB" and cden > 0) else 0.0
            tsh = f["_tgt"] / tden if tden > 0 else 0.0
            xc, xt = csh * tv["rb_car"], tsh * tv["tgt"]
            xp = xc * f["_ppc"] + xt * f["_ppt"]
            lead = (m["pos"] == "RB" and f["_car"] > 0 and f["_car"] >= best_c) or \
                   (m["pos"] != "RB" and f["_tgt"] > 0 and f["_tgt"] >= best_t[m["pos"]])
            imp = _num(m.get("implied"), 22.0)
            m.update(om_csh=csh, om_tsh=tsh, om_xcar=xc, om_xtgt=xt, om_xpts=xp,
                     om_xpts_imp=xp * imp / 22.0, om_lead=1.0 if lead else 0.0,
                     # Only a stand-in for a row without the matrix's opp_x_imp (not an input).
                     om_opp_x_imp=(xc + xt) / max(tv["rb_car"] + tv["tgt"], 1.0) * imp)
            # Conditional shares: when a core teammate is expected out (p_play_roles < 0.5), his
            # share in the games he played WITHOUT them, shrunk toward the pro-rata share
            # above by COND_K games (reports/own_model_study.json: a WR1 out moves +28% of
            # targets to the WR2 and +15% to the TE1, but slightly fewer to the RB1).
            core_x, COND_K = r4("COND_CORE", m["pos"]), r4("COND_K", m["pos"])   # this row's (today's unless DERIVED_R4)
            out_now = {o["_g"] for o in mates if o is not m and o["_g"] and _p_roles(o) < AV.OUT_NOW_P
                       and (o["_f"]["_tgt"] >= COND_CORE_TGT * core_x * tv["tgt"]
                            or (o["pos"] == "RB" and o["_f"]["_car"] >= COND_CORE_CAR * core_x * tv["rb_car"]))}
            cu = hist.cond_usage(m["_g"], team, s, w, out_now, pos=m["pos"]) if (out_now and m["_g"]) else {"n": 0}
            n = cu["n"]
            tsh_c, csh_c = tsh, csh
            if n > 0 and cu["team_tgt"] > 0:
                tsh_c = (cu["tgt"] / cu["team_tgt"] * n + COND_K * tsh) / (n + COND_K)
            if n > 0 and m["pos"] == "RB" and cu["team_car"] > 0:
                csh_c = (cu["car"] / cu["team_car"] * n + COND_K * csh) / (n + COND_K)
            xc_c, xt_c = csh_c * tv["rb_car"], tsh_c * tv["tgt"]
            xp_c = xc_c * f["_ppc"] + xt_c * f["_ppt"]
            m.update(om_tsh_c=tsh_c, om_csh_c=csh_c, om_xtgt_c=xt_c, om_xcar_c=xc_c, om_xpts_c=xp_c,
                     om_xpts_imp_c=xp_c * imp / 22.0, om_cond_n=float(n), om_cond_dx=xp_c - xp)
            # QB change: the expected starter's first start for the team (none in its last 6
            # games), and a downgrade (qb_quality's delta, when the row has it).
            st = starter.get(team)
            m["om_newqb"] = hist.new_qb(st[0] if st else None, team, s, w)
            d = m.get("qb_good_delta")
            m["om_qbdown"] = max(-float(d), 0.0) if d is not None else 0.0
            # QB-specific team volume and catch rate: the expected starter's shrunk indices
            # against the QBs behind the team's recent volume (targets, RB carries) and behind
            # his own points per target (his last 16 games). 1.0 when it's the same QB.
            q = qctx.get(team)
            if q is None:
                q = qctx[team] = _team_qb(hist, team, s, w, st[0] if st else None)
            cr = _cr_ratio(hist, m["_g"], m["pos"], s, w, q["idx"]) if q["idx"] else 1.0
            qv, qc = q["vol"], q["car"]
            xt_q, xc_q = xt * qv, (xc * qc if m["pos"] == "RB" else xc)
            xp_q = xc_q * f["_ppc"] + xt_q * f["_ppt"] * cr
            # ... and with the conditional shares (a teammate out and a QB change together)
            xt_cq, xc_cq = xt_c * qv, (xc_c * qc if m["pos"] == "RB" else xc_c)
            xp_cq = xc_cq * f["_ppc"] + xt_cq * f["_ppt"] * cr
            m.update(om_qvol=qv, om_qcar=qc, om_qcr=cr, om_qchg=q["chg"], om_xtgt_q=xt_q, om_xcar_q=xc_q,
                     om_xpts_q=xp_q, om_xpts_imp_q=xp_q * imp / 22.0, om_qstarts=float(q["starts"]),
                     om_xtgt_cq=xt_cq, om_xcar_cq=xc_cq, om_xpts_cq=xp_cq, om_xpts_imp_cq=xp_cq * imp / 22.0)
            # Event flags (evaluation subsets, never inputs): a WR1/WR2/TE1/RB1 teammate expected
            # out, and a new team (a trade or signing: under 3 of his last 16 games for this team,
            # some for another).
            m["om_mate_out"] = 1.0 if any(o is not None and o is not m and _p_roles(o) < AV.OUT_NOW_P
                                          for o in core.values()) else 0.0
            m["om_newteam"] = _new_team(hist, m["_g"], team, s, w)
    for r in rows:
        if r.get("pos") == "DEF" and r.get("team"):
            # the opponent's expected starter: qb_context's (live rows carry it), else its QB row with qb_start
            o = hist.opp.get((r["team"], r["season"], r["week"]))
            st = r.get("opp_qb") or (starter.get(o) or (None,))[0]
            r.update(def_fields(hist, r["team"], r["season"], r["week"], st))
    for r in rows:
        r.pop("_f", None)
        r.pop("_g", None)
    add_ecr(rows, hist)
    add_news(rows, hist, gsis_of)
    add_k(rows, hist, gsis_of)
    return rows


def add_news(rows: list[dict], hist: "History | None", gsis_of=None) -> int:
    """The news inputs (_NEWS) on RB/WR/TE rows that carry om_back / om_miss / om_shr: point-in-time
    (the reports and rosters of earlier weeks; this week's status from the row). Without news (no
    reports for the season) a returner's absence can't be told apart and the inputs are None (0).
    Returns the rows marked as injury returners."""
    import news as NW
    src = getattr(hist, "news", None) if hist is not None else None
    gsis_of = gsis_of or (lambda r: r.get("gsis"))
    n = 0
    for r in rows:
        if r.get("pos") not in SKILL:
            continue
        if src is None or r["season"] not in src.seasons_rep:
            r.update(dict.fromkeys(_NEWS))
            continue
        back = _num(r.get("om_back")) == 1.0
        # as of the game his team plays next (History.news_week): weeks not yet played add nothing
        wk = hist.news_week(r.get("team"), r["season"], r["week"]) if hasattr(hist, "news_week") else r["week"]
        f = src.features(gsis_of(r), r["season"], wk, _num(r.get("om_miss")), back,
                         cur=(r.get("status"), r.get("practice"))) if back else {}
        r.update(NW.inputs(f, back, _num(r.get("om_shr"))))
        n += r["nw_r_inj"] == 1.0
    return n


# ---------------------------------------------------------------------------
# Expert ranks (scripts/ecr_hist.py): point-in-time, the latest scrape dated before his game's date
# ---------------------------------------------------------------------------
_ECR_SRC = None


def ecr_source():
    """The build's ECR lookups (ecr_hist.provider: committed history + ledger + live file), loaded
    once; False when unavailable (the rows then carry no ranks and the model runs without them)."""
    global _ECR_SRC
    if _ECR_SRC is None:
        try:
            import ecr_hist
            _ECR_SRC = ecr_hist.provider() or False
        except Exception:  # noqa: BLE001
            _ECR_SRC = False
    return _ECR_SRC


def set_ecr_source(src) -> None:
    """Tests and offline tools: use these lookups (None reloads, False disables)."""
    global _ECR_SRC
    _ECR_SRC = src


def add_ecr(rows: list[dict], hist: "History | None" = None, src=None) -> int:
    """ECR fields on RB/WR/TE rows (None when no usable scrape) and ECR_AGE, the days from the weekly scrape
    read (the latest dated strictly before his game's date) to that date (None without one): the freshness
    gate (rank_fresh) reads it. Returns the rows given ranks."""
    src = src if src is not None else ecr_source()
    n = 0
    for r in rows:
        if r.get("pos") not in SKILL:
            continue
        day = (hist.gameday.get((r.get("team"), r["season"], r["week"])) if hist is not None else None) \
            or r.get("gameday")
        f = src.features(r.get("sleeper_id"), r["pos"], r["season"], day, _num(r.get("om_g"))) \
            if (src and day) else dict.fromkeys(_ECR)
        r.update({k: f.get(k) for k in _ECR})
        r[ECR_AGE] = _scrape_age(src, r["pos"], day) if f.get("ecr_wk_l") is not None else None
        n += f.get("ecr_wk_l") is not None
    add_backfield(rows)
    return n


def _scrape_age(src, pos: str, day: str) -> int | None:
    """Days from the weekly scrape a row reads (src.scrape: the latest dated strictly before `day`) to `day`."""
    from datetime import date
    try:
        d = src.scrape("wk", pos, str(day)[:10])
        return (date.fromisoformat(str(day)[:10]) - date.fromisoformat(d)).days if d else None
    except (AttributeError, TypeError, ValueError):
        return None


def add_backfield(rows: list[dict]) -> None:
    """om_rb_esh on one week's RB rows: his share of the 1/weekly expert rank of his team's backs
    (unranked backs count 0). None without a dated scrape (the row then uses the model without the
    ranks, as the other ECR inputs: NEEDS)."""
    teams = defaultdict(list)
    for r in rows:
        if r.get("pos") == "RB":
            if r.get("ecr_wk_l") is None:
                r["om_rb_esh"] = None
            else:
                teams[(r["season"], r["week"], r.get("team"))].append(r)
    for mates in teams.values():
        inv = [_num(m.get("ecr_wk_inv")) * (1.0 - _num(m.get("ecr_wk_na"))) for m in mates]
        tot = sum(inv)
        for m, x in zip(mates, inv):
            m["om_rb_esh"] = x / tot if tot > 0 else 0.0


# Defense vs a new starting QB, by tier (research 28 Nov 2026, reports/research_2026_11_28.md,
# reports/def_newqb.json). The opponent's expected starter (the QB row with qb_start = 1) is new when
# he started none of its last 6 games; his tier is his prior quality known before kickoff.
NQ_VET_STARTS = 16      # career starts (any team) of a veteran


def qb_tier(pick: int | None, starts: int) -> str:
    """vet (16+ career starts), r1 (pick 1-32), mid (33-100), late (101+ or undrafted)."""
    if starts >= DK.get("own_model.NQ_VET_STARTS", NQ_VET_STARTS):
        return "vet"
    if pick is not None and pick <= 32:
        return "r1"
    if pick is not None and pick <= 100:
        return "mid"
    return "late"


def def_fields(hist: History, team: str, s: int, w: int, starter: str | None) -> dict:
    """DEF row fields about the opposing expected starter (point-in-time; zeros when unknown).
    def_nq_late is an input (adopted 28 Nov 2026, sound path): a career backup or late pick making
    his first start for the opponent; defenses facing one scored +1.9 pts over projection ex post."""
    out = {k: 0.0 for k in _DEFQB}
    o = hist.opp.get((team, s, w))
    if not o or not starter:
        return out
    starts = int(hist.qb_index(starter, s, w)["starts"])
    out["def_opp_starts"] = math.log1p(starts)
    if hist.new_starter(starter, o, s, w):
        d = hist.draft.get(starter)
        t = qb_tier(d[1] if d and d[1] else None, starts)
        out.update(def_nq=1.0, def_nq_late=1.0 if t == "late" else 0.0, def_nq_r1=1.0 if t == "r1" else 0.0)
    return out


def _cap(x: float, k: str) -> float:
    lo, hi = QB_CAP[k]
    return min(hi, max(lo, x))


def _team_qb(hist: History, team: str, s: int, w: int, starter: str | None) -> dict:
    """The expected starter against the starters of the team's recent games (the games behind
    team_recent). Without a known starter, the latest one (no change)."""
    win = hist.window(team, s, w)
    behind = [hist.starter_of(team, a, b) for a, b in win]
    behind = [g for g in behind if g]
    st = starter or (behind[-1] if behind else None)
    if not st or not behind:
        return {"vol": 1.0, "car": 1.0, "chg": 0.0, "idx": None, "starts": 0}
    me = hist.qb_index(st, s, w)
    them = [hist.qb_index(g, s, w) for g in behind]
    mt = sum(x["tgt"] for x in them) / len(them)
    mc = sum(x["rb_car"] for x in them) / len(them)
    return {"vol": _cap(me["tgt"] / mt, "vol") if mt else 1.0, "car": _cap(me["rb_car"] / mc, "vol") if mc else 1.0,
            "chg": 0.0 if st in behind else 1.0, "idx": me, "qb": st, "starts": me["starts"]}


def _cr_ratio(hist: History, g: str | None, pos: str, s: int, w: int, me: dict) -> float:
    """The expected starter's catch rate for this position against the starters behind this
    player's own last 16 games (each weighted by his targets in that game)."""
    if not g:
        return 1.0
    k = "cr_" + pos if pos in SKILL else "cr"
    num = den = 0.0
    for (gs, gw), gm in hist.before(g, s, w)[-16:]:
        q = hist.starter_of(gm["team"], gs, gw)
        if not q or gm["tgt"] <= 0:
            continue
        num += gm["tgt"] * hist.qb_index(q, s, w)[k]
        den += gm["tgt"]
    return _cap(me[k] / (num / den), "cr") if den and num else 1.0


def _core_roles(mates: list[dict]) -> dict:
    """WR1, WR2, TE1 (by usual targets) and RB1 (by usual carries) among the team's rows."""
    def top(pos, key, i):
        xs = sorted((m for m in mates if m["pos"] == pos and m["_f"][key] > 0), key=lambda m: -m["_f"][key])
        return xs[i] if len(xs) > i else None
    return {"WR1": top("WR", "_tgt", 0), "WR2": top("WR", "_tgt", 1), "TE1": top("TE", "_tgt", 0),
            "RB1": top("RB", "_car", 0)}


def _new_team(hist: History, g: str | None, team: str, s: int, w: int) -> float:
    past = hist.before(g, s, w)[-16:] if g else []
    mine = sum(1 for _, gm in past if gm["team"] == team)
    return 1.0 if past and mine < 3 and any(gm["team"] != team for _, gm in past) else 0.0


# ---------------------------------------------------------------------------
# Kicker inputs (research Dec 2026, reports/research_k_2026_12.md; scripts/research_k.py)
# ---------------------------------------------------------------------------
# League kicker scoring pays by distance (3 to 39 yards, 4 for 40-49, 5 for 50+, a miss -1), so a
# try is worth more the longer it is and the better the kicker. om_k_ppa = expected points a try:
# the team's distance mix (its 40-49 and 50+ shares, the 50+ share half his own: the leg the coach
# trusts) x his make chance at each distance (the league's logistic make curve + his skill in
# log-odds, shrunk) x the league's points. om_k_imp2 = implied points squared: kicker points bend
# with the team's scoring. Adopted on the sound path: +0.44% pooled (z 2.5), wins or ties every
# season; own_model K vs the matrix -0.35% -> +0.09%.
K_SEASONS = 3              # seasons of his kicks before this one (and this season's earlier weeks)
K_DECAY = 0.7              # weight of a kick a season earlier
K_SKILL_K = 20.0           # attempts of league-average evidence in his skill (x 0.15 logit information)
K_LONG_PRIOR = (2.0, 0.15)  # attempts at a 15% 50+ share in his own long share
K_TEAM_GAMES = 16          # the team's last 16 games (last season's at PREV_W)
K_TEAM_PRIOR = 8.0         # attempts of the league's mix in the team's mix
K_BUCKET_D = (32.0, 44.5, 53.0)   # a typical try in each scoring bucket (yards)
K_PTS = {"fgm_30_39": 3.0, "fgm_40_49": 4.0, "fgm_50p": 5.0, "fgmiss": -1.0}   # league default


def _dists(v) -> list[int]:
    out = []
    for x in str(v or "").replace(",", ";").split(";"):
        x = x.strip()
        if x:
            try:
                out.append(int(float(x)))
            except ValueError:
                pass
    return out


def _k_bucket(d: float) -> int:
    return 0 if d < 40 else 1 if d < 50 else 2


def k_logit(att: list[tuple[float, int]], iters: int = 25) -> tuple[float, float]:
    """make ~ logistic(a + b (dist - 40)) by Newton steps (stdlib)."""
    a, b = 2.0, -0.1
    for _ in range(iters):
        ga = gb = haa = hab = hbb = 0.0
        for d, m in att:
            x = d - 40.0
            p = 1.0 / (1.0 + math.exp(-(a + b * x)))
            ga += m - p
            gb += (m - p) * x
            q = p * (1 - p)
            haa += q
            hab += q * x
            hbb += q * x * x
        det = haa * hbb - hab * hab
        if det <= 1e-12:
            break
        da, db = (hbb * ga - hab * gb) / det, (haa * gb - hab * ga) / det
        a, b = a + da, b + db
        if abs(da) < 1e-7 and abs(db) < 1e-9:
            break
    return a, b


def k_make(a: float, b: float, d: float, skill: float = 0.0) -> float:
    return 1.0 / (1.0 + math.exp(-(a + b * (d - 40.0) + skill)))


class KickIndex:
    """Field-goal tries by distance from nflverse weekly stats (fg_made_list / fg_missed_list /
    fg_blocked_list), regular season: per kicker and per team-game. Point-in-time lookups."""

    def __init__(self, seasons: dict):
        self.kicker = defaultdict(list)   # gsis -> [((s, w), team, [(dist, made)])]
        team = defaultdict(lambda: [0, 0, 0])
        for s, rows in (seasons or {}).items():
            for r in rows:
                if r.get("position") != "K" or r.get("season_type", "REG") != "REG":
                    continue
                w = int(r["week"])
                tries = [(d, 1) for d in _dists(r.get("fg_made_list"))] + \
                        [(d, 0) for d in _dists(r.get("fg_missed_list")) + _dists(r.get("fg_blocked_list"))]
                self.kicker[r["player_id"]].append(((int(s), w), r.get("team"), tries))
                t = team[(r.get("team"), int(s), w)]
                for d, _ in tries:
                    t[_k_bucket(d)] += 1
        self.tries = sum(len(tr) for v in self.kicker.values() for _, _, tr in v)   # 0: no distance lists
        self.team = defaultdict(list)     # team -> [((s, w), [n0, n1, n2])]
        for (t, s, w), v in team.items():
            self.team[t].append(((s, w), v))
        for d in (self.kicker, self.team):
            for v in d.values():
                v.sort(key=lambda x: x[0])
        self._curve: dict = {}

    def curve(self, s: int) -> tuple[float, float, list[float]]:
        """The league's make curve and distance mix from the K_SEASONS seasons before s."""
        if s not in self._curve:
            att = [(d, m) for v in self.kicker.values() for (ys, _), _, tr in v if s - K_SEASONS <= ys < s
                   for d, m in tr]
            n = [0, 0, 0]
            for d, _ in att:
                n[_k_bucket(d)] += 1
            tot = sum(n)
            a, b = k_logit(att) if len(att) > 200 else (2.4, -0.11)
            self._curve[s] = (a, b, [x / tot for x in n] if tot else [0.55, 0.28, 0.17])
        return self._curve[s]

    def team_mix(self, team: str, s: int, w: int) -> list[float]:
        """Shares of the team's tries under 40, 40-49 and 50+ over its last K_TEAM_GAMES games
        (this season's first, last season's at PREV_W), shrunk toward the league's mix."""
        lg = self.curve(s)[2]
        games = [x for x in self.team.get(team, []) if x[0][0] == s and x[0][1] < w][::-1]
        prev = [x for x in self.team.get(team, []) if x[0][0] == s - 1][::-1]
        n = [0.0, 0.0, 0.0]
        n_games = DK.get("own_model.K_TEAM_GAMES", K_TEAM_GAMES)
        for (ys, _), v in games[:n_games] + prev[:max(0, n_games - len(games))]:
            wt = 1.0 if ys == s else r4("PREV_W", "K")
            for i in range(3):
                n[i] += wt * v[i]
        tot = sum(n)
        return [(n[i] + K_TEAM_PRIOR * lg[i]) / (tot + K_TEAM_PRIOR) for i in range(3)]

    def skill(self, gsis: str | None, s: int, w: int) -> dict:
        """His make skill over the league's curve (log-odds, shrunk) and his own 50+ share."""
        a, b, _ = self.curve(s)
        res = info = n = long_ = 0.0
        for (ys, yw), _, tries in self.kicker.get(gsis or "", []):
            if not ((ys == s and yw < w) or s - K_SEASONS <= ys < s):
                continue
            wt = DK.get("own_model.K_DECAY", K_DECAY) ** (s - ys)
            for d, m in tries:
                p = k_make(a, b, d)
                res += wt * (m - p)
                info += wt * p * (1 - p)
                n += wt
                long_ += wt * (d >= 50)
        k, p0 = K_LONG_PRIOR
        return {"skill": res / (info + K_SKILL_K * 0.15), "sh50": (long_ + k * p0) / (n + k), "n": n}


def k_fields(kicks: KickIndex, gsis: str | None, team: str, s: int, w: int, implied: float,
             scoring: dict | None = None) -> dict:
    """om_k_ppa (expected points a field-goal try) and om_k_imp2 for one K row, point-in-time."""
    sc = {**K_PTS, **{k: v for k, v in (scoring or {}).items() if k in K_PTS}}
    a, b, _ = kicks.curve(s)
    mix = kicks.team_mix(team, s, w)
    me = kicks.skill(gsis, s, w)
    sh2 = 0.5 * mix[2] + 0.5 * me["sh50"]
    shares = (max(1.0 - mix[1] - sh2, 0.0), mix[1], sh2)
    pts = (sc["fgm_30_39"], sc["fgm_40_49"], sc["fgm_50p"])
    ppa = 0.0
    for sh, pt, d in zip(shares, pts, K_BUCKET_D):
        p = k_make(a, b, d, me["skill"])
        ppa += sh * (p * pt + (1 - p) * sc["fgmiss"])
    return {"om_k_ppa": ppa, "om_k_imp2": implied * implied}


def add_k(rows: list[dict], hist: "History | None", gsis_of=None) -> int:
    """The kicker inputs (_K_IN) on K rows. Without kick history the inputs are None (the model's
    defaults). Returns the rows filled."""
    kicks = getattr(hist, "kicks", None) if hist is not None else None
    gsis_of = gsis_of or (lambda r: r.get("gsis"))
    n = 0
    for r in rows:
        if r.get("pos") != "K":
            continue
        if not kicks or not kicks.tries:
            r.update(dict.fromkeys(_K_IN))
            continue
        r.update(k_fields(kicks, gsis_of(r), r.get("team"), r["season"], r["week"], _num(r.get("implied"), 22.0),
                          getattr(hist, "k_scoring", None)))
        n += 1
    return n


def ensure_fields(rows: list[dict], hist: History, gsis_of=None) -> int:
    """add_fields for every (season, week) whose skill/QB rows lack the om_* fields (e.g.
    data/training packed before own_model existed). Returns how many weeks it filled.
    gsis_of: e.g. lambda r: r.get("gsis") or U.id_map.get(r.get("sleeper_id"))."""
    by_sw = defaultdict(list)
    for r in rows:
        by_sw[(r["season"], r["week"])].append(r)
    n = 0
    for rs in by_sw.values():
        if any(_missing(r) for r in rs):
            add_fields(rs, hist, gsis_of)
            n += 1
        else:
            if any(r.get("pos") in SKILL and ("ecr_wk_l" not in r or ECR_AGE not in r) for r in rs):
                add_ecr(rs, hist)          # cheap: rows packed before the ranks existed
            elif any(r.get("pos") == "RB" and "om_rb_esh" not in r for r in rs):
                add_backfield(rs)          # cheap: rows packed before the backfield share existed
            if any(r.get("pos") in SKILL and "nw_r_inj" not in r for r in rs):
                add_news(rs, hist, gsis_of)   # cheap: rows packed before the news inputs existed
            if any(r.get("pos") == "K" and "om_k_ppa" not in r for r in rs):
                add_k(rs, hist, gsis_of)      # cheap: rows packed before the kicker inputs existed
    return n


def _missing(r: dict) -> bool:
    """A skill/QB row without the om_* history, or without a newer field the inputs use
    (the form, conditional-share and QB-change fields are computed but, as tested, not inputs:
    rows packed without them need no refill)."""
    if r.get("pos") == "DEF":
        return any(n not in r for n in FEATURES["DEF"] if n in _DEFQB)
    if r.get("pos") not in SKILL + ("QB",):
        return False
    if "om_shr" not in r:
        return True
    if r.get("pos") in SKILL and r.get(FIELDS_VERSION_ROW) != FIELDS_VERSION:
        return True             # made under another FIELDS_VERSION (or before the stamp): e.g. a cached week's rows
    return any(n not in r for n in FEATURES.get(r["pos"], ()) if n in _FORM + _COND + _QBCH + _QBV + _TREND)


# ---------------------------------------------------------------------------
# Fitting (stdlib; scripts/own_model_eval.py has the same fit in numpy)
# ---------------------------------------------------------------------------
def value(r: dict, name: str) -> float:
    """One input, never from Sleeper: the field, else its fill chain, else a default."""
    v = r.get(name)
    if v is None and name == "snap_x_imp":
        v = value(r, "snap4") * value(r, "implied")
    if v is None and name == "om_k_imp2":
        v = value(r, "implied") ** 2
    if v is None and name == W15:
        v = 1.0 if value(r, "wind") >= W15_MPH else 0.0
    if v is None:
        for alt in FALLBACK.get(name, ()):
            if r.get(alt) is not None:
                v = r[alt]
                break
    if v is None:
        v = DEFAULTS.get(name, 0.0)
    return _num(v, DEFAULTS.get(name, 0.0))


def vector(r: dict, names: list[str]) -> list[float]:
    r = clean_row(r)
    return [value(r, n) for n in names]


def calib_bin(v: float) -> int:
    return sum(1 for e in CALIB_EDGES if v >= e)


def _pav_median(blocks: list[list]) -> list[list]:
    """Pool-adjacent-violators for the median (L1 isotonic regression). blocks: [[xs, ys], ...] in
    order of x, each list sorted; returns pooled blocks whose medians of y never fall."""
    out: list[list] = []
    for b in blocks:
        out.append([list(b[0]), list(b[1])])
        while len(out) > 1 and statistics.median(out[-2][1]) > statistics.median(out[-1][1]):
            hi = out.pop()
            lo = out[-1]
            lo[0] = sorted(lo[0] + hi[0])
            lo[1] = sorted(lo[1] + hi[1])
    return out


def _knots(blocks: list[list]) -> list[list[float]]:
    """[[x, y]]: each block's median raw value and median actual, x strictly increasing (blocks with
    the same median x keep the later, higher y), y non-decreasing."""
    ks: list[list[float]] = []
    for xs, ys in blocks:
        x, y = float(statistics.median(xs)), float(statistics.median(ys))
        if ks and x <= ks[-1][0]:
            ks[-1][1] = max(ks[-1][1], y)
        else:
            ks.append([x, y])
    for i in range(1, len(ks)):            # guard: non-decreasing after the merge above
        ks[i][1] = max(ks[i][1], ks[i - 1][1])
    return ks


def calib_fit(vals: list[float], actuals: list[float], mode: str | None = None) -> dict:
    """The median calibration from training rows: ridge value -> actual points. Returns
    {"mode": "step", "offsets": {bin: median residual}} or {"mode": ..., "knots": [[x, y], ...]}."""
    mode = mode or CALIB_MODE
    if mode not in CALIB_MODES:
        raise ValueError(f"unknown calibration mode {mode!r}")
    pairs = sorted(zip((float(v) for v in vals), (float(a) for a in actuals)))
    if mode == "step":
        res = defaultdict(list)
        for v, a in pairs:
            res[calib_bin(v)].append(a - v)
        return {"mode": "step", "offsets": {b: statistics.median(x) for b, x in res.items() if len(x) >= CALIB_MIN}}
    if mode == "interp":
        bins = defaultdict(lambda: ([], []))
        for v, a in pairs:
            bins[calib_bin(v)][0].append(v)
            bins[calib_bin(v)][1].append(a)
        # each bin is one knot (centre, centre + median offset); pooled where the knots would fall
        blocks = []
        for b in sorted(bins):
            xs, ys = bins[b]
            if len(xs) >= CALIB_MIN:
                c = statistics.median(xs)
                y = c + statistics.median([a - v for v, a in zip(xs, ys)])
                blocks.append([[c] * len(xs), [y] * len(xs)])   # weight = rows in the bin
        return {"mode": mode, "knots": _knots(_pav_median(blocks))}
    # isotonic: consecutive blocks of CALIB_ISO_BLOCK rows (a short tail joins the last), then PAV
    n, size = len(pairs), max(int(CALIB_ISO_BLOCK), 1)
    if n < max(size, CALIB_MIN):
        return {"mode": mode, "knots": []}
    cuts = [i * size for i in range(n // size)]
    blocks = []
    for i, c in enumerate(cuts):
        end = cuts[i + 1] if i + 1 < len(cuts) else n
        blocks.append([[p[0] for p in pairs[c:end]], sorted(p[1] for p in pairs[c:end])])
    return {"mode": mode, "knots": _knots(_pav_median(blocks))}


def calib_value(cal: dict | None, v: float) -> float:
    """The calibrated value of ridge value v (before the floor at 0)."""
    if not cal:
        return v
    if cal.get("mode", "step") == "step":
        return v + (cal.get("offsets") or {}).get(calib_bin(v), 0.0)
    ks = cal.get("knots") or []
    if not ks:
        return v
    if v <= ks[0][0]:
        return v + ks[0][1] - ks[0][0]
    if v >= ks[-1][0]:
        return v + ks[-1][1] - ks[-1][0]
    i = bisect.bisect_right([k[0] for k in ks], v)
    (x0, y0), (x1, y1) = ks[i - 1], ks[i]
    return y0 + (y1 - y0) * (v - x0) / (x1 - x0)


def calib_offset(m: dict, v: float) -> float:
    """Median calibration's offset for ridge value v under model m (0.0 when none)."""
    cal = m.get("calib")
    if not cal or cal.get("mode", "step") == "step":
        offs = m.get("offsets") or {}
        return offs.get(calib_bin(v), 0.0) if offs else 0.0
    return calib_value(cal, v) - v


def calibrate_model(m: dict, vals: list[float], actuals: list[float], mode: str | None = None) -> dict:
    """Give fitted model m its median calibration from its training rows' ridge values and points
    (the live CALIB_MODE unless `mode`). The one place a model gets it: fit and the challengers'
    Engine both call this."""
    cal = calib_fit(vals, actuals, mode)
    m["calib"] = cal
    m["offsets"] = cal.get("offsets", {})     # the step mode's bins ({} for the other modes)
    return m


def _shares(rows: list[dict], current: int) -> list[float]:
    from model import ramp_share
    count = defaultdict(int)
    for r in rows:
        count[r["season"]] += 1
    cur_weeks = len({r["week"] for r in rows if r["season"] == current})
    return [ramp_share(r["season"], current, cur_weeks) / count[r["season"]] for r in rows]


def _train(rows: list[dict], pos: str, names: list[str]) -> tuple[list[dict], list[list[float]]]:
    """The rows a model with these inputs is fitted on (games he played, every NEEDS input present)
    and their input vectors."""
    need = [n for n in names if n in NEEDS]
    data = [r for r in rows if r.get("pos") == pos and r.get("played") and r.get("actual") is not None
            and all(r.get(n) is not None for n in need)]
    return data, [vector(r, names) for r in data]


def _solve_ridge(X: list[list[float]], y: list[float], w: list[float], lam: float) -> list[float] | None:
    """Weighted least squares with a ridge penalty lam on every coefficient but the first (the
    intercept). The normal equations are accumulated over the upper triangle only: one pass costs
    about a twentieth of model.wls with penalty rows (0.4 s for TE's 8,900 rows x 48 inputs)."""
    n = len(X[0])
    A = [[0.0] * n for _ in range(n)]
    b = [0.0] * n
    for r, yy, ww in zip(X, y, w):
        for i in range(n):
            wi = ww * r[i]
            if wi:
                Ai = A[i]
                b[i] += wi * yy
                for j in range(i, n):
                    Ai[j] += wi * r[j]
    for i in range(n):
        for j in range(i):
            A[i][j] = A[j][i]
        if i:
            A[i][i] += lam
    for c in range(n):
        p = max(range(c, n), key=lambda k: abs(A[k][c]))
        if abs(A[p][c]) < 1e-12:
            return None
        A[c], A[p], b[c], b[p] = A[p], A[c], b[p], b[c]
        for k in range(n):
            if k != c:
                f = A[k][c] / A[c][c]
                if f:
                    A[k] = [x - f * z for x, z in zip(A[k], A[c])]
                    b[k] -= f * b[c]
    return [b[i] / A[i][i] for i in range(n)]


def fit_median(rows: list[dict], pos: str, current: int, m: dict, iters: int | None = None) -> list[float] | None:
    """The direct median fit's coefficients for mean model m (fit()'s, same rows): least absolute
    deviation on m's standardised inputs by iteratively reweighted least squares, from the ridge
    solution. Each pass weights a row by its data weight / max(|miss|, LAD_EPS), and the penalty
    keeps the ridge fit's ratio to the total weight (lam x sum(a) / sum(w)): the rule named before
    the full check, never tuned. None when a pass can't be solved."""
    names = m["names"]
    data, xs = _train(rows, pos, names)
    if len(data) != m["n"]:
        return None
    wts = _shares(data, current)
    tw = sum(wts)
    k = len(names)
    X = [[1.0] + [(x[i] - m["mu"][i]) / m["sd"][i] for i in range(k)] for x in xs]
    y = [float(r["actual"]) for r in data]
    lam = ridge(pos) * tw / len(data)
    beta = list(m["beta"])
    for _ in range(LAD_ITERS if iters is None else iters):
        a = [w / max(abs(yy - sum(b * z for b, z in zip(beta, r))), LAD_EPS) for r, yy, w in zip(X, y, wts)]
        beta = _solve_ridge(X, y, a, lam * sum(a) / tw)
        if beta is None:
            return None
    return beta


def median_model(m: dict, beta: list[float]) -> dict:
    """Mean model m with the median fit's coefficients for the shown number: no median shift (the
    fit is the median), and the ridge coefficients kept for the mean (mean_of)."""
    out = {k: v for k, v in m.items() if k != "calib"}
    out.update(beta=list(beta), mean_beta=list(m["beta"]), offsets={}, fit="median")
    return out


def uses_median(pos: str, names: list[str]) -> bool:
    """Whether the model of `pos` on inputs `names` is the median fit: the position is on "median".
    Both of a position's models (with and without the NEEDS ranks) are (reports/research_ranks_back.md), so
    `names` doesn't matter; the argument is kept for the callers."""
    return FIT_MODE.get(pos, "mean_shift") == "median"


def rank_fresh(r: dict) -> bool:
    """Whether the row's weekly expert rank is fresh enough for the rank model: at RB and WR the scrape must be
    at most RANK_FRESH_DAYS days before his game's date (ECR_AGE; strictly before it, as add_ecr reads it); other
    positions need only a usable scrape. A row without an age at RB/WR is not fresh."""
    if r.get("pos") not in RANK_GATED_POS:
        return True
    a = r.get(ECR_AGE)
    try:
        return a is not None and 1 <= float(a) <= RANK_FRESH_DAYS
    except (TypeError, ValueError):
        return False


def uses_ranks(r: dict, names=None) -> bool:
    """Whether a row runs on the model with the NEEDS inputs: it has every one its position uses (`names`, default
    FEATURES) and its scrape is fresh (rank_fresh). One rule for OwnModels, the walks and the challengers."""
    names = FEATURES.get(r.get("pos"), []) if names is None else names
    need = [n for n in names if n in NEEDS]
    return bool(need) and all(r.get(n) is not None for n in need) and rank_fresh(r)


def median_cfg(pos: str) -> list:
    """The constants a cached median fit was made under: a file made under others is never read."""
    return [FIELDS_VERSION, LAD_EPS, LAD_ITERS, ridge(pos)]


FIT_EARLIER = "median_earlier_fit"     # the label of a fast build serving an earlier week's median fit


def fit_label(m: dict | None) -> str | None:
    """How a model's shown number was fitted, for the ledger: "mean_shift", "median", or
    FIT_FALLBACK (a median position served by the mean fit + shift: no cached median fit)."""
    return None if not m else m.get("fit_label") or m.get("fit") or "mean_shift"


def median_key(m: dict, pos: str) -> str:
    """Fingerprint of a median fit's training data and settings: the ridge solution (a function of
    every training row and weight), the inputs and the fit's constants."""
    import hashlib
    blob = json.dumps([FIELDS_VERSION, pos, m["names"], m["n"], LAD_EPS, LAD_ITERS, ridge(pos),
                       [round(b, 9) for b in m["beta"]]])
    return hashlib.sha1(blob.encode()).hexdigest()


def fit(rows: list[dict], pos: str, current: int, names: list[str] | None = None) -> dict:
    """Ridge on standardised inputs, rows weighted by the data policy's ramp (as matrix.fit),
    only games he played. Then median offsets per projection bin (this season and last)."""
    from model import wls
    names = list(names or FEATURES[pos])
    data, xs = _train(rows, pos, names)
    if len(data) < 30:
        return {}
    wts = _shares(data, current)
    tw = sum(wts)
    k = len(names)
    mu = [sum(w * x[i] for x, w in zip(xs, wts)) / tw for i in range(k)]
    sd = [math.sqrt(sum(w * (x[i] - mu[i]) ** 2 for x, w in zip(xs, wts)) / tw) or 1.0 for i in range(k)]
    X = [[1.0] + [(x[i] - mu[i]) / sd[i] for i in range(k)] for x in xs]
    y = [float(r["actual"]) for r in data]
    lam = ridge(pos) * tw / len(data)
    ww = list(wts)
    for i in range(k):
        row = [0.0] * (k + 1)
        row[i + 1] = 1.0
        X.append(row); y.append(0.0); ww.append(lam)
    beta = wls(X, y, ww)
    if beta is None:
        return {}
    m = {"pos": pos, "names": names, "mu": mu, "sd": sd, "beta": beta, "n": len(data), "offsets": {}}
    if pos in CALIB_POS:
        keep = [(r, x) for r, x in zip(data, xs) if r["season"] >= current - 1]
        calibrate_model(m, [_ridge(m, x) for _, x in keep], [r["actual"] for r, _ in keep])
    return m


_LAYER_PARAMS = None


def layer_params() -> dict:
    """qb_quality's downgrade-layer parameters with TE's fitted downgrade side applied (the matrix's
    own TE layer keeps data/qb_upgrade_params.json as is)."""
    global _LAYER_PARAMS
    if _LAYER_PARAMS is None:
        import copy
        try:
            import qb_quality
            prm = copy.deepcopy(qb_quality._upgrade_params())
        except Exception:  # noqa: BLE001
            prm = {}
        te = ((prm.get("positions") or {}).get("TE") or {}).get("down")
        if te:
            te["apply"] = True
        _LAYER_PARAMS = prm
    return _LAYER_PARAMS


def qb_layer(pos: str, v: float, r: dict) -> tuple[float, str]:
    """(multiplier, label) of the QB-downgrade layer for our projection v (1.0 when none)."""
    prm = layer_params()
    if not prm or v is None:
        return 1.0, ""
    import qb_quality
    mult, det = qb_quality.qb_upgrade_adj(pos, v, r, prm)
    return mult, det.get("label", "QB change") if det else ""


def _ridge(m: dict, x: list[float]) -> float:
    v = m["beta"][0] + sum(m["beta"][i + 1] * (x[i] - m["mu"][i]) / m["sd"][i] for i in range(len(x)))
    return max(v, 0.0)


def predict(m: dict, r: dict) -> tuple[float | None, list[dict]]:
    """(value if he plays, each input's points)."""
    if not m:
        return None, []
    x = vector(r, m["names"])
    contrib, val = [], m["beta"][0]
    for i, n in enumerate(m["names"]):
        c = m["beta"][i + 1] * (x[i] - m["mu"][i]) / m["sd"][i]
        val += c
        contrib.append({"factor": n, "label": LABELS.get(n, n), "value": round(x[i], 2), "points": round(c, 2)})
    val = max(val, 0.0)
    off = calib_offset(m, val)
    if off:
        new = max(val + off, 0.0)
        contrib.append({"factor": "calib", "label": LABELS["calib"], "value": round(off, 2), "points": round(new - val, 2)})
        val = new
    if m["pos"] in QB_LAYER_POS:
        mult, lab = qb_layer(m["pos"], val, r)
        if mult != 1.0:
            contrib.append({"factor": "qb_change", "label": lab, "value": round(mult, 4),
                            "points": round(val * (mult - 1.0), 2)})
            val = val * mult
    if m["pos"] == "QB" and r.get("qb_start", 1.0) == 0.0 and r.get("qb_own") is not None:
        new = max(float(r["qb_own"]), 0.0)   # qb_proj.own_value: his backup share of a full game
        contrib.append({"factor": "qb_backup", "label": LABELS["qb_backup"], "value": round(new, 2),
                        "points": round(new - val, 2)})
        val = new
    return val, contrib


def pe_cfg(pos: str) -> list:
    """What a position's residuals were made under: residuals of another model are never read."""
    names = hashlib.sha1(json.dumps(FEATURES.get(pos, [])).encode()).hexdigest()[:12]
    out = [FIELDS_VERSION, FIT_MODE.get(pos, "mean_shift"), CALIB_MODE, ridge(pos), names]
    import derived_qbstat   # QB residuals made under another qb_own are never read ("" while off: key unchanged)
    return out + [derived_qbstat.stamp()] if pos == "QB" and derived_qbstat.stamp() else out


class Residuals:
    """The champion's walk-forward residuals (actual - shown number before the player effect), by
    position and player: {pos: {player key: [[season, week, residual], ...]}}. cfg: {pos: pe_cfg
    when packed} (None: not checked, for tests); through: the last [season, week] packed."""

    def __init__(self, resid: dict, cfg: dict | None = None, through=None):
        self.resid = {p: {k: [(int(s), int(w), float(x)) for s, w, x in v] for k, v in d.items()}
                      for p, d in (resid or {}).items()}
        self.cfg, self.through = cfg, tuple(through) if through else None
        self._weeks: dict = {}
        self._tot: dict = {}

    @classmethod
    def load(cls, path=None) -> "Residuals | None":
        """The packed walk, or None when there is none or it can't be read (then: no effect)."""
        try:
            d = json.loads(gzip.decompress(Path(path or PE_PACK).read_bytes()))
            return cls(d["resid"], d.get("cfg") or {}, d.get("through"))
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def usable(self, pos: str) -> bool:
        """This position's residuals exist and were made under today's model."""
        return pos in self.resid and (self.cfg is None or self.cfg.get(pos) == pe_cfg(pos))

    def _before(self, pos: str, season: int, week: int) -> tuple[float, float]:
        """(weighted sum, weight) of the position's residuals before (season, week), last season's at PE_PAST_W."""
        key = (pos, season, week)
        if key not in self._tot:
            if pos not in self._weeks:
                by = defaultdict(lambda: [0.0, 0])
                for games in self.resid.get(pos, {}).values():
                    for s, w, x in games:
                        by[(s, w)][0] += x
                        by[(s, w)][1] += 1
                self._weeks[pos] = dict(by)
            sm = n = 0.0
            for (s, w), (x, c) in self._weeks[pos].items():
                wt = (1.0 if w < week else 0.0) if s == season else (PE_PAST_W if s == season - 1 else 0.0)
                sm += wt * x
                n += wt * c
            self._tot[key] = (sm, n)
        return self._tot[key]

    def effect(self, pos: str, key, season: int, week: int, k: float | None = None) -> tuple[float, float]:
        """(effect in points, n): only his games strictly before (season, week), this season and last.
        (0, 0) without a key or a game."""
        k = PE_K if k is None else k
        sw = sn = 0.0
        for s, w, x in (self.resid.get(pos, {}).get(key) or ()) if key else ():
            wt = (1.0 if w < week else 0.0) if s == season else (PE_PAST_W if s == season - 1 else 0.0)
            sw += wt * x
            sn += wt
        if not sn:
            return 0.0, 0.0
        psum, pn = self._before(pos, season, week)
        return sn / (sn + k) * (sw / sn - (psum / pn if pn else 0.0)), sn


class OwnModels:
    """One fitted model per position, fitted lazily on rows known before the week."""

    def __init__(self, rows: list[dict], current: int, cache_dir=None, fast: bool = False,
                 residuals: "Residuals | None" = None, key_of=None):
        """cache_dir: where median fits are kept between builds (None: every fit is made here).
        fast: a team-news build, which never makes a median fit: it reads the cache, or serves the
        mean fit + shift and says so in self.warnings.
        residuals, key_of: the player effect's residual history and the row's player key in it
        (PLAYER_EFFECT; None: no effect on any row)."""
        self.residuals, self.key_of = residuals, key_of or (lambda r: r.get("gsis"))
        self._pe_warned: set = set()
        self._pe_notes: list[str] = []              # the player effect's warnings (after the fit notes)
        self.last = max(((r["season"], r["week"]) for r in rows if r.get("played") and r.get("actual") is not None),
                        default=None)
        self.rows = [clean_row(r) for r in rows]
        self.current = current
        self.fitted: dict[str, dict] = {}
        self.cache_dir, self.fast = cache_dir, fast
        # (pos, ranked) -> why that median fit fell back (warnings). Keyed by fit, not position: a
        # position with NEEDS inputs has two median fits (with the expert ranks and rank-free), and one
        # fit's note must not overwrite the other's.
        self._fit_notes: dict[tuple, tuple] = {}
        self.weeks = len({r["week"] for r in self.rows if r.get("season") == current})

    @property
    def warnings(self) -> list[str]:
        """One line per reason, naming every position it covers in POSITIONS order: a fast build
        with no cached fit read "WR ..., TE ..., RB ..." as three near-identical lines."""
        notes = self._fit_notes
        by: dict[tuple, list[str]] = {}
        for pos, ranked in sorted(notes, key=lambda k: (POSITIONS.index(k[0]) if k[0] in POSITIONS else 99,
                                                        k[0], not k[1])):
            note, other = notes[(pos, ranked)], (pos, not ranked)
            if other in notes and notes[other] == note:
                if ranked:
                    continue                    # both fits say the same: name the position once
                who = pos
            elif other in notes or self._made(pos, not ranked):
                who = f"{pos} ({'with ranks' if ranked else 'rank-free'})"
            else:
                who = pos                       # the position's only fit on this build
            by.setdefault(note, []).append(who)
        out = []
        for (kind, detail), ps in by.items():
            who = ps[0] if len(ps) == 1 else ", ".join(ps[:-1]) + " and " + ps[-1]
            verb = "uses" if len(ps) == 1 else "use"
            if kind == "earlier":
                out.append(f"{who} {verb} the median fit of {detail} weeks (this build has {self.weeks}; "
                           f"the next full build refits).")
            else:
                out.append(f"{who} {verb} the mean fit + median shift on this build ({detail}).")
        return out + self._pe_notes

    def model(self, pos: str, without_needs: bool = False) -> dict:
        key = (pos, without_needs)
        if key not in self.fitted:
            names = [n for n in FEATURES.get(pos, []) if not (without_needs and n in NEEDS)]
            m = fit(self.rows, pos, self.current, names) if pos in FEATURES else {}
            if m and uses_median(pos, names):
                m = self._median(m, pos, ranked=any(n in NEEDS for n in names))
            self.fitted[key] = m
        return self.fitted[key]

    def _made(self, pos: str, ranked: bool) -> bool:
        """Whether this build made pos's median-capable fit with (ranked) or without the NEEDS inputs."""
        if ranked:
            return (pos, False) in self.fitted and any(n in NEEDS for n in FEATURES.get(pos, []))
        return (pos, True) in self.fitted

    def _median(self, m: dict, pos: str, ranked: bool = False) -> dict:
        """m with the median fit's coefficients (FIT_MODE "median"). One fit per training set: a
        build with a cache reuses the fit whose fingerprint (median_key) matches. A fast build
        makes no fit: it takes the cached fit of the same season and weeks even when the data were
        revised since, and without one serves the mean fit + shift (FIT_FALLBACK) with a warning."""
        import hashlib
        key, path, ent, earlier = median_key(m, pos), None, None, None
        cfg = median_cfg(pos)

        def read(f):
            try:
                e = json.loads(f.read_text())
            except (OSError, ValueError):
                return None
            ok = (isinstance(e, dict) and isinstance(e.get("beta"), list) and len(e["beta"]) == len(m["beta"])
                  and e.get("names") == m["names"] and e.get("cfg") == cfg)
            return e if ok else None       # other inputs, FIELDS_VERSION or constants: never read

        if self.cache_dir:
            from pathlib import Path as _Path
            h = hashlib.sha1(json.dumps(m["names"]).encode()).hexdigest()[:8]
            path = _Path(self.cache_dir) / f"own_median_{self.current}_{self.weeks:02d}_{pos}_{h}.json"
            ent = read(path)
            if ent is None and self.fast:
                # no fit for this training set (a week was added since the last full build): the latest
                # earlier week's median fit for the same inputs, before the mean fit + shift
                for f in sorted(path.parent.glob(f"own_median_{self.current}_??_{pos}_{h}.json"), reverse=True):
                    if f.name < path.name:
                        earlier = read(f)
                        if earlier:
                            break
        if ent and (ent.get("key") == key or self.fast):
            return median_model(m, ent["beta"])
        if earlier:
            self._fit_notes[(pos, ranked)] = ("earlier", earlier.get("weeks"))
            return dict(median_model(m, earlier["beta"]), fit_label=FIT_EARLIER)
        beta = None if self.fast else fit_median(self.rows, pos, self.current, m)
        if beta is None:
            why = "no cached median fit on a fast build" if self.fast else "the median fit could not be solved"
            self._fit_notes[(pos, ranked)] = ("fallback", why)
            return dict(m, fit_label=FIT_FALLBACK)
        if path is not None:
            try:
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps({"key": key, "names": m["names"], "beta": beta, "n": m["n"],
                                           "season": self.current, "weeks": self.weeks, "cfg": cfg}))
                tmp.replace(path)
            except OSError:
                pass
        return median_model(m, beta)

    def mean_for(self, r: dict, v: float, contrib: list[dict]) -> float:
        """The mean behind prediction (v, contrib) of row r (mean_of with the row's model)."""
        return mean_of(v, contrib, self.model_for(r), clean_row(r))

    def model_for(self, r: dict) -> dict:
        """The model a row runs on: without the NEEDS inputs when the row lacks one (no dated expert
        ranks), when its scrape is stale at RB/WR (rank_fresh), or when the model with them couldn't be
        fitted (no ranked training rows)."""
        pos = r.get("pos")
        if not any(n in NEEDS for n in FEATURES.get(pos, [])):
            return self.model(pos)
        m = self.model(pos) if uses_ranks(r) else {}
        return m or self.model(pos, without_needs=True)

    def predict(self, r: dict) -> tuple[float | None, list[dict]]:
        v, contrib = predict(self.model_for(r), clean_row(r))
        return self.player_effect(r, v, contrib)

    def _pe_warn(self, key, text: str) -> None:
        if key not in self._pe_warned:
            self._pe_warned.add(key)
            self._pe_notes.append(text)

    def player_effect(self, r: dict, v: float | None, contrib: list[dict]) -> tuple[float | None, list[dict]]:
        """(v, contrib) with the player effect where the position is switched (PLAYER_EFFECT): one more
        factor row, so the intercept and the rows still add up to the shown number. Unchanged when
        there is no residual history, it was made under another model, the player has no game in it,
        or he is a QB shown at his backup value."""
        pos = r.get("pos")
        if v is None or not PLAYER_EFFECT.get(pos) or any(c["factor"] == "qb_backup" for c in contrib):
            return v, contrib
        res = self.residuals
        if res is None or not res.usable(pos):
            self._pe_warn(("none", pos), f"{pos} projections have no player effect on this build "
                          f"({'no residual history' if res is None or pos not in res.resid else 'the residual history is of an earlier model'}).")
            return v, contrib
        if self.last and res.through and r.get("season") == self.current and res.through < self.last:
            self._pe_warn(("stale", pos), f"{pos} player effects use results to Week {res.through[1]} of "
                          f"{res.through[0]}; later games aren't in them yet.")
        e, n = res.effect(pos, self.key_of(r), r.get("season"), r.get("week"))
        if not n:
            return v, contrib
        new = max(v + e, 0.0)
        return new, contrib + [{"factor": PE_FACTOR, "label": LABELS[PE_FACTOR], "value": round(n, 1),
                                "points": round(new - v, 2)}]

    def mean_value(self, r: dict) -> float | None:
        """Before the median offset (for sums: team totals, rest of season); the QB layer's
        multiplier applies to it as well."""
        v, contrib = self.predict(r)
        if v is None:
            return None
        return self.mean_for(r, v, contrib)


def mean_of(v: float, contrib: list[dict], m: dict | None = None, r: dict | None = None) -> float:
    """A prediction without its median offset (the QB layer's multiplier kept). A QB who isn't the
    expected starter is valued at his backup share of a full game (qb_backup), which replaces the
    model's value, so the offset and layer before it played no part: his value is his mean.
    A median-fit model (m["fit"] == "median", with row r) has no offset to take off: its mean is
    the ridge fit it carries (mean_beta), times the same QB-layer multiplier."""
    if any(c["factor"] == "qb_backup" for c in contrib):
        return max(v, 0.0)
    mult = next((c["value"] for c in contrib if c["factor"] == "qb_change"), 1.0) or 1.0
    v = v - sum(c["points"] for c in contrib if c["factor"] == PE_FACTOR)   # the player effect moves the shown number only
    if m and m.get("fit") == "median" and r is not None:
        x = vector(r, m["names"])
        b = m["mean_beta"]
        raw = b[0] + sum(b[i + 1] * (x[i] - m["mu"][i]) / m["sd"][i] for i in range(len(x)))
        return max(raw, 0.0) * mult
    calib = sum(c["points"] for c in contrib if c["factor"] == "calib")
    return max((v / mult - calib) * mult, 0.0)


# ---------------------------------------------------------------------------
# Switch: off for every position until the owner turns one on
# ---------------------------------------------------------------------------
SWITCH_DEFAULT = {p: False for p in POSITIONS}


def load_switch(path: Path | None = None) -> dict:
    """{pos: bool}. A missing or unreadable file means every position is off."""
    path = path or SWITCH
    out = dict(SWITCH_DEFAULT)
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return out
    for p in POSITIONS:
        v = (data.get("positions") or {}).get(p)
        if isinstance(v, bool):
            out[p] = v
    return out


def use_own(pos: str, switch: dict | None = None) -> bool:
    return bool((switch if switch is not None else load_switch()).get(pos))


# The switch rule (non-inferiority, the mirror of protocol.adopt): a position may move to
# our own projection when, scored rolling-origin over 2021-2026 on identical rows against
# the live design (paired, clustered by team-game, equal season weights):
#   1. the pooled loss is under SWITCH_MAX_LOSS of the error (the adoption floor: a
#      difference smaller than this is not worth acting on) and not significant (z >= SWITCH_Z);
#   2. it wins or ties (within protocol.TIE_SE) in at least protocol.MIN_SEASONS of the 6 seasons;
#   3. the season check (protocol.season_guard, owner 25 Dec 2026): no season, the current one
#      included, clearly worse (z < protocol.SEASON_BLOCK_Z), or exactly one, remembered by a season
#      guard (switch True with "guard": {season, z}); two or more block, and so does exactly one that
#      is the latest complete season with a measured cause. The current season must be in the frame
#      ("no <current> rows" is a broken frame). Until 24 Dec 2026 this read "within protocol.TIE_SE of
#      the live design on the current season"; until 25 Dec any one season clearly worse blocked.
SWITCH_MAX_LOSS = 0.005
SWITCH_Z = -2.0


def switch_verdict(per_season: dict, current: int | None = None, cause: dict | None = None) -> dict:
    """per_season: {season: paired comparison, live design (A) vs own_model (B), gain + = own better}.
    cause: protocol.cause_measured's subset (None: no cause measured).
    Returns {"switch", "reasons", "pooled", "wins_or_ties", "seasons", "season_block" (protocol.season_check:
    every season clearly worse), "guard" ({season, z} when it switches with one season remembered, else None),
    "verdict" ("switch", "switch with guard" or "no switch")}."""
    import protocol as P
    current = current or P.CURRENT
    have = {s: d for s, d in per_season.items() if d and d.get("n") and s in P.ADOPT_SEASONS}
    p = P.pooled(have)
    reasons = []
    if p["pct"] is None or p["pct"] < -SWITCH_MAX_LOSS:
        reasons.append(f"pooled loss over {100 * SWITCH_MAX_LOSS:g}% of the error "
                       f"({None if p['pct'] is None else round(100 * p['pct'], 2)}%)")
    if p["z"] is not None and p["z"] < SWITCH_Z:
        reasons.append(f"significantly worse pooled (z {p['z']})")
    k = sum(1 for d in have.values() if P.wins_or_ties(d))
    if k < P.MIN_SEASONS:
        reasons.append(f"wins or ties in {k} of {len(P.ADOPT_SEASONS)} seasons (needs {P.MIN_SEASONS})")
    if not have.get(current):
        reasons.append(f"no {current} rows")
    blocks = P.season_check(have)
    g = P.season_guard(blocks, current, cause)
    reasons += g["fails"]
    guard = None if reasons else g["guard"]
    return {"switch": not reasons, "reasons": reasons, "pooled": p, "wins_or_ties": k, "season_block": blocks,
            "guard": guard, "verdict": ("switch with guard" if guard else "switch") if not reasons else "no switch",
            "seasons": {s: {"gain": d["gain"], "se": d.get("se"), "z": P._z(d), "pct": d.get("pct"), "n": d["n"]}
                        for s, d in sorted(have.items())}}


# ---------------------------------------------------------------------------
# Adopting a change to own_model (owner, 27 Nov and 3 Dec 2026)
# ---------------------------------------------------------------------------
# The rule itself lives in ONE place, protocol.verdict (CLAUDE.md "How a change is adopted"):
#   "2-SE"       pooled gain > 2 SE and >= 0.5% of the error;
#   "small win"  pooled gain > 2 SE, no size floor (owner, 3 Dec 2026, reports/research_small_wins.md);
#   "sound"      a change that models something real and measured (the caller names it: `sound`
#                is the reason, with the measurement), not worse beyond noise: pooled and
#                targeted-rows z both >= SOUND_Z. "If our data makes sense but doesn't
#                approve our rating, it should still be included. It just means we are still
#                missing things."
#   Every path needs the season check (protocol.RULE, owner 25 Dec 2026; protocol.season_guard): no
#   season, the current one included, clearly worse (z < protocol.SEASON_BLOCK_Z), or exactly one,
#   remembered by a season guard ("adopt with guard"; two or more block), and the current season in
#   the frame; the current season is one season, not a veto. The 2-SE and small-win paths
#   also need wins or ties in 4 of 6 seasons; the sound path has no season count.
import protocol as _P  # noqa: E402

SOUND_Z = _P.SOUND_Z


def adopt_verdict(per_season: dict, subset: dict | None = None, sound: str | None = None,
                  current: int | None = None) -> dict:
    """protocol.verdict for a change to own_model (A = own_model, B = the change, gain + = B better).
    Returns {"adopt", "path" ("2-SE" / "small win" / "sound" / None), "reasons", "two_se",
    "small_win", "watch", "expected_realised", "pooled", ...}."""
    return _P.verdict(per_season, subset, sound, current or _P.CURRENT)
