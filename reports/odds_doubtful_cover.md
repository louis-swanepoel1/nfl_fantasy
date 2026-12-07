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

# Phase 2: the last-resort cover is a free agent (Dec 2026)
Phase 1 left a starter with no bench cover at 0 in the draws where he sits. That hit QB, K and DEF hardest, because teams carry no backup there, and real managers add someone from waivers. Phase 2 makes the best free agent the cover of last resort.

## The rule
A starter with no eligible bench cover is covered by the best free agent who fits his slot (`lineup.can_start`) and can still be added before his game.
- **Who counts as a free agent** (`sim.top_free_agents`): a player we value who is on no roster, sound (`status.sub_sound`), with his game still to come.
- **Addable before his game** (`waivers.addable_before`): the rule `helps_this_week` applies.
  - It is read from the board's waiver timing.
  - With daily waivers, he can be claimed at a run before his kickoff, or added free on his game day after that day's run.
- **Timing against the starter:** the free agent's game must kick off no earlier than the starter's, because the manager adds him on the news. If the starter is ruled out now, a free agent from any game still to come will do.
- **One per starter:** each free agent covers at most one starter of a team.
- **His share** is `sim.FA_COVER_SHARE` = 0.32 of the draws where the starter sits.

Where it applies:
- `sim.fa_cover_plan` and `attach_covers(..., free_agents)`;
- `matchup_block`, for every team;
- `league_sim.covered_moments`, `best_lineup`, `team_dist` and `live_dist`, with the pool built in `league_block`.

Approximations:
- The league odds treat a free agent as addable until his game kicks off, which matches this league's daily runs.
- Later weeks use today's pool and values.
- A free agent may cover starters on more than one team. That is deliberate: two teams rarely need him in the same draw.

## Why the share is 0.32, not the bench's 0.92 (`research_odds_cover.py fa-share`)
The sample is last week's starters who sat, were still on the roster, and whose NFL team played (2023–26, Sleeper lineups and transactions).

| roster had an eligible player who played | n | replaced by an add after the first kickoff | replaced from the roster | left in (0 points) |
|---|---|---|---|---|
| yes | 163 | 15% | 79% | 7% |
| no | 50 | **32% (SE 7%)** | 16% (also 0 points) | 52% |

- When a bench player was available, 93% of these starters were replaced. That matches 1 − `lineup_dnp_factor`, so the method checks out.
- With no bench cover, only about a third of managers make the waiver add.
- Split by group: QB/K/DEF 36% (n 28), RB/WR/TE 27% (n 22).
- A free agent replaced the starter in only 15% of the cases where a bench player was available. So the free agent stays a last resort: he covers only when there is no bench cover, not whenever he projects better.

## Calibration (294 matchups, 2023–26 Weeks 2–14; 60 in 2026)
This run changes two things from phase 1:
- **Point-in-time rosters and pool.** A week's rosters are those at its first kickoff: Sleeper's final rosters with that week's later adds and drops undone. The pool is every player we value who is on none of them. The pre-news lineups are picked from those rosters too.
- **Kickoffs** come from `games.csv`.

Phase 1's own numbers move a little as a result. They appear below as "phase 1".

Diffs are after − before (negative is better), with z in brackets.

| pre-news lineups vs | head-to-head Brier | log loss | median Brier | 2026 head-to-head | 2026 median |
|---|---|---|---|---|---|
| today's matchup path | −0.0020 (−1.11) | −0.0047 (−1.17) | −0.0001 (−0.07) | −0.0025 (−0.57) | −0.0012 (−0.46) |
| today's league-odds path | −0.0004 (−0.51) | −0.0012 (−0.64) | −0.0009 (−1.38) | +0.0011 (**+0.48**) | +0.0007 (+0.50) |
| phase 1 | −0.0006 (−1.15) | −0.0015 (−1.25) | −0.0008 (−2.18) | −0.0026 (−1.82) | +0.0004 (+0.67) |

| final lineups vs | head-to-head Brier | median Brier | 2026 head-to-head | 2026 median |
|---|---|---|---|---|
| today's matchup path | −0.0005 (−0.23) | +0.0006 (+0.46) | −0.0004 (−0.05) | −0.0009 (−0.30) |
| phase 1 | −0.0006 (−1.00) | −0.0003 (−0.89) | −0.0025 (−1.64) | +0.0006 (+1.08) |

**Team-mean bias** (projected − actual, points a team):

| lineups | today's matchup path | today's league-odds path | phase 1 | phase 2 |
|---|---|---|---|---|
| pre-news | −4.2 | −7.7 | −6.9 | **−6.4** |
| final | −4.5 | | −7.1 | **−6.6** |

On average 6.6 starters per matchup get a free-agent cover.

**Reading the results:**
- **Not harmful anywhere.** Against both of today's paths, every z in the harmful direction is at most +0.5, pooled and 2026.
- **Phase 1's flaw is gone.** Its 2026 head-to-head was z +1.93 against the league-odds path; it is now +0.48.
- **Better than phase 1 pooled:** median Brier z −2.2, head-to-head z −1.2.
- **The bias recovers only part of the way:** 0.5 points of phase 1's 2.7-point fall. It is still below today's matchup path (−4.2), because only 32% of managers make the add.
- **The bench's share (0.92) would score better** (head-to-head z −1.7 against the matchup path, bias −5.3), but it contradicts the measured behaviour. It is also over +1 on 2026's median Brier (+1.02 against the league-odds path and +1.08 against phase 1). The fitted 0.32 is kept.
- The rest of the bias is not from covers. Even today's matchup path is 4 points low, so it is a level question for the model's means, not this rule.

## Live effect: Week 13 of 2026, before kickoff
Same saved files as phase 1, 20,000 draws.

| matchup | win % before → phase 1 → phase 2 | means (mine/theirs) |
|---|---|---|
| **Questionable at Best (11) v 8** | 51.3 → 63.5 → **57.9** | 117.2/116.0 → 114.9/102.8 → 115.3/108.2 |
| 1 v 6 | 87.9 → 86.3 → 83.0 | 130.9/90.1 → 123.2/86.8 → 126.4/92.7 |
| 4 v 7 | 47.3 → 47.0 → 47.1 | 111.1/114.9 → 110.2/114.3 → 110.7/114.6 |
| 9 v 12 | 93.2 → 93.3 → 93.3 | 113.8/68.4 → 113.7/67.4 → 113.8/67.9 |

- In 11 v 8, beat-the-median is 79.9 → 80.6 → 79.4 for us and 78.5 → 63.1 → 68.5 for them.
- Burrow (Questionable, 61%, no bench QB) is now covered by the best addable free-agent QB, Bryce Young (18.8), in 32% of the draws where he sits.
- 2 v 3 is left out: that side was rebuilt differently from phase 1's run.

## Tests
`tests/test_odds_cover.py` has two new classes, `FreeAgentCover` and `FreeAgentLeagueOdds`. They check:
- a free agent is used only when there is no bench cover;
- the share comes from params;
- slot fit;
- timing: never once his game has kicked off, and from an earlier game only when the starter is ruled out now;
- one free agent per starter, never a rostered player;
- `waivers.addable_before`;
- `matchup_block`'s pool;
- `best_lineup` (bye, locked team, the bench first) and `live_dist`.

Breaking the rule on purpose fails tests:
- the free agent disabled in `attach_covers`: 6 fail;
- disabled in `covered_moments`: 3 fail;
- letting the free agent override the bench: 1 fails.
