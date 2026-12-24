"""R1's flat 0.30 Base share in later weeks at RB/WR, as its own registered primary
(reports/later_weeks_r1_flat.md; offline research, numpy).

reports/later_weeks_base_cheap.md scored this rule as a diagnostic ("r1_flat_030", never adoptable from there) and it
did as well as the fitted shares or better. Here it is one registered idea with a decision rule fixed before the run.
Nothing is fitted: the share is blend_model.R1_DERIVED's (this week's row), read from this-week rows in
reports/redo_r1_blend_leans.md, not from the later-week rows scored here.

    python scripts/dev/r1flat/r1_flat.py register     # before any score (done by the project manager, committed)
    python scripts/dev/r1flat/r1_flat.py run          # reports/later_weeks_r1_flat.json, registry results (worker)

Frame and helpers: scripts/dev/basecheap/base_cheap.py (load, the control C and the Base's own later value B on both
bases). The inputs live in the basecheap worktree's .cache (read only): INPUT_CACHE below.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS)]
import protocol as P  # noqa: E402

REG = P.REGISTRY_DIR / "later_weeks_r1_flat.jsonl"
OUT = ROOT / "reports" / "later_weeks_r1_flat.json"
INPUT_CACHE = Path("/home/user/nfl_fantasy/.claude/worktrees/basecheap/.cache")     # read only, never written
IDEA = "later_r1_flat"
SHARE = {"RB": 0.30, "WR": 0.30, "TE": 0.0}        # blend_model.R1_DERIVED["lean"][pos]["base"]; TE has no entry
SOUND = ("own_model's next-week and neutral-game numbers are real, point-in-time numbers every build already holds; "
         "this week's served RB/WR number carries a flat 0.30 Base share (R1, switched on by the owner) and the later "
         "weeks carry none; the same share in later weeks is one rule for one quantity, with nothing fitted")

FRAME = (
    "Frame: the one of reports/later_weeks_base_cheap.md, unchanged (own_model FIELDS_VERSION 19; origins 2021-26 "
    "weeks 3..15; RB/WR/TE; graded weeks w0+2..w0+5 he played for the same team; 55,658 player-weeks, 20,228 "
    "player-origins; the Blend's point-in-time next week N and neutral game, recipe 'later'). CONTROL = today's "
    "served later week on each basis, C = 0.5 x Blend N + 0.5 x Blend neutral (N missing on his bye -> the Blend's "
    "level); it scores exactly 0. B = own_model's own later value on the same basis, 0.5 x own N + 0.5 x own neutral "
    "(own N missing -> own level). Candidate = (1 - b) x C + b x B. Median basis: the Blend's and own_model's served "
    "medians. Mean basis: their means. No extra model pass. ")
HONEST = (
    "NOT A FRESH SAMPLE, said before the run: this exact rule was scored on these exact rows on 24 Dec 2026 as the "
    "unregistered-for-adoption diagnostic later_base_cheap / r1_flat_030 (median weekly +0.32%, z 6.0; 2026 +0.05%, "
    "z 0.4; starters +0.18%, z 1.9; mean ROS sum +0.88%, z 7.0; 2026 +0.17%, z 0.6; starters +0.55%, z 2.5; "
    "pick-right +2.29 and +2.50 points), so the pooled result is known at registration. What keeps it honest: b = "
    "0.30 was derived on THIS-week rows (reports/redo_r1_blend_leans.md), not chosen on these later-week rows, and "
    "nothing here is tuned. The run must reproduce those pooled numbers to rounding; a mismatch is a bug: stop and "
    "report, do not adopt. New at this run: the fixed decision rule, the per-position and RB/WR-starter cells, the "
    "neighbour shares. The fresh evidence is the weeks graded after a switch-on (re-check after 4 graded weeks). ")
LEGS = (
    "MEDIAN LEG: loss = weekly MAE of weeks w0+2..w0+5 on the median values, clustered by target team-game. MEAN "
    "LEG: loss = ROS-sum MAE (one row per player-origin: the sum of his graded weeks' points against the sum of the "
    "mean-basis values), clustered by team-season. Each leg also reports its other loss. Pick-right: same-origin "
    "same-position pairs whose control values are within 10% (per-graded-week averages on the leg's basis). ")
RULE = (
    "PRIMARY: b = 0.30 at RB and WR, 0 at TE, on both bases, every season alike (no walk-forward needed: nothing is "
    "chosen on these rows). TE rows are unmoved and score exactly 0 (checked). DECISION RULE, fixed now. Each leg is "
    "judged by protocol.verdict on its own loss (by season, the sound path open), targeted rows = the moved starters "
    "(top 24 RB and top 24 WR by the Blend's level at the origin). A leg passes when the verdict adopts on any path "
    "AND all of these hold: (1) pick-right z >= -1; (2) its other loss pooled z >= -1; (3) at RB and at WR "
    "separately, on the leg's loss: pooled z >= -1, 2026 z >= -1, starters (top 24 at that position) z >= -1; (4) "
    "TE starters (top 12) are reported and must score exactly 0. THE PRIMARY PASSES when both legs pass. Wiring: "
    "both pass -> one switch, OFF, 0.30 at RB/WR on both bases; one leg passes -> the same one switch, OFF, on that "
    "basis only, and the report says the other basis keeps today's value; a position failing (3) on a leg gets no "
    "share on that basis; neither passes -> nothing is wired. No switch is turned on by this job. Reported besides, "
    "never deciding: by season, by horizon (h 2..5), non-starters, the size of the move for starters, ROS sums on "
    "both bases, and the caveat rows where the control fell back to the Blend's level on a bye (live, that level "
    "now carries R1's share; the frame's does not): count them and score the primary without them.")
SPECS = [
    (IDEA, "flat_030_rbwr", True, FRAME + HONEST + LEGS + RULE),
    (IDEA, "flat_020_rbwr", False, FRAME + LEGS + "Neighbour share: b = 0.20 at RB/WR, 0 at TE. Sensitivity only."),
    (IDEA, "flat_040_rbwr", False, FRAME + LEGS + "Neighbour share: b = 0.40 at RB/WR, 0 at TE. Sensitivity only."),
    (IDEA, "flat_030_all", False,
     FRAME + LEGS + "b = 0.30 at RB, WR and TE: does TE want the share in later weeks (R1 found TE its own cell at 0 "
     "this week). Also the primary against it, paired. Diagnostic; a TE share would be its own idea."),
    (IDEA, "vs_cheap_fitted", False,
     FRAME + LEGS + "The primary against later_base_cheap / cheap_b_by_position_nested (the fitted per-position "
     "shares, nested walk-forward), paired, + = the flat share is better. Known from the earlier run (median "
     "+0.05%, z 1.6; mean 0.00%); re-run for the record."),
]


def register():
    r = P.Registry(REG)
    for idea, var, prim, spec in SPECS:
        if r.entry(idea, var) is None:
            r.register(idea, var, spec, primary=prim)
    print(len(SPECS), "registered ->", REG, "| primary:", r.primary(IDEA))


def run():
    raise SystemExit("run(): written by the scoring worker (see the brief); the registration above is fixed")


if __name__ == "__main__":
    {"register": register, "run": run}[sys.argv[1]]()
