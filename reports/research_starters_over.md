# Why starters run over our number (16 Dec 2026)

BACKLOG "Next up" O8: "Why 2024 and 2026 starters run 1.4-1.8 over us" (from `reports/research_mcconkey_gap.md`,
table K: the WR top 24's median miss, +1.37 in 2024 and +1.83 in 2026, on the numbers of 15 Dec).

Code: `scripts/research_starters_over.py` (`frame | bias | cause | decide | register | score`). Registry:
`reports/registry/research_starters_over.jsonl` (registered at commit 8bb9c5a, before scoring). Nothing is wired.

## The answer

1. **On today's numbers most of it is gone, and what is left is within chance.** Starters score above the served
   number 50.8% of the time at RB (top 24, z +0.8), 51.0% at WR (top 36, z +1.1) and 52.3% at TE (top 12, z +1.6).
   The WR top 24 in 2024 and 2026 are now +1.16 and +1.17 (54.2% and 55.7% above, z 1.6 and 1.8), from +1.37 and
   +1.83. The season-to-season spread is what chance gives (p 0.27 to 0.78), and no season at any position is 2 SE out.
2. **It is the median, not the mean.** Scored minus served averages +1.4 for starters and +1.4 to +1.5 for everyone
   else: the skew is the same size at every level. Against a mean, starters are no further over than the rest
   (RB +0.12, WR +0.21, TE +0.31 against +0.15, +0.20, +0.10), and they beat it only 44 to 46% of the time.
3. **No shrinkage of high-usage players.** The slope of scored on served among starters is 0.97 (RB), 1.02 (WR),
   0.95 (TE); the highest-share third of starters is level (50.1% to 52.9%). Touchdowns don't explain the seasons;
   yards and catches do (2025 a point low, z -4.0), which no dated input sees coming.
4. **One cause stands out, at RB and TE only: a team implied for 25+ points.** Those starters score above the
   number 54.6% (RB, z +2.5) and 57.1% (TE, z +3.1); WR 50.7%. The registered fix (a walk-forward lift on 25+ rows,
   about 5% at RB and 7% at TE) centres them (51.1%, 51.8%) but does not improve accuracy: RB -0.01% (z -0.1), TE -0.03% (z -0.3). It
   passes only the sound-and-not-harmful path, as a level effect. Not wired; the owner's call.
5. **It does not change calls.** A level tilt keeps the order inside a position, flips 5% of close FLEX pairs with
   no gain in picking the higher scorer (55.2% both ways), and moves a waiver gain across the 0.5 bar in under 0.4%
   of starter-v-fringe pairs. Our gap between a starter and the next group is not too small: 6.95 served against
   6.78 scored (RB), 6.05 v 5.93 (WR), 3.69 v 3.65 (TE).

**Flag for the 4-week check:** on this frame, with today's rank member (the one that reads return points), the WR
level shift itself scores -0.03% (z -1.0) pooled and -0.05% (z -0.6) on starters, against +0.05% (z +1.2) when
it was adopted. It is at the edge of the sound path; 2026 is +0.04% (z +0.7).

## How it was measured

- Rolling origin 2021-26, graded rows of the Base model's weekly rows: RB 7,308, WR 11,900, TE 5,414. Served =
  the Blend's walk-forward series (`origin/blend-train` d5ba8d2, 16 Dec 19:50 SAST): the recipe (RB E3, WR E4, TE
  E6) or the rank recipe where the member is in the file and the weekly scrape passes the 3-day gate, the
  walk-forward median shift (WR: by level, `blend_model.level_shift_table`, rebuilt here from earlier rows), then
  today's leans (`blend_model.lean_weight_for`; no return lean at WR, whose rank member now reads returns).
- Check: RB and TE rebuild the strong-wind job's `measure.pkl` to the last bit. WR does not and should not: that
  file was built on the 15 Dec walk-forward file, before the rank member was refitted on return points.
- Starters: each week's top 24 RB, 36 WR, 12 TE by the served number, among players who played. z for a share is
  against 50%, clustered by game.
- "Walk-forward mean": the unshifted number plus the mean miss of earlier rows, leaned the same way. It stands in
  for the served mean (the unshifted number + the Base model's mean minus its median), which has no walk-forward
  series. The Week 15 ledger gives the live offset: RB +1.4 to +2.0, WR +1.1 to +1.7, TE +0.9 to +1.2 by level
  (122 rostered Blend rows), against the +1.4 the history needs. TE starters may be 0.2 to 0.5 short; 17 rows.

## 1. Starters against the rest

### 1a. Scored minus served, pooled 2021-26 (median miss, share above, z v 50%; mean miss v the median; mean miss v a walk-forward mean)

| Position | Rows | n | Served | Scored | Median miss, above | Mean miss v median | Mean miss v walk-forward mean, above it |
|---|---|---|---|---|---|---|---|
| RB | starters (top 24) | 2304 | 14.0 | 15.4 | +0.18, 50.8% (z +0.8) | +1.44 (z +8.2) | +0.12 (z +0.7), 44.1% |
| RB | top 12 | 1152 | 16.3 | 17.4 | -0.05, 49.7% (z -0.2) | +1.13 (z +4.1) | -0.19 (z -0.7), 43.6% |
| RB | next 24 (ranks 25-48) | 2304 | 7.0 | 8.6 | +0.06, 50.7% (z +0.6) | +1.61 (z +12.2) | +0.28 (z +2.1), 42.4% |
| RB | the rest | 5004 | 4.5 | 6.0 | +0.00, 49.4% (z -0.9) | +1.48 (z +19.2) | +0.15 (z +1.9), 38.7% |
| RB | all | 7308 | 7.5 | 9.0 | +0.00, 49.8% (z -0.3) | +1.46 (z +19.9) | +0.14 (z +1.9), 40.4% |
| WR | starters (top 36) | 3456 | 13.0 | 14.4 | +0.21, 51.0% (z +1.1) | +1.41 (z +8.9) | +0.21 (z +1.3), 45.0% |
| WR | top 18 | 1728 | 15.0 | 16.5 | +0.30, 51.4% (z +1.1) | +1.49 (z +6.3) | +0.44 (z +1.9), 46.6% |
| WR | next 36 (ranks 37-72) | 3456 | 7.0 | 8.5 | +0.05, 50.4% (z +0.5) | +1.53 (z +13.5) | +0.23 (z +2.0), 42.4% |
| WR | the rest | 8444 | 4.3 | 5.8 | +0.00, 49.4% (z -1.2) | +1.47 (z +23.2) | +0.20 (z +3.2), 39.1% |
| WR | all | 11900 | 6.8 | 8.3 | +0.00, 49.8% (z -0.3) | +1.45 (z +22.5) | +0.20 (z +3.1), 40.8% |
| TE | starters (top 12) | 1152 | 10.1 | 11.5 | +0.44, 52.3% (z +1.6) | +1.44 (z +6.6) | +0.31 (z +1.4), 46.4% |
| TE | top 6 | 576 | 11.5 | 13.1 | +0.46, 53.0% (z +1.4) | +1.61 (z +4.9) | +0.48 (z +1.5), 46.4% |
| TE | next 12 (ranks 13-24) | 1152 | 6.4 | 7.9 | +0.32, 52.1% (z +1.4) | +1.49 (z +8.1) | +0.36 (z +1.9), 44.4% |
| TE | the rest | 4262 | 3.3 | 4.5 | -0.02, 48.3% (z -2.2) | +1.22 (z +17.0) | +0.10 (z +1.4), 38.0% |
| TE | all | 5414 | 4.7 | 6.0 | +0.00, 49.1% (z -1.2) | +1.27 (z +17.1) | +0.15 (z +2.0), 39.8% |

### 1b. Starters by season: median miss, share above (z v 50%)

| Position | Number | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| RB | served (today) | +0.44, 52.5% (z +1.0) | -0.04, 49.8% (z -0.1) | +0.45, 52.5% (z +1.0) | +0.57, 52.0% (z +0.8) | -0.26, 48.5% (z -0.6) | -0.03, 49.2% (z -0.2) |
| RB | constant shift | +0.44, 52.5% (z +1.0) | -0.04, 49.8% (z -0.1) | +0.45, 52.5% (z +1.0) | +0.57, 52.0% (z +0.8) | -0.26, 48.5% (z -0.6) | -0.03, 49.2% (z -0.2) |
| RB | Base | +0.05, 50.2% (z +0.1) | -0.62, 46.6% (z -1.4) | +0.19, 51.7% (z +0.7) | +0.65, 51.7% (z +0.7) | -0.29, 48.5% (z -0.6) | -0.21, 48.9% (z -0.4) |
| RB | Sleeper | -1.70, 42.9% (z -3.0) | -1.90, 38.7% (z -4.8) | -0.64, 47.3% (z -1.1) | -0.02, 50.0% (z +0.0) | -2.50, 39.5% (z -4.8) | -1.28, 45.5% (z -1.6) |
| WR | served (today) | -0.42, 48.4% (z -0.8) | +0.18, 51.0% (z +0.5) | +0.76, 53.9% (z +1.8) | +0.67, 53.1% (z +1.4) | -0.46, 48.2% (z -0.8) | +0.42, 51.8% (z +0.7) |
| WR | constant shift | -0.45, 48.4% (z -0.8) | -0.02, 50.0% (z +0.0) | +0.86, 53.9% (z +1.8) | +0.88, 53.8% (z +1.7) | -0.25, 49.0% (z -0.5) | +0.48, 51.8% (z +0.7) |
| WR | Base | -0.73, 46.1% (z -1.9) | +0.02, 50.2% (z +0.1) | +0.80, 53.6% (z +1.6) | +0.83, 52.9% (z +1.3) | -0.47, 48.4% (z -0.8) | +0.44, 52.3% (z +0.9) |
| WR | Sleeper | -3.58, 35.3% (z -7.5) | -2.09, 38.9% (z -5.3) | -0.97, 45.4% (z -2.3) | -0.57, 47.5% (z -1.1) | -2.27, 37.4% (z -6.1) | -2.21, 41.9% (z -3.2) |
| WR | top 24, served (today) | +0.12, 50.2% (z +0.1) | -0.32, 48.0% (z -0.7) | +0.67, 52.9% (z +1.1) | +1.16, 54.2% (z +1.6) | -0.49, 47.8% (z -0.9) | +1.17, 55.7% (z +1.8) |
| WR | top 24, constant shift | +0.40, 50.7% (z +0.3) | -0.29, 49.0% (z -0.4) | +0.83, 53.2% (z +1.2) | +1.36, 54.9% (z +1.9) | -0.22, 49.0% (z -0.4) | +1.20, 56.1% (z +1.9) |
| TE | served (today) | +0.96, 55.4% (z +1.5) | -0.16, 49.0% (z -0.3) | +0.54, 53.4% (z +1.0) | +0.91, 54.9% (z +1.5) | -0.08, 49.5% (z -0.1) | +0.51, 51.5% (z +0.3) |
| TE | constant shift | +0.96, 55.4% (z +1.5) | -0.16, 49.0% (z -0.3) | +0.54, 53.4% (z +1.0) | +0.91, 54.9% (z +1.5) | -0.08, 49.5% (z -0.1) | +0.51, 51.5% (z +0.3) |
| TE | Base | +0.20, 51.0% (z +0.3) | -0.52, 48.0% (z -0.6) | +0.38, 54.9% (z +1.4) | +1.03, 56.9% (z +2.0) | +0.41, 51.0% (z +0.3) | -0.04, 49.2% (z -0.2) |
| TE | Sleeper | -2.73, 34.3% (z -4.7) | -2.23, 40.7% (z -2.8) | -0.89, 43.6% (z -2.0) | -0.73, 44.6% (z -1.6) | -2.12, 36.3% (z -3.9) | -2.26, 40.2% (z -2.3) |

### 1c. Starters by season: mean miss v the walk-forward mean (z), and the rest's

| Position | Rows | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| RB | starters | +0.23 (z +0.5) | -0.47 (z -1.2) | +0.11 (z +0.3) | +0.46 (z +1.2) | +0.12 (z +0.3) | +0.33 (z +0.6) |
| RB | the rest | +0.29 (z +1.3) | -0.13 (z -0.8) | -0.10 (z -0.6) | -0.01 (z -0.0) | +0.51 (z +2.9) | +0.49 (z +2.0) |
| WR | starters | +0.19 (z +0.5) | +0.15 (z +0.4) | +0.64 (z +1.7) | +0.49 (z +1.3) | -0.61 (z -1.7) | +0.47 (z +1.0) |
| WR | the rest | +0.50 (z +3.4) | +0.07 (z +0.5) | +0.10 (z +0.7) | +0.42 (z +2.6) | -0.01 (z -0.1) | +0.04 (z +0.2) |
| TE | starters | +0.46 (z +0.9) | -0.49 (z -1.1) | +0.70 (z +1.4) | +0.68 (z +1.3) | +0.37 (z +0.7) | +0.03 (z +0.0) |
| TE | the rest | +0.17 (z +1.0) | +0.22 (z +1.3) | +0.10 (z +0.7) | +0.16 (z +0.9) | +0.02 (z +0.1) | -0.12 (z -0.6) |

### 1d. Is the season pattern more than chance? Starters' share above the served number

| Position | Pooled | Season spread chi2 (5 df) | p | Seasons at |z| 2+ |
|---|---|---|---|---|
| RB | 50.8% (z +0.8) | 2.4 | 0.784 | 0 |
| WR | 51.0% (z +1.1) | 6.4 | 0.273 | 0 |
| TE | 52.3% (z +1.6) | 3.1 | 0.692 | 0 |

Reading:

- **1a.** The median is centred for everyone but the lowest rows; starters are +0.2 to +0.4, none beyond 2 SE.
  The mean miss against the median is +1.4 at every level: the skew is a constant number of points, not a
  share of the number, so starters are not "more skewed".
- **1b.** WR 2024 and 2026: top 36 +0.67 and +0.42; top 24 +1.16 and +1.17. With the constant shift the top 24 read
  +1.36 and +1.20, so the refitted rank member (and this frame's rows) took 2026 from 1.83 to 1.20; the level shift adds little there. The Base
  model shows the same seasons; Sleeper's starters are 1 to 3.5 points too high in most seasons.
- **1c, 1d.** On the mean, WR starters are +0.5 to +0.6 in 2023, 2024 and 2026 and -0.6 in 2025; none is 2 SE.
  The spread across seasons of the share above the number: chi-square 2.4, 6.4 and 3.1 on 5 df.

## 2. Where it comes from

### 2a. Stat lines: what starters did, by season (per game; points on PPR weights)

| Position | Season | n | Served | Scored | Miss (mean) | Targets | Carries | Catch points | Yard points | TD points | TD points over the pooled line at his served level | Yard + catch points over the line |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RB | 2021 | 408 | 13.9 | 15.4 | +1.50 | 3.7 | 14.4 | 2.9 | 8.4 | 3.82 | +0.03 (z +0.1) | +0.02 (z +0.1) |
| RB | 2022 | 408 | 13.8 | 14.8 | +0.99 | 3.5 | 14.4 | 2.7 | 8.4 | 3.44 | -0.31 (z -1.5) | -0.17 (z -0.7) |
| RB | 2023 | 408 | 13.5 | 14.9 | +1.41 | 3.7 | 14.8 | 2.8 | 8.3 | 3.65 | -0.02 (z -0.1) | +0.03 (z +0.1) |
| RB | 2024 | 407 | 14.1 | 15.9 | +1.79 | 3.3 | 15.4 | 2.7 | 9.0 | 3.97 | +0.10 (z +0.5) | +0.25 (z +1.1) |
| RB | 2025 | 408 | 14.5 | 15.9 | +1.42 | 3.5 | 15.1 | 2.7 | 8.8 | 3.96 | -0.02 (z -0.1) | -0.12 (z -0.5) |
| RB | 2026 | 263 | 14.2 | 15.9 | +1.67 | 3.5 | 15.6 | 2.7 | 8.8 | 4.22 | +0.34 (z +1.2) | -0.00 (z -0.0) |
| WR | 2021 | 610 | 13.3 | 14.5 | +1.21 | 7.7 | 0.3 | 5.0 | 6.5 | 2.54 | +0.02 (z +0.1) | -0.20 (z -0.8) |
| WR | 2022 | 610 | 12.6 | 14.3 | +1.69 | 7.7 | 0.3 | 5.1 | 6.6 | 2.27 | -0.08 (z -0.5) | +0.53 (z +2.1) |
| WR | 2023 | 609 | 13.0 | 15.0 | +1.95 | 7.9 | 0.2 | 5.1 | 6.9 | 2.47 | +0.02 (z +0.1) | +0.55 (z +2.2) |
| WR | 2024 | 611 | 13.0 | 14.7 | +1.69 | 7.7 | 0.3 | 5.1 | 6.6 | 2.67 | +0.22 (z +1.3) | +0.18 (z +0.7) |
| WR | 2025 | 609 | 13.2 | 13.8 | +0.58 | 7.2 | 0.2 | 4.6 | 6.0 | 2.38 | -0.12 (z -0.8) | -1.01 (z -4.0) |
| WR | 2026 | 393 | 12.8 | 14.5 | +1.75 | 7.3 | 0.3 | 4.7 | 6.5 | 2.29 | -0.10 (z -0.5) | -0.07 (z -0.2) |
| TE | 2021 | 203 | 10.3 | 11.8 | +1.53 | 6.5 | 0.0 | 4.4 | 5.2 | 2.01 | -0.13 (z -0.5) | +0.12 (z +0.3) |
| TE | 2022 | 201 | 10.0 | 10.8 | +0.79 | 6.1 | 0.1 | 4.2 | 4.6 | 1.97 | -0.13 (z -0.5) | -0.59 (z -1.8) |
| TE | 2023 | 203 | 9.8 | 11.7 | +1.94 | 6.6 | 0.1 | 4.7 | 5.1 | 1.89 | -0.17 (z -0.6) | +0.61 (z +1.7) |
| TE | 2024 | 202 | 9.9 | 11.9 | +1.95 | 6.5 | 0.1 | 4.7 | 5.1 | 1.99 | -0.10 (z -0.4) | +0.45 (z +1.2) |
| TE | 2025 | 204 | 10.4 | 11.9 | +1.53 | 6.2 | 0.1 | 4.5 | 4.8 | 2.56 | +0.40 (z +1.5) | -0.33 (z -0.9) |
| TE | 2026 | 132 | 10.2 | 11.4 | +1.17 | 6.1 | 0.1 | 4.4 | 4.7 | 2.32 | +0.18 (z +0.6) | -0.41 (z -1.0) |

### 2b. Starters only, by point-in-time group


**RB starters (top 24)**

| Rows | n | Served | Median miss, above | Mean miss v walk-forward mean | 2024 above | 2026 above |
|---|---|---|---|---|---|---|
| carry share input, low third (under 57%) | 768 | 12.7 | +0.47, 53.0% (z +1.7) | +0.40 (z +1.3) | 56% (115) | 48% (64) |
| middle third | 768 | 14.2 | -0.12, 49.3% (z -0.4) | -0.42 (z -1.4) | 49% (144) | 44% (97) |
| high third (72%+) | 768 | 15.1 | +0.07, 50.1% (z +0.1) | +0.36 (z +1.1) | 52% (149) | 54% (103) |
| implied under 19 | 335 | 12.6 | -0.43, 47.5% (z -0.9) | -0.38 (z -0.9) | 45% (51) | 46% (37) |
| implied 19-25 | 1225 | 13.8 | -0.11, 49.5% (z -0.4) | -0.19 (z -0.8) | 49% (218) | 49% (148) |
| implied 25+ | 744 | 14.9 | +0.91, 54.6% (z +2.5) | +0.84 (z +2.5) | 60% (139) | 52% (79) |
| rank member served | 2014 | 14.0 | +0.14, 50.5% (z +0.5) | +0.08 (z +0.4) | 53% (356) | 47% (240) |
| rank member not served | 290 | 13.7 | +0.41, 53.1% (z +1.1) | +0.36 (z +0.7) | 44% (52) | n/a |
| lean to the Base applied (w > 0) | 1003 | 14.2 | +0.40, 52.0% (z +1.3) | +0.41 (z +1.5) | 55% (173) | 50% (111) |
| no lean | 1301 | 13.8 | -0.03, 49.9% (z -0.1) | -0.12 (z -0.5) | 49% (235) | 48% (153) |
| recent TD rate, low third (under 0.45 a game) | 754 | 12.6 | +0.64, 53.3% (z +1.8) | +0.51 (z +1.8) | 48% (112) | 45% (92) |
| middle third | 692 | 13.6 | -0.53, 46.2% (z -1.9) | -0.82 (z -2.7) | 51% (110) | 51% (51) |
| high third (0.65+) | 858 | 15.5 | +0.51, 52.3% (z +1.4) | +0.52 (z +1.6) | 55% (186) | 52% (121) |
| weeks 2-6 | 720 | 13.9 | +0.31, 51.7% (z +0.9) | +0.20 (z +0.7) | 54% (120) | 48% (120) |
| weeks 7-12 | 864 | 14.1 | +0.60, 52.4% (z +1.5) | +0.62 (z +2.0) | 54% (144) | 51% (144) |
| weeks 13+ | 720 | 13.9 | -0.38, 48.1% (z -1.1) | -0.58 (z -1.9) | 48% (144) | n/a |
| rookie | 218 | 13.1 | +0.70, 52.8% (z +0.8) | +0.52 (z +0.9) | n/a | n/a |
| years 2-4 | 1361 | 13.8 | -0.00, 50.0% (z -0.0) | -0.15 (z -0.6) | 50% (247) | 45% (157) |
| years 5+ | 725 | 14.5 | +0.37, 51.9% (z +1.0) | +0.48 (z +1.4) | 55% (146) | 54% (98) |

**WR starters (top 36)**

| Rows | n | Served | Median miss, above | Mean miss v walk-forward mean | 2024 above | 2026 above |
|---|---|---|---|---|---|---|
| target share input, low third (under 20%) | 1152 | 11.4 | +0.36, 52.1% (z +1.4) | +0.28 (z +1.2) | 52% (178) | 55% (159) |
| middle third | 1152 | 12.8 | +0.12, 50.6% (z +0.4) | +0.19 (z +0.7) | 55% (221) | 48% (121) |
| high third (25%+) | 1152 | 14.8 | +0.09, 50.3% (z +0.2) | +0.15 (z +0.5) | 52% (213) | 52% (116) |
| implied under 19 | 439 | 11.7 | -0.46, 49.0% (z -0.4) | -0.53 (z -1.4) | 68% (65) | 51% (49) |
| implied 19-25 | 1872 | 12.8 | +0.31, 51.7% (z +1.4) | +0.32 (z +1.5) | 51% (358) | 52% (219) |
| implied 25+ | 1145 | 13.9 | +0.12, 50.7% (z +0.4) | +0.30 (z +1.1) | 53% (189) | 52% (128) |
| rank member served | 3009 | 13.0 | +0.17, 50.9% (z +1.0) | +0.16 (z +1.0) | 54% (531) | 51% (356) |
| rank member not served | 447 | 12.9 | +0.48, 51.7% (z +0.7) | +0.52 (z +1.2) | 49% (81) | 60% (40) |
| lean to the Base applied (w > 0) | 1553 | 13.2 | +0.07, 50.4% (z +0.3) | +0.12 (z +0.5) | 53% (248) | 54% (180) |
| no lean | 1903 | 12.8 | +0.33, 51.6% (z +1.3) | +0.28 (z +1.3) | 53% (364) | 50% (216) |
| share input 5+ points under the volume model's share | 68 | 12.9 | +0.93, 55.9% (z +0.9) | +1.22 (z +1.0) | n/a | 56% (68) |
| 2-5 under | 106 | 12.8 | +0.09, 50.0% (z +0.0) | +0.41 (z +0.5) | n/a | 50% (106) |
| within 2 | 171 | 12.7 | +0.03, 50.9% (z +0.2) | +0.22 (z +0.3) | n/a | 51% (171) |
| share input 2+ over | 51 | 12.6 | +1.02, 52.9% (z +0.4) | +0.49 (z +0.4) | n/a | 53% (51) |
| recent TD rate, low third (under 0.25 a game) | 555 | 11.3 | +0.50, 53.0% (z +1.4) | +0.38 (z +1.1) | 58% (73) | 55% (99) |
| middle third | 1352 | 12.4 | +0.17, 51.0% (z +0.7) | +0.24 (z +1.0) | 55% (266) | 48% (132) |
| high third (0.45+) | 1549 | 14.1 | +0.09, 50.4% (z +0.3) | +0.11 (z +0.5) | 50% (273) | 53% (165) |
| weeks 2-6 | 1080 | 13.2 | +0.39, 51.7% (z +1.0) | +0.36 (z +1.3) | 54% (180) | 49% (180) |
| weeks 7-12 | 1296 | 12.9 | -0.11, 49.5% (z -0.4) | -0.17 (z -0.7) | 45% (216) | 54% (216) |
| weeks 13+ | 1080 | 12.9 | +0.50, 52.2% (z +1.4) | +0.51 (z +1.7) | 60% (216) | n/a |
| rookie | 296 | 11.9 | +0.26, 51.7% (z +0.6) | +0.57 (z +1.1) | 60% (65) | n/a |
| years 2-4 | 1932 | 13.1 | +0.50, 52.5% (z +2.1) | +0.24 (z +1.2) | 54% (328) | 52% (249) |
| years 5+ | 1228 | 13.1 | -0.35, 48.5% (z -1.0) | +0.07 (z +0.3) | 50% (219) | 51% (118) |

**TE starters (top 12)**

| Rows | n | Served | Median miss, above | Mean miss v walk-forward mean | 2024 above | 2026 above |
|---|---|---|---|---|---|---|
| target share input, low third (under 17%) | 384 | 8.8 | +0.75, 54.9% (z +2.0) | +0.19 (z +0.6) | 51% (74) | 60% (30) |
| middle third | 384 | 10.0 | -0.08, 49.2% (z -0.3) | -0.03 (z -0.1) | 55% (69) | 39% (41) |
| high third (20%+) | 384 | 11.5 | +0.56, 52.9% (z +1.1) | +0.77 (z +1.8) | 59% (61) | 56% (61) |
| implied under 19 | 137 | 9.6 | -0.24, 48.2% (z -0.4) | +0.61 (z +0.9) | n/a | n/a |
| implied 19-25 | 567 | 9.8 | -0.08, 49.6% (z -0.2) | -0.16 (z -0.5) | 51% (101) | 52% (64) |
| implied 25+ | 448 | 10.6 | +1.15, 57.1% (z +3.1) | +0.81 (z +2.3) | 59% (76) | 55% (51) |
| rank member served | 1148 | 10.1 | +0.44, 52.3% (z +1.5) | +0.29 (z +1.3) | 55% (204) | 52% (132) |
| rank member not served | 4 | too few | | | | |
| lean to the Base applied (w > 0) | 570 | 10.4 | +0.96, 54.9% (z +2.3) | +0.75 (z +2.3) | 58% (99) | 51% (68) |
| no lean | 582 | 9.8 | -0.03, 49.8% (z -0.1) | -0.12 (z -0.4) | 52% (105) | 52% (64) |
| share input 5+ points under the volume model's share | 11 | too few | | | | |
| 2-5 under | 24 | too few | | | | |
| within 2 | 68 | 9.7 | +0.68, 52.9% (z +0.5) | -0.01 (z -0.0) | n/a | 53% (68) |
| share input 2+ over | 29 | too few | | | | |
| recent TD rate, low third (under 0.25 a game) | 284 | 9.4 | +1.18, 54.6% (z +1.6) | +1.02 (z +2.2) | 54% (82) | n/a |
| middle third | 281 | 9.6 | -0.16, 47.7% (z -0.8) | -0.41 (z -1.1) | 45% (40) | n/a |
| high third (0.35+) | 587 | 10.6 | +0.59, 53.5% (z +1.7) | +0.30 (z +1.0) | 61% (82) | 49% (89) |
| weeks 2-6 | 360 | 9.7 | +0.72, 52.8% (z +1.0) | +0.65 (z +1.7) | 55% (60) | 53% (60) |
| weeks 7-12 | 432 | 10.2 | +0.55, 51.6% (z +0.7) | +0.02 (z +0.0) | 51% (72) | 50% (72) |
| weeks 13+ | 360 | 10.4 | +0.32, 52.8% (z +1.1) | +0.32 (z +0.8) | 58% (72) | n/a |
| rookie | 92 | 10.4 | +0.31, 51.1% (z +0.2) | +0.55 (z +0.7) | n/a | n/a |
| years 2-4 | 532 | 10.0 | +0.65, 53.2% (z +1.5) | +0.49 (z +1.5) | 55% (86) | 54% (84) |
| years 5+ | 528 | 10.1 | +0.33, 51.7% (z +0.8) | +0.09 (z +0.3) | 54% (102) | 49% (47) |

### 2c. The Blend's members on today's starters, each with its own walk-forward constant shift

| Position | Member | Starters: median miss, above | 2024 | 2026 | The rest | MAE on starters |
|---|---|---|---|---|---|---|
| RB | median regression (L2) | +0.40, 52.0% (z +1.9) | +0.52, 51.7% (z +0.7) | +0.45, 54.9% (z +1.6) | -0.02, 47.7% (z -3.3) | 6.769 |
| RB | boosted trees (M1) | +0.73, 53.7% (z +3.6) | +0.99, 54.9% (z +2.1) | +0.86, 53.4% (z +1.1) | +0.00, 48.5% (z -2.2) | 6.823 |
| RB | recipe E3 | +0.07, 50.3% (z +0.3) | +0.35, 51.7% (z +0.7) | -0.01, 50.0% (z +0.0) | +0.00, 49.0% (z -1.5) | 6.635 |
| RB | rank recipe (R3) | +0.24, 51.3% (z +1.3) | +0.55, 52.2% (z +0.9) | +0.02, 50.4% (z +0.1) | +0.00, 49.6% (z -0.5) | 6.631 |
| RB | Base | -0.04, 49.8% (z -0.2) | +0.53, 51.2% (z +0.5) | -0.10, 49.6% (z -0.1) | +0.00, 48.1% (z -2.8) | 6.619 |
| RB | served | +0.18, 50.8% (z +0.8) | +0.57, 52.0% (z +0.8) | -0.03, 49.2% (z -0.2) | +0.00, 49.4% (z -0.9) | 6.622 |
| RB | Sleeper (benchmark) | -1.14, 44.8% (z -5.1) | +0.22, 50.5% (z +0.2) | -1.33, 45.5% (z -1.5) | -0.20, 45.1% (z -7.2) | 6.736 |
| WR | median regression (L2) | +0.34, 51.7% (z +2.0) | +1.14, 54.9% (z +2.3) | +0.91, 52.8% (z +1.1) | -0.06, 47.4% (z -4.7) | 6.777 |
| WR | boosted trees (M1) | +0.59, 53.0% (z +3.4) | +0.96, 55.7% (z +2.7) | +0.82, 54.5% (z +1.7) | +0.00, 49.1% (z -1.6) | 6.807 |
| WR | recipe E4 | +0.55, 52.3% (z +2.6) | +1.23, 55.7% (z +2.7) | +1.19, 53.3% (z +1.2) | +0.00, 48.9% (z -2.0) | 6.769 |
| WR | rank recipe (R3) | +0.22, 51.1% (z +1.3) | +0.88, 53.6% (z +1.7) | +0.35, 51.8% (z +0.7) | +0.00, 49.7% (z -0.6) | 6.716 |
| WR | Base | +0.40, 52.0% (z +2.3) | +1.12, 54.1% (z +1.9) | +0.77, 53.3% (z +1.2) | -0.15, 47.3% (z -4.9) | 6.818 |
| WR | served | +0.21, 51.0% (z +1.1) | +0.67, 53.1% (z +1.4) | +0.42, 51.8% (z +0.7) | +0.00, 49.4% (z -1.2) | 6.716 |
| WR | Sleeper (benchmark) | -1.39, 43.5% (z -7.4) | -0.56, 47.2% (z -1.2) | -0.38, 47.5% (z -1.0) | -0.68, 42.1% (z -14.4) | 6.879 |
| TE | median regression (L2) | +0.45, 52.3% (z +1.6) | +1.08, 53.9% (z +1.2) | +0.22, 50.8% (z +0.2) | -0.08, 46.3% (z -4.7) | 5.728 |
| TE | boosted trees (M1) | +0.52, 53.3% (z +2.3) | +0.54, 52.5% (z +0.7) | +0.25, 50.8% (z +0.2) | -0.05, 46.3% (z -4.7) | 5.730 |
| TE | recipe E6 | +0.51, 53.3% (z +2.3) | +0.95, 53.4% (z +1.1) | +0.42, 52.3% (z +0.5) | -0.02, 47.5% (z -3.2) | 5.667 |
| TE | rank recipe (R3) | +0.48, 52.6% (z +1.8) | +0.97, 55.4% (z +1.6) | +0.61, 51.5% (z +0.3) | +0.00, 48.4% (z -2.1) | 5.655 |
| TE | Base | +0.39, 52.6% (z +1.8) | +0.98, 54.4% (z +1.3) | +0.20, 51.5% (z +0.3) | -0.12, 46.5% (z -4.6) | 5.650 |
| TE | served | +0.44, 52.3% (z +1.6) | +0.91, 54.9% (z +1.5) | +0.51, 51.5% (z +0.3) | -0.02, 48.3% (z -2.2) | 5.645 |
| TE | Sleeper (benchmark) | -1.36, 42.5% (z -5.2) | -0.54, 47.5% (z -0.7) | -1.67, 41.7% (z -1.9) | -0.88, 37.3% (z -17.0) | 5.812 |

### 2d. Slope: scored on served among starters (1 = no shrinkage), and the level a calibrated median needs

| Position | Median-regression slope of scored on served, starters | all rows | Median miss by served band |
|---|---|---|---|
| RB | 0.967 | 1.013 | 0-4: +0.00 ; 4-7: -0.08 ; 7-10: +0.31 ; 10-13: +0.44 ; 13-16: -0.05 ; 16-+: -0.04 |
| WR | 1.016 | 1.013 | 0-4: +0.00 ; 4-7: -0.03 ; 7-10: +0.08 ; 10-13: +0.17 ; 13-16: +0.10 ; 16-+: +0.56 |
| TE | 0.951 | 1.036 | 0-4: -0.03 ; 4-7: +0.12 ; 7-10: +0.05 ; 10-13: +0.52 ; 13-16: +0.40 |

Reading:

- **2a. Stat lines.** Against the pooled line at the same served level, touchdowns are within 0.4 points in every
  season. Yards and catches move: WR 2022 and 2023 +0.5 (z 2.1, 2.2), 2025 -1.0 (z -4.0); 2024 is +0.2 on each
  and 2026 is on the line. So 2024 and 2026 are not a touchdown run, and 2026's median miss is not in the mean.
- **2b. Role size.** The highest-share third of starters is level at every position. The low third runs highest
  (RB 53.0%, WR 52.1%, TE 54.9%, z 1.4 to 2.0): the opposite of high-usage players pulled to the middle.
- **2b. Pro-rata share.** Only 2026 rows carry the volume model's share. Starters whose share input sits 5+ points
  under it: 55.9% above (n 68, z +0.9). Not established; the McConkey report's wider cut read z +1.1.
- **2b. Lines.** Implied 25+: RB +0.91 (54.6%, z +2.5), TE +1.15 (57.1%, z +3.1), WR +0.12. The line lean already
  moves these rows toward the Base model; rows with a lean run over at TE (54.9%, z +2.3), not at WR.
- **2b. Rank member.** Where it is not served (midweek rows) starters read 53.1% (RB) and 51.7% (WR), about a
  point higher than with it, on few rows (z 0.7 to 1.1).
- **2b. Touchdown rate, weeks, experience.** No ordered pattern; the low-touchdown third runs a little over
  (53 to 55%, z 1.4 to 1.8). WR starters in years 2-4: 52.5% (z +2.1), years 5+ 48.5%; about 30 groups were read.
- **2c. Members.** Each member alone is under on starters, the trees most (RB 53.7%, z 3.6; WR 53.0%, z 3.4;
  TE 53.3%, z 2.3), the median regression next (52.0%, 51.7%, 52.3%), the rank recipe least (51.3%, 51.1%, 52.6%).
  The served number is as well centred as any member and the most accurate on starters at WR and TE; at RB the Base is level and 0.003 better.
- **2d. Slope.** 0.97, 1.02, 0.95 among starters: no compression left to undo.

## 3. Does it matter for decisions?

A correction that rises with the number keeps the order inside a position, so start/sit between two players at
one position cannot change. What can: a FLEX call across positions, and a waiver gain against the 0.5 bar. The
"table" below is every position on its own walk-forward level table (WR already is).

### 3a. The size of the correction a point-in-time level table makes (level table minus today's served)

| Position | Starters: mean move | largest up / down | The rest: mean move | Same-position pairs whose order flips |
|---|---|---|---|---|
| RB | +0.16 | +0.66 / -0.70 | -0.02 | 371 of 277196 |
| WR | +0.00 | +0.00 / +0.00 | +0.00 | 0 of 735899 |
| TE | +0.27 | +0.83 / -0.84 | -0.03 | 191 of 151071 |

### 3b. FLEX calls across positions (pairs in the same week, both served 7+, within 3 points)

| Seasons | Pairs | Order flips with every position on its level table | Today picks the higher scorer | With the table | Flipped pairs: today right | table right |
|---|---|---|---|---|---|---|
| 2021-26 | 154898 | 8403 (5.4%) | 55.2% | 55.2% | 4224 | 4179 |
| 2026 | 18990 | 893 (4.7%) | 55.2% | 55.2% | 444 | 449 |
| 2024 | 25530 | 1724 (6.8%) | 55.0% | 54.9% | 870 | 854 |

### 3c. Waiver bar: a starter-level player against one below the line, same position (gain bar 0.5)

| Position | Pairs (starter v a player ranked in the next group, same week) | Gain crosses 0.5 with the table | Share | Mean change in the gain | Starter outscored him (share) | by (mean points) | our gain (mean) |
|---|---|---|---|---|---|---|---|
| RB | 55296 | 38 | 0.07% | +0.07 | 74.1% | +6.78 | +6.95 |
| WR | 124416 | 0 | 0.00% | +0.00 | 70.6% | +5.93 | +6.05 |
| TE | 13824 | 52 | 0.38% | +0.28 | 65.5% | +3.65 | +3.69 |

### 3d. Starter v next group on the mean: what a waiver sum is under by

| Position | Season | Scored gap (starters - next group) | Served gap (median) | Walk-forward mean gap | Under by (median) | Under by (mean) |
|---|---|---|---|---|---|---|
| RB | all | +6.78 | +6.95 | +6.95 | -0.17 | -0.17 |
| RB | 2021 | +6.74 | +6.73 | +6.74 | +0.01 | +0.00 |
| RB | 2022 | +6.08 | +6.60 | +6.60 | -0.52 | -0.53 |
| RB | 2023 | +6.61 | +6.72 | +6.70 | -0.11 | -0.09 |
| RB | 2024 | +7.71 | +7.21 | +7.20 | +0.50 | +0.51 |
| RB | 2025 | +6.85 | +7.36 | +7.35 | -0.51 | -0.51 |
| RB | 2026 | +6.68 | +7.19 | +7.19 | -0.51 | -0.51 |
| WR | all | +5.93 | +6.05 | +5.94 | -0.12 | -0.02 |
| WR | 2021 | +5.50 | +5.93 | +5.88 | -0.43 | -0.38 |
| WR | 2022 | +6.20 | +5.72 | +5.88 | +0.48 | +0.32 |
| WR | 2023 | +6.74 | +6.30 | +6.15 | +0.44 | +0.59 |
| WR | 2024 | +5.78 | +6.28 | +6.05 | -0.50 | -0.27 |
| WR | 2025 | +5.36 | +6.16 | +5.94 | -0.80 | -0.58 |
| WR | 2026 | +6.01 | +5.79 | +5.67 | +0.21 | +0.33 |
| TE | all | +3.65 | +3.69 | +3.69 | -0.05 | -0.05 |
| TE | 2021 | +4.14 | +4.01 | +3.98 | +0.14 | +0.17 |
| TE | 2022 | +2.86 | +4.17 | +4.16 | -1.32 | -1.30 |
| TE | 2023 | +4.00 | +3.78 | +3.82 | +0.22 | +0.18 |
| TE | 2024 | +3.41 | +3.60 | +3.61 | -0.18 | -0.20 |
| TE | 2025 | +3.49 | +3.12 | +3.12 | +0.37 | +0.37 |
| TE | 2026 | +4.15 | +3.37 | +3.35 | +0.78 | +0.80 |

Reading:

- **3a.** The table would move RB starters +0.16 and TE starters +0.27 on average, at most 0.8 either way.
- **3b.** 5.4% of close cross-position pairs flip, and the flipped pairs split 4,224 right today against 4,179
  with the table: no better than a coin.
- **3c.** A gain crosses the 0.5 bar in 0.07% (RB), 0% (WR) and 0.38% (TE) of starter-v-next-group pairs.
- **3d.** The starter's edge over the next group is served at 6.95, 6.05 and 3.69 and scored at 6.78, 5.93 and
  3.65. A waiver sum is not short-changing the starter; by season it swings +-0.5 (TE 2022 -1.3, 2026 +0.8).
- **The ledger** (`origin/ledger`) holds Weeks 12 to 15 only, and every rostered player only from Week 15, so
  it cannot grade flips yet. Its Week 15 rows gave the live mean offsets above.

## 4. The registered fixes and their verdicts

Registered before scoring (commit 8bb9c5a), one primary per position, scored with `protocol.verdict` on identical
rows, paired, clustered by game. The 25-point line was chosen from table 2b, on the rows it is then scored on;
the lift itself is walk-forward.

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| RB starters over | rb_hi_line | primary | RB rows whose team's implied total is 25+: served x (1 + g); g = weighted median of scored/served - 1 (weights served, rows served 1+) on earlier graded implied-25+ rows minus the same on earlier other rows, walk-forward, 0 until 100 earlier 25+ rows, clipped +-0.3. Every RB row at 25+, not starters only. Targeted rows: each week's top 24 by today's number at 25+. | 2026-12-16T20:32:08 | RB -0.010% z -0.13; starters +0.28% z 0.66 |
| RB starters over | rb_level_shift | diagnostic | diagnostic: the walk-forward median shift read by level (blend_model.level_shift_table) in place of the constant, as at WR | 2026-12-16T20:32:08 | RB -0.020% z -0.41; starters -0.05% z -0.6 |
| TE starters over | te_hi_line | primary | TE: the same implied-25+ layer as rb_hi_line. Targeted rows: top 12 at 25+. | 2026-12-16T20:32:08 | TE -0.030% z -0.25; starters +0.32% z 0.38 |
| TE starters over | te_level_shift | diagnostic | diagnostic: the level table in place of the constant shift | 2026-12-16T20:32:08 | TE -0.090% z -1.07; starters -0.12% z -0.6 |
| WR starters over | wr_no_primary | primary | WR: no change. Nothing stands out after the level shift (starters 51.0% above, z 1.1; season spread within chance), so the registered primary is today's number through the same path (scores 0). | 2026-12-16T20:32:08 | WR +0.000% z 0.0; starters +0.00% z 0.0 |
| WR starters over | wr_season_top | diagnostic | diagnostic: on top of the level shift, rows whose unleaned number is 10+ add this season's own median miss of earlier 10+ rows, shrunk k/(k+100) | 2026-12-16T20:32:08 | WR -0.040% z -0.82; starters -0.09% z -0.8 |
| WR starters over | wr_hi_line | diagnostic | diagnostic: the implied-25+ layer at WR | 2026-12-16T20:32:08 | WR -0.090% z -2.29; starters -0.50% z -1.79 |
| WR starters over | wr_level_shift_check | diagnostic | diagnostic: today's level shift against the constant (the adopted change, re-scored on this frame) | 2026-12-16T20:32:08 | WR -0.030% z -0.97; starters -0.05% z -0.58 |

| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted rows | Targeted 2026 | Targeted above the number | Verdict |
|---|---|---|---|---|---|---|---|---|
| rb_hi_line | -0.010% (z -0.13) | 4/6 | -0.21 -0.13 +0.12 +0.30 -0.01 -0.09 | z -0.36 | +0.28% (z 0.66) | +0.15% (z 0.11) | 54.6% -> 51.1% | sound |
| rb_level_shift | -0.020% (z -0.41) | 4/6 | -0.03 +0.06 +0.41 -0.02 -0.32 -0.18 | z -1.45 | -0.05% (z -0.6) | -0.39% (z -1.94) | 50.8% -> 50.0% | fail (not adopted: 2026 worse beyond noise (z -1.45)) |
| wr_no_primary | +0.000% (z 0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | z 0.0 | +0.00% (z 0.0) | +0.00% (z 0.0) | 51.0% -> 51.0% | sound |
| wr_season_top | -0.040% (z -0.82) | 5/6 | -0.01 -0.05 -0.04 +0.01 -0.04 -0.10 | z -0.83 | -0.09% (z -0.8) | -0.23% (z -0.83) | 51.0% -> 50.5% | fail (not adopted: pooled gain not above 2 SE (z -0.82); worse on 2026 (-0.0046)) |
| wr_hi_line | -0.090% (z -2.29) | 1/6 | -0.41 -0.05 -0.03 +0.01 -0.03 -0.01 | z -1.17 | -0.50% (z -1.79) | -0.08% (z -1.21) | 50.7% -> 50.2% | fail (not adopted: pooled worse beyond noise (z -2.29); 2026 worse beyond noise (z -1.17); worse on the rows it targets (z -1.79, n 1145)) |
| wr_level_shift_check | -0.030% (z -0.97) | 4/6 | -0.02 -0.12 -0.07 +0.02 -0.05 +0.04 | z 0.69 | -0.05% (z -0.58) | +0.12% (z 0.91) | 51.0% -> 51.0% | fail (not adopted: pooled gain not above 2 SE (z -0.97)) |
| te_hi_line | -0.030% (z -0.25) | 5/6 | -0.50 -0.12 +0.13 +0.24 +0.18 -0.12 | z -0.42 | +0.32% (z 0.38) | +0.06% (z 0.03) | 57.1% -> 51.8% | sound |
| te_level_shift | -0.090% (z -1.07) | 5/6 | +0.06 -0.60 -0.11 +0.25 -0.11 -0.04 | z -0.2 | -0.12% (z -0.6) | -0.04% (z -0.07) | 52.3% -> 50.6% | fail (not adopted: pooled worse beyond noise (z -1.07)) |

g by season (last week of each): RB 2021: +0.050 2022: +0.017 2023: +0.045 2024: +0.068 2025: +0.056 2026: +0.054; WR 2021: +0.035 2022: -0.004 2023: +0.003 2024: +0.006 2025: +0.005 2026: +0.002; TE 2021: +0.051 2022: +0.081 2023: +0.070 2024: +0.066 2025: +0.075 2026: +0.075

- **`rb_hi_line`, `te_hi_line` (primaries):** sound path only, at a level effect. They centre the targeted rows
  (54.6% to 51.1%, 57.1% to 51.8%) and the lift has the same sign every season (RB +2 to +7%, TE +5 to +8%), but
  accuracy does not move: RB -0.01% (z -0.1; 2021 and 2022 lose), TE -0.03% (z -0.3; 2021 -0.50%). Neither is
  a 2-SE or small-win result; expected realised gain is nil.
- **`wr_no_primary`:** today's number, scores 0. WR has no fix to make.
- **Diagnostics:** the level table at RB fails (2026 z -1.5) and at TE fails (pooled z -1.1); the in-season WR
  top shift fails (-0.04%, z -0.8); the 25+ lift at WR fails (z -2.3). The WR level shift re-scored on this
  frame: -0.03% (z -1.0), flagged above.

**Recommendation:** leave RB and TE as they are, and re-read the implied-25+ rows at the 4-week check of the line
lean. If the owner wants the centring under the sound-and-not-harmful rule, it belongs in the Blend's lean step:
the weekly training job would write the walk-forward `g` on the RB and TE exports (as `train_blend.shift_table`
does for WR), and `Blend.score` would apply it to this week's and next week's row after the line lean, with the
output guard still on the unleaned number and the ledger recording it. That is a served-number change, so it
needs the full check first (rows rebuilt, every view, a live replay).

## 5. Limits and what was not done

- The served mean is a stand-in (above). A walk-forward series of the Base model's mean would settle the TE read.
- WR rows: 11,900 here against the training file's 13,331 (this frame keeps rows the Base model's weekly rows
  hold), and the level tables are rebuilt on them, so numbers differ a little from the McConkey report's.
- No flip count on the ledger (too few weeks); no full check; no live replay.
- About 30 groups and 7 members were read at 3 positions; a z of 2 to 2.5 in one group is expected by chance.
  The implied-25+ group is the only one beyond 2 SE at two positions.
- Dropped: a season-level learner (the seasons are within chance), the level table at RB and TE, the WR 25+ lift.
- Next, if anything: the trees member is the most under on starters at all three positions (z 2.3 to 3.6); a
  starter-weighted fit of that member is a training-job idea for the backlog.
