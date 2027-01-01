# Replaced wording, branch claude/others-ledger (30 Dec 2026)

Owner, 30 Dec 2026 (option card): "Record them in the second build (Recommended)". The second publish (`others.yml`) now
records the other 11 boards' rows in the private ledger (`data/ledger_wide_others.json`, `ledger.py update-others`), and
both ledger pushes go through `scripts/ledger_push.py` (fetch, reset to the fetched head, re-apply, retry; never a force
push). The line below is the text before the change; the new wording is in CLAUDE.md (Build and deploy › Prediction
ledger) and `reports/others_ledger.md`.

## CLAUDE.md

- **Prediction ledger** (branch `ledger` of the private repo `louis-swanepoel1/nfl_fantasy_ledger`, `LEDGER_REPO` in the workflows and `scripts/ledger.py`; secret `LEDGER_TOKEN`; owner, 29 Dec 2026: "Move the ledger private"; without the secret nothing is recorded and the page says so, never the public repo): freezes each pre-kickoff publication with its factor table and mean (`sleeper_pts`, `own_pts`, `mean_pts`, `own_model`), plus live ranks and trending adds (`signals_week_WW.json`), and each delivered owner-board player's published rest-of-season weeks, if-plays weeks and delivery factors (`ros_weekly`, `ros_if_plays`, `ros_delivery`) for the rest-of-season guard (`season_guard.ledger_ros_pairs`). It reads the full board, `data/ledger_board.json` (git-ignored, never deployed); every published board (`data/board.json`, `data/boards/*.json`, `data/teams.json`) goes through `display.public_board`, which strips weights, coefficients and factor contributions (owner, 5 Dec 2026). Fetch it (`git fetch https://github.com/louis-swanepoel1/nfl_fantasy_ledger ledger:refs/remotes/ledger/ledger`), grade with `python scripts/grade_ledger.py` (`--git-ref` defaults to `ledger.ledger_ref()`, `ledger/ledger`) (`reports/scorecard_2026.md`); 3+ weeks before any bias call.
