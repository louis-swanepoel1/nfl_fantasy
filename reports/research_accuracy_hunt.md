# Accuracy hunt: where the miss is, and how often we pick the right player (19 Dec 2026)

Owner, 19 Dec 2026: "Use fable to see where our model can improve. Why are you hammering on being correct around
50% of the time? We want to be correct as frequently as possible."

Code: `scripts/research_accuracy_hunt.py` (`frame | where | usage | pairs | ceiling | bands | register | score`),
`scripts/pairwise.py` (the hit-rate measure, standard library, `tests/test_pairwise.py`). Registry:
`reports/registry/research_accuracy_hunt.jsonl` (registered and committed before scoring, a22194f and the commit
after it). Nothing is wired, no switch changed, no model, page or data file touched.

Two measures, and the share of players above our number is neither of them:
- **Miss (MAE):** the average distance between our number and the points scored. Lower is better.
- **Pairwise hit rate:** two players, same week; how often the one we number higher scores more. 50% is a coin.

## Headline (rolling origin 2021-26, today's served numbers, rows with a Sleeper line)

| Position | Rows | Miss: ours | Sleeper | Our edge (z) | 2026 edge (z) | Close calls (within 3 points): ours / Sleeper | 2026 close calls | All rosterable pairs: ours / Sleeper | 2026 all pairs |
|---|---|---|---|---|---|---|---|---|---|
| QB | 2,651 | 8.29 | 8.37 | +0.9% (1.1) | +1.2% (0.8) | 54.5% / 54.4% | 55.2% / 56.7% | 60.8% / 60.4% | 61.6% / 61.7% |
| RB | 7,108 | 4.75 | 4.82 | +1.7% (3.3) | +4.5% (2.9) | **56.3% / 57.2%** (z -1.6) | 56.2% / 55.3% | 67.3% / 67.6% | 67.1% / 66.7% |
| WR | 11,573 | 4.77 | 5.04 | +5.8% (12.9) | +5.2% (4.4) | 55.6% / 54.9% (z +1.9) | 56.0% / 54.2% | 64.6% / 64.1% (z +3.1) | 64.8% / 63.0% (z +3.4) |
| TE | 5,236 | 3.78 | 3.99 | +5.4% (7.4) | +7.9% (4.1) | 56.4% / 56.1% | 57.3% / 53.5% (z +2.5) | 61.4% / 61.3% | 63.0% / 60.0% (z +3.2) |
| K | 2,559 | 3.67 | 3.73 | +1.5% (3.2) | +0.8% (0.8) | 54.2% / 52.5% (z +2.2) | 52.7% / 52.1% | 54.2% / 52.5% | 53.0% / 52.3% |
| DEF | 2,716 | 4.93 | 5.06 | +2.6% (4.4) | +3.4% (1.8) | 55.8% / 55.8% | 53.9% / 54.0% | 58.0% / 58.0% | 56.9% / 57.0% |
| FLEX (RB, WR, TE, both 6+) | | | | | | 55.5% / 55.3% | 56.2% / 54.1% (z +2.7) | 63.4% / 63.2% | 64.9% / 63.5% (z +3.4) |

- We miss by less than Sleeper's line at every position, and in 2026 at every position.
- On picking, we are level with or ahead of Sleeper everywhere except **RB close calls** (56.3% v 57.2% over six
  seasons; ahead in 2026). Where the two lines order a pair differently, ours is right 52.2% at WR (z 3.1; 55.3% in
  2026), 50.9% across FLEX (54.4% in 2026, z 3.3), 49.2% at RB.
- Starters only (top 12 QB, 24 RB, 36 WR, 12 TE by our number): QB 57.4% v 56.1%, RB 59.5% v 59.6%, WR 59.2% v
  59.2%, TE 60.1% v 59.1%; 2026: 60.6 / 59.1, 64.6 / 64.4, 61.3 / 60.4, 61.3 / 57.5.

**What a gap between two of our numbers is worth** (how often the higher one scores more):

| Pool | 0-1 apart | 1-2 | 2-3 | 3-5 | 5-8 | 8+ | All |
|---|---|---|---|---|---|---|---|
| QB | 52.3% | 55.3% | 56.9% | 60.1% | 66.3% | 72.9% | 61.0% |
| RB | 52.4% | 56.4% | 60.9% | 65.9% | 73.1% | 83.0% | 67.4% |
| WR | 51.5% | 56.2% | 60.1% | 65.0% | 72.4% | 81.1% | 64.6% |
| TE | 51.9% | 57.6% | 61.6% | 67.1% | 74.4% | 79.0% | 61.5% |
| FLEX | 51.5% | 56.0% | 60.0% | 64.6% | 71.2% | 80.0% | 63.4% |

A call inside a point is a coin for anyone. That is the game, not the model: if our numbers were exactly each
player's median, close calls would come out 55-56% (simulated from the real misses), and they do (55.6-56.4%).
**So the way to be right more often is not better weights on close calls; it is knowing something that moves a
number by more than a point.** The next section says what that something is.

## Where the error is, and which part can be fixed

Rosterable rows that played (top 48 RB, 72 WR, 24 TE by our number). "With the real targets and carries" hands our
number the game's own targets and carries (a ceiling, never servable); "+ touchdowns" also its real touchdowns.

| Position | Miss | With the game's real targets and carries | + its real touchdowns | Volume share | Touchdown share | Left: yards a touch, catch rate, bonuses |
|---|---|---|---|---|---|---|
| RB | 5.72 | 4.64 | 2.82 | 19% | 32% | 49% |
| WR | 5.81 | 4.67 | 3.22 | 20% | 25% | 55% |
| TE | 5.11 | 3.87 | 2.54 | 24% | 26% | 50% |

Starters: RB 6.62 -> 5.51 -> 3.14; WR 6.69 -> 5.39 -> 3.61; TE 5.61 -> 4.37 -> 2.82.

- **Volume (targets, carries, playing time): about a fifth to a quarter of the error, and the only part worth
  chasing.** Knowing it would lift close calls from 56% to 71-74%. Our row facts already forecast 10-20% of the
  target surprise and 15-39% of the carry surprise out of sample, and adding that forecast to the served number
  gains nothing (below): **the Blend already holds every bit of volume our data can see.** The surprise the row
  facts cannot forecast is worth 25% of the error at RB and WR, 31% at TE. That part is news: who is active, who is
  limited, the game plan, an injury in the first quarter.
- **Touchdowns: 25-32% of the error, almost all chance.** The red-zone research (18 Dec) found every extra
  red-zone input level. Not fixable in a median.
- **The rest (about half): yards a touch, catch rate, long plays.** Game noise.
- **Exchange rate** (simulated; one draw, so read it as rough): each 10% of the volume surprise we learned to
  foresee is worth about 2% of the miss and 2-3 points of hit rate on close calls (RB 56.2% -> 58.8%, WR 55.6% ->
  58.5%).

**How much does anyone else know that we don't?** The best mix of our number with Sleeper's line (weight fitted
on earlier seasons; a benchmark, never served) gains QB +1.2% (z 3.0, weight 0.45 on Sleeper), RB +0.8% (z 3.4,
weight 0.40), WR +0.2%, TE +0.3%, K and DEF nothing. Among starters it gains nothing at QB and 0.15-0.25% at RB,
WR and TE. So the information we lack is worth under 1% of the miss, and it sits at QB and RB below starter level.

**Volume, by segment** (where the Base model's expected targets and carries run off; points; the served number
already corrects most of it, so these are leads for the training job, not gaps): RB weeks 1-3 -0.97 (z -5.5), TE
weeks 1-3 -0.86 (z -3.4), RB weeks 10-14 +0.44 (z 4.6), RB on a team eliminated late +0.78 (z 4.4), listed WR
-0.59 (z -3.3) and RB -0.51 (z -2.3), a WR on a new team -0.97 (z -3.0), rookies RB +0.56 and WR +0.41 (z 3).

## Where our picking trails Sleeper's

Pairs in which either player carries the tag; about 60 tags for 7 pools were read, so a lone z of 2.5 is expected
by chance. What is not chance is that the 15 worst cells are nearly all RB:

| Pool | Segment | Pairs | Ours | Sleeper | Close calls: ours / Sleeper (z) |
|---|---|---|---|---|---|
| RB | team implied 24-27 | 43,944 | 68.0% | 68.7% | 56.3% / 58.3% (-2.7) |
| RB | hot: last 3 games 4+ over his season | 29,793 | 67.3% | 68.2% | 56.3% / 58.5% (-2.5) |
| RB | key teammate out | 51,739 | 67.8% | 68.2% | 56.7% / 58.3% (-2.5) |
| RB | team implied 27+ | 27,289 | 69.3% | 70.0% | 56.8% / 58.9% (-2.3) |
| RB | dome or closed roof | 54,432 | 68.0% | 68.5% | 56.5% / 58.0% (-2.3) |
| RB | game total 49+ | 31,135 | 68.2% | 68.9% | 56.2% / 58.1% (-2.2) |
| RB | committee | 52,577 | 67.0% | 67.6% | 56.6% / 58.1% (-2.2) |
| RB | Sleeper 3+ below us | 5,298 | 68.9% | 70.9% | 56.8% / 63.8% (-2.2) |
| RB | favoured by 7+ | 30,447 | 67.8% | 68.4% | 56.4% / 58.0% (-2.0) |

Where we lead most: WR return men (64.4% v 62.2%, z 5.4), WR with a fresh rank (z 3.7), WR in very high or very
low scoring games (z 3.1-3.3). Serving a mean instead of the median changes no pick (RB +0.1, WR -0.1, TE -0.1).

## Ranked: what could make us right more often

Expected gain is in the miss (MAE) and in close calls; "measured" means scored here, "estimate" means read off
the exchange rate above.

| # | Idea | Evidence | Expected gain | Effort | Status |
|---|---|---|---|---|---|
| 1 | **RB close calls in good offences.** Refit how RB's stack reads the game line and a hot streak, judged on the pairwise hit rate as well as the miss | RB close calls trail Sleeper by 2 points where the team is implied 24+, the back is hot or a mate is out (z -2.0 to -2.7); nowhere else do we trail | Up to +1 to 2 points on about a third of RB close calls; miss about level | M (training job, Blend stores) | New. Fable: registered test in RB's stack |
| 2 | **News on volume, dated.** Sleeper's written news signals (collected since Dec, no weight yet) and kickoff-time actives as inputs to who gets the work | The unforecast volume surprise is 25-31% of the error; the mix with Sleeper's line gains RB +0.8%, QB +1.2% | Estimate: up to +0.5% at RB if it recovers what Sleeper holds | L; needs a season of dated signals | Waits on data (end of 2027 rule) |
| 3 | **Routes run** (who is on the field for pass plays) | Dormant: nflverse has not published 2026 participation. Routes are the closest thing to targets we do not read | Estimate: 3-5% of the target surprise = +0.5 to 1% at WR and TE, about +1 point on close calls | M once published | Waits on nflverse |
| 4 | **Volume as its own label in the Blend's training job** (a member that forecasts targets and carries, then points) | Cheap served form tested here: WR +0.04% (z 1.1), 2026 +0.12%, close calls 55.61% -> 55.71% (z 1.7); RB and TE level | About +0.05% at WR | M | Tested in its cheap form: sound path, too small to wire |
| 5 | **Daily expert ranks** (the owner's FantasyPros key) | Gap hunt: stale-rank rows where Sleeper disagrees lean (WR 62% above, n 204); as a whole level | Small: 12% of rows | S once the key exists | Waits on the key |
| 6 | **A second QB opinion of our own** | Sleeper's line earns 0.45 of the weight in a QB mix (+1.2%, z 3.0), nothing among starters; the bake-off's best QB blend was +0.20% (z 0.5); ranks at QB +0.04% | Under +0.5%, and not on QBs anyone starts | L | Low priority |
| 7 | **Touchdown expectation** | 25-32% of the error, but red-zone forms were all level (18 Dec) | None in the median; the mean and the range's ceiling may gain | M | Folded into the red-zone follow-up |
| 8 | **Say "too close to call" wider on Start/Sit** | Inside 1 point we are right 51.5-52.4% of the time; 1-2 points 55-58% | No accuracy gain; an honest page | S (page) | Owner's call |

## What was tested (registered before scoring; identical rows, paired, clustered by team-game)

Walk-forward on today's served numbers: every size is fitted on earlier rows only. Close calls = same-position
pairs within 3 points by today's number, before -> after.

| Variant | Pooled | Won or tied | 2026 | Targeted rows | Close calls before -> after (z) | FLEX close calls | `protocol.verdict` |
|---|---|---|---|---|---|---|---|
| rb_volume | 0.00% (z 0.1) | 5/6 | z -0.1 | n 5 | 56.36% -> 56.33% (-1.0) | 55.48% -> 55.50% | sound path, level |
| wr_volume | +0.04% (z 1.1) | 6/6 | +0.12% (z 1.2) | +0.84% (z 1.1, n 163) | 55.61% -> 55.71% (+1.7) | 55.39% -> 55.43% | sound path |
| te_volume | +0.01% (z 0.3) | 6/6 | z -0.1 | none moved 0.5+ | 56.41% -> 56.45% | 55.65% -> 55.69% | fail (no targeted rows) |
| rb_second_resid | 0.00% (z 0.8) | 6/6 | z 0.8 | none | no change | 55.48% -> 55.49% | fail (no targeted rows) |
| wr_second_resid | 0.00% (z 0.2) | 5/6 | z 0.3 | none | 55.61% -> 55.62% | no change | fail (no targeted rows) |
| te_second_resid | -0.03% (z -1.1) | 5/6 | -0.11% (z -1.5) | none | 56.41% -> 56.42% | 55.65% -> 55.67% | fail |
| qb_spread | -0.10% (z -0.9) | 4/6 | z 0.1 | -0.10% (z -0.5) | same order | | sound path, negative |
| def_spread | -0.18% (z -2.3) | 4/6 | z -0.1 | -0.15% (z -1.3) | same order | | fail |
| te_spread | +0.01% (z 0.2) | 5/6 | z -0.7 | -0.02% (z -0.1) | same order | 55.65% -> 55.51% (-1.5) | sound path, level |
| wr_base_mix | -0.04% (z -1.0) | 3/6 | z 0.0 | -0.02% (z -0.5) | 55.61% -> 55.63% | 55.39% -> 55.45% | sound path, negative |
| te_base_mix | -0.01% (z -1.7) | 5/6 | z 0.0 | -0.01% (z -1.3) | no change | no change | fail |

- **Volume forecast** (targets and carries forecast from 31 row facts, then priced in points): the forecast is real
  (10-39% of the surprise out of sample) and worth nothing on top of the served number at RB and TE; the fitted
  price is 0.01 to 0.11 points a forecast target where a real surprise target is worth 1.1-1.4. WR is the only
  position with a positive lean and it is +0.04%.
- **Second-stage model** (the same facts fitted straight to our miss): its weight ends at 0.01-0.03. Read together,
  the facts we hold have nothing left in them. This is the gap hunt's answer by another route.
- **Spread** (are our numbers too far apart?): no. The 0.85 slope at QB among rosterable rows is selection, not
  stretch: the walk-forward slope on all rows ends at 1.00 for QB, 0.94 for DEF and 1.03 for TE, and shrinking
  costs accuracy at DEF.
- **Base weight at WR and TE:** the fitted weight is 0. The Blend already beats the Base everywhere it is mixed.
- **Verdict: nothing is switched on and nothing is wired.** `wr_volume` passes the sound-and-not-harmful path with
  an expected realised gain of 0.006%; a live form needs a ridge fit exported with the Blend, which is idea 4's
  training-job build, not a served layer. No "sound" verdict on a level or negative row is a recommendation.

## Dropped or ruled out here

- Volume forecast as a served layer (RB, TE level; WR too small). Second-stage model at all three. Spread shrink at
  QB, DEF, TE. A Base weight at WR and TE. Mean instead of median for picks. Expert ranks at QB (29 Nov: +0.04%)
  and QB blends (bake-off: +0.20%, z 0.5) were already tested and not rerun.
- Not rerun (done before): the gap hunt's segment scan, red-zone weight, RB mate out, wind, rain, recency, healthy
  share, the noise rule, time of season.

## The pairwise hit rate as a standing measure

`scripts/nerd_report.py` is not on this branch, so nothing was added to it. `scripts/pairwise.py` holds the
measure for it and for `grade_ledger.py`: `pairwise.hit_rate(rows, close=3.0, other=True)` with rows of (group,
our number, scored, Sleeper's number), group = (season, week, position) or the week's FLEX pool. It returns the
pairs, our hit rate, the close-call hit rate, and the benchmark's on the same pairs. Report it per position for
rosterable rows (twice the starter count), with the close calls beside it; one week holds about 280 RB and 630 WR
close pairs, so a single week moves 3 points by chance and four weeks are needed before a call.

## How it was measured

- **Rows:** the gap hunt's harness (`research_gap_hunt.load`), rolling origin 2021-26. RB, WR, TE: the Blend's
  walk-forward series from `origin/blend-train` 7b64861 (`FIELDS_VERSION` 17) as served (rank member behind the
  3-day gate, shifts, WR level shift, line and QB leans), with RB's number of today (high-line lift, triggered
  recency; the mate-out job's frame) laid over it. QB, K, DEF: the Base model's walk-forward number. Not in the
  frame: TE's high-line lift and DEF eliminated-late; row facts are the 16 Dec row cache.
- **Pairs:** same week, same pool, both rosterable by our number, both with a Sleeper line; a pair we number equal
  is left out; a scored tie counts half; z from pair differences clustered by week.
- **Real-volume ceilings** are fitted on the other seasons (least absolute deviations); they use the game's own
  stats and are never servable.

## Reproduce

```
for p in RB WR TE; do git show origin/blend-train:wf/$p.json.gz > $AH_OUT/wf/$p.json.gz; done
SO_CACHE=<main .cache> SO_OUT=$AH_OUT SO_WF=$AH_OUT/wf python3 scripts/research_starters_over.py frame
GH_CACHE=<main .cache> AH_RB=<rbmate frame.pkl> python3 scripts/research_accuracy_hunt.py frame
... research_accuracy_hunt.py where | usage | pairs | ceiling | bands | register | score
```
