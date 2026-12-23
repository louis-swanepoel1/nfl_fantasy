"""Play-chance recalibration (owner, 23 Dec 2026, option card: "Recalibrate the chance first"): what is registered
before any recalibration is scored. Research only.

    python scripts/dev/pcalib/reg.py                     # before any score
    python scripts/dev/pcalib/run.py <out folder> [--record]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "play_chance_calib.jsonl"

FRAME = ("Frame (scripts/dev/pcalib/frame.py = availability cuts' frame A): every RB/WR/TE matrix row 2021-26 with a "
         "Sleeper id; served chance p = the packed p_play (features.PlayProbability fitted on the seasons before, "
         "reason split included); y = played. IN SCOPE: rows with a final-report line that the table prices, "
         "0 < p < 1 and status not 'IR (off report)' (the return curve's rows). Out of scope and unchanged: p = 0 "
         "(ruled out), p = 1 (no line at all: the diagnosis shows 135 of 166 starter-level no-line sitters did not "
         "play within 3 weeks, a reserve-list move the packed history does not carry and Sleeper's live status "
         "does; not measurable point in time), QB (qb_avail), K. Level: active = he played one of his last two "
         "weeks; starter = active and top 24 RB / 36 WR / 12 TE that week on his points a game before it "
         "(`recent`); both point in time. Seen before registering: the diagnosis tables only (served against "
         "played by cell and level; scripts/dev/pcalib/diagnose.py); no recalibration was scored. Walk-forward: "
         "each (season, week) is served by a fit on the in-scope rows of every earlier (season, week), 300+ rows "
         "or the served chance is kept. Scores: Brier of the recalibrated chance minus Brier of p on in-scope "
         "rows (paired, clustered by team-game, 1,000 bootstrap draws), pooled 2021-26, each season, 2026, and "
         "targeted rows = starter-level in-scope rows; the calibration slope and intercept (logistic of y on "
         "logit chance) before and after; reliability by band and by starter-level vs the rest. Adoption: the "
         "chance of playing is adopted on calibration (Brier), CLAUDE.md's stated exception: Brier gain pooled "
         "over 2 SE, 2026 and targeted z >= -1, 4 of the scored seasons won or tied; AND not harmful on points: "
         "absolute error of chance x v against points scored (0 if he sat), v = `recent`, at RB/WR/TE on in-scope "
         "rows, pooled / 2026 / starter-level z >= -1. ")

IDEAS = {
    "play_calib": {
        "platt_level": (True,
            "PRIMARY. A logistic layer on the served chance: logit(q) = b0 + b1 * logit(clip(p, 0.01, 0.99)) + "
            "b2 * active + b3 * starter + b4 * unlisted (no game status, a practice line only). Unpenalised "
            "maximum likelihood (IRLS). Five numbers; serves q in place of p for the player's OWN chance only "
            "(p_play_roles, teammates' roles, unchanged)."),
        "platt_only": (False, "Diagnostic: the layer without the level terms (b2 = b3 = 0): what the level adds."),
        "cells_level": (False,
            "Diagnostic: no layer; each status-category x practice cell's realised rate on the frame's earlier "
            "rows, split starter / active / rest and shrunk to the frame cell with 20 pseudo-rows (the reason "
            "split's K), a cell under 20 rows keeps p."),
        "platt_level_snap": (False, "Diagnostic: the primary plus b5 * last-4 snap share (snap4, 0 if none)."),
        "platt_level_noline": (False,
            "Diagnostic, history only (not servable: see the frame): the primary, and no-line rows (p = 1) served "
            "the earlier rows' realised rate of their level (starter / active / rest)."),
    },
    "amendment": {
        "reserve_fix": (False,
            "AMENDMENT, registered after every score above was first recorded (23 Dec 2026; the auto-sub job, "
            "reports/autosub_any.md): the frame served players on a reserve list (no injury-report line) as 100%. "
            "frame.py reserve_fix now rules out (p = 0) a row whose nflverse weekly roster status that week is not "
            "ACT or INA, before anything is computed. Every script is rerun on the fixed frame and re-recorded "
            "(the later result line of each variant is the fixed one; the earlier line is the unfixed frame). "
            "Specs, the primary, the grids and the rules are unchanged. Expected to move: the no-line reference "
            "rates (r0 of IN_DOUBT_P), the no-line diagnostic, a few in-scope rows moved out of scope."),
    },
    "cuts_on_recalibrated": {
        "derive": (True,
            "PRIMARY. After the layer: status.IN_DOUBT_P, SLIGHT_MISS and SUB_SOUND_P re-derived on the "
            "recalibrated chance q with the registered objectives, references, grids (as extended) and readings "
            "of reports/registry/availability_cuts.jsonl (J, K and the absolute error of v x [q >= b]; pooled "
            "optimum, bootstrap interval, walk-forward picks, plateau centre), non-QB rows; rows the layer does "
            "not serve keep p. Reported: each derived value against today's and against the served-scale value."),
    },
    "sim_proj_leak": {
        "measure": (True,
            "PRIMARY (a measurement, no adoption). .cache/sim_proj.json = matrix.Models.predict walk-forward, "
            "which reads the row's `sleeper` (Sleeper's projection as stored after the game). Measure: mean proj "
            "by played / sat among Questionable rows; then each live parameter fitted on it (data/sim_params.json "
            "via sim_fit.py params: dnp curves, lineup_dnp_factor; data/range_params.json; sim.FA_COVER_SHARE) "
            "refitted with the leak removed where cheap (proj replaced by `recent` for rows that sat, and by a "
            "sleeper-free projection where one exists), reporting the size of each move. No live file changes."),
    },
}


def register():
    r = protocol.Registry(REG)
    for idea, vs in IDEAS.items():
        for variant, (primary, spec) in vs.items():
            if r.entry(idea, variant) is None:
                r.register(idea, variant, primary=primary, spec=(FRAME if idea != "sim_proj_leak" else "") + spec)
    return r


if __name__ == "__main__":
    register()
    print("registered", REG)
