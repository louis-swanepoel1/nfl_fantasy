# The chance of playing, recalibrated (23 Dec 2026)

Owner (23 Dec 2026, option card): "Recalibrate the chance first". Follows `reports/availability_cuts.md` §2 and §6.
Registered before any score: `reports/registry/play_chance_calib.jsonl` (`scripts/dev/pcalib/reg.py`). Scripts:
`scripts/dev/pcalib/` (`frame.py`, `diagnose.py`, `run.py`, `mae_check.py`, `recuts.py`, `leak.py`, `params.py`).
Nothing is switched on; no live parameter file was changed.

**Amendment (same day, after the first scores):** the auto-sub job (`reports/autosub_any.md`) found the frame serves a
player on a reserve list, who has no injury-report line, as 100%. Every frame here now rules out a row whose nflverse
weekly roster status that week is not ACT or INA (`frame.py reserve_fix`: 2,113 RB/WR/TE rows, 9 of which played;
1,686 had no line at all, 113 a report line). It is registered as a labelled amendment; every script was rerun and
re-recorded (the registry's later line per variant is the fixed one). §9 lists what moved.

## 1. Short version

- **Cause:** `features.PlayProbability` prices a report line from every QB/RB/WR/TE/K the injury report names. Most
  are not players a fantasy team uses (or are about to go on a reserve list), and they sit far more often on the
  same line.
- **Fix tested (the registered primary):** five numbers on the served chance (his level, listed or not).
  **Brier passes every leg** (pooled z 8.5, 2026 z 2.8, starter-level z 7.2, 6 of 6 seasons).
- **The registered points leg fails** (z −14), and the diagnosis shows the leg was the wrong measure: it priced
  players at their past points a game, which sits above the median, so any cut of anyone's chance "wins" on it. On
  a number scaled to the median, points are level to slightly better (pooled z +0.3 and +2.0), listed players
  slightly worse (z −1.5 and −2.0). By the letter of the registration this is **not adoptable without the owner's
  word**; §4 has both readings.
- **An unlisted player on a roster almost never sits:** 1.3% with a practice line (starter-level 0.3%), 0.7% for a
  starter-level player with no line. So on the recalibrated chance **`IN_DOUBT_P` stays 0.95** (it stars 176
  unlisted rows in six seasons instead of 2,698), **`SLIGHT_MISS` 0.70** (today 0.10), **`SUB_SOUND_P` stays 0.5**.
- **Leak:** `.cache/sim_proj.json` carries a near-zero projection for players who sat. One live file was fitted on
  it: `data/sim_params.json` (its chance that an unlisted player sits, by projection, and `lineup_dnp_factor`).
  `data/range_params.json` and `sim.FA_COVER_SHARE` were not. §6.

## 2. Where the low reading comes from

Rows: RB/WR/TE matrix rows 2021-26 (2026 to Week 11, the weeks `sim_proj.json` covers), reserve-list rows out.
Served chance = the packed `p_play`, fitted on the seasons before. Level: *starter* = played one of his last two
weeks and top 24 RB / 36 WR / 12 TE that week on points a game before it; *not active* = played neither week.

| Line | Who | n | Served | Played |
|---|---|---|---|---|
| No status, full practice | everyone on the report 2020-26 (the table's own rows) | 5,046 | – | 92.3% |
| | RB/WR/TE on the report | 4,171 | – | 93.3% (95.0% counting any snap, special teams included) |
| | matrix rows (a role in our model, on the roster) | 2,738 | 92.3% | 98.0% |
| | starter-level | 837 | 92.5% | 99.8% |
| | not active lately | 403 | 92.1% | 93.8% |
| No status, limited | starter-level / all | 220 / 574 | 89.9% / 90.6% | 99.5% / 99.0% |
| No status, DNP | starter-level / all | 129 / 295 | 78.4% / 78.2% | 100% / 98.0% |
| Questionable, full | starter-level / all | 39 / 247 | 75.7% / 76.2% | 94.9% / 86.6% |
| Questionable, limited | starter-level / all | 334 / 1,086 | 68.3% | 82.3% / 73.8% |
| Questionable, DNP | starter-level / all | 86 / 295 | 38.8% | 62.8% / 51.2% |
| Doubtful, DNP | all | 133 | 1.0% | 0% |
| No line at all | starter-level / other active / not active | 4,282 / 15,882 / 3,091 | 100% | 99.3% / 96.9% / 89.0% |

- **Pooling over everyone on the report is the cause.** The table is right about its own population (92.3% for a
  full practice) and wrong for ours: a rostered player with a role plays 98.0%, a starter 99.8%.
- **An unlisted DNP is the worst cell:** served 78%, played 98% (starter-level 129 of 129). The 20% who sat in the
  table's population were on their way to a reserve list, which a live board sees from Sleeper's status.
- **The label adds a little:** "played" means a stat line or an offensive snap, so a man who dressed for special
  teams only counts as sitting: 1.7 points of the 6 at a full practice.
- **Level matters where there is a game status:** Questionable DNP 63% starter-level, 51% all.
- **By last-4 snap share** (unlisted, a practice line): 20-40% of snaps 96.2% played, 40-60% 96.9%, 60%+ 99.3%.
- **The reason split's shrink (K = 20) is not the cause:** it moves a cell toward the pooled cell, and the pooled
  cell is the one that reads low.
- **The 100% for a no-line player is nearly right.** Starter-level 99.3% (32 sat in six seasons); the layer leaves
  p = 1 alone. Other active players 96.9%: bench players' healthy scratches, not starters.

## 3. The recalibration and its Brier

**Registered primary (`platt_level`):** logit(q) = b0 + b1 × logit(p) + b2 × active + b3 × starter + b4 × unlisted,
p the served chance clipped to 1-99%. In scope: RB/WR/TE rows with a final-report line, 0 < p < 1, not the return
curve's rows (5,435). Walk-forward: each (season, week) served by a fit on every earlier in-scope row (300+ rows;
the first 342 rows of 2021 keep p). Latest fit (`data/play_calib.json`): b0 −0.06, b1 0.92, active +0.31, starter
+0.76, unlisted +1.49.

| Cell | n | Served | Recalibrated | Played |
|---|---|---|---|---|
| No status, full, starter-level | 837 | 92.5% | 98.9% | 99.8% |
| No status, full, rest | 1,901 | 92.2% | 97.9% | 97.2% |
| No status, limited, starter-level | 220 | 89.9% | 98.5% | 99.5% |
| No status, limited, rest | 354 | 91.0% | 97.4% | 98.6% |
| No status, DNP, starter-level | 129 | 78.4% | 94.5% | 100% |
| No status, DNP, rest | 166 | 78.1% | 91.6% | 96.4% |
| Questionable, full, starter-level | 39 | 75.7% | 88.6% | 94.9% |
| Questionable, full, rest | 208 | 76.2% | 78.1% | 85.1% |
| Questionable, limited, starter-level | 334 | 68.3% | 83.9% | 82.3% |
| Questionable, limited, rest | 752 | 68.3% | 72.0% | 70.1% |
| Questionable, DNP, starter-level | 86 | 38.8% | 63.9% | 62.8% |
| Questionable, DNP, rest | 209 | 38.8% | 45.5% | 46.4% |
| Doubtful, DNP, starter-level | 33 | 0.9% | 5.0% | 0% |
| Doubtful, DNP, rest | 100 | 1.0% | 2.2% | 0% |

Reliability by band, starter-level (n, mean chance, played):

| Band | Before | After |
|---|---|---|
| 25-50% | 102, 38.6%, 68.6% | 8, 37.2%, 75.0% |
| 50-65% | 70, 63.7%, 80.0% | 21, 61.2%, 61.9% |
| 65-80% | 360, 70.5%, 86.7% | 102, 68.7%, 75.5% |
| 80-90% | 95, 86.9%, 98.9% | 334, 85.5%, 83.2% |
| 90-95% | 834, 91.9%, 99.9% | 69, 91.6%, 95.7% |
| 95-98% | 191, 95.8%, 99.5% | 51, 96.4%, 100% |
| 98%+ | 0 | 1,067, 99.2%, 99.7% |

The rest: before 90-95% served 91.9% played 97.3% (1,971 rows); after 98%+ served 98.4% played 97.8% (1,641).
One soft spot after: Doubtful starter-level rows read 5.0% and none of 33 played (a logit line has no floor there).

**Brier** (gain = before − after, ×10⁴; z paired, clustered by team-game, 1,000 draws). Before 0.0795.

| Variant | After | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Starter-level | Rest | Starter, listed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **`platt_level` (primary)** | 0.0721 | **+74 (z 8.5)** | +73 (2.9) | +103 (5.1) | +60 (2.9) | +74 (3.8) | +59 (3.3) | **+76 (2.8)** | **+149 (7.2)** | +39 (5.4) | +196 (2.8) |
| `platt_only` (no level terms) | 0.0727 | +68 (8.3) | +77 | +92 | +55 | +63 | +47 | +73 (3.1) | +136 (10.3) | +37 (3.9) | +159 (5.2) |
| `cells_level` (cell table × level, K 20) | 0.0722 | +73 (8.3) | +67 | +96 | +65 | +73 | +59 | +82 (2.6) | +148 (8.1) | +39 (4.2) | +187 (3.4) |
| `platt_level_snap` (+ snap share) | 0.0720 | +76 (8.0) | +86 | +131 | +59 | +56 | +58 | +56 (2.0) | +155 (7.1) | +40 (4.1) | +214 (3.2) |

- **Calibration slope** (logistic of played on logit chance; 1 and 0 are perfect): all rows 1.28 / +0.44 → 0.99 /
  +0.03; starter-level 1.48 / +1.00 → 1.20 / −0.16.
- The primary passes the Brier rule: pooled over 2 SE, 2026 z 2.8, targeted (starter-level) z 7.2, 6 of 6 seasons.
- The variants are within noise of it: a cell table split by level does as well, the snap-share term adds nothing
  in 2026. The primary stays the choice (five numbers, and the registered one).
- **No-line rows, history only (`platt_level_noline`):** serving them their level's earlier rate (starter 99.3%,
  active 96.9%, not active 89.0%) gains Brier z 13, on the non-starters (starter-level z 2.3, 0.7 points of chance).
  Not wired: a bench player's healthy scratch is a different question from a starter's chance.

## 4. The points leg

Registered: the absolute error of chance × v against points scored (0 if he sat), v = his points a game before the
week, must not be harmful (z ≥ −1 pooled, 2026, starter-level).

| v | Rows | MAE before → after | Pooled z | 2026 z | Starter-level z | Listed z | Starter, listed z | RB / WR / TE z |
|---|---|---|---|---|---|---|---|---|
| **Points a game (as registered)** | 5,435 | 5.241 → 5.477 | **−13.9** | −4.3 | −11.7 | −8.9 | −7.6 | −9.2 / −9.0 / −7.5 |
| Points a game × the factor that makes it a median (0.62-0.72 by position, walk-forward) | 5,131 | 5.001 → 4.975 | +2.0 | +0.8 | +1.4 | −2.0 | −1.1 | +1.8 / +1.3 / +0.3 |
| The Blend's number if he played, its match from points a game if he sat | 5,435 | 4.706 → 4.702 | +0.3 | +0.7 | +0.6 | −1.5 | −0.6 | −0.3 / +0.9 / −0.6 |

- **The registered leg fails.** It also "passes" a change that is plainly wrong: on the same v, cutting every
  no-line player's chance to his level's 89-99% gains z +30. Points a game is a mean of a skewed score; under
  absolute error the right number is about 0.7 of it, so anything that lowers a number wins and anything that
  raises one loses. The leg measured that, not the chance.
- **The two later rows were registered after seeing the failure** (diagnostics, never adoptable on their own). Both
  say level or slightly better pooled, on 2026 and at starter level. **Listed players are the weak cell** (z −2.0
  and −1.5; listed starters −1.1 and −0.6); unlisted rows gain (z +5.1 and +2.0).
- **A first attempt at the Blend's number was invalid and is recorded as such:** the Blend's walk-forward files
  hold numbers only for rows that played, so every rise in the chance won (z +6).
- **Why a truer chance loses points on listed players:** a listed player who plays scores under his healthy
  number. On the Blend's number, listed starter-level rows that played scored above it 44.6% of the time (median
  −0.9 points; 372 rows); all listed 46.3%; unlisted with a practice line 47.3%. Today's low chance hides a missing
  "plays hurt" discount. That discount is the next thing to test (§8).
- **Verdict:** Brier passes every leg; the registered points leg fails on a flawed measure; the sounder measures
  say level overall, a gain on unlisted rows and a small loss on listed ones. The registration does not let this
  adopt itself. Owner's call: (a) switch on as a fact fix (the chance shown is the chance he plays); (b) switch on
  for unlisted rows only, where both readings gain; (c) wait for the plays-hurt discount and adopt the pair.

## 5. The cuts, re-derived on the recalibrated chance

Availability cuts' own objectives, references, grids (as extended) and readings, same rows (played one of his last
two weeks, non-QB), reserve-list rows out. The reference for `IN_DOUBT_P` (a no-line player's miss rate) is now
0.75% starter-level and 3.1% the rest (was 3.8% and 7.1%).

| Constant | Today | Served chance, before the fix (that report) | Served chance, fixed frame | **Recalibrated chance, fixed frame** |
|---|---|---|---|---|
| `IN_DOUBT_P` | 0.95 | 0.45 | anything 0.20-0.90 (flat); 0.92+ worse | **0.95 kept**: flat from 0.20 to 0.92, 0.95 inside the interval (0.20-0.97), z 1.8 for the best (0.85) against it |
| `SLIGHT_MISS` | 0.10 | 0.55 | 0.70 | **0.70** (plateau 0.55 to never; interval 0.25-0.70; z 2.3 against 0.10) |
| `SUB_SOUND_P` | 0.5 | 0.60 | plateau 0.45-0.75 | **0.5 kept** (below) |

- **IN_DOUBT_P.** With reserve-list rows out, unlisted players with a practice line sat 1.3% (3,123 rows) and
  starter-level ones 0.3% (4 of 1,186), at every served chance: the 27 rows served under 45% sat 7.4%. The "70%
  sit under 45%" in `availability_cuts.md` was reserve-list rows. So no bar on an unlisted player finds sitters;
  the objective only counts needless stars. J on the recalibrated chance: 0.20-0.80 → −0.1 to +0.3, 0.85 → +0.9,
  0.92 → +0.6, **0.95 → −0.9**, 0.96 → −1.7, 0.98 → −5.6, 0.99 → −21.4, all → −28.7. Stars at 0.95: 176 unlisted
  rows in six seasons (68 starter-level, none sat), against 2,698 today (995 starter-level, 0.2% sat). Walk-forward
  picks flip between 0.20 and 0.85: no information below 0.95. Today's value stands; 0.98 or higher would star
  healthy players again.
- **On the served chance (if the layer stays off):** J is +0.3 to +1.7 for any bar from 0.20 to 0.90 and −16.6 at
  0.92, −23.9 at 0.95. `availability_cuts.md`'s 0.45 is inside that plateau and still right as a repair; its reason
  changes (not "sitters under 45%" but "nobody unlisted sits, so stop starring the 92%").
- **SLIGHT_MISS.** The reference is the mildest listing that gets the full card (Questionable, full practice: 5.1%
  miss starter-level, 16.0% the rest). No band of unlisted players reaches it, on either chance: K is negative at
  every cut and 0 at 0.70 or "never". Derived 0.70: an unlisted in-doubt player keeps the star only.
- **SUB_SOUND_P.** The registered objective (error of v × [q ≥ b], v = points a game) picks 0.80 (plateau
  0.65-0.90, z 1.9). It has §4's fault: v is too high, so calling more players "not playing" wins. Pick-right, which
  has no v, picks 0.45 (interval 0.15-0.65, z 0.8 against 0.5). Not wired: 0.5 stays. 139 rows are served 45-62% on
  the recalibrated chance (16 before), so re-derive it with the median-scaled v before changing it.

## 6. The `sim_proj.json` leak

`.cache/sim_proj.json` is `matrix.Models.predict` walk-forward (`sim_fit.board_projections`). The matrix reads the
row's `sleeper`, Sleeper's projection as stored after the game: 0 or none for 96-99% of the rows that sat.

| Rows | Played: projection (points a game before) | Sat: projection (points a game before) |
|---|---|---|
| Questionable RB | 9.42 (11.94), n 388 | 1.30 (10.91), n 185 |
| Questionable WR | 9.51 (10.94), n 732 | 1.86 (9.18), n 265 |
| No listing, RB/WR/TE at 8+ a game | 10.63 (13.21), n 10,764 | 1.66 (12.51), n 836 |

**Who reads it, and whether a live file was fitted on it:**

| Reader | Live output | Fitted on leaked rows? |
|---|---|---|
| `sim_fit.py params` → `data/sim_params.json` | `marginals[].buckets[].dnp` (chance a player with no listing sits, by projection: the cap in `sim.play_prob`) | **Yes.** Sitters fall into the lowest bucket. |
| | `lineup_dnp_factor` 0.08 (and the bench cover share, 1 − it) | **Yes**, through `dnp`; the move is small |
| | healthy quantiles, `spread`, `corr` | No: rows that played only (identical after the fix) |
| `research_ranges.py params` → `data/range_params.json` | card ranges, `p_zero` | **No.** Fitted on the Base model's own mean (`ownrows`), no Sleeper input. But its `dnp` has the reserve-list fault (below). |
| `research_odds_cover.py fa-share` → `sim.FA_COVER_SHARE` 0.32 | free-agent cover share | **No.** Counts lineups and adds; no projection. Its calibration replay (`reports/odds_doubtful_cover.md`) did read `proj`: a sitter's projection there is near 0, so a cover's gain is understated. |
| `research_win_lineup.py` | none (research) | Reads it; its sitters are priced near 0. Recheck before quoting. |
| `scripts/dev/availcuts`, `dev/redo_r3`, `dev/stage4`, `dev/stage8`, `dev/kproj`, `keepers_fit.py`, `league_backtest.py`, `own_model_eval.py`, `arch_eval.py`, `role_eval.py`, `select_design.py`, `research_keeper_option.py` | none directly | Import `sim_fit`; any that use `proj` for a row that sat have the same fault (availcuts avoided it). |

**How far it moves the live numbers.** Refit as `sim_fit.py params` does, with a sitter's projection replaced by
a + b × his points a game (a, b from rows that played), then also with reserve-list rows ruled out (`leak.py`).
`dnp` = chance a player with no listing sits, by projection bucket:

| Bucket | Live file | Refit, leaked | Leak fixed | Leak fixed, reserve rows out | `range_params.json` (not leaked) |
|---|---|---|---|---|---|
| RB 0-3 / 3-6 / 6-9 / 9-12 / 12-15 / 15-19 | 39.4 / 1.4 / 0.6 / 0.1 / 0.7 / 0.0% | 36.9 / 0.9 / 0.2 / 0.1 / 0.0 / 0.0% | 4.6 / 20.3 / 19.8 / 11.7 / 6.2 / 0.2% | **1.8 / 8.3 / 5.9 / 4.1 / 1.8 / 0.1%** | 33.2 / 23.5 / 11.4 / 2.7 / 0.7 / 0.3% |
| WR 0-3 / 3-6 / 6-9 / 9-12 / 12-15 / 15-19 | 39.3 / 5.6 / 0.4 / 0.0 / 0.5 / 0.0% | 36.9 / 4.0 / 0.2 / 0.0 / 0.5 / 0.0% | 8.9 / 18.7 / 12.2 / 10.7 / 3.7 / 1.6% | **4.0 / 7.4 / 3.0 / 1.1 / 0.3 / 0.1%** | 42.4 / 17.8 / 4.7 / 1.4 / 0.1 / 0.0% |
| TE 0-3 / 3-6 / 6-9 / 9-12 / 12+ | 14.4 / 0.5 / 0.1 / 0.6 / 0.0% | 12.8 / 0.1 / 0.1 / 0.0 / 0.0% | 7.6 / 9.2 / 6.2 / 1.6 / 3.3% | **3.1 / 1.8 / 0.6 / 0.1 / 0.0%** | 14.2 / 7.8 / 1.2 / 0.3 / 0.2% |

- **Low-projected players are the ones hurt.** Live, an RB or WR projected under 3 is capped at 61% to play in
  every `sim.play_prob` reader (`league_sim`, `sim` lineups and covers, `win_lineup`); the honest cap is 96-98%.
  Mid-range players go the other way: an RB projected 3-9 reads about 1% to sit and the honest number is 6-8%.
- **Starters barely move:** a no-listing RB projected 15: live 0.4% to sit, honest 0.9%; WR 14: 0.4% → 0.2%.
- **`lineup_dnp_factor`:** 2025 lineups, 1,390 started players, 3 sat. Expected sits 45.0 leaked → 0.067 (live file
  0.08); leak fixed and reserve rows out 49.2 → 0.061. The bench cover share (1 − factor) moves 0.93 → 0.94. Nothing.
- **`range_params.json` is not leaked but has the reserve-list fault:** its low buckets read 18-42% to sit because
  its "no listing" rows include players on a reserve list (the Base model's mean for them is low). A card for a
  healthy RB projected 4 mixes in a 23% zero. Worth a refit with reserve rows out; `research_ranges.py` must judge it.
- **Needs a refit:** `data/sim_params.json` (`sim_fit.py params`) from a leak-free projection with reserve-list
  rows out; `data/range_params.json` with reserve-list rows out. Neither done here: live files are untouched.
  `FA_COVER_SHARE` needs none.

## 7. Wiring (off)

- `scripts/play_calib.py` (standard library): `chance`, `in_scope`, `starters`, `apply`; reads
  `data/play_calib.json` (five numbers, fitted through 2026 Week 11 on the fixed frame; written by
  `scripts/dev/pcalib/params.py`). A missing or falling layer, or one fitted on this week or later, changes nothing.
- `scripts/derived_r6.py`: `PLAY_CALIB` (the chance) and `PLAY_CALIB_CUTS` (`SLIGHT_MISS` 0.70) in `VALUES`;
  `named_on`, `availability_cut`. Both must be named: `ON = True` does not reach them. With `PLAY_CALIB` on, the
  served-scale derived cuts (0.45, 0.55, 0.60) are never read. `ON` is unchanged (empty).
- `scripts/matrix.py` `week_rows`: one hook after the hurt family's, live builds only, behind `PC.is_on()`.
- `scripts/status.py` `_derived` reads `derived_r6.availability_cut`.
- `tests/test_play_calib.py` in `OFFLINE_TESTS` (numpy hidden: passes); `tests/test_derived_r6.py`'s value list.

**What would change with `PLAY_CALIB` on** (every reader of an RB/WR/TE row's own `p_play` this week; listed and
practice-line players only):
- his number: `blend_live.merged` (median × chance), `matrix` values, `week_value`, `model` slot worth, lineup
  choice, totals, close calls;
- flags: `status.in_doubt` / `slight_doubt` / `sub_sound` (asterisk, auto-subs, late swap, "check news"),
  `waivers.questionable_line`, Start/Sit's in-doubt flag;
- waivers, bids, block rows, trades, `good_stash` (the lead's chance to miss), `with_without.mix` (a doubtful
  mate's chance), `stakes`;
- odds and ranges: `sim.play_prob` readers (`sim`, `league_sim`, `bracket_odds`, `win_lineup`), `published_range`
  (`p_zero`, the 0.9 "expected to play" split: more listed starters would cross it);
- the ledger and wrap (`p_play`; the row also keeps `p_play_report`, not yet in the ledger's keys).
- **Unchanged:** `p_play_roles` and so every model input (shares, out-now, vacated, QB starter), the Blend's and
  the Base model's numbers if he plays, QB, K, DEF, no-line players, ruled-out players, the return curve, the hurt
  family, a mid-week line, later weeks, history rows.

## 8. Follow-ups
1. **Plays-hurt discount** (§4): listed players who play score under the healthy number. Test it as a
   value-if-plays term; then judge the pair (chance + discount) on points.
2. **Refit `data/sim_params.json` and `data/range_params.json`** with the leak and the reserve-list rows out (§6).
3. **A leak-free walk-forward projection for research** (`sim_fit.board_projections` without the `sleeper` field,
   or the Base model's mean as `research_ranges.py` already uses), so `research_win_lineup.py`, the odds-cover
   replay and the cuts can be rescored.
4. **The reserve fix in the packed history** (roster status as a row field), so every frame gets it without a patch;
   and `availability_cuts.md` re-read on it: its IN_DOUBT_P 0.45 survives as a plateau value, its SLIGHT_MISS
   becomes 0.70, its "no line sits 3.8%" and "under 45% sits 70%" do not stand.
5. **`SUB_SOUND_P` on the recalibrated chance** with a median-scaled value (§5).
6. A floor for Doubtful rows in the layer (5.0% served, 0 of 33 played) if it is switched on.
7. `index.html` still carries its own 0.95 fallback (availability cuts §5).

## 9. What the reserve fix changed (first scores → fixed frame)

| Number | Before the fix | After |
|---|---|---|
| No line, starter-level: played | 96.2% (166 sat) | **99.3%** (32 sat) |
| No line, other active / not active: played | 92.9% / 69.5% | 96.9% / 89.0% |
| No status, full practice: played (all / starter-level) | 97.6% / 99.5% | 98.0% / 99.8% (as the coordinator said: unaffected) |
| No status, DNP: played (all / starter-level) | 79.6% / 90.8% | **98.0% / 100%** |
| Questionable cells | 82.1% / 62.1% / 94.9% starter-level | 82.3% / 62.8% / 94.9% (unchanged) |
| In-scope rows | 5,548 | 5,435 (113 report-line rows were reserve-list) |
| Layer (b0, b1, active, starter, unlisted) | −0.20, 1.20, 0.26, 0.84, **0.45** | −0.06, 0.92, 0.31, 0.76, **1.49** |
| Brier gain, primary: pooled / 2026 / starter-level z | 4.9 / 2.5 / 5.1 | **8.5 / 2.8 / 7.2** |
| Brier, cell-table variant pooled z | 0.0 | 8.3 |
| Points, registered leg pooled z | −14.2 | −13.9 |
| Points, median-scaled / Blend stand-in pooled z | +0.8 / −0.5 | +2.0 / +0.3 (listed −2.0 / −1.5; was −1.5 / −0.8) |
| `IN_DOUBT_P` reference r0 (starter / rest) | 3.8% / 7.1% | **0.75% / 3.1%** |
| `IN_DOUBT_P` on the recalibrated chance | 0.88 (plateau 0.75-0.92; 0.95 z −2.9) | **0.95 kept** (flat below 0.92; z 1.8) |
| `SLIGHT_MISS` on the recalibrated chance | 0.25 | **0.70** |
| `SUB_SOUND_P` pick-right | 0.55 | 0.45 (both inside noise of 0.5) |
| Wired `PLAY_CALIB_CUTS` | IN_DOUBT_P 0.88, SLIGHT_MISS 0.25 | SLIGHT_MISS 0.70 |
| Leak section | "fixed" `dnp` overstated (20% at RB 3-9) | a reserve-out column (6-8%); `range_params.json` fault found |

## 10. Not done
- No live build or board comparison with the switch on.
- 2026 rows stop at Week 11 (the frame needs `sim_proj.json`, which ends there).
- QB and K are out of scope (other models).
- The reserve fix reads the week's roster status, which is the status at the game; a move made after the final
  report but before kickoff is counted as known (live, Sleeper shows it within hours).
- The layer is fitted on the packed history's chance, which has no Sleeper status merge, mid-week rule or hurt
  family; live, those rows are left alone, but the live chance by cell is only checkable from the wide ledger
  (availability cuts §7).
- The points leg has no walk-forward number from our own model for a player who sat: the Blend's files hold
  played rows only. Both sound readings are stand-ins.
