# A key teammate in doubt: the chance-weighted mix, and the hurt-pending leak (7 Dec 2026)

BACKLOG plan row 4, phase 1 (research only; no runtime code changed). Owner, 3 Dec 2026, on Rodriguez Jr. and Tuten. BACKLOG §3 "With and without a questionable teammate".
Harness: `scripts/research_teammate_doubt.py` (`rows`, then `check`). Results: `reports/research_teammate_doubt.json`. Pre-registration: `reports/registry/teammate_doubt.jsonl`, written before any full result.

## Verdict
| Idea | Primary | Baseline | Pooled RB+WR+TE | 2026 | Targeted rows | Seasons | Path |
|---|---|---|---|---|---|---|---|
| **Hurt-pending mate** | mix with the hurt family's chance | "sits" (what a live board serves today) | **+0.07% (z 2.72)** | +0.18% (z 2.33) | **+1.15% (z 2.58), n 1,265** | 6 of 6 | **small win (also passes sound)** |
| Questionable/Doubtful mate | mix with his served p_play | today's number | −0.01% (z −0.36) | +0.07% (z 1.23) | −0.10% (z −0.62), n 3,093 | 4 of 6 | sound (level) |

- **Hurt-pending: adopt.** It is the leak fix that works.
  - By position, targeted rows: RB +3.22% (z 2.55), TE +1.45% (z 2.35), WR −0.08% (z −0.23). Every season gains at RB and in the pool.
  - Every event subset is positive (returner +1.65% z 1.97, new team +2.9% z 1.71, teammate out +0.65%).
  - The pooled gain is under the 0.5% size floor only because the change touches 1,265 of about 40,000 graded rows. So it adopts on the small-win path, not the 2-SE path.
- **Questionable/Doubtful: level.** It passes the sound path at RB, WR and TE (every z ≥ −1). It is not a gain, and two event subsets are negative on the targeted rows:
  - returner −1.8% (z −2.7);
  - new team −2.6% (z −3.3).
  - The upside is small even for the oracle that knows whether the mate played: +0.50% on targeted rows (z 2.2). Today's number is already near the right state:
    - With a Questionable mate, today's number is the "plays" number (today − plays = +0.09 pts; sits − plays = +0.84).
    - With a Doubtful mate, it is the "sits" number (+0.86 vs +0.87).
    - p_play's pooled cell already sorts them.
  - Adoptable under the owner's sound rule. Its practical value is consistency: one number on the row that agrees with the card's two numbers. Recommendation: wire it only together with the hurt-pending mix (same code path), and watch the returner and new-team subsets at the 4-week full check.
- **Fixing the leak alone, with no mix, does nothing** (`hurt_threshold`: the mate reads out when his chance is under 0.5, as rule 3 does; −0.03%, z −0.2). The hurt family's game-0 chance averages 0.46, so a threshold leaves nearly every hurt-pending mate "out". The fix has to be the mix.

## Method
- **Rows.** Rows were rebuilt from raw data with `matrix.week_rows` (the served code, `own_model.add_fields` included) for every week 2020–26: 51,926 rows.
- **Which teammate is flipped.** In each graded week, a key teammate at RB, WR or TE (`with_without.is_key`: 20%+ of targets or 40%+ of carries, `spikes.team_shares`, last four team games) is flipped when he is:
  - **doubt**: listed Questionable or Doubtful on the final report, with a served chance strictly between 0 and 1 (`with_without.in_doubt`; `features.PlayProbability` fitted on earlier seasons). 441 flips.
  - **hurt**: the hurt family's stand-in (`returns_fit.hurt_rows`, `left_early`): he left his team's last game early and is on this week's report with an injury, which is the state a live board sees as Sleeper's left-over Out. 163 flips; 58 are also doubt; the mate played 57% of the time.
- **How a flip runs.** Each flip re-runs `week_rows` with `force={mate: "Out"}` (sits) and `force={mate: None}` (plays). This is the page's with/without mechanism; no new feature code.
  - Two mates on one team are flipped in rounds, as in `with_without.compute`. The row becomes today + Σ(mix_k − today).
  - 2026 has 46 flips: none in Week 12, and hurt flips only to Week 11 (`returns_fit.LAST_DATA_WEEK`).
- **Predictions.** own_model (`OM.FEATURES`, served fit mode) is fitted rolling origin 2021–26 on the base rows only. The same fitted model predicts the base row, the sits row and the plays row.
  - The hand-rolled walk equals `own_model_eval.walk` on every row.
  - The control scores exactly 0.
- **Chances.**
  - doubt: the mate's served `p_play`. Its `p_play_roles` gives the same result.
  - hurt: the family's game-0 chance from `returns_fit.season_model`, fitted on earlier seasons. This is the chance `matrix.hurt_this_week` serves.
- **Scoring.** Absolute error against points scored, compared on identical rows, paired, SE clustered by team-game, seasons pooled with equal weight, `protocol.verdict` per position.

### Diagnostics (registered, never adoptable)
| Doubt idea (vs today) | Pooled | Targeted |
|---|---|---|
| plays (p = 1) | −0.08% (z −3.3) | −0.64% |
| sits (p = 0) | −0.22% (z −3.4) | −1.85% |
| oracle (did he play) | +0.07% (z 2.3) | +0.50% |

| Hurt idea (vs sits) | Pooled | Targeted |
|---|---|---|
| plays | +0.03% (z 0.7) | +0.36% |
| threshold (leak fixed, no mix) | +0.00% (z −0.0) | −0.03% |
| the final report's row (not available before the report rules) | +0.05% (z 1.3) | +0.77% |
| oracle | +0.08% (z 2.2) | +1.37% |

The hurt mix (+1.15%) comes within 0.22 percentage points of the oracle (+1.37%) on targeted rows. Mixing is better than either state, including the report's later reading.

Caveats:
- The hurt baseline forces "Out" with no practice line. Live, Sleeper's Out keeps the practice line, which only reaches the mate's own row.
- The hurt rows are the family's stand-in; the live trigger is `returns.report_pending`.
- A mix of medians is not the median of the mixture. It is tested as served, on absolute error.

## Where the leak enters (live boards, Sleeper's left-over Out on a hurt-pending player)
1. `scripts/matrix.py:merge_live_report` (called in `week_rows`, l. 693) writes Sleeper's Out into `report[gsis]`. Everything below reads that.
2. `matrix.py:rows_out_now` → `d.out_now` (l. 766): rule 3 counts games his absence inflated at full weight for his RB and WR mates. `status.likely_out` returns True for any ruling status, whatever the chance.
3. `matrix.py:vacated` (l. 710) uses `AV.expected_out(st)` on the status. It sets the mates' `vacated` boost and `rec_out`.
4. The row's `p_play_roles = pplay.p_roles("Out", …) = 0` (l. 801) feeds `own_model.add_fields` (`_p_roles`):
   - availability-weighted share denominators;
   - conditional shares (`out_now` under `OUT_NOW_P`), `om_*_c`;
   - the `om_mate_out` event flag.
5. `matrix.py:hurt_this_week` (l. 912) runs after `add_fields` and moves only his own `p_play`; `p_play_roles` stays 0. So his own row reads 46% while his mates read 0%.
6. The board's own Ctx, `model.py:out_now_from_statuses` (from `build_board`), reads Sleeper's raw `injury_status`. Its consumers:
   - the volume model's rule 3 (later weeks via `ros_live`);
   - `spikes` "key mate out", which tells the gamble list "X is out".
7. The same leak for QBs, not tested here: `qb_context.apply_live` skips a QB whose Sleeper status rules him out. A hurt-pending starter's receivers read the backup's volume and catch rate, while his own row (`_hurt_qb_starter`) is priced as the starter.
8. Next week: `ctx.next_values` (`matrix.live` for week + 1) merges the same live statuses, so the mate also reads fully out in Future's next week. Yet the family says about two in three are back by then.

## Wiring plan (build job, phase 2)
1. **One mixing function** in `scripts/with_without.py`: `mix(today, entries)`.
   - It returns today's values with each numeric field moved by Σ_k [p_k·plays_k + (1 − p_k)·sits_k − today].
   - Fields: the median (`own_pts`/`pts`), `mean_pts`, `healthy_pts` (if he plays). Floor and ceiling are re-read from the range table on the mixed mean, as for any row.
   - p_k is the mate's served `p_play` after `hurt_this_week`: `values[pid]["p_play"]`, the number his own card shows.
   - It applies only when the mate is in doubt by `with_without.in_doubt`, which already covers Q/D and `p_basis == "hurt"`. Ruled out (p = 0), healthy, locked teams and the mate himself are untouched.
2. **Order in `model.py`.** Move the `WW.compute` call (today inside `with_without_rows`, display only) to just after the blend sets `ctx.matrix_values` (`model.blend_values`, around l. 1291), on the shared Ctx.
   - Replace `ctx.matrix_values[pid]` with `WW.mix(...)`, so everything downstream (row number, lineup, auto-subs, matchup odds, league odds, waivers, trades) reads one number.
   - Keep the raw sits/plays entries for `with_without_rows`. The card's "X if <mate> sits · Y if he plays" line exists; `rows_for`'s `row_assumes` will be absent (the row is now neither). Drop the "shown as if he sits" wording.
   - Locked teams keep the pregame values (`ctx.pregame_values`, `ledger.pregame`).
3. **The leak itself** (so the "today" values are honest without the mix too):
   - In `matrix.week_rows` (live only), compute the hurt chance before the rows are built. Split `hurt_this_week` into `hurt_chances(ctx, recent_players, sleeper_players) -> {gsis: p}`, then the hook.
   - For those players set `p_play_roles = p` on the row.
   - `rows_out_now` and `vacated` read the chance (`status.likely_out(None, p)`) instead of the left-over status.
   - In `model.out_now_from_statuses`, skip players for whom `model.hurt_pending` holds (pass the board's p_basis), so `spikes` stops calling them out.
   - With the mix on top, the row's number is the tested `hurt_mix`. Without it, this step alone is level (`hurt_threshold`), so ship it with the mix, not alone.
4. **Future lineups.** Next week's values (`ctx.next_values`) use the same `mix`, with p = the mate's chance of being back by that week (`ros.p_back`, the same priced weeks his card reads).
   - Not tested beyond this week. Ship it behind the same switch and add it to the 4-week check.
   - Weeks after next stay as they are (`later_weeks`: a neutral game, held flat).
5. **Cost.** No extra model runs: `WW.compute` already runs `matrix.live` twice per round. On fast team-news builds it must run, because the mix is the number; budget about two live passes.
6. **Tests** (offline, synthetic, no player names):
   - A hurt-pending mate at p = 0.46 with sits 16.1 and plays 14.1 gives 15.18 on the row, the lineup and the odds.
   - p = 0 or a locked team is unchanged.
   - Two mates add.
   - A mate with `p_basis` "hurt" reaches `p_play_roles`, `vacated` and `out_now` by his chance.
   - `out_now_from_statuses` skips a hurt-pending player.
   - Breaking `mix` (returning today) must fail a test.
   - Then run `python scripts/dev/gate.py --no-numpy`.
7. **CLAUDE.md** (chief of staff): one line under Value or rule 3: "a key teammate in doubt: the row is the chance-weighted mix of with/without (hurt-pending: small-win path, +1.15% on targeted rows; Q/D: sound, level)."

## Open
- QB version of the leak (item 7 above): test receivers of a hurt-pending starting QB with the same harness (force on `qb_context`), not done here.
- Recheck the doubt mix's returner and new-team subsets at the 4-week full check.
