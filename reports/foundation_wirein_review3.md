# Foundation wire-in: third review (S1, S2, N1, N4 fixes)
6 Dec 2026. Commits 7feb1d0, 7d385f0, 3c267f0, 24c9c5e on `claude/foundation-p5`. I didn't change any production code. The experiments ran on copies under `.cache/blend/rev3/`.

**Verdict.** It's OK to open the PR with the switch off: no blocker. Fix the three should-fix items (SF1–SF3) before switch-on.

## Blockers
None.

## Should fix before switch-on

**SF1. The mean test can false-trip on clean data.** `scripts/blend_live.py:417`
- What I found: live 2026 Week 13 rows (clean, ranks added) put TE `a_room_best_act_sh` **6.72 weekly SDs** from its profile. The bar is 10, and the worst week in history was 7.82, on the same column at WR.
- Why it happens: the profile SD comes from only 8 weekly means. For `act` share columns it is tiny (TE about 0.0026, WR 0.0039). Those means drift that much within a season: TE moved 0.109 → 0.127 from 2025 W2 to W5, about 6 SDs.
- Cost: a false trip sends TE to own_model with a page line. It's soft, but it's likely in a heavy-injury late-season week.
- How verified: ran `column_guard`'s three statistics on the live rows (`.cache/blend/rev3/margins.py`), and read weekly means from the matrix (`hist.py`).
- Fix: trip the mean test only when the shift is over 10 SD **and** over a relative floor, e.g. `0.25 × mean|x|`. ×2 and ÷3 are still caught (shifts of 100% and 67%). Re-run the 222-week history and the corruption table after the change.

**SF2. The guard is blind to a column stuck at one value, or half gone null.** `blend_live.py:394-425` and `:382`
- On saved Week 13 rows, both of these pass the column guard, the input guard and the output guard:
  - every value set to the week's median;
  - every other value nulled. The null-share rise is 0.5, under the 0.6 rule.
- Worst uncaught effects:

  | Corruption | Mean blend move | Largest single row |
  |---|---|---|
  | RB `ecr_wk_l` constant | 0.94 | 3.4 |
  | RB `ecr_wk_l` half null | 0.27 | 2.5 |
  | WR `p_target_share_h2` constant | 0.31 | 1.6 |

  I checked the output guard by hand on these: RB mad 1.36 against a band reaching 2.03, so it passes.
- Fix:
  - add a within-week dispersion statistic to `column_profile` (the mean of the weekly SDs), and trip when the live SD is under 1/3 or over 3× it;
  - for influential columns only, use a null-share rise of about 0.3.

**SF3. A fast build after a full build that refused every export adds a page line that contradicts the others.** `blend_live.py:782-822`
- Since S2, a full build with no usable export no longer writes `blend_facts_*.pkl`. It still writes an empty copy (`pos: []`).
- The next fast build then calls `load_fast_state`, fails, and warns: "Team news since the full build … reaches RB, WR and TE numbers only in part". That line sits next to "RB/WR/TE numbers use the earlier model". The project rules say advice must never contradict itself.
- This is a regression from S2: before it, the facts were saved even with no models.
- How verified: simulation with `load_models` refusing every position (`.cache/blend/rev3/s2sim.py`). The full build never loads rows, which is correct. The fast build's page shows both lines.
- Fix: in `_refresh_fast`, return `(models, why)` before the `try` when `models` is empty. Add a test.

## Notes

- **N-a. Holding own_model fixed in the influence scan is right for this week and next week.**
  - `_entry_blend` re-finishes every published row with that entry's own own_model number (`mem["champ"] = c[0]`). A row without one keeps own_model's value.
  - Corrupting the review's RB `snap4`, `om_shr`, `recent` and `om_b_kal`, and TE `om_lead`, with ×10, ÷100, ×2, ÷3, a sign flip, a constant, +2 SD or half null moves the blend by at most **0.086 mean (0.19 on one row)** with own_model held.
  - Re-scored through the champion member, the same corruptions move it 5–11 points. That movement is own_model's own number moving, so falling back to own_model wouldn't help.
  - Exception: the **neutral** kind scores the export's champion from the rows' legacy columns (`blend_live.py:719`, `champ={}`). There, such a corruption moves the later-weeks number by own_model-sized amounts, and the column guard doesn't see it. Those rows come from `fs_live.champion_rows` ("as the board makes them"), so own_model's own neutral number has the same fault. That's acceptable, but say so in the design notes.
- **N-b. The column guard checks only this week's rows.**
  - Next-week and neutral rows can't false-trip it, but a fault that only reaches next week's rows isn't caught.
  - The profile is built from history this-week rows, and live this-week rows are the same population: about 100–120 RB rows a week in history against 108 live.
  - Every player of the week is checked, including games already kicked off, on full and fast builds alike. So a small slate doesn't shrink the rows checked.
- **N-c. Rank columns.** They're checked after `add_ranks` on both paths (`ranked_rows`, shared with `healthy`).
  - When ranks are absent (an RB scrape older than 3 days, no provider, or the coverage fallback), they're None and the column is skipped below 20 values, so there's no trip. Verified with `now` moved to Tuesday, and by reading `add_ranks`.
  - The rank columns are now built twice per build, which costs a little time.
- **N-d. `_full` reads the column list from `on[0]`'s rows only** (`blend_live.py:760`). If that position has no rows, the `missing_cols` check is skipped for every position. This predates these commits. Use the first position that has rows.
- **N1 is verified.**
  - `add_guards` runs `check_coverage` before writing (`train_blend.py:983`); the test exists and passes.
  - For TE 2026 W13 into a copy of `data/models` (`n1.py`): the `guards` command's block equals the committed block (deterministic), and `fit`'s block equals the `guards` block. RB and WR follow from the same `guards()` call.
  - The CLI has no output directory for `guards`. It always writes `data/models`; I called `add_guards(out=…)` from Python instead.
- **N4 is verified.** `load_fast_state` requires the state's `build_id` to equal the copy's `saved_at`, and `_read_copy` already flags that timestamp over 30 hours (`apply` warns). The removed check read the same timestamp, so nothing is lost.
- **Switch off: the board is unchanged.** `apply` returns before `load_models` when no position is on, and `data/blend_switch.json` has all three off. The export edits touch only `guards`, which is read only when a position is on. `model.py`, `build_board.py` and `league_boards.py` are untouched. The other teams' boards reuse the shared Ctx result.

## Corruption table (saved 2026 W13 rows, ranks added; top 6 influential this-week columns per position)
Each cell gives the cases caught out of 6. Where some are missed, the parenthesis gives the largest mean blend move (points, own_model held) and the largest single-row move among the missed cases.

| Pos | ÷100 | ×10 | ×2 | ÷3 | sign flip | constant | +2 SD shift | half null |
|---|---|---|---|---|---|---|---|---|
| RB | 6/6 | 6/6 | 5/6 (0.17, 0.63) | 5/6 (0.19, 0.56) | 6/6 | 0/6 (0.94, 3.4) | 5/6 (0.25, 0.50) | 0/6 (0.27, 2.5) |
| WR | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 0/6 (0.31, 1.6) | 5/6 (0.10, 0.31) | 0/6 (0.18, 1.6) |
| TE | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 1/6 (0.09, 0.46) | 6/6 | 0/6 (0.10, 1.1) |

The four review RB columns and TE `om_lead` aren't profiled, and none of them trips. Their largest blend move is 0.086 mean and 0.19 on one row. The old input guard caught none of the 192 cases.

## Run vs read
- **Run:**
  - corruption grid (`corrupt.py`, `outg.py`);
  - live margins (`margins.py`);
  - history weekly means (`hist.py`);
  - S2 and fast-build simulation (`s2sim.py`);
  - TE `guards` into a copy, and `fit` equals `guards` (`n1.py`);
  - `tests.test_blend_live` and `tests.test_blend_model`: 132 OK.
- **Read:** diffs of all four commits; `apply`, `_full`, `_refresh_fast`, `_score`, `_merge_kind`, `_read_copy`, `load_fast_state`, `add_ranks`, `check_coverage`, `model.blend_values`.
- **Not repeated:** the 222-week history threshold scan (the builder's), and the full gate.
