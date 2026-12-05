# Foundation Phase 2, job 6 (team, opponent and game): status

Branch `claude/foundation-p2-j6`, worktree `.claude/worktrees/fj6`. **Complete** (5 Dec 2026), review findings
fixed (section "Review fixes").

## Files
- `scripts/fs_facts_game.py`: facts `def_game` (def_rates' per-game vectors: its cache, or computed in memory from
  play-by-play when the cache is missing or lags; nothing written), `proe_team` (`pbp_agg` caches, 2020+), `qbr`
  (nflverse espn_data `qbr_week_level.csv`, fetched once into `.cache` through `fs_facts.Files`), all class game;
  `fixtures` (class static: every REG pairing of the season, known from mid-May).
- `scripts/fsg/team.py`: groups `team` (tw, 141 columns: `t_vol_`, `t_pace_`, `t_proe_`, `t_prot_`, `t_ol_`, `t_mix_`,
  `t_state_` with playoff odds, `t_qbr_`) and `team_def` (tw, 209: `d_dr_` = def_rates wrapped, `d_abs_` =
  def_absences wrapped, `d_pa_`, `d_tmix_`, `d_qbr_`).
- `scripts/fsg/game.py`: groups `game` (gm, 22: lines, slot, roof, surface, climate bands; no referee) and
  `game_team` (tw, 16 `t_g_`: the team's side of the line, implied, li, win chance, script flags, rest, travel,
  road streak). `NEUTRAL_INTL`: the 38 regular-season games abroad of 2019-26.
- `tests/test_fs_team.py` (33 tests), `tests/fixtures/fs_team/` (2025 Weeks 4-5 games, the champion's Week 5 lines,
  a QBR excerpt with a traded passer's row and a row whose opponent has no game).
- Decisions: the module docstrings (team.py 7, game.py 5, fs_facts_game.py 5).

## Tests
`python3 -m unittest tests.test_fs_team tests.test_features_store tests.test_fs_facts tests.test_fs_role`: OK,
also with numpy hidden; `python3 -m unittest discover tests -p "test_fs*.py"`: OK (test_fs_team takes about 40 s:
T1/T2 rerun the playoff simulation per kickoff slot). Covered: a hand-computed value for each family; d_dr_ and d_abs_ equal the research modules'
own output; champion parity (implied, spread, total, short_rest) on every 2025 Week 5 team; as-played weather and
a retractable roof's state never reach the own game; T1/T2 on a synthetic league and the hand league; names inside
`PREFIXES`, none shared with another group (the full `scripts/fsg` registry loads), no all-null or duplicate column.
Deliberate break: `_past`'s `known < cut` -> `<=` in game.py fails `test_retractable_state_never_read` and T1/T2
(`g_roof_closed_prior`); restored. A mixed-id lineman case fails `test_line_continuity_and_report` when snaps are
keyed by gsis id first.

## Real run, 2025 (history 2019+)
After the review fixes (`fs_facts_pbp.add` given 2019-25): facts load 45 s, extra facts 3 s, build tw 23 s (the
playoff simulation about 15 s of it) and gm 0.1 s, peak 2.5 GB. tw 544 rows x 366 columns, non-null 99.1%; gm 272 x
22, 92.2% (`g_roof_closed_prior` is for retractables only; climate is null where a venue has no earlier game in
that month; g_turf null for the 7 games abroad). All-null 0, constant 0, exact duplicates 1 (`g_neutral` =
`g_intl`: every 2025 neutral game was abroad; they differ in 2020-22), linear twins 0. g_intl 7 (was 0).
t_state_po_prob on all 544 rows, t_state_elim_late 71. QBR: 3,079 records 2021-26, 0 whose opponent is not in the
joined game (59 rows re-attached from the passer's later team). Before the fixes: tw 371 x gm 28, and parity on the
cache: 512 team-weeks (Weeks 2-18) equal the champion's implied, spread, total and short_rest, 0 mismatches; T1 on
real Week 10: no difference (41 s).

## Review fixes (5 Dec 2026)
Each has a test that fails without it (checked by reverting the code, `__pycache__` removed, then restored).
1. QBR on the wrong team: ESPN's `team_abb` is the passer's latest team. The game is now found through `opp_abb`
   and the team is its other side; no game for the opponent drops the row. Test `test_qbr_team_follows_the_opponent`.
2. Referee: games.csv fills `referee` after the game, and nflverse `officials.csv` (fetched into `.cache`; 2015-26,
   no date per assignment, on 5 Dec it holds 2026 Week 1 only, last changed 2 Sep) cannot show an assignment was
   public before kickoff. History would know every crew and live none, so the six `g_ref_*` columns are removed
   (game.py decision 5), the pass-interference rate too. Test `test_referee_never_read`. Note for integration:
   `fs_facts.schedule_rows` still puts `referee` on the pregame schedule record; no job 6 column reads it.
3. Games abroad: `NEUTRAL_INTL` (found through `location` "Neutral"): 2019 5, 2020 0, 2021 2, 2022 5, 2023 5,
   2024 5, 2025 7, 2026 9. Their g_intl = 1, zone, venue roof type and venue climate come from the table, g_turf
   is null; games.csv's roof and surface for them are never read. Tests `TestGamesAbroad` (3).
4. Blank surface: the venue's latest earlier surface. Test `test_blank_surface_takes_the_stadiums_latest`.
5. Team state: `t_state_po_prob` and `t_state_elim_late` wrap `team_state.team_state` (2,000 simulations, Week
   13+ for late) on a schedule rebuilt from what the row can see plus the new `fixtures` source; this week's
   lines are left out (a Thursday row can't see Sunday's). About 1 s a week. Test `test_playoff_odds_wrapped`
   (equal to the module's own output), T1/T2 cover it.
6. Duplicates dropped: `d_pa_*_ps_d` (= `_ps` less a season constant), `d_dr_n_s` (= `t_vol_n_s`), `t_prot_n_ps`
   (= 17 x `t_vol_db_g_ps` when PFR covers last season). The by-construction test now also fails on columns that
   are exact linear functions of each other (`linear_twins`), and the hand test asserts the three are absent.
7. Streak tie rule: `test_streak_tie_rule`.
8. Documented (fs_facts_game.py decision 7, team.py's d_tmix_ entry): `fs_facts_pbp.add` must be given the
   history seasons; with `[2025]` only, the ten `d_tmix_*_ps` are null.

## Gaps and notes
- `proe_team` has no 2019 (no `pbp_agg_2019`): 2020 rows' `t_proe_*_ps` are null.
- Referee crew columns: not built until crew assignments are recorded with the time first seen.
- A new season's games abroad must be added to `NEUTRAL_INTL` when the schedule is published (until then a game
  counts as abroad only if games.csv gives it a foreign stadium id).
- tests.test_fs_champ executes champ.py under its own module name, so a later `FS.discover()` in the same process
  registers `def_nq_late` twice; test_fs_team therefore loads only game.py under discover's name (`fsg_game`).
- QBR: the cached file is read as it is (the live job must refresh it); ESPN's `rank` column is dropped.
- Shared-file note for integration: `fs_facts.load` (or the CLI) should call `fs_facts_game.add(facts, seasons)`
  after `fs_facts_pbp.add` (given the history seasons), as job 5 noted for its own module. `fs_facts` snaps give some players a gsis id in some
  games and not others (seen for KC's linemen); team.py keys by PFR id, but other readers should know.

## Resume
Nothing remains. Check: `cd /home/user/nfl_fantasy/.claude/worktrees/fj6 && git pull -q origin
claude/foundation-p2-j6 && python3 -m unittest tests.test_fs_team -v`.
