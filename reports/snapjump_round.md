# Snap-jump round (7 Dec 2026)

Branch `claude/blend-fix2` (PR 66). Job: PR 66's CI full build (Mon 7 Dec, about 02:10 UTC) served the blend at WR and TE, but RB fell back to own_model. The next-week column guard tripped on one column:

```
RB column guard (next week): tripped [["om_b_snap_jump", "mean |x| 0.02275 vs 0.08423"]]
```

## Cause
At about 02:10 UTC on Monday of Week 13, nflverse had published the stats and the play-by-play for 24 teams' Week 13 games (stats `Last-Modified` 01:02 UTC). Three late sources still held only the Thursday game, KC v LA. They are snap counts (last published Fri 4 Dec 12:01 UTC), ffopportunity expected points and PFR advanced stats.

own_model builds its inputs from its own `History`. That code counted every game with stats as a played game, which is right by CLAUDE.md rule 3. It then read each late source game by game, and a missing record read as "no value":

- **`om_b_snap_jump` (RB input).** This is last game's snap share minus the mean of the 3 games before (`own_model.trend`). For next week's rows, the last game is the Week 13 game: it has stats but no snaps yet. Its share was `None`, so `b_snap_jump` was not computed, and `trend_fields` turned the missing value into **0**. 22 of 24 played teams were in this state, so the column's mean |x| fell from about 0.07–0.08 to 0.023, and the guard tripped. The guard was right: the column was wrong.
- **`om_b_snap_step` (RB, WR and TE input).** This is the snap share over the last 3 games against the earlier ones. Its last 3 included the unpublished game, so it averaged 2 shares and also moved that game out of the earlier set. The value was biased but not zero, and too small to trip the guard.
- **The matrix's role-window inputs, which own_model also reads.** These are `snap4`, `snap_x_imp` and `snap_slope` (snaps), `xfp` (expected points; also a QB input), and `yac`, `broken` and `drops` (PFR). Each averages the role window (the last 4 healthy games) and skips games that have no record. With the newest game unpublished, each read 3 games instead of 4. That is a shorter window rather than a null, which is why no guard tripped. The values were still not the ones training sees.

**Training never had this hole.** On every finished week each source has published every game, as shown below. The hole is live-only:
- next week's rows from Sunday night until the snaps come out;
- this week's rows from Tuesday to Friday, when the Week N+1 rows read Week N's stats before its snaps (Friday, as for Week 12).

The feature store's own columns were fixed for this in the next-week guard round (`features_store.AsOf.published`). own_model's inputs come from `own_model.History` and `matrix.week_rows`, so that fix did not cover them.

## Fix (at the source, general)
The rule is the one `AsOf.published` uses, applied per source:
- A played game counts as published by a late source if the source holds a record of that team's game, **or** of any later week. In the second case the source has caught up past the game, so a game with no record is a true gap.
- With no records at all, every game counts as published, which is the old behaviour.
- An input built from a late source reads only that source's published games.

Changes:
- **`own_model.History.snap_published(team, season, week)`**, new.
  - `History.__init__` records the team games the snap counts hold (`snap_tw`) and the latest (season, week) they reach (`snap_last`).
  - `trend()` builds `spast`, the games with published snaps. `b_snap_jump` reads its last 4 games from `spast`.
  - `b_snap_step` uses the same split as before (last 3 against the earlier ones this season, plus last season at `PREV_W`), now over `spast`. Before, it shared the stats-based split with `b_step`.
  - Where every game is published, `spast` is `past`, and both values are computed exactly as before.
- **`matrix.SourceWeeks`, `source_weeks(U, source)` and `source_window(U, source, prof)`**, new.
  - The role window as a late source sees it: the window's games that the source has published, topped up with his next healthy games of the season that it has (most recent first), back to the window's length.
  - `usage_form` uses it for `snap4` and `snap_slope` (`snap_x_imp` follows `snap4`). `week_rows` uses it for `xfp` and `_pfr_window`.
  - xfp and PFR records are keyed by player and week, so their team is the player's team in that week's stats.
  - `source_window` returns the role window object itself when nothing in it is unpublished.
- **Left unchanged:**
  - **`om_back` and `om_miss`.** Rule 3 counts a game with stats as played, and that does not change.
  - **A true gap**, meaning a published team game with no record for him (for example a name the join misses). It is still `None` or skipped, as before.
  - **A window that falls back on last season** (fewer than 4 healthy games this season). The top-up reads only this season, so such a window can end one game short while the source lags. That is rare and was not worth more code.
  - **`rz` and `gl`.** These come from play-by-play aggregates, which publish with the stats and are refetched every 3 hours. They are not a late source here.

## History is unchanged (proof)
- **own_model rows, row by row.** `scratchpad/sj/hist_diff.py` ran `own_model.add_fields` over every packed graded row (`calibrate.load_rows()`: 54,946 rows, 2020–2026 Weeks 2–12, 162 fields) twice in one process. One pass used HEAD's `own_model.py`, the other this branch's.
  - Result: **0 differing values.**
  - The snap inputs were really exercised: `om_b_snap_jump` is nonzero on 28,889 rows and `om_b_snap_step` on 30,133.
- **matrix rows.** In the shared cache, every team game with stats from 2020 to 2026 Week 12 counts as published by all three sources (`snaps`, `xfp`, `pfr`). `History.snap_published` agrees.
  - The only unpublished team games are the frontier: 14 teams in 2026 Week 13 (in this cache, which predates the 24-team stats file).
  - So `source_window` returns the role window itself on every graded row.
  - A live re-run of `matrix.week_rows` for 2026 Weeks 12 and 13 (HEAD vs branch) gives 0 changed values in any snap, xfp or PFR column, and 0 changed own_model numbers in Week 13.
- **No column added or removed.** The blend's feature lists and the H5 column pin are untouched (`TB.H5_COLS_SHA` passes in the numpy suite).

## Live check (the CI state, constructed)
- **The shared cache.** It had stats for only 16 teams in Week 13 (fetched Sunday 23:45). It shows the hole, but HEAD's guard didn't trip on it: mean |x| sits near 0.038, inside the band.
- **Rebuilding the CI state.** I copied the cache to a scratch snapshot (`scratchpad/sj/snap2`) and refetched into that copy only:
  - nflverse player and team stats: `Last-Modified` 01:02 UTC, 24 teams in Week 13;
  - the play-by-play file and its aggregates.

  Snap counts were still Fri 4 Dec on nflverse, so I didn't need to withhold anything. I touched the files to 02:43 and froze the clock at 02:45 UTC. Each build ran offline with the network blocked, in its own copy of the tree and the snapshot, through `scripts/dev/boards.py _run` with `FAST_BUILD` set, owner's board only. The shared `.cache/blend_live_*` and `blend_facts_*` were not written (their mtimes are still 00:47 and 00:48).

| Run | RB | WR | TE | Next-week column guards | Page warnings |
|---|---|---|---|---|---|
| HEAD, full build | **fell back** (no RB counts) | 182 / 203 next | 104 / 113 next | RB tripped: `om_b_snap_jump`, "mean \|x\| 0.02275 vs 0.08423", the CI line exactly | "RB numbers use the earlier model this build: its player data looks unusual" |
| this branch, full build | 105/105 this week, 123/123 next (E3+s / R3+s, E6+s) | 182/182, 203/203 | 104/104, 113/113 | all clean | none |
| this branch, fast build from that full build's state | served (same counts) | served | served | (this week's guards clean) | none |

**What moves live (same CI-state snapshot, `matrix.week_rows` and `matrix.live`, HEAD vs branch):**
- **This week (Week 13) on Monday:** nothing. 0 inputs changed, 0 of 508 values changed.
- **Next week (Week 14), 546 rows:**
  - inputs changed on the rows of teams whose last game has stats but no snaps, xfp or PFR yet:

    | Input | Rows changed | Mean \|change\| | Max \|change\| |
    |---|---|---|---|
    | `om_b_snap_jump` | 207 (RB 62) | RB 0.10 | 0.48 |
    | `om_b_snap_step` | 202 | about 0.05 | — |
    | `snap4` | 151 | about 0.02 | — |
    | `xfp` | 156 (17 QB) | about 1.0 | 5.3 |
    | PFR inputs | 58–69 | — | — |

  - RB mean |`om_b_snap_jump`| went from 0.0224 to 0.0727, against 0.071–0.073 on the finished weeks.
  - own_model's numbers moved for 200 of 565 players:

    | Position | Players moved | Mean \|change\| | Max \|change\| | Examples |
    |---|---|---|---|---|
    | RB | 58 | 0.49 | 1.88 | Shipley 4.56 → 6.44, Barkley 8.68 → 7.18, Jacobs 8.73 → 7.27 |
    | WR | 89 | 0.27 | 1.41 | |
    | TE | 43 | 0.08 | 0.42 | |
    | QB | 10 | 0.01 | 0.02 | xfp only |

  - These are own_model numbers. RB/WR/TE next week are served by the blend wherever its guards pass. own_model is the fallback and a blend member.
- **Tuesday to Friday:** the same for this week's rows (Week 14 reading Week 13's game) until the snaps, xfp and PFR publish. After that, every number is what it was before the fix, because each input reads the same games again.

## Other positions
- **QB:** its only late-source input is `xfp`, covered by `source_window` (10 next-week QBs move by at most 0.02).
- **K** (`om_k_ppa`, `om_k_imp2`, the K model) and **DEF** (`def_nq_late`, the DEF model): built from stats, play-by-play, the schedule and lines. They use no snap counts, expected points or PFR. `def_absences` and `def_components` read snaps but are display-only or switched off (`qb_proj.ABS_EXP = 0`).
- **WR/TE:** `om_b_snap_step`, `snap4`, `snap_x_imp`, `xfp` and the PFR inputs are all covered. `om_b_snap_jump` is computed for them too, but it isn't one of their inputs.

## Tests
- **`tests/test_own_model.py`** (in `OFFLINE_TESTS`):
  - `Backfield.test_unpublished_snaps_read_the_last_published_games`: a played game with stats but no snaps means the jump reads the previous published games. Another team's game in the same week does not publish his.
  - `Backfield.test_a_true_snap_gap_behaves_as_before`: a game the source has caught up past, a teammate-only record, and no snap counts at all all behave as before.
  - `Trend.test_snap_step_skips_a_game_without_published_snaps`: the snap step reads weeks 7–9, as week 10's row did, while the usage step still reads week 10.
  - On HEAD's `own_model.py`, all 3 fail.
- **`tests/test_matrix.py`** (in `OFFLINE_TESTS`): `LateSources.test_snap_share_reads_the_published_games` (`snap4`, `snap_slope` and the xfp window) and `LateSources.test_a_true_gap_keeps_the_window`.
- **Mutations** (`scripts/dev/mutate.py`), 4 of 4 caught:
  - windows ignore publication;
  - every game counts as published;
  - the jump reads all games;
  - a later week no longer publishes (true gap).
- **`python3 scripts/dev/gate.py --no-numpy`:** 2,380 tests OK (61 skipped).
- **With numpy** (venv, `OFFLINE_TESTS` + `TRAIN_TESTS`): 2,380 OK (4 skipped).
- `tests.test_challengers.UsageForm` passes a `Mock` Universe. `source_weeks` treats a Universe without dict data as "all published".

## Training implications
- **own_model fits and caches stay valid.** Rows are identical, so `FIELDS_VERSION` is not bumped and `own_model_rows.json.gz` keeps its signature.
- **The packed matrix rows (`rows_{s}.json.gz`) are identical.** So are the cached `matrix_rows_2026_*` for finished weeks.
- **The `bt` store and RB's walk-forward rows:** values are identical on every finished week, so the stored rows stay valid.
  - `fsg/champ.py` folds the source of `matrix.py` and `own_model.py` into the champion group's hash, so the next `features_store.py build` rebuilds that group. That costs time only; the values are the same.
  - Until the next training run, `blend_live` may log `registry_changed`, a warning by design and never a fallback. The after-builds showed no page warning.
- **The H5 column pin passes:** no column was added or removed.

## Not done
- CLAUDE.md is not updated, as the brief said. Rule 3, "Missed games", could add one line: a late source (snaps, expected points, PFR) reads only the games it has published, and a game it has caught up past without a record is a true gap.
- RB snap-jump history wasn't re-scored: values are unchanged, so there is nothing to score.

## Files changed
- `scripts/own_model.py`: `History.__init__` (`snap_tw`, `snap_last`), `History.snap_published`, `trend` (`spast`, `b_snap_step`, `b_snap_jump`).
- `scripts/matrix.py`: `SourceWeeks`, `source_weeks`, `source_window`; `usage_form` (`snap4`, `snap_slope`); `week_rows` (`xfp`, PFR).
- `tests/test_own_model.py`, `tests/test_matrix.py`. Both are already in `OFFLINE_TESTS`, so `board.yml` is unchanged.

## Review fixes (7 Dec 2026): the first approach is withdrawn
The independent review (`reports/snapjump_review.md`) found that the fix above was wrong for own_model. **It is withdrawn.** The sections above stay as a record of what was tried.

**Why it was withdrawn:**
- **The shifted windows were further from the truth.** In replays of Weeks 8, 10 and 12, own_model's numbers on the rows that moved were further from the complete-data numbers, at every position and in every week. The stale jump correlated only 0.18 with the true one, and its error (0.165) was larger than the error of serving 0 (0.120).
- **A returner got a jump from before his absence.** When his return game's snaps weren't out, the jump was read from his injury game, which training never serves. Jacobs (8.73 → 7.27) was that bug.
- **It only fixed the symptom.** The change restored the column's spread, which is what the guard checks. It did not make the inputs more accurate.

### What was reverted
- **`matrix.py`**: back to its state before the change (identical to main). `SourceWeeks`, `source_weeks` and `source_window` are removed. As in training, `snap4`, `snap_slope`, `snap_x_imp`, `xfp` and PFR `yac`/`broken`/`drops` skip a played game that has no record.
- **`own_model.trend`**: back to its state before the change. `b_snap_step` uses the stats-based split again. `b_snap_jump` reads his last 4 played games and is missing, so the row serves 0, when the last of them has no snaps.
- **Tests that pinned the reverted behaviour are removed**: `LateSources` in `tests/test_matrix.py`, and the three snap tests in `tests/test_own_model.py`.

### What was added
- **`own_model.History.snap_pending(gsis, season, week)`**: true when his last played game before the week has stats but its snap counts aren't out yet. It reuses `snap_published`: a team's game counts as published if the snap counts hold a record of it or reach a later week. With no snap counts at all, nothing is pending.
  - `add_fields` writes it on every RB/WR/TE row as `snap_pending` (`own_model.SNAP_PENDING_ROW`).
  - It is a flag, not a field. It is not in `NEW_FIELDS`, `FEATURES`, any export column list or the H5 pin, and `champion_version` is unchanged. A test pins this.
- **The blend's guards read the snap columns only on rows that can carry them** (`scripts/blend_live.py`):
  - `SNAP_PENDING_COLS = ("om_b_snap_jump", "om_b_snap_step")` lists the columns in one place, next to the `_null_base` rule.
    - On a pending row the jump is 0, the missing value.
    - The step averages 2 of its last 3 games and moves the third out of the earlier set.
    - `snap4` stays a 3-of-4 mean (a real snap share) and is read on every row, as before.
  - `mark_snap_pending` marks this week's and next week's store rows from the History the champion's rows were built with (`U._own_history`). It runs in both the full and the fast path (`_mark`), straight after the rows are built. A marking failure leaves the rows unmarked, so the guards behave as before, and writes a log note.
  - For these columns only, `column_guard` and `input_guard` leave marked rows out of every statistic, including the null share. A week with no marked row reads every row as before.
  - **Minimum:** `SNAP_PENDING_MIN = GUARD_MIN_ROWS` (20) unmarked rows. With fewer, the column is skipped (`pending_skipped` in the detail, plus a log line `"<pos> column guard (next week): om_b_snap_jump not judged this build: N of M rows wait for their last game's snap counts"`). A skipped column neither trips nor passes silently.
  - **No page line.** Pending rows are served "no jump", which is the honest neutral value and the one training serves for a game without his snaps. Every other column is still judged. A log line per position and kind gives the count of marked rows.
- Thresholds, `features_store.py` and `fsg/*` are untouched. The feature store keeps its published rule, since its replay showed that rule closer to complete data.

### History is unchanged (re-proved)
- **own_model rows.** `own_model.add_fields` was run over all 54,946 packed graded rows (2020 to 2026 Week 12), once with main's `own_model.py` and once with this branch's (`scratchpad/sjfix/hdiff.py`).
  - Result: **0 differing values in any field.** The only new key is the flag, which is false on all 42,164 skill rows.
  - The jump was exercised: `om_b_snap_jump` is nonzero on 28,889 rows and `om_b_snap_step` on 30,133.
- **matrix.** `scripts/matrix.py` is byte-identical to main.

### Live check (the builder's CI-state snapshot `scratchpad/sj/snap2`, Monday 7 Dec 02:45 UTC, 24 teams' Week 13 stats in, snaps through Thursday)
**own_model, this branch against main.** Each tree ran on its own copy of the snapshot (`matrix.week_rows` + `matrix.live`).
- Weeks 12, 13 and 14: 0 of 554/487/546 rows changed an input, and 0 of 508 (this week) and 565 (next week) values changed.
- The fix now changes only how the guard reads the rows, not the numbers served.

**Builds** (offline, frozen clock, owner's board only; the shared `.cache/blend_*` files were not written):

| Build | RB | WR | TE | Guards | Page warnings |
|---|---|---|---|---|---|
| full | served: 105 this week, 93 pre-kickoff, 123 next | served: 182, 168, 203 | served: 104, 97, 113 | none tripped | none |
| fast, from that full build's state | served (same counts) | served | served | this week's guards clean | none |

- Marked next-week rows: RB 65 of 127, WR 96 of 205, TE 56 of 115.
- RB's next-week column guard judged `om_b_snap_jump` on the 62 unmarked rows and passed. On main, the same column tripped at "mean |x| 0.02275 vs 0.08423".
- RB next-week output guard: mean difference 0.274 and mean absolute difference 0.907, inside the band (−0.93..0.61 and ≤ 1.42).
- `registry_changed` is logged for RB, WR and TE, by design (the champion group's hash folds in `own_model.py`). It is never a fallback.

**Sanity check, RB next week (Week 14):** main's own_model fallback against the blend this branch serves. The fallback numbers are identical on both trees.

| Back | om_b_snap_jump served | om_back | own_model (main's fallback) | Blend (this branch) |
|---|---|---|---|---|
| Josh Jacobs (GB, returner; return game's snaps not out) | 0 (not −0.353) | 0 | 8.73 | 10.11 |
| Saquon Barkley (PHI) | 0 | 0 | 8.68 | 8.33 |
| Will Shipley (PHI) | 0 | 0 | 4.56 | 6.21 |
| Derrick Henry (BAL, snaps out) | 0.047 | 0 | 13.66 | 12.85 |
| Kyren Williams (LA, snaps out) | 0.023 | 0 | 8.44 | 10.91 |
| Bijan Robinson (ATL) | 0 | 0 | 16.15 | 17.11 |
| Chase Brown (CIN) | 0 | 0 | 10.41 | 11.26 |

The blend's numbers are recomputed from the full build's member copy with each back's own_model number as the champion member, as `_entry_blend` does. Jacobs, Barkley and Shipley now keep main's own_model numbers, not the withdrawn rule's 7.27, 7.18 and 6.44.

### Tests
- **`tests/test_matrix_pit.py` `LateSnaps`** runs through `matrix.week_rows` on the synthetic league. The live state has AAA's Week 8 snaps, expected points and PFR not out, and the other teams' out.
  - `snap4`, `snap_slope`, `xfp`, `yac` and `broken` read Weeks 5–7, not a topped-up Weeks 4–7.
  - The pending back serves jump 0 and is flagged; other teams' rows are not flagged.
  - A returner (hurt in Week 5, missed Weeks 6–7, back in Week 8 with no snaps) serves 0, never the Week 5 jump.
  - Each check has a complete-data control.
- **`tests/test_own_model.py`** `Backfield.test_a_last_game_without_published_snaps_is_pending` covers:
  - the flag;
  - no jump on a pending row;
  - another team's game, which does not publish his;
  - a true gap;
  - no snap counts at all.
- **`tests/test_blend_live.py` `SnapPending`** (10 tests):
  - Guard unit tests:
    - with most rows pending, the guard doesn't trip, and the same rows unmarked do trip;
    - a ×10 or ÷10 column among the unmarked rows trips;
    - with too few unmarked rows the column is skipped with a log note and no page line;
    - other columns read every row.
  - Through `apply` with a real History:
    - the full build marks next week's rows and serves the blend, and without the marks the same rows fall back;
    - a broken unmarked column trips;
    - with too few unmarked rows the column is skipped with a note;
    - the fast build marks this week's rows (the Tuesday-to-Friday state);
    - the input guard's skip is noted.
- **Mutations** (`scratchpad/sjfix/mut.py`): **17 of 17 caught.**
  - The review's three surviving ones, rewritten for the restored code as "read a topped-up window": PFR (R6), xfp (R7), `snap_slope` (R8).
  - The same for `snap4`, and the jump reading the last games that have snaps (the returner bug).
  - The flag: never pending, any team's game publishing the week, a later week no longer making a gap true, and `add_fields` not setting it.
  - The guards: marks ignored, no minimum, the rule applied to every column, the jump not listed, no marking on the fast path, on the full path or next week, and the input guard's skip not noted.
- **Gate and checks:**
  - `python3 scripts/dev/gate.py --no-numpy` passes: 2,388 tests OK.
  - With numpy (`OFFLINE_TESTS` + `TRAIN_TESTS`): 2,388 OK, with the H5 pin (`TB.H5_COLS_SHA`) passing.
  - `train_weekly` preflight on a copy of the `bt` store: Week 12 up to date, Week 13 todo.
  - Verify checks on the copy (`check_export` against a Week 13 build, `check_export_inputs`, `check_wf_inputs`) pass, and `blend_live.load_models` accepts all three exports.

### Notes
- **A Week N+1 Thursday game before Week N's Monday snaps** marks Week N's Monday teams as published, as the review noted. Their rows then count at jump 0 in the guard, which is a few rows and no worse than main.
- **A current-season snap file that is empty or failed** marks every current-season row as pending. The jump is then skipped with a note. That is the honest reading, and better than a jump from last season.
- **CLAUDE.md is not updated**, per the brief. Rule 3 could add one line: a row whose last game's snap counts aren't out serves no snap jump, and the blend's guard reads the snap columns only on rows whose snaps are out.
