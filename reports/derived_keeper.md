# Derived keeper values (derivation series, job 6)

Research only: nothing live changed, no switch touched. Protocol: `reports/derivation_protocol.md`. Registry:
`reports/registry/derive_keeper_bars_20261229.jsonl` (one primary per value, registered at ffb2bcd6 before any
score; every variant below has a result line). Harness: `scripts/dev/keeperbars/inputs.py` (`prep`, `score`,
`table`; numpy; never imported at runtime). All arms are deterministic linear fits or replays: seed count 1.

Owner decisions followed: 22 Dec 2026 "Every metric and dimension we use needs to show how it was derived"; 23 Dec
"Our thumb sucking value can't be what we use. It must be derived from data."; 24 Dec "Equal season, veto only if
clearly worse (Recommended)"; 25 Dec "Keep seasons equal (Recommended)" and "Adopt as written (Recommended)".

Docs note: `CLAUDE.md` still says "no dynasty or expert rank (owner, 5 Dec 2026)" for the WR prospect model;
`.claude/rules/keepers.md` records the later rule (owner, 7 Dec 2026: "Include it then. Everywhere it helps") and
the live WR parameters read `dyn_l` / `dyn_na`. `DYN_CAP` and `DYN_MAX_AGE` are derived here for WR as live. Neither
doc was changed.

## Results (task 1: the model inputs)

Miss size is the MAE of next-season points (Weeks 1-14), held out: each target season is predicted by a fit on
earlier target seasons only, on identical rows for every grid value. Today's value is the control and scores
exactly 0 (asserted in `inputs.json` for every idea). "Nested" is the walk-forward comparison: each season scored
at the value the seasons before it picked. z is paired, seasons equal; pick-right is the share of close pairs
(same position and season, within 10% on today's projection) ordered right.

| Value | Today | Nested pick (all seasons, for 2027) | Picked for each scored season | Pooled optimum (95% bootstrap) | Plateau centre | Pooled z (nested) | Targeted z (rows) | Season z (nested) | MAE today -> nested | Pick-right today -> derived | Expected realised | Verdict |
|---|---|---|---|---|---|---:|---:|---|---|---|---:|---|
| `ROOKIE_COMP_PICK` (WR) | 100 | 230 | 2024: 128, 2025: 100, 2026: 32 | 230 (32 to 260, the whole grid) | 160 | -1.06 | -0.91 (37) | 2024 -1.50, 2025 0.00, 2026 -0.69 | 29.66 -> 29.78 | 53.0% -> 53.6% (657 pairs) | -0.06% | DERIVED differs (230) but fails the sound path (pooled z under -1): today's 100 stands, inside the plateau |
| `UNDRAFTED_PICK` (WR, TE) | 260 | 170 | 2024: 144, 2025: 128, 2026: 170 | 170 (128 to 600, the whole grid) | 225 | -0.22 | -3.81 (116) | 2024 +1.11, 2025 -1.29, 2026 -0.06 | 25.43 -> 25.44 | 53.4% -> 54.1% (833 pairs) | -0.01% | DERIVED differs (170) but fails the sound path (worse on undrafted rows): today's 260 stands, inside the plateau |
| `DYN_CAP` WR | 140 | 140 | 2024: uncapped, 2025: 140, 2026: 140 | 140 (60 to uncapped) | 147.5 | -2.39 (2024's uncapped pick) | -2.68 (57) | 2024 -2.39, 2025 0.00, 2026 0.00 | 29.66 -> 29.74 | 53.0% -> 53.0% | 0 | DERIVED equals today's (140 is the pooled optimum and the most-picked bootstrap value, 24.5%) |
| `DYN_MAX_AGE` (WR) | 45 days | 365 (registered grid edge); 730 with the grid extended | 2024: 365, 2025: 365, 2026: 365 | 365 (365 to 365); 730 extended | 365 | +3.15 | +0.96 (170) | 2024 +3.26, 2025 +0.74, 2026 +1.47 | 31.17 -> 30.12 | 52.7% -> 51.9% (675 pairs) | +2.34% | DERIVED differs: a stale rank beats the fill at every age tested, to 730 days. 45 is not supported. See the section for which number to wire |
| `RELEVANT_PPG` (multiplier of the bars) | 1.0 | 0.875 | 2023-26: 1.25 each | 0.875 (0.625 to 1.5) | 0.9375 | -0.08 | -0.11 (88) | 2023 +1.29, 2024 -1.32, 2025 +1.16, 2026 -1.31 | 49.36 -> 49.37 | 52.8% -> 52.8% (4,961 pairs) | 0.00% | DERIVED differs (0.875: QB 8.75, RB 5.25, WR 5.25, TE 4.375); passes the sound path; flat curve, today's inside the plateau |
| `MARKET_MIN_TRADES`, `MARKET_BOUNDS` | 2, (0.75, 1.5) | - | - | - | - | - | - | - | - | - | - | NOT DERIVABLE: 3 pick-only trades in four league seasons (registered floor 30) |

Cells: WR first- and second-year rows 321 (78, 80, 84, 79 for targets 2023-26); WR + TE 484; carryover held-out rows
1,253 (targets 2022-26). Thin (under 300 player-seasons): every targeted subset, the TE cell (163) and the RB
research fit (220).

Not rederived here (recorded in the registry as `recorded / not_rederived`; result lines are task 3's): `STASH_GAIN_1/2`
3.0 / 6.0 (owner, 23 Dec 2026: "Build with 3.0 / 6.0 (Recommended)"), `FA_ROUND` 7 and the cost rule (league rule),
list lengths (owner, 27 Dec 2026), `POSSIBLE_P` 0.35 (owner, 23 Dec 2026).

## How it was scored

- **Prospect harness** (`ROOKIE_COMP_PICK`, `UNDRAFTED_PICK`, `DYN_CAP`, `DYN_MAX_AGE`): `keepers_fit.prospect_rows`
  builds the rows once; each grid value is monkey-patched on `keepers` and the one input it feeds is recomputed with
  keepers' own function (`rookie_competition`, `prospect_features`' capital, `dynasty_features`); `fit_prospect` is
  refitted on target seasons before t and scored on target season t (2023-26). Nested seasons 2024, 2025, 2026; 2023
  is in the pooled curve and the pick for 2024.
- **Carryover harness** (`RELEVANT_PPG`): `keepers_fit.pairs` rebuilt with the bar patched, `fit_carryover` on
  targets before t, scored on a fixed held-out set for t = 2022-26. Nested seasons 2023-26.
- **Three readings**: the nested pick; the pooled optimum with a 2,000-draw bootstrap over players (seasons equal);
  the plateau centre (median of grid values within 1 SE of the best). An optimum on a grid edge extends the grid,
  then the optimum's neighbours are refined at half the step.
- **Verdict**: `protocol.verdict` on the nested per-season comparisons with the targeted-rows subset, seasons equal,
  current 2026, the registry entry passed (saved per primary in `inputs.json`, key `nested.verdict`). The same check
  on the all-season value held fixed (in sample) is beside it as `fixed_in_sample`.
- **Pick-right**: close pairs as above, and the keep call (projection above replacement less the pick's value against
  the realised sign) at rounds 7 and 10 for prospects, at the player's own league round for the carryover.

Data read: the shared `.cache` offline (Sleeper stat lines 2020-26, nflverse rosters and games, the league's
drafts and transactions). Three gaps were filled in the scratch folder, never in the shared cache: Week 1 stat lines
of 2020-25 (missing from the cache; fetched from Sleeper's public stats endpoint); DynastyProcess's dated archive
of FantasyPros dynasty pages (`db_fpecr.csv.gz`, 307 weekly scrapes to Aug 2025) plus the 22 committed versions of
its live file to Jan 2026 (328 dated scrapes in all; the dated archive reproduces the packed season-end ranks the
model trains on exactly, match 1.0); and the 2023-25 league rosters, whose weekly matchups are not cached, read as
"drafted that season or added in a completed transaction".

## ROOKIE_COMP_PICK (100)

**Inventory.** Decides which same-position rookies a team drafts count as competition for a young WR (the `comp`
input, weight exp(-pick / 64) each). Read at `keepers.py:559` (definition), `:696` (`rookie_competition`),
`season_state.py:183` (`drafted_weights` at the off-season), `tests/test_season_rollover.py:244`. A wrong value
costs at most 0.16 points of MAE in 27.9 (0.6%) across the whole grid, on the 12% of WR rows whose `comp` moves.

**Result.** MAE: nested 29.66 -> 29.78 (worse, z -1.06); pick-right 53.0% -> 53.6% at 230; keep calls 94.7% -> 95.0%
(round 7) and 93.5% unchanged (round 10). The curve is flat from 80 to 260 (27.83 to 27.88) with a bump at 48-64
(28.0) and a second low at 32 (27.85). Each season picks a different value (128, 100, 32), so the walk-forward pick
does not generalise: pooled z -1.06, targeted rows -0.91 (37 rows). In sample the all-season value 230 is +0.03
points (z +0.45) with 2023 clearly worse (z -2.20). Bootstrap: 32 wins 40% of draws, 128 11%, 200 10%, today's 100
9%.

| Cutoff | 32 | 48 | 64 | 80 | 100 | 128 | 160 | 180 | 200 | 230 | 260 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MAE | 27.85 | 27.98 | 28.02 | 27.88 | 27.86 | 27.85 | 27.85 | 27.85 | 27.83 | 27.83 | 27.83 |
| z vs today | +0.08 | -0.93 | -1.40 | -0.29 | 0 | +0.21 | +0.16 | +0.17 | +0.42 | +0.45 | +0.42 |
| Pick-right | 53.4% | 51.3% | 50.2% | 52.2% | 53.0% | 54.8% | 53.6% | 53.6% | 54.2% | 53.6% | 54.3% |

**Reading.** The three readings are 230 (nested, all seasons), 230 (pooled optimum, interval the whole grid) and
160 (plateau centre). Today's 100 sits inside the plateau, 0.03 points from the best. The data do not separate any
cutoff from 80 up; they say only that 48-64 is worse. Verdict: derived 230, not adopted (sound path fails on the
pooled z); today's stands. 260 is past the last draft slot, so "every drafted rookie" is the natural upper edge.

**Diagnostic `decay_grid`** (cutoff 230): decay 128 is 0.08 points better than 64 (z +0.83), 32 is 0.12 worse
(z -1.27), 16 is 0.31 worse (z -1.82), flat weight 0.11 worse (z -0.53). Not adoptable; the decay 64 was never a
registered primary. Worth a registered test of its own only with the cutoff: together they are one shape.

## UNDRAFTED_PICK (260)

**Inventory.** The draft slot an undrafted player's log capital reads (not the league's round 7, `FA_ROUND`). Read
at `keepers.py:555` (definition) and `:589` (`prospect_features`). 153 of the 484 held-out WR/TE rows are undrafted.
A wrong value costs at most 0.04 points of MAE in 24.6 (0.16%) between 128 and 600.

**Result.** MAE: nested 25.43 -> 25.44 (z -0.22); pick-right 53.4% -> 54.1% at 170; keep calls unchanged (95.3%,
94.4%). The curve is flat over the whole grid, extended down to 128 and up to 600 (24.597 to 24.637). The
walk-forward picks (144, 128, 170) lower the slot, which helps drafted rows slightly and hurts the undrafted rows
it is about: targeted z -3.81 on 116 rows (13.35 -> 13.83). In sample at 170: pooled z +0.30, targeted z -4.24.

| Slot | 128 | 160 | 170 | 200 | 225 | 260 | 300 | 350 | 450 | 600 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MAE | 24.606 | 24.597 | 24.597 | 24.601 | 24.604 | 24.608 | 24.615 | 24.622 | 24.629 | 24.637 |
| z vs today | +0.03 | +0.26 | +0.30 | +0.33 | +0.35 | 0 | -0.68 | -0.67 | -0.60 | -0.59 |

**Reading.** 170 (nested), 170 (pooled optimum, interval 128 to 600: no information), 225 (plateau centre, the
plateau being the whole grid). Today's 260 is inside all of them. Verdict: derived 170, not adopted (fails the
targeted rows); today's stands. By position the optima are WR 600 and TE 160, neither over 2 SE from the pooled one
(z 0.51 and 0.14): one value.

**Diagnostic `undrafted_flag`** (capital at 260 plus an undrafted 0/1 input): 0.04 points worse (z -1.61). No
case for the model change.

## DYN_CAP (WR 140; RB 100 and TE 50 unread)

**Inventory.** The cap inside the log dynasty rank and the rank an unranked WR reads. Read at `keepers.py:556`
(definition) and `:598-600` (`dynasty_features`); `tests/test_keepers.py:450-451`; research copies at
`prospect_breakout.py:52` and `research_prospect_profile.py:359`. Only WR feeds a served number (`PROSPECT_EXTRA`
is WR only). A wrong value costs up to 0.27 points of MAE in 27.9 (1.0%) at 60; 240 of the 321 held-out rows are
ranked beyond 60 or unranked.

**Result.** MAE at today's 140 is the lowest on the grid (27.858); pick-right and keep calls are the same because
the derived value is today's. The curve falls from 60 (28.13) to 140 and rises again to 250 (27.96) and uncapped
(27.95). Refined at half the step: 130 is 27.863 and 155 is 27.869. Walk forward, 2024 picked uncapped from 2023
alone and was clearly worse for it (z -2.39); 2025 and 2026 both picked 140. Bootstrap: 140 wins 24.5% of draws,
130 20%, 155 13%; interval 60 to uncapped.

| Cap | 60 | 80 | 100 | 120 | 130 | 140 | 155 | 170 | 200 | 250 | uncapped |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MAE | 28.13 | 28.07 | 27.95 | 27.88 | 27.86 | 27.86 | 27.87 | 27.89 | 27.91 | 27.96 | 27.95 |
| z vs today | -1.63 | -1.74 | -1.14 | -0.70 | -0.29 | 0 | -0.49 | -0.82 | -0.77 | -1.15 | -1.20 |

**Reading.** 140 (nested, all seasons), 140 (pooled optimum), 147.5 (plateau centre, plateau 120 to 200). Verdict:
DERIVED equals today's. This is a derived 140, not a kept one: it is the interior minimum of a curve that falls on
both sides.

**Diagnostic `rb_te_research_fit`** (the rank added to an RB and a TE fit; nothing live reads it; both cells thin):
- RB (220 rows): the rank itself is worth 1.42 points of MAE (4.2%, z +4.09) over the RB prospect fit without it.
  Cap: 80 and 100 tie (32.44, 32.45); 140 and beyond are worse (z -2.4 to -3.1). Today's 100 fits.
- TE (163 rows): the rank is worth 0.21 points (1.1%, z +0.91). Cap: 80 and uncapped are best (17.81); today's 50 is
  0.16 worse and 60 already beats it (z +3.54).
- The RB number is a lead, not a result: RB keeps the carryover, so it needs its own registered test against the
  carryover, on above-replacement error, before the rank is read at RB.

## DYN_MAX_AGE (45 days)

**Inventory.** A dynasty page older than this reads the fill (the training mean) for every WR. Read at
`keepers.py:558` (definition), `:645` (`load_dynasty`, each position page on its own), `keepers_fit.py:623`
(`pack_dynasty`, the training pack), `tests/test_keepers.py:456, 563`. It only bites when the weekly scrape breaks
for over 45 days. Then it costs 2.9 points of MAE in 28.2 (10%) on young WRs: that is the gap between a 45-day-old
rank and the fill.

**Result.** MAE: nested 31.17 -> 30.12 (3.4% better, z +3.15; 2024 +3.26, 2025 +0.74, 2026 +1.47); pick-right
52.7% -> 51.9% (-0.8 points on 675 pairs); keep calls 93.8% unchanged (round 7), 92.4% -> 93.3% (round 10);
above-replacement error unchanged (z -0.02). `protocol.verdict`: adopt, 2-SE path, no season guard; expected
realised +2.34%.

The policy scored is "rank if its age is at most A, else the fill", over the registered ages as equally likely
scenarios; the nested pick is the largest age up to which the stale rank still beats the fill on earlier seasons.
It never loses:

| Age of the rank (days) | 0 | 14 | 30 | 45 | 60 | 90 | 120 | 180 | 270 | 330 | 365 | 540 | 730 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MAE with the stale rank | 27.86 | 28.09 | 28.08 | 28.21 | 28.21 | 28.25 | 28.37 | 28.32 | 28.25 | 28.16 | 29.26 | 29.52 | 29.76 |
| Beats the fill (31.15) by | 3.29 | 3.06 | 3.07 | 2.94 | 2.94 | 2.90 | 2.78 | 2.83 | 2.90 | 2.99 | 1.89 | 1.63 | 1.39 |
| z | +5.4 | +5.1 | +5.1 | +5.0 | +5.1 | +4.8 | +4.6 | +4.8 | +5.1 | +5.0 | +3.1 | +3.1 | +2.6 |
| Share of held-out WRs ranked | 70% | 70% | 71% | 64% | 71% | 70% | 70% | 72% | 67% | 45% | 35% | 35% | 0% |
| Beats "everyone unranked" (29.76) by | 1.90 | 1.67 | 1.68 | 1.56 | 1.55 | 1.51 | 1.39 | 1.44 | 1.51 | 1.60 | 0.50 | 0.24 | 0 |
| z | +2.3 | +2.1 | +2.1 | +2.0 | +2.0 | +1.9 | +1.8 | +1.8 | +2.1 | +2.4 | +0.8 | +0.5 | 0 |

**Reading.**
- By the registered rule the crossing is not inside the data: the stale rank beats the fill at 365 days (the
  registered edge, picked by every nested season) and still at 730 with the grid extended (picked by every nested
  season again, pooled z +3.25, seasons +3.42, +1.10, +1.20). At 730 days no held-out WR is ranked, so the grid cannot
  go further.
- The diagnostic `all_unranked_reference` (registered `primary=False` after the primary's first run, before its own
  score) explains the tail: reading every WR as unranked beats the fill by 1.39 points (z +2.63). Next-season points
  are skewed, so MAE rewards the lower reading (mean projection 43.8 against 53.4 at the fill; the outcome mean is
  53.3). From 365 days on, most of what beats the fill is that, not the rank.
- The rank itself holds its full value to 330 days (within 0.3 points of the season-end rank, and 1.5 to 1.6 points
  better than "unranked", z about +2) and loses it between 330 and 365, when rookies drop off the page (share ranked
  45% -> 35%, the gain over "unranked" 1.60 -> 0.50, z +0.8).
- So: 45 is wrong by a wide margin. The registered rule gives 365 on the registered grid and "no limit" when
  extended; the age at which the rank still carries information beyond a lower reading is 330 days. Proposed for
  wiring: **330** (the last tested age at which the rank beats both references), behind a switch, off. Whether a
  missing page should read "unranked" instead of the fill is a model change, not this constant: a registered job of
  its own.
- Cost of the choice between 330 and 365: none in practice (both only matter after a scrape outage of 11 months).
  Cost of today's 45: 2.9 points of MAE on young WRs for as long as an outage runs past 45 days.

## RELEVANT_PPG (QB 10, RB 6, WR 6, TE 5; K 5, DEF 4 recorded)

**Inventory.** The points-a-game bar a player-season needs (with 4+ games) to be a carryover training pair. The
only reader that reaches a served number is `keepers_fit.py:192` (`pairs`, the offline fit behind
`data/keepers_params.json`); defined at `keepers.py:47`. Research scripts use it as a held-out row filter
(`research_keeper_fewgames.py:44`, `scripts/dev/carrygames`, `kproj`, `cutrecheck`, `stage8` (2), `redo_r3`). A
wrong value costs 0.89 points of MAE (1.8%) with no bar and 6.3 points (12.7%) at twice the bar, where QB and TE have
too few pairs to fit at all before 2022. K and DEF bars shape the K and DEF carryover fits, which price no keeper
(`keepers.NO_KEEP`): recorded, not scored.

**Result** (one multiplier on all four bars; 1,253 held-out rows: everyone at or above today's bar with a game, plus
every QB/RB/WR/TE this league rostered the season before).
- MAE: nested 49.36 -> 49.37 (z -0.08); pick-right 52.8% -> 52.8% at 0.875; the keep call at the player's own league
  round 73.0% -> 72.8% (589 rows; cost rule simplified to "drafted round less one, else round 7").
- Every nested season picked 1.25; the all-season pick and pooled optimum is 0.875 (refined at half the step), 0.02
  points better than today's (z +0.31), bootstrap interval 0.625 to 1.5. The plateau runs 0.625 to 1.5, centre
  0.9375.
- `protocol.verdict` on the nested comparisons: adopt, sound path (pooled z -0.08, targeted z -0.11 on 88
  league-rostered rows under the bar, no season below -2). Held fixed at 0.875 in sample: pooled z +0.31, 2023 clearly
  worse (z -2.48), 2025 clearly better (+2.52): adopt with a season guard on 2023.
- **Above-replacement error disagrees with raw points and points down.** It falls steadily as the bar falls: 0.875
  is 0.05 better (z +2.6), 0.625 is 0.32 better (2.0%, z +7.8), no bar is 1.00 better (6.1%, z +6.8), while 1.25 is
  0.26 worse (z -7.5). The nested picks at 1.25 are 1.5% worse on it (z -6.2). Keeper value is priced above
  replacement, so this is the more relevant miss.

| Multiplier | 0 | 0.5 | 0.625 | 0.75 | 0.875 | 1.0 | 1.25 | 1.5 | 2.0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MAE, next-season points | 50.13 | 49.39 | 49.27 | 49.23 | 49.22 | 49.24 | 49.24 | 49.34 | 55.50 |
| z vs today | -3.12 | -1.10 | -0.31 | +0.12 | +0.31 | 0 | +0.03 | -0.69 | -6.93 |
| MAE, above replacement | 15.42 | 16.01 | 16.10 | 16.25 | 16.37 | 16.42 | 16.68 | 17.00 | 18.28 |
| z vs today | +6.8 | +7.2 | +7.8 | +5.1 | +2.6 | 0 | -7.5 | -10.7 | -11.2 |
| Own-round keep call right | 75.7% | 73.9% | 73.5% | 72.8% | 72.8% | 73.0% | 71.8% | 70.8% | 62.0% |

**Reading.** 0.875 (all-season pick and pooled optimum), 0.9375 (plateau centre), and 1.25 from each nested season:
the readings straddle today's 1.0 and the raw-points curve cannot tell 0.625 from 1.5. On raw points today's bars
are inside the noise, which the protocol does not accept as a derivation; the derived value is 0.875 (QB 8.75, RB
5.25, WR 5.25, TE 4.375), the one reading that is no worse on raw points and better above replacement. By position
the optima (QB 1.25, RB 0.625, WR 1.5, TE 0) are all within 1 SE of the pooled one: one multiplier. Follow-up worth
a registration: the bar scored on above-replacement error as the primary, where the optimum is at or below 0.625.

## Pick market (MARKET_MIN_TRADES 2, MARKET_BOUNDS 0.75 to 1.5)

**Inventory.** When the league's own pick-only trades replace the chart's pick price, and how far. Read at
`keepers.py:322-323` (definitions), `:348` (`pick_market`), `:437` (the price text), `trades.py:1506` (text). A wrong
value costs nothing measurable today: the measured ratio is 0.996.

**Count.** 31 completed trades in the league's Sleeper history (2023-26), 3 of them pick-only: 2024 (rounds 4 + 8 for
4 + 9, ratio 1.023) and two in 2026 (7 + 7 for 6 + 9, ratio 1.000; 8 + 9 for 7 + 10, ratio 0.966). Under the
registered floor of 30: **NOT DERIVABLE**. Today's values stand, labelled chosen.

**Curve (diagnostic only, 3 trades).** Walk-forward absolute ratio error: today's rule 0.0228; the chart alone
(ratio 1.0) 0.0190; the best cell on the 7 x 5 x 6 grid 0.0190 (it is the chart). Nothing separates.

**What would derive it.** At under one pick-only trade a season, 30 is decades away. Two changes would shorten it:
log every trade that includes a pick (players and FAAB too) with both sides' chart value at the time, so the mixed
trades count; and replace the two bars by one shrunk ratio, 1 + (mean - 1) x n / (n + k), with k fitted once 30
priced trades exist. Proposed as a logging job.

## Limits

- Pick-right is reported without a standard error (pairs share players); read differences under a point as noise.
- The `DYN_MAX_AGE` policy score treats the registered ages as equally likely scenarios; the curve by age is the
  primary evidence.
- `inputs.json` (every curve, verdict and season) is in the scratch folder, not the repo; the registry lines hold
  the summary of each variant. `python3 scripts/dev/keeperbars/inputs.py prep <scratch> <db_fpecr.csv.gz> <versions
  dir>` then `score <scratch>` rebuilds it (about a minute).

## Stash bars

(task 2)

## Job 6

(task 3)
