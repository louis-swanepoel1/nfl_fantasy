# Future weeks on This week's basis, and the rename (14 Dec 2026)

Owner, 14 Dec 2026. Asked whether Start/Sit's next-week number (our median × chance of playing, as This week) and
Future lineups' next-week number (the mean if he plays) should share a basis, he chose: "This week's basis. Sounds
like we should update future weeks. I want coming weeks name changed to future weeks".

**This changes the numbers shown and the lineups picked for coming weeks. It does not change the model.**

## What changed

### One per-week number (`scripts/week_value.py`)
Every number a view shows or ranks on for one player in one coming week is now

    number = the median if he plays × his chance of playing that week

made in one place (CLAUDE.md "One method per quantity"):

- `week_value.chance(p_back_w, p_play, status)`: the absence rule's chance he is back by that week (`ros.p_back`,
  `waivers.priced_ros`) when he is listed and the rule priced him; else our model's chance (next week:
  `ctx.next_values` p_play; weeks after next: 1, as the card's healthy weeks). A reserve list, a suspension or not
  being with the team: 0.
- `week_value.number(healthy, pp)`: the median rounded to 0.1, × the chance; 0 under `coming.SURE_OUT` ("ruled out").
- `week_value.card_weeks(ctx, pid, sp, wk, ros, status)`: `{week: {"v", "h", "pp"}}` for every week after this one.
  `model.build_board` writes it on each card as `players[].weeks_shown`.

Who reads it:
- **Start/Sit** (`start_sit._next_fields`) works out its next-week `v`, `h` and `pp` with `chance` and `number`.
  Before, it had its own copy of the formula.
- **Future lineups** (`future.week_projection`, `week_lineup`) shows and picks on `weeks_shown[w].v`. A player in
  doubt shows `weeks_shown[w].h` with the asterisk and his chance. Bye, IR, a reserve list and the reasons are
  unchanged. With no shown week, Future falls back to the card's own week, as before.
- **Future weeks' have/need** (`coming.coming_block`) uses no values of its own. It reads `future.week_lineup`, so
  its starters follow.

### Where the medians come from
- **Next week:** `ctx.next_values[pid].healthy`, the number Start/Sit reads. It is the same number exactly,
  including for a QB with no rest-of-season card.
  - One exception, applied the same way in both views (`week_value.next_healthy`): a starting QB who is ruled out
    now. His next-week row is a backup's (about 1 point; `model._qb_backup_row`), so his median if he plays is his
    starter level instead, `qb_ros`'s healthy anchor (`model.qb_out_starter`), on the median.
  - Before this change, Start/Sit showed the backup row × his chance (0.5 for the test QB in
    `test_cards_absence`), while Future showed 6.9.
- **RB/WR/TE weeks after next:** `Ctx.ros_live(basis="median")` → `skill_ros_live` runs the same rule on the
  median: (next week's median + the neutral game's median) / 2. That rule was tested on the median
  (`reports/research_later_weeks.md`: "The level is the median (MAE)"), so this is not a new conversion.
  - The neutral game's median was already computed in `matrix.live` (`own_models.predict(neutral_row)`) but was
    thrown away. It is now kept beside the mean as `neutral_med`.
  - The blend keeps its neutral median too (`blend_live`: `kept["neutral"][sid]["median"]`, written by `merged` as
    `neutral_med`).
  - A fast build that reads a blend copy saved before this change has no neutral median. Those weeks then hold next
    week's median (`later_weeks.later_value` with no neutral). This lasts until the next full build. Own_model's
    median is never mixed in beside the blend's mean.
- **QB weeks after next:** `qb_ros(basis="median")` scales from the median anchor by the component model's ratio,
  clipped 0.75–1.30. That rule was tested on own_model's projection, graded on MAE (`scripts/research_qbros.py`).
  An absent starter's healthy anchor (the component model's projection) is unchanged: it has no median of its own.
- **K/DEF:** next week is the matrix's `healthy`, the number Start/Sit shows. Weeks after next are the K/DEF
  model's weeks × k "as they are" (`kdef_ros_live`, k on the mean).
  - There is no tested median conversion for those weeks, so none is invented. A DEF's next week is therefore on
    `healthy` and its later weeks on the mean-scaled model. K has no separate median.
- **A fill-in re-priced because a teammate returns** (absence rule `teammate_return`, no `p_back`): each week gets
  the rule's own factor (priced ÷ unpriced, on the mean, as `returns_adjust` applies it), carried onto the median.
  Next week is exactly Start/Sit's number, which doesn't apply that rule.

### What stays on the mean (CLAUDE.md "Median, not mean")
- `ros.weekly` and everything built on it are untouched: rest-of-season values, waivers, bids, trades and league odds.
- Each Future week's **total** sums each starter's mean week (`lineup[].mean`, the card's week, as before). The
  rows show `proj`, the shown number. A starter with no card week (a QB with no rest of season) adds his shown
  number to the total instead of 0.

### One Start/Sit change to keep the two in step
While a player's game this week is under way, Start/Sit's `nx` (his next-week fields) now reads his listing, as
his card does. Before, it was left blank, so next week ignored the absence rule's chance for a player ruled out
mid-game.

## Size of the change

**Fixture** (`tests.test_start_sit.build`; each mean is the median + 0.6): 125 Future rows. Median |Δ| is 0.6 and
the largest is 3.4 (the Questionable WR: 11.6 if he plays → 8.2 = 11.0 × 0.75). The Out WR matches Start/Sit at
5.1 = 11.0 × 0.46.

**Saved data, Week 15 of 2026** (`.cache/next_values_2026_14.json`, own_model's next-week values before the blend;
the owner's roster from `.cache/boards/11.json`). Old means Future's next week (the mean, priced only for an
absence); new means median × chance.

| Group | n | Median \|Δ\| | Mean \|Δ\| | Max \|Δ\| | Mean signed Δ |
|---|---|---|---|---|---|
| My roster | 13 | 1.4 | 1.46 | 3.3 | −1.46 |
| Every player with a number of 5+ and a chance above 0.05 | 250 | 1.2 | 1.37 | 7.7 | −1.37 |
| The same players, median only (no chance) | 250 | 1.1 | 1.05 | 4.0 | −1.04 |

The largest changes on my roster:
- Pickens: 15.2 → 11.9 (a wide median–mean gap).
- Douglas: 9.9 → 6.8 (Questionable, 72%).
- Warren: 12.6 → 10.8.
- Brown: 16.8 → 15.2.
- Daniels: 16.7 → 15.2 (95.5% to play).

Shown numbers fall by about 1.4 points a player. Totals don't move, because they keep the mean.

Weeks after next were not measured on saved data: no saved build holds the neutral-game median, which this change
starts recording. They follow the same median-vs-mean gap (about 1 point) without next week's chance.

## Rename: Coming weeks → Future weeks
- **Page (`index.html`):** the More item, the view's headings, the fallback card on This week, the How this works
  notes and the failing-section name now say "Future weeks". The Future lineups note explains the basis.
- **Builder warning:** "Future weeks unavailable".
- **Hashes:** `#/future-weeks` opens the view (`HASH_ALIAS`), and `#/coming`, which older links use, still opens it
  too.
- **Unchanged internals:** `board.coming`, `coming.py` and the `coming` view id.
- **CLAUDE.md:** updated. The superseded lines are archived verbatim in `reports/rules_detail.md`.

## Tests
- `tests.test_start_sit.SameBasisAsFuture`: on the fixture, Start/Sit's next-week `v` equals Future's `proj` for
  every player, and the healthy numbers match. This includes a Questionable player (pp 0.75, the model's) and an
  Out player (pp 0.46, the absence rule's).
  - Each week's total is the sum of the mean, the mean is the card's if-plays week, and the total differs from the
    sum of the shown numbers.
  - Deliberate break: with no shared number (`card_weeks` empty), the check fails.
- `tests.test_start_sit.WeekValue`: tests `chance` and `number`.
- `tests.test_later_weeks.NextWeekWithoutOurModel.test_median_basis`: the median basis, its fallback with no
  neutral median, and the mean's weeks unchanged.
- `tests.test_future`: the built-board check now holds `mean` to the card's week and `proj` to `weeks_shown`.
- Smoke (`tests/smoke.mjs`): fails when:
  - the More item doesn't read "Future weeks";
  - any text on the page says "Coming weeks";
  - `#/future-weeks` or `#/coming` doesn't open the view.
  - `tests.test_page.Page.test_future_weeks_name_breaks` checks three deliberate breaks of these: the old name in
    More, the old name in a note, and no alias.
