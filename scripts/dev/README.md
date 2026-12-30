# Check tools (scripts/dev/)

**Use these; do not write a new harness.** If one lacks something, add it here with a test in
`tests/test_dev_tools.py`. Standard library only. Each prints a short table and exits non-zero on
failure. None of them touches the checkout, the snapshot or the network.

## Boards: `boards.py`
```
# 1. All 12 boards for a checkout, offline (network blocked, clock frozen at the snapshot's time)
python3 scripts/dev/boards.py build --tree . --cache SNAPSHOT --out OUT/after --teams all
#    --teams 11: the owner's board alone. One line per team (built / failed, seconds); log: OUT/after/build.log
# 2. Before and after, team by team (exit 0 identical, 1 different)
python3 scripts/dev/boards.py diff OUT/before OUT/after --ignore generated_at
#    Sections that differ and how many fields, then "team | where | before | after" for each
#    changed text, then "N of 12 identical".
# 3. Every card, suggestion title and why, with its length and sentences (page-only reviews)
python3 scripts/dev/boards.py texts OUT/after --max 140 --over
# 4. A snapshot of a checkout's cache, so builds still work after the scratch folder is cleared
python3 scripts/dev/boards.py snapshot --from .cache --to SNAPSHOT
```
Every built board's first screen (a dev check; the deploy gate skips it): `PAGE_BOARDS=OUT/after python3 -m unittest tests.test_page.Page.test_lineup_starts_on_the_first_screen_on_every_built_board`.
A build copies the snapshot (about 1.2 GB) to the temp folder, one copy at a time, and removes it.
Build "before" from a checkout of the base commit (`git worktree add`), never by stashing.

## Deploy gate: `gate.py`
```
python3 scripts/dev/gate.py --no-numpy --extra tests.test_my_new_module
python3 scripts/dev/gate.py --only tests.test_auto_sub tests.test_suggestions
```
The offline list from `.github/workflows/board.yml`, network unreachable, numpy hidden as in CI.
Prints "Ran N tests ... OK/FAILED" and each failing test with its error line. `--tree DIR`: another checkout.

## Mutations: `mutate.py`
```
python3 scripts/dev/mutate.py SPEC.json --only N1 N8
```
SPEC is a JSON or Python-literal list of `{"id", "what", "file", "old", "new", "tests"}`: `old`
must occur exactly once in `file`; `tests` are the modules that should catch it. Each is applied to
a scratch copy of the tree, tested and restored. Prints `id: caught|MISSED | what | first failing
test`, then "N of M caught"; a test that already fails unmutated is not a catch. Exit 1 on a miss.

## Docs moves: `docs_check.py`
```
python3 scripts/dev/docs_check.py --base origin/main
```
Every line and rule token of the old CLAUDE.md, `.claude/rules/*.md` and BACKLOG.md must still be in the new
files, `reports/rules_detail.md` or `reports/archive/*.md`; ends "missing lines and tokens: N", exit 1 if N > 0.
Replaced CLAUDE.md or rules wording goes verbatim to a new file per branch, `reports/archive/<yyyy-mm-dd>-<branch>.md`
(`/` as `-`), under a heading naming its source file; never edit another branch's file (owner, 27 Dec 2026).

## PR-ready: `pr_ready.py`
```
python3 scripts/dev/pr_ready.py                      # before every PR (about 5 minutes)
python3 scripts/dev/pr_ready.py --only tests.mod ... # narrow branch: these modules in both gate runs
```
Runs `gate.py` with numpy and with `--no-numpy`, `docs_check.py --base origin/main` and
`git merge-tree --write-tree HEAD origin/main` (`--base REF` for another branch), and prints exactly three lines,
`gate: PASS | numpy: Ran N tests ... | no numpy: Ran N tests ...`, `docs: PASS | missing lines and tokens: 0`,
`merge: PASS | no conflicts with origin/main` (FAIL with the failing mode, the missing count or the conflicted
files). Exit 1 if any fails; `--verbose` adds each tool's tail on stderr. Paste the three lines in the PR body.

## Build delivery times: `build_lag.py`
```
python3 scripts/dev/build_lag.py --days 14 --cache SCRATCH/build_lag_cache   # add --json for the raw numbers
```
The one tool here that uses the network: `gh api` REST (runs and their jobs of the scheduled board.yml
runs), every response cached under `--cache`. Per regular run, cron firing to run start (d), run start to
deploy finish (D) and their sum (lag); the registered green-grace rule for the build status (largest on-time
lag, rounded up to 0.25 h; reports/registry/build_status.jsonl, build_status_r2) with its guards.

## One-source audit: `onesource/audit.mjs`
```
node scripts/dev/onesource/audit.mjs SITE OUT.json [owner,1,5]   # SITE holds index.html and data/ (board.json, boards/N.json)
```
What every view of the page prints, per board, so one quantity can be compared across views (owner, 28 Dec 2026:
"Same data displaying differently depending on location is inexcusable"). A phone browser (Playwright, as
`tests/smoke.mjs`), the clock frozen at each board's `generated_at`, the owner's board and `?team=1..12`; every view
from the bottom bar and the More sheet, every folded row and Future lineups tab opened. Per view: `named` (hero score,
bar labels, win ring, Starters band, Wrap score, tiles), `rows` (each element with a player id: summary and opened
text), `tabs`, `text`; plus the More sheet's lines and Start/Sit as the page's own `ssHalf` draws each rostered
player. It reads only and checks nothing: run it on the base commit and on the change and diff the two files
(`reports/one_source_audit.md` holds the before table). Needs `NODE_PATH` to reach Playwright where it is not local.
