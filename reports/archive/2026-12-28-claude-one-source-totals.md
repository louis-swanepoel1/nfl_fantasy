# Replaced wording, branch claude/one-source-totals (28 Dec 2026)

Owner, 28 Dec 2026: "Is should be pulled from one source, should it not?" The lines below are the text before the one-source change; the new wording is in CLAUDE.md and `.claude/rules/page.md` (the page's own row sum `rowPts` became `team_score.row_pts` and `board.score`).

## CLAUDE.md

- **Median, not mean,** at QB/RB/WR/TE (graded on MAE). Sums use the mean (`mean_pts`): team totals, win %, ranges, league odds. Per-player numbers for a coming week (Start/Sit, Future lineups, Future weeks) are on This week's basis, median × that week's chance (`week_value`, `players[].weeks_shown`; owner, 14 Dec 2026, `reports/future_weeks_basis.md`); each week's total keeps the mean.

- **One method per quantity** (`reports/code_review_2026_11_30.md`): rest of season `Ctx.ros_live`; week-keyed dicts `scripts/weekkeys.py` (`wk_get`, `wk_items`), never `d.get(str(w))`; lineup and slots `scripts/lineup.py` (bye cover: `suggestions.slots_filled`); lineup worth after a move `model.week_planner`; an absent starting QB `qb_context.out_starter`; short names `suggestions.last_name`, `suggestions.short_names` (copies left: `future.short`, the page's `qbLast`); statuses `scripts/status.py` (the page's JavaScript still has its own copy). Only Questionable, Doubtful, Out or long-term statuses are injury evidence for a return curve; nobody "can go on IR" without a reserve slot. (d: Working agreement › One method per quantity)

## .claude/rules/page.md

  - **One number per row; the Starters total is expected points** (`rowPts`, `shownPts`): scored once kicked off, slot worth with a sub to play, else projection × chance.

- **Smoke test** (`tests/test_page.py`, `tests/smoke.mjs`) fails on any JS error, a missing key section, sideways scroll, a control under 44px, Sleeper numbers outside How this works, text over 2 sentences or 140 characters, the word "slot", "if he plays" or a missing asterisk, a later-week number without its tag, a QB-changes line with the same man on both sides, wrong suggestion folding (360x640, 390x664), the lineup comparison, ranked adds or trade search below the first screen, starters that don't add to the total, a Future weeks block on This week, an auto-sub that states its time twice, a QB-changes reason ("Out", "depth chart", "Sleeper lists", "Your players", an arrow), a missing or doubled better/worse line, one without Better/Worse, or one against his own QB change chip, a method sentence (pick hunt notes, keepers' surplus basis, play-caller research) outside How this works or not there once, a "lit green" note on Start/Sit, a Good stashes row with its number twice, off the name's line or without padding, a "Final" on a score the build didn't see final or an over game without its "As of" chip (`tests/smoke_timing.mjs`), and the team picker flow. (d: Page › Smoke test)
