# Teammate-out list: how often a surfaced stand-in beats our number

## Bottom line (T3 close-out, 24 Dec 2026; written by hand, `measure.py report` replaces only the Measurement section)

**Miss size and pick-right on close pairs are unchanged: this job changes no number.** The card shows our existing number and a measured rate beside it; no projection, bid, drop, suggestion or odds moved (checked on all 12 boards below). Quoted unchanged from `reports/research_mate_gap.md`: every WR/TE stand-in with a key teammate out is under our number by a net +0.69 a row (z 3.71, n 829), yet its MAE is 3.44 against 3.40 with no teammate out; the registered lean changed MAE by -0.00005 a row (z -0.17) and pick-right on close pairs by +0.002 points (59.824% to 59.826%, z +0.22). It stays off.

**How often a surfaced stand-in beats our number (actual > served, strictly), pooled 2021-26:**

| Cell | Rate | n | z vs 50% |
|---|---|---|---|
| WR/TE, 1st game | 60.5% | 354 | +4.11 |
| WR/TE, 2nd game on | 53.6% | 69 | +0.53 |
| WR/TE, all games | 59.3% | 423 | +3.87 |
| RB, 1st game | 53.7% | 95 | +0.73 |
| RB, 2nd game on | 51.2% | 41 | +0.20 |
| RB, all games | 52.9% | 136 | +0.74 |

Each season, all games (2026 one season among six): WR/TE 65, 60, 56, 58, 59, 57% (2021-26; n 66, 78, 48, 99, 81, 51); RB 45, 32, 50, 77, 61, 60% (n 38, 19, 24, 22, 18, 15).

**Wording verdict (the rule registered before scoring):** WR/TE earns "likely to beat our number" (59.3%, z 3.87, no season under 50%). RB does not (z 0.74; 2022 is 32% at z -2.09), so an RB line states its rate plainly and a card holding an RB row says "vs our number". The page's line is "<teammate> out · beats our number N% of the time" (N from `scripts/mate_out_rates.py` by group and games since he went out); a Doubtful teammate reads "<teammate> doubtful · ...".

<!-- measurement:start -->
## Measurement

Written by `scripts/dev/matelist/measure.py report` from `reports/mate_out_list.json`; a re-run replaces only this section. Registered before scoring: `reports/registry/mate_out_list.jsonl` (commit d9fc80dc, definitions in `scripts/dev/matelist/reg.py`). A measured display rate: nothing fitted, nothing adopted, no board number moves; `protocol.verdict` does not apply.

**Answer.** **WR/TE: a surfaced stand-in beats our number 59.3% of the time** (n 423, SE 2.4%, z +3.87 against 50%; 1st game 60.5% of 354, 2nd game on 53.6% of 69). The registered wording rule allows "likely to beat". **RB: a surfaced stand-in beats our number 52.9% of the time** (n 136, SE 4.0%, z +0.74 against 50%; 1st game 53.7% of 95, 2nd game on 51.2% of 41). The registered wording rule does not allow "likely" (z 0.74 < 2.0; season below 50% at z < -2: 2022): the line states the rate plainly.

### The registered primary (`mate_out_beat_rate / served_top3`)

Rows: stand-ins of a key-teammate-out event (20%+ of targets WR/TE, 40%+ of carries RB), 2021-26, the 3 with the highest served number per event; beat = actual points above the served number, strictly.

| Cell | Beat rate | n | SE | z vs 50% | Mean margin | Median margin | No-sign rate (n) | Event - no sign | z |
|---|---|---|---|---|---|---|---|---|---|
| RB, 1st game without him | 53.7% | 95 | 5.0% | +0.73 | +1.65 | +0.42 | 46.5% (3782) | +7.2 pts | +1.37 |
| RB, 2nd game on | 51.2% | 41 | 6.2% | +0.20 | +1.72 | +0.01 | 46.5% (3782) | +4.8 pts | +0.73 |
| RB, all games | 52.9% | 136 | 4.0% | +0.74 | +1.67 | +0.34 | 46.5% (3782) | +6.5 pts | +1.55 |
| WR/TE, 1st game without him | 60.5% | 354 | 2.5% | +4.11 | +2.52 | +0.97 | 49.9% (5415) | +10.6 pts | +3.99 |
| WR/TE, 2nd game on | 53.6% | 69 | 6.8% | +0.53 | +2.13 | +0.86 | 49.9% (5415) | +3.7 pts | +0.55 |
| WR/TE, all games | 59.3% | 423 | 2.4% | +3.87 | +2.45 | +0.92 | 49.9% (5415) | +9.5 pts | +3.81 |

Margin = actual - served, points a row. No sign = stand-ins of team-weeks with no teammate out (s under 0.05), surfaced the same way (top 3 by served number); its z is the bootstrap of the difference, both sides resampled.

**Skew.** No cell has a mean margin above 0 with a beat rate at or under 50%. Every mean is well above its median (our number is a median and points are right-skewed), so the mean margin overstates how often he beats it; the rate is the honest figure.

### Each season (2026 is one season among six)

| Rows | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| RB, 1st game without him | 55% (n 22, z +0.4) | 31% (n 13, z -1.5) | 38% (n 16, z -1.1) | 74% (n 19, z +2.0) | 62% (n 13, z +0.8) | 58% (n 12, z +0.5) |
| RB, 2nd game on | 31% (n 16, z -1.9) | 33% (n 6, z -1.3) | 75% (n 8, z +1.7) | 100% (n 3, z -) | 60% (n 5, z +0.7) | 67% (n 3, z +0.9) |
| RB, all games | 45% (n 38, z -0.7) | 32% (n 19, z -2.1) | 50% (n 24, z +0.0) | 77% (n 22, z +2.6) | 61% (n 18, z +1.0) | 60% (n 15, z +0.8) |
| WR/TE, 1st game without him | 63% (n 57, z +2.4) | 62% (n 63, z +1.9) | 58% (n 45, z +1.0) | 56% (n 84, z +1.3) | 64% (n 66, z +2.0) | 62% (n 39, z +1.4) |
| WR/TE, 2nd game on | 78% (n 9, z +2.7) | 53% (n 15, z +0.2) | 33% (n 3, z -) | 67% (n 15, z +1.7) | 40% (n 15, z -0.6) | 42% (n 12, z -0.4) |
| WR/TE, all games | 65% (n 66, z +3.0) | 60% (n 78, z +1.7) | 56% (n 48, z +0.8) | 58% (n 99, z +1.8) | 59% (n 81, z +1.4) | 57% (n 51, z +0.8) |

### Diagnostics (all registered, none a constant)

**own_top3** (the pack's own top 3 by own_model's number, against the served number; 558 rows, 544 of them also in the primary's set):

| Rows | Beat rate | n | SE | z vs 50% | Mean margin | Median margin |
|---|---|---|---|---|---|---|
| RB, 1st game without him | 54.3% | 94 | 5.0% | +0.84 | +1.67 | +0.43 |
| RB, 2nd game on | 51.2% | 41 | 6.2% | +0.20 | +1.72 | +0.01 |
| RB, all games | 53.3% | 135 | 4.0% | +0.84 | +1.68 | +0.39 |
| WR/TE, 1st game without him | 59.3% | 354 | 2.6% | +3.61 | +2.41 | +0.90 |
| WR/TE, 2nd game on | 55.1% | 69 | 6.3% | +0.80 | +2.38 | +1.14 |
| WR/TE, all games | 58.6% | 423 | 2.4% | +3.60 | +2.40 | +0.92 |

**all_standins** (every eligible stand-in of the event, not only the top 3):

| Rows | Beat rate | n | SE | z vs 50% | Mean margin | Median margin |
|---|---|---|---|---|---|---|
| RB, 1st game without him | 53.7% | 95 | 5.0% | +0.73 | +1.65 | +0.42 |
| RB, 2nd game on | 50.0% | 42 | 6.4% | +0.00 | +1.68 | -0.02 |
| RB, all games | 52.5% | 137 | 4.0% | +0.64 | +1.66 | +0.28 |
| WR/TE, 1st game without him | 52.3% | 686 | 2.1% | +1.14 | +1.87 | +0.24 |
| WR/TE, 2nd game on | 44.1% | 143 | 4.1% | -1.46 | +1.41 | -0.05 |
| WR/TE, all games | 50.9% | 829 | 1.8% | +0.49 | +1.79 | +0.08 |

**by_position** (the primary's WR/TE rows split):

| Rows | Beat rate | n | SE | z vs 50% | Mean margin | Median margin |
|---|---|---|---|---|---|---|
| TE, 1st game without him | 61.4% | 101 | 4.9% | +2.30 | +2.44 | +0.80 |
| TE, 2nd game on | 80.0% | 15 | 10.9% | +2.74 | +4.65 | +2.52 |
| TE, all games | 63.8% | 116 | 4.6% | +3.00 | +2.72 | +1.46 |
| WR, 1st game without him | 60.1% | 253 | 2.7% | +3.69 | +2.55 | +1.02 |
| WR, 2nd game on | 46.3% | 54 | 6.9% | -0.54 | +1.43 | -1.04 |
| WR, all games | 57.6% | 307 | 2.6% | +2.99 | +2.35 | +0.87 |

**since_3** (the join's buckets, unmerged):

| Rows | Beat rate | n | SE | z vs 50% | Mean margin | Median margin |
|---|---|---|---|---|---|---|
| RB, 1st game without him | 53.7% | 95 | 5.0% | +0.73 | +1.65 | +0.42 |
| RB, 2nd game | 50.0% | 36 | 6.9% | +0.00 | +1.30 | -0.13 |
| RB, 3rd game on | 60.0% | 5 | 14.1% | +0.71 | +4.73 | +4.35 |
| WR/TE, 1st game without him | 60.5% | 354 | 2.5% | +4.11 | +2.52 | +0.97 |
| WR/TE, 2nd game | 51.5% | 66 | 6.9% | +0.22 | +1.99 | +0.02 |
| WR/TE, 3rd game on | 100.0% | 3 | 0.0% | - | +5.33 | +4.48 |

**nosign** (no-sign stand-ins surfaced the same way):

| Rows | Beat rate | n | SE | z vs 50% | Mean margin | Median margin |
|---|---|---|---|---|---|---|
| no sign, RB | 46.5% | 3782 | 0.8% | -4.30 | +1.19 | -0.01 |
| no sign, WR/TE | 49.9% | 5415 | 0.7% | -0.17 | +1.32 | -0.02 |

| Rows | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| no sign, RB | 44% (n 650, z -2.8) | 48% (n 723, z -1.1) | 42% (n 670, z -4.1) | 46% (n 668, z -2.1) | 49% (n 706, z -0.6) | 52% (n 365, z +0.7) |
| no sign, WR/TE | 48% (n 803, z -1.0) | 49% (n 924, z -0.6) | 50% (n 1076, z +0.0) | 51% (n 992, z +0.7) | 51% (n 975, z +0.8) | 49% (n 645, z -0.5) |

Event minus no sign, by season (points of rate, z):

| Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| RB, 1st game without him | +10.2 (+0.9) | -17.2 (-1.3) | -4.6 (-0.4) | +28.0 (+2.3) | +12.5 (+0.8) | +6.6 (+0.4) |
| RB, 2nd game on | -13.1 (-1.3) | -14.7 (-1.2) | +32.9 (+2.2) | +54.3 (+27.7) | +11.0 (+0.8) | +14.9 (+0.8) |
| RB, all games | +0.4 (+0.1) | -16.4 (-1.8) | +7.9 (+0.8) | +31.6 (+3.0) | +12.1 (+1.1) | +8.2 (+0.6) |
| WR/TE, 1st game without him | +15.0 (+2.5) | +12.9 (+1.9) | +7.8 (+0.9) | +4.7 (+1.0) | +12.5 (+1.8) | +12.6 (+1.5) |
| WR/TE, 2nd game on | +29.6 (+2.9) | +4.3 (+0.2) | -16.7 (-11.1) | +15.5 (+1.4) | -11.2 (-0.6) | -7.3 (-0.4) |
| WR/TE, all games | +17.0 (+3.1) | +11.2 (+1.8) | +6.2 (+0.8) | +6.4 (+1.4) | +8.1 (+1.2) | +7.9 (+1.0) |

**margin** is in the primary's table. **loso** (each cell's rate with one season left out in turn):

| Cell | w/o 2021 | w/o 2022 | w/o 2023 | w/o 2024 | w/o 2025 | w/o 2026 | Range |
|---|---|---|---|---|---|---|---|
| RB, 1st game without him | 53.4% | 57.3% | 57.0% | 48.7% | 52.4% | 53.0% | 48.7% to 57.3% |
| RB, 2nd game on | 64.0% | 54.3% | 45.5% | 47.4% | 50.0% | 50.0% | 45.5% to 64.0% |
| RB, all games | 56.1% | 56.4% | 53.6% | 48.2% | 51.7% | 52.1% | 48.2% to 56.4% |
| WR/TE, 1st game without him | 59.9% | 60.1% | 60.8% | 61.9% | 59.7% | 60.3% | 59.7% to 61.9% |
| WR/TE, 2nd game on | 50.0% | 53.7% | 54.5% | 50.0% | 57.4% | 56.1% | 50.0% to 57.4% |
| WR/TE, all games | 58.3% | 59.1% | 59.7% | 59.9% | 59.4% | 59.7% | 58.3% to 59.9% |

A season cell of a handful of rows has no usable z (a 3-row cell shows a huge one): read the n.

**What the diagnostics say.** The WR/TE edge sits in the surfaced rows and in the first game: every eligible stand-in beats the number only 50.9% of the time (n 829), and from the 2nd game on the surfaced rate is 53.6% (n 69, z +0.53; WRs alone 46.3% of 54), not distinguishable from 50%. The wording rule is registered per group, so it allows "likely" for WR/TE in both cells; the 2nd-game-on line resting on that is the weak spot, said here for whoever words the card. Ranking by own_model's number instead of the served one changes little; no season left out moves the WR/TE all-games rate outside 58-60%; RB swings from 48% to 56% with one season out.

### The constants as written (`scripts/mate_out_rates.py`)

| Group | 1st game | 2nd game on | All games | "Likely to beat" allowed |
|---|---|---|---|---|
| WR/TE | 60% (n 354) | 54% (n 69) | 59% (n 423) | yes |
| RB | 54% (n 95) | 51% (n 41) | 53% (n 136) | no: z 0.74 < 2.0; season below 50% at z < -2: 2022 |

- **WR/TE:** 59.3% over all games is above 50% with z +3.87 and no season is below 50% at z < -2: the line may say "likely to beat".
- **RB:** 52.9% over all games (z +0.74) does not clear the registered bar (z 0.74 < 2.0; season below 50% at z < -2: 2022). Nothing says "likely" for RB; the line reads "beats our number N% of the time" with the cell's N, under 50% included.
- Never "start", never "if he plays" (registered).

### Miss size and pick-right on close pairs (quoted from `reports/research_mate_gap.md`, unchanged by this job)

- Miss size, every stand-in (WR+TE, key teammate out): the Blend is under by +1.79 a row against +1.10 with no teammate out: net +0.69 (SE 0.19, z +3.71), MAE 3.44 against 3.40, n 829.
- Pick-right on close pairs (Blend numbers within 3.0): a stand-in with a key teammate out against a no-sign stand-in at his position that week: 60.8% of 26648 close pairs ordered right, against 60.3% of 165607 between two no-sign stand-ins: difference +0.6 points (SE 0.4, z +1.34).
- The registered fix did not lower the miss (MAE gain -0.00005 a row, z -0.17); the switch stays OFF. This job changes no number, so both figures stand as they are.

### Rows and checks

- Pack sha256 `8463f19072e4f28e...` equals the join's recorded pack sha (checked by `run`; it stops otherwise).
- Stand-in rows 2021-26: WR/TE event 829, RB event 138; left out for no served number: WR/TE event 0, RB event 1, WR/TE no sign 0, RB no sign 10.
- Events with a surfaced row: WR/TE 141, RB 99; surfaced rows 423 and 136.
- Ties on the served number at the top-3 cut: 0 events (4 no-sign team-weeks); rows with no prior share in the pack: 0.
- Bootstrap: team-games (season, week, team) drawn with replacement within their season (as `scripts/dev/mategap/lib.py`), 1,000 resamples, seed 20261224. The no-sign difference uses one joint bootstrap, so its event-side draws are not the primary table's.

**Not checked here:** whether the live board can tell "games since the teammate went out" per row (the next task); whether history's stand-ins (every rostered or free player on the team) behave like the free agents the Waivers list actually shows; whether the scratchpad join is byte-identical to a fresh `measure.py join` (only the pack sha is checked, the served store's shas are carried in the json); the walk-forward served number is the Blend at today's constants, not what each past board published.
<!-- measurement:end -->

## What was built (T2, with one T3 fix)

- **Board:** `board.waivers.mate_out[]` (player_id, name, pos, team, this_week, this_week_played, kickoff_utc, mate {name, share, status}, since, rate, n, line) and `board.waivers.mate_out_likely` ({"REC": true, "RB": false}, None with no rows). Both pass `display.public_board` unchanged.
- **Scripts:** `spikes.split_mate_out` moves a row out of Players to gamble on only when its one sign beyond trending is the key teammate out; `spikes.mate_list` builds the rows (WR/TE first, then the larger role out, our number, name); `spikes.games_missed` gives the games since he went out; `waivers.build` writes both fields and fails softly ("Teammate out list unavailable"). `fa_check.listed_ids` and `ledger_wide.FA_LISTS` include `mate_out`. Nothing that decides reads it.
- **Rates:** `scripts/mate_out_rates.py` (T1, from the Measurement section below).
- **Page:** `index.html` `mateOutCard`, a closed fold "Teammate out (N)" right after Players to gamble on; the number once, none after his kickoff; "likely to beat our number" only when every group shown may say it, else "vs our number"; one How this works note (`noteOnce`).
- **T3 review fix:** a Doubtful teammate is expected out, not ruled out, so the line names him "doubtful", never "out" (`spikes.mate_list`; test `DoubtfulMateWord`, which fails when the fix is removed).
- **Deploy gate:** `board.yml` `OFFLINE_TESTS` gains `tests.test_keyshare tests.test_derived_keyshare tests.test_mategap tests.test_derived_mategap tests.test_mate_out_rates tests.test_mate_out_list` (111 tests with numpy hidden, none skipped, so none goes to `TRAIN_TESTS`).

## All 12 boards before and after

Built offline with `scripts/dev/boards.py build --teams all` from the same snapshot (`t3/snap`, clock 24 Dec 13:45 SAST, Week 16, same switches): before = the merge commit 1769ea7a, after = this branch (d4c086b0).

| Team | Moved out of Players to gamble on | Rows in Teammate out | Line |
|---|---|---|---|
| 1-10, 12 (each) | 1 (Josh Williams, RB TB) | 1 | Josh Williams, 7.4: "Irving doubtful · beats our number 51% of the time" (since 2, RB 2nd game on, n 41) |
| 11 (owner) | 0 | 0 (card absent) | none: Tank Bigsby also has the New QB sign, so he stays in Players to gamble on |

- On each board Players to gamble on goes from 18 rows to 17; the rows left are the earlier list minus Williams, in the same order, unchanged except that `key_mate_out` gains `games_out`.
- **Nothing else differed** on any board. With `waivers.spikes`, `mate_out` and `mate_out_likely` set aside, all 12 boards match the before boards key for key: no projection, bid, drop, suggestion, plan or odds changed. The How this works note is written by the page, not the board.
- `boards.py texts`: 232 texts on 12 boards, 0 over 140 characters (Williams's line is 50 characters).
- **Odd rosters:** a team with no rows (owner's board): no card, `mate_out_likely` None. Shared surnames, a 30-character name and a kicked-off row: not on these boards, covered by the tests (`tests/test_mate_out_list.py`, `tests/test_page.py` `test_mate_out_card`).
- The card label on these boards reads "vs our number" because the only row is an RB.

## Tests and gate

- `scripts/dev/gate.py --no-numpy` (164 modules, network blocked, numpy hidden): Ran 4047 tests, OK (skipped=89), before the T3 fix. After the fix: `tests.test_mate_out_list`, `tests.test_mate_out_rates` and `tests.test_public_board` together ran 48 tests, OK.
- Browser suites as `board.yml` runs them (`tests.test_page tests.test_week_timing_page`, numpy hidden): Ran 119 tests, OK (skipped=2), started before the T3 fix (Python-only; no page code changed after).
- `docs_check.py`: 0 missing lines and tokens.
- Registry: 8 variants registered (one primary), and all 8 have results (`reports/registry/mate_out_list.jsonl`).

## Project review (25 Dec 2026)

- **Verdict of the registered primary** (`mate_out_beat_rate / served_top3`): a measured display rate, so `protocol.verdict` does not apply and nothing is adopted. Under the wording rule fixed before scoring, WR/TE earns "likely to beat" (59.3%, n 423, z +3.87, every season 56-65%) and RB does not (52.9%, n 136, z +0.74; 2022 at 32%, z -2.09). All 8 registered variants have a result in the registry and a table above.
- **Re-run:** `measure.py run` reproduces `reports/mate_out_list.json` byte for byte; the six constants in `scripts/mate_out_rates.py` equal the json's rounded cells.
- **Full offline gate re-run after the Doubtful fix** (164 modules, numpy hidden, network blocked): Ran 4048 tests, OK (skipped=89). Page tests for the Teammate out and Good stashes cards plus the two suggestion-folding tests: 4 of 4 OK. The whole browser suite (119, OK) was last run before the Python-only fix.
- **Switches:** no file under `data/` differs from the merge commit 1769ea7a; `spikes.KEY_SHARE`, `MATE_SHARE` and `KEY_PER_MATE` are unchanged; `BACKLOG.md` untouched; the mate-gap lean stays OFF.
- **One claim corrected:** the close-out said the history may not cover a Doubtful teammate. It does when he sat (see Not checked).

## Not checked

- The card on a real board with a WR/TE row, where the label says "likely to beat our number". None was in this snapshot.
- **The rate's population** (corrected at project review, 25 Dec). History's event is a teammate who did not play and was known out before kickoff (`out_row`, `no_row`, `res_roster`, `out_report`), and `out_report` is a report status of Out **or Doubtful** (`scripts/dev/keyshare/rows.py` `known_out_r2`, `status.expected_out`). So a Doubtful teammate who sat is in the measurement; what it does not cover is a Doubtful teammate who then plays. Williams's 51% (Irving Doubtful) is the rate given that Irving sits.
- Whether live `since` matches history's "listed known-out" counting beyond the synthetic cases. A teammate who played but has no stat line counts as missing that game.
- Whether history's stand-ins behave like the free agents the list shows.
- Whether the scratch join is byte-identical to a fresh `measure.py join` (only the pack sha was checked).

## Open items

- WR/TE from the 2nd game on is 53.6% (z 0.53). The registered per-group rule still lets a WR/TE card say "likely" there. A per-cell wording rule would need a new registration.
- A Doubtful teammate on this card: the rate already counts Doubtful teammates who sat (see Not checked); the rate over every Doubtful listing, the ones who played included, is not measured and would need a new registration. Small either way: Doubtful players rarely play.
- `reports/rules_detail.md` Part 2 still carries the old key-teammate wording at Page › Waivers. This job archived only the replaced CLAUDE.md line.
