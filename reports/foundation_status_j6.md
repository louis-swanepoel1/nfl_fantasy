# Foundation Phase 2, job 6 (team, opponent and game): status

Branch `claude/foundation-p2-j6`, worktree `.claude/worktrees/fj6`. **Complete** (5 Dec 2026).

## Files
- `scripts/fs_facts_game.py`: facts `def_game` (def_rates' per-game vectors: its cache, or computed in memory from
  play-by-play when the cache is missing or lags; nothing written), `proe_team` (`pbp_agg` caches, 2020+), `qbr`
  (nflverse espn_data `qbr_week_level.csv`, fetched once into `.cache` through `fs_facts.Files`). All class game.
- `scripts/fsg/team.py`: groups `team` (tw, 140 columns: `t_vol_`, `t_pace_`, `t_proe_`, `t_prot_`, `t_ol_`, `t_mix_`,
  `t_state_`, `t_qbr_`) and `team_def` (tw, 215: `d_dr_` = def_rates wrapped, `d_abs_` = def_absences wrapped,
  `d_pa_`, `d_tmix_`, `d_qbr_`).
- `scripts/fsg/game.py`: groups `game` (gm, 28: lines, slot, roof, surface, climate bands, referee) and `game_team`
  (tw, 16 `t_g_`: the team's side of the line, implied, li, win chance, script flags, rest, travel, road streak).
- `tests/test_fs_team.py` (25 tests), `tests/fixtures/fs_team/` (2025 Weeks 4-5 games, the champion's Week 5 lines,
  a QBR excerpt).
- Decisions: the module docstrings (team.py 7, game.py 5, fs_facts_game.py 5).

## Tests
`python3 -m unittest tests.test_fs_team tests.test_features_store tests.test_fs_facts tests.test_fs_role`: 113 OK,
also with numpy hidden. Covered: a hand-computed value for each family; d_dr_ and d_abs_ equal the research modules'
own output; champion parity (implied, spread, total, short_rest) on every 2025 Week 5 team; as-played weather and
a retractable roof's state never reach the own game; T1/T2 on a synthetic league and the hand league; names inside
`PREFIXES`, none shared with another group (the full `scripts/fsg` registry loads), no all-null or duplicate column.
Deliberate break: `_past`'s `known < cut` -> `<=` in game.py fails `test_retractable_state_never_read` and T1/T2
(`g_roof_closed_prior`); restored. A mixed-id lineman case fails `test_line_continuity_and_report` when snaps are
keyed by gsis id first.

## Real run, 2025 (history 2019+)
Facts load 22 s, extra facts 3 s, build 8.5 s, peak 1.4 GB. tw 544 rows x 371 columns, non-null 99.1%; gm 272 x 28,
94.1% (`g_roof_closed_prior` is for retractables only, climate is null where a stadium has no earlier game in that
month). All-null 0, duplicates 0, constant 1 (`g_intl`: see gaps). Parity on the cache: 512 team-weeks (Weeks 2-18)
equal the champion's implied, spread, total and short_rest, 0 mismatches. T1 on real Week 10: no difference (41 s).

## Gaps and notes
- `proe_team` has no 2019 (no `pbp_agg_2019`): 2020 rows' `t_proe_*_ps` are null.
- games.csv gives 2025's games abroad the home team's stadium id (and roof, surface): `g_intl` is 0 for them.
- QBR: the cached file is read as it is (the live job must refresh it); ESPN's `rank` column is dropped.
- Shared-file note for integration: `fs_facts.load` (or the CLI) should call `fs_facts_game.add(facts, seasons)`
  after `fs_facts_pbp.add`, as job 5 noted for its own module. `fs_facts` snaps give some players a gsis id in some
  games and not others (seen for KC's linemen); team.py keys by PFR id, but other readers should know.

## Resume
Nothing remains. Check: `cd /home/user/nfl_fantasy/.claude/worktrees/fj6 && git pull -q origin
claude/foundation-p2-j6 && python3 -m unittest tests.test_fs_team -v`.
