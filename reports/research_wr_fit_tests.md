# Two WR fit tests: starters weighted in the fit, and the Base model without red-zone inputs (22 Dec 2026)

Owner, 21 Dec 2026: "Start both". Owner, 19 Dec 2026: "We want to be correct as frequently as possible" (so every
result is also read on pick-right: how often the higher number scored more).

Code: `scripts/dev/wrtests/` (`common.py` the registry, `l2w.py` and `base.py` the walks, `wscore.py` the scores),
`scripts/pairwise.py` (copied from `claude/accuracy-hunt`). Registry: `reports/registry/research_wr_fit_tests.jsonl`,
registered and committed (41ccd41) before any score. Switches, **both off**: `blend_model.STARTER_W_POS = ()`,
`own_model.WR_NO_RZ = False`. Tests: `tests/test_wr_fit_switches.py`, `tests/test_pairwise.py` (deploy gate).

## Verdict

| Test | Primary | Error (pooled, rolling origin 2021-26) | 2026 | Top 24 | Pick-right | Path | Switch |
|---|---|---|---|---|---|---|---|
| 1. Starters weighted 2x in WR's median-regression fit | `l2_w2`, served number | +0.01% (z 0.3), 5 of 6 seasons won or tied | +0.09% (z 1.4) | +0.03% (z 0.6); 2026 +0.20% (z 1.8) | top-24 pairs 58.56% -> 58.72% (z 1.6); top-36 pairs 59.26% -> 59.40% (z 2.2); top-36 close calls 55.20% -> 55.43% (z 2.2) | sound path, on a quick check | `blend_model.STARTER_W_POS = ()`, off |
| 2. Base WR model without `rz` and `gl` | `drop_rz_gl`, Base number | +0.05% (z 2.1), 6 of 6 | +0.04% (z 1.6) | +0.03% (z 0.5) | Base: top-36 pairs 58.89% -> 58.98% (z 1.4). Served: level (59.41% -> 59.40%) | small-win path on the Base number; served number level (-0.00%, z -0.3) | `own_model.WR_NO_RZ = False`, off |

- **Test 1 is a pick-right lead, not an error gain.** The error is level (expected realised gain +0.002%). We pick
  the right one of two starters about 0.15 points of a per cent more often (about 1 pair in 700), z about 2 on the
  top 36. The 1.5x diagnostic is the steadier form (pick-right z 2.9 to 3.0, error +0.01%, z 0.6); 3x is no better
  on error (-0.01%). The member on its own gets clearly worse (-0.28%, z -4.2: it gives up accuracy on the four in
  five rows that are not starters), and the gain exists only in the mix with the trees and the median shift. This
  score moved the served number by the member's change at its weight; it did not refit the shift, the level
  shift or the rank member's weight. **So it needs a full check (the walk-forward file rebuilt with the weights)
  before any switch-on.** It does not close the starters' gap: top 24 above our number 51.8% -> 51.6%.
- **Test 2 confirms the diagnostic** (+0.05%, z 2.1, every season won or tied) and passes the small-win path on
  the Base number, expected realised gain +0.007%. It is worth nothing on the served WR number, which the Base
  model reaches only through the leans (mean weight 0.15): -0.00% (z -0.3), pick-right level. It matters only
  where the Base model serves WR alone (a Blend fallback). Dropping `rz` alone or `gl` alone is each about half.
- **Starters weighted in the Base WR fit (secondary) fails:** Base number -0.08% (z -1.7), 2026 z -1.1, pick-right
  on all WR close calls 57.96% -> 57.79% (z -2.8); on the served number -0.02% (z -1.4). Not wired.

Recommendation: leave both off today. Test 1 goes to a full check at 1.5x and 2x (one training-store rebuild
each, nothing pushed); test 2 can ride along with the next WR store rebuild, since its served effect is nil.

## Registry (every variant, registered before its score)

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| wr_starter_weight | l2_w2 | primary | WR's median-regression member (L2) fitted with starters' rows weighted 2x on top of the ramp weights; a row is a starter when the Base model's walk-forward number (point-in-time: the champion series) ranks him in the top 24 WRs of his week; a row without that number weighs 1. Walked with 4-weekly refits (scripts/dev/wrfix/l2walk.py: Weeks 2, 6, 10, 14; the control the same way, so it scores 0), put on the served number at the member's weight. Scored on the served WR number (scripts/dev/mccgap/gap.py frame on the current walk-forward file), rolling origin 2021-26, identical rows, SEs clustered by team-game; targeted rows = the served number's top 24 of the week. Also reported: pick-right (scripts/pairwise.py) on every pair of the week's top 24, top 36 and the close calls (numbers within 3 points). Sound reason: the fit minimises error over every WR row, four in five of them bench or free-agent rows; lineup decisions are made on starters, whose rows score above our number (top 24: 51.9%, 2026 55.4%). | 2026-12-22T07:54:14 | l2_w2: served: +0.01% (z +0.3), 5/6, 2026 z +1.4, top 24 +0.03% (z +0.6), path sound |
| wr_starter_weight | l2_w1.5 | diagnostic | As l2_w2 at 1.5x. | 2026-12-22T07:54:14 | l2_w1.5: served: +0.01% (z +0.6), 5/6, 2026 z +1.3, top 24 +0.02% (z +0.8), path none |
| wr_starter_weight | l2_w3 | diagnostic | As l2_w2 at 3x. | 2026-12-22T07:54:14 | l2_w3: served: -0.01% (z -0.3), 4/6, 2026 z +1.1, top 24 +0.06% (z +0.7), path none |
| wr_starter_weight | base_w2 | diagnostic | Secondary: the Base WR fit (own_model_eval.walk, weekly refits, both gated models) with starters' rows weighted 2x, the top 24 by the unweighted Base walk's number (rows it has no number for weigh 1). Reported on the Base number and on the served number (served + lean weight x the Base number's change). | 2026-12-22T07:54:14 | base_w2: Base number: -0.08% (z -1.7), 3/6, 2026 z -1.1, top 24 -0.00% (z -0.0), path none |
| wr_starter_weight | base_w1.5 | diagnostic | As base_w2 at 1.5x. | 2026-12-22T07:54:14 | base_w1.5: Base number: -0.03% (z -0.9), 4/6, 2026 z -0.7, top 24 +0.02% (z +0.3), path none |
| wr_starter_weight | base_w3 | diagnostic | As base_w2 at 3x. | 2026-12-22T07:54:14 | base_w3: Base number: -0.24% (z -3.1), 2/6, 2026 z -1.6, top 24 -0.09% (z -0.5), path none |
| wr_starter_weight | both_w2 | diagnostic | l2_w2 and base_w2 together on the served number. | 2026-12-22T07:54:14 | both_w2: served: -0.02% (z -0.6), 4/6, 2026 z +1.0, top 24 +0.00% (z +0.1), path none |
| wr_base_no_rz | drop_rz_gl | primary | own_model.FEATURES['WR'] without rz and gl (touches inside the 20 and the 5 a game); every other input, the ridge and the gated rank model unchanged; the Blend's members keep their own store columns. Verdict on the Base WR number (own_model_eval.walk, weekly refits, rolling origin 2021-26, identical rows, SEs clustered by team-game); targeted rows = heavy red-zone users (20%+ of the team's inside-10 targets over his last 8 games, research_rz_weight's rzw_sh10). Also reported: the served number (served + lean weight x the Base number's change: the Base model reaches a served WR row only through the line, QB-change and return leans), top 24 and pick-right. Sound reason: rz takes the wrong sign at WR (-0.06 a touch) and the red-zone role is already read through expected points and touchdown history (research_rz_weight.md). A switch-on also needs the served number not worse (z >= -1). | 2026-12-22T07:54:14 | drop_rz_gl: Base number: +0.05% (z +2.1), 6/6, 2026 z +1.6, top 24 +0.03% (z +0.5), path small win |
| wr_base_no_rz | drop_rz | diagnostic | As drop_rz_gl, dropping rz only. | 2026-12-22T07:54:14 | drop_rz: Base number: +0.02% (z +1.7), 6/6, 2026 z +0.8, top 24 -0.00% (z -0.1), path none |
| wr_base_no_rz | drop_gl | diagnostic | As drop_rz_gl, dropping gl only. | 2026-12-22T07:54:14 | drop_gl: Base number: +0.03% (z +1.3), 6/6, 2026 z +1.4, top 24 +0.03% (z +0.6), path none |

## How it was scored

- frame rows 13331; L2 control on 13331, Base control on 11238; Base control walked twice, max |difference| 0.0e+00; heavy red-zone users 440
- Base control MAE on the frame 4.7107 (the walk-forward file's champion 4.5339); L2 control 4.5325 (weekly member 4.5138)
- mean weight in the served number: L2 0.373, Base 0.146 (rows with any lean 8866)
- **Rows.** The served frame is `scripts/dev/mccgap/gap.py frame` on the current walk-forward file (version 18,
  rain on): 13,331 graded WR rows 2021-26, served = both members, the rank recipe, the constant shift and the line,
  QB-change and return leans (the level shift and triggered recency are not in the frame, as in `wr_fix.md`).
  The Base walk (`own_model_eval.walk`, weekly refits) grades 11,238 of them, so every Base line and its served line
  is on those rows (served MAE 4.6911 there against 4.4500 on all).
- **L2 lines:** `scripts/dev/wrfix/l2walk.py`'s walk, refits at Weeks 2, 6, 10 and 14 with the season's frozen
  penalty, the control fitted the same way; served = served + the member's weight (0.5, or 0.425 with the rank
  member, x 1 - the lean) x the member's change. A starter is a row in the top 24 of his week on the Base model's
  walk-forward number (2,736 of 20,022 store rows).
- **Base lines:** the control walked twice differs by exactly 0. Starters for the weighted fit: top 24 of the week
  on the unweighted walk's number. Served = served + the row's lean weight x the Base number's change.
- **Columns.** Targeted = the served top 24 (test 1) or heavy red-zone users, 20%+ of the team's inside-10 targets
  (test 2, 440 rows). "Top 24 above the number" = share of the top 24 that scored over our number, before -> after.
  "Won/tied" is `research_ranks_back.compare`'s count (a season within noise is a tie).
- **Pick-right:** `pairwise.hit` on every pair of the same week; the pool is fixed by the number before the change
  so both sides answer the same pairs; equal numbers count as a coin; z is the change in hits clustered by week.
  "Within 3 points" = the close calls.

## Test 1: starters weighted in the fit

| Change | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted | Top 24 | Top 24, 2026 | Top 24 above the number | MAE | Path | Expected realised |
|---|---|---|---|---|---|---|---|---|---|---|---|
| l2_w2: served | +0.01% (z +0.3) | 5/6 | -0.06 -0.05 +0.14 -0.06 -0.01 +0.09 | +0.09% (z +1.4) | +0.03% (z +0.6) | +0.03% (z +0.6) | +0.20% (z +1.8) | 51.8% -> 51.6% | 4.4500 -> 4.4497 | sound | +0.002% |
|   l2_w2: the member alone | -0.28% (z -4.2) | 2/6 | -0.43 -0.45 -0.00 -0.46 -0.29 -0.04 | -0.04% (z -0.3) | -0.04% (z -0.3) | -0.04% (z -0.3) | +0.35% (z +1.1) | 50.0% -> 49.1% | 4.5361 -> 4.5488 | none: pooled worse beyond noise (z -4.23) | -0.042% |
| l2_w1.5: served | +0.01% (z +0.6) | 5/6 | -0.04 -0.01 +0.08 -0.05 +0.02 +0.05 | +0.05% (z +1.3) | +0.02% (z +0.8) | +0.02% (z +0.8) | +0.12% (z +1.8) | 51.8% -> 51.6% | 4.4500 -> 4.4496 | none: not the pre-registered primary variant (diagnostic variant) | +0.002% |
|   l2_w1.5: the member alone | -0.13% (z -3.3) | 2/6 | -0.23 -0.16 +0.03 -0.29 -0.09 -0.01 | -0.01% (z -0.1) | +0.01% (z +0.2) | +0.01% (z +0.1) | +0.18% (z +1.0) | 50.0% -> 49.7% | 4.5361 -> 4.5419 | none: pooled worse beyond noise (z -3.29) | -0.019% |
| l2_w3: served | -0.01% (z -0.3) | 4/6 | -0.11 -0.15 +0.23 -0.11 -0.04 +0.11 | +0.11% (z +1.1) | +0.06% (z +0.7) | +0.06% (z +0.7) | +0.34% (z +1.9) | 51.8% -> 51.4% | 4.4500 -> 4.4505 | none: not the pre-registered primary variant (diagnostic variant) | -0.002% |
|   l2_w3: the member alone | -0.58% (z -5.3) | 2/6 | -0.74 -0.93 -0.08 -0.88 -0.67 -0.18 | -0.18% (z -0.6) | -0.06% (z -0.3) | -0.05% (z -0.3) | +0.64% (z +1.3) | 50.0% -> 48.8% | 4.5361 -> 4.5625 | none: pooled worse beyond noise (z -5.32) | -0.087% |
| base_w2: Base number | -0.08% (z -1.7) | 3/6 | +0.01 -0.06 -0.15 -0.22 +0.04 -0.11 | -0.11% (z -1.1) | -0.01% (z -0.1) | -0.00% (z -0.0) | +0.20% (z +0.8) | 49.0% -> 49.5% | 4.7133 -> 4.7171 | none: pooled worse beyond noise (z -1.67); 2026 worse beyond noise (z -1.088884) | -0.012% |
|   base_w2: served | -0.02% (z -1.4) | 6/6 | -0.03 -0.03 -0.02 -0.01 +0.00 -0.00 | -0.00% (z -0.2) | -0.04% (z -1.6) | -0.04% (z -1.6) | -0.01% (z -0.2) | 52.0% -> 51.9% | 4.6911 -> 4.6918 | none: pooled worse beyond noise (z -1.38); worse on the rows it targets (z -1.555383, n 2184) | -0.003% |
| base_w1.5: Base number | -0.03% (z -0.9) | 4/6 | +0.02 +0.01 -0.08 -0.11 +0.05 -0.04 | -0.04% (z -0.7) | +0.02% (z +0.2) | +0.02% (z +0.3) | +0.14% (z +0.9) | 49.0% -> 49.3% | 4.7133 -> 4.7145 | none: not the pre-registered primary variant (diagnostic variant) | -0.004% |
|   base_w1.5: served | -0.01% (z -1.5) | 5/6 | -0.03 -0.01 -0.01 -0.00 +0.01 -0.00 | -0.00% (z -0.1) | -0.02% (z -1.5) | -0.02% (z -1.5) | -0.01% (z -0.2) | 52.0% -> 52.0% | 4.6911 -> 4.6916 | none: pooled worse beyond noise (z -1.5); worse on the rows it targets (z -1.49038, n 2184) | -0.002% |
| base_w3: Base number | -0.24% (z -3.1) | 2/6 | -0.11 -0.23 -0.30 -0.48 -0.03 -0.28 | -0.28% (z -1.6) | -0.07% (z -0.4) | -0.09% (z -0.5) | +0.23% (z +0.6) | 49.0% -> 49.7% | 4.7133 -> 4.7246 | none: pooled worse beyond noise (z -3.05); 2026 worse beyond noise (z -1.637569) | -0.036% |
|   base_w3: served | -0.02% (z -1.4) | 5/6 | -0.02 -0.05 -0.03 -0.03 +0.00 -0.02 | -0.02% (z -0.4) | -0.04% (z -1.2) | -0.04% (z -1.2) | -0.02% (z -0.2) | 52.0% -> 51.9% | 4.6911 -> 4.6922 | none: pooled worse beyond noise (z -1.36); worse on the rows it targets (z -1.193378, n 2184) | -0.003% |
| both_w2: served | -0.02% (z -0.6) | 4/6 | -0.17 -0.04 +0.12 -0.08 +0.01 +0.08 | +0.08% (z +1.0) | +0.00% (z +0.1) | +0.00% (z +0.1) | +0.21% (z +1.4) | 52.0% -> 51.7% | 4.6911 -> 4.6919 | none: not the pre-registered primary variant (diagnostic variant) | -0.003% |

## Test 2: the Base WR model without rz and gl

| Change | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted | Top 24 | Top 24, 2026 | Top 24 above the number | MAE | Path | Expected realised |
|---|---|---|---|---|---|---|---|---|---|---|---|
| drop_rz_gl: Base number | +0.05% (z +2.1) | 6/6 | +0.14 +0.16 -0.02 +0.04 -0.04 +0.04 | +0.04% (z +1.6) | +0.00% (z +0.0) | +0.03% (z +0.5) | +0.08% (z +1.7) | 49.0% -> 49.3% | 4.7133 -> 4.7108 | small win | +0.007% |
|   drop_rz_gl: served | -0.00% (z -0.3) | 5/6 | -0.00 +0.01 -0.01 +0.00 -0.01 -0.00 | -0.00% (z -0.6) | -0.02% (z -0.6) | -0.01% (z -1.1) | -0.01% (z -0.8) | 52.0% -> 52.0% | 4.6911 -> 4.6912 | sound | +0.000% |
|   drop_rz_gl: served, rows with a lean | -0.00% (z -0.4) | 5/6 | -0.00 +0.02 -0.01 +0.01 -0.02 -0.00 | -0.00% (z -0.6) | -0.04% (z -0.6) | -0.02% (z -1.4) | +0.00% (z +0.1) | 51.1% -> 51.1% | 4.4899 -> 4.4900 | sound | +0.000% |
| drop_rz: Base number | +0.02% (z +1.7) | 6/6 | +0.08 +0.05 -0.01 +0.01 -0.03 +0.01 | +0.01% (z +0.8) | +0.12% (z +1.5) | -0.00% (z -0.1) | +0.02% (z +0.7) | 49.0% -> 48.9% | 4.7133 -> 4.7123 | none: not the pre-registered primary variant (diagnostic variant) | +0.003% |
|   drop_rz: served | +0.00% (z +0.4) | 5/6 | +0.01 +0.00 -0.00 +0.00 -0.00 -0.00 | -0.00% (z -0.4) | +0.01% (z +0.7) | -0.00% (z -1.1) | -0.00% (z -0.1) | 52.0% -> 52.0% | 4.6911 -> 4.6910 | none: not the pre-registered primary variant (diagnostic variant) | +0.000% |
|   drop_rz: served, rows with a lean | +0.00% (z +0.4) | 5/6 | +0.01 +0.00 -0.01 +0.01 -0.01 -0.00 | -0.00% (z -0.4) | +0.02% (z +0.8) | -0.01% (z -1.4) | +0.00% (z +0.3) | 51.1% -> 51.1% | 4.4899 -> 4.4898 | none: not the pre-registered primary variant (diagnostic variant) | +0.000% |
| drop_gl: Base number | +0.03% (z +1.3) | 6/6 | +0.08 +0.11 -0.02 +0.03 -0.05 +0.03 | +0.03% (z +1.4) | -0.10% (z -0.5) | +0.03% (z +0.6) | +0.07% (z +2.0) | 49.0% -> 49.1% | 4.7133 -> 4.7118 | none: not the pre-registered primary variant (diagnostic variant) | +0.004% |
|   drop_gl: served | -0.00% (z -0.8) | 4/6 | -0.01 +0.02 -0.01 -0.00 -0.02 -0.00 | -0.00% (z -0.8) | -0.02% (z -0.6) | -0.01% (z -0.8) | -0.01% (z -0.8) | 52.0% -> 52.0% | 4.6911 -> 4.6913 | none: not the pre-registered primary variant (diagnostic variant) | +0.000% |
|   drop_gl: served, rows with a lean | -0.01% (z -0.9) | 4/6 | -0.02 +0.03 -0.02 -0.00 -0.02 -0.00 | -0.00% (z -0.8) | -0.04% (z -0.6) | -0.01% (z -1.1) | +0.00% (z +0.1) | 51.1% -> 51.1% | 4.4899 -> 4.4902 | none: not the pre-registered primary variant (diagnostic variant) | -0.002% |

## Pick-right (higher number scored more; before -> after, z clustered by week, pairs)

| Change | Top 24, every pair | Top 36, every pair | Top 36, within 3 points | All WRs, within 3 points | 2026: top 24 | 2026: top 36 within 3 |
|---|---|---|---|---|---|---|
| l2_w2: served | 58.56% -> 58.72% (z +1.6, 27048) | 59.26% -> 59.40% (z +2.2, 61740) | 55.20% -> 55.43% (z +2.2, 39272) | 58.89% -> 58.89% (z -0.1, 325628) | 58.17% -> 58.61% (z +1.6, 3588) | 56.40% -> 56.78% (z +1.4, 4756) |
|   l2_w2: the member alone | 58.36% -> 58.17% (z -0.9, 27048) | 59.55% -> 59.38% (z -1.4, 61740) | 54.89% -> 54.61% (z -1.4, 36374) | 58.52% -> 58.27% (z -3.3, 330935) | 58.32% -> 57.68% (z -1.6, 3588) | 56.33% -> 55.50% (z -1.2, 4430) |
| l2_w1.5: served | 58.56% -> 58.76% (z +2.9, 27048) | 59.26% -> 59.40% (z +3.0, 61740) | 55.20% -> 55.42% (z +3.0, 39272) | 58.89% -> 58.91% (z +0.6, 325628) | 58.17% -> 58.64% (z +2.0, 3588) | 56.40% -> 56.91% (z +2.1, 4756) |
|   l2_w1.5: the member alone | 58.36% -> 58.23% (z -1.0, 27048) | 59.55% -> 59.38% (z -2.3, 61740) | 54.89% -> 54.60% (z -2.3, 36374) | 58.52% -> 58.38% (z -2.9, 330935) | 58.32% -> 58.10% (z -0.8, 3588) | 56.33% -> 55.90% (z -1.0, 4430) |
| l2_w3: served | 58.56% -> 58.69% (z +1.0, 27048) | 59.26% -> 59.49% (z +2.4, 61740) | 55.20% -> 55.56% (z +2.4, 39272) | 58.89% -> 58.87% (z -0.5, 325628) | 58.17% -> 58.42% (z +0.8, 3588) | 56.40% -> 56.93% (z +1.6, 4756) |
|   l2_w3: the member alone | 58.36% -> 58.07% (z -1.0, 27048) | 59.55% -> 59.32% (z -1.3, 61740) | 54.89% -> 54.49% (z -1.4, 36374) | 58.52% -> 57.92% (z -4.9, 330935) | 58.32% -> 58.15% (z -0.3, 3588) | 56.33% -> 56.02% (z -0.3, 4430) |
| base_w2: Base number | 57.10% -> 56.94% (z -1.0, 25116) | 58.89% -> 58.81% (z -0.6, 57330) | 54.06% -> 53.93% (z -0.6, 33147) | 57.96% -> 57.79% (z -2.8, 240988) | 58.99% -> 59.39% (z +1.0, 3036) | 55.10% -> 55.05% (z -0.1, 3851) |
|   base_w2: served | 58.89% -> 58.84% (z -0.9, 25116) | 59.41% -> 59.41% (z -0.1, 57330) | 55.25% -> 55.24% (z -0.1, 36788) | 58.27% -> 58.27% (z +0.2, 248772) | 58.28% -> 58.02% (z -1.6, 3036) | 56.54% -> 56.07% (z -2.0, 4044) |
| base_w1.5: Base number | 57.10% -> 57.01% (z -0.8, 25116) | 58.89% -> 58.87% (z -0.3, 57330) | 54.06% -> 54.02% (z -0.3, 33147) | 57.96% -> 57.88% (z -2.0, 240988) | 58.99% -> 59.49% (z +1.8, 3036) | 55.10% -> 55.47% (z +1.2, 3851) |
|   base_w1.5: served | 58.89% -> 58.83% (z -1.2, 25116) | 59.41% -> 59.40% (z -0.5, 57330) | 55.25% -> 55.22% (z -0.5, 36788) | 58.27% -> 58.27% (z +0.1, 248772) | 58.28% -> 57.99% (z -1.7, 3036) | 56.54% -> 56.19% (z -2.2, 4044) |
| base_w3: Base number | 57.10% -> 56.93% (z -0.8, 25116) | 58.89% -> 58.74% (z -1.0, 57330) | 54.06% -> 53.80% (z -0.9, 33147) | 57.96% -> 57.60% (z -3.8, 240988) | 58.99% -> 59.29% (z +0.6, 3036) | 55.10% -> 54.84% (z -0.4, 3851) |
|   base_w3: served | 58.89% -> 58.85% (z -0.6, 25116) | 59.41% -> 59.41% (z -0.1, 57330) | 55.25% -> 55.24% (z -0.1, 36788) | 58.27% -> 58.27% (z +0.1, 248772) | 58.28% -> 58.12% (z -0.7, 3036) | 56.54% -> 56.12% (z -1.8, 4044) |
| both_w2: served | 58.89% -> 58.95% (z +0.6, 25116) | 59.41% -> 59.56% (z +2.3, 57330) | 55.25% -> 55.48% (z +2.3, 36788) | 58.27% -> 58.23% (z -0.7, 248772) | 58.28% -> 58.68% (z +1.3, 3036) | 56.54% -> 56.71% (z +0.6, 4044) |
| drop_rz_gl: Base number | 57.10% -> 57.17% (z +0.7, 25116) | 58.89% -> 58.98% (z +1.4, 57330) | 54.06% -> 54.21% (z +1.4, 33147) | 57.96% -> 58.00% (z +1.0, 240988) | 58.99% -> 59.26% (z +1.6, 3036) | 55.10% -> 55.47% (z +1.8, 3851) |
|   drop_rz_gl: served | 58.89% -> 58.88% (z -0.2, 25116) | 59.41% -> 59.40% (z -0.5, 57330) | 55.25% -> 55.23% (z -0.5, 36788) | 58.27% -> 58.28% (z +0.9, 248772) | 58.28% -> 58.28% (z +0.0, 3036) | 56.54% -> 56.54% (z +0.0, 4044) |
| drop_rz: Base number | 57.10% -> 57.19% (z +1.5, 25116) | 58.89% -> 58.95% (z +1.5, 57330) | 54.06% -> 54.16% (z +1.5, 33147) | 57.96% -> 58.00% (z +1.7, 240988) | 58.99% -> 59.12% (z +0.9, 3036) | 55.10% -> 55.23% (z +0.9, 3851) |
|   drop_rz: served | 58.89% -> 58.89% (z +0.0, 25116) | 59.41% -> 59.41% (z -0.4, 57330) | 55.25% -> 55.24% (z -0.4, 36788) | 58.27% -> 58.26% (z -0.6, 248772) | 58.28% -> 58.25% (z -0.4, 3036) | 56.54% -> 56.49% (z -0.8, 4044) |
| drop_gl: Base number | 57.10% -> 57.13% (z +0.3, 25116) | 58.89% -> 58.93% (z +0.7, 57330) | 54.06% -> 54.13% (z +0.7, 33147) | 57.96% -> 57.97% (z +0.4, 240988) | 58.99% -> 59.12% (z +1.2, 3036) | 55.10% -> 55.18% (z +0.5, 3851) |
|   drop_gl: served | 58.89% -> 58.89% (z +0.1, 25116) | 59.41% -> 59.41% (z -0.2, 57330) | 55.25% -> 55.24% (z -0.2, 36788) | 58.27% -> 58.26% (z -0.1, 248772) | 58.28% -> 58.22% (z -0.8, 3036) | 56.54% -> 56.52% (z -0.3, 4044) |

Where the 2x weight moves the member (mean move by the served rank of the week): top 12 +0.21 points, 13-24 +0.12,
25-36 +0.08, 37-60 +0.07, 61+ +0.06; on the served number that is +0.08 at the top 12 and +0.02 at the bottom.

## What switching on would need

**Test 1, `blend_model.STARTER_W_POS = ("WR",)`** (`STARTER_W` 2.0, `STARTER_TOP` 24):
1. A full check first: rebuild WR's walk-forward file from the stores with the switch on (`train_blend.py`
   backfill/`extend`: weekly refits, the shifts, the level table and the rank member's weight refitted on the new
   member), build the frame off and on, and score it with `wscore.py`'s tables. Run 1.5x too (set `STARTER_W`).
   Pass = served pooled, 2026 and top-24 z all >= -1 and pick-right not worse.
2. No `FIELDS_VERSION` change and no feature-store rebuild: the weights read the champion's walk-forward number,
   which the matrix already holds.
3. The walk-forward tag and the export's L2 record the weights (`starter_w: [24, 2.0]`), so today's file and
   exports are refused with the switch on, and a weighted file is refused with it off. Order: merge the switch
   flip to main, then push the rebuilt WR walk-forward file and exports to `blend-train` (**the owner must approve
   the push**); until then builds fall back to the Base model at WR with the page warning.
4. Nothing changes at runtime: the export is still coefficients; the build stays standard library.

**Test 2, `own_model.WR_NO_RZ = True`:**
1. The first build after must be a full one (cached fits carry the old input list).
2. `rz` and `gl` stay on the rows (RB, TE and the Blend's own columns read them), so no field changes. But the
   walk-forward file's WR champion numbers, and the rank recipe's leans fitted beside them, were made with the two
   inputs, and the tag can't see the difference. Bump `FIELDS_VERSION` (19) with the flip so the old file is
   refused, rebuild the WR champion series and walk-forward file, and push to `blend-train` on **the owner's
   approval**.
3. Served effect expected: nil. Worth doing only bundled with another WR rebuild (test 1's, for one).

## Wiring (off) and tests

- `blend_model.STARTER_W_POS`, `STARTER_W`, `STARTER_TOP`, `starter_w`, `starter_flags` (standard library; ties to
  the lower id, never row order); `input_tag`, `wf_input_problem` and `export_penalty_problem` carry and check
  `starter_w` only when on. `dev/bakeoff/variants.Lad.row_weights` and `Variant.prep` apply it, L2 only, for the
  weekly walk and `train_blend.fit_l2` alike; `fit_l2` records it.
- `own_model.WR_NO_RZ`, `NO_RZ_DROPS`, `no_rz_features`.
- `tests/test_wr_fit_switches.py` (7 tests; numpy hidden: 2 skip, the training fit's weights, which run in the
  numpy job). Seven deliberate breaks each fail it: either switch on by default, a tie left to row order, the tag
  not recording the weights, rz and gl dropped at every position, the weights applied to every linear member, the
  weights not applied to the fit.
- With both switches off no input list, tag, export, fit or number changes.

## Dropped, and limits

- Dropped: starters weighted in the Base WR fit (all three weights), and both together (-0.02%, z -0.6).
- The L2 walk refits 4-weekly, the training job weekly; the served effect is the member's change at a fixed
  weight. Both are the reasons for the full check.
- Pick-right z values are on overlapping pairs clustered by week; the three test-1 weights are not independent
  looks, and 1.5x was a diagnostic, so its z 3 can't adopt by itself.
- No stores were rebuilt and nothing was pushed to `blend-train`.
