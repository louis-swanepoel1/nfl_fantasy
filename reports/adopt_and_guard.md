# Adopt and guard (25 Dec 2026)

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
