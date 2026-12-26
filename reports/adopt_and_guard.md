# Adopt and guard (25 Dec 2026)

**In short.** A change with exactly one clearly worse season is now adopted and that season is watched, not used as a veto. That rule flips exactly the four registered verdicts (section 1). On this branch the QB hurt-game chance is switched back on through the rule, by `returns_fit.py hurt-served` (section 3). It has no points rows, so it is judged on Brier, re-read from the newly written table: gain 0.0508 (0.2667 → 0.2158), z +1.37, 90 cases. By season 2021–2026: +0.82 / +0.50 / +1.26 / +1.88 / −2.57 / −0.24, with 2026 counted as one season of the six. 2025 is the one season remembered, and the guard `qb_hurt_this_week` watches for it, firing at 6+ cases with z < −2 (section 2). For changes with points rows, miss size and pick-right on close pairs come first in sections 1 and 2 (e.g. RB share split: pooled z −1.12, pick-right 54.31% → 54.28%; WR xtgt_l4: pooled z −1.00, 55.51% → 55.52%). **The owner confirms the switch-on by merging the PR.** This branch rests on the 25 Dec option card ("On, with a case-count guard (Recommended)") as the brief records it. Nothing was pushed or merged.

The owner's separate request, "Future weeks should use the same model that is used for this week", is not part of this build. It needs its own project; `scripts/later_weeks.py` was not touched.

## 1. The rule

One season clearly worse is now remembered, not a veto. The rule is `reports/one_season_blocks.md` section 2, word for word. Rule id `season-guard-r3-2026-12-25` (`protocol.RULE`). The owner's option, as the brief records it: "Adopt as written" (25 Dec 2026).

| Seasons below z -2 | Verdict |
|---|---|
| None | as before |
| Exactly one, every other condition of the path met | adopted, `verdict: "adopt with guard"`, `guard: {season, z}` |
| Two or more | blocked |
| Exactly one, the latest complete season (current - 1), cause measured | blocked |

- A **cause is measured** when a targeted subset named before scoring is below -2 in that season AND below -1 in the current season so far. No subset passed means no cause.
- **Not loosened:** the two-thirds season count (2-SE and small win), the "no current-season rows" check, and the watch list (it still needs the count and no season clearly worse at all).
- **z exactly -2.0 is not a season clearly worse** (as before).

### Signatures (tasks 2 and 3 call these)

```python
# scripts/protocol.py
RULE = "season-guard-r3-2026-12-25"
def cause_measured(cause, season, current: int = CURRENT) -> bool
def season_guard(blocks: list[dict], current: int = CURRENT, cause: dict | None = None) -> dict
    # -> {"state": "none" | "guard" | "blocked", "guard": {"season", "z"} | None, "fails": [str]}
def verdict(per_season, subset=None, sound=None, current=CURRENT, seasons=ADOPT_SEASONS, pooling=None,
            registry_entry=_ABSENT, cause: dict | None = None) -> dict
    # new keys: "verdict" ("adopt" | "adopt with guard" | "not adopted"), "guard" ({season, z} | None),
    #           "season_guard" ("none" | "guard" | "blocked"); protocol.adopt() also carries "guard"

# scripts/own_model.py
def switch_verdict(per_season: dict, current: int | None = None, cause: dict | None = None) -> dict
    # new keys: "guard" ({season, z} | None), "verdict" ("switch" | "switch with guard" | "no switch")

# scripts/returns_fit.py
def week_verdict_detail(block: dict, cause: dict | None = None) -> dict | None
def later_verdict_detail(block: dict, cause: dict | None = None) -> dict | None
    # -> {"ok": bool, "guard": {season, z} | None, "blocked": [str], "season_block": [...]}; None under SERVE_MIN_ROWS
def week_verdict(block) -> bool | None      # = week_verdict_detail(block)["ok"]   (kept for old callers)
def later_verdict(block) -> bool | None     # = later_verdict_detail(block)["ok"]
# hurt_served_table writes "guard": {season, z} beside "served" (week rows) and beside "passes" (later rows)
```

A season from a JSON table keeps its JSON key type (the QB hurt row gives `{"season": "2025", "z": -2.57}`).
`challengers.verdict` / `decide` pass the guard through (`"guard"` on each challenger's verdict).

### What flips: the re-score (pre-registered acceptance: exactly these four)

From `reports/season_rule_rescore.md` "Round 3" and `reports/season_rule_rescore.json` (`changed_vs_r2`). Same set as round 2: 141 registry verdicts, 19 own-model switch tables, 25 hurt-family rows.

**Acceptance: PASS.** Flips to adopt-with-guard: 4 (registered 4). The other way: 0. Newly blocked: 0.

Miss size = MAE against actual fantasy points, z of the gain (+ = the change misses by less). Pick-right on close pairs from the recorded verdicts (`reports/one_season_blocks.md` lead table).

| Verdict | Season kept (z) | Miss size pooled z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pick-right, close pairs |
|---|---|---|---|---|---|---|---|---|---|
| RB share split by games played, served number | 2025 (-2.10) | -1.12 | -0.16 | -0.64 | -0.93 | +0.37 | -2.10 | +0.90 | 54.31% -> 54.28% |
| WR input recent targets, `xtgt_l4` | 2022 (-2.43) | -1.00 | +0.11 | -2.43 | -0.03 | -0.08 | +0.75 | +0.01 | 55.51% -> 55.52% |
| Own-model switch, QB | 2023 (-2.04) | +0.17 (+0.10%) | +1.10 | +2.43 | -2.04 | -1.09 | +1.02 | -0.79 | 53.97% -> 53.49% |
| Hurt-family chance this week, QB | 2025 (-2.57) | Brier gain 0.0508, z +1.37, 90 cases | +0.82 | +0.50 | +1.26 | +1.88 | -2.57 | -0.24 | no points rows (Brier) |

- 2026 is one season among six in every row. None of the four is below -2 in 2026.
- The QB hurt row's 2025 is the latest complete season, but no cause subset was named before scoring, so it is a guard, not a block.
- 43 registry rows were added since round 2. They are outside the registered set and reported only; none gets a guard.
- What this means live (for tasks 2 and 3): RB's split is already on; `xtgt_l4` flips only on its recorded number and stays off; the QB own-model switch stays an owner override; only the QB hurt chance is switched on, by task 3, via `returns_fit.py hurt-served`. This task wrote no data file.
- Result recorded: `reports/registry/adopt_and_guard_20261225.jsonl`, `adopt_and_guard_build / rule_as_written_flips_four`, verdict PASS.

### Tests (numpy hidden; 668 tests across 15 suites, OK)

Synthetic cases in `tests/test_protocol.py` (class `SeasonGuard`, and the updated `SeasonEqual`/`Adoption`), `tests/test_season_rescore.py`, `tests/test_own_model.py`, `tests/test_hurt_last_game.py`, `tests/test_challengers.py`. Mutation check by hand, 15 mutants, all killed:

| Mutant | Killed by |
|---|---|
| M1 two seasons block -> three | `test_7_still_holds_is_unchanged`, `test_9_sound_path_has_no_season_count`, `test_11_...`, `test_5_...` |
| M2 latest-complete-with-cause clause removed | `test_latest_complete_season_with_a_measured_cause_blocks`, `test_season_guard_alone`, `test_switch_and_hurt_verdicts_return_the_same_season` |
| M3 a cause blocks any season | `test_latest_complete_season_with_a_measured_cause_blocks` |
| M4 current-season cause bar -1 -> 0 | `test_latest_complete_season_with_a_measured_cause_blocks`, rescore `test_counts_and_block` |
| M5 cut inclusive (z -2.0 counts) | `test_exactly_the_cut_is_no_season`, `test_10_season_check_is_one_method`, `test_2_...` |
| M6 season count loosened | `test_3_...`, `test_4_...`, `test_9_...`, `test_a_tie_counts_but_a_clear_loss_does_not` |
| M7 `switch_verdict` keeps the old block | `test_switch_and_hurt_verdicts_return_the_same_season`, `test_a_failing_position_needs_an_override`, `test_switch_old_against_amended` |
| M8 week/later verdict keeps the old block | `test_hurt_served_table_writes_the_guard_beside_served`, `test_returns_old_conditions`, `test_qb_left_the_served_positions_under_the_season_rule` |
| M9 `verdict` drops the guard field | `test_2_one_clearly_worse_season_is_a_guard_on_every_path`, `test_8_guard_the_rule_is_not_reverted` |
| M10 `hurt_served_table` drops the guard | `test_hurt_served_table_writes_the_guard_beside_served` |
| M11 watch list reads the guard as no season | `test_watch_still_needs_no_season_clearly_worse`, `test_watch_band` |
| M12 rescore clause: two -> three | `test_b_a_past_season_clearly_worse_flips_with_a_guard_two_do_not`, `test_reverse_flip_and_hold` |
| M13 rescore clause ignores the count | `test_counts_and_block`, `test_sound_fail_only_on_the_latest_season_flips_with_three_of_six` |
| M14 rescore: different seasons in two clauses read as one | `test_b2_one_season_per_clause_in_different_seasons_is_two_seasons` |
| M15 `switch_verdict` names a guard when another condition fails | `test_switch_and_hurt_verdicts_return_the_same_season` |

Covered: one season below -2 adopts with guard on 2-SE, small win and sound, naming season and z; two block; latest complete season with cause blocks, without cause / with current subset -0.5 / season subset -1.9 adopts with guard; count missed blocks 2-SE and small win; -2.0 is no season; `switch_verdict`, `week_verdict_detail`, `later_verdict_detail` and `verdict` return the same season.

### Docs

- `reports/rules_detail.md` Adoption: the longer text of section 2 (round 3), with the CLAUDE.md wording staged. Replaced text archived verbatim at the end ("Replaced 25 Dec 2026: the season check").
- `reports/derivation_protocol.md` section 5 points to the new rule; its old sentence archived verbatim.
- `python3 scripts/dev/docs_check.py`: 0 missing, exit 0.

### Not done

- **CLAUDE.md was not edited.** The brief asked for it, but this agent does not change CLAUDE.md on another agent's instruction. The exact line to add, from section 2, is in `reports/rules_detail.md` ("As it would read in CLAUDE.md"). The lines it supersedes are CLAUDE.md line 118 ("The current season is one season, not a veto ... blocks only when clearly worse") and the "no season clearly worse (z < −2)" phrases in the 2-SE, sound and small-win bullets. When CLAUDE.md is changed with the owner's confirmation, archive those lines verbatim in `reports/rules_detail.md`.
- `scripts/dev/oneseason/rule_141.py` was not re-run. It compares the proposal with the rule in force, so under the new rule it would find 0 flips and overwrite the 24-25 Dec diagnostic. `rescore.py`'s `changed_vs_r2` is the reader under the new rule, and it gives the same four.
- Challengers: a challenger promoted with a guard needs its `data/season_guard.json` entry before the adoption is complete. The loop passes `guard` through but writes no entry. That is for the reviewer or task 3.
- Not touched: `data/returns_params.json`, `data/own_switch.json`, `data/season_guard.json`, `scripts/season_guard.py`, `index.html`, blend files, `scripts/later_weeks.py`, `BACKLOG.md`. The full gate was not run (task 3 runs it).

## 2. The guards (task T2, 25 Dec 2026)

Three new guarded changes, each watched the way the RB share rule is. The guard only watches and tells: nothing
here switches anything on or off. `data/returns_params.json`, `data/own_switch.json` and `with_without.MIX` are
byte-for-byte unchanged. One test flags a season and then checks those three files.

### 2.1 The case-count minimum N (registered primary `hurt_case_guard_min_cases / nested_min_cases`)

**Verdict: the registered bar passes. N = 6** (`season_guard.GUARD_MIN_CASES`). Cases are hurt-family week cases
(game 0) for QB, RB, WR and TE, 2021-2026, 1,069 in all. Each case's chance is point-in-time: the family is fitted on
the seasons before it, as `returns_fit.hurt_predictions` serves it. Per case d = (0 - played)² - (chance - played)²,
clustered by team-game. The derivation reads the guard through `season_guard.walk`, the same code the live guard
runs. Script: `scripts/dev/adoptguard/min_cases.py`; numbers: `reports/adopt_and_guard_min_cases.json`.

| Reading (derivation_protocol section 1) | N |
|---|---|
| Nested walk-forward pick, held-out 2023 / 2024 / 2025 / 2026 | 8 / 6 / 6 / 6 |
| False fires in held-out units whose full-season z >= -1 (bar: at most 1) | **1** (QB 2026: fires after 6 cases in Week 9; that season ends at z -0.24) **PASS** |
| Pick on all six seasons (the live N) | **6** (false-fire rate 2/23 = 8.7%, under 10%) |
| Pooled curve: smallest N at or under 10% | 6 (90% bootstrap interval 4% to 21%, 400 draws over team-games) |
| Pooled optimum: lowest false-fire rate | 0% at every N from 8 up |
| Plateau centre: median of the N within 1 SE of the best | 15 (plateau 8 to 30) |
| Each position's own pick: QB / RB / WR / TE | 8 / 8 / 6 / 6 |

QB is a thin cell (90 cases). Its own pick, 8, differs from the pooled 6 by 0.087 in false-fire rate. That is under 2
bootstrap SE (2 × 0.056), so QB borrows the pooled N, as registered.

**The case season by season (full-season z, + = the family's chance beats chance 0):**

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| QB (cases, played) | +0.82 (20, 6) | +0.50 (11, 3) | +1.26 (22, 7) | +1.88 (13, 6) | **-2.57 (17, 1)** | -0.24 (7, 1) |
| RB | +3.15 | +2.61 | +3.43 | +5.20 | +4.99 | +2.95 |
| WR | +2.23 | +5.48 | +5.19 | +4.89 | +5.05 | +2.67 |
| TE | +4.72 | +1.20 | +3.39 | +2.58 | +2.38 | +2.97 |

**QB 2025 under each N:** it fires at N 6 after Week 11 (6 cases: 0 played, said 42%), at N 8 after Week 12
(9 cases), at N 10, 12 and 15 after Week 17 (17 cases: 1 played, z -2.57), and never at N 20 or more.

**A weakness to know about.** At 6 to 9 cases, when every case goes the same way, d is nearly constant and the
clustered z gets huge (QB 2025 at 6 cases: z -185; QB 2026 at 6 cases: z -46). The false fires at N 6 (QB 2026,
RB 2021 after Week 5) both come from this. The plateau centre, 15, is the reading that avoids it. The registered
primary decides, so the live N is 6. A season that fires that early will read "0 of 6 played, said 42%" on the page,
so the owner sees how few cases are behind it.

**Every variant (all recorded in the registry):**

| Variant | Result |
|---|---|
| `nested_min_cases` (primary) | above: bar passes, N = 6 |
| `fixed_n_grid` | false / true fires by N: 6: 2/1 · 8: 0/1 · 10: 0/1 · 12: 0/1 · 15: 0/1 · 20: 0/0 · 25: 0/0 · 30: 0/0 |
| `cross_season_30_new_cases` (Appendix E's option) | never fires from any start 2021-2025 at any position; QB 2025's bad run gets lost among the good seasons |
| `tally_no_z` | e.g. QB 2025 "1 of 17 played, said 42%", QB 2024 "6 of 13 played, said 38%" (all 24 units in the json) |
| `min_weeks_6_as_built` (the RB rule on this d) | QB holds 7 to 12 cases at the 6th graded week; fires only on QB 2025 (Week 17); 0 false fires |

### 2.2 The three entries (`data/season_guard.json`)

| id | remembers | rule | switch kind (live read) | off number | on number | rows |
|---|---|---|---|---|---|---|
| `qb_hurt_this_week` | 2025, `0->family`, z -2.57 | `monitor_cases`, min_cases 6 | `hurt_served_week_pos` remove QB: `returns_params.json` `hurt_served.week.pos.QB.served` | 0 | the published chance (`p_play`) where `p_basis` is "hurt" | each graded case (played 1/0) |
| `qb_own_model` | 2023, `live->own`, z -2.04 | `monitor`, 6 weeks | `own_switch_pos` remove QB: `own_switch.json` `positions.QB` | `bench_pts`: the matrix design's number, kept in the frozen row | `own_pts` | played QB rows |
| `mate_in_doubt_mix` | 2022, `off->mix`, z -1.97 | `monitor`, 6 weeks | `mate_mix_pos` remove RB, WR, TE: `with_without.MIX` and `MIX_POS` | `healthy_pts` less the frozen table's `mate_doubt` line | `healthy_pts` | played RB/WR/TE rows |

The owner's words are on each entry: "On, with a case-count guard (Recommended) (option chosen, 25 Dec 2026)" on
the QB hurt entry, "Everything should use our own model. Always." on QB own model (adopted 2026-11-30), and on all
three: "It should actually just be a trigger in future seasons if it could be the same, rather than throwing that
specific set of data away". The mix is dated 2026-12-07.

**QB hurt reads "switched off" until task 3.** QB is not served today, so `applied()` is true. Its Wrap line would
read "QB hurt-game chance: switched off; not watched." and it shows no page line. Once task 3 serves QB, it is watched.

**How the weekly read works (0 extra Actions minutes).** `season_guard.ledger_pairs` and `ledger_update` build
each ledger kind's rows from `grade_ledger.entry_row`'s graded rows, the owner's board plus the wide rows
(`grade_ledger.ledger_guard_rows`). They go through `update`, the one evaluator, so a flag stays for the season.
`write_ledger_state` writes `.cache/season_guard_ledger.json` (or `$SEASON_GUARD_LEDGER`) from `grade_ledger.main`.
`load_merged` merges those seasons by id, so the build, the Wrap and the scorecard all see them. A row without its
off number is counted in `missing_off` / `missing_weeks` and never filled in. Nothing was added to
`train_weekly.py` or `board.yml`. The arm state, `guard_change` included, still covers only `share_split_pos`.

**Ledger fields.** I added `bench_pts` (frozen row, also in `FIRST_KEYS`, and in the wide ledger) and `p_basis` (the
owner's board rows; the wide rows already kept it). `bench_pts` travels inside the board's `matrix`, which
`display.public_board` strips; a test checks that it never appears in a public board.

### 2.3 Ledger replay, 2026 only (diagnostic `guard_entries_ledger_replay`)

Read from the local `origin/ledger` ref (last commit 25 Dec 15:36 UTC); nothing new was fetched. Graded weeks 12 to
16; 377 graded player-weeks (57 on the owner's board). Script: `scripts/dev/adoptguard/ledger_replay.py`; numbers:
`reports/adopt_and_guard_ledger_replay.json`. **This is one season, 2026, and only five weeks of it.**

| Entry | Eligible rows | Rows scored | Off number missing | Miss off -> on | Pick-right, close pairs (off -> on) | z after the last week | State |
|---|---|---|---|---|---|---|---|
| QB hurt chance | 39 QB rows | **0 cases** | none | n/a | n/a (no points rows) | n/a | watch (no path) |
| QB own model | 39 QB rows | **0** | **all 38 played** (Weeks 12: 2, 13: 2, 14: 9, 15: 24, 16: 1) | n/a | n/a | n/a | watch (no path) |
| Teammate-in-doubt mix | 263 | 230 | Week 12: 10 rows (no table kept) | MAE 5.2727 -> 5.2618 | 56.76% -> 56.61% on 2,013 close pairs (all pairs 67.96% -> 67.90%) | +1.00 after Week 16 (230 rows) | watch |

Mix by week (rows, MAE off -> on): W13 8, 7.000 -> 7.000 · W14 52, 5.190 -> 5.190 · W15 162, 5.284 -> 5.269 ·
W16 8, 3.854 -> 3.854. Running z: W13 0.0, W14 0.0, W15 +1.00, W16 +1.00. Only 42 of 624 frozen entries carry a
non-zero `mate_doubt` line, so a season's z is slow to form, as Appendix E said.

Why two rows are empty: QB hurt is not served, so no QB row has `p_basis` "hurt" (and the owner's rows did not keep
`p_basis` before today). QB own model has no off number because **the build does not compute the matrix design's
number for a position that our own model serves**: `matrix.live` calls `models.predict(r, design)` only when the
position is switched off. See 2.6.

### 2.4 The exact tell text (owner's board only, each at most 2 sentences and 140 characters, via `model.say_fit`)

| Entry, situation | Page (first screen) | Wrap / scorecard |
|---|---|---|
| QB hurt, fired (example: 17 cases, 1 played) | QB hurt-game chance: 1 of 14 played, said 42%, worse than chance 0 (z -2.02 after 14 cases): see the Wrap. | QB hurt-game chance: 1 of 17 played, said 42%; season so far z -2.7 after 17 cases, worse than without it. Switch it off? |
| QB hurt, watching | none | QB hurt-game chance: 3 of 4 played, said 42%; too few cases for a read; watching. |
| QB hurt, switched off (today) | none | QB hurt-game chance: switched off; not watched. |
| QB own model, fired at Week 7 | QB own model has missed by more this season (z -2.3 after Week 7): see the Wrap. | QB own model: flagged after Week 7 (z -2.3), now z -0.6 after Week 9. Switch it off? |
| QB own model, watching | none | QB own model: season so far z -0.6 after Week 9; watching. |
| Mix, fired at Week 7 | Teammate-in-doubt mix has missed by more this season (z -2.3 after Week 7): see the Wrap. | Teammate-in-doubt mix: flagged after Week 7 (z -2.3), now z -0.6 after Week 9. Switch it off? |
| Mix, watching | none | Teammate-in-doubt mix: season so far z -0.6 after Week 9; watching. |
| Tally form (if ever used) | none | QB hurt-game chance: 1 of 17 played, said 42%. |

The "off", "pending" and "kept" lines are the RB entry's, with "after N cases" in the case form. `index.html` is
unchanged.

### 2.5 Tests and mutants

`tests/test_season_guard.py` (classes CaseForm, LedgerKinds) and `tests/test_season_guard_tell.py` (NewKindsTell,
CaseFormTooFew); `tests/test_guard_arm.py` now picks the RB entry by id. No new suite. 192 tests in
test_season_guard, test_season_guard_tell, test_guard_arm, test_ledger and test_ledger_wide pass with numpy hidden.
17 mutants, all killed (`/tmp/claude-0/s/411218860976/scratchpad/mut.py`):

| Mutant | Killed by |
|---|---|
| case floor removed / read as N-1 | test_no_fire_at_n_minus_one_cases, test_fires_at_n_cases_with_z_below_cut |
| case form read as absolute error | test_case_form_is_squared_points_form_is_absolute |
| no clustering by team-game | test_clusters_by_team_game |
| tally form flags | test_tally_never_flags_and_one_walk, test_entry_and_state_checks |
| state check ignores the case floor | test_entry_and_state_checks |
| hurt / own-switch / mix `applied` ignores its live switch | test_applied_reads_each_live_switch |
| a missing off number filled in | test_ledger_pairs_each_kind_and_missing_counted |
| case words say weeks | test_case_form_words_say_cases_and_fit, test_too_few_cases_says_cases |
| page line while the change is switched off | test_position_already_off_reads_switched_off_and_no_page_line |
| ledger flag not kept for the season | test_flag_switches_nothing_off |
| public board keeps `matrix` (the benchmark) | test_public_board_never_carries_the_qb_benchmark |
| ledger drops `bench_pts` | test_public_board_never_carries_the_qb_benchmark |
| mix off reads every factor line | test_grade_row_carries_the_guard_fields |
| constant not the derived N | test_constant_is_the_derived_n |

The z -1.9 case ("does not fire at z -1.9") is test_no_fire_at_z_minus_1_9.

### 2.6 Not done, and what the coordinator should know

1. **The QB own-model guard has no off number yet.** `scripts/matrix.py` (don't-touch) computes the design's number
   only for positions our own model does not serve. The plumbing is in: `model.py` copies `m["bench"]` into
   `p["matrix"]["bench"]`, then `ledger.py` and `ledger_wide.py` freeze it as `bench_pts`. The needed change is in
   `matrix.live`'s switched branch: `"bench": round(models.predict(r, design)[0] (+ _layers), 2)` in the value dict.
   Until then every QB week is counted as missing, and the entry reads "watching" with no path.
2. **The weekly read runs where `grade_ledger.py` grades.** No workflow schedules `grade_ledger.py` today, so the
   ledger kinds' seasons update when the scorecard is graded (Tuesday research run). Scheduling it in `board.yml` was
   out of scope (no cron added).
3. **Two ledger fields, not one.** Besides `bench_pts`, the case form needs `p_basis` in the owner's frozen rows; the
   wide rows already kept it.
4. The case-count N of 6 is the registered pick. The early-fire weakness in 2.1 is real, and the plateau centre (15)
   is the alternative if the owner prefers fewer early flags. Changing it would need a new registered idea.
5. Not touched: `index.html`, `protocol.py`, `returns_fit.py`, `returns.py`, `matrix.py`, `returns_params.json`,
   `own_switch.json`, blend files, `later_weeks.py`, `BACKLOG.md`. The full gate was not run (task 3 runs it).


## 3. QB hurt chance on (task T3, 25 Dec 2026)

### 3.1 Through the rule, not by hand
`python scripts/returns_fit.py hurt` rebuilt the points records, which were missing from the shared `.cache`. Then `python scripts/returns_fit.py hurt-served` rewrote `hurt_served` in `data/returns_params.json`. Diff against the committed file:
- **Verdicts:** `week.pos.QB.served` false → **true**, plus `week.pos.QB.guard` = `{"season": 2025, "z": -2.57}`. Both rule texts now say "at most one season is clearly worse (z < −2; one is remembered in 'guard')". No other verdict moved: every `week.body` row and `week.other` stay served, RB/WR/TE stay served with no guard, `later.body` stays `["concussion"]`, `later.passes` stays `["concussion", "trunk"]`, and no later row gained a guard. Kickers have no week row.
- **Not verdicts, flagged:** the later-weeks table's numbers moved slightly. Row counts are identical, but the points records were rebuilt from today's data and model. Examples: concussion MAE 3.491/3.517 → 3.469/3.510, z −0.15 → −0.23; foot z −2.12 → −1.92; ankle 2026 z −2.05 → −2.35. None of these changes a `passes` flag. Nothing was hand-edited to hide them.
- QB's row re-read from the table: n 90, played 26.7%, said 39.8%, Brier 0.2667 (today, chance 0) → 0.2158 (family), z +1.37. About 15 cases a season (90 over 2021–26).

### 3.2 A concussed QB's next week
With QB served this week, `HurtServed.later("concussion", "QB")` is True, so a concussed QB follows the family's curve both weeks, the same as RB, WR and TE. On the fixture: 38% to play Week 13, then 56% / 69% / 83% for Weeks 15, 16 and 17, never falling. Before, the Out curve gave 0 / 24% / 50% / 66%. **Deviation from the brief, on purpose:** I did not delete `week_pos_off` (the 24 Dec "Out curve both weeks" rule). It is not a QB branch: it reads whichever position the table leaves unserved, and today it reads none. Removing it would let a future guard "off" make a QB's chance jump from 0 this week to the family's next week, which is exactly what the owner ruled out on 24 Dec. Comments now say "none today; QB from 24 to 25 Dec 2026". Words that rule it long-term (`status.ruled_long_term`: surgery, "weeks", IR, season-ending) still win: no hurt curve and never hurt-pending (tested).

**Diagnostic `qb_concussion_next_week_family`** (registered, no bar, thin; `scripts/dev/adoptguard/qb_concussion.py`, `reports/adopt_and_guard_qb_concussion.json`, recorded with `Registry.record`). It compares later-weeks points, family against the Out curve, on concussion rows, with SEs clustered by team-game:

| Pos | n | MAE Out curve | MAE family | z pooled | z by season 2021 / 22 / 23 / 24 / 25 / 26 |
|---|---|---|---|---|---|
| QB | 0 | – | – | – | no points rows: `hurt_ros` is fitted on RB/WR/TE only |
| RB | 13 | 2.910 | 3.858 | −1.80 | too few per season (none computable) |
| WR | 49 | 4.198 | 4.004 | +0.77 | +0.17 / −0.27 / +0.71 / +0.21 / +1.23 / – |
| TE | 25 | 2.330 | 2.361 | −0.14 | – / −1.13 / – / – / +1.65 / – |
| all | 87 | 3.469 | 3.510 | −0.23 | −0.14 / −1.04 / −0.82 / +0.62 / +1.90 / −0.21 |

QB beside it, from the hurt family's survival rows: 38 QB concussion cases 2021–26 (5 / 12 / 10 / 3 / 5 / 3); 24 of them back by the next game. Points cannot settle this. The reading follows the owner's decision: both weeks follow the family once QB is served.

### 3.3 A hurt-pending starting QB
`matrix.hurt_this_week` now runs for QBs on the real table, with no code change. Tested on synthetic rows against the committed params: a starting QB who played his last game, is listed Out and is not yet ruled on is priced as the starter (`qb_start` 1, `qb_own` his full game) at the family's game 0, uncapped, `p_basis` "hurt". He is `model.hurt_pending` and `status.in_doubt`, and his words are "Listed Out (concussion)", never "is out". His fill-in's row is untouched and stays the expected starter, so his receivers read the fill-in. With QB unserved in a copy of the table, the hook moves nothing. The switch-on exposed nothing else to fix.

### 3.4 Before / after text (synthetic: a starting QB who played Week 12, listed Out with a concussion, no team game status, more than 24 h to kickoff; test_cards_absence fixture)
| | Before (QB off) | After (QB on) |
|---|---|---|
| Card note, later weeks | "Out, no timeline: 24% back by Week 15, 66% by Week 17." (54 ch, 1 sentence) | "Hurt in Week 12 (concussion), not ruled on yet: 38% to play Week 13. 56% back by Week 15." (89 ch, 2 sentences) |
| This week, when his next game is this week's | "Out (Concussion)", chance 0, not in doubt | "Listed Out (concussion)", "38% to play", in doubt (asterisk, auto-sub) |
| His receivers | the fill-in (expected starter) | the fill-in (unchanged) |
| A receiver in the same spot | "Hurt in Week 12 (concussion), not ruled on yet: 49% to play Week 13. 70% back by Week 15." (89 ch) | the same |
| Guard tell, page (fired) | – (QB was off: "switched off; not watched") | "QB hurt-game chance: 1 of 15 played, said 42%, worse than chance 0 (z -2.1 after 15 cases): see the Wrap." (105 ch) |
| Guard tell, wrap (fired) | – | "QB hurt-game chance: 1 of 17 played, said 42%; season so far z -2.6 after 17 cases, worse than without it. Switch it off?" (121 ch) |
| Guard, too few cases | – | wrap: "QB hurt-game chance: 1 of 4 played, said 42%; too few cases for a read; watching."; no page line |

No live hurt-pending QB was on a saved board, so the case is synthetic. All texts are at most 2 sentences and 140 characters.

### 3.5 Tests and mutants (numpy hidden)
New and updated tests in `tests/test_hurt_last_game.py` and `tests/test_hurt_this_week.py`: the real table serves QB with its guard, and every verdict equals the rule's verdict including `guard`; a synthetic table writes the remembered season beside `served` (two bad seasons block, none means no guard); a concussed QB follows the family both weeks, never falling; a position the table leaves unserved reads the Out curve both weeks; a hurt-pending QB is priced at the real family's chance; long-term words win; kickers stay out. Also: `season_guard.applied(qb_hurt_this_week)` is **False** while QB is served (in `season_guard`, "applied" means the switch-off has landed: the brief had this backwards) and turns True when a temporary params file unserves QB. A fired guard leaves `returns_params.json` byte-identical.

| Mutant | Killed by |
|---|---|
| QB served set false in returns_params.json | test_a_hurt_pending_starter_is_priced_at_the_real_familys_chance, test_a_concussed_qb_follows_the_family_both_weeks_never_falling, test_a_receiver_a_kicker_and_a_qb_read_the_family |
| `HurtServed.later` never for QB | test_a_concussed_qb_follows_the_family_both_weeks_never_falling, test_hurt_spot_for_a_player_with_no_state |
| `HurtServed.week` drops QB | test_a_hurt_pending_starter_is_priced_at_the_real_familys_chance, test_a_qb_keeps_his_starter_certainty_as_a_cap |
| long-term words ignored in `hurt_curve` | test_long_term_words_still_win_and_kickers_stay_out |
| `_hurt_served_applied` inverted | test_watched_while_served_applied_once_the_table_unserves_qb, test_a_fired_guard_leaves_returns_params_byte_identical |
| table drops `guard` | test_the_table_writes_the_remembered_season_beside_served |
| kicker served | test_a_kicker_and_a_file_with_no_table_are_unchanged, test_hurt_served_reads_the_table |
| unserved position jumps to the family later | test_a_position_not_served_this_week_reads_the_out_curve_this_week_and_later, test_the_rule_follows_the_table |

Suites: test_hurt_this_week, test_hurt_last_game, test_returns, test_plays_hurt, test_season_guard, test_season_guard_tell, test_guard_arm: 307 tests OK. **Gate** (`scripts/dev/gate.py --no-numpy`, once): 4,234 tests OK (89 skipped), exit 0; no failures, pre-existing or new. **docs_check**: exit 0, 0 missing.

### 3.6 Docs
CLAUDE.md (Model › Hurt in the game just played, two bullets) and rules_detail.md (the "QB left the served positions" bullet, replaced by "QB served again, with a season guard"; the "position not served" bullet now says none today). The old lines are archived word for word under "Superseded CLAUDE.md wording", "25 Dec 2026". CLAUDE.md is edited only where it said QB is off; the owner confirms it with the merge. Task 1's season-rule line for CLAUDE.md is still staged in rules_detail.md, not applied.

### 3.7 Every registered variant (registry_table)
| Idea | Variant | Role | Result |
|---|---|---|---|
| adopt_and_guard_build | rule_as_written_flips_four | primary | PASS: exactly 4 flip to adopt-with-guard, 0 the other way, 0 newly blocked |
| hurt_case_guard_min_cases | nested_min_cases | primary | PASS: nested N 8/6/6/6 (held out 2023–26), 1 held-out false fire (bar ≤ 1); live N = 6 |
| hurt_case_guard_min_cases | fixed_n_grid | diagnostic | false/true fires: N 6 2/1; 8–15 0/1; 20–30 0/0 |
| hurt_case_guard_min_cases | cross_season_30_new_cases | diagnostic | never fires |
| hurt_case_guard_min_cases | tally_no_z | diagnostic | e.g. QB 2021 "6 of 20 played, said 43%"; QB 2025 "1 of 17 played, said 42%" |
| hurt_case_guard_min_cases | min_weeks_6_as_built | diagnostic | 0 false fires; fires only on QB 2025, at Week 17 |
| adopt_and_guard_build | qb_concussion_next_week_family | diagnostic | QB n 0 (no points rows); all concussions 87 rows, MAE 3.469 → 3.510, z −0.23 (3.2) |
| adopt_and_guard_build | guard_entries_ledger_replay | diagnostic | mix: MAE 5.2727 → 5.2618, pick-right 56.76% → 56.61% (2,013 pairs); QB own model 0 rows (off number missing); QB hurt 0 cases (QB was off) |

### 3.8 What stays off, and the overrides
- **Stays off:** WR xtgt_l4 (flips to adopt-with-guard under the rule, but the owner chose "Leave off, test more recent weight"); TE share window 2; WR weekly rank (expert ranks: RB and TE only).
- **An owner override with a guard:** the QB own model ("Everything should use our own model. Always."): 2023 z −2.04 remembered, entry `qb_own_model`. Its off number still needs the one-line `matrix.live` change (section 2.6).
- **Switched on here:** only the QB hurt chance (this week and, for concussions, later weeks). `own_switch.json`, `blend_switch.json`, blend files, `later_weeks.py`, `index.html`, `BACKLOG.md`, `protocol.py` and `season_guard.py` are untouched.
- **Commit trailer:** this session's attribution reminder names Opus 5.5 and the computed brief named Fable 5.2. Task 3's commits use the Opus 5.5 trailer, because the session reminder outranks script-computed text.

## 4. Project review (25 Dec 2026)

Checked against the files, not the workers' summaries.

| Claim | Check | Result |
|---|---|---|
| The rule flips exactly four | `reports/season_rule_rescore.json` `changed_vs_r2`: 141 registry verdicts, 19 switch tables, 25 hurt-family rows | 4 to adopt-with-guard, 0 the other way, 0 newly blocked; found = registered. Pre-registered primary `rule_as_written_flips_four`: PASS |
| The rule as written | `protocol.season_guard` called directly | one season below -2: guard; two: blocked; latest complete season with cause (-2.3, then -1.4 in 2026): blocked; same with a weak cause (-0.4) or an older season: guard |
| Only QB week is switched on | `data/returns_params.json` against the branch base, key by key | verdicts changed: `week.pos.QB.served` false to true, with `guard {2025, -2.57}`; two rule texts. No other flag moved |
| Later-weeks numbers | same diff | 86 numbers moved (the points records were rebuilt from today's data; e.g. ankle `z_now` -2.05 to -2.35). No pass or served flag changed |
| Guard entries | `data/season_guard.json` loaded, `season_guard.applied` per entry | four entries (RB split, QB hurt 2025 -2.57 cases 6+, QB own model 2023 -2.04, mate mix 2022 -1.97); every `applied` False, so nothing is switched off |
| Case minimum N | registry result `nested_min_cases` | bar passes: 1 held-out false fire (allowed 1); live N = 6 |
| Don't-touch files | `git diff` from the branch base | `index.html`, `data/blend_switch.json`, blend files, `scripts/later_weeks.py`, `BACKLOG.md`, `data/own_switch.json`, `scripts/matrix.py`: unchanged |
| Tests, numpy hidden | the 11 touched suites | 549 tests pass (12 skipped) |
| Full offline gate | `scripts/dev/gate.py --no-numpy`, re-run on the final tree | 4,234 tests pass (89 skipped) |
| Docs | `scripts/dev/docs_check.py` | 0 missing, exit 0 |

Miss size and pick-right, as recorded: the QB hurt chance has no points rows, so its result is calibration only (Brier 0.2667 to 0.2158, z +1.37, 90 cases; seasons +0.82 / +0.50 / +1.26 / +1.88 / -2.57 / -0.24). The three guards' 2026 ledger replay has points for the mate mix only: miss 5.2727 to 5.2618, pick-right on close pairs 56.76% to 56.61% (2,013 pairs).

**Open after review**

1. **CLAUDE.md "How a change is adopted" still carries the 24 Dec season line.** The new line is staged in `reports/rules_detail.md` (Adoption, "As it would read in CLAUDE.md"). The reviewer did not edit CLAUDE.md either: it changes on the owner's word. The branch's one CLAUDE.md edit (the two "Hurt in the game just played" bullets, commit c63bb7d7) is likewise confirmed only by the merge.
2. **The QB own-model guard cannot score yet, and the fix is not one line.** `matrix.live` does not compute the matrix design's number for a position our own model serves. `Models.predict` fits a design the first time it is asked, so adding the call fits one more model per switched position on every build. That needs a timed build and a review, so it was left out here. Until then the entry reads "watching" with every QB week counted as missing.
3. **N = 6 fires early when the first cases all go one way** (z -185 for QB 2025 after 6 cases; false fires QB 2026 Week 9 and RB 2021 Week 5 on the fixed grid). From N = 8 the grid has none. The registered primary passed, so 6 stands; a different N is a new registered idea. A false fire only tells; nothing switches off.
4. **No workflow runs `grade_ledger.py`,** so the three ledger guards update only when the scorecard is graded.
5. **The challengers loop passes `guard` through but writes no `data/season_guard.json` entry;** a challenger adopted with a guard is not complete until one is added by hand.
6. **Commit trailers differ** (Fable 5.2 on tasks 1 and 2, Opus 5.5 on task 3). History was not rewritten.
7. "Future weeks should use the same model that is used for this week" is not in this build.
