# Head-coach and play-caller changes (research, 14 Dec 2026)

## Verdict: no model change. Display only.

- **Drop** every model variant. Re-weighting a team's games around a play-caller or head-coach change does not
  lower the error at any position, in the Base model or on the Blend's served number. For wide receivers (the
  owner's case) every form is level or worse on the rows it touches.
- **Nothing is wired.** No switch exists, because nothing passed. Nothing live changes.
- **Events are too few to settle it.** 26 lasting in-season caller changes in seven seasons give 162 graded WR
  starter rows. The effects we can rule out are large ones only (see "What 26 events can and can't show").
- **Proposed instead (described here, not built):** a league-wide "New play caller" alert and a card note,
  like the QB-change alert. It tells the owner the scheme changed and shows what moved, without moving the number.

The owner's words (14 Dec): "the scheme is different. It's not the same offense anymore … that should be like a
trigger to say, okay, something has changed." The trigger is worth showing. The data does not support acting on
it in the projection.

## The Chargers, from the data

| | What the data says |
|---|---|
| Who changed | **The offensive play caller, not the head coach.** Mike McDaniel called plays in Weeks 1–13. Shane Day called Week 14. Jim Harbaugh is head coach throughout. |
| Before | 14, 14, 16, 23, 17, 6, 9, 22, 23, 24, 10, 12 points. Week 12 (10 points) was DJ Uiagalelei's start; Herbert played the rest. |
| After | Week 14 at the Raiders: 41 points, Herbert at QB. |
| Pass rate | 52.7% of plays in Week 14, against 52.9% before. The offense did not throw more. |
| Johnston | 12.4% of targets before (10.6% over the last four) → 32.0%. 5.1 → 24.6 PPR points. |
| McConkey | 14.6% before (24.5% over the last four) → 28.0%. 10.6 → 18.0 PPR points. |
| Also true | **Tre Harris (16.4% of targets, 19.1% over the last four) did not play Week 14.** Part of both jumps is his absence, which the model already prices as a teammate out. |
| Snaps, routes | Week 14 snap counts were not published at the time of writing. Route data for 2026 does not exist (nflverse participation). |
| When it was known | The list we cached on 8 Dec still had McDaniel for Weeks 14–18; the 14 Dec copy has Day. The list is rewritten when a change happens, so one copy cannot date it. |

`python scripts/dev/coach_change/cc_lac.py` prints this for the latest change of any season (no team in the code).

## Events, 2020–26

Source: the hand-kept play-caller list (`all_playcallers.csv`: offensive caller, defensive caller and head coach
for every team-game) and nflverse `games.csv` for which games are played.

| | Count |
|---|---|
| In-season offensive-caller changes among played games | 40 |
| … one- or two-game fill-ins (the old caller comes back) | 7 |
| … the returns from those fill-ins | 7 |
| **… lasting changes** | **26** (4 with a new head coach, 22 with the same head coach) |
| In-season head-coach changes | 16 (11 kept the same play caller) |
| Off-season caller changes (team-seasons) | 95 |
| Off-season head-coach changes (team-seasons) | 51 |
| 2026 | Denver Week 5 (Sean Payton took the calls from Davis Webb) and the Chargers Week 14 |

Graded rows 2021–26 with a caller change on (second game under the new caller onward):
QB 179, RB 381, WR 613, TE 270. Among projected starters: QB 26, RB 101, WR 162, TE 41.

**What was known when.** Neither the list nor the schedule's coach field carries a date, and both are filled in
after the fact. So the first game after a change cannot be tested as "known before kickoff". Every variant below
therefore starts at the **second** game: by then the first game under the new caller is played and on record.
The first game is reported separately and labelled. The ledger keeps no dated copy of the list yet.

## Do shares move more after a change?

Method (`cc_describe.py`): each real change against a placebo, which is every team-season with no change, split at
the same game numbers (2,182 placebo splits from 187 team-seasons). ± is a bootstrap SE over events.

| First n games after, against all games before | Caller change (26) | Head coach only (11) | Placebo |
|---|---|---|---|
| Target distribution moved, n = 1 (0 = same, 1 = all different) | 0.362 ± 0.027 | 0.373 ± 0.029 | 0.327 ± 0.002 |
| … n = 2 | 0.306 ± 0.024 | 0.368 ± 0.034 | 0.282 |
| … n = 4 | 0.279 ± 0.018 | 0.334 ± 0.038 | 0.252 |
| RB carry distribution moved, n = 1 | 0.324 ± 0.042 | 0.291 ± 0.045 | 0.291 |
| Pass rate moved, n = 1 (absolute) | 0.077 ± 0.014 | 0.059 ± 0.012 | 0.088 |
| Top wide receiver by targets is a different player, n = 1 | 42% ± 10 | 64% ± 14 | 44% |
| … n = 4 | 35% ± 10 | 56% ± 17 | 37% |
| Team points a game, after minus before, n = 1 | **+4.0 ± 1.7** | +2.4 ± 2.3 | +0.2 |
| … n = 2 | +1.0 ± 1.0 | +2.9 ± 1.9 | +0.1 |
| … n = 4 | +0.4 ± 0.8 | +1.1 ± 1.6 | +0.1 |

- Targets move about 10% more than usual after a caller change (z 1.0–1.5 at each horizon). Small, and not
  significant.
- The top wide receiver changes no more often than on any team (42% against 44%).
- The pass rate moves no more than usual.
- **The first game is a bounce.** Teams score 4 points more in the first game under a new caller (z 2.4), 1 more
  over two games and 0.4 over four. Callers are fired after bad games; some of this is the bad run ending. The
  Chargers' 41 fits the pattern and is not a new level.
- With the same QB before and after, the picture is the same (22, 15 and 10 events).

## Do the new games deserve more weight?

A player's target share in the next game, regressed on his share before the split and his share over the n games
after it. "Weight on the new games" is the new games' share of the two coefficients.

| After n games | Caller change | Head coach only | Placebo |
|---|---|---|---|
| 1 | 0.44 ± 0.08 | 0.62 ± 0.13 | 0.46 ± 0.01 |
| 2 | 0.63 ± 0.07 | 0.90 ± 0.16 | 0.62 ± 0.01 |
| 3 | 0.84 ± 0.15 | 1.05 ± 0.17 | 0.71 ± 0.02 |

- **After a caller change the new games deserve the same weight as recent games on any team.** One game is worth
  44% against 46%; two games 63% against 62%.
- By position (after 2 games): WR 0.57 ± 0.12 against 0.65; TE 0.68 ± 0.19 against 0.62; RB too wide to read.
- A head-coach change with the same caller leans the other way (z 1.3, 1.8, 2.0), on 9–11 events. It did not turn
  into accuracy (`share_hc` below), so it stays a note.

## Do our models miss after a change?

Actual minus our number, points, ± SE clustered by team-game. Our numbers are medians, so every group sits about
+1 above zero; read each row against "no change".

| Base model (`own_model`) | No change | First game after* | Game 2 | Games 3–4 | Game 5+ | All change rows |
|---|---|---|---|---|---|---|
| QB | +0.78 ± 0.21 | +1.71 ± 1.43 | −0.56 ± 1.31 | +0.41 ± 1.27 | +0.70 ± 1.11 | +0.39 ± 0.73 (n 179) |
| RB | +1.31 ± 0.08 | +2.40 ± 0.68 | +1.34 ± 0.64 | +1.90 ± 0.77 | +0.68 ± 0.41 | +1.11 ± 0.33 (n 381) |
| WR | +1.12 ± 0.07 | +1.17 ± 0.51 | +0.37 ± 0.60 | +0.46 ± 0.49 | +1.71 ± 0.41 | +1.12 ± 0.29 (n 613) |
| TE | +1.19 ± 0.08 | +1.59 ± 0.65 | +0.93 ± 0.71 | +0.62 ± 0.57 | +1.51 ± 0.39 | +1.15 ± 0.29 (n 270) |

| Blend (served) | No change | First game after* | Game 2 | Games 3–4 | Game 5+ | All change rows |
|---|---|---|---|---|---|---|
| RB | +1.45 ± 0.07 | +2.50 ± 0.62 | +1.68 ± 0.60 | +2.00 ± 0.72 | +1.17 ± 0.35 | +1.44 ± 0.29 (n 448) |
| WR | +1.48 ± 0.06 | +1.48 ± 0.44 | +0.84 ± 0.50 | +1.01 ± 0.42 | +1.93 ± 0.31 | +1.53 ± 0.23 (n 789) |
| TE | +1.12 ± 0.06 | +1.33 ± 0.46 | +0.90 ± 0.52 | +0.78 ± 0.42 | +1.16 ± 0.26 | +1.02 ± 0.20 (n 431) |

\* From the list as it stands today; not knowable before kickoff in history.

- **No systematic miss.** All-change-rows bias equals the no-change bias at every position, in both models.
- The team's top wide receiver before the change (Base): +0.44 ± 0.75 (n 121). The other receivers: +1.29 ± 0.30
  (n 492). Neither differs from +1.12. The old WR1 is not over-projected; the others are not under-projected.
- Starters (Base, all change rows): RB +0.22 ± 0.95, WR +1.38 ± 0.74, TE +0.71 ± 1.18, against +1.23, +1.00 and
  +0.94 with no change.
- RBs in the first game after a change run about 1 point over (z 1.6), in step with the team's scoring bounce. It
  is one of some 60 cells, and that game can't be dated.
- Error size (MAE) on change rows is no higher than elsewhere (WR 4.56 against 4.72).
- The Blend already reads the caller's tenure (`t_opc_games`, `t_opc_new`, `t_opc_moved` in the feature store;
  median 5–6 games on change rows, 22 elsewhere). The Base has the head coach's pass lean (`coach`) and the team
  pass-rate shift.

## Variants

Rolling origin 2021–26, identical graded rows, paired, clustered by team-game, seasons pooled equally. The
no-change control scores exactly 0, and so does the rebuilt-fields control. Primaries were named in the scripts
before scoring. A change row is one with a caller change on, from the second game.

Inputs are "after the change minus before", shrunk by n / (n + K), n the player's games under the new caller:
`cc_dxtgt` (target share × the team's targets), `cc_dxcar` (RB carry share × the team's RB carries), `cc_dpts`
(league points), `cc_dsnap` (snap share), `cc_dpass` (team pass rate, QB), `cc_on` (a flag).

### Base model (`cc_base.py`)

Cells: pooled % (z) · seasons won or tied of 6 · 2026 % (z) · change rows % (z).

| Variant | RB | WR | TE |
|---|---|---|---|
| **share (primary):** `cc_dxtgt`, RB also `cc_dxcar`, K 2 | −0.08 (−1.6) · 3 · +0.07 (1.1) · −0.97 (−1.2) | 0.00 (−0.2) · 5 · 0.00 (0.2) · −0.60 (−1.8) | +0.02 (0.5) · 5 · +0.06 (0.8) · +0.61 (0.7) |
| share, K 1 | −0.10 (−1.7) · 3 · +0.08 · −1.00 (−1.1) | −0.01 (−0.5) · 4 · 0.00 · −0.62 (−2.0) | +0.02 (0.6) · 5 · +0.06 · +0.62 (0.7) |
| share, K 4 | −0.07 (−1.5) · 3 · +0.06 · −0.91 (−1.2) | 0.00 (0.0) · 5 · 0.00 · −0.60 (−1.7) | +0.02 (0.4) · 5 · +0.05 · +0.67 (0.8) |
| pts: `cc_dpts` | −0.02 (−0.6) · 5 · 0.00 · −0.63 (−1.2) | −0.04 (−1.8) · 4 · −0.01 · −0.73 (−1.7) | +0.05 (0.8) · 6 · +0.07 (0.9) · +0.89 (0.7) |
| all five inputs | −0.12 (−1.5) · 4 · +0.07 · −1.80 (−1.6) | −0.03 (−0.6) · 4 · 0.00 · −1.23 (−1.6) | −0.05 (−0.6) · 5 · +0.09 · +0.13 (0.1) |
| on: the flag alone (a level shift) | −0.04 (−1.5) · 3 · −0.01 (−1.2) · −0.42 (−1.1) | 0.00 (0.0) · 5 · −0.01 · +0.16 (0.6) | −0.01 (−1.4) · 4 · 0.00 · −0.01 (−0.1) |
| share, caller **or** head coach | −0.07 (−1.6) · 4 · +0.03 · −0.91 (−1.3) | 0.00 (0.0) · 4 · 0.00 · −0.25 (−0.8) | +0.01 (0.2) · 5 · +0.06 · +0.27 (0.3) |
| share, head-coach change | −0.04 (−0.8) · 3 · 0.00 · −1.89 (−1.0) | +0.01 (0.3) · 5 · +0.01 · −0.13 (−0.2) | −0.05 (−0.9) · 4 · −0.01 · −0.14 (−0.1) |
| **reset:** pre-change games count as last season's (half weight, out of the recent-usage window), every field rebuilt | 0.00 (−0.1) · 5 · +0.02 · −0.66 (−1.1) | −0.04 (−1.4) · 6 · −0.05 (−0.9) · −0.88 (−1.6) | −0.07 (−1.4) · 4 · +0.10 (1.7) · −1.31 (−1.5) |
| reset, caller or head coach | +0.03 (0.7) · 6 · −0.01 · −0.53 (−0.9) | −0.04 (−1.2) · 4 · −0.03 · −1.10 (−2.2) | −0.02 (−0.3) · 5 · +0.12 · −1.19 (−1.5) |
| placebo: the same share inputs on teams with no change | −0.02 (−0.3) | −0.03 (−1.4) | −0.06 (−1.1) |
| placebo, points | −0.01 (−0.1) | −0.02 (−1.4) | +0.01 (0.1) |

QB primary (`cc_dpts`, `cc_dpass`): −0.15% (z −1.2), 5 of 6, 2026 +0.09% (z 0.5), change rows −1.07% (z −0.7).
QB flag alone: −0.11% (z −1.1).

Change rows among starters, primary: RB −1.13% (n 101), WR −0.28% (z −0.7, n 162), TE −0.58% (n 41).

### Blend, served number (`cc_blend.py`)

A walk-forward correction on change rows: served + b × input, b by least absolute deviations on the change rows
of earlier weeks (0 until 150 exist), floored at 0.

| Variant | RB | WR | TE |
|---|---|---|---|
| **resid_share (primary)** | −0.01 (−0.4) · 4 · +0.05 (1.2) · +0.26 (0.6) | −0.01 (−0.6) · 5 · −0.01 (−1.1) · −0.29 (−0.7) | +0.01 (0.8) · 6 · +0.04 (1.5) · +0.39 (1.5) |
| resid_pts | −0.04 (−1.5) · 6 · +0.01 · −0.53 (−1.0) | −0.01 (−0.4) · 6 · −0.01 · −0.10 (−0.4) | +0.03 (1.4) · 6 · +0.08 (1.7) · +0.99 (2.2) |
| resid_on (a constant) | −0.02 (−1.4) | 0.00 (−2.0) | 0.00 (0.5) |
| lean50 (change rows lean half-way to the Base) | +0.01 (0.5) · change rows +0.39 (1.3) | −0.03 (−1.0) · starters −2.73 (−2.4) | 0.00 (−0.2) |

Change-row starters, primary: RB −0.94% (z −1.4), WR +0.40%, TE −0.34% (z −0.6).

### Event subsets (`own_views`), Base primary against the control

| Subset | RB | WR | TE |
|---|---|---|---|
| QB change | −0.17% (z −1.3), n 714 | 0.00% (−0.1), n 1,050 | +0.03% (0.3), n 390 |
| A teammate out | −0.18% (−1.5), n 1,955 | +0.01% (0.4), n 3,268 | +0.02% (0.3), n 1,511 |
| Returners | 0.00% (0.0), n 701 | −0.08% (−1.7), n 1,202 | −0.12% (−0.9), n 736 |
| A new team | +0.14% (1.1), n 362 | +0.05% (1.1), n 638 | −0.13% (−2.9), n 238 |

QB primary on QB returners: −0.46% (z −1.1), n 321.

The player-season view (top and bottom 10% of residuals, catch-up speed) was not run: no variant moved the
pooled error by more than 0.1%, so the two models' player-season residuals are the same to the second decimal.

### Reading against the adoption rules

| Position | 2-SE path | Sound-and-not-harmful path (pooled, 2026 and change-rows z all ≥ −1) |
|---|---|---|
| WR | Fails (0.00%) | **Fails:** change rows z −1.8 (Base primary); reset z −1.6 |
| RB | Fails (−0.08%) | **Fails:** pooled z −1.6, change rows z −1.2 |
| QB | Fails (−0.15%) | **Fails:** pooled z −1.2 |
| TE | Fails (+0.02%, z 0.5) | Clears the three z bars (0.5, 0.8, 0.7), **not adopted:** see below |

**Why TE is not treated as a pass.** The sound path is for a change that "models something real and measured".
The measurement here says the opposite: after a caller change a TE's new games deserve 0.68 ± 0.19 of the weight
against 0.62 on any team. The gain is +0.02% of the error, comes from non-starters (starters −0.58% in the Base,
−0.34% in the Blend), and TE is one position of four with the others negative. The literal reset is negative at
TE (change rows −1.31%, z −1.5). If the chief of staff reads the rule the other way, the wiring would be a TE
input `cc_dxtgt` behind an off switch; it needs the play-caller list in the live build, which the Base model does
not read today.

## What 26 events can and can't show

- The weight on new games after a caller change is measured to ± 0.08. A doubling (0.46 → 0.9) would show; a
  modest extra weight (0.46 → 0.55) would not.
- On change rows the paired SE is about 0.5% of the error for WR and 0.8% for RB and TE. A real gain under about
  1% on those rows cannot be told from zero, and 1% on 613 of 11,238 WR rows is 0.05% pooled: a tenth of the
  2-SE path's 0.5% floor.
- So this hypothesis can never clear the 2-SE path on in-season changes alone. It could only come in on the
  sound path, and for that the direction would have to show. It doesn't.
- Roughly four new events a season. Re-test after 2028, or sooner if route data for the current season appears.

## Proposed display-only trigger (not built)

Modelled on the QB-change alert (`board.qb_changes`, `scripts/qb_changes.py`).

- **`board.caller_changes`:** every team whose offensive play caller or head coach for the coming game is not
  the one who called its first game this season, with five or fewer games under the new one. Old → new, which
  role changed, games played under the new one.
- **On the card and in Players to gamble on:** "New play caller (Shane Day, 1 game): roles can shift. Our number
  still counts the earlier games." With the team's before → after target shares once a game is played (the
  `cc_lac.py` table), and a "teammate out" tag when one explains part of the move, as with Tre Harris.
- **One honest line under it,** from this study: "After 26 changes since 2020: teams scored 4 more points in the
  first game and 0.4 more over four. Target shares moved about a tenth more than usual."
- **No hit rate, so not a gamble trigger of its own.** Players to gamble on shows each trigger's hit rate; this
  one has none worth quoting. It can annotate a row another trigger surfaced.
- **Data:** the play-caller list (already fetched for the Blend's store as `all_playcallers.csv`). It is kept by
  hand by one person and lagged this change by up to six days, so the alert must show the list's fetch time and
  say nothing when the list is silent. **Save a dated copy with each build's ledger signals** (the foundation
  design's Q4 already asks for this); from then on the first game after a change becomes testable.
- **Tests it would need:** the regime state on a synthetic list (already in
  `tests/test_coach_change_research.py`: no change before a game under the new caller, never a later or unplayed
  game, a fill-in ends when the old caller is back), and a page smoke rule for the alert.

## Tried and dropped

- A level shift on change rows (`on`, `resid_on`): nothing, as `reports/team_state.md` found for fired head
  coaches against Sleeper (+0.67 ± 0.34, "noise-level").
- Share, points and snap deltas across the change, three shrinkage strengths, alone and together.
- The regime reset of every history field (pre-change games as last season's), for a caller change and for
  caller-or-head-coach.
- Head-coach changes on their own; caller or head coach together.
- QB: points and team pass-rate deltas.
- Blend: residual corrections on the same inputs; leaning change rows to the Base.
- Not tried: re-weighting inside the volume model's 75/25 share blend (`vol`, `share`). It needs the matrix rows
  rebuilt for seven seasons, and the Base inputs built on the same games showed nothing to find. Retraining the
  Blend's members with a regime-weighted history, for the same reason. Off-season caller changes (95
  team-seasons): a different question (how much of last season carries over), already partly in the Blend's
  `t_opc_new` and `t_opc_moved`.

## Files

- `scripts/dev/coach_change/cc_common.py`: the list, regimes, the point-in-time state.
- `cc_events.py` (events and the two dated copies), `cc_describe.py` (movement and weights), `cc_base.py` (Base
  bias and variants), `cc_blend.py` (Blend bias and corrections), `cc_lac.py` (the live check).
- `tests/test_coach_change_research.py`: six offline tests of the regime state; standard library only, passes with
  numpy hidden; reading unplayed games in `state` fails one.
- Results: `.cache/coach_change/{events,describe,base,blend}.json` (not committed).
- Blend inputs: matrices of the FIELDS_VERSION 15 rebuild and `origin/blend-train` 7a8133d walk-forward files.
  The list copy of 14 Dec 2026 is `.cache/coach_change/all_playcallers_2026-12-14.csv`.
