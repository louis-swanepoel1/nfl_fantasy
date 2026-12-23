"""The add bar (waivers.MIN_GAIN 0.5; owner, 23 Dec 2026: "I believe it should be 1 point or more"): what is
registered before any score. Research only (numpy; never imported at runtime).

    python scripts/dev/addbar/register.py                                    # before any score
    python scripts/dev/addbar/score.py --cache <.cache> --pad <scratchpad> --out <scratch>   # then record

Reads (nothing refitted): Stage 6's frames (<pad>/stage6/cuts_{RB,WR,TE}.npz: this week's served Blend number and
the points scored, rolling origin), Stage 10's seats (<pad>/stage10/seats.json: this league's claims and the
replayed ladder), the league's cached history.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "add_bar.jsonl"
BARS = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
TODAY = 0.5

COMMON = (
    "Data: this league 2023-26 (2026 to Week 15), RB/WR/TE only (no walk-forward QB frame; K/DEF have their own "
    "1.5 bar). Numbers: this week's served Blend number (Stage 6's frames, rolling origin); realised = points "
    "scored. A later week's number, seen from week w, is flat: his week-w number (no row this week: his last "
    "number in the 3 weeks before, at half when his team played this week, i.e. he sat), 0 in his team's bye "
    "(schedule). Lineup: the six skill spots (RB, WR, WR, TE, FLEX, FLEX) picked on our numbers. The drop: the "
    "rostered skill player whose loss costs my projected lineups least over the weeks left (Weeks 15-17 x 1.5), "
    "ties to the lower number, then id (DropCost's lineup-loss part; the 4th-best-free-agent floor and the "
    "keeper option are not replayed: the count of drops kept the next season is reported). A candidate: a "
    "player on no roster in the week before's matchups. His shown gain, the bar's quantity, is the rule's "
    "gain_wk: weighted projected lineup points with him in the drop's place less without, over the weighted "
    "weeks from the first week he'd start (waivers.py: pts_over_lineup / span). The plan's step is the row "
    "with the most weighted points over the lineup among rows at or over the bar (plan_top). The bid: the "
    "ladder (LADDER_TUNED on, so the empty-spot rung is the 75th), read as the mean tuned-ladder bid of the "
    "25 Stage 10 skill seats of the same class (empty spot / starts now / later) nearest in this week's "
    "projected gain, capped at FAAB left; every add is a claim (no free adds: an upper bound on FAAB, which "
    "favours a higher bar). A claim on a player a rival really claimed that week wins only above the winning "
    "bid paid (a tie loses); a lost claim changes nothing and costs nothing. Bars: 0.25, 0.5, 0.75, 1.0, 1.5, "
    "2.0; all differences are against 0.5, paired. Nested: each season scored at the bar the other seasons "
    "chose (leave one season out; walk-forward picks beside it); 2026 confirms. ")


def register():
    r = protocol.Registry(REG)
    r.register("add_bar", "season_replay", primary=True, spec=(
        "PRIMARY. Each of the 48 team-seasons is replayed once per bar: the roster of Week 1 (skill players), "
        "$250, then each week 2..last the plan's one skill step at that bar (claim, drop, FAAB paid), the "
        "lineup picked on that week's numbers, points scored summed. A free agent is anyone on no OTHER team's "
        "real roster the week before and not on mine. So the drop's lost future, the FAAB that later bids "
        "can't spend, the roster spot a marginal add takes from a better later one and a pickup that stops "
        "being useful are all inside the season's points; FAAB left at the end is worth 0 (beside it: at 0.39 "
        "points a dollar, Stage 10). Outcome: lineup points a team-season against the 0.5 bar; SE by bootstrap "
        "over team-seasons; by season. Verdict rule: a NEW value needs the nested choice to beat 0.5 by over 2 "
        "SE pooled, in 3 of 4 seasons, not worse on 2026 (then: wired off, to the owner). Otherwise 0.5 is "
        "'level' with every bar inside 1 SE of the best, and, as the brief states, a bar of 1.0 inside 1 SE of "
        "the best that shows fewer rows at a higher hit rate is reported to the owner as a reader's choice "
        "(fewer, better rows), wired off (waivers.MIN_GAIN_TUNED). A bar over 1 SE worse than 0.5 is not "
        "offered. " + COMMON))
    r.register("add_bar", "per_decision", primary=False, spec=(
        "Diagnostic with more power. Real rosters (the week before's matchup), every team-week with six spots "
        "filled. Every candidate with a shown gain > 0: realised = lineup points scored with him in the drop's "
        "place less without, roster frozen, lineup re-picked on each week's numbers, over this week, 2 weeks, "
        "4 weeks and the weeks left; cost = his bid x 0.39 points (Stage 10: 0.38-0.42; also at 0), lost claims "
        "0. By shown-gain band (0.25-0.5, 0.5-0.75, 0.75-1, 1-1.5, 1.5-2, 2+): rows, hit rate (realised gain > 0 "
        "over the weeks counted, ties half), mean net, FAAB. Per bar: rows shown a team-week (all candidates at "
        "or over the bar; the page lists them), share of team-weeks with a row, hit rate of rows shown, the "
        "plan step's net a team-week against 0.5 at 4 weeks [the diagnostic's headline] and weeks left, FAAB a "
        "team-season (x weeks), pick-right of the top row (his realised gain over 4 weeks > 0, ties half). "
        "SEs: bootstrap over season-weeks. " + COMMON))
    r.register("add_bar", "hold_rate", primary=False, spec=(
        "The chance a pickup stops being useful. Replay: the plan step's player is in my best lineup (frozen "
        "roster, that week's numbers) 1, 2 and 4 weeks on, by shown-gain band. League: of this league's won "
        "skill claims (Stage 10 seats, 'real'), still on the claimer's roster and started 1, 2 and 4 weeks "
        "on, by the replayed projected gain band."))
    r.register("add_bar", "by_type", primary=False, spec=(
        "per_decision split by row type: starts this week (projected in my lineup this week) against starts "
        "only in a later week (a bye or a flat-number edge later), and by position (RB, WR, TE): rows, hit "
        "rate, net at 4 weeks and weeks left per band; the best bar per type is read, never adopted alone."))
    r.register("add_bar", "dollar_sensitivity", primary=False, spec=(
        "per_decision's bar table with a dollar at 0, 0.2, 0.39 and 0.6 points; and the season replay with "
        "bids doubled (a team that pays up)."))
    print("registered", REG)


if __name__ == "__main__":
    register()
