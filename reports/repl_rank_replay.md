# The drop-cost floor at rank 1: the season replay (23 Dec 2026)

Owner, 23 Dec 2026, on `waivers.REPL_RANK` 4 → 1 (`reports/redo_r6_sweep.md` §1): **"Replay first, then on."**
This is the replay. **Verdict: rank 1 fails it at RB/WR/TE and at K/DEF. Nothing is switched on;
`derived_r6.ON` stays empty.**

Registered before any score: `reports/registry/repl_rank_replay.jsonl` (`scripts/dev/replrep/reg.py`); scores
`scripts/dev/replrep/replay.py`, results `reports/registry/repl_rank_replay.json`. Runs in about 45 seconds.

> **Update (23 Dec 2026):** the "no floor" reference arm here does not survive a registered, closer-to-live replay; see `reports/kdef_no_floor.md` (no floor −0.6 a season, z −0.25; its +8.8 came from this replay's single 1.5 bar on flat weeks, not from the floor).

## What was replayed

The add bar's season replay (`scripts/dev/addbar/score.py`: 48 team-seasons 2023–26, 2026 to Week 15, real Week 1
rosters, $250, one plan step a week at the 0.5 bar, bids by the tuned ladder, a rival's real winning bid beats a lower
one) with the part it left out, the floor:

- **Floor:** for each coming week, the rank-th best projected free agent at the position (free: on no other team's
  real roster the week before). A lineup spot is worth at least it (`lineup.slot_floors`).
- **Drop:** the rostered player whose loss costs the floored lineups least over the weeks left (`DropCost.loss`);
  never a player really kept the next season (the possible-keeper rule's stand-in).
- **An add's gain:** this week the unfloored lineup (the planner's), later weeks the floored lineup with him in the
  drop's place less today's (`start_week_gain`), from his first start week; 0.5+ a weighted week.
- **K and DEF:** their own replay on Stage 5's rows: one K and one DEF a team, the best switch a week when this
  week's gain plus the later weeks' floored gain clears 1.5 weighted points, $1 a switch.
- **Objective:** points scored a team-season + 0.39 × FAAB left. **Rule (sound path):** pooled z, 2026 z and
  changed-decision z all ≥ −1. Changed decisions: on the league's real rosters, team-weeks whose plan step differs
  from rank 4's, realised net over the weeks left (clustered by season-week).

## RB / WR / TE (48 team-seasons; all against rank 4, today)

| Floor rank | Net pts a season | v rank 4 (pooled z) | 2026 z | Changed decisions (n, z) | Adds a season | FAAB spent | Drops who'd later have started (pts they'd have added) | Seasons won or tied |
|---|---|---|---|---|---|---|---|---|
| **1** | 1379.8 | −8.6 ± 8.3 (**−1.04**) | −15.1 (**−1.14**) | −1.3 a step (366, −0.47); 2026 −6.2 (91, z −2.1) | 4.8 | $67 | 0.9 (9.8) | 1 of 4 |
| 2 | 1385.6 | −2.8 ± 3.8 (−0.73) | −9.5 (**−1.41**) | −7.6 (64, **−1.34**) | 8.9 | $111 | 2.2 (12.6) | 2 of 4 |
| 3 | 1386.9 | −1.4 ± 3.0 (−0.46) | −5.6 (**−2.24**) | −17.6 (22, **−2.10**) | 9.3 | $114 | 2.5 (18.6) | 1 of 4 |
| 4 (today) | 1388.3 | 0 | 0 | – | 9.4 | $113 | 2.4 (18.2) | – |
| no floor (reference) | 1392.8 | +4.5 ± 5.8 (+0.78) | +7.0 (+1.03) | +3.9 (150, +1.32) | 10.1 | $114 | 2.7 (20.0) | 2 of 4 |

- **Rank 1 fails two of three legs** (pooled −1.04, 2026 −1.14). By season: 2023 −40.5 (z −2.2), 2024 −8.9,
  2025 +30.2 (z 2.2), 2026 −15.1. Points alone, before FAAB is valued: −26.8 a season (z −3.2); the $47 it saves
  buys most of that back at 0.39 a dollar.
- **Ranks 2 and 3 fail too** (2026 z −1.41, −2.24). **No rank under 4 passes: 4 stays.** The nested choice (each
  season at the rank the others chose: 1, 4, 3, 3) loses 13.3 points (z −2.6); all four seasons together pick 4.
- **Why, and why R6 expected the opposite.** R6 said drop costs fall and "more adds clear". In the rule the floor
  sits under both sides: `start_week_gain` floors the add's later weeks too, and the candidate is in his own floor's
  pool. At rank 1 the best free agent's later weeks are worth 0 by construction, so only this week's gain is left:
  the share of real team-weeks with a plan step falls from 73% to 18% (360 of 474 steps removed, none added).
  Fewer adds (9.4 → 4.8 a season; RB 3.8 → 2.1, WR 3.5 → 1.3, TE 2.2 → 1.4), fewer drops regretted
  (2.4 → 0.9 a season), but the steps removed were worth having: by position the changed steps cost RB −5.1
  (z −1.0), WR −0.4, TE +6.2 (z 0.9).
- **Candidate left out of his own floor** (registered after the first scores; diagnostic): rank 1 keeps 8.8 adds a
  season and is −2.7 pooled (z −0.51), but still fails 2026 (−8.2, z −1.27) and changed decisions (−8.2 a step,
  n 84, z −1.62; RB −25.9, z −3.1). So the result isn't only the self-inclusion.
- **Possible keepers dropped: 0** at every rank (guarded, as the live rule is). Without the guard: 12 at rank 1, 26
  at rank 2, 24 at rank 3, 26 at rank 4, 28 with no floor, of players kept the next season (2023–25).
- The floor's forecast in R6 stands (the best free agent a week on does score what this week's best is projected
  for); what fails is using that as the level under an add's own later weeks. The no-floor reference is level with
  rank 4 (z +0.8), so the data don't ask for a lower floor either.

## K and DEF (48 team-seasons, K + DEF points; against rank 4)

| Floor rank | Net pts a season | v rank 4 (pooled z) | 2026 z | Changed decisions (n, z) | Switches a season | Switched-out player outscored his replacement | Seasons won or tied | K alone (pooled, 2026) | DEF alone (pooled, 2026) |
|---|---|---|---|---|---|---|---|---|---|
| **1** | 261.7 | −3.8 ± 4.0 (−0.95) | −9.1 (**−2.37**) | +9.1 (427, +1.57) | 14.3 | 5.7 | 1 of 4 | −0.5 (−0.2), +6.3 (+2.9) | −3.3 (**−1.7**), −15.5 (**−6.1**) |
| 2 | 267.3 | +1.8 ± 1.7 (+1.04) | +7.7 (+2.37) | +9.7 (104, +1.55) | 19.9 | 8.2 | 2 of 4 | +2.3 (+1.3), +8.2 (+2.6) | −0.6 (−0.8), −0.5 (−1.02) |
| 3 | 266.4 | +0.9 ± 0.6 (+1.45) | +0.8 (+1.52) | +16.1 (21, +1.62) | 21.5 | 9.1 | 4 of 4 | +1.0 (+1.7), +0.8 (+1.5) | −0.1 (−0.2), 0 |
| 4 (today) | 265.5 | 0 | 0 | – | 22.0 | 9.5 | – | – | – |
| no floor (reference) | 274.3 | +8.8 ± 2.1 (**+4.21**) | +15.3 (+2.65) | +28.2 (162, +2.70) | 22.0 | 8.8 | 4 of 4 | +6.5 (+2.8) | +2.3 (+1.8), 2026 −6.7 |

- **Rank 1 fails 2026** (z −2.37; DEF alone −15.5, z −6.1) and swings by season (2023 −27.5, 2025 +31.9).
- **By the registered rule the lowest passing rank is 2** (pooled +1.04, 2026 +2.37, changed +1.55), but it wins
  only 2 of 4 seasons (2023 −7.1, z −3.1; 2025 +9.9, z 4.7), DEF alone is short on 2026 (z −1.02), and the nested
  choice (2, 2, 3, 3) loses 2.4 points (z −2.2). **Rank 3 is the steady one:** +0.9 a season (z 1.45), every
  season won, K +1.0 (z 1.7), DEF level. Neither is the value the owner approved, so neither is switched on.
- **The reference is the finding here:** with no floor under a K/DEF switch's later weeks the replay scores +8.8 a
  season (z 4.2, every season; K +6.5, DEF +2.3 with 2026 negative). Not registered as a candidate (a reference
  arm), so it adopts nothing; it is the next thing to register for K/DEF.

## Verdict

| Switch | Owner's value | Replay | Outcome |
|---|---|---|---|
| `REPL_RANK` (RB, WR, TE) | 1 | Fails (pooled z −1.04, 2026 z −1.14) | **Stays off; 4 stays.** No rank under 4 passes |
| `REPL_RANK_KDEF` (K, DEF) | 1 | Fails (2026 z −2.37) | **Stays off.** Rank 2 passes by the letter, rank 3 on every season (+0.9 a season) |

No rule changed: `derived_r6.ON`, `tests/test_derived_r6.py` and CLAUDE.md's "floored at the 4th-best free agent"
are as they were. `derived_r6.py` carries a dated note on both names.

## Limits

- The replay's later weeks are flat (his week-w number), not `Ctx.ros_live`; no absence rule, delivery, keeper
  option, block value or bid-rule dollars in the plan order (most weighted points picks the step); no QB.
- One league, 48 team-seasons: a season's 12 teams share its free agents, so team-season SEs are a little narrow.
- K/DEF: one K and one DEF a team with no roster-spot cost, $1 bids, the 1.5 bar on the weighted sum; a switch never
  loses to a rival unless he really won the player that week.
- The candidate-excluded diagnostic and the no-floor arms came after the first scores or were references: none can
  adopt.

## Next (for the owner)

1. Leave `REPL_RANK` at 4. Retire the R6 line "more adds clear" (the floor caps the add as well as the drop).
2. K/DEF: register "no floor under a switch's later weeks" and rank 3 as candidates and replay them on the live
   K/DEF switch rule (`kdef_ros_live`), not this simplified one.
3. If a floor change is still wanted at RB/WR/TE, the form to register is a floor under the drop only (the add's
   later weeks at today's rank); this replay didn't separate the two.
