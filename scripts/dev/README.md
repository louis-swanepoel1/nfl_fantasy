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

## Rank freshness gate: `wrgate/`
```
RANKGATE_OUT=DIR python3 scripts/dev/wrgate/base.py walk          # own_model's two fits on every RB/WR row
RANKGATE_OUT=DIR python3 scripts/dev/wrgate/score_base.py         # gates, rolling rule, weight by scrape age
RANKGATE_OUT=DIR python3 scripts/dev/wrgate/score_blend.py --store STORES --walk WALK.npz   # the served WR number
```
Research only (`reports/research_rank_gate.md`); numpy. Any gate of `own_model.RANK_FRESH_DAYS` is a selection
between the two fits, so one walk scores them all. STORES holds `mat/`, `wf/` and `ranks/` (a private copy; read
only); WALK.npz is `wrrank/measure.py walk`'s. Tests: `tests/test_wrgate.py`.
