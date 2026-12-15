# Review: red-zone / goal-line window fix (`claude/rz-window`)

Independent review, 15 Dec 2026, of the branch against `origin/main` (build in `reports/research_rz_window.md`).
Scope: `matrix.touch_window_mean`, `RZ_ZERO_FILL_POS`, `FIELDS_VERSION` 16, the repacked `data/training`, the
Blend exports in `data/models/` and the stores on local `blend-train-rz`.

**Verdict: ready to merge**, after one blocking gap was closed here (a test for the wiring). Open items below are
non-blocking.

## Checks

1. **Played vs missed, point in time.** The window is `model.role`'s (healthy games he played, each with a stat
   line, built before the cut; last season's fill included), so a missed game or a bye is never in it and never
   counts 0. A window game counts 0 only when its play-by-play is published for his team that week
   (`pbp_published`: a `proe` or `team_rz` key for `team|week`; the team is the game's own, so a traded player is
   read on the right team). A game whose stats are out but whose play-by-play isn't is skipped, not 0, which is
   the same rule as `features_store.AsOf.published`. Team codes agree (`LA` in both; every team has 55%+ of its
   rows changed in 2025, so no team silently misses the fill). Last season's games read their own season's table
   (the old code read s-1 for any older game; a two-season window was mis-read before, correct now). No game
   after the cut can enter: the window is unchanged from before.
2. **Switch scope.** `rz_zero_fill(pos)` is passed only on the two `rz`/`gl` lines of `week_rows`; QB and every
   other position read the old (skip) behaviour. `_window_mean` is untouched and still serves `xfp` (and
   `role_eval`). The other `rz` reader (`matrix.py` line 436, `rz_of`) already defaulted to 0 and is unchanged.
3. **Repacked training data.** Old vs new packs compared key by key for 2020-25: same row count, order and keys;
   the only changed values are `rz` and `gl` on RB, WR and TE rows (RB rz 5,670 / gl 6,107; WR 11,946 / 5,516;
   TE 5,721 / 2,986), and none rose (a zero fill can only lower a mean). 11 of 38,193 rows kept the old value
   (9 unmatched, 2 rebuilt above packed), as the report says. Version 16 is consistent: `own_model.FIELDS_VERSION`,
   the walk-forward tags on `blend-train-rz` (`inputs.fields` 16 on file and every week), the exports'
   `champion_version`, and the shadow-challenger prior (`research_player_effect.json` champion `fields_version`
   16, so `challengers.shadow_evidence` accepts it). Version 15 stores are refused by `wf_input_problem`.
4. **Exports.** All three say "fitted on graded rows before 2026 week 15". `train_weekly.check_export` (the live
   loader's checks) accepts each for a (2026, 15) build and refuses each for (2026, 14) (in sample). The build week
   today is (2026, 15). `data/models/blend_*` is byte-identical to `blend-train-rz:models/blend_*`.
   `blend-train-rz` fast-forwards `origin/blend-train` (fetched 15 Dec 16:52 UTC; head 7a8133d, 13 Dec).
5. **Tests.** `TouchWindow` pins the switch on and covers zero fill, the old reading, unpublished games, unplayed
   games and last season's table. Mutations: switch emptied, publication fill disabled → fail. **Gap found:**
   unwiring `week_rows` (passing `False`, or going back to `_window_mean`) passed every suite. Fixed:
   `test_week_rows_reads_the_switch` (source check, as the file's other `week_rows` wiring tests do); the
   mutation now fails.
6. **First build after merge.** Merged before the stores are pushed: `origin/blend-train`'s exports are as of
   week 14 under version 15, so the overlay keeps main's week 15 exports (older, and its champion_version would
   be refused anyway). No fallback, no failure. Base median fits are cached under a key holding
   `FIELDS_VERSION`, so the merge's full build refits (as on every bump); a fast build before it would serve
   mean + shift with a warning, as on past bumps.

## Gate

`scripts/dev/gate.py --tree . --no-numpy` (network blocked, numpy hidden), before the added test: **3,111 tests,
OK (78 skipped)**. After it: **3,112 tests, OK (78 skipped)**.

## Open (non-blocking)

- **Cached 2026 rows.** `matrix.cached_rows` keeps a current-season week for 6 hours and `ensure_fields` refills
  only `om_*` fields on a version change, so for up to 6 hours after the merge the Base model trains on 2026
  weeks 2-14 with the old `rz`/`gl` (past seasons come from the repacked packs). It heals by itself (the median
  fit's key holds the ridge solution, so it refits once the rows refresh). A general fix for future bumps that
  change matrix columns: rebuild a cached week whose skill rows carry another `om_fv`. Not done here.
- **Timing.** The Wednesday catch-up of the training job (16 Dec 13:17 UTC, 15:17 SAST) would run on main's
  code. If main is still at 15 then and it commits week 15 exports to `blend-train`, `blend-train-rz` stops
  fast-forwarding and needs a rebase (main would still keep its own week 15 exports on a tie). Merge, then push
  `blend-train-rz`, before then.
- **CLAUDE.md** has no line for the rule yet (`RZ_ZERO_FILL_POS`, version 16); the chief of staff should add one.
- WR failed the sound path on the Base model (changed rows z −1.3); it is on by the owner's word as a fact fix.
  Worth a look at the 4-graded-week check.
