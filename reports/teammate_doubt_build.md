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
  - `model.out_now_from_statuses(inp, d, hurt)` reads hurt-pending players by their chance (`hurt_pending_gsis`: {gsis: p}; `status.likely_out(None, p)`, as `rows_out_now`; review 7 Dec 2026, first wired as a skip). To allow that, `build_board` now runs the pregame and live matrix passes before setting `d.out_now`; nothing in between reads either.
- Page: the "shown as if he sits" wording and `row_assumes` are gone. The "If X sits · plays" line stays (`index.html`, `smoke.mjs`, `test_page`).

## Tests (`tests/test_with_without.py`)
- Mix: 0.46 / 16.1 / 14.1 → 15.18; his own chance scales `value`; two mates add; the move lands on the blend; p 0 and 1 and none; the floor.
- Board: hurt-pending and Questionable mates; ruled out (p 0) and locked teams unchanged; mixed once on a shared Ctx; the card's line and the mix share one what-if run; the switch off.
- `build_board` on the fixture league: the row, lineup, `sim.matchup_block` and `league_sim.league_block` all read 15.18, and next week reads the card's p_back.
- Next week: mixing by p_back; the cache stores what-ifs, and a fast build gives the same values as a full build; a fast build with no copy warns.
- Leak: `rows_out_now` and `vacated` by chance; `out_now_from_statuses` reads a hurt-pending player by his chance; a live `week_rows` gives `p_play_roles`, out_now and `rec_out` by the chance, and a forced "sits" ignores it.
- Each rule broken on purpose fails a test:
  - `mix` returning today;
  - no this-week mix, or no next-week mix;
  - out_now, vacated or roles ignoring the hurt chance;
  - a forced mate reading the hurt chance;
  - `out_now_from_statuses` ignoring hurt;
  - the cache keeping values, or a fast build ignoring the cache;
  - next week using this week's chance;
  - the mix not being shared.

## Live check (7 Dec 2026, live Sleeper data, the cached nflverse data)
- **Week 13 board (Monday):** every key teammate's team had already played or was locked, so there were no doubts and no mix. That is correct: locked teams keep their pregame values.
- **Week 14 board (`gather(week=14)`):** four key mates were in doubt: Golden (GB), Gordon II (MIA), London (ATL) and Judkins (CLE).
  - All four were Questionable, at p_play 0.723.
  - **None was hurt-pending today** (no `p_basis` "hurt"), so the hurt path was checked only by the synthetic tests and the fixture `build_board` test.
  - 39 teammates moved. For example, Caleb Douglas (my roster, MIA): the card line reads sits 9.0 / plays 8.5 and the row reads 8.6 (0.72 × 8.5 + 0.28 × 9.0 = 8.64), so the row agrees with the card.
  - Also checked: Watson (GB), St. Brown (DET), Sampson (CLE), Bijan Robinson (ATL).
  - Next week, those mates have no p_back (Questionable is not an absence), so p = 1 and Week 15 reads "plays".
  - With a Questionable mate, today's number was already close to "plays" (Watson: 14.12 against 14.10), as the research found.

## Cost (measured on the Week 14 full build)
- The whole-league live passes take 134 s (this week) and 191 s (next week). The forced passes with `only` (130 players) take **0.6–0.7 s each**: the models are already fitted.
  - This week's pair (`WW.compute`): 2.5 s. It ran before too (for the card's line); it is now the row's number.
  - Next week's pair: about 1.3 s, on full builds only.
  - Each mix pass adds about 1.3 s.
- A fast team-news build adds about 1.3 s net (the next-week mix on read). It needs no extra live pass, so it stays well inside its window.

## Open
- Next week mixes only the mates who are in doubt this week. A mate who first comes into doubt on a fast build has no next-week what-ifs until the next full build.
- The QB version of the leak (research "Open") is untouched: `hurt_chances` feeds teammates' roles for RB/WR/TE only.
- `CLAUDE.md` line (research step 7) is for the chief of staff.
