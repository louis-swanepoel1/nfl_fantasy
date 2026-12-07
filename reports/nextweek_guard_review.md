# Next-week guard: independent review (7 Dec 2026)

I reviewed branch `claude/nextweek-guard` (eec998f, 53e6554, fa6ceab on main) by running it, not by reading `reports/nextweek_guard_round.md`.

## Verdict: merge

- **The fix is correct and leaves the history unchanged.** I rebuilt the store with main's code and with this branch on the same facts. Every row of 2020–2025, and of 2026 Weeks 1–13, is identical in all four groups whose code or hash changed.
- **It fixes the Sunday-night fallback.** It also fixes the Tuesday–Friday fallback, which this review confirms with a replay.
- **No blocker.** One should-fix is real and should be scheduled next: play-by-play lags the stats within a week, and `fsg/role.py` nulls its windows when that happens. The round's report says the loader handles this; it does not. That gap was there before this branch. Until now, the guard trip and fallback hid it. With the fix, the blend serves through it, and nothing tells us.

## Findings

### Blocker
None.

### Should-fix

**S1. Play-by-play lags the stats within a week, and nothing catches it.**
- What I found:
  - `fs_facts_pbp.season_facts` refetches only when `last_week(d) < need_week`, which is a week-level test.
  - Once the play-by-play file holds a week's Thursday game, its last week equals the stats' week. From then on it is never refreshed until the next week's stats arrive.
  - `fsg/role.py` (decision 2b) then nulls every window that contains a game without play-by-play. That includes season windows (`p_pbp_adot_s`).
  - These columns are in all three exports: `p_trail_*`, `p_pbp_adot_*`, `t_rb_car_sh_*`, `p_role_*_l6`. None of them is in the column guard. The input guard's 0.6 null-jump bar is not reached.
- How I confirmed it:
  - The live facts as loaded now (`fs_build.load([2026], fetch=False)`, Sunday night):

    | Source, Week 13 | Coverage |
    |---|---|
    | Stats | 16 teams |
    | `pbp_team` | 2 teams |
    | `def_game` | 1 game |

  - In next week's rows, for teams that have played, the share of null values:

    | Column | Null in next week's rows | Same column in this week's rows |
    |---|---|---|
    | `p_trail_l4` | 128/224 | 0/224 |
    | `p_pbp_adot_l4` | 135/224 | 10/224 |
    | `p_pbp_adot_s` | 139/224 | 13/224 |

  - The play-by-play file in the cache is dated Sat 5 Dec. The round's report says nflverse had published the Sunday play-by-play by 22:02, so the loader simply never fetched it.
  - The same hole hits this week's rows from Tuesday until the next Thursday's stats arrive.
- What it costs (Week 12 replay, below): adding the play-by-play lag to the late sources moves RB numbers further from the complete-data numbers. Mean |Δ| goes 0.118 → 0.238 and MAE rises 0.05. WR goes 0.164 → 0.201. TE is unchanged. The column guard passes throughout.
- Suggested fix:
  1. Refresh the play-by-play when it covers fewer of the latest week's games than the stats do (game-level, still within `REFRESH_AGE`).
  2. Apply this branch's rule in `role.py` and `role_team`: a game play-by-play hasn't published (`AsOf.published("pbp_player"/"pbp_team", gid)`) is not one of its games, so windows shift instead of nulling. Keep decision 2b for true holes.
  3. Add a test for each.

**S2. A source that stops updating now degrades silently.**
- What I found: before this branch, a source stuck for a week or more nulled the `l1` columns for everyone, and the guard tripped. Now `published` says "not yet" for every game after the source's last batch:
  - `l1` and `l4` shift back, up to the 8 games `_State.recent` keeps;
  - `h2` and `h4` stop updating;
  - the guard sees nothing.
- How I confirmed it: by reading the code (`AsOf._last_kickoff`, `_extend`, `_last_n`). It is the same mechanism the replay exercises, only with an older last batch.
- Suggested fix: a freshness check per source in the live build. Compare the newest week each source has published with the stats' newest week, and warn in the log and on the page when it is more than a week behind (or past its usual day). This is also what the round's "next-week only fallback" follow-up needs.

**S3. Test gaps: six deliberate breakages pass every test.**
I made each change in turn and ran `tests.test_fs_unpublished`, `tests.test_fs_team` and `tests.test_fs_player`.

| Breakage | Result |
|---|---|
| `published` always true | caught |
| player windows on the old path | caught |
| team `_metric_windows` off | caught |
| `_stale` unpublished check off | caught |
| team `_unpub` off | caught |
| `UNPUB_SPARE = 0` (`l4` behind an unpublished game reads 3 games) | **not caught** |
| `_EW.add` ignores the mask (`h2`/`h4` decay over unpublished games) | **not caught** |
| `F_DEPS` without the weight's source (snap-weighted means of stats fields) | **not caught** |
| `R_DEPS` with one side only (a rate whose numerator source is unpublished) | **not caught** |
| `def_games` `_unpub` off (opponent side: `o_qbr_*`, `d_tmix_*`; `D_UNPUB` untested) | **not caught** |
| `last > ko` → `last >= ko` (a game sharing the last batch's kickoff) | **not caught** |

Suggested fix: one synthetic test per surviving breakage.

**S4. Two statements in the round report are wrong.**
- **Which store parts rebuild.** The report names player and team. In fact `player`, `team`, `team_def` and `cross` all change hash (`cross` folds in player.py). Locally the rebuild takes about 11.5 minutes on one process: 9.6 for the first three groups over 2020–26, plus 1.9 for `cross`.
- **The play-by-play refresh.** "The live loader refreshes the play-by-play whenever it lags the stats" is false within a week (S1).

Both should be corrected in the report when S1 is taken up.

### Notes

**N1. History parity is exact.** I rebuilt groups `player`, `team`, `team_def` and `cross` for 2020–2026 twice, on the same facts, into two scratch roots: once with main's code (extracted from `origin/main`) and once with this branch.
- 2020–2025: 0 differing cells.
- 2026: 0 in `pw`. In `tw`, 70 rows differ, and all are Week 14 rows: the week now being built, with Week 13 sources part-published. They have no labels and are never trained on.

This covers:
- early weeks and Week 1 (each reads the previous season's final week);
- byes;
- players traded mid-season (the state is per player id, `published` per game);
- 2020's rescheduled games (BAL–PIT on a Wednesday, DAL–BAL on a Tuesday);
- London games;
- the 2022 cancelled BUF–CIN game;
- the 17 NGS hole games;
- 2019's absent `proe_team` (read through 2020 rows' windows).

Store build time is unchanged: 8 min 27 s against 8 min 25 s for 2021–26.

**N2. "A later game" is global (any game in the source's newest visible week), and that is right.**
- nflverse rebuilds each file for the whole slate.
- A per-team rule would mis-read teams on bye and NGS games with no qualifying player.
- If a source ever published games out of order, an earlier game without a record would read as a hole (null). That is main's behaviour, so nothing gets worse, and the guard still sees it.
- A game a source drops for good while it is the newest week's last kickoff shifts the following week's windows. History computes the same rows from the same view, so training and serving agree. It never happens in 2020–26 (N1).

**N3. Live reproduction (cache in the Sunday-night state: stats for 16 Week 13 teams, snaps and EP for 2; `scripts/dev/blend_check.py --switch on`).**

| Run | Result | Blend step | Peak |
|---|---|---|---|
| main, full | RB, WR and TE fall back (next week: `p_snap_offense_pct_l1` null share 0.34 / 0.32 / 0.32; 3 page warnings) | 73.6 s rows | 4.46 GB |
| branch, full | all served (this week 105/182/104, next week 120/202/113); every guard clean; no page warning | 76.7 s | 4.46 GB |
| branch, fast | served from the saved state | 9.2 s | 2.55 GB |

- `data/trade_values_history.json` was reverted after the runs.
- The only page-level difference is the fallback lines. `registry_changed` is logged only until the next training run.

**N4. Week 12 replay, with sources withheld and complete (both states the builder claims).**
- Setup:
  - Week 12 rows, groups `player`, `cross`, `team`, `team_def` (plus `role` and `role_team` for B2).
  - Week 11 games after Thursday's had their snaps, EP, PFR (four tables), NGS (three) and QBR removed: 12 games. This is the Tuesday–Friday state for this week's rows, and the same mechanism as Sunday night for next week's.
  - Rows were scored with the current exports, using next week's recipe.
- Caveats:
  - The exports are fitted as of Week 13, so Week 12 is in their training data. That favours A.
  - `om_qvol` and the `qbq_*` columns are null in this reconstruction, the same in every variant.
  - It is one week.

| Position | A complete: MAE | B branch: mean \|Δ vs A\| / MAE | B2 branch + play-by-play lag: mean \|Δ\| / MAE | C main: mean \|Δ\| / MAE | C's column guard |
|---|---|---|---|---|---|
| RB (n 110) | 4.899 | 0.118 / 4.909 | 0.238 / 4.959 | 0.349 / 5.012 | trips (snap `l1` null 0.51) |
| WR (n 192) | 4.108 | 0.164 / 4.127 | 0.201 / 4.147 | 0.163 / 4.125 | trips |
| TE (n 111) | 2.226 | 0.075 / 2.226 | 0.075 / 2.231 | 0.102 / 2.224 | trips |

- Paired difference in error, B − C: RB −0.103 (SE 0.051), WR +0.002 (0.014), TE +0.002 (0.020).
- So, against what a fully published store gives:
  - the branch's next-week and Tuesday numbers are much closer at RB, a little closer at TE, and level at WR;
  - they still move about 0.1–0.16 points on average from the complete numbers, which is information we don't have yet;
  - main would have fallen back in all of these cases.
- The builder's reported moves of up to 1.24 points match B's maximum |Δ| of 0.8–1.2.
- Mixed case (PFR withheld, snaps published): every snap column equals the complete rows. Only PFR-derived columns move (`p_ybc_*`, `p_brk_*`, `p_drop_*`), as intended.

**N5. The guard still trips on a genuinely broken column.** Nulling 40% of `p_snap_offense_pct_l1`, `p_lvl_car` or `t_rb1_share_hc` in the branch's replay rows trips the RB column guard, each one on its own. C trips as shown in N4.

**N6. The cached player state behaves correctly.**
- Within a process, `_stale` rebuilds the state once a game gets published; a test covers it, and breaking it fails three tests.
- The facts memo is not pickled with the fast state: `save_fast_state` builds a new `Facts`.
- Two related behaviours:
  - The fast path copies every non-status column from the last full build, so a source published between the full build and a fast build is not seen until the next full build. That was the same before.
  - The first fast build after deploy refuses main's saved state (`registry_hash` differs), so it shows one "Team news … only in part" line until a full build runs.

**N7. Training (Tuesday 13:17 UTC; `train_blend.yml` limit 90 minutes).**
- **Rows:** the history rows are identical (N1), so the keyed walk-forward file, the champion's numbers and RB's picks on `blend-train` stay valid. **No re-seed is needed.** The branch stores hold no feature parts.
- **Time:** the store step rebuilds 4 groups × 7 seasons, about 11.5 minutes locally (my estimate is 15–20 minutes on a runner). Added to the measured 15–35 minutes, that is well inside 90.
- **Train and serve:** a Tuesday fit uses the same rows as before. What is served Tuesday–Friday still differs from the history rows by information that hasn't been published yet: smaller now (N4), but still there, and bigger while S1 stands.

**N8. The `tests/test_fs_team.py` change is legitimate.**
- The fixture's newest game has no `proe_team` record for any team, and no later one. Under the new rule that game is unpublished, so `l1` = Week 2 = −30/30 = −1 is right.
- What the old assertion checked ("a missing record isn't shifted over") is now tested for team windows by `test_a_hole_behind_a_published_game_stays_a_hole`, on `pfr_pass`. There is no longer a proe-specific hole test, which is minor.

**N9. `t_ol_cont_*` and `t_ol_core_*` read snaps directly.**
- They aren't in `UNPUB`, but they degrade gracefully: an unpublished game has 0 offensive-line snaps and is filtered out (`p[2] > 0`), so `l1` reads the previous game and `l4` reads 3 games.
- The core five then come from 3 games. That is minor; it could use `published` for consistency.

**N10. Hygiene.**
- Standard library at runtime.
- No player-specific code; the player names appear in the report only.
- No model names in files.
- `tests.test_fs_unpublished` is in `OFFLINE_TESTS`; the other test files not in the workflow lists were already absent before this branch.

## What I ran
- `python3 scripts/dev/gate.py --no-numpy`: 2,332 tests OK (54 skipped).
- The same with the venv's numpy plus `TRAIN_TESTS`: 2,332 OK (4 skipped).
- The feature-store and blend suites under numpy: OK.
- The ten breakages in S3 and the deliberate break of `published`, each reverted with `git checkout`.
- Store rebuilds with main's code and this branch, 2020–2026, groups `player`, `team`, `team_def` and `cross`, into scratch roots, with a cell-by-cell diff. The shared `.cache/fstore` was not written.
- `blend_check.py`: main full, branch full, branch fast. The Week 12 replays (B, B2, C) and the mixed PFR-only case. The guard break checks. The role null shares from the live facts.

## What I couldn't check
- **Week 13 replayed against actuals:** the store's `pw` universe stops at Week 12 and Week 13 isn't finished, so I replayed Week 12.
- **An out-of-sample blend comparison:** there is no export older than Week 13, and the own_model walk-forward (`bm_champ`) has no Week 12 numbers. The replay's MAE is therefore in-sample and indicative only.
- **A real Actions run of the training job:** the time is estimated from local runs.
- **Whether the live Sunday play-by-play would have arrived on a forced refetch:** I didn't download, to keep the shared cache in its Sunday-night state.
