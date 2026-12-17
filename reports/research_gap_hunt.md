# Gap hunt: what are we missing, and what is cheap to fix (17 Dec 2026)

Owner, 17 Dec 2026: "Rather do an investigation. What are we missing? Any low hanging fruit?"

Code: `scripts/research_gap_hunt.py` (`segments | segments rosterable | seasons | carry | flex | register | score`).
Registry: `reports/registry/research_gap_hunt.jsonl`. Nothing is wired; no model, switch, page or data file changed.

## The answer

1. **The projections have no large cheap gap left.** Served numbers, rolling origin 2021-26, were cut 66 ways for
   each of six positions (about 780 cells with the rosterable view; some 35 would pass z 2 by chance). Nothing a
   manager would start is off by a point with z 3 except rows where Sleeper's line sits 3+ above ours, which is
   information we don't hold, not a weight we have wrong. Players score above our number 49 to 51% of the time in
   nearly every segment: home, away, favourite, underdog, every implied-total band, Thursday, Monday, after a bye,
   divisional, dome, rookies, new team, the week after a big game.
2. **The cheap fruit is in the decisions, on this week's own boards.** Three mechanisms on the Week 15 boards
   (built 16 Dec 02:50 SAST) are wrong or contradict themselves: a bid floored a dollar under the price it says
   it wins at; one free agent recommended to 7 of 12 teams at the "uncontested" price; boards of teams with no
   game speaking of "this week".
3. **Two real, small projection items remain at RB** (both pass only the sound-and-not-harmful path; they centre
   the rows, they do not move accuracy): a back whose key teammate is out, and a back who returns kicks.

## (a) Ranked: what to do

| # | Idea | Evidence | Effort | Expected gain | Path | Who |
|---|---|---|---|---|---|---|
| 1 | **A bid never sits a dollar under the price it says it wins at.** `bid_value.suggest_bid` and the K/DEF switch floor the worth (`math.floor`), the words print it rounded, and money left after Week 17 is worth nothing | Owner's board, Week 15: "The bid stops at his worth to your lineup, $2 ... it wins an uncontested claim", bid $1, uncontested DEF claims $2, $9 left and $1 spent. Board 10 gets the designed $1 flyer the same way (worth $1.2) | S | A claim that is +2.5 points this week stops losing to a $2 bid | Page / decision fix | Opus build, independent review (decision logic) |
| 2 | **League-wide demand in the price and the fallback.** We build all 12 boards and never count how many teams the same add helps | Week 15: Chiefs DEF is the first claim on 7 of 12 boards, "likely winning bid $2"; our own advised bids run $1 to $30. The owner's plan has no second choice (Packers DEF: +2.0 this week, on no other board's plan) | M | The owner's small budget goes to a claim it can win; "N other teams gain from him" is one mark on the row | Decision fix; measure on the wide ledger and league claims 2023-26 first | Fable (measure: do rows that help 4+ rosters go contested?), then Opus |
| 3 | **A week with no game is not "this week"** in the K/DEF switch, and the switch is not a hold to Week 17 | Boards 4, 7, 8, 12 (Week 15 byes): "Starts now, +3.5 this week", "This week matters more", "keep Bills this week". Board 7 (a top-two seed): the plan says Texans are better "in the games that count 9.6 v 8.0", its stakes say "Later -0.9 pts, title -0.5%" and skip, because Week 17 (-2.7) is summed although another switch undoes it | S (words, class) + S-M (later weeks best-of per week for K/DEF) | A contender no longer skips a +1.8 defence for its semi-final; next Week 15's bye boards read right | Page / decision fix | Opus build, independent review |
| 4 | **RB with a key teammate out** runs over our number | 1,318 rosterable rows (29% of RB error): 53.6% above (z 2.7), +0.44 v the position (z 2.1); one of two RB segments (with return backs) where Sleeper's line is closer than ours. Registered lift (+5.5% on those rows): +0.06% (z 1.1), 5/6 seasons, 2026 +0.30% (z 1.9), rows centred to 49.9% | S-M (the high-line lift's wiring: g from the export) | About +0.01% realised; the rows stop leaning one way | Sound | Fable full check with the noise-by-usage job (same rows: rule 3's half weight), then Opus |
| 5 | **RB return points** (open since the return research; still there) | 1,883 rows (23% of RB error): 54.6% above (z 4.1). Registered add (0.37 a return point): +0.10% (z 1.0), 5/6, 2025 +0.35%, 2026 +0.42%, rows centred to 48.9% | S-M served add; M in RB's median-regression member (store rebuild) | About +0.02% realised; return backs +0.3% | Sound | Fable full check, Opus build with the next store rebuild |
| 6 | Daily expert ranks (Next up O2), sized | Where Sleeper is 3+ above us and the weekly rank is stale: WR 62.3% above (z 3.8, n 204), Thursday WR 68.6% (z 4.3, n 105). But stale-rank rows as a whole are level (WR 50.5%, RB 48.7%) and we still beat Sleeper there (+2.2%) | S once the key exists | Small: 12-13% of rows, and only where the two lines disagree | Small win at best | Waits on the owner's key |
| 7 | FLEX ties lean RB | RB v WR within a point, both 6+: the RB scores more 51.5% of the time (z 2.1, +0.31 points; 38,720 pairs) | S to re-measure | Under 0.3 points on a coin-flip call; the high-line lift (16 Dec) already raises backs | Watch | Fable, in the 29 Dec full check (P4) |

**Not low-hanging, and why:** the Sleeper-above-us rows (RB 60.0% above, z 6.6, 18% of RB error; WR 55.9%, TE 60.6%)
are the largest lean left, but Sleeper's line is no closer than ours on them (RB +1.5% ours, WR +10.8% ours, TE
+8.4% ours), so what they show is news we lack on some rows, not a number to copy.

## How it was measured

- **Rows.** Graded rows of the rolling-origin harness, 2021-26: QB 2,953, RB 7,308, WR 11,900, TE 5,414, K 2,594,
  DEF 2,716. RB, WR and TE read the Blend's walk-forward series as served on 16 Dec (`research_starters_over.py
  frame` on `origin/blend-train` d5ba8d2: recipe or rank recipe behind the 3-day gate, median shift, WR level
  shift, line / QB leans). QB, K and DEF read the Base model's walk-forward number (the strong-wind job's
  `measure.pkl`). **Not in the frame** (each landed after it): the high-line lift (RB, TE), triggered recency, the
  share denominator and WR veteran input (`FIELDS_VERSION` 17), DEF eliminated-late. Segments those changes aim at
  are marked "since addressed" below, not counted as gaps.
- **Every position is served a median** (QB, K and DEF: mean fit + median shift), so the test of a segment is the
  share scoring above our number (50% is right; z against 50%, clustered by team-game) and the mean miss against
  the position's own mean miss (the skew a median leaves: RB +1.46, WR +1.45, TE +1.27, DEF +0.97, K +0.13).
- **Rosterable** = each week's top 24 QB, 48 RB, 72 WR, 24 TE, 24 K, 24 DEF by our number (twice the starters).
- **Every segment is known before kickoff** (row fields and the schedule file: rest days, day, kickoff hour,
  divisional, surface; "last game" is the player's previous graded row, 1-2 weeks back).
- **Sleeper's line is a benchmark only**: "our edge over Sleeper's line" is (Sleeper's error - ours) / ours on the
  same rows. It picks rows; nothing reads it.
- **Decisions**: the 12 Week 15 boards in `.cache/boards/` (16 Dec 00:50 UTC, 02:50 SAST), read by hand and by a
  scan: lineup against our own expected points, every plan step's bid against its own worth and market, and each
  board's bracket state against its words. The live site was not reachable from this session.

**A mistake of mine, found and fixed before any conclusion:** the first run paired a defence's "last game" with
another defence's same-week row (defences have no player id in the row key), which showed a strong reversal
(slope -0.14, z -6.7) and a registered result of +0.61%. With the pairing by team the slope is +0.006 (z 0.3)
and the registered test is level (-0.04%, z -0.9). The registry holds both results; only the second counts.

## (d) Decision gaps on the Week 15 boards

Checked on all 12 boards (owner's is board 11). Mechanisms, with the rows that show them:

1. **The bid is floored; the words round.** `waivers` K/DEF switch: `cap_v = math.floor(value_dollars)`;
   `bid_value.suggest_bid`: `v < likely` on the unrounded worth, then `math.floor(v)`. Board 11: worth $1.9, market
   $2, bid $1, words "The bid stops at his worth to your lineup, $2 (... uncontested ones $2): it wins an
   uncontested claim" and "Worth $2 · market $2 · bid $1". The sentence is false at $1. Board 10: worth $1.2,
   bid $1, market $2 (the rule's "$1 flyer", by design). Neither plan spends the rest, and `dollars_per_week` already says money left
   after Week 17 is worth nothing. Fix (general): compare and cap in whole dollars as shown, and when the plan
   leaves FAAB unspent with no later step that needs it, let a claim with a positive gain reach the likely price.
   Test: a synthetic plan with worth 1.9, market 2 and FAAB 9 bids 2; with FAAB 1 it bids 1 and says it may lose.
2. **Seven boards, one defence, "uncontested".** Chiefs DEF: boards 1, 2, 3, 6, 9, 10, 11, gains +2.4 to +8.4 this
   week, "likely winning bid $2", advised bids $14, $30, $5, $30, $30, $1, $1. The market estimate (nearest past
   claims by role value) cannot know the same row helps seven rosters; we can, since every board is built on the
   shared Ctx. The owner's step has no fallback although the Packers DEF (10.7 v his 8.7) is on no plan. Fix: a
   cheap pass counting rosters whose lineup gains 1+ point from the add this week (the trending-adds count we
   already record is a second sign), carried as "N other teams gain"; a row many teams gain from is priced as
   contested, and when my FAAB cannot reach that price the plan leads with the best add few others want. Measure
   first on 2023-26 claims: how often a K/DEF/skill add that helps 4+ rosters drew two or more bids.
3. **Two bid rules on one row.** The K/DEF switch bids over every contested claim of the season (max + 1, capped
   at 40% of FAAB and at worth): $30 on boards 2, 6, 9, 12, $14 on board 1, while the same row's bid rule says
   "market $2 · bid $4 (over 75% of similar wins)". With three games left "a rest-of-season switch worth winning
   outright" is a one- or two-start stream. The plan step shows its own words, so the page may show only the $30;
   check the K/DEF fold, which renders the row's own bid line. Fix with 1 and 2: one price rule, the demand count
   deciding between the uncontested and the contested price.
4. **No game, but "this week".** Boards 4, 7, 8, 12 have a Week 15 bye in the bracket (`bracket.now.state` "bye")
   and say "No game this week" in the hero. Their K/DEF switch still reads class "starter now", "Starts now, +3.5
   this week" (board 12, bid $30), "Now +0.4 pts" (board 8), and board 7's suggestion is "Skip Texans: keep Bills
   this week ... This week matters more". The worth looks right (the bye week counts 0 in the dollars); the class,
   `gain_week`, the stakes text and the suggestion's words are not. Fix: a no-game week has no "now" in
   `stakes`, `gain_week` 0 and class "starter soon"; test on a bye fixture in both brackets.
5. **A K/DEF switch is judged as a hold through Week 17.** Board 7: Texans by week +4.1 (bye), +1.8 (semi-final),
   -2.7 (final). The plan step: "In the games that count 9.6 a week vs 8.0 for Bills". Its stakes: "Later -0.9
   pts, title -0.5%" and the verdict skip. Two reads of one move disagree, and the second counts a Week 17 loss the
   team would undo with another $1-2 switch after the semi-final. Fix: for K and DEF, later weeks in `stakes` read
   the better of the two each week less a re-claim cost, as streams already do.

Checked and **not** a gap: a 72%-to-play starter (11.6 healthy) started over a bench player at 10.6 (boards 2
and 5) is rule 5 working, the bench player is his auto-sub; the same keeper stash on two boards is each team's
own keeper value. The scan found no other starter with a bench player at his position 0.5+ expected points above him.

## (c) Data we hold that reaches no model input

| Data (where) | Used today | Could it explain a flagged segment? |
|---|---|---|
| Every team's roster and lineup on the shared Ctx; trending adds (ledger signals) | Each board on its own; trending adds display only | Yes, decisions: the demand count of gap 2 |
| Schedule file: rest days beyond the short-rest flag, kickoff day and hour, divisional, surface, referee, home / away (only through the spread) | `short_rest` at QB, RB, WR, TE; not at K or DEF | No. Home, away, bye, long rest, divisional, turf and night games are level. K and DEF on short rest look low (40-43% above, z -2.3 to -2.7) but both registered shifts are level |
| Rain and temperature from Open-Meteo (`game_wx`, live forecast) | Wind; a cold flag; rain shown on Start/Sit only | Rain: researched 16 Dec, catch rate real, no form gains; off-season Blend input already planned |
| FTN charting 2022-26 (`.cache/ftn_charting_*`) | Scheme facts in the feature store; first-read target share is not built | Possibly the WR starters' lean; already the next registered WR test (`reports/wr_fix.md`) |
| Next Gen Stats (separation, cushion, air yards, rush yards over expected) | None (tested, not inputs) | No new reason to reopen: no segment points at it |
| Play-by-play participation (routes run) | Dormant until nflverse publishes 2026 (`route_share.py available`) | Would sharpen roles when a teammate is out (idea 4); cannot be served this season |
| Sleeper's written news signals (`news_text`, ledger) | Collected, no weight until end of 2027 | The likeliest source of what Sleeper sees on the "3+ above us" rows (teammate out, first game back); too few dated weeks to test now |
| Play callers list (`callers_live`) | Alert only (research: no model change) | No |
| Return points a game (`om_ret`, already on RB rows) | WR Base input, WR rank member; nothing at RB | Yes: idea 5 |
| The wide ledger (every rostered player, every board's free agents) | Grading | The projection-sort test (P5) and the demand measure of gap 2 |
| Kick distance profile (`om_k_ppa`), opponent's implied points for K | K Base inputs | K is level by profile; K against a 26+ opponent is low (44.0% above, z -2.6; -0.53 v the position), untested, one of many cells |

## (e) What was tested

One pre-registered primary per idea (`reports/registry/research_gap_hunt.jsonl`), walk-forward on the frame above:
each week's size is fitted on earlier rows only, `protocol.verdict` with pooled, per-season, 2026 and targeted rows.

| Variant | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted rows | Targeted above our number | Latest fitted size | Verdict |
|---|---|---|---|---|---|---|---|---|
| def_last_game | -0.040% (z -0.94) | 3/6 | -0.16 +0.15 -0.09 +0.02 -0.10 -0.02 | z -0.82 | -0.07% (z -0.54, n 785) | 51.3% -> 51.6% | +0.006 | sound |
| rb_mate_out | +0.060% (z 1.12) | 5/6 | -0.06 +0.01 +0.07 -0.08 +0.12 +0.30 | z 1.91 | +0.26% (z 1.05, n 1318) | 53.6% -> 49.9% | +0.055 | sound |
| rb_return_add | +0.100% (z 0.96) | 5/6 | +0.04 -0.19 -0.10 +0.02 +0.35 +0.42 | z 1.18 | +0.32% (z 0.76, n 1883) | 54.6% -> 48.9% | +0.373 | sound |
| k_short_rest | +0.020% (z 0.18) | 5/6 | +0.00 -0.17 -0.38 +0.24 +0.15 +0.23 | z 0.9 | -0.01% (z -0.0, n 198) | 41.4% -> 46.5% | -0.741 | sound |
| def_short_rest | +0.000% (z 0.0) | 6/6 | +0.00 -0.08 -0.08 +0.05 +0.16 -0.05 | z -0.24 | +0.04% (z 0.05, n 210) | 42.9% -> 47.1% | -0.760 | sound |

- **rb_mate_out** and **rb_return_add** pass the sound path as level effects (the rows are real, the accuracy
  gain is inside noise). Expected realised gain by `protocol`: +0.01% and +0.02%. Both need a full check (rows
  rebuilt from raw, every view, a live replay) before any wiring; a served layer needs the export to carry its
  size, as the high-line lift does.
- **def_last_game**: level after the pairing fix (see "A mistake of mine"). **k_short_rest**, **def_short_rest**:
  level; the rows move toward 50% but accuracy does not.
- The verdict column's "sound" on a level or negative result means only that the three z bars were met; none of
  the three level ideas is recommended.

### Does last game's miss carry into this one? (slope of this miss on the last, clipped at 12)

| Position | Rows | Slope, all | Slope, rosterable | Rosterable by season 2021 .. 2026 |
|---|---|---|---|---|
| QB | 2422 | +0.022 (z +0.8) | +0.029 (z +1.0) | -0.09 +0.08 +0.02 -0.01 +0.01 +0.24 |
| RB | 6328 | +0.001 (z +0.1) | -0.009 (z -0.5) | -0.00 -0.01 +0.01 +0.05 -0.08 -0.02 |
| WR | 10273 | -0.009 (z -0.7) | -0.020 (z -1.3) | -0.01 +0.00 +0.03 -0.03 -0.04 -0.14 |
| TE | 4587 | +0.030 (z +1.5) | +0.013 (z +0.5) | -0.00 +0.05 +0.02 +0.01 -0.05 +0.07 |
| K | 2334 | -0.003 (z -0.2) | +0.007 (z +0.3) | -0.04 -0.03 -0.01 -0.02 +0.03 +0.13 |
| DEF | 2524 | +0.006 (z +0.3) | +0.003 (z +0.1) | -0.03 +0.11 -0.07 +0.07 -0.06 +0.06 |

No position over- or under-reacts to its last game. (WR 2026 alone is -0.14: one season, watch at the 29 Dec check.)

### Is the spread of our numbers right? (same position, same week)

| Position | Rows | Slope of scored on served (rosterable) | Pairs 2+ apart: projected gap | Scored gap (mean) | Higher one scored more | Pairs 0.5-2 apart: higher one scored more |
|---|---|---|---|---|---|---|
| QB | 2184 | 0.85 | 5.89 | 5.50 | 64.2% | 54.4% (projected 1.23, scored 1.58) |
| RB | 4608 | 0.99 | 6.21 | 6.17 | 72.0% | 55.9% (projected 1.23, scored 1.29) |
| WR | 6912 | 0.98 | 5.59 | 5.53 | 69.4% | 54.9% (projected 1.23, scored 1.19) |
| TE | 2304 | 0.92 | 4.23 | 4.17 | 67.7% | 55.8% (projected 1.23, scored 1.23) |
| K | 2180 | 0.94 | 2.40 | 2.73 | 66.2% | 56.6% (projected 0.98, scored 1.04) |
| DEF | 2184 | 0.88 | 3.39 | 3.06 | 63.4% | 55.5% (projected 1.21, scored 1.24) |

A projected gap of two or more points is delivered nearly in full at RB, WR, TE and K. At DEF 3.39 projected
becomes 3.06 scored and at QB 5.89 becomes 5.50: stream gains at DEF read about 10% rich, which matters only to
the size of a DEF bid. The higher number scores more 63-72% of the time; within two points it is 54-57%.

### FLEX ties across positions

| Pair (served within 1.0, both 6+) | Pairs | First scored more | z v 50% (by week) | Mean scored gap |
|---|---|---|---|---|
| RB v WR | 38720 | 51.5% | +2.1 | +0.31 |
| TE v WR | 23303 | 49.4% | -0.8 | -0.20 |
| TE v RB | 13794 | 48.7% | -1.3 | -0.47 |

### Where Sleeper's line is 3+ above ours (rosterable rows)

Last column: + means Sleeper's line was closer than ours on those rows. These are conditional cuts (rows picked by
the benchmark), so they point at where news is missing; none is a test.


### RB: rosterable rows where Sleeper is 3+ above us (801 of 4608, 17%)

| Segment | Rows | Share where Sleeper is 3+ above | Those rows: above our number (z) | Those rows: Sleeper closer than us (+) |
|---|---|---|---|---|
| all | 4608 | 17% | 57.4% (z +4.4), n 801 | -3.1% (z -1.4) |
| starters | 2304 | 18% | 54.5% (z +1.9), n 413 | -3.6% (z -1.3) |
| weekly rank fresh (3 days or less) | 4029 | 17% | 57.3% (z +4.0), n 681 | -2.0% (z -0.9) |
| weekly rank stale or missing | 579 | 21% | 58.3% (z +1.8), n 120 | -11.2% (z -1.4) |
| Thursday | 328 | 21% | 61.8% (z +2.1), n 68 | -1.5% (z -0.2) |
| Monday | 332 | 14% | 58.7% (z +1.1), n 46 | +3.2% (z +0.3) |
| key teammate out | 1318 | 19% | 62.0% (z +4.0), n 250 | +4.4% (z +1.0) |
| listed (under 90% to play) | 330 | 16% | 59.6% (z +1.4), n 52 | +3.4% (z +0.4) |
| first game back from absence | 180 | 23% | 64.3% (z +2.0), n 42 | -14.6% (z -1.1) |
| role rising (snap slope up) | 1031 | 17% | 52.2% (z +0.6), n 180 | -6.2% (z -1.3) |
| role falling (snap slope down) | 917 | 19% | 63.5% (z +3.7), n 178 | +4.6% (z +1.0) |
| hot: last 3 over season by 4+ | 702 | 19% | 59.2% (z +2.1), n 130 | +3.4% (z +0.5) |
| cold: last 3 under season by 4+ | 204 | 27% | 63.6% (z +2.1), n 55 | +6.2% (z +0.6) |
| rookie | 579 | 17% | 59.0% (z +1.8), n 100 | -0.2% (z -0.0) |
| under 4 games this season | 1071 | 22% | 57.2% (z +2.3), n 236 | -4.0% (z -0.9) |
| weeks 1-3 | 576 | 26% | 56.5% (z +1.6), n 147 | -2.3% (z -0.4) |
| favoured by 7+ | 710 | 17% | 61.9% (z +2.6), n 118 | +2.7% (z +0.5) |
| implied 27+ | 636 | 16% | 66.7% (z +3.5), n 102 | +11.2% (z +2.1) |
| return man (5+ return pts a game) | 873 | 11% | 58.0% (z +1.6), n 100 | +1.3% (z +0.2) |
| RB committee | 1337 | 18% | 59.3% (z +2.9), n 243 | +0.4% (z +0.1) |
| beat our number by 8+ last game | 803 | 15% | 48.7% (z -0.3), n 117 | -16.8% (z -2.8) |

### WR: rosterable rows where Sleeper is 3+ above us (1445 of 6912, 21%)

| Segment | Rows | Share where Sleeper is 3+ above | Those rows: above our number (z) | Those rows: Sleeper closer than us (+) |
|---|---|---|---|---|
| all | 6912 | 21% | 54.8% (z +3.8), n 1445 | -6.8% (z -4.1) |
| starters | 3456 | 20% | 55.0% (z +2.7), n 703 | -4.8% (z -2.3) |
| weekly rank fresh (3 days or less) | 6021 | 21% | 53.6% (z +2.6), n 1241 | -8.0% (z -4.5) |
| weekly rank stale or missing | 891 | 23% | 62.3% (z +3.8), n 204 | +0.4% (z +0.1) |
| Thursday | 511 | 21% | 68.6% (z +4.3), n 105 | +10.2% (z +1.9) |
| Monday | 512 | 19% | 48.0% (z -0.3), n 98 | -16.1% (z -2.0) |
| key teammate out | 1923 | 24% | 55.4% (z +2.3), n 455 | -8.2% (z -2.6) |
| listed (under 90% to play) | 653 | 39% | 52.0% (z +0.6), n 254 | -8.9% (z -1.9) |
| first game back from absence | 296 | 50% | 56.8% (z +1.7), n 148 | -5.6% (z -0.9) |
| role rising (snap slope up) | 1349 | 21% | 53.8% (z +1.3), n 286 | -8.0% (z -2.0) |
| role falling (snap slope down) | 1213 | 24% | 49.7% (z -0.1), n 286 | -12.1% (z -3.1) |
| hot: last 3 over season by 4+ | 776 | 22% | 59.6% (z +2.6), n 171 | -0.3% (z -0.1) |
| cold: last 3 under season by 4+ | 427 | 22% | 53.1% (z +0.6), n 96 | -3.9% (z -0.7) |
| rookie | 819 | 18% | 61.6% (z +2.9), n 151 | -0.5% (z -0.1) |
| new team this season | 209 | 24% | 45.1% (z -0.7), n 51 | -19.0% (z -2.3) |
| under 4 games this season | 1534 | 25% | 54.0% (z +1.7), n 383 | -4.9% (z -1.5) |
| weeks 1-3 | 864 | 22% | 55.5% (z +1.6), n 191 | -3.5% (z -0.8) |
| favoured by 7+ | 1045 | 26% | 52.4% (z +0.8), n 269 | -7.5% (z -2.0) |
| implied 27+ | 984 | 28% | 51.1% (z +0.4), n 272 | -7.2% (z -2.0) |
| return man (5+ return pts a game) | 1149 | 9% | 50.5% (z +0.1), n 109 | -11.7% (z -1.8) |
| beat our number by 8+ last game | 1300 | 20% | 58.0% (z +2.6), n 257 | -5.3% (z -1.3) |

### TE: rosterable rows where Sleeper is 3+ above us (368 of 2304, 16%)

| Segment | Rows | Share where Sleeper is 3+ above | Those rows: above our number (z) | Those rows: Sleeper closer than us (+) |
|---|---|---|---|---|
| all | 2304 | 16% | 58.4% (z +3.4), n 368 | -8.1% (z -2.3) |
| starters | 1152 | 20% | 57.3% (z +2.2), n 227 | -8.7% (z -2.2) |
| weekly rank fresh (3 days or less) | 2007 | 16% | 58.8% (z +3.3), n 328 | -7.2% (z -2.1) |
| weekly rank stale or missing | 297 | 13% | 55.0% (z +0.7), n 40 | -15.4% (z -1.2) |
| key teammate out | 618 | 17% | 62.1% (z +2.5), n 103 | -4.0% (z -0.6) |
| role rising (snap slope up) | 477 | 19% | 63.3% (z +2.7), n 90 | +2.0% (z +0.3) |
| role falling (snap slope down) | 417 | 15% | 54.8% (z +0.7), n 62 | -15.2% (z -1.8) |
| under 4 games this season | 482 | 25% | 52.9% (z +0.7), n 119 | -10.9% (z -1.8) |
| weeks 1-3 | 288 | 25% | 49.3% (z -0.1), n 73 | -18.2% (z -2.3) |
| favoured by 7+ | 370 | 19% | 58.0% (z +1.3), n 69 | -10.5% (z -1.4) |
| implied 27+ | 333 | 23% | 62.7% (z +2.3), n 75 | -5.0% (z -0.7) |
| beat our number by 8+ last game | 369 | 19% | 65.7% (z +2.7), n 70 | -1.6% (z -0.2) |

### QB: rosterable rows where Sleeper is 3+ above us (435 of 2184, 20%)

| Segment | Rows | Share where Sleeper is 3+ above | Those rows: above our number (z) | Those rows: Sleeper closer than us (+) |
|---|---|---|---|---|
| all | 2184 | 20% | 53.1% (z +1.2), n 435 | -5.4% (z -2.1) |
| starters | 1092 | 15% | 53.5% (z +0.9), n 159 | -4.1% (z -1.0) |
| weekly rank stale or missing | 2184 | 20% | 53.1% (z +1.2), n 435 | -5.4% (z -2.1) |
| hot: last 3 over season by 4+ | 613 | 15% | 53.9% (z +0.7), n 89 | -4.2% (z -0.7) |
| under 4 games this season | 563 | 21% | 44.9% (z -1.1), n 118 | -12.6% (z -2.6) |
| weeks 1-3 | 288 | 22% | 42.9% (z -1.2), n 63 | -13.7% (z -2.3) |
| favoured by 7+ | 368 | 17% | 59.4% (z +1.5), n 64 | -3.1% (z -0.4) |
| implied 27+ | 345 | 13% | 55.6% (z +0.7), n 45 | -0.6% (z -0.1) |
| beat our number by 8+ last game | 511 | 16% | 53.6% (z +0.6), n 84 | -3.1% (z -0.5) |

## (f) Ruled out, and why

| Looked at | Result | Why it is out |
|---|---|---|
| DEF over-reacts to its last game | Slope +0.006 (z 0.3); registered test -0.04% (z -0.9) | The first reading was my pairing bug |
| K and DEF on short rest / Thursday | K 41.4% above (z -2.4), DEF 42.9% (z -2.3); registered shifts +0.02% and 0.00% | Level; about 200 rows each |
| QB on Monday or at night | Monday 39.1% above (z -2.7, n 174); night 45.0% (z -2.1) | One cell in 780 with no mechanism; QB day of week is not in any other position |
| QB coming off hot games | 45.3% above on all rows (z -2.8), not flagged on rosterable rows; last-game slope +0.03 | Backups and spot starters, not a start/sit row |
| WR with 8+ seasons | 45.4% above (z -2.6) | Since addressed: the veteran input (17 Dec) |
| RB, TE on teams implied 27+ | TE 56.2% above (z 2.3) | Since addressed: the high-line lift (16 Dec) |
| DEF and K, team eliminated late | DEF -1.44 v the position (z -3.6); K 39.9% above (z -2.8, n 173) | DEF since addressed (switch on 16 Dec); K was in the time-of-season research (-0.64, z -1.5) |
| Wind 15+ (WR, TE, RB) | WR -1.15 v the position (z -2.7) | Known, tested 16 Dec, kept off by the owner |
| TE first game back, new team, under 4 games | 38-45% above (z -3.6 to -6.2) | Served 2.0-3.6 points with a median miss of -0.1 to -0.4: nobody starts them; already on the high-line watch list |
| WR indoors | 52.9% above (z 2.6), +0.36 | Small; the strong-wind research holds the same note (lead backs indoors); needs the Blend stores |
| Home / away, favourite / underdog, implied bands, byes, divisional, turf, rookies, new team, role rising or falling, early or late weeks, the week after a boom or a bust | Level at every position on rosterable rows (|z| under 2, or under 0.3 points) | Nothing to fix |
| Stale weekly rank (Thursday games) | Level as a whole; we still beat Sleeper's line on those rows | Only the rows where Sleeper disagrees lean (idea 6) |

## (b) The error breakdown

`**` marks |z| 2 or more on the share above our number or on the mean miss against the position. Columns: rows,
mean served number, mean absolute error, share of the position's absolute error, median miss (scored - served),
share above our number, mean miss less the position's own, our edge over Sleeper's line.

### Rosterable rows, every segment


#### QB (rosterable rows)

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 2184 | 18.0 | 8.32 | 100% | -0.22 | 49.4% (z -0.6) | -0.00 (z -0.0) | +2.9% (z +3.3) |
| top half of starters | 546 | 23.2 | 8.67 | 26% | -0.32 | 48.7% (z -0.6) | -0.28 (z -0.6) | +7.3% (z +3.5) |
| starters | 1092 | 21.1 | 8.63 | 52% | -0.30 | 48.6% (z -0.9) | -0.14 (z -0.4) | +4.3% (z +3.4) |
| next group (bench/streamers) | 1092 | 15.0 | 8.00 | 48% | +0.00 | 50.1% (z +0.1) | +0.14 (z +0.4) | +1.4% (z +1.2) |
| home | 1117 | 18.3 | 8.28 | 51% | +0.05 | 50.2% (z +0.1) | +0.28 (z +0.9) | +3.5% (z +2.9) |
| away | 1067 | 17.8 | 8.36 | 49% | -0.47 | 48.5% (z -1.0) | -0.29 (z -0.9) | +2.3% (z +1.9) |
| favoured by 7+ | 368 | 21.3 | 8.08 | 16% | -0.13 | 49.7% (z -0.1) | +0.29 (z +0.5) | +6.7% (z +2.2) |
| favoured by under 7 | 886 | 18.7 | 8.47 | 41% | +0.08 | 50.6% (z +0.3) | +0.06 (z +0.2) | +2.5% (z +2.0) |
| underdog by under 7 | 730 | 16.6 | 8.25 | 33% | -0.57 | 47.7% (z -1.3) | -0.12 (z -0.3) | +2.0% (z +1.6) |
| underdog by 7+ | 200 | 14.5 | 8.35 | 9% | -0.27 | 49.5% (z -0.1) | -0.37 (z -0.5) | +1.5% (z +0.6) |
| implied 18-21 | 435 | 14.8 | 8.31 | 20% | -0.56 | 48.7% (z -0.5) | -0.43 (z -0.9) | +3.1% (z +1.8) |
| implied 21-24 | 686 | 16.8 | 8.13 | 31% | -0.39 | 48.5% (z -0.8) | -0.07 (z -0.2) | +1.8% (z +1.5) |
| implied 24-27 | 606 | 19.9 | 8.38 | 28% | -0.13 | 49.7% (z -0.2) | -0.07 (z -0.2) | +1.2% (z +0.9) |
| implied 27+ | 345 | 23.2 | 8.72 | 17% | +0.26 | 51.3% (z +0.5) | +0.73 (z +1.2) | +8.7% (z +2.8) |
| game total 49+ | 435 | 21.2 | 8.48 | 20% | -0.32 | 48.3% (z -0.7) | -0.23 (z -0.4) | +5.1% (z +2.3) |
| game total under 40 | 166 | 14.3 | 7.86 | 7% | -0.81 | 48.2% (z -0.5) | -0.51 (z -0.6) | +3.3% (z +1.2) |
| Thursday | 174 | 19.0 | 8.42 | 8% | +0.77 | 51.7% (z +0.4) | +0.19 (z +0.2) | +4.3% (z +1.5) |
| Monday ** | 174 | 18.6 | 8.12 | 8% | -2.74 | 39.1% (z -2.7) | -1.89 (z -2.3) | +6.7% (z +2.3) |
| night game (19:00+ ET) ** | 496 | 18.8 | 8.16 | 22% | -1.39 | 45.0% (z -2.1) | -0.96 (z -1.9) | +3.9% (z +2.1) |
| short rest (under 6 days) | 174 | 19.0 | 8.56 | 8% | +0.19 | 50.6% (z +0.1) | -0.15 (z -0.2) | +4.2% (z +1.5) |
| after a bye (13+ days) | 157 | 17.7 | 7.04 | 6% | -0.59 | 46.5% (z -0.9) | -0.81 (z -1.1) | +5.3% (z +1.9) |
| long rest (9-12 days) | 177 | 18.3 | 8.16 | 8% | +0.11 | 50.8% (z +0.2) | +0.21 (z +0.3) | +6.7% (z +1.8) |
| divisional | 683 | 18.0 | 8.27 | 31% | -0.46 | 47.7% (z -1.1) | -0.44 (z -1.0) | +3.6% (z +2.1) |
| dome or closed roof | 715 | 18.6 | 8.55 | 34% | -0.32 | 48.7% (z -0.7) | -0.16 (z -0.4) | +1.4% (z +1.0) |
| turf | 921 | 18.2 | 8.58 | 44% | -0.12 | 49.6% (z -0.2) | +0.25 (z +0.6) | +1.0% (z +0.8) |
| 8+ seasons | 646 | 17.7 | 8.24 | 29% | -0.07 | 49.5% (z -0.2) | -0.11 (z -0.3) | +8.0% (z +3.8) |
| under 4 games this season | 563 | 17.4 | 8.01 | 25% | -0.35 | 48.8% (z -0.5) | +0.01 (z +0.0) | +1.8% (z +1.0) |
| beat our number by 8+ last game | 511 | 18.6 | 8.00 | 23% | +0.45 | 52.1% (z +0.9) | +0.63 (z +1.4) | +1.9% (z +1.1) |
| under our number by 6+ last game | 480 | 18.0 | 8.48 | 22% | -0.28 | 48.3% (z -0.7) | -0.29 (z -0.6) | +5.4% (z +2.7) |
| hot: last 3 over season by 4+ | 613 | 19.3 | 8.39 | 28% | -0.46 | 48.6% (z -0.7) | -0.38 (z -0.9) | +2.8% (z +1.6) |
| weeks 1-3 | 288 | 18.5 | 8.31 | 13% | -0.43 | 47.6% (z -0.8) | +0.14 (z +0.2) | +4.1% (z +1.7) |
| weeks 4-9 | 864 | 17.9 | 8.42 | 40% | +0.12 | 50.9% (z +0.5) | +0.34 (z +0.9) | +1.0% (z +0.8) |
| weeks 10-14 | 672 | 17.9 | 8.26 | 31% | -0.54 | 47.6% (z -1.1) | -0.62 (z -1.4) | +4.4% (z +2.8) |
| weeks 15-18 | 360 | 18.2 | 8.18 | 16% | +0.05 | 50.3% (z +0.1) | +0.24 (z +0.4) | +3.8% (z +1.6) |
| easy matchup (opp allows 10%+ more) | 587 | 18.7 | 8.48 | 27% | -0.33 | 47.9% (z -1.0) | +0.00 (z +0.0) | +3.7% (z +2.6) |
| hard matchup (opp allows 10%+ less) | 622 | 17.2 | 8.29 | 28% | +0.21 | 51.6% (z +0.8) | +0.25 (z +0.6) | +3.9% (z +2.2) |
| Sleeper 3+ above us ** | 435 | 16.1 | 8.33 | 20% | +1.09 | 53.1% (z +1.2) | +1.26 (z +2.3) | +5.4% (z +2.1) |
| Sleeper 3+ below us | 181 | 21.1 | 9.39 | 9% | -0.32 | 48.6% (z -0.4) | -1.36 (z -1.5) | +16.4% (z +2.5) |

#### RB (rosterable rows)

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 4608 | 10.5 | 5.73 | 100% | +0.12 | 50.7% (z +1.1) | -0.00 (z -0.0) | +1.4% (z +2.4) |
| top half of starters | 1152 | 16.3 | 7.19 | 31% | -0.05 | 49.7% (z -0.2) | -0.39 (z -1.4) | +2.2% (z +2.5) |
| starters | 2304 | 14.0 | 6.62 | 58% | +0.18 | 50.8% (z +0.8) | -0.08 (z -0.5) | +1.7% (z +2.4) |
| next group (bench/streamers) | 2304 | 7.0 | 4.83 | 42% | +0.06 | 50.7% (z +0.6) | +0.08 (z +0.6) | +0.9% (z +0.9) |
| home ** | 2337 | 10.6 | 5.65 | 50% | +0.34 | 52.2% (z +2.1) | +0.15 (z +1.0) | +0.6% (z +0.7) |
| away | 2271 | 10.4 | 5.81 | 50% | -0.11 | 49.3% (z -0.7) | -0.16 (z -1.0) | +2.1% (z +2.6) |
| favoured by 7+ | 710 | 11.4 | 6.14 | 17% | +0.46 | 53.1% (z +1.7) | +0.22 (z +0.7) | -0.5% (z -0.4) |
| favoured by under 7 | 1661 | 10.8 | 5.76 | 36% | +0.27 | 51.8% (z +1.5) | +0.16 (z +0.9) | -0.2% (z -0.2) |
| underdog by under 7 | 1630 | 10.2 | 5.68 | 35% | -0.11 | 49.4% (z -0.5) | -0.13 (z -0.7) | +2.8% (z +2.9) |
| underdog by 7+ | 607 | 9.4 | 5.29 | 12% | -0.22 | 48.6% (z -0.7) | -0.35 (z -1.2) | +4.5% (z +2.4) |
| implied under 18 | 605 | 9.1 | 5.16 | 12% | +0.06 | 50.6% (z +0.3) | -0.44 (z -1.7) | +4.6% (z +2.6) |
| implied 18-21 | 1042 | 9.9 | 5.40 | 21% | +0.02 | 50.1% (z +0.1) | -0.17 (z -0.8) | +2.2% (z +1.7) |
| implied 21-24 | 1260 | 10.6 | 5.81 | 28% | -0.13 | 48.9% (z -0.8) | -0.08 (z -0.4) | +3.2% (z +2.9) |
| implied 24-27 | 1065 | 11.1 | 5.99 | 24% | +0.27 | 52.0% (z +1.4) | +0.27 (z +1.1) | -1.1% (z -0.9) |
| implied 27+ | 636 | 11.7 | 6.19 | 15% | +0.89 | 53.5% (z +1.7) | +0.40 (z +1.2) | -1.7% (z -1.1) |
| game total 49+ | 751 | 11.3 | 6.20 | 18% | -0.12 | 49.1% (z -0.5) | +0.13 (z +0.5) | +0.8% (z +0.6) |
| game total under 40 | 608 | 9.6 | 5.41 | 12% | +0.17 | 52.0% (z +1.0) | -0.28 (z -1.0) | +1.2% (z +0.8) |
| Thursday | 328 | 10.6 | 5.66 | 7% | +0.40 | 53.0% (z +1.1) | +0.44 (z +1.1) | -1.1% (z -0.4) |
| Monday | 332 | 10.7 | 6.08 | 8% | +0.56 | 52.4% (z +0.9) | +0.64 (z +1.6) | -1.2% (z -0.6) |
| night game (19:00+ ET) | 965 | 10.7 | 5.81 | 21% | +0.06 | 50.4% (z +0.2) | +0.18 (z +0.8) | +0.1% (z +0.1) |
| short rest (under 6 days) | 331 | 10.5 | 5.70 | 7% | +0.35 | 52.3% (z +0.9) | +0.36 (z +0.9) | -1.4% (z -0.6) |
| after a bye (13+ days) | 295 | 10.8 | 5.50 | 6% | +0.65 | 52.5% (z +0.9) | -0.13 (z -0.3) | -0.0% (z -0.0) |
| long rest (9-12 days) | 354 | 10.7 | 5.68 | 8% | +0.37 | 52.3% (z +0.9) | +0.07 (z +0.2) | +1.6% (z +0.8) |
| divisional | 1610 | 10.5 | 5.66 | 35% | +0.08 | 50.4% (z +0.3) | -0.19 (z -1.1) | +1.8% (z +1.7) |
| dome or closed roof | 1394 | 10.9 | 5.97 | 32% | +0.13 | 50.6% (z +0.5) | +0.28 (z +1.4) | +0.6% (z +0.6) |
| turf | 1867 | 10.7 | 5.92 | 42% | +0.28 | 51.3% (z +1.2) | +0.18 (z +1.0) | +1.2% (z +1.4) |
| cold flag | 155 | 10.6 | 5.71 | 3% | +0.71 | 54.8% (z +1.6) | +0.42 (z +0.9) | +3.6% (z +1.4) |
| wind 15+ ** | 262 | 10.4 | 5.34 | 5% | -0.70 | 45.0% (z -1.7) | -0.93 (z -2.3) | +4.9% (z +2.1) |
| rookie | 579 | 9.3 | 5.41 | 12% | +0.14 | 50.9% (z +0.5) | +0.08 (z +0.3) | +1.3% (z +0.8) |
| 8+ seasons | 324 | 10.0 | 5.37 | 7% | -0.09 | 49.4% (z -0.2) | +0.11 (z +0.3) | +3.8% (z +1.4) |
| first game back from absence | 180 | 9.2 | 5.49 | 4% | +0.03 | 51.1% (z +0.3) | -0.17 (z -0.3) | +0.3% (z +0.1) |
| missed a game recently | 180 | 9.2 | 5.49 | 4% | +0.03 | 51.1% (z +0.3) | -0.17 (z -0.3) | +0.3% (z +0.1) |
| under 4 games this season | 1071 | 10.2 | 5.60 | 23% | +0.33 | 51.4% (z +1.0) | +0.08 (z +0.4) | +2.0% (z +1.5) |
| beat our number by 8+ last game | 803 | 12.1 | 6.27 | 19% | +0.02 | 50.1% (z +0.0) | -0.06 (z -0.2) | +2.2% (z +1.9) |
| under our number by 6+ last game | 433 | 12.0 | 6.42 | 11% | +0.14 | 51.0% (z +0.4) | +0.27 (z +0.7) | +2.4% (z +1.2) |
| hot: last 3 over season by 4+ | 702 | 10.8 | 6.06 | 16% | +0.04 | 50.4% (z +0.2) | +0.14 (z +0.4) | -1.2% (z -0.8) |
| cold: last 3 under season by 4+ | 204 | 12.9 | 6.42 | 5% | +0.60 | 53.9% (z +1.1) | +0.85 (z +1.4) | +0.1% (z +0.0) |
| key teammate out ** | 1318 | 10.3 | 5.80 | 29% | +0.49 | 53.6% (z +2.7) | +0.44 (z +2.1) | -1.1% (z -1.0) |
| listed (under 90% to play) | 330 | 10.8 | 5.63 | 7% | -0.12 | 49.1% (z -0.3) | -0.56 (z -1.4) | +1.0% (z +0.4) |
| weeks 1-3 | 576 | 10.7 | 5.44 | 12% | -0.14 | 48.6% (z -0.7) | -0.49 (z -1.7) | +2.7% (z +1.4) |
| weeks 4-9 | 1728 | 10.5 | 5.83 | 38% | +0.36 | 52.0% (z +1.7) | +0.18 (z +1.0) | +1.1% (z +1.3) |
| weeks 10-14 | 1344 | 10.4 | 5.62 | 29% | +0.19 | 51.3% (z +1.0) | +0.10 (z +0.5) | +0.5% (z +0.5) |
| weeks 15-18 | 960 | 10.6 | 5.87 | 21% | -0.18 | 49.1% (z -0.6) | -0.17 (z -0.7) | +2.3% (z +1.8) |
| team eliminated late | 371 | 9.5 | 5.48 | 8% | +0.10 | 50.9% (z +0.4) | +0.06 (z +0.2) | +5.1% (z +2.3) |
| easy matchup (opp allows 10%+ more) | 983 | 10.9 | 6.29 | 23% | +0.27 | 51.5% (z +1.0) | +0.40 (z +1.5) | -0.1% (z -0.1) |
| hard matchup (opp allows 10%+ less) | 992 | 10.2 | 5.58 | 21% | -0.06 | 49.9% (z -0.1) | -0.14 (z -0.6) | +4.1% (z +3.0) |
| Sleeper 3+ above us ** | 801 | 10.9 | 6.47 | 20% | +1.45 | 57.4% (z +4.4) | +1.43 (z +4.8) | +3.1% (z +1.4) |
| return man (0.5+ return pts a game) ** | 873 | 8.4 | 5.42 | 18% | +0.46 | 53.0% (z +1.9) | +0.77 (z +3.1) | -1.2% (z -0.9) |
| skill: weekly rank fresh | 4029 | 10.5 | 5.74 | 88% | +0.18 | 51.0% (z +1.4) | +0.02 (z +0.1) | +1.3% (z +2.1) |
| skill: weekly rank stale or missing | 579 | 10.4 | 5.60 | 12% | -0.14 | 48.7% (z -0.6) | -0.11 (z -0.4) | +2.2% (z +1.1) |
| RB committee | 1337 | 9.3 | 5.57 | 28% | +0.03 | 50.3% (z +0.3) | -0.05 (z -0.3) | -0.4% (z -0.3) |
| role rising (snap slope up) | 1031 | 11.4 | 5.75 | 22% | -0.07 | 49.2% (z -0.5) | -0.34 (z -1.5) | +2.4% (z +1.9) |
| role falling (snap slope down) | 917 | 9.9 | 5.83 | 20% | +0.38 | 52.9% (z +1.7) | +0.47 (z +1.8) | -0.3% (z -0.2) |
| skill: team QB under 8 starts | 682 | 9.8 | 5.29 | 14% | -0.03 | 49.9% (z -0.1) | -0.21 (z -0.8) | +5.4% (z +3.2) |

#### WR (rosterable rows)

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 6912 | 10.0 | 5.83 | 100% | +0.11 | 50.7% (z +1.2) | +0.00 (z +0.0) | +4.2% (z +8.2) |
| top half of starters | 1728 | 15.0 | 7.31 | 31% | +0.30 | 51.4% (z +1.1) | +0.02 (z +0.1) | +1.2% (z +1.5) |
| starters | 3456 | 13.0 | 6.72 | 58% | +0.21 | 51.0% (z +1.1) | -0.06 (z -0.4) | +2.4% (z +3.9) |
| next group (bench/streamers) | 3456 | 7.0 | 4.95 | 42% | +0.05 | 50.4% (z +0.5) | +0.06 (z +0.5) | +6.5% (z +7.7) |
| home ** | 3476 | 10.0 | 5.82 | 50% | +0.30 | 51.8% (z +2.1) | +0.08 (z +0.6) | +4.2% (z +5.9) |
| away | 3436 | 9.9 | 5.85 | 50% | -0.05 | 49.7% (z -0.4) | -0.08 (z -0.6) | +4.1% (z +6.0) |
| favoured by 7+ | 1045 | 10.8 | 6.10 | 16% | +0.17 | 50.9% (z +0.6) | +0.00 (z +0.0) | +4.5% (z +3.3) |
| favoured by under 7 | 2557 | 10.4 | 5.86 | 37% | +0.12 | 50.8% (z +0.8) | -0.05 (z -0.4) | +3.9% (z +4.8) |
| underdog by under 7 | 2428 | 9.6 | 5.83 | 35% | +0.10 | 50.6% (z +0.6) | +0.08 (z +0.5) | +3.7% (z +4.5) |
| underdog by 7+ | 882 | 8.8 | 5.45 | 12% | +0.07 | 50.7% (z +0.4) | -0.07 (z -0.3) | +5.8% (z +4.1) |
| implied under 18 ** | 817 | 8.5 | 5.09 | 10% | -0.57 | 46.6% (z -1.9) | -0.50 (z -2.1) | +7.1% (z +4.5) |
| implied 18-21 | 1535 | 9.2 | 5.72 | 22% | +0.17 | 51.0% (z +0.8) | +0.20 (z +1.0) | +3.4% (z +3.6) |
| implied 21-24 | 1907 | 9.9 | 5.80 | 27% | +0.14 | 51.1% (z +0.9) | -0.06 (z -0.4) | +4.2% (z +4.4) |
| implied 24-27 | 1669 | 10.7 | 6.00 | 25% | +0.38 | 51.9% (z +1.6) | +0.03 (z +0.2) | +2.9% (z +3.0) |
| implied 27+ | 984 | 11.2 | 6.43 | 16% | +0.15 | 50.9% (z +0.6) | +0.18 (z +0.7) | +5.1% (z +3.7) |
| game total 49+ | 1215 | 10.9 | 6.21 | 19% | -0.01 | 50.0% (z -0.0) | -0.04 (z -0.2) | +5.9% (z +4.5) |
| game total under 40 ** | 820 | 8.8 | 5.26 | 11% | -0.36 | 47.3% (z -1.5) | -0.52 (z -2.1) | +6.4% (z +4.4) |
| Thursday | 511 | 10.1 | 5.97 | 8% | +0.59 | 53.0% (z +1.3) | +0.41 (z +1.1) | +1.8% (z +1.0) |
| Monday ** | 512 | 10.2 | 5.39 | 7% | -0.27 | 47.7% (z -1.0) | -0.73 (z -2.1) | +8.5% (z +3.6) |
| night game (19:00+ ET) | 1492 | 10.2 | 5.64 | 21% | -0.11 | 49.3% (z -0.5) | -0.32 (z -1.6) | +5.1% (z +4.2) |
| short rest (under 6 days) | 509 | 10.1 | 5.94 | 8% | +0.44 | 52.5% (z +1.0) | +0.31 (z +0.8) | +1.1% (z +0.6) |
| after a bye (13+ days) | 453 | 9.9 | 5.50 | 6% | -0.05 | 49.2% (z -0.3) | -0.48 (z -1.4) | +6.1% (z +2.9) |
| long rest (9-12 days) | 562 | 10.1 | 5.96 | 8% | -0.68 | 46.4% (z -1.7) | -0.57 (z -1.6) | +4.2% (z +2.3) |
| divisional | 2418 | 9.9 | 5.86 | 35% | +0.01 | 50.0% (z +0.0) | -0.04 (z -0.2) | +4.4% (z +4.9) |
| dome or closed roof ** | 2232 | 10.2 | 6.01 | 33% | +0.57 | 52.9% (z +2.6) | +0.36 (z +2.0) | +3.3% (z +4.0) |
| turf | 2861 | 10.2 | 6.02 | 43% | +0.33 | 51.7% (z +1.7) | +0.23 (z +1.4) | +2.9% (z +3.9) |
| cold flag | 214 | 9.7 | 5.67 | 3% | -0.27 | 49.1% (z -0.3) | -0.54 (z -1.3) | +5.0% (z +1.8) |
| wind 15+ ** | 379 | 9.9 | 5.58 | 5% | -0.87 | 43.3% (z -2.4) | -1.15 (z -2.7) | +8.0% (z +3.0) |
| rookie ** | 819 | 8.7 | 5.79 | 12% | +0.49 | 53.0% (z +1.7) | +0.58 (z +2.1) | +2.6% (z +1.8) |
| 8+ seasons ** | 822 | 10.0 | 5.82 | 12% | -0.94 | 45.4% (z -2.6) | -0.42 (z -1.5) | +5.5% (z +3.7) |
| new team this season | 209 | 8.7 | 5.35 | 3% | -0.63 | 45.0% (z -1.4) | -0.58 (z -1.2) | +9.9% (z +3.3) |
| first game back from absence | 296 | 8.4 | 5.42 | 4% | +0.44 | 52.4% (z +0.8) | +0.48 (z +1.2) | +6.2% (z +1.6) |
| missed a game recently | 296 | 8.4 | 5.42 | 4% | +0.44 | 52.4% (z +0.8) | +0.48 (z +1.2) | +6.2% (z +1.6) |
| under 4 games this season | 1534 | 10.1 | 6.09 | 23% | +0.39 | 52.5% (z +1.9) | +0.30 (z +1.5) | +3.6% (z +3.4) |
| beat our number by 8+ last game | 1300 | 11.0 | 6.07 | 20% | +0.26 | 51.4% (z +1.0) | -0.24 (z -1.1) | +2.4% (z +2.2) |
| under our number by 6+ last game | 724 | 11.0 | 6.22 | 11% | +0.28 | 51.4% (z +0.8) | +0.14 (z +0.5) | +2.0% (z +1.3) |
| hot: last 3 over season by 4+ ** | 776 | 10.7 | 6.23 | 12% | +0.43 | 52.3% (z +1.3) | +0.60 (z +2.0) | +3.6% (z +2.2) |
| cold: last 3 under season by 4+ | 427 | 11.6 | 6.49 | 7% | +0.95 | 52.9% (z +1.2) | -0.17 (z -0.4) | +1.1% (z +0.6) |
| key teammate out | 1923 | 9.7 | 5.84 | 28% | +0.35 | 51.8% (z +1.7) | +0.18 (z +1.0) | +5.0% (z +4.8) |
| listed (under 90% to play) ** | 653 | 10.4 | 5.89 | 10% | -0.41 | 46.9% (z -1.6) | -0.64 (z -2.1) | +6.6% (z +3.1) |
| weeks 1-3 | 864 | 10.5 | 6.27 | 13% | +0.36 | 52.8% (z +1.6) | +0.40 (z +1.4) | +2.5% (z +2.1) |
| weeks 4-9 | 2592 | 10.0 | 5.73 | 37% | +0.21 | 51.5% (z +1.5) | -0.11 (z -0.8) | +4.5% (z +5.1) |
| weeks 10-14 | 2016 | 9.8 | 5.71 | 29% | -0.17 | 48.8% (z -1.0) | -0.11 (z -0.6) | +4.1% (z +4.5) |
| weeks 15-18 | 1440 | 9.9 | 5.93 | 21% | +0.19 | 50.8% (z +0.6) | +0.12 (z +0.5) | +4.7% (z +4.2) |
| team eliminated late | 546 | 8.9 | 5.39 | 7% | +0.38 | 52.0% (z +1.0) | +0.37 (z +1.2) | +3.3% (z +1.8) |
| easy matchup (opp allows 10%+ more) | 1173 | 10.0 | 5.95 | 17% | -0.15 | 49.3% (z -0.5) | -0.06 (z -0.3) | +4.6% (z +4.0) |
| hard matchup (opp allows 10%+ less) | 1411 | 9.9 | 5.75 | 20% | +0.05 | 50.5% (z +0.4) | -0.02 (z -0.1) | +4.5% (z +3.9) |
| Sleeper 3+ above us ** | 1445 | 10.1 | 6.13 | 22% | +0.96 | 54.8% (z +3.8) | +0.79 (z +3.9) | +6.8% (z +4.1) |
| Sleeper 3+ below us | 252 | 8.5 | 4.68 | 3% | -0.11 | 48.4% (z -0.5) | -0.80 (z -2.0) | +42.3% (z +7.3) |
| return man (0.5+ return pts a game) | 1149 | 8.0 | 4.96 | 14% | +0.26 | 51.6% (z +1.1) | +0.07 (z +0.4) | +12.0% (z +8.1) |
| skill: weekly rank fresh | 6021 | 10.0 | 5.82 | 87% | +0.11 | 50.8% (z +1.1) | -0.00 (z -0.0) | +4.5% (z +8.3) |
| skill: weekly rank stale or missing | 891 | 9.8 | 5.94 | 13% | +0.26 | 50.5% (z +0.3) | +0.01 (z +0.0) | +2.2% (z +1.5) |
| role rising (snap slope up) | 1349 | 9.2 | 5.72 | 19% | +0.31 | 51.7% (z +1.2) | +0.20 (z +1.0) | +3.3% (z +2.8) |
| role falling (snap slope down) | 1213 | 9.2 | 5.56 | 17% | -0.15 | 49.0% (z -0.7) | -0.08 (z -0.4) | +6.1% (z +4.7) |
| skill: team QB under 8 starts | 989 | 9.0 | 5.49 | 13% | -0.46 | 47.2% (z -1.8) | -0.38 (z -1.6) | +6.9% (z +5.2) |

#### TE (rosterable rows)

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 2304 | 8.2 | 5.13 | 100% | +0.40 | 52.2% (z +2.1) | -0.00 (z -0.0) | +3.4% (z +3.9) |
| top half of starters | 576 | 11.5 | 6.02 | 29% | +0.46 | 53.0% (z +1.4) | +0.14 (z +0.4) | +4.3% (z +2.6) |
| starters | 1152 | 10.1 | 5.65 | 55% | +0.44 | 52.3% (z +1.6) | -0.02 (z -0.1) | +3.0% (z +2.7) |
| next group (bench/streamers) | 1152 | 6.4 | 4.62 | 45% | +0.32 | 52.1% (z +1.4) | +0.02 (z +0.1) | +3.9% (z +3.0) |
| home ** | 1147 | 8.3 | 5.23 | 51% | +0.49 | 53.6% (z +2.4) | +0.14 (z +0.7) | +3.2% (z +2.7) |
| away | 1157 | 8.1 | 5.03 | 49% | +0.07 | 50.8% (z +0.6) | -0.14 (z -0.7) | +3.6% (z +2.9) |
| favoured by 7+ ** | 370 | 9.1 | 5.21 | 16% | +0.88 | 55.9% (z +2.3) | +0.13 (z +0.4) | +2.5% (z +1.1) |
| favoured by under 7 | 866 | 8.4 | 5.41 | 40% | +0.40 | 51.4% (z +0.8) | +0.10 (z +0.4) | +2.6% (z +1.9) |
| underdog by under 7 | 799 | 7.8 | 5.05 | 34% | +0.37 | 52.6% (z +1.5) | +0.05 (z +0.2) | +3.9% (z +2.8) |
| underdog by 7+ | 269 | 7.9 | 4.38 | 10% | -0.05 | 48.7% (z -0.4) | -0.65 (z -1.8) | +6.1% (z +2.0) |
| implied under 18 | 258 | 7.4 | 4.75 | 10% | +0.35 | 52.3% (z +0.7) | -0.11 (z -0.3) | +3.4% (z +1.3) |
| implied 18-21 | 492 | 7.7 | 4.92 | 20% | +0.05 | 50.8% (z +0.4) | -0.22 (z -0.7) | +5.0% (z +2.7) |
| implied 21-24 | 649 | 7.9 | 5.01 | 28% | +0.33 | 51.5% (z +0.7) | -0.08 (z -0.3) | +2.8% (z +1.7) |
| implied 24-27 | 572 | 8.6 | 5.35 | 26% | +0.44 | 51.9% (z +0.9) | +0.12 (z +0.4) | +3.7% (z +2.3) |
| implied 27+ ** | 333 | 9.6 | 5.62 | 16% | +0.89 | 56.2% (z +2.3) | +0.35 (z +0.9) | +1.6% (z +0.7) |
| game total 49+ | 399 | 9.1 | 5.33 | 18% | +0.81 | 53.4% (z +1.3) | +0.24 (z +0.7) | +2.7% (z +1.3) |
| game total under 40 | 293 | 7.4 | 5.01 | 12% | +0.61 | 52.9% (z +1.0) | +0.11 (z +0.3) | +0.9% (z +0.4) |
| Thursday | 164 | 8.2 | 5.81 | 8% | +0.75 | 54.9% (z +1.2) | +1.00 (z +1.7) | +4.1% (z +1.6) |
| Monday | 173 | 8.2 | 5.04 | 7% | +1.03 | 55.5% (z +1.5) | +0.51 (z +1.1) | +0.5% (z +0.1) |
| night game (19:00+ ET) ** | 502 | 8.2 | 5.40 | 23% | +0.92 | 54.8% (z +2.2) | +0.68 (z +2.2) | +2.1% (z +1.2) |
| short rest (under 6 days) | 168 | 8.3 | 5.84 | 8% | +0.89 | 54.2% (z +1.1) | +1.01 (z +1.7) | +4.9% (z +2.0) |
| long rest (9-12 days) | 178 | 8.2 | 5.02 | 8% | +0.39 | 52.2% (z +0.6) | -0.29 (z -0.6) | -0.2% (z -0.1) |
| divisional | 796 | 8.3 | 5.05 | 34% | +0.10 | 51.1% (z +0.7) | -0.05 (z -0.2) | +4.6% (z +3.1) |
| dome or closed roof | 738 | 8.5 | 5.25 | 33% | +0.07 | 50.4% (z +0.2) | -0.09 (z -0.3) | +4.4% (z +3.3) |
| turf ** | 942 | 8.0 | 5.21 | 41% | +0.60 | 53.8% (z +2.4) | +0.22 (z +1.0) | +1.6% (z +1.4) |
| rookie | 193 | 8.3 | 4.99 | 8% | +0.63 | 53.9% (z +1.1) | +0.23 (z +0.5) | -0.2% (z -0.1) |
| 8+ seasons | 365 | 9.3 | 5.07 | 16% | +0.19 | 51.0% (z +0.4) | -0.49 (z -1.5) | +6.9% (z +2.9) |
| under 4 games this season | 482 | 7.9 | 5.03 | 20% | +0.40 | 51.5% (z +0.6) | -0.07 (z -0.2) | +3.9% (z +1.9) |
| beat our number by 8+ last game | 369 | 9.0 | 5.32 | 17% | +0.75 | 54.5% (z +1.7) | +0.28 (z +0.7) | +2.0% (z +0.9) |
| under our number by 6+ last game | 174 | 8.9 | 5.60 | 8% | -0.29 | 48.9% (z -0.3) | -0.01 (z -0.0) | +4.5% (z +1.4) |
| hot: last 3 over season by 4+ | 215 | 8.8 | 4.91 | 9% | +0.75 | 56.7% (z +2.0) | +0.14 (z +0.3) | +4.3% (z +1.2) |
| key teammate out | 618 | 8.1 | 5.43 | 28% | +0.75 | 53.9% (z +1.9) | +0.50 (z +1.7) | +1.5% (z +0.9) |
| weeks 1-3 | 288 | 7.8 | 4.80 | 12% | -0.24 | 47.9% (z -0.7) | -0.38 (z -1.0) | +7.2% (z +2.7) |
| weeks 4-9 ** | 864 | 8.1 | 5.39 | 39% | +1.06 | 55.6% (z +3.3) | +0.55 (z +2.3) | +1.0% (z +0.7) |
| weeks 10-14 | 672 | 8.4 | 5.00 | 28% | -0.15 | 48.7% (z -0.7) | -0.52 (z -1.9) | +5.4% (z +3.3) |
| weeks 15-18 | 480 | 8.5 | 5.06 | 21% | +0.51 | 53.8% (z +1.7) | -0.04 (z -0.1) | +3.0% (z +1.7) |
| team eliminated late | 178 | 8.3 | 5.12 | 8% | +0.12 | 50.6% (z +0.2) | -0.13 (z -0.3) | +0.4% (z +0.2) |
| easy matchup (opp allows 10%+ more) | 715 | 8.2 | 5.00 | 30% | +0.42 | 52.7% (z +1.5) | +0.19 (z +0.8) | +3.3% (z +2.1) |
| hard matchup (opp allows 10%+ less) | 700 | 8.1 | 4.95 | 29% | +0.38 | 52.7% (z +1.4) | -0.20 (z -0.8) | +3.7% (z +2.3) |
| Sleeper 3+ above us ** | 368 | 9.2 | 5.59 | 17% | +1.06 | 58.4% (z +3.4) | +0.71 (z +1.9) | +8.1% (z +2.3) |
| skill: weekly rank fresh | 2007 | 8.2 | 5.11 | 87% | +0.40 | 52.2% (z +2.0) | -0.03 (z -0.2) | +3.3% (z +3.6) |
| skill: weekly rank stale or missing | 297 | 8.2 | 5.32 | 13% | +0.38 | 52.2% (z +0.8) | +0.23 (z +0.6) | +4.0% (z +1.6) |
| role rising (snap slope up) | 477 | 7.8 | 5.31 | 21% | +0.42 | 52.6% (z +1.1) | +0.51 (z +1.6) | +1.2% (z +0.6) |
| role falling (snap slope down) | 417 | 7.8 | 4.94 | 17% | +0.06 | 50.6% (z +0.2) | -0.10 (z -0.3) | +4.3% (z +2.1) |
| skill: team QB under 8 starts | 336 | 7.4 | 4.86 | 14% | +0.76 | 54.2% (z +1.5) | +0.17 (z +0.5) | +1.8% (z +0.7) |

#### K (rosterable rows)

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 2180 | 8.0 | 3.71 | 100% | -0.27 | 48.0% (z -1.9) | -0.00 (z -0.0) | +1.1% (z +1.8) |
| top half of starters | 546 | 8.7 | 3.69 | 25% | -0.24 | 48.0% (z -0.9) | -0.17 (z -0.9) | +2.2% (z +2.1) |
| starters | 1092 | 8.4 | 3.75 | 51% | -0.09 | 49.4% (z -0.4) | +0.00 (z +0.0) | +1.6% (z +2.1) |
| next group (bench/streamers) ** | 1088 | 7.5 | 3.66 | 49% | -0.44 | 46.7% (z -2.2) | -0.00 (z -0.0) | +0.5% (z +0.6) |
| home | 1148 | 8.0 | 3.73 | 53% | -0.32 | 47.9% (z -1.4) | -0.04 (z -0.3) | +0.4% (z +0.4) |
| away | 1032 | 7.9 | 3.68 | 47% | -0.21 | 48.2% (z -1.2) | +0.04 (z +0.3) | +1.9% (z +2.1) |
| favoured by 7+ | 361 | 8.2 | 3.47 | 15% | +0.08 | 50.7% (z +0.3) | +0.30 (z +1.3) | +3.7% (z +1.9) |
| favoured by under 7 | 892 | 8.1 | 3.71 | 41% | -0.22 | 48.5% (z -0.9) | +0.10 (z +0.7) | +1.1% (z +1.2) |
| underdog by under 7 | 736 | 7.8 | 3.69 | 34% | -0.26 | 47.7% (z -1.3) | -0.19 (z -1.1) | -0.3% (z -0.3) |
| underdog by 7+ ** | 191 | 7.4 | 4.19 | 10% | -1.00 | 41.9% (z -2.3) | -0.31 (z -0.8) | +1.9% (z +0.9) |
| implied 18-21 | 459 | 7.6 | 3.77 | 21% | -0.15 | 49.2% (z -0.3) | +0.08 (z +0.3) | +0.7% (z +0.6) |
| implied 21-24 | 681 | 7.9 | 3.77 | 32% | -0.30 | 46.8% (z -1.6) | -0.13 (z -0.7) | +1.2% (z +1.1) |
| implied 24-27 | 586 | 8.3 | 3.66 | 27% | +0.01 | 50.0% (z +0.0) | +0.17 (z +0.9) | -0.2% (z -0.2) |
| implied 27+ | 326 | 8.3 | 3.45 | 14% | -0.40 | 46.9% (z -1.1) | -0.01 (z -0.0) | +4.9% (z +2.5) |
| game total 49+ ** | 410 | 8.2 | 3.64 | 18% | -0.76 | 43.4% (z -2.6) | -0.37 (z -1.7) | +2.3% (z +1.5) |
| game total under 40 | 197 | 7.7 | 3.43 | 8% | -0.03 | 49.2% (z -0.2) | +0.38 (z +1.3) | -2.0% (z -1.1) |
| Thursday ** | 176 | 8.0 | 3.54 | 8% | -0.84 | 40.9% (z -2.5) | -0.26 (z -0.8) | +3.0% (z +1.8) |
| Monday | 171 | 8.0 | 3.72 | 8% | -0.62 | 43.3% (z -1.8) | -0.38 (z -1.1) | +4.1% (z +2.2) |
| night game (19:00+ ET) | 494 | 8.0 | 3.64 | 22% | -0.55 | 45.7% (z -1.9) | -0.10 (z -0.5) | +3.0% (z +2.6) |
| short rest (under 6 days) ** | 173 | 8.0 | 3.54 | 8% | -0.96 | 39.9% (z -2.7) | -0.49 (z -1.5) | +4.4% (z +2.4) |
| after a bye (13+ days) | 151 | 7.9 | 3.55 | 7% | -0.55 | 45.7% (z -1.1) | -0.38 (z -1.0) | +0.2% (z +0.1) |
| long rest (9-12 days) | 173 | 8.1 | 3.87 | 8% | +0.19 | 52.0% (z +0.5) | +0.53 (z +1.5) | -4.1% (z -1.7) |
| divisional | 678 | 7.9 | 3.81 | 32% | -0.31 | 47.9% (z -1.1) | -0.06 (z -0.3) | +1.7% (z +1.7) |
| dome or closed roof | 790 | 8.4 | 3.93 | 38% | -0.16 | 48.9% (z -0.7) | -0.00 (z -0.0) | +0.4% (z +0.4) |
| turf | 950 | 8.1 | 3.80 | 45% | -0.19 | 48.8% (z -0.7) | +0.02 (z +0.1) | +0.9% (z +0.9) |
| under our number by 6+ last game | 151 | 7.9 | 3.99 | 7% | +0.14 | 52.3% (z +0.6) | +0.12 (z +0.3) | -4.3% (z -1.5) |
| weeks 1-3 | 288 | 8.1 | 3.75 | 13% | +0.01 | 50.0% (z +0.0) | +0.07 (z +0.2) | -0.5% (z -0.3) |
| weeks 4-9 ** | 863 | 8.0 | 3.68 | 39% | -0.42 | 45.9% (z -2.5) | -0.10 (z -0.7) | +1.6% (z +1.7) |
| weeks 10-14 | 669 | 7.9 | 3.79 | 31% | -0.25 | 48.6% (z -0.8) | +0.02 (z +0.1) | +0.5% (z +0.5) |
| weeks 15-18 | 360 | 7.9 | 3.58 | 16% | +0.04 | 50.6% (z +0.2) | +0.15 (z +0.7) | +2.3% (z +1.5) |
| K: long-range profile (top third) | 162 | 8.8 | 4.00 | 8% | +0.20 | 53.7% (z +0.9) | +0.36 (z +0.9) | +2.0% (z +1.4) |
| K: short profile (bottom third) | 215 | 7.5 | 3.61 | 10% | -0.24 | 47.4% (z -0.8) | -0.06 (z -0.2) | -4.9% (z -1.5) |
| DEF/K: opponent implied under 18 | 313 | 8.1 | 3.51 | 14% | +0.16 | 52.7% (z +1.0) | +0.47 (z +1.9) | +1.3% (z +0.8) |
| DEF/K: opponent implied 26+ ** | 354 | 7.8 | 3.94 | 17% | -0.84 | 44.4% (z -2.1) | -0.52 (z -2.1) | +0.4% (z +0.2) |

#### DEF (rosterable rows)

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 2184 | 7.4 | 5.05 | 100% | +0.02 | 50.1% (z +0.1) | +0.00 (z +0.0) | +2.4% (z +3.7) |
| top half of starters | 546 | 9.6 | 5.28 | 26% | -0.08 | 49.8% (z -0.1) | -0.31 (z -1.1) | +3.1% (z +2.3) |
| starters | 1092 | 8.8 | 5.38 | 53% | -0.01 | 50.0% (z +0.0) | -0.09 (z -0.5) | +3.0% (z +3.1) |
| next group (bench/streamers) | 1092 | 6.1 | 4.72 | 47% | +0.08 | 50.3% (z +0.2) | +0.09 (z +0.5) | +1.7% (z +1.9) |
| home | 1167 | 7.7 | 5.07 | 54% | -0.03 | 49.8% (z -0.1) | -0.07 (z -0.4) | +3.0% (z +3.1) |
| away | 1017 | 7.2 | 5.04 | 46% | +0.09 | 50.5% (z +0.3) | +0.08 (z +0.4) | +1.7% (z +1.7) |
| favoured by 7+ | 381 | 9.4 | 5.50 | 19% | +0.08 | 50.4% (z +0.2) | +0.24 (z +0.7) | +2.0% (z +1.1) |
| favoured by under 7 | 963 | 7.8 | 5.15 | 45% | +0.19 | 50.8% (z +0.5) | -0.03 (z -0.1) | +2.7% (z +2.7) |
| underdog by under 7 | 716 | 6.3 | 4.74 | 31% | -0.19 | 48.9% (z -0.6) | -0.06 (z -0.3) | +2.4% (z +2.1) |
| implied under 18 | 219 | 6.7 | 4.60 | 9% | -0.46 | 47.0% (z -0.9) | -0.69 (z -1.7) | +3.7% (z +2.3) |
| implied 18-21 | 495 | 6.9 | 4.85 | 22% | -0.21 | 49.1% (z -0.4) | -0.10 (z -0.4) | +2.0% (z +1.7) |
| implied 21-24 | 582 | 7.5 | 5.34 | 28% | +0.11 | 50.5% (z +0.3) | +0.21 (z +0.8) | +1.7% (z +1.3) |
| implied 24-27 | 561 | 7.8 | 5.11 | 26% | +0.30 | 51.2% (z +0.5) | -0.06 (z -0.2) | +2.8% (z +2.1) |
| implied 27+ | 327 | 8.1 | 5.04 | 15% | +0.25 | 51.4% (z +0.5) | +0.35 (z +1.0) | +2.7% (z +1.2) |
| game total 49+ | 242 | 6.0 | 4.57 | 10% | +0.41 | 53.3% (z +1.1) | +0.21 (z +0.6) | +5.4% (z +2.1) |
| game total under 40 | 328 | 8.8 | 5.19 | 15% | +0.09 | 50.9% (z +0.4) | -0.08 (z -0.3) | +2.5% (z +1.9) |
| Thursday ** | 153 | 7.6 | 4.67 | 6% | -0.64 | 41.8% (z -2.2) | -1.01 (z -2.2) | +11.1% (z +3.8) |
| Monday ** | 163 | 7.2 | 5.17 | 8% | +1.01 | 59.5% (z +2.9) | +0.85 (z +1.8) | -2.1% (z -1.0) |
| night game (19:00+ ET) | 448 | 7.3 | 4.85 | 20% | +0.12 | 51.6% (z +0.7) | +0.05 (z +0.2) | +3.6% (z +2.4) |
| short rest (under 6 days) | 157 | 7.7 | 4.89 | 7% | -0.50 | 43.3% (z -1.8) | -0.71 (z -1.5) | +8.3% (z +3.1) |
| after a bye (13+ days) | 156 | 7.7 | 4.96 | 7% | +0.81 | 55.8% (z +1.4) | +0.77 (z +1.6) | -1.7% (z -0.7) |
| long rest (9-12 days) | 174 | 7.4 | 5.22 | 8% | +0.55 | 54.0% (z +1.1) | +0.36 (z +0.7) | -4.2% (z -1.7) |
| divisional | 685 | 7.5 | 5.17 | 32% | +0.09 | 50.7% (z +0.4) | +0.15 (z +0.7) | +1.6% (z +1.5) |
| dome or closed roof | 617 | 7.1 | 5.09 | 28% | -0.20 | 48.6% (z -0.7) | +0.08 (z +0.3) | +3.6% (z +2.7) |
| turf | 854 | 7.3 | 5.21 | 40% | -0.09 | 49.5% (z -0.3) | +0.14 (z +0.6) | +3.0% (z +2.8) |
| beat our number by 8+ last game | 274 | 7.4 | 4.87 | 12% | +0.49 | 53.3% (z +1.1) | +0.37 (z +1.0) | +1.9% (z +1.0) |
| under our number by 6+ last game | 222 | 7.3 | 5.13 | 10% | +0.06 | 50.0% (z +0.0) | +0.28 (z +0.6) | +2.4% (z +1.1) |
| weeks 1-3 | 288 | 7.4 | 5.30 | 14% | -0.05 | 49.3% (z -0.3) | +0.15 (z +0.4) | +2.4% (z +1.4) |
| weeks 4-9 | 864 | 7.2 | 4.99 | 39% | +0.11 | 50.7% (z +0.4) | +0.02 (z +0.1) | +2.5% (z +2.5) |
| weeks 10-14 | 672 | 7.4 | 4.89 | 30% | -0.08 | 49.7% (z -0.2) | -0.02 (z -0.1) | +3.5% (z +2.9) |
| weeks 15-18 | 360 | 8.0 | 5.30 | 17% | +0.01 | 50.3% (z +0.1) | -0.13 (z -0.4) | +0.2% (z +0.1) |
| DEF/K: opponent implied under 18 | 353 | 10.1 | 5.29 | 17% | +0.09 | 50.4% (z +0.2) | -0.12 (z -0.3) | +1.9% (z +1.2) |

### All rows, flagged segments only


#### QB

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 2953 | 15.0 | 7.89 | 100% | -0.25 | 49.0% (z -1.1) | -0.00 (z -0.0) | +1.1% (z +1.2) |
| the rest ** | 769 | 6.2 | 6.70 | 22% | -0.40 | 47.9% (z -1.2) | +1.47 (z +4.3) | -5.1% (z -1.8) |
| Monday ** | 215 | 16.5 | 7.62 | 7% | -1.82 | 40.9% (z -2.6) | -1.93 (z -2.8) | +6.9% (z +2.3) |
| first game back from absence ** | 321 | 3.3 | 6.05 | 8% | -0.47 | 43.9% (z -2.2) | +2.27 (z +4.6) | -15.2% (z -2.7) |
| missed a game recently ** | 321 | 3.3 | 6.05 | 8% | -0.47 | 43.9% (z -2.2) | +2.27 (z +4.6) | -15.2% (z -2.7) |
| hot: last 3 over season by 4+ ** | 889 | 14.4 | 7.34 | 28% | -0.63 | 45.3% (z -2.8) | -0.21 (z -0.6) | -1.1% (z -0.6) |
| listed (under 90% to play) ** | 460 | 3.5 | 6.06 | 12% | -0.47 | 44.8% (z -2.2) | +2.26 (z +5.5) | -15.8% (z -3.2) |
| Sleeper 3+ above us ** | 731 | 12.3 | 8.63 | 27% | +2.19 | 57.9% (z +4.2) | +2.08 (z +4.8) | +0.7% (z +0.2) |
| Sleeper 3+ below us ** | 200 | 20.2 | 9.22 | 8% | -1.45 | 47.0% (z -0.8) | -2.08 (z -2.5) | +14.8% (z +2.3) |
| QB: not sure starter (under 80%) ** | 402 | 1.7 | 5.59 | 10% | -0.51 | 44.0% (z -2.3) | +2.73 (z +6.5) | -18.9% (z -3.3) |

#### RB

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 7308 | 7.5 | 4.67 | 100% | +0.00 | 49.8% (z -0.3) | -0.00 (z -0.0) | +1.5% (z +3.0) |
| first game back from absence ** | 769 | 3.1 | 3.04 | 7% | +0.00 | 44.6% (z -2.9) | -0.14 (z -0.8) | -1.9% (z -0.9) |
| missed a game recently ** | 769 | 3.1 | 3.04 | 7% | +0.00 | 44.6% (z -2.9) | -0.14 (z -0.8) | -1.9% (z -0.9) |
| key teammate out ** | 2119 | 7.3 | 4.74 | 29% | +0.20 | 51.8% (z +1.8) | +0.30 (z +2.2) | +0.0% (z +0.0) |
| easy matchup (opp allows 10%+ more) ** | 1504 | 7.9 | 5.21 | 23% | +0.17 | 51.1% (z +0.9) | +0.38 (z +2.1) | -0.6% (z -0.6) |
| Sleeper 3+ above us ** | 993 | 9.3 | 6.20 | 18% | +1.84 | 60.0% (z +6.6) | +1.70 (z +6.7) | +1.5% (z +0.7) |
| Sleeper 3+ below us ** | 150 | 7.6 | 4.83 | 2% | -1.46 | 36.0% (z -3.6) | -2.38 (z -4.6) | +3.2% (z +0.5) |
| return man (0.5+ return pts a game) ** | 1883 | 5.3 | 4.21 | 23% | +0.56 | 54.6% (z +4.1) | +0.55 (z +3.9) | +0.6% (z +0.5) |

#### WR

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 11900 | 6.8 | 4.70 | 100% | +0.00 | 49.8% (z -0.3) | +0.00 (z +0.0) | +6.0% (z +13.3) |
| away ** | 5938 | 6.8 | 4.65 | 49% | -0.05 | 48.4% (z -2.4) | -0.12 (z -1.4) | +6.5% (z +10.5) |
| game total under 40 ** | 1550 | 5.8 | 4.15 | 11% | -0.01 | 49.3% (z -0.5) | -0.31 (z -2.0) | +10.1% (z +7.5) |
| Monday ** | 862 | 7.1 | 4.35 | 7% | -0.14 | 47.9% (z -1.1) | -0.55 (z -2.5) | +9.0% (z +4.9) |
| long rest (9-12 days) ** | 938 | 7.1 | 4.67 | 8% | -0.21 | 46.6% (z -2.0) | -0.51 (z -2.2) | +7.0% (z +4.4) |
| dome or closed roof ** | 3656 | 7.2 | 4.94 | 32% | +0.23 | 51.6% (z +1.8) | +0.27 (z +2.2) | +4.8% (z +6.5) |
| wind 15+ ** | 689 | 6.5 | 4.24 | 5% | -0.32 | 45.1% (z -2.2) | -0.88 (z -3.3) | +11.5% (z +4.5) |
| rookie ** | 1582 | 5.7 | 4.59 | 13% | +0.17 | 51.5% (z +1.2) | +0.41 (z +2.5) | +4.2% (z +3.4) |
| first game back from absence ** | 1304 | 3.1 | 3.26 | 8% | -0.04 | 45.1% (z -3.5) | -0.05 (z -0.3) | +11.1% (z +5.1) |
| missed a game recently ** | 1304 | 3.1 | 3.26 | 8% | -0.04 | 45.1% (z -3.5) | -0.05 (z -0.3) | +11.1% (z +5.1) |
| Sleeper 3+ above us ** | 2288 | 7.4 | 5.35 | 22% | +0.87 | 55.9% (z +5.6) | +0.89 (z +5.9) | +10.8% (z +7.1) |
| Sleeper 3+ below us ** | 353 | 7.2 | 4.07 | 3% | -0.37 | 45.9% (z -1.6) | -1.12 (z -3.7) | +40.3% (z +7.9) |
| return man (0.5+ return pts a game) ** | 2566 | 5.1 | 3.88 | 18% | +0.23 | 52.2% (z +2.2) | -0.02 (z -0.2) | +10.9% (z +10.2) |

#### TE

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 5414 | 4.7 | 3.71 | 100% | +0.00 | 49.1% (z -1.2) | +0.00 (z +0.0) | +5.1% (z +7.1) |
| the rest ** | 3110 | 2.2 | 2.65 | 41% | -0.05 | 46.8% (z -3.5) | -0.15 (z -2.1) | +7.6% (z +6.3) |
| wind 15+ ** | 311 | 4.5 | 3.32 | 5% | -0.26 | 43.7% (z -2.1) | -0.58 (z -2.0) | +15.9% (z +4.4) |
| rookie ** | 576 | 4.2 | 3.65 | 10% | +0.38 | 53.3% (z +1.6) | +0.48 (z +2.3) | +1.6% (z +0.7) |
| new team this season ** | 240 | 2.7 | 2.52 | 3% | -0.43 | 38.3% (z -3.6) | -0.71 (z -3.1) | +9.6% (z +2.1) |
| first game back from absence ** | 798 | 2.0 | 2.25 | 9% | -0.12 | 39.2% (z -6.2) | -0.48 (z -3.8) | +6.4% (z +2.3) |
| missed a game recently ** | 798 | 2.0 | 2.25 | 9% | -0.12 | 39.2% (z -6.2) | -0.48 (z -3.8) | +6.4% (z +2.3) |
| under 4 games this season ** | 1605 | 3.6 | 3.20 | 26% | -0.11 | 45.0% (z -3.8) | -0.16 (z -1.3) | +6.5% (z +4.4) |
| beat our number by 8+ last game ** | 498 | 7.5 | 4.89 | 12% | +0.61 | 54.6% (z +2.1) | +0.53 (z +1.8) | +1.7% (z +0.8) |
| key teammate out ** | 1626 | 4.4 | 3.79 | 31% | +0.19 | 51.4% (z +1.1) | +0.36 (z +2.6) | +2.8% (z +2.1) |
| weeks 1-3 ** | 667 | 4.7 | 3.63 | 12% | -0.36 | 44.5% (z -2.7) | -0.32 (z -1.6) | +9.1% (z +4.0) |
| weeks 4-9 ** | 2014 | 4.7 | 3.86 | 39% | +0.17 | 51.2% (z +1.1) | +0.33 (z +2.7) | +3.0% (z +2.8) |
| weeks 10-14 ** | 1544 | 4.8 | 3.52 | 27% | -0.07 | 47.2% (z -2.2) | -0.34 (z -2.5) | +6.3% (z +4.7) |
| Sleeper 3+ above us ** | 715 | 5.9 | 4.68 | 17% | +1.16 | 60.6% (z +5.8) | +1.06 (z +4.6) | +8.4% (z +2.9) |

#### K

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 2594 | 7.7 | 3.69 | 100% | -0.27 | 48.0% (z -2.2) | -0.00 (z -0.0) | +0.7% (z +1.3) |
| next group (bench/streamers) ** | 1088 | 7.5 | 3.66 | 42% | -0.44 | 46.7% (z -2.2) | -0.05 (z -0.3) | +0.5% (z +0.6) |
| underdog by 7+ ** | 359 | 6.8 | 3.91 | 15% | -0.98 | 42.6% (z -2.8) | -0.33 (z -1.3) | +2.8% (z +1.8) |
| implied under 18 ** | 337 | 6.6 | 3.71 | 13% | -0.65 | 44.2% (z -2.1) | -0.13 (z -0.5) | +0.3% (z +0.2) |
| game total 49+ ** | 424 | 8.2 | 3.62 | 16% | -0.76 | 43.4% (z -2.7) | -0.41 (z -1.9) | +1.9% (z +1.2) |
| Thursday ** | 197 | 7.9 | 3.67 | 8% | -0.82 | 42.6% (z -2.0) | -0.08 (z -0.3) | +2.4% (z +1.5) |
| short rest (under 6 days) ** | 198 | 7.8 | 3.67 | 8% | -0.84 | 41.4% (z -2.4) | -0.33 (z -1.0) | +3.7% (z +2.2) |
| weeks 4-9 ** | 1004 | 7.8 | 3.69 | 39% | -0.44 | 45.9% (z -2.7) | -0.12 (z -0.9) | +0.9% (z +1.0) |
| team eliminated late ** | 173 | 6.9 | 3.75 | 7% | -0.95 | 39.9% (z -2.8) | -0.31 (z -0.9) | +1.2% (z +0.6) |
| DEF/K: opponent implied 26+ ** | 468 | 7.4 | 3.82 | 19% | -0.88 | 44.0% (z -2.6) | -0.53 (z -2.5) | +0.5% (z +0.3) |

#### DEF

| Segment | Rows | Served | MAE | MAE share | Median miss | Above our number (z v 50%) | Mean miss v position (z) | Our edge over Sleeper's line (z) |
|---|---|---|---|---|---|---|---|---|
| all | 2716 | 6.8 | 4.93 | 100% | -0.04 | 49.9% (z -0.2) | -0.00 (z -0.0) | +2.6% (z +4.4) |
| implied under 18 ** | 347 | 5.8 | 4.57 | 12% | -0.73 | 45.2% (z -1.8) | -0.78 (z -2.5) | +3.8% (z +2.9) |
| Thursday ** | 208 | 6.7 | 4.56 | 7% | -0.82 | 41.3% (z -2.7) | -0.85 (z -2.3) | +10.9% (z +4.3) |
| Monday ** | 208 | 6.6 | 5.14 | 8% | +1.01 | 58.7% (z +2.8) | +0.93 (z +2.2) | -1.7% (z -0.8) |
| short rest (under 6 days) ** | 210 | 6.8 | 4.71 | 7% | -0.63 | 42.9% (z -2.3) | -0.61 (z -1.6) | +8.8% (z +3.7) |
| team eliminated late ** | 189 | 6.1 | 4.71 | 7% | -1.37 | 43.4% (z -1.8) | -1.44 (z -3.6) | +1.7% (z +0.8) |
| Sleeper 3+ above us ** | 160 | 6.9 | 5.62 | 7% | +0.25 | 50.6% (z +0.2) | +1.29 (z +2.2) | +9.8% (z +2.1) |

## Reproduce

```
git show d5ba8d2:wf/<POS>.json.gz > $SO_WF/<POS>.json.gz      # RB, WR, TE
SO_OUT=... SO_WF=... python3 scripts/research_starters_over.py frame
GH_FRAME=$SO_OUT/frame.pkl python3 scripts/research_gap_hunt.py segments [rosterable]
GH_FRAME=... python3 scripts/research_gap_hunt.py carry | flex | register | score
```
