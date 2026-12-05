# Foundation Phase 2, job 7 (Scheme and play callers): status

- **Branch:** `claude/foundation-p2-j7` (worktree `.claude/worktrees/fj7`).
- **Done:** step 1, the facts loader `scripts/fs_facts_scheme.py` (participation 2018-25, FTN 2022-26, play-by-play
  defense allowed 2018-26, play callers 2018-26). Per-season cache `.cache/fs_scheme/scheme_{s}.json.gz` built for
  2018-2026 (about 2-3 s a season, 80 MB peak). Fetched through `sources.Fetcher`: `pbp_participation_2018..2025.csv`,
  `ftn_charting_2022..2026.csv`, `all_playcallers.csv`, `play_by_play_2018.csv.gz`.
- **Remaining:** fsg/scheme.py (priors, estimate, receiver splits, route share, FTN rates, personnel, oracle),
  tests, the estimate's quality numbers, the final report.

## Resume
`cd /home/user/nfl_fantasy/.claude/worktrees/fj7 && git pull -q origin claude/foundation-p2-j7 && python3 scripts/fs_facts_scheme.py check 2025`
