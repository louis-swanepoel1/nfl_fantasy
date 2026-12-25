"""Mate-out gap: does the served WR/TE number (the Blend) miss part of a key teammate's absence? The
pre-registration, written by the project manager before any served number was joined to the key-share pack or
scored. Research only; standard library.

    python3 scripts/dev/mategap/reg.py        # appends to reports/registry/mate_gap.jsonl (once; a re-run raises)

Lead: reports/research_key_share.md round 2 (own_model's walk-forward number: surfaced WR/TE stand-ins beat it by
+1.96 a row against +1.14 with no teammate out, n 423, 2021-26). That was own_model, not the Blend.

Definitions (binding; where silent, scripts/dev/keyshare/reg2.py's docstring holds).
  pack      reports/research_key_share/rows_r2.json.gz, unchanged (absences, shares, seats, events as round 2).
  served    this week's Blend number per graded row, walk-forward, as scripts/dev/stage6/cuts.py builds it
            (frame POS MAT WF OUT, then its `ref` column = cuts.served at today's constants: the recipe's number +
            its walk-forward shift, the line and QB-change lean, triggered recency, the high-line lift). Store:
            basecheap/.cache/blend/wf and .cache/blend/mat. Joined to the pack on (season, week, gsis). A pack row
            without a served number is left out and counted.
  event     REC team-week (WR and TE together) with a known-out teammate, s (largest absent share) >= 0.20
            (spikes.KEY_SHARE's WR/TE bar today, blend_model.TRIG_KEY_TSH).
  no sign   REC team-weeks with s < 0.05 (round 2's baseline).
  seats     stand-in = round 2's eligible rows (present, played, not the team's top-1 by prior share, prior share
            under the nested starters' 75th-percentile cap: keyshare/score.py's r2 functions), EVERY eligible row;
            top-1 = the team's top-1 present by prior share (the promoted starter). The lead's own row set (the top
            3 eligible by own_model's number per event) is a replication diagnostic.
  since     games since the key man went out: for the event's largest-share absent teammate, 1 + the number of
            immediately preceding games of that team in the same season in which the pack lists him absent
            (known-out classes). Buckets 1st, 2nd, 3rd+. Counted within the season only.
  bias      mean(actual - served). Net bias of a cell = its bias minus the bias of no-sign rows of the same
            position and seat class in the same season (pooled: row-pooled 2021-26, each row less its season's
            baseline). SE: bootstrap of team-games (season, week, team), 1,000 resamples, seed 20261224, both sides
            resampled; z = net / SE. Also MAE on both sides, and own_model's number on the same rows.
  gate      cells = seat (stand-in, top-1) x position (WR, TE) x since (1st, 2nd, 3rd+): 12 cells. A cell opens
            Stage 2 when it has 40+ rows, pooled net bias > +0.3 points a row, pooled z >= 2, and no season with
            net-bias z < -2. Twelve looks at z 2 open by chance about one time in four: the gate only buys the
            test, the verdict below decides. No cell open: stop, "the Blend already prices it".
Stage 2 (only if gated).
  V         the vacated-usage number of a gated row: (prior share + extra) x T x ppt.
            prior share = the pack's prior_share (team's last four games). extra = the sum of the event's
            known-absent shares x his prior share / the summed prior shares of the group's present players.
            T = the projected team pass attempts own_model uses for that row's expected targets, point in time
            (the worker names the function or column and commits the frame before scoring); if that cannot be
            recovered per row, the team's mean pass attempts over its last four games, said in the report.
            ppt = his PPR receiving points a target, point in time (matrix p_rec_pts_per_tgt_s_shr; NaN ->
            p_rec_pts_per_tgt_c_shr; NaN -> the walk-forward position mean): catch rate x points a catch in one
            number, not multiplied again.
  lean      served' = max((1 - w) x served + w x V, 0) on the rows of every open cell, every other row untouched.
  nested    each season is served at the w of (0.1, 0.25, 0.5) with the lowest MAE on the open cells' rows of the
            earlier scored seasons; 2021 has none earlier and is served unchanged (a tie).
  judged    MAE against actual points on all served WR+TE rows (identical rows, paired, clustered by team-game,
            per season 2021-26, 2026 one season among them) and pick-right on close pairs (pairwise.hit_rate,
            groups = season, week, position; close 3.0; before against after, bootstrap of weeks). Verdict:
            protocol.verdict (protocol.season_check inside it), subset = the leaned rows, sound = "a key
            teammate's vacated targets are real usage the window has not seen yet", registry_entry = the primary.
            Control (w = 0) scores exactly 0. Passing: wired OFF only (scripts/derived_mategap.py, ON empty).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

PATH = P.REGISTRY_DIR / "mate_gap.jsonl"
MEASURE, LEAN = "mate_gap_measure", "mate_gap_lean"
DIAG = (
    (MEASURE, "cells_12", "Stage 1, no fitting: net bias, MAE, n, z of the 12 gate cells (seat x position x since), "
     "pooled and by season 2021-26; the gate as the docstring states it."),
    (MEASURE, "all_games", "Stage 1: the same per seat x position with every games-since bucket together, and WR+TE "
     "together."),
    (MEASURE, "lead_top3", "Stage 1: the lead's own rows (top 3 eligible by own_model's number per event) on the "
     "served number and on own_model's: does +1.96 against +1.14 come back, and what is it on the Blend."),
    (MEASURE, "trigger_fired", "Stage 1: share of event rows where the Blend's mate trigger acted (a_mate_key_out = 1 "
     "and a triggered-recency factor other than 1), by since bucket, and the net bias with and without it."),
    (MEASURE, "rb", "Stage 1: RB group (carries, s >= 0.40) on the RB served number, same cells; never a gate cell."),
    (LEAN, "w_0.1", "Stage 2 diagnostic: the lean at fixed w 0.1, every season."),
    (LEAN, "w_0.25", "Stage 2 diagnostic: the lean at fixed w 0.25, every season."),
    (LEAN, "w_0.5", "Stage 2 diagnostic: the lean at fixed w 0.5, every season."),
    (LEAN, "control", "Stage 2: w 0, must score exactly 0."),
)
PRIMARY = (LEAN, "nested_w", "Stage 2 PRIMARY (run only if the Stage 1 gate opens): served' = max((1 - w) x served + "
           "w x V, 0) on the rows of every open gate cell; V = (prior share + his proportional share of the absent "
           "shares) x projected team pass attempts x points a target; w nested walk-forward from (0.1, 0.25, 0.5) by "
           "MAE on the open cells' earlier seasons, 2021 unchanged. Judged on MAE over all served WR+TE rows and "
           "pick-right on close pairs; protocol.verdict with the leaned rows as the subset. Definitions: "
           "scripts/dev/mategap/reg.py docstring.")


def main():
    reg = P.Registry(PATH)
    reg.register(*PRIMARY, primary=True)
    for idea, variant, spec in DIAG:
        reg.register(idea, variant, spec, primary=False)
    print(P.registry_table(PATH))


if __name__ == "__main__":
    main()
