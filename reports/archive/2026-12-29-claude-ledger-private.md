# Replaced wording, branch claude/ledger-private (29 Dec 2026)

Owner, option card 29 Dec 2026: "Move the ledger private (Recommended)". The code repo is public, so the prediction ledger (each published projection with its factor table) moved from its `ledger` branch to the private repo `louis-swanepoel1/nfl_fantasy_ledger`, read and pushed with the `LEDGER_TOKEN` secret. The line below is the text before the move; the new wording is in CLAUDE.md.

## CLAUDE.md

- **Prediction ledger** (`ledger` branch, private): freezes each pre-kickoff publication with its factor table and mean (`sleeper_pts`, `own_pts`, `mean_pts`, `own_model`), plus live ranks and trending adds (`signals_week_WW.json`). It reads the full board, `data/ledger_board.json` (git-ignored, never deployed); every published board (`data/board.json`, `data/boards/*.json`, `data/teams.json`) goes through `display.public_board`, which strips weights, coefficients and factor contributions (owner, 5 Dec 2026). Grade with `python scripts/grade_ledger.py --git-ref origin/ledger` (`reports/scorecard_2026.md`); 3+ weeks before any bias call.
