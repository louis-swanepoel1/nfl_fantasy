# Review: odds cover a sitting starter (branch `claude/odds-doubtful`, 7 Dec 2026)

Independent review of `git diff origin/main...HEAD` (11 commits: phase 1 bench cover, phase 2 free-agent cover, `waivers._utc` merge, report `reports/odds_doubtful_cover.md`, harness `scripts/research_odds_cover.py`).

**Verdict: adopt.** It passes the sound-and-not-harmful path against both of today's paths. No correctness bug was found that needed a code fix. Seven rules passed every suite when broken on purpose; one commit adds the tests that now catch them. Three follow-ups are listed below. None blocks adoption.

## 1. Correctness
Checked and sound:
- **Kicked-off starters are locked.** Their rows carry `actual`, so `attach_covers` and `covered_moments` give them no cover.
- **Kicked-off bench players** cover only as AutoSubs: `max_subs` > 0, the sub may play first, and the allowance isn't used up. Rule 5's auto-subs count against that allowance.
- **Free agents:**
  - A free agent whose game is under way is dropped by `left < 1` and by `addable_before`.
  - A free agent from an earlier game covers only a starter who is ruled out now.
- **Slot fit** goes through `lineup.can_start` on the league's slots (Sleeper's `starters[i]` sits in `slots[i]`).
- **One cover per starter.** Each bench player and each free agent is used once per team.
- **No double counting.**
  - A covered starter's own row uses his raw chance: the `cover` flag gives `_sim_input` a factor of 1.
  - His cover adds points only in the draws where he sits, in `sub_share` of them.
  - `sit` in `attach_covers` is the same `1 − play_prob(p_play, dnp)` that the simulation draws.
- **Both sides and every league team** go through the same `attach_covers` and pool.
  - My side starts from the suggested lineup. Its bench is board players not on IR that pass `model.sub_sound`.
  - Other teams' benches are `players` minus starters, `status.sub_sound` on the more serious of our status and Sleeper's.
- **Status** goes through `status.py`: `sub_sound`, `more_serious` and `is_out_now`. No week-keyed dicts are touched; `byes` sets are not week-keyed dicts.
- **`waivers._utc` merge.** All four uses are safe: `addable_before`, `claim_before`, `switch_run` (2) and line 2061. The old version took only strings, and the new one also passes a datetime through. `helps_this_week` keeps its logic through `claim_before`. `test_waiver_streams` passes.

Minor findings, none needing a fix now:
1. **The league odds ignore kickoff order this week, and the matchup odds don't.** `best_lineup`/`covered_moments` pass no `ko`, which has two effects:
   - Every unlocked bench player counts as a manual swap, with no `max_subs` cap.
   - A free agent from an earlier game can cover a Questionable starter in a later game.

   The matchup odds forbid both. The effect is small, but it is two readings of one rule.
2. **Different addability tests.** The league odds' free-agent pool isn't filtered by `waivers.addable_before`; only locked teams are excluded. The matchup odds use `addable_before`. The report notes this approximation.
3. **Opponents' IR players can be bench covers.** Sleeper's matchup `players` include the reserve slot, and opponent benches don't exclude it. My side excludes `on_ir`. Usually harmless, because an IR player is rarely `sub_sound`.
4. **"Ruled out now" is read from the chance, not the status.** `out_now` is `p_play == 0`, not `status.is_out_now`. In the league odds' later weeks an Out player has 0.5, so the free agent's timing rule reads "not out". That has no effect there, because the league odds carry no kickoffs.
5. **An edge case when `lineup_dnp_factor` is missing (share 0).**
   - `covered_moments` skips every cover, the free agent included.
   - `attach_covers` attaches a bench cover at share 0, which then blocks the free agent.

   Both give the same answer, but by different routes. The shipped params have 0.08, so this never happens live.
6. **Free agents are shared across teams.** One free agent can cover a starter on both sides of a matchup, each drawn independently. The report says this is deliberate.
7. **Side effects on other callers.** The default `cover=True` in `team_dist` also changes `trades.py` contention and `league_backtest.py`, with no settings or locks. The report mentions trades. Trade values now include bench depth through covers.
8. **The odds may name a different backup than the card.** My side's cover is the best bench player by sit × worth. That may differ from the manual late-swap backup that rule 5's plan names on the card.

## 2. Point in time and leaks
- **Pool reconstruction** (`pre_roster`) undoes every complete transaction after the week's first kickoff, trades included. Training rows include players who didn't play (22% in 2025), so the pool is not restricted to players who played. Pre-news lineups are picked from those rosters, on walk-forward values. No outcome leak found.
- **The final-lineup variant's bench is the final roster.** It includes post-kickoff adds. The report calls this a lower bound; the adoption reading should rest on the pre-news rows.
- **0.32 is in-sample.** The fa-share sample (2023–26, weeks 3–14) overlaps the 294 scored matchups. This is not a real problem:
  - 0.32 is a behavioural count from transactions, not tuned on Brier.
  - The bench share 0.92 scores better on Brier and was rejected on behaviour.
- **A selection bias to note:** "no eligible roster player" is judged on the roster at the first kickoff.
  - A manager who reacted early (a Wednesday add for an Out QB) lands in the "bench" group.
  - So 32% is the rate among those who hadn't acted by kickoff.
  - Live builds apply it to build-time rosters, often days before. It under-covers then, which errs low.

## 3. Numbers
- `research_odds_cover.py fa-share` was re-run in 1.4 s and matches the report exactly:
  - no bench: 16 of 50 (0.32, SE 0.066); QB/K/DEF 0.357 (n 28); RB/WR/TE 0.273 (n 22);
  - with a bench: 93.3% replaced.
- The saved phase-2 calibration (`cal_ko.json`, 294 matchups) matches every figure in the report's phase-2 tables. It was not re-run (23 minutes), since nothing gave reason to doubt it.

## 4. Adoption
Every Brier and log-loss z on the harmful side, branch vs today's paths:

| comparison | worst z |
|---|---|
| pre-news vs matchup path | none positive (2026 included) |
| final vs matchup path | +0.46 (median, pooled) |
| pre-news vs league-odds path | +0.48 / +0.47 / +0.50 on 2026 |

All are well inside the +1 limit, so the change passes the sound-and-not-harmful path.

The z +1.08 is phase 2 against phase 1 (2026, final lineups, median Brier). Phase 1 was never on `main`, and the branch ships phases 1 and 2 together, which is exactly what `after2` vs `before`/`before_raw` measures. **That reading is confirmed:** +1.08 is not part of the bar.

Two caveats:
- **The targeted-rows subset is 293 of 294 matchups.** Nearly every matchup has a starter under 95%, because of the baseline chance of sitting. The targeted-rows criterion therefore adds nothing over the pooled one. A sharper subset would be matchups with a listed starter (Q/D/O) or with a free-agent cover used.
- **Team-mean bias gets worse while Brier stays level.**
  - Pre-news: −4.2 → −6.4 points a team (z −27.7). Final: −4.5 → −6.6.
  - The hero shows `my_mean – their_mean`, and the matchup suggestion quotes it.
  - So the projected score on the page moves ~2 points further below actual on average.
  - The owner should accept this knowingly, or a follow-up should check team-total error (MAE) before and after. The harness records only the signed bias.

## 5. Tests
- **Mutation check.** 13 rules were broken one at a time against `test_odds_cover`, `test_league_sim`, `test_sim` and `test_offline`. 7 passed every suite:
  - `matchup_block` without `addable_before`;
  - `top_free_agents` without the sound filter;
  - `league_block` with no pool;
  - `league_block`'s pool including rostered players;
  - the opponent bench without `sub_sound`;
  - my bench with IR players;
  - my bench without `sub_sound`.
- **New class `CoverFilters`** in `tests/test_odds_cover.py` (commit `25210c0`): each of the 7 now fails a test, and the 6 already caught still are.
- **Still untested:** that `model.build_board` passes `league=inp.league` to `matchup_block`. Without it the cover is off live and no offline test notices. That needs a build-level test.
- **Gate:** `python scripts/dev/gate.py --no-numpy` passed in full after the last commit (see the hand-off).
- **Smoke test:** the `board.json` shape is unchanged (no new keys in `matchup` or `league_odds`), so the browser smoke test wasn't needed.

## 6. Before merging (chief of staff)
- **CLAUDE.md** still says that `lineup_dnp_factor` applies only to lineups set in Sleeper, and that the league odds pick each lineup "on the raw chance". It needs a line on the cover:
  - the bench at 1 − f;
  - the free agent at 0.32;
  - AutoSub timing.
- **The "Matchup odds" note in How this works** (`index.html`) doesn't say that a sitting starter's bench player or a waiver add fills his slot.
- **`BACKLOG.md`** should record the follow-ups:
  - team-total MAE;
  - the early-add selection bias in the 0.32;
  - kickoff order in the league odds;
  - the opponent IR exclusion;
  - the build-level wiring test.
