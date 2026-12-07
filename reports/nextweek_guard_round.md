# Next-week guard round (6–7 Dec 2026)

Branch `claude/nextweek-guard`, cut from main. Job: the blend fell back for RB, WR and TE on the full build of Sun 6 Dec 23:03 UTC (Actions job 146284472009) because every next-week column guard tripped.

## Cause
At 23:03 UTC on Sunday of Week 13, nflverse had published the **player and team stats and the play-by-play** for the Thursday game and the seven 1 pm games: 16 teams (stats `Last-Modified` 22:02 UTC).

Five other sources had not published those games yet, and only carried the Thursday game KC v LA:
- snap counts (last published Fri 4 Dec);
- usage expected points (ffopportunity, Fri 4 Dec);
- PFR advanced stats;
- NGS;
- ESPN QBR.

The feature store counts a game as played when it has a stats (S1) record. That matches CLAUDE.md rule 3, because the game is played and its stats are published. Each other source is then matched to that game by `game_id`, and a played game with no record of a source counted as "a game without that record" (player.py decision 1, team.py decision 1). The `l1` window ("last game") was therefore that game, and its snap share was null. So were its EP, PFR, NGS and QBR values: the rates had no denominator, the counts were 0, `l1_shr` sat at the prior, and `l4` averaged 3 games.

Next week's rows had a null `p_snap_offense_pct_l1` for 29–34% of players, against 0–0.25% in the training profile. The `l1` columns for EP, PFR, the team's PFR protection rates and `t_proe` jumped the same way. Those columns are not influential enough to be in the column guard, so they were wrong without anyone being told.

- **Training never had this hole.** History facts hold every source for every finished game, so a next-week row built at any build week, the midweek replays included, sees all sources of the build week together. Null share stayed at about 0, which is why the guard was right to call this a train/serve mismatch.
- **This week's rows (Monday night's DAL v SEA included) are not affected on Sunday.** A row never sees its own week's post-game records. Probe: this week's rows are identical with and without the fix (only `wind` moved between the two runs, from a newer forecast).
- **The same hole hits this week's rows midweek.** On Tuesday–Friday, the Week 14 rows read Week 13 stats before the snaps are published (Week 12's snaps came out on Friday). The fix covers this too, because it is the same mechanism.

## Fix (at the source, general)
- **`features_store.AsOf.published(source, game_id)`** says whether a source has published a game, as the view sees it:
  - yes if the view holds a record of that game, or a record of any game that kicks off later (the source has caught up past it);
  - no if it holds neither;
  - a game with no id or no known kickoff, or a source not indexed by game, counts as published.
  - It is memoised per as-of point.
- **`fsg/player.py`, decision 13:** a game a source hasn't published is not one of that source's games.
  - `l1` and `l4` read each quantity's last n games among those where every source it reads is published. S1 always is; a rate counts both of its sources.
  - `h2` and `h4` neither decay nor add that game for those quantities.
  - The memoised state is rebuilt once such a game gets published.
  - A source that has published a later game but lacks this one still means "no record" (decision 1, unchanged).
- **`fsg/team.py`, decision 1:** the same rule for the team's last-n windows (`l1`, `l4`, `l8`) over PFR, QBR, `def_game`, `proe_team`, the per-position stats, results and `pbp_team`. A per-source field table (`UNPUB`, `D_UNPUB`) marks the fields.
- **The guard is untouched.** It still trips on a genuinely null column: a test feeds it the same rows with one column nulled for 40% of them.

**Left as designed: `fsg/role.py`.** Play-by-play role shares deliberately null a window and flag `*_pbp_missing_*` when the play-by-play lags (design 3.4). The live loader refreshes the play-by-play whenever it lags the stats. If that refresh ever fails, those columns null out and the guard would trip. That is a residual risk, not this round's hole.

## Live check (Week 13, Sunday 23:30 UTC – Monday 01:30 UTC)
State: stats for 16 teams in Week 13, snaps only for KC v LA. The full board path is `scripts/dev/blend_check.py --switch on`; the scratch outputs live under the session scratchpad.

| Run | RB | WR | TE | Page warnings |
|---|---|---|---|---|
| main's code (before) | fell back | fell back | fell back | 3 "player data looks unusual"; next-week guards tripped as in CI (0.34 vs 0.00233 / 0.32 vs 0.0) |
| this branch, full build | 105/105 this week, 120/120 next | 182/182, 202/202 | 104/104, 113/113 | none; every column guard clean, every output guard inside its band |
| this branch, fast build from the saved state | served | served | served | none (`fast_rows` true) |

**Next-week feature rows (probe on the same facts, before vs after):**
- **Rows changed:** RB 88 of 114, WR 160 of 199, TE 87 of 113.
  - The changed columns are window columns only: about 73 `_l1`, 78 `_l4`, 12 each of `_h2` and `_h4`, and 4 `_l8`.
  - No season, last-season or career window changed.
  - Rows of teams yet to play change only in their opponent's `o_qbr_l4` and `o_qbr_epa_play_l4`.
- **Non-status null jumps over 0.08** went from 57/51/51 columns to 2 per position. The two left are `x_a_r_inj_shr`, built from statuses, which next week's rows lack by design, and `g_roof_closed_prior`; both were already like this before.

**Blend numbers, before (next-week guard bypassed) vs after.** These cover the 139 RB/WR/TE players whose own_model numbers were identical in both runs:
- **This week:** median and mean unchanged (2 players moved 0.01). The neutral-game number moved for 4 players, by at most 0.19; it is computed from this week's rows, and those 4 are the ones with a newer weather forecast.
- **Next week, teams that have played and been published:** 60 of 73 moved, mean |change| 0.17, maximum 1.24 points.
- **Next week, teams not yet played:** 15 of 50 moved, mean 0.006, maximum 0.06 (through the opponent's QBR window).
- **Largest next-week moves, all players:** McCaffrey 17.63 → 19.22; Bijan 15.81 → 17.05; Pollard 12.53 → 13.73. These are backs whose last-game snap and EP inputs had been empty.

`data/trade_values_history.json` was rewritten by the runs and reverted.

## Train/serve consistency
- **History rows are unchanged.** In 2019–26, whole-game holes are 17 NGS games (ngs_rush 15, ngs_pass 1, ngs_rec 1) plus the absent 2019 `proe_team` file. Every one of them has a later game published in its own week, so it still reads as "no record". The 2019 proe games give the same values either way.
- **Parity on finished weeks** (`fs_live.py parity`, new code vs the stored store built by the old code):
  - 2025 W10: no `p_`/`t_`/`d_`/`o_` column differs. The 33 differing columns are legacy champion columns that differed before this change.
  - 2024 W13: one row differs. It is a player whose position differs between the live universe and the store, unrelated to this change. Every other row is identical.
- **The weekly training job's row building does change in code** (player.py and team.py). Their group hashes change, so the next `features_store.py build` rebuilds the player and team parts for every season (cost only; values are identical on history).
- **Registry hash.** Until the next training run, the committed exports carry the old registry hash. `blend_live` logs `registry_changed: [RB, TE, WR]`, which is a warning by design, never a fallback, and the page showed no warning. The next `blend-train` run picks up the new hash.
- **Not done here:** nothing pushed to `blend-train`; the `bt` and `audit` worktrees were not touched.

## Next-week trip: fall back only next week? Decided: not now
- **The case for it is real.** This week's rows passed their own, stronger checks: the input guard on every column plus the column guard. Next week's rows contain a week of data that this week's rows don't read at all, so a next-week trip says nothing about this week's inputs.
- **It is not small, and doing it right needs more than one change:**
  - drop next week and the neutral-game numbers together, because later weeks are (next + neutral)/2 and mixing models there would be worse;
  - stop the fast path, which rescores the neutral numbers from the full build's copy, from restoring them;
  - record that state in the copy;
  - word the page line for "next week and later".
- **It would conflict.** That is three places in `blend_live.py`, which another agent is editing now.
- **Most of the reason is gone.** With the source fix, a next-week trip should now mean a genuinely broken column.
- **Recommendation:** a follow-up round after the `bt`/`audit` branch merges.

## Tests
- `tests/test_fs_unpublished.py`, new, in `OFFLINE_TESTS` (the deploy gate), 9 tests: `AsOf.published`; the last game reads the last game with snaps; a missing record in a published game stays null; once published the game counts; history-shaped rows are unchanged; the state is rebuilt when a game gets published; the guard passes the rows with the rule and trips without it; a truly null column trips; the team's last-n windows shift, while a hole behind a published game stays a hole.
  - With `AsOf.published` forced true (the old rule), 4 of the 9 fail.
- `tests/test_fs_team.py`: `test_proe_skips_a_game_without_its_record` updated. The fixture's newest game has no proe record and the source has none later, so under the new rule `l1` reads the game before it.
- `python3 scripts/dev/gate.py --no-numpy`: 2,332 tests OK. With numpy (venv): 2,332 OK.

## Files changed
- `scripts/features_store.py`: `AsOf.published`, `_kickoff_of`, `_last_kickoff` (new lines 338–381, inside `class AsOf`, before `report`).
- `scripts/fsg/player.py`: decision 13 (docstring), `UNPUB_SPARE`, `WTAG`, `F_DEPS`/`R_DEPS`/`K_DEPS`/`T_DEPS`, `_EW.add(u)` + `_add_masked`, `_State.unpub`, `_extend`, `_stale(view, ...)`, `_state`, `_last_n`, `_windows`.
- `scripts/fsg/team.py`: decision 1 (docstring), `_published`, `_metric_windows`, `rates`, `UNPUB`/`D_UNPUB`/`_unpub`, one line each in `team_games` and `def_games`.
- `.github/workflows/board.yml`: `tests.test_fs_unpublished` added to `OFFLINE_TESTS`.
- `tests/test_fs_unpublished.py` (new), `tests/test_fs_team.py`.
- **No change to** `scripts/blend_live.py`, `blend_model.py` or `fsg/champ.py`.
