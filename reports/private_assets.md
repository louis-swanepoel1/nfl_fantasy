# Private assets: models, settings files and rank history on the private repo

Owner, 29 Dec 2026 (chat): "move what we want to keep private/proprietary to the private repository as long as it
does not hinder the board builds or go's over action minutes"; option card the same day: "Models, settings, ranks
(Recommended)". Pre-registration: `reports/registry/private_assets.jsonl` (primary `private_assets`, bars P1-P8,
commit 83f192d9). This round ran on Opus (owner, 26 Dec 2026: "Carry on on Opus (Recommended)").

Status: parts 1 and 2 of 3 (task t1: the tool, the inventory, the fit-tool notes; task t2: graceful when missing,
asset tests skip). Task 3 (workflows, `.gitignore`, removing the tracked copies, CLAUDE.md, the deploy order and the history caveat)
finish this report.

## The tool: `scripts/assets.py`

Standard library and the git binary only (numpy-free). `MANIFEST` at the top of the script is the one list of private
paths; everything else (loaders' warnings, `.gitignore` checks, workflows, tests) reads it.

| Command | What it does |
|---|---|
| `fetch [--root .] [--strict]` | Shallow fetch (`--depth 1`) of the private repo's `assets` branch into a temp dir, then copies only MANIFEST paths into place: a path outside MANIFEST, with `..`, absolute, or reached through a link is refused and never written; nothing local is deleted. One line: `assets: fetched N files, X MB, Y s (assets @ sha)`. No token in CI, the repo unreachable or no branch: `::warning::assets not fetched (<reason>)`, exit 0 (the build still runs); `--strict` exits 1. Never a public copy. Records the branch's file list (names only) in `.cache/assets_tree.json` for `check`. |
| `push [--root .] [-m MSG]` | Fetches the branch (starts it as an orphan when absent), copies this tree's MANIFEST files over, commits only if something changed, pushes. Prints changed names, never contents. Never deletes a file on the branch. |
| `check [--root .]` | Exit 1 naming each missing expected file (the 16 MANIFEST files, `data/models/blend_{RB,TE,WR}` non-empty, and every path the last fetch found); else exit 0. |

Helpers for task 2: `assets.present(root)`, `assets.missing(root)`, `assets.missing_reason(path)` ("range_params.json
missing: private assets not fetched (scripts/assets.py fetch)"), `assets.files(root)`, `assets.allowed(rel)`.

Remote: `LEDGER_REPO` (louis-swanepoel1/nfl_fantasy_ledger) by default; `ASSETS_REPO` overrides the repo, `ASSETS_URL`
the whole URL (tests use a local bare repo). With `LEDGER_TOKEN` set the URL is
`https://x-access-token:${LEDGER_TOKEN}@github.com/<repo>.git` with `-c http.https://github.com/.extraheader=`, exactly
as board.yml's ledger step; without it, the session's own git credentials. No new secret. All git output is redacted
(the token, the URL, any `x-access-token:` line) before a line of it is shown; `GIT_TERMINAL_PROMPT=0` and a 180 s
timeout per git call, so a build never hangs on a prompt.

## Inventory: every file under data/

Writers from `grep` of `scripts/` (dev tools included); runtime readers from `grep` of `scripts/*.py` and `tests/*.py`
(by file name; data/models also through `blend_model.py`/`blend_live.load_models`). Verdict rule (brief): MOVE only if
a fit or research script writes it and it holds fitted numbers; switches, guards, config-like files, the trade-value
history, weather and training rows stay public.

| Path | Writer | Verdict | Reason | Runtime readers |
|---|---|---|---|---|
| data/models/** (blend_RB 8 files, blend_TE 5, blend_WR 5; 2.1 MB) | train_blend.py current (via dev/train_weekly.py `current`); dev/train_weekly.py overlay from blend-train | MOVE (fixed) | fitted blend exports (trees, regressions, shifts) | blend_model.py, blend_live.py, train_blend.py, research_ranks_back.py; test_blend_live, test_own_model, test_train_workflow |
| data/keepers_carry_params.json | dev/carrygames/carry_score.py params | MOVE (fixed) | fitted carryover ridge | keepers.py; test_carry_games |
| data/keepers_params.json | keepers_fit.py (fit, prospect) | MOVE (fixed) | fitted keeper and prospect model | keepers.py, keepers_fit.py; test_display, test_keepers |
| data/line_estimate_params.json | dev/lineest/export.py; dev/train_weekly.py line-params / line-params-overlay | MOVE (fixed) | fitted team ratings | line_estimate.py; test_line_guard_wiring |
| data/qb_upgrade_params.json | qb_upgrade_fit.py | MOVE (fixed) | fitted QB-upgrade layer | own_model.py, qb_quality.py |
| data/range_params.json | research_ranges.py params | MOVE (fixed) | fitted card ranges | sim.py, derived_calib.py, card_range_tune.py, research_*; test_ranges, test_sim_refit, test_derived_calib, test_range_spread_switch, test_sim_tune_switch |
| data/returns_params.json | returns_fit.py params / hurt-served; dev/keyrole/write_lam.py | MOVE (fixed) | fitted return curves, hurt family, lam | returns.py, waivers.py, season_guard.py, derived_keyrole.py; test_returns, test_hurt_this_week, test_hurt_last_game, test_derived_keyrole, test_season_guard, test_waiver_streams |
| data/sim_params.json | sim_fit.py params | MOVE (fixed) | fitted simulator (spreads, correlations) | sim.py, derived_calib.py, research_*; test_sim, test_sim_refit, test_league_sim, test_switch_board, test_derived_calib, test_range_spread_switch, test_sim_tune_switch |
| data/sim_params_tuned.json | sim_tune.py (derived settings; the file holds its output) | MOVE (fixed) | tuned odds settings (switch off) | sim.py (only while sim_tune_switch is on); test_sim_tune_switch |
| data/training/ecr_hist.json.gz | ecr_hist.py pack (copy of .cache/ecr_hist.json.gz) | MOVE (fixed) | FantasyPros weekly rank history: their terms bar republishing | ecr_hist.py (blend RB/TE rank member), blend_live, train_blend, features_store; test_rank_ledger |
| data/training/dyn_ranks.json.gz | keepers_fit.py | MOVE (fixed) | dynasty rank history (same terms) | keepers_fit.py; test_keepers |
| data/play_calib.json | dev/pcalib/params.py | MOVE (candidate) | fitted chance-of-playing calibration | play_calib.py (status, matrix, model), derived_r6.py |
| data/play_calib_qbk.json | dev/qbkcalib/run.py --params | MOVE (candidate) | fitted QB/K chance calibration | play_calib.py, derived_r6.py |
| data/plays_hurt.json | dev/playshurt/params.py | MOVE (candidate) | fitted if-plays discount by practice line | plays_hurt.py, model.py, blend_live.py, derived_r6.py |
| data/next_week_band.json | dev/futurenext/next_band.py | MOVE (candidate) | fitted output-guard band (means, SDs) | blend_live.py; test_blend_live, test_next_week_switch |
| data/range_spread.json | card_range_tune.py (derived spreads; the file holds its output) | MOVE (candidate) | derived card-range spread (switch off) | sim.py (only while range_spread_switch is on), card_range_tune.py; test_range_spread_switch, test_sim_tune_switch |
| data/script_adj.json | fit_script_adj.py | MOVE (candidate) | fitted game-script layer | script_adj.py (matrix, qb_quality, own_gap); test_script_adj |
| data/blend_switch.json | owner's word (hand) | STAY | switch | blend_live.py, model.py; many tests |
| data/own_switch.json | own_model.switch_verdict | STAY | switch | own_model.py, matrix.py, challengers.py, grade_ledger.py, season_guard.py |
| data/next_week_switch.json, healthy_switch.json, line_estimate_switch.json, range_spread_switch.json, sim_tune_switch.json | hand / decision tools | STAY | switches | their modules |
| data/season_guard.json | season_guard.py | STAY | guard flags, no fitted numbers | build_board.py, returns.py, season_guard.py, ... |
| data/fit_seasons.json | hand | STAY | config (seasons to fit) | model.py |
| data/experiments.json | own_model_exp.py | STAY | experiment config | own_experiments.py, own_model_exp.py |
| data/league_backtest.json | league_backtest.py | STAY | league backtest summary (brief: stays) | league_sim.py |
| data/trade_values_history.json | trades.py (every build) | STAY | build history | trades.py |
| data/weather/game_wx.json | game_wx.py | STAY | weather backfill (brief: weather stays) | game_wx.py |
| data/training/rows_20{20..25}.json.gz | dev row packers | STAY | training rows (raw stats) | own_model.py, tests |
| data/training/player_effect.json.gz, rain_hist.json.gz, repack.json | research packers | STAY | training packs (brief: stay) | own_model.py, blend_model.py, game_wx.py, matrix.py |

MANIFEST: 17 entries (one `data/models/**` glob plus 16 files); 34 files, 2.79 MB on today's tree.

## Fit tools (bar P6)

Each writer of a MANIFEST file prints, after writing, `wrote <path>: run scripts/assets.py push to keep it`
(`assets.note_written`; prints nothing for a path outside MANIFEST or outside the repo, e.g. a test's temp file; no
behaviour change): sim_fit.py params, research_ranges.py params, returns_fit.py (params and hurt-served),
qb_upgrade_fit.py, keepers_fit.py (fit, prospect, dynasty pack), dev/lineest/export.py, dev/train_weekly.py
(`current`), fit_script_adj.py, dev/pcalib/params.py, dev/qbkcalib/run.py --params, dev/playshurt/params.py,
dev/futurenext/next_band.py, dev/carrygames/carry_score.py params, dev/keyrole/write_lam.py. Not printed:
dev/train_weekly.py overlay and line-params-overlay (a sync from blend-train at build time, not a fit), and the two
hand-assembled candidates (sim_params_tuned.json, range_spread.json: no script writes the file).

## Tests (`tests/test_assets.py`, 16 tests, offline, numpy hidden or not)

A local bare repo with an `assets` branch holding fake MANIFEST files plus two non-manifest files: fetch lands only
MANIFEST files and check passes; one deleted -> check exits 1 naming it; one modified and pushed -> one new commit with
only that file; push unchanged -> no commit; push to an empty repo starts the branch; unreachable -> exit 0 with
`::warning::`, `--strict` exit 1; no branch and CI without a token -> soft warning; `LEDGER_TOKEN=secret-...` never in
stdout/stderr (fetch, fetch --strict, push, all failing), and git's own output is redacted; traversal and links
refused; the fixed MOVE list and the moved candidates are in MANIFEST, switches and public files are not; every fit
tool calls `note_written`. Mutations (each fails a test, then restored): copy everything (filter off) -> 2 fail;
drop data/sim_params_tuned.json from MANIFEST -> 2 fail; no redaction of git output -> 1 fails.

## Fetch time (diagnostic `private_assets_fetch_seconds`)

A bare repo built from the real current asset files (34 files, 2.79 MB on disk, 1.8 MB packed), `scripts/assets.py
fetch` into a scratch root 3 times: 0.3 s, 0.3 s, 0.3 s (median 0.3 s), every file byte-identical to the tree's
copy. Local only: over GitHub add the HTTPS round trips and a 1.8 MB download, a few seconds at most; bar P7 (< 30 s a
build) is measured in CI by task 3.

## Open (tasks 2 and 3)

- Task 2: done (section below).
- Task 3: `git rm --cached` the MANIFEST paths, `.gitignore` them, add `scripts/assets.py fetch` before every reader in
  board.yml and train_blend.yml, `push` in train_blend.yml and blend-train in the private repo, add `tests.test_assets`
  to OFFLINE_TESTS, CLAUDE.md, the deploy order (push the assets branch before merging) and the history caveat (old
  copies stay readable in the public history; not rewritten).

## Graceful when missing (bar P4; task t2)

Task t2 ran on Opus (owner, 26 Dec 2026: "Carry on on Opus (Recommended)"). File-path plumbing and warnings only: no
number, switch or model logic changed.

**Today's behaviour, reader by reader** (read from the code, then a replay of Week 16 on a copy of the tree with every
MANIFEST file removed): every runtime reader already served a default without its file, so the build never crashed;
what was missing was saying so. `sim.load_params`/`load_range_params` -> `{}` (no ranges, odds on the simulator's
defaults); `returns.load_params` -> None (status-only curves); `line_estimate.load_params` -> None (today's
last-8-games lines); `keepers.load_params` -> `{}`, `carry_derived` -> None; `qb_quality._upgrade_params` -> `{}`
(no QB-upgrade layer); `play_calib.load`/`load_qbk` -> None (the report's chance); `plays_hurt.load` -> None (no
discount); `script_adj.load` -> `{}` (multiplier 1); `blend_live.next_band` -> None (the export's own band);
`ecr_hist.provider` -> the local pack in `.cache`, else None (rank-free RB/TE, as under 30% coverage);
`season_guard._hurt_served_applied` raises, caught as "pending"; the blend exports -> `file_missing`, own_model with
its page line. `data/training/dyn_ranks.json.gz` has no runtime reader (only `keepers_fit.py`, offline).

**What changed:**
- `model.private_asset_paths()` / `private_asset_warnings()`: the files this build reads, at each reader's own path
  constant (read at call time), and one line per missing file, `<file> missing: private assets not fetched
  (scripts/assets.py fetch)` (`assets.missing_reason`), added once per board at the top of `build_board` (so on the
  page, under the failing-section rule). A file read only behind a switch (sim_params_tuned, range_spread,
  line_estimate_params, play_calib, play_calib_qbk, plays_hurt, next_week_band) counts only while that switch is on.
- `blend_live`: a new REASON `assets_missing` ("the new model's weekly file wasn't fetched from the private assets")
  when a position's export folder is absent or empty (`export_present`), on the full path (`load_models`) and the fast
  path (`_read_copy`, instead of "changed since the last full build"). Same fallback as before: that position on
  own_model with its plain page line.
- `returns.load_params` and `script_adj.load` read their path constant at call time (the default was bound at
  import), so the warning and the reader always look at the same file.
- Never a public copy: no reader downloads anything; ECR's only other source is the local pack.

**Tests** (`tests/test_assets_missing.py`, 21, offline, numpy hidden): per settings file (13 readers, plus the two
switch-gated candidates and an off-switch case): the reader's path at a missing temp path -> no exception, its
default, and the line in `private_asset_warnings`, once. Ranks: provider None, `_ecr` None (rank-free), line present.
Blend: `load_models` -> `assets_missing` for each position, the fallback line names the private assets, an empty folder
counts as absent, the fast copy reads `assets_missing`. Integration: the offline fixture board (with waivers) with every
asset path redirected builds, has players, and lists each read file's line exactly once; with the assets present it
lists none. Mutations (each restored): `plays_hurt` dropped from `private_asset_paths` -> 2 fail; the `build_board`
append removed -> 1 fails; the blend's `assets_missing` code removed -> 1 fails.

**Asset tests skip with the reason** (`tests/assets_skip.py`: `needs_assets(*paths)`, `load_or_none`): applied to the
29 test files' classes or methods that read a real asset (found by running every suite on a tree without the assets),
skip message `private assets not fetched: run scripts/assets.py fetch (<missing paths>)`. One assertion changed:
`test_blend_live.Fallbacks.test_missing_export` now expects the `assets_missing` line (an absent export folder is the
private assets not fetched). With the assets present the counts are unchanged (the 30 touched suites: 641 tests,
6 skipped, before and after; plus 21 new).

**Diagnostic `private_assets_missing_board`** (replay of Week 16 on a tree with every MANIFEST file removed, new code):
the board builds; no section drops (same top-level sections as with the assets; this replay has no matchup block
either way); 18 new warnings: the 15 file lines (sim_params, range_params, returns_params, line_estimate_params,
keepers_params, keepers_carry_params, qb_upgrade_params, play_calib, play_calib_qbk, plays_hurt, script_adj,
next_week_band, ecr_hist, and, with their switches on, sim_params_tuned and range_spread) and "RB/WR/TE numbers use
the earlier model this build: the new model's weekly file wasn't fetched from the private assets." The full offline gate
on that tree, numpy hidden: Ran 4667 tests, OK (skipped=233; the first run, before the indirect suites were marked, had 19 failures in 9 suites, now skipped with the reason).

**P1 identity, presence case** (all assets in place, this branch vs its base b5e58fdd):
- Offline fixture board (tests/fixtures.inputs, with and without waivers): byte-identical JSON (sha256 60cea586...).
- `build_board.py --replay 16`, run twice per tree: every this-week player row (all fields but the later-week ones),
  the lineup, the warnings and the waivers block are identical. The other differences (115 and 418 paths) sit only in
  next week, weather and later weeks, and are noise of the replay itself: two replays of the unchanged base differ in
  907 such paths (it fetches live weather and next-week inputs). So the replay is not hermetic; task 3's P1 check (assets
  fetched from a local bare repo) needs a frozen build: `scripts/dev/boards.py build` with a fresh snapshot (the one in
  the scratchpad, clock 27 Dec 21:30, holds a games.csv older than its 3-hour freshness, so its build stops at the
  schedule fetch).
