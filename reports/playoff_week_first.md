# Playoff waivers: this week first (16 Dec 2026)

Owner, 16 Dec 2026: "The chiefs being the suggested add for bucs make no sense. They only have a better
game in the last week and I hope to not be there then. Waiver in the playoffs shouldn't be focused on the
future. This week is the most important. This win is the priority." Then: "That whole page. Mcckonkey as
a drop is also a horrible call."

## What was wrong

Bids and the skill rows' start-week gains already read the brackets' weights (`bid_value.week_weights`
on `stakes.bracket_week_shares`: 1.5 × (title × P(title game) + avoid_last × P(last-place game)) /
the largest goal weight, 0 for a bye, a place game or a season over). Two places did not:

1. **Rest of season as a per-week average** (`waivers.from_week`, inside `waivers.waivers`): it returned
   `Ctx.ros` (every playoff week at 1.5×, no bracket chance). The K/DEF switch (`kdef_block` pivot,
   `claim_plan` pivot step, Best adds' switch row, `kdef_advice_from_plan` after it), the rows' display
   rest of season and a QB drop's worth all read it. A toilet-bowl team (Week 15 a last-place-path game;
   Week 16 only if it loses; Week 17's last-place game only if it loses twice) weighed Week 17 like Week
   15, so the Chiefs (worse this week, better in Week 17) beat the Bucs: "Switch to Chiefs: 9.7 vs 8.9 a
   week rest of season", while the stream card said the Chiefs were 0.4 worse this week.
2. **Drop cost** (`waivers.DropCost`): only the weeks after this one, this week only when the pickup
   plays now; a drop candidate was anyone who starts in no week after this one. In a playoff week the
   later weeks weigh little, so a player who starts this week (McConkey) cost almost nothing and was
   listed as a drop.

## The rule (general, every board)

In a playoff week (`waivers.playoff_goal_weeks(p_po)`: `my_playoff_prob` gives the brackets' per-week
shares) the one weight table `wts = bid_value.week_weights(wk, shares)` now reaches every waiver value:

- `waivers.goal_avg(weekly, first, wts)`: points a weighted week from `first`, sum(weight × points) /
  sum(weight), a bye 0, a dead week left out, 0 when no week counts. `from_week` returns it in playoff
  weeks, so the K/DEF switch, the switch's plan step and Best adds row, spare K/DEF and the rows' rest
  of season read the weeks that count. The switch card says "a week in the games that count".
- `DropCost(..., playoff=True)`: this week is in every drop's cost at its full weight (a drop made before
  his game loses his game; a kicked-off player stays banked), the pickup wins this week back only when he
  plays this week (`now`); `starts()` includes this week, so this week's starter is no drop candidate and
  no stream's bench drop. `drop_candidates_by_cost(..., playoff=True)` spreads the cost over the weeks
  from this one (`cost_wk`, `cost_from`).
- Already on the weight before this change: bids and importance (`bid_value.importance`), each row's
  start-week gain and "/wk", plan_top (reads the rows), Go for it (a this-week starter), stakes
  (`stakes.week_values` reads `playoff_swing` per week, dead weeks from `week_goal`).
- Unchanged: keeper value (option, keeper loss), every regular-season week (`p_po` is a number there and
  both switches are off).

## Tests

`tests/test_playoff_week_first.py` (in the deploy gate): toilet-bowl DEF worse this week and better in
Week 17 → gain under `PIVOT_GAIN`, and the same with every weight 1 (the bug) clears it; a title-bracket
team alive later still counts later weeks; dead weeks count nothing; a this-week starter costs this
week at full weight, isn't listed, and a pickup who can't play this week doesn't win it back; regular
season unchanged.

Also: a playoff week's starter is this week's starter at any margin (`DropCost.playoff_starter`),
never a drop candidate and the last drop for any add (first in `DropCost.key`). And a K/DEF stream of
the very player the plan's switch claims gets no line ("No stream of Chiefs ... over Chiefs") on the
card or in the plan's skipped list: the switch starts him this week, one move, one line.

## Live check (16 Dec 2026, about 02:00 SAST; Week 15, roster 11 in toilet-bowl round 1)

Bracket shares for the owner: Week 15 0.5, Week 16 0.26, Week 17 0.14 (weights 0.75, 0.39, 0.21):
a later week counts about a third and a fifth of this one.

On today's data the Chiefs are **better this week** (11.2 vs the Bucs' 8.7), and every Week 15 build in the
ledger since 15 Dec 08:15 UTC had them ahead too (review: `playoff_week_first_review.md`), so the switch
stands after the change, now on the weeks that count.

| Waivers page | Before (base 97a0d54) | After |
|---|---|---|
| DEF card | "No stream of Chiefs at DEF: only -0.5 this week over Chiefs, the switch claimed above it"; "Switch to Chiefs: 9.6 vs 8.8 a week rest of season" | "Switch to Chiefs: 10.3 vs 9.2 a week in the games that count" |
| Plan | Claim Chiefs $1, drop Buccaneers: "Rest of season 9.6 a week vs 8.8 for Buccaneers (playoffs 9.6 vs 8.8)" | Claim Chiefs $1, drop Buccaneers: "In the games that count 10.3 a week vs 9.2 for Buccaneers" |
| Suggestion | "Starts now, +2.5 this week, +0.8 a week rest of season, likely winning bid $2." | "Starts now, +2.5 this week, +1.0 a week rest of season, likely winning bid $2." |
| Drop candidates | Daniels 0.0, **McConkey 0.0 (starter)**, Bryant 0.3 (from Week 16) | Daniels 0.0, Bryant 0.3, Douglas 0.4 (from Week 15); McConkey off the list |
| Best adds (skill) | none | none |
| Go for it | Wallace, Pacheco, Otton (none start for me) | unchanged |
| K card | Keep Bates | Keep Bates |

McConkey (WR, 11.4 this week) leads Etienne (11.3) by 0.1 for the last starting spot and is behind
him in Weeks 16-17, so the sums alone made him nearly free to drop. He is now this week's starter.

Left as is: the suggestion's "+1.0 a week rest of season" (suggestions.py wording; the number is now
the weighted one).
