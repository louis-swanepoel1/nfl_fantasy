# Matchup and league odds: a starter who sits is covered from his bench (Dec 2026)

BACKLOG plan row 8 (2 Dec row 11): every team's doubtful starter is replaced by its best bench player when he sits.

## What existed
- `sim.simulate_matchup` had one cover path. My starter with a rule-5 auto-sub (`model.slot_value` → `players[].slot_value.sub_id`, `p["sub"]`) used his raw chance of playing, and his sub scored in every draw where he sat. Nobody else had a cover.
- Every other set starter, mine without an auto-sub and all of the opponents' and league's, used `lineup_dnp_factor` (0.08). The chance of a zero was multiplied by 0.08, so in the other 92% of the draws where he sat **he scored his own healthy points**. Example: an Out opponent starter (p_play 0) counted at 92% of his value.
- `league_sim.best_lineup`/`team_dist` (league odds, every week) used the raw chance with no cover: a sitting starter was a zero. `league_sim.live_dist` (a week under way) treated set starters still to play like the matchup path (the factor).

## What changed (one rule, `sim.cover_plan`)
- **`sim.cover_plan(starters, bench, settings, used)`** is the one rule. Pairs are taken best first on (his chance of sitting × the cover's expected points), and each starter and each bench player is used once.
  - A bench player can cover a slot only if `lineup.can_start` allows it on the league's `roster_positions` slots.
  - A cover whose game kicks off at the same time or later is a manual swap, with no limit.
  - A cover whose game kicks off first, or has already kicked off, can only be an AutoSub. That needs `model.auto_subs_allowed(settings)` > 0 and `not model.sub_must_not_play_first(settings)`, and at most `max_subs` (rule 5's auto-subs count).
  - A starter whose game has kicked off is locked and gets no cover.
- **`sim.attach_covers(lineup, bench, params, settings)`** works on simulation inputs.
  - It sets `p["sub"]` and `p["sub_share"] = 1 − lineup_dnp_factor`.
  - It marks every starter still to play as `cover`, so `simulate_matchup` takes his raw chance.
  - Rule 5's auto-subs keep share 1.
- **`sim.simulate_matchup`**, in a draw where a starter sits:
  - an auto-sub always comes in;
  - a cover comes in with probability `sub_share`, and otherwise the starter is left in and scores 0;
  - with no cover he scores 0.
  - A covered draw uses its own random stream, so nobody else's draws move.
- **`sim.matchup_block(..., league=)`** (passed from `model.build_board` as `inp.league`) applies the rule to both lineups.
  - My lineup: the bench is board players not in the lineup, not on IR, passing `model.sub_sound`.
  - Every other team: Sleeper `starters[i]` sits in `slots[i]`. The bench is `players` minus the starters, valued and `status.sub_sound`, using the more serious of our status and Sleeper's.
  - Kickoffs come from the week's schedule.
  - Without `league` the old behaviour stands.
- **`league_sim.covered_moments`**: the same plan in mean and variance. The slot is a mixture of his points (p), the cover ((1−p)·(1−f)) and 0.
  - Used by `best_lineup`/`team_dist` for every simulated week (league odds; trades' contention also calls `team_dist`).
  - This week a cover must be `sub_sound` and not locked. In later weeks the cover must not be listed out or doubtful now.
  - Also used by `live_dist`'s set starters still to play (`slots`, `settings` passed from `league_block`).

## Calibration (`scripts/research_odds_cover.py`)
The sample is every league matchup from 2023 to 2026, weeks 2–14: **294 matchups**, 60 of them in 2026.
- Values are the board's walk-forward value and the injury-report chance; distributions are fitted on earlier weeks only.
- Outcomes are actual team points, rescored with today's settings.
- Every matchup had at least one starter under 95% to play, mostly because of the learned baseline chance of sitting.
- The ledger has only 2 graded weeks with only my matchup (4 outcomes), too few to score, so the backtest uses Sleeper's league history.

Two lineups were tested:
- **final**: the starters Sleeper kept after the managers' swaps. This is a lower bound for the new rule, because the swaps already happened.
- **pre-news**: each roster's best lineup on raw expected points, i.e. the lineup set before the news.

Diffs are after − before (negative is better), with paired SEs by matchup.

| lineups | compared with | n | head-to-head Brier | log loss | median Brier | team-mean bias |
|---|---|---|---|---|---|---|
| final | today's matchup path | 294 | 0.2357 → 0.2363 (+0.0006, z 0.23) | +0.0009 (z 0.16) | +0.0011 (z 0.76) | −4.4 → −7.0 |
| final, 2026 | today's matchup path | 60 | +0.0016 (z 0.22) | −0.0002 | −0.0017 (z −0.55) | |
| pre-news | today's matchup path (the factor) | 294 | 0.2343 → 0.2341 (−0.0001, z −0.07) | −0.0002 | +0.0003 (z 0.24) | −3.2 → −5.8 |
| pre-news, 2026 | today's matchup path | 60 | −0.0002 (z −0.03) | −0.0011 | −0.0016 (z −0.56) | |
| pre-news | today's league-odds path (raw, no cover) | 294 | 0.2337 → 0.2341 (+0.0005, z 0.59) | +0.0010 (z 0.57) | +0.0001 (z 0.21) | −6.7 → −5.8 |
| pre-news, 2026 | today's league-odds path | 60 | +0.0039 (z 2.0) | +0.0079 (z 2.0) | +0.0001 (z 0.08) | |

**Reading the results:**
- Against today's matchup odds, which is what the page shows, the change is level: every |z| is under 1, pooled and 2026, head-to-head and median. That passes the not-harmful bar.
- Against today's league-odds path (raw chance, a zero when a starter sits), the change is level pooled. On 2026 head-to-head it is worse at z 2.0, but on only 60 matchups and with no effect on the median game. It moves the mean bias the right way (−6.7 → −5.8).
- The cost is the mean bias on set lineups (−3.2 → −5.8 points a team). Team means were already low, and they fall further because an uncovered starter now takes his raw chance of sitting as a zero.
  - This happens mostly at QB, K and DEF, where teams carry no backup, at the baseline 3–4% chance of an unlisted player sitting.
  - Previously 92% of those zeros were his own points: wrong in kind, but closer in level.
  - In reality a manager without a bench cover picks up a free agent.
- **Proposed next step (not done):** the best free agent at the slot as the last cover. That would make "no cover" mean "the waiver pool", not 0. The task brief specified 0 for now.

## Live effect: Week 13 of 2026, before kickoff
These are saved files, not a fresh build:
- the owner's board of 1 Dec 11:34 UTC;
- our model's Week 13 values (`.cache/next_values_2026_13.json`, 4 Dec);
- the Week 13 Sleeper lineups (`.cache/…_matchups_13.json`, 30 Nov).

Win % and beat-the-median % are 20,000 draws each.

| matchup | in doubt | win % before → after | my median % | their median % | means before → after |
|---|---|---|---|---|---|
| **Questionable at Best (11) v 8** | mine: D. Smith Q 72%; theirs: Burrow Q 61% (no bench QB), M. Washington **Out** (set) | **51.3 → 63.5** | 79.9 → 80.8 | 78.5 → 62.9 | 117.2/116.0 → 114.9/102.8 |
| 1 v 6 | 1: Loveland Out; 6: Watson Out | 87.9 → 86.3 | 92.5 → 89.5 | 39.2 → 38.4 | 130.9/90.1 → 123.2/86.8 |
| 2 v 3 | 2: Evans Q; 3: Golden Q, Bowers **Out** | 55.9 → 59.7 | 48.2 → 50.5 | 39.4 → 37.0 | 94.7/90.2 → 93.2/85.5 |
| 4 v 7 | both a Q starter | 47.3 → 46.9 | 74.7 → 77.1 | 76.1 → 78.7 | 111.1/114.9 → 110.3/114.3 |

Roster 5's matchup has too many unprojected starters in these files to quote odds.

Most of the swing comes from set starters who are **Out**. Before, they counted at 92% of their value; now their bench player (or 0) counts. Burrow at 61% with no bench QB loses about 6.5 points of the opponent's mean to the no-cover zero; a waiver QB would recover most of that (the next step above).

## Tests
- `tests/test_odds_cover.py` (in OFFLINE_TESTS):
  - the best eligible bench player covers, at share 1 − f;
  - a doubtful starter's mixture;
  - no cover → 0;
  - a kicked-off starter is locked;
  - one bench player per starter;
  - priority on points won back;
  - `max_subs` and the sub-may-not-play-first rule, with rule 5's auto-subs counted;
  - a kicked-off bench player comes in only as an AutoSub;
  - rule 5's auto-sub is kept at full share;
  - `matchup_block` covers both sides;
  - `team_dist` and `live_dist` covers.
- Making `attach_covers` a no-op fails 8 tests; ignoring `sub_share` fails 4.
- `tests/test_league_sim.py` now expects the cover in later weeks: an Out starter counts half, plus his cover in the other half.
