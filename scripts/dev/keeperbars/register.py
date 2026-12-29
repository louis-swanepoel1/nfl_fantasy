"""Derivation series job 6: the keeper and stash values still CHOSEN (reports/derived_keeper.md).

Pre-registration only (standard library). Run once, before any score:

    python3 scripts/dev/keeperbars/register.py

One primary per value or coherent group; every other variant is a diagnostic (never adopted). The scoring
harnesses (scripts/dev/keeperbars/inputs.py, stash.py) open this registry and record() into it.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_keeper_bars_20261229.jsonl"

RULE = (
    "RULE FOR EVERY IDEA (reports/derivation_protocol.md): today's value is the control and scores exactly 0 on "
    "identical rows; the derived value is the nested walk-forward pick (each scored season at the value chosen on "
    "the seasons before it; the value all scored seasons pick is the one proposed for 2027), reported beside the "
    "pooled optimum with a bootstrap interval (2000 draws) and the plateau centre (median of grid values within 1 SE "
    "of the best); a grid edge is never the answer (extend, then refine at half the step). Adoption: sound path "
    "through protocol.verdict with protocol.season_check, seasons equal: pooled z >= -1, targeted-rows z >= -1, no "
    "season (2026 included) below z -2, or exactly one, adopted with a season-guard entry; two block. Reported: "
    "pooled first, every season, miss size (MAE) and pick-right on close pairs where both exist, expected realised "
    "gain (protocol.REALISED). A cell under 300 player-seasons or 30 team-seasons borrows the pooled value and is "
    "named thin. No arm here refits trees or boosted models (linear fits and replays are deterministic): seeds 1; "
    "an arm that turns out to refit trees must be re-registered as a new diagnostic with 3 seeds. Live switches as "
    "on origin/main (keepers.DERIVED_R3, DERIVED_KPROJ, DERIVED_CARRY on, POSSIBLE_P 0.35, KEEPER_L6_POS off). ")

PROSPECT = (
    "Prospect harness: keepers_fit.fit_prospect refitted on target seasons <= t-1 only, scored on held-out target "
    "season t (first- and second-year players, next-season points, Weeks 1-14 where 2026 is the outcome), t = "
    "2023-26; nested seasons scored 2024, 2025, 2026 (2023 picks for 2024, and so on), 2023 reported leave-one-out "
    "as a diagnostic. Identical held-out rows for every grid value. Miss size = MAE of next-season points and of "
    "points above replacement; pick-right = share of same-position held-out pairs within 10% on the control "
    "projection that the projection orders right, and the share of keep/don't-keep calls right at rounds 7 and 10 "
    "(sign of projection - replacement - pick value vs the realised sign). Paired SEs clustered by player. ")

STASH = (
    "Stash replay (reuse scripts/dev/stage8/keeper_cut_score.py and scripts/dev/cutrecheck/cut_score.py; point in "
    "time): league origins s = 2023-25 (keeper outcomes 2024-26), decision weeks 5, 8, 11, 14, all 12 teams. mine = "
    "the roster's keeper rows before week W; free agents = QB/RB/WR/TE unrostered before W with a keeper row "
    "(keepers.keep_status on that season's draft and transactions; projections refitted on earlier target seasons "
    "only); drop = the bench row the live code would pass (waivers' stash drop as closely as the replay allows; the "
    "approximation is stated). Model side exactly keepers.stash_odds / stash_list. Realised side: S = max(points(s+1, "
    "Weeks 1-14) - repl(s+1), 0) - pick value; R_add = realised best two (max(S, 0)) of the roster less the drop "
    "plus him, minus the roster's realised best two (perfect-foresight August choice; the league's-own-keepers "
    "reading beside it as a lower bound). A taken stash costs a $1 claim = 0.39 points (Stage 5/7/8's scale). "
    "Nested: 2024 scored at the value 2023 picks, 2025 at the value 2023-24 pick, the value 2023-25 pick is "
    "proposed; 2023 leave-one-out as a diagnostic. SEs: paired bootstrap over team-seasons (36). ")


def register():
    r = protocol.Registry(REG)
    r.register("rookie_comp_pick", "nested_mae", primary=True, spec=RULE + PROSPECT + (
        "keepers.ROOKIE_COMP_PICK 100 (the latest pick that counts as drafted same-position competition, WR's `comp` "
        "input; read by keepers.rookie_competition and season_state). Grid 32, 48, 64, 80, 100 (control), 128, 160, "
        "200, 260. WR only (the only position whose model reads comp). Objective: nested held-out MAE of next-season "
        "points. Targeted rows: WRs whose comp differs from the control's at the chosen value."))
    r.register("rookie_comp_pick", "decay_grid", primary=False, spec=(
        "Diagnostic: the weight exp(-pick/64) beside it, decay 16, 32, 64, 128, flat, at the nested cutoff."))
    r.register("undrafted_pick", "nested_mae", primary=True, spec=RULE + PROSPECT + (
        "keepers.UNDRAFTED_PICK 260 (the NFL draft slot an undrafted player's log capital reads; NOT the league's "
        "undrafted round 7, keepers.FA_ROUND, which is the league's rule and is not derived). Grid 225, 240, 260 "
        "(control), 300, 350, 450, 600. WR and TE pooled, one value unless the positions' optima differ by over 2 SE. "
        "Objective: nested held-out MAE. Targeted rows: undrafted players."))
    r.register("undrafted_pick", "undrafted_flag", primary=False, spec=(
        "Diagnostic: capital at 260 plus a separate undrafted 0/1 input (a model change, not this constant)."))
    r.register("dyn_cap", "nested_mae_wr", primary=True, spec=RULE + PROSPECT + (
        "keepers.DYN_CAP (the dynasty rank's cap inside log rank, and the rank an unranked player reads). WR 140 is "
        "the only cell a live model reads (PROSPECT_EXTRA is WR only). Grid 60, 80, 100, 120, 140 (control), 170, "
        "200, 250, uncapped (unranked = deepest rank + 1). Objective: nested held-out MAE, WR. Targeted rows: WRs "
        "ranked beyond 60 or unranked. RB 100 and TE 50 feed no served number: recorded as unread, not derived."))
    r.register("dyn_cap", "rb_te_research_fit", primary=False, spec=(
        "Diagnostic: the same grid on an RB and a TE fit with the rank added (research only; no live reader)."))
    r.register("dyn_max_age", "nested_stale_vs_fill", primary=True, spec=RULE + PROSPECT + (
        "keepers.DYN_MAX_AGE 45 days (a dynasty page older than this reads the fill). The decision it makes: stale "
        "rank or training mean. For each held-out WR row, the rank from the latest archived scrape at least a days "
        "before the season's end, a in 7, 14, 30, 45 (control), 60, 90, 120, 180, 365, against the fill on the same "
        "rows (model fitted as live). Derived value = the largest age whose stale rank still beats the fill by MAE "
        "(nested: the crossing chosen on earlier target seasons scores the next); policy 'rank if age <= A else "
        "fill' scored against A = 45. Targeted rows: rows whose rank moved between the two scrapes."))
    r.register("relevant_ppg", "nested_fit_filter", primary=True, spec=RULE + (
        "keepers.RELEVANT_PPG {QB 10, RB 6, WR 6, TE 5, K 5, DEF 4}: the points-a-game bar a player-season needs to "
        "be a carryover training pair (keepers_fit, with 4+ games); every other read is listed in the report. "
        "Grid: 0, 0.5, 0.75, 1.0 (control), 1.25, 1.5, 2.0 x today's bar, per position QB/RB/WR/TE (a position keeps "
        "its own multiplier only if its optimum differs from the pooled one by over 2 SE). keepers_fit.fit_carryover "
        "on target seasons <= t-1 with the filter at the grid value, scored on a FIXED held-out set for t = 2022-26 "
        "(every QB/RB/WR/TE this league rostered at any time in season t-1, plus every player at or above today's "
        "bar): MAE of next-season points and of points above replacement; pick-right on same-position pairs within "
        "10% and on the keep call at the player's own league round. Nested seasons 2023-26. Targeted rows: league-"
        "rostered players under today's bar. K and DEF are never kept (keepers.NO_KEEP): their bars are recorded "
        "with what reads them, scored only if a served number reads them."))
    r.register("stash_list", "nested_net_points", primary=True, spec=RULE + STASH + (
        "keepers.STASH_MIN_ADD 0.5 and keepers.CONTENDER_P 0.25 together (which free agents the keeper-stash list "
        "shows: adds >= MIN_ADD and (p_in >= CONTENDER_P or keep round >= 7)). Grid MIN_ADD 0, 0.25, 0.5, 1, 1.5, 2, "
        "3, 4, 6 x CONTENDER_P 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50; control (0.5, 0.25). Objective "
        "('show a row iff it is worth taking'): sum over the rows shown (the live order, at most STASH_MAX 5) of "
        "(R_add - 0.39), mean of the four weeks, points a team-season. Pick-right: share of shown rows with R_add > "
        "0.39, and the share of free agents with R_add > 0.39 that were shown. Targeted rows: team-weeks whose shown "
        "set differs from the control's. Calibration of p_in (share realised in the best two, by bin) is reported."))
    r.register("stash_list", "league_keepers_bound", primary=False, spec=(
        "Diagnostic: the same grid with the realised side read from the league's own keepers (lower bound)."))
    r.register("stash_list", "contender_calibration_cut", primary=False, spec=(
        "Diagnostic: CONTENDER_P as the p_in at which a shown contender's realised R_add crosses 0.39 (cost ratio)."))
    r.register("stash_suggest", "nested_net_points", primary=True, spec=RULE + STASH + (
        "keepers.STASH_SUGGEST_ADD 3.0 (waivers.price_stashes: a contender adding this much is suggested, one a "
        "build at most). Grid 0.5, 1, 1.5, 2, 3 (control), 4, 5, 6, 8, 10, at the stash_list values the same nested "
        "step picked (at today's list values as a diagnostic line of the same result). Objective: the one suggested "
        "stash a team-week (the live order), net = R_add - 0.39 - the drop's realised cost to this season (the "
        "team's realised six skill spots, weeks W-17, with the dropped player less without him, floored at 0: "
        "Stage 8's lineup replay), mean of the four weeks, points a team-season; no suggestion scores 0. Pick-right: "
        "share of suggestions with net > 0. Targeted rows: team-weeks whose suggestion differs from the control's."))
    r.register("pick_market", "walk_forward_ratio_error", primary=True, spec=RULE + (
        "keepers.MARKET_MIN_TRADES 2 and keepers.MARKET_BOUNDS (0.75, 1.5) (keepers.pick_market: when the league's "
        "pick-only trades replace the chart's pick price, and how far). Data: every pick-only trade in this "
        "league's Sleeper history, in time order. For trade k the ratio pick_market would have used from trades 1.."
        "k-1 at grid MIN_TRADES 1, 2, 3, 4, 5, 6, 8 x lower 0.5, 0.6, 0.75, 0.9, 1.0 x upper 1.0, 1.25, 1.5, 2.0, "
        "3.0, unbounded, against trade k's own ratio: absolute error, control (2, 0.75, 1.5); the chart alone (1.0) "
        "beside it. REGISTERED FLOOR: with fewer than 30 pick-only trades the values are declared NOT DERIVABLE "
        "(protocol section 6); the count, the curve and the logging or form that would make them derivable (a "
        "shrinkage n/(n+k) in place of the two bars) are reported, and today's values stand, labelled so."))
    r.register("recorded", "not_rederived", primary=False, spec=(
        "Recorded, not scored: waivers.STASH_GAIN_1 3.0 / STASH_GAIN_2 6.0 (derived in reports/research_stash_next_"
        "week.md; owner 23 Dec 2026: 'Build with 3.0 / 6.0 (Recommended)'); keepers.FA_ROUND 7, MINUS 1, "
        "MAX_CONSECUTIVE 2 (the league's keeper rule: OWNER/LEAGUE); STASH_MAX, GAMBLE_MAX and other list lengths "
        "(owner 27 Dec 2026: 'Display gates: Keep as shown (Recommended)'); POSSIBLE_P 0.35 (owner 23 Dec 2026)."))
    print(protocol.registry_table(REG))


if __name__ == "__main__":
    register()
