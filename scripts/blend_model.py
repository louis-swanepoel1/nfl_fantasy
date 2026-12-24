"""The blend's scorer: standard library only (the build has no numpy). Reads one export per position, written by
the weekly training job (scripts/train_blend.py), and turns feature rows into numbers.

    import blend_model as BM
    model = BM.load(BM.model_path("RB"), build=(season, week), expect={"registry_hash": ..., ...})
    BM.add_ranks(rows, ecr, "RB", now=build_time, key=lambda r: r["sleeper_id"], warnings=w)   # see add_ranks
    out = model.score(rows)                               # {pid: {"median", "mean", "recipe", "members", ...}}
    nxt = model.score(next_rows, recipe="later")          # next week, a neutral game, rest of season

Recipes (the owner's decisions of 6 Dec 2026; reports/foundation_wirein.md):
  WR   this week, a fresh weekly scrape (own_model.rank_fresh, 3 days): (1 - w) x (L2 + M1) / 2 + w x rank member
       + shift, w the export's learned weight (train_blend.rank_weight; reports/wr_rank_member_build.md). A stale or
       missing scrape, and later weeks: (L2 + M1) / 2 + its own shift, the number without the member.
  TE   this week: (champion + L2 + M1 + rank member) / 4 + shift; no usable weekly scrape: the rank-free recipe
       (champion + L2 + M1) / 3 + its own shift. Later weeks: the rank-free recipe.
  RB   this week: the context stacks over [champion, the season's members, rank member] + shift; no usable scrape:
       the rank-free stacks + their own shift. Later weeks: (champion + L2 + M1) / 3 + its own shift.
  median = max(number + shift, 0); mean = max(unshifted number + champion mean - champion median, 0).

Member kinds:
  linear       b + sum beta * clip((x or fill - mu) / sd, +-clip) [+ the player's intercept and slope], then the
               champion's median calibration if the export has one, floored at 0 (L2, L3, H1, H5)
  trees        LightGBM's trees as flat lists; a gap follows the split's missing direction (M1)
  champion     own_model's ridge (mean) and median coefficients on own_model.value of the legacy columns, then the
               QB-upgrade layer where own_model applies it
  credibility  A4: the base member + the player's credibility-weighted mean residual (Buhlmann, by experience band)
  rank         the weekly expert rank alone (a linear spline in log rank, the not-ranked flag, RB the backfield share)
Missing values: None, NaN and +-Infinity all read as missing. Store columns are rounded to float32 first, as the
training matrix held them; legacy columns (the champion) and rank columns are read at full precision.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
from array import array
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

FORMAT = 1
# The expected starter's quality inputs the blend's members read beyond the champion's own (blendfix round,
# reports/blendfix_round.md): stored by scripts/fsg/champ.py (BLEND_EXTRA), required by the weekly training job in
# the matrix, the walk-forward file's tag and every new export of the position (train_blend, train_weekly verify).
# L2 reads them (train_blend.EXTRA_MEMBERS); M1 doesn't.
_QB_EXTRA = ("qb_good", "om_qvol", "om_newqb", "qbq_x_tsh", "qbq_x_xtgt")
# Derived inputs (blendfix2 round, reports/blendfix2_round.md): an event's flag times the player's level, the form
# the audit found these effects take (they grow with the player). {pos: {name: (flag column, level column)}}. One
# definition: the training matrix appends them from its own store columns (dev/bakeoff/data.build, float32 product)
# and the scorer computes them from the row's two fields (derived_value, the same float32 rounding), so a live row
# never needs them stored. A derived input is an extra input: it is in INPUT_EXTRA and every check on those applies.
# A spec is (flag field, level field, threshold or None). Level: the champion's expected points with the QB
# adjustment (WR om_xpts_cq; TE om_xpts_q, TE's own). Adopted per position where a form passed the sound path.
_LV = {"WR": "om_xpts_cq", "TE": "om_xpts_q"}
_FORMS = {"qd_x": ("a_rep_qd", None),          # listed Questionable/Doubtful (and expected to play)
          "qbd_x": ("qb_good_delta", None),    # the expected starter's quality minus the recent QBs'
          "qsw_x": ("q_swap", None),           # the last game's passer ruled out (the expected QB swapped)
          "w15_x": ("wind", 15.0)}             # wind 15+ mph
# WR: all four (each passed alone and together). TE: the listing and the wind; its QB-change columns passed alone but
# not with the others (QB-change starters z -1.2), so TE's QB change is the lean below (QB_LEAN_POS; WR has it too).
_ADOPTED = {"WR": ("qd_x", "qbd_x", "qsw_x", "w15_x"), "TE": ("qd_x", "w15_x")}
# WR, 16 Dec 2026 (owner: "We are either missing significant stats and signals, or weighing them wrong";
# reports/wr_fix.md, registered as wr_input_veteran / vet_x_lvl): six or more seasons in the league x his level.
# Receivers that far in scored above the served number 46.8% of the time (z -2.4, our top 60 of the week): the
# member's level columns carry no age. Served +0.03% (z 1.8), every season, on the sound path; light penalty.
# Not an event: DERIVED_QUANTITY (the guard reads its whole-week tests) and DERIVED_STEADY (a later week's neutral
# game keeps it: his age doesn't depend on the game).
VET_X = "vet_x"
VET_YEARS = 6.0
_FORMS[VET_X] = ("om_yrs", VET_YEARS)
_ADOPTED["WR"] = _ADOPTED["WR"] + (VET_X,)
DERIVED_STEADY = frozenset({VET_X})
DERIVED_X = {p: {n: (_FORMS[n][0], _LV[p], _FORMS[n][1]) for n in names} for p, names in _ADOPTED.items()}
# RB (blend RB round, reports/blendrb_round.md): its own forms, each with its own level, because a back's carries and
# his receiving work react differently to the same event: the listing and the QB change scaled by the champion's
# expected carries (om_xcar_cq) and expected targets (om_xtgt_cq) separately, the swapped QB by the targets, and
# wind 15+ by the team's implied total. Names are RB-only, so H5 (the columns all three matrices share) never sees
# them and its pin is unchanged. They reach the served number through L2 (and A4, L2 plus the credibility state) and
# L3 (the elastic net reads every column), which carry about 4% of RB's stack (almost none on lead backs): the
# effect is level (every |effect| <= 0.02%, sound on every gap). Listed and QB change are adopted under the owner's
# facts rule (modelled, not a measured gain); wind passes the sound path at a level effect. Light penalty: L2_PENALTY.
DERIVED_X["RB"] = {"rqdc_x": ("a_rep_qd", "om_xcar_cq", None),
                   "rqdt_x": ("a_rep_qd", "om_xtgt_cq", None),
                   "rqbdc_x": ("qb_good_delta", "om_xcar_cq", None),
                   "rqbdt_x": ("qb_good_delta", "om_xtgt_cq", None),
                   "rqswt_x": ("q_swap", "om_xtgt_cq", None),
                   "rw15i_x": ("wind", "implied", 15.0)}
# Flag fields that are a quantity on most rows, not an event (the QB-quality change is non-zero on 48-78% of a week's
# rows): a derived input built on one is never event-shaped, so the live guard always reads its whole-week tests. An
# all-zero week there is a broken column, not a calm week (reports/blendrb_review.md, review of the review fixes, R1).
DERIVED_QUANTITY = frozenset({"qb_good_delta", "om_yrs"})
# The event rate (blend_live.event_guard; reports/event_rate_guard.md): a derived input whose flag is an event (not
# in DERIVED_QUANTITY) has its share of event rows (value non-zero among the finite ones) recorded in the export's
# input profile (train_blend.event_profile) and compared live. A flag field listed here is an event only on rows
# where the named field is 1: the listing counts on a team's final report (training rows always read it; a live
# mid-week row doesn't yet), so both shares are read on those rows only. The swapped QB is report-derived too
# (fsg/cross.py: the final report rules the last passer out), so it reads 0 on a live mid-week row: same base.
EVENT_BASE = {"a_rep_qd": "a_report_final", "q_swap": "a_report_final"}
# A flag listed here is set for a whole team at once (the swapped QB: 2-4 teams a week), so a week's evidence is its
# number of distinct teams (the named row field), not its rows: event_guard's expected count reads share x teams.
EVENT_TEAM = {"q_swap": "team"}
# Rain inputs (research, 19 Dec 2026; reports/research_rain_blend.md; owner's option card: "Rain history + WR/TE
# input"): OFF. On at a position, its L2 reads two more derived inputs, [rain_mm >= RAIN_X_MM] x the Base model's
# expected targets and x his level, at the light penalty, this week only (a neutral game never; next week's row must
# not carry rain_mm). rain_mm: precipitation (mm) in the hour ending at the kickoff hour: the archive's in history
# (data/training/rain_hist.json.gz, game_wx.rain_at), the forecast's live (features.parse_forecast). Registered
# primary rain1_xtgt_lvl, rolling origin 2021-26, on the served number: WR +0.03% (z 1.1), 1+ mm rows +0.90% (z 1.3),
# top 24 in 1+ mm +3.1% (z 2.1, 65 rows); TE +0.01% (z 0.8), 1+ mm rows +0.29% (z 0.9): the sound path, level.
# A switch changes on the owner's word: RAIN_X_POS = ("WR", "TE"), and it needs rain_mm in the feature store and the
# live row, a FIELDS_VERSION bump and rebuilt stores first (the report's "What a switch-on needs"). Off, nothing
# below adds a name: DERIVED_X, INPUT_EXTRA, L2_PENALTY, the tags and every export are today's, key for key.
RAIN_X_POS: tuple = ("WR", "TE")
RAIN_X_MM = 1.0
RAIN_X_FLAG = "rain_mm"                      # = RAIN_COL (a test pins them equal)
RAIN_X_TARGETS = {"WR": "om_xtgt_cq", "TE": "om_xtgt_q"}
RAIN_X_PENALTY = 0.01


def rain_x_specs(pos, on=None):
    """The position's rain inputs as DERIVED_X specs ({} off the switch; `on` default RAIN_X_POS)."""
    on = RAIN_X_POS if on is None else on
    if pos not in on or pos not in RAIN_X_TARGETS:
        return {}
    return {"rn1t_x": (RAIN_X_FLAG, RAIN_X_TARGETS[pos], RAIN_X_MM), "rn1_x": (RAIN_X_FLAG, _LV[pos], RAIN_X_MM)}


for _p in RAIN_X_POS:
    DERIVED_X.setdefault(_p, {}).update(rain_x_specs(_p))
if RAIN_X_POS:
    EVENT_TEAM[RAIN_X_FLAG] = "team"         # rain is set for a game: a week's evidence is its teams, not its rows
# Flag-only store columns (reports/rain_switch_build.md): a field the feature store keeps (fsg/champ.STORED) and the
# live row carries only so the derived inputs can be made from it. The matrix drops it from its member columns once
# they are made (dev/bakeoff/data.build), so no member and no export reads it raw, and a position that is not
# switched on never stores it (RB's matrix and its pinned pooled member, train_blend.H5_COLS_SHA, are untouched).
FLAG_ONLY = {_p: (RAIN_X_FLAG,) for _p in RAIN_X_POS if _p in RAIN_X_TARGETS}


def event_inputs(pos) -> list:
    """The position's derived inputs whose flag is an event (DERIVED_X less DERIVED_QUANTITY), sorted."""
    return sorted(n for n, (fa, _fb, _t) in (DERIVED_X.get(pos) or {}).items() if fa not in DERIVED_QUANTITY)
INPUT_EXTRA = {p: _QB_EXTRA + tuple(DERIVED_X.get(p, {})) for p in ("WR", "TE")}
for _p, _d in DERIVED_X.items():
    if _p not in INPUT_EXTRA:
        INPUT_EXTRA[_p] = tuple(_d)
# A neutral game (fs_live.neutral, the later weeks' average game) carries no event of its own: the row field
# NEUTRAL_GAME set true makes every derived input missing there, so it takes the training fill (the mean, an average
# game), as next week's unread listing does. This week's listing, wind or QB change is not Week 16's (blendfix2
# review S2). The flat columns those events come from are kept on the neutral row (decision 8).
NEUTRAL_GAME = "neutral_game"
RANK_COLS = {"RB":["ecr_wk_l", "ecr_wk_na", "om_rb_esh"], "TE": ["ecr_wk_l", "ecr_wk_na"],
             "WR": ["ecr_wk_l", "ecr_wk_na"]}
RECIPES = ("this_week", "later")
# The rank member's extra inputs (reports/research_return_blend.md): experts rank receivers, not returners, so the
# member on the rank alone is short on return men (and its learned weight fell from 0.47 to 0.17 once the new kickoff
# made returns worth more). At a RANK_RET_POS position train_blend.fit_r3m adds the Base model's return points a game
# (om_ret, earlier games only) to the member's inputs and records it as the member's "extra"; the scorer reads a
# member's own "extra" (rank_basis), so an export without it scores exactly as before, and a Blend whose rank member
# reads the returns serves no return lean (Blend.rank_reads_returns). The walk-forward tag records it (input_tag).
RANK_RET_POS = ("WR",)       # on at WR (owner, 16 Dec 2026: "On, push after merge"); off = (), changes nothing
RANK_RET_COL = "om_ret"


def rank_extra(pos):
    """The extra inputs train_blend.fit_r3m gives the position's rank member, in order."""
    return (RANK_RET_COL,) if pos in RANK_RET_POS else ()
SCRAPE_AGE = "ecr_wk_age"    # own_model.ECR_AGE (a test pins them equal): what a freshness rule reads (add_ranks)
ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "data" / "models"


# How to rebuild a position's walk-forward file on new inputs: WR and TE from scratch through train_blend.extend; RB's
# history is the bake-off's units with members no exporter fits (A3, H3, L5), so its own tool refits the members that
# read every column (reports/blendrb_round.md).
REBUILD_TOOL = {"RB": "scripts/dev/blendrb/rebuild_rb.py; reports/blendrb_round.md"}
REBUILD_DEFAULT = "scripts/dev/blendfix/rebuild_wf.py; reports/blendfix_round.md"


def rebuild_tool(pos):
    return REBUILD_TOOL.get(pos, REBUILD_DEFAULT)


# L2's per-column penalty multipliers (fitted by train_blend.fit_l2; recorded in L2's params and in every
# walk-forward tag, input_tag). {pos: {column: multiplier}}; every other column keeps lambda. blendfix2 round
# (reports/blendfix2_round.md): a derived input of a rare event at a fraction of the one penalty ("free": lambda/100).
# gap-wr round (reports/research_mcconkey_douglas.md, "Full check"): WR's long-view columns (last season's and career
# PPR a game, career efficiency, career and last season's target share, draft capital) at lambda/100 too, so L2 can
# use the player's longer record (K3).
WR_LONG_VIEW = ("p_fantasy_points_ppr_ps", "p_fantasy_points_ppr_c", "p_ep_rec_eff_c", "p_ep_tgt_share_c",
                "p_ep_tgt_share_ps", "om_pick")
L2_PENALTY = {"WR": dict({"qd_x": 0.01, VET_X: 0.01}, **{c: 0.01 for c in WR_LONG_VIEW}),
              "TE": {"qd_x": 0.01, "w15_x": 0.01}, "RB": {"rw15i_x": 0.01}}
# The penalties in force while a walk-forward tag recorded the extra inputs only (before the gap-wr round): a file or
# week whose tag has no "l2_penalty" was fitted with these. Never edit: it describes files already written.
for _p in RAIN_X_POS:
    L2_PENALTY.setdefault(_p, {}).update({_n: RAIN_X_PENALTY for _n in rain_x_specs(_p)})
L2_PENALTY_UNTAGGED = {"WR": {"qd_x": 0.01}, "TE": {"qd_x": 0.01, "w15_x": 0.01}, "RB": {"rw15i_x": 0.01}}


# Starters weighted in the median-regression fit (research, 22 Dec 2026; reports/research_wr_fit_tests.md): OFF.
# A position listed here fits its L2 member with the rows of that week's starters (the Base model's walk-forward
# number in the top STARTER_TOP of the position) weighted STARTER_W x on top of the ramp weights
# (dev/bakeoff/variants.Lad.row_weights: the weekly walk and the export's fit read it in one place). Registered
# primary (WR, top 24, 2x), quick check on the served number, rolling origin 2021-26: +0.01% (z 0.3), 2026 +0.09%
# (z 1.4), top 24 +0.03% (z 0.6): sound path, level on error; pick-right on top-36 pairs 59.26% -> 59.40% (z 2.2).
# The member alone gets worse (-0.28%, z -4.2), so the walk-forward file must be rebuilt with the weights (a full
# check) before any switch-on. The walk-forward tag and the export record the weights when on (off: today's tag,
# key for key), so a file or export fitted the other way is refused. A switch changes on the owner's word.
# STARTER_W is the derived weight (redo R4, owner 23 Dec 2026, reports/redo_r4_base_priors.md): one full rebuild
# per weight from 1x to 13x, the top-36 error's optimum inside the guard (all WRs not worse beyond 1 SE) is 5x:
# top 36 +0.09% (z 1.1), all WRs +0.00% (z 0.1), 2026 +0.09%, top-36 pick-right 59.04% -> 59.15% (z 1.0); sound
# path, level. Past 6x every WR row pays (13x: -0.20%, z -2.3). Was 2.0, chosen. The switch stays OFF.
STARTER_W_POS: tuple = ()
STARTER_W = 5.0
STARTER_TOP = 24


def starter_w(pos):
    """[top, weight] when the position's L2 fit weights its starters' rows (STARTER_W_POS), else None."""
    return [int(STARTER_TOP), float(STARTER_W)] if pos in STARTER_W_POS else None


def starter_flags(season, week, pid, number, top):
    """A flag per row: the row's number is in the top `top` of its (season, week). Ties fall to the lower pid (as
    text), never to row order; a row without a usable number is never a starter."""
    groups = {}
    for i, (s, w) in enumerate(zip(season, week)):
        v = _num(number[i])
        if v is not None:
            groups.setdefault((int(s), int(w)), []).append((-v, str(pid[i]), i))
    out = [False] * len(season)
    for g in groups.values():
        for _, _, i in sorted(g)[:int(top)]:
            out[i] = True
    return out


def _tag_starter_w(tag):
    v = (tag or {}).get("starter_w")
    return [int(v[0]), float(v[1])] if v else None


def l2_penalty_of(pos):
    """The position's L2 penalty multipliers, as recorded in tags and params: {column: float}, sorted."""
    return {c: float(v) for c, v in sorted((L2_PENALTY.get(pos) or {}).items())}


# Champion inputs that are not Blend member columns: the store keeps them (the champion member reads them, from the
# matrix's legacy block) but the matrix's member columns leave them out (dev/bakeoff/data.build). om_ret (league
# points history, reports/research_league_points.md section 5.8): level as an L2/M1 column (+0.12% against +0.11%)
# and worse on returners who start, so the Blend gets it only through the champion.
CHAMPION_ONLY = {"WR": ("om_ret",)}

# The champion's field version (own_model.FIELDS_VERSION) a walk-forward tag records: the matrix's legacy columns (the
# champion's om_* inputs, which every member reads) and the champion's walk-forward numbers are made under it. A tag
# without "fields" was written before it was recorded, under 13 (never edit: it describes files already written).
FIELDS_UNTAGGED = 13


def champion_fields():
    import own_model as OM
    return int(OM.FIELDS_VERSION)


def input_tag(pos):
    """The walk-forward tag of the position's current input design: the extra inputs, L2's penalty multipliers and
    the champion's field version (own_model.FIELDS_VERSION). rebuild tools write it on the file, `extend` on every
    week it adds."""
    tag = {"extra": list(INPUT_EXTRA.get(pos, ())), "l2_penalty": l2_penalty_of(pos), "fields": champion_fields()}
    if rank_extra(pos):          # recorded only when on, so a tag written with it off is exactly the earlier one
        tag["rank_extra"] = list(rank_extra(pos))
    if starter_w(pos):           # the same: recorded only when on
        tag["starter_w"] = starter_w(pos)
    return tag


def _tag_rank_extra(tag):
    return list((tag or {}).get("rank_extra") or ())


def _tag_fields(tag):
    tag = tag or {}
    return int(tag["fields"]) if tag.get("fields") is not None else FIELDS_UNTAGGED


def _tag_penalty(tag, pos):
    tag = tag or {}
    pen = tag["l2_penalty"] if "l2_penalty" in tag else (L2_PENALTY_UNTAGGED.get(pos) or {})
    return {c: float(v) for c, v in sorted((pen or {}).items())}


def wf_input_problem(st, pos):
    """Why a keyed walk-forward file (train_blend's store) doesn't match the position's input design, or None.
    The file carries {"inputs": {"extra": [...], "l2_penalty": {...}}} (input_tag), and so does every week entry
    `extend` wrote: a week added by older code (no such field, or another design) is named, so a file holding two
    input designs is refused, never used. A tag without "l2_penalty" reads as L2_PENALTY_UNTAGGED, so a file fitted
    before a penalty change is refused too; a tag without "fields" reads as FIELDS_UNTAGGED, so a file fitted on
    another champion (own_model.FIELDS_VERSION) is refused too."""
    want = list(INPUT_EXTRA.get(pos, ()))
    pen = l2_penalty_of(pos)
    tag = (st or {}).get("inputs") or {}
    have = list(tag.get("extra", ()))
    if have != want:
        return f"fitted with extra inputs {have}, {pos} now reads {want}"
    if _tag_penalty(tag, pos) != pen:
        return f"fitted with L2 penalties {_tag_penalty(tag, pos)}, {pos} now fits {pen}"
    fv = champion_fields()
    if _tag_fields(tag) != fv:
        return (f"fitted on the champion's fields version {_tag_fields(tag)} (its om_* columns and walk-forward "
                f"numbers), own_model is now at {fv}")
    sw = starter_w(pos)
    if _tag_starter_w(tag) != sw:
        return f"its L2 was fitted with starter weights {_tag_starter_w(tag)}, {pos} now fits {sw}"
    bad = sorted((k for k, e in ((st or {}).get("weeks") or {}).items()
                  if _tag_starter_w((e or {}).get("inputs")) != sw),
                 key=lambda k: tuple(int(x) for x in k.split("|")))
    if bad:
        return (f"{len(bad)} week(s) hold an L2 fitted with other starter weights than {pos}'s {sw}: "
                f"{', '.join(bad[:6])}{' ...' if len(bad) > 6 else ''}")
    rx = list(rank_extra(pos))
    if _tag_rank_extra(tag) != rx:
        return (f"its rank member was fitted with the extra inputs {_tag_rank_extra(tag)}, {pos}'s now reads {rx} "
                f"(rebuild R3m and R3: scripts/dev/wrrank/backfill.py --replace)")
    bad = sorted((k for k, e in ((st or {}).get("weeks") or {}).items()
                  if _tag_rank_extra((e or {}).get("inputs")) != rx),
                 key=lambda k: tuple(int(x) for x in k.split("|")))
    if bad:
        return (f"{len(bad)} week(s) hold a rank member fitted with other extra inputs than {pos}'s {rx}: "
                f"{', '.join(bad[:6])}{' ...' if len(bad) > 6 else ''}")
    bad = sorted((k for k, e in ((st or {}).get("weeks") or {}).items()
                  if list(((e or {}).get("inputs") or {}).get("extra", ())) != want),
                 key=lambda k: tuple(int(x) for x in k.split("|")))
    if bad:
        return (f"{len(bad)} week(s) were added without {pos}'s extra inputs {want} (older code extended it): "
                f"{', '.join(bad[:6])}{' ...' if len(bad) > 6 else ''}")
    bad = sorted((k for k, e in ((st or {}).get("weeks") or {}).items()
                  if _tag_penalty((e or {}).get("inputs"), pos) != pen),
                 key=lambda k: tuple(int(x) for x in k.split("|")))
    if bad:
        return (f"{len(bad)} week(s) were fitted with other L2 penalties than {pos}'s {pen} (older code extended "
                f"it): {', '.join(bad[:6])}{' ...' if len(bad) > 6 else ''}")
    bad = sorted((k for k, e in ((st or {}).get("weeks") or {}).items()
                  if _tag_fields((e or {}).get("inputs")) != fv),
                 key=lambda k: tuple(int(x) for x in k.split("|")))
    if bad:
        return (f"{len(bad)} week(s) were fitted on another champion fields version than {fv} (older code "
                f"extended it): {', '.join(bad[:6])}{' ...' if len(bad) > 6 else ''}")
    return None


RANK_SERIES = ("R3m", "R3")   # the rank member's walk-forward series: its numbers, and the recipe that serves it


def wf_rank_problem(st, pos):
    """Why a keyed walk-forward file can't feed a position's rank member, or None: a week entry that lists its series
    (every week `extend` wrote) without the ranked recipe's (RANK_SERIES[1]) was written before the position had a
    rank member, so the member's weight and shift would be fitted on a file with holes. train_blend's coverage check
    is the row-level rule; this one runs in the preflight (standard library)."""
    if not RANK_COLS.get(pos):
        return None
    bad = sorted((k for k, e in ((st or {}).get("weeks") or {}).items()
                  if (e or {}).get("series") is not None and RANK_SERIES[1] not in e["series"]),
                 key=lambda k: tuple(int(x) for x in k.split("|")))
    if bad:
        return (f"{len(bad)} week(s) were written before {pos} had a rank member (no {RANK_SERIES[1]} series): "
                f"{', '.join(bad[:6])}{' ...' if len(bad) > 6 else ''}")
    return None


def export_rank_problem(pos, exp):
    """Why a new export of a position with a rank member (RANK_COLS) is refused, or None: it must carry a rank
    member and this week's ranked and unranked recipes (an export fitted by older code would serve with the member
    silently off)."""
    if not RANK_COLS.get(pos):
        return None
    files = set(exp.get("member_files") or exp.get("members") or ())
    tw = (exp.get("recipes") or {}).get("this_week") or {}
    if RANK_SERIES[0] not in files or "ranked" not in tw or "unranked" not in tw:
        return f"no rank member ({RANK_SERIES[0]}) or no ranked recipe for this week"
    return None


def export_penalty_problem(pos, l2):
    """Why an export's L2 member (L2.json) was fitted with other penalty multipliers than the position's, or None.
    fit_l2 records them in fit.params.penalty (none recorded: no multipliers)."""
    have = {c: float(v) for c, v in sorted(((((l2 or {}).get("fit") or {}).get("params") or {}).get("penalty")
                                            or {}).items())}
    want = l2_penalty_of(pos)
    if have != want:
        return f"its L2 was fitted with penalties {have}, {pos} now fits {want}"
    hs = _tag_starter_w(((l2 or {}).get("fit") or {}).get("params"))
    if hs != starter_w(pos):
        return f"its L2 was fitted with starter weights {hs}, {pos} now fits {starter_w(pos)}"
    return None


class ExportMismatch(ValueError):
    """The export does not fit the rows or the code it would score (versions, columns, format)."""


def _num(v):
    """A usable float, else None (None, NaN, +-Infinity, text)."""
    if v is None or isinstance(v, bool):
        return None if v is None else float(v)
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _f32(vals):
    """Round a list of floats/None to float32 (the training matrix's precision), keeping None."""
    idx = [i for i, v in enumerate(vals) if v is not None]
    if idx:
        a = array("f", [vals[i] for i in idx])
        for j, i in enumerate(idx):
            vals[i] = a[j]
    return vals


def derived_value(row, pos, name, spec=None):
    """A derived input (DERIVED_X) of one row: flag x level in float32, each field first rounded to float32 as the
    matrix holds it (so equal to the matrix's numpy float32 product). A spec with a threshold turns the flag field
    into 1 at or above it, else 0. None when either field is missing, and on a neutral game (NEUTRAL_GAME).
    spec: a (flag, level, threshold) to read in place of DERIVED_X's (a switched-off input's, in tests)."""
    if row.get(NEUTRAL_GAME) and name not in DERIVED_STEADY:
        return None
    fa, fb, thr = spec or DERIVED_X[pos][name]
    a, b = _num(row.get(fa)), _num(row.get(fb))
    if a is None or b is None:
        return None
    a, b = _f32([a, b])
    if thr is not None:
        a = 1.0 if a >= thr else 0.0
    v = _f32([a * b])[0]
    return v if math.isfinite(v) else None


def derived_fields(pos, name):
    """The two row fields a derived input is made from."""
    return tuple(DERIVED_X[pos][name][:2])


def derive(rows, pos):
    """Adds the position's derived inputs to each row IN PLACE (the guards read them like any column). Returns rows."""
    names = DERIVED_X.get(pos) or {}
    for r in rows:
        for n in names:
            r[n] = derived_value(r, pos, n)
    return rows


def champion_version(pos, OM=None) -> str:
    """The champion code the export was fitted against: own_model's inputs and fit constants for the position and
    the QB-upgrade parameters. A change to any of them makes the champion member (and the stacks) stale."""
    if OM is None:
        import own_model as OM
    spec = {"fields": OM.FIELDS_VERSION, "features": list(OM.FEATURES[pos]), "ridge": OM.RIDGE.get(pos, 1.0),
            "mode": OM.FIT_MODE.get(pos), "lad": [OM.LAD_ITERS, OM.LAD_EPS], "calib": [OM.CALIB_MODE, list(OM.CALIB_EDGES),
                                                                                    OM.CALIB_MIN, pos in OM.CALIB_POS],
            "layer": pos in OM.QB_LAYER_POS, "params": OM.layer_params() if pos in OM.QB_LAYER_POS else None}
    return hashlib.sha256(json.dumps(spec, sort_keys=True, default=str).encode()).hexdigest()[:16]


# ----------------------------------------------------------------------------------------------- loading
MANIFEST = "export.json"


def _jbytes(obj):
    """Deterministic, uncompressed JSON (sorted keys, compact, one trailing newline): git can delta it."""
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode()


def save(exp, folder):
    """An export as a folder git can store cheaply: one uncompressed file per member (members refitted only at the
    4-week block, such as the trees, keep identical bytes between blocks) and export.json with everything else plus
    each member file's sha256 (written last; `load` checks them). Deterministic: same export, same bytes. Files of
    members the export no longer has are removed."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    sums = {}
    for name, m in exp["members"].items():
        b = _jbytes(m)
        sums[name] = hashlib.sha256(b).hexdigest()
        _atomic(folder / f"{name}.json", b)
    man = {k: v for k, v in exp.items() if k != "members"}
    man["member_files"] = sums
    for f in folder.glob("*.json"):
        if f.name != MANIFEST and f.stem not in sums:
            f.unlink()
    _atomic(folder / MANIFEST, _jbytes(man))
    return folder


def _atomic(path, data):
    if path.exists() and path.read_bytes() == data:
        return
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def _read(src):
    if isinstance(src, dict):
        return src
    p = Path(src)
    if p.is_dir():
        man = json.loads((p / MANIFEST).read_bytes())
        sums = man.pop("member_files", None)
        if not isinstance(sums, dict):
            raise ExportMismatch(f"{p / MANIFEST}: no member_files list")
        exp = dict(man, members={})
        for name, sha in sums.items():
            f = p / f"{name}.json"
            if not f.exists():
                raise ExportMismatch(f"{f} missing")
            raw = f.read_bytes()
            if hashlib.sha256(raw).hexdigest() != sha:
                raise ExportMismatch(f"{f} does not match the manifest's sha256 (a partial or mixed write)")
            exp["members"][name] = json.loads(raw)
        return exp
    raw = p.read_bytes()
    return json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)


def _member_cols(m):
    k = m["kind"]
    if k in ("linear", "trees"):
        out = [c[0] if isinstance(c, list) else c for c in m["cols"]]
        if m.get("player"):
            out.append(m["player"]["slope_col"][0])
        return out
    if k == "champion":
        return list(m["names"])
    if k == "credibility":
        return [m["band_col"]]
    return []


_REQUIRED = object()
MAX_MISSED_FITS = 2      # an export this many weekly fits behind the build is still served (with a warning)


def build_check(exp, build):
    """Warnings for scoring `exp` in a build for (season, week); raises ExportMismatch when it must not be used.
    An export "as of (s, w)" is fitted on graded rows before week w, so it serves builds of week w (and, until
    the next weekly fit, week w + 1). It is refused for a build of an earlier week (its rows include that week
    or later: in sample, e.g. a --replay build with the current export) and for another season; one or two weekly
    fits missed (2 or 3 weeks old), it is used with a warning; more than MAX_MISSED_FITS missed, it is refused."""
    if build is None:
        return []
    bs, bw = int(build[0]), int(build[1])
    es, ew = exp.get("season"), exp.get("week")
    if es is None or ew is None:
        raise ExportMismatch("export has no (season, week): cannot check it against the build")
    es, ew = int(es), int(ew)
    if es != bs:
        raise ExportMismatch(f"export fitted for season {es}, build is season {bs}: fit an export for {bs}")
    if ew > bw:
        raise ExportMismatch(f"export fitted on graded rows before {es} week {ew}, which include week {bw}: in sample "
                             f"for a week {bw} build; use the export fitted for week {bw}")
    missed = bw - ew - 1
    if missed > MAX_MISSED_FITS:
        raise ExportMismatch(f"export fitted for {es} week {ew} is {missed} weekly fits behind a week {bw} build "
                             f"(more than {MAX_MISSED_FITS}): refused")
    if missed >= 1:
        return [f"{exp.get('pos')} blend export is {bw - ew} weeks old (fitted for week {ew}, build week {bw}): the "
                f"weekly fit has not run"]
    return []


def load(src, expect=None, build=_REQUIRED, warnings=None):
    """An export as a Blend. build: the build's (season, week), required (None only for offline checks on
    history rows): see build_check. expect (all optional): registry_hash, store_manifest, champion_version
    ("current" = computed from own_model now), columns (the column names the caller's rows are built from), pos.
    Any mismatch raises ExportMismatch: the build must then say so and fall back, never score silently. Warnings
    (a stale export) are on Blend.warnings and appended to `warnings` if given."""
    if build is _REQUIRED:
        raise TypeError("load() needs build=(season, week) of the build (None only for offline checks)")
    exp = _read(src)
    if exp.get("format") != FORMAT:
        raise ExportMismatch(f"export format {exp.get('format')!r}, scorer format {FORMAT}")
    pos = exp.get("pos")
    if pos not in RANK_COLS:
        raise ExportMismatch(f"unknown position {pos!r}")
    have = set(exp.get("columns") or [])
    for name, m in exp["members"].items():
        miss = [c for c in _member_cols(m) if c not in have]
        if miss:
            raise ExportMismatch(f"member {name} reads columns not in the export's list: {miss[:5]}")
    for rname in RECIPES:
        r = exp["recipes"].get(rname)
        if r is None:
            raise ExportMismatch(f"recipe {rname} missing")
        for spec in (r.values() if "kind" not in r else [r]):
            bad = [n for n in spec["members"] if n not in exp["members"]]
            if bad:
                raise ExportMismatch(f"recipe {rname} names members the export lacks: {bad}")
    expect = expect or {}
    if expect.get("pos") and expect["pos"] != pos:
        raise ExportMismatch(f"export is {pos}, expected {expect['pos']}")
    for k in ("registry_hash", "store_manifest"):
        if expect.get(k) is not None and expect[k] != exp.get(k):
            raise ExportMismatch(f"{k}: export {exp.get(k)!r}, now {expect[k]!r}")
    cv = expect.get("champion_version")
    if cv is not None:
        cv = champion_version(pos) if cv == "current" else cv
        if cv != exp.get("champion_version"):
            raise ExportMismatch(f"champion_version: export {exp.get('champion_version')!r}, now {cv!r}")
    if expect.get("columns") is not None:
        avail = set(expect["columns"])
        miss = sorted(have - avail)
        if miss:
            raise ExportMismatch(f"{len(miss)} export columns are not in the rows' column list: {miss[:5]}")
    warn = build_check(exp, build)
    if warnings is not None:
        warnings.extend(warn)
    b = Blend(exp)
    b.build, b.warnings = build, warn
    return b


# ----------------------------------------------------------------------------------------------- members
def _calibrated(cal, v):
    """engines.shift_apply for one number: floor, the median calibration's offset, floor."""
    v = v if v > 0.0 else 0.0
    if not cal:
        return v
    off = _calib_value(cal, v) - v
    if off != 0:
        v = v + off
        return v if v > 0.0 else 0.0
    return v


def _calib_value(cal, v):
    """own_model.calib_value (step and knot modes), on the export's JSON form."""
    if cal.get("mode", "step") == "step":
        b = sum(1 for e in cal.get("edges", (3, 5, 7, 9, 12, 15, 20)) if v >= e)
        return v + (cal.get("offsets") or {}).get(str(b), 0.0)
    ks = cal.get("knots") or []
    if not ks:
        return v
    if v <= ks[0][0]:
        return v + ks[0][1] - ks[0][0]
    if v >= ks[-1][0]:
        return v + ks[-1][1] - ks[-1][0]
    lo, hi = 0, len(ks)
    while lo < hi:                      # bisect_right on the knots' x
        mid = (lo + hi) // 2
        if v < ks[mid][0]:
            hi = mid
        else:
            lo = mid + 1
    (x0, y0), (x1, y1) = ks[lo - 1], ks[lo]
    return y0 + (y1 - y0) * (v - x0) / (x1 - x0)


def score_linear(m, x, pid=None):
    v = m["b"]
    clip = m["clip"]
    for c, fill, mu, sd, beta in m["cols"]:
        xv = x.get(c)
        z = ((fill if xv is None else xv) - mu) / sd
        v += beta * (clip if z > clip else -clip if z < -clip else z)
    pl = m.get("player")
    if pl:
        c, mu, sd = pl["slope_col"]
        xv = x.get(c)
        xs = 0.0 if xv is None else (xv - mu) / sd
        v += pl["intercept"].get(pid, 0.0) + pl["slope"].get(pid, 0.0) * xs
    return _calibrated(m.get("calib"), v)


def score_trees(m, x):
    xs = [x.get(c) for c in m["cols"]]
    v = m["init"]
    for t in m["trees"]:
        n = t[0]
        while n[0] >= 0:
            xv = xs[n[0]]
            if xv is None:
                left = n[2] if n[2] is not None else 0.0 <= n[1]
            else:
                left = xv <= n[1]
            n = t[n[3] if left else n[4]]
        v += n[1]
    return v if v > 0.0 else 0.0


def score_champion(m, row, pos):
    """(median, mean) of the champion from the legacy columns at full precision."""
    import own_model as OM
    r = dict(row, pos=pos)
    vals = [OM.value(r, n) for n in m["names"]]
    out = []
    for beta, cal in ((m["beta"], m.get("calib")), (m["beta_mean"], None)):
        v = beta[0]
        for x, mu, sd, b in zip(vals, m["mu"], m["sd"], beta[1:]):
            v += b * (x - mu) / sd
        v = v if v > 0.0 else 0.0
        if cal:
            off = _calib_value(cal, v) - v
            if off != 0:
                v = max(v + off, 0.0)
        if m.get("qb_layer"):
            import qb_quality as Q
            v *= Q.qb_upgrade_adj(pos, v, r, OM.layer_params())[0]
        out.append(v)
    return out[0], out[1]


def score_credibility(m, x, pid, base):
    if base is None:
        return None
    y = x.get(m["band_col"])
    y = m["band_fill"] if y is None else y
    lo, hi = m["band_edges"]
    band = 0 if y <= lo else 1 if y <= hi else 2
    k = m["k"].get(str(band))
    st = m["state"].get(pid)
    if k is None or not st or not st[1]:
        return base
    sw, sn = st
    v = base + sn / (sn + k[0]) * (sw / sn - k[1])
    return v if v > 0.0 else 0.0


def rank_basis(m, row):
    """[log rank, the spline's hinges, not ranked, (backfield share), (the member's own extra inputs)] or None with
    no usable weekly scrape."""
    lr = _num(row.get("ecr_wk_l"))
    if lr is None:
        return None
    b = [lr] + [max(lr - k, 0.0) for k in m["knots"]] + [_num(row.get("ecr_wk_na"))]
    if m.get("esh"):
        b.append(_num(row.get("om_rb_esh")))
    for c in m.get("extra") or ():
        b.append(_num(row.get(c)))
    return b


def score_rank(m, row):
    b = rank_basis(m, row)
    if b is None:
        return None
    v = m["b"]
    clip = m["clip"]
    for xv, (c, fill, mu, sd, beta) in zip(b, m["cols"]):
        z = ((fill if xv is None else xv) - mu) / sd
        v += beta * (clip if z > clip else -clip if z < -clip else z)
    return v if v > 0.0 else 0.0


# ----------------------------------------------------------------------------------------------- recipes
def _split(rule, row, members):
    import own_model as OM
    if rule == "lead":
        return OM.value(row, "om_lead") >= 0.5
    if rule == "early":
        return OM.value(row, "om_g") < 4
    if rule == "low":
        c = members.get("champ")
        return (0.0 if c is None else c) < 6.0
    raise ExportMismatch(f"unknown split {rule!r}")


def apply_spec(spec, members, row):
    """The unshifted number of one recipe spec, or None when a member is missing."""
    vals = [members.get(n) for n in spec["members"]]
    if any(v is None for v in vals):
        return None
    if spec["kind"] == "mean":
        return sum(vals) / len(vals)
    if spec["kind"] == "weighted":          # fixed weights, one a member (WR's rank member at its learned weight)
        if len(spec["weights"]) != len(vals):
            raise ExportMismatch("weighted recipe: one weight a member")
        return sum(a * b for a, b in zip(spec["weights"], vals))
    if spec["kind"] == "stack":
        parts = []
        for rule, (wt, wf) in zip(spec["splits"], spec["weights"]):
            w = wt if _split(rule, row, members) else wf
            parts.append(sum(a * b for a, b in zip(w, vals)))
        return sum(parts) / len(parts)
    raise ExportMismatch(f"unknown recipe kind {spec['kind']!r}")


# The median shift by level (research, 16 Dec 2026; reports/research_mcconkey_gap.md): OFF everywhere. One constant
# shift leaves WR starters a little low (the top 24 score above the served number 52.6% of the time) and the
# lowest rows a little high. With a position in LEVEL_SHIFT_POS and a "shift_table" on the recipe spec (written by
# the training job, train_blend.shift_table), the shift is read at the unshifted number from the table's band
# points [(mean unshifted number, median of scored - unshifted)], linear between them and flat beyond the ends;
# without a table (or off the switch) the spec's constant serves, exactly as today.
LEVEL_SHIFT_POS = ()             # off (owner, 22 Dec 2026, after its full check: reports/level_shift_full_check.md); ("WR",) turns it back on
LEVEL_SHIFT_EDGES = (0.0, 4.0, 7.0, 10.0, 13.0)   # MEASURED (Stage 6, reports/stage6_blend_cuts.md): 3, 4, 6, 8 equal-count bands all within 1 SE
LEVEL_SHIFT_BAND_MIN = 200
LEVEL_SHIFT_MIN_SLOPE = -0.5     # a table that would let the shifted number fall as the number rises is refused


def level_shift_table(numbers, scored, edges=LEVEL_SHIFT_EDGES, band_min=LEVEL_SHIFT_BAND_MIN):
    """[[mean unshifted number, median miss]] for each band [edge, next edge) with band_min+ rows, ascending; []
    when fewer than two bands qualify or a step between band points is steeper than LEVEL_SHIFT_MIN_SLOPE."""
    pts = []
    for i, lo in enumerate(edges):
        hi = edges[i + 1] if i + 1 < len(edges) else float("inf")
        rows = sorted((n, y - n) for n, y in zip(numbers, scored) if n is not None and y is not None and lo <= n < hi)
        if len(rows) < band_min:
            continue
        miss = sorted(m for _, m in rows)
        k = len(miss)
        med = miss[k // 2] if k % 2 else (miss[k // 2 - 1] + miss[k // 2]) / 2.0
        pts.append([sum(n for n, _ in rows) / k, med])
    if len(pts) < 2:
        return []
    for (x0, s0), (x1, s1) in zip(pts, pts[1:]):
        if x1 <= x0 or (s1 - s0) / (x1 - x0) < LEVEL_SHIFT_MIN_SLOPE:
            return []
    return pts


def level_shift(table, number, const):
    """The shift for one unshifted number: the table's interpolation (flat beyond its ends), else `const`."""
    if not table or number is None:
        return const
    if number <= table[0][0]:
        return table[0][1]
    for (x0, s0), (x1, s1) in zip(table, table[1:]):
        if number <= x1:
            return s0 + (s1 - s0) * (number - x0) / (x1 - x0)
    return table[-1][1]


def spec_shift(spec, number, pos=None):
    """The shift a recipe spec serves at this unshifted number: its constant, or its level table at a
    LEVEL_SHIFT_POS position whose spec carries one."""
    if pos in LEVEL_SHIFT_POS and spec.get("shift_table"):
        return level_shift(spec["shift_table"], number, spec["shift"])
    return spec["shift"]


# The line lean (owner, 6 Dec 2026; reports/research_blend_lines.md (c) c_imp, reports/blendfix_round.md): as the
# team's implied total gets extreme, the served number leans toward the champion's, whose line slope matches the
# data's (the blend's is a quarter of it for starters). w = LEAN_MAX x clip((|implied - LEAN_CENTRE| - LEAN_DEAD) /
# LEAN_SPAN, 0, 1): 0 within 3 points of 22, 0.5 from 12 points away. Applied to the median and the mean alike, for
# this week's and next week's game (each on its own implied total); never on a neutral game, nor without a line.
LEAN_POS = ("RB", "WR", "TE")
LEAN_COL = "implied"     # the row's team implied total (the champion's own column; equal to t_g_implied in history)
LEAN_CENTRE = 22.0
LEAN_DEAD = 3.0
LEAN_SPAN = 9.0
LEAN_MAX = 0.5
# The four values searched (Stage 3 of reports/constants_inventory.md, 22 Dec 2026; reports/stage3_line_lean.md,
# registry reports/registry/stage3_line_lean.jsonl): OFF. Chosen walk-forward on a 501-set grid, one set for the three
# positions, the search picks centre 23, no dead zone, span 4, max 0.5: +0.02% (z 0.9) on this week's served number,
# within noise of today's set (WR +0.09%, z 2.2; RB -0.04% and TE -0.06%, each z -1.1; TE 2026 z -1.7), and a flat
# weight whatever the line does as well, so what it finds is the Base model's share, not the line. Today's four
# values stand. On (the owner's word only), a position in LEAN_TUNED reads its (centre, dead, span, max) there; a
# position left out reads today's. Applied when a row is served: no training file or export changes. The QB-change
# and return leans keep their own weights (QB_LEAN_W, RET_LEAN_W) either way.
LEAN_PARAMS_TUNED = False
LEAN_TUNED = {"RB": (23.0, 0.0, 4.0, 0.5), "WR": (23.0, 0.0, 4.0, 0.5), "TE": (23.0, 0.0, 4.0, 0.5)}


# Redo R1 (owner, 23 Dec 2026: "Our thumb sucking value can't be what we use. It must be derived from data";
# reports/redo_r1_blend_leans.md, reports/derivation_protocol.md; tool scripts/dev/redo_r1/). The serve-time leans
# derived by cell on a fine grid. DERIVED_R1 off reads every number exactly as before. On (the owner's word only),
# this week's row reads R1_DERIVED where a position has an entry; next week's and neutral rows never do (their
# point-in-time rows are not on disk, so nothing was derived for them):
#   lean          RB, WR: the Base model's share of this week's number is a member weight of its own, w = clip(base
#                 + max x the line term, 0, 1) on today's line shape (22 / 3 / 9). Derived: base 0.30 (95% 0.20 to
#                 0.45), max 0.10 (0 to 0.5: the line term is not needed on top). TE's rows pick no Base share (its
#                 optimum differs from the rest by 3.1 SE) and its line max is flat: today's lean stays.
#   trigger_w     WR rows with a QB change take triggered recency at 0.5 (95% 0.2 to 0.95), not 0.10; found on the
#                 first pass's cells (z 3.8 against the other triggers), then registered and chosen nested.
#   hi_line_clip  RB, TE: the high-line lift is capped at 0.05 (95% 0 to 0.075), not 0.3.
# The QB-change lean (0.08, 0.5), the high-line threshold (25) and the pooled trigger weight (0.10) did not move:
# their derived values failed the sound path. With the switch on the high-line g is re-learned on the new RB lean
# by the next weekly export (train_blend.hi_line_g reads lean_weight_for); no store or FIELDS_VERSION change.
# ON (owner, 23 Dec 2026, option card: "All four on"; reports/redo_r1_blend_leans.md).
DERIVED_R1 = True
R1_DERIVED = {"lean": {"RB": {"base": 0.30, "max": 0.10}, "WR": {"base": 0.30, "max": 0.10}},
              "trigger_w": {"WR": {"qb": 0.5}},
              "hi_line_clip": {"RB": 0.05, "TE": 0.05}}


def r1(name, pos):
    """R1_DERIVED[name][pos] while DERIVED_R1 is on, else None."""
    return (R1_DERIVED.get(name) or {}).get(pos) if DERIVED_R1 else None


def r1_lean_weight(implied, pos):
    """This week's Base share under DERIVED_R1 (None: the position has no entry or the switch is off): the flat
    share plus the line term at its derived max; a row with no line keeps the flat share."""
    d = r1("lean", pos)
    if not d or pos not in LEAN_POS:
        return None
    v = _num(implied)
    t = 0.0
    if v is not None:
        t = min(max((abs(v - LEAN_CENTRE) - LEAN_DEAD) / LEAN_SPAN, 0.0), 1.0)
    return min(max(d["base"] + d["max"] * t, 0.0), 1.0)


def lean_params(pos=None):
    """(centre, dead, span, max) of the line lean for a position: today's, or LEAN_TUNED's while the switch is on."""
    if LEAN_PARAMS_TUNED and pos in LEAN_TUNED:
        return LEAN_TUNED[pos]
    return LEAN_CENTRE, LEAN_DEAD, LEAN_SPAN, LEAN_MAX


def lean_weight(implied, pos=None):
    """The champion's weight in the served number for a game with this team implied total (0 when it is missing,
    not finite, or the position isn't leaned)."""
    v = _num(implied)
    if v is None or (pos is not None and pos not in LEAN_POS):
        return 0.0
    centre, dead, span, top = lean_params(pos)
    t = (abs(v - centre) - dead) / span
    return top * (0.0 if t <= 0.0 else 1.0 if t >= 1.0 else t)


# The QB-change lean (blendfix2 round, reports/blendfix2_round.md): at TE, where no in-model form of the QB change
# passed with the other adopted inputs, this week's row of a team whose expected QB changed takes the line lean's
# full weight (QB_LEAN_W, toward the champion, whose QB layer prices the change). A QB change (the audit's rule):
# the expected starter's quality index 0.08+ from the recent QBs' (qb_good_delta), the last game's passer ruled out
# (q_swap), or a new starter for the team (om_newqb).
# WR joined (wrqb round, reports/research_wr_qb_lean.md): its in-model forms (qbd_x, qsw_x) got weights of about zero
# and its QB-change starters stayed about 2.7 points high; the same lean, w 0.5, on the PR 76 Blend: pooled +0.08%
# (z 2.7), 6/6 seasons, 2026 +0.26% (z 2.7), QB-change rows +0.95% (z 2.5), their starters +1.35% (z 1.0): sound path.
QB_LEAN_POS = ("TE", "WR")
# QB_LEAN_W is its own number, no longer LEAN_MAX's (Stage 6, 22 Dec 2026; value unchanged): MEASURED on its own curve
# {0, 0.25, 0.5, 0.75, 1} in reports/stage3_line_lean.md (0.5 best at WR, level at TE).
# QB_LEAN_DELTA: MEASURED (Stage 6, reports/stage6_blend_cuts.md): over {0.04 .. 0.16} 0.04-0.08 are level and 0.10+
# is worse (WR + TE -0.03%, z -2.5; QB-change rows -0.16%, z -2.4); the nested choice loses to 0.08 (z -1.4).
QB_LEAN_W = 0.5
QB_LEAN_DELTA = 0.08
QB_LEAN_COLS = ("qb_good_delta", "q_swap", "om_newqb")


def qb_change(row):
    """True when the row's team has a QB change (QB_LEAN_*); missing fields count as no change."""
    if not row:
        return False
    d = _num(row.get("qb_good_delta"))
    return ((d is not None and abs(d) >= QB_LEAN_DELTA) or _num(row.get("q_swap")) == 1.0
            or _num(row.get("om_newqb")) == 1.0)


# The return lean (research, Dec 2026; reports/research_return_points.md): ON at WR (owner, 13 Dec 2026,
# after the full check, reports/return_lean_full_check.md: +0.28% z 5.6, 6/6 seasons; sound path). This week only. The Blend under-projects kick and punt returners (WR with 40+ return yards a game: 62%
# score over the served median; the Base model, which has om_ret, 50%), so this week's row leans toward the champion
# as his return history grows: w = RET_LEAN_W x clip(om_ret / RET_LEAN_FULL, 0, 1), om_ret = the champion's return
# points a game (own_model, earlier games only), full weight from RET_LEAN_FULL = 40 return yards a game on this
# league's scoring at the time of the research (1 point per 15 yards). The weight is the line lean's maximum, not
# fitted. WR, rolling origin 2021-26: +0.27% (z 5.1), 6/6 seasons, returners +2.3% (z 5.1): sound path.
RET_LEAN_POS = ("WR",)       # () turns it off; RB's lean is level (its Base model is short on returners too)
RET_LEAN_COL = "om_ret"
RET_LEAN_FULL = 40.0 / 15.0      # retired, not tuned (Stage 6): no export on main or blend-train serves this lean (RANK_RET_POS)
RET_LEAN_W = LEAN_MAX


def ret_lean_weight(row, pos):
    """The champion's weight from the row's return history (0 off the switch, or without a finite om_ret)."""
    if not row or pos not in RET_LEAN_POS:
        return 0.0
    v = _num(row.get(RET_LEAN_COL))
    if v is None or v <= 0.0:
        return 0.0
    return RET_LEAN_W * min(v / RET_LEAN_FULL, 1.0)


# Rain layer (research, 16 Dec 2026; reports/research_rain.md; owner: "rain ... makes it much harder to catch the
# ball"): OFF. This week's served number x (1 + RAIN_G[pos]) when the row's rain (RAIN_COL: mm in the hour ending at
# the kickoff hour; live, Open-Meteo's forecast) is RAIN_MM or more and the game is not freezing (snow was measured
# apart, on too few rows). RB, rolling origin 2021-26, walk-forward factor: +0.07% (z 1.0), 6/6 seasons, rain rows
# +0.60% (z 1.1): the sound path, level. WR and TE did not pass a recommendation. RAIN_G is the factor as of 2026
# Week 14 (865 earlier rain rows); the training job should refit it weekly once it is on. A switch changes on the
# owner's word: RAIN_LAYER_POS = ("RB",). Until the Blend's live row carries RAIN_COL the layer changes nothing
# even when on (a row without it is never scaled): what that takes is in the report.
RAIN_LAYER_POS: tuple = ()
RAIN_COL = "rain_mm"
RAIN_MM = 0.1
RAIN_G = {"RB": -0.11}
RAIN_CLIP = 0.30


def rain_factor(row, pos, on=None):
    """The rain layer's factor for a row: 1.0 off the switch (`on` default RAIN_LAYER_POS), without a finite rain
    reading, under RAIN_MM, or in a freezing game."""
    on = RAIN_LAYER_POS if on is None else on
    if not row or pos not in on:
        return 1.0
    v = _num(row.get(RAIN_COL))
    if v is None or v < RAIN_MM or (_num(row.get("cold")) or 0.0) >= 1.0:
        return 1.0
    return 1.0 + max(-RAIN_CLIP, min(RAIN_CLIP, float(RAIN_G.get(pos, 0.0))))


def rain_layer(median, mean, row, pos, on=None):
    """(median, mean, factor) with the rain layer; the numbers come back untouched when the factor is 1."""
    f = rain_factor(row, pos, on)
    if f == 1.0:
        return median, mean, 1.0
    return (None if median is None else max(median * f, 0.0)), (None if mean is None else max(mean * f, 0.0)), f


def lean_weight_for(implied, pos, row=None, ret=True):
    """The served lean weight: the line lean, raised to QB_LEAN_W on a QB-change row at QB_LEAN_POS and to the
    return lean's weight at RET_LEAN_POS (row None: the line lean only, as on next week's and neutral games).
    ret False: no return lean (a Blend whose rank member reads the return history itself)."""
    w = lean_weight(implied, pos)
    if row is not None:                 # this week's row alone (DERIVED_R1, off: None)
        w1 = r1_lean_weight(implied, pos)
        w = w if w1 is None else w1
    if row is not None and pos in QB_LEAN_POS and qb_change(row):
        w = max(w, QB_LEAN_W)
    if ret and row is not None and RET_LEAN_POS:
        w = max(w, ret_lean_weight(row, pos))
    return w


def lean(median, mean, champ_median, champ_mean, w):
    """(median, mean) leaned toward the champion by weight w; a missing champion number leaves its side as it is.
    Floored at 0 (both sides already are, so this only guards rounding)."""
    if not w:
        return median, mean
    if median is not None and champ_median is not None:
        median = max((1.0 - w) * median + w * champ_median, 0.0)
    if mean is not None and champ_mean is not None:
        mean = max((1.0 - w) * mean + w * champ_mean, 0.0)
    return median, mean


# Triggered recency (owner, 16 Dec 2026: "Last 4 weeks should count more if a change or trigger occurs";
# reports/research_triggered_recency.md, registry reports/registry/triggered_recency_20261216.jsonl). On this week's
# row of a player whose situation changed inside his last 4 games, the served number leans to a recent-window
# projection: served x r, r = his expected points a game over his last 4 games / over his season (ffopportunity's
# usage-based expected points: usage persists, points barely do), clipped to TRIG_RATIO. Served = served x
# (1 + w x (r - 1)), w = TRIGGER_RECENT_W[pos] (the recent projection's share of the number, chosen on a
# pre-registered grid, rolling origin 2021-25). The median and the mean alike, after the line, QB-change and return
# leans; never next week's or the neutral game; "median_raw" (the output guard's) is the number before every lean.
# A row with no trigger, under TRIG_MIN_SEASON games this season (the window would reach into last season), under
# TRIG_MIN_WINDOW games in the window or without both expected-points levels is served exactly as before.
# Triggers (point-in-time store and champion columns of the row itself; no player or team names):
#   return   back from 2+ missed games, 1 to 4 games since (a_ret_missed, a_ret_since)
#   qb       his team's expected QB changed (qb_change: the quality gap to the QBs behind his recent numbers, a
#            swapped passer, or a first start for the team)
#   mate     a key teammate is out (a_mate_key_out: 20%+ of the targets or 40%+ of the carries) and that much usage
#            has already missed the team's last game (the out shares less the newly out), so the window holds
#            games without him: long-term, a reserve list or gone
#   team     1 to 4 games with a new team (om_b_new_ramp; WR only: RB and TE rows carry no games-with-team column)
#   caller   a play caller with 1 to 4 games for the team, the team having played 2+ more games this season than he
#            has called in all (t_opc_games against the week: an in-season change, a bye allowed for)
#   jump     his last-4 share at least TRIG_JUMP x his season share, 3+ games in the window (target share at WR and
#            TE; carries + targets a game at RB)
# ON at all three (owner, 16 Dec 2026: on where not clearly harmful, i.e. pooled and triggered-rows z >= -2). The
# grid chose the smallest weight everywhere: RB +0.02% (z 0.7), WR -0.01% (z -0.4), TE -0.01% (z -0.3; fails the
# sound path on 2026, z -1.1); 0.5 and 0.75 are clearly harmful at every position (z -2.0 to -4.4).
TRIGGER_RECENT_POS = ("RB", "WR", "TE")      # () turns it off: every number exactly as before
TRIGGER_RECENT_W = {"RB": 0.10, "WR": 0.10, "TE": 0.10}
TRIG_GRID = (0.10, 0.25, 0.50, 0.75)          # the registered grid of w
TRIG_RECENT = "p_ep_total_fantasy_points_exp_l4"
TRIG_SEASON = "p_ep_total_fantasy_points_exp_s"
TRIG_MIN_XFP = 1.0               # a season level under 1 expected point a game makes no ratio
TRIG_RATIO = (0.5, 2.0)
TRIG_MIN_SEASON = 4
TRIG_MIN_WINDOW = 3
TRIG_JUMP = 1.25
TRIG_KEY_TSH, TRIG_KEY_CSH = 0.20, 0.40       # spikes.KEY_SHARE's two bars (a test pins them)
TRIG_NEW_TEAM_RAMP = math.log1p(8.0) - math.log1p(4.0)     # own_model's om_b_new_ramp at 4 games with the team
TRIG_JUMP_COLS = {"WR": (("p_target_share_l4",), ("p_target_share_s",)),
                  "TE": (("p_target_share_l4",), ("p_target_share_s",)),
                  "RB": (("p_carries_l4", "p_targets_l4"), ("p_carries_s", "p_targets_s"))}
TRIGGER_RECENT_COLS = (TRIG_RECENT, TRIG_SEASON, "p_games_s_n", "p_games_l4_n", "a_ret_missed", "a_ret_since",
                       "a_mate_key_out", "a_mate_out_tsh", "a_mate_out_new_tsh", "a_mate_out_csh",
                       "a_mate_out_new_csh", "om_b_new_ramp", "t_opc_games", "week", "p_target_share_l4",
                       "p_target_share_s", "p_carries_l4", "p_targets_l4", "p_carries_s", "p_targets_s")


def _sum_cols(row, cols):
    vals = [_num(row.get(c)) for c in cols]
    return None if any(v is None for v in vals) else sum(vals)


def recent_triggers(row, pos):
    """The names of the triggers this row fires, in a fixed order (() for none; missing fields never fire)."""
    if not row:
        return ()
    g = lambda c: _num(row.get(c))  # noqa: E731
    out = []
    missed, since = g("a_ret_missed"), g("a_ret_since")
    if missed is not None and since is not None and missed >= 2 and 1 <= since <= 4:
        out.append("return")
    if qb_change(row):
        out.append("qb")
    if g("a_mate_key_out") == 1.0:
        t, tn, c, cn = g("a_mate_out_tsh"), g("a_mate_out_new_tsh"), g("a_mate_out_csh"), g("a_mate_out_new_csh")
        if ((t is not None and t - (tn or 0.0) >= TRIG_KEY_TSH)
                or (c is not None and c - (cn or 0.0) >= TRIG_KEY_CSH)):
            out.append("mate")
    ramp = g("om_b_new_ramp")
    if ramp is not None and TRIG_NEW_TEAM_RAMP - 1e-9 <= ramp <= math.log1p(8.0) - math.log1p(1.0) + 1e-9:
        out.append("team")
    cg, wk = g("t_opc_games"), g("week")
    if cg is not None and wk is not None and 1 <= cg <= 4 and wk - 1 - cg >= 2:
        out.append("caller")
    rc, sc = TRIG_JUMP_COLS.get(pos, ((), ()))
    r, s = (_sum_cols(row, rc), _sum_cols(row, sc)) if rc else (None, None)
    if r is not None and s is not None and s > 0 and r >= TRIG_JUMP * s:
        out.append("jump")
    return tuple(out)


def recent_ratio(row):
    """Recent-window projection / served number: his expected points a game over his last 4 games against his
    season's, clipped to TRIG_RATIO; None when the row can't say (too few games, a missing or tiny level)."""
    if not row:
        return None
    ns, nw = _num(row.get("p_games_s_n")), _num(row.get("p_games_l4_n"))
    r, s = _num(row.get(TRIG_RECENT)), _num(row.get(TRIG_SEASON))
    if ns is None or nw is None or ns < TRIG_MIN_SEASON or nw < TRIG_MIN_WINDOW:
        return None
    if r is None or s is None or s < TRIG_MIN_XFP or r < 0:
        return None
    return min(max(r / s, TRIG_RATIO[0]), TRIG_RATIO[1])


def trigger_recent(row, pos, w=None, on=None):
    """(factor, triggers) for this week's row: served x factor. factor is None (nothing changes) off the switch,
    with no trigger, or without a ratio. w / on: research overrides of TRIGGER_RECENT_W[pos] / TRIGGER_RECENT_POS."""
    if pos not in (TRIGGER_RECENT_POS if on is None else on):
        return None, ()
    w = TRIGGER_RECENT_W.get(pos) if w is None else w
    if not w or not row:
        return None, ()
    trig = recent_triggers(row, pos)
    if not trig:
        return None, ()
    typed = r1("trigger_w", pos) if on is None else None      # DERIVED_R1 (off: None): a trigger type's own weight
    if typed:
        hit = [typed[t] for t in trig if t in typed]
        w = max(hit) if hit else w
    r = recent_ratio(row)
    if r is None or r == 1.0:
        return None, trig
    return 1.0 + w * (r - 1.0), trig


def apply_trigger(median, mean, factor):
    """(median, mean) x factor (None: unchanged), floored at 0."""
    if factor is None:
        return median, mean
    return (None if median is None else max(median * factor, 0.0),
            None if mean is None else max(mean * factor, 0.0))
# The high-line lift (owner, 16 Dec 2026: "Build it now"; reports/research_starters_over.md, hi_line_build.md): RB
# and TE rows of a team implied for HI_LINE_IMPLIED+ points scored above the served number 55-57% of the time. On
# this week's and next week's game (a real line; never a neutral game or a row without one) the served median is
# raised by (1 + g) after the line lean, g the export's "hi_line" {"g"} written walk-forward by the training job
# (train_blend.hi_line_g); an export without it (fitted before) serves g 0, exactly as before. The mean, the
# output guard's number (median_raw, before the lean) and every other position are unchanged.
HI_LINE_POS = ("RB", "TE")       # on (owner, 16 Dec 2026); () turns it off
HI_LINE_IMPLIED = 25.0           # MEASURED (Stage 6, reports/stage6_blend_cuts.md): level for 22-28 (all within 1.3 SE), nested choice z -1.1
HI_LINE_MIN_ROWS = 100           # earlier rows on each side before g is learned (else 0)
HI_LINE_CLIP = 0.3


def hi_line_lift(exp, pos, implied):
    """g for one row: the export's walk-forward hi_line g at a HI_LINE_POS position on a game implied for
    HI_LINE_IMPLIED+, else 0.0 (no line, a neutral game, off, or an export without one)."""
    if pos not in HI_LINE_POS or implied is None:
        return 0.0
    try:
        if not float(implied) >= HI_LINE_IMPLIED:
            return 0.0
        g = float(((exp or {}).get("hi_line") or {}).get("g") or 0.0)
    except (TypeError, ValueError):
        return 0.0
    clip = r1("hi_line_clip", pos)                          # DERIVED_R1 (off: None)
    clip = HI_LINE_CLIP if clip is None else clip
    return max(-clip, min(clip, g)) if g == g else 0.0


# The back-out lift (research, 18 Dec 2026; reports/research_rb_mate_out.md, registry
# reports/registry/research_rb_mate_out.jsonl, primary rb_back_out): OFF. An RB whose team's 40%+ carry back is out
# (the store's a_mate_out_csh, the carry share of the backs who are out, at MATE_OUT_CSH+) scored above the served
# number 52.9% of the time among each week's top 48 (z 1.7; +0.57 points against the position, z 2.3). On, this
# week's row only (the row triggered recency reads; never next week's or the neutral game), the served median is
# raised by (1 + g) after the lean, triggered recency and the high-line lift, g the export's "mate_out" {"g"} written
# walk-forward by the training job (train_blend.mate_out_g); an export without it serves g 0. The mean and the
# output guard's number are unchanged. Tested level: +0.01% (z 0.2), sound path only, top 24 -0.12% (z -0.2), so it
# stays off until the owner says otherwise.
MATE_OUT_POS = ()                # OFF (owner decides); ("RB",) turns it on once an export carries "mate_out"
MATE_OUT_COL = "a_mate_out_csh"
MATE_OUT_CSH = TRIG_KEY_CSH      # spikes.KEY_SHARE's carry bar: a back with 40%+ of the carries
MATE_OUT_MIN_ROWS = 100          # earlier rows on each side before g is learned (else 0)
MATE_OUT_CLIP = 0.3


def mate_out_event(row):
    """True when the row says a teammate back with MATE_OUT_CSH+ of the carries is out (a missing field: False)."""
    v = _num((row or {}).get(MATE_OUT_COL))
    return v is not None and v >= MATE_OUT_CSH


def mate_out_lift(exp, pos, row):
    """g for this week's row: the export's walk-forward mate_out g at a MATE_OUT_POS position when a 40%+ carry
    back is out, else 0.0 (off, no row, no event, or an export without one)."""
    if pos not in MATE_OUT_POS or not mate_out_event(row):
        return 0.0
    try:
        g = float(((exp or {}).get("mate_out") or {}).get("g") or 0.0)
    except (TypeError, ValueError):
        return 0.0
    return max(-MATE_OUT_CLIP, min(MATE_OUT_CLIP, g)) if g == g else 0.0


STATE_MIN = 0.30         # share of a call's rows whose pid the per-player state knows, below which it is not used
STATE_ROWS = 8           # ... checked on calls with at least this many rows
STATE_ANY = 3            # ... and a call with at least this many rows and no pid known at all is refused too


class Scored(dict):
    """Blend.score's result: {pid: numbers}, plus `warnings` (text the caller must show) and `checks` (counts)."""

    def __init__(self, items, warnings, checks):
        super().__init__(items)
        self.warnings = warnings
        self.checks = checks


class Blend:
    def __init__(self, exp):
        self.exp = exp
        self.pos = exp["pos"]
        self.members = exp["members"]
        self.recipes = exp["recipes"]
        self.build, self.warnings = None, []
        self.store_cols = sorted({c for n, m in self.members.items() if m["kind"] in ("linear", "trees", "credibility")
                                  for c in _member_cols(m)})
        keys = set()
        for m in self.members.values():
            if m["kind"] == "credibility":
                keys |= set(m["state"])
            if m.get("player"):
                keys |= set(m["player"]["intercept"]) | set(m["player"]["slope"])
        self.state_keys = keys          # the per-player state's ids (the store's gsis ids, as fitted)

    def member_numbers(self, row, champ=None, state=True):
        """{member: number or None} for one row. champ: an optional (median, mean) to use as the champion (the
        board's own numbers); else the export's champion. state False: the per-player state is not read (every
        player scored as an unknown one, as the members were fitted to treat him)."""
        pid = str(row.get("pid")) if state else None
        der = DERIVED_X.get(self.pos) or {}
        vals = _f32([derived_value(row, self.pos, c) if c in der else _num(row.get(c)) for c in self.store_cols])
        x = dict(zip(self.store_cols, vals))
        out = {}
        cm = None
        order = sorted(self.members, key=lambda n: self.members[n]["kind"] == "credibility")
        for n in order:
            m = self.members[n]
            k = m["kind"]
            if k == "linear":
                out[n] = score_linear(m, x, pid)
            elif k == "trees":
                out[n] = score_trees(m, x)
            elif k == "champion":
                out[n], cm = champ if champ is not None else score_champion(m, row, self.pos)
            elif k == "credibility":
                out[n] = score_credibility(m, x, pid, out.get(m["base"]))
            elif k == "rank":
                out[n] = score_rank(m, row)
            else:
                raise ExportMismatch(f"unknown member kind {k!r}")
        return out, cm

    def rank_reads_returns(self):
        """True when this export's rank member has the return history among its inputs (RANK_RET_COL in its
        "extra"): the return lean, the patch for a rank member that lacks it, is then not served."""
        m = (getattr(self, "members", None) or {}).get(RANK_SERIES[0]) or {}
        return RANK_RET_COL in (m.get("extra") or ())

    def _recipe(self, name, members, row, ranked_rule=None):
        r = self.recipes[name]
        if "kind" in r:
            spec, which = r, "plain"
        elif members.get("R3m") is not None and (ranked_rule is None or ranked_rule(row)):
            spec, which = r["ranked"], "ranked"
        else:
            spec, which = r["unranked"], "unranked"
        v = apply_spec(spec, members, row)
        return spec, which, v

    def from_members(self, mem, cm, row, recipe="this_week", ranked_rule=None, implied=None, qb_row=None,
                     trig_row=None):
        """The recipes from member numbers already in hand (member_numbers'; or a full build's, kept for a fast
        build with a fresh champion): {"members", "champ_mean", "lean", each recipe's {"recipe", "series",
        "unshifted", "median", "mean", "median_raw", "mean_raw"}, and the chosen recipe's at the top}. `row` is read
        only by the RB stack's splits. implied: the game's team implied total for the line lean (LEAN_*; None: no
        lean, as on a neutral game); "median_raw"/"mean_raw" are the numbers before it. qb_row: this week's row (its
        QB_LEAN_COLS) for the QB-change lean (lean_weight_for); None: the line lean only. trig_row: this week's
        row (its TRIGGER_RECENT_COLS and QB_LEAN_COLS) for triggered recency (trigger_recent); None: never."""
        gap = None if cm is None or mem.get("champ") is None else cm - mem["champ"]
        w = lean_weight_for(implied, self.pos, qb_row, ret=not self.rank_reads_returns())
        tf, trig = trigger_recent(trig_row, self.pos) if trig_row is not None else (None, ())
        g_hi = hi_line_lift(getattr(self, "exp", None), self.pos, implied)
        out = {"members": mem, "champ_mean": cm, "lean": w, "trig": tf, "triggers": list(trig), "hi_line": g_hi}
        g_mate = mate_out_lift(getattr(self, "exp", None), self.pos, trig_row)     # OFF (MATE_OUT_POS): always 0.0
        if g_mate:
            out["mate_out"] = g_mate
        for name in RECIPES:
            spec, which, v = self._recipe(name, mem, row, ranked_rule)
            res = {"recipe": which, "series": spec["series"], "unshifted": v, "median": None, "mean": None}
            if v is not None:
                # this week's recipe alone may read a level table (LEVEL_SHIFT_POS, off); later weeks: the constant
                res["median"] = max(v + spec_shift(spec, v, self.pos if name == "this_week" else None), 0.0)
                res["mean"] = max(v + gap, 0.0) if gap is not None else None
            res["median_raw"], res["mean_raw"] = res["median"], res["mean"]
            res["median"], res["mean"] = lean(res["median"], res["mean"], mem.get("champ"), cm, w)
            res["median"], res["mean"] = apply_trigger(res["median"], res["mean"], tf)
            if g_hi and res["median"] is not None:          # the high-line lift, after the lean (HI_LINE_POS)
                res["median"] = max(res["median"] * (1.0 + g_hi), 0.0)
            if g_mate and name == "this_week" and res["median"] is not None:    # the back-out lift, last (MATE_OUT_POS)
                res["median"] = max(res["median"] * (1.0 + g_mate), 0.0)
            out[name] = res
        top = out[recipe]
        out.update(median=top["median"], mean=top["mean"], unshifted=top["unshifted"], recipe=top["recipe"],
                   median_raw=top["median_raw"])
        return out

    def score_row(self, row, recipe="this_week", champ=None, series=False, ranked_rule=None, state=True, lean=False):
        """lean True: the line lean on the row's own implied total (LEAN_COL), as the live build serves this week's
        and next week's game; False (the default, the walk-forward series' and parity's): no lean."""
        mem, cm = self.member_numbers(row, champ, state)
        out = self.from_members(mem, cm, row, recipe, ranked_rule, implied=row.get(LEAN_COL) if lean else None,
                                qb_row=row if lean else None, trig_row=row if lean else None)
        if series:
            ser = {}
            for name in RECIPES:
                r = self.recipes[name]
                for spec in (r.values() if "kind" not in r else [r]):
                    v = apply_spec(spec, mem, row)
                    if v is not None:
                        ser[spec["series"]] = v
                        ser[spec["series"] + "+s"] = max(v + spec["shift"], 0.0)
            out["series"] = ser
        return out

    def state_check(self, rows):
        """(use the per-player state?, warnings, counts). The state (A4's residual sums, H1's intercepts and
        slopes) is keyed by the id space it was fitted in, the store's gsis id. Rows keyed otherwise (Sleeper ids)
        would all read as unknown players without a word; under STATE_MIN of the call's rows known (from
        STATE_ROWS rows, or none known from STATE_ANY), the state is not used for the call and a warning says so."""
        if not self.state_keys:
            return True, [], {"rows": len(rows), "known": None}
        n = len(rows)
        hit = sum(1 for r in rows if str(r.get("pid")) in self.state_keys)
        chk = {"rows": n, "known": hit, "share": round(hit / n, 4) if n else None}
        if (n >= STATE_ROWS and hit / n < STATE_MIN) or (n >= STATE_ANY and hit == 0):
            chk["state_off"] = True
            return False, [f"{self.pos} blend: only {hit} of {n} rows have a pid the per-player state knows (under "
                           f"{STATE_MIN:.0%}; it is keyed by the store's gsis id): the rows' pid is likely in the wrong "
                           f"id space; every player is scored as an unknown one"], chk
        return True, [], chk

    def score(self, rows, recipe="this_week", champ=None, series=True, ranked_rule=None, warnings=None,
              build=None, lean=False):
        """{pid: score_row(...)} for a list of row dicts (each with a `pid`). champ: {pid: (median, mean)}.
        ranked_rule: optional row -> bool, the caller's choice of recipe per row (e.g. a scrape-age gate): False
        makes that row take the rank-free recipe even with a rank; True (or no rule) takes the ranked recipe
        when the row has a rank. Every series is returned either way. The result is a dict with `.warnings` (also appended
        to `warnings` if given) that the caller must show, and `.checks`. build: the build's (season, week),
        checked as in load (needed when the Blend is kept across builds). lean: score_row's (default off)."""
        if recipe not in RECIPES:
            raise ValueError(f"recipe must be one of {RECIPES}")
        champ = champ or {}
        bw = build_check(self.exp, build) if build is not None and tuple(build) != tuple(self.build or ()) else []
        state, warn, chk = self.state_check(rows)
        warn = bw + warn
        out = {str(r.get("pid")): self.score_row(r, recipe, champ.get(str(r.get("pid"))), series, ranked_rule, state,
                                                 lean)
               for r in rows}
        if warnings is not None:
            warnings.extend(warn)
        return Scored(out, warn, {"state": chk})


# ----------------------------------------------------------------------------------------------- ranks
def game_date(row):
    """The game's date (ET) as YYYY-MM-DD: the row's `gameday`, else its kickoff in UTC less 5 hours (every NFL
    kickoff falls on the same Eastern date that way, daylight time or not)."""
    gd = row.get("gameday")
    if gd:
        return str(gd)[:10]
    ko = row.get("kickoff_utc")
    if not ko:
        return None
    t = datetime.fromisoformat(str(ko).replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return (t.astimezone(timezone.utc) - timedelta(hours=5)).date().isoformat()


def rank_before(row, now=None):
    """The date a scrape must be strictly before when nothing says when it was first seen: the game's date, or
    the build's own date if earlier. add_ranks itself uses the game's date plus ECR.available (a scrape counts
    from its recorded first sighting; one with none from the day after its date), which reduces to this."""
    gd = game_date(row)
    if gd is None:
        return None
    if now is not None:
        if isinstance(now, str):
            now = datetime.fromisoformat(now.replace("Z", "+00:00"))
        nd = (now.astimezone(timezone.utc) if now.tzinfo else now).date().isoformat()
        return min(gd, nd)
    return gd


def rank_at(row, now):
    """The time a row's ranks are read as of: the build's time, but never after the row's kickoff (the ranks of a
    game are those in hand before it starts, so a game under way or over keeps its pre-kickoff ranks and recipe on
    every later build). None (no time) stays None."""
    if now is None:
        return None
    t = now
    if isinstance(t, str):
        t = datetime.fromisoformat(t.replace("Z", "+00:00"))
    t = t.astimezone(timezone.utc) if t.tzinfo else t.replace(tzinfo=timezone.utc)
    ko = row.get("kickoff_utc")
    if ko:
        k = datetime.fromisoformat(str(ko).replace("Z", "+00:00"))
        k = k.astimezone(timezone.utc) if k.tzinfo else k.replace(tzinfo=timezone.utc)
        t = min(t, k)
    return t


COVERAGE_MIN = 0.30      # share of rows (with a usable scrape and a key) that must match a rank record
COVERAGE_ROWS = 8        # ... checked on calls with at least this many such rows
COVERAGE_ANY = 3         # ... and a call with at least this many such rows and no match at all is refused too


class Ranked(list):
    """add_ranks's result: the rows (a list), plus `coverage` (counts) and `warnings` (text the caller must show:
    the build's warnings list). A non-empty `warnings` with `coverage["fallback"]` True means the ranks were
    switched off for every row."""

    def __init__(self, rows, coverage, warnings):
        super().__init__(rows)
        self.coverage = coverage
        self.warnings = warnings


def add_ranks(rows, ecr, pos, now=None, key=None, max_age_days=None, warnings=None, fresh=None):
    """Adds the rank member's inputs (ecr_wk_l, ecr_wk_na, ecr_wk_inv; RB om_rb_esh) to each row IN PLACE (pass
    copies if the rows are used elsewhere), from `ecr` (scripts/ecr_hist.ECR): the latest weekly scrape dated
    strictly before the game's date, within ecr_hist.MAX_AGE of it, that the build had at `now` (its time; for a
    game that has kicked off, at its kickoff: rank_at):
    a scrape the ledger recorded counts from its `first_seen` (the live file from its fetch time), so a
    Friday-evening build gets that day's scrape; one with no sighting (the history) from the day after its date.
    These values feed the model only; they are never stored with the features or shown.

    Key convention. Rows carry `pid` = the feature store's player id (gsis), which the export's per-player state
    uses. `key(row)` must return the row's id in the ECR object's own key space:
      ecr_hist.provider() (the live build: history + ledger + live file)  -> Sleeper id
      dev/bakeoff/ranks/feats.source() (research, the training columns)   -> gsis id (the default key: the pid)
    so a live build passes key=lambda r: r["sleeper_id"] (or its gsis -> Sleeper map).

    Three outcomes per row:
      no usable scrape (none in range, or no key for the row)  -> None: the rank-free recipe for that row;
      a scrape exists and the key is on it                     -> the rank, ecr_wk_na 0;
      a scrape exists and the key is not on it                 -> "not on the page" (ecr_wk_na 1, log of the cap):
                                                                  a real input, the ranked recipe.
    The third is only right when the key space matches. Coverage guard: among rows with a usable scrape and a
    key, when the share on the page is under COVERAGE_MIN (checked from COVERAGE_ROWS such rows; a call with
    COVERAGE_ANY or more and no match at all counts too), the keys are taken to be in the wrong space: every
    row's rank inputs are set to None (the rank-free recipe) and a warning is returned (Ranked.warnings, and
    appended to `warnings` if given). The training rows match 71-100% a week (RB median 87%; WR 69% at the least, median 86%).
    max_age_days: optional freshness gate (not part of the tested recipe; off by default): a scrape dated more
    than this many days before the game counts as no usable scrape, so the row takes the rank-free recipe.
    fresh: the caller's freshness rule, {"pos", own_model.ECR_AGE: days from the scrape to the game's date} -> bool
    (the live build passes own_model.rank_fresh, the one rule the Base uses too: RB and WR at most
    own_model.RANK_FRESH_DAYS days, TE any); False counts as no usable scrape, exactly as max_age_days."""
    key = key or (lambda r: r.get("pid"))
    cov = {"rows": len(rows), "scrape": 0, "no_key": 0, "keyed": 0, "matched": 0, "fallback": False}
    for r in rows:
        for c in ("ecr_wk_l", "ecr_wk_na", "ecr_wk_inv", "om_rb_esh"):
            r[c] = None
        before = game_date(r) if ecr is not None else None
        if before is None or not RANK_COLS.get(pos):
            continue
        at = rank_at(r, now)
        d = ecr.scrape("wk", pos, before, at=at)
        if d is None:
            continue
        age = (datetime.fromisoformat(before) - datetime.fromisoformat(d)).days
        if max_age_days is not None and age > max_age_days:
            continue
        if fresh is not None and not fresh({"pos": pos, SCRAPE_AGE: age}):
            continue
        cov["scrape"] += 1
        k = key(r)
        if k is None or str(k) in ("", "None", "nan"):
            cov["no_key"] += 1
            continue
        cov["keyed"] += 1
        f = ecr.features(str(k), pos, int(r.get("season") or before[:4]), before, 0.0, at=at)
        for c in ("ecr_wk_l", "ecr_wk_na", "ecr_wk_inv"):
            r[c] = f.get(c)
        if f.get("ecr_wk_na") == 0.0:
            cov["matched"] += 1
    out = []
    n, m = cov["keyed"], cov["matched"]
    cov["share"] = round(m / n, 4) if n else None
    if (n >= COVERAGE_ROWS and m / n < COVERAGE_MIN) or (n >= COVERAGE_ANY and m == 0):
        cov["fallback"] = True
        for r in rows:
            for c in ("ecr_wk_l", "ecr_wk_na", "ecr_wk_inv", "om_rb_esh"):
                r[c] = None
        space = getattr(ecr, "key_space", None)
        out.append(f"{pos} ranks off: {m} of {n} rows matched a weekly rank record "
                   f"(under {COVERAGE_MIN:.0%}; ECR keyed by {space or 'an unstated id'}): the row keys are likely "
                   f"in the wrong id space; every row takes the rank-free recipe")
        return _ranked(rows, cov, out, warnings)
    if cov["no_key"]:
        out.append(f"{pos} ranks: {cov['no_key']} of {cov['scrape']} rows have no rank key; they take the "
                   f"rank-free recipe")
    if pos == "RB":
        teams = defaultdict(list)
        for r in rows:
            if r.get("ecr_wk_l") is not None:
                teams[(r.get("season"), r.get("week"), r.get("team"))].append(r)
        for mates in teams.values():
            inv = [(m.get("ecr_wk_inv") or 0.0) * (1.0 - (m.get("ecr_wk_na") or 0.0)) for m in mates]
            tot = sum(inv)
            for mt, v in zip(mates, inv):
                mt["om_rb_esh"] = v / tot if tot > 0 else 0.0
    return _ranked(rows, cov, out, warnings)


def _ranked(rows, cov, out, warnings):
    if warnings is not None:
        warnings.extend(out)
    return Ranked(rows, cov, out)


def model_path(pos, root=None):
    """The live export's folder (see `save`)."""
    return Path(root or MODELS) / f"blend_{pos}"


__all__ = ["ExportMismatch", "load", "derive", "derived_value", "derived_fields", "DERIVED_X", "build_check", "add_ranks", "Ranked", "Scored", "champion_version", "Blend", "model_path", "game_date", "rank_at",
           "rank_before", "RANK_COLS", "FORMAT", "save"]
