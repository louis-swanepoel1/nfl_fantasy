# The wide prediction ledger (Dec 2026)

The 2026 season review (`reports/season_review_2026.md`, §5 items 1, 6, 8 and 11) graded only 29 player-weeks. The ledger started in Week 12 and froze only the owner's rostered players (15–17 a week). `mean_pts` and Sleeper's line were frozen only from 1 Dec. From the first build after this change (the Week 15 builds), the ledger freezes every player the league's boards publish, plus every game's odds.

## What is frozen now

All of it is frozen before kickoff, per player-week, in `<season>/week_WW.json` on the `ledger` branch.

| Section | Who | Fields |
|---|---|---|
| `players` (unchanged meaning) | The owner's board players | As before, plus `roster` and `first` (the first pre-kickoff version). Sleeper's pre-kickoff line is filled from the pregame cache where the served file had none. |
| `league` (new) | Every other player on any roster (players, reserve, taxi) on all 12 teams. Also every free agent any board shows: waiver targets, second look, players to gamble on, the plan's claims, returns demoted, K/DEF stream and switch rows, and the FLEX check's rows (matched by name and position). Also anyone already in this week's `league`, so a free agent shown on Tuesday keeps his last pre-kickoff version. | `exp_pts`, `healthy_pts` (value if he plays), `own_pts` (our median), `mean_pts`, `p_play`, `range` (p10/p25/p50/p75/p90), `sleeper_pts` (the line served before kickoff; else the pregame cache's, `sleeper_src: pregame_cache`), `own_model`/`own_fit`/`recipe`/`lean`/`median_raw`, the factor table through `own_model.rank_safe` (keys and points, no display labels), `adjustments`, `status`/`practice`/`depth_rank`/`committee`, `roster` (roster id or `fa`), `shown` (where a free agent appeared), his team's `suggested`/`slot` with `suggested_at`, `first`, `published_at`, `frozen`. |
| `matchups` (new) | Every regular-season game this week (Sleeper `matchup_id`); none in playoff weeks, where Sleeper's ids are placeholders until it processes the bracket (`sim.playoff_week`, review) | Per game: `a_win_prob`, `a_mean`, `b_mean`, and each side's `beat_median_prob`, from the owner's matchup simulation (same draws; the owner's side is the suggested lineup, every other team as set in Sleeper). It keeps `first` and `last` (the last before the week's first lock) and is frozen at that lock. If no build ran before the lock, nothing is recorded. |
| `builds` (new) | The week's build times | Used by the grader to tell whether a build ran between a player's last entry and his kickoff. |

**Point-in-time or nothing:**
- A team whose game has kicked off gets no wide row from that build.
- A row made at or after kickoff is never written.
- An entry is frozen once its kickoff passes.

**Where the values come from:** `scripts/ledger_wide.py`'s `Collector` reads `ctx.matrix_values` right after the owner's board. These are the numbers every board shows, so the rows add no network call and no model run.
- Ranges use `sim.published_range`, called the way the board calls it.
- Each other team's board adds its free agents and start/sit calls through `league_boards.build_others(on_board=...)`.
- Other teams' boards are rebuilt only at 04:10 and on Wednesday's 16:10, so their last call carries forward with `suggested_at`.

**Readers:** `ledger.pregame_entries` now merges `league` entries; where both exist, the later pre-kickoff one wins. So other teams' boards, the blend's pre-kickoff values and the wrap show a locked player's frozen number, not a re-run.

## Grading

`scripts/grade_ledger.py`:
- **Owner tables:** they still read only `players`, so their meaning is unchanged; `player_rows` keeps its signature.
- **Wide grading:**
  - `wide_rows` and `grade_wide` grade every entry by roster group: owner, other teams, free agents shown.
  - `matchup_rows` and `matchup_calibration` give the Brier score and calibration bins for every game's win chance, and for the median game before the playoffs.
  - Both have new report sections after Findings.
- **Monday-night fix (`left_before_kickoff`):** an entry that never froze is "dropped before kickoff" only if a later pre-kickoff build no longer had him.
  - A Monday-night player whose entry is from the last build before his kickoff stayed on the roster.
  - Older records without `builds` use `last_build` when it came before the kickoff.
- `scripts/dev/season_review/review.py` (branch `claude/season-review`) uses only `GL.player_rows`, `history`, `load_weeks`, `sleeper_projection`, `ts`, `_git` and `POSITIONS`, all unchanged.

## Size and time (measured offline)

- **Rows:** about 230–250 a week: ~180 rostered players with a game (12 × 15; no byes in Weeks 15–17), the owner's ~17, and 30–60 shown free agents. That is about 3,500–4,000 a 17-week season; for 2026, Weeks 15–17 give ~700.
- **File size:** a week's file was simulated with the real Week 14 factor tables, 249 entries and 44 builds. It came to **1.11 MB** (indent 1, kept for line diffs), 0.07 MB gzipped. Display labels are left out of the wide factor tables, which cut a third; owner entries keep them because the card reads them. `data/ledger_wide.json` (build side, never deployed or committed) is ~0.55 MB.
- **Build time:** the collector with 1,500 valued players and 232 rows takes **0.05 s**, and the ledger update about 0.02 s. There are no new network calls (the pregame Sleeper cache is a local file). Fast team-news builds pay the same 0.05 s.
- **Owner first:**
  - The rows are collected after `board.json` and `ledger_board.json` are written.
  - They are written once before the other teams' boards, and rewritten after them with those boards' free agents.
  - A collector failure removes the file, and the ledger then records the owner's board alone.
  - An `on_board` failure never fails that team's board.
  - An unreadable file leaves `ledger.py update` recording the owner's board.

## Files

- New: `scripts/ledger_wide.py`, `tests/test_ledger_wide.py` (added to `OFFLINE_TESTS`).
- Changed:
  - `scripts/ledger.py`: `league`, `matchups`, `builds`, `first`, the merged `pregame_entries`, and `main` reads `ledger_wide.json`.
  - `scripts/grade_ledger.py`.
  - `scripts/build_board.py`: `wide_rows`.
  - `scripts/league_boards.py`: `on_board`.
  - `scripts/sim.py`: `league_ids` and `pairs` on `simulate_matchup`, `league_games`, and `matchup_block` passes every game. The owner's numbers are identical with or without them (tested).
  - `.gitignore`.
  - `.github/workflows/board.yml`: the test list only. The ledger step is unchanged; `ledger.py update` picks up `data/ledger_wide.json` beside the board.

## Open

- K/DEF free agents appear only when a board lists them, not the whole pool.
- Playoff weeks record no league games (review, `reports/ledger_wide_review.md`): Sleeper's playoff `matchup_id`s are regular-schedule placeholders until it processes the bracket. Recording them needs the bracket-rewritten matchups (`claude/bracket-odds`) and a league simulation without the median game.
- The first full-season sample is 2027 from Week 1. Season review §5 item 2 (WR vs Sleeper), item 7 (RB backups) and item 9 (build cadence: use `first` vs the last version) can be graded on it.
