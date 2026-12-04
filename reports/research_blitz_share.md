# Does the defence's blitz decide who gets the targets? (phases 1 and 2, 4 Dec 2026)

Owner, 4 Dec: "The defense can dictate the offense. Vikings blitz a lot. Stats show when bryce is blitzed, he targets teteroa macmillan more. This is an example we need to investigate, find the best way to implement and then implement".

This is phase 1: the data and a descriptive check. Nothing here changes the model or the board.
- Script: `scripts/research_blitz_share.py` (numpy, offline).
- Tables: `reports/research_blitz_share_tables.json`.
- Phase 2 variants, registered before any test: `reports/registry/blitz_share_20261204.json`.

## Verdict

**No-go for the owner's mechanism as stated** (each QB's own blitz split to each receiver × the opponent's blitz rate). The example is real in his data. But once you move off the one pair the owner noticed, a QB–receiver blitz split has almost no persistent part beyond the receiver's role. The shift it would make is about 0.06 targets at the 90th percentile of receiver-weeks.

**Conditional, cheap go for one narrow variant (V1):** a position-level input, the opponent's point-in-time blitz rate (and that rate × his target share), fitted per position on top of `opp_allowed`.
- It models a measured effect: RB target share falls against blitz-heavy defences (z −2.7 point-in-time, −3.0 ex post).
- The expected gain is 0.00–0.05% of the error, so it can only pass on the sound-and-not-harmful path.
- It is worth one quick `own_model_exp.py` run. It is not worth a full check unless the quick result is level or better.

## 1. Data, point-in-time (the gate passes for blitz only)

| Source | Per play | Seasons | 2026 in season? | When published |
|---|---|---|---|---|
| nflverse `ftn_charting` | `n_blitzers`, `n_pass_rushers`, `n_defense_box`, play action, screen, out of pocket, `read_thrown` | 2022+ | **Yes, through Week 12** (asset updated 2 Dec 2026 06:00 UTC) | Weekly. 2026 Weeks 8–12 were pulled the Wednesday or Thursday after Monday night (4, 12, 18, 26 Nov, 2 Dec). Every row carries `date_pulled`. |
| nflverse `pbp_participation` | `number_of_pass_rushers`, `was_pressure`, `defense_man_zone_type`, `defense_coverage_type`, `route` | 2016+ (man/zone 2022+) | **No** (`pbp_participation_2026.csv` is a 404) | After the season (2025's file: 10 Feb 2026) |
| nflverse play-by-play | passer, targeted receiver, air yards, `qb_hit`, `sack`; no blitz, pressure or coverage | all | yes (Week 13 Thursday game already in, 4 Dec) | nightly |

- **Blitz** = `n_blitzers > 0`. It is almost always 5+ rushers: in 2026, 4 rushers gave 9,282 plays with 0 blitzers, 5 rushers 3,203 plays with 1, and 6 rushers 932 plays with 2.
  - About 46% of FTN rows are dropbacks charted with 3–11 rushers. The rest are runs and other plays (0 rushers).
  - 13–20k dropbacks a season join to play-by-play.
- **Point-in-time rule:** FTN Week w is usable from Week w+1 on. Thursday games use Week w−1 (LAG 2), because a Thursday pull can land after kickoff (Week 11 was pulled on 26 Nov, Thanksgiving).
  - Past seasons' `date_pulled` has been overwritten by re-pulls (2025: all September 2026), so a backtest can only assume the lag.
  - A live build should check `date_pulled` before kickoff.
- **Pressure and man/zone are not available in season.** They can only be prior-season inputs, and both fail as matchup inputs anyway (section 3).

## 2. Is the example real? Yes, in the raw data

Bryce Young's targeted attempts in games McMillan was targeted in (CAR, REG):

| Season | Blitzed: McMillan tgt / att | Share | Not blitzed | Share | Diff | z |
|---|---|---|---|---|---|---|
| 2025 | 42 / 123 | 34.1% (SE 4.3) | 68 / 319 | 21.3% (SE 2.3) | **+12.8 pp** | 2.6 |
| 2026 (Wk 1–12) | 33 / 112 | 29.5% (SE 4.3) | 60 / 253 | 23.7% (SE 2.7) | +5.8 pp | 1.1 |
| Pooled | 75 / 235 | 31.9% | 128 / 572 | 22.4% | **+9.5 pp (SE 3.5)** | 2.7 |

- **Vikings' blitz rate**, as a rank of 32:

  | Season | MIN | League | Rank |
  |---|---|---|---|
  | 2022 | 19.5% | 24.1% | 23rd |
  | 2023 | 52.5% | 27.3% | 1st |
  | 2024 | 44.1% | 29.2% | 2nd |
  | 2025 | 51.3% | 29.5% | 1st |
  | 2026 | **71.9%** | 31.1% | 1st |

  - In 2026 the Vikings blitzed 58–83% of dropbacks every week. That is the largest team-season deviation in the five seasons, more than 5 SD of team-season rates.
  - FTN counts any extra rusher, simulated pressures included. Flores's scheme rates especially high on that definition.
- **Selection:** this is one pair, picked because it stood out. Among the 144 qualifying QB–receiver half-season pairs, the observed SD of splits is 7.4 pp, and sampling noise alone is 6.8 pp. A z of 2.7 in one pair the owner noticed is roughly what the top few of ~150 pairs show by chance.
- **Live check, Week 13** (CAR at MIN, 6 Dec; history through FTN Week 12; MIN point-in-time rate 65.9% vs a league prior of 29.5%; Young's 33.2 targeted attempts a game; McMillan's base 8.35 targets):

  | Version | Δ McMillan targets | ≈ PPR |
  |---|---|---|
  | Raw split (+9.5 pp) | +1.15 | +2.0 |
  | Shrunk to the WR role (+5.8 pp) | +0.70 | +1.2 |
  | Shrunk to 0 with the pair SD (+4.0 pp) | +0.48 | +0.8 |

  This is the most extreme matchup in the data. It is about a 5–8% bump in his targets, and the typical row is a tenth of it (section 4).

## 3. Is it a general, stable signal?

**QB–receiver blitz split** (share when blitzed − share when not), 2022–26.
- **Within a season** (Weeks 1–9 vs 10–18): pairs with 25+ blitzed and 60+ unblitzed targeted attempts in each half.
- **Across seasons:** same QB and receiver, 40+ and 120+ attempts.
- **True SD** = √(covariance of the two noisy halves), with bootstrap SE.

| Split | Pairs | Observed SD | Noise SD | Half-to-half r | True SD | True SD after role |
|---|---|---|---|---|---|---|
| Blitz, within season | 144 | 7.4 pp | 6.8 pp | 0.15 | 2.8 pp (cov z 1.8) | **1.5 pp (z 0.5)** |
| Blitz, season to season | 400 | 5.3 pp | 4.3 pp | 0.19 | 2.3 pp (z 4.0) | n/a (includes role) |
| Pressure, within season (2022–25) | 181 | 8.2 pp | 7.9 pp | 0.27 | 4.3 pp (z 3.6) | 4.3 pp (z 3.7) |
| Man vs zone, within season (2022–25) | 190 | 8.1 pp | 6.9 pp | 0.15 | 3.1 pp | 0 |

- **Role** is position × aDOT band × base-share band, with leave-one-out group means. Role explains about 73% of the persistent blitz split (covariance 0.00081 → 0.00022).
- **What persists is the role:**

  | Position | Pairs | Mean split when blitzed |
  |---|---|---|
  | WR | 83 | +2.2 pp (SE 0.6) |
  | TE | 30 | −0.9 pp (SE 0.8) |
  | RB | 31 | **−4.4 pp (SE 0.8)** |

  Backs stay in to block. "Hot reads" go to receivers, not to backs.
- **By season,** the within-season reliability was 0.07, 0.34, 0.12 and 0.27 (2022–25); 2026 has too few second-half games.
- **Pressure splits do persist pair by pair** (4.3 pp, unchanged by role: checkdowns go to RBs +2.5 pp, WRs −2.0 pp). But they can't be used as a matchup input: a defence's pressure rate can't be predicted week to week (below), and pressure is published only after the season.

**Defences** (team-week rates; the point-in-time prediction is earlier weeks this season, shrunk to last season's rate with 150 dropbacks):

| Rate | League | True SD, team-season | Split-half r (odd/even weeks) | Season-to-season r | Point-in-time R² of this week (ceiling) |
|---|---|---|---|---|---|
| Blitz (FTN) | 24–31% (rising) | 7.5 pp (94% signal) | 0.78 | 0.58 | **0.22** (0.64) |
| Pressure (participation) | 29–31% | 3.1 pp | 0.45 | 0.43 | −0.01 (0.41) |
| Man (participation) | 29–49% by season (labelling drift) | 11.3 pp | 0.89 | 0.02 | 0.30 (0.76) |

- **Blitz** is a stable, predictable team trait: an SD of 6.5 pp point-in-time against 12.3 pp ex post. Pressure is not.
- **Man rate** is stable within a season but resets across seasons. The league level also moves by season, and the data comes after the season, which matches `cov_edge` never being adopted.

## 4. Rough size of the effect

Receiver-weeks 2023–26 (12,462 rows; pairs with 5+ blitzed and 10+ unblitzed earlier attempts):
- Δ targets = shrunk pair split × (opponent point-in-time blitz rate − league) × the QB's targeted attempts.
- Points = Δ targets × his PPR per target (shrunk to 1.75).

| Shrinkage | Median abs Δtgt | p90 | p99 | Rows > 1 target | Rows > 0.5 PPR | Rows > 0.25 PPR |
|---|---|---|---|---|---|---|
| Role mean + pair (τ 3.3 pp, upper bound) | 0.013 | 0.062 | 0.167 | 0% | 0.2% | 1.6% |
| To 0, τ 4.2 pp (upper bound) | 0.015 | 0.069 | 0.183 | 0% | 0.2% | 2.3% |
| To 0, τ 2.8 pp (point estimate) | 0.010 | 0.045 | 0.127 | 0% | 0.03% | 0.7% |
| Raw, unshrunk (noise) | 0.033 | 0.174 | 0.552 | 0.1% | 4.3% | 13.4% |

**Ex-post signal check** (descriptive, not an adoption test). This is the slope of actual targets over his base share on the predicted shift, clustered by game.
- The role-shrunk version gives +0.72 (SE 0.53; ideal 1.0). Using the blitz rate the defence actually showed in the game gives +0.13 (SE 0.30).
- By position: WR +0.78 (SE 0.78), TE −0.07, RB +1.14 (SE 0.79). Nothing is distinguishable from 0.

**Game level, by position:** the slope of his target share over his base share on the opponent's blitz rate.

| Position | Point in time | Ex post |
|---|---|---|
| WR | +0.008 / unit (z 0.5) | +0.010 (z 1.4) |
| TE | −0.023 (z −1.3) | −0.017 (z −1.8) |
| RB | **−0.044 (z −2.7)** | **−0.025 (z −3.0)** |

- A defence 20 pp above the league takes about 0.9 pp of share from a back, about 0.3 targets (0.4 PPR).
- It is the only effect here that is both measured and usable live. It may already sit partly inside `opp_allowed` (a blitz-heavy defence also allows fewer RB targets), so phase 2 must test it on top of that.

**Why the size can't pass the 2-SE bar:**
- A correct shift of δ points lowers MAE by about f(0)·δ², where f(0) ≈ 0.06 for a 6.5-point residual SD.
- At the upper-bound pair shift (median 0.025 PPR, p99 0.33), that is under 0.01% of the error.
- The position-level RB shift (SD ≈ 0.13 PPR) gives about 0.02%. Both are far under the 0.5% bar.

## Phase 2 (pre-registered in `reports/registry/blitz_share_20261204.json`)

- **Control:** must score exactly 0.
- **V1_position_blitz (primary):** `om_blitz_dev` = the opponent's point-in-time blitz rate − the league prior, and `om_blitz_dev × share`.
  - RB, WR and TE, fitted per position, on top of `opp_allowed` and the lines.
  - Sound path: pooled, 2026 and targeted-rows (|dev| ≥ 0.10) z all ≥ −1. Expected 0.00–0.05%.
- **V2_pair_split:** the owner's mechanism. 2-SE path only, expected under 0.01%. **Recommended not to run.**
- **V3 oracle** (the blitz rate actually shown in the game; diagnostic only) and **V1_lag2** (robustness).
- **Rows:** FTN starts in 2022, so 2021 and early 2022 rows read 0, and 2021 is a tie by construction.

## Tried and dropped here
- **Pair-level man/zone split:** no persistent part after role. Man rate resets across seasons and is published after the season.
- **Pressure as a matchup input:** the pair split persists, but a defence's pressure rate is not predictable week to week (R² −0.01) and is published after the season.

## What would need a live data source (not built)
- `scripts/blitz.py` reads local files only: `ftn_charting_<season>.csv` and play-by-play.
- If anything is ever switched on, the build would need a fetch of the season's FTN file (5 MB in season, refreshed weekly) into `.cache`. The `date_pulled` gate is `blitz.week_usable`.

## Phase 2: the quick and full checks of V1 (4 Dec 2026)

**Verdict: not adopted anywhere; the switch stays off** (`blitz.BLITZ = False`). RB is worse, TE fails the targeted rows, and WR passes the sound path's numbers only, with no measured WR effect behind it. The chief of staff and an independent reviewer decide.

- **Code:**
  - `scripts/blitz.py` (standard library, off): FTN dropbacks joined to play-by-play, team-week counts, the lag rule, shrinkage, the league prior and the live `date_pulled` gate. Tests are in `tests/test_blitz.py`.
  - The `blitz_share` family in `scripts/own_model_exp.py`.
  - The driver is `scripts/research_blitz_phase2.py` (`--full` for the full check).
- **Numbers:**
  - `reports/research_blitz_share_phase2.json` (quick) and `reports/research_blitz_share_phase2_full.json` (full: event subsets and the player-season view).
  - Registry results: `reports/registry/blitz_share_20261204_results.jsonl`.
- **Feature, as registered:**
  - The dev SD is 0.061 across 2,498 team-games, and 6.8% are targeted (|dev| ≥ 0.10).
  - The 11 largest are all Minnesota in 2026 (+0.32 to +0.37). The next largest is about +0.2 (Minnesota 2023–25), and the lowest is −0.15.
  - 2021 rows read 0. The walk differs from the control there by under 1e-11 points: a tie by construction. The season z values printed for 2021 are rounding noise.
- **Control:** exactly 0 ± 0 at every position, in both the quick and the full check.

### Results

All runs are on top of every live input, `opp_allowed` and the lines included. Figures are % of MAE (+ means V1 is better), with z on paired SEs clustered by team-game.

| | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Targeted (n) |
|---|---|---|---|---|---|---|---|---|
| **RB V1** | −0.09% (z −1.44) | tie | +0.05 (0.2) | −0.03 (−0.5) | +0.12 (1.3) | −0.01 (−0.1) | **−0.64% (z −2.39)** | −0.80% (z −1.74, 345) |
| **WR V1** | +0.03% (z 0.67) | tie | 0.00 (0.0) | −0.04 (−0.5) | +0.17 (1.8) | −0.06 (−1.7) | +0.09% (z 0.51) | +0.06% (z 0.17, 588) |
| **TE V1** | −0.02% (z −0.22) | tie | +0.11 (0.3) | −0.03 (−0.2) | +0.03 (0.4) | −0.04 (−1.2) | −0.18% (z −0.42) | −0.77% (z −1.03, 272) |
| RB V1_lag2 | −0.12% (z −1.41) | tie | +0.13 | −0.07 | +0.13 | +0.01 | −0.87% (z −2.64) | −1.14% (z −1.95, 351) |
| WR V1_lag2 | +0.02% (z 0.44) | tie | −0.09 | −0.02 | +0.16 | −0.06 | +0.10% (z 0.55) | −0.05% (z −0.13, 606) |
| TE V1_lag2 | −0.04% (z −0.40) | tie | +0.03 | −0.04 | +0.06 | −0.04 | −0.21% (z −0.47) | −1.11% (z −1.41, 280) |
| RB V3 oracle | −0.04% (z −0.99) | | | | | | −0.07% | −0.11% (z −1.35, 2,320) |
| WR V3 oracle | +0.03% (z 0.41) | | | | | | +0.20% | +0.06% (z 0.43, 3,786) |
| TE V3 oracle | −0.07% (z −1.89) | | | | | | −0.21% | −0.10% (z −1.33, 1,720) |

### Paths (V1, the registered primary)

| Position | 2-SE | Small win | Sound | Result |
|---|---|---|---|---|
| RB | fails (z −1.44, worse on 2026) | fails | fails: pooled z −1.44, 2026 z −2.39, targeted z −1.74 | **fails** |
| WR | fails (z 0.67, +0.03%) | fails (z < 2) | pooled 0.67, 2026 0.51 and targeted 0.17 are all ≥ −1; 5 of 6 seasons won or tied | **sound path on the numbers** |
| TE | fails | fails (worse on 2026) | fails: targeted z −1.03 | **fails** (within 1 SE of the bar) |

- **Full check run:** WR passed a path, and RB pooled and TE targeted are within 1 SE of the bar. The om_* rows were rebuilt from raw data in memory, because the shared cache is read-only here, and the BACKLOG log was not written.
  - The numbers are identical to the quick check.
  - **Event subsets, V1:**

    | Subset | RB | WR | TE |
    |---|---|---|---|
    | QB change | z +1.25 | z −0.48 | z +1.21 |
    | Teammate out | z −1.08 | z −0.61 | z −1.22 |
    | Returners | z −0.41 | z −0.40 | z −0.65 |
    | New team | z +0.29 | **−0.48% (z −2.07)** | z +1.42 |

  - **Player-season view:** late residual gain −0.004 (z −0.42) for over-performers and +0.004 (z 0.64) for under-performers.
- **Robustness (V1_lag2):** the verdict is unchanged. WR is sound on the numbers, RB fails, and TE fails on the targeted rows (z −1.41).

### Why WR's pass should not be read as a reason to switch it on

1. **The sound path's stated reason is the RB effect.** That is the measured −0.044 share per unit of blitz rate, at z −2.7. For WR, phase 1 measured nothing: +0.008 at z 0.5 point-in-time, and +0.010 at z 1.4 ex post. So WR has numbers but no measured mechanism. The gain is +0.03%, inside the expected 0.00–0.05%.
2. **The live row moves against the owner's story.**
   - This is the WR fit on every row through 2026 Week 11:
     - +1.11 points per unit of dev;
     - −36.8 points per unit of dev × share.
   - Against Minnesota in Week 13 (dev +0.364, lag 1, the gate passes), that fit gives:

     | Player | Share | Change vs a league-average blitz |
     |---|---|---|
     | McMillan | 0.254 | **−2.99 points** |
     | Coker | 0.216 | −2.48 |
     | Legette | 0.092 | −0.82 |
     | Waller (TE fit) | 0.118 | −1.55 |
     | Hubbard (RB fit) | 0.119 | +0.52 |

   - The owner's mechanism says McMillan should go up, by about +0.8 to +2.0. V1 reads blitz-heavy opponents as tougher for high-share receivers (the defence-quality part `opp_allowed` leaves), not as a shift in targets.
   - Minnesota 2026 sits about 6 SD out, beyond anything earlier in the data. That row is an extrapolation either way.
   - Sanity check only; it was not used to choose anything.
3. **The 2026 RB loss is mostly Minnesota.**
   - The 21 RB rows against Minnesota in 2026 score −14.3% (z −2.65). V1 moves them up by 0.17 points, the opposite of phase 1's falling share.
   - Every other 2026 RB row: −0.30% (z −1.33).
   - TE against Minnesota: −12.4% (14 rows).
   - WR against Minnesota is level (−0.5%, z −0.1), while V1 moves those rows down by 0.73 points.

### Tried and dropped (phase 2)
- V1 at RB and TE, and V1_lag2, as above.
- V3 oracle (the rate the defence actually showed in the game, unshrunk; a diagnostic upper bound): RB z −0.99, WR z 0.41, TE z −1.89. Even perfect knowledge of the game's blitz rate adds nothing to points on top of the live inputs, so no better point-in-time estimate can rescue V1.
- V2 (the pair split) was not run, as phase 1 recommended. Its upper bound is under 0.01%.
