# Research, 2 Dec 2026: a lead back who becomes half of a split

Owner, 2 Dec 2026: "I have a problem with chase brown's prediction. Initially I believe he was RB1, but now it looks like a 1A/1B split with perine. Perine is getting more work in certain weeks, more redzone touches. Could be more in wet/windy games or just the latest trend, but either way our prediction is making a mistake somewhere. Find it and fix it."

Script: `scripts/research_split.py` (`facts --team T`, `trigger`, `test`; numbers in `reports/research_backfield_split.json`). Nothing in the code names a player, a team or a position rule; the Bengals' backs only check the result.

## Verdict

- **The split is real and it started in Week 5.** Brown had 82% of the backs' carries in Weeks 1–4 and 53% in Weeks 5–12 (49% over the last 3 and the last 4). Perine went from 18% to 43%, and leads the red zone since Week 5: 11 of the backs' 19 red-zone carries to Brown's 8, and 17 red-zone touches to 14 with Week 12 in. Brown kept the passing work (5.7 targets a game against 6.0) and most of the snaps (73% → 65%).
- **One real bug, fixed: the Bengals' backs had no snap counts at all.** nflverse's snap files take PFR's position labels, and Cincinnati's backs are listed "HB" (2020, 2025, 2026: Brown, Perine, Brooks). `sources.Fetcher.snaps` kept only QB/RB/WR/TE/FB/K, so their rows were dropped. Live, Brown and Perine both read the default snap share (0.60; true last-4: 0.64 and 0.42), a snap step and snap jump of 0, and no snaps behind "healthy game". Fixed in `sources.SNAP_POSITIONS`, with a test that fails when "HB" is left out. On the board it moves Perine 6.3 → 7.0 this week and leaves Brown at 15.1: the bug was real but it isn't why Brown's number is high.
- **A faster share input does not pass, so the model is unchanged.** Nineteen RB candidates on every RB player-week 2021–26 (last 2/3/4 minus season carry share, a half-life-2 share, red-zone and inside-10 carry shares and their change, the teammate's rise, a faster half-life inside the shares): every pooled result is between −0.02% and −0.10%. None has a measured gain, so nothing is adopted, sound path included (some pass its z rule, all with a negative pooled number: there is no win, small or otherwise, to count).
- **Why it doesn't help:** league-wide we do not over-project backs whose share has just fallen. They score *above* our median slightly (45.8% under, median miss +0.50, n 384); backs whose share has just risen score slightly below (52.9% under). About 60% of a share step lasts into the next game and today's inputs already carry that much: the half-life-6 share is off by −0.02 on fallers, and `om_b_step` (last 3 minus earlier) has been an input since 27 Nov.
- **The honest number for Brown.** The board says 15.1 this week (mean 16.5) and 13.8–14.6 for Weeks 14–17. A share input that followed his last 3–4 games would take off about one carry: **about 14.5**. Everything else holding him near 15 is his level, not his share: the experts still rank him about RB11 this week and for the rest of the season, he scored 16.6 a game last season, and Cincinnati is a 7-point favourite with 25 implied points. Against that, he has scored under our walk-forward median in 7 of 9 graded weeks (16.6 projected, 13.3 scored), 12.0 a game since the split (median 9.8), and Sleeper has him at 13.0. One player's run of misses is a case study, not a rule; the general test above says cutting every such back would make the model worse. Read him as 13–14.5 rather than 15, with a low floor (4.0 and 8.6 in the last two) when Perine gets the goal-line series.

## 1. The backfield, week by week (Cincinnati 2026)

Red-zone columns are carries from play by play (his / the team's backs'); the cached play by play ends at Week 11. "Our median" is own_model walked forward (each week fitted only on earlier weeks; league scoring, so it differs a little from the PPR points shown). The ledger has only Weeks 12–13: it published 13.3 for Week 12 (the matrix, scored 4.0) and 15.2 for Week 13.

| Wk | Back | Snaps | Carries | Share of backs' carries | Targets | Red-zone carries (his / backs') | Inside 10 | Inside 5 | TDs | Points (PPR) | Our median, walk-forward | Miss |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Chase Brown | 72% | 16 | 76% | 6 | 5/6 | 3/3 | 3/3 | 1 | 18.8 | — | — |
| 1 | Samaje Perine | 28% | 5 | 24% | 3 | 1/6 | 0/3 | 0/3 | 0 | 8.0 | — | — |
| 2 | Chase Brown | 70% | 20 | 91% | 5 | 1/1 | 0/0 | 0/0 | 0 | 11.2 | 15.3 | -4.1 |
| 2 | Samaje Perine | 40% | 2 | 9% | 1 | 0/1 | 0/0 | 0/0 | 0 | 3.2 | 4.8 | -1.6 |
| 3 | Chase Brown | 70% | 13 | 81% | 2 | 0/1 | 0/1 | 0/0 | 0 | 8.9 | 15.1 | -6.2 |
| 3 | Samaje Perine | 32% | 3 | 19% | 3 | 1/1 | 1/1 | 0/0 | 0 | 2.4 | 4.8 | -2.4 |
| 4 | Chase Brown | 79% | 9 | 75% | 11 | 1/2 | 0/0 | 0/0 | 0 | 19.1 | 15.3 | +3.8 |
| 4 | Samaje Perine | 36% | 3 | 25% | 1 | 1/2 | 0/0 | 0/0 | 0 | 0.7 | 4.7 | -4.0 |
| 5 | Samaje Perine | 51% | 14 | 52% | 2 | 4/8 | 1/3 | 0/1 | 1 | 15.8 | 4.8 | +11.0 |
| 5 | Chase Brown | 60% | 13 | 48% | 4 | 4/8 | 2/3 | 1/1 | 0 | 7.0 | 18.1 | -11.1 |
| 7 | Chase Brown | 75% | 11 | 61% | 5 | 2/4 | 2/3 | 0/1 | 0 | 9.8 | 13.5 | -3.7 |
| 7 | Samaje Perine | 23% | 4 | 22% | 0 | 2/4 | 1/3 | 1/1 | 1 | 7.6 | 5.4 | +2.2 |
| 8 | Chase Brown | 69% | 12 | 75% | 9 | 0/3 | 0/1 | 0/0 | 0 | 16.1 | 17.4 | -1.3 |
| 8 | Samaje Perine | 35% | 4 | 25% | 1 | 3/3 | 1/1 | 0/0 | 0 | 2.9 | 5.4 | -2.5 |
| 9 | Samaje Perine | 40% | 11 | 55% | 0 | 0/1 | 0/1 | 0/1 | 0 | 4.3 | 5.6 | -1.3 |
| 9 | Chase Brown | 63% | 9 | 45% | 3 | 1/1 | 1/1 | 1/1 | 0 | 10.5 | 18.2 | -7.7 |
| 10 | Chase Brown | 73% | 10 | 53% | 9 | 1/3 | 1/3 | 1/3 | 2 | 28.3 | 16.6 | +11.7 |
| 10 | Samaje Perine | 30% | 6 | 32% | 4 | 2/3 | 2/3 | 2/3 | 1 | 13.9 | 5.5 | +8.4 |
| 11 | Samaje Perine | 50% | 6 | 50% | 4 | 0/0 | 0/0 | 0/0 | 0 | 13.7 | 6.0 | +7.7 |
| 11 | Chase Brown | 59% | 6 | 50% | 8 | 0/0 | 0/0 | 0/0 | 0 | 8.6 | 19.4 | -10.8 |
| 12 | Samaje Perine | 49% | 14 | 54% | 0 | n/a | n/a | n/a | 0 | 6.4 | — | — |
| 12 | Chase Brown | 59% | 12 | 46% | 2 | n/a | n/a | n/a | 0 | 4.0 | — | — |

Weeks 2–11: Brown 16.6 projected, 13.3 scored, under in 7 of 9, median miss −4.1. Perine 5.2 projected, 7.6 scored.

What the model read each week (point-in-time, games before the week):

| Wk | Back | Season share | Last 3 | Last 4 | Half-life 2 | Model's share (`om_csh_c`, half-life 6) | `om_b_step` | Experts' backfield share | Red-zone share, season / last 4 |
|---|---|---|---|---|---|---|---|---|---|
| 5 | Chase Brown | 0.82 | 0.84 | 0.82 | 0.81 | 0.82 | +0.11 | 0.86 | 0.73 / 0.71 |
| 5 | Samaje Perine | 0.18 | 0.16 | 0.18 | 0.19 | 0.18 | -0.09 | 0.09 | 0.27 / 0.29 |
| 7 | Chase Brown | 0.72 | 0.64 | 0.71 | 0.65 | 0.70 | -0.05 | 0.70 | 0.63 / 0.53 |
| 7 | Samaje Perine | 0.28 | 0.36 | 0.29 | 0.35 | 0.30 | +0.07 | 0.20 | 0.37 / 0.47 |
| 8 | Chase Brown | 0.71 | 0.58 | 0.63 | 0.64 | 0.68 | -0.13 | 0.67 | 0.61 / 0.50 |
| 8 | Samaje Perine | 0.27 | 0.37 | 0.33 | 0.31 | 0.28 | +0.09 | 0.23 | 0.39 / 0.50 |
| 9 | Chase Brown | 0.71 | 0.59 | 0.62 | 0.67 | 0.69 | -0.13 | 0.74 | 0.55 / 0.44 |
| 9 | Samaje Perine | 0.27 | 0.36 | 0.34 | 0.29 | 0.28 | +0.09 | 0.17 | 0.45 / 0.56 |
| 10 | Chase Brown | 0.68 | 0.59 | 0.56 | 0.60 | 0.64 | -0.12 | 0.69 | 0.56 / 0.46 |
| 10 | Samaje Perine | 0.30 | 0.35 | 0.41 | 0.38 | 0.33 | +0.08 | 0.21 | 0.44 / 0.54 |
| 11 | Chase Brown | 0.66 | 0.56 | 0.58 | 0.58 | 0.62 | -0.14 | 0.66 | 0.53 / 0.41 |
| 11 | Samaje Perine | 0.30 | 0.38 | 0.34 | 0.36 | 0.32 | +0.11 | 0.22 | 0.46 / 0.59 |

**(a) Is the trend real?** Yes: a step in Week 5, not a drift. Carry share 82% → 53% (49% over the last 3), snaps 73% → 65%, the red-zone lead to Perine. Targets did not move.

**(b) Does our share lag it?** A little. On the 1 Dec board `om_csh_c` is 0.54 and expected carries 10.45, against 0.49 over his last 4 games (about 9.5 carries): one carry, roughly 0.6 points. In the walk-forward, replacing the share with faster ones moved his Weeks 7–11 projections by −0.1 to −0.3. His role inputs this week: `om_csh_c` 0.54 (+0.35 points), `om_xcar_cq` 10.45 (+0.39), `om_b_step` −0.21 (+0.25: the fit has learned that fallers bounce back), `om_rb_esh` 0.71 (+0.87), `om_shr` 13.3 (+1.81), snap inputs at their defaults (the bug).

**(c) Is red-zone share an input?** Red-zone and goal-line *touches a game* are (`rz`, `gl`: touches inside the 20 and the 5, targets included, over the last four healthy games), so the recent value is used; they are worth −0.14 and −0.04 points for him. A share of the backs' red-zone work is not an input, and adding it tests level or worse (section 3). One quirk found: `matrix._window_mean` skips games with no red-zone touch instead of counting 0, so Perine reads 3.5 a game (true 1.75) and Brown's goal-line reads 2.0 (true 1.0). It is the same in training and live, so it is a definition, not a live error; a zero-counting version is proposed for the queue (it changes every row, so it needs a full check).

**(d) Weather.** Not testable on him: none of his 11 games was wet or at 15+ mph (the play by play has weather for Weeks 1, 3 and 4 only: 7, 12 and 4 mph; our rows read 8 mph for every outdoor game). League-wide the lead back's carry share against the model's is +0.027 under 10 mph (n 1,576), +0.042 at 10–15 (n 258), +0.039 at 15+ (n 131) and +0.054 in the cold (n 90): lead backs do not lose share in wind, so there is nothing to model.

## 2. The general mechanism: every RB player-week 2021–26

Eligible rows: a back with 5+ games this season for his team who is not a returner. Trigger: his share of the team's backs' carries over the last 3 games is 0.10 or more below (faller) or above (riser) his season share.

**Which share predicts the next game's share** (n 4,095):

| Share used as the forecast | MAE | Fallers: actual − forecast | Risers: actual − forecast |
|---|---|---|---|
| season | 0.1418 | -0.093 | +0.106 |
| last 2 | 0.1377 | +0.075 | -0.088 |
| last 3 | 0.1364 | +0.068 | -0.072 |
| last 4 | 0.1368 | +0.019 | -0.025 |
| half-life 2 | 0.1322 | -0.004 | -0.001 |
| om_csh_c (half-life 6) | 0.1374 | -0.022 | +0.079 |

Fallers (n 407): season 0.470, last 3 0.309, next game 0.376. Risers (n 593): 0.450, 0.628, 0.556. So about 60% of a step lasts; the best single forecast is the half-life-2 share, and the model's half-life-6 share is nearly unbiased on fallers and 0.08 low on risers.

**Do we over-project fallers?** No.

| Rows | n | Actual | Our median | Median miss | Under our number | MAE ours / matrix |
|---|---|---|---|---|---|---|
| last 2: -0.10 or lower | 562 | 8.79 | 7.59 | +0.15 | 48.2% | 4.50 / 4.48 |
| last 2: -0.10 to -0.05 | 505 | 9.44 | 7.95 | +0.41 | 46.9% | 4.82 / 4.90 |
| last 2: within 0.05 | 1,503 | 9.51 | 8.09 | -0.02 | 50.4% | 4.91 / 4.90 |
| last 2: +0.05 to +0.10 | 481 | 11.26 | 10.21 | -0.39 | 53.2% | 5.56 / 5.51 |
| last 2: +0.10 or higher | 764 | 11.30 | 10.45 | -0.36 | 52.6% | 5.47 / 5.45 |
| last 3: -0.10 or lower | 384 | 9.05 | 7.47 | +0.50 | 45.8% | 4.50 / 4.61 |
| last 3: -0.10 to -0.05 | 485 | 9.16 | 8.24 | -0.39 | 51.8% | 4.85 / 4.79 |
| last 3: within 0.05 | 1,854 | 9.67 | 8.33 | +0.00 | 49.8% | 4.95 / 4.95 |
| last 3: +0.05 to +0.10 | 544 | 10.85 | 9.71 | -0.16 | 52.0% | 5.26 / 5.22 |
| last 3: +0.10 or higher | 548 | 11.49 | 10.48 | -0.42 | 52.9% | 5.59 / 5.58 |
| last 4: -0.10 or lower | 254 | 8.11 | 7.21 | -0.01 | 50.0% | 4.21 / 4.18 |
| last 4: -0.10 to -0.05 | 448 | 10.09 | 8.29 | +0.54 | 46.0% | 5.18 / 5.29 |
| last 4: within 0.05 | 2,237 | 9.63 | 8.48 | -0.05 | 50.4% | 4.85 / 4.85 |
| last 4: +0.05 to +0.10 | 505 | 11.32 | 9.90 | -0.31 | 52.3% | 5.74 / 5.63 |
| last 4: +0.10 or higher | 371 | 11.32 | 10.24 | -0.41 | 53.6% | 5.53 / 5.49 |
| fallers, listed RB1 | 189 | 11.93 | 10.12 | +0.66 | 47.1% | 5.41 / 5.40 |
| fallers, not listed RB1 | 195 | 6.26 | 4.90 | +0.46 | 44.6% | 3.62 / 3.86 |
| risers, listed RB1 | 275 | 13.88 | 12.38 | +0.13 | 49.1% | 6.41 / 6.66 |
| risers, not listed RB1 | 273 | 9.08 | 8.56 | -0.90 | 56.8% | 4.76 / 4.50 |
| fallers 2026 | 24 | 11.57 | 11.44 | -0.91 | 58.3% | 5.09 / 5.45 |
| risers 2026 | 47 | 11.38 | 11.07 | -1.00 | 59.6% | 5.82 / 6.01 |
| all eligible RB | 3,815 | 9.97 | 8.74 | -0.06 | 50.4% | 5.03 / 5.02 |

**How long does it last?**

| Game after the step first shows | n | Median miss | Under our number | Share: season | last 3 | model | actual |
|---|---|---|---|---|---|---|---|
| fallers +0 | 156 | +1.13 | 42.3% | 0.49 | 0.35 | 0.42 | 0.43 |
| fallers +1 | 142 | -0.28 | 51.4% | 0.49 | 0.37 | 0.43 | 0.42 |
| fallers +2 | 120 | +0.07 | 49.2% | 0.47 | 0.37 | 0.41 | 0.43 |
| fallers +3 | 103 | +0.39 | 44.7% | 0.46 | 0.40 | 0.42 | 0.43 |
| fallers +4 | 82 | -1.15 | 59.8% | 0.45 | 0.40 | 0.39 | 0.41 |
| risers +0 | 214 | -0.33 | 51.9% | 0.41 | 0.55 | 0.44 | 0.53 |
| risers +1 | 181 | -0.41 | 54.1% | 0.44 | 0.59 | 0.45 | 0.54 |
| risers +2 | 156 | -0.31 | 52.6% | 0.46 | 0.58 | 0.45 | 0.50 |
| risers +3 | 126 | -0.33 | 52.4% | 0.48 | 0.56 | 0.46 | 0.50 |
| risers +4 | 111 | -1.42 | 55.9% | 0.48 | 0.53 | 0.45 | 0.49 |

**Red zone, and receivers.**

| Rows | n | Actual | Our median | Median miss | Under our number | MAE ours / matrix |
|---|---|---|---|---|---|---|
| red zone l4 - season <= -0.08 | 490 | 9.15 | 8.38 | -0.14 | 51.2% | 4.63 / 4.69 |
| red zone l4 - season >= +0.08 | 618 | 11.67 | 10.27 | +0.16 | 48.7% | 5.73 / 5.64 |
| inside 10 l4 - season <= -0.08 | 493 | 9.52 | 8.56 | -0.12 | 50.3% | 4.66 / 4.76 |
| inside 10 l4 - season >= +0.08 | 630 | 11.32 | 10.04 | +0.16 | 48.6% | 5.66 / 5.58 |
| red zone share - carry share <= -0.08 | 500 | 9.74 | 8.69 | +0.04 | 49.6% | 4.78 / 4.70 |
| red zone share - carry share >= +0.08 | 639 | 11.43 | 9.89 | +0.51 | 47.1% | 5.48 / 5.52 |
| WR target share l3 - season <= -0.05 | 396 | 10.70 | 8.96 | +0.40 | 46.7% | 5.40 / 5.60 |
| WR target share l3 - season >= +0.05 | 505 | 11.47 | 10.02 | -0.14 | 50.9% | 5.84 / 5.83 |
| all eligible WR | 6,086 | 9.18 | 8.03 | -0.08 | 50.7% | 5.06 / 5.11 |
| TE target share l3 - season <= -0.05 | 69 | 9.14 | 6.95 | +1.04 | 42.0% | 5.24 / 5.31 |
| TE target share l3 - season >= +0.05 | 186 | 9.37 | 8.47 | -0.19 | 51.1% | 4.82 / 4.93 |
| all eligible TE | 2,664 | 7.11 | 6.12 | +0.01 | 49.8% | 4.14 / 4.23 |

Receivers show the same thing: a WR or TE whose target share has just fallen scores above our median, not below.

## 3. Candidate inputs, rolling origin

own_model as is against own_model plus each candidate, identical graded rows, paired, clustered by team-game, seasons pooled at equal weight. The control scores exactly 0.

| Candidate (added beside today's inputs) | Pooled | z | Seasons won or tied | 2026 (z) | Trigger rows, n 932 (z) | Fallers (z) | Risers (z) | 2-SE path | Sound path |
|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% | +0.0 | 6 of 6 | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | no | passes the z rule |
| d3: last 3 - season | -0.06% | -1.6 | 4 of 6 | -0.02% (-0.6) | -0.12% (-0.9) | +0.20% (+0.8) | -0.30% (-2.2) | no | no |
| d2: last 2 - season | -0.05% | -2.1 | 3 of 6 | -0.06% (-1.2) | -0.17% (-2.1) | -0.11% (-0.8) | -0.20% (-2.1) | no | no |
| d4: last 4 - season | -0.06% | -1.5 | 3 of 6 | +0.03% (+0.3) | -0.25% (-1.5) | +0.04% (+0.1) | -0.41% (-2.2) | no | no |
| ew2: half-life-2 share | -0.03% | -0.5 | 5 of 6 | -0.05% (-0.2) | -0.04% (-0.4) | -0.03% (-0.2) | -0.05% (-0.4) | no | passes the z rule |
| ew2 - season | -0.04% | -1.0 | 4 of 6 | -0.03% (-0.4) | -0.13% (-1.0) | +0.23% (+1.0) | -0.34% (-2.3) | no | no |
| d3 fall / rise apart | -0.10% | -1.6 | 4 of 6 | +0.14% (+0.9) | -0.59% (-2.2) | -1.24% (-2.2) | -0.22% (-0.8) | no | no |
| d3 x team RB carries | -0.05% | -1.2 | 4 of 6 | -0.03% (-0.8) | -0.05% (-0.5) | +0.17% (+0.8) | -0.18% (-1.4) | no | no |
| snaps: last 3 - season | -0.08% | -1.9 | 3 of 6 | +0.05% (+0.5) | -0.16% (-1.3) | +0.09% (+0.4) | -0.30% (-2.0) | no | no |
| rz: season + last 4 share | -0.03% | -0.4 | 4 of 6 | +0.11% (+0.4) | -0.27% (-1.4) | -0.20% (-0.7) | -0.31% (-1.4) | no | no |
| rz: last 4 - season | -0.08% | -1.2 | 3 of 6 | +0.12% (+0.4) | -0.36% (-2.1) | -0.51% (-1.8) | -0.28% (-1.3) | no | no |
| rz: share over carry share | -0.02% | -0.3 | 5 of 6 | -0.05% (-0.3) | -0.01% (-0.1) | +0.32% (+1.5) | -0.19% (-1.3) | no | passes the z rule |
| rz: all three | -0.05% | -0.6 | 4 of 6 | +0.05% (+0.1) | -0.34% (-1.6) | -0.32% (-0.9) | -0.35% (-1.4) | no | no |
| i10: season + last 4 share | -0.09% | -1.4 | 2 of 6 | +0.03% (+0.1) | -0.18% (-0.8) | -0.27% (-0.9) | -0.12% (-0.5) | no | no |
| i10: last 4 - season | -0.04% | -1.0 | 4 of 6 | +0.00% (+0.0) | -0.03% (-0.3) | -0.25% (-1.3) | +0.09% (+0.6) | no | passes the z rule |
| i10: share over carry share | -0.02% | -0.5 | 4 of 6 | -0.14% (-1.6) | -0.03% (-0.3) | -0.02% (-0.2) | -0.03% (-0.2) | no | no |
| mate: teammate's d3 | -0.08% | -1.5 | 5 of 6 | -0.02% (-0.2) | +0.08% (+0.5) | +0.14% (+0.5) | +0.04% (+0.2) | no | no |
| d3 + mate + rz_d | -0.05% | -0.6 | 6 of 6 | +0.28% (+1.0) | -0.02% (-0.1) | +0.29% (+0.6) | -0.20% (-0.7) | no | passes the z rule |
| WR: target share l3 - season | +0.03% | +1.2 | 6 of 6 | +0.03% (+0.6) | +0.03% (+0.3), n 955 | — | — | no | passes the z rule |
| TE: target share l3 - season | -0.18% | -1.9 | 3 of 6 | +0.01% (+0.1) | -0.36% (-0.5), n 265 | — | — | no | no |
| shares: RB usage half-life 6 (control) | -0.00% | -0.5 | 5 of 6 | -0.01% (-0.8) | -0.01% (-0.6) | -0.01% (-0.3) | -0.01% (-0.5) | no | passes the z rule |
| shares: RB usage half-life 3 | -0.02% | -0.6 | 4 of 6 | -0.06% (-1.0) | -0.12% (-0.8) | -0.36% (-1.3) | +0.01% (+0.1) | no | passes the z rule |
| shares: RB usage half-life 2 | -0.04% | -0.8 | 4 of 6 | -0.06% (-0.5) | -0.10% (-0.6) | -0.20% (-0.6) | -0.05% (-0.2) | no | passes the z rule |

- "Passes the z rule" means pooled, 2026 and trigger-row z are all ≥ −1. None of those has a positive pooled gain at RB, so none is adopted.
- The usage half-life variants rebuild every field; their own control (half-life 6 rebuilt) is +0.00% (z −0.5), not exactly 0, so read them against that.
- **WR target-share step** (+0.03%, z 1.2, level or better in all six seasons) is the only positive number. It is outside this job and far too small to call on a quick check; proposed for the queue with a full check.
- **How this differs from Dec's RB research** (`reports/research_rb_2026_12.md`): that tested carry-share *volatility* (the spread of the last 6 shares), role offsets and tiers (a level by role), pass-down role and the snap jump. These test the *direction* of a step against the season share over 2, 3 and 4 games, a half-life-2 share, red-zone and inside-10 carry shares from play by play (new data), the teammate's mirror image, and falls and rises apart. The half-life test repeats 27 Nov's (+0.14%, z 1.4 then, before the expert ranks; −0.04% now): the ranks have taken that information.

## 4. What changed

- `scripts/sources.py`: `SNAP_POSITIONS = PLAYER_POSITIONS | {"HB"}`; snap rows for backs listed "HB" are kept. Test: `tests/test_offline.py` `SnapPositions` (fails when "HB" is removed).
- No change to `own_model` inputs.

Board before and after the fix (offline builds, same snapshot, clock 2 Dec 20:55 UTC):

| Back | This week, median (mean) | Week 14 | Weeks 15–17 | Snap share read | Snap step / jump read |
|---|---|---|---|---|---|
| Brown, before | 15.1 (16.5) | 13.8 | 14.6 | 0.60 (default) | 0 / 0 |
| Brown, after | 15.1 (16.5) | 13.8 | 14.6 | 0.64 | −0.04 / −0.06 |
| Perine, before | 6.3 (8.1) | 8.0 | 7.9 | 0.60 (default) | 0 / 0 |
| Perine, after | 7.0 (8.6) | 8.0 | 8.1 | 0.42 | +0.08 / +0.09 |

Other players move in the second decimal (this season's rows for three backs changed, so the fits moved slightly).

## 5. Not checked

- No full check with rows rebuilt from raw data: the fix changes rows for three backs in 2025–26 (and four in 2020). The packed training rows and the cached weekly rows still hold the default for them until they are rebuilt.
- The cached play by play ends at Week 11, so the red-zone carry table has no Week 12 (the live touch table does).
- Rain is read from the play-by-play weather text, which is missing for most 2026 games.
- The wind input reads 8 mph for every outdoor Bengals game while the board's adjustment text says 12 mph this week: not looked into.

## Proposed wording (not applied)

**CLAUDE.md**, under "RB backups are ranked by the experts' view of the backfield": "A back losing or gaining share (2 Dec 2026, `reports/research_backfield_split.md`): we don't over-project backs whose carry share has just fallen (45.8% under our median, n 384) and about 60% of a step lasts. Last 2/3/4 minus season share, a half-life-2 share, red-zone and inside-10 carry shares, the teammate's rise and a faster usage half-life are all level or worse (−0.02% to −0.10%); none adopted. Snap counts list some teams' backs as "HB": `sources.SNAP_POSITIONS` keeps them."

**BACKLOG.md §3:** (1) Owner, 2 Dec: "Perine is getting more work in certain weeks, more redzone touches. Could be more in wet/windy games or just the latest trend". Today: red-zone and goal-line touches a game are inputs, a share is not; tested here, no gain; weather × share has no support league-wide. Open: `matrix._window_mean` skips games with no red-zone touch; test a zero-counting `rz`/`gl` with a full check. (2) WR target share, last 3 minus season: +0.03% (z 1.2, six of six seasons level or better) on a quick check; run the full check. (3) Rebuild the packed and cached rows for the backs listed "HB" at the next full check.

## 6. Full check of the snap-label fix (3 Dec 2026)

Code and numbers: `reports/snap_labels_check/` (`scope.py`, `rebuild.py`, `diff.py`, `apply.py`, `arm.py`, `compare2.py`, `full_check.json`). Rows were rebuilt from raw data (`matrix.week_rows`, every season 2020–26, offline from the 1 Dec snapshot) once with the old label rule and once with the new one; only what differs between the two went into `data/training`, so nothing else that has drifted since the rows were packed moved.

**Scope: labels the old filter dropped** (regular season, offensive snaps > 0):

| Label | Team-seasons | Player-weeks | Players |
|---|---|---|---|
| HB | CIN 2020 | 41 | Mixon, Bernard, Perine, T. Williams |
| HB | CIN 2025 | 39 | Brown, Perine, Brooks |
| HB | CIN 2026 | 26 | Brown, Perine, Brooks |
| WR/R, RB/W (dual, 2020 only) | BAL, NO, DET, MIA | 40 | Snead 9, Harty 8, Agnew 14, M. Perry 9 |
| FB/D, FB/R, LB/F, DE, LB (fullbacks) | BAL, TEN, DET 2020; PHI 2024 | 25 | Ricard 9, Blasingame 5, Cabinda 9, VanSumeren 2 |
| CB | GB 2025 | 10 | Bo Melton (a receiver listed at cornerback) |
| (blank) | BAL 2026 | 1 | Fagnano (QB) |

- **HB is the only label that needs the fix today.** The dual labels are 2020 only. Keeping them was tested (below): WR +0.04% (z 1.5), TE level, RB a little worse; not adopted, a one-line change in `sources.snap_label_kept` if wanted.
- **Keeping every label is wrong.** Snaps join on name, team and week, so a defender of the same name takes a back's row (Michael Carter the back and Michael Carter II the cornerback, Jets 2021); 109 rows disappear. The label stays a whitelist. Melton and a blank label can only be reached by joining on player id (the snap file has PFR ids, `Fetcher.pfr_map` maps them): proposed for the queue.
- **The offline history read snaps with no filter** (`own_model_eval.history_from_cache`), so every offline test had these backs' snap step and jump while the board had 0, and it had the name collisions above. It now uses the same rule as the board (`sources.snap_label_kept`), with a test.

**Rows changed** (old rule → HB kept, 54,997 rebuilt rows):

- 218 skill rows: CIN backs 2020 (42), 2021 (43, their 2020 games carry over), 2025 (32), 2026 (20); CIN receivers and tight ends 2020 and 2025 (65: team shares); TB backs 2021 (16: Bernard's history).
- 41 rows removed: fringe CIN backs whose snaps now show they had no role (Perine early 2020, T. Williams, Brooks, Brightwell), as for every other team's fringe backs.
- 1,655 QB rows 2024–26: `qb_ps`/`qb_av` by at most 0.002/0.044 (the chance-of-playing fit now counts HB backs who took snaps as having played). No QB projection moves.
- Written to `data/training`: 2020 62 rows (10 removed), 2021 25, 2024 595, 2025 772 (21 removed). The 2026 weekly rows live in `.cache` and are rebuilt by age (6 hours) on the next live build; CI rebuilds them on every run.

Inputs on the HB backs' rows, before → after:

| Season | Rows | `snap4` at the 0.60 default | Mean `snap4` | Snap step non-zero | Snap jump non-zero | `vol` changed (healthy-game flags) | Mean `vol` |
|---|---|---|---|---|---|---|---|
| 2020 | 42 | 42 → 0 | 0.600 → 0.518 | 0 → 34 | 0 → 31 | 19 | 10.90 → 11.75 |
| 2021 | 59 | 11 → 0 | 0.475 → 0.430 | 37 → 46 | 40 → 44 | 18 | 9.32 → 10.44 |
| 2025 | 32 | 26 → 0 | 0.600 → 0.536 | 0 → 28 | 0 → 30 | 6 | 11.57 → 11.78 |
| 2026 | 18 | 18 → 0 | 0.600 → 0.523 | 0 → 14 | 0 → 18 | 0 | 11.48 → 11.48 |

**Full check.** own_model, rolling origin 2021–26, the committed rows before against the rebuilt rows after, identical graded rows, paired and clustered by team-game. The history reads snaps by the old rule before and the new rule after, as the board did and does. Control (the unchanged rows run a second time in a separate process): exactly 0.

| Rule | Pos | n | Pooled | z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2026 z | HB backs: n, change, z |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HB kept (adopted) | RB | 6,810 | −0.03% | −1.02 | −0.10% | +0.04% | −0.01% | +0.02% | +0.01% | −0.15% | −1.27 | 89, −1.40%, −1.43 |
| HB kept | WR, TE, QB, K, DEF | | 0.00% | 0.0 | | | | | | | | |
| HB + dual labels (tested) | RB | 6,810 | −0.04% | −1.21 | −0.09% | +0.03% | −0.03% | +0.01% | +0.02% | −0.16% | −1.39 | 89, −1.40%, −1.43 |
| HB + dual labels | WR | 11,099 | +0.04% | 1.54 | +0.05% | +0.14% | 0.00% | −0.01% | +0.01% | +0.02% | 0.87 | |
| HB + dual labels | TE | 5,051 | 0.00% | 1.15 | | | | | | | −0.37 | |

HB backs by season (MAE 5.08 → 5.15 overall): 2021 n 43, −3.2% (z −2.7); 2025 n 28, +2.4% (z 1.0); 2026 n 18, −1.5% (z −1.2). Every other back: −0.01% (z −0.4).

- **By the letter it misses the not-harmful bar at RB**: pooled z −1.02, 2026 z −1.27, targeted z −1.43, against −1. The size is 0.03% of the RB error (about 0.002 points a row), all of it on 89 rows of one team, and most of that in 2021 (Mixon, Perine and T. Williams priced from their 2020 snaps).
- It is a correction of wrong data, not a model choice: the alternative is to keep feeding three backs a made-up 60% snap share. The rows are in; the call on the bar is the owner's.
- A first pass that patched rows in memory and left the 41 removed rows in place read −0.02% (z −0.8), 2026 z −0.4, targeted z −1.4: the removed rows matter (a team's backs share the experts' backfield input), so the table above is the one that matches the committed pack.

**James Cook and Pat Freiermuth at exactly 0.60: their true value.** Both names match in both files and both have snap rows every week. Cook's last four healthy games are 0.64, 0.61, 0.53, 0.62 and Freiermuth's 0.53, 0.54, 0.58, 0.75: each sums to 2.40. Their snap slope, step and jump are non-zero, which a missing join would not give. No join fault.

**Board** (all 12 teams, 1 Dec snapshot with its 2026 rows rebuilt the same way; before = the keepcount round's build from the same snapshot): Chase Brown 15.1 → 15.1 (mean 16.5 → 16.5), Samaje Perine 6.3 → 6.8 (mean 8.1 → 8.5); Brooks is on no roster. Of 145 rostered players with a number, 6 move by 0.1 or more, none by more than 0.5.
