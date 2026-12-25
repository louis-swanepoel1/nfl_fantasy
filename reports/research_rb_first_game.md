# RB first game: a shift for the promoted back's first game without a key back

Research only: nothing live changed and no switch turned on. After the scoring below, the shift was wired behind a switch that is OFF (section 'Wired, switch OFF'). Pre-registration: `reports/registry/rb_first_game.jsonl` (commit b6afa594; definitions in `scripts/dev/rbfirst/reg.py`). Code: `scripts/dev/rbfirst/measure.py`, `shift.py`, `score.py`, `split.py`, `report.py`; tests `tests/test_rbfirst.py`. Every number: `reports/research_rb_first_game.json`. Round 2 (the wired live rule's own rows): section 'Round 2: the live rule', `reports/research_rb_first_game_live.json`.

## Bottom line

**Primary `rb_first_game_shift / net_median_k20`: PASS on the sound path only.** The shift lowers the miss a little on the rows it moves and orders a few more close pairs right, but neither is clear of noise. It is wired behind a switch that stays OFF (section 'Wired, switch OFF').

- **Miss size, all RB rows (n 7967):** MAE 4.4456 before, 4.4443 after: gain +0.00133 a row (SE 0.00129, z +1.03, +0.030% of the error).
- **Miss size, the targeted rows (n 97; 72 moved, 2021's 25 are unchanged):** MAE 6.453 before, 6.342 after: gain +0.111 a row (SE 0.104, z +1.07). Mean miss (actual less ours) +3.67 before, +2.77 after; median +1.72 before, +0.93 after.
- **Pick-right on close pairs (served numbers within 1.0, same pairs), all RB pairs (n 36204):** 54.36% before, 54.43% after: +0.072 points (z +1.20; weeks bootstrap).
- **Pick-right, close pairs holding a targeted row (n 680, few):** 51.32% before, 55.15% after: +3.82 points (z +1.21).
- **The shift:** d by season 2021 +0.00, 2022 +0.98, 2023 +1.24, 2024 +1.09, 2025 +1.48, 2026 +1.52. **The value a switch would hold for 2027: +1.59 points** (from all 97 rows, 2021-26).
- **Verdict (`protocol.verdict`):** adopt True, path sound. 2-SE fails, small win fails (pooled z 1.04, not above 2 SE). Sound path passes: pooled z 1.04 and targeted z +1.07 are both at least -1; no season is below z -2. Expected realised gain +0.005% of the RB error.
- **Size in plain words:** about 14 rows a season are moved, by 1.0 to 1.5 points each. On the whole RB board that is 0.03% of the miss. The lead's +2.52 was a mean; the median miss on these rows is +1.72 (net +1.92), and a median number can only be moved by the median.
- **The placebos behave:** the same recipe on stand-in backs and on the top-1 back's later games scores slightly negative (z -0.8 each); at WR +0.6, at TE -0.6. The RB top-1 first game is positive on every variant run.
- **Round 2 (the wired live rule's own rows, 91 of them): no measurable gain.** All RB rows z +0.22, live rows z +0.28, close-pair pick-right +0.06 points (z +1.06). The switch stays OFF and the wiring stays. See 'Round 2: the live rule' below.
- **In sample, the curve is flat:** one fixed shift of 0.5 to 3.0 all score above 0 on the targeted rows; best 1.75 (bootstrap 0.5 to 3.0), plateau centre 1.625. The nested 2027 value, 1.59, sits in the middle.

## Round 2: the live rule

Written by `scripts/dev/rbfirst/report_live.py` from `reports/research_rb_first_game_live.json` (scorer `score_live.py`) and `reports/research_rb_first_game_live_rows.json` (rows `live_rows.py`). Registered before any live-rule row was built or scored (commit ab633aec): idea `rb_first_game_live`, primary `live_net_median_k20`; binding definitions in `scripts/dev/rbfirst/reg_live.py`. Tests: `tests/test_rbfirst_live.py`. Research only: nothing live changed.

**Plain verdict: the live rule has no measurable gain.** The reading was fixed before the result: no measurable gain if the verdict does not adopt or the pooled all-RB z is under 1. The pooled z is +0.22. **The switch stays OFF and the wiring stays** (nothing is deleted).

- **Miss size, all RB rows (n 7967):** MAE 4.4456 before, 4.4453 after: gain +0.00032 a row (SE 0.00146, z +0.22, +0.007% of the error).
- **Miss size, the live rule's rows (n 91; 68 moved, 2021's 23 are unchanged):** MAE 6.473 before, 6.439 after: gain +0.035 a row (SE 0.125, z +0.28). Mean miss (actual less ours) +3.57 before, +2.56 after; median +1.77 before, +0.75 after.
- **Pick-right on close pairs (served numbers within 1.0, same pairs), all RB pairs (n 36204):** 54.36% before, 54.42% after: +0.061 points (z +1.06; weeks bootstrap).
- **Pick-right, close pairs holding a live-rule row (n 650, few):** 52.23% before, 55.62% after: +3.38 points (z +1.08).
- **The shift:** d by season 2021 +0.00, 2022 +0.95, 2023 +1.47, 2024 +0.86, 2025 +2.11, 2026 +1.71. The value all 91 rows give for 2027: +1.62 (the wired `SHIFT` is 1.5888, from round 1's 97 pack rows).
- **`protocol.verdict`:** adopt True, path sound. The sound path asks only that nothing is clearly worse (pooled and targeted z at least -1, no season below -2). It passes at z +0.22 and +0.28. That is not a gain: 2-SE and small-win both fail, and the registered reading needed z 1.
- **Size in plain words:** about 15 rows a season, moved by 0.9 to 2.1 points. On the whole RB board that is +0.007% of the miss, about a fifth of one SE. Round 1 on the pack's rows was +0.030% (z +1.03).

### Miss size by season (served = before, shifted = after; + = the shift better)

Paired on identical rows, SE clustered by team-game; pooled = seasons at equal weight. 2026 is one season among six.

| Season | d | All RB rows n | MAE before | MAE after | Gain | z | Live rows n | MAE before | MAE after | Gain | z |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021 | +0.00 | 1370 | 4.7575 | 4.7575 | +0.00000 | +0.00 | 23 | 7.242 | 7.242 | +0.000 | +0.00 |
| 2022 | +0.95 | 1443 | 4.3409 | 4.3392 | +0.00165 | +0.72 | 13 | 6.339 | 6.156 | +0.183 | +0.70 |
| 2023 | +1.47 | 1366 | 4.0989 | 4.1024 | -0.00353 | -0.85 | 16 | 5.787 | 6.088 | -0.301 | -0.84 |
| 2024 | +0.86 | 1339 | 4.3373 | 4.3326 | +0.00468 | +1.76 | 18 | 7.244 | 6.896 | +0.348 | +1.88 |
| 2025 | +2.11 | 1380 | 4.6666 | 4.6658 | +0.00081 | +0.17 | 11 | 7.235 | 7.134 | +0.102 | +0.16 |
| 2026 | +1.71 | 1069 | 4.4725 | 4.4741 | -0.00167 | -0.35 | 10 | 3.752 | 3.931 | -0.179 | -0.33 |
| pooled | | 7967 | 4.4456 | 4.4453 | +0.00032 | +0.22 | 91 | 6.473 | 6.439 | +0.035 | +0.28 |

Better in 2022, 2024, 2025; worse in 2023, 2026; 2021 unchanged by construction (d 0). No season is below z -2. The live-rows pooled line is row-pooled (the registered subset).

### Pick-right on close pairs by season (after less before, percentage points)

Pairs of RB rows in the same season and week, served numbers within 1.0 before the shift; the same pairs read before and after. SE: 1,000 resamples of weeks, seed 20261225.

| Season | All close pairs | Before | After | Diff | z | Pairs with a live row | Before | After | Diff | z |
|---|---|---|---|---|---|---|---|---|---|---|
| 2021 | 6325 | 54.22% | 54.22% | +0.000 | n/a | 155 | 51.61% | 51.61% | +0.00 | n/a |
| 2022 | 7073 | 54.45% | 54.52% | +0.071 | +0.60 | 103 | 54.37% | 59.22% | +4.85 | +0.56 |
| 2023 | 6347 | 53.79% | 53.79% | +0.000 | +0.00 | 125 | 47.20% | 47.20% | +0.00 | +0.00 |
| 2024 | 6016 | 54.97% | 55.19% | +0.216 | +1.50 | 115 | 56.09% | 67.39% | +11.30 | +1.71 |
| 2025 | 5990 | 54.66% | 54.69% | +0.033 | +0.18 | 79 | 48.10% | 50.63% | +2.53 | +0.17 |
| 2026 | 4453 | 54.02% | 54.06% | +0.045 | +0.30 | 73 | 57.53% | 60.27% | +2.74 | +0.26 |
| pooled | 36204 | 54.36% | 54.42% | +0.061 | +1.06 | 650 | 52.23% | 55.62% | +3.38 | +1.08 |

No season orders fewer close pairs right; none is clear of noise. 2023 changes no pair.

### The verdict in full (`protocol.verdict`, `protocol.season_check` inside)

- adopt: **True**; path: **sound**; registry refusal: None (the primary, registered before its result).
- 2-SE path failed: pooled gain not above 2 SE (z 0.22); pooled gain under 0.5% of the error (0.01%).
- Small-win path failed: pooled gain not above 2 SE (z 0.22).
- Sound path: passed, no reason against. Its bars: pooled z +0.22 and live-rows z +0.28, both at least -1. Stated reason: "a back promoted to lead when a 40%+ carry back goes out takes real carries his last four games have not shown".
- Pooled: gain +0.00032 (SE 0.00146, z +0.22, +0.007% of the error), 7967 rows, 6 seasons.
- Live-rule rows: gain +0.0346 (SE 0.1249, z +0.28, n 91).
- Seasons won or tied: 6 of 6 by the protocol's count (needs 4; count met: True). Read plainly: 3 better, 1 unchanged by construction, 2 worse within one SE. The sound path does not read the count.
- season_block: none (lowest season z -0.85).
- 2026 (one season): gain -0.00167, z -0.35, n 1069.
- watch: False; expected_realised: 2e-05 of the error (factor 0.16).
- **The registered reading:** verdict adopts True, pooled all-RB z 0.221, under 1: **no measurable gain**.

### Rows the live rule picks, and the overlap with round 1's 97 pack rows

Point in time on every 2021-26 team-week with an earlier game that season: `model.rb_first_team` and `derived_rbfirst.applies` imported and called. A back is out when the injury report says Out or Doubtful (`status.expected_out`), or the weekly roster says reserve (RES), or he is gone (no roster row, or CUT, RET, TRD, TRC). Game-day inactives, snaps and the week's own stat lines are never read.

| Season | Team-weeks | Picks | Live rows (served) | Sat | Unserved | Pack rows | Pack rows picked |
|---|---|---|---|---|---|---|---|
| 2021 | 480 | 23 | 23 | 0 | 0 | 25 | 22 |
| 2022 | 478 | 14 | 13 | 0 | 1 | 14 | 12 |
| 2023 | 480 | 18 | 16 | 1 | 1 | 18 | 16 |
| 2024 | 480 | 18 | 18 | 0 | 0 | 20 | 18 |
| 2025 | 480 | 11 | 11 | 0 | 0 | 11 | 11 |
| 2026 | 326 | 10 | 10 | 0 | 0 | 9 | 8 |
| all | 2724 | 94 | 91 | 1 | 2 | 97 | 87 |

2026 is weeks 2 to 12, the served frame's span.
- **By out source, all picks:** gone 3, report 55, report+reserve 10, reserve 26.
- **Live to pack:** 87 of the 91 live rows are among the pack's 97. The other 4: 1 pack: different top-1; 1 pack: the live out back is absent but not known out (dnp_row); 2 pack: the live out back is not absent there (a row on this team: stale after a trade or cut).
- **Pack to live:** the live rule picks 87 of the 97. It misses 10: 6 where the out back did not play the team's previous game, 2 ties for top back, 2 a different top back. None is missed because the out back is not out under the live statuses.
- **Without the reserve list (`report_only`, the literal reading of the brief):** 64 live rows, 3 sat, 2 unserved; it picks 61 of the 97.

### Picks where the promoted back then sat

- **Count:** 1 of 94 picks (by season: 2021 0, 2022 0, 2023 1, 2024 0, 2025 0, 2026 0).
- Zach Evans (LA, 2023 Week 7): actual 0, no stat line. No served number exists, so the loss is the shift itself: the shift adds 1.47 points of miss (d +1.47).
- **With the sat pick in as a row:** all RB rows gain +0.00014 (z +0.10); live rows n 92, gain +0.018 (z +0.15). Still nothing.
- Under `report_only` 3 picks sat (a back on the reserve list stays 'present' and can be named top back); their losses sum to 2.35 points.
- The 2 unserved picks (played, no served number) cannot be scored and would not be shifted live (only entries the Blend served move).

### Every variant

Only the primary can adopt. All rows = the 7,967 RB rows; live rows = that variant's own targeted rows.

| Variant | What | d 2022..2026 | All rows gain | z | Live rows n | Gain | z | Close pairs diff (pts) | z | Pairs with a live row | z |
|---|---|---|---|---|---|---|---|---|---|---|---|
| control | d 0; must be exactly 0 | +0.00 / +0.00 / +0.00 / +0.00 / +0.00 | +0.00000 | +0.00 | 91 | +0.0000 | +0.00 | +0.000 | n/a | +0.00 | n/a |
| live_net_median_k20 | **primary**: walk-forward net median, K 20 | +0.95 / +1.47 / +0.86 / +2.11 / +1.71 | +0.00032 | +0.22 | 91 | +0.0346 | +0.28 | +0.061 | +1.06 | +3.38 | +1.08 |
| report_only | out = report or gone, no reserve list; its own rows and d | -0.46 / +0.86 / +0.15 / +0.81 / +1.49 | -0.00029 | -0.39 | 64 | -0.0250 | -0.29 | +0.017 | +0.46 | +1.43 | +0.46 |
| pack_d_on_live_rows | round 1's d (from the pack's rows) on the live rows | +0.98 / +1.24 / +1.09 / +1.48 / +1.52 | +0.00071 | +0.55 | 91 | +0.0681 | +0.62 | +0.052 | +0.87 | +2.92 | +0.88 |
| wired_shift_fixed | in sample: 1.5888 every season, 2021 too | +1.59 / +1.59 / +1.59 / +1.59 / +1.59 | +0.00177 | +0.96 | 91 | +0.1637 | +1.01 | +0.102 | +1.44 | +5.69 | +1.49 |
| with_sat | the primary with the sat pick added as a row | +0.95 / +1.47 / +0.86 / +2.11 / +1.71 | +0.00014 | +0.10 | 92 | +0.0182 | +0.15 | +0.055 | +0.97 | +3.03 | +0.98 |

- **`split_overlap`** (the primary's d): live rows also in the pack's 97: n 87, gain +0.065 (z +0.51), mean miss before +3.62. Live rows not in the pack: n 4, gain -0.616 (z -0.94). Pack rows the live rule misses: n 10, mean miss before +4.15, median +0.78 (no shift is applied to them live).
- **What is wired** is `wired_shift_fixed`'s number, 1.5888. On the live rows in sample it scores z +0.96 on all rows, and it was estimated on these same seasons. Out of sample, round 1's d on the live rows scores z +0.55 and the live rows' own d z +0.22.
- **Why round 2 is weaker than round 1 (z +1.03):** two things, neither clear of noise. The d moved (2023 +1.47 for +1.24, 2025 +2.11 for +1.48), and 2023 is the season where these backs scored under the served number (median miss -1.27). And the row set moved: the 10 pack rows dropped had a mean miss of +4.15, and the 4 new rows lose +0.62 a row. All of these differences are inside one SE of each other.
- **The reserve list matters to the row count, not to the result.** Without it the rule finds 64 rows and scores z -0.39; with it 91 and z +0.22. Neither is a gain.

### Readings taken where the registration is silent

- The live rows' actual and served numbers are the RB frame's (`y`, `ref`). The baseline rows keep round 1's pack numbers; none of the 2,050 baseline rows is a live row, so the baseline is round 1's unchanged.
- The verdict's subset is all 91 live rows, the 23 unchanged 2021 rows included.
- The sat pick has no served number. For `with_sat` he enters as a row with actual 0 and before number 0, so his after miss is d: the registered loss, exactly.
- `pack_d_on_live_rows` and `wired_shift_fixed` report 1.5888 as their 2027 value (what is wired).
- `report_only` builds its own baseline (round 1's less its own rows) and its own d; its 2022 d is negative (-0.46) and is applied as registered (not clipped).
- One `score_live.py --record` run wrote every registry result of this round; the script refuses a second.
- Step 1's readings (universe, statuses counted as present, ties, duplicates) are in `scripts/dev/rbfirst/live_rows.py` and its json.

### What changed from round 1, and why

- Round 1 scored the shift on the research pack's definition of the event. The wired rule (`model.rb_first_inputs`, `rb_first_team`) is a third definition; the pack and the matrix agree on only 58 of 97 rows. The chief of staff's point: a switch-on cannot be judged until the recipe is scored on the rows the live rule itself picks.
- So the same recipe (walk-forward net median, K 20, on the served Blend median) was registered as a new primary and scored on the live rule's own rows, judged exactly as round 1.
- Round 1's primary and its result are unchanged. The registry holds both.
- One reading added at registration: the reserve list counts as out, because a live build reads Sleeper's IR as ruled out. The literal reading is the diagnostic `report_only`.
- **Result:** the live rule finds almost the same rows (87 of 97), and the gain does not survive (z +1.03 to +0.22). Round 1's pass was inside noise, and so is this.

### The Ctx cache key (checked, no change)

`model.rb_first_game` caches under `shared(ctx, ("rb_first", wk), run)`. The key is per week and league-wide, and that is right: all 12 boards get the same objects.
- `mv` and `pv` come from `shared(ctx, ("blend", wk))`: one pair of objects per build.
- `rb_first_inputs` reads every team's RBs from `inp.sleeper_players` and stat lines from `ctx.cur`; `league_boards.team_inputs` shares both by reference and replaces only the roster fields. No roster id, roster players or starters are read.
- `waivers.hurt_pending_ids(ctx)` reads `ctx.matrix_values`, league-wide values. `waivers.mates_out` is called with an empty player id and a fresh local cache; its report index is itself shared per week; `d.out_now` is set from league-wide statuses.
- `shared` does not cache a failure, so a later board retries with the same inputs.
- No runtime logic changed. Only the evidence paragraph of `scripts/derived_rbfirst.py`'s docstring was updated (comment only; `ON`, `SHIFT` and the code untouched).
- Gate after that docstring change: `python3 scripts/dev/gate.py --no-numpy`: 161 modules, network blocked, numpy hidden, 3,981 tests OK (89 skipped).

### What was not checked (round 2)

- No live replay and no board build: the live rule ran on nflverse's weekly rosters and injury reports standing in for Sleeper's team and status. Sleeper's own history does not exist.
- Hurt-pending backs: at the last build before kickoff the report has ruled, so none exists in this history. A midweek build would differ.
- A traded or released back is read from the weekly roster; live it also needs `d.out_now`.
- The 2 unserved picks and the mean, range and later weeks: not scored.
- 2026 stops at Week 12, the served frame's span.

## Round 2 review (independent, 25 Dec 2026)

A fresh reviewer, round 2 only (commits after ab633aec). No code or result changed. Its own section, so a re-run of `report_live.py` does not drop it.

**Signed: the live rule has no measurable gain; the switch stays OFF; no blocking finding.**

- **Numbers reproduced** with a separate script (reads only the rows json, the join and the RB frame; imports nothing from `scripts/dev/rbfirst` or `mategap`): d 0 / 0.947 / 1.471 / 0.861 / 2.113 / 1.706, 2027 1.616. All RB rows +0.00032 (SE 0.00146, z +0.22). Live rows +0.0346 (SE 0.1249, z +0.28, n 91). Every season's gain and z in both tables matches. Control exactly 0.
- **Point in time:** adding 50 to every actual of season Y and later leaves d_Y unchanged, for every Y, on both row sets.
- **Pick-right:** the reviewer's count leaves out pairs whose scores tied (the report counts them as half): 33,738 pairs, +0.065 points, z +1.08; 649 pairs with a live row, +3.39, z +1.10. Same reading.
- **Sat rows:** 1 (Evans, LA, 2023 Week 7, loss 1.47); `report_only` 3, losses 0 + 0.86 + 1.49 = 2.35.
- **Verdict:** `protocol.verdict` called on the reviewer's own per-season numbers gives adopt True, path sound, 6 of 6 won or tied, no season block, 2-SE and small-win failed. The plain sentence follows the registered reading (pooled z 0.22, under 1).
- **Registration order:** the primary and all seven diagnostics registered 01:40:00 UTC (commit ab633aec, 01:40:05); first result 01:46:15. The registry diff is appends only; round 1's lines are untouched. Every registered variant has a result; nothing unregistered is offered as evidence.
- **Rows:** `live_rows.py` imports and calls `model.rb_first_team` and `derived_rbfirst.applies`. Counts and both overlaps (87 of 91, 87 of 97) recomputed from the json. Six picks read by hand from the roster and injury csvs (LA 2023 W7, HOU 2021 W8, CAR 2022 W7, MIN 2021 W16, NYG 2023 W3, HOU 2022 W15) and the 10 missed pack rows: all as stated.
- **Nothing live moved:** `ON` empty, `SHIFT` 1.5888, wiring in place; the only runtime diff is the docstring of `scripts/derived_rbfirst.py`. The cache key `("rb_first", wk)` is per week and league-wide: confirmed.
- **Gate re-run by the reviewer** (`python3 scripts/dev/gate.py --no-numpy`): 161 modules, network blocked, numpy hidden, 3,981 tests OK (89 skipped).
- **Tests:** 45 pass with numpy hidden. Three breaks in a scratch copy each failed (any report listing counts as out: 2 failures; INA counts as reserve: 2; `ON` not empty: 4).

Not blocking, for the record:
- **The reserve list is the game-day roster status.** 26 picks rest on it alone. A back moved to reserve on Saturday is known only to the last builds before kickoff. No out back from the report or the reserve list has a played row that week, so no result leaked in.
- **The frame's team is stale for a back traded that week** (Ingram 2021 W8 and McCaffrey 2022 W7 carry their old team on the frame). It changes no pick; a traded top back would fall out as unserved.
- **"Adopt True" is the sound path only.** It says nothing was clearly worse, not that anything was gained. The report says so; a reader of the json's `verdicts` alone could miss it.

Not checked: a live replay or board build, Sleeper statuses (nflverse stands in), hurt-pending backs at midweek builds, `d.out_now`, `report_live.py` itself, the diagnostics' pick-right and `split_overlap` (read from the json, not recomputed; `report_only`'s MAE was recomputed and matches).

## Round 2 project review (25 Dec 2026)

Claims checked against the registry, the json and the code. Hand-written; `report_live.py` rewrites only 'Round 2: the live rule', and re-running round 1's `report.py` drops this section.

- **Signed: the live rule has no measurable gain.** Miss size: all 7,967 RB rows +0.00032 a row (z +0.22, +0.007% of the error); the 91 live rows +0.035 (z +0.28). Pick-right on close pairs: +0.061 points (z +1.06); the 650 pairs holding a live row +3.38 points (z +1.08). The registry's primary line, the json and this report hold the same numbers.
- **`protocol.verdict` says adopt True on the sound path, and that is not a gain.** The sound path asks only that nothing is clearly worse. 2-SE and small-win fail. The reading registered before the result needed pooled z 1; it is 0.22.
- **Seasons, 2026 as one of six:** all-RB z 0.00, +0.72, -0.85, +1.76, +0.17, -0.35 (2021 to 2026). Three better, 2021 unchanged by construction, two worse within one SE; none near the -2 block.
- **Order held.** The primary and its seven diagnostics were registered at 01:40:00 UTC (commit ab633aec); the first result is 01:46:15. Round 1's lines are untouched. Every registered variant has a result line and a row in 'Every variant'.
- **Nothing live moved.** `derived_rbfirst.ON` is empty and `SHIFT` is 1.5888. The only runtime diff since round 1 is that file's docstring. `scripts/model.py`, `data/`, `spikes.py`, `index.html`, `BACKLOG.md` and `CLAUDE.md` are unchanged. The cache key `("rb_first", wk)` is per week and league-wide, no fix needed.
- **Tests:** `tests.test_rbfirst_live`, `tests.test_rbfirst` and `tests.test_derived_rbfirst` re-run with numpy hidden, 45 OK; all three are in `board.yml`'s `OFFLINE_TESTS`. The gate was run by the worker and again by the reviewer (161 modules, 3,981 tests OK), not a third time here.
- **Open, for any later round:** 26 of the 94 picks rest on the reserve list alone, read from nflverse's game-day roster, so a Saturday move is known only to the last builds; without the reserve list the rule scores z -0.39 on 64 rows. Sleeper's statuses, hurt-pending backs at midweek builds and a live replay were not checked. The wired 1.5888 is round 1's value; the live rows give 1.62.

## Project review (25 Dec 2026)

Claims checked against the registry, the json and the code; the two suites re-run with numpy hidden (27 tests OK); `derived_rbfirst.ON` is empty; both suites are now in `board.yml`'s `OFFLINE_TESTS`. Read the bottom line with these four points:

- **The lead's z 2.98 is not the evidence.** It was one of six RB cells picked after the fact in `research_mate_gap.md`. This registered test is the honest follow-up and lands at z about 1.
- **"6 of 6 seasons won or tied" is 4 better, 1 unchanged by construction (2021, d 0) and 1 worse within one SE (2023).** The sound path does not read the count.
- **The wired live rule was unscored at this review; round 2 has since scored it: no measurable gain (section 'Round 2: the live rule').** At the review: it is a third definition of the event; the pack's and the matrix's agree on 58 of 97 rows and the gain sits mostly on those 58 (+0.165 against +0.030 a row). Re-score the registered recipe on the live rule's rows before any switch-on.
- **Size:** about 14 rows a season, 0.03% of the RB miss, expected realised 0.005%. The sections 'Project review', 'Wired, switch OFF' and 'Independent review' are hand-written; re-running `report.py` drops them.

## Miss size by season (served = before, shifted = after; + = the shift better)

Paired on identical rows, SE clustered by team-game; pooled = seasons at equal weight. 2026 is one season among six.

| Season | d | All RB rows n | MAE before | MAE after | Gain | z | Targeted n | MAE before | MAE after | Gain | z |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021 | +0.00 | 1370 | 4.7575 | 4.7575 | +0.00000 | +0.00 | 25 | 7.080 | 7.080 | +0.000 | +0.00 |
| 2022 | +0.98 | 1443 | 4.3409 | 4.3391 | +0.00174 | +0.73 | 14 | 6.278 | 6.098 | +0.180 | +0.72 |
| 2023 | +1.24 | 1366 | 4.0989 | 4.0999 | -0.00104 | -0.28 | 18 | 6.201 | 6.279 | -0.079 | -0.27 |
| 2024 | +1.09 | 1339 | 4.3373 | 4.3317 | +0.00558 | +1.59 | 20 | 6.728 | 6.354 | +0.374 | +1.66 |
| 2025 | +1.48 | 1380 | 4.6666 | 4.6655 | +0.00107 | +0.30 | 11 | 7.235 | 7.101 | +0.135 | +0.29 |
| 2026 | +1.52 | 1069 | 4.4725 | 4.4718 | +0.00063 | +0.16 | 9 | 3.923 | 3.848 | +0.075 | +0.15 |
| pooled | | 7967 | 4.4456 | 4.4443 | +0.00133 | +1.03 | 97 | 6.453 | 6.342 | +0.111 | +1.07 |

The targeted pooled row is row-pooled (97 rows, the registered subset). Seasons of 9 to 20 rows have wide SEs; none is clearly worse.

## Pick-right on close pairs by season (after less before, percentage points)

Pairs of RB rows in the same season and week, served numbers within 1.0 before the shift; the same pairs read before and after. SE: 1,000 resamples of weeks, seed 20261225.

| Season | All close pairs | Before | After | Diff | z | Pairs with a targeted row | Before | After | Diff | z |
|---|---|---|---|---|---|---|---|---|---|---|
| 2021 | 6325 | 54.22% | 54.22% | +0.000 | n/a | 163 | 51.53% | 51.53% | +0.00 | n/a |
| 2022 | 7073 | 54.45% | 54.49% | +0.042 | +0.40 | 102 | 53.92% | 56.86% | +2.94 | +0.38 |
| 2023 | 6347 | 53.79% | 53.93% | +0.142 | +0.68 | 148 | 44.59% | 50.68% | +6.08 | +0.69 |
| 2024 | 6016 | 54.97% | 55.12% | +0.150 | +0.88 | 130 | 56.15% | 63.08% | +6.92 | +0.89 |
| 2025 | 5990 | 54.66% | 54.69% | +0.033 | +0.18 | 79 | 48.10% | 50.63% | +2.53 | +0.17 |
| 2026 | 4453 | 54.02% | 54.09% | +0.067 | +0.45 | 58 | 56.90% | 62.07% | +5.17 | +0.40 |
| pooled | 36204 | 54.36% | 54.43% | +0.072 | +1.20 | 680 | 51.32% | 55.15% | +3.82 | +1.21 |

2021 is unchanged by construction (d 0). Pairs holding a targeted row are under 2% of close pairs.

## The verdict in full (`protocol.verdict`, `protocol.season_check` inside)

- adopt: **True**; path: **sound**; registry refusal: None (the primary, registered before its result).
- 2-SE path failed: pooled gain not above 2 SE (z 1.04); pooled gain under 0.5% of the error (0.03%).
- Small-win path failed: pooled gain not above 2 SE (z 1.04).
- Sound path: passed, no reason against. Stated reason: "a back promoted to lead when a 40%+ carry back goes out takes real carries his last four games have not shown".
- Pooled: gain 0.0013 (SE 0.0013, z 1.04, +0.03% of the error), 7967 rows, 6 seasons.
- Targeted rows: gain +0.1107 (SE 0.1036, z +1.07, n 97).
- Seasons won or tied: 6 of 6 (needs 4; count met: True). season_block: none.
- 2026 (one season): gain +0.00063, z +0.16, n 1069.
- watch: False; expected_realised: 5e-05 of the error (factor 0.16).

## Every variant

Only the primary can adopt. d = the shift per season; 2027 = the value all of 2021-26 gives.

| Variant | Frame | Targeted n | d 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | All-rows gain | z | Targeted gain | z | Pick-right diff, all (z) | Pick-right diff, targeted pairs (z) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| control | RB | 97 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00000 | +0.00 | +0.000 | +0.00 | +0.000 (n/a) | +0.00 (n/a) |
| net_median_k20 (PRIMARY) | RB | 97 | +0.98 | +1.24 | +1.09 | +1.48 | +1.52 | +1.59 | +0.00133 | +1.03 | +0.111 | +1.07 | +0.072 (+1.20) | +3.82 (+1.21) |
| raw_median_k20 | RB | 97 | +0.99 | +1.17 | +1.11 | +1.41 | +1.42 | +1.43 | +0.00137 | +1.10 | +0.113 | +1.13 | +0.072 (+1.20) | +3.82 (+1.21) |
| net_mean_k20 | RB | 97 | +1.95 | +2.13 | +1.87 | +2.14 | +2.15 | +2.08 | +0.00121 | +0.58 | +0.101 | +0.60 | +0.072 (+1.20) | +3.82 (+1.21) |
| net_median_k0 | RB | 97 | +1.77 | +1.88 | +1.47 | +1.86 | +1.87 | +1.92 | +0.00124 | +0.70 | +0.104 | +0.71 | +0.072 (+1.20) | +3.82 (+1.21) |
| net_median_k50 | RB | 97 | +0.59 | +0.82 | +0.78 | +1.13 | +1.19 | +1.26 | +0.00120 | +1.29 | +0.099 | +1.33 | +0.077 (+1.47) | +4.12 (+1.49) |
| net_median_weeks | RB | 97 | +1.36 | +1.15 | +1.41 | +1.59 | +1.58 | +1.59 | +0.00078 | +0.54 | +0.064 | +0.54 | +0.091 (+1.41) | +4.85 (+1.43) |
| placebo_standin_first | RB | 95 | +0.34 | -0.29 | -0.37 | +0.31 | +0.33 | +0.35 | -0.00032 | -0.82 | -0.029 | -0.93 | -0.006 (-0.15) | -0.18 (-0.15) |
| placebo_top1_second | RB | 30 | +1.09 | +1.22 | +1.47 | +1.49 | +0.80 | +0.86 | -0.00056 | -0.83 | -0.152 | -0.83 | -0.017 (-0.48) | -2.79 (-0.46) |
| wr_top1_first | WR | 76 | +0.30 | +0.47 | +0.43 | +0.43 | +0.83 | +0.90 | +0.00017 | +0.59 | +0.029 | +0.60 | +0.015 (+1.03) | +2.53 (+1.04) |
| te_top1_first | TE | 42 | +0.67 | +0.63 | +0.24 | +0.10 | -0.22 | -0.19 | -0.00015 | -0.57 | -0.032 | -0.61 | -0.001 (-0.24) | -0.48 (-0.23) |

- `control` scores exactly 0 (asserted: no row moved, every season's gain 0).
- z here is gain over SE before rounding (+1.03 for the primary); `protocol.verdict` rounds both first and says 1.04.
- `net_median_weeks` shows each season's mean shift over its targeted rows; it also moves 2021 after the first event (mean -0.09 there).
- Pick-right is identical for the five variants whose shift is about 1.0 or more: they flip the same close pairs.
- `placebo_top1_second` is second game or later (27 + 3 rows). Its mean miss nets to +0.13; the shift its recipe learns (a median, +0.8 to +1.5) makes those rows a little worse (z -0.8).

**`fixed_grid` (in sample, cannot adopt).** One fixed shift in all six seasons. Optimum on the targeted rows 1.75; team-game bootstrap (97 team-games, 1,000) 5th to 95th percentile 0.5 to 3, median 1.75, 0 best in 1.3% of resamples; plateau centre 1.625. The curve falls after 1.75, so the grid's upper edge (4.0) was not extended; 1.25 and 1.75 were added round the best.

| Fixed shift | 0 | 0.5 | 1 | 1.25 | 1.5 | 1.75 | 2 | 2.5 | 3 | 3.5 | 4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Targeted gain | +0.000 | +0.104 | +0.163 | +0.176 | +0.189 | +0.192 | +0.184 | +0.158 | +0.092 | -0.017 | -0.138 |
| z | +0.00 | +2.11 | +1.67 | +1.45 | +1.29 | +1.13 | +0.95 | +0.66 | +0.32 | -0.05 | -0.37 |
| All-rows gain | +0.0000 | +0.0013 | +0.0020 | +0.0021 | +0.0023 | +0.0023 | +0.0022 | +0.0019 | +0.0010 | -0.0003 | -0.0018 |

**`split_matrix_flag` (registered after the primary was scored, before its own score; cannot adopt).** The primary's result split by the matrix's live column. Rows the matrix also flags (`a_mate_out_new_csh` >= 0.40), n 58: mean miss before +3.23, gain +0.165 (z +1.18). Rows it does not, n 39: mean miss before +4.32, gain +0.030 (z +0.19).

## Step 1: the lead reproduced, before any shift

- T rebuilt: n 97; Blend mean miss +3.67 against the no-sign top-1 +1.17 (n 2050): net +2.52 (SE 0.85, z +2.98) with `mategap/lib.net_stats` and its seed. Published: +2.52, z 2.98, n 97. Reproduced.
- Pack sha256 `8463f19072e4...`; RB frame 7967 rows, sha256 `852f680536b1...` (both in full in the json).

| Season | T n | T mean miss | T median miss | T MAE | B n | B mean miss | B median miss | B MAE | Net mean | Net median |
|---|---|---|---|---|---|---|---|---|---|---|
| 2021 | 25 | +4.85 | +1.77 | 7.08 | 339 | +1.34 | +0.00 | 6.62 | +3.51 | +1.77 |
| 2022 | 14 | +3.62 | +1.94 | 6.28 | 368 | +1.04 | -0.31 | 6.30 | +2.58 | +2.24 |
| 2023 | 18 | +2.20 | +0.27 | 6.20 | 362 | +1.18 | +0.31 | 6.25 | +1.02 | -0.04 |
| 2024 | 20 | +3.92 | +2.88 | 6.73 | 371 | +0.73 | -0.47 | 5.71 | +3.19 | +3.35 |
| 2025 | 11 | +4.08 | +1.72 | 7.24 | 389 | +1.55 | -0.20 | 6.77 | +2.54 | +1.92 |
| 2026 | 9 | +2.36 | +0.81 | 3.92 | 221 | +1.16 | -0.78 | 6.53 | +1.20 | +1.59 |
| pooled | 97 | +3.67 | +1.72 | 6.45 | 2050 | +1.17 | -0.20 | 6.35 | +2.52 | +1.92 |

Miss = actual points less the served number (+ = we were under). The targeted backs are served 9.9 on average and score 13.6; the no-sign top-1 backs are served 13.0 and score 14.2. The promoted back scores like a starter and is priced about 3 points under one. The mean net is positive in all six seasons; the median net in five (2023: -0.04).

### What the pack calls it, and what a live build knows before kickoff

- **Promoted starter (pack):** the team's top-1 back present, `share_rank` 1 by prior carry share (the team's last four games), not absent, played, with own_model's number.
- **Key back out (pack):** the largest carry share among backs known out before kickoff (`out_row`, `no_row`, `res_roster`, `out_report`) is 40%+ (`spikes.KEY_SHARE["RB"]`).
- **First game (pack):** `mategap/lib.since_table` = 1: that back was not listed known-out in the team's previous game of the season. A bye is not a game; another season never counts.
- **Counts on T:** 97 distinct team-games for 97 rows (one row a team-game); 5 are the team's first game in the pack that season (all week 2; none in week 1); weeks 1-6 37, 7-12 28, 13-18 32; mean share out 53%.
- **The matrix's columns on T:** `a_mate_out_new_csh` >= 0.40 on **58 of 97**; `a_mate_key_out` = 1 on 74; `a_mate_out_csh` >= 0.40 on 72. The pack's known-out classes are wider than the matrix's (roster and no-row classes), so the two definitions overlap on 6 rows in 10, not all.
- **`spikes.key_mates` (live board):** a teammate in `mates_out` who is ruled out, not in doubt, with share >= `KEY_SHARE` (RB 0.40 of carries); `key_doubts` are the in-doubt ones and are not this event.
- **`matrix.vacated_who`:** display only; names the teammates counted as out with their share of targets and carries over the same four team games.
- **The Blend's own mate trigger** (`blend_model.recent_triggers`, `TRIG_KEY_CSH`): fires only when `a_mate_out_csh - a_mate_out_new_csh >= 0.40`, that is once the back has already missed a game. On T it would fire on 12 of 97 rows. The first game is the game the Blend does not react to.
- **The older back-out lift** (`blend_model.MATE_OUT_POS`, off; `reports/research_rb_mate_out.md`) is a different thing: every RB of the team, every game the back is out, a multiplier. This job is one seat, one game, an additive shift.
- **Where the served RB number is set:** `model.blend_values` (through `blend_live.apply`) puts the Blend's this-week number into `ctx.matrix_values`; a wired shift would act after it, on this week's row only.
- **What a build knows before kickoff:** the teammate's status (ruled out), his carry share over the last four games, whether he missed the team's previous game, and who the top back present is. All four are known; the row set a live rule picks will differ from the pack's where the matrix and the pack disagree about who is out (39 of 97 here).

## Blend-input route (scope only, not built)

A first-game term as a Blend input (for example `a_mate_out_new_csh` crossed with the top-1 seat) would let the trees and the regression size the effect themselves instead of a fixed shift. It changes Blend inputs, so it needs a `FIELDS_VERSION` bump, a `blend-train` rebuild and the owner's OK. Not built, not scored here. The split above says the matrix column catches 58 of the 97 rows, and the gain is larger on those (+0.17 against +0.03 a row; not a clear difference at these sizes).

## Readings taken where the registration is silent

- The verdict's subset is all 97 targeted rows, the 25 unchanged 2021 rows included (gain 0 there). On the 72 moved rows alone the gain is the same total over fewer rows (about +0.15 a row).
- Close pairs: `lean.pair_tally` reads close as a gap of at most 1.0 (the registration says under 1.0); with unrounded numbers the two are the same pairs. Pairs are formed among all RB frame rows of a season-week.
- The residual for d reads the pack's actual points; scoring reads the frame's (the join found none differing by more than 0.05).
- With no earlier targeted row, or no earlier baseline row, d is 0.
- `net_mean_k20`: mean miss on T less mean miss on B over the earlier seasons together (not season by season as the lead's net).
- `net_median_weeks`: n is the targeted rows in earlier team-weeks; 2021 moves once it has an earlier event.
- `fixed_grid`: the fixed shift is applied in 2021 too; the optimum and its bootstrap are read on the targeted rows, row-pooled (other rows never move).
- WR and TE: the pack's receiving group has one top-1 seat a team-week (WR and TE together by target share); each diagnostic takes that seat's rows of its own position, baseline the same position's no-sign top-1 rows.
- The registry's result lines were written by one `score.py --record` run; `split_matrix_flag` was registered and recorded by `split.py`.

## What was not checked

- No live replay and no board build: the shift was scored on the walk-forward served frame at today's constants (`cuts.py`), not through `blend_live`.
- The live rule's own row set (scored since, in round 2: section 'Round 2: the live rule'). At the time: the pack's event and the matrix's columns agree on 58 of 97 rows; the wiring task has to choose one definition and re-score on it before any switch-on.
- Played rows only: a back who was promoted and then did not play has no row.
- The mean, the range on the card and the later weeks: the shift was scored on this week's median number only.
- Interaction with the Blend's triggers, the high-line lift or the off back-out lift: not tested together.
- Whether the shift should scale with the share out or the back's own prior share: one flat number was registered, nothing else was tried.
- Top-24 starters, week bands and other views of `own_views.py`: not run (97 rows).
- The 2027 value is reported, not scored: there is no 2027 row.

## Registry

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| rb_first_game_shift | net_median_k20 | primary | PRIMARY: served' = max(served + d_Y, 0) on T (RB, top-1 present by prior carry share, first game with a 40%+ carry back known out), every other row untouched; d_Y = n/(n+20) x [median(actual - served on T) - median(actual - served on no-sign top-1 RB rows)] over seasons before Y (2021 unchanged). Judged on MAE over all RB rows and over T, and pick-right on close pairs (/served gap/ < 1.0), paired, clustered by team-game, by season; protocol.verdict with T as the subset. Definitions: scripts/dev/rbfirst/reg.py docstring. | 2026-12-25T00:54:15 | MAE gain +0.00133 a row on all RB rows (n 7967, z +1.04, +0.030%); targeted rows n 97 gain +0.1107 (z +1.07); close-pair pick-right after - before 0.00072 (z 1.196) on 36204 pairs, 0.03824 on the 680 holding a targeted row; d 2027 1.5888 |
| rb_first_game_measure | reproduce | diagnostic | Task 1, no fitting: T rebuilt from the pack and the served frame: n per season, mean and median of actual - served on T and on B per season 2021-26, MAE on both, the published +2.52 net (z 2.98, n 97) reproduced; how many T rows the matrix's a_mate_out_new_csh >= 0.40 flags; T rows in a team's first game of a season. | 2026-12-25T00:54:15 | T n 97, Blend net +2.52 (z +2.98) reproduced; T median actual-served +1.72 against B -0.20; matrix a_mate_out_new_csh >= 0.40 on 58 of 97 T rows; team's first game of the season 5; 97 team-games |
| rb_first_game_shift | control | diagnostic | d = 0: must score exactly 0. | 2026-12-25T00:54:15 | MAE gain +0.00000 a row on all RB rows (n 7967, z +0.00, +0.000%); targeted rows n 97 gain +0.0000 (z +0.00); close-pair pick-right after - before 0.0 (z None) on 36204 pairs, 0.0 on the 680 holding a targeted row; d 2027 0.0 |
| rb_first_game_shift | raw_median_k20 | diagnostic | Diagnostic: the primary without the baseline (d from T's median residual alone). | 2026-12-25T00:54:15 | MAE gain +0.00137 a row on all RB rows (n 7967, z +1.10, +0.031%); targeted rows n 97 gain +0.1134 (z +1.13); close-pair pick-right after - before 0.00072 (z 1.196) on 36204 pairs, 0.03824 on the 680 holding a targeted row; d 2027 1.4258 |
| rb_first_game_shift | net_mean_k20 | diagnostic | Diagnostic: the lead's own number: means in place of medians (net mean bias), K 20. | 2026-12-25T00:54:15 | MAE gain +0.00121 a row on all RB rows (n 7967, z +0.59, +0.027%); targeted rows n 97 gain +0.1012 (z +0.60); close-pair pick-right after - before 0.00072 (z 1.196) on 36204 pairs, 0.03824 on the 680 holding a targeted row; d 2027 2.075 |
| rb_first_game_shift | net_median_k0 | diagnostic | Diagnostic: the primary with no shrinkage (K 0). | 2026-12-25T00:54:15 | MAE gain +0.00124 a row on all RB rows (n 7967, z +0.70, +0.028%); targeted rows n 97 gain +0.1037 (z +0.71); close-pair pick-right after - before 0.00072 (z 1.196) on 36204 pairs, 0.03824 on the 680 holding a targeted row; d 2027 1.9164 |
| rb_first_game_shift | net_median_k50 | diagnostic | Diagnostic: the primary with K 50. | 2026-12-25T00:54:15 | MAE gain +0.00120 a row on all RB rows (n 7967, z +1.29, +0.027%); targeted rows n 97 gain +0.0990 (z +1.33); close-pair pick-right after - before 0.00077 (z 1.466) on 36204 pairs, 0.04118 on the 680 holding a targeted row; d 2027 1.2646 |
| rb_first_game_shift | net_median_weeks | diagnostic | Diagnostic: the primary's estimate from every earlier team-week (earlier weeks of the same season included; still point in time), K 20. | 2026-12-25T00:54:15 | MAE gain +0.00078 a row on all RB rows (n 7967, z +0.54, +0.018%); targeted rows n 97 gain +0.0643 (z +0.54); close-pair pick-right after - before 0.00091 (z 1.413) on 36204 pairs, 0.04853 on the 680 holding a targeted row; d 2027 1.5888 |
| rb_first_game_shift | fixed_grid | diagnostic | Diagnostic, in sample: one fixed shift every season, grid 0.5 to 4.0 by 0.5 (extended while the curve still rises, refined at 0.25 round the best): the pooled optimum with a team-game bootstrap interval and the plateau centre (derivation_protocol.md section 1). Cannot adopt. | 2026-12-25T00:54:15 | in sample: optimum on T d 1.75 (team-game bootstrap p05 0.5, p50 1.75, p95 3), plateau centre 1.625; gain on T at the optimum +0.1917 (z +1.13) |
| rb_first_game_shift | placebo_standin_first | diagnostic | Diagnostic: the primary's recipe on stand-in RB rows, first game (lead: net +0.47, z 0.7). Expect nothing. | 2026-12-25T00:54:15 | MAE gain -0.00032 a row on all RB rows (n 7967, z -0.82, -0.007%); targeted rows n 95 gain -0.0294 (z -0.93); close-pair pick-right after - before -6e-05 (z -0.152) on 36204 pairs, -0.0018 on the 1114 holding a targeted row; d 2027 0.3541 |
| rb_first_game_shift | placebo_top1_second | diagnostic | Diagnostic: the primary's recipe on top-1 RB rows, second game or later (lead: +0.14). Expect nothing; thin. | 2026-12-25T00:54:15 | MAE gain -0.00056 a row on all RB rows (n 7967, z -0.83, -0.013%); targeted rows n 30 gain -0.1524 (z -0.83); close-pair pick-right after - before -0.00017 (z -0.477) on 36204 pairs, -0.02791 on the 215 holding a targeted row; d 2027 0.8648 |
| rb_first_game_shift | wr_top1_first | diagnostic | Diagnostic: the primary's recipe on WR top-1 rows, first game with a 20%+ target teammate known out, on the WR frame. Cannot adopt. | 2026-12-25T00:54:15 | MAE gain +0.00017 a row on all WR rows (n 13479, z +0.59, +0.004%); targeted rows n 76 gain +0.0294 (z +0.60); close-pair pick-right after - before 0.00015 (z 1.035) on 119832 pairs, 0.02528 on the 712 holding a targeted row; d 2027 0.8965 |
| rb_first_game_shift | te_top1_first | diagnostic | Diagnostic: the same on TE top-1 rows, on the TE frame. Cannot adopt. | 2026-12-25T00:54:15 | MAE gain -0.00015 a row on all TE rows (n 8084, z -0.57, -0.005%); targeted rows n 42 gain -0.0324 (z -0.61); close-pair pick-right after - before -1e-05 (z -0.237) on 80450 pairs, -0.00485 on the 206 holding a targeted row; d 2027 -0.1942 |
| rb_first_game_shift | split_matrix_flag | diagnostic | Diagnostic, added after the primary was scored: the primary's result (same d_Y) on the T rows the matrix's a_mate_out_new_csh >= 0.40 also flags against the T rows it does not; MAE gain and bias on each part. Cannot adopt. | 2026-12-25T01:01:09 | matrix flags 58 T rows: bias before +3.23, primary's gain +0.1651 (z +1.18); the other 39: bias before +4.32, gain +0.0297 (z +0.19) |

## Wired, switch OFF

Written by hand after `report.py`'s output (task rbfirst-2-wire-off); a re-run of `report.py` would drop this section. The primary passed (`protocol.verdict`: adopt True, path sound), so the shift is wired behind a switch that stays **OFF**. **Switching it on is the owner's call.**

- **Files.** `scripts/derived_rbfirst.py` (new, standard library, import-free): `ON = frozenset()`, `SHIFT = 1.5888`, `KEY_SHARE = 0.40`, `applies(pos, top1_present, out_share_new)`, `shift(served, pos, top1_present, out_share_new)`. `scripts/model.py`: one call in `blend_values`, `mv, pv = rb_first_game(ctx, inp, wk, mv, pv, warnings)`, right after the Blend's values come back and before anything reads them; helpers `rb_first_game` (OFF: the same two objects back, nothing read; on: once per build on the shared Ctx, its own try/except that appends "RB first-game shift not applied (...)" to the warnings), `rb_first_entries` (the one call through `derived_rbfirst.shift`), `rb_first_inputs`, `rb_first_team`. Tests: `tests/test_derived_rbfirst.py` (14 tests, offline, synthetic).
- **SHIFT 1.5888:** d for 2027, the registered recipe on all of 2021-26 (n 97, K 20; `research_rb_first_game.json` `variants.net_median_k20.d_2027`). A 2026 build with the switch on would use it too; the walk-forward d for 2026 was 1.52.
- **What it moves (on):** this week's served RB number (`healthy`, the median if he plays; `value` = that x his chance) and its pre-kickoff copy, only on entries the Blend served (a recipe), never one frozen from the ledger, never next week, later weeks or rest of season; the mean is left alone (only the median was scored). The entry keeps the shift as `rb_first` (ledger; not a page field). `blend_live.shift` (healthy less own_model's) then carries it into the with/without what-ifs of a teammate in doubt.
- **Live definition** (`rb_first_team`, `rb_first_inputs`): an RB whose Sleeper team is the team; the team's backs ruled out by the one status rule through `waivers.mates_out` (expected out, Doubtful included, or traded or released on a live build; a Questionable or unknown listing and a hurt-pending back are in doubt, not out: `spikes.key_mate_out`'s rule); the largest-share back out (carry share over the team's last four games, `spikes.team_shares`) must hold 40%+ and have a stat line in the team's previous game this season (reg.py's games since == 1); top-1 present = the present back with the largest prior carry share (above 0; a tie names nobody). **This is a third definition** beside the pack's (before-kickoff classes, "not listed out last game") and the matrix's `a_mate_out_new_csh`, which agree on 58 of 97 rows: **re-score the registered recipe on this live definition before any switch-on.**
- **This week (2026 Week 16), from the saved boards** (`/tmp/claude-0/s/411218860976/scratchpad/rangek/board_on.json` and `boards_on/1.json` to `12.json`, script `/tmp/claude-0/s/411218860976/scratchpad/rbfirst/week16.py`; statuses from the cached Sleeper players file and the nflverse Week 16 report, shares from the cached 2026 stat lines; `rb_first_inputs` run offline, no network, no build): **one row, Tank Bigsby (PHI, free agent on all 12 boards, Players to gamble on).** Saquon Barkley (47% of PHI's carries over Weeks 12-15) is Out on the report and IR on Sleeper (chance 0, not hurt-pending) and played Week 15; Bigsby (7% prior share) is the top-1 back present once Barkley (47%) and Will Shipley (25%, Out) are out. His this-week number 6.1 would read about 7.7 (+1.59 on his healthy number, times his chance). No rostered RB on any board qualifies. Nearest cases: ATL (Robinson 72%), GB (Jacobs 56%), NE (Stevenson 60%), SEA (Charbonnet 58%), CIN (Brown 45%) each have a 40%+ back only Questionable, so in doubt, not out; TB's Bucky Irving (59%) is Doubtful but missed Week 15 (second game, not new). PHI's game kicked off 25 Dec 03:15 SAST, so it is past for this week.
- **Boards with ON empty:** `rb_first_game` returns the same `mv` and `pv` objects and reads nothing (pinned by `test_off_wiring_returns_same_objects`), so every number and board is byte-identical by construction. No local board build was run (a full build needs the network and about 40 minutes); `data/trade_values_history.json` and `reports/challenger_log.json` untouched.
- **Mutations (each made, the suite run, restored; all 17 caught):** switch on in the committed file; ignore the switch; any position; stand-in moves (top-1 not required); bar 0.39; `>` for `>=`; no floor at 0; wrong SHIFT (1.52); any out back (not new); in doubt counts as out; hurt-pending counts as out; top-1 over all backs (the out back included); unserved rows move; `value` not rescaled; model.py unhooked; no try/except; OFF returns copies, not the same objects.
- **Gate:** `python3 scripts/dev/gate.py --no-numpy --extra tests.test_derived_rbfirst tests.test_rbfirst`: 160 modules, network blocked, numpy hidden, 3,963 tests OK (89 skipped). `tests.test_derived_rbfirst tests.test_rbfirst` numpy-free: 27 tests OK.
- **OFFLINE_TESTS:** `tests.test_derived_rbfirst` and `tests.test_rbfirst` were added to `board.yml` at the project review.

## Independent review

Task rbfirst-3-review, 25 Dec 2026. The reviewer changed no code. Two sentences at the top of this report were corrected: they still said "nothing wired" after the wiring section was added. Own script: `/tmp/claude-0/s/411218860976/scratchpad/rbfirst_review/repro.py` (reads `join.json.gz` and `cuts_RB.npz` only; imports nothing from `scripts/dev/rbfirst` or `mategap`).

**Blocking findings: none.**

**Verdict the reviewer signs:** the primary passes on the sound path only, as reported. The gain is positive and inside noise (pooled z 1.03, targeted z 1.07). Wiring behind a switch that is OFF is what the registration allows. The switch should not go on until the recipe is re-scored on the live definition (first non-blocking finding).

### Reproduced (own script against the json)

| Quantity | Reviewer | Report |
|---|---|---|
| T rows; by season 2021-26 | 97; 25, 14, 18, 20, 11, 9 | same |
| B rows | 2,050 | 2,050 |
| d 2022, 2023, 2024, 2025, 2026 (2021 = 0) | 0.9840, 1.2400, 1.0868, 1.4805, 1.5200 | same |
| d for 2027 | 1.5888 | 1.5888 |
| Rows moved | 72 | 72 |
| MAE, all 7,967 RB rows, seasons at equal weight | 4.4456 to 4.4443 | same |
| Gain, all rows (SE, z, share of the error) | +0.00133 (0.00129, +1.035, 0.030%) | +0.00133 (0.00129, +1.03, 0.030%) |
| Season gains 2022-26, all rows (z) | +0.00174 (+0.73), -0.00104 (-0.28), +0.00559 (+1.59), +0.00107 (+0.30), +0.00063 (+0.16) | same to rounding (2024: +0.00558) |
| MAE, T rows | 6.453 to 6.342 | same |
| Gain, T rows (SE, z) | +0.1107 (0.1036, +1.068) | +0.1107 (0.1036, +1.07) |
| T mean miss; median miss | +3.67 to +2.77; +1.72 to +0.93 | same |
| Pick-right, close pairs, all RB (tied scores left out) | 33,738 pairs, 54.68% to 54.76%, +0.077 points, z +1.17 | 36,204 pairs (ties count half), 54.36% to 54.43%, +0.072, z +1.20 |
| Pick-right, pairs holding a T row | 678 pairs, 51.33% to 55.16%, +3.84, z +1.16 | 680 pairs, 51.32% to 55.15%, +3.82, z +1.21 |

The pair counts differ only by how a tied score is counted (the report's `pairwise.hit` gives a tie half a hit; the reviewer drops it). Reading close as under 1.0 or at most 1.0 gives the same pairs.

### Checks

1. **Registry order: pass.** The primary's register line (00:54:15 UTC, line 1) precedes every result line (first 00:56:59) and the commits of `measure.py` (ebe0a869) and `score.py` (163728e2). Exactly one primary. All 14 registered variants have a result; none reported is unregistered. `git diff b6afa594 -- scripts/dev/rbfirst/reg.py` is empty; the registry file has 15 appended lines and no edited one. `split_matrix_flag` was registered after the primary was scored, as a diagnostic, before its own result; the report says so.
2. **Reproduction: pass.** Table above; n, every d and every gain match the json to rounding.
3. **Point in time: pass.** Adding 50 points to every actual of seasons Y and later leaves d_Y exactly unchanged, for each Y. T's membership reads before-kickoff classes, prior share and the team's earlier weeks only (`lib.since_table` walks back from the week). One conditioning: a T row exists only when the top-1 back played, and the baseline and the whole frame are conditioned the same way, so the comparison is like for like. The live rule shifts a back expected to play; if he is then inactive the shift is on a row that scores nothing. The research is silent on those rows.
4. **Scoring: pass.** Clusters are (season, week, team). The control is exactly 0 (asserted in `score.py`, and 0 in the json). The verdict came from `protocol.verdict` with subset = T pooled (n 97) and the primary's registry entry. The season rule is read correctly: no season below z -2 (worst 2023, z -0.28). Pair counts are stated and the report calls the 680 T pairs "few".
5. **Report: pass, with the two notes below.** It leads with miss size and pick-right on all RB rows and on T, then every season with 2026 as one of six. Every variant is listed with its number; `fixed_grid` is called in sample and chooses nothing. Ten numbers spot-checked against the json, all match.
6. **Wiring: pass.** `derived_rbfirst.ON` is empty; with it empty the hook returns the same objects. `tests.test_derived_rbfirst` and `tests.test_rbfirst`: 27 tests OK, and OK with numpy hidden. SHIFT 1.5888 equals the json's 2027 value; the bar is pinned to `spikes.KEY_SHARE["RB"]` (0.40). Three mutations by the reviewer each failed a test and were restored (`git diff` empty): bar 0.30 (2 failures), top-1 condition dropped (2), the "played the previous game" condition dropped (1). Gate `--no-numpy` with both suites added: 160 modules, 3,963 tests OK, 89 skipped (log `/tmp/claude-0/s/411218860976/scratchpad/rbfirst_review/gate.log`). No change since b6afa594 to `data/`, `scripts/blend_model.py`, `scripts/blend_live.py`, `scripts/spikes.py`, `index.html`, `BACKLOG.md`, `CLAUDE.md` or `.github/`. The hook moves this week's RB number and its pre-kickoff copy only; a Questionable or hurt-pending teammate is not counted as out (Doubtful is, by the one status rule).

### Non-blocking findings

- **The live rule has not been scored** (true at this review; round 2 has since scored it, section 'Round 2: the live rule': no measurable gain). The wired rule is a third definition of the event (the pack's and the matrix's agree on 58 of 97 rows, and the gain sits mostly on those 58: +0.165 against +0.030 a row). Everything above measures the pack's definition. Re-score the registered recipe on the live rule's rows before any switch-on; the report already says this.
- **Multiple looks, not said in the body above.** The lead (net +2.52, z 2.98) was one of six RB seat-by-game cells of a diagnostic in `research_mate_gap.md`, picked after the fact. This test is the honest follow-up and it lands at z about 1, so the z 2.98 should not be quoted as the evidence for the shift.
- **"6 of 6 seasons won or tied" reads stronger than it is.** Four seasons are positive, 2021 is unchanged by construction (d 0, a tie) and 2023 is negative within one SE (a tie by the rule). The sound path does not read the count.
- **Size.** About 14 rows a season move, 0.03% of the RB miss, expected realised 0.005%. On the 72 moved rows the gain is about +0.15 a row. The mean miss on T is still +2.77 after the shift; the mean on the card is untouched.
- **The baseline number.** The served frame is walk-forward, but at today's constants (`cuts.served`); the same number is on both sides of every comparison.
- **Hand-written sections.** "Wired, switch OFF" and this review are not produced by `report.py`; a re-run would drop both.
- **`OFFLINE_TESTS`.** `tests.test_derived_rbfirst` and `tests.test_rbfirst` are not yet in `board.yml` (left to the chief of staff).

