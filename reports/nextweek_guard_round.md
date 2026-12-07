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

## Corrections (7 Dec 2026, after the review)
Two statements above are wrong (`reports/nextweek_guard_review.md`, S4):
- **Which store parts rebuild.** Not only player and team: `player`, `team`, `team_def` and `cross` all change hash in this round (`cross` folds in player.py). After the review fixes below, `role` and `role_team` change too, so the next store build rebuilds six groups.
- **"The live loader refreshes the play-by-play whenever it lags the stats."** That was true only across weeks. The loader compared weeks, so once the file held a week's Thursday game it counted as caught up until the next week's stats arrived. Sunday's games then read as having no play-by-play all week, and `fsg/role.py` nulled every window holding one. The section "Left as designed: `fsg/role.py`" therefore understated a live hole. The fixes below close it.

## Review fixes (7 Dec 2026)
These fix the review's should-fix findings S1–S4. History rows are unchanged.

### S1. Play-by-play within a week
- **(a) Game-level refresh** (`fs_facts_pbp.py`, decision 7b).
  - With `fetch`, the current season's file is refetched when the stats hold a game it lacks (`missing_games`, `stats_games`). Before, it was refetched only when its last week was behind.
  - There is at most one attempt every `REFRESH_AGE`, now 2 hours (was 6). The attempt time is kept in `.cache/play_by_play_{season}.refresh.json`, beside the file in the cache root. The Actions data cache, which every build saves, carries both.
  - If a download brings the same bytes (nflverse hasn't published yet), the old modified time is put back. The role cache key, the season's pass and the store's stamps then stay as they were. So a lagging build costs one ~12 MB download every 2 hours and nothing more.
  - Only full builds load facts and fetch. Fast team-news builds read the saved state and never download.
- **(b) Role windows read the published games** (`fsg/role.py`, new decision 2c).
  - A played game that play-by-play hasn't published is not one of its games: `AsOf.published("pbp_team", game)` finds no record of it and none of a later game. This is the rule the player and team groups already use. In `played_games` and `team_games` such a game is left out, so every window shifts, including `s`, `h4`, `p_trail_*` and `p_role_*`. It is not counted by the `*_pbp_missing_*` flags.
  - Decision 2b is unchanged for true holes: a game missing from a file that has published a later game is still null and flagged.
- **History parity.** I rebuilt groups `player`, `role`, `role_team` and `cross` for 2020–2026 twice into scratch roots, on the same facts (`fs_build.load(fetch=False)`). One build used the reviewed code (a893fa2), the other this branch. I used the reviewer's cell diff. The shared `.cache/fstore` was not written.
  - 2020–2025: 0 differing cells in all 25 parts.
  - 2026: 0 in `pw`. In `tw` (`role_team`), 70 rows differ. All are Week 14+ rows of the 14 teams whose Week 13 game play-by-play hadn't published in that cache. They now hold values where they were null. They have no labels and are never trained on.
- **Week 12 replay** (the reviewer's script and caveats; in-sample exports; `om_qvol`/`qbq_*` null in the reconstruction in every variant, which is why the WR and TE column guards read "trip" in every variant, A included).

  | Position | A complete: MAE | B late sources withheld: mean \|Δ vs A\| / MAE | B2 + play-by-play withheld, before: mean \|Δ\| / MAE | B2, after: mean \|Δ\| / MAE | after − before, error (SE) |
  |---|---|---|---|---|---|
  | RB (n 110) | 4.899 | 0.118 / 4.909 | 0.238 / 4.959 | **0.143 / 4.916** | −0.042 (0.025) |
  | WR (n 192) | 4.108 | 0.164 / 4.127 | 0.201 / 4.147 | **0.180 / 4.145** | −0.002 (0.009) |
  | TE (n 111) | 2.226 | 0.075 / 2.226 | 0.075 / 2.231 | **0.076 / 2.228** | −0.003 (0.006) |

  - Null counts in the B2 rows, before → after: `p_trail_l4` 323 → 68 of 586 (complete: 67); `p_pbp_adot_s` 382 → 165 (160); `t_rb_car_sh_l4` and `t_neu_pass_rate_s` 24 → 0 of 32 (0).
  - The complete rows, and the B rows (play-by-play complete), are identical under both codes.
- **Live check** (the Sunday-night cache, copied twice into scratch folders. Each build ran `blend_check.py --switch on` in its own copy of the tree: before = a893fa2, after = this branch).
  - Both builds: RB, WR and TE served (this week 105/182/104, next week 120/202/113), every column guard clean, no page warning.
  - The after build refetched the play-by-play: 2 → 24 teams in Week 13; the stats cover 16. `refresh.json` records 7 games missing before the attempt.
  - Next week's RB/WR/TE rows, teams that have played (224 rows), null counts:

    | Column | Before | After, rule only (same facts) | After, rule + refresh | This week's rows |
    |---|---|---|---|---|
    | `p_trail_l4` | 128 | 0 | 0 | 0 |
    | `p_pbp_adot_l4` | 135 | 10 | 13 | 10 |
    | `p_pbp_adot_s` | 139 | 13 | 13 | 13 |
    | `p_tgt_deep_sh_l4` | 135 | 10 | 13 | 10 |
    | `p_role_csh_l6` | 197 | 165 | 165 | 165 |

    Teams yet to play, and this week's rows, are unchanged in every variant.
  - Output guard, next week, mean difference: RB 0.17 → 0.23, WR 0.53 → 0.54, TE −0.20 → −0.19, each inside its band.
  - `data/trade_values_history.json` was written only in the scratch copies. The worktree is clean.

### S2. A source that stops updating
- `fs_build.freshness(facts)` runs at the end of every `fs_build.load`. For each late source it gives:
  - its newest game;
  - how many of the current season's played games (a stats line) kick off after it;
  - how many days ago the oldest of those kicked off.
- The sources checked: snaps, usage_ep, pfr_pass/rush/rec, ngs_pass/rush/rec, qbr, pbp_team, pbp_player, def_game and proe_team.
- A source is **stale** when it lacks a game played more than `STALE_DAYS` = 8 days ago. The normal lag is hours to 5 days: in 2026, snap counts for Sunday's games came out on Friday.
- The lags are kept on the facts (`facts.fs_fresh`). With `log`, they are logged as one summary line plus a `STALE` line per stale source. Without `log` (the live build calls `load` without one), they go to stderr only when a source is stale.
- `fs_build.stale_warnings(facts)` words them for the page, one line per source name. For example: "Snap counts: no update for 9 days (newest: Week 12). The new model reads its older games, so its inputs from this source are out of date."
- **Not wired to the page.** `blend_live.py` is another agent's file. The chief of staff adds this in `blend_live.facts_rows`, right after `facts = fs_build.load([season], fetch=True)`:
  ```python
  if rep is not None:
      for line in fs_build.stale_warnings(facts):
          rep.warn(line)
  ```
- In the live state today every late source is 7 games (0.3 days) behind. None is stale.

### S3. The review's six uncaught breakages
`tests/test_fs_unpublished.py` (deploy gate) now has `TestRulesPinned`. The fixture `unpub_facts` takes `n` weeks and `same_ko`. Each breakage was made in turn, run against `tests.test_fs_unpublished`, `tests.test_fs_team` and `tests.test_fs_player`, then reverted:

| Breakage | Now |
|---|---|
| `UNPUB_SPARE = 0` | caught (2 tests: l4 reads 4 games behind an unpublished one) |
| `_EW.add` ignores the mask | caught (the decayed h2/h4 snap count) |
| `F_DEPS` without the weight's source | **rule removed**: no field has a weight from a third source (every `_wavg` weight is the field's own source or S1), so it changed nothing. `_wavg` now refuses such a weight, and a test checks that it does. |
| `R_DEPS` one side only (either side) | caught (drops over targets, PFR unpublished; and the existing per-snap test) |
| `D_UNPUB` off | caught (the target mix allowed, `d_tmix_deep_sh_l4`, over 5 weeks) |
| `>` → `>=` in `published` | caught (two games at the same kickoff: the unpublished one shifts) |
| `published` always true | caught (10 tests) |

Play-by-play (`tests/test_fs_role.py`, TRAIN_TESTS, where the play-by-play tests live):
- the refresh at game level;
- an unchanged download keeps the key and waits;
- an unpublished last game shifts every role window, so the Week 4 rows equal the Week 3 rows in every column;
- a hole behind a published game still nulls.

Breaking either `published` call in role.py fails a test.

### Training job
- **Group hashes that change against main:** `player`, `team`, `team_def`, `cross` (this round), plus `role` and `role_team` (this fix). Against the reviewed head, this fix changes `player` (the dead dependency removed), `cross`, `role` and `role_team`.
- **Store-build time:** `role` + `role_team` over 2020–26 took 96 s here (plus a 45 s facts load the step already pays). The store step now rebuilds six groups: about 13 minutes locally, perhaps 17–22 on a runner. With the measured 15–35 minutes of training, that is well inside the 90-minute limit.
- **`blend-train` needs nothing.** History rows are identical (parity above), so the keyed walk-forward file, the champion's numbers and RB's picks stay valid. There is no re-seed. The registry hash changes and is picked up by the next run, as before.
- **Train and serve:** Tuesday–Friday rows still differ from history rows by what nflverse hasn't published. That gap is now smaller for the play-by-play columns too.

### Files changed (review fixes)
- `scripts/fs_facts_pbp.py`: decision 7b, `REFRESH_AGE`, `missing_games`, `_sha`, `refresh_mark`, `refresh`, `season_facts(need_games=)`, `stats_games`, and `add`'s call.
- `scripts/fsg/role.py`: header and decisions 2b/2c, `played_games`, `team_games`.
- `scripts/fsg/player.py`: `WTAG` removed, `F_DEPS` simplified, and `_wavg` refuses a weight from a third source.
- `scripts/fs_build.py`: decision 5, `LATE_SOURCES`, `STALE_DAYS`, `freshness`, `fresh_lines`, `stale_warnings`, and the check at the end of `load`.
- `tests/test_fs_unpublished.py` (`TestRulesPinned`, `TestFreshness`, the `n`/`same_ko` fixture) and `tests/test_fs_role.py` (refresh tests, 2b/2c tests).
- No change to `blend_live.py`, `blend_model.py`, `train_blend.py`, `fsg/champ.py` or `board.yml` (both test modules are already in their lists).
