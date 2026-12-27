# Deriving OUT_NOW_P (0.5) and SURE_OUT (0.005)

27 Dec 2026. Nothing live changed and no switch was added: the chief of staff kept 0.5 and dropped the off switch built in section 8 (27 Dec), since the registered test found no gain (KISS). Registered before any score: `reports/registry/out_now_20261227.jsonl` (commit 0302ad3c). All tables: `reports/research_out_now.json`. Code: `scripts/research_out_now.py` (`frame`, `rows`, `teams`, `walk`, `check`, `report`, `sure`).

**What the cut does.** Rule 3 counts a teammate as out this week when his role chance is under `status.OUT_NOW_P`. Today that is 0.5. The test rebuilt every week 2020-26 at each cut from 0.1 to 0.9, refitted our own model (Base) on those rows, and scored the players whose team had a 10%+ teammate with a role chance between 0.1 and 0.9 (the frame: 7,591 player-weeks on 1,004 team-weeks).

**Answer in short.**
- The registered test (each season scored at the cut the seasons before it pick) did not beat 0.5: the miss grew by 0.0010 points a player-week (-0.02% of the error, z -0.88). Pick-right on close pairs moved -0.013 points of a percent (SE 0.021).
- The cut all six seasons pick together is 0.8 (lowest miss, +0.0032 points, z 0.99, in sample). The bootstrap interval is 0.4 to 0.9; 0.5 is inside it and on the plateau.
- `protocol.verdict` gives "adopt" on the sound path (pooled and targeted z both above -1, no season below -2). **Decision: owner's call; recommended: keep 0.5. protocol.verdict passes the sound path (not harmful beyond noise), but the walk-forward pick gained nothing out of sample and the stated reason does not hold at 0.8 (the teammates it newly reads as out played 82% of the time). Wired behind an OFF switch (section 8); re-run after 2027.**
- SURE_OUT cannot be derived: no chance of being back is ever served between 0 and 0.109, so every value in that range selects the same records (task 1).

## 1. Miss size (MAE against fantasy points scored), frame rows, RB/WR/TE pooled

Registered primary `nested_wf`. Gain + = the pick misses by less than today's 0.5. SE clustered by team-game. 2026 is one season among the six (11 graded weeks).

| Season | Rows | Cut it is scored at | MAE at 0.5 | MAE at the pick | Gain | SE | z |
|---|---|---|---|---|---|---|---|
| 2021 | 1,768 | 0.5 | 4.3428 | 4.3428 | +0.0000 | 0.0000 | 0.0 |
| 2022 | 1,697 | 0.5 | 4.1696 | 4.1696 | +0.0000 | 0.0000 | 0.0 |
| 2023 | 1,467 | 0.5 | 4.0829 | 4.0829 | +0.0000 | 0.0000 | 0.0 |
| 2024 | 992 | 0.5 | 4.2706 | 4.2706 | +0.0000 | 0.0000 | 0.0 |
| 2025 | 977 | 0.7 | 4.3785 | 4.3829 | -0.0043 | 0.0060 | -0.71 |
| 2026 | 690 | 0.4 | 4.5803 | 4.5818 | -0.0015 | 0.0027 | -0.57 |
| **Pooled (seasons equal)** | 7,591 | | 4.3041 | 4.3051 | -0.0010 | 0.0011 | -0.88 |

The pick moved off 0.5 only for 2025 (0.7) and 2026 (0.4); both lost a little. 2021-24 are scored at 0.5 and are exactly 0. The control (0.5 against itself) is exactly 0 on every row, and the walk equals `own_model_eval.walk` on the first scored season.

By position (same pick): RB +0.0029 (z 1.06, n 2,203); WR -0.0038 (z -2.58, n 3,665); TE +0.0004 (z 0.17, n 1,723).

## 2. Pick-right on close pairs (numbers within 3.0), frame rows

Registered diagnostic `pick_right`: `pairwise.hit_rate`, pairs within a season, week and position. 50% is a coin.

| Season | Close pairs (0.5) | Right at 0.5 | Close pairs (pick) | Right at the pick | All pairs right at 0.5 | at the pick |
|---|---|---|---|---|---|---|
| 2021 | 14,476 | 58.59% | 14,476 | 58.59% | 71.48% | 71.48% |
| 2022 | 12,918 | 59.63% | 12,918 | 59.63% | 73.56% | 73.56% |
| 2023 | 9,761 | 59.06% | 9,761 | 59.06% | 73.65% | 73.65% |
| 2024 | 4,796 | 58.74% | 4,796 | 58.74% | 73.01% | 73.01% |
| 2025 | 4,647 | 58.21% | 4,617 | 58.18% | 71.60% | 71.57% |
| 2026 | 3,273 | 56.95% | 3,274 | 56.80% | 69.48% | 69.47% |
| **Pooled** | 49,871 | 58.82% | 49,842 | 58.81% | 72.48% | 72.48% |

Difference on close pairs, pick minus today: -0.013 points of a percent (SE 0.021, weeks resampled, 91 weeks). No difference.

Each cut held for all seasons, close pairs right: 0.05 58.87%, 0.1 58.84%, 0.2 58.83%, 0.3 58.80%, 0.4 58.82%, 0.5 58.82%, 0.6 58.80%, 0.7 58.74%, 0.8 58.89%, 0.9 58.94%, 0.95 58.98%. The whole range is within a tenth of a point of a percent.

## 3. The rows the cut targets

Registered subset: frame rows on team-weeks where the out set at the season's cut differs from the out set at 0.5. 810 rows (2025 and 2026 only): gain -0.0056, SE 0.0075, z -0.75.

Teammate sat against teammate played (`sat_vs_played`; uses the outcome, so never adoptable). Rows where the teammate whose reading flipped then sat, played, a mix of both, or was a smaller-role teammate only:

| Cut | Teammate sat: rows, gain, z | Teammate played: rows, gain, z | Mixed | Smaller-role teammate only |
|---|---|---|---|---|
| nested pick | 198, -0.0026, z -0.19 | 456, -0.0069, z -0.63 | 20, -0.0318, z - | 136, -0.0013, z -0.3 |
| 0.1 | 603, -0.0267, z -2.33 | 624, +0.0009, z 0.08 | 43, -0.1371, z -2.15 | 1,246, -0.0022, z -0.69 |
| 0.2 | 603, -0.0284, z -2.48 | 624, -0.0020, z -0.18 | 43, -0.1406, z -2.15 | 692, -0.0014, z -0.34 |
| 0.3 | 567, -0.0331, z -2.98 | 624, -0.0034, z -0.3 | 43, -0.1417, z -2.2 | 372, -0.0038, z -1.01 |
| 0.4 | 210, -0.0200, z -1.04 | 210, +0.0119, z 0.59 | 5, -0.1212, z - | 123, +0.0021, z 0.36 |
| 0.6 | 74, +0.0066, z 0.19 | 323, -0.0101, z -0.7 | 16, +0.1200, z - | 82, -0.0010, z -0.18 |
| 0.7 | 673, +0.0240, z 2.5 | 2,464, -0.0008, z -0.12 | 113, -0.0589, z -0.95 | 448, -0.0010, z -0.11 |
| 0.8 | 984, +0.0220, z 2.71 | 4,653, -0.0018, z -0.41 | 339, -0.0065, z -0.26 | 607, -0.0014, z -0.18 |
| 0.9 | 981, +0.0202, z 2.66 | 5,312, -0.0046, z -1.11 | 408, -0.0028, z -0.14 | 331, +0.0074, z 0.98 |

(Gain and z here are over all the rows of the cell, not season-weighted.) Reading a 0.5-0.9 teammate as out helps when he does sit (about +0.02 points, z 2.5 to 2.7 at 0.7 to 0.9) and costs a little when he plays, and he plays far more often (next table), so the two nearly cancel. The other way round, reading a 0.1-0.5 teammate as playing (cuts 0.1 to 0.3) loses when he sits (z -2.3 to -3.0) and gains nothing when he plays. A wrong "out" costs less than a wrong "plays"; that is the pull towards a higher cut, and it is not yet big enough to measure out of sample.

How often a frame teammate played, by role chance (`role_chance_calibration`, no MAE):

| Role chance | Teammates | Played | Share | 95% interval |
|---|---|---|---|---|
| 0.2-0.3 | 4 | 0 | 0.0% | 0.0% to 49.0% |
| 0.3-0.4 | 117 | 62 | 53.0% | 44.0% to 61.8% |
| 0.4-0.5 | 62 | 32 | 51.6% | 39.4% to 63.6% |
| 0.5-0.6 | 78 | 67 | 85.9% | 76.5% to 91.9% |
| 0.6-0.7 | 452 | 362 | 80.1% | 76.2% to 83.5% |
| 0.7-0.8 | 467 | 392 | 83.9% | 80.3% to 87.0% |
| 0.8-0.9 | 151 | 141 | 93.4% | 88.2% to 96.4% |

A teammate sits as often as he plays in the bins 0.3-0.4, 0.4-0.5 (the interval holds 50%); from 0.5 up he plays about 80% to 93% of the time; no bin from 0.1 to 0.2 exists and 0.2-0.3 has 4 teammates. So the fact "more likely to sit than play" is true only under about 0.3 to 0.5. At 0.8 the 997 teammates newly read as out played 82.3% of the time: the registered reason does not hold there.

## 4. Verdict

| Constant | Today | Derived | Pooled gain | z | Seasons below -2 | Path | Decision |
|---|---|---|---|---|---|---|---|
| `status.OUT_NOW_P` | 0.5 | 0.8 (the cut 2021-26 pick; interval 0.4-0.9) | -0.0010 (-0.02%), registered primary; +0.0032 held at 0.8, in sample | -0.88 (primary); 0.99 (held at 0.8) | none | sound ("adopt") | owner's call; recommended: keep 0.5. protocol.verdict passes the sound path (not harmful beyond noise), but the walk-forward pick gained nothing out of sample and the stated reason does not hold at 0.8 (the teammates it newly reads as out played 82% of the time). wired behind an OFF switch, `derived_out_now` (section 8); re-run after 2027 |
| `coming.SURE_OUT` | 0.005 | none: not derivable (every value in [0, 0.11) selects the same 2,208 records) | no MAE (fact check) | - | - | - | keep 0.005; it only tests "is the served chance zero". Those records played 19.75% of the time (18.14% to 21.46%), which is the later-weeks-0 rule for the reserve list, not this cut: for the owner to weigh |

`protocol.verdict` on the primary: adopt True, path sound, wins or ties 6 of 6, season check "none" (rule season-guard-r3-2026-12-25). 2-SE path fails: pooled gain not above 2 SE (z -0.88); pooled gain under 0.5% of the error (-0.02%). Small-win path fails: pooled gain not above 2 SE (z -0.88). Sound path: pooled z -0.88 and targeted z -0.75, both at or above -1, no season clearly worse. No season is below -2, so there is no season-guard entry to propose.

Why the recommendation is to keep 0.5 although the sound path passes: the sound path says "real, measured and not harmful". Here the walk-forward pick measured a small loss, the gain at the derived cut is in sample and under 1 SE, 0.5 sits inside the interval, and the stated reason is false at 0.8. It is wired behind a switch that is off (section 8); switching it on is the owner's.

## 5. The three readings (derivation protocol, section 1)

- **Nested walk-forward pick:** 2022-24 read 0.5, 2025 reads 0.7, 2026 reads 0.4; the cut 2021-26 pick for 2027 is **0.8**.
- **Pooled optimum:** 0.8 (the same number by construction). Team-game bootstrap (2,000 resamples within season, seasons equal): 95% interval 0.4 to 0.9. Share of resamples picking each cut: 0.1 0.9%, 0.2 0.1%, 0.3 0.0%, 0.4 5.9%, 0.5 4.4%, 0.6 1.5%, 0.7 30.2%, 0.8 51.5%, 0.9 5.4%.
- **Plateau centre:** cuts within 1 SE of the best: 0.4, 0.5, 0.7, 0.8; centre 0.6. Today's 0.5 is on the plateau.
- No edge was picked, so the registered grid stood; 0.05 and 0.95 were walked anyway and are shown below for the shape only. Half steps around the optimum were not registered and not run (the chance is lumpy: a few report cells a season, so 0.75 or 0.85 would be the same rows as a neighbour in most weeks).

## 6. Every variant

### fixed_c: each cut held for all seasons (same-cut refit), frame rows

| Cut | Frame MAE | Gain vs 0.5 | z | z 2021 | z 2022 | z 2023 | z 2024 | z 2025 | z 2026 | Targeted rows | Targeted gain | Targeted z |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.05 (shape only) | 4.3050 | -0.0008 | -0.44 | -1.22 | -1.12 | -1.34 | 1.08 | 1.3 | -0.35 | 4,008 | -0.0063 | -1.84 |
| 0.1 | 4.3058 | -0.0016 | -1.01 | -1.57 | -0.82 | -1.79 | 0.77 | 0.53 | -0.12 | 2,516 | -0.0096 | -2.14 |
| 0.2 | 4.3061 | -0.0019 | -1.24 | -1.57 | -1.32 | -1.89 | 0.63 | 0.46 | 0.01 | 1,962 | -0.0129 | -2.31 |
| 0.3 | 4.3066 | -0.0024 | -1.63 | -2.18 | -1.6 | -1.79 | 0.69 | 0.27 | -0.31 | 1,606 | -0.0177 | -2.76 |
| 0.4 | 4.3042 | -0.0000 | -0.02 | 0.0 | 0.0 | 0.0 | 0.36 | -0.03 | -0.57 | 548 | -0.0037 | -0.34 |
| 0.5 | 4.3041 | +0.0000 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 | - | - |
| 0.6 | 4.3043 | -0.0002 | -0.36 | -0.77 | 1.28 | -0.29 | -0.13 | 0.02 | 0.8 | 495 | -0.0019 | -0.18 |
| 0.7 | 4.3014 | +0.0027 | 0.96 | -1.04 | -0.28 | -0.05 | 1.26 | -0.71 | 1.9 | 3,698 | +0.0019 | 0.38 |
| 0.8 | 4.3009 | +0.0032 | 0.99 | -1.04 | -0.23 | -0.1 | 1.0 | -0.25 | 2.53 | 6,583 | +0.0016 | 0.43 |
| 0.9 | 4.3023 | +0.0019 | 0.56 | -0.95 | -1.03 | -0.02 | 0.82 | -0.32 | 2.42 | 7,032 | -0.0004 | -0.13 |
| 0.95 (shape only) | 4.3033 | +0.0008 | 0.22 | -1.03 | -0.89 | -0.75 | 1.25 | 0.08 | 1.33 | 7,448 | -0.0011 | -0.28 |

Cuts under 0.5 (fewer teammates out) lose on the rows they change (targeted z -2.1 to -2.8 at 0.1 to 0.3): reading a 0.3-0.5 teammate as playing is worse. Cuts above 0.5 are flat to slightly better on the frame, led by 2024 and 2026; 2021 is against them. No single season is below -2 at 0.7 to 0.9.

Cells at 0.8 against 0.5 (derivation protocol section 2; a cell under 300 rows would be thin, none is):

| Cell | Rows | Gain | z | The cell's own best cut | Its gain over 0.8 | z of that |
|---|---|---|---|---|---|---|
| RB | 2,203 | +0.0113 | 1.69 | 0.8 | +0.0000 | 0.0 |
| WR | 3,665 | -0.0004 | -0.09 | 0.7 | +0.0032 | 1.04 |
| TE | 1,723 | +0.0005 | 0.11 | 0.6 | +0.0002 | 0.03 |
| W1-6 | 2,302 | +0.0071 | 1.13 | 0.9 | +0.0001 | 0.05 |
| W7-12 | 2,730 | +0.0016 | 0.31 | 0.1 | +0.0014 | 0.26 |
| W13-17 | 2,559 | -0.0018 | -0.31 | 0.7 | +0.0058 | 1.52 |
| top24 | 1,809 | +0.0147 | 2.42 | 0.8 | +0.0000 | 0.0 |
| rest | 5,782 | -0.0005 | -0.14 | 0.5 | +0.0005 | 0.14 |

No cell's best cut beats the pooled one by 2 SE, so no position, week band or starter group gets its own value. Under the nested pick the cells were: RB +0.0029 (z 1.06); WR -0.0038 (z -2.58); TE +0.0004 (z 0.17); W1-6 -0.0012 (z -0.49); W7-12 -0.0028 (z -1.7); W13-17 +0.0017 (z 0.93); top24 +0.0017 (z 0.84); rest -0.0018 (z -1.31). WR is the one cell clearly worse under the nested pick. Held at 0.8, the top 24 is the one cell above 2 SE (in sample, one of eight cells looked at).

### predict_only
The nested pick with the model fitted on today's rows and only the predicted rows rebuilt: pooled gain -0.0008 (z -0.72), targeted -0.0048 (z -0.66). Same as the refit: the result does not come from the fit.

### not_mixed
Frame rows without the team-weeks whose flipped teammate the live board already mixes (a key teammate in doubt): 341 rows removed; pooled gain -0.0007 (z -0.72, n 7,250); targeted -0.0041 (z -0.54, n 469). Held at 0.8: +0.0032 (z 1.04), targeted +0.0028 (z 0.76).

### all_changed_rows
Every graded RB/WR/TE row whose inputs differ between the nested pick and 0.5, frame or not: 718 rows (548 in the frame, 170 outside), gain -0.0009 (z -0.1). Held at 0.8: 6,210 rows (1,181 outside the frame), gain +0.0012 (z 0.29).

### Not registered, shown for context: every graded RB/WR/TE row
On all 23,341 graded rows (the refit moves every row a little), each cut against 0.5: 0.1 -0.0011 (z -1.6), 0.2 -0.0011 (z -1.77), 0.3 -0.0009 (z -1.57), 0.4 +0.0000 (z 0.06), 0.6 -0.0002 (z -0.68), 0.7 +0.0002 (z 0.16), 0.8 +0.0000 (z 0.0), 0.9 -0.0005 (z -0.39). At 0.8 the frame's small gain is gone over the whole board.

### Event subsets and player-seasons (primary, frame rows)
Events: qb_change -0.0025 (z -1.25, n 695); teammate_out -0.0007 (z -0.53, n 2750); returner +0.0006 (z 0.31, n 979); new_team -0.0013 (z -0.59, n 393). Player-season view, late-season gain: over +0.001 (z 1.0); under -0.001 (z -1.0).

### SURE_OUT (task 1, idea `sure_out`)
`played_share_le_1pct` (primary): 24,144 records; the lowest chance of being back a curve serves is 0.109 (QB 0.226), so every grid value from 0 to 0.10 selects the same 2,208 rule zeros (reserve list, no game missed), of whom 436 played (19.75%). Derived: none. By game after the placement they played: game 1 0/376, game 2 0/346, game 3 14/314, game 4 64/280, game 5 88/262, game 6 91/234, game 7 92/209, game 8 87/187.
`this_week_chance` (diagnostic): the largest grid value with a played share of 1% or less is 0.03; <= 0: 4/1,468, <= 0.001: 4/1,474, <= 0.002: 4/1,486, <= 0.005: 4/1,536, <= 0.01: 4/1,561, <= 0.02: 5/1,578, <= 0.03: 5/1,619, <= 0.05: 25/1,755, <= 0.1: 144/2,918.

## 7. Notes

- **The cut is read on the role chance, not the recalibrated own chance.** Rule 3 compares `PlayProbability.p_roles` (the pooled report cell, min with the off-report chance of being back; the hurt family's chance for a hurt-pending teammate, live only). The recalibrated chance (owner, 23 Dec: "Review, then on (Recommended)") prices a player's own row only (`.claude/rules/injuries.md`). So this result says nothing about IN_DOUBT_P, SLIGHT_MISS or SUB_SOUND_P, which stay as they are (owner, 23 Dec: "Recalibrate the chance first (Recommended)").
- **Base only.** A changed cut changes Base rows the Blend reads (rule 3's fields, vacated usage, own_model's shares). It was measured on Base (own_model) only. A Blend rebuild (FIELDS_VERSION bump, `blend-train`) is a separate owner decision; `blend_model.MATE_OUT_POS` was not touched (owner, 18 Dec: "Fold into red-zone job (Recommended)").
- **Season rule used:** owner, 24 Dec 2026: "Equal season, veto only if clearly worse (Recommended)"; 25 Dec 2026: "Adopt as written (Recommended)" and "Keep seasons equal (Recommended)". 2026 counted as one season; no season was below -2. No owner decision conflicted with the brief.
- **Where this differs from the registration, and why.** (1) Test rows at every cut are the control's graded rows, so every cut is scored on identical rows (a cut can move a row's level across the grading floor). (2) The targeted subset reads every teammate's role chance (saved per team by `teams`), not only the 10%+ frame teammates, as the registration words it. (3) `sat_vs_played` classes a team-week by its flipped 10%+ teammates; where only a smaller-role teammate flipped it is "smaller-role teammate only". (4) `not_mixed` reads the teammate's own served chance from his row at 0.5. (5) The 0.05 and 0.95 walks were run but, with no edge pick, are outside the grid the picks used. (6) The all-rows view and the cells' own best cut are additions, not registered. (7) Replays have no hurt-pending teammates (live only).
- **Run times.** 11 walks (Base, rolling origin 2021-26, RB/WR/TE median fits), 50 to 57 seconds each, three at a time; the team chances rebuild a few minutes; the check 12 seconds. Task 1's row builds: 0.3 CPU hours.
- **Registry.** Every registered variant of both ideas has a result line (`protocol.registry_table` shows none "not run"). `nested_wf` has two result lines: the check was run twice, the second adding the reason check and the decision wording; every number is the same. Task 1's helper wrote a new line on every run (it never saw the earlier result); that is fixed, and the exact repeats of the other seven variants from the second run were dropped before any commit.

## 8. Wiring (task 3)

- **Switch:** `scripts/derived_out_now.py`, `ON = frozenset()`: **OFF**. `VALUES = {"OUT_NOW_P": 0.8}`. Wired because `protocol.verdict` on the registered primary says adopt (sound path) and the derived cut is not 0.5; the recommendation above (keep 0.5) stands, and the switch is the owner's.
- **Readers:** `status.out_now_p()` returns `status.OUT_NOW_P` (still 0.5, so tests that patch it keep working) unless the switch names `OUT_NOW_P`; then 0.8, and patching the constant no longer moves the cut. Every reader asks the accessor: `status.likely_out` (and so `status.out_now`), `matrix.rows_out_now`, `own_model.add_fields` (its four reads, now one `out_p`). Research scripts are untouched (they patch the constant, which the accessor reads while off).
- **`coming.SURE_OUT` is not wired:** not derivable (section 4), so no derived value, no accessor; `coming.week_absence` and `week_value.number` read 0.005 as before.
- **Off is byte-identical:** synthetic team-weeks through `status.likely_out` / `out_now`, `matrix.rows_out_now`, `own_model.add_fields` and `coming.week_absence` give the JSON recorded before the edit (`tests.test_derived_out_now.SwitchOff`); the full `add_fields` output of the fixture and `likely_out` on a 0-1 grid hash the same before and after; a fresh `matrix.week_rows` build of 2023 Week 9 equals the saved control (464 rows). Switched on, the same week equals task 1's rows at 0.8 (82 rows differ from the control).
- **What switching on would change:** rule 3's out set for teammates with a role chance in [0.5, 0.8): Base rows (own_model's conditional shares, leads, `om_mate_out`, vacated usage) and so the board's RB/WR/TE numbers. That needs a `FIELDS_VERSION` bump and a `blend-train` rebuild, both the owner's. No season was below z -2, so no season-guard entry is proposed.
- **Tests:** `tests/test_derived_out_now.py` (in `OFFLINE_TESTS`): `SwitchOff` (accessors 0.5 / 0.005; byte-identical to the recorded expected; SURE_OUT not wired), `SwitchOn` (the cut moves to 0.8, teammates at 0.5, 0.6 and 0.79 change side, mates' `om_cond_n`, `om_mate_out`, `om_lead` follow, nothing outside the two cuts moves; on ignores the patched constant, off reads it), `EveryReaderAsks` (each reader calls `out_now_p()` and never the bare constant; no other function in status.py and no pipeline file reads it). Five mutations (a reader back on the bare constant in status, matrix or own_model; `value` always today's; the accessor skipping the switch) each fail the file.

## 9. Review (project manager, after the fresh checker)

- **Checker's re-run:** the registered scorer was run from scratch into an empty directory; every number in `reports/research_out_now.json` reproduced (only run timings differ). Gate with numpy hidden: 4,456 tests OK.
- **Checker's one gap, closed:** the row caches were keyed on source files that do not include `derived_out_now.py`, so flipping the switch without a `FIELDS_VERSION` bump would have reused rows built at 0.5 (`own_model_eval.augmented_rows`, `features_store._src_hash`). Fix: `derived_out_now.cache_tag()` ("" while off, `|OUT_NOW_P=0.8` when on) joins both keys. Off, both keys are exactly today's, so no cache is rebuilt; on, rows are rebuilt. Tests: `tests.test_derived_out_now.RowCachesFollowTheSwitch` (4 tests). Research tooling only; nothing live reads these caches.
- **Sections 8 and 9 are written by hand:** `research_out_now.py report` rewrites sections 1-7 and would drop them; re-add them after a re-run.
- **Steps run on Opus because Fable was limited:** none.
- **Switches as they stand:** `derived_out_now.ON = frozenset()` (off; new file, brief: "wire it behind a switch that is OFF"); `status.OUT_NOW_P` 0.5 and `coming.SURE_OUT` 0.005, both as on main; `own_model.FIELDS_VERSION`, `data/blend_switch.json`, `data/own_switch.json` and `blend_model.MATE_OUT_POS` untouched.


## Chief of staff's decision (27 Dec 2026)

`OUT_NOW_P` stays 0.5 (MEASURED, stands): the registered walk-forward pick lost slightly (z -0.88), pick-right didn't move, 0.8 is an in-sample pick and its newly-out teammates played 82% of the time. The off switch in section 8 (`scripts/derived_out_now.py` and its wiring) was removed before the PR, so no live code changes; the branch history keeps it (commit e3a4fb8b) if a 2027 re-test wants it. `SURE_OUT` 0.005 is MOOT: no chance between 0 and 0.109 is ever served, so any value there selects the same records.
