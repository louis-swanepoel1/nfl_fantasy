"""Round 2 redo of the K/DEF bars, the close-call ratio and the bid rungs (reports/derivation_protocol.md).

    python3 scripts/dev/r2/register.py        # before any score

Every value is read from data (nested walk-forward pick, pooled optimum with a bootstrap interval, plateau
centre); today's value is only the control. Research only (numpy; never imported at runtime).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "redo_r2_bars_rungs.jsonl"

COMMON = (
    "Protocol (reports/derivation_protocol.md). Readings, all reported: (1) the plateau centre = the median of the "
    "grid values within 1 SE (paired, clustered) of the best; (2) the pooled optimum (argmax; ties to the value "
    "nearest the plateau centre) with a bootstrap interval over clusters (2,000 draws, 16th-84th and 2.5th-97.5th "
    "percentiles of the resampled argmax); (3) nested walk-forward: each season after the first scored at the "
    "plateau centre of the seasons before it, the pick of the seasons before 2026 is the PROPOSED value. The derived "
    "value is the proposed one. Today's value is the control and scores exactly 0. Cells: a cell keeps its own value "
    "only if it holds the stated minimum (about 300 player- or team-weeks, 30 team-seasons) and its optimum differs "
    "from the pooled one by over 2 SE of the difference (joint bootstrap); else the pooled value, the cell named as "
    "thin or as not different. Adoption = sound path: z of derived against today's >= -1 pooled (all seasons, "
    "paired), on 2026 alone (out of sample: the proposed value never saw 2026) and on the targeted rows named in "
    "each spec. A passing value is wired OFF behind waivers.DERIVED_R2 / bid_value.DERIVED_R2. A grid edge is never "
    "the answer: the grid is extended until the curve falls or the edge is structural (said so).")


def register():
    r = protocol.Registry(REG)
    r.register("r2_stream", "stream_bar", primary=True, spec=(
        "waivers.STREAM_GAIN. Stage 5's replay (scripts/dev/stage5: Base K/DEF walk-forward numbers 2021-26; this "
        "league's team-weeks 2023-26, incumbent = the roster's K/DEF the week before, candidate = best projected "
        "free one). Policy: stream when edge >= bar. Net a team-week = p_land x (realised - price), price = the "
        "median winning K/DEF bid of the run type in points ($2.56 a point), p_land = 1 - contest rate x (1 - win "
        "rate when contested), both read from this league's claims; the drop is priced by DropCost live and is "
        "not part of this bar. Grid -1 to 4 by 0.125. Primary: K and DEF each, main-run cost. Cells: position; "
        "run type (main run v other runs: a cost cell on the same rows); week bands 1-6 / 7-12 / 13-17; the "
        "candidate claimed by 2+ teams that week in the league (contested) v not; beside it the 2021-26 top-12 "
        "sample and this league's won K/DEF claims (realised - the bid paid) by run type and contested. Targeted "
        "rows: team-weeks whose decision differs between derived and today's. " + COMMON))
    r.register("r2_pivot", "switch_bar_replay", primary=True, spec=(
        "waivers.PIVOT_GAIN. A point-in-time rest-of-season number on kdef_ros_live's method: the K/DEF's row "
        "this week (walk-forward Base number; on a bye his latest) carried to each later week by the K/DEF "
        "response to that game's line, R_v = pred_w + beta_pos x (x_v - x_w), x = the team's (K) or opponent's "
        "(DEF) implied total; week w reads its closing line, later weeks a line known then: predicted from team "
        "offence/defence ratings fitted on closing lines of games before week w (this season, shrunk to last "
        "season's). beta fitted on seasons before the one scored. Named approximation: the live board reads the "
        "book's look-ahead line; those were never cached. Policy replay, sequential: each team starts each season "
        "with its real K/DEF; each week it switches to the best free one (on no real roster the week before) when "
        "mean R edge over the weeks left >= bar; it then holds him. Objective = points scored by the slot over "
        "the season (a week the holder's team played and he did not = 0) - switches x price x p_land weighting "
        "(a lost claim retries next week; p_land averaged over 20 seeded draws). Unit: team-season (48 a "
        "position, 2023-26); bootstrap over team-seasons; per season reported. Grid -0.5 to 4 by 0.125. Cells: "
        "position; week band of the switch; contested-rate era (2023-24 v 2025-26). Checked on the top-12 "
        "sample 2021-26 (12 synthetic teams a season). Targeted rows: team-seasons whose switches differ. "
        "The 2026 wide ledger holds this-week rows only (no later weeks), so it cannot serve; the logging "
        "needed is named in the report. " + COMMON))
    r.register("r2_keep", "kdef_keep", primary=True, spec=(
        "model.KDEF_KEEP. Policy: bench Sleeper's starter for the other K/DEF when other - starter >= bar (free). "
        "Samples: league team-weeks with two graded K or DEF (Stage 7: 5 and 51, thin by the 300 rule) and every "
        "same-week pair of the 12 K (DEF) with most points a game to date, 2021-26, each pair in both "
        "orientations so the grid runs below 0 (-2 to 3 by 0.125). Net = realised (other - starter) when "
        "switched. Cells: K v DEF; league v top 12; week bands. Targeted rows: pairs with a gap between derived "
        "and today's. " + COMMON))
    r.register("r2_close", "close_ratio", primary=True, spec=(
        "future.CLOSE / suggestions.CLOSE and model._swap_plan's 0.85. Pick-right (pairwise.hit, ties half) of "
        "the higher number against the ratio lower / higher. Derived ratio = where pick-right AT that ratio is "
        "55% (the brief's line), from the one-parameter fit P = 1/(1+exp(-b x (1 - ratio))) (P = 50% at a ratio "
        "of 1 by symmetry), ratio* = 1 - logit(0.55)/b; bootstrap over season-weeks; nested = b fitted on the "
        "seasons before. Stage 7's cumulative rule (lowest edge from which calls at or above are right <= 55%) "
        "beside it. Populations: (L) the decision's own: this league's bench-v-weakest-starter calls 2023-26 "
        "(Stage 7's pairs); (G) all same-position pairs among the weekly top 36 RB / 48 WR / 18 TE 2021-26; (M) "
        "G re-weighted to L's mix of position and of the starter's number (bands of 2 points), to resolve which "
        "one the decision is. The decision population is L by construction (a flag on a bench player against "
        "the starter he could replace); M says whether G differs from L only by level. Cells: position of the "
        "bench player; week bands; starter's number under/over the median. Sound path for a display flag: the "
        "calls the new line adds or removes must be right 55% +- 2 SE on the right side (z >= -1): pooled, "
        "2026, and the changed calls (targeted). " + COMMON))
    r.register("r2_fa_edge", "free_vs_claim", primary=True, spec=(
        "waivers.FA_EDGE. Stage 7's rows (stream team-weeks: best free K/DEF clears the stream bar, the second "
        "best also does; d = their projected gap). Policy: take the free add when d <= e, else claim the best, "
        "which lands with chance p at the price. The landing chance is the cell: p read from this league's "
        "claims by position, run type (main v other) and era (2023-24, 2025-26), and the grid of p 0.14 (a "
        "contested claim) to 1.0. Derived e*(p) per cell on the grid 0 to 6 by 0.25 plus 'always free' (99) "
        "and 'never free' (-1, both structural ends); the registered functional form beside it: free add when "
        "g2 >= p x (g1 - price) (no constant at all), scored against today's 0.5. Targeted rows: team-weeks "
        "whose choice differs. K (46 stream team-weeks) is thin and borrows DEF. " + COMMON))
    r.register("r2_rungs", "ladder", primary=True, spec=(
        "bid_value.LADDER_Q, NO_RUSH, SOON_P, SOON_GAIN, MIN_START_GAIN. Stage 10's seats (rebuilt with market "
        "quantiles 0.05 to 0.99: scripts/dev/r2/seats_wide.py) and its ladder() with each rung an argument. "
        "Primary objective, realised: on the seats of the real winners (686 skill claims), surplus = [bid beats "
        "the best losing bid] x (what he then gave the winner in his dollars, Stage 10's real_dollars - bid). "
        "Beside it Stage 10's registered objective on all seats (projected worth - bid). A value is adopted "
        "only if it passes the sound path on the primary and its all-seat z is >= -1. Grids: LADDER_Q 0.05 to "
        "0.99; NO_RUSH 0.5 to 2.0 by 0.1 (the rule's own floor likely + 1 is structural); SOON_P 0.1 to 0.9 by "
        "0.1 x SOON_GAIN 0 to 3 by 0.25 (class 'starter soon' v 'bench' rebuilt from the seat's later weeks); "
        "MIN_START_GAIN 0 to 3 by 0.1 (a 'starter now' seat under the bar is re-classed from its later weeks). "
        "Cells: position class RB / WR-TE / QB; week bands; era 2023-24 v 2025-26. Clusters: season-weeks. "
        "Targeted rows: seats whose bid differs between derived and today's. " + COMMON))
    r.register("r2_gfi", "price_to_win", primary=True, spec=(
        "go_for_it.BID_Q / CHASE_Q. Stage 10's class claims (first week a free agent ranks a starter; 8+ "
        "strictly earlier class claims in his group). Price at quantile q of earlier winning bids wins when it "
        "beats the real winning bid. Reported per q on 0.1 to 0.99: win rate, mean price, FAAB on wins, cost of "
        "each extra win, realised surplus (what the claim gave its winner in dollars - price, when won). "
        "Derived: (a) X = the win rate at which the marginal cost of one more win equals what a win returned "
        "(mean realised dollars of a class claim), with its bootstrap interval over claims; (b) the cheapest "
        "rule that wins X: all-history quantile v the last 8 / 12 / 16 claims' quantile; (c) the quantiles that "
        "do what the names say (win 75% and 90% walk-forward). Cells: RB v WR/TE; era; (week band thin). "
        "Honest note registered: the owner's rule is 'a price to win', so (a) may sit below any price that "
        "wins often; both are reported and the choice is his. Targeted rows: 2025-26 claims. " + COMMON))
    print("registered", REG)


if __name__ == "__main__":
    register()
