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

**Update, 22 Dec: the full check of test 1 is below ("Full check (22 Dec)"). The lead does not survive the rebuild:
2x is level on error (-0.01%, z -0.3) and on pick-right (top-36 pairs z 0.2); 1.5x fails. Leave it off.**

## Full check (22 Dec)

Owner, 22 Dec 2026: "From the WR tests: should the starter weighting (2× and 1.5×) get a full check in the
off-season? Yes"; then, on the option card "Which Fable job next?": "WR starter weighting check". Registered before
any score (commit ccab86f): idea `wr_starter_weight_full`, primary `full_w2` (2x), secondary `full_w1.5`.
Tool: `scripts/dev/wrtests/fullcheck.py` (`rebuild`, `frames`, `score`, `replay`). **The switch stays off; nothing
was pushed.**

### Result

| | 2x (primary) | 1.5x (secondary) | Quick check said (2x) |
|---|---|---|---|
| Error, pooled, rolling origin 2021-26 (13,331 rows) | **-0.01% (z -0.3)** | -0.02% (z -1.0) | +0.01% (z 0.3) |
| Seasons won or tied | 6 of 6 (all within noise) | 3 of 6 | 5 of 6 |
| 2026 | +0.06% (z 1.0) | +0.06% (z 1.9) | +0.09% (z 1.4) |
| Top 24 | -0.01% (z -0.2) | -0.01% (z -0.2) | +0.03% (z 0.6) |
| Top 24, 2026 | +0.02% (z 0.2) | +0.03% (z 0.5) | +0.20% (z 1.8) |
| Pick-right, top-24 pairs | 58.31% -> 58.30% (z -0.1) | 58.31% -> 58.40% (z 1.2) | 58.56% -> 58.72% (z 1.6) |
| Pick-right, top-36 pairs | 59.04% -> 59.05% (z 0.2) | 59.04% -> 59.08% (z 0.7) | 59.26% -> 59.40% (z 2.2) |
| Pick-right, top-36 close calls (within 3) | 54.70% -> 54.72% (z 0.2) | 54.70% -> 54.75% (z 0.7) | 55.20% -> 55.43% (z 2.2) |
| Pick-right, all WR close calls | 59.02% -> 59.00% (z -0.8) | 59.02% -> 59.02% (z 0.4) | 58.89% -> 58.89% (z -0.1) |
| Pick-right, 2026 top-36 pairs | 61.34% -> 61.64% (z 1.9) | 61.34% -> 61.59% (z 1.7) | not reported |
| Player-seasons we miss most (top / bottom 10%), late-season miss | worse, z -2.1 / -2.0 | z -1.5 / -1.8 | not run |
| `protocol.verdict` | sound path, by the letter (every z >= -1) | none: pooled worse beyond noise (z -1.01) | sound path |
| Expected realised gain | -0.002% | -0.003% | +0.002% |

- **Verdict: the quick check's lead does not survive. Leave it off.** With the walk-forward file rebuilt, the 2x
  primary is level on error (-0.01%, z -0.3) and level on pick-right (top-36 pairs +0.01 of a point, z 0.2, where
  the quick check had z 2.2). It still clears the sound path's letter (pooled, 2026 and top-24 z all >= -1) and the
  registered pass line, but there is nothing measured to gain: the expected realised gain is -0.002%, and the
  player-season view is worse beyond noise (the players we miss by most all season are missed a little more late in
  the season, z -2.1 and -2.0). 1.5x fails outright (pooled z -1.0, 3 of 6 seasons).
- **Only 2026 likes it** (error +0.06%, z 1.0 at 2x and z 1.9 at 1.5x; pick-right z 1.3 to 2.1), against small losses
  in 2021-24. One season of six, not a reason to switch on; it can be read again after the 2027 season.
- **Why the quick check was too kind.** (1) It put the member at 0.425 of the served number on rank rows; the file's
  learned rank weight is 0.5 through 2024 and 0.40-0.45 in 2025-26, so the member is 0.25-0.30 of the number on the
  87% of rows that serve the rank recipe. (2) The shifts take the rest back: the weighted member runs higher on
  starters, and the refitted level table then shifts the top band less (as of 2026 Week 15: +0.23 -> +0.09 at 2x).
  (3) Weekly refits against 4-weekly ones. The member alone is as bad as the quick check said (-0.26%, z -3.8).
- **It does not close the starters' gap:** top 24 scoring above our number 51.1% -> 51.2% (2026: 55.1% -> 55.4%).

### How it was run

- **Rebuild** (`fullcheck.py rebuild`): the version 18 walk-forward file (`.cache/blend/wf/WR.json.gz`, 98 weeks,
  2021 Week 2 to 2026 Week 14) copied to the scratchpad and rewritten week by week, in order, with the training
  job's own functions on the version 18 matrix: L2 refitted **every week** (`train_blend.fit_l2`; the weights reach
  the fit through `variants.Lad.row_weights`) and scored by the live scorer (`blend_model.score_linear` on
  `train_blend.hist_rows`), E4 from it, then the rank member and its learned weight on the numbers so far
  (`wrrank/backfill.week_series`). The trees and the Base number are not touched. No store or matrix was rebuilt
  (the weights read the Base model's walk-forward number, which the matrix already holds) and the shared `.cache`
  was not written.
- **Control:** the same rebuild with the switch off is **byte-identical to the source file** (largest change 0.0 on
  L2, E4, R3m and R3 over all 98 weeks), so it reproduces today's served numbers and scores exactly 0 (0.0e+00).
- **Served number** (`fullcheck.py frames`, the same code for all three files): per week the recipe's walk-forward
  shift as the export carries it (`train_blend.recipes`: the constant, and this week's level table through
  `blend_model.spec_shift`), the rank recipe at the refitted weight where the rank is fresh (11,573 rows), the line
  and QB-change leans toward the Base number (`lean_weight_for`; no return lean, the rank member reads `om_ret`),
  then triggered recency (`trigger_recent`, 3,756 rows). The high-line lift is RB and TE only. The rain input is
  inside L2 already.
- **Scores:** `wscore.py`'s tables (`research_ranks_back.compare`, SEs clustered by team-game; `pairwise.hit`,
  z clustered by week; `protocol.verdict` with the registry entry), `own_views` for the events and the
  player-season view. Targeted rows = the control's served top 24 of the week.
- The rank weight barely moves when refitted: 0.425 as of 2026 Week 14 off and on (a 0.5, b -0.075), 0.40 against
  0.425 as of 2025 Week 10 at 2x. (This file's recorded weight is 0.425, not the 0.15 that `CLAUDE.md` quotes for
  2026 Week 14: the weight was relearned when the rank member took `om_ret`. A docs line to correct, nothing here
  depends on it.)

### Error

| Change | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted | Top 24 | Top 24, 2026 | Top 24 above the number | MAE | Path | Expected realised |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full_w2: served | -0.01% (z -0.3) | 6/6 | -0.03 -0.00 -0.03 -0.04 +0.01 +0.06 | +0.06% (z +1.0) | -0.01% (z -0.2) | -0.01% (z -0.2) | +0.02% (z +0.2) | 51.1% -> 51.2% | 4.4513 -> 4.4516 | sound | -0.002% |
|   full_w2: before the leans and triggers | -0.01% (z -0.4) | 6/6 | -0.05 -0.01 -0.04 -0.04 +0.01 +0.07 | +0.07% (z +1.1) | -0.01% (z -0.3) | -0.03% (z -0.5) | +0.05% (z +0.5) | 51.2% -> 51.3% | 4.4551 -> 4.4556 | sound | -0.002% |
|   full_w2: the member alone (L2, weekly refits) | -0.26% (z -3.8) | 1/6 | -0.55 -0.42 -0.17 -0.31 -0.21 +0.09 | +0.09% (z +0.5) | -0.10% (z -0.7) | -0.13% (z -1.0) | +0.13% (z +0.4) | 49.9% -> 49.4% | 4.5186 -> 4.5305 | none: pooled worse beyond noise (z -3.85) | -0.039% |
| full_w1.5: served | -0.02% (z -1.0) | 3/6 | -0.12 +0.02 -0.03 -0.05 +0.01 +0.06 | +0.06% (z +1.9) | -0.01% (z -0.2) | -0.01% (z -0.2) | +0.03% (z +0.5) | 51.1% -> 51.1% | 4.4513 -> 4.4521 | none: pooled worse beyond noise (z -1.01) | -0.003% |
|   full_w1.5: before the leans and triggers | -0.02% (z -1.2) | 3/6 | -0.15 +0.02 -0.03 -0.05 +0.02 +0.07 | +0.07% (z +1.8) | -0.02% (z -0.4) | -0.03% (z -0.7) | +0.03% (z +0.6) | 51.2% -> 51.2% | 4.4551 -> 4.4561 | none: pooled worse beyond noise (z -1.21) | -0.003% |
|   full_w1.5: the member alone (L2, weekly refits) | -0.12% (z -3.0) | 2/6 | -0.26 -0.18 -0.11 -0.20 -0.04 +0.08 | +0.08% (z +0.8) | -0.06% (z -0.8) | -0.07% (z -1.0) | +0.02% (z +0.1) | 49.9% -> 49.7% | 4.5186 -> 4.5241 | none: pooled worse beyond noise (z -3.0) | -0.018% |

### Views

| Rows | n | full_w2 | 2026 | full_w1.5 | 2026 |
|---|---|---|---|---|---|
| Top 12 of the week | 1176 | -0.06% (z -0.9) | +0.01% (z +0.1) | -0.02% (z -0.4) | +0.02% (z +0.2) |
| Top 24 | 2352 | -0.01% (z -0.2) | +0.02% (z +0.2) | -0.01% (z -0.2) | +0.03% (z +0.5) |
| 25-36 | 1176 | -0.01% (z -0.1) | +0.16% (z +0.8) | -0.11% (z -1.6) | +0.12% (z +0.9) |
| 37 and lower | 9803 | -0.01% (z -0.2) | +0.06% (z +0.7) | -0.00% (z -0.3) | +0.07% (z +1.5) |
| Rank recipe served (fresh rank) | 11573 | -0.02% (z -0.7) | +0.07% (z +1.2) | -0.03% (z -1.6) | +0.07% (z +2.1) |
| No fresh rank | 1758 | +0.04% (z +0.5) | -0.04% (z -0.1) | +0.04% (z +0.8) | -0.02% (z -0.2) |
| Triggered recency rows | 3756 | -0.00% (z -0.1) | +0.20% (z +1.8) | -0.00% (z -0.1) | +0.14% (z +2.2) |
| Any lean (line or QB change) | 4293 | +0.02% (z +0.6) | +0.08% (z +1.0) | +0.00% (z +0.2) | +0.05% (z +1.1) |
| Event: qb change | 1099 | -0.05% (z -0.8) | +0.05% (z +0.4) | -0.06% (z -1.6) | +0.04% (z +0.5) |
| Event: teammate out | 0 | n/a | n/a | n/a | n/a |
| Event: returner | 1777 | -0.00% (z -0.0) | -0.20% (z -1.0) | -0.00% (z -0.0) | -0.06% (z -0.5) |
| Event: new team | 0 | n/a | n/a | n/a | n/a |

`own_views`' teammate-out and new-team events have no rows here: the Blend's matrix does not carry `om_mate_out`
and `om_newteam` (triggered-recency rows, which hold both triggers, are the nearest view).

### Bias

| Rows | off | 2x | 1.5x | mean move 2x | mean move 1.5x |
|---|---|---|---|---|---|
| All | 49.9% | 49.8% | 49.8% | +0.001 | +0.006 |
| Top 24 | 51.1% | 51.2% | 51.1% | -0.034 | -0.002 |
| Top 24, 2026 | 55.1% | 55.4% | 54.8% | -0.034 | -0.004 |
| Top 12 | 51.1% | 51.0% | 50.9% | -0.014 | +0.011 |

### Player-season view (`own_views`: top and bottom 10% of season residuals, 8+ games)

- w2, over (92 of 916 player-seasons): late-season miss 5.727 -> 5.746 (gain -0.019, z -2.11); games until the miss halves 5.5 -> 6, never 12 -> 11
- w2, under (92 of 916 player-seasons): late-season miss 1.594 -> 1.609 (gain -0.015, z -2.01); games until the miss halves 5 -> 5, never 1 -> 1
- w15, over (92 of 916 player-seasons): late-season miss 5.727 -> 5.736 (gain -0.009, z -1.46); games until the miss halves 5.5 -> 6, never 12 -> 11
- w15, under (92 of 916 player-seasons): late-season miss 1.608 -> 1.618 (gain -0.01, z -1.83); games until the miss halves 5 -> 5, never 1 -> 1

### Pick-right

| Change | Top 24, every pair | Top 36, every pair | Top 36, within 3 points | All WRs, within 3 points | 2026: top 24 | 2026: top 36 | 2026: top 36 within 3 | 2026: all within 3 |
|---|---|---|---|---|---|---|---|---|
| full_w2: served | 58.31% -> 58.30% (z -0.1, 27048) | 59.04% -> 59.05% (z +0.2, 61740) | 54.70% -> 54.72% (z +0.2, 37960) | 59.02% -> 59.00% (z -0.8, 325849) | 57.65% -> 57.93% (z +1.3, 3588) | 61.34% -> 61.64% (z +1.9, 8190) | 56.14% -> 56.67% (z +1.9, 4606) | 58.93% -> 59.10% (z +2.1, 42271) |
| full_w1.5: served | 58.31% -> 58.40% (z +1.2, 27048) | 59.04% -> 59.08% (z +0.7, 61740) | 54.70% -> 54.75% (z +0.7, 37960) | 59.02% -> 59.02% (z +0.4, 325849) | 57.65% -> 57.90% (z +1.3, 3588) | 61.34% -> 61.59% (z +1.7, 8190) | 56.14% -> 56.58% (z +1.7, 4606) | 58.93% -> 59.05% (z +2.2, 42271) |

### Live replay, 2026 Week 15 (off against on)

The Week 15 build's saved WR rows (`.cache/blend_facts_2026_15.pkl`, 214 rows, a midweek build: every row served
the rank-free recipe) scored by the export the training job would write from each rebuilt file: the published
Week 15 export (`blend-train` e73c3f6) with L2 and the recipes refitted, everything else its own; served through
`blend_live.finish` (shift table, leans, triggered recency). The off export against the published one: largest
difference 0.05 points (the published file was fitted on the job's own run).

| | 2x | 1.5x |
|---|---|---|
| Mean move / mean absolute move / largest | +0.01 / 0.11 / 0.50 | +0.01 / 0.07 / 0.31 |
| Mean move: top 12 / 13-24 / 25-36 / 37+ | -0.16 / -0.00 / -0.02 / +0.02 | -0.01 / +0.01 / -0.04 / +0.02 |
| Players entering or leaving the top 24 / top 36 | 0 / 1 | 0 / 0 |
| Places in the top 36 that change hands | 17 | 16 |
| Level table's top band (shift at about 15.3 points) | +0.23 -> +0.09 | +0.23 -> +0.24 |

Top 10 movers, all WRs (off number and rank, then on):

| WR | Team | Off (rank) | 2x | Move | 1.5x | Move |
|---|---|---|---|---|---|---|
| Xavier Smith | LA | 5.2 (99) | 5.7 | +0.50 | 5.5 | +0.31 |
| CeeDee Lamb | DAL | 19.0 (4) | 18.6 | -0.41 | 18.8 | -0.14 |
| Alec Pierce | IND | 9.0 (49) | 9.4 | +0.40 | 9.1 | +0.17 |
| Ashton Dulin | IND | 5.4 (93) | 5.8 | +0.39 | 5.7 | +0.26 |
| Max Hurleman | PIT | 8.5 (55) | 8.9 | +0.38 | 8.7 | +0.21 |
| Carnell Tate | TEN | 16.4 (7) | 16.0 | -0.38 | 16.2 | -0.15 |
| Justin Jefferson | MIN | 16.8 (6) | 16.4 | -0.36 | 16.8 | -0.04 |
| Zay Flowers | BAL | 15.1 (9) | 14.8 | -0.35 | 15.0 | -0.10 |
| Jordan Whittington | LA | 3.5 (128) | 3.9 | +0.33 | 3.7 | +0.22 |
| Davante Adams | LA | 12.7 (21) | 13.1 | +0.32 | 13.0 | +0.23 |

Top 10 movers among the top 36:

| WR | Team | Off (rank) | 2x | Move | 1.5x | Move |
|---|---|---|---|---|---|---|
| CeeDee Lamb | DAL | 19.0 (4) | 18.6 | -0.41 | 18.8 | -0.14 |
| Carnell Tate | TEN | 16.4 (7) | 16.0 | -0.38 | 16.2 | -0.15 |
| Justin Jefferson | MIN | 16.8 (6) | 16.4 | -0.36 | 16.8 | -0.04 |
| Zay Flowers | BAL | 15.1 (9) | 14.8 | -0.35 | 15.0 | -0.10 |
| Davante Adams | LA | 12.7 (21) | 13.1 | +0.32 | 13.0 | +0.23 |
| Amon-Ra St. Brown | DET | 17.0 (5) | 16.7 | -0.31 | 16.9 | -0.05 |
| Puka Nacua | LA | 19.2 (3) | 19.5 | +0.29 | 19.5 | +0.25 |
| Christian Watson | GB | 13.5 (18) | 13.3 | -0.24 | 13.3 | -0.17 |
| Rashee Rice | KC | 10.5 (34) | 10.7 | +0.22 | 10.6 | +0.15 |
| Tee Higgins | CIN | 13.6 (17) | 13.8 | +0.21 | 13.7 | +0.12 |

Nobody moves more than half a point; at 2x the week's top 12 come down 0.16 on average (the refitted level table),
the opposite of what the weighting was meant to do.

### What turning on would need (not recommended)

1. **Merge first.** Flip `blend_model.STARTER_W_POS = ("WR",)` (and set `STARTER_W` if 1.5) on main, with
   `tests/test_wr_fit_switches.py`'s off-by-default assertion and `CLAUDE.md` updated. From that merge until step 3
   every build refuses today's WR file and export (the tag check) and serves the Base model at WR with the page
   warning, so do it on a Tuesday in the off-season, not before a game day.
2. **Rebuild, from main's code,** on the current version 18 matrices (no feature-store, matrix, RB or TE rebuild, no
   `FIELDS_VERSION` change): `fullcheck.py rebuild .cache/blend/mat <dir holding blend-train's wf/WR.json.gz> <out> 2`
   (about 15 minutes; the off rebuild must stay byte-identical first), copy the result to `.cache/blend/wf/`, then
   `train_blend.py current <season> <week> WR --root .cache/blend/mat` and the live loader's verify, as
   `train_weekly.py` does.
3. **Push to `blend-train`, on the owner's approval only:** `wf/WR.json.gz` and `models/blend_WR/` (`L2.json` and
   `export.json` change; `M1.json`, `champ.json` and `R3m.json` should come out byte-identical and are pushed only
   if they differ). Nothing else on the branch changes.
4. The weekly job then extends it as usual (`extend` writes the weights' tag on each week).

The rebuilt files of this check are scratch copies as of 2026 Week 14
(`/tmp/claude-0/-home-user-nfl-fantasy/49b152fd-9444-5709-ad69-3ddcc86b5199/scratchpad/wrfull/w2/WR.json.gz` and
`/tmp/claude-0/-home-user-nfl-fantasy/49b152fd-9444-5709-ad69-3ddcc86b5199/scratchpad/wrfull/w15/WR.json.gz`); they
are not kept and would be rebuilt at step 2.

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
| wr_starter_weight_full | full_w2 | primary | The full check: WR's walk-forward file rebuilt week by week with L2 refitted weekly at 2x (`fullcheck.py rebuild`), E4, the rank member's weight, the shifts and level table, the leans and triggered recency as served; the control the same rebuild with the switch off (byte-identical to the file). Full text in the registry. | 2026-12-22T14:34:49 | full_w2: served: -0.01% (z -0.3), 6/6, 2026 z +1.0, top 24 -0.01% (z -0.2), path sound |
| wr_starter_weight_full | full_w1.5 | diagnostic | Secondary: as full_w2 at 1.5x. | 2026-12-22T14:34:49 | full_w1.5: served: -0.02% (z -1.0), 3/6, 2026 z +1.9, top 24 -0.01% (z -0.2), path none |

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
