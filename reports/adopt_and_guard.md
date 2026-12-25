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
