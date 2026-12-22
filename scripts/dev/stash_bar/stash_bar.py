"""The stash-for-next-week bar (owner, 23 Dec 2026: "Let Fable derive it"). reports/research_stash_next_week.md.

Research only (numpy; never imported at runtime). No live number or advice changes.

    python scripts/dev/stash_bar/stash_bar.py register                 # before any score
    python scripts/dev/stash_bar/stash_bar.py score <scratch> <later>  # -> <scratch>/stash_bar.json

Reads (no model is refitted):
  <scratch>/../stage6/cuts_{RB,WR,TE}.npz  this week's served Blend number and points scored (Stage 6's frames)
  <later>/recs_{RB,WR,TE}.json             the rolling-origin later-weeks history (scripts/dev/bakeoff/review.py
                                           later_score): at each origin week w, our number for week w + h's game
                                           on the facts before week w's games
  Stage 7's league replay (scripts/dev/stage7/bars_score.py: rosters, lineup, bootstrap, bar_table)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "stage7"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "stash_next_week.jsonl"
BARS = [round(0.5 * i, 1) for i in range(0, 17)]             # 0 to 8 points
TODAY = 0.5                                                  # rule 8's bar (waivers.MIN_GAIN), the reference
GBINS = [(0, 0.5), (0.5, 1), (1, 1.5), (1.5, 2), (2, 3), (3, 4), (4, 6), (6, 99)]

COMMON = (
    "Data: this league's team-weeks 2023-26 (Stage 7's replay: each team's roster R from the week before's matchup; "
    "a free agent is on no roster then; the lineup is RB, WR, WR, TE, FLEX, FLEX picked on our numbers; QB, K, DEF "
    "left out). Decision week t, lead h in {1, 2}, target week t + h (<= 17; 2026 as far as the frames go). "
    "Number known at t for week t + h: the later-weeks rolling-origin history (review.py later_score), the shipped "
    "recipe's candidate + its median shift (RB E6+s, WR E4+s, TE E6+s), floored at 0: h = 1 next week's game, h = 2 "
    "(next + neutral) / 2. That history only keeps a player graded in one of weeks t+1..t+5 for the same team; one "
    "who played week t but has no record reads his week-t served number (a level stand-in); a ROSTERED player with "
    "no week-t row (bye or out at t) reads his week t + h served number if he has one (known a week late; "
    "incumbents only, stated); a free agent with no week-t row is not a candidate. A player whose team has no game "
    "in week t + h (no graded row for the team) is left out of that week's projected lineup: a bye is known at t. "
    "Stash candidate: a free RB/WR/TE whose entry does not raise my week-t lineup on week t's served numbers "
    "(g_t <= 0) and raises my projected week t + h lineup: g = V(R + c) - V(R) > 0 on the known-at-t numbers. "
    "Drop d: my lowest-projected skill player (week t + 1 number known at t) who is in neither my week-t lineup "
    "nor the projected target lineup of R + c; none with a number: no drop cost can be read (flagged). "
    "Realised: every week k from t to t + h, both rosters' lineups re-picked on week k's own served numbers "
    "(graded rows only, as Stage 7), points scored: net = sum_k [A_k(R - d + c) - A_k(R)] - claim, claim = $1 = "
    "0.39 points (Stage 7's scale). So a candidate who is not started or does not play adds 0, and the drop's lost "
    "lineup points over the weeks held are charged. SEs: bootstrap over season-weeks.")


def register():
    r = protocol.Registry(REG)
    r.register("stash_bar", "line_crossing", primary=True, spec=(
        "The bar by lead = the projected gain g at which E[net | g] crosses 0. Sample: EVERY stash candidate "
        "(all free agents meeting the definition), each lead on its own. Estimate: least-squares line net = a + "
        "b g over 0 < g <= 8 (g above 8 clipped to 8), crossing g* = -a / b, 68% and 95% intervals from 2000 "
        "bootstrap draws over season-weeks; the bar is g* rounded UP to the next 0.5 (0.5 at least: rule 8's "
        "MIN_GAIN is the floor, a stash never has a lower bar than an add that starts now). Beside it the binned "
        "curve (0-0.5, 0.5-1, 1-1.5, 1.5-2, 2-3, 3-4, 4-6, 6+) with n, mean net, SE, hit rate. If b's interval "
        "includes 0 or g* is outside the grid, the bar is 'not derivable from the line' and the binned curve and "
        "the policy table decide: the smallest bin edge from which every bin's mean net is >= 0. Held out: the "
        "crossing refitted leaving each season out and that season scored at the others' bar (policy on the best "
        "candidate a team-week: net points a team-week against never stashing); per-season crossings; 2026 "
        "confirms (its net at the others' bar not below -1 SE). " + COMMON))
    r.register("stash_bar", "policy_best", primary=False, spec=(
        "Policy 'stash the team-week's best candidate (highest g) when g >= bar', bar grid 0 to 8 by 0.5, net "
        "points a team-week against the 0.5 bar and against never stashing; best bar pooled, per season, "
        "leave-one-season-out nested and walk-forward (Stage 7's bar_table)."))
    r.register("stash_bar", "by_reason", primary=False, spec=(
        "The curve and crossing by reason, read at t: 'bye' = one of my week-t starters (lineup on week t's "
        "numbers) has no game in week t + h; 'returning out' cannot be read (no statuses in the replay), so the "
        "second class is 'beats a starter' = no week-t starter of mine on bye that week (his number for that game, "
        "matchup or role, is simply higher). A certain absence is not separable here; said in the report."))
    r.register("stash_bar", "claim_lost_when_contested", primary=False, spec=(
        "The chance another team takes him: 'taken' = on another team's roster in week t's matchup (claimed in "
        "week t), by g bin. Net re-read with a taken candidate counted as a lost claim (0 gain, 0 cost): the "
        "pessimistic end; the primary assumes my claim lands."))
    r.register("stash_bar", "vs_wait", primary=False, spec=(
        "What the week early buys, lead 1: 'wait' = claim him in week t + 1 instead, possible only if he is on no "
        "roster in week t's matchup, and made only if he then raises my week t + 1 lineup by 0.5+ on week t + 1's "
        "own served numbers (no drop cost in week t). Stash net - wait net by g bin, and the share still free."))
    r.register("stash_bar", "costs", primary=False, spec=(
        "Sensitivity: no cost; a $5 claim (1.95 points); the drop charged only (no claim)."))
    r.register("stash_bar", "volume_hit", primary=False, spec=(
        "At each bar: candidates a team-week (mean, share of team-weeks with 1+, with 3+), split by whether a "
        "free agent would start for me THIS week (g_t >= 0.5 exists: the owner's 'no player on waivers would "
        "start this week' case); hit rate = share of candidates whose target-week lineup with him outscored the "
        "one without (ties half; not started or not playing = no hit); share started; share who played."))
    r.register("stash_bar", "bye_this_week", primary=False, spec=(
        "Diagnostic, leaky: free agents with no week-t row whose team has no game in week t (on bye now), valued "
        "for week t + 1 on week t + 1's own served number (known a week late). Curve only."))
    print("registered", REG)


if __name__ == "__main__":
    if sys.argv[1] == "register":
        register()
    else:
        import stash_score  # noqa: E402  (same folder)
        stash_score.score(Path(sys.argv[2]), Path(sys.argv[3]))
