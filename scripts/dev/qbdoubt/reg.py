"""The QB in-doubt cut: what is registered before any score. Research only (follow-up to reports/play_calib_qb_k.md
section 6, "the QB hair-trigger"). A flag cut only: no chance of playing and no projection changes.

    python scripts/dev/qbdoubt/reg.py                      # before any score (appends to the registry)
    python scripts/dev/qbdoubt/run.py <out folder> [--record]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "qb_in_doubt_cut.jsonl"
IDEA = "qb_in_doubt_cut"
PRIMARY = "qb_nested"
GRID = [round(0.50 + 0.01 * i, 2) for i in range(50)]       # 0.50 .. 0.99
BAR = 0.05                                                  # the in-doubt rule's meaning: over 5% to miss

FRAME = ("Frame: scripts/dev/qbkcalib/frame.py rebuilt as it stands (every QB matrix row 2021-26 with a Sleeper id, "
         "2026 through the last week with results; p = the packed p_play, qb_avail's chance he takes a snap, fitted "
         "on earlier weeks, i.e. the QB's served chance as it stands, not recalibrated; a row whose weekly roster "
         "status is not ACT or INA, or with no roster row in a covered week, is ruled out; y = played; active = "
         "played one of his last two weeks; starter-level = active and top 12 QBs that week on points a game "
         "before it). SCORED ROWS: QB, unlisted (status category healthy), 0 < p < 1, status not 'IR (off "
         "report)', active. Only these rows can change flag with the cut: a listed QB is in doubt at any cut, a "
         "ruled-out one never, and a QB long off the field is out on a live board. Clusters: team-game (season, "
         "week, team); 1,000 bootstrap draws, seed 20261224. Seen before registering: reports/play_calib_qb_k.md "
         "(the served-against-played tables, the flag counts by season at 0.95, the recalibrated miss bands and "
         "the cliff at 10%); no cut other than 0.95 has been scored. ")

OBJECTIVE = ("Objective, per cut c (a QB with no listing is in doubt when p < c): J(c) = sum over scored rows flagged "
             "at c of (sat - 0.05), higher is better. 0.05 is not tuned: it is what the one in-doubt rule means "
             "('under 95% to play'), the bar RB/WR/TE flags are read on a calibrated chance; J is highest when the "
             "flagged rows are exactly those whose true chance to sit is over 5%, so the derived cut is where the "
             "QB served scale crosses a true 5% miss. The QB chance and every projection stay as served: MAE and "
             "start/sit pick-right change by exactly 0, which the run must show (same p and same expected points "
             "on every row under every variant), and they lead the report. ")

ADOPT = ("Adoption (protocol.verdict, sound path; sound reason: the flag should say a QB is over 5% to sit, and a "
         "healthy expected starter served 93-96% sits 1-2%): per-cluster J(variant) - J(control 0.95) on the "
         "walk-forward-served seasons 2022-26 (2021 has no earlier season and keeps 0.95, scoring 0), pooled z, "
         "2026 z and targeted z (starter-level rows) all >= -1, AND two decision legs not worse than the control: "
         "(1) auto-sub value: league team-weeks 2023-26 (scripts/dev/availcuts/run.py frame_b and subs_plan with "
         "QB rows added and the QB bar replaced by the variant; other positions as in that script; 2 subs a week), "
         "points won back per team-season, z vs control >= -1; where QB starters with a bench QB number under 30 "
         "team-seasons of events the leg is named thin and replaced by the counterfactual 'chance he sat x "
         "replacement QB points' = sum over flagged starter-level rows of sat x (the 13th QB's `recent` that "
         "week), reported beside flags raised per QB sit caught; (2) stability: on starter-level scored rows, the "
         "share whose flag differs from the same QB's previous scored week, and the season-to-season range of "
         "the share flagged (0.95 gave 140/178 ... 5/143); the variant's flip share must not exceed the "
         "control's. Every variant is reported; only the primary can adopt. If it adopts it is wired behind a "
         "named derived_r6 switch, OFF, changing only QB flags. ")

VARIANTS = {
    PRIMARY: (True,
        "PRIMARY. One QB-specific in-doubt cut on the served chance, nested walk-forward: season S (2022-26) is "
        "flagged at the cut that maximises J on the scored rows of all seasons before S, on the grid 0.50-0.99 "
        "step 0.01; a run of grid values with exactly the same J (the same rows flagged: a gap in the served "
        "chance) is one value, its midpoint (rounded down to the grid), and among distinct maxima the lowest. If "
        "the best run touches a grid edge the grid is extended by 0.05 at a time until it does not (0.99 is the "
        "top: 'flag every unlisted QB'). The value proposed for wiring is the pick on 2021-25 (the cut 2026 is "
        "scored at); also reported, as the protocol's other two readings: the pooled optimum 2021-26 with its "
        "bootstrap interval, and the plateau centre (median of grid values within 1 SE of the best). The "
        "slight-doubt cut is not a second constant here: status.SLIGHT_MISS stays 0.10 for a QB (play_calib_qb_k "
        "section 5), so a derived cut at or under 0.90 leaves no unlisted QB in slight doubt (every flagged one "
        "is 10%+ to miss on the served scale)."),
    "keep_095": (False, "CONTROL: today's 0.95 for QBs (scores exactly 0 on J; its flag counts, sit rates, auto-sub "
                        "value and flip share are the baseline)."),
    "mapped_calib": (False,
        "Diagnostic: the cut the RB/WR/TE/K rule implies if mapped through calibration. A QB is in doubt when his "
        "recalibrated chance q < 0.95, q from play_calib_qb_k's platt_level form (b0, logit p, active, starter, "
        "unlisted) fitted walk-forward on earlier (season, week) rows, 300+ rows else p; the flag only, p and "
        "points untouched. Also the two served-scale cuts this implies with the all-rows coefficients in "
        "data/play_calib_qbk.json (not_served.QB): starter-level and active-not-top-12."),
    "served_045": (False, "Diagnostic: the served-scale cut derived for RB/WR/TE/K before recalibration "
                          "(derived_r6 IN_DOUBT_P 0.45, reports/availability_cuts.md), applied to QBs."),
    "healthy_base": (False,
        "Diagnostic: the primary's pick rule with the bar 0.05 replaced by availcuts' base rate, here the sit rate "
        "of unlisted starter-level QBs who played their team's last game, measured on the training seasons."),
    "bar_sensitivity": (False, "Diagnostic: the primary's pick rule with the bar at 0.03 and at 0.10 (how far the "
                               "cut moves with the meaning of 'in doubt')."),
    "slight_read": (False,
        "Diagnostic (a reading, never switched here): among unlisted scored rows flagged at the primary's cut, "
        "the sit rate by served miss band (under 0.10, 0.10-0.30, 0.30+) against Questionable QBs, and the "
        "slight-miss value the availcuts rule would pick; a disagreement with 0.10 is reported for a follow-up."),
    "cells": (False,
        "Diagnostic (protocol section 2): the pooled optimum of J within cells, each named thin under 300 scored "
        "rows: starter-level / active not top 12; week bands 1-6, 7-12, 13-17; no practice line / full practice; "
        "with the interaction test (a cell's optimum against the pooled one, 2 SE of the difference). One pooled "
        "QB cut is kept unless a cell differs by more than 2 SE."),
}


def register():
    r = protocol.Registry(REG)
    for v, (primary, spec) in VARIANTS.items():
        if r.entry(IDEA, v) is None:
            r.register(IDEA, v, (FRAME + OBJECTIVE + ADOPT + spec) if primary else spec, primary=primary)
    return r


if __name__ == "__main__":
    reg = register()
    for e in reg.entries():
        print(e["idea"], e["variant"], "PRIMARY" if e["primary"] else "diagnostic", e["registered_at"], e["commit"])
