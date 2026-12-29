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
| `DYN_MAX_AGE` (WR) | 45 days | 365 (registered grid edge); 730 with the grid extended | 2024: 365, 2025: 365, 2026: 365 | 365 (365 to 365); 730 extended | 365 | +3.15 | +0.96 (170) | 2024 +3.26, 2025 +0.74, 2026 +1.47 | 31.17 -> 30.12 | 52.7% -> 51.9% (675 pairs) | +2.34% | DERIVED differs: a stale rank beats the fill at every age tested, to 730 days. 45 is not supported, but the pick is a grid edge both times, so the rule pins no number: not wired, an owner question (Job 6) |
| `RELEVANT_PPG` (multiplier of the bars) | 1.0 | 0.875 | 2023-26: 1.25 each | 0.875 (0.625 to 1.5) | 0.9375 | -0.08 | -0.11 (88) | 2023 +1.29, 2024 -1.32, 2025 +1.16, 2026 -1.31 | 49.36 -> 49.37 | 52.8% -> 52.8% (4,961 pairs) | 0.00% | DERIVED differs (0.875: QB 8.75, RB 5.25, WR 5.25, TE 4.375); passes the sound path; flat curve, today's inside the plateau |
| `MARKET_MIN_TRADES`, `MARKET_BOUNDS` | 2, (0.75, 1.5) | - | - | - | - | - | - | - | - | - | - | NOT DERIVABLE: 3 pick-only trades in four league seasons (registered floor 30) |
| `STASH_MIN_ADD` with `CONTENDER_P` (which stashes the list shows) | 0.5, 0.25 | 4, 0.15 | 2025: 3, 0.25; 2026: 4, 0.15 (2024 leave-one-out: 8, 0.60) | 4, 0.15 (`STASH_MIN_ADD` 2 to 10; `CONTENDER_P` 0 to 0.60) | 1.5, 0.30 | -1.27 (24 team-seasons: thin) | -1.39 (21 team-weeks) | 2025 +2.24, 2026 -1.32 (2024 leave-one-out -3.38) | net points a team-season 1.58 -> 0.61 on the scored seasons; said-v-realised add 12.08 -> 12.79 | 14.1% -> 15.8% of shown rows worth taking (717 -> 639 rows) | -0.6% of the control's size | DERIVED differs (4, 0.15) but fails the sound path (pooled and targeted z under -1): today's pair stands, inside the plateau. Thin: 36 team-seasons |
| `STASH_SUGGEST_ADD` (the one suggested stash) | 3.0 | 30 or more: no suggestion is made (35 by the half-step tie rule) | 2025: 35; 2026: 35 (2024 leave-one-out: 3) | 35 (10 to 40) | 50 | +0.97 (24 team-seasons: thin) | +0.99 (66 team-weeks) | 2025 -1.61, 2026 +1.11 | net points a team-season -1.78 -> 0.00 on the scored seasons | 4.0% of 99 suggestions paid -> none made | +11.7% of the control's size | DERIVED differs: no bar under 30 pays, and 0 to 4 are the same rule. Passes the sound path as registered, on a thin cell and two stated approximations; a bar of 30 switches the suggestion off, which is the owner's call. Not wired |
| `STASH_GAIN_1`, `STASH_GAIN_2` (`waivers`) | 3.0, 6.0 | - | - | - | - | - | - | - | - | - | - | DERIVED earlier and approved (`reports/research_stash_next_week.md`; owner, 23 Dec 2026: "Build with 3.0 / 6.0 (Recommended)"). Not redone |
| `FA_ROUND`, `MINUS`, `MAX_CONSECUTIVE` | 7, 1, 2 | - | - | - | - | - | - | - | - | - | - | OWNER/LEAGUE: the league's keeper rule, not a model value |
| `STASH_MAX`, `GAMBLE_MAX` and other list lengths | 5, 8 | - | - | - | - | - | - | - | - | - | - | OWNER: "Display gates: Keep as shown (Recommended)" (27 Dec 2026). Skipped |
| `POSSIBLE_P` | 0.35 | - | - | - | - | - | - | - | - | - | - | OWNER: "On, cut 35% (Recommended)" (23 Dec 2026); measured in `reports/research_keeper_cut_recheck.md` |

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
  extended: a grid edge both times, which the registered rule says is never the answer, so the rule pins no number.
  The age at which the rank still carries information beyond a lower reading is 330 days, but that comes from a
  diagnostic, which cannot adopt. **Not wired** (PM review, 29 Dec 2026; see Job 6): today's 45 stands until the
  owner chooses. Whether a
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
  worse (z -2.48), 2025 clearly better (+2.52): adopt with a season guard on 2023. The wired value is 0.875, so
  this fixed-value score is the one that describes it; the nested verdict scores the 1.25 path. The guard entry is
  `derived_keeper.SEASON_GUARD` (added to `data/season_guard.json` at switch-on, not before). The targeted-rows z at
  fixed 0.875 was not recorded.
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

Task 2. Harness: `scripts/dev/keeperbars/stash.py` (`prep`, `score --record`; numpy; never imported at runtime).
Result lines: `stash_list/nested_net_points`, `stash_list/league_keepers_bound`,
`stash_list/contender_calibration_cut`, `stash_suggest/nested_net_points`. Seed count 1 (a replay; no tree refit).
The stash rows in the results table above use that table's columns, with net points a team-season in the miss-size
column: this is a decision bar, so the registered objective is realised net points and the share of rows worth
taking, not an MAE. The model's own miss (the add it says against the add realised) is beside it.

**What was replayed.** This league's 12 rosters before Weeks 5, 8, 11 and 14 of 2023, 2024 and 2025 (144 team-weeks,
36 team-seasons; keeper outcomes 2024, 2025, 2026), and every QB/RB/WR/TE on no roster then (416 a team-week, 59,868
`stash_odds` calls). Keeper rows are point in time: projections refitted on earlier seasons only
(`scripts/dev/kproj/kproj_prep.py`), the games fix refitted before each origin (`carry_score.fit`), then the live
functions with the live switches (`keepers.kproj`, `option_fields` with the in-season spread, `possible` at 0.35;
`KEEPER_L6_POS` off). `keepers.stash_odds` and `keepers.stash_list` run unchanged; the bars are passed by setting
the module constants for the call. Realised side as registered: S = max(next-season Weeks 1-14 points - that
season's replacement, 0) - pick value; the realised add is the roster's best two (S above 0) less the drop plus the
free agent, minus the roster's best two. A claim costs 0.39 points.

**Approximations (stated, as the spec asks).**
- The drop. Live: the cheapest drop candidate in `DropCost`'s order. Replay: the RB/WR/TE who did not start the week
  before, not a possible keeper, with the lowest projected loss to the six skill spots over Weeks W-17 (walk-forward
  projections, Weeks 15-17 at 1.5x) plus `keepers.keeper_losses`. No free-agent floor; QB, K and DEF are never the
  drop. 6 of 144 team-weeks have no drop; none has an open spot.
- The suggestion's cost gate. Live: the drop costs under half a point of playoff odds. Replay: the drop's projected
  lineup loss over Weeks W-17 is under 0.5 points (league odds are not replayed). It blocks 39 team-weeks.
- Picks held next season are not checked. Free agents are not filtered on having an NFL team (Sleeper's team is
  today's).
- The 2023-25 leagues' weekly matchups and Week 1 stat lines are not in the shared cache; they were fetched from
  Sleeper's public API into the scratch folder (the shared cache is untouched).

### The list: `STASH_MIN_ADD` 0.5 with `CONTENDER_P` 0.25

| Reading | `STASH_MIN_ADD` | `CONTENDER_P` | Note |
|---|---:|---:|---|
| Today (control, scores 0) | 0.5 | 0.25 | 5.34 net points a team-season (2024: 12.86, 2025: 4.89, 2026: -1.72) |
| Nested pick for 2025 (from 2024) | 3 | 0.25 | z +2.24 on 2025 (12 team-seasons) |
| Nested pick for 2026 (from 2024-25) | 4 | 0.15 | z -1.32 on 2026 |
| Pick of all three seasons = pooled optimum | 4 | 0.15 | +0.98 a team-season in sample (z 0.65); by season +0.38, +4.56, -2.00 |
| 95% bootstrap interval (2000 draws of team-seasons) | 2 to 10 | 0 to 0.60 | 68%: 3 to 8, 0.05 to 0.60; today's pair is never the bootstrap pick |
| Plateau centre (cells within 1 SE of the best: 125 of 164) | 1.5 | 0.30 | today's pair is inside the plateau |
| 2024 leave-one-out pick (diagnostic) | 8 | 0.60 | z -3.38 on 2024 |

- **Verdict (`protocol.verdict`, sound path, seasons equal): not adopted.** Nested, pooled z -1.27 (-0.98 points a
  team-season, 24 team-seasons), targeted z -1.39 (the 21 team-weeks whose list changed), 2025 z +2.24, 2026 z -1.32;
  no season below -2, so the season check is not what fails. Expected realised -0.6% of the control's size.
- **Pick-right:** 14.1% of the 717 rows today's bars show were worth taking (13.3%, 18.3%, 10.5% by outcome season);
  15.8% of 639 at (4, 0.15). Of the 864 free-agent rows worth taking, either pair shows 11.7%.
- **Miss size:** a shown row is said to add 9.1 points and realised 1.5 (mean absolute miss 12.1; 12.8 at the
  derived pair). The said add is the full-SD option, an upper bound, as the keeper rules say.
- **Where today's value sits:** `STASH_MIN_ADD` 0.5 is below the 95% interval (2 to 10) and `CONTENDER_P` 0.25 is
  inside its interval; the pair is inside the 1-SE plateau. The curve in `STASH_MIN_ADD` (at `CONTENDER_P` 0.25):
  5.26 at 0, 5.34 at 0.5, 5.56 at 2, 5.82 at 3, 6.16 at 4, 3.90 at 6, 4.95 at 8, 2.04 at 10, -0.68 at 15. It is not
  smooth above 4. `CONTENDER_P` hardly moves the list: 6.32 at 0 to 0.15, 6.16 from 0.25 up (at `STASH_MIN_ADD` 4),
  because the cheap rule (a round-7 keep) shows most rows whatever the contender test says (444 of 717 rows today).
- **Grid:** registered 9 x 9, extended to `STASH_MIN_ADD` 8, 10, 15 and `CONTENDER_P` 0, 0.60, 0.80, none, and
  refined at half steps around the optimum (3.5, 5; 0.125, 0.175). The optimum is interior on both axes. 0 is the
  floor for `STASH_MIN_ADD`: below it a row lowers the keepers.
- **Segments:** weeks 5 and 8 against weeks 11 and 14. The optimum is (4, 0.25) early and (3, 0.15) late; the pooled
  optimum's gain differs by -4.56 a team-season late minus early (z -1.55), under 2 SE, so one pooled pair.
- **Size of the cell: thin.** Every team-week has a list (36 team-seasons with a decision), but the list changes in
  only 59 team-weeks across 28 team-seasons at the derived pair, and the nested test scores 24 team-seasons. The
  protocol's floor is 30.

`p_in` calibration (every free agent priced, 59,868 rows; the same free agent appears once for each team):

| `p_in` said | Rows | Mean said | Realised in the best two | Said add | Realised add |
|---|---:|---:|---:|---:|---:|
| 0-2% | 49,582 | 0.5% | 0.7% | -0.91 | -1.81 |
| 2-5% | 5,658 | 3.1% | 2.4% | -0.20 | -1.31 |
| 5-10% | 2,646 | 7.0% | 6.5% | 0.99 | -0.33 |
| 10-15% | 969 | 12.1% | 11.4% | 3.02 | 0.99 |
| 15-20% | 488 | 17.2% | 16.0% | 5.05 | 2.02 |
| 20-25% | 241 | 21.9% | 11.2% | 7.43 | 1.20 |
| 25-30% | 134 | 27.3% | 7.5% | 10.06 | 0.86 |
| 30-40% | 111 | 34.0% | 16.2% | 14.44 | 1.79 |
| 40-50% | 25 | 43.7% | 16.0% | 20.24 | -2.09 |
| 50%+ | 14 | 55.8% | 0.0% | 25.36 | 0.00 |

`p_in` is right up to 20% and too high above it (slope of realised on said 0.61): the rows the contender test picks
out at 0.25 and above came in at 8% to 16%. The said add is too high in every bin.

Diagnostics (never adopted):
- `contender_calibration_cut`: on the 6,612 rows adding 0.5 or more, the `p_in` cut that maximises realised add less
  the claim is 0.08 (68% 0.02 to 0.22, 95% 0.02 to 0.63); the realised add first passes 0.39 in the 10-15% bin.
  Today's 0.25 is outside the 68% interval and inside the 95% one.
- `league_keepers_bound`: counting a realised keeper only if the league kept him the next season (6 free agents
  were), the optimum is (10, 0.80), 95% 4 to 15 and 0.20 to 0.80; nested picks (15, 0.25) and (10, 0.80), pooled z
  -0.30. A lower bound, as registered: nobody stashed these players, so few could be kept.

### The suggestion: `STASH_SUGGEST_ADD` 3.0

Scored at the list values the same nested step picked, as registered: (3, 0.25) for 2025, (4, 0.15) for 2026 and
for the pooled readings, (8, 0.60) for the 2024 leave-one-out.

| Reading | Value | Note |
|---|---:|---|
| Today (control, scores 0) | 3.0 | -1.59 net points a team-season (2024: -1.17, 2025: +0.50, 2026: -4.10) |
| Nested pick for 2025 and for 2026 | 35 | the lowest tested bar at which nothing is suggested (30 leaves one suggestion) |
| Pooled optimum, 95% bootstrap | 35 (10 to 40) | 68%: 30 to 40; today's 3.0 is never the bootstrap pick |
| Plateau centre | 50 | every bar from 30 up: no suggestion, net 0 |
| 2024 leave-one-out pick | 3 | at (8, 0.60) the list holds no suggestion in 2024, so every bar ties |

- **The curve has no interior optimum.** Net points a team-season: -1.59 at every bar from 0 to 4 (the same 99
  suggestions: the first contender row always adds more than 4), -1.59 at 5, -1.56 at 8, -1.34 at 10, -0.86 at 15,
  -0.07 at 20, 0.00 from 30 up. Raising the bar only removes suggestions; none of the removed sets paid. The grid
  was extended to 0, 0.25 and to 15, 20, 30, 40, 60 and "never".
- **Pick-right:** 4 of the 99 suggestions (4.0%) paid at today's bar, in 34 team-seasons. A suggestion realised an
  add of -1.80 points (the drop turned out a keeper more often than the stash did), cost 0.39 and 0.13 of lineup,
  net -2.32. At today's list values: 80 suggestions in 33 team-seasons, 5.0% paid, net -2.64.
- **Verdict (`protocol.verdict`): passes the sound path as registered.** Nested (bar 35 against 3.0): pooled z +0.97
  (+1.78 points a team-season, 24 team-seasons), targeted z +0.99 (66 team-weeks), 2025 z -1.61, 2026 z +1.11; no
  season below -2. The same at today's list values (z +0.95). Expected realised +11.7% of the control's size.
- **What that means.** The derived reading is "do not suggest a keeper stash": 3.0 is not a bar that separates
  good stashes from bad, and no value under 30 is. A bar of 30 is the suggestion switched off, which removes a
  page feature the owner asked for (7 Dec 2026), so it goes to the owner as a decision; it is not wired here.
- **Caveats.** Thin (24 scored team-seasons, 36 in all). The result leans on the two approximations above: the
  replayed drop and the 0.5-point lineup gate standing in for playoff odds. The realised side is a perfect-foresight
  August choice, which favours the stash, so the loss is not the foresight's doing.

### Proposed logging (so the next derivation needs no approximation)

Keep each build's `waivers.keeper_stash` in the private ledger: the rows shown (id, `adds`, `p_in`, kind, round),
the drop and its `playoff_cost`, `title_cost` and `last_cost`, the `suggest` flag, and whether the row was claimed.
The 2026 origin joins next August (48 team-seasons), with the live drop and the live gate in place of the two
replayed ones. A job for the chief of staff to schedule; nothing was added to `BACKLOG.md` here.

Rebuild: `python3 scripts/dev/keeperbars/stash.py prep <scratch>` (about 6 minutes, 3 processes; needs
`<scratch>/lg`, `<scratch>/stats`, `<scratch>/cuts`), then `score <scratch>` (5 seconds).

## Job 6

Task 3: the values that derived differently and passed are wired behind one switch, **off**:
`scripts/derived_keeper.py` (`ON = False`, `DERIVED`, `SERVED`, `HELD`, `get(name, today)`, `state()`; the
`derived_kdef` pattern). Off, every reader gets today's very object, so nothing live changes. Tests:
`tests/test_derived_keeper.py` (21 tests; 2 skip without numpy, the `keepers_fit` readers), in `board.yml`
`OFFLINE_TESTS`. This section is the inventory update for these values (`reports/constants_inventory.md` is the log
branch's and was not edited).

**`DERIVED` as wired** (only constants whose own registered primary passed `protocol.verdict` and whose nested value
differs from today's; every one reads `derived_keeper.get('<name>', TODAY)` at use time):

| Key | Today | Derived | Verdict (nested) | Reader | Moves |
|---|---|---|---|---|---|
| `keepers.STASH_SUGGEST_ADD` | 3.0 | 35.0 | adopt, sound, z +0.97, 2025 -1.61, 2026 +1.11 | `waivers.price_stashes` | SERVED: the one suggested keeper stash (display; no bid, drop or verdict). At 35 the replay suggests nothing |
| `keepers.RELEVANT_PPG` | QB 10, RB 6, WR 6, TE 5 (K 5, DEF 4) | QB 8.75, RB 5.25, WR 5.25, TE 4.375 (K, DEF today's: not scored) | adopt, sound, z -0.08, seasons +1.29, -1.32, +1.16, -1.31 (the nested path, picks 1.25); fixed at 0.875: z +0.31, 2023 -2.48, season guard 2023 | `keepers_fit.pairs` | HELD: the carryover training filter behind `data/keepers_params.json`. Applied only by a refit with the switch on: `python scripts/keepers_fit.py && python scripts/keepers_fit.py prospect` |

Two calls made here, said plainly:
- **`DYN_MAX_AGE` is not wired** (PM review, 29 Dec 2026, after the fresh checker's gap 1; task 3 had wired 365).
  365 is the edge of the registered grid and the result line records no extension; the scorer's extended run picks
  730, the edge again, where no held-out WR is ranked ("everyone unranked"). The registered rule says a grid edge
  is never the answer, so it pins no number. The 2-SE pass (z +3.15) mostly measures "a lower reading beats the
  fill": against an unranked reading the rank still wins at 330 days (z +2.36) and no longer at 365 (z +0.80). 330
  comes from a diagnostic (`all_unranked_reference`, never adoptable). Today's 45 stands, its readers are back to
  the bare constant, and the number is an owner question: wire 330 on the diagnostic, or keep 45.
- **`STASH_SUGGEST_ADD` is wired, off,** although task 2 wrote "not wired": the brief's rule (passed primary, nested
  value differs) puts it in `DERIVED`, and the switch is off. Switching it on removes the stash suggestion the owner
  asked for (7 Dec 2026), so the switch-on question for this key is that, not a number.

**Season guard** (PM review, 29 Dec 2026, after the fresh checker's gap 2). `RELEVANT_PPG` is wired at 0.875, the
pick of all seasons, but the nested verdict that passed scores the path the nested seasons picked (1.25 each). The
score of 0.875 itself (value fixed, fits walk-forward) is pooled z +0.31 with one clearly worse season, 2023 at
z -2.48. Under the owner's rule (25 Dec 2026: one clearly worse season adopts with a season guard) the entry is
`derived_keeper.SEASON_GUARD["keepers.RELEVANT_PPG"] = {season 2023, pair 1.0->0.875, z -2.48}`; a switch-on adds
it to `data/season_guard.json` (the `derived_qbstat` precedent). It is not in that file while the switch is off
(tested). `STASH_SUGGEST_ADD` has no season below -2 at its fixed value (2024 +2.15, 2025 -1.54, 2026 +1.11).

**Tests** (`tests/test_derived_keeper.py`): committed off (fails if `ON` is committed true); off, every reader returns
today's very object and `load_dynasty`, the WR prospect projection, `price_stashes`, `stash_list`,
`rookie_competition`, `pairs` and `pack_dynasty` give today's output on synthetic cases; on (in the test only), each
derived value is the one read (a 6-point stash is no longer suggested, the bars admit QB 9, RB 5.5 and TE 4.5 but
not K 4.8); `load_dynasty` and `pack_dynasty` read 45 days whatever the switch (no entry); no entry sits on the edge
of its primary's grid; the season-guard entry is proposed and not live; `stash_list` and
`rookie_competition` are unchanged by the switch (no entry); every key has an AST-found reader in `scripts/` and
every reader a key; no key outside the registry's passed primaries, each at its result's `proposed` value
(`RELEVANT_PPG` as 0.875 x the four scored bars); failed or equal primaries have no entry. **Mutation, by hand and
reverted:** each of the two reader lines left (waivers, `keepers_fit.pairs`) made to read the bare constant fails the suite;
committing `ON = True` fails it; a `DYN_MAX_AGE` entry put back fails it (grid edge, no reader).

**Re-running the scores.** The prepared rows both scorers read are committed gzipped in
`reports/runs/derive-keeper-bars/inputs/` (with hashes); `score <empty folder>` reads them when the folder has no
copy (fresh checker's gap 3). `prep` still needs public data that is not in the shared cache (named there).

Registry: one result line appended with `Registry.record()` for `recorded / not_rederived` (the values recorded, not
scored, and why); no registered line touched; no new variant.

**The inventory, one row per value in scope** (statuses: DERIVED wired off / DERIVED equals today's / NOT DERIVABLE /
OWNER-LEAGUE / approved 23 Dec; "fails" = derived differently but failed the sound path, today's stands):

| Value | What it decides | Where read | What a wrong value costs | Today | Derived | Status | Registry idea | Owner decision the switch-on needs |
|---|---|---|---|---|---|---|---|---|
| `STASH_MIN_ADD` | Keeper points a free agent must add, net of the drop, to be listed as a stash | `keepers.stash_list` (`keepers.py:1445`, `:1448`) | Today's list nets 5.34 points a team-season; 14.1% of shown rows were worth a claim | 0.5 | 4 (with `CONTENDER_P` 0.15) | Fails (pooled z -1.27, targeted -1.39): today's stands | `stash_list / nested_net_points` | None: no entry |
| `CONTENDER_P` | Share of draws in which a stash beats my second keeper to count as a contender | `keepers.stash_list` (`keepers.py:1450`) | As above (one group); the p_in it compares is too high above 20% (slope 0.61) | 0.25 | 0.15 (with `STASH_MIN_ADD` 4) | Fails (same verdict as the pair): today's stands | `stash_list / nested_net_points` | None: no entry |
| `STASH_SUGGEST_ADD` | Keeper points the one suggested stash must add | `waivers.price_stashes` | 4.0% of 99 replayed suggestions paid; net -1.59 points a team-season | 3.0 | 35 (no suggestion) | DERIVED wired off (SERVED) | `stash_suggest / nested_net_points` | "Stop suggesting a keeper stash?" (bar 35 = no suggestion; you asked for it 7 Dec) |
| `ROOKIE_COMP_PICK` | Which drafted rookies count as a young WR's competition | `keepers.rookie_competition`; `season_state.py:183` | At most 0.16 MAE points in 27.9 (0.6%) | 100 | 230 | Fails (pooled z -1.06): today's stands | `rookie_comp_pick / nested_mae` | None: no entry |
| `UNDRAFTED_PICK` | Draft slot an undrafted WR/TE's capital reads | `keepers.prospect_features` (`keepers.py:589`) | At most 0.04 MAE points in 24.6 (0.16%) | 260 | 170 | Fails (undrafted rows z -3.81): today's stands | `undrafted_pick / nested_mae` | None: no entry |
| `MARKET_BOUNDS` | How far the league's pick trades may move the chart's pick price | `keepers.pick_market` (`keepers.py:348`) | Nothing measurable: measured ratio 0.996 | (0.75, 1.5) | - | NOT DERIVABLE (3 pick-only trades, floor 30); logging proposed | `pick_market / walk_forward_ratio_error` | None now; approve logging of every pick-bearing trade (chief of staff to schedule) |
| `MARKET_MIN_TRADES` | Pick-only trades needed before the league's price replaces the chart's | `keepers.pick_market`, `:437`; `trades.py:1506` | As above | 2 | - | NOT DERIVABLE; logging proposed | `pick_market / walk_forward_ratio_error` | As above |
| `RELEVANT_PPG` | Points a game a season needs to be a carryover training pair | `keepers_fit.pairs` (offline fit) | 0.89 MAE points (1.8%) with no bar; 6.3 (12.7%) at twice the bar | QB 10, RB 6, WR 6, TE 5 | x 0.875: 8.75, 5.25, 5.25, 4.375 | DERIVED wired off (HELD: needs a refit) | `relevant_ppg / nested_fit_filter` | "Switch on and refit keepers_params.json, with a 2023 season guard?" (0.875 fixed: z +0.31, 2023 -2.48) |
| `DYN_CAP` | Cap inside the WR log dynasty rank; what an unranked WR reads | `keepers.dynasty_features` (`keepers.py:598-600`) | Up to 0.27 MAE points in 27.9 (1.0%) at 60 | WR 140 (RB 100, TE 50 unread) | WR 140 | DERIVED equals today's | `dyn_cap / nested_mae_wr` | None |
| `DYN_MAX_AGE` | Days a dynasty page stays usable before WRs read the fill | `keepers.load_dynasty`; `keepers_fit.pack_dynasty` | 2.9 MAE points in 28.2 (10%) on young WRs while a scrape outage runs past 45 days | 45 | No number: the rule's pick is a grid edge (365, then 730); 330 on the diagnostic | DERIVED differs, NOT WIRED: today's stands | `dyn_max_age / nested_stale_vs_fill` | "Wire 330 days on the diagnostic, or keep 45?" (only bites in a scrape outage) |
| `STASH_GAIN_1`, `STASH_GAIN_2` | Lineup points a pickup must add next week / in two weeks to be a "stash for next week" | `waivers.py:2497` | Measured in `reports/research_stash_next_week.md` | 3.0, 6.0 | 3.0, 6.0 | Approved 23 Dec ("Build with 3.0 / 6.0 (Recommended)"); not redone | `recorded / not_rederived` | None |
| Undrafted round 7 (`FA_ROUND`) | The pick an undrafted pickup costs to keep | `keepers.keeper_cost` (`keepers.py:87`), rule text | Not a model value: the league's rule | 7 | - | OWNER-LEAGUE | `recorded / not_rederived` | None |

What switch-on would need, in one place: the owner's word on the switch (both keys flip together), his answer
on the stash suggestion (on removes it), and, for `RELEVANT_PPG`, a refit of `data/keepers_params.json` after the
switch (it is HELD; flipping `ON` alone changes no served number). If the owner wants only some keys, the others come
out of `DERIVED` (the `derived_kdef` precedent, 28 Dec 2026).
