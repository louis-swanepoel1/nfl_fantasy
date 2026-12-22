"""Stage 7 of reports/constants_inventory.md: the decision bars.

waivers.MIN_GAIN 0.5, waivers.FA_EDGE 0.5, model.SLOT_SWITCH_MIN 0.5, model.KDEF_KEEP 0.5,
model.SWAP_MAX_COST 1.0, future.CLOSE / suggestions.CLOSE 0.9. Research only (numpy; never imported at runtime).

    python scripts/dev/stage7/bars.py register            # before any score
    python scripts/dev/stage7/bars.py score <scratch>     # curves, bars, nested picks -> <scratch>/stage7.json

Reads (no model is refitted): Stage 6's frames (<scratchpad>/stage6/cuts_{RB,WR,TE}.npz: this week's served
Blend number and the points scored, rolling origin 2021-26) and Stage 5's K/DEF rows
(<scratchpad>/stage5/kdef_rows.json: the Base model's walk-forward K and DEF numbers).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "stage7_decision_bars.jsonl"
SEASONS = list(range(2021, 2027))
LEAGUE_SEASONS = [2023, 2024, 2025, 2026]
LAST_2026 = 15
BARS = [round(0.25 * i, 2) for i in range(0, 13)]           # 0 to 3 points
TODAY = {"MIN_GAIN": 0.5, "FA_EDGE": 0.5, "SLOT_SWITCH_MIN": 0.5, "KDEF_KEEP": 0.5, "SWAP_MAX_COST": 1.0, "CLOSE": 0.9}
DOLLARS_PER_POINT = 250 / 16.25 / 6.0                      # Stage 5's scale: $2.56 a point
SKILL_SLOTS = ("RB", "WR", "WR", "TE", "FLEX", "FLEX")     # the league's skill spots (QB left out: no walk-forward QB frame)

COMMON = ("Data: this league's team-weeks 2023-26, each team's roster from the week before's matchup (as Stage 5); "
          "numbers = this week's served Blend number at RB/WR/TE (Stage 6's frame, rolling origin) and the Base "
          "model's walk-forward K/DEF numbers (Stage 5's rows); realised = points scored; a player with no graded "
          "row that week is left out. The lineup is the six skill spots (RB, WR, WR, TE, FLEX, FLEX) picked on our "
          "numbers. SEs: bootstrap over season-weeks. Bar grid 0 to 3 by 0.25. Nested: each season scored at the "
          "bar the other seasons chose (leave one season out; walk-forward picks beside it); 2026 confirms. A new "
          "value needs the nested choice to beat today's by over 2 SE pooled, in 3 of 4 league seasons, not worse "
          "on 2026; else today's is 'confirmed' (inside 1 SE of the best), 'level' or 'not derivable'. Any new "
          "value goes to the owner and is wired off.")


def register():
    r = protocol.Registry(REG)
    r.register("min_gain", "pickup_bar", primary=True, spec=(
        "waivers.MIN_GAIN. For each team-week and each free RB/WR/TE (on no roster), projected gain = my best "
        "skill lineup's total with him - without, on our numbers; realised = the same two lineups (each picked on "
        "our numbers) on points scored. Curve: mean realised by projected-gain bin (0-0.25, 0.25-0.5, 0.5-0.75, "
        "0.75-1, 1-1.5, 1.5-2, 2-3, 3+) for the best free candidate of each team-week, and by his position. "
        "Policy at bar b: make the best candidate's move when gain >= b; net = realised - cost, cost read three "
        "ways, all reported: 0, a $1 claim (0.39 points) [primary], a $1 claim plus a bench drop priced at the "
        "realised lineup points the dropped (worst projected bench) player would have added over the next 3 "
        "weeks. The bar = the grid value with the most net points a team-week. Beside it, 'held 4 weeks': the "
        "same roster frozen, the lineup re-picked on each week's own numbers for this week and the next 3, mean "
        "realised gain a week against this week's projected gain (the rule counts points a week over the weeks "
        "he plays; the served rest-of-season number cannot be replayed). " + COMMON))
    r.register("fa_edge", "free_vs_claim", primary=True, spec=(
        "waivers.FA_EDGE. K and DEF team-weeks where the best free candidate clears STREAM_GAIN 1.5 over the "
        "incumbent: the best projected free K/DEF stands for the claim, the second best for the free add; d = "
        "their projected gap. Policy at edge e: take the second when d <= e (certain, no FAAB), else claim the "
        "best, which lands with chance p (Stage 5: DEF 0.56 at the main run, K 0.85; also read at p = 1) and "
        "costs the median claim (DEF 0.78, K 0.39 points); a lost claim leaves the incumbent. Net points a "
        "team-week by e on the grid; the timing of who is free on game day is not replayable, so this can "
        "confirm or report 'not derivable', and a new value needs both p readings to agree. " + COMMON))
    r.register("kdef_keep", "two_kdef", primary=True, spec=(
        "model.KDEF_KEEP. Team-weeks where a roster holds two graded K (or two DEF): the one Sleeper started "
        "that week against the other; m = other - starter on our numbers; realised likewise. Policy at bar b: "
        "bench the starter when m >= b (no cost: a lineup change is free). Curve and nested bar as above. "
        "Beside it (diagnostic), every same-week pair of the 12 most-rostered-by-points K (DEF) 2021-26: mean "
        "realised gap by projected gap bin. Under 150 league pairs: 'not derivable', the diagnostic reported. "
        + COMMON))
    r.register("slot_switch", "lineup_reshape", primary=True, spec=(
        "model.SLOT_SWITCH_MIN. The in-doubt starters, chances and auto-sub pairs that make a reshape are not "
        "in the replay, so the registered stand-in is the general one: every bench-for-starter switch my roster "
        "offers a week (bench skill player for the weakest starter he may replace), g = projected lineup gain "
        "(negative when the starter is ahead), realised likewise. Curve: mean realised by g bin from -2 to +2; "
        "what a bar of b gives up or saves against 0 (points a team-week). A switch is free, so the points "
        "bar is where the curve crosses 0; the constant also buys a stable lineup, which no outcome prices. "
        "Verdict limited to 'confirmed harmless' (the bar's cost inside 1 SE of 0), 'costs points' or 'not "
        "derivable'. " + COMMON))
    r.register("swap_cost", "late_swap", primary=True, spec=(
        "model.SWAP_MAX_COST. Not replayable (kickoff order, the day's listings and Sleeper's lineups before "
        "kickoff are not in the cache). Derived from measured parts instead: holding a later spot for a "
        "questionable starter pays when cost_projected x slope <= (1 - p) x B, where slope = realised points a "
        "projected point of lineup gain (the slot_switch curve's line), B = points scored by the best bench "
        "player who fits a skill spot (league team-weeks), 1 - p = the measured miss rate of a Questionable "
        "starter (reports/q_backup.md). The break-even cost with its range from the three SEs; 1.0 is "
        "'consistent' if inside it. Cannot adopt."))
    r.register("close", "close_ratio", primary=True, spec=(
        "future.CLOSE / suggestions.CLOSE (a display flag). Bench-v-starter pairs: each bench skill player "
        "against the weakest starter he may replace, league team-weeks 2023-26, ratio = bench number / "
        "starter number; pick-right = the starter outscored him (ties half; pairwise.hit). By ratio bin (0.5 to "
        "1.0 by 0.05): pick-right with SEs. The derived ratio = the lowest bin edge from which pick-right, "
        "pooled over all pairs at or above it, is 55% or less (a call that close is 'genuinely close'). Beside "
        "it, all same-position pairs 2021-26 among each week's top 36 RB / 48 WR / 18 TE by our number. Nested "
        "by season as above; a new value needs the derived edge to differ from 0.9 by 0.05+ in 3 of 4 seasons."))
    r.register("min_gain", "by_position", primary=False, spec="The pickup curve at RB, WR, TE, K and DEF each.")
    r.register("min_gain", "all_candidates", primary=False, spec="Every free candidate with a gain, not only the best.")
    r.register("fa_edge", "def_stream_bar", primary=False, spec=(
        "Stage 5's logged DEF stream bar: 0.5 against 1.5 on the top-12 sample (+0.22 +/- 0.14); read here on "
        "the pickup curve at DEF and in the league sample; diagnostic, STREAM_GAIN is not re-opened."))
    print("registered", REG)


if __name__ == "__main__":
    if sys.argv[1] == "register":
        register()
    else:
        import bars_score  # noqa: E402  (same folder)
        getattr(bars_score, sys.argv[1])(Path(sys.argv[2]))
