# Foundation Phase 2, job 7 (Scheme and play callers): status

- **Branch:** `claude/foundation-p2-j7` (worktree `.claude/worktrees/fj7`).
- **Done:** step 1, the facts loader `scripts/fs_facts_scheme.py` (participation 2018-25, FTN 2022-26, play-by-play
  defense allowed 2018-26, play callers 2018-26). Per-season cache `.cache/fs_scheme/scheme_{s}.json.gz` built for
  2018-2026 (about 2-3 s a season, 80 MB peak). Fetched through `sources.Fetcher`: `pbp_participation_2018..2025.csv`,
  `ftn_charting_2022..2026.csv`, `all_playcallers.csv`, `play_by_play_2018.csv.gz`.
- **Done:** step 2, `scripts/fsg/scheme.py` (groups scheme_def, scheme_off, scheme_player, scheme_oracle; prior,
  estimate, receiver splits, route share, FTN rates, personnel, play callers). `python3 scripts/fs_facts_scheme.py
  quality 2020 2021 2022 2023 2024 2025` prints the estimate's out-of-sample quality (about 7 s).
- **Remaining:** tests (`tests/test_fs_scheme.py`, fixtures), the deliberate break, the final report.

## Resume
`cd /home/user/nfl_fantasy/.claude/worktrees/fj7 && git pull -q origin claude/foundation-p2-j7 && python3 scripts/fs_facts_scheme.py check 2025`
