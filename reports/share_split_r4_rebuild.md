# Share split by games (WR/TE) and derived Base priors (R4): the rebuild at FIELDS_VERSION 19 (23 Dec 2026)

Owner, 23 Dec 2026 (option cards): share split "WR/TE on, check RB" (`reports/research_share_games.md`,
`reports/research_share_split.md`); R4 Base priors "Fold into current rebuild" (`reports/redo_r4_base_priors.md`).
Branch `claude/share-split-rebuild`; nothing pushed, nothing sent to `blend-train`.
Tools: `scripts/dev/splitr4/` (`rows.py`, `arm.sh`, `rebuild.py`, `score.py`, `replay.py`). Registry:
`reports/registry/share_split_r4_rebuild_20261223.jsonl` (four ideas, one primary each, committed before any score).

## Final build (owner, 23 Dec 2026: "Drop TE's two values")

`own_model.R4_VALUES` no longer lists TE: `SHRINK_K` TE 2 and `PREV_W` TE 0.625 are out, five values stay on
(`PREV_W` RB 0.3125, `PPC_PPT` RB x0.75, `COND_K` WR 0.75, `COND_CORE` WR x1.25, `PART_N` WR 12). A sixth arm (H) was
rebuilt from the rows up with that code: store, champion walk, matrices and all three walk-forward files. Served
number against the rebuild with both switches off:

| | Served MAE | Seasons won or tied | 2026 | Targeted rows | Pick-right, all / close pairs | `protocol.verdict` |
|---|---|---|---|---|---|---|
| WR | 4.4546 → 4.4544, **+0.005%** (z +0.27) | 4 of 6 | +0.07% (z +1.4) | +0.02% (z +0.5, 4,438 rows) | 59.11% → 59.17% / 54.93% → 55.06% | sound |
| TE | 2.9378 → 2.9372, **+0.022%** (z +1.09) | 4 of 6 | -0.03% (z -0.8) | +0.01% (z +0.2, 2,882 rows) | 60.51% → 60.57% / 57.28% → 57.38% | sound |
| RB | 4.4471 → 4.4472, **-0.002%** (z -0.09) | 2 of 6 | -0.00% (z -0.0) | +0.07% (z +1.2, 2,285 rows) | 59.22% → 59.19% / 54.31% → 54.24% | sound |

- **TE is exactly the split-alone number**: against the split-alone arm every row is equal (largest difference 0.00).
- **WR is exactly the seven-value build's** (largest difference 0.00): a TE value touches no WR row.
- **RB after the refit**: against the seven-value build, mean |move| 0.0005 points, largest 0.03 (the pooled member H5
  reads TE rows); MAE equal to four decimals.
- All three pass the sound path (pooled, 2026 and targeted-rows z all at or above -1).
- Exports as of 2026 Week 16 refitted in the worktree from these files and accepted by the live loader
  (`train_weekly.py _step verify`: all three loaded, no log line, registry unchanged).
- **A mistake caught on the way.** The first rebuild of this arm moved the packs a second time (`rows.py` took the
  tree's own packs, which by then carried the split), which showed as TE not matching the split-alone arm. `rows.py`
  now takes the pre-split packs as an explicit argument and refuses the tree's own; the arm was rebuilt from
  scratch, its packs are byte-equal to the committed ones, and the numbers above are from that rebuild. No other arm
  was affected (they were built before the packs were committed).

Week 15 of 2026, switches off against this build (the walk-forward file's own Week 15):

```
RB 2026 Week 15: 91 graded rows; mean |move| 0.045, on the week's top rows 0.036; moved 0.3+ 0, 0.5+ 0; MAE 3.749 -> 3.749
  Ronnie Rivers (LA): 4.22 -> 4.42 (+0.20), scored 2.7
  Kaytron Allen (MIA): 3.56 -> 3.40 (-0.16), scored 0.7
  Justice Hill (BAL): 8.19 -> 8.04 (-0.15), scored 13.0
  Alvin Kamara (NO): 2.47 -> 2.34 (-0.13), scored 1.9
  Tyler Badie (DEN): 3.50 -> 3.63 (+0.13), scored 4.4
  Audric Estime (NO): 4.79 -> 4.67 (-0.13), scored 23.3

WR 2026 Week 15: 148 graded rows; mean |move| 0.076, on the week's top rows 0.119; moved 0.3+ 2, 0.5+ 1; MAE 4.839 -> 4.835
  Mike Evans (SF): 11.15 -> 11.71 (+0.56), scored 16.6
  Ja'Marr Chase (CIN): 20.81 -> 21.12 (+0.30), scored 28.1
  Quentin Johnston (LAC): 7.80 -> 7.50 (-0.30), scored 12.2
  Ladd McConkey (LAC): 11.10 -> 10.81 (-0.29), scored 4.3
  Chris Olave (NO): 14.31 -> 14.57 (+0.26), scored 22.4
  Matthew Golden (GB): 15.24 -> 15.02 (-0.22), scored 8.4

TE 2026 Week 15: 99 graded rows; mean |move| 0.022, on the week's top rows 0.035; moved 0.3+ 0, 0.5+ 0; MAE 2.548 -> 2.547
  Travis Kelce (KC): 11.36 -> 11.25 (-0.10), scored 11.2
  Chig Okonkwo (WAS): 7.54 -> 7.44 (-0.10), scored 1.9
  Bauer Sharp (TB): 0.82 -> 0.92 (+0.09), scored 1.4
  David Njoku (LAC): 4.94 -> 4.85 (-0.09), scored 10.8
  Harold Fannin Jr. (CLE): 10.90 -> 10.82 (-0.07), scored 19.4
  Evan Engram (DEN): 4.60 -> 4.53 (-0.07), scored 5.0
```

Raw output:

```
### WR both: A -> H; rows 13479, targeted 4438, vol moved 0.05+ 2444
served MAE: 4.4546 -> 4.4544, +0.005% (z +0.27); won/tied 4/6; seasons +0.04 -0.07 +0.03 -0.05 +0.02 +0.07; 2026 +0.07% (z +1.4)
targeted rows: +0.02% (z +0.5, n 4438); vol-moved rows: +0.06% (z +1.0, n 2444); first four games: +0.03% (z +0.9, n 3941); top rows: +0.04% (z +1.0, n 2376); the Base member alone: +0.05% (z +2.0, n 13068)
pick-right (pairwise.py, A's top 36 a week): 59.11% -> 59.17% (62370 pairs); close 54.93% (39285) -> 55.06% (39206); close calls (rainx) 53.55% -> 53.67% (42997 pairs)
moves: mean |move| 0.0737, largest 0.92, rows moved 0.5+ 27
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): +0.27, +1.35, +0.54; all >= -1: True
### TE both: A -> H; rows 8084, targeted 2882, vol moved 0.05+ 1239
served MAE: 2.9378 -> 2.9372, +0.022% (z +1.09); won/tied 4/6; seasons +0.02 +0.06 -0.03 +0.04 +0.06 -0.03; 2026 -0.03% (z -0.8)
targeted rows: +0.01% (z +0.2, n 2882); vol-moved rows: +0.03% (z +0.5, n 1239); first four games: +0.00% (z +0.1, n 2763); top rows: +0.03% (z +0.8, n 1188); the Base member alone: +0.01% (z +0.7, n 7801)
pick-right (pairwise.py, A's top 12 a week): 60.51% -> 60.57% (6534 pairs); close 57.28% (4724) -> 57.38% (4718); close calls (rainx) 54.45% -> 54.48% (12810 pairs)
moves: mean |move| 0.0361, largest 0.37, rows moved 0.5+ 0
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): +1.09, -0.78, +0.16; all >= -1: True
### RB both: A -> H; rows 7967, targeted 2285, vol moved 0.05+ 0
served MAE: 4.4471 -> 4.4472, -0.002% (z -0.09); won/tied 2/6; seasons -0.05 -0.01 +0.04 +0.09 -0.07 -0.00; 2026 -0.00% (z -0.0)
targeted rows: +0.07% (z +1.2, n 2285); vol-moved rows: n/a; first four games: +0.07% (z +1.2, n 2285); top rows: +0.01% (z +0.2, n 2376); the Base member alone: +0.03% (z +0.9, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.22% -> 59.19% (27324 pairs); close 54.31% (14663) -> 54.24% (14688); close calls (rainx) 53.93% -> 53.81% (19092 pairs)
moves: mean |move| 0.0670, largest 1.07, rows moved 0.5+ 13
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): -0.09, -0.04, +1.21; all >= -1: True
TE H against split-alone arm B: served MAE: 2.9372 -> 2.9372, +0.000% (z +0.00); won/tied 6/6; seasons +0.00 +0.00 +0.00 +0.00 +0.00 +0.00; 2026 +0.00% (z +0.0)
TE H against split-alone arm B: moves: mean |move| 0.0000, largest 0.00, rows moved 0.5+ 0
WR H against the seven-value build F: served MAE: 4.4544 -> 4.4544, +0.000% (z +0.00); won/tied 6/6; seasons +0.00 +0.00 +0.00 +0.00 +0.00 +0.00; 2026 +0.00% (z +0.0)
WR H against the seven-value build F: moves: mean |move| 0.0000, largest 0.00, rows moved 0.5+ 0
RB H against the seven-value build F: served MAE: 4.4472 -> 4.4472, -0.000% (z -0.24); won/tied 5/6; seasons +0.00 +0.00 +0.00 +0.00 +0.00 -0.00; 2026 -0.00% (z -0.2)
RB H against the seven-value build F: moves: mean |move| 0.0005, largest 0.03, rows moved 0.5+ 0
```

Everything below is the first round (seven values), kept as measured.

## Results first

Served number (recipe, walk-forward shift, lean to the Base model), rolling origin 2021-26, every graded row, paired
row by row against a rebuild of the same raw files with both switches off, SEs clustered by team-game. Pick-right:
`scripts/pairwise.py` on the control's top 36 WR / 12 TE / 24 RB of each week; close pairs = numbers within 3 points.
Targeted rows: the split's are the rows whose volume number (`vol`) moved 0.05+ points; R4's the player's first four
games of the season; both: either.

### WR
| Change (against the rebuild with both off) | Served MAE, all rows | 2026 | Targeted rows | Pick-right | Close pairs | `protocol.verdict` |
|---|---|---|---|---|---|---|
| Share split alone | 4.4546 → 4.4555, **-0.020%** (z -1.37), 2 of 6 seasons | -0.03% (z -0.5) | -0.00% (z -0.1, 2,444 rows) | 59.11% → 59.13% | 54.93% → 54.94% | **no path** (a z under -1) |
| R4 alone | 4.4546 → 4.4553, **-0.015%** (z -0.76), 1 of 6 seasons | -0.01% (z -0.2) | +0.05% (z +1.2, 3,941 rows) | 59.11% → 59.10% | 54.93% → 54.93% | sound |
| Both (the build) | 4.4546 → 4.4544, **+0.005%** (z +0.27), 4 of 6 seasons | +0.07% (z +1.4) | +0.02% (z +0.5, 4,438 rows) | 59.11% → 59.17% | 54.93% → 55.06% | sound |

### TE
| Change (against the rebuild with both off) | Served MAE, all rows | 2026 | Targeted rows | Pick-right | Close pairs | `protocol.verdict` |
|---|---|---|---|---|---|---|
| Share split alone | 2.9378 → 2.9372, **+0.022%** (z +1.09), 4 of 6 seasons | -0.03% (z -0.8) | +0.03% (z +0.5, 1,239 rows) | 60.51% → 60.57% | 57.28% → 57.38% | sound |
| R4 alone | 2.9378 → 2.9395, **-0.059%** (z -2.36), 1 of 6 seasons | +0.04% (z +0.8) | -0.09% (z -1.7, 2,763 rows) | 60.51% → 60.57% | 57.28% → 57.41% | **no path** (a z under -1) |
| Both (the build) | 2.9378 → 2.9390, **-0.040%** (z -1.51), 2 of 6 seasons | +0.01% (z +0.3) | -0.01% (z -0.1, 2,882 rows) | 60.51% → 60.60% | 57.28% → 57.48% | **no path** (a z under -1) |

### RB
| Change (against the rebuild with both off) | Served MAE, all rows | 2026 | Targeted rows | Pick-right | Close pairs | `protocol.verdict` |
|---|---|---|---|---|---|---|
| Share split alone, RB on (targets from game 4, carries from 6) | 4.4471 → 4.4478, **-0.014%** (z -1.12), 2 of 6 seasons | +0.03% (z +0.9) | -0.00% (z -0.2, 3,961 rows) | 59.22% → 59.21% | 54.31% → 54.28% | sound (a z under -1) |
| R4, RB's split off (the build; WR/TE split reaches RB only through the pooled member H5) | 4.4471 → 4.4472, **-0.002%** (z -0.08), 2 of 6 seasons | -0.00% (z -0.0) | +0.07% (z +1.2, 2,285 rows) | 59.22% → 59.19% | 54.31% → 54.24% | sound |
| R4 alone (arm C) | not run | | | | | |

**What this says**

- **Every move is small.** The largest pooled change is 0.06% of the error (TE, R4), about 0.002 points a row. The
  mean served number moves 0.04 to 0.07 points. Pick-right is level or slightly up everywhere (at most +0.20 points of
  a per cent on close pairs, TE).
- **WR, the build (both on): sound path.** Level (+0.005%), 2026 +0.07% (z 1.4), close pairs 54.93% → 55.06%.
  Each change alone is slightly negative at WR (split -0.020%, z -1.4, which misses the z ≥ -1 bar on its own; R4
  -0.015%, z -0.8), and the split measured on top of R4 is +0.020% (z +1.3): the split's sign flips with what it is
  added to, so at WR a single rebuild's noise is about 0.02% (z about 1.3).
- **TE, the build (both on): does NOT pass the sound path.** -0.040% (z -1.5), 2 of 6 seasons; 2026 +0.01%. The
  cause is R4, not the split: R4 alone at TE is -0.059% (z -2.4, 1 of 6 seasons, first four games -0.09%, z -1.7),
  and it shows in both pairs that differ by R4 (alone -0.059%; on top of the split -0.062%). The split alone at TE
  is +0.022% (z +1.1) and passes. The Base model itself is level at TE with R4 (+0.01%, z 0.6), as the research
  found; the loss is in the Blend's members, which read the changed fields (`om_shr` and the store's `p_lvl_*`,
  `p_form_*`, now on TE's `SHRINK_K` 2 and `PREV_W` 0.625).
- **RB, the build (R4, RB's split off): sound path.** Level (-0.002%, z -0.1), first four games +0.07% (z 1.2).
- **RB's split (the owed check, below): level to slightly negative on MAE, slightly positive on pick-right, 2026 up.**

**Decided (see "Final build" above): TE's two values are out.** As first built, the build followed the option card: all seven R4 values on. TE's two values
(`SHRINK_K` TE 2, `PREV_W` TE 0.625) cost the served TE number 0.06% (z -2.4) on this rebuild, which is under the
sound path's bar. The alternative is to take TE out of `own_model.R4_VALUES` (five values stay on): TE's fields and
store columns are then the split-alone ones, measured above at +0.022% (z +1.1, sound), and WR's and RB's numbers do
not change (a TE value touches TE rows only; RB's pooled member H5 reads TE rows and would be refitted). That needs
TE's walk-forward file and export taken from the split-alone rebuild (kept in the scratch folder, arm B) or one more
TE rebuild (about 15 minutes), not a new round. Nothing here is live until the merge and the `blend-train` push.

## RB's share split on three tree seeds (owner: "check RB")

The build (WR/TE split + R4) against the same with RB in `SHARE_SPLIT_POS` (targets 0.75 season from the 4th healthy
game, carries 0.35 from the 6th). Seed = the tree member's LightGBM seed (`train_blend.fit_m1` fixes 1; M1 is in
every season's RB family). Seeds 2 and 3 refit M1 (with L2 and A4, which its scorer needs) on each arm's own seed-1
file; L3, H1 and H5 have no seed and are the seed-1 fits.

| Tree seed | Served MAE, build → build + RB split | 2026 | Rows whose volume number moved | First four games | Top 24 | Pick-right | Close pairs | Sound-path z all ≥ −1 |
|---|---|---|---|---|---|---|---|---|
| 1 | 4.4472 → 4.4476, **-0.009%** (z -0.65), 1 of 6 | +0.06% (z +1.9) | +0.00% (z +0.2) | -0.04% (z -1.4) | -0.02% (z -1.1) | 59.38% → 59.46% | 54.37% → 54.52% | yes |
| 2 | 4.4468 → 4.4472, **-0.008%** (z -0.62), 3 of 6 | +0.02% (z +0.7) | +0.00% (z +0.3) | -0.02% (z -0.9) | -0.02% (z -1.1) | 59.32% → 59.31% | 54.50% → 54.44% | yes |
| 3 | 4.4470 → 4.4471, **-0.002%** (z -0.15), 3 of 6 | +0.07% (z +2.2) | +0.00% (z +0.1) | +0.01% (z +0.5) | -0.01% (z -0.6) | 59.25% → 59.27% | 54.39% → 54.42% | yes |

Mean of the 3 seeds: -0.006% of the served error; pooled z from -0.65 to -0.15; 2026 z from +0.7 to +2.2.

- seed noise F seed1->seed2: served MAE: 4.4472 -> 4.4468, +0.009% (z +0.83); won/tied 3/6; seasons -0.01 -0.01 +0.02 -0.03 +0.04 +0.05; 2026 +0.05% (z +1.8)
- seed noise F seed1->seed2: moves: mean |move| 0.0283, largest 0.38, rows moved 0.5+ 0

- **Reading.** On all three seeds RB's split passes the sound path (pooled, 2026 and targeted-rows z all at or
  above -1) and is level on MAE: -0.009%, -0.008%, -0.002% (mean -0.006%, about 0.0003 points a row), with 2026 up
  on every seed (+0.02% to +0.07%). Pick-right moves +0.08, -0.01, +0.02 points of a per cent. The same arm refitted
  on another seed moves by as much (+0.009%, z 0.8, line above), so the split's effect on served points is inside a
  seed's noise: nothing gained, nothing clearly lost. Without R4 (split alone, seed 1, first table) it reads
  -0.014% (z -1.1 row-pooled; `protocol.verdict` still returns the sound path).
- RB's split is **not** in the build (`SHARE_SPLIT_POS = ("WR", "TE")`): the owner's card says check first. The share
  itself is better with it (RB target share +2.79% of the share error, z 6.4; carries +0.80%,
  `research_share_games.md`). Turning it on needs RB's rows, store and walk-forward file from the build + RB arm
  (kept in the scratch folder, arm G, seed 1) or a rebuild, with the packs' RB rows moved the same way.

## Replay: Week 15 of 2026, before and after

The cache (and with it every saved build state) was lost with the machine, so the replay is the walk-forward
file's own Week 15: the export as of Week 15 scoring that week's rows, which is what a Week 15 build served
(`train_blend.extend`), switches off against the build. Offline. A live board build of the current week was not
run (two cold builds, minutes apart on live statuses, would not be a clean pair).

```
== replay week 15, A (off) -> F (WR/TE split + R4)

RB 2026 Week 15: 91 graded rows; mean |move| 0.046, on the week's top rows 0.038; moved 0.3+ 0, 0.5+ 0; MAE 3.749 -> 3.749
  Ronnie Rivers (LA): 4.22 -> 4.39 (+0.18), scored 2.7
  Justice Hill (BAL): 8.19 -> 8.02 (-0.17), scored 13.0
  Kaytron Allen (MIA): 3.56 -> 3.40 (-0.16), scored 0.7
  Audric Estime (NO): 4.79 -> 4.65 (-0.14), scored 23.3
  Alvin Kamara (NO): 2.47 -> 2.34 (-0.13), scored 1.9
  Tyler Badie (DEN): 3.50 -> 3.62 (+0.12), scored 4.4

WR 2026 Week 15: 148 graded rows; mean |move| 0.076, on the week's top rows 0.119; moved 0.3+ 2, 0.5+ 1; MAE 4.839 -> 4.835
  Mike Evans (SF): 11.15 -> 11.71 (+0.56), scored 16.6
  Ja'Marr Chase (CIN): 20.81 -> 21.12 (+0.30), scored 28.1
  Quentin Johnston (LAC): 7.80 -> 7.50 (-0.30), scored 12.2
  Ladd McConkey (LAC): 11.10 -> 10.81 (-0.29), scored 4.3
  Chris Olave (NO): 14.31 -> 14.57 (+0.26), scored 22.4
  Matthew Golden (GB): 15.24 -> 15.02 (-0.22), scored 8.4

TE 2026 Week 15: 99 graded rows; mean |move| 0.034, on the week's top rows 0.072; moved 0.3+ 0, 0.5+ 0; MAE 2.548 -> 2.548
  Trey McBride (ARI): 12.32 -> 12.12 (-0.20), scored 13.1
  Isaiah Likely (NYG): 11.41 -> 11.28 (-0.13), scored 4.0
  Brock Bowers (LV): 12.42 -> 12.30 (-0.13), scored 21.0
  Evan Engram (DEN): 4.60 -> 4.48 (-0.12), scored 5.0
  Mike Gesicki (CIN): 6.02 -> 5.91 (-0.11), scored 0.0
  Theo Johnson (NYG): 1.19 -> 1.10 (-0.09), scored 0.0
```

## What was rebuilt

1. **Raw cache** from scratch: the 2026 sources (the job's `refresh`), every source the feature store reads for
   2020-26 (cold `features_store build`, 16 minutes), blend-train's stores as the job restores them
   (`restore-store`: frozen grid choices, defensive-rate aggregates, RB family picks), the ledger's rank scrapes.
2. **The champion's rows.** `matrix.py build 2020-2026` twice from the same raw files, the split off and on.
   2026's weekly row files: the on rows at WR/TE. Finished seasons: the committed packs
   (`data/training/rows_2020..2025.json.gz`) with, on WR/TE rows only, every packed number that differs between the
   two regenerations moved by (on - off): `vol`, `vacated`, `cov_edge`, `qb_good_pts`, `qb_vol_pts`, `qb_up_pts`
   (535 to 1,036 WR/TE rows a season). The off regeneration reproduces the packs' `vol` to rounding (median
   difference 0.0003 to 0.0006 points, 95th percentile under 0.01), so the move is exact; nothing else in a pack
   changes. The 2026 row files were written by `matrix.week_rows` from today's raw files, as a board build writes
   them (the board's own cache was lost).
3. **Per arm** (five code copies in the scratch folder: off; split alone on all three positions; R4 alone; the
   build; the build + RB split): the store's legacy group (and the player group under R4, which now reads
   `own_model.r4`), labels, the champion's walk-forward numbers (`setup_champ.py`: `champ.json.gz`, `bm_*`), the
   three matrices, then each position's walk-forward file week by week from 2021 Week 2 to 2026 Week 15: WR and TE
   by `train_blend.extend` from an empty file (98 weekly refits each), RB by `blendrb/rebuild_rb.py` (L2, L3, H1, A4,
   M1 and H5 refitted; RB's 2021-24 families hold three members with no exporter, A3, H3 and L5, kept as published
   in every arm, so 2021-24 RB differences are slightly understated).
4. **Exports** as of 2026 Week 16 from the build's files (`train_blend current`), accepted by the live loader
   (`verify`), in `data/models/blend_RB|WR|TE/`.
5. **Player-effect research, banded rule and pack** re-run under version 19 (the shadow challengers' evidence).

Champion (Base) walk, served rows 2021-26: RB 4.4871 → 4.4869 (split, all three) ; WR 4.4633 level; TE 2.9627 →
2.9624 (split), 2.9619 (the build).

## Code

- `own_model.FIELDS_VERSION` 19. `model.SHARE_SPLIT_TUNED = True`, `SHARE_SPLIT_POS = ("WR", "TE")`;
  `SEASON_SHARE_BY_GAMES` and `SEASON_CARRY_BY_GAMES` unchanged (RB's values wait). `own_model.DERIVED_R4 = True`
  (five values: TE's two were dropped after this round, see "Final build"). `blend_model.STARTER_W_POS = ()` unchanged (WR's 5x weight stays off).
- `fsg/player.py`: `_level_form` reads `own_model.r4("PREV_W", pos)` and `r4("SHRINK_K", pos)`, so the store's
  `p_lvl_shr` and `p_form_*` use the same values as the champion's `om_*` fields.
- Not touched: `index.html`, `build_board.py`, `league_sim.py`, `keepers*`, `play_calib.py`, `plays_hurt.py`,
  `BACKLOG.md`.

## Tests

`tests/test_share_split.py` (shipped: on, WR and TE only, a back unchanged; off and on arithmetic by patching),
`tests/test_derived_r4.py` (shipped: on, at version 19+; the store's reads go through `r4`; off/on by patching),
`tests/test_offline.py` rule 1 (the split by games), `tests/test_share_part.py`, and the version pins
(`test_fs_champ`, `test_own_model`, `test_rain_switch`: 19, and a version 18 file refused by the existing tag check).
Gate and docs check: see the hand-over.

## After the merge: what goes to blend-train (the owner approves the push)

Merge first (main's code must be at version 19 before the stores arrive). Then, from this worktree,
`python3 scripts/dev/train_weekly.py save-store <a checkout of origin/blend-train>`, commit, push. Against
blend-train's head (d1f10d8, fetched again after the final build) that changes exactly these 30 files (8.2 MB tree; everything else there is unchanged:
`fstore/lb_2020..2025`, `facts/defrates_pbp_*`, `bakeoff/E3/RB_2026_final.npz`, `last_run.json`):

```
bakeoff/champ.json.gz
fstore/bm_2020.jsonl.gz
fstore/bm_2021.jsonl.gz
fstore/bm_2022.jsonl.gz
fstore/bm_2023.jsonl.gz
fstore/bm_2024.jsonl.gz
fstore/bm_2025.jsonl.gz
fstore/bm_2026.jsonl.gz
fstore/lb_2026.jsonl.gz
models/blend_RB/A4.json
models/blend_RB/H5.json
models/blend_RB/L2.json
models/blend_RB/L3.json
models/blend_RB/M1.json
models/blend_RB/R3m.json
models/blend_RB/champ.json
models/blend_RB/export.json
models/blend_TE/L2.json
models/blend_TE/M1.json
models/blend_TE/R3m.json
models/blend_TE/champ.json
models/blend_TE/export.json
models/blend_WR/L2.json
models/blend_WR/M1.json
models/blend_WR/R3m.json
models/blend_WR/champ.json
models/blend_WR/export.json
wf/RB.json.gz
wf/TE.json.gz
wf/WR.json.gz
```

Then dispatch `train_blend.yml` once with `force: true` for Week 15 (it rebuilds the 2026 store parts and rows from
the board's own cache and refits), before Tuesday's run. Until the push the board serves main's `data/models`
(this branch's exports as of Week 16, version 19).

## Open

- **TE and R4** (above): the owner's call.
- RB "R4 alone" (arm C) was queued last; the build's RB number is R4 with RB's split off, which differs from it only
  through the pooled member H5.
- One seed for WR and TE. WR's split-alone and on-top-of-R4 readings differ by 0.04% with opposite signs, which
  sizes a rebuild's noise there; TE's R4 loss is 1.5 to 2 times that and repeats in both pairs.
- Full check after four graded weeks, as for every adopted change.

## Raw output (`score.py pair`)

```
### WR split: A -> B; rows 13479, targeted 2444, vol moved 0.05+ 2444
served MAE: 4.4546 -> 4.4555, -0.020% (z -1.37); won/tied 2/6; seasons +0.01 -0.02 +0.05 -0.10 -0.03 -0.03; 2026 -0.03% (z -0.5)
targeted rows: -0.00% (z -0.1, n 2444); vol-moved rows: -0.00% (z -0.1, n 2444); first four games: -0.01% (z -0.4, n 3941); top rows: -0.02% (z -0.7, n 2376); the Base member alone: +0.00% (z +0.1, n 13068)
pick-right (pairwise.py, A's top 36 a week): 59.11% -> 59.13% (62370 pairs); close 54.93% (39285) -> 54.94% (39230); close calls (rainx) 53.55% -> 53.61% (42997 pairs)
moves: mean |move| 0.0490, largest 0.67, rows moved 0.5+ 3
protocol.verdict: no path: pooled worse beyond noise (z -1.4); sound-path z (pooled, 2026, targeted): -1.37, -0.52, -0.05; all >= -1: False
### WR r4: A -> C; rows 13479, targeted 3941, vol moved 0.05+ 0
served MAE: 4.4546 -> 4.4553, -0.015% (z -0.76); won/tied 1/6; seasons -0.02 -0.01 +0.03 -0.06 -0.03 -0.01; 2026 -0.01% (z -0.2)
targeted rows: +0.05% (z +1.2, n 3941); vol-moved rows: n/a; first four games: +0.05% (z +1.2, n 3941); top rows: -0.02% (z -0.6, n 2376); the Base member alone: +0.05% (z +2.0, n 13068)
pick-right (pairwise.py, A's top 36 a week): 59.11% -> 59.10% (62370 pairs); close 54.93% (39285) -> 54.93% (39245); close calls (rainx) 53.55% -> 53.55% (42997 pairs)
moves: mean |move| 0.0714, largest 1.01, rows moved 0.5+ 22
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): -0.76, -0.21, +1.22; all >= -1: True
### WR both: A -> F; rows 13479, targeted 4438, vol moved 0.05+ 2444
served MAE: 4.4546 -> 4.4544, +0.005% (z +0.27); won/tied 4/6; seasons +0.04 -0.07 +0.03 -0.05 +0.02 +0.07; 2026 +0.07% (z +1.4)
targeted rows: +0.02% (z +0.5, n 4438); vol-moved rows: +0.06% (z +1.0, n 2444); first four games: +0.03% (z +0.9, n 3941); top rows: +0.04% (z +1.0, n 2376); the Base member alone: +0.05% (z +2.0, n 13068)
pick-right (pairwise.py, A's top 36 a week): 59.11% -> 59.17% (62370 pairs); close 54.93% (39285) -> 55.06% (39206); close calls (rainx) 53.55% -> 53.67% (42997 pairs)
moves: mean |move| 0.0737, largest 0.92, rows moved 0.5+ 27
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): +0.27, +1.35, +0.54; all >= -1: True
### TE split: A -> B; rows 8084, targeted 1239, vol moved 0.05+ 1239
served MAE: 2.9378 -> 2.9372, +0.022% (z +1.09); won/tied 4/6; seasons +0.02 +0.06 -0.03 +0.04 +0.06 -0.03; 2026 -0.03% (z -0.8)
targeted rows: +0.03% (z +0.5, n 1239); vol-moved rows: +0.03% (z +0.5, n 1239); first four games: +0.00% (z +0.1, n 2763); top rows: +0.03% (z +0.8, n 1188); the Base member alone: +0.01% (z +0.7, n 7801)
pick-right (pairwise.py, A's top 12 a week): 60.51% -> 60.57% (6534 pairs); close 57.28% (4724) -> 57.38% (4718); close calls (rainx) 54.45% -> 54.48% (12810 pairs)
moves: mean |move| 0.0361, largest 0.37, rows moved 0.5+ 0
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): +1.09, -0.78, +0.50; all >= -1: True
### TE r4: A -> C; rows 8084, targeted 2763, vol moved 0.05+ 0
served MAE: 2.9378 -> 2.9395, -0.059% (z -2.36); won/tied 1/6; seasons -0.08 -0.10 -0.12 -0.05 -0.03 +0.04; 2026 +0.04% (z +0.8)
targeted rows: -0.09% (z -1.7, n 2763); vol-moved rows: n/a; first four games: -0.09% (z -1.7, n 2763); top rows: -0.04% (z -0.7, n 1188); the Base member alone: +0.01% (z +0.6, n 7801)
pick-right (pairwise.py, A's top 12 a week): 60.51% -> 60.57% (6534 pairs); close 57.28% (4724) -> 57.41% (4724); close calls (rainx) 54.45% -> 54.50% (12810 pairs)
moves: mean |move| 0.0469, largest 0.41, rows moved 0.5+ 0
protocol.verdict: no path: pooled worse beyond noise (z -2.3); worse on the rows it targets (z -1.6775847638385548, n 2763); sound-path z (pooled, 2026, targeted): -2.36, +0.77, -1.68; all >= -1: False
### TE both: A -> F; rows 8084, targeted 2882, vol moved 0.05+ 1239
served MAE: 2.9378 -> 2.9390, -0.040% (z -1.51); won/tied 2/6; seasons +0.00 -0.02 -0.14 -0.05 -0.04 +0.01; 2026 +0.01% (z +0.3)
targeted rows: -0.01% (z -0.1, n 2882); vol-moved rows: +0.05% (z +0.6, n 1239); first four games: -0.00% (z -0.1, n 2763); top rows: +0.06% (z +1.1, n 1188); the Base member alone: +0.03% (z +1.1, n 7801)
pick-right (pairwise.py, A's top 12 a week): 60.51% -> 60.60% (6534 pairs); close 57.28% (4724) -> 57.48% (4741); close calls (rainx) 54.45% -> 54.56% (12810 pairs)
moves: mean |move| 0.0487, largest 0.38, rows moved 0.5+ 0
protocol.verdict: no path: pooled worse beyond noise (z -1.49); sound-path z (pooled, 2026, targeted): -1.51, +0.25, -0.13; all >= -1: False
### RB split: A -> B; rows 7967, targeted 3961, vol moved 0.05+ 3961
served MAE: 4.4471 -> 4.4478, -0.014% (z -1.12); won/tied 2/6; seasons -0.00 -0.02 -0.03 +0.01 -0.06 +0.03; 2026 +0.03% (z +0.9)
targeted rows: -0.00% (z -0.2, n 3961); vol-moved rows: -0.00% (z -0.2, n 3961); first four games: -0.01% (z -0.5, n 2285); top rows: -0.02% (z -1.1, n 2376); the Base member alone: +0.00% (z +0.3, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.22% -> 59.21% (27324 pairs); close 54.31% (14663) -> 54.28% (14654); close calls (rainx) 53.93% -> 53.98% (19092 pairs)
moves: mean |move| 0.0362, largest 0.47, rows moved 0.5+ 0
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): -1.12, +0.90, -0.24; all >= -1: False
### RB both: A -> F; rows 7967, targeted 2285, vol moved 0.05+ 0
served MAE: 4.4471 -> 4.4472, -0.002% (z -0.08); won/tied 2/6; seasons -0.05 -0.01 +0.04 +0.09 -0.07 -0.00; 2026 -0.00% (z -0.0)
targeted rows: +0.07% (z +1.2, n 2285); vol-moved rows: n/a; first four games: +0.07% (z +1.2, n 2285); top rows: +0.01% (z +0.2, n 2376); the Base member alone: +0.03% (z +0.9, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.22% -> 59.19% (27324 pairs); close 54.31% (14663) -> 54.24% (14692); close calls (rainx) 53.93% -> 53.80% (19092 pairs)
moves: mean |move| 0.0670, largest 1.07, rows moved 0.5+ 13
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): -0.08, -0.02, +1.21; all >= -1: True
### RB rbsplit: F -> G; rows 7967, targeted 3961, vol moved 0.05+ 3961
served MAE: 4.4472 -> 4.4476, -0.009% (z -0.65); won/tied 1/6; seasons -0.02 -0.04 -0.01 -0.01 -0.00 +0.06; 2026 +0.06% (z +1.9)
targeted rows: +0.00% (z +0.2, n 3961); vol-moved rows: +0.00% (z +0.2, n 3961); first four games: -0.04% (z -1.4, n 2285); top rows: -0.02% (z -1.1, n 2376); the Base member alone: -0.01% (z -0.4, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.38% -> 59.46% (27324 pairs); close 54.37% (14694) -> 54.52% (14637); close calls (rainx) 53.78% -> 53.97% (19114 pairs)
moves: mean |move| 0.0381, largest 0.49, rows moved 0.5+ 0
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): -0.65, +1.95, +0.18; all >= -1: True
### RB rbsplit: Fs2 -> Gs2; rows 7967, targeted 3961, vol moved 0.05+ 3961
served MAE: 4.4468 -> 4.4472, -0.008% (z -0.62); won/tied 3/6; seasons -0.00 -0.05 +0.00 +0.01 -0.02 +0.02; 2026 +0.02% (z +0.7)
targeted rows: +0.00% (z +0.3, n 3961); vol-moved rows: +0.00% (z +0.3, n 3961); first four games: -0.02% (z -0.9, n 2285); top rows: -0.02% (z -1.1, n 2376); the Base member alone: -0.01% (z -0.4, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.32% -> 59.31% (27324 pairs); close 54.50% (14647) -> 54.44% (14618); close calls (rainx) 53.91% -> 53.84% (19062 pairs)
moves: mean |move| 0.0351, largest 0.54, rows moved 0.5+ 1
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): -0.62, +0.72, +0.29; all >= -1: True
### RB rbsplit: Fs3 -> Gs3; rows 7967, targeted 3961, vol moved 0.05+ 3961
served MAE: 4.4470 -> 4.4471, -0.002% (z -0.15); won/tied 3/6; seasons +0.01 -0.03 -0.01 +0.00 -0.03 +0.07; 2026 +0.07% (z +2.2)
targeted rows: +0.00% (z +0.1, n 3961); vol-moved rows: +0.00% (z +0.1, n 3961); first four games: +0.01% (z +0.5, n 2285); top rows: -0.01% (z -0.6, n 2376); the Base member alone: -0.01% (z -0.4, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.25% -> 59.27% (27324 pairs); close 54.39% (14625) -> 54.42% (14602); close calls (rainx) 53.78% -> 53.77% (19070 pairs)
moves: mean |move| 0.0357, largest 0.45, rows moved 0.5+ 0
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): -0.15, +2.18, +0.12; all >= -1: True
```
