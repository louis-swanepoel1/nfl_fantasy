# A key teammate in doubt: independent review (7 Dec 2026)

Branch `claude/teammate-doubt`, the whole diff against `origin/main`. The review read `reports/research_teammate_doubt.md` and `reports/teammate_doubt_build.md`, then the code.

## Verdict
**Ship it, with the two fixes below.**
- The this-week wiring matches what was tested: the hurt-pending mix (+1.15% on the targeted rows) and the Questionable/Doubtful mix (level, sound path).
- A rerun of the harness `check` from the cached rows reproduces every number in the JSON exactly. The control is exactly 0, and the walk equals `own_model_eval.walk`.
- Two parts serve numbers the research did not test: the mix lands on the blend's RB/WR/TE number, and next week mixes by `p_back`. Both are listed below so the 4-week full check covers them.

## Fixed (each with a test that fails without the fix)
1. **QB rows were mixed** (`82c9845`).
   - `with_without.compute` returns what-ifs for QBs too, and `teammate_doubt_mix` and `next_doubt_mix` mixed every row they returned.
   - The research scored only RB/WR/TE. A QB's `rec_out` moves in 206 of the 207 QB rows in the 2025–26 flips, so QBs would have moved on no evidence.
   - Fix: the mix now applies only to `with_without.MIX_POS = ("RB", "WR", "TE")` (`model._mix_pos`), this week and next. The QB's card line stays.
   - Test: `BoardMix.test_qb_keeps_todays_number` (before the fix it got 17.92, not 18.0).
2. **Two readings of a hurt-pending player in one build** (`8d7f922`).
   - `matrix.rows_out_now` reads him out when his chance is under 0.5, via `status.likely_out(None, p)`. The family's chance averages 0.46.
   - `model.out_now_from_statuses` skipped him outright, so the volume model's rule 3 always read him as playing.
   - Fix: `hurt_pending_gsis` now returns `{gsis: p}`, and `out_now_from_statuses` reads that chance the way `rows_out_now` does.
   - Test: `Leak.test_out_now_from_statuses_reads_hurt_pending_by_chance`.

## Checked and sound
- **Nothing is mixed twice.**
  - The blend, then the mix, run once each on the shared Ctx (`shared` keys `blend`, `ww_mix`, `next_ww_mix`).
  - `mix` returns new dicts, and the blend's dict is never mutated. A second board re-reads the blend and gets the cached mix.
  - Nothing reads `ctx.matrix_values` between `blend_values` and `teammate_doubt_mix`.
- **No consumer reads a pre-mix copy.**
  - The players loop that now runs after the matrix passes reads no `matrix_values`. Neither do `kdef`, `profile` or `skill_week`.
  - Every other reader runs after the mix: the row loop, `with_without_rows`, the matchup and league odds, waivers, trades and `ros_live`.
  - The fast cache holds only what-ifs, so a fast build mixes on read and gets the same values as a full build.
- **The `build_board` reorder is safe.** `matrix.week_rows` builds its own `Data` (`U.inputs`; the cache holds past seasons only), so `d.out_now` is still set before any profile.
- **Card line and row agree.**
  - `BL.shift` is healthy − own. The mix moves both by the same own_model gap, so the card's "sits · plays" numbers and the row's mix are on one scale.
  - Live check in the build note: 0.72 × 8.5 + 0.28 × 9.0 = 8.64.
- **Ranges and other positions.**
  - The floor and ceiling are read from the mixed mean.
  - K and DEF are never in `team_of`, and QB is now excluded.
  - Two mates add, as in the harness, and the mate's own row is never mixed by himself.
- **The ledger records the served number.** It freezes the mixed `exp_pts`, `healthy_pts`, `mean_pts` and `own_pts`. A `mate_doubt` factor carries the mix's points, so the "Why" table still adds up.
- **Shared helpers.** The code uses `status.py` (`likely_out`, `expected_out`, `category`), `weekkeys.wk_get` and `waivers.ros_priced` (that is, `Ctx.ros_live`).
- **Point-in-time.**
  - Q/D p is the served `p_play`: `PlayProbability`, fitted on earlier seasons. Live, it is the mate's blended entry's `p_play`, the same function.
  - Hurt p is the family's game 0 from `season_model`, fitted on earlier seasons. Live, `this_week_hurt` serves the same game 0 wherever `HurtServed.week` holds, and the current table serves every injury group this week.
  - The targeted rows are chosen by the listing, the left-early flag and a key share. Outcomes enter only the oracle diagnostics.
- **Mutation checks.** Each of 15 deliberate breaks fails `tests.test_with_without` or `tests.test_blend_live`:
  - `mix` returning today, or ignoring `base`;
  - the value not rescaled;
  - no this-week mix, or no next-week mix;
  - `vacated`, `rows_out_now`, `p_play_roles` or `out_now_from_statuses` ignoring the hurt chance;
  - a forced mate reading the hurt chance;
  - QB mixed;
  - the mix not shared;
  - locked teams not excluded;
  - next week using this week's chance;
  - a fast build ignoring the cache.

## Open (reported, not changed)
1. **Medium: the evidence is on own_model, but RB, WR and TE are served by the blend** (switched on 6 Dec).
   - The mix adds own_model's what-if gap to the blend's number. The card line already did this as display, and now it is the number itself.
   - Untested on the blend. Score the mix on the blend's numbers at the 4-week full check.
2. **Medium: next week's mix by `ros.p_back` has no rolling-origin test** (the build note says so). It runs behind the same switch as the tested this-week mix. Give it its own switch, or test it before the full check.
3. **Low-medium: the Q/D mix's event subsets.** On the targeted rows it is negative for returners (−1.8%, z −2.7) and for new-team rows (−2.6%, z −3.3). The adoption bars are pooled, 2026 and targeted, so these don't block it. Watch them.
4. **Low: the leak fix also moves non-key mates' rows** (by threshold, and through `p_play_roles` by chance). The harness tested it only on key-mate rows: `hurt_threshold` was level there.
5. **Low: a locked player with no ledger entry falls back to the pre-kickoff re-run, which is unmixed.**
   - His page row and the odds can then differ slightly from what was shown before kickoff.
   - The same holds for odds where the ledger entry was own_model's (the blend's `frozen_entry` returns `{"blend": None}`).
6. **Low: `model._unavailable_names` (depth rank) still reads Sleeper's left-over Out** for hurt-pending players. Display only.
7. **Low: fast builds mix next week for every team the last full build cached,** not only for this build's teammates in doubt.
   - A mate cleared since then reads p = 1, and one ruled out since reads his `p_back`. Both are sensible outcomes.
   - The copy has no age check of its own; it shares the full build with `next_values_*`.
8. **For the chief of staff: the "small win" path** (`protocol.PATH_SMALL`) is not among CLAUDE.md's adoption paths. The hurt mix also passes the sound path.

## Gate
- `python scripts/dev/gate.py --no-numpy`: 2,494 tests, OK (67 skipped).
- `python -m unittest tests.test_page`: 57 tests, OK (2 skipped).
- Fast-build cost: not re-measured. The code agrees with the note: a fast build runs this week's what-if pair per round and mixes next week on read, with no extra whole-league pass.
