# The add bar: is 0.5 points too little? (`waivers.MIN_GAIN`)

23 Dec 2026. Owner, 23 Dec: "I think 0.5 points for a waiver add is too little points. Investigate that number. I
believe it should be 1 point or more to suggest a waiver." Stage 7 priced one week and a $1 claim; this run counts
a whole season. Code: `scripts/dev/addbar/register.py`, `score.py`, `show.py`; registry:
`reports/registry/add_bar.jsonl` (registered in commit `e500513`, before any score); every number below:
`reports/registry/add_bar.json`. No live number or advice changes: the owner's 1.0 is wired **off**
(`waivers.MIN_GAIN_TUNED`, `tests/test_add_bar.py`, in the deploy gate).

## Verdict

- **On points, 0.5 stands. No bar beats it, and 1.0 is not a derived value.** Replayed over 48 team-seasons, a
  bar of 1.0 scored 3.2 ± 3.3 lineup points a season less than 0.5 (z −1.0; lower in each of the 4 seasons) and
  spent $9 less FAAB. Counting the unspent dollars at Stage 10's 0.39 points each it is level (+0.3 ± 3.5).
- **1.5 or more loses:** 1.5 is −11.7 ± 5.3 a season (z −2.2), 2.0 is −17.5 ± 5.2 (z −3.4). Not offered.
- **The level range is 0.25 to 1.0.** The best bar on points is 0.25 (+2.4 ± 2.9, z 0.8); the bar the other
  seasons chose (0.25 every time) does not beat 0.5 (z 0.8, 2026 −1.0).
- **What 1.0 buys is a shorter, somewhat better list, not points.** In the replay the rows shown fall by about
  half (8.8 → 4.7 a team-week), their hit rate rises from 58% to 62%, and the top row's from 64% to 66%. The
  price: about 3 points a season (0.24% of a season's skill-lineup points, inside the noise) and a row in 64% of
  weeks instead of 76%.
- **The owner's read is right about the rows, less so about the claim.** A listed row between 0.5 and 1.0 that
  is *not* the best row does not pay after its bid and its drop (−0.86 ± 0.84 points over four weeks; hit rate
  56%). But when the *best* row available is in that band (12% of team-weeks) it is still worth taking (+2.4 ±
  2.7 over four weeks), which is why a higher bar never gains in the season replay.
- **Live, the list is already short.** On the 12 boards of 16 Dec (a playoff week) 13 rows are shown and 2 are
  under 1.0. The replay lists every free agent who would start any week on flat numbers, so it overstates how
  many rows the page shows; the live cut would be nearer one row in six than one in two.

**Owner decision (one):** keep 0.5, or switch the add bar to 1.0 for a shorter list at about 3 points a season
(within noise; `waivers.MIN_GAIN_TUNED = True`). A third option, not built: keep the claim at 0.5 and list only
rows of 1.0+ beside the plan's own row. In the replay that costs nothing by construction (the plan's step is
unchanged) and removes the rows that don't pay.

## The table (per bar)

Season replay, the registered primary: 48 team-seasons (12 teams, 2023–26; 2026 to Week 15), points against 0.5.

| Bar | Rows a team-week | Weeks with a row | Hit rate of rows (4 weeks / weeks left) | Top row right (4 weeks) | Points a team-season v 0.5 | By season 2023, 24, 25, 26 | FAAB a season | Claims a season |
|---|---|---|---|---|---|---|---|---|
| 0.25 | 14.3 | 82% | 56% / 59% | 64% | +2.4 ± 2.9 (z 0.8) | +7.1, +0.3, +3.3, −1.0 | $116 | 10.8 |
| **0.5 (today)** | 8.8 | 76% | 58% / 62% | 64% | 0 | | $114 | 10.2 |
| 0.75 | 6.0 | 70% | 60% / 63% | 65% | −1.6 ± 3.2 (z −0.5) | −3.7, +3.3, −3.6, −2.2 | $111 | 9.4 |
| **1.0 (owner)** | 4.7 | 64% | 62% / 64% | 66% | −3.2 ± 3.3 (z −1.0) | −5.0, −2.4, −0.9, −4.6 | $105 | 8.5 |
| 1.5 | 2.7 | 52% | 67% / 68% | 67% | −11.7 ± 5.3 (z −2.2) | −3.6, −29.5, −4.5, −9.2 | $89 | 7.1 |
| 2.0 | 2.2 | 45% | 68% / 69% | 68% | −17.5 ± 5.2 (z −3.4) | −14.8, −30.9, −9.7, −14.7 | $79 | 6.1 |
| No waiver moves | 0 | | | | −107.7 ± 13.5 | | $0 | 0 |

- Rows, weeks with a row, points, FAAB and claims are the replay's. Hit rates and "top row right" are from the
  real-roster sample below (the share whose realised lineup gain, net of the drop, was above 0).
- A team scores about 1,341 skill-lineup points a season in the replay; waivers at any bar are worth about 108.
- Paired: 1.0 against 0.25, −5.6 ± 4.6 (z −1.2); 1.0 against 0.75, −1.7 ± 2.5; 1.5 against 1.0, −8.5 ± 4.4 (z −1.9).
- FAAB left over counted at 0.39 points a dollar: 0.25 +1.9 ± 3.0, 0.75 −0.2 ± 3.5, 1.0 +0.3 ± 3.5, 1.5 −2.0 ±
  5.5, 2.0 −3.9 ± 5.6. Even then no higher bar gains. A dollar left at the end buys nothing, so the plain
  column is the registered one.
- Bids doubled (a team that pays up, $219 a season at 0.5): 1.0 −6.1 ± 5.0 (z −1.2), 2.0 −13.2 ± 5.4 (z −2.4).
- **Interval for the bar:** 0.5, level from 0.25 to 1.0; the loss is clear from 1.5.

## Method
- **Numbers.** RB, WR, TE: this week's served Blend number, rolling origin (Stage 6's frames); realised = points
  scored. A later week, seen from the decision week, is flat: his number now (no row this week: his last number in
  the three weeks before, halved if his team played and he sat), 0 in his bye. The lineup is the six skill spots.
- **The bar's quantity** is the rule's own (`gain_wk`): weighted projected lineup points with him in the drop's
  place less without, over the weighted weeks from the first week he'd start, Weeks 15–17 at 1.5×.
- **The drop** is the rostered player whose loss costs the projected lineups least over the weeks left; what he
  then scored for the lineup is inside every realised number.
- **The bid** is the ladder with the 75th-percentile empty-spot rung: the mean tuned-ladder bid of the 25 Stage 10
  seats of the same class nearest in projected gain, at least $1, capped at FAAB left. Every add is a claim (no
  free adds), so FAAB is an upper bound; that leans toward a higher bar. A claim on a player a rival really
  claimed that week wins only above the price paid.
- **Season replay (primary).** Each team starts from its Week 1 roster and $250 and takes the plan's one skill
  step a week at the bar. The drop's lost future, the dollars later bids can't spend, the spot a marginal add
  takes from a better later one and a pickup that fades are all inside the season's points. SEs: bootstrap over
  team-seasons.
- **Real-roster sample (diagnostic).** 647 team-weeks with six spots filled, 25,145 candidate rows; each row's
  realised gain with the roster frozen and the lineup re-picked weekly, over 1, 2 and 4 weeks and the weeks left;
  cost = bid × 0.39 points. SEs: bootstrap over season-weeks.
- **Verdict rule (registered).** A new value needed the nested choice to beat 0.5 by over 2 SE, in 3 of 4
  seasons, not worse on 2026: none did. A bar within 1 SE of 0.5 that shows fewer rows at a higher hit rate goes
  to the owner as a reader's choice, wired off: 1.0 qualifies, just (z −0.97). A bar over 1 SE worse is not offered.

## What a row in each band did (real rosters, every candidate)

| Shown gain | Rows | Bid | Hit, 4 weeks | Gain over 4 weeks, before the bid | After the bid | Weeks left, after the bid |
|---|---|---|---|---|---|---|
| 0 to 0.25 | 12,445 | $2.3 | 48% | −2.1 ± 0.8 | −3.1 ± 0.9 | −11.6 ± 2.3 |
| 0.25 to 0.5 | 5,109 | $3.3 | 53% | −0.5 ± 0.8 | −1.8 ± 0.8 | −7.0 ± 2.0 |
| 0.5 to 0.75 | 3,084 | $3.8 | 56% | +0.8 ± 0.8 | −0.9 ± 0.8 | −2.2 ± 1.5 |
| 0.75 to 1.0 | 1,769 | $4.6 | 57% | +1.0 ± 1.0 | −0.7 ± 1.0 | −0.3 ± 2.4 |
| 1.0 to 1.5 | 1,495 | $6.3 | 58% | +1.6 ± 1.2 | −0.9 ± 1.1 | −0.3 ± 2.1 |
| 1.5 to 2.0 | 499 | $8.5 | 66% | +4.4 ± 1.3 | +0.7 ± 1.2 | +1.1 ± 2.3 |
| 2.0+ | 744 | $10.8 | 68% | +8.2 ± 1.8 | +3.6 ± 1.6 | +5.7 ± 2.9 |

- **Under 0.5 a row does not pay:** under 0.25 it loses even before its bid (the dropped player gives back more
  than the pickup adds), and from 0.25 to 0.5 it gains nothing. That is the support for having a bar at all, and
  for 0.5 over 0.25 as a list rule.
- **0.5 to 1.5 is one flat shelf:** hit rate 56–58%, about +1 point over four weeks before the bid, a little under 0
  after it. Nothing changes at 1.0. **The step is at 1.5** (hit rate 66%, positive after the bid).
- Rows from 0.5 to 1.0 are 64% of everything a 0.5 bar lists (4,853 of 7,591): hit rate 56%, −0.8 ± 0.9 after the
  bid. Rows at 1.0+: 62%, +0.6 ± 1.0.

### The plan's step is a different matter
The plan takes only the best row. By that row's shown gain:

| Best row's gain | Team-weeks | Bid | Claim won | Hit, 4 weeks | Over 4 weeks, after the bid | In my lineup 1 / 2 / 4 weeks on |
|---|---|---|---|---|---|---|
| Under 0.5 | 52 | $4.1 | 71% | 53% | +2.4 ± 2.5 | 42% / 35% / 25% |
| 0.5 to 1.0 | 80 | $7.3 | 78% | 58% | +2.4 ± 2.7 | 51% / 45% / 39% |
| 1.0+ | 456 | $11.4 | 84% | 66% | +2.8 ± 1.7 | 67% / 60% / 48% |

- In 80 of 647 team-weeks (12%) the best row sits between 0.5 and 1.0. A bar of 1.0 skips those; they returned
  +2.4 ± 2.7 after the bid. Noisy, but it is the whole reason 1.0 trails in the replay.
- Per team-week on real rosters, the plan step after the bid, against 0.5 (four weeks): 0.25 +0.15 ± 0.14, 0.75
  −0.00 ± 0.18, 1.0 −0.21 ± 0.35, 1.5 −0.49 ± 0.55, 2.0 −0.48 ± 0.63. Over the weeks left with the roster frozen
  the sign turns (1.0 +0.20 ± 0.42, 2.0 +0.59 ± 0.94): a frozen roster carries every drop's loss to Week 17, which a
  manager who keeps moving does not; the replay is the reading that lets him move.
- A dollar at 0, 0.2, 0.39 and 0.6 points: 1.0 reads −0.49 ± 0.37, −0.34 ± 0.37, −0.21 ± 0.36, −0.06 ± 0.34. No
  price of FAAB in the measured range makes 1.0 gain.

## How long a pickup stays useful
- **Replay.** The plan's player is still in my best lineup four weeks on 39% of the time from a 0.5–1.0 gain, 48%
  from 1.0+ and 54% from 2.0+. One week on: 51%, 67%, 71%.
- **This league's real claims** (Stage 10's won skill claims, by the replayed projected gain): of 115 at 2.0+,
  53% were still on the roster a week later, 38% after two and 26% after four; started in those weeks 33%, 23%,
  12%. Only 16 real claims fall between 0.5 and 1.0, too few to read. Pickups are short-lived at every size,
  which is why the four-week column, not the rest of season, is the honest horizon for a row.

## By row type and position (diagnostic, real rosters, four weeks after the bid, against 0.5)

| | Rows a team-week at 0.5 → 1.0 | Hit rate at 0.5 → 1.0 | Bar 1.0 | Bar 1.5 | Bar 2.0 |
|---|---|---|---|---|---|
| Starts this week | 3.2 → 2.1 | 62% → 64% | +0.18 ± 0.27 | +0.20 ± 0.44 | +0.51 ± 0.55 |
| Starts only in a later week | 8.6 → 2.2 | 57% → 60% | −0.64 ± 0.41 | −0.81 ± 0.46 | −0.93 ± 0.52 |
| RB | 2.3 → 1.1 | 61% → 66% | +0.09 ± 0.23 | −0.12 ± 0.43 | −0.24 ± 0.49 |
| WR | 3.7 → 1.4 | 55% → 61% | −0.51 ± 0.36 | −0.38 ± 0.49 | −0.70 ± 0.58 |
| TE | 5.7 → 1.8 | 59% → 61% | −0.42 ± 0.37 | −0.25 ± 0.52 | −0.21 ± 0.61 |

- **This-week starters:** a higher bar is level over four weeks and reads better on the frozen rest of season
  (2.0: +2.5 ± 0.8, 4 of 4 seasons). The cause is the bid, not the player: a this-week starter between 0.5 and
  1.5 gains 3.4 to 4.6 points over four weeks and is bid $9 to $12, which is 3.5 to 4.5 points. He pays clearly
  from 2.0 (+3.3 ± 1.9 after the bid). Follow-up below.
- **Later-week starters** (a bye or an edge that opens later): cheap ($3–4), three quarters of the list, and a
  higher bar loses them (1.0: −0.64 ± 0.41, z −1.6). Most of the rows a 1.0 bar removes are these.
- **By position** nothing reaches 2 SE over four weeks. RB on the frozen rest of season: 1.0 +0.76 ± 0.33 (z
  2.3), but the nested pick is level (z 0.9, 2026 −1.4). No position gets its own bar.

## What this can't see
- QB (the owner's 2-point bar), K and DEF (their own 1.5 bar) are outside it.
- Later weeks are flat numbers, not the served rest of season; that inflates the count of later-week rows.
- Bids are looked up from Stage 10's seats, not computed per row, and no add is free; both lean to a higher bar.
- The keeper option is not priced. At 0.5 the replay dropped 28 players who were kept the next season (24 at
  1.0); live, a possible keeper is never a drop, so that cost is a dearer drop instead. Small, and it leans to a
  higher bar.
- Rivals' rosters are the real ones and do not react to my claims. One league, four seasons, 48 team-seasons.
- Added after the first tables (diagnostic, not registered): the 0.5–1.0 / 1.0+ pooled bands, the best-row
  table and the paired bars. The $1 floor on a looked-up bid was not in the registered text.

## The switch
`waivers.MIN_GAIN_TUNED = False`, `MIN_GAIN_ALT = 1.0`, read through `waivers.add_bar()` by the two tests that make
a row and a claim (`plays_for_me`, `worth_adding`). `MIN_GAIN`'s other readers (a starter's weeks in `DropCost`,
second looks, the old bid helper) keep 0.5. Off, every board is unchanged. `tests/test_add_bar.py` (in
`OFFLINE_TESTS`): off by default, a 0.7 row is a row and a claim off and neither on, a skipped bid is no claim.

## Follow-ups (to register)
- **List bar apart from claim bar** (S–M): list rows at 1.0+ beside the plan's own row; claim bar stays 0.5.
- **The bid on a small this-week starter** (M): between 0.5 and 1.5 the ladder's price uses up the gain. Test a
  worth cap that scales with the shown gain, on Stage 10's seats.
- Re-run with the served rest-of-season numbers once the wide ledger holds a season of free-agent rows.

## Reproduce
`python scripts/dev/addbar/register.py`, then `python scripts/dev/addbar/score.py --cache <.cache> --pad
<scratchpad> --out <scratch> --record` (needs Stage 6's `cuts_*.npz` and Stage 10's `seats.json`; 12 seconds),
`python scripts/dev/addbar/show.py <scratch>/add_bar.json` for the tables.
