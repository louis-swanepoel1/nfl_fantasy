"""Derivation job 8, the small decision bars: what is registered before any score (project manager, 29 Dec 2026).
Research only; standard library; never imported at runtime.

    python3 scripts/dev/smallbars/register.py          # once, before any score (a second run refuses)

One idea per value or coherent group, one primary each. Workers add diagnostics with primary=False only. If a
primary cannot be computed as written, it is NOT edited: the worker records why (Registry.record with
{"verdict": "not computable", "why": ...}) and may register a new idea "<idea>_v2" before scoring it.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_small_bars_20261229.jsonl"

COMMON = (
    "COMMON RULE (every idea). Data: this league's history, the four seasons it has (2023-26, 48 team-seasons; "
    "the generic 2021-26 rolling-origin frames only where the decision needs no league roster), each week seen "
    "from data before it. Numbers: Stage 6's served walk-forward frames (cuts_{RB,WR,TE}.npz), Stage 5's K/DEF "
    "rows, Stage 10 / R2's claim seats; nothing is refitted (no tree or boosted arm: no seeds, deterministic). "
    "Today's value is the control and scores exactly 0; every difference is paired on identical team-weeks. "
    "Derived value, three readings (reports/derivation_protocol.md): the nested walk-forward pick (each season "
    "scored at the value the seasons before it chose; 2023 at the leave-one-season-out pick, said), the pooled "
    "optimum with a bootstrap interval over team-seasons, the plateau centre (median of grid values within 1 SE "
    "of the best). Grid: at least 7 points, extended past an edge until the curve falls; an edge is never the "
    "answer. Verdict: the nested pick replaces today's value only if it differs from today's and passes the "
    "sound path through protocol.verdict with protocol.season_check, seasons equal: pooled z >= -1 and the "
    "targeted rows' z >= -1 (targeted = the team-weeks where the two values decide differently); one season "
    "clearly worse (z < -2) adopts with a season-guard entry, two block. Reported pooled first, then every "
    "season (2026 one among them), the realised gain of the decision per team-season, the expected realised "
    "gain (protocol.REALISED), and the count of team-seasons with at least one such decision: under 30, the "
    "verdict is 'the data can't derive it' with the logging that would. Where a value changes which of two "
    "candidates ranks first, pick-right is scored for both arms on ONE pair set: pairs of candidates in the "
    "same team-week whose CONTROL numbers are within 10% of the larger (suggestions.CLOSE 0.9), fixed from "
    "the control before either arm is scored. Costs: FAAB at 0.39 points a dollar (waivers.FAAB_POINT), the "
    "drop's later lineup value, the roster spot. Nothing live changes: a value that derives differently is "
    "wired behind scripts/derived_bars.py, ON = False. ")


def register():
    r = protocol.Registry(REG)
    r.register("prune_week", "min_help_nested", primary=True, spec=(
        "PRIMARY (the project's lead). stakes.MIN_HELP 0.005, the chance-to-win bar of prune_plan: a "
        "this-week-only move is kept iff |week_help(gain)| >= h. Replay: every regular-season team-week "
        "(Weeks 2-14), the this-week-only moves the replay can form (K/DEF streams from Stage 5's rows at the "
        "live stream bar; skill adds whose later projected gain is under stakes.LATER_MIN in the add-bar "
        "world). week_help = projected gain x (win slope + median slope), normal approximation as "
        "stakes.week_help, the margin SD fitted on the seasons before. Realised value of a kept move, in win "
        "points: (matchup won with his scored gain) - (won without) + the same for the league median, less "
        "its cost (bid x 0.39 points + the drop's later realised lineup points) x that season's earlier-weeks "
        "mean win points per point. Grid h: 0, 0.001, 0.0025, 0.005 (today), 0.0075, 0.01, 0.015, 0.02, 0.03, "
        "0.05, extended if the best is an edge. Outcome: net win points a team-season against 0.005. "
        "Calibration beside it: realised flips per projected help, by decile (if the slope is off, say so: "
        "the bar then stands in for a miscalibrated slope). " + COMMON))
    r.register("prune_week", "decided_swing", primary=False, spec=(
        "Diagnostic. stakes.decided's 3-point swing: with h at today's and at the derived value, the swing s "
        "(grid 1 to 8 by 1) scored as a classifier of 'decided' weeks: share of weeks called decided in which "
        "the best available move's scored gain would have flipped the matchup or the median (false "
        "'decided'), and weeks not called decided where none could. Derived s reading: the 90th percentile of "
        "the best available this-week move's projected gain (walk-forward). No adoption from a diagnostic: "
        "reported to the owner beside the primary."))
    r.register("later_value", "later_min_nested", primary=True, spec=(
        "PRIMARY. stakes.LATER_MIN 0.5 (and LATER_ROS_MIN 0.05 as its per-weighted-week twin, moved in the "
        "same ratio): the later-week lineup points from which a move is more than 'this week only' and so "
        "survives prune_plan whatever this week's stakes. Replay: the add-bar per-decision frame; moves in "
        "team-weeks that prune_plan would call not needed at today's MIN_HELP. Kept iff projected later gain "
        ">= L. Realised = later-weeks lineup points scored with him in the drop's place less without (roster "
        "frozen, lineup re-picked weekly, Weeks 15-17 x 1.5) - bid x 0.39. Grid L: 0, 0.25, 0.5 (today), 0.75, "
        "1, 1.5, 2, 3. Outcome: net points a team-season against 0.5. " + COMMON))
    r.register("bid_class", "class_cuts_nested", primary=True, spec=(
        "PRIMARY, only if reports/constants_inventory.md does not already class them MEASURED/DERIVED/OWNER "
        "(else recorded 'skipped: derived in <report>'). bid_value.MIN_START_GAIN 0.3, SOON_P 0.5, SOON_GAIN "
        "1.0: the cuts that class a claim 'starts now' / 'starts soon' and so pick its ladder rung. Replay: "
        "R2's wide seats (this league's claims) re-classed at each cut, the rung's bid replayed against the "
        "real winning bids. One cut moves at a time, the others at today's; grids MIN_START_GAIN 0 to 1.5 by "
        "0.15+, SOON_P 0.2 to 0.8 by 0.1, SOON_GAIN 0 to 3 by 0.5. Outcome: net points a team-season (points "
        "gained by seats won - FAAB paid x 0.39) against today's. The primary reading is MIN_START_GAIN; the "
        "other two are reported the same way and adopt only with their own targeted z. " + COMMON))
    r.register("claim_shape", "neighbours_nested", primary=True, spec=(
        "PRIMARY. waivers.NEIGHBOURS 12: the nearest past claims a bid is read from. Walk-forward over this "
        "league's won claims in date order: each claim's winning bid predicted from the k nearest earlier "
        "ones exactly as waivers.py line 479's pool does. Grid k: 3, 5, 8, 12 (today), 16, 24, 36, 50, all. "
        "Outcome: the bid decision's realised result per team-season: seats won at the predicted rung and "
        "FAAB overpaid (x 0.39) against k = 12; absolute error of the predicted bid beside it. " + COMMON))
    r.register("claim_shape", "stream_chain_fallback", primary=False, spec=(
        "Diagnostic, reported per value with the same three readings; the owner decides. STREAM_CHAIN 3: the "
        "marginal realised gain of the k-th stacked K/DEF claim (k 1 to 6) on Stage 5's rows and the league's "
        "contested K/DEF claims, against one more dollar held back; derived = the last k whose marginal gain "
        "is above 0 by 1 SE. CONTEST_FALLBACK 0.25: the contest rate from which naming a second choice gains "
        "(grid 0 to 0.6 by 0.1): realised points of the fallback when the first claim lost, by rate cell."))
    r.register("stash_shape", "stash_min_playoff_nested", primary=True, spec=(
        "PRIMARY. waivers.STASH_MIN_PLAYOFF 0.3: an injured free agent is a stash only if this likely back "
        "by Week 15. Replay: every Out/IR free agent (RB/WR/TE) in a league team-week, his walk-forward "
        "chance back by Week 15 (returns curve fitted on earlier seasons). Stashed iff p >= P. Realised = "
        "his Weeks 15-17 lineup points over the lineup x 1.5 - the realised lineup points of the 4th-best "
        "free agent the spot could have held over the weeks waited. Grid P: 0.1 to 0.8 by 0.1. Outcome: net "
        "points a team-season against 0.3. Under 30 team-seasons with such a stash: not derivable. RISING "
        "1.15 and block_value.MIN_NET 0.5 are diagnostics of this idea only if the replay has week-varying "
        "later numbers (RISING) or R6's 389 drops (MIN_NET); else 'not derivable', with the logging. "
        + COMMON))
    r.register("trade_bars", "trade_count_gate", primary=True, spec=(
        "PRIMARY. trades.SELL_KEEP_MAX 0.5, MIN_CAL_TRADES 10, trade_tools.PLAYOFF_NOTE 3.0, KEEPER_NOTE 3.0 "
        "and any fairness bar of inventory row 30 still CHOSEN. Step 1, a count, before any score: league "
        "trades 2023-26 and the team-seasons that made one. Under 30 team-seasons: 'the data can't derive "
        "it' for every bar that needs a trade's outcome, with the logging of redo_r6_sweep.md section 9. "
        "MIN_CAL_TRADES alone is derivable from counts: the number of usable trades n at which the "
        "walk-forward implied_delta (trades.py line 811) predicts the next season's better than "
        "DEFAULT_DELTA 0.25 (grid n 3 to 30); derived = the smallest such n, or 'never' (then the fallback "
        "always). A note bar that only labels a row is display (owner, 27 Dec: 'Keep as shown') and is "
        "skipped, said. " + COMMON))
    r.register("sim_budget", "decision_flips", primary=True, seeds=3, spec=(
        "PRIMARY. waivers.IMPORTANCE_ROWS 20, QUICK_SIMS 50, QUICK_ROWS 60: compute budgets, judged on "
        "decision flips, not accuracy. Reference: every row given the full simulation (bid_value.N_SIMS). "
        "Units: all 12 boards x every week a saved or replayed build state allows (target 36+ team-weeks; "
        "fewer is 'thin', said). A flip: the plan's RB/WR/TE step (plan_top), a row among the 10 shown, a "
        "bid class or a bid differing by more than $1 from the reference. Noise floor: the same flips "
        "between 3 full-simulation seeds (seeds = 3). Grid: IMPORTANCE_ROWS 10, 15, 20, 30, 40, 60; QUICK_SIMS "
        "10, 25, 50, 100, 150; QUICK_ROWS 30, 60, 90, 120. Derived = the cheapest budget whose flip rate is "
        "within the noise floor + 1 SE (build seconds beside it); today's stands only if it is that budget. "
        "No season verdict (one season of states): reported as measured, wired off if different."))
    r.register("spikes_gates", "trend_gate_audit", primary=True, spec=(
        "PRIMARY. spikes.py gates not derived by job 5 (derived_keyrole.py, reports/research_key_role.md: "
        "SHARE_STEP, SNAP_STEP, TREND_MIN, KEY_SHARE, MATE_SHARE are skipped): the 3 x TREND_MIN row gate, "
        "score()'s trend bonus 0.05, and the RATE / DOUBT_RATE hit-rate tables as gates on what shows. "
        "Hit rate = beat his level, the table's own definition, walk-forward 2021-26 on the generic frames; "
        "the same player-weeks for both arms. For each sign: the hit rate against the no-sign base; a sign "
        "whose rate is not above the base by 2 SE pooled is a gate that fails. Trending-add gates need dated "
        "adds (ledger only, 2026): if under 30 team-seasons, 'needs logging'. List lengths are display. "
        + COMMON))
    print(protocol.registry_table(REG))


if __name__ == "__main__":
    register()
