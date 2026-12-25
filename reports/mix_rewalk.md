# Mix re-walk: the teammate-in-doubt mix on the served number, and WR's share window (25 Dec 2026)

Research only: nothing live changed and no switch was touched. This answers the two fails left open in `reports/season_rescore_gaps.md` (the mix at RB and for RB, WR and TE together, checked there only on the 7 Dec saved table) and re-walks WR's share window. Registry: `reports/registry/mix_rewalk.jsonl`. This report supersedes the two worker notes, `reports/mix_rewalk_t1.md` and `reports/mix_rewalk_t2.md`, which are kept for their detail.

**Not finished, read this first:**
- **WR share window on the served (Blend) number is not scored.** It needs a Blend store rebuilt with WR reading 4 games, which this job could not make. Only the Base model's number is scored for that item.
- **539 graded Blend rows with a teammate in doubt are not scored.** The Base model's walk does not grade them, so the registered rule drops them. Live, the mix moves such rows.
- **This week's boards give the mix's move only to about 0.1 to 0.25 points** (section 4): the saved boards do not carry the number without the mix.
- The join lost almost nothing and is not concentrated in 2021 or 2026: 22 RB rows of 23,260 Base rows (12 of them in 2023, none in 2021 or 2026); WR and TE lost none.

Every verdict is `protocol.verdict` under rule season-equal-r2-2026-12-24: every season counts the same, 2026 is one season of six, and a season blocks only below z -2. A = without the change, B = with it. Gain + = B better. Rows 2021-26, each week predicted from earlier data, paired on identical rows, SE clustered by team-game. The control (A against A) is exactly 0 everywhere. Nothing was tuned.

## 1. The answers

1. **The mix for RB, WR and TE together passes on the served number (sound path), narrowly.** Miss size is level: 4.4651 with and without it (-0.00004 pts, z -0.05). Pick-right on close pairs goes from 53.25% to 53.30% (141,271 pairs). The worst season is 2022 at z -1.97, against a block below -2.
2. **RB, WR and TE each pass on the served number (sound path).** RB: miss size 4.6838 to 4.6831 (+0.016%, z +0.30), pick-right 53.68% to 53.79%, worst season 2022 at z -1.47. WR: 4.6780 to 4.6785 (-0.010%, z -0.44), pick-right 52.87% to 52.90%. TE: 3.7078 to 3.7077 (+0.002%, z +0.05), pick-right 54.10% to 54.13%, worst season 2022 at z -1.85.
3. **Is 2022 still below z -2? Not on the number the page serves; yes on the Base model's own number for all three together.** RB: -2.08 on 7 Dec, -1.87 on the Base number today, -1.47 served. Together: -2.32 on 7 Dec, -2.21 on the Base number today (that form would still be blocked), -1.97 served.
4. **WR share window, 12 games against 4: fails on the Base model, exactly as read this morning.** Miss size 4.7150 to 4.7149 (+0.004%, z +0.62) and pick-right 52.89% to 52.96% are level to slightly better. It fails because it is worse on the rows it targets (teammate out: z -1.54, 3,263 rows). 2026 carries most of that (z -2.89 on 305 rows); the other five seasons pool to about z -0.4. The served number is not scored.
5. **Switching the mix off would change no start or sit on this week's 12 boards.** It moves 16 rostered players on 9 boards by +0.1 to +2.4 points. None is on the owner's board or his opponent's.

## 2. The table

Primaries first, then every diagnostic. Only a primary can adopt. "Served Blend" is the number the page serves this week; "Base model" is the Base model's own number. Miss size is the seasons-equal MAE of A. Close pairs are two players of one position and week whose A numbers are within 1.0.

| Item | Number scored | Base miss size (MAE) | Pooled gain | Pooled z | Pick-right, close pairs A -> B (pairs) | z 2021 / 22 / 23 / 24 / 25 / 26 | Moved-rows (or teammate-out) z (n) | Verdict (season rule) | Live today | If it flipped |
|---|---|---|---|---|---|---|---|---|---|---|
| Teammate-in-doubt mix, RB+WR+TE (PRIMARY) | served Blend | 4.4651 | -0.00004 pts (-0.001%) | -0.05 | 53.25% -> 53.30% (141,271) | -0.16 / -1.97 / -0.05 / +1.16 / -0.23 / +1.29 | +0.11 (3,086) | passes, sound path | on: `with_without.MIX` True, `MIX_POS` RB, WR, TE | `with_without.MIX = False` |
| Teammate-in-doubt mix, RB (PRIMARY) | served Blend | 4.6838 | +0.00074 pts (+0.016%) | +0.30 | 53.68% -> 53.79% (29,350) | -0.15 / -1.47 / +0.11 / +0.49 / +0.31 / +1.57 | +0.55 (862) | passes, sound path | on: `with_without.MIX_POS` has RB | take RB out of `MIX_POS` |
| Teammate-in-doubt mix, WR (PRIMARY) | served Blend | 4.6780 | -0.00049 pts (-0.010%) | -0.44 | 52.87% -> 52.90% (87,332) | -0.66 / -0.61 / -0.08 / +0.29 / -0.86 / +0.74 | -0.24 (1,502) | passes, sound path | on: `with_without.MIX_POS` has WR | take WR out of `MIX_POS` |
| Teammate-in-doubt mix, TE (PRIMARY) | served Blend | 3.7078 | +0.00007 pts (+0.002%) | +0.05 | 54.10% -> 54.13% (24,589) | +0.99 / -1.85 / -1.04 / +1.31 / +0.00 / -0.68 | -0.24 (722) | passes, sound path | on: `with_without.MIX_POS` has TE | take TE out of `MIX_POS` |
| WR share window 12 against 4 (PRIMARY) | Base model | 4.7150 | +0.00018 pts (+0.004%) | +0.62 | 52.89% -> 52.96% (84,263) | +0.56 / -0.13 / +0.02 / +1.37 / +1.16 / -1.42 | -1.54 (3,263) | FAILS: worse on the rows it targets (z -1.54, n 3263) | on: `own_model.R4_VALUES["PART_N"]["WR"]` = 12 | remove the entry (WR reads 4): a Blend input, FIELDS_VERSION bump and blend-train rebuild |
| WR share window 12 against 4 (PRIMARY) | served Blend | NOT SCORED | - | - | - | - | - | not scored: needs a Blend store rebuild at PART_N 4 | as the row above | as the row above |
| Mix on the Base number, same rows, RB+WR+TE | Base model | 4.4831 | -0.00027 pts (-0.006%) | -0.28 | 53.16% -> 53.12% (136,580) | -0.43 / -2.21 / +0.20 / +0.74 / +0.02 / +1.22 | -0.08 (3,086) | diagnostic, cannot adopt; a season is below -2: 2022 (z -2.21) | not served in this form | nothing: a diagnostic |
| Mix on the Base number, same rows, RB | Base model | 4.6924 | -0.00001 pts (-0.000%) | -0.00 | 53.31% -> 53.33% (28,569) | -0.31 / -1.87 / +0.21 / +0.21 / +0.36 / +1.51 | +0.25 (862) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Mix on the Base number, same rows, WR | Base model | 4.7081 | -0.00062 pts (-0.013%) | -0.51 | 52.94% -> 52.89% (84,169) | -0.70 / -0.70 / +0.13 / -0.12 / -0.87 / +0.76 | -0.29 (1,502) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Mix on the Base number, same rows, TE | Base model | 3.7115 | +0.00034 pts (+0.009%) | +0.24 | 53.72% -> 53.71% (23,842) | +0.77 / -1.84 / -0.58 / +1.39 / +0.58 / -0.72 | -0.00 (722) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Mix on the Base number, 7 Dec form (every Base row, no floor at 0), RB+WR+TE | Base model | 4.4811 | -0.00027 pts (-0.006%) | -0.28 | 53.16% -> 53.13% (136,852) | -0.43 / -2.21 / +0.19 / +0.73 / +0.02 / +1.22 | -0.08 (3,091) | diagnostic, cannot adopt; a season is below -2: 2022 (z -2.21) | not served in this form | nothing: a diagnostic |
| Mix on the Base number, 7 Dec form (every Base row, no floor at 0), RB | Base model | 4.6853 | -0.00003 pts (-0.001%) | -0.01 | 53.34% -> 53.35% (28,841) | -0.31 / -1.87 / +0.20 / +0.20 / +0.36 / +1.51 | +0.24 (867) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Mix on the Base number, 7 Dec form (every Base row, no floor at 0), WR | Base model | 4.7081 | -0.00062 pts (-0.013%) | -0.51 | 52.94% -> 52.89% (84,169) | -0.70 / -0.70 / +0.13 / -0.12 / -0.87 / +0.76 | -0.29 (1,502) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Mix on the Base number, 7 Dec form (every Base row, no floor at 0), TE | Base model | 3.7115 | +0.00034 pts (+0.009%) | +0.24 | 53.72% -> 53.71% (23,842) | +0.77 / -1.84 / -0.58 / +1.39 / +0.58 / -0.72 | -0.00 (722) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Teammate always plays, RB+WR+TE | served Blend | 4.4651 | -0.00424 pts (-0.095%) | -4.17 | 53.25% -> 53.14% (141,265) | -1.95 / -1.77 / -1.48 / -2.18 / -1.82 / -1.08 | -4.32 (3,086) | diagnostic, cannot adopt; a season is below -2: 2024 (z -2.18) | not served in this form | nothing: a diagnostic |
| Teammate always plays, RB | served Blend | 4.6838 | -0.00799 pts (-0.171%) | -3.36 | 53.68% -> 53.37% (29,348) | -1.99 / -1.94 / +0.18 / -2.24 / -1.46 / -0.10 | -3.44 (862) | diagnostic, cannot adopt; a season is below -2: 2024 (z -2.24) | not served in this form | nothing: a diagnostic |
| Teammate always plays, WR | served Blend | 4.6780 | -0.00321 pts (-0.069%) | -2.62 | 52.87% -> 52.80% (87,328) | -0.93 / -0.32 / -2.06 / -0.64 / -1.78 / -0.95 | -2.76 (1,502) | diagnostic, cannot adopt; a season is below -2: 2023 (z -2.06) | not served in this form | nothing: a diagnostic |
| Teammate always plays, TE | served Blend | 3.7078 | -0.00136 pts (-0.037%) | -1.12 | 54.10% -> 54.07% (24,589) | -0.51 / -1.07 / -1.95 / -1.17 / +0.99 / -0.61 | -0.89 (722) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Teammate always sits, RB+WR+TE | served Blend | 4.4651 | -0.00807 pts (-0.181%) | -2.82 | 53.25% -> 53.02% (141,271) | -2.02 / -2.60 / -0.61 / -0.13 / -1.49 / +0.70 | -2.57 (3,086) | diagnostic, cannot adopt; a season is below -2: 2021 (z -2.02), 2022 (z -2.60) | not served in this form | nothing: a diagnostic |
| Teammate always sits, RB | served Blend | 4.6838 | -0.01225 pts (-0.262%) | -1.77 | 53.68% -> 53.51% (29,350) | -1.95 / -1.97 / +0.17 / -0.19 / -0.55 / +1.52 | -1.47 (862) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Teammate always sits, WR | served Blend | 4.6780 | -0.00645 pts (-0.138%) | -1.87 | 52.87% -> 52.61% (87,332) | -1.20 / -1.17 / -0.98 / -0.29 / -1.36 / +0.39 | -1.59 (1,502) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Teammate always sits, TE | served Blend | 3.7078 | -0.00557 pts (-0.150%) | -1.49 | 54.10% -> 53.90% (24,589) | +0.43 / -2.40 / -0.85 / +0.56 / -0.75 / -1.00 | -1.68 (722) | diagnostic, cannot adopt; a season is below -2: 2022 (z -2.40) | not served in this form | nothing: a diagnostic |
| Outcome known (never adoptable), RB+WR+TE | served Blend | 4.4651 | +0.00371 pts (+0.083%) | +3.03 | 53.25% -> 53.42% (141,271) | +1.60 / +1.21 / +1.75 / +0.44 / +0.94 / +1.40 | +2.95 (3,086) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Outcome known (never adoptable), RB | served Blend | 4.6838 | +0.00852 pts (+0.182%) | +2.61 | 53.68% -> 54.02% (29,350) | +1.47 / +1.42 / +1.11 / -0.39 / +1.25 / +1.42 | +2.71 (862) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Outcome known (never adoptable), WR | served Blend | 4.6780 | +0.00283 pts (+0.060%) | +2.06 | 52.87% -> 53.04% (87,332) | +0.97 / +0.75 / +1.17 / +0.75 / -1.25 / +1.59 | +1.96 (1,502) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Outcome known (never adoptable), TE | served Blend | 3.7078 | -0.00080 pts (-0.022%) | -0.49 | 54.10% -> 54.08% (24,589) | +0.74 / -0.88 / -1.27 / +0.66 / +0.73 / -1.08 | -0.66 (722) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Mix on, dropped rows given the Base number, RB+WR+TE | served Blend (Base on the dropped rows) | 4.4631 | -0.00005 pts (-0.001%) | -0.05 | 53.26% -> 53.31% (141,547) | -0.16 / -1.97 / -0.06 / +1.15 / -0.23 / +1.29 | +0.11 (3,091) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Mix on, dropped rows given the Base number, RB | served Blend (Base on the dropped rows) | 4.6767 | +0.00072 pts (+0.015%) | +0.29 | 53.71% -> 53.81% (29,626) | -0.15 / -1.47 / +0.10 / +0.48 / +0.31 / +1.57 | +0.54 (867) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Mix on, dropped rows given the Base number, WR | served Blend (Base on the dropped rows) | 4.6780 | -0.00049 pts (-0.010%) | -0.44 | 52.87% -> 52.90% (87,332) | -0.66 / -0.61 / -0.08 / +0.29 / -0.86 / +0.74 | -0.24 (1,502) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |
| Mix on, dropped rows given the Base number, TE | served Blend (Base on the dropped rows) | 3.7078 | +0.00007 pts (+0.002%) | +0.05 | 54.10% -> 54.13% (24,589) | +0.99 / -1.85 / -1.04 / +1.31 / +0.00 / -0.68 | -0.24 (722) | diagnostic, cannot adopt | not served in this form | nothing: a diagnostic |

Notes on the table:
- Moved-rows z counts every row with a teammate-in-doubt flip. 54 of the 3,086 have a move of exactly 0.
- The mix beats both fixed readings (he always plays, he always sits) at every position.
- "Outcome known" is the ceiling for a better chance of playing: about 0.08% together, 0.18% at RB, nothing at TE.
- On the moved rows alone, 2022 for all three together is z -2.03. The season check reads all rows (z -1.97), as the rule says.
- WR share window by season on teammate-out rows: -0.11 / -1.18 / -0.41 / +0.11 / +0.75 / -2.89 (713 / 607 / 565 / 483 / 590 / 305 rows). Pick-right on close pairs with such a row: 53.22% to 53.29% (41,987 pairs).

## 3. What flips against `reports/season_rescore_gaps.md`

That report had two fails on the mix, both read from the 7 Dec run's saved table. Both pass today on the served number.

| Item | 7 Dec saved table (Base number then) | Base number today (7 Dec form) | Served number today | Verdict then -> now |
|---|---|---|---|---|
| Mix, RB+WR+TE: 2022 z | -2.32 | -2.21 | -1.97 | FAILS -> passes, sound path (served); the Base form still fails |
| Mix, RB+WR+TE: pooled z | -0.36 | -0.28 | -0.05 | |
| Mix, RB: 2022 z | -2.08 | -1.87 | -1.47 | FAILS -> passes, sound path (both numbers) |
| Mix, RB: pooled z | -0.07 | -0.01 | +0.30 | |
| Mix, WR | pooled -0.60, worst season -1.26 | pooled -0.51 | pooled -0.44, worst season -0.86 | passes -> passes |
| Mix, TE | not listed | pooled +0.24 | pooled +0.05, worst season -1.85 | new: passes |
| WR share window 12 (Base) | pooled +0.62, teammate-out z -1.54 | the same on every row | not scored | FAILS -> FAILS |

Why the numbers moved:
- **Rows: almost not at all.** 23,278 Base rows then, 23,260 now. 441 teammate-in-doubt flips both times. Rows with a flip: 3,093 then, 3,091 now.
- **The Base model changed since 7 Dec.** On the same form, 2022 at RB moved from -2.08 to -1.87 and together from -2.32 to -2.21.
- **The Blend is a different number.** The mix's move is added to the served number, not the Base number. That takes 2022 at RB from -1.87 to -1.47 and together from -2.21 to -1.97.
- **What 2022 looks like (a description, not a tuning input).** On the Base number 67 team-weeks were moved, 40 for the worse, 21.2 points of miss size in all. Nine of the ten largest are a Questionable star who played (Andrews, Lamb twice, Jacobs three times, Fournette, McCaffrey), so the "he sits" share cost his teammates. The table is in `reports/mix_rewalk_t2.md` section 4.

## 4. What switching would change on this week's boards (no switch is made)

Read from the 12 boards saved on Thu 24 Dec 2026 09:55 SAST (Week 16), with no rebuild.

**What the saved boards carry, and what they do not.** Each moved roster row carries the teammate in doubt, his chance, and the row's number if he sits and if he plays. They do not carry the number without the mix: the published boards drop the factor table, and the one full board saved (the owner's) has no moved row. So "without" below is an estimate: the number with the mix less (1 - chance) x (sits - plays), which reads today's number as "he plays". Over 2021-26 the Base number is within 0.25 points of "he plays" on 90% of moved rows (median 0.03). The one row with two teammates in doubt (Golden) pins it: the boards imply 12.3 without, the estimate says 12.2.

| Board | Player | Teammate in doubt (chance to play) | If he sits / plays | With the mix | Without (estimate) | Move | Start or sit changed? |
|---|---|---|---|---|---|---|---|
| 11 Questionable at Best (owner) | none | | | | | | no row moves; opponent (King Henry's Court) has none either, so the 61% matchup odds stand |
| 1 Brookshank Redemption | Tony Pollard, RB, TEN | Tate (70%) | 17.7 / 16.9 | 17.1 | 16.9 | +0.2 | no: starts; best bench RB 9.3 |
| 1 Brookshank Redemption | Jaxon Smith-Njigba, WR, SEA | Charbonnet (70%) | 21.4 / 20.2 | 20.6 | 20.2 | +0.4 | no: starts; best bench WR 8.2 |
| 2 Joshank Redemption | Josh Jacobs, RB, GB (82% to play himself) | Watson (82%) | 12.7 / 11.8 | 12.0* | 11.8* | +0.2 | no: starts at FLEX, 9.8 expected; best bench 5.6 |
| 3 We will we will Brock you | Matthew Golden, WR, GB | Watson (82%), Jacobs (82%) | 17.4 / 12.2 and 13.6 / 12.3 | 13.4 | 12.2 | +1.2 | no: starts; no bench player fits |
| 4 Brown's Recovery Centre | Antonio Williams, WR, WAS (82%) | Diggs (68%) | 10.8 / 7.7 | 8.2* | 7.2* | +1.0 | no: bench, 6.8 expected against the weakest WR starter's 9.0; not a close call either way |
| 5 Tee'z Nuts | Jameson Williams, WR, DET | St. Brown (87%) | 17.1 / 13.3 | 13.8 | 13.3 | +0.5 | no: starts; best bench WR 6.4 |
| 6 Wentz upon a time | Harold Fannin Jr., TE, CLE | Concepcion (82%) | 11.5 / 10.7 | 10.8 | 10.7 | +0.1 | no: starts at FLEX; Hall 10.3 stays behind (gap 0.5 -> 0.4); a close call either way |
| 6 Wentz upon a time | Ja'Marr Chase, WR, CIN | Brown (68%) | 23.9 / 22.4 | 22.9 | 22.4 | +0.5 | no |
| 7 Noah Kniggas In Paris | Sam LaPorta, TE, DET | St. Brown (87%) | 11.1 / 10.2 | 10.3 | 10.2 | +0.1 | no: no bench player fits |
| 7 Noah Kniggas In Paris | Jahmyr Gibbs, RB, DET | St. Brown (87%) | 30.1 / 27.6 | 27.9 | 27.6 | +0.3 | no |
| 8 O-Bijan Kenobi | Samaje Perine, RB, CIN (68%) | Brown (68%) | 14.0 / 6.6 | 9.0* | 6.6* | +2.4 | no: bench, 6.1 expected (4.5 without) against the weakest starter's 9.4 |
| 8 O-Bijan Kenobi | Tee Higgins, WR, CIN | Brown (68%) | 14.9 / 13.8 | 14.2 | 13.8 | +0.4 | no |
| 8 O-Bijan Kenobi | Bijan Robinson, RB, ATL (70%) | London (82%) | 14.3 / 13.3 | 13.5* | 13.3* | +0.2 | no: starts in doubt with Harvey (11.6) behind him; a close call either way |
| 12 LAW’s Daybreakers | Quinshon Judkins, RB, CLE (68%) | Concepcion (82%) | 10.3 / 9.4 | 9.6* | 9.4* | +0.2 | no: starts in doubt with Mason (7.1) behind him; a close call either way |
| 12 LAW’s Daybreakers | Denzel Boston, WR, CLE | Concepcion (82%) | 8.7 / 6.5 | 6.9 | 6.5 | +0.4 | no: bench, against the weakest starter's 10.0 |
| 12 LAW’s Daybreakers | Drake London, WR, ATL (82%) | Robinson (70%) | 13.8 / 12.7 | 12.2* | 11.9* | +0.3 | no: starts at FLEX, 10.0 expected (9.7 without); best bench 7.1 |
| 9 King Henry's Court, 10 Skattle Ranch | none | | | | | | no row moves |

\* his healthy number; he is in doubt himself.

Three scenarios:
1. **RB out of the mix (`MIX_POS` without RB).** Six rows lose their move: Pollard, Jacobs, Gibbs, Perine, Robinson, Judkins (boards 1, 2, 7, 8, 12). No start, sit or close call changes. The largest is Perine, a bench back, 9.0 to about 6.6.
2. **The whole mix off (`MIX = False`).** All 16 rows lose their move. No start, sit or close call changes. Starters' totals fall by about 1.2 (board 3), 0.6 (boards 1 and 6), 0.5 (boards 5 and 8) and 0.4 or less elsewhere; the owner's and his opponent's by 0. Next week's mix has its own switch (`MIX_NEXT`) and is not read here.
3. **WR share window back to 4.** This cannot be read from saved boards. The window is a Blend input: changing it needs a FIELDS_VERSION bump and a blend-train rebuild, then a build. The only evidence is row level, on the Base model: 11,038 of 11,227 WR rows move, the miss size moves by 0.0002 points, and 1,123 of 84,263 close pairs re-order (593 right at 12, 530 right at 4).

Not readable from the saved boards: free agents on teams with a teammate in doubt (waiver rows carry no such field), trade values, next week's numbers, and the exact number without the mix. One full local build with the switch flipped in process would give all of it. It was not run: the saved log shows about 11 minutes for the owner's board alone, the CPUs are shared, a build refreshes files in the shared cache, and Week 16 has started (first kickoff Fri 25 Dec 03:15 SAST). The first moved rows (GB at CHI) lock Fri 25 Dec 20:00 SAST, after which a build keeps their pre-kickoff numbers.

## 5. Deviations from the registered spec, and what was not scored

Deviations (detail in `reports/mix_rewalk_t2.md` section 7):
- **The Base walk uses the rank-gated pair of calls** (`own_model_eval.fit_gated`, `predict_gated`), not the 7 Dec loop's single fit. The 7 Dec loop no longer equals `own_model_eval.walk` on this branch. With the gated calls it is equal on every row. Side finding: `research_teammate_doubt.py check` would report the walks unequal if run today.
- **Graded rows are the Base model's.** The Blend grades 3,685 more rows that have a base row but no Base walk number; 539 of them have a flip. They are dropped, as registered.
- **The floor at 0 is applied to the served diagnostics too.** It binds on 2 rows of the primary.
- **One diagnostic added** (`base_mix_p_play_7dec_form`), registered and committed before scoring.
- **Pairs are formed within a position and week,** so the three-position reading never pairs an RB with a WR.
- **Live differences not captured:** the page rounds to 2 decimals, moves three fields, uses the live fit instead of a rolling-origin one, and reads the teammate's chance after the hurt-family step.

Not scored, and what a job needs:
- **WR share window on the served number.** A scratch arm as `scripts/dev/splitr4/arm.sh`: a code copy with WR out of `R4_VALUES["PART_N"]`; a cache copy with the raw sources and feature store; store, labels, champion walk and WR matrix rebuilt; the WR walk-forward file refitted week by week (98 refits); then both sides through the served frame. It needs LightGBM (the training venv, alone) and an hour or more on one CPU (an estimate, not timed). Nothing is written to the shared Blend cache or blend-train.
- **The 539 Blend-only rows with a flip.** They need the what-if numbers for rows the Base walk does not grade (a Base prediction on ungraded rows), then the same scoring.
- **The "hurt" flips and next week's mix (`MIX_NEXT`).** Out of scope, as registered.
- **Free agents and exact numbers on this week's boards** (section 4): one full local build with the switch flipped in process.

## 6. Questions for the owner (nothing is switched by this project)

1. **Keep the mix on for RB, WR and TE? Yes / no. Default: yes.** It passes today's rule on the served number at each position and together.
2. **Take RB out of the mix? Yes / no. Default: no.** RB passes on both numbers today (2022 z -1.47 served, -1.87 Base), and RB is where the mix helps most (pick-right on pairs with a moved row 53.70% to 54.13%).
3. **Accept the narrow pass for all three together (2022 at z -1.97 served, -2.21 on the Base number)? Yes / no. Default: yes.** The rule reads the served number, and no single position has a season near -2 except TE's 2022 (-1.85).
4. **WR share window back to 4 at the next blend-train rebuild? Yes / no. Default: no, not yet.** It fails today's rule on the Base number, but only on teammate-out rows, by 0.0008 points, and mostly in 2026. The served number is not scored.
5. **Score the WR share window on the served number first (a scratch Blend arm, an hour or more)? Yes / no. Default: yes,** before answering question 4.
6. **Score the 539 Blend-only rows with a flip? Yes / no. Default: no.** They are about 17% on top of the 3,086 moved rows scored; a pass at z -0.05 with 2022 at -1.97 could move either way, so say yes if question 3 needs more certainty.
7. **Fix `research_teammate_doubt.py check` so its walk matches today's model? Yes / no. Default: yes** (small; a backlog note, not done here).

## 7. Registry and review notes

Registry table: `python3 -c "import sys; sys.path.insert(0,'scripts'); import protocol; print(protocol.registry_table('reports/registry/mix_rewalk.jsonl'))"`. Numbers: `reports/mix_rewalk.json`.

Independent re-check (the report worker's own code, not the scoring tools'; scratch `/tmp/claude-0/s/411218860976/scratchpad/mixrewalk/t3/`):
- **Registry:** 31 registrations, 31 results, one primary for each of the 6 ideas, no unregistered variant, every registration earlier than its result.
- **Verdicts:** `protocol.verdict` recomputed from the saved per-season numbers (subset and sound reason as recorded) equals the recorded verdict on all 29 lines that carry one. The other two are the teammate-out-by-season diagnostic and the "not scored" line.
- **Rows:** from `mix_rows.npz`, with separate code: RB+WR+TE gain -0.00004, z -0.045, 23,238 rows; by season -0.161 / -1.972 / -0.050 / +1.162 / -0.233 / +1.291 on 4,203 / 4,183 / 4,059 / 3,963 / 4,108 / 2,722 rows. RB gain +0.00074, z +0.298, 6,888 rows; 2022 z -1.473. Moved rows: z +0.113 together (2022 -2.034), +0.546 RB. All equal the recorded lines to rounding.
- **Control and floor:** the control is exactly 0. B equals max(0, A + delta) on every scored row, and B equals A on every row that is not moved.
- **Pick-right:** RB 53.68% to 53.78% and TE 54.10% to 54.12% by my count, against the recorded 53.68% to 53.79% and 54.10% to 54.13%. My count keeps 46 RB and 12 TE pairs that tie on A or B, which the tool drops (29,396 against 29,350; 24,601 against 24,589). Confirmed to rounding.
- **Join:** Base rows dropped: RB 0 / 3 / 12 / 2 / 5 / 0 by season 2021-26 (5 of the 22 moved); WR and TE none.
- **Not confirmed:** nothing recorded failed the re-check. The WR share window rows were not re-walked here; T1's verdict was recomputed from its saved seasons only. Section 4's "without" numbers are estimates, as it says.
- **Tests:** `tests.test_protocol`, `tests.test_share_part`, `tests.test_season_rescore` pass with numpy hidden (71 tests, 4 skipped). `docs_check.py` does not apply (it checks CLAUDE.md and BACKLOG.md moves; neither is touched).
- **Nothing live changed:** `scripts/with_without.py`, `scripts/own_model.py`, `scripts/blend_model.py` and `data/` are identical to the merge base (4850f4d4). `MIX` True, `MIX_POS` RB, WR, TE, `R4_VALUES["PART_N"]` WR 12.

Project manager's review (25 Dec 2026, a third set of code, from `mix_rows.npz` and the registry):
- **The four mix primaries recompute.** Rows, moved rows, gain and z for every season at RB, WR, TE and together equal the table (together 2022 z -1.97 on 4,183 rows; moved rows 2022 z -2.03 on 508). B = max(0, A + delta) on every scored row; unmoved rows are untouched.
- **Registry:** 31 registrations, 31 results, 6 primaries, each registered before its result. The five scored primaries carry `protocol.verdict`'s own output (sound path for the four mix lines; no path for WR's share window, "worse on the rows it targets (z -1.54, n 3263)"); the sixth is recorded as not scored.
- **How narrow the pass together is.** 2022 sits 0.03 of a z inside the cut, 2022's moved rows alone are past it (-2.03), and 539 rows the mix moves live are not scored. Read "passes" for RB+WR+TE together as "not blocked", not as support. The per-position passes are not narrow at RB or WR (worst season -1.47, -0.86); TE's 2022 is -1.85.
- **Switches:** unchanged and nothing new added. `with_without.MIX` True, `MIX_POS` RB, WR, TE, `R4_VALUES["PART_N"]` WR 12, as on the merge base; no file outside `reports/` and `scripts/dev/` differs.
- **Tests:** `tests.test_protocol`, `test_share_part`, `test_season_rescore`, `test_with_without` pass with numpy hidden (98 tests, 4 skipped).
- **Not re-run by the review:** the WR share window walks (T1's two walks equal the morning's saved walks on every row, by its own check) and pick-right (re-counted once, by the report worker).
