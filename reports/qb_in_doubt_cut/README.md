# QB in-doubt cut: durable inputs

The inputs of `scripts/dev/qbdoubt/run.py` (the scores in `reports/registry/qb_in_doubt_cut.json`), `board.py`
(`board_flags.json`) and `mkjson.py` (`reports/qb_in_doubt_cut.json`). Round 1 (24 Dec 2026) read them from a
session scratch folder and another worktree's cache; round 2 (`r2_repro`) moved them here and re-ran from here with
zero numeric differences (3,117 numeric leaves compared; `scripts/dev/qbdoubt/compare.py`).

## Reproduce

```
export OPENBLAS_NUM_THREADS=1
python3 scripts/dev/qbdoubt/inputs.py      # rebuilds the large files, checks every sha256 (exit 1 on a mismatch)
python3 scripts/dev/qbdoubt/run.py         # writes .cache/research/qbdoubt/scores.json (about 10 s)
python3 scripts/dev/qbdoubt/compare.py     # every leaf against reports/registry/qb_in_doubt_cut.json; 0 differences
python3 scripts/dev/qbdoubt/board.py       # rewrites board_flags.json here; `git diff` shows nothing
python3 scripts/dev/qbdoubt/mkjson.py      # rewrites reports/qb_in_doubt_cut.json; `git diff` shows nothing
```

Never `run.py --record` on a reproduction: it appends a second set of results to the registry.

## Committed here

| file | bytes | sha256 | what it is | rebuild |
|---|---|---|---|---|
| `frame.json.gz` | 306,292 | `d84ad0ec266bdd9cb8eeb2568820cf82f9d0269141e0efc8286b914d4f650dbb` | the round-1 frame, 11,356 rows (QB 5,255, K 3,127, DEF 2,974; 2026 weeks 2-15), `gzip -9 -n`; the json inside has sha256 `9dc3e1d8830f03dfa9c21720769263a9b053297be6d93858527a103e02e571f5` | `python3 scripts/dev/qbkcalib/frame.py .cache <folder>` then `gzip -9 -n -c <folder>/frame.json`; `inputs.py` does the rebuild into `.cache/research/qbdoubt/` and says MOVED if the cache no longer gives the same frame (run.py keeps scoring this file) |
| `league_inputs.json.gz` | 7,525 | `e4ab99c81201e34f1444bd57e79c8da0e071dcb426fb43cc2ce906476c058be4` | roster_positions of leagues 989901107994345472 (2023), 1049438427567071232 (2024), 1180793812712361984 (2025), 1313900125680054272 (2026) and each matchup's roster_id and players, 2023-25 weeks 2-14, 2026 weeks 2-15: the only fields the auto-sub replay reads | `python3 scripts/dev/qbdoubt/inputs.py pack --fetch` (Sleeper's read-only `/v1/league/<id>` and `/v1/league/<id>/matchups/<week>`; checked byte-identical on 24 Dec 2026), or `inputs.py pack <folder> ...` from saved `league_<id>.json`, `sim_matchups_<season>_<week>.json`, `sleeper_league_<id>_matchups_<week>.json` |
| `board_flags.json` | 21,683 | `fc1dac62fadb0ad0a19d462d439e4ee4ca3d0279b9d9e3c12583eada95dd1bcf` | QB asterisks on the 12 saved boards (ledger 2026 Week 16, built 07:24 UTC = 09:24 SAST) under keep_095, qb_derived, mapped_calib, served_045 | `python3 scripts/dev/qbdoubt/board.py` |
| `inputs.json` | 944 | (holds the others) | sha256 of every input, and of the cache's 2026 matrix rows | by hand, only when an input is deliberately replaced |

Origin of the committed copies: round 1's frame and league files sat in a session scratch folder (the 2023-25 league
and matchup files were the Sleeper files saved for the league-sim tuning; 2026 came from the shared cache). The
packed league file was built from those folders and again from Sleeper's API: the two packs are byte-identical.

## Rebuilt, not committed (`.cache/research/qbdoubt/`, the shared cache)

| file | bytes | sha256 | rebuild |
|---|---|---|---|
| `frame.json` | 4,557,226 | `9dc3e1d8830f03dfa9c21720769263a9b053297be6d93858527a103e02e571f5` | `python3 scripts/dev/qbkcalib/frame.py .cache .cache/research/qbdoubt` (by `inputs.py`) |
| `ledger_2026_week_16.json` | 1,636,414 | `a64bf3bb57ad68f82c78188d1af52eb191843169e2443c473cff823a2441ed0d` | `git cat-file blob 5ca0c6b5bb955ff97e2cc78a2d6d5e141b3a9031`, else `git show origin/ledger:2026/week_16.json` (ledger commit b1912a34; `git fetch origin ledger` first if missing). Private: the full board with factor tables, never committed |

run.py also reads RB/WR/TE/K rows from `data/training/rows_<y>.json.gz` (committed) and the cache's
`.cache/matrix_rows_2026_02.json` ... `_15.json` (round 1: those 14 files concatenated in week order have sha256
`b7379f7751e6799e708f18da380ce03aa2c149a2af9eac4945098885ed9fda0e`). `inputs.py` checks them and run.py records the
weeks and sha256 it read in `scores.json` under `inputs`, so a moved cache is visible.
