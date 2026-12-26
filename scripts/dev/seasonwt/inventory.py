"""Season weighting, question 2a: writes reports/season_weighting_inventory.json (research only; scores nothing).

The inventory table is the availability check of 25 Dec 2026 (HEAD requests and downloads through build_rows.py
fetch; a 404 is recorded as raw/<file>.404). Checks, costs and the per-season profile are merged from
.cache/seasonwt/ (parity_*.json, leak.json, profile.json, cost.json), which build_rows.py writes.

    python scripts/dev/seasonwt/inventory.py
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
BASE = ROOT / ".cache" / "seasonwt"
OUT = ROOT / "reports" / "season_weighting_inventory.json"

FIRST_SEASON = 2018      # F: fixed here before any score, never moved (the registered primary reads it)
FIRST_BY_POS = {"QB": 2012, "K": 2012, "DEF": 2012, "RB": 2018, "WR": 2018, "TE": 2018}
F_REASON = (
    "F is the earliest season in which every Base input, at every position, can be built by the row code from a "
    "source that exists. The target was 2012 (snap counts start there; 2011 answers 404). It is 2018 because three "
    "RB/WR/TE inputs, yac, broken and drops, come from PFR weekly advanced stats, and those files start in 2018 "
    "(2012-2017 answer 404). The row code has a fallback for a player with no PFR line (the field is left out and "
    "the fit reads 0), but in 2020+ rows that is 1-8% of rows (a player with no carry or target line); before 2018 "
    "it would be every row, which is a constant fill, and the registration rules that out. QB, K and DEF read none "
    "of the three: every one of their inputs builds from 2012 (first_season_by_position). Rows for 2012-2017 are "
    "built all the same for the registered diagnostics (fit_from_2016, adoption_window_power), with yac, broken and "
    "drops absent at RB/WR/TE and said so. Fixed on availability alone: the 2019 rows were built and profiled "
    "(counts and missing shares, no score) before this file was committed; no fit or score was read.")

# source, url pattern, first season that answers 200, last 404 before it (None = not probed earlier), how checked
SOURCES = {
    "player_stats": ("nflverse stats_player_week_<Y>.csv", 1999, None, "HEAD 1999, 2011, 2012; downloaded 2012-2019"),
    "team_stats": ("nflverse stats_team_week_<Y>.csv", 1999, None, "HEAD 1999, 2011, 2012; downloaded 2012-2019"),
    "pbp": ("nflverse play_by_play_<Y>.csv(.gz)", 1999, None, "HEAD 1999, 2011, 2012; downloaded 2012-2019"),
    "schedule": ("nflverse games.csv (lines, roof, as-played temp and wind, coaches, rest)", 1999, None,
                 "one file, read: seasons 1999-2026"),
    "snaps": ("nflverse snap_counts_<Y>.csv", 2012, 2011, "HEAD: 2011 is 404, 2012 is 200; downloaded 2012-2019"),
    "injuries": ("nflverse injuries_<Y>.csv", 2009, 2008, "HEAD: 2008 is 404, 2009 is 200; downloaded 2012-2019"),
    "depth": ("nflverse depth_charts_<Y>.csv", 2001, 2000, "HEAD: 2000 is 404, 2001 is 200; downloaded 2012-2019"),
    "rosters": ("nflverse roster_weekly_<Y>.csv", 2002, 2001, "HEAD: 2001 is 404, 2002 is 200; downloaded 2012-2019"),
    "xfp": ("ffopportunity ep_weekly_<Y>.csv", 2006, 2005, "HEAD: 2005 is 404, 2006 is 200; downloaded 2012-2019"),
    "pfr": ("nflverse pfr_advstats advstats_week_{rush,rec}_<Y>.csv", 2018, 2017,
            "HEAD: 2017 is 404, 2018 is 200; fetch 2012-2017: 12 files, all 404"),
    "ids": ("DynastyProcess db_playerids.csv (Sleeper id, gsis id, draft year, round, pick)", None, None,
            "one file; an old player without a Sleeper id gets no `actual` (see checks.per_season: no_sleeper_id)"),
    "sleeper_stats": ("Sleeper /stats/nfl/<Y>/<W> (the stat lines the points are scored on)", 2012, None,
                      "downloaded every week 2012-2019; earlier seasons not probed"),
    "sleeper_proj": ("Sleeper projections", 2020, None,
                     "not an input (own_model.clean_row); the files before 2020 hold draft positions only; never read here"),
    "ngs": ("nflverse nextgen_stats ngs_<kind>.csv.gz", 2016, None, "one file per kind; first season in it is 2016"),
    "participation": ("nflverse pbp_participation_<Y>.csv", 2016, 2015, "HEAD: 2015 is 404, 2016 is 200"),
    "ftn": ("nflverse ftn_charting_<Y>.csv", 2022, 2021, "HEAD: 2021 is 404, 2022 is 200"),
    "open_meteo": ("Open-Meteo archive (as-played wind, temperature, rain)", 1940, None,
                   "NOT verified today: the daily request limit was already used (the API answered 'limit exceeded'). "
                   "data/weather holds fills for 2020+ only"),
    "ecr": ("FantasyPros ranks, data/training/ecr_hist.json.gz", 2020, None,
            "weekly scrapes from 2020-08-20 (one stray 2019-12-27), rest-of-season from 2020-09-10, preseason 2020-2026"),
}

# Base inputs (own_model.FEATURES without the NEEDS ranks), grouped by what limits them.
# (name, positions, fields, sources, first buildable, datable before 2020, missing behaviour, fallback same as 2020+?)
INPUTS = [
    ("lines", "all", "implied, opp_implied, li, spread, total", ["schedule"], 1999, True,
     "no line: total 44, spread 0 (matrix.week_rows common)", "same code; lines exist for every game from 1999"),
    ("weather", "all", "wind, cold, dome", ["schedule", "open_meteo"], 1999, True,
     "roof first; then the schedule's as-played wind and temperature; then the Open-Meteo fill in data/weather "
     "(2020+ only); else the flagged default 8 mph, 55F (features.game_weather, wind_src 'default')",
     "same documented fallback; 2020+ rows 0% default, 2012-2019 rows 2-3% (checks.per_season wind_default)"),
    ("rest", "QB RB WR TE", "short_rest", ["schedule"], 1999, True, "none needed", "same"),
    ("coach", "QB RB WR TE", "coach", ["pbp", "schedule"], 2006, True,
     "the head coach's pass rate over expected from his earlier games in the loaded seasons; a coach with none: 0",
     "same; season F starts cold exactly as 2020 does today"),
    ("recent_form", "QB RB WR TE", "recent, vol, vacated, committee, opp_allowed, rec_out", ["player_stats", "injuries"],
     2009, True, "a player with no game this season before the week gets no row", "same"),
    ("usage_xfp", "QB RB WR TE", "xfp", ["xfp"], 2006, True, "absent for a player ffopportunity has no line for: fit reads 0",
     "same; 1-6% of rows in 2021, 1-4% in 2019"),
    ("red_zone", "RB WR TE", "rz, gl", ["pbp"], 1999, True, "0 touches", "same"),
    ("snaps", "RB WR TE", "snap4, snap_x_imp, opp_x_imp, om_b_snap_step, om_b_snap_jump", ["snaps"], 2012, True,
     "a name mismatch: 0.6 (matrix.SNAP_DEFAULT)", "same; the source starts 2012, so nothing earlier can be built"),
    ("depth_chart", "RB WR TE QB", "depth1, depth3p, qb_start", ["depth"], 2001, True, "no chart row: not a starter, rank 2",
     "same"),
    ("pfr_efficiency", "RB WR TE", "yac, broken, drops", ["pfr"], 2018, True,
     "no PFR line in his window: fields left out, the fit reads 0 (matrix._pfr_window)",
     "NOT the same: 1-8% of 2020+ rows, 100% of rows before 2018. A constant fill. This input fixes F = 2018 for RB/WR/TE"),
    ("history", "RB WR TE", "om_ppg, om_g, om_ppg_prev, om_shr, om_l2, om_ntd, om_td, om_miss, om_back, om_lead, "
     "om_csh(_c), om_tsh(_c), om_xcar/xtgt/xpts(_q,_cq), om_b_*, om_t_*, om_ret", ["player_stats", "snaps", "schedule"],
     2012, True, "first season of the History: no last season (om_ppg_prev absent), careers start at 0",
     "same: the first season built is a warm-up, as 2020 is today"),
    ("draft", "RB WR TE", "om_rookie, om_pick, om_yrs", ["ids"], 2012, True,
     "a player not in the id map reads as undrafted, not a rookie (own_model.load_draft)",
     "same code; more old players are missing from the map (checks.per_season)"),
    ("qb_quality", "RB WR TE", "qb_good, qb_good_delta, qb_up, om_qbdown, om_newqb, om_qvol, om_qcr",
     ["pbp", "player_stats", "depth"], 2006, True, "no QB history: 0", "same; cold in the first season built, as 2020 today"),
    ("qb_own", "QB", "qb_own", ["pbp", "player_stats", "schedule"], 2006, True, "qb_proj's priors", "same"),
    ("news", "RB WR", "nw_r_inj, nw_r_inj_shr", ["injuries", "rosters"], 2009, True, "0 without dated news", "same"),
    ("p_play", "row weight and roles, not a FEATURES input", "p_play, p_play_roles", ["injuries", "snaps"], 2012, True,
     "learned from the loaded seasons before the row's (features.PlayProbability); none: its prior table",
     "same: the first season built reads the prior, as 2020 does today"),
    ("kicker", "K", "model, om_k_ppa, om_k_imp2", ["player_stats", "schedule"], 1999, True, "kdef's priors", "same"),
    ("defense", "DEF", "model, def_nq_late, elim_late", ["team_stats", "pbp", "depth", "ids", "schedule"], 2006, True,
     "a QB with no counted starts is a new starter only with a late or no pick; team_state has no prior rating in "
     "the first season", "same; opposing-QB career starts are left-censored at the first season built, as at 2020 today"),
    ("ranks", "RB WR TE (NEEDS)", "ecr_wk_*, ecr_ros_*, ecr_pre_*, om_rb_esh", ["ecr"], 2020, False,
     "a row without a dated scrape is fitted and served by the rank-free model (own_model.NEEDS)",
     "same documented path; Base as used live is rank-free, so this does not move F. Ranks cannot be built before 2020"),
    ("points", "label", "actual, played", ["sleeper_stats"], 2012, True,
     "league scoring (the cached league file, as fs_facts.league_scoring) on Sleeper's stat lines, by Sleeper id; no id "
     "or no line: no label, the row is not fitted", "same code; label share by season in checks.per_season"),
]

NOT_INPUTS = ("In the row, not read by Base: playoff_prob, late_cold, rookie_late, cov_edge (participation, neutral 0 "
              "before 2023), form_ratio, form_x_opp, tgt/snap/rz slopes, qb_good_pts, qb_vol_pts, qb_up_pts, qb_ps, "
              "qb_av, rain_mm (0 from the schedule before 2020: no archive read), sleeper (never built here).")

# Blend feature-store column families (data/models/blend_<POS>/export.json `columns`), by source
BLEND = [
    ("row fields (Base inputs and om_*)", r"^(?![a-z]_)", "as Base: 2012, or 2018 with yac/broken/drops"),
    ("p_ep*", r"^p_ep_", "ffopportunity: 2006"),
    ("p_pfr*, p_brk*, p_drop*, p_yaco*, p_ybc*", r"^p_(pfr|brk|drop|yaco|ybc)_", "PFR advanced: 2018"),
    ("p_ngs*", r"^p_ngs_", "Next Gen Stats: 2016"),
    ("p_ftn*, t_ftn*, o_ftn*", r"^[pto]_ftn_", "FTN charting: 2022 (cannot go back)"),
    ("p_route*, o_cov*, o_man*, x_cov*, x_q_cov, x_sh_edge", r"^(p_route|o_cov|o_man|x_)", "participation: 2016-2023, FTN after"),
    ("p_snap*", r"^p_snap_", "snap counts: 2012"),
    ("t_qbr*, o_qbr*", r"^[to]_qbr_", "ESPN QBR weekly file: 2006"),
    ("a_rep*, a_nw*, a_ret*, a_ros*, a_mate*, a_room*, a_hurt*, a_depth*, a_back", r"^a_", "injury reports 2009, rosters 2002, depth 2001"),
    ("other p_* (stat lines, shares, form, levels, combine)", r"^p_", "weekly stats and play-by-play: 1999"),
    ("other t_* (team volume, mix, pace, protection, state)", r"^t_", "play-by-play and schedule: 1999 (PROE 2006)"),
    ("other o_* (opponent allowed, absences)", r"^o_", "weekly stats 1999; absences need snap counts: 2012"),
]


def blend_columns() -> list[dict]:
    out = []
    cols = {}
    for pos in ("RB", "WR", "TE"):
        m = json.loads((ROOT / "data" / "models" / f"blend_{pos}" / "export.json").read_text())
        cols[pos] = (m["columns"], m.get("rank_columns") or [])
    left = {p: list(c[0]) for p, c in cols.items()}
    for name, pat, first in BLEND:
        n = {}
        for p in left:
            hit = [c for c in left[p] if re.search(pat, c)]
            left[p] = [c for c in left[p] if c not in hit]
            n[p] = len(hit)
        out.append({"family": name, "columns": n, "first_buildable": first})
    out.append({"family": "unclassed", "columns": {p: len(v) for p, v in left.items()},
                "prefixes": dict(Counter(c.split("_")[0] for v in left.values() for c in v))})
    out.append({"family": "rank member (R3m: ecr_wk_l, ecr_wk_na; RB also om_rb_esh)",
                "columns": {p: len(c[1]) for p, c in cols.items()},
                "first_buildable": "2020 (weekly scrapes in data/training/ecr_hist.json.gz start 2020-08-20); "
                                   "cannot be built earlier"})
    out.append({"note": "The feature store (scripts/fs_facts.py) starts at FIRST = 2019 (PFR_FIRST 2018). No Blend rows "
                        "were built here. Counted by column-name family from the exports; a family's first season "
                        "is its source's, not a per-column check."})
    return out


def _read(name, default=None):
    p = BASE / name
    return json.loads(p.read_text()) if p.exists() else default


def main():
    prof = _read("profile.json", {})
    cost = _read("cost.json", {})
    built = sorted(int(p.name[5:9]) for p in BASE.glob("rows_*.json.gz"))
    prev = json.loads(OUT.read_text()) if OUT.exists() else {}
    out = {
        "what": "Question 2a (idea pre2020_history): what history exists before 2020 and the Base training rows "
                "built from it. Research only; nothing scored here.",
        "first_season": FIRST_SEASON,
        "first_season_reason": F_REASON,
        "first_season_by_position": FIRST_BY_POS,
        "built_from": min(built) if built else None,
        "seasons_built": built,
        "rows_path": ".cache/seasonwt/rows_<Y>.json.gz (pack format + gsis + own-model fields; no Sleeper field)",
        "sources": {k: {"file": v[0], "first_season": v[1], "last_404": v[2], "checked": v[3]} for k, v in SOURCES.items()},
        "inputs": [{"group": g, "positions": pos, "fields": f, "sources": src, "first_buildable": first,
                    "point_in_time_before_2020": pit, "when_missing": miss, "fallback_vs_2020_plus": same}
                   for g, pos, f, src, first, pit, miss, same in INPUTS],
        "not_base_inputs": NOT_INPUTS,
        "blend_columns": blend_columns(),
        "checks": {"parity": prev.get("checks", {}).get("parity"), "leakage": _read("leak.json"),
                   "per_season": prof},
        "cost": cost,
        "universe": prev.get("universe"),
        "report_md": prev.get("report_md", ""),
    }
    extra = Path(__file__).with_name("inventory_notes.json")   # hand-written parts (parity reading, universe, report_md)
    if extra.exists():
        e = json.loads(extra.read_text())
        out["checks"]["parity"] = e.get("parity", out["checks"]["parity"])
        out["universe"] = e.get("universe", out["universe"])
        out["cost"] = {**out["cost"], **e.get("cost", {})}
        out["report_md"] = e.get("report_md", out["report_md"])
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(OUT, "F", FIRST_SEASON, "built", built)


if __name__ == "__main__":
    main()
