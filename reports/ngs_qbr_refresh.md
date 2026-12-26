# Next Gen Stats and ESPN QBR stuck at Week 13 (26 Dec 2026)

## What the page said
The live board's `warnings` read "Next Gen Stats: no update for 20 days (newest: Week 13) ..." and the same for
"ESPN QBR". Upstream was fresh: the nflverse `nextgen_stats` files (ngs_passing/rushing/receiving.csv.gz) were
modified 26 Dec 07:01 UTC and `espn_data/qbr_week_level.csv` 26 Dec 12:01 UTC. So the blend's live inputs from
these two sources stopped at Week 13 (games ended about 8 Dec).

## Cause
- `scripts/fs_facts.py` `Files.path` (old lines 200-222): a cached file was returned as it was, whatever its age.
  Only a missing file was fetched (non-gzip through `Fetcher._csv(..., max_age=float("inf"))`, gzip through
  `sources._get`). Decision 12 said so ("never refetched"), and `fs_facts_game.py` item 4 said "the live job
  refreshes it". For the board, no job did.
- `.github/workflows/board.yml` lines 324-343 and 501-518: the files only the blend reads (Next Gen Stats, QBR,
  play callers, participation, FTN, play-by-play history) leave the data cache and go into a `blend-src-<UTC day>`
  cache entry. A full build restores the newest entry (`restore-keys: blend-src-`) and saves a new one each day.
  The files inside it are the ones first downloaded (the first build after Week 13's data was published). Each
  day's entry carries them forward (`cp -a` keeps the old mtimes), and `Files.path` never fetches them again.
  `blend_live.py:415` (`fs_build.load([season], fetch=True)`) then reads Week 13 data, and
  `fs_build.stale_warnings` (`fs_build.py` decision 5) reports it correctly.
- The Tuesday training job wasn't affected. `scripts/dev/train_weekly.py` `refresh` (lines 191-224) downloads
  every current-season source again on each run, ngs_* and qbr_week_level.csv included. Its runs on 22, 23, 25 and
  26 Dec succeeded through Train. The store stamps hash what was read (`fs_facts_game` item 5), so its feature
  store already picks up the new weeks.
- Other board-cache files that only `Files` reads (current-season depth charts, PFR advanced stats, ep_weekly,
  play callers, draft and combine) had the same gap whenever no other fetcher refreshed them under the same name.

## Fix (`scripts/fs_facts.py`, decision 12 rewritten)
- `Files(cache_dir, fetch, log, current=None, max_age=None)`. A **live** file is one whose name carries no season
  (Next Gen Stats, QBR, games, ID map, play callers, draft, combine) or carries a season from `current` on
  (`Files.live`, `_SEASON_NAME`).
- With `fetch`, a live cached file older than `LIVE_MAX_AGE` (20 hours) is fetched again: at most once a day, and
  each day's first full build gets a refresh. The download is written whole (`.tmp`, then replace), plus a
  `.meta.json` for non-gzip files as `sources.Fetcher` writes it.
- **A failed refetch keeps the old copy.** It is read and logged ("kept old <name>: refetch failed: ...") and
  listed in `Files.kept`. The build never fails on it, and `fs_build.stale_warnings` keeps warning from the data.
- Past seasons' files and every `fetch=False` reader (`fs_live`, the checks) read the file as it is, as before.
- `fs_facts.load`, `fs_facts_game.add` and `fs_facts_scheme.add` pass `current=max(seasons)`. The
  `fs_facts_game` item 4 docstring is updated to match.
- Standard library only. No workflow change was needed: the day's first full build refetches and saves the
  `blend-src-<day>` entry. On 26 Dec, today's entry already holds the old files, so today's later full builds also
  refetch (about 6 MB). From 27 Dec the entry holds fresh files.

## Tests (`tests/test_fs_facts.py::TestLiveRefresh`, offline, numpy hidden, `sources._get` stubbed)
- `test_stale_live_file_is_refetched`: a QBR file 30 hours old is replaced, and the meta file is written.
- `test_stale_gzip_and_current_season_files_are_refetched`: an old gzipped NGS file and an old 2026 file are
  both refetched.
- `test_failed_refetch_keeps_old_file_and_logs`: when the fetch raises, the old rows are read, `kept` and the log
  line are set, `missing` stays empty and no `.tmp` file is left.
- `test_fresh_past_season_and_no_fetch_are_read_as_they_are`: a 2-hour-old file, a 2025 file and `fetch=False`
  make no calls. `LIVE_MAX_AGE` is at most a day.
- `test_live_rule` and `test_loaders_pass_the_current_season`.
- Mutations: setting `LIVE_MAX_AGE = inf` (the old behaviour) fails 4 tests. Reverting the scripts fails all 6.
- Touched suites (fs_facts, fs_team, fs_scheme, fs_avail, fs_role, train_workflow): 198 tests OK.

## Live check (26 Dec, scratch cache, stale Week-13 stand-ins aged 30 hours)
`Files(dir, fetch=True, current=2026)` refetched all four files (`refetched` = the 3 NGS files and
qbr_week_level.csv, `kept` = []):

| file | rows | newest 2026 regular-season week |
|---|---|---|
| ngs_passing.csv.gz | 6,430 | 16 |
| ngs_rushing.csv.gz | 6,572 | 16 |
| ngs_receiving.csv.gz | 15,900 | 16 |
| qbr_week_level.csv | 14,740 | 16 |

## Open
- No push to `blend-train` or store rebuild is needed for training: its refresh step already downloads these
  files each run. The board's NGS/QBR warnings clear on the first full build after this merges.
