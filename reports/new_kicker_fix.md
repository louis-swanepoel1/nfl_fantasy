# A newly signed kicker is his team's kicker (15 Dec 2026)

Owner, 15 Dec 2026: "I don't understand how Jake Bates is my suggested kicker and not the new kicker of the
Kansas City Chiefs... kickers are a lot different. If they switch kickers, it's done. This new guy's playing.
He's the kicker."

## Cause

Harrison Butker (KC, Sleeper 4227) is Out; KC signed Justin Tucker (Sleeper 1264: Active, team KC,
`depth_chart_order` None), a free agent in the league. Two filters only knew kickers by this season's kicks:

- `waivers.kdef_pool` admitted a K free agent only when he had a stat line this season within the last 3 weeks
  (`ctx.cur.rows[gsis]`, week >= wk - 3). Tucker has no 2026 kick, so he was never a stream or switch.
- `matrix.week_rows` made K rows only for kickers whose last row is within 3 weeks, on that row's team.
  So Tucker had no `matrix_values` / `next_values` row either: no number on Start/Sit, Future lineups or the
  K card's this-week value. And `KickerModel.p_active` would have read him "displaced" (he didn't kick KC's
  latest game), about 0.2.
- Separately, a live K row's chance was `p_active` only: a kicker Sleeper rules out kept about 0.97.

Not changed: `model.Ctx.ros_live` / the card (`km.project`, `km.ros`) never filtered, Start/Sit's candidates
are every Sleeper K on a team, `own_model.add_k` reads career kicks by gsis. `backtest.py`'s 3-week filter is
the historical replay (no point-in-time Sleeper depth chart) and stays.

## Fix (general)

`kdef.team_kickers(sleeper_players, week, kick_weeks(ctx.cur), gsis_of)` returns `{Sleeper id: team}` of
every kicker who counts as his team's kicker:

- candidates: Sleeper lists him K, `status` Active, on a team, not ruled out (`status.player_out_now`:
  injury status or roster status);
- he counts if he kicked **for that team** in the last `RECENT_WEEKS` (3) weeks, or Sleeper's depth chart
  lists him first;
- a team with no candidate who kicked for it recently gets one: the only candidate, else depth chart first,
  then the latest kick for the team, then the Sleeper id (a stable key, order-free).

So a ruled-out, released or departed kicker's replacement counts; a backup behind a healthy kicking
starter doesn't.

Wired in:

- `waivers.kdef_pool`: today's rule (a kick in the last 3 weeks, a ruled-out one too: his card prices the
  absence) **or** `team_kickers`.
- `matrix.week_rows` (live, with Sleeper players; this week and next week through `next_week_values`): a
  newcomer gets a K row on his Sleeper team, valued by the same K model (`km.project`: line-implied points,
  dome, his career residual; own_model's `om_k_ppa` from his career kicks via `add_k`; wind/cold from the
  new team's game), chance = the incumbent's rate (`p_active(..., newcomer=True)`). A row he had on an old
  team is replaced. A kicker the live report (Sleeper merged) rules out reads chance 0, so the team's game
  counts once.

No new inputs; nothing player-specific.

## Tests

`tests/test_new_kicker.py` (added to the deploy gate list in `board.yml`):

- old kicker Out / on a reserve list / released, new one with no kicks → only the new one counts;
- backup behind a healthy kicking starter → not counted;
- two candidates: depth chart first wins; else latest kick for the team; else lower id, independent of order;
- a kick for another team isn't a recent kick for this one;
- newcomer chance = incumbent's rate (without the flag: displaced, < 0.3);
- matrix wiring (source check, as the other `week_rows` tests);
- fixture board: BBB's kicker ruled out and a newly signed BBB kicker → he's in the K pool with a value; a
  spare kicker behind AAA's kicking starter is not.

Breaking check: reverting the pool rule (`if not recent:`) fails the pool test. Offline gate with numpy
hidden (`scripts/dev/gate.py --no-numpy`): 3127 tests OK (79 skipped).

## Live check (15 Dec 2026, Week 15)

Gathered live inputs (Sleeper + nflverse) and built the owner's board in this branch (no files written).

- Sleeper: Butker (4227) KC, Active, injury Out, depth 1; Tucker (1264) KC, Active, no listing, depth None.
- `team_kickers` for KC: `{1264: KC}` (Butker excluded as ruled out).
- `km.project` Week 15: Tucker 8.6 (career residual +0.16), Butker 7.7 (-0.71).
- Served (own_model, the board's number): Tucker healthy 7.51, chance 0.965, this week 7.25; next week 7.84.
  Butker this week 0.0 (chance 0). Before the fix Tucker had no row and no pool entry.
- Start/Sit rows include Tucker.
- K card: mine Jake Bates 8.1 this week, 8.13 a week rest of season; streams shown are Smack, Lutz, Pineiro
  (8.6), McManus (8.5), Zvada (8.4); advice "Keep Jake Bates: no free agent is clearly better". Tucker is
  now in the pool but our K model has him under Bates this week (7.3 vs 8.1) and next (7.8), so he is not
  in the top five shown. The model chooses; nothing here favours or penalises a new signing.
