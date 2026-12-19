# Rain input switched on at WR and TE: the build (19 Dec 2026)

> **Resume note.** Done and committed: A wiring with the switch off (00aebb0: flag-only `rain_mm` store column,
> history join, `PACK_KEYS`, `FIELDS_VERSION` 18, fast state 2, next week and neutral rows without rain, forecast log
> in the ledger signals, archive fallback); B the switch on and the tests (`tests/test_rain_switch.py`, 17 mutations
> caught). **Running:** step 6, the store rebuild off and on. Off root: the detached worktree
> `.claude/worktrees/rain2off` at 00aebb0; on root: this worktree; each has a private `.cache` copied from the
> `wrfix` worktree's (the raw files the published version 17 stores were built from). Driver, logs, the branch's
> stores and the ledger signals: the session scratchpad's `rain2/` (`run.sh ROOT on|off`, `on.log`, `off.log`, `br/`,
> `ledger/`); if the scratchpad is gone, re-create them (`git archive origin/blend-train`, `git archive origin/ledger`)
> and run `scripts/dev/rzfix/rebuild_blend.sh` with `SKIP_REFRESH=1 PY=python3` in each root.
> **Next:** `scripts/dev/rainx/fullcheck.py score` and `same`, the Week 15 replay (off v on), the gate
> (`scripts/dev/gate.py --no-numpy`), then the docs (CLAUDE.md bullet, BACKLOG, this report's tables and push list).

> **Checkpoint, 19 Dec (tokens short).** Steps 1-5 and 7's tests are done and committed (code, 24 tests in
> `tests/test_rain_switch.py`, 17 mutations caught). Step 6 in progress: `/tmp/claude-0/-home-user-nfl-fantasy/49b152fd-9444-5709-ad69-3ddcc86b5199/scratchpad/rain2/run2.sh` (log `on2.log`) is
> rebuilding the on root's matrices, WR and TE files, then extend, backfill, `current`, `verify`; it ends with "done".
> **Exact next commands**, from this worktree, once `on2.log` says done:
> 1. `python3 scripts/dev/rainx/fullcheck.py score ../rain2off/.cache/blend/mat ../rain2off/.cache/rain/wf_new .cache/blend/mat .cache/rain/wf_new`
>    (the full-check table; a first run before the flag fix is in `/tmp/claude-0/-home-user-nfl-fantasy/49b152fd-9444-5709-ad69-3ddcc86b5199/scratchpad/rain2/fullcheck.txt`: level, no rain effect, void).
> 2. `python3 scripts/dev/rainx/fullcheck.py same ../rain2off/.cache/blend/mat .cache/blend/mat .cache/blend/wf /tmp/claude-0/-home-user-nfl-fantasy/49b152fd-9444-5709-ad69-3ddcc86b5199/scratchpad/rain2/br/wf` (RB identical).
> 3. Off exports for the Week 15 movers: copy `.cache/blend/wf/RB.json.gz` to `../rain2off/.cache/blend/wf/`, then in
>    `rain2off`: `train_weekly.py _step current 2026 14`; score this week's rows off against on (`scripts/dev/blend_check.py --switch on --out DIR` in each root).
> 4. `python3 scripts/dev/gate.py --no-numpy` (a `FIELDS_VERSION` step may need `research_player_effect.py main`, `banded`, `pack`, as in `reports/wr_fix.md` section 8).
> 5. Docs: CLAUDE.md Blend bullet, BACKLOG's Rain entry, this report's tables and the blend-train push list
>    (`bakeoff/champ.json.gz`, `fstore/bm_*`, `fstore/lb_*`, the three `wf/*.json.gz`, `models/`; after the merge only),
>    `docs_check.py --base origin/main`. Then remove the `rain2off` worktree. If the scratchpad is gone:
>    `git archive origin/blend-train` and `origin/ledger`'s signals, and `scripts/dev/rzfix/rebuild_blend.sh` with `SKIP_REFRESH=1 PY=python3`.
> Not committed yet: `data/models/` (written by `current`), the docs. Keep pooled or 1+ mm z < -2 at a position = that position off.

## Full check, raw output (`fullcheck.py score`, off against on, weekly refits, 19 Dec)

```

### WR: rows 13331, 1+ mm rows 423, top rows in 1+ mm 65
miss, all rows: 4.4451 -> 4.4439, +0.025% (z +1.52); won/tied 3/6; seasons +0.16 +0.03 -0.03 -0.02 -0.00 +0.01; 2026 +0.01% (z +0.4)
1+ mm rows: +0.81% (z +1.7, n 423); any rain 0.1+: +0.20% (z +1.5, n 1675); top rows: +0.09% (z +2.7, n 2352); top rows in 1+ mm: +2.65% (z +2.5, n 65)
the member alone (L2, weekly refits): +0.02% (z +0.4, n 13331)
close calls picked right: 53.83% -> 53.88% (43039 pairs); one player in 1+ mm: 53.01% -> 53.69% (2342 pairs)
moves on 1+ mm rows: mean -0.317, top rows -0.541; share of 1+ mm rows above the number 45.6% -> 47.3%; largest move on an indoor row 0.206; mean |move| off rain rows 0.0166
protocol.verdict: sound; clearly harmful (pooled or 1+ mm rows z < -2): False

### TE: rows 7984, 1+ mm rows 262, top rows in 1+ mm 36
miss, all rows: 2.9422 -> 2.9422, +0.000% (z +0.03); won/tied 3/6; seasons -0.04 +0.03 +0.04 -0.03 -0.01 +0.01; 2026 +0.01% (z +0.4)
1+ mm rows: +0.13% (z +0.4, n 262); any rain 0.1+: +0.04% (z +0.5, n 989); top rows: +0.00% (z +0.2, n 1176); top rows in 1+ mm: n/a
the member alone (L2, weekly refits): -0.00% (z -0.1, n 7984)
close calls picked right: 54.50% -> 54.49% (12669 pairs); one player in 1+ mm: 54.34% -> 54.34% (783 pairs)
moves on 1+ mm rows: mean -0.096, top rows -0.195; share of 1+ mm rows above the number 39.3% -> 40.8%; largest move on an indoor row 0.086; mean |move| off rain rows 0.0083
protocol.verdict: sound; clearly harmful (pooled or 1+ mm rows z < -2): False

```
