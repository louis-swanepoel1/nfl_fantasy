"""Plays-hurt discount (owner, 23 Dec 2026, option card: "Add plays-hurt discount, then both"): what is registered
before any discount is scored. Research only.

    python scripts/dev/playshurt/reg.py                              # before any score
    python scripts/dev/playshurt/run.py <out folder> [--record]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "plays_hurt.jsonl"

FRAME = ("Frame (scripts/dev/playshurt/frame.py on scripts/dev/pcalib's frame_q.json: RB/WR/TE matrix rows 2021-26, "
         "reserve-list rows ruled out, p the served chance, q the registered recalibration platt_level walk-forward). "
         "IN SCOPE: 0 < p < 1, status not 'IR (off report)'. LISTED = a game status (Questionable or Doubtful). "
         "Number if he plays, vs: the Blend's rank-free this-week walk-forward series (WR E4, RB E3, TE E6; the "
         "listing terms of blend_model.DERIVED_X are inside its median-regression member) + the walk-forward median "
         "shift (300+ earlier rows); a row that sat (no Blend number) reads b x his points a game before the week, "
         "b the median of vs / that on in-scope rows that played, same position, earlier seasons. No lean, lift or "
         "rank member: a stand-in for the served number. The hurt family (left-over Out, no ruling) is live-only "
         "and not in the packed history: not measured, not served a discount. SEEN BEFORE REGISTERING (effect.py, "
         "in-sample, rows that played): listed rows scored above vs 48.1% (starter-level 46.0%, no-line starters "
         "51.8%); the best factor by line: Questionable DNP -17% (n 151), limited -6% (n 802), full +3% (n 214); by "
         "body part ankle -18% (n 181), every other part under 130-240 rows and within noise; by position RB -4%, "
         "WR -4%, TE -15% (n 231). No walk-forward discount and no points leg was scored. "
         "SCORES: absolute error of chance x value against points scored (0 if he sat) on in-scope rows, four "
         "arms: today (p x vs), recalibration alone (q x vs), discount alone (p x vs(1-d)), the PAIR (q x vs(1-d)); "
         "gain = today's error minus the arm's, paired, bootstrap over team-games (1,000 draws); legs pooled, each "
         "season, 2026, listed rows, starter-level rows, listed starter-level rows, each position. Also the "
         "discount's own leg: |vs(1-d) - scored| against |vs - scored| on listed rows that played. ADOPTION (the "
         "PAIR, sound-and-not-harmful path): pooled, 2026, listed-rows and starter-level z all >= -1; the "
         "recalibration's Brier legs are its own (reports/play_chance_calib.md) and unchanged by a value term. ")

IDEAS = {
    "plays_hurt": {
        "line_cells": (True,
            "PRIMARY. A listed row's number if he plays is served x (1 - d[cell]), this week only; cells by the "
            "final practice line: FULL, LIMITED, DNP (a row with no practice line reads LIMITED; Doubtful rows "
            "read their line's cell). Walk-forward: for each (season, week), over the rows of every earlier "
            "(season, week) that played with a Blend number of 1+, all three positions pooled: c[X] = the "
            "number-weighted median of scored / vs on rows X (the factor minimising absolute error); "
            "raw[cell] = c[not listed: every played RB/WR/TE row with no game status, in scope or not] - c[cell]; "
            "pooled = the same over all listed rows; d[cell] = (n_cell x raw[cell] + 300 x pooled) / (n_cell + 300) "
            "(shrunk to pooled with 300 pseudo-rows, the brief's cell floor), clipped to [0, 0.30] (a discount, "
            "never a lift); 0 everywhere until 100 listed rows. Unlisted rows, ruled-out rows and later weeks: "
            "unchanged. One table for RB, WR and TE."),
        "pooled": (False, "Diagnostic: one d for every listed row (the pooled term alone)."),
        "line_level": (False, "Diagnostic: the primary's cells split starter-level / rest (K 300 to the cell's d)."),
        "by_pos": (False, "Diagnostic: the pooled d split by position (K 300 to pooled)."),
        "body": (False, "Diagnostic: cells by body-part group (returns.body_group; K 300 to pooled)."),
        "dnp_only": (False, "Diagnostic: the primary, served to the DNP cell only (FULL and LIMITED read 0)."),
    },
}


def register():
    r = protocol.Registry(REG)
    for idea, vs in IDEAS.items():
        for variant, (primary, spec) in vs.items():
            if r.entry(idea, variant) is None:
                r.register(idea, variant, primary=primary, spec=FRAME + spec)
    return r


if __name__ == "__main__":
    register()
    print("registered", REG)
