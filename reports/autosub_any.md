# Spare auto-subs: an "Auto-subs" fold for starters who are not in doubt (23 Dec 2026)

Owner, 23 Dec 2026: "Auto sub rankings weekly will only pollute the ui. Rather have a small tab at the bottom of
“this week” ranking auto subs. Do the register and test for it."
Background: `reports/availability_cuts.md` follow-up 3 (+2.7 points a team-season, z 2.3, for giving the two weekly
auto-subs to any starter a sound sub fits). Registered before any score: `reports/registry/autosub_any.jsonl`
(`scripts/dev/autosubs/reg.py`); replay: `scripts/dev/autosubs/run.py`. Nothing is switched on.

## 1. In short
- **The +2.7 was a frame artefact.** Every one of the 8 spare subs that came in for this league (2023-26) stood
  behind a player on a reserve list (McCaffrey 2024 Week 14, Achane 2023 Week 7, Pacheco 2024 Week 4 ...). A player
  on IR has no injury-report line, so the research frame served him 100% for two weeks after his last game. A live
  board reads Sleeper's status and never starts him.
- **With reserve-list players ruled out** (nflverse weekly roster status; registered after the first scores, said
  as such): this league **0.00 points a team-season** (433 spares named in 48 team-seasons, none came in);
  synthetic 12-team leagues 2021-26 **+0.87** (z 2.2; 13 of about 980 spares came in, 1.3%).
- **It cannot lose for a manager who does not watch inactives** (a spare only uses an auto-sub and a bench player
  nobody else needed), so the sound path passes by the letter. For a manager who swaps by hand at inactives it is
  level to slightly negative (synthetic −0.39, z −1.4, under a cautious reading of Sleeper's lock).
- **A no-line starter on the 53 sits 0.8% of the time, not 3.8%.** That number is `availability_cuts.md`'s
  reference r0 for IN_DOUBT_P 0.45 and the "served 100%, plays 96.2%" line of the recalibration job: both need a
  re-run on the fixed frame before either is switched on (§6).
- Wired off (`derived_r6` "AUTOSUB_ANY", `model.spare_auto_subs`, `board.auto_sub_ranks` only when on). Worth
  about one extra sub every five team-seasons: a small fold at most. Owner's call.

## 2. What was registered
**Primary `spare_guarded`.** Starters in doubt first, exactly as today (rule 5). The allowance left goes to
starters not in doubt who have a sound bench sub that fits: pairs ranked by max(1 − chance, m0) × the sub's
expected points, m0 the walk-forward miss rate of a no-line starter-level player; one sub a starter, one starter a
sub. Ties: the starter who kicks off later, then the sub who kicks off earlier, then ids. The league lets a sub
play first (`sub_start_time_eligibility` 0), so any kickoff order fits. **Guard:** a spare pair is never named
when either game is before Saturday (it would lock before the Sunday teams' final reports); it locks at the
earlier kickoff and is re-ranked every build until then.
**Secondaries (reported only):** `spare_unguarded` (no guard), `spare_no_limit`, `spare_by_pos` (m0 by position),
`spare_sub_first`, `spare_calibrated`, `spare_calibrated_flags`. Amendment before any score: frame S's bench deal;
the one-stage clock beside the two-stage one. **After the first scores:** `frame_reserve_fix` (§3).
**Clock (every rule, control included):** stage T before the week's first early game knows early players' flags
only, and a pair named then with an early member locks; stage F (final reports) plans the rest.
**Frames:** this league's team-weeks 2023-26 (648; 2023 had no auto-subs and is replayed on the 2024-26 settings,
max_subs 2); synthetic 12-team leagues dealt each week 2021-26 (1,068 team-weeks) for the six-season view. Values
are points a game before the week (the projection file leaks); K and DEF left out. z: paired by team-week,
clustered by season-week.

## 3. Results
Points a team-season over today's rule (control). "Came in" = the spare's starter did not play.

**As registered (reserve-list players served 100%: the artefact)**

| Rule | League gain | z pooled / 2026 / changed | Synthetic gain | z pooled / 2026 / changed | Spares a team-week | Came in |
|---|---|---|---|---|---|---|
| **spare_guarded (primary)** | +2.79 | 2.4 / 1.5 / 2.4 | +4.15 | 4.8 / 1.7 / 4.8 | 0.70 | 8 of 455 (1.8%) |
| spare_unguarded | +2.87 | 2.5 / 1.7 / 2.5 | +4.07 | 4.7 / 2.2 / 4.7 | 0.80 | 1.8% |
| spare_no_limit | +3.42 | 2.9 / 1.8 / 2.9 | +8.68 | 6.2 / 3.4 / 6.2 | 0.94 | 2.3% |
| spare_by_pos | +2.77 | 2.6 / 2.4 / 2.6 | +4.52 | 5.1 / 1.8 / 5.1 | 0.70 | 2.0% |
| spare_sub_first | +3.27 | 2.1 / 1.9 / 2.1 | +4.19 | 4.6 / 2.0 / 4.6 | 0.70 | 2.0% |
| one-stage clock, unguarded (the earlier job's rule) | +2.79 | 2.4 / 1.5 / 2.4 | +3.71 | 4.4 / 2.4 / 4.4 | 0.75 | 1.7% |

The 8 league events: Achane 2023 W7, Kirk 2023 W15, Pacheco 2024 W4, McCaffrey 2024 W14 (41.3 of the 134 points),
Evans 2025 W8, Adams and McLaurin 2026 W8, Love 2026 W10. All eight were on a reserve list that week.

**With the reserve fix** (`--reserve-fix`: 2,293 rows whose weekly roster status was RES, RET, CUT or DEV set to
ruled out; 2,284 of them did not play)

| Rule | League gain | z pooled / 2026 / changed | Synthetic gain | z pooled / 2026 / changed | Spares a team-week (L / S) | Came in (S) | Attentive manager (L / S) |
|---|---|---|---|---|---|---|---|
| **spare_guarded (primary)** | **0.00** | 0 / 0 / 0 | **+0.87** | 2.2 / 1.0 / 2.2 | 0.67 / 0.92 | 13 (1.3%) | 0.00 / −0.39 (z −1.4) |
| spare_unguarded | −0.18 | −0.7 / 1.0 / −0.7 | +0.86 | 2.1 / 1.0 / 2.1 | 0.77 / 0.98 | 1.1% | −0.18 / −0.65 (z −1.4) |
| spare_no_limit | 0.00 | 0 | +2.25 | 3.2 / 1.9 / 3.2 | 0.88 / 1.85 | 1.2% | 0.00 / −0.09 |
| spare_by_pos | 0.00 | 0 | +0.80 | 2.0 / 1.0 / 2.0 | 0.67 / 0.92 | 1.4% | 0.00 / −0.65 (z −1.9) |
| spare_sub_first | 0.00 | 0 | +0.82 | 2.2 / 1.5 / 2.2 | 0.67 / 0.92 | 1.1% | 0.00 / −0.47 (z −1.2) |

- By season, primary, synthetic: 2021 +0.90, 2022 0.00, 2023 0.00, 2024 +2.67, 2025 +0.43, 2026 +1.21 (spares that
  came in: 4, 1, 0, 3, 3, 2). League: 0.00 every season, 2024-26 alone 0.00.
- How often a sub came in a team-season: league 0.375 today and with the rule; synthetic 0.58 → 0.76.
- Today's auto-subs win back 3.4 (league) and 4.2 (synthetic) points a team-season: the starters in doubt hold
  nearly all the value.

**Harm cases (primary, reserve fix)**
- A spare sub that scored below 0: none (one of −0.6 points before the fix).
- Lock-out (a locked spare's bench player was the best by-hand swap for a later starter who sat): league 0;
  synthetic 1 case, 7.7 points in 72 team-seasons (before the fix 6 cases, 41 points). This assumes a locked pair's
  bench player cannot be started by hand, which Sleeper does not document; if he can, it is 0.
- Undone (the unguarded rule's Thursday spares against stage F's flags): league 1 team-week, −12.4 points
  (an in-doubt Sunday starter lost his cover); synthetic 2 team-weeks, −8.0. The guard removes all of them, which
  is why the guarded rule is the primary; the unguarded one fails nothing but gains nothing either.
- Team-weeks worse than today, primary: 0 in both frames (manager not watching); attentive view 4 of 1,068.

**Sound path (pooled, 2026, changed-decision z ≥ −1):** primary passes in both frames, before and after the fix
(league 0 / 0 / 0, synthetic 2.2 / 1.0 / 2.2). Not the 2-SE or small-win path on this league (no event). The
attentive-manager view (reported, not a registered leg) is z −1.4 on the synthetic frame.

## 4. How it depends on the chance
Served chance replaced by the realised play rate of each player's cell on earlier seasons (listed: status ×
practice; unlisted: band × starter-level), reserve fix on.

| | League gain (z) | Synthetic gain (z pooled / 2026) | Flags a team-week | Spares a team-week (L / S) |
|---|---|---|---|---|
| Served chance (primary) | 0.00 | +0.87 (2.2 / 1.0) | 1.92 / 2.23 | 0.67 / 0.92 |
| Calibrated chance, flags as served | +0.24 (1.0) | +0.97 (2.5 / 1.0) | 1.92 / 2.23 | 0.64 / 0.82 |
| Calibrated chance and flags (< 95%) | +0.23 (1.0) | +1.54 (3.0 / 1.5) | 0.48 / 0.61 | 1.14 / 1.62 |

- Once the chance is recalibrated, about three in four of today's stars go (1.9 → 0.5 flags a team-week), the
  allowance is free more often and the spare list does more of the work (+1.5 synthetic). The list is worth most
  **after** the recalibration job, as its companion: the stars go, the insurance stays.
- The rule's own rank barely reads the chance: nearly every spare starter is served 100%, so the floor m0 ranks
  them and the order is the sub's expected points. A single m0 for everyone gives the same result (checked on the
  first frame: league +2.94 against +2.79, the same events).

## 5. Wiring (off)
- `scripts/derived_r6.py`: `"AUTOSUB_ANY": {"miss": 0.008}` in `VALUES` (the fixed frame's no-line starter-level
  miss rate, 2021-25); `ON` unchanged.
- `scripts/model.py`: `spare_auto_subs(players, slots, lineup, entries, settings)` and `early_game(ko)`; called once
  after `_plan_week`; the board gains `auto_sub_ranks` only when the switch is on (off: no key, board identical).
  It reads rule 5's finished plan and changes none of it: no card, no star, no lineup or number moves. Rows:
  `{rank, use, player_id, name, pos, sub: {player_id, name, pos}, deadline_utc, deadline_sast, text}`; `use` marks
  the rows the allowance left covers; `text` is rule 5's wording ("Auto-sub Hubbard for Evans by Sun 20:00.").
  QB, RB, WR, TE only (what the replay covered).
- `tests/test_autosub_any.py` (11 tests) in `OFFLINE_TESTS`; `tests/test_derived_r6.py`'s value list extended.
- Not touched: `build_board.py`, `index.html`, `display.py` (its `public_board` passes the key through; the rows
  carry no points, chance or weight).
- Live differences from the replay: the live rank uses the sub's `exp_pts` (our number × chance) where the replay
  used points a game; one m0, not two cells. Neither changes which pairs are named in the replay's terms.

## 6. What this finding touches elsewhere (not done here)
- `reports/availability_cuts.md` §2-3: "no line at all, starter-level: plays 96.2%" becomes about 99.2% once
  reserve-list rows leave the frame, so r0 (3.8%) in IN_DOUBT_P's objective is about 0.8%, close to the 0.4% of an
  unlisted full-practice starter. The derived 0.45 and SLIGHT_MISS 0.55 should be re-derived on the fixed frame
  before any switch; the decision replay there (+/− auto-sub points) carries the same artefact.
- The recalibration job: the low reading for healthy starters (served 92%, plays 99.6%) stands; the "served 100%,
  plays 96.2%" line does not.
- `scripts/dev/autosubs/run.py reserve_fix` is the fix to reuse (weekly roster status, 2021-26, in the shared cache).

## 7. Spec for the page (a later job; nothing built)
- **Where:** the last fold on This week, after Your lineup's IR band. Nowhere else: no suggestion, no chip, no
  star, no Waivers or Start/Sit line. Hidden when `board.auto_sub_ranks` is missing or empty, on a week with no
  game, and once every listed deadline has passed (`gameState`, the page clock).
- **Fold title:** "Auto-subs" with the count that fit the allowance left ("Auto-subs (2)"). Closed by default.
- **Rows, in `rank` order, `use` rows first:** one line each, the row's `text` as built ("Auto-sub Hubbard for
  Evans by Sun 20:00."), 44px high, tap opens nothing. Rows with `use` false sit under a muted "If one frees up"
  line, at most 2 shown. A row whose deadline has passed is dropped.
- **One muted line at the fold's end:** "Spare cover for starters who aren't in doubt." Nothing about how Sleeper
  works, no rate, no points.
- **Words:** ≤ 2 sentences and 140 characters (`model._say` already caps the row); no numbers but the deadline
  (rule 5: an auto-sub card has no numbers); never "slot", "if he plays" or "if active"; last names
  (`suggestions.short_names`, already applied).
- **Starters in doubt stay where they are** (their cards and stars, rule 5); they never appear in this fold.
- **Smoke test additions:** the fold is the last child of This week; no row text over 140 characters or with a
  digit outside the time; no "slot"; a board without the key shows no fold; nothing else on the page mentions a
  listed pair.

## 8. Not done
- No live build or board with the switch on.
- K and DEF: not in the replay, not in the list.
- The attentive-manager view rests on an undocumented Sleeper detail (whether a locked pair's bench player can
  still be started by hand); worth one check in the app before the fold ships.
- The league frame's lineups are best-on-value, not the managers' real lineups.
