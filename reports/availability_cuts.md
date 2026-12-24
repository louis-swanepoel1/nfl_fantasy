# Availability cuts: IN_DOUBT_P, SLIGHT_MISS, SUB_SOUND_P, P_BACK_AVAILABLE (23 Dec 2026)

Protocol: `reports/derivation_protocol.md`. R6 ranked these first of what was left (`reports/redo_r6_sweep.md` §8,
rank 2). Registered before any score: `reports/registry/availability_cuts.jsonl` (`scripts/dev/availcuts/reg.py`);
scores: `scripts/dev/availcuts/run.py` (`AVAIL_EXT=1` for the extended grids). Nothing is switched on.

## 1. What was found, in short

| Constant | Decision it gates | Today | Derived | Interval | Walk-forward pick | Verdict |
|---|---|---|---|---|---|---|
| `status.IN_DOUBT_P` | An unlisted player under it gets the asterisk, an auto-sub, a late swap, "check news" (a listed one always does) | 0.95 | **0.45** on the served chance (0.40 to 0.85 flag the same rows) | 0.40 to 0.75 | 0.40 every season | Passes; wired off |
| `status.SLIGHT_MISS` | An unlisted in-doubt starter under this served miss chance keeps the star only | 0.10 | **0.55** | 0.55 to 0.55 (starter-level cell 0 to 0.55: thin reference) | 0.55 every season | Passes; wired off; moot once IN_DOUBT_P is on |
| `status.SUB_SOUND_P` (= `waivers.PLAYS_P`) | "He plays this week": a sound sub, the Questionable line's best-add bar | 0.5 | **0.60** (plateau centre), the same rule as 0.5 on all but 1 of 4,712 rows | 0.45 to 0.75 | 0.45 | Passes trivially; wired off; no decision moves |
| `coming.P_BACK_AVAILABLE` (and DropCost's later weeks) | A later week counts him available at this chance back or more | 0.5 | **0.50** | 0.45 to 0.55 | 0.45 to 0.55 by season, 0.50 for 2026 | Derived equals today's; nothing to wire |

The larger finding is under the cuts: **the served chance of playing reads low for the players who matter**
(§2). The first two cuts move so far only because of that. Fixing the chance is the better repair (§6).

## 2. Calibration: is "95%" really 95%?

Frame A: every RB/WR/TE matrix row 2021-26 of a player who played one of his last two weeks (24,185 unlisted rows,
1,500 listed), the served chance (`features.PlayProbability`, fitted on the seasons before) against played.
"Starter-level" = top 24 RB, 36 WR, 12 TE that week on his points a game before it. z is on all rows of the line
(unlisted bands clustered by team-game; the Questionable lines binomial).

| Row | n | Served to play | Played | z |
|---|---|---|---|---|
| No line at all (served 100%), starter-level | 4,418 | 100% | 96.2% | −12.3 |
| Unlisted, served 90-92.5% (a full final practice), starter-level | 760 | 91.8% | 99.6% | +19.9 |
| Unlisted, served 92.5-94%, starter-level | 69 | 92.8% | 100% | +7.9 |
| Unlisted, served 95-96%, starter-level | 126 | 95.6% | 99.2% | +4.2 |
| Unlisted, served 96-98%, starter-level | 66 | 96.1% | 98.5% | +1.5 |
| Unlisted, served 75-90%, all | 183 | 87.1% | 96.7% | +6.2 |
| Unlisted, served 50-75%, all | 103 | 71.8% | 96.1% | +6.6 |
| Unlisted, served 25-50% (an injured DNP, no status), all | 98 | 37.1% | 38.8% | +0.3 |
| Questionable, full practice: all / starter-level | 184 / 39 | 76.1% | 85.9% / 94.9% | +3.8 |
| Questionable, limited: all / starter-level | 896 / 335 | 68.3% | 74.7% / 82.1% | +4.4 |
| Questionable, DNP: all / starter-level | 267 / 87 | 38.8% | 50.9% / 62.1% | +3.9 |
| Doubtful, DNP | 108 | 1% | 0% | |
| Ruled out (served 0) | 975 | 0% | 0.2% | |

- An unlisted player with a practice line **sits less often (0.4% to 1.5%) than a player with no line at all
  (3.8%)**. Today's bar stars him; the star points the wrong way.
- The bar at 0.95 cuts through one kind of player. Unlisted starter-level rows served 90-95%: 836, sat 0.4%;
  served 95-98%: 192, sat 1.0%. Which side a full-practice player lands on is the table's third decimal that season.
- Listed players are served 6 to 23 points low at starter level (Questionable and limited: 68% served, 82% played).
  This is `value = chance × value if he plays`, so it shaves every listed starter's number, not only the flags.
- By season the unlisted full-practice cell is stable: served 91.5-92.0%, played 97.6-99.3%, all six seasons.
- QB (chance = starter certainty, `qb_avail`): calibrated (93.8% served, 95.2% played). Starter-level QBs served
  93-95% (657 rows) sat 1.0-1.5%; served 95-98% (266) sat 0.8-1.4%: the bar splits them 71 / 29 for no difference.
- The return curve (frame C, 25,108 row-games, fitted on earlier seasons) is calibrated in every band: 45.8% served,
  45.1% back; 55.2%, 54.4%; 85.4%, 86.2%.

## 3. Each constant

### IN_DOUBT_P
- **Objective (registered):** J(x) = Σ over unlisted rows flagged under x of (sat − r0), r0 the miss rate of a
  no-line player in the same starter-level cell (3.8% starter-level, 7.1% the rest): a flag adds only where the
  player sits more than one we call certain.
- **Grid:** registered 0.80 to 1.00 and "all" (14 points); the best sat on the lower edge, so extended to 0.20
  (protocol §3; 24 points). J: 0.30 → 0.0; **0.40-0.45 → 54.8**; 0.50-0.85 → 54.0 to 52.5; 0.90 → 48.5; 0.92 →
  −27.7; 0.95 (today) → −52.2; 1.00 → −66.3.
- **Readings:** pooled optimum 0.40, interval 0.40 to 0.75; walk-forward 0.40 in 2022, 2023, 2024, 2025 and 2026;
  plateau centre 0.45. Proposed 0.45 (flags the same rows as 0.40; one row is served 40-45%).
- **Cells** (all 770+ flaggable rows): RB 0.40 (0.40-0.88), WR 0.40 (0.40-0.75), TE 0.88 (0.40-0.88), weeks 1-6
  0.40, 7-12 0.40 (0.40-0.90), 13-17 0.40 (0.40-0.90), starter-level 0.40 (0.40-0.75), rest 0.40 (0.40-0.90). No
  cell's interval excludes the pooled value: one value. K has no points-a-game field in the frame: not covered.
- **z legs** (0.45 against 0.95): pooled 12.6, 2026 7.0, every season positive; the targeted rows are the same rows.
- **Decision replay** (this league 2023-26, 648 team-weeks, 48 team-seasons, best lineup on chance × points a game,
  two auto-subs a week): points won back a team-season 3.36 at 0.45 against 4.00 at 0.95: **−0.63 (z −0.99)**, one
  event; unlisted flags a team-week 1.54 → 0.01. About 26 fewer stars a team a season for 0.6 points that the
  miss rates say were luck (those rows sit less than unflagged ones).
- **A rule the replay points to (not a constant, owner's call):** giving the two auto-subs to *any* starter a
  sound sub fits, flagged or not, wins +2.7 points a team-season over today (z 2.3; +4.1 with no weekly limit).
  A no-line starter sits 3.8% of the time and an auto-sub costs nothing.

### SLIGHT_MISS
- **Objective (registered):** K(s) = Σ over unlisted rows with served miss ≥ s of (sat − rQ), rQ the miss rate
  of the mildest listing that always gets the full card, Questionable with a full practice (5.1% starter-level,
  n 39, thin; 16.6% the rest, n 145).
- **Grid:** registered 0 to 0.40 and "never" (15 points); best on the 0.40 edge, extended to 0.80 (21 points).
  K: 0 → −271.8; 0.08 → −201.1; 0.10 (today) → 22.6; 0.15-0.25 → 40.1; 0.40 → 46.8; **0.55-0.60 → 48.8**; 0.70 and
  never → 0.
- **Readings:** pooled 0.55, interval 0.55 to 0.55; walk-forward 0.55 every season; plateau 0.55 to 0.60.
- **Why:** unlisted rows served 10-55% to miss (about 330) sat 2.5-5%; those served 60-70% (85) sat 71%
  (starter-level 48%).
- **Cells:** WR 0.55 (0.15-0.55), RB 0.55 (0.10-0.55), TE 0.30 (0.12-0.30; plateau to 0.60), week bands 0.55,
  starter-level 0.55 (0-0.55), rest 0.55. One value.
- **z legs:** pooled 3.1; 2026 0.0 (no 2026 row between the cuts sat or differed in sum); every season ≥ 0.
  Replay: 0.00 points at every cut (the order for a sub never bound).
- With IN_DOUBT_P 0.45 on, no unlisted in-doubt player has a served miss under 55%, so this cut does nothing.

### SUB_SOUND_P (= PLAYS_P)
- **Objective (registered):** absolute error of v × [p ≥ b] against points scored (v = his points a game before
  the week), 4,712 rows with 0 < p < 1; pick-right beside it. Grid 0.05 to 0.95 by 0.05 (19 points).
- **Readings:** error best at 0.65, flat from 0.45 to 0.75 (interval 0.45-0.75); walk-forward 0.40, then 0.45;
  plateau centre 0.60. Pick-right best at 0.40 (interval 0.35-0.45, z 2.0 against 0.5; 2026 z 0.4): rows served
  40-50% played 59.5%.
- **Nobody is served between 45% and 62%** (1 row in six seasons), so 0.45, 0.50 and 0.60 are the same rule.
  Derived 0.60 by the protocol's flat-curve reading; gain 0.001 points of error on one row (z 1.0 pooled, 1.0 on
  2026 by construction).
- **Cells:** unlisted (the sub rule) 0.40, interval 0.40-0.65, interaction z −1.8; listed (the Questionable line)
  0.75, interval 0.50-0.80, z +0.7; RB 0.45, WR 0.65, TE 0.85 (z +1.4); week bands 0.65-0.70. None over 2: one value.
- **Decision replay:** the sub chosen at each bar for 4,475 starter spots: identical from 0 to 0.85 when the
  starter sat (13.57 points a team-season); 56 spots had an unlisted bench player under 50%.
- DropCost's later weeks read the return curve's chance, not this one: they keep 0.5 (below).

### P_BACK_AVAILABLE
- **Objective (registered):** pick-right of [p_back ≥ b] against back by game j, frame C (25,108). Grid as above.
- **Readings:** best 0.50 (79.4%), interval 0.45-0.55, walk-forward 0.45, 0.55, 0.45, 0.55, 0.50; plateau centre
  0.50. Cells: Out 0.45, IR 0.50, QB 0.45, RB 0.55, WR 0.55, TE 0.45, j = 1 0.45, j 2-3 0.60 (z 1.7), j 4+ 0.45;
  Doubtful rows are all served over 55% (flat curve). None over 2: one value, 0.50.
- The frame has no points (absence rows carry no projection) and only rows with a game already missed.

## 4. Wiring (all off)
- `scripts/derived_r6.py`: `IN_DOUBT_P` 0.45, `SLIGHT_MISS` 0.55, `SUB_SOUND_P` 0.60 added to `VALUES`; `ON` unchanged.
- `scripts/status.py`: `in_doubt_p()`, `slight_miss()`, `sub_sound_p()` read the switch; `in_doubt`, `slight_doubt`
  and `sub_sound` call them. `model.py`'s two readers of `AV.IN_DOUBT_P` call `AV.in_doubt_p()`.
- `scripts/waivers.py`: `plays_p()` for the Questionable line; `later_if_plays` keeps `PLAYS_P` (the return curve).
- `tests/test_availability_cuts.py` in `OFFLINE_TESTS`; `tests/test_derived_r6.py`'s value list extended. Gate:
  3,654 tests, numpy hidden, network blocked, OK.
- The R6 sweep branch (`claude/redo-r6sweep`) was merged here first: `derived_r6.py` was not on
  `claude/derived-integration`.

## 5. The page's own copy (not edited)
`index.html` reads the board's `players[].in_doubt` first, so a switch reaches the page through the board. What
would still need changing by hand:
- line 1420, `inDoubt`'s fallback for a board without the flag: `c < 0.95` is today's bar in JavaScript.
- line 1415's comment ("under 95% to play").
- Start/Sit's `d` flag and the Questionable line come from Python and follow the switch. `questionable_line`'s
  docstring says "under PLAYS_P (50%)"; no page text prints the 50.

## 6. Follow-ups this job names
1. **Recalibrate the served chance for fantasy players** (model job, changes every listed player's number):
   `PlayProbability` is fitted on every reported player; a starter-level split (or position group) of each
   status × practice cell is the test. On a calibrated chance today's 0.95 is about right (a no-line starter
   plays 96.2%), and IN_DOUBT_P / SLIGHT_MISS should be re-derived after it. Until then the derived cuts are the
   repair on the served scale.
2. **`sim_proj.json` leaks the outcome:** the board projection used by `sim_fit` and `research_odds_cover.py`
   reads Sleeper's projection as served after the game (Questionable RBs: 1.2 if they sat, 9.5 if they played).
   This job used the row's points a game instead. Anything fitted on `proj` for players who sat should be rechecked.
3. Spare auto-subs for unflagged starters (§3, +2.7 points a team-season): a rule proposal for the owner.

## 7. Logging needed for what could not be replayed
| For | Log (wide ledger) | Makes derivable |
|---|---|---|
| The live chance | Already frozen per rostered player since 13 Dec; add the status, practice line and `p_basis` beside it | Calibration of the chance as served live (Sleeper's status merged, hurt family, reason split), by cell |
| Auto-subs and cards | Each board's in-doubt starters, the sub named, no-cover cards, "check news" lines; after the week who sat and what the sub scored | IN_DOUBT_P and SLIGHT_MISS on real plans (the replay had one deciding event) |
| Kickers | The K chance and whether he kicked | The K cell (left out: no points-a-game field) |
| Later weeks | Each player's `ros.p_back` by week and whether he played it, with his number | P_BACK_AVAILABLE and DropCost's hole rule in points, and no-game-missed rows |
| The plays cut | Free agents named by the Questionable line and what they scored | PLAYS_P's best-add bar |

## 8. Not done
- No live build or board comparison with a switch on.
- QB is a reported cell only (its chance is another model); K not covered.
- The replay's lineups use points a game before the week, not our projection (the projection file leaks).
- The grids for IN_DOUBT_P and SLIGHT_MISS were extended after the first scores, as the protocol requires at an edge;
  the record says so (`grid_extended_past_the_registered_edge`).
