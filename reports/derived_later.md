# Derived later-week, range and clock constants (job 7 of 9)

**Update, 29 Dec 2026: switched ON** (owner: "Switch on anyway"): all six delivery values served, `delivery.TABLE` refitted to 15 horizons, 2022 season guard; see "Switched on (29 Dec 2026)". The text below is the job's report as written, when it was wired off.

**Result:** of nine registered ideas, one passed: the delivery settings (adopt with a 2022 guard, weekly miss size +0.63%, z 5.97), wired OFF in `scripts/derived_later.py` and not recommended for a switch-on, because the same values make the rest-of-season sum worse (−2.69%, z −5.64); every other constant keeps today's value (failed, not adoptable yet, derived equal, or not run).

- Registry: `reports/registry/derive_later_clocks_20261229.jsonl` (committed c10b31e3 before any score). Season rule `season-guard-r3-2026-12-25`. **0 seeds**: no arm refits trees or boosted models.
- The control (today's value against itself) scores exactly 0 (gain 0.0, z 0.0) in every season, every idea.
- Results: `reports/derived_later_t1.json` (later weeks), `reports/derived_later_t2.json` (clocks, ranges, odds). Code: `scripts/research_derived_later.py`, `scripts/research_derived_clocks.py`.
- Nothing live changed. `ON = False`. No `data/*params.json`, `delivery.TABLE`, switch file, `own_model.py` or `blend_*.py` was edited.
- Seasons are equal; 2026 is one season among 2021–26. Season 2021 scores 0 for every nested arm by construction (it has no earlier season to pick from, so it plays today's value).

## The switch: `scripts/derived_later.py` (ON since 29 Dec 2026)

| Name | Today (off) | Derived (nested pick for 2027) | ON | Reaches |
|---|---|---|---|---|
| `delivery.PRIOR` | 3000 | 100000 | SERVED | research cells only |
| `delivery.STARTER_SNAP` | RB 0.50, WR 0.65, TE 0.60 | RB 0.35, WR 0.85, TE 0.45 | SERVED | research cells only |
| `delivery.RETURN_GAMES` | 3 | 16 | SERVED | research cells only |
| `delivery.MIN_LEVEL` | 3.0 | 12.0 | SERVED | the served pooled factor (objective conflict) |
| `delivery.MIN_P_PLAY` | 0.5 | 0.0 | SERVED | the served pooled factor (objective conflict) |
| `delivery.HORIZONS` (flatten) | 1–5 | 1–15 | SERVED | the served pooled factor (objective conflict); table refitted to 15 horizons |

- **ON, all six served, none held** (owner, 29 Dec 2026, option card: "Switch on anyway", chosen over "keep off, re-test (Recommended)"; `reports/owner_decisions.jsonl`). The verdict below is reported, not a gate. Details: "Switched on (29 Dec 2026)" below.
- Readers: one line each at the top of `scripts/delivery.py`, nowhere else. Off, `get()` hands back the very literal passed, so every number is as before (`tests/test_derived_later.py`, in `OFFLINE_TESTS`). A name with no derived value keeps today's.
- `PRIOR`, `STARTER_SNAP`, `RETURN_GAMES` move nothing a page shows: `delivery.delivery()` serves `TABLE["pooled"]` only; they shape the position and state cells (`delivery.cell`, research) and `delivery.starter()`.
- `MIN_LEVEL`, `MIN_P_PLAY`, `HORIZONS` reach the served pooled factor, through the refitted `delivery.TABLE`.
- No name is a Base or Blend input: no `FIELDS_VERSION` bump, no `data/training` repack, no `blend-train` rebuild.

## Later weeks

### Delivery settings (idea `later_delivery`, primary `joint_nested_delivered`)

The frame: 167,439 later player-weeks, 23,347 origin rows, 56,156 starter weeks (2021–26). Objective registered: miss size (MAE) of each later week's delivered value against points scored, zeros included. Targeted rows: starters.

| Constant | Today | Derived (nested pick) | Pooled optimum (interval) | Plateau centre | Grid | Cells split |
|---|---|---|---|---|---|---|
| PRIOR | 3000 | 100000 | 100000 (30000–1e9) | 100000 | 0–1e9, 11 points | every position (QB, RB, WR, TE, K, DEF) |
| STARTER_SNAP RB | 0.50 | 0.35 | 0.35 (0.30–0.40) | 0.35 | 0.20–1.00, step 0.05 | starters vs rest |
| STARTER_SNAP WR | 0.65 | 0.85 | 0.85 (0.85–0.85) | 0.85 | 0.30–1.00 | origin weeks 13–17, starters |
| STARTER_SNAP TE | 0.60 | 0.45 | 0.45 (0.45–0.50) | 0.475 | 0.30–1.00 | none |
| RETURN_GAMES | 3 | 16 | 16 (10–16) | 14 | 0–16, 11 points | TE, origin weeks 1–6 |
| MIN_LEVEL | 3.0 | 12.0 | 12.0 (12–12) | 12.0 | 0–20, 12 points | WR, next week |
| MIN_P_PLAY | 0.5 | 0.0 | 0.0 (0–0) | 0.0 | 0–0.95, 9 points | none |
| Flatten horizon | 5 | 15 | 15 (13–15) | 14 | 1–15 | WR, TE, DEF |

"Cells split" lists the cells whose own optimum differed from the pooled one by more than 2 SE with 300+ player-weeks; the proposal keeps one pooled value per constant (the registered rule), so the split cells are named here for the record. PRIOR's interval runs to the grid's top (1e9 = the parent only); the curve falls past 100000, so it is not an edge answer.

**Evidence, joint nested arm** (each season at the picks from the seasons before it):

| Measure | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Weekly miss size (MAE 6.068 → 6.030) | **+0.63%, z 5.97** | 0 | −0.82%, z −2.24 | +0.77%, z 2.64 | +0.88%, z 3.53 | +1.72%, z 7.00 | +1.24%, z 4.74 |
| Starters (MAE 7.301 → 7.247) | +0.74%, z 4.27 | 0 | −0.66%, z −1.17 | +0.50%, z 1.07 | +1.14%, z 2.68 | +2.39%, z 5.99 | +1.04%, z 2.13 |
| Close-pair pick-right (54.62% → 54.87%) | **+0.25 points, z 7.39** | 0 | +0.09 | +0.42 | +0.33 | +0.36 | +0.29 |
| Rest-of-season sum (MAE 24.48 → 25.14) | **−2.69%, z −5.64** | 0 | −6.70%, z −4.16 | −5.44%, z −4.93 | −2.26%, z −1.76 | −1.16%, z −0.93 | −0.17%, z −0.19 |
| ROS sum, starters | −1.59%, z −2.17 | 0 | −4.32%, z −1.76 | −6.88%, z −4.13 | −0.05% | +1.07% | +0.21% |

- Scored / delivered moves from 0.999 (today) to 1.087 (arm): the arm's factor sits about 9% under what players score in the sums.
- `protocol.verdict`: **adopt with guard**, 2-SE path, 5 of 6 seasons won or tied, one season clearly worse (2022, z −2.24). Expected realised gain +0.44% (× 0.69).
- **Pick-right, read with care (PM review, fresh check).** The +0.25 points is each arm's hit rate on *its own* close pairs (`research_derived_later.pick_right` defines "close" from the arm's numbers): 2,124,639 close pairs under today's numbers, 2,234,670 under the arm's, because the smaller factors pull numbers together. It is not a comparison on identical pairs. On all 4,557,609 pairs the hit rate falls slightly, 62.380% → 62.348% (−0.03 points). So pick-right does not support the arm: the honest reading is "no gain shown". The same definition applies to the QB-clip and neutral-game close-pair figures below (both already negative, neither adopted). A like-for-like count (close under today's numbers, both arms) is not registered and was not run.
- **Objective conflict.** The registered measure (weekly MAE with zeros) rewards a factor under the mean, because missed weeks are zeros. But the factor is a factor on the mean, and sums read it: value, drop cost, bids, trades. On the sum the same arm is worse beyond noise in two seasons (2022, 2023).

**Diagnostics** (registered before their own scores, never adoptable):

| Variant | Weekly MAE | ROS sum | Pick-right | Note |
|---|---|---|---|---|
| `served_pooled_factor` (only MIN_LEVEL, MIN_P_PLAY, flatten on the served number, picks on weekly MAE) | +0.71%, z 6.68; seasons 0 / +0.81 / +0.77 / +0.38 / +1.48 / +0.85% | −2.02%, z −3.85; 2023 z −3.35, 2024 z −2.31 | +0.38 points, z 13.3 | picks 12 / 0 / 15 |
| `served_ros_sum_objective` (same three, picks on the ROS sum) | +0.35%, z 5.45 (2025 z −4.97) | −1.03%, z −2.92; 2023 z −2.87 | +0.19 points, z 7.2 | picks MIN_LEVEL 5 (interval 1–8, plateau 4), MIN_P_PLAY 0 (0–0.95), flatten 10 (3–12, plateau 5.5); verdict not adopted. Today's 3 / 0.5 / 5 sit inside the sum's plateau |
| `today_table_as_served` (look-ahead check of the live table) | +1.10%, z 14.7 | −0.23%, z −0.7 | | the live TABLE was fitted on every season |
| `each_setting_alone` | recorded in `derived_later_t1.json` | | | |

`served_ros_sum_objective` was registered after the primary's unrecorded dry run had shown the sum worse; its spec says so.

**Verdict:** ADOPT-OFF wired (`delivery.*` in DERIVED). PRIOR, STARTER_SNAP, RETURN_GAMES SERVED (research cells); MIN_LEVEL, MIN_P_PLAY, flatten HELD. **Not recommended for a switch-on** until the owner settles which measure decides.

**Season-guard entry proposed** (for the owner; `data/season_guard.json` not edited):

```json
{"id": "later_delivery", "label": "Later-week delivery settings", "pos": "all",
 "remembers": {"season": 2022, "z": -2.24},
 "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"},
 "switch": {"kind": "derived_later_value", "remove": ["delivery.PRIOR", "delivery.STARTER_SNAP", "delivery.RETURN_GAMES",
            "delivery.MIN_LEVEL", "delivery.MIN_P_PLAY", "delivery.HORIZONS"]}}
```

### QB clip (idea `later_qb_clip`, primary `nested_clip_mae`)

| Constant | Today | Derived (nested pick) | Pooled optimum (interval) | Plateau centre | Verdict |
|---|---|---|---|---|---|
| `model.QB_WEEK_CLIP` | (0.75, 1.30) | (0.90, 1.45) | (0.90, 1.45); lo 0.30–0.95, hi 1.10–1.45 | (0.60, 2.05) | **FAILED** |

- Frame: 7,593 QB weeks (research_qbros, 2021–26, weeks w0+1..w0+5). Grid 2-D, lo 0.30–1.00, hi 1.00–2.00, extended to 9.0 (616 points), refined at half step.
- Miss size: pooled −0.22%, z −2.06. Seasons: 2021 0 / 2022 −0.81%, z −2.79 / 2023 −0.49%, z −1.13 / 2024 +0.44%, z 2.25 / 2025 −0.47%, z −1.88 / 2026 −0.05%, z −0.25.
- Close-pair pick-right: −0.23 points, z −1.8. Targeted rows (today's clip binds): 8 rows only. Expected realised −0.03%.
- The pooled optimum over today's is only +0.06% (z 0.6): the component ratio rarely leaves today's band (p1–p99 0.80–1.18). No cell split.
- Diagnostic `half_power` (ratio^0.5, no clip): −0.16%, z −1.0.
- Verdict: not adopted. Today's (0.75, 1.30) stays; no entry, no code.

### Neutral game (idea `later_neutral`, primary `walk_forward_league_mean`)

| Constant | Today | Derived (fact, 2027) | Pooled optimum (interval) | Plateau centre | Verdict |
|---|---|---|---|---|---|
| `later_weeks.NEUTRAL_TOTAL` | 44.0 | 45.07 (SE 0.11) | 46 (41–50), fixed-total curve | 45 | **FAILED** on own_model's reader; Blend reader **NOT-RUN** |
| `later_weeks.NEUTRAL_IMPLIED` | 22.0 | 22.54 | half the total | | as above |
| `game_wx` default wind / temperature | 8 mph / 55 F | 8.37 mph / 58.1 F | | | **MEASURED-STANDS** (inside 1 mph / 5 F) |

- Mean closing total by season: 2020 48.07, 2021 46.45, 2022 44.10, 2023 42.95, 2024 44.35, 2025 44.88, 2026 44.88. The fact differs from 44 by 1.07, over the registered 0.5, so it is not a "confirmed fact" of today's value.
- Own_model's reader (139,324 graded weeks): miss size −0.01%, z −0.92. Seasons: 2021 −0.06%, z −1.34 / 2022 −0.04%, z −1.25 / 2023 0.00% / 2024 +0.03%, z 2.15 / 2025 −0.01%, z −1.06 / 2026 +0.02%, z 1.12. Starters (targeted) −0.12%, z −4.18. Close-pair pick-right −0.05 points, z −4.6. Expected realised −0.00%.
- Diagnostic `trailing_one_season`: −0.01%, z −1.6.
- The fixed-total curve is flat (plateau 41–49); the MAE itself does not ask for a different total.
- **NOT-RUN:** the Blend's reader (`fs_live.neutral`), most of the served number. Its point-in-time frame refits boosted trees at 234 origins. It needs a fresh `refits=True` registration with 3 seeds (`protocol.DEFAULT_SEEDS`). A derived total also needs `later_weeks.neutral_row`'s hand-written `total=0.0` to become `NEUTRAL_TOTAL − 44`, and the same in `fs_live.neutral` (a Blend input: `FIELDS_VERSION` bump and `blend-train` rebuild on switch-on).
- Verdict: today's 44 / 22 stays; no entry, no code.

### Future and Coming weeks numbers

| Constant | Today | Derived | Verdict / source |
|---|---|---|---|
| `coming.P_BACK_AVAILABLE` | 0.50 | 0.50 (interval 0.45–0.55) | **MEASURED-STANDS** (earlier job: `reports/availability_cuts.md`, 23 Dec 2026; constants_status row 24). Not re-scored here: the registration scores it only if still NOT-DONE |
| `future.LAST_WEEK` | 17 | | league rule (the Week 17 final) |
| `coming.PLAYOFF_WEEKS` | 15–17 | | league rule (CLAUDE.md League) |
| `future.CLOSE` | 0.9 | 0.905 | earlier job, MEASURED-STANDS (constants_status row 7) |
| `coming.SURE_OUT` | 0.005 | | earlier job, MOOT (`reports/research_out_now.md`) |

## Ranges

### Range settings (idea `range_knobs`, primary `joint_nested_pinball`)

Frame: 34,076 rows (research_ranges prep, 2021–26), 27,944 scored 2022–26 (2021 has no range table of our own: 0 by construction). Objective: pinball loss at 0.10 and 0.90 (and 0.50 for EXPECTED_P), coverage beside it. Settings in force: the 24 Dec spread (QB 0.9, RB 0.975, WR 0.975, TE 1.0, K 0.95, DEF 0.975) and the 0.9-a-season range weights. Targeted: RB and K.

| Constant | Today | Derived (nested pick) | Pooled optimum (interval) | Plateau centre | Grid |
|---|---|---|---|---|---|
| `sim.MIN_BUCKET` | 60 | 20 | 20 (10–20) | 15 | 10–400 |
| `sim.PROJ_FLOOR` | 1.0 | 1.5 | 1.5 (1.5–2.0); QB cell prefers 3.0 | 1.5 | 0.1–4.0 |
| `sim.MIN_SURE_ROWS` | 30 | 30 | 30 (0–200) | 30 | 0–400 |
| `sim.MIN_SURE_SEASONS` | 2 | 1 | 1 (1–3) | 1.5 | 1–5 |
| `sim.SURE_SEASON_ROWS` | 5 | 3 | 3 (1–30) | 5 | 1–30 |
| `sim.EXPECTED_P` | 0.9 | 0.6 | 0.6 (0–0.9) | 0.6 | 0–1.01 |

- Joint nested arm, pinball: pooled −0.09%, z −2.31. Seasons: 2021 0 / 2022 0 / 2023 +0.05%, z 0.54 / 2024 −0.24%, z −2.38 / 2025 −0.26%, z −2.57 / 2026 −0.01%, z −0.07.
- RB and K (targeted): −0.22%, z −3.51.
- Miss size and pick-right: unchanged by construction. The projection check shows max |change in exp_pts| = 0.
- Expected realised −0.01%.
- Pooled optima are look-ahead only (MIN_BUCKET 20: +0.18%, z 6.3; PROJ_FLOOR 1.5: +0.11%, z 3.4).
- `research_ranges.SHRINK_N` 400: read only by the factor-table candidates A–D, not by the adopted candidate E: not live, not derived.
- Verdict: **FAILED** (two seasons clearly worse, 2024 and 2025, block; pooled and targeted worse). Today's settings stay; no entry, no code.

**The range proposal for RB and K.** The full check found 88.3% (RB) and 92.3% (K) inside p10–p90. On this walk-forward frame with the 24 Dec spread and the 0.9 weights, today's settings hold 81.7% (RB) and 80.0% (K) for 2022–26, and 79.5% and 79.8% in 2026; overall 80.6%. The derived settings, applied in every season (look-ahead), give RB 81.7% (width 13.89 vs 13.95) and K 80.0% (12.45 vs 12.43): they do not move coverage. So nothing to propose from these settings: RB and K sit near the 80% the band promises on this frame, and the full check's wider readings are not reproduced here. The ledger reading by params version (`ledger_coverage_by_params_version`) is **NOT-RUN** (its reader lives on `claude/full-check-4wk`); that is the check that would say whether the full check's gap is already closed in served cards.

### Odds settings (idea `odds_knobs`, primary `corr_shrink_nested_brier`)

| Constant | Today | Derived | Verdict |
|---|---|---|---|
| `sim.CORR_SHRINK_N` | 100 | — | **NOT-RUN** (NOT-DONE: lowest priority, not reached) |
| `bid_value.N_SIMS` | 300 | — | **NOT-RUN** (`sim_guards_measured`) |
| `league_sim.SETTLED` | 0.995 | — | **NOT-RUN** |
| `sim.MAX_UNPROJECTED` | 2 | — | **NOT-RUN** |
| `sim.FA_POOL_PER_POS` | 4 | — | **NOT-RUN** |

- Why: `sim_fit.brier` replays this league's matchups for 2025 and 2026 only (`sim_fit.league_weeks`). The registered 2021–26 walk-forward frame of weekly win odds does not exist, and each grid value is a full Monte-Carlo replay. Building that frame is the job that would make these derivable.

## Clocks

**Data limit, both clocks.** nflverse's `date_modified` is a posting time for 2021–24 only. 2025 and 2026 have no column; 2020's stamps sit about 8 hours early. `protocol.verdict` answers "not adopted: no 2026 rows" for both, so the clock values are derived facts, not adoptable yet.

### Practice day (idea `clocks_practice_day`, primary `nested_window_day_named`)

| Constant | Today | Derived (nested pick) | Pooled optimum (interval) | Plateau centre | Verdict |
|---|---|---|---|---|---|
| `model.REPORT_WINDOW_ET` | (15, 21) | (16, 16): no window, the day turns at 16:00 ET (23:00 SAST) | (16, 16) (16–16) | (16, 16) | **NOT-DERIVABLE yet** (no 2025–26 posting times) |
| `model.PRACTICE_LINE_LAG` | 16 h | 16 h | 16 (16–16) | 16 | **MEASURED-STANDS** (follows from the window) |

- Frame: 72,048 team-day-hours, 2,162 team-weeks (2021–24). Loss = wrong-day rate + 0.5 × none-named rate.
- Loss 0.1275 → 0.0608: pooled +52.3%, z 92. Seasons: 2021 0 / 2022 +69.5%, z 46.6 / 2023 +70.3%, z 48.8 / 2024 +68.1%, z 71.0 / 2025, 2026 not checkable. Build hours or West coast (targeted) +57.2%, z 38.6. Expected realised (registered) +7.8%.
- Cost: the wrong-day rate rises from 0.85% to 3.9% (West 5.2%) while "no day named" falls from 23.7% to 0.
- Weights shown: at 0.25 the pick is (15, 17); at 1.0 (16, 16).
- At the file's real refresh hour (07:00 UTC, 09:00 SAST) today's and the derived window name the same day on all 3,002 rows: no scheduled build would change.
- Miss size and pick-right: not applicable (a display line; no served number moves).
- Logging that would make it adoptable: each build's copy of the current-week injury rows with the file's refresh time in the ledger's signals file (2026 onward), or a dated source for 2025–26 posting times.

### Final-report lead (idea `clocks_final_lead`, primary `nested_lead_ruled`)

| Constant | Today | Derived (nested pick, by game day) | Pooled optimum (interval) | Plateau centre | Verdict |
|---|---|---|---|---|---|
| `returns.FINAL_REPORT_LEAD`, Thursday games | 24 h | 28 h | 28 (28–29) | 28 | **NOT-DERIVABLE yet** |
| Sunday (and others) | 24 h | 46 h | 46 (46–47) | 46 | **NOT-DERIVABLE yet** |
| Saturday | 24 h | 49 h | 49 (48–51) | 49.5 | **NOT-DERIVABLE yet** |
| Monday | 24 h | 53 h | 53 (52–53) | 52.5 | **NOT-DERIVABLE yet** |
| `report_pending`'s kickoff − 24 h | the same constant | as above | | | as above |
| `matrix.midweek_lines`' cut-off | the same constant | as above | | | as above |

- Frame: 126,231 team-game-hours, 2,112 team-games (2021–24). Wrong calls at equal cost.
- First status to kickoff, median: Thursday 28.8 h, Sunday 46.9, Saturday 49.2, Monday 53.2. 99.0% of first statuses fall on `model.final_report_day`'s day.
- A single lead derives 46 h (46–47) but fails Thursday and Monday games (z −6.9), so the registered cell rule splits by game day.
- Cell arm: wrong calls 17.0% → 6.8%, pooled +60.0%, z 81. Seasons: 2021 0 / 2022 +81.9%, z 61.0 / 2023 +82.3%, z 54.6 / 2024 +78.5%, z 34.2. Thursday + Monday (targeted) +62.0%, z 19.4. Expected realised +9.0%.
- **NOT-RUN:** the Brier leg on flipped player-hours (history keeps only final practice lines), so no served chance is shown to hold; 2026 Sleeper status times from the ledger (stamped at build times, not posting times).
- Logging that would make it adoptable: the same ledger copy of each build's current-week injury rows (gsis, practice line, reason, status, file refresh time). On switch-on it needs a per-game-day value (or `final_report_day` at about 16:00 ET), a code change, not a constant.

### Return horizon (idea `returns_horizon`, primary `nested_horizon_brier`)

| Constant | Today | Derived (nested pick) | Pooled optimum (interval) | Plateau centre | Verdict |
|---|---|---|---|---|---|
| `returns.HORIZON` | 8 | 8 (the 2021–26 pick) | 8 (6–10) | 7 | **MEASURED-STANDS** |

- Frame: 27,850 records, 1,294 player-seasons; Brier of P(back by game j) to Week 17.
- The walk-forward arm (5–6 in earlier seasons): pooled −0.57%, z −1.29. Seasons: 2021 0 / 2022 +2.77%, z 1.79 / 2023 −2.61%, z −1.64 / 2024 −0.39%, z −0.45 / 2025 −0.81%, z −1.26 / 2026 −4.37%, z −4.90. Targeted −0.93%, z −0.87.
- 12.9% of records lie beyond game 8. Priced ROS miss size and pick-right not owed (H derives the same).
- Verdict: 8 stands; no entry, no code.

## What the owner is asked

1. **Delivery settings: which measure decides?** (a) Keep them off and re-register the delivery settings on the rest-of-season sum (or on both, weekly and sum, as a joint bar) before any switch-on (Recommended). (b) Switch on the three research-cell names only (no page number moves). (c) Switch on all six with a 15-horizon table refit: weekly miss size +0.63% (pick-right no gain shown: −0.03 points on all pairs, +0.25 on each arm's own close pairs), but rest-of-season sums −2.69% (value, drops, bids, trades read the sum).
2. **Practice-day window and final-report lead:** start logging each build's current-week injury rows with the file's refresh time in the ledger (Recommended), so 2026–27 rows exist to adopt them.
3. **Neutral game:** register the Blend reader with `refits=True` (3 seeds) before deciding the 45.07 total (Recommended), or keep 44.
4. **Odds settings:** build the 2021–26 walk-forward win-odds frame as its own job (Recommended), or leave them as today's values.

## Needs a refit or rebuild on switch-on

- `delivery.MIN_LEVEL`, `MIN_P_PLAY`, `HORIZONS`: `delivery.TABLE` refitted (`python scripts/research_delivery.py params`) with the derived population, and with 15 horizons; no Blend rebuild. **Done 29 Dec 2026** (see "Switched on").
- `delivery.PRIOR`, `STARTER_SNAP`, `RETURN_GAMES`: the same refit for the stored position and state cells to move (research only). **Done 29 Dec 2026**, the same refit.
- Neutral total (not wired): `later_weeks.neutral_row` and `fs_live.neutral` code changes, `FIELDS_VERSION` bump, `blend-train` rebuild.
- Final-report lead (not wired): a per-game-day lead in `returns.report_pending` (code), and its Brier leg first.

## Proposed CLAUDE.md line (for the chief of staff)

Superseded 29 Dec 2026 by the switch-on (the bullet now in `.claude/rules/injuries.md`). Was: under "Later weeks are counted at what players deliver": "**Derived delivery settings, OFF** (`derived_later.get`, `reports/derived_later.md`): job 7's nested picks (PRIOR 100000, STARTER_SNAP RB 0.35 / WR 0.85 / TE 0.45, RETURN_GAMES 16; MIN_LEVEL 12, MIN_P_PLAY 0, flatten 15 held) pass on weekly miss size (+0.63%, z 6.0; 2022 guard) but make the rest-of-season sum worse (−2.69%, z −5.6); off until the owner says which measure decides."

## Decisions relied on

- 2026-12-22: "Yes, continue with the stages. Ask me only for decisions needed" (no switch-on here).
- 2026-12-22/23 brief: "Every metric and dimension we use needs to show how it was derived"; "Our thumb sucking value can't be what we use".
- 2026-12-24: "Equal season, veto only if clearly worse (Recommended)".
- 2026-12-25: "Keep seasons equal (Recommended)"; "Adopt as written (Recommended)" (one season below z −2 is a guard, two block); "Watch and tell (Recommended)" (the guard is proposed, not written).
- 2026-12-26: "Do all three (Recommended)", "Split it, rules unchanged (Recommended)", "Keep narrow (Recommended)".
- 2026-12-27: "Harness: Build both (Recommended)" (pr_ready; 3 seeds for retrained arms: none here); "Display gates: Keep as shown (Recommended)".
- 2026-12-28: "On, minus the two shaky ones (Recommended)" (the SERVED / HELD pattern copied from `derived_kdef.py` and `derived_keyrole.py`).
- 2026-12-29: "Just these two (Recommended)" (the job 5 switch-on pattern: only named values served).
- No owner line names `derived_later`; `ON` stays False and a test fails if it is set without one.

## Every variant run

| Idea | Variant | Role | Registered (SAST) | Recorded | Outcome |
|---|---|---|---|---|---|
| later_delivery | joint_nested_delivered | primary | 29 Dec 2026 16:31 | yes | adopt with guard |
| later_delivery | each_setting_alone | diagnostic | 29 Dec 2026 16:31 | yes | scored (results in derived_later_t1/t2.json) |
| later_delivery | today_table_as_served | diagnostic | 29 Dec 2026 16:31 | yes | scored (results in derived_later_t1/t2.json) |
| later_qb_clip | nested_clip_mae | primary | 29 Dec 2026 16:31 | yes | not adopted |
| later_qb_clip | half_power | diagnostic | 29 Dec 2026 16:31 | yes | scored (results in derived_later_t1/t2.json) |
| later_neutral | walk_forward_league_mean | primary | 29 Dec 2026 16:31 | yes | FACT DERIVED (45.074 / 22.537) |
| later_neutral | trailing_one_season | diagnostic | 29 Dec 2026 16:31 | yes | scored (results in derived_later_t1/t2.json) |
| later_neutral | weather_default_fact | diagnostic | 29 Dec 2026 16:31 | yes | MEASURED-STANDS as a fact check |
| coming_cut | calibrated_half | primary | 29 Dec 2026 16:31 | yes | ALREADY-DERIVED (MEASURED-STANDS) |
| range_knobs | joint_nested_pinball | primary | 29 Dec 2026 16:31 | yes | not adopted |
| range_knobs | each_setting_alone | diagnostic | 29 Dec 2026 16:31 | yes | scored (results in derived_later_t1/t2.json) |
| range_knobs | ledger_coverage_by_params_version | diagnostic | 29 Dec 2026 16:31 | yes | NOT-RUN |
| odds_knobs | corr_shrink_nested_brier | primary | 29 Dec 2026 16:31 | yes | NOT-DONE |
| odds_knobs | sim_guards_measured | diagnostic | 29 Dec 2026 16:31 | yes | NOT-DONE |
| clocks_practice_day | nested_window_day_named | primary | 29 Dec 2026 16:31 | yes | not adopted |
| clocks_practice_day | posting_hour_facts | diagnostic | 29 Dec 2026 16:31 | yes | scored (results in derived_later_t1/t2.json) |
| clocks_final_lead | nested_lead_ruled | primary | 29 Dec 2026 16:31 | yes | not adopted |
| clocks_final_lead | final_report_day_rule | diagnostic | 29 Dec 2026 16:31 | yes | scored (results in derived_later_t1/t2.json) |
| returns_horizon | nested_horizon_brier | primary | 29 Dec 2026 16:31 | yes | not adopted |
| later_delivery | served_pooled_factor | diagnostic | 29 Dec 2026 16:40 | yes | not adopted (diagnostic) |
| later_delivery | served_ros_sum_objective | diagnostic | 29 Dec 2026 16:47 | yes | not adopted (diagnostic) |

Every registered variant was recorded; no variant was run that is not in the registry. `each_setting_alone` and the fact tables are in `reports/derived_later_t1.json` and `derived_later_t2.json`. The full table with specs and results: `python3 -c "import sys; sys.path.insert(0,'scripts'); import protocol as P; print(P.registry_table('reports/registry/derive_later_clocks_20261229.jsonl'))"`.

## Not run, in one place

- `later_neutral` on the Blend's reader: needs a `refits=True` registration (3 seeds).
- `coming_cut`: already derived (MEASURED-STANDS, `reports/availability_cuts.md`), by the registration's own condition.
- `later_qb_clip` before 2021: the frame builds 2021–26 only.
- `odds_knobs` (CORR_SHRINK_N) and `sim_guards_measured` (N_SIMS, SETTLED, MAX_UNPROJECTED, FA_POOL_PER_POS): NOT-DONE.
- `range_knobs/ledger_coverage_by_params_version`: its reader lives on `claude/full-check-4wk`.
- `clocks_final_lead`: the Brier leg on flipped player-hours, and 2026 Sleeper status times.
- Both clocks on 2020, 2025, 2026: not checkable (no usable `date_modified`).

## PM review and the fresh check (29 Dec 2026)

- **Verdicts as `protocol.verdict` returned them** (season rule `season-guard-r3-2026-12-25`): `later_delivery` adopt with guard (2-SE path, guard 2022), wired OFF and not recommended; `later_qb_clip`, `later_neutral` (own_model's reader), `range_knobs`, `returns_horizon` not adopted; `clocks_practice_day`, `clocks_final_lead` not adopted (no 2025-26 rows); `coming_cut` and `odds_knobs` not scored. All 21 registered variants are listed under "Every variant run".
- **Scorer re-run by the fresh checker** from committed code and raw data, fresh bytecode cache: the `later_delivery` block matched `reports/derived_later_t1.json` with 0 differing leaves. The clocks, ranges, QB clip and neutral game were not re-scored (none is adopted or wired).
- **Gap 1, stale bytecode in this worktree (closed; local only, nothing to commit).** `scripts/__pycache__/derived_later.cpython-313.pyc` had been compiled while `ON = True` was set by hand for the flip test and the source was restored in the same second at the same size, so a plain `import derived_later` here read ON True (PRIOR 100000, STARTER_SNAP 0.35/0.85/0.45, RETURN_GAMES 16). The file is deleted; a plain import now reads `ON False 3000.0 {'RB': 0.5, 'WR': 0.65, 'TE': 0.6} 3 3.0 0.5 (1, 2, 3, 4, 5)`. The gate and CI were never affected (fresh cache prefix), and the committed numbers were produced before the flip (the checker's clean re-run reproduces them). **For anyone repeating the flip test:** run it with `PYTHONDONTWRITEBYTECODE=1` or delete `scripts/__pycache__/derived_later*.pyc` afterwards.
- **Checker's note on pick-right** (hit rate on all pairs falls slightly; close-pair sets differ by arm): confirmed from the JSON and the code, and written into the delivery section and the owner's question above. It strengthens the "keep off" recommendation.
- Steps that ran on Opus because Fable was limited: none.

## Switched on (29 Dec 2026)

Owner, 29 Dec 2026 (option card): **"Switch on anyway"**. Done on branch `claude/delivery-on` (task t1; ran on Opus, Fable limit hit; owner 26 Dec 2026: "Carry on on Opus (Recommended)").

- `derived_later.ON = True`, `SERVED` = all six, `HELD = ()`. `derived_later.state()` has no caller, so no cache key changes; no other cache keys on the delivery values (the good-stash miss rate, `waivers.py` `1 - delivery(p, 1)`, is recomputed every build).
- `delivery.TABLE` refitted: `DELIVERY_CACHE=<rows> python scripts/research_delivery.py params` on the job's rows, with the derived population (level 12+, any chance of playing, not absence-priced), PRIOR 100000, the derived starter and returner states, horizons 1–15. `research_delivery.Cells` stopped at 5 weeks out (`if h > 5`); it now stops at `DL.HORIZONS[-1]` (5 off, 15 on), the only reader that assumed five horizons.
- Season guard: `data/season_guard.json` `later_delivery` (pos `all`, remembers 2022 z −2.24, monitor after 6 graded weeks, `protocol.SEASON_BLOCK_Z`); switch kind `derived_later_value` (`season_guard._derived_later_applied`: applied once derived_later is off or none of the six is served; an unknown name raises, so the entry reads pending). Owner 25 Dec 2026: "Watch and tell (Recommended)": no automatic switch-off.
- Since 29 Dec 2026 the guard watches rest-of-season totals and remembers 2023 (z −3.35) and 2024 (z −2.31) (owner: "Rest-of-season totals (Recommended)"); back-test and the replaced wording: `reports/season_guard.md`, "Rest-of-season totals (29 Dec 2026)".

The refit (3 dp; the served factor is the pooled row, QB/RB/WR/TE/K; a DEF counts in full; 15 weeks out stands beyond):

| Weeks out | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pooled (served) | 0.940 | 0.910 | 0.883 | 0.856 | 0.848 | 0.829 | 0.822 | 0.803 | 0.801 | 0.791 | 0.790 | 0.790 | 0.778 | 0.766 | 0.715 |
| QB all (research) | 0.925 | 0.896 | 0.871 | 0.844 | 0.835 | 0.817 | 0.809 | 0.790 | 0.789 | 0.780 | 0.780 | 0.783 | 0.772 | 0.761 | 0.713 |
| RB all (research) | 0.948 | 0.918 | 0.892 | 0.861 | 0.854 | 0.837 | 0.828 | 0.809 | 0.808 | 0.798 | 0.795 | 0.794 | 0.783 | 0.769 | 0.716 |
| WR all (research) | 0.950 | 0.918 | 0.889 | 0.863 | 0.855 | 0.836 | 0.830 | 0.811 | 0.806 | 0.797 | 0.793 | 0.792 | 0.780 | 0.767 | 0.716 |
| TE all (research) | 0.940 | 0.911 | 0.883 | 0.857 | 0.849 | 0.829 | 0.822 | 0.803 | 0.801 | 0.791 | 0.790 | 0.790 | 0.779 | 0.765 | 0.716 |
| K all (research) | 0.940 | 0.910 | 0.883 | 0.856 | 0.848 | 0.829 | 0.822 | 0.803 | 0.801 | 0.791 | 0.790 | 0.790 | 0.778 | 0.766 | 0.715 |
| DEF all (research) | 0.939 | 0.910 | 0.882 | 0.856 | 0.848 | 0.829 | 0.821 | 0.803 | 0.801 | 0.791 | 0.790 | 0.790 | 0.778 | 0.766 | 0.715 |

Before (off): pooled 0.919, 0.896, 0.875, 0.854, 0.847 (1–5, the 5th standing beyond). The 15th horizon is fitted only on origins in Weeks 1–2, and the board reaches it only from Week 2.

**Readers** (none but the research script assumed five horizons): `delivery.delivery` (pooled, `min(h, HORIZONS[-1])`) → `delivery.deliver` (`waivers.delivered`, `waivers.priced_ros`), `bid_value._hazard` (importance sims), `future.py` (divides the engine's delivered weeks back to if-plays), `waivers.py` good-stash miss rate (`delivery(p, 1)`), `good_stash.py` (docstring); `waivers.sim_weeks` reads the if-plays weeks, no table; `delivery.cell`, `delivery.starter`, `delivery.fit` research only (`research_delivery.py`, `research_derived_later.py`, `research_hurt_later_rerun.py`). Tests that pinned 0.919 … 0.847: `tests/test_delivery.py`, `tests/test_derived_later.py`, `tests/test_cards_absence.py` (now read `delivery.delivery` or the pinned refit), `tests/test_trades.py` (comment).

**Acceptance 2.**
- (a) Identity: `research_derived_later.Frame(rows).fit(derived settings, FLATTEN 15, before=10**4)` equals the new `TABLE` to 3 dp: 465 values (15 pooled, 90 position, 360 state cells), 0 mismatches.
- (b) The scorer's `delivery` block re-run from committed code (an export of `f3fe86c7`, before this switch, fresh bytecode cache, the job's rows): `joint_nested_delivered` weekly MAE 6.068 → 6.0297 (+0.63%, z 5.97), starters 7.3009 → 7.2468 (+0.74%, z 4.27), rest-of-season sum 24.4846 → 25.1425 (−2.69%, z −5.64), verdict "adopt with guard (2-SE)". Matches the section above.
- (c) **Cell versus pooled.** 6.030 and 25.14 are the nested **cell-table** arm (position × horizon × state, settings picked per season). `delivery.delivery()` serves the **pooled** factor; its own measured arm is `served_pooled_factor`: weekly +0.71% (6.0644 → 6.0212, z 6.68), rest-of-season sum −2.02% (24.584 → 25.082, z −3.85). A full-sample table cannot score 6.030 itself: it is fitted on every season, so it is not point-in-time. The registered primary (`reports/registry/delivery_on_20261229.jsonl`, `served_switch_on_walkforward`) scores the served arm in task t2.

## Checks

- `PYTHONPATH=<numpy-hidden> python3 -m unittest tests.test_derived_later`: Ran 11 tests OK. With `ON = True` set by hand: 4 failures (switch off, owner's line, today's exact values, today's table); flipped back.
- No board build: the only wired reader (`scripts/delivery.py`) reads literals that the off-state test pins to today's exact values and types, so the board's numbers cannot change.
- `python3 scripts/dev/pr_ready.py` (full gate list, `tests.test_derived_later` included):

```
gate: PASS | numpy: Ran 4603 tests in 615.100s OK (skipped=3) | no numpy: Ran 4603 tests in 592.808s OK (skipped=104)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## What the served switch scores (29 Dec 2026)

`scripts/research_delivery_on.py score --record` and `reproduce --record`; numbers in `reports/delivery_on.json`;
registry `reports/registry/delivery_on_20261229.jsonl` (registered at f01efd93 before any score; primary
`served_switch_on_walkforward`). It scores what the board serves now: `delivery.delivery()`'s pooled horizon factor
(QB/RB/WR/TE/K; DEF 1.0; this week never scaled), the six values fixed at `derived_later.DERIVED` (flatten 15), the
table refitted point-in-time on the seasons before each scored season, against today's served factor fitted the same
way with today's values (PRIOR 3000, snap 0.5/0.65/0.6, 3 games, level 3, chance 0.5, flatten 5). Rows: research_delivery.py's
rows, today's population for both arms (chance 0.5+, level 3+, not absence-priced), weeks w0+1 to 17, 167,439 later
player-weeks (56,156 starter weeks), 23,347 rest-of-season sums; 2021–26 scored, 2020 trains only. **0 seeds**: no arm
refits trees or boosted models (refits=False). Control (today against itself): 0 in every season on weekly MAE, the
rest-of-season sum and pick-right. The owner switched this on anyway (29 Dec 2026, "Switch on anyway"), so the verdict
is reported, not a gate. Ran on Opus (the Fable call hit its usage limit; owner 26 Dec 2026: "Carry on on Opus (Recommended)").

**Miss size** (MAE of each later week's delivered value against points scored, zeros included; + = switched on better;
team-game clusters) and **pick-right** (ONE close-pair set: pairs within 3.0 points under TODAY's served numbers,
same position, origin week and later week; both arms scored on exactly those 2,126,937 pairs; all 4,557,609 pairs beside):

| | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Weekly MAE, % (z) | **+1.06 (9.21)** 6.0644 → 6.0002 | +2.01 (8.23) | +0.82 (2.71) | +0.77 (2.54) | +0.38 (1.38) | +1.48 (5.41) | +0.85 (2.96) |
| Starters weekly, % (z) | +0.79 (3.80) | +2.05 (4.38) | +0.46 (0.84) | +0.29 (0.53) | −0.06 (−0.11) | +1.76 (3.90) | +0.15 (0.28) |
| Pick-right, close pairs (points) | **0.000** (54.647% both) | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Pick-right, all pairs (points) | 0.000 (62.383% both) | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Rest-of-season sum MAE, % (z) | **−1.49 (−2.61)** 24.584 → 24.950 | +3.04 (2.61) | −2.66 (−1.53) | **−4.72 (−3.35)** | **−3.20 (−2.31)** | −1.01 (−0.79) | −0.36 (−0.30) |
| Sum, starters, % (z) | −2.12 (−2.07) | +5.44 (2.51) | −4.69 (−1.53) | −7.70 (−3.04) | −3.84 (−1.49) | −0.93 (−0.45) | −1.79 (−0.73) |

Pick-right is exactly 0 by construction, not by chance: within a pair (same position, origin week and horizon) both
players get the same pooled factor, so the switch rescales both numbers by one positive constant and never reorders
them. Job 7's +0.38 points (z 13.3) for the served arm came from each arm choosing its own close pairs (the rescaled
numbers fall within 3 points more often); on one pair set it is 0.000. Scored / delivered (all later weeks): today
0.993, switched on 1.088 (+1 week 1.021 → 1.081; +6 on 0.968 → 1.091): the switched-on factor sits under the mean,
which helps the weekly MAE (missed weeks are zeros) and hurts the sums.

**Verdict as protocol returned it** (protocol.verdict, season rule season-guard-r3-2026-12-25, weekly MAE, starters as
the targeted rows): **adopt, 2-SE path**; seasons won or tied 6 of 6 (4 needed); no season below z −2 on the weekly
measure (2026 one season among six, +0.85%, z 2.96); expected realised gain +0.73% of the weekly MAE (× 0.69). The
rest-of-season sum, which value, drop cost, bids and trades read, is worse pooled (z −2.61) with two seasons clearly
worse (2023 z −3.35, 2024 z −2.31): the objective conflict of job 7 stands for the served number. The fixed values were
picked on 2021–26 (the nested picks for 2027), so the value choice looks ahead before 2027 (most visible in 2021,
+2.01%, where the nested choice scores 0); the table fit does not look ahead.

**Diagnostics** (never adoptable; read only after the primary was scored and recorded):

| Diagnostic | Weekly MAE % (z) | Sum MAE % (z) | Pick-right, one pair set | Note |
|---|---|---|---|---|
| `cell_joint_nested_reproduce` | +0.63 (5.97) 6.068 → 6.0297 | −2.69 (−5.64) 24.4846 → 25.1425 | (job 7's own pairs) | 0 differing leaves of 5,649 against `reports/derived_later_t1.json`: an export of f3fe86c7 (research_derived_later.py identical at HEAD), fresh bytecode cache; verdict "adopt with guard (2-SE)" |
| `served_insample_refit_table` | +0.22 (7.21) 6.0151 → 6.0018 | −0.45 (−3.86) | 0.000 | the hard-coded tables as served (before 0.919…0.847, 5 horizons; after 0.940…0.715, 15), both fitted on every season (look-ahead); sum clearly worse 2023 (−4.04), 2024 (−2.29), 2025 (−2.13); rule alone: small win |
| `served_nested_picks` | +0.71 (6.68) 6.0644 → 6.0212 | −2.02 (−3.85) | 0.000 | MIN_LEVEL / MIN_P_PLAY / flatten at job 7's nested picks per season (2021 today's; 2022 12/0/12; 2023–26 12/0/15): reproduces job 7's `served_pooled_factor` exactly; sum clearly worse 2023 (−3.35), 2024 (−2.31); rule alone: 2-SE |

The primary's +1.06% against the nested +0.71% is the fixed-value look-ahead: 2021 scores +2.01% fixed against 0
nested (no earlier season to pick on), 2022 +0.82% against +0.805% (flatten 15 against 12), 2023–26 identical.

**Season guard cross-check.** `data/season_guard.json` later_delivery remembers 2022 at z −2.24, the CELL arm's weekly
measure. The SERVED arm shows no season clearly worse on weekly MAE (2022: +0.82%, z 2.71) and two on the
rest-of-season sum (2023 z −3.35, 2024 z −2.31). Proposed corrected entry (not edited; the chief of staff decides):
`"remembers": null` on the weekly measure (served arm: none below z −2), plus `"also_watch": {"measure": "ros_sum",
"clearly_worse": [{"season": 2023, "z": -3.35}, {"season": 2024, "z": -2.31}]}` and `"rule": {..., "measures":
["weekly", "ros_sum"]}`, so the guard watches the sums the decisions read. Two seasons clearly worse would block under
the season rule if the sum decided; the owner switched on knowing the conflict.

**The owner's board before / after** (`scripts/dev/boards.py`, one snapshot of `.cache` taken 29 Dec 2026 19:30 UTC
(21:30 SAST), clock frozen at 16:00 UTC (18:00 SAST) because the nflverse files are fresh for 3 hours; BEFORE origin/main d1ce9ef8 in a
detached worktree, AFTER this branch; `--teams 11`). The board is Week 17, the league's last week, so no later week
is left to scale: **rest-of-season numbers, delivered weeks, value, playoff_avg, drop costs and bids do not move**
(no top five exists in those three classes this season; they move from 2027 Week 1). This week's numbers did not move
and no text changed. The switch reaches the board only through the good-stash miss rate, 1 − delivery(p, 1) =
0.081 → 0.060; order unchanged. The one other differing leaf, `build_due_utc`, is origin/main's PR 168 (not on this
branch), not the switch.

| Good stash (Waivers) | Behind | Miss before → after | Score before → after | Change |
|---|---|---|---|---|
| Heyward (RB, LV) | Jeanty | 0.081 → 0.060 | 1.896 → 1.405 | −0.491 |
| Vaki (RB, DET) | Gibbs | 0.081 → 0.060 | 1.764 → 1.307 | −0.457 |
| Hill (RB, BAL) | Henry | 0.081 → 0.060 | 1.264 → 0.937 | −0.327 |
| Mixon (RB, SEA) | Wilson | 0.081 → 0.060 | 1.225 → 0.907 | −0.318 |
| Singleton (RB, TEN) | Pollard | 0.081 → 0.060 | 1.169 → 0.866 | −0.303 |

What an earlier-week board will read instead (the served factor, before → after): +1 week 0.919 → 0.940, +2 0.896 → 0.910,
+3 0.875 → 0.883, +4 0.854 → 0.856, +5 0.847 → 0.848, +6 0.847 → 0.829, +10 0.847 → 0.791, +15 0.847 → 0.715: later
weeks one to five rise slightly, weeks six on fall, so a Week 1–10 board's rest of season, drop costs and bids fall
for every QB/RB/WR/TE/K (DEF unchanged).

## PM review of the switch-on (29 Dec 2026, on Opus: the Fable limit was hit; owner 26 Dec: "Carry on on Opus (Recommended)")

Every worker claim was checked against the files; the fresh checker re-ran the primary from rebuilt rows and matched t2
exactly (weekly MAE 6.0644 → 6.0002, +1.06%, z 9.21; rest-of-season sum 24.584 → 24.950, −1.49%, z −2.61; pick-right
0.000 on one shared set of 2,126,937 close pairs; `protocol.verdict` "adopt", 2-SE, 6 of 6 seasons). Its three gaps:

1. **Off did not bring back today's numbers (closed).** Only the six names went through `derived_later.get()`; the
   hard-coded refit stayed, so off served 0.940 … 0.848 flat from 5 weeks out, a state never scored. `delivery.py` now
   keeps main's table as `TABLE_TODAY` and serves the refit (`TABLE_REFIT`) only while the population it was fitted on
   (MIN_LEVEL, MIN_P_PLAY, HORIZONS) all read derived (`REFIT_SERVED`); `delivery()` and `cell()` flatten at the table's
   own last horizon. Off, or any population name held (the guard's remedy), serves 0.919, 0.896, 0.875, 0.854, 0.847,
   exactly main. New tests `test_off_process_serves_todays_table` (three off states, fresh processes) and
   `test_todays_table_is_mains`; reverting the selection to always-refit fails the suite.
2. **The docs gave the served switch the cell arm's numbers (closed).** `.claude/rules/injuries.md`, `delivery.py` and
   `derived_later.py` now state what the board serves (+1.06% weekly, sums 1.49% worse, pick-right 0 by construction)
   beside job 7's cell arm (+0.63%, 2.69% worse; the brief's wording) and retire the self-chosen-pairs +0.25 points.
3. **docs_check against origin/main fails (rebutted as a branch defect; left to the integrator).** All 13 missing
   lines are origin/main PR 168's build-status wording; against the merge base 55a97130 it finds 0. This job may not
   merge; merge-tree shows no conflicts, so merging origin/main before the PR clears it.

Open, not blocking: `data/season_guard.json` later_delivery remembers 2022 at z −2.24, the cell arm's weekly number, as
the brief and the owner's line set it. On the served arm no weekly season is clearly worse, while the rest-of-season sum
is clearly worse in 2023 (z −3.35) and 2024 (z −2.31); the monitor rule watches the weekly measure only. Re-pointing it
(remembers null weekly, also watch the sums in 2023 and 2024) is the owner's call.
