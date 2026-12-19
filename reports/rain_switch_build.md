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
