# Blend RB round: listings, QB changes and wind at RB (Dec 2026)

Owner, 7 Dec 2026: "Why no RB updates in RD2 for pr 66? Should be included". Base: PR 66's blend
(`claude/blend-fix2`), where RB is PR 64's design unchanged. Branch `claude/blend-rb`. Rules: sound-and-not-harmful
adoption (pooled, 2026, the gap's rows and the gap's starters all z ≥ −1), and the owner's facts rule (a real,
measured effect is modelled even if a test scores level or slightly worse). No player-specific code.

## Registered candidates (written before any of them was scored)

The measured RB gaps on PR 66's served number (`reports/blendfix2_round.md`, "Remeasure"), leftover on each week's
top 12 by the served number: wind 15+ −3.14 points (z −3.4, 65 starter rows); listed Questionable/Doubtful −1.30
(z −1.0); QB change +1.04 (z 0.9). Round two's WR-style forms (event × `om_xpts_cq`) were level or failed 2026 by
tiny amounts at RB.

RB-specific forms: a back's carries and his receiving work react differently to wind (passing suffers, the run game
takes the volume) and to a QB change (targets follow the QB; carries follow game script and team scoring), so each
event is scaled by the carry level (`om_xcar_cq`, the champion's expected carries with the QB adjustment) and the
receiving level (`om_xtgt_cq`, expected targets) separately. "Starters only" multiplies by 1[`om_xpts_cq` ≥ 10]:
10 points is the RB24 boundary (the 10th percentile of each week's top 24 by the champion is 9.9; the top 12's 5th
percentile is 11.1), fixed from the level's distribution before any outcome was read. "λ/100" is the light penalty
WR/TE use (`train_blend.L2_PENALTY`). Every L2 form is in L2 only (no tree member, so no seeds); RB's other members
move only through A4, which is L2 plus the credibility state, as round two scored them.

| # | Name | Gap | Form | Penalty |
|---|---|---|---|---|
| 1 | q_cr | listed | listed × xcar, listed × xtgt in L2 | λ |
| 2 | q_crf | listed | the same | λ/100 |
| 3 | q_stf | listed | listed × xpts × 1[xpts ≥ 10] in L2 | λ/100 |
| 4 | w_cr | wind | wind15 × xcar, wind15 × xtgt in L2 | λ |
| 5 | w_crf | wind | the same | λ/100 |
| 6 | w_impf | wind | wind15 × implied total in L2 | λ/100 |
| 7 | w_stf | wind | wind15 × xpts × 1[xpts ≥ 10] in L2 | λ/100 |
| 8 | w_lean_st | wind | lean 0.5 toward own_model on wind 15+ rows with xpts ≥ 10 (fallback form) | — |
| 9 | c_cr | QB change | `qb_good_delta` × xcar, `qb_good_delta` × xtgt, `q_swap` × xtgt in L2 | λ |
| 10 | c_crf | QB change | the same | λ/100 |
| 11 | c_lean | QB change | lean 0.5 toward own_model on QB-change rows (TE's `QB_LEAN_POS` rule, fallback form) | — |
| 12 | combo | all | each gap's chosen form at once (registered after the per-gap choice, before scoring) | |

Selection, per gap: the sound-passing form with the largest pooled gain (in-model before a lean); if none passes
but one is level (every effect within ±0.02%, no meaningful z below −1.5), the level, sound-in-spirit form is adopted
under the owner's facts rule and reported as such; if every form is clearly harmful (a targeted z below −2 on a
non-trivial effect), nothing is adopted. Scoring: round two's harness unchanged (`scripts/dev/blendfix2/refit2.py`
block refits paired with the base, `eval2.py` carrying the change onto the served number through RB's stack
weights, leaned as served; rolling origin 2021–26, paired SEs clustered by team-game, the control exactly 0).

H5: the derived RB names are not in WR's or TE's matrices, so `train_blend.h5_columns` does not see them and the
pin (`H5_COLS_SHA`) is unchanged.

### Addendum, registered after the first L2 tables and before any L3 scoring

The first L2 tables (listed and QB-change forms) moved the served number by almost nothing: L2 (and A4, which is L2
plus the credibility state) carries 3.5% of RB's stack on average across 2021–26 (median 0; 0 on most lead-back
splits), so an L2 move of −0.29 points becomes −0.016 served. Two facts follow, both from the code, not from
outcomes:

- **Wiring puts the derived columns in L3 too.** RB's stack also reads L3, the elastic net on every matrix column
  (`variants.Enet`, no column list), and a derived input appended to RB's matrix (`data.add_derived`) enters it as
  it enters L2. M1 drops the extra inputs (`train_blend.m1_columns`) and H5 never sees them (RB-only names). So the
  candidate as it would ship is "the columns in L2 and L3", and each registered in-model form (1–7, 9–10) is also
  scored that way: L3 block refits on the same schedule (fit weeks 2, 6, 10, 14; the season's grid point), paired
  with a base L3 refit, the change carried onto the served number through L3's stack weight as L2's is through
  L2/A4. The λ/100 penalty is L2's only (L3's elastic net has one alpha).
- The wired candidate is the one adopted; an L2-only form would need L3 to drop the columns (a code change of its
  own) and is reported only as the reference row.

### Per-gap choices and the combined form (registered before the combined form was scored)

By the registered rule (the sound-passing form with the largest pooled gain, as wired): listed **q_cr**, wind
**w_impf**, QB change **c_crf**. Combined form `combo_RB`: `rqdc_x`, `rqdt_x` (λ), `rw15i_x`, `rqbdc_x`, `rqbdt_x`,
`rqswt_x` (λ/100) in L2 and L3.

`combo_RB` failed the sound check on 2026 by a hair (−0.014%, z −1.01; pooled +0.000%). **Registered after that,
before scoring:** `combo_RB2`, the same with the QB-change columns at the one penalty (c_cr, the other QB form that
passed alone) instead of λ/100.
