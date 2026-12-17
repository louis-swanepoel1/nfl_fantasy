# The WR miss: diagnosis and what was fixed (17 Dec 2026)

**Owner, 16 Dec 2026:** "Th wr miss projection is referenced so frequently. When are we going to fix this? We are
either missing significant stats and signals, or weighing them wrong. Could be both". Earlier that day: "Retrain now.
Stop suggesting only doing a retrain in January".

Code: `own_model.PART_POS`, `History.part` (the share denominator), `blend_model.VET_X` (the veteran input);
research tools `scripts/dev/wrfix/` (`diag.py`, `l2walk.py`, `score.py`); tests `tests/test_share_part.py`,
`tests/test_blend_derived.py` (class `Veteran`). Registry: `reports/registry/wr_fix_20261216.json` (every entry
registered before its score). Earlier rounds: `research_mcconkey_gap.md`, `research_triggered_recency.md`.

## Verdict
1. **Overall the WR number is calibrated.** 13,331 graded rows, rolling origin 2021-26: 49.6% score above it, median
   miss 0.00; 2026 alone 50%.
2. **The miss is our top 24 in two seasons.** Above our number 55.1% in 2024 (median +1.40) and 55.8% in 2026
   (+1.47); level in 2021, 2022 and 2025. In 2026 it sits at WR 13-24 (58%, z 2.1).
3. **No member causes it.** In 2026's top 24 the median miss is +1.46 in the median regression, +1.96 in the trees,
   +1.38 in the Base model and +1.47 served. Sleeper, too high everywhere else (42% above overall), is level there.
4. **No stat we hold is weighed wrong.** 1,704 stored inputs scanned against the miss on our top 60: 64 beyond
   |t| 2 where chance gives 78, none beyond 4. One real pattern: receivers 6+ seasons in score above our number
   46.8% of the time (z -2.4).
5. **What is missing is not in our files.** Where Sleeper is 3+ above us the player beats our number 55.7% of the
   time (z 5.4). The weekly report's 70-74% is on about 33 rostered rows a week: players managers chose to hold.

So: **both, and neither is a quick fix.** The weight problem is a season level on starters that models fitted on
history lag, and that this season's own misses are too noisy to learn from in time (tested, level). The signal
problem is news and judgment we do not hold, not a stat missing from 1,700 columns. Two real fixes are on; they
are level on the starters' gap (2026 top 24: 55.4% above before, 55.1% after).

## 1. Where the misses sit
Served number rebuilt from the training job's walk-forward file (`scripts/dev/mccgap/gap.py frame`: both members,
the rank recipe, the constant shift, the line, QB-change and return leans; the level shift and triggered recency,
both on this branch, are not in the frame). Miss = scored - served. "Coin rate" = share above the number.

### A. by our own rank that week

| Rows | n | Coin rate | z | Median miss | Mean miss | MAE | 2026 |
|---|---|---|---|---|---|---|---|
| all graded rows | 13331 | 49.6% | -1.0 | +0.00 | +1.41 | 4.45 | 50% (z +0.1, n 1719, median +0.00) |
| top 12 | 1176 | 51.8% | +1.2 | +0.55 | +1.78 | 7.67 | 53% (z +0.8, n 156, median +1.05) |
| 13-24 | 1176 | 52.2% | +1.5 | +0.45 | +1.40 | 6.60 | 58% (z +2.1, n 156, median +1.60) |
| 25-36 | 1176 | 49.2% | -0.5 | -0.22 | +1.25 | 5.85 | 47% (z -0.8, n 156, median -0.50) |
| 37-60 | 2352 | 49.4% | -0.5 | -0.06 | +1.38 | 5.15 | 49% (z -0.5, n 312, median -0.10) |
| 61+ | 7451 | 48.9% | -1.9 | +0.00 | +1.38 | 3.15 | 49% (z -0.5, n 939, median +0.00) |
| top 24, 2021 | 408 | 50.5% | +0.2 | +0.28 | +1.44 | 7.03 | |
| top 24, 2022 | 408 | 49.0% | -0.4 | -0.33 | +1.40 | 6.93 | |
| top 24, 2023 | 408 | 53.2% | +1.3 | +0.77 | +2.04 | 7.57 | |
| top 24, 2024 | 408 | 55.1% | +2.1 | +1.40 | +1.86 | 7.10 | |
| top 24, 2025 | 408 | 49.3% | -0.3 | -0.10 | +0.59 | 6.65 | |
| top 24, 2026 | 312 | 55.8% | +2.0 | +1.47 | +2.41 | 7.66 | |

### B. which member (median miss / share above / MAE; each member with its own walk-forward median shift)

| Rows | median regression | trees | mean of the two | rank recipe | Base | served | Sleeper |
|---|---|---|---|---|---|---|---|
| all | +0.00 / 49% / 4.52 | +0.00 / 50% / 4.53 | +0.00 / 50% / 4.50 | +0.00 / 50% / 4.45 | +0.00 / 50% / 4.53 | +0.00 / 50% / 4.45 | -0.79 / 42% / 4.83 |
| top 12 | +0.23 / 51% / 7.68 | +1.07 / 54% / 7.78 | +0.78 / 52% / 7.70 | +0.61 / 52% / 7.67 | +0.37 / 52% / 7.75 | +0.55 / 52% / 7.67 | -1.43 / 44% / 7.73 |
| 13-24 | +0.64 / 53% / 6.67 | +0.62 / 53% / 6.67 | +0.78 / 54% / 6.65 | +0.44 / 52% / 6.61 | +0.77 / 54% / 6.70 | +0.45 / 52% / 6.60 | -0.97 / 44% / 6.79 |
| 25-36 | +0.03 / 50% / 5.97 | +0.30 / 51% / 5.98 | +0.17 / 51% / 5.95 | -0.21 / 49% / 5.85 | +0.25 / 52% / 6.00 | -0.22 / 49% / 5.85 | -1.48 / 43% / 6.12 |
| 37-60 | +0.12 / 51% / 5.21 | +0.32 / 52% / 5.31 | +0.26 / 51% / 5.24 | +0.02 / 50% / 5.17 | +0.17 / 51% / 5.22 | -0.06 / 49% / 5.15 | -1.19 / 43% / 5.45 |
| 61+ | -0.01 / 47% / 3.23 | +0.00 / 49% / 3.21 | +0.00 / 49% / 3.19 | +0.00 / 50% / 3.15 | +0.00 / 48% / 3.23 | +0.00 / 49% / 3.15 | -0.66 / 41% / 3.57 |
| top 24, 2024 | +1.53 / 57% / 7.19 | +1.49 / 57% / 7.15 | +1.79 / 57% / 7.15 | +1.41 / 55% / 7.10 | +1.36 / 55% / 7.23 | +1.40 / 55% / 7.10 | -0.16 / 50% / 7.12 |
| top 24, 2026 | +1.46 / 56% / 7.64 | +1.96 / 58% / 7.74 | +1.83 / 57% / 7.68 | +1.66 / 56% / 7.67 | +1.38 / 56% / 7.72 | +1.47 / 56% / 7.66 | -0.20 / 48% / 7.75 |

By thirds of each stat, rows in our top 60 (only rows at |z| 1.8+ or with a 2026 reading of note are listed; every
other third of last-4 share, share input, aDOT, air-yards share, WOPR, end-zone and inside-10 share, xFP share,
separation, snap share, QB quality, pass rate, spread, total, return points and age is within noise):

| Rows | n | Coin rate | z | Median miss | 2026 |
|---|---|---|---|---|---|
| seasons in the league: 6 or more | 1443 | 46.8% | -2.4 | -0.64 | 46% (z -1.0, n 160) |
| draft pick: top of the draft (log pick to 3.5) | 2035 | 51.5% | +1.4 | +0.39 | 56% (z +2.2, n 293) |
| vacated targets: high third | 1957 | 52.1% | +1.9 | +0.56 | 51% (z +0.2) |
| aDOT last 4: middle third | 1953 | 51.9% | +1.7 | +0.35 | 57% (z +2.1, n 265) |
| last-4 target share: high third (over 23.7%) | 1954 | 50.4% | +0.4 | +0.11 | 53% (z +1.0, n 219) |

Not available as columns: targets per route run and route share (participation is dormant for 2026), slot against
outside, first-read share (FTN charts it from 2022; not in the store).

### D. scan: every input column against the miss (top-60 rows; t of the rank correlation with the sign of the miss, and with the miss)

columns scanned 1704; |t| over 2: 64 (expected by chance 78); over 3: 3 (chance 5); over 4: 0

| Column | group | t (sign) | t (miss) | t 2026 (sign) | n |
|---|---|---|---|---|---|
| wind | legacy | -3.5 | -3.0 | -0.9 | 5880 |
| p_ngs_rec_l1_n | player | -3.3 | -3.7 | -1.9 | 5880 |
| o_dr_int_l4 | team_def | -3.3 | -2.4 | +0.1 | 5880 |
| p_gwt | player | +3.0 | +1.0 | +1.1 | 5880 |
| a_room_act_sh | avail | -3.0 | -2.1 | -1.5 | 5873 |
| p_tgt_mdl_sh_s | role | +2.9 | +1.9 | +1.2 | 5872 |
| t_mix_car_qb_sh_ps | team | -2.9 | -2.5 | -2.3 | 5880 |
| q_cov_ypa_man_d | cross | +2.8 | +2.4 | +0.3 | 5880 |
| q_cov_ypa_zone_d | cross | -2.8 | -2.3 | -0.2 | 5880 |
| p_tgt_mdl_sh_h4 | role | +2.6 | +1.8 | +1.1 | 5880 |
| p_tgt_beh_sh_h4 | role | +2.6 | +2.1 | -0.4 | 5880 |
| p_tgt_i5_tsh_ps_n | role | +2.5 | +1.5 | +1.3 | 5880 |
| a_rep_prac | avail | -2.5 | -2.2 | -1.0 | 5873 |
| o_dr_int_s | team_def | -2.5 | -1.5 | +0.4 | 5880 |
| t_ftn_oop_l4 | scheme_off | -2.5 | -2.4 | -1.5 | 4839 |
| p_ngs_rec_avg_expected_yac_l4 | player | +2.5 | +2.3 | +0.8 | 5611 |
| g_roof_out | game | -2.5 | -2.5 | -0.9 | 5880 |
| o_dr_tdpt_rb_s | team_def | -2.5 | -2.4 | -0.8 | 5880 |
| a_rep_on | avail | -2.5 | -2.2 | -1.0 | 5873 |
| p_catch_rate_ps | player | +2.4 | +2.6 | +0.7 | 5120 |
| p_tgt_ez_tsh_h4 | role | -2.4 | -3.0 | +0.7 | 5877 |
| q_cov_n_zone | cross | +2.4 | +1.5 | +0.9 | 5880 |
| t_rb_car_sh_h4 | role_team | +2.4 | +2.1 | +1.4 | 5880 |
| li | legacy | +2.4 | +1.4 | +0.6 | 5880 |
| qb_good_delta | legacy | +2.4 | +1.2 | +0.5 | 5880 |
| t_g_li | game_team | +2.4 | +1.4 | +0.6 | 5880 |
| p_form_hot | player | -2.4 | -1.7 | -2.7 | 5880 |
| q_cov_n_man | cross | +2.3 | +1.5 | +0.8 | 5880 |
| w15_x | derived | -2.3 | -1.6 | -0.8 | 5880 |
| om_yrs | legacy | -2.3 | -1.9 | -1.1 | 5880 |

### E. Sleeper against our number (benchmark only)

| Rows | n | Coin rate | z | Median miss | Mean miss | MAE | 2026 |
|---|---|---|---|---|---|---|---|
| Sleeper 3+ above us | 2300 | 55.7% | +5.4 | +0.84 | +2.29 | 5.39 | 56% (z +1.9, n 200, median +1.29) |
| 1 to 3 above | 5110 | 50.5% | +0.7 | +0.00 | +1.59 | 4.79 | 54% (z +2.1, n 561, median +0.72) |
| within 1 | 3998 | 47.2% | -3.5 | -0.09 | +1.00 | 4.01 | 46% (z -1.9, n 551, median -0.26) |
| 1 to 3 below | 1018 | 45.5% | -2.9 | -0.35 | +0.83 | 3.91 | 49% (z -0.3, n 218, median -0.14) |
| 3+ below | 339 | 46.6% | -1.3 | -0.37 | +0.17 | 3.86 | 46% (z -1.0, n 123, median -0.63) |
| top 24 and Sleeper 3+ above | 539 | 55.1% | +2.4 | +1.42 | +2.47 | 7.36 | 56% (z +1.0, n 81, median +2.16) |

## 2. The share denominator (fixed; WR and TE on)
`own_model.add_fields` made a share from each man's targets a game **over the games he played**, summed over every
teammate expected to play. A depth player's games are the ones he had a role in, so a roster's usage added to more
than the team throws and every share read low, most on teams that rotate (McConkey: 17.1% against 26.6% over his
last 4).

**Rule (general, point-in-time):** a teammate's usage counts x his chance to play x `History.part`: the share of
his team's last 4 played games this season he has a stat line in. Left out of the count: games before his first
with the team, and games he missed on the injury report (a game status, or a limited or missed practice) or on a
reserve list, so a man back from injury counts in full. Himself in full (the number is "if he plays"). No news for
the season, or nothing to judge: 1, the old reading.

Fact check, 1,408 team-weeks 2023-26 (roster usage / team targets): mean 1.078 -> 1.012, median 1.057 -> 1.003,
90th percentile 1.30 -> 1.19.

Base model (champion walk, rolling origin 2021-26; targeted = his share input rose 2+ points):

| Position | Pooled | Won/tied | 2026 | Targeted | Decision |
|---|---|---|---|---|---|
| WR (14,997 rows; 1,109 targeted) | -0.00% (z -0.3) | 5/6 | -0.01% (z -0.6) | -0.01% (z -0.1) | on |
| TE (8,939; 468) | +0.01% (z +0.3) | 6/6 | +0.02% (z +0.6) | +0.12% (z +1.1) | on |
| RB (8,859; 1,394, carry share) | -0.02% (z -0.9) | 4/6 | -0.10% (z -1.9) | -0.13% (z -1.3) | **off** |

Served WR number: the walk-forward file rebuilt from scratch twice from the same raw files, the fix off and on, so
the comparison is exact (a rebuild against the published file drifts by -0.01%, z -0.5, on its own):

rows 13331; targeted rows 927

| Change | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted | Targeted 2026 | MAE | Path | Owner's rule |
|---|---|---|---|---|---|---|---|---|---|
| share denominator: served WR | -0.00% (z -0.2) | 5/6 | -0.05 +0.01 +0.06 +0.02 +0.02 -0.09 | -0.09% (z -1.3) | +0.03% (z +0.3) | n/a | 4.4517 -> 4.4519 | none | not clearly harmful |
|   median regression | +0.00% (z +0.7) | 6/6 | -0.01 +0.00 -0.00 +0.02 -0.00 +0.01 | +0.01% (z +0.8) | -0.01% (z -0.2) | n/a | 4.5216 -> 4.5214 | none | not clearly harmful |
|   trees | +0.06% (z +0.7) | 6/6 | -0.05 +0.03 +0.25 +0.10 +0.20 -0.15 | -0.15% (z -0.6) | +0.09% (z +0.3) | n/a | 4.5420 -> 4.5393 | none | not clearly harmful |
|   Base model (in the walk-forward file) | +0.00% (z +0.1) | 6/6 | -0.04 -0.02 +0.02 +0.01 +0.04 +0.00 | +0.00% (z +0.1) | +0.12% (z +0.9) | n/a | 4.5385 -> 4.5384 | none | not clearly harmful |
|   served, top 24 as the targeted rows | -0.00% (z -0.2) | 5/6 | -0.05 +0.01 +0.06 +0.02 +0.02 -0.09 | -0.09% (z -1.3) | +0.00% (z +0.0) | -0.07% (z -0.5) | 4.4517 -> 4.4519 | none | not clearly harmful |

| Rows | n | Coin rate before -> after | Median miss | MAE |
|---|---|---|---|---|
| all, pooled | 13331 | 49.6% -> 49.7% | +0.00 -> +0.00 | 4.4459 -> 4.4460 |
| all, 2026 | 1719 | 50.3% -> 50.1% | +0.00 -> +0.00 | 4.5717 -> 4.5757 |
| top 24, pooled | 2352 | 51.9% -> 51.9% | +0.52 -> +0.44 | 7.1557 -> 7.1554 |
| top 24, 2024 | 408 | 55.1% -> 55.1% | +1.42 -> +1.34 | 7.0763 -> 7.0738 |
| top 24, 2026 | 312 | 55.4% -> 55.1% | +1.39 -> +1.41 | 7.6675 -> 7.6728 |

Level. It fails the sound path on 2026 (z -1.3 against -1) and passes the owner's rule (not clearly harmful, z -2);
it is on as a fact fix, with a check after 4 graded weeks. RB is off: a hair inside the owner's rule on the Base
model (2026 z -1.9), worse on the rows it moves, and no part of the WR problem. An RB teammate's targets are still
counted this way in a WR's or TE's denominator.

## 3. Missing signals: three registered inputs
Each alone in WR's median-regression member at the light penalty, walked forward with 4-weekly refits against a
control fitted the same way (`l2walk.py`), put on the served number at the member's weight. Targeted = our top 24.

| Input | Reason | Served | Won/tied | 2026 | Top 24 | Result |
|---|---|---|---|---|---|---|
| `xtgt_l4`: last-4 target share x the team's expected targets | the McConkey case | -0.00% (z -1.0) | 5/6 | +0.00% (z 0.0) | +0.00% (z +0.6) | level: off (the member already reads the last-4 share) |
| `vet_x_lvl`: 6+ seasons x his level | age decline (chosen after section 1's table) | +0.03% (z +1.8) | 6/6 | +0.03% (z +1.0) | +0.07% (z +1.6) | **on** |
| `ez_x_imp`: end-zone target share x implied total | owner, 15 Dec: red-zone targets as a small input | -0.01% (z -2.0) | 3/6 | -0.00% (z 0.0) | -0.01% (z -0.8) | clearly harmful: off |

The veteran input in the training job's own weekly fit (walk-forward file rebuilt with it, on top of the share fix):

rows 13331; targeted rows 2352

| Change | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted | Targeted 2026 | MAE | Path | Owner's rule |
|---|---|---|---|---|---|---|---|---|---|
| veteran input (weekly refits, the job's own fit): served WR | +0.02% (z +1.9) | 6/6 | +0.05 +0.01 +0.00 +0.03 +0.00 +0.04 | +0.04% (z +1.3) | +0.04% (z +1.2) | -0.03% (z -0.4) | 4.4519 -> 4.4509 | sound | not clearly harmful |
|   median regression | +0.04% (z +1.0) | 6/6 | +0.03 -0.00 -0.01 +0.05 +0.11 +0.08 | +0.08% (z +0.9) | +0.08% (z +0.8) | -0.20% (z -0.9) | 4.5214 -> 4.5196 | none | not clearly harmful |
|   trees | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | 4.5393 -> 4.5393 | none | not clearly harmful |
|   Base model (in the walk-forward file) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | 4.5384 -> 4.5384 | none | not clearly harmful |
|   served, top 24 as the targeted rows | +0.02% (z +1.9) | 6/6 | +0.05 +0.01 +0.00 +0.03 +0.00 +0.04 | +0.04% (z +1.3) | +0.04% (z +1.2) | -0.03% (z -0.4) | 4.4519 -> 4.4509 | none | not clearly harmful |

| Rows | n | Coin rate before -> after | Median miss | MAE |
|---|---|---|---|---|
| all, pooled | 13331 | 49.7% -> 49.6% | +0.00 -> +0.00 | 4.4460 -> 4.4450 |
| all, 2026 | 1719 | 50.1% -> 50.1% | +0.00 -> +0.00 | 4.5757 -> 4.5739 |
| top 24, pooled | 2352 | 51.9% -> 51.8% | +0.44 -> +0.46 | 7.1150 -> 7.1123 |
| top 24, 2024 | 408 | 54.7% -> 54.4% | +1.21 -> +1.12 | 6.9521 -> 6.9413 |
| top 24, 2026 | 312 | 54.8% -> 54.8% | +1.24 -> +1.18 | 7.7007 -> 7.7028 |

Sound path; z 1.9 is the watch list, not a small win. Both changes against the baseline:

rows 13331; targeted rows 2352

| Change | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted | Targeted 2026 | MAE | Path | Owner's rule |
|---|---|---|---|---|---|---|---|---|---|
| veteran input (weekly refits, the job's own fit): served WR | +0.02% (z +0.7) | 6/6 | -0.01 +0.02 +0.06 +0.06 +0.02 -0.05 | -0.05% (z -0.7) | +0.04% (z +0.8) | -0.10% (z -0.7) | 4.4517 -> 4.4509 | sound | not clearly harmful |
|   median regression | +0.04% (z +1.1) | 6/6 | +0.02 -0.00 -0.01 +0.07 +0.10 +0.09 | +0.09% (z +1.0) | +0.09% (z +0.9) | -0.20% (z -0.9) | 4.5216 -> 4.5196 | none | not clearly harmful |
|   trees | +0.06% (z +0.7) | 6/6 | -0.05 +0.03 +0.25 +0.10 +0.20 -0.15 | -0.15% (z -0.6) | +0.13% (z +0.8) | -0.24% (z -0.5) | 4.5420 -> 4.5393 | none | not clearly harmful |
|   Base model (in the walk-forward file) | +0.00% (z +0.1) | 6/6 | -0.04 -0.02 +0.02 +0.01 +0.04 +0.00 | +0.00% (z +0.1) | -0.02% (z -0.4) | +0.09% (z +1.1) | 4.5385 -> 4.5384 | none | not clearly harmful |
|   served, top 24 as the targeted rows | +0.02% (z +0.7) | 6/6 | -0.01 +0.02 +0.06 +0.06 +0.02 -0.05 | -0.05% (z -0.7) | +0.04% (z +0.8) | -0.10% (z -0.7) | 4.4517 -> 4.4509 | none | not clearly harmful |

| Rows | n | Coin rate before -> after | Median miss | MAE |
|---|---|---|---|---|
| all, pooled | 13331 | 49.6% -> 49.6% | +0.00 -> +0.00 | 4.4459 -> 4.4450 |
| all, 2026 | 1719 | 50.3% -> 50.1% | +0.00 -> +0.00 | 4.5717 -> 4.5739 |
| top 24, pooled | 2352 | 51.9% -> 51.8% | +0.52 -> +0.46 | 7.1557 -> 7.1520 |
| top 24, 2024 | 408 | 55.1% -> 54.9% | +1.42 -> +1.25 | 7.0763 -> 7.0633 |
| top 24, 2026 | 312 | 55.4% -> 55.1% | +1.39 -> +1.36 | 7.6675 -> 7.6756 |

## 4. Weights
| Test | Served | 2026 | Top 24 | Top 24, 2026 | Result |
|---|---|---|---|---|---|
| `season_top_shift` (primary): numbers at 10+ add this season's own median miss at 10+, shrunk by 100 rows | -0.03% (z -0.7) | -0.04% (z -0.4) | -0.15% (z -1.3) | -0.13% (z -0.5) | off: worse on the rows it is for. By Week 15 it had learned +0.29 of a +1.4 gap. Inside the owner's z -2 rule, but every reading is negative, so it was not built |
| `mix_level` (diagnostic): the member mix at 10+ refitted on 2023-26 | -0.01% (z -0.6) | -0.01% | -0.02% (z -0.4) | -0.07% (z -1.0) | level: no mix helps, as section 1 says |
| `starters_w2` (diagnostic): the median regression fitted with the Base model's top 36 weighted 2x | +0.02% (z +0.8) | +0.10% (z +1.6) | +0.07% (z +1.4) | +0.21% (z +1.7) | the best lead found; a diagnostic can't adopt. Next to register as a primary |
| level shift (on since 16 Dec; reference, latest frame) | -0.03% (z -1.0) | +0.04% (z +0.7) | +0.04% (z +0.5) | +0.16% (z +1.0) | unchanged |

The season shift was scored once before as a diagnostic (+0.05%, z 1.0, in `research_mcconkey_gap.md`); on the
frame with Week 14 it is -0.03%. That earlier reading was noise.

## 5. Before and after
Rolling origin 2021-26, served WR number, baseline rebuild against share fix + veteran input:

| Rows | Coin rate | Median miss | MAE |
|---|---|---|---|
| all, pooled (13,331) | 49.6% -> 49.6% | 0.00 -> 0.00 | 4.4459 -> 4.4450 |
| all, 2026 (1,719) | 50.3% -> 50.1% | 0.00 -> 0.00 | 4.5717 -> 4.5739 |
| top 24, pooled (2,352) | 51.9% -> 51.8% | +0.52 -> +0.46 | 7.1557 -> 7.1520 |
| top 24, 2024 (408) | 55.1% -> 54.9% | +1.42 -> +1.25 | 7.0763 -> 7.0633 |
| top 24, 2026 (312) | 55.4% -> 55.1% | +1.39 -> +1.36 | 7.6675 -> 7.6756 |

The weekly report's Coin rate (rostered rows on the ledger) can't be replayed for past weeks; it will show from
Week 15's grading.

Week 15 (two builds on the same cache; before = this branch's parent with the published exports):

| Player | Before | After | Mean | Unleaned median | Sleeper (benchmark) |
|---|---|---|---|---|---|
| Ladd McConkey (LAC) | 11.0 | 11.1 | 12.1 -> 12.0 | 10.66 -> 10.75 | 14.3 |
| Pat Bryant (DEN) | 8.9 | 9.6 | 10.1 -> 10.5 | 8.64 -> 9.30 | 11.4 |

McConkey's share input goes from 17.1% to 19.8% (expected targets 4.4 -> 5.0); it still reads his last 6 games,
three of them on 12-49% of the snaps, which is the healthy-games question that failed its own test. Bryant's goes
14.9% -> 16.1%.

Every rostered or shown player on the wide ledger, the same two builds:

| Position | Players | Mean move | Mean absolute move | Largest up | Largest down | On the Blend |
|---|---|---|---|---|---|---|
| WR | 84 | +0.13 | 0.23 | +0.9 | -0.8 | 84 of 84 |
| TE | 28 | +0.22 | 0.25 | +1.3 | -0.1 | 28 of 28 |
| RB | 60 | +0.20 | 0.23 | +1.2 | -0.2 | 60 of 60 |

Read with care: RB's inputs did not change and it moves as much as WR. The before build read the published
exports (fitted on the training job's refreshed files) and the after build this worktree's (fitted on the local
cache, where Next Gen Stats and QBR stop at Week 13), and the builds are an hour apart. About 0.2 of any move is
that, not the fix. Largest WR moves: Walker 5.0 -> 5.9, Washington 12.0 -> 12.9, Brown (NO) 5.5 -> 4.7,
Smith-Njigba 20.9 -> 21.6, St. Brown 16.5 -> 17.2. No fallback and no blend warning on the after build.

## 6. What this does not fix, and what would
- The starters' season level (2024, 2026). Next: `starters_w2` as a registered primary; a season level read from
  league-wide scoring (pass rate, points a drive) instead of our own misses.
- Information outside our files (Sleeper 3+ above us: 55.7%). The daily FantasyPros feed (waiting on the API key)
  is the one dated source of it we are allowed to use.
- First-read share (FTN, 2022 on), slot against outside and route share: not in the store; route share returns
  when nflverse publishes 2026 participation.
- `model.NOISE_OWN_USAGE_POS` (owner, 16 Dec; level) was not taken in this `FIELDS_VERSION` step: `vol` and
  `vacated` are in the packed training rows, which need a repack from raw first.

## 7. Stores and `blend-train`
`FIELDS_VERSION` 16 -> 17 and WR's input design (extra input `vet_x`, its penalty) changed, so training refuses
the published stores. Rebuilt locally in this worktree's `.cache` (`scripts/dev/rzfix/rebuild_blend.sh`'s sequence
without the refresh, so off and on read the same raw files): champion walk, feature store 2020-26, labels,
matrices, the three walk-forward files from scratch (`blendfix/rebuild_wf.py` WR and TE, `blendrb/rebuild_rb.py`
RB to Week 13 then `extend` Week 14; RB's inputs are unchanged but its file carries the version), WR's rank
series, exports as of 2026 Week 15, `verify`.

- Exports as of 2026 Week 15 are in `data/models/` on this branch; RB, WR and TE load in the live loader
  (`train_weekly.py _step verify`), and a Week 15 build serves all three from the Blend.
- Local branch **`blend-train-wrfix`** (7b64861, not pushed), one commit on `origin/blend-train` 9fe9289 (the
  17 Dec 00:05 UTC run): `bakeoff/champ.json.gz`, `fstore/bm_2020..2026`, `fstore/lb_2026`, the three
  walk-forward files, `models/` (30 files). `train_weekly.py preflight` accepts it (nothing to fit) and refuses the
  published branch by name ("fitted on the champion's fields version 16").
- RB's file: `rebuild_rb.py` carried Week 14 over from the published file under version 16; that week was removed
  and refitted by the job's own `extend`, as on a Tuesday.
- **Caveat:** no refresh was run, so both rebuilds read identical raw files. The local cache's Next Gen Stats and
  QBR stop at Week 13 (the build warns), so Week 14's rows in these stores read older games from those two sources
  than the training job's did. After the push, dispatch the training job once with `force: true` for Week 14: it
  refreshes, rewrites the 2026 store parts and refits the exports; the walk-forward weeks stay as built here.
- The first rebuild ran with the fix on at RB too; RB was then turned off and the champion walk, store and
  matrices rebuilt, so nothing in these stores carries the RB reading.

Order (owner's OK given: "Retrain now"):
1. Merge this branch to main (its `data/models/` are the new exports, so the Blend serves at merge).
2. Then push the stores: from this worktree, `python3 scripts/dev/train_weekly.py save-store <a checkout of
   origin/blend-train>`, commit there, `git push origin HEAD:blend-train`. Until then the training job stops at
   preflight (version 16 stores).
3. If `blend-train` has moved, commit the same tree on its new tip (the stores replace, they don't merge).
4. Tuesday's job then extends Week 15 as usual.

## 8. Tests
`tests/test_share_part.py` (9: a synthetic team's usage adds to what it throws; off = the old reading; one position
at a time; injury and reserve-list games don't count against him; a healthy scratch does; games before he joined;
point-in-time; carries; constants) and `tests/test_blend_derived.py` class `Veteran` (value, neutral week, not an
event, WR only). Breaking the weighting, the injury rule, the switch or the threshold fails one of them.

Mutations run by hand, each failing a test: `History.part` returning 1; the injury and reserve-list exemption
removed; the position switch ignored; the veteran threshold moved; the neutral-week exemption removed.

Gate: `python3 scripts/dev/gate.py --no-numpy`: 3,287 tests, OK (84 skipped), network blocked, numpy hidden. The
`FIELDS_VERSION` step also needed the player-effect pack and the shadow challengers' research files re-run
(`research_player_effect.py main`, `banded`, `pack`), as in the version 16 round. `docs_check.py --base
origin/main`: 0 missing.
