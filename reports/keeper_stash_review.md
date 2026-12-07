# Keeper stashes: independent review (7 Dec 2026)

Branch `claude/keeper-stash` against `origin/main` (builder commits 699415f..55deb36; review fix 95f800a).

## Verdict: ready after fixes

The keeper-cost rule, the drop pricing and the multi-team wiring are right. Two bugs in the suggestion
were fixed here (findings 1 and 2). One larger issue stays open for the keeper model's owner: the
carryover projection is used outside the range it was fitted on (finding 3). The suggestion is now
guarded against it, but the fold's ranking and "N% worth it" still use that projection.

## Findings

1. **High, fixed (95f800a).** `scripts/waivers.py:1377` `price_stashes` suggested a carryover row
   resting on 1-3 games. The carryover is fitted only on players with 4+ games (`keepers_fit.pairs`).
   Live, it suggested "Stash Gipson" (2 games, 20.3 a game, projected 191 points, 74% worth it) on 9
   of the 12 boards. Now a carryover row needs `keepers.CARRY_MIN_GAMES` (4) games before it is
   suggested. A prospect-model row (`basis`) is exempt because that model is fitted on any number of
   games. The suggestion now goes to the first row that passes every gate, instead of the top row
   or nothing. On the saved board it moves to Drake Maye (10 games, 4th round, adds 13.9).
   Tests: `tests/test_keeper_stash.py::FewGames`.
2. **Medium, fixed (95f800a).** `scripts/suggestions.py:877` `waivers_stash` could sit beside a plan
   step that drops the same player, or that adds the stash himself. That gives two contradictory
   suggestions. The stash's drop is `drop_candidates[0]`, the cheapest drop, which is also the plan's
   usual drop. It isn't in today's live board (the plan drops McConkey, the stash drops Douglas), but
   it is likely. The stash suggestion is now dropped in that case. Test: `PlanClash`.
3. **High, open (keeper model).** `scripts/keepers.py:468` `project` applies β × points a game with
   no regard to games played. The games term (δ × games/17) is small, so 2 hot games give a full
   starter's projection. This affects every keeper view (the stash fold, the gamble list, keeper
   marks on waiver rows, drop keeper loss, trades), not just the stash. Evidence and the fix are under
   "Small samples" below.
4. **Low, open.** `scripts/waivers.py:1363` picks the drop as `drop_rows[0]` (cheapest without the
   stash). Rule 8 and DropCost's docstring say every drop is chosen with `DropCost.best_drop(drops,
   add)`. The result is usually the same: both are bench players with a lineup cost of about 0.
5. **Low, open.** `fa_weekly` (`waivers.py`, the `keeper_stash` call in `build`) comes only from
   `targets`. A stash outside that list is priced as adding 0 to the lineup, so `ros_cost` and
   `playoff_cost` overstate the cost slightly. This errs on the conservative side.
6. **Low, open.** `keepers.stash_odds` ignores pick collisions: two keepers on a round where I hold one
   pick. `best_pair`/`_assign` handle collisions; `keeper_losses` doesn't either, so the two are at
   least consistent. It matters most for 7th-round stashes when my other keeper is also a 7th.
7. **Low, open (one method per quantity).** `waivers.py:1182` `weekly_loss` and `loss` both
   normalise week keys with `int(w)` instead of `weekkeys`. `loss` already did this before the
   change. `last_waiver_run` rebuilds the run hour and days instead of reading them from `timing()`.
   Lineup and slots go through `lineup.py` (DropCost), and no status logic was added.
8. **Low, open.** `last_waiver_run` stores `offseason_adds` but never uses it. If a league allows
   adds in the off-season, the "last chance" framing and the deadline gate are wrong. They are right
   for this league (false).
9. **Info, checked.** The keeper-cost rule is correct throughout, because the stash reads
   `player_row`/`keep_status`:
   - undrafted players keep at round 7, others at their draft (or kept) round less one;
   - first-rounders have no round and are excluded;
   - K and DEF are excluded;
   - the two-seasons-in-a-row limit sets `keepable` to False;
   - a traded-away pick is `needs_pick`, which `stash_list` excludes;
   - a drafted free agent keeps his draft round.
10. **Info, checked: no double counting.** `adds` is the keeper value net of the drop's keeper value
    (the drop is removed from my rows in `stash_odds`). `ros_cost` (`DropCost.loss`) and
    `playoff_cost` (`weekly_loss` × `stakes.week_values`) are lineup points only. Keeper value
    enters only through `kl()` in the drop ranking.
11. **Info, checked.** The last run is the Week 17 run day at 07:00 PT before the last kickoff. Live,
    that is Mon 4 Jan 15:00 UTC. Every Week 17 player is claimable at that run, and later players
    can't be added.
    - The recent-drops rule uses `recent_drops` (`exclude`), and it is tested.
    - On other teams' boards the stash uses that team's `inp.roster_id`, `kc` and `dropped`. The
      wording is second person with no team names.
    - The shared caches are keyed by the picks held and `min_round`.

## Small samples: is a few-game keeper projection extreme?

Yes. I rebuilt the live situation point in time from the cached Sleeper stat lines: Weeks 1-13 of
season s, scored with the league settings. The rows are fantasy-relevant RB/WR/TE (the
`RELEVANT_PPG` cut), and the target is Weeks 1-14 points in s+1, for 2020-24 → 2021-25. I used
`keepers.project` with today's params. Rows under 4 games were never in the carryover fit, so for
them this is out of sample.

| Games by Week 13 | n | Projected | Actual | Bias | Predicted PAR | Realised PAR |
|---|---|---|---|---|---|---|
| 1-3 | 28 | 103.7 | 47.0 | +56.7 | 17.2 | 0.9 |
| 4-6 | 72 | 89.4 | 75.5 | +13.8 | | |
| 7+ | 869 | 106.0 | 105.5 | +0.4 | 15.3 (4+) | 16.1 (4+) |
| 1-3, projected 150+ | 3 | 221.9 | 56.2 | +165.7 | 87.6 | 0.0 (none beat replacement) |

PAR is points above replacement, the keeper unit.

Options tested on the 1-3-game rows:

- Shrinking points a game toward the relevant players' mean (about 12) helps nothing (bias +57 to +61),
  because that prior is too high for this group.
- Shrinking every row toward a lower prior biases the 7+ rows (−8 to −36), which the fit already
  handles.
- **Recommended fix:** points a game = season points / max(games, 4), applied in `keepers.project`.
  This pads to the fit's minimum with zero-point games and applies only below 4 games. On the 1-3-game
  rows the bias goes from +56.7 to +0.2, and the PAR error from 17.1 to 6.5 (predicted PAR 5.6 vs
  0.9 realised). Rows with 4+ games are unchanged.
- Padding with 4, 6 or 8 points a game instead of 0 is worse (PAR error 8.2, 9.4, 10.8).

Gipson would project about 89 points, well under the WR replacement level (143.9).

This changes the keeper model's values, so I didn't make it. It should go through `keepers_fit.py`'s
held-out check: held-out target seasons, the PAR unit, with prospect rows unaffected because they
have their own model. The sample is small (28 rows; 10, 5, 6, 4 and 3 by season), so it qualifies on
the sound-and-not-harmful path rather than the 2-SE path. Until then the suggestion gate (finding 1)
keeps it out of the advice. The fold still ranks such rows first; the builder's "few games: a shaky
projection" note stays.

## Gate results

- `python scripts/dev/gate.py --no-numpy` (with `__pycache__` cleared): 84 modules, 2,428 tests, OK
  (64 skipped).
- Page tests (`NODE_PATH=/opt/node22/lib/node_modules REQUIRE_BROWSER=1 python -m unittest tests.test_page`): 55 tests, OK (1 skipped), with the browser.
