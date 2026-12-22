# Stage 4: league odds' `TAU` 48 and `BLEND` 0.5

22 Dec 2026. Stage 4 of `reports/constants_inventory.md` (owner, 22 Dec: every number must show how it was
derived). Research only: no live number changes. Code: `scripts/dev/stage4/odds.py`; registry:
`reports/registry/stage4_league_odds.jsonl` (registered in commit `cb7abd5`, before any score).

## Verdict
- **`TAU` 48 and `BLEND` 0.5 stand, now measured.** On this league's 2023–26 the season odds are level for `TAU`
  from 24 to 60 (`BLEND` 0 to 0.5) and for `BLEND` from 0 to 0.75 (`TAU` 36 to 60): every value there is within
  0.6 points of today's 11.5% skill, and none is better by even 1 SE. Chosen on the other seasons, the search's value beat today's in 1 of 4 seasons; pooled held out
  −2.1 ± 4.0 points of skill (z −0.5). Nothing is adopted.
- **The edge is closed.** 48 was the top of the old grid (0 to 48). With 60, 72, 96, 128 and 160 added the curve
  turns down above 60 (96: −1.4 ± 1.4; 160: −2.4 ± 1.8), and falls away below 24 (12: −3.0 ± 8.7; 0: −7.4 ± 14.6,
  very noisy). 48 is no longer an edge value.
- **This is small data, said plainly.** Three finished seasons hold 3 champions and 3 last places. The playoff odds
  carry the result; the title and last-place columns cannot tell one value from another. "Confirmed" here means
  "no value does better than today's beyond noise", not "48 is the right number to a point".
- **SWL-3 holds up, in one form.** Drawing the coming week as the matchup card does (no strength offset and no
  form blend that week) scores better on this week's games: median game Brier 0.2357 v 0.2412 (−0.0055 ± 0.0028,
  z 2.0, 3 of 4 seasons and level in the other), head to head 0.2353 v 0.2400 (−0.0047 ± 0.0047, z 1.0, 3 of 4; 2026
  +0.0015), season odds level (+0.2 ± 0.6). Removing only the offset and keeping the form is worse, not better
  (+0.0015 ± 0.0040): it is over-confident. Wired **off** as `league_sim.NOW_AS_CARD`; it was a diagnostic in this
  run, so it changes only on the owner's word.
- **Owner decision:** none for `TAU` and `BLEND`. One optional: `NOW_AS_CARD` on. It would change the League
  page's coming-week win chance and the stakes that read it, in regular-season weeks only, so nothing live moves
  before September 2027.

## Registration (before any score)
- **Primary, `nested_pick`:** `TAU` in {0, 12, 24, 36, 48, 60, 72, 96} with 128 and 160 as the edge extension, by
  `BLEND` in {0, 0.25, 0.5, 0.75, 1}: 50 values. Objective: mean Brier skill against naive odds (6/12, 1/12, 1/12)
  over the three odds `stakes.py` weighs: playoffs, title, last place. Picked leave-one-season-out over 2023–25
  (the seasons with all three decided); 2026 is scored on playoff odds only, at the pick of 2023–25. Ties go to
  the smaller `TAU`, then the `BLEND` nearer 0.5. Adopt only if the held-out pick beats today's in 3 of 4 seasons,
  is not worse on 2026 and the pooled held-out gain is over 2 SE.
- **Diagnostics (never adoptable from this run):** `nooff_now`, `card_now` (SWL-3), and `curve` (every value
  against today's with a paired SE).
- Log loss and this week's head-to-head and median-game Brier are reported for every value, never selected on.

## Data and method
- **Replay:** `league_backtest.py`'s own point-in-time inputs. For each season and each as-of week 1–14: rosters
  as they stood that week, results from earlier weeks only, the walk-forward projections of `sim_fit.py`,
  distributions fitted on earlier weeks. League ids follow the renewals: 2023, 2024, 2025 and this season's.
- **n, honestly:** 4 seasons × 14 as-of weeks × 12 teams = 672 team-weeks of playoff odds (168 a season); title
  and last place 504 (2023–25; 2026's are not decided until Week 17). They are 48 team-seasons, and inside a
  season the 14 weeks of one team are one outcome seen 14 times. This week's games: 336 head-to-head games and
  672 median games (84 and 168 a season).
- **Outcomes:** Sleeper's brackets. Playoffs = in the winners bracket; title = its final's winner; last = the team
  the losers bracket's final records as `w` (the toilet bowl's loser).
- **Simulator:** a numpy copy of `league_sim.simulate` (same form blend, standings, median game, reseeded
  six-team bracket, toilet bowl), 4,000 draws, the same random draws for every value so differences between
  values carry no simulation noise. Checked against `league_sim.simulate` on 15 cases: worst difference in any
  team's odds 0.031, the size two independent 4,000-draw runs give.
- **SEs:** a bootstrap over team-seasons for season odds, over season-weeks for this week's games. Teams in one
  season are not independent (exactly six make it), so these SEs flatter the precision.
- **Projections:** the cached walk-forward projections lacked 4,889 rows from 2023 on (keys that moved, and 2026
  Weeks 12–15); they were filled with the same walk-forward fit, into scratch only.

## The curves
### Mean skill over playoff, title and last place, 2023–25 (the selection objective)

| TAU \ BLEND | 0 | 0.25 | 0.5 | 0.75 | 1 |
|---|---:|---:|---:|---:|---:|
| 0 | +7.3% | +6.3% | +4.1% | +1.6% | -0.9% |
| 12 | +10.6% | +10.0% | +8.5% | +6.6% | +4.3% |
| 24 | +12.1% | +12.0% | +11.3% | +10.3% | +8.8% |
| 36 | +11.9% | +12.0% | +11.8% | +11.2% | +10.3% |
| 48 | +11.4% | +11.5% | **+11.5%** | +11.2% | +10.8% |
| 60 | +11.0% | +11.1% | +11.1% | +11.0% | +10.8% |
| 72 | +10.6% | +10.7% | +10.8% | +10.7% | +10.6% |
| 96 | +9.9% | +10.1% | +10.1% | +10.1% | +10.1% |
| 128 | +9.3% | +9.4% | +9.5% | +9.5% | +9.5% |
| 160 | +8.9% | +9.0% | +9.1% | +9.1% | +9.2% |

### Each value against today's, paired (difference ± bootstrap SE over 36 team-seasons)

| TAU \ BLEND | 0 | 0.25 | 0.5 | 0.75 | 1 |
|---|---:|---:|---:|---:|---:|
| 0 | -4.2 ± 13.9 | -5.2 ± 14.2 | -7.4 ± 14.6 | -9.8 ± 15.4 | -12.3 ± 16.4 |
| 12 | -0.9 ± 7.6 | -1.5 ± 7.9 | -3.0 ± 8.7 | -4.9 ± 9.6 | -7.2 ± 11.0 |
| 24 | +0.6 ± 2.8 | +0.5 ± 2.9 | -0.1 ± 3.4 | -1.2 ± 4.2 | -2.7 ± 5.2 |
| 36 | +0.4 ± 1.0 | +0.5 ± 0.9 | +0.3 ± 1.1 | -0.3 ± 1.6 | -1.2 ± 2.4 |
| 48 | -0.1 ± 0.7 | +0.0 ± 0.4 | today | -0.3 ± 0.5 | -0.7 ± 1.0 |
| 60 | -0.5 ± 1.0 | -0.4 ± 0.8 | -0.4 ± 0.6 | -0.5 ± 0.4 | -0.7 ± 0.5 |
| 72 | -0.9 ± 1.2 | -0.8 ± 1.1 | -0.7 ± 1.0 | -0.7 ± 0.8 | -0.9 ± 0.7 |
| 96 | -1.6 ± 1.5 | -1.4 ± 1.5 | -1.4 ± 1.4 | -1.4 ± 1.3 | -1.4 ± 1.1 |
| 128 | -2.2 ± 1.8 | -2.1 ± 1.7 | -2.0 ± 1.6 | -2.0 ± 1.6 | -1.9 ± 1.5 |
| 160 | -2.6 ± 1.9 | -2.5 ± 1.8 | -2.4 ± 1.8 | -2.3 ± 1.7 | -2.3 ± 1.7 |

### The TAU curve at BLEND 0.5, goal by goal

| TAU | Playoff skill | Title skill | Last skill | Log loss playoff / title / last | 2026 playoff skill | This week head to head Brier | Median game Brier |
|---:|---:|---:|---:|---|---:|---:|---:|
| 0 | +20.7% | +8.6% | -17.0% | 0.677 / 0.261 / 0.325 | +64.4% | 0.2416 | 0.2429 |
| 12 | +25.6% | +8.5% | -8.6% | 0.559 / 0.252 / 0.295 | +61.7% | 0.2401 | 0.2415 |
| 24 | +28.5% | +7.3% | -1.7% | 0.523 / 0.254 / 0.278 | +55.1% | 0.2391 | 0.2406 |
| 36 | +28.7% | +6.3% | +0.5% | 0.521 / 0.257 / 0.275 | +49.1% | 0.2393 | 0.2408 |
| 48 (today) | +27.9% | +5.3% | +1.3% | 0.526 / 0.260 / 0.274 | +44.4% | 0.2400 | 0.2412 |
| 60 | +27.1% | +4.6% | +1.7% | 0.530 / 0.263 / 0.274 | +40.9% | 0.2408 | 0.2419 |
| 72 | +26.3% | +4.1% | +1.9% | 0.535 / 0.265 / 0.274 | +38.3% | 0.2417 | 0.2428 |
| 96 | +25.1% | +3.3% | +1.9% | 0.542 / 0.268 / 0.275 | +34.5% | 0.2433 | 0.2442 |
| 128 | +23.9% | +2.8% | +1.7% | 0.548 / 0.271 / 0.276 | +31.2% | 0.2445 | 0.2454 |
| 160 | +23.1% | +2.5% | +1.7% | 0.552 / 0.272 / 0.276 | +29.2% | 0.2455 | 0.2462 |

### The BLEND curve at TAU 48

| BLEND | Playoff skill | Title skill | Last skill | Log loss playoff / title / last | 2026 playoff skill | This week head to head Brier | Median game Brier |
|---:|---:|---:|---:|---|---:|---:|---:|
| 0 | +27.5% | +5.0% | +1.6% | 0.528 / 0.262 / 0.274 | +38.1% | 0.2381 | 0.2385 |
| 0.25 | +27.9% | +5.2% | +1.5% | 0.526 / 0.261 / 0.274 | +41.5% | 0.2385 | 0.2394 |
| 0.5 (today) | +27.9% | +5.3% | +1.3% | 0.526 / 0.260 / 0.274 | +44.4% | 0.2400 | 0.2412 |
| 0.75 | +27.7% | +4.9% | +1.0% | 0.527 / 0.261 / 0.275 | +46.8% | 0.2424 | 0.2438 |
| 1 | +27.1% | +4.5% | +0.6% | 0.530 / 0.262 / 0.276 | +48.7% | 0.2453 | 0.2473 |

### Held out: each season at the value the others chose

| Season | Rows (team-weeks) | Chosen on | Pick (TAU, BLEND) | Pick | Today (48, 0.5) | Difference ± SE | Playoff pick / today | Title pick / today | Last pick / today |
|---|---:|---|---|---:|---:|---:|---|---|---|
| 2023 | 168 | 2024–25 | 24, 0 | +9.7% | +10.1% | -0.4 ± 9.0 | +20.8% / +21.1% | +13.8% / +10.1% | -5.5% / -0.8% |
| 2024 | 168 | 2023, 2025 | 12, 0 | +1.3% | +7.8% | -6.5 ± 19.9 | +21.3% / +23.9% | -3.2% / -0.1% | -14.1% / -0.3% |
| 2025 | 168 | 2023–24 | 48, 0.5 | +16.5% | +16.5% | +0.0 ± 0.0 | +38.7% / +38.7% | +5.9% / +5.9% | +4.9% / +4.9% |
| 2026 | 168 | 2023–25 | 24, 0 | +46.1% | +44.4% | +1.7 ± 2.9 | +46.1% / +44.4% | not decided | not decided |

Pooled held-out difference: -2.1 ± 4.0 points of skill (z -0.5); the pick beat today's in 1 of 4 seasons. Pick on all of 2023–25: TAU 24, BLEND 0.

### SWL-3 variants at today's values

| Variant | Head to head Brier (336 games) | vs today ± SE | Median game Brier (672) | vs today ± SE | Season odds, 2023–25 mean skill | vs today ± SE | 2026 playoff skill |
|---|---:|---:|---:|---:|---:|---:|---:|
| Today (offset and form in every week) | 0.2400 | | 0.2412 | | +11.5% | | +44.4% |
| No offset this week, form kept (`nooff_now`) | 0.2416 | +0.0015 ± 0.0040 | 0.2429 | +0.0018 ± 0.0030 | +11.6% | +0.1 ± 0.7 | +48.3% |
| This week as the card: no offset, no form (`card_now`) | 0.2353 | -0.0047 ± 0.0047 | 0.2357 | -0.0055 ± 0.0028 | +11.7% | +0.2 ± 0.6 | +47.3% |

By season, Brier against today's (negative is better):

| Variant | Game | 2023 | 2024 | 2025 | 2026 |
|---|---|---:|---:|---:|---:|
| `nooff_now` | head to head | +0.0105 | -0.0031 | -0.0016 | +0.0004 |
| `nooff_now` | median | +0.0052 | +0.0045 | +0.0019 | -0.0045 |
| `card_now` | head to head | -0.0055 | -0.0047 | -0.0102 | +0.0015 |
| `card_now` | median | +0.0001 | -0.0109 | -0.0053 | -0.0059 |

The favourite's chance against how often he won (head to head, 336 games):

| Said | Today: games, said, won | `card_now`: games, said, won | `nooff_now`: games, said, won |
|---|---|---|---|
| 50–55% | 177, 52%, 53% | 109, 53%, 51% | 96, 52%, 48% |
| 55–60% | 90, 57%, 60% | 82, 57%, 59% | 76, 57%, 53% |
| 60–70% | 68, 64%, 68% | 90, 65%, 60% | 91, 65%, 59% |
| 70%+ | 1, 79%, 100% | 55, 76%, 73% | 73, 77%, 68% |

## Reading it
- **Season odds:** the top of the table is a plateau, not a peak. The best value on 2023–25 (24, 0) leads today's
  by 0.6 ± 2.8 points of skill. A narrow `TAU` gives sharper playoff odds (2026, at `BLEND` 0.5: +64% at 0 against +44% at 48)
  and worse last-place and, in 2023–24, title odds; a wide one the reverse. Today's 48 sits where neither goal
  is given up.
- **Form (`BLEND`):** level from 0 to 0.75 at `TAU` 36 and up. At a small `TAU` any form hurts on 2023–25 and
  helps on 2026 (playoff skill +53% → +66% at `TAU` 0): the seasons disagree, so there is no evidence either way
  for moving it.
- **2025, the season that "did not hold":** it still prefers projections alone (0, 0: +22.6% against +16.5% at
  today's). 2023 and 2024 prefer the opposite by more (+3.5% and −4.3% against +10.1% and +7.8%). One season
  against two, and the held-out test does not reward following either.
- **This week's games:** today's coming-week chance almost never leaves 50–70% (1 game in 336 said 70%+), and
  favourites it called 64% won 68%. The card's own distribution calls 55 games 70%+ and they won 73% against 76%
  said. That is the SWL-3 disagreement, and the card is the better calibrated of the two.

## What changed in the code
- `scripts/league_sim.py`: `NOW_AS_CARD = False` and `simulate(..., now_as_card=None)`. On, the schedule's first
  week is drawn from its own distribution with no form blend and no offset, exactly as a week under way (`live`)
  already is. Off, every draw is today's (same random stream). `TAU` and `BLEND` comments now cite this report.
- `tests/test_league_now_card.py` (in `OFFLINE_TESTS`; standard library, passes with numpy hidden): off is today's
  result exactly; on, the coming week's win chance matches the card's and today's does not; later weeks keep the
  offset and the form; a live week is unchanged; the module switch is read.
- Not covered by the switch: playoff weeks (`bracket_odds.simulate` reads `TAU` and the form too). Not replayed
  here: as-of weeks 15–17 are 3 seasons of at most 3 weeks.

## Caveats
- The replay's projections are the walk-forward matrix's, not the Blend the page serves now (code review SWL-7);
  a better projection would want less form and perhaps a smaller `TAU`.
- 2023–24 had another flex and defensive return points; projections are on today's scoring.
- The 2023 and 2025 brackets each hold one team our standings would not seed (a commissioner's edit).
- Rosters are frozen at the as-of week; `TAU` stands in for the waivers and trades to come.

## Next
- Re-run when 2026's title and last place are decided (after Week 17): `odds.py prep`, `grid`, `score`. It adds a
  fourth season to two of the three goals.
- If the owner wants `NOW_AS_CARD` on: register it as a primary, replay it on the served numbers of the wide
  ledger's 2026 matchups (kept since 13 Dec), and decide before 2027 Week 1.
