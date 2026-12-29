# Private assets: models, settings files and rank history on the private repo

Owner, 29 Dec 2026 (chat): "move what we want to keep private/proprietary to the private repository as long as it
does not hinder the board builds or go's over action minutes"; option card the same day: "Models, settings, ranks
(Recommended)". Pre-registration: `reports/registry/private_assets.jsonl` (primary `private_assets`, bars P1-P8,
commit 83f192d9). This round ran on Opus (owner, 26 Dec 2026: "Carry on on Opus (Recommended)").

Status: part 1 of 3 (task t1: the tool, the inventory, the fit-tool notes). Tasks 2 (loaders, graceful when missing)
and 3 (workflows, `.gitignore`, removing the tracked copies, CLAUDE.md, the deploy order and the history caveat)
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

- Task 2: loaders read `assets.missing_reason` for `inp.warnings`; the Blend falls back to own_model with its warning;
  ranks -> rank-free; asset tests skip with a reason when a file is missing.
- Task 3: `git rm --cached` the MANIFEST paths, `.gitignore` them, add `scripts/assets.py fetch` before every reader in
  board.yml and train_blend.yml, `push` in train_blend.yml and blend-train in the private repo, add `tests.test_assets`
  to OFFLINE_TESTS, CLAUDE.md, the deploy order (push the assets branch before merging) and the history caveat (old
  copies stay readable in the public history; not rewritten).
