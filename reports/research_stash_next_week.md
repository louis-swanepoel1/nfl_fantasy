# The stash-for-next-week bar, measured

22 Dec 2026 (owner's rule dated 23 Dec SAST). Job 1 of `reports/research_stakes_edges.md` §3a. Research only: no
live number or advice changes. Code: `scripts/dev/stash_bar/stash_bar.py`, `stash_score.py`; registry:
`reports/registry/stash_next_week.jsonl` (registered in commit `bdb54db`, before any score).

> Owner: "If there is a stand-out stash (get a player for next week), that should be shown. The trigger is not
> only for a losing week. It's more about who starts. If no player on waivers would start this week for me, but
> would next week, they can be a stash suggestion on waivers." On the bar: "Let Fable derive it".

## Verdict

| Question | Lead 1 (next week) | Lead 2 (the week after) |
|---|---|---|
| **Floor** (registered primary): the gain at which a stash stops losing to no move | **0.5** (crossing 0.08, 95% −0.65 to 0.68) | **0.5** (crossing 0.10, 95% −0.50 to 0.79) |
| **Stand-out**: the gain from which claiming a week early beat waiting, and the shown row paid | **3.0** (registered line v waiting: 2.46, 68% 1.37 to 3.31, 95% −0.56 to 4.15; the best row's bins pay from 3) | **6.0** (bins only: 3 to 6 is noise, n 21, hit 36%) |
| Hit rate of the shown row at that bar | 82% (n 73) | 89% (n 42) |
| Team-weeks with such a row | 11.3% | 6.9% |

**The rule, in one sentence.** Show a stash when a free agent who doesn't start for me this week starts for me
next week by 3.0+ points in that week, or in two weeks by 6.0+ (in practice: he fills a bye), the best one per
uncovered spot and at most 3; under those bars he is an ordinary row on rule 8's 0.5, never a "stash" card.

- The floor is rule 8's own number: a stash needs no higher bar than an add that starts now. But 0.5 is not
  "stand-out": between 0.5 and 3 the row the page would show won 31% of the time and added +0.12 ± 0.53 points.
- 17.6% of team-weeks would get a stand-out row at either lead; 23% of the team-weeks where no free agent
  starts for me this week (the owner's case). About 1.5 rows when there is one, with one row per spot.
- **By reason:** 90% of stand-out rows are bye cover. "Beats a healthy starter next week" has no bar we can
  derive and almost never reaches 3 points (14 of 1,062 rows). A certain absence can't be told apart in the replay.
- **The 3.0 and 6.0 are read off bins of the best candidate (not registered, not nested).** They sit inside the
  registered line's interval and hold in each season (below). They go to the owner as the derived value.

## Method (as registered)
- **Sample.** This league's team-weeks, 2023–26, Stage 7's replay (`scripts/dev/stage7/bars_score.py`): each team's
  roster from the week before's matchup, a free agent on no roster then, the lineup RB, WR, WR, TE, FLEX, FLEX on
  our numbers. 648 team-weeks at lead 1 and 612 at lead 2 (2026: 108 each, decision Weeks 2–10).
- **The number known at t.** The rolling-origin later-weeks history (`scripts/dev/bakeoff/review.py later_score`):
  at each origin week, our shipped recipe on the facts before that week's games, for next week's game (lead 1)
  and (next + neutral) / 2 (lead 2). A bye in the target week is known and leaves the player out.
- **A stash candidate:** a free RB, WR or TE who doesn't raise my lineup this week and raises my projected lineup
  in the target week by g > 0. 5,248 at lead 1 (365 team-weeks have one), 4,257 at lead 2 (321).
- **Realised, net of costs.** Every week from t to the target, both rosters' lineups re-picked on that week's own
  numbers and scored: net = Σ [with him, without my lowest bench player] − [as I was] − a $1 claim (0.39 points).
  Not started or not playing adds 0; the dropped player's lost lineup points are charged (0.80 ± 0.37 at lead
  1, 1.03 ± 0.54 at lead 2).
- **The bar** = where the line net = a + b·g crosses 0, rounded up to 0.5, bootstrap over season-weeks; held
  out by leaving each season out; 2026 confirms.

## The floor: 0.5 at both leads (registered primary)

| Projected gain | Lead 1: net, every candidate | Hit | Lead 2: net, every candidate | Hit |
|---|---|---|---|---|
| 0 to 0.5 | +0.20 ± 0.30 (n 1,178) | 45% | +0.25 ± 0.37 (n 1,022) | 45% |
| 0.5 to 1 | +0.89 ± 0.47 (n 746) | 50% | +1.10 ± 0.34 (n 684) | 47% |
| 1 to 1.5 | +1.23 ± 0.41 (n 557) | 60% | +0.75 ± 0.60 (n 424) | 54% |
| 1.5 to 2 | +1.92 ± 0.50 (n 424) | 68% | +1.24 ± 0.48 (n 351) | 66% |
| 2 to 3 | +1.77 ± 0.50 (n 682) | 68% | +2.42 ± 0.81 (n 505) | 70% |
| 3 to 4 | +3.67 ± 0.46 (n 499) | 81% | +3.78 ± 0.94 (n 394) | 80% |
| 4 to 6 | +5.34 ± 0.58 (n 681) | 87% | +5.06 ± 0.92 (n 489) | 80% |
| 6+ | +7.35 ± 0.49 (n 481) | 91% | +7.82 ± 0.80 (n 388) | 89% |
| Line | a −0.08 ± 0.36, b 1.05 ± 0.07 | | a −0.11 ± 0.35, b 1.09 ± 0.12 | |
| Crossing (68%; 95%) | 0.08 (−0.27 to 0.39; −0.65 to 0.68) | | 0.10 (−0.20 to 0.44; −0.50 to 0.79) | |

Hit = the target week's lineup with him outscored the one without (not started = no hit).

- **Held out.** Every season's bar from the other three is 0.5. Stashing the best candidate at 0.5 against never
  stashing, points a team-week: lead 1 +0.86 ± 0.21 (2023 +1.24, 2024 +1.43, 2025 +0.40, 2026 +0.07 ± 0.38);
  lead 2 +0.98 ± 0.29 (+1.85, +1.54, +0.31, −0.18 ± 0.43). **2026 confirms by the registered test** (not below
  −1 SE) but is level, and its own crossing is higher (2.1 and 3.1; nine decision weeks).
- **A projected point is a realised point** (b ≈ 1.05) and nothing is lost to the wait: 94% of lead-1 candidates
  played the target week, 91% at lead 2.
- **Costs** (crossing, lead 1 / lead 2): no cost −0.52 / −1.12; the drop only −0.30 / −0.25; a $5 claim 1.56
  (95% 0.95 to 2.17) / 1.54 (0.87 to 2.51), so a bid over a few dollars moves the floor to 2.0; a taken candidate
  counted as a lost claim −0.20 / −0.13. Rows whose drop could be priced (56% and 77%): 0.46 and 0.49, still 0.5.
- **Position** (lead 1 crossing): RB 0.07, TE −0.41, WR 1.03 (95% 0.13 to 2.09); lead 2: RB −0.71, WR 0.41, TE
  0.18. WR asks more at lead 1, as in Stage 7; no position differs from another by 2 SE.

**Why this isn't the stand-out bar.** The sample is dominated by one situation: my only TE (or third WR) is on
bye, and every free player at the position "starts for me" by his whole projection. 365 team-weeks hold the
5,248 candidates, about 14 each. The curve says any of them beats an empty spot; it doesn't say which rows are
worth a card.

## Stand-out: the row the page would show (best candidate a team-week; not registered)

| Projected gain | Lead 1 net | Hit | Started | Taken in the week | Stash − wait (lead 1) | Lead 2 net | Hit |
|---|---|---|---|---|---|---|---|
| 0 to 0.5 | −0.40 ± 0.73 (n 115) | 27% | 47% | 25% | −0.46 ± 0.52 | −0.09 ± 0.78 (n 96) | 26% |
| 0.5 to 1.5 | −0.05 ± 0.63 (n 123) | 30% | 46% | 32% | −1.01 ± 0.45 | +1.14 ± 0.90 (n 114) | 24% |
| 1.5 to 3 | +0.49 ± 1.12 (n 54) | 31% | 54% | 48% | −0.29 ± 0.99 | +2.14 ± 2.71 (n 48) | 33% |
| 3 to 6 | +3.62 ± 1.82 (n 25) | 68% | 84% | 32% | +1.44 ± 1.15 | +2.44 ± 2.56 (n 21) | 36% |
| 6+ | +9.32 ± 1.41 (n 48) | 90% | 96% | 35% | +4.09 ± 1.68 | +7.56 ± 1.38 (n 42) | 89% |
| **0.5 to 3** | **+0.12 ± 0.53 (n 177)** | 31% | 49% | 37% | **−0.79 ± 0.41** | +1.44 ± 1.02 (n 162) | 27% |
| **3+** | **+7.37 ± 1.27 (n 73)** | 82% | 92% | 34% | **+3.18 ± 1.16** | +5.86 ± 1.29 (n 63) | 71% |

- **Under 3 points the stash doesn't hold for a week.** Half of those rows weren't in my lineup when the week
  came (our own number moved), so the claim and the dropped player were spent for nothing. From 3 he started
  84–96% of the time.
- **Waiting is the real alternative** (registered, lead 1): claim him next week if he is still free and still
  starts for me by 0.5. Over every candidate the stash is level with waiting (−0.02 ± 0.16); the line crosses
  at 2.46 (68% 1.37 to 3.31). Only 6+ clearly beats waiting on every candidate (+1.19 ± 0.29); the best row
  does from 3 (+3.18 ± 1.16), because **a third of the best rows are gone within the week** (34% on another
  roster by that week's games, 47% by the next), against 7% of all candidates. If a rival's claim always beats
  mine next week, the line crosses at 1.80 (95% 0.32 to 2.93).
- **By season, lead 1.** Best row at 3+: +9.2, +8.9, +5.3, +4.0 ± 2.5 (2026, n 12, hit 92%). At 0.5 to 3: −0.2,
  +1.7, −0.4, −1.4 ± 1.5 (2026). Lead 2 at 3+: +8.9, +4.6, +6.4, +0.5 ± 2.2 (2026); at 6+ in 2026 +2.8 ± 1.2.
- **Lead 2.** Between 3 and 6 the row hit 36% (n 21); at 6+ 89%. Two weeks out only a whole spot to fill pays;
  the next build can raise a smaller one to a lead-1 stash.

## By reason (registered diagnostic)
- **Bye cover** (one of my starters has no game that week; 89% of candidates): crossing −0.18 (95% −1.17 to
  0.58) at lead 1, 0.15 (−0.57 to 0.96) at lead 2: floor 0.5. 90% of best rows at 3+ are this.
- **Beats a healthy starter** (no bye; 602 and 460 candidates): the line has no reliable slope (up in 83% of
  draws at lead 1, 78% at lead 2), so by the registered rule the bins decide: lead 1 **1.5** (under it −0.61 ± 0.51, −0.61 ± 0.84,
  −0.75 ± 0.60; hit 22–24%, started 39–53%; above it +1.0 ± 1.2 and +1.1 ± 2.2 on 61 rows), lead 2 **not
  derivable**. Both leads pooled: under 1.5 −0.10 ± 0.42 (n 930), from 1.5 +2.09 ± 2.00 (n 132). A matchup or
  role edge under 3 points a week ahead is mostly gone by the week: not a stash.
- **Certain absence:** not separable (the replay has no statuses). A starter ruled out for the target week is a
  hole like a bye, so the bye bars are the best stand-in.
- **A free agent on bye this week** (known a week late, 607 rows): crossing 0.80 (95% −0.09 to 1.67), bins pay
  from 1.5 (+2.0 ± 0.9). Same shape; no separate bar.

## Volume and hit rate

| Bar (lead 1) | Team-weeks with a row | Candidates a team-week | Best row's hit rate | Every candidate's hit rate |
|---|---|---|---|---|
| 0.5 | 38.6% | 6.3 | 46% | 71% |
| 1.5 | 19.6% | 4.3 | 61% | 79% |
| 3.0 | 11.3% | 2.6 | 82% | 87% |
| 6.0 | 7.4% | 0.7 | 90% | 91% |

- **Uncapped, the page floods:** a team-week with a 3+ candidate has about 23 of them (every free TE for one
  bye). One row per uncovered spot gives 1.5 rows on average; the cap of 3 rarely binds.
- **At the recommended bars** (3.0 next week, 6.0 the week after): a row in 17.6% of team-weeks, about one team
  in six a week, two a week across the league. At 0.5: half of all team-weeks (50.3%).
- **The owner's case.** No free agent starts for me this week in 168 of 648 team-weeks (26%); 23% of those have
  a stand-out row (lead 1 at 3+: 14.9%, +8.0 ± 2.2, hit 76%). With a this-week add also there: 10.0%, +7.1 ±
  1.5, hit 85%. The trigger is who starts, either way.

## Caveats
- **3.0 and 6.0 are post hoc** (bins of the best candidate), chosen after the registered floor came out at 0.5
  on a sample that is mostly many fillers of one hole. The registered numbers beside them: the wait line 2.46,
  the best-row line 0.92 (95% 0.15 to 1.58) at lead 1 and 0.12 (−2.03 to 1.29) at lead 2.
- **One league, four seasons, 2026 thin** (the later-weeks history ends at decision Week 10) and weaker than
  the others on every view.
- **The gain here is on a six-spot skill lineup and next week's median**; the live row's `start_week_gain` is
  on priced weekly values with QB, K and DEF in the lineup. Same scale, not the same number.
- **Rosters are a week old and frozen** over the hold; bids are not replayed (a contested claim is read both
  ways); "taken" is a roster by game day, not a claim's time.
- **The drop is cheap by construction** (my lowest bench player with a number); 44% of lead-1 rows had no such
  player and were charged nothing. On rows with a priced drop the floor is still 0.5.
- **Who is left out:** QB, K and DEF (job 4); a free agent with no game this week except as the diagnostic; a
  candidate who played this week but not in the next five (131 and 450 rows read his level instead); my own
  returning players read their number a week late.
- **No statuses:** a candidate's own injury between the claim and the week is in the realised points (he adds 0),
  but nothing here can condition on it.

## What a build would take from this
- Stash test beside `plays_for_me`: `starts` false this week, true in week + 1 with `start_week_gain` ≥ 3.0, or
  in week + 2 with ≥ 6.0; the best per uncovered spot; at most 3.
- Under the bar he stays what he is today (a Best adds row if his average clears 0.5), no stash mark.
- The reason is almost always the hole ("Olave's bye"); "over Dobbins" rows will be rare at 3 points.
- A bid above about $5 needs more gain (floor 2.0 at $5); at the stand-out bar that never binds.
- Re-score at season end with 2026's Weeks 11–17 and the wide ledger's boards.
