"""Stage 8 of reports/constants_inventory.md: the possible-keeper cut, keepers.POSSIBLE_P 0.25.

Research only (numpy; never imported at runtime).

    python scripts/dev/stage8/keeper_cut.py register            # before any score
    python scripts/dev/stage8/keeper_cut.py score <scratch>     # -> <scratch>/stage8.json

Reads the shared cache only (Sleeper stat lines 2020-26, this league's drafts, transactions and matchups
2023-26) and Stage 6's frames (<scratchpad>/stage6/cuts_{RB,WR,TE}.npz, this week's served Blend number and
the points scored). The keeper models are refitted offline with keepers_fit's own functions; nothing in
scripts/keepers.py's models changes.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "stage8_possible_keeper.jsonl"
GRID = [0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50]
TODAY = 0.25
ORIGINS = [2022, 2023, 2024, 2025]          # season the decision is made in; the keeper outcome is the next one
LEAGUE_ORIGINS = [2023, 2024, 2025]         # this league has keepers since 2024 (kept from the 2023 season on)
DECISION_WEEKS = [5, 8, 11, 14]             # the drop is weighed before this week (data through the week before)
CLAIM = 0.39                                # a $1 claim in points (Stage 5 and 7's scale)
MIN_GAIN = 0.5                              # waivers.MIN_GAIN: a stream move is made only at this projected gain

COMMON = (
    "Replay, point in time: for origin season s and decision week W (5, 8, 11, 14; data through W-1) each "
    "player's keeper projection is keepers.project on his points a game and games so far (carry_ppg), or for "
    "a first- or second-year RB/WR/TE keepers.prospect_project where the refit has his position; both fitted "
    "by keepers_fit.fit_carryover / fit_prospect on target seasons <= s-1 only (strict; s = 2022-25, so "
    "outcomes 2023-26). Replacement for the prediction = mean of the seasons before s (up to 3); the live "
    "pick curve on both sides (as reports/research_keeper_option.md). margin = proj - repl - pick value, "
    "p_worth = keepers.p_worth(margin, sd_proj). Realised surplus S = max(points(s+1, Weeks 1-14) - "
    "repl(s+1), 0) - pick value; 'worth keeping' = S > 0. Known leaks, stated in the report: the prospect "
    "model's opportunity share and team offence are the full season's, its dynasty rank is the season-end "
    "page, and its off-season inputs read the fill (as live in season). End of season (data through the "
    "last week) is reported beside the four weeks. ")

LEAGUE = (
    "League sample: this league's rosters before week W (the week before's matchup), origins 2023-25, QB/RB/"
    "WR/TE not among Sleeper's starters the week before (bench), keep round from keepers.keep_status on that "
    "season's draft and the transactions before week W (today's cost rule), keepable rows only. ")


def register():
    r = protocol.Registry(REG)
    r.register("possible_p", "cost_ratio_cut", primary=True, spec=(
        "keepers.POSSIBLE_P. Step 1, calibration: share worth keeping by p_worth bin (0-5, 5-10, 10-15, 15-20, "
        "20-25, 25-30, 30-40, 40-50, 50-60, 60-80, 80-100%), general sample (every QB/RB/WR/TE at or above "
        "keepers.RELEVANT_PPG on carry_ppg, priced at rounds 2-13) and league bench rows at their own round; "
        "calibrated = slope of worth on p_worth within 2 SE of 1 and no bin from 10% to 50% off by over 2 SE "
        "(SEs clustered by player-season). Step 2, the two costs, in points, 1 keeper point = 1 lineup point "
        "(waivers.DropCost adds them 1:1; 0.5, bid_value.FUTURE_DISCOUNT, beside it). C_keeper(p) = what "
        "holding a worth-keeping player pays: E[S | S > 0] in the general sample for p_worth 0.10-0.50, times "
        "m = the league share of that value that is marginal to the team's best two (league bench rows: best "
        "two realised max(S, 0) on the roster with him less without, over his own max(S, 0)). Two bounds for "
        "the August choice: perfect foresight (keep iff S > 0; upper) and the league's own keepers (value = "
        "S if anyone kept him in s+1's draft, else 0; lower). C_spot(W) = what his bench spot earns freed, "
        "weeks W to 17: my six skill spots (RB, WR, WR, TE, FLEX, FLEX, picked on our numbers, scored on "
        "points) with him replaced by the best free RB/WR/TE each week (a move only at a projected gain of "
        "0.5+, less a $1 claim, 0.39) less the same lineup with him ['stream', upper]; beside it 'hold': the "
        "one free agent chosen at W kept to Week 17 [lower]. Plain points, no playoff weight (an upper bound "
        "for a team out of it). Step 3: hold iff p x C_keeper > C_spot, so cut* = C_spot / C_keeper (the "
        "brief's C_spot / (C_spot + C_net) with C_net = C_keeper - C_spot), by decision week and pooled, "
        "interval by bootstrap over team-seasons (costs) and player-seasons (C_keeper), 2000 draws, for both "
        "bounds and both spot readings. Step 4, grid " + str(GRID) + ": policy 'hold a bench row iff "
        "p_worth >= c, else free the spot', net points a team-season against 0.25 on league bench rows "
        "(value held = his marginal keeper value, freed = C_spot), each origin scored at the cut the other "
        "origins chose (leave one out), walk-forward beside it (2023-24 picks, 2025 -> 2026 confirms). "
        "Verdict: 'confirmed' when 0.25 is inside the interval of cut* under both bounds or the grid is "
        "inside 1 SE of the best; 'new value' only when the nested choice beats 0.25 by over 2 SE, in every "
        "origin, both bounds agreeing on the side, and then wired OFF for the owner; under 100 league bench "
        "player-seasons with p_worth 0.10-0.50: the grid is 'not derivable' and the cost-ratio cut stands "
        "as the derivation with its interval. " + COMMON + LEAGUE))
    r.register("possible_p", "actual_drops", primary=False, spec=(
        "Diagnostic: every drop this league made in 2023-25 of a keepable QB/RB/WR/TE, his p_worth at the "
        "nearest decision week, S, and whether anyone kept him; count and keeper value lost at each cut."))
    r.register("possible_p", "redundancy", primary=False, spec=(
        "Diagnostic: the exclusion beside the option. DropCost already adds keeper_loss (the option), so the "
        "cut binds only where p >= cut and the option is under the spot's worth; share of league bench rows "
        "at p 0.25+ whose option (keepers.option_value) is under C_spot(W)."))
    r.register("possible_p", "end_of_season_calibration", primary=False, spec=(
        "Diagnostic: the same calibration at the season's end (data through the last week), origins 2022-25, "
        "against reports/research_keeper_option.md's table (which fitted through s, origins 2021-24)."))
    print("registered", REG)


if __name__ == "__main__":
    if sys.argv[1] == "register":
        register()
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import keeper_cut_score  # noqa: E402
        getattr(keeper_cut_score, sys.argv[1])(Path(sys.argv[2]))
