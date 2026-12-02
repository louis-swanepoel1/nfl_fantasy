# Monotone median calibration (code review OM-4), 2 Dec 2026

`scripts/research_offsets.py --full` (rows rebuilt from raw data), results in
`reports/research_offsets.json`. Live code: `own_model.CALIB_MODE` stays `"step"`.

## The question

own_model's median offset is one number per projection bin (`CALIB_EDGES` 3, 5, 7, 9, 12, 15, 20).
Where a bin's offset is lower than the bin below it by more than the bin's width, a player just above
the edge is published below a player just under it. Two modes make the offset non-decreasing in the
ridge value:

- **interp**: each bin's calibrated median at its centre, pooled where they fall (pool-adjacent-
  violators), joined by straight lines;
- **isotonic**: L1 isotonic regression of points on the ridge value (blocks of 30+ rows), joined by
  straight lines.

Protocol: rolling origin 2021-26, each week from a model fitted on earlier weeks only, identical
graded rows, paired SEs clustered by team-game, seasons pooled with equal weights. The no-change
control scores exactly 0, and `calib_mode="step"` reproduces the control row for row. K has no offsets
and is not affected. Targeted rows: a ridge value within 1 point of a bin edge.

## Reversals (pairs in the same week and position whose order the calibration flips)

Rolling origin 2021-26, QB layer off and backup-QB rows left out so only the calibration acts;
1,153,324 same-week pairs.

| | QB | RB | WR | TE | DEF | All | per 1,000 pairs | players in one | gap over 1 pt |
|---|---|---|---|---|---|---|---|---|---|
| step (live) | 302 | 1,753 | 3,644 | 1,233 | 532 | **7,464** | 6.5 | 4,775 | 313 |
| interp | 0 | 19 | 51 | 15 | 0 | **85** | 0.07 | 121 | 2 |
| isotonic | 0 | 23 | 87 | 31 | 0 | **141** | 0.12 | 177 | 7 |

(The few left under the monotone modes come from parts other than the offset; not traced further.)

## Scores (gain + = the mode beats step; % of MAE)

| Mode | Pos | Pooled | z | Seasons won/tied | 2026 (z) | Targeted z (n) | 2-SE | Sound path if reason accepted |
|---|---|---|---|---|---|---|---|---|
| interp | QB | +0.06% | 0.62 | 4/6 | +0.22% (0.84) | -0.75 (1,164) | no | yes |
| interp | RB | +0.09% | 1.49 | 6/6 | -0.04% (-0.24) | +1.50 (5,030) | no | yes |
| interp | WR | -0.00% | -0.05 | 6/6 | +0.01% (0.05) | -0.64 (8,791) | no | yes |
| interp | TE | +0.23% | 2.03 | 5/6 | +0.42% (0.82) | +2.11 (3,888) | no (under 0.5%) | yes |
| interp | DEF | +0.06% | 0.42 | 6/6 | +0.74% (2.75) | -0.05 (2,404) | no | yes |
| interp | all | +0.07% | 1.93 | 5/6 | +0.15% (1.38) | +0.70 (21,277) | (summary) | (summary) |
| isotonic | QB | -0.45% | -2.01 | 3/6 | -0.15% (-0.22) | -0.54 | no | no (pooled z -2.0) |
| isotonic | RB | -0.22% | -1.69 | 4/6 | -0.14% (-0.36) | -1.62 | no | no (pooled, targeted) |
| isotonic | WR | -0.19% | -2.07 | 4/6 | -0.16% (-0.59) | -1.67 | no | no (pooled, targeted) |
| isotonic | TE | +0.27% | 1.27 | 6/6 | +0.76% (1.15) | -0.01 | no | yes |
| isotonic | DEF | -0.02% | -0.10 | 4/6 | +1.00% (1.14) | -0.04 | no | yes |
| isotonic | all | -0.16% | -2.38 | 2/6 | +0.08% (0.41) | -1.93 | (summary) | (summary) |

Share of results under the published number (median target 0.50): step QB .510, RB .500, WR .503,
TE .508, DEF .502; interp the same within .004; isotonic pulls RB/WR/TE down to .479/.484/.426, a
biased median, which is why it loses on points.

Event subsets, interp (all positions): new team +0.50% (z 3.3; RB +1.1%, z 4.0), QB change +0.15%
(z 1.3), teammate out +0.06% (z 1.1), returners +0.03% (z 0.3). Isotonic: returners +0.95% (z 3.5),
teammate out -0.43% (z -3.3). The player-season view (top and bottom 10% of residuals, catch-up by
game) is in the JSON (`modes.*.views.player_season`); neither mode moves the over-performers' bias by game
by more than 0.3 points.

## Live replay (Week 13 of 2026, stdlib model on the live rows)

| | rows | mean change | largest change | reversals step -> mode (QB / RB / WR / TE / DEF) |
|---|---|---|---|---|
| interp | 486 | 0.10 pt | 1.56 (Bryce Young 14.7 -> 13.2) | 32->31 / 40->20 / 119->12 / 31->17 / 0->0 |
| isotonic | 486 | 0.39 pt | 3.46 (DJ Uiagalelei 9.6 -> 6.1) | 32->39 / 40->19 / 119->26 / 31->11 / 0->0 |

Interp's largest moves: three starting QBs near 15 raw fall about 1.4-1.6 (the step offset there was
-0.3, the line between the neighbouring bins is lower), Amon-Ra St. Brown rises 1.5 (his bin's -2.0
offset was a dip). The live QB reversals that remain are the QB layer and the backup share, not the
calibration.

## Verdict

**2-SE path: nothing passes at any position.** The only mode-position with a pooled z above 2 is
interp at TE (+0.23%, z 2.03, 5 of 6 seasons, 2026 +0.42%), and it fails the 0.5%-of-error bar.
Every other gain is within noise; isotonic is worse at QB, RB and WR. `CALIB_MODE` stays `"step"`.

**Sound path, if the owner accepts the reason** "the median must not fall as the projection rises (a
monotone calibration models how projection level maps to outcomes)":

- **interp would be adopted at QB, RB, WR, TE and DEF**: no pooled, 2026 or targeted z below -1 (the
  lowest is QB's targeted rows, -0.75), pooled +0.07% overall (z 1.9), reversals 7,464 -> 85. One
  setting for all positions is the simplest choice and none is harmed.
- isotonic would pass only at TE and DEF and is worse elsewhere; interp is level or better at both,
  so isotonic has no case.

Nothing is adopted in code. To adopt interp after the owner's yes: set `ACCEPTED =
PROPOSED_REASON` in `research_offsets.py`, run `--verdicts`, set `own_model.CALIB_MODE = "interp"`,
and add a CLAUDE.md line.

## Bug fixed in the verdicts

The WIP run had a reason the script wrote for itself (`SOUND`) passed to `own_model.adopt_verdict`,
so every harmless mode-position came out `adopt: true, path: "sound"` with `reasons: []` (the empty
list is the failures; the reason itself was not stored), and the checkpoint set `CALIB_MODE =
"interp"`. The sound path opens only on a reason the owner has accepted. Now `adopt` uses `ACCEPTED`
(None, so the 2-SE path only), `if_reason` records the proposed reason's verdict, `adopt_verdict`
treats a blank reason as none, and `research_offsets.py --verdicts` recomputed both from the stored
comparisons (the 2-SE reasons came out identical to the scored run). `CALIB_MODE` is back to `"step"`.
