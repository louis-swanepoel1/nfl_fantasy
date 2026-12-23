# Possible-keeper cut re-checked with the games fix on

Owner, 23 Dec 2026, option card on the keeper games fix: **"Re-check cut, then on"**.

| Question | Answer |
|---|---|
| Does `POSSIBLE_P` 0.35 still pass with the spread, the projection correction and the games fix all on? | **Yes, every leg** (z 0.5 to 1.6; bar −1). |
| Switch | `keepers.DERIVED_CARRY = True` (was off). `POSSIBLE_P` stays 0.35. |
| `CONTENDER_P` 0.25 | Unchanged in meaning: it reads `stash_odds`' draws at `sd_proj`, never `p_worth`, the spread or the cut. |
| `KPROJ_REST_B` 12.5 | Unchanged at `sd_proj` (optimum 12.5, 68% 8.75–16.25). **Open:** read with the spread on, the chance alone wants about 1–2.5 (section 4). |

## 1. What was run

- Pre-registered before scoring: `reports/registry/keeper_cut_recheck.jsonl` (idea `possible_p_carry`; primary
  `cut_035_games_on`). Scorer `scripts/dev/cutrecheck/cut_score.py`.
- Data: the keeper-bias replay (`kprep.pkl`: origins 2022–25, outcomes 2023–26, decision weeks 5, 8, 11, 14 and
  the season's end; 4,156 rows, 2,515 player-seasons) and stage 8's league bench rows (523 keepable rows, 36
  team-seasons, 2023–25). The same frames and legs as `research_keeper_proj_bias.md` section 5.
- Games fix: the wired form (games / his team's games; penalty 0 from the Week 11 decision on, 0.25 at Weeks 5 and
  8; floor 4), carryover rows refitted strictly before each origin with their own residual SD. The control
  reproduces the replay exactly.
- Chance: `p_worth` on the corrected projection (+12.5 under replacement, capped) at the in-season spread (c = 2).
- **Reference rule** (the one both earlier reports scored against): raw projection, `sd_proj`, cut 0.25.
  **Served rule**: what this branch served before the switch (spread + correction, cut 0.35, games fix off).

## 2. The legs at 0.35, all three on

| Leg | Against the reference rule | Against the served rule (games fix off) |
|---|---|---|
| Bench rows, points a team-season, pooled | **+0.7 ± 1.4 (z +0.5)** | −0.8 ± 0.9 (z −0.9) |
| by origin 2023 / 2024 / 2025 | +0.2 / −1.5 / +3.4 | +0.2 / −1.4 / −1.0 |
| 2025 origin | **z +1.0** | z −0.4 |
| Team-seasons with a changed row | **z +0.5** (18 team-seasons, 29 rows) | z −0.9 (12 team-seasons, 17 rows) |
| Rows held (reference 137, served 137) | 148 | 148 |
| Brier of worth keeping, pooled 2023–25 | **0.1650 → 0.1603 (z +1.6)** | 0.1601 → 0.1603 (z −0.3) |
| Brier, 2025 origin | z +1.3 | z +0.9 |
| Brier, rows at 10–50% | z +0.7 | z −0.5 |

- The primary (left column) passes every leg. The served rule alone scored +1.5 ± 1.3 (z 1.1) against the
  reference; the games fix gives back about half of that on bench rows (17 rows change, 11 more held) and is
  level on the Brier. Every leg against the served rule also clears −1, the closest at −0.9.
- The games fix was adopted on next-season points (MAE z 2.7) and the best-two choice (+4.8 a team-season with
  the correction, z 2.0; `research_carry_games.md`). The hold rule neither gains nor loses beyond noise.
- Calibration slope of worth on the chance, in season: reference 0.77, served 0.93, all three on 0.92.

## 3. The cut re-derived, all three on

| Cut | Points a team-season v reference | z | 2023 / 2024 / 2025 | 2025 z | Changed z | Rows held |
|---|---|---|---|---|---|---|
| 0.10 | −5.0 ± 5.5 | −0.9 | −8.9 / +16.9 / −22.9 | −2.6 | −0.9 | 427 |
| 0.20 | −2.6 ± 3.9 | −0.7 | −7.6 / +14.1 / −14.4 | −2.6 | −0.7 | 328 |
| 0.25 | −1.4 ± 3.2 | −0.4 | −7.2 / +12.5 / −9.4 | −2.0 | −0.4 | 265 |
| 0.267, the cost-ratio cut | (between 0.25 and 0.30) | | | fails | | |
| 0.30 | +0.0 ± 2.0 | +0.0 | −3.4 / +6.9 / −3.5 | −1.3 | +0.0 | 205 |
| **0.35** | **+0.7 ± 1.4** | **+0.5** | +0.2 / −1.5 / +3.4 | **+1.0** | **+0.5** | 148 |
| 0.40 | +1.2 ± 2.0 | +0.6 | −0.8 / −3.2 / +7.5 | +1.4 | +0.6 | 110 |
| 0.45 | +0.5 ± 2.6 | +0.2 | −0.7 / −6.2 / +8.3 | +1.3 | +0.2 | 62 |
| 0.50 | +0.8 ± 3.1 | +0.2 | −0.7 / −5.8 / +8.7 | +1.1 | +0.2 | 42 |

- **Cost ratio** (R3's method): cut* 0.27 (68% 0.16–0.39, 95% 0.04–0.51); without the games fix 0.25. It fails
  the 2025 origin (0.25 z −2.0, 0.30 z −1.3), as R3's 0.23 and the correction's 0.24 did.
- **Policy grid:** pooled optimum 0.40; 0.35 is 0.3 SE from it. Plateau (within 1 paired SE of the best): every cut
  from 0.10 to 0.60, so the grid still cannot pick one. Bootstrap pick 68% 0.23–0.50.
- **Nested picks:** grid 0.35 for 2024 (from 2023), 0.15 for 2025 (from 2023–24); cost ratio 0.33 and 0.06. Held
  out at the nested cost-ratio cut: −12.0 a team-season (z −2.1; 2025 z −2.7). Each season wants a different cut;
  a walk-forward cut is worse than a fixed 0.35.
- Passing every leg against the reference: 0.35, 0.40, 0.45, 0.50. 0.35 is the smallest that passes and the
  owner's choice, so it stays.
- This season's bench rows (no outcome yet), possible keepers at 0.35 before → after the games fix: Week 5
  4 → 6, Week 8 14 → 14, Week 11 9 → 11, Week 14 8 → 11 (of 51–56). Nobody leaves the list.

## 4. `KPROJ_REST_B` with the games fix on

| Reading (Brier of worth keeping) | Optimum | 68% | Nested 2023 / 24 / 25 / proposed |
|---|---|---|---|
| `sd_proj`, games fix off | 12.5 | 8.75–18.75 | 6.25 / 10 / 11.25 / 12.5 |
| `sd_proj`, games fix on | **12.5** | **8.75–16.25** | 2.5 / 8.75 / 10 / 12.5 |
| Spread on, games fix off | 2.5 | 0–6.25 | 0 / 0 / 1.25 / 2.5 |
| Spread on, games fix on | 1.25 | 0–5 | 0 / 0 / 0 / 1.25 |

- On the reading it was derived on (`sd_proj`), 12.5 is unchanged by the games fix: the games job's result.
- **Open, not caused by the games fix:** with the in-season spread on, the chance is best at a level of 1–2.5,
  and 12.5 is outside the 68% interval (Brier 0.0013 worse, 1.5 SE). The spread and the correction both lift
  the chance of players projected under replacement, so together they overshoot a little. The correction also
  fixes next-season points (+12 measured on those rows) and the best-two choice, which the spread does not
  touch, so it was not changed here. The test to register: the level picked on points MAE for the projection,
  and the chance reading the spread with a smaller level or none.
- Policy at 0.35 with each origin at its nested level: +1.0 ± 1.2 (z +0.8), 2025 z +1.3. Passes.

## 5. What changed

- `scripts/keepers.py`: `DERIVED_CARRY = True`, dated comment; `POSSIBLE_P` 0.35 with a re-check note.
- `tests/test_carry_games.py`: asserts the switch on and the cut; a new test reads the shipped params through the
  board's call with nothing patched (switch off → 2 failures). `tests/test_keeper_proj_bias.py` holds the games
  fix off (it tests the correction on synthetic params; the games fix reads its own shipped fit);
  `tests/test_draft_board.py` compares with the board's own call.
- `CLAUDE.md` Few games bullet; the replaced line is at the end of `reports/rules_detail.md`.

## 6. Limits

- One league for the bench rows: 36 team-seasons, 17 rows changed by the games fix at 0.35.
- 0.35 is a pass, not a derived value: the cost ratio (0.27) and the grid optimum (0.40) sit either side, and no
  cut is separable from 0.10 to 0.60.
- Replay early / late split is by decision week (5, 8 v 11, 14, end); live it is his team's games (8 or fewer).
- With the build's team games unset, the board reads games / 17 on the late fit (`carry_team_games` → None).
