# A key teammate in doubt: build note (phase 2, 7 Dec 2026)

BACKLOG plan row 4, phase 2, wired as `reports/research_teammate_doubt.md` "Wiring plan" steps 1–6.
Adopted: the hurt-pending mix on the small-win path (+1.15% on the targeted rows) and the Questionable/Doubtful mix on the sound path (level), through one function.

## What changed
- `with_without.mix(today, entries, chance, base)`: each of `healthy`, `mean` and `own` moves by Σ_k [p_k·plays_k + (1 − p_k)·sits_k − base], floored at 0. `value` = healthy × his own p_play.
  - It adds a `mate_doubt` factor line (ledger) and `mate_mix` (teammate and chance).
  - `base` is matrix.live's entry before the model blend, so the move is in own_model's units and lands on the blend's number. This matches how `BL.shifted` moves the card's two numbers.
  - One switch: `with_without.MIX`.
- `model.teammate_doubt_mix` runs right after `blend_values`. It replaces `ctx.matrix_values` once, on the shared Ctx (`shared(("ww_mix", wk))`), with p = the mate's served p_play after `hurt_this_week`.
  - The row, lineup, auto-subs, matchup and league odds, waivers and trades all read `ctx.matrix_values` after this point. No consumer holds an earlier copy.
  - Locked teams are excluded by `doubts(locked)`, so they keep `pregame_values`.
  - The what-ifs (`with_without_raw`) are computed once. The card's line reuses them.
- `model.next_doubt_mix` runs after the return timelines. It mixes `ctx.next_values` with p = `wk_get(ros.p_back, wk + 1)` from `waivers.ros_priced`, the weeks his card reads.
  - If there is no p_back and he is not expected out, p = 1. An Out or Doubtful mate with no curve keeps today's reading.
  - Weeks after next are unchanged.
- **Fast-build cache: mix on read.** A full build writes next week's what-ifs (sits and plays fields only) to `.cache/next_ww_<season>_<week>.json`, beside `next_values_*`. A fast build reads them and mixes after the blend, exactly as a full build does. The cache never holds a mixed number: a mixed number written before the blend would be overwritten by the blend.
  - If a fast build finds no copy, Week N+1 stays unmixed and a warning says so.
- **Leak (step 3).**
  - `matrix.hurt_returns` and `hurt_chances` compute the hurt family's chance before the rows are built, for RB/WR/TE. A forced mate is skipped.
  - `rows_out_now` and `vacated` read that chance with `status.likely_out(None, p)`, and the row's `p_play_roles` is the chance.
  - The hook (`hurt_this_week`) uses the same Returns object and the same chances.
  - `model.out_now_from_statuses(inp, d, hurt)` skips hurt-pending players (`hurt_pending_gsis`). To allow that, `build_board` now runs the pregame and live matrix passes before setting `d.out_now`; nothing in between reads either.
- Page: the "shown as if he sits" wording and `row_assumes` are gone. The "If X sits · plays" line stays (`index.html`, `smoke.mjs`, `test_page`).

## Tests (`tests/test_with_without.py`)
- Mix: 0.46 / 16.1 / 14.1 → 15.18; his own chance scales `value`; two mates add; the move lands on the blend; p 0 and 1 and none; the floor.
- Board: hurt-pending and Questionable mates; ruled out (p 0) and locked teams unchanged; mixed once on a shared Ctx; the card's line and the mix share one what-if run; the switch off.
- `build_board` on the fixture league: the row, lineup, `sim.matchup_block` and `league_sim.league_block` all read 15.18, and next week reads the card's p_back.
- Next week: mixing by p_back; the cache stores what-ifs, and a fast build gives the same values as a full build; a fast build with no copy warns.
- Leak: `rows_out_now` and `vacated` by chance; `out_now_from_statuses` skips a hurt-pending player; a live `week_rows` gives `p_play_roles`, out_now and `rec_out` by the chance, and a forced "sits" ignores it.
- Each rule broken on purpose fails a test:
  - `mix` returning today;
  - no this-week mix, or no next-week mix;
  - out_now, vacated or roles ignoring the hurt chance;
  - a forced mate reading the hurt chance;
  - `out_now_from_statuses` ignoring hurt;
  - the cache keeping values, or a fast build ignoring the cache;
  - next week using this week's chance;
  - the mix not being shared.

## Live check and cost
See below (added after the live run).
