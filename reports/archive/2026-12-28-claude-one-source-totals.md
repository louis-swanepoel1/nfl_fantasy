# Replaced wording, branch claude/one-source-totals (28 Dec 2026)

Owner, 28 Dec 2026: "Is should be pulled from one source, should it not?" The lines below are the text before the one-source change; the new wording is in CLAUDE.md and `.claude/rules/page.md` (the page's own row sum `rowPts` became `team_score.row_pts` and `board.score`).

## CLAUDE.md

- **Median, not mean,** at QB/RB/WR/TE (graded on MAE). Sums use the mean (`mean_pts`): team totals, win %, ranges, league odds. Per-player numbers for a coming week (Start/Sit, Future lineups, Future weeks) are on This week's basis, median × that week's chance (`week_value`, `players[].weeks_shown`; owner, 14 Dec 2026, `reports/future_weeks_basis.md`); each week's total keeps the mean.

- **One method per quantity** (`reports/code_review_2026_11_30.md`): rest of season `Ctx.ros_live`; week-keyed dicts `scripts/weekkeys.py` (`wk_get`, `wk_items`), never `d.get(str(w))`; lineup and slots `scripts/lineup.py` (bye cover: `suggestions.slots_filled`); lineup worth after a move `model.week_planner`; an absent starting QB `qb_context.out_starter`; short names `suggestions.last_name`, `suggestions.short_names` (copies left: `future.short`, the page's `qbLast`); statuses `scripts/status.py` (the page's JavaScript still has its own copy). Only Questionable, Doubtful, Out or long-term statuses are injury evidence for a return curve; nobody "can go on IR" without a reserve slot. (d: Working agreement › One method per quantity)

## .claude/rules/page.md

  - **One number per row; the Starters total is expected points** (`rowPts`, `shownPts`): scored once kicked off, slot worth with a sub to play, else projection × chance.

- **Smoke test** (`tests/test_page.py`, `tests/smoke.mjs`) fails on any JS error, a missing key section, sideways scroll, a control under 44px, Sleeper numbers outside How this works, text over 2 sentences or 140 characters, the word "slot", "if he plays" or a missing asterisk, a later-week number without its tag, a QB-changes line with the same man on both sides, wrong suggestion folding (360x640, 390x664), the lineup comparison, ranked adds or trade search below the first screen, starters that don't add to the total, a Future weeks block on This week, an auto-sub that states its time twice, a QB-changes reason ("Out", "depth chart", "Sleeper lists", "Your players", an arrow), a missing or doubled better/worse line, one without Better/Worse, or one against his own QB change chip, a method sentence (pick hunt notes, keepers' surplus basis, play-caller research) outside How this works or not there once, a "lit green" note on Start/Sit, a Good stashes row with its number twice, off the name's line or without padding, a "Final" on a score the build didn't see final or an over game without its "As of" chip (`tests/smoke_timing.mjs`), and the team picker flow. (d: Page › Smoke test)


## Round 2, task 2 (29 Dec 2026): audit rows 6 and 7, Start/Sit in the asterisk rule

Chief of staff's decisions under the owner's 28 Dec line ("Is should be pulled from one source, should it not?"). Replaced lines, verbatim:

### .claude/rules/page.md

  - **A player in doubt shows his healthy number with the asterisk** (owner, 3 Dec 2026): his open row says what it means, "* 92% to play; 10.1 is his healthy number" (owner, 4 Dec), on This week, Waivers and Future lineups; `healthy_pts` ("7.4*"), his if-plays range (`range.plays`), chance in the opened line (`rangeOf`); same in Future lineups (`future.healthy_number`) and the waiver This week tile (`this_week_healthy`); the total reads "105.8 pts*" (`AST_SUM`). A covered starter shows "slot 11.0" and a chip naming his sub; the sub reads "Auto-sub for <starter>".

### .claude/rules/injuries.md

    - **Later weeks are priced once** (`ros.weekly`, the mean, for sums; `ros.p_back` is the chance), never priced twice, never zeroed while the chance is above 0. Future lineups shows and picks on `players[].weeks_shown` (`week_value.card_weeks`: median × chance, the number Start/Sit shows; next week `ctx.next_values` healthy, weeks after `Ctx.ros_live(basis="median")`); `future.week_lineup`, `coming.classify`. Future weeks counts a need only for a certain absence. This week only `model.hurt_pending` is "in doubt" ("In doubt: Watson (WR, 49% to play Week 13)"), never a need (`coming.P_BACK_AVAILABLE`). A hole suggestion names only certainties ("can't play").

  - **Later weeks are counted at what players deliver** (`scripts/delivery.py`, `waivers.delivered` after `absence_ros`): 0.919, 0.896, 0.875, 0.854, then 0.847 from five weeks out (QB/RB/WR/TE/K; DEF full; this week never). Never on an absence-priced card, never under `p_back`. Delivered: `ros.weekly`, `value`, `playoff_avg`; beside them `ros.weekly_if_plays`, `ros.delivery`, `value_if_plays`, `playoff_avg_if_plays`. Importance sims draw misses from the same table (`bid_value._hazard`, `waivers.sim_weeks`). The page shows if-plays per week. (d: Model › Later weeks are counted at what players deliver)
