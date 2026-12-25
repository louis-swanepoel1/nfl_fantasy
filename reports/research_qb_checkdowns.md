# Check-downs under a new QB: do backs catch more, and does our number miss it?

Owner, 2 Dec 2026: "Lot of check downs for new qb's right? Higher floor maybe?" (asked about a lead-and-pass back with a new QB that week; the example is only the prompt, nothing here is about one player). Research only, 25 Dec 2026. Nothing is wired.

## 1. The answer

- **Do backs get more check-downs under a new QB? No.** Over 197 mid-season QB changes (525 back-episodes, 2021-26), a back's target share moves +0.27 points of share more than it does on teams with no change (z +1.1); receiving points a game -0.01 (z -0.1); total PPR points -0.10 (z -0.4).
- **Does our number already cover those weeks? Yes.** On the 996 new-QB rows our RB number is beaten 48% of the time (a median should be beaten about half), median miss -0.01 points.
- The mean miss there is +1.43 points (z +7.8, n 996), but rows with no new QB show +1.37 (z +18.8, n 6971): that is the skew of fantasy points around a median. New-QB minus the rest is +0.06 ± 0.20 (z +0.3).
- **No change is proposed.** The one pre-registered correction was scored and gains nothing (miss size -0.0000 points on all RB rows, z -0.03; close-pair picks -0.56 points, z -1.7).

### Usage: the same back, new QB's first 1-4 starts against the old QB that season

Actual starts; a back needs 2+ games under the old QB and 1+ under the new. "No change" is the same before/after split on teams whose one QB started every one of those games, so regression to the mean and season drift are not read as a QB effect. SE clustered by team-season.

| Per game (525 back-episodes; control 9154) | Old QB | New QB | Change | No-change teams | Net of control |
|---|---|---|---|---|---|
| Target share, % of team targets | 6.27 | 6.69 | +0.43 (z +2.0) | +0.16 (z +1.6) | **+0.27** ± 0.24 (z +1.1) |
| Targets | 1.95 | 2.09 | +0.14 (z +1.9) | +0.02 (z +0.5) | **+0.12** ± 0.08 (z +1.5) |
| Receiving PPR points | 2.94 | 2.92 | -0.02 (z -0.1) | -0.00 (z -0.1) | **-0.01** ± 0.17 (z -0.1) |
| Total PPR points | 7.20 | 7.42 | +0.22 (z +0.9) | +0.32 (z +2.5) | **-0.10** ± 0.28 (z -0.4) |
| Carries | 7.33 | 7.90 | +0.56 (z +2.5) | +0.41 (z +4.3) | **+0.15** ± 0.24 (z +0.6) |
| All the team's RBs: share of team targets, % (197 episodes) | 18.11 | 18.22 | +0.11 (z +0.2) | +0.01 (z +0.0) | **+0.10** ± 0.58 (z +0.2) |

Splits, net of the control (target share in points of share; receiving points a game):

| Split | Back-episodes | Target share, net (z) | Receiving points, net (z) |
|---|---|---|---|
| first starts (<16) | 281 | +0.40 (+1.1) | -0.23 (-1.0) |
| veteran (16+) | 244 | +0.11 (+0.4) | +0.24 (+1.2) |
| start 1 | 442 | +0.41 (+1.4) | -0.02 (-0.1) |
| start 2 | 279 | +0.12 (+0.3) | +0.17 (+0.6) |
| starts 3-4 | 222 | +0.33 (+0.8) | +0.04 (+0.2) |
| role lead-only | 53 | +0.61 (+0.7) | +0.37 (+0.8) |
| role pass-only | 50 | +1.58 (+1.2) | -0.55 (-0.9) |
| role both | 105 | -0.83 (-1.2) | -0.69 (-1.4) |
| role other | 317 | +0.31 (+1.1) | +0.20 (+1.1) |
| no other RB in or out | 397 | -0.02 (-0.1) | -0.09 (-0.5) |
| another RB in or out | 128 | +0.47 (+0.8) | -0.17 (-0.4) |
| season 2021 | 78 | +0.34 (+0.6) | +0.72 (+1.3) |
| season 2022 | 102 | +0.61 (+1.2) | +0.07 (+0.2) |
| season 2023 | 88 | +0.76 (+1.3) | -0.28 (-0.8) |
| season 2024 | 83 | +0.47 (+0.7) | -0.25 (-0.5) |
| season 2025 | 96 | -0.26 (-0.5) | -0.23 (-0.6) |
| season 2026 | 78 | -0.39 (-0.6) | -0.01 (-0.0) |

- No split reaches 2 SE net of the control on target share or receiving points, in either direction. With the same backs on both sides (no other back with 25%+ of RB touches in or out) the net share change is -0.02 (z -0.1).
- The lead-and-pass back loses share under a new QB (-1.57) and so does his no-change twin (-0.74); other backs gain (+0.92) as theirs do (+0.61). That is regression to the mean.

## Round 2: the floor

Owner's second half: "Higher floor maybe?" Measured 25 Dec 2026. Research only.

- **Is a back's floor higher under a new QB? Not shown.** Results landed under the low end of his range (p10: the number he should beat nine times in ten) on 4.29% of new-QB rows and 4.85% of the rest: -0.56 ± 0.74 points, z -0.76 (863 new-QB rows, 6,330 others). One kind of back hints at it: the lead-and-pass back, 4.22% (7 of 166) against 7.91% (104 of 1,315), -3.69 ± 1.73, z -2.14. That rests on 7 results and was the second of four groups looked at, so it is weak.
- **Does the card's range already show it? The card treats the two groups alike, and nothing is missing overall.** New-QB backs are projected lower (7.86 against 8.67 points), so their low end is lower (1.35 against 1.77) and their range is about as wide for the projection (1.77 against 1.69 times it). Results sit as far above the low end in both groups: 6.80 against 6.88 points (-0.07 ± 0.24, z -0.30). Under 10% land below it in both groups because every row here is a back who played, while the card's range leaves room for a back who sits.

### How often the result fell outside the card's range

Share of results under the low end (p10) and over the high end (p90); new-QB rows against rows with no QB change; the target is 10% each. Differences are in percentage points, ± one standard error (games as clusters).

| Backs | n new-QB / rest | Under p10, new QB | Under p10, rest | Difference | z | Over p90, new QB | Over p90, rest | Difference | z |
|---|---|---|---|---|---|---|---|---|---|
| All backs | 863 / 6330 | 4.29% | 4.85% | -0.56 ± 0.74 | -0.76 | 12.28% | 11.01% | +1.27 ± 1.17 | +1.09 |
| Lead only | 104 / 581 | 7.69% | 6.20% | +1.50 ± 2.82 | +0.53 | 12.50% | 10.84% | +1.66 ± 3.49 | +0.47 |
| Pass-catching only | 81 / 576 | 6.17% | 5.04% | +1.14 ± 2.85 | +0.40 | 4.94% | 13.37% | -8.43 ± 2.81 | -3.00 |
| Lead and pass (both) | 166 / 1315 | 4.22% | 7.91% | -3.69 ± 1.73 | -2.14 | 12.65% | 11.41% | +1.24 ± 2.71 | +0.46 |
| Other backs | 512 / 3858 | 3.32% | 3.58% | -0.26 ± 0.88 | -0.29 | 13.28% | 10.55% | +2.73 ± 1.59 | +1.72 |

| Season | n new-QB / rest | Under p10, new QB | Under p10, rest | Difference | z | Over p90, new QB | Over p90, rest | Difference | z |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 134 / 1069 | 3.73% | 4.49% | -0.76 ± 1.69 | -0.45 | 9.70% | 10.85% | -1.15 ± 2.93 | -0.39 |
| 2022 | 180 / 1166 | 4.44% | 4.55% | -0.10 ± 1.77 | -0.06 | 12.22% | 11.06% | +1.16 ± 2.58 | +0.45 |
| 2023 | 154 / 1125 | 4.55% | 3.64% | +0.90 ± 1.70 | +0.53 | 13.64% | 10.76% | +2.88 ± 2.99 | +0.96 |
| 2024 | 114 / 1142 | 3.51% | 5.69% | -2.18 ± 2.21 | -0.99 | 12.28% | 10.33% | +1.95 ± 3.05 | +0.64 |
| 2025 | 164 / 1126 | 4.88% | 5.33% | -0.45 ± 1.68 | -0.27 | 12.80% | 11.81% | +0.99 ± 2.42 | +0.41 |
| 2026 | 117 / 702 | 4.27% | 5.70% | -1.42 ± 1.98 | -0.72 | 12.82% | 11.40% | +1.42 ± 3.60 | +0.40 |

- No season alone shows it; five of six lean the same way, none past z -1. 2026 is one season among six.
- At a similar projection the gap is nil: by projection third, +0.08 (z +0.11), -0.31 (z -0.22), -1.19 (z -0.72) points.
- The pass-catching-only back under a new QB went over his high end less often (4.94% against 13.37%, z -3.00, 81 rows). Nobody asked that question beforehand, so it is a note, not a finding.

### The gate, and what was registered when

- One correction was written into `reports/registry/qb_checkdowns_floor.jsonl` (commit cef3f57a) **before any floor rate was measured**. It was conditional: scored only if new-QB rows land under p10 clearly less often (z -2 or beyond, 100+ rows) in the first passing group of a fixed order: all new-QB backs, lead-and-pass, lead only, pass-catching only. Had the gate failed, it would have been closed as not run.
- **The gate passed, weakly, in the second group (lead-and-pass):** all new-QB backs z -0.76 (fails); lead-and-pass z -2.14 (passes); lead only z +0.53; pass-catching only z +0.40 with 81 rows. Four groups were looked at, so one pass at z -2 is weak evidence, and it stands on 7 results under p10: two or three more would fail it.

### The registered correction (floor_shift): scored, no measured win

The correction: for a lead-and-pass back under a new QB, raise the low end by a constant learned from earlier seasons only, never above p25. It needs 100 earlier rows, so it is 0 for 2021-24 and 2.8 points for 2025 and 2026 (52 rows moved). Scored on the usual loss for a p10 (pinball loss: the cost of a low end that is too low or too high).

| Season | Rows | Raise (points) | Earlier rows | Gain in p10 loss | z | Lead-and-pass new-QB rows under p10, before → after |
|---|---|---|---|---|---|---|
| 2021 | 1203 | 0 | 0 | 0 | 0 | 2 → 2 of 24 |
| 2022 | 1346 | 0 | 24 | 0 | 0 | 0 → 0 of 21 |
| 2023 | 1279 | 0 | 45 | 0 | 0 | 3 → 3 of 34 |
| 2024 | 1256 | 0 | 79 | 0 | 0 | 0 → 0 of 32 |
| 2025 | 1290 | 2.8 | 111 | +0.0032 ± 0.0023 | +1.40 | 1 → 2 of 32 |
| 2026 | 819 | 2.8 | 143 | +0.0006 ± 0.0040 | +0.16 | 1 → 4 of 23 |
| Pooled (seasons equal) | 7193 | | | +0.0006 ± 0.0008 (0.09% of 0.7518) | +0.84 | 7 → 11 of 166 (4.22% → 6.63%) |

- **On the rows it moves** (166): gain 0.0284 ± 0.0266, z +1.07, 2.2% of their p10 loss (1.271). On all 863 new-QB rows: under p10 4.29% → 4.75%.
- **`protocol.verdict`: adopt True, path "sound"** (pooled z +0.84 and targeted z +1.07 are both above -1; no season clearly worse). It fails the 2-SE path ("pooled gain not above 2 SE (z 0.84)", "pooled gain under 0.5% of the error (0.09%)") and the small-win path (same first reason). Expected realised gain: 0.014% of the p10 loss. Not on the watch list.
- **Read it for what it is.** The sound path passes anything with a stated reason that does no measured harm. This is not a measured win: under one standard error, two scored seasons, 55 rows, and the "6 of 6 seasons won or tied" is four seasons where nothing moved. In 2026 the raise overshot: 4 of 23 landed under the new low end (17%). The gate that lets it in is itself weak.
- **Miss size and pick-right on close pairs are exactly unchanged**: only the low end moves, the number itself (p50) does not (asserted in the script).

Every variant:

| Variant | What it moves | Rows moved | Pooled gain (z) | Verdict |
|---|---|---|---|---|
| floor_shift (primary) | lead-and-pass new-QB rows | 52 | +0.0006 (+0.84) | adopt True, sound path |
| floor_shift_role (diagnostic) | every new-QB row, one constant per role | 52 | +0.0006 (+0.84) | never adoptable; identical to the primary: lead only and pass-catching only never reach 100 earlier rows, and "other" derives 0 |
| floor_shift_first_starts (diagnostic) | lead-and-pass rows whose new QB has under 16 career starts | 0 | 0 (0) | never adoptable; 94 rows in all, never 100 earlier ones, so it is the control |

### What changed from round 1 and why

Round 1 tested only the middle of the range (the median and the mean). The chief of staff asked for the floor half of the owner's question: measurement first, a correction only if the gate passed. It passed weakly, so the one registered correction was scored.

### What was not checked

- **774 of round 1's 7,967 rows have no point-in-time range** and are left out (133 of the 996 new-QB rows): every Week 18, 2026 Weeks 13-15 (the range table stops at 2026 Week 12), and 2021 Week 2. 2021's ranges are fitted on that season's earlier weeks alone.
- **The projection under the range is our own model's walk-forward mean,** not the Blend's (no walk-forward Blend mean is stored per row). The chance of playing is the stored point-in-time one, without the later recalibration layer.
- **Only backs who played are in the rows.** A back who sat scores no row here, so "under p10" runs below 10% for everyone (4.78% of all rows); the comparison between the two groups is the measure, not the level.
- **Today's card spread** (a later, all-season setting) is a side check only: lead-and-pass z -2.44, all backs z -0.70. 2022-26 alone: lead-and-pass 3.52% against 8.35%, z -2.74.
- The rebuilt range table at the served cut-off is close to, not identical with, `data/range_params.json` (largest p10 difference 0.1 on 87 rows of 2026 Week 12).
- The lead-and-pass group by season was not tested for the gate (21-34 new-QB rows a season). `floor_shift_first_starts` was read literally (inside the gate group); the wider reading was not registered and not run.
- 2026 is one season among six, and carries the correction's worst coverage.

### Nothing is wired; a proposal for the owner, not a recommendation

- No model file, switch, range file or page text changed.
- `protocol.verdict` returns adopt on the sound path, so by the rules this is the owner's call: raise the low end by 2.8 points (capped at p25) for a lead-and-pass back in a new QB's first four starts.
- The evidence for it is thin (above). The cheaper course is to leave the card as it is and re-score this at the end of the 2026 season with the same registration.

**Verification, 25 Dec 2026 (independent rerun).** No blocking finding; the numbers above stand.
- **Rerun:** `cd_floor.py` and `cd_floor_score.py` rerun: both JSON files, the rows file and the registry file are byte-identical; no registry line appended (6 lines: 3 registrations, 3 results).
- **Order:** the registration commit (cef3f57a) comes before the measurement (e1775063) and the score (45444288); the registry file's history only appends; one primary; all three variants have a result.
- **Point in time:** for 10 rows (5 new-QB, all six seasons, 2 in doubt) the range was rebuilt by hand from inputs cut off before the row's week (`sim.fit` on the cut rows, then `sim.published_range`): p10, p25, p50, p75 and p90 equal the stored ones on all 10.
- **Rates and gate:** recomputed from the rows file with my own clustered-SE code: the pooled, every role and every season row of both tables match (counts 7,967 / 996; 7,193 / 863 with a range; 774 left out: 447 Week 18, 250 in 2026 Weeks 13-15, 76 in 2021 Week 2, 1 at chance 0). Gate in the registered order: z -0.76, -2.14, +0.53, +0.40 (81 rows); it passes in lead-and-pass only, with the 100-row rule read on new-QB rows. Clustering on the team-game instead of the game gives -0.75, -2.13, +0.53, +0.40: the same call.
- **Score:** the raise is 0 for 2021-24 (0, 24, 45, 79 earlier rows) and 2.8 for 2025 and 2026 (111, 143), from earlier seasons only; 52 rows moved, 11 capped at p25, none outside the group, none below the old p10; p50 untouched. Season gains +0.0032 (z +1.40) and +0.0006 (z +0.16), row-pooled z +1.06, the group's 166 rows z +1.07, under p10 7 → 11. My per-season numbers through `protocol.verdict` with the registry entry: adopt True, path "sound", the same two failure reasons, season check empty, 2026 one season of six.
- **Scope:** `git diff --stat 09b78700..HEAD` holds only the six `scripts/dev/checkdown/` and `reports/` files; nothing pushed (origin is still at 09b78700); `tests.test_protocol` and `tests.test_qb_context` pass with numpy hidden (58 tests, 4 skipped).
- **Note 1, rounding:** four season-table cells were 0.01 off the counts (2022 rest 53 of 1,166, 2023 new-QB 7 of 154, the two 2026 differences). The project review corrected them in the table; no z or call changes.
- **Note 2, a thin group:** `reports/derivation_protocol.md` asks for about 300 rows before a group gets its own value. The lead-and-pass group has 166, and all new-QB backs together do not pass the gate. The registered rule (100 rows) was followed; by the protocol's own bar the group is thin.
- **Note 3, the raise aims high:** 2.8 points is sized to put 10% of these backs under the low end, but the same kind of back without a QB change lands there 7.91% of the time. So the raise would leave them under more often than their peers, which fits 2026's 4 of 23.
- **Note 4, the group by season** (results under p10, new-QB against rest): 2021 2 of 24 against 10 of 189; 2022 0 of 21 against 15 of 220; 2023 3 of 34 against 18 of 226; 2024 0 of 32 against 24 of 284; 2025 1 of 32 against 20 of 239; 2026 1 of 23 against 17 of 157. Lower in four seasons, higher in 2021 and 2023.
- **Not verified:** the walk-forward projection file itself (the 23 Dec copy, not rebuilt) and the stored chance of playing were taken as given; the pick-right and miss-size claim rests on p50 being untouched, which I confirmed in the rows.
- **Project review, 25 Dec 2026.** Rates and the gate recomputed a third time from the rows file (new-QB 4.29%, lead-and-pass 7 of 166 against 104 of 1,315, z -2.14; season counts match); the four rounding cells fixed; the diff since round 1 holds only the six research files, no switch or model file; `tests.test_protocol` and `tests.test_qb_context` pass with numpy hidden (58 tests). The pre-registration was written as conditional before any rate was measured, where the chief of staff had said to register only if the gate passed: stricter, and noted here. One decision is left for the owner (the section above); the project's own reading is to leave the card and re-score at season end.
- **Answer as verified:** a higher floor under a new QB is not shown for backs in general (z -0.76); the lead-and-pass back gives a weak hint on 7 results; the card's range needs no change on this evidence.

## 2. The registered correction (shift_all): scored, no gain

The gate (a pre-declared cell with n ≥ 40 and |z| ≥ 2 on the mean residual) passed as written, 9 of 15 cells, so the primary was scored. The pass is mechanical (section 3). Rows: 7967 graded RB rows 2021-26, 996 targeted (new-QB) rows in 370 team-games (343 games as SE clusters). B = our number + c on targeted rows, A = our number as served; + means B is better.

| | Miss size (MAE) gain, all RB rows | Miss size gain, targeted rows | Pick-right, close pairs with a targeted row | Pick-right, all close RB pairs | Shift c (earlier targeted rows) |
|---|---|---|---|---|---|
| **Pooled, rows** | -0.0000 (-0.001%), se 0.0009, z -0.03 | -0.0002 (-0.004%), se 0.0070, z -0.03 | 55.27% → 54.71%: -0.56 pts, z -1.66 (8897 pairs) | 54.51% → 54.38%: -0.135 pts, z -1.63 (36943 pairs) | |
| **Pooled, seasons equal** (the verdict's) | -0.0000, z -0.03 | -0.0011, z -0.17 | | | |
| 2021 | +0.0000 (z +0.0) exactly | +0.0000 (z +0.0), n 148 | +0.00 (z +0.0) | +0.00 (z +0.0) | +0.000 (0) |
| 2022 | +0.0004 (z +0.1) | +0.0029 (z +0.1), n 203 | -1.98 (z -1.5) | -0.52 (z -1.6) | -0.438 (148) |
| 2023 | +0.0023 (z +1.1) | +0.0184 (z +1.1), n 172 | -0.35 (z -0.4) | -0.09 (z -0.4) | -0.212 (351) |
| 2024 | -0.0016 (z -1.1) | -0.0172 (z -1.1), n 123 | +0.46 (z +0.8) | +0.08 (z +0.8) | -0.212 (523) |
| 2025 | -0.0013 (z -1.3) | -0.0106 (z -1.3), n 174 | -0.83 (z -1.3) | -0.21 (z -1.2) | -0.142 (646) |
| 2026 | +0.0000 (z +0.4) | +0.0002 (z +0.4), n 176 | +0.07 (z +0.6) | +0.02 (z +0.6) | -0.005 (820) |

- **Miss size:** the served MAE is 4.447 on all RB rows and 4.328 on targeted rows; the shift moves neither. **Close pairs** (same week, both RB, served gap under 1 point): fewer right, not more, short of 2 SE; 690 pairs changed.
- **2026 is one season of six:** +0.0000 on miss size and +0.07 on picks, because its constant is -0.005.
- **`protocol.verdict`:** adopt True, path "sound". 2-SE path fails: pooled gain not above 2 SE (z -0.03); pooled gain under 0.5% of the error (-0.0%). Small-win path fails: pooled gain not above 2 SE (z -0.03). Sound path: no objection (pooled z -0.03, targeted z -0.03, both ≥ −1). Seasons won or tied 4 of 6 (4 needed). Watch list: False. Registry refusal: None.
- **`protocol.season_check`:** empty; no season is below z −2 (lowest 2025, z -1.3).
- **Expected realised gain:** -0.0 points (factor 0.16).
- **Recommendation: do not adopt.** The sound path passes only because nothing is measurably harmed. The constant is negative (the opposite of a higher floor), shrinks every season and is -0.008 for 2027: adopting it is adopting the control. The pooled median residual is -0.008 (95% -0.22 to +0.27); the in-sample best c is -0.25 for +0.0024 points, and c = 0 sits inside the 1-SE plateau (-0.50 to +0.25). Section 1 found no receiving change, so the sound reason ("a new starter's first starts change the back's receiving work") has nothing behind it.

## 3. The cells

Residual = actual − our served number. "Over" = share of rows scoring over the number. "vs reference" = the cell's mean minus the mean of rows with no new QB (role cells against the same role). Thin = under the protocol's cell minimum of about 300 player-weeks; thin cells are read as thin, not as findings.

| Cell | n | Mean (z) | Median | Over | Gate | vs reference (z) | n by season 2021-26 | Thin |
|---|---|---|---|---|---|---|---|---|
| all targeted | 996 | +1.43 (+7.8) | -0.01 | 48% | pass | +0.06 (+0.3) | 148 / 203 / 172 / 123 / 174 / 176 |  |
| first starts (<16) | 548 | +1.48 (+5.7) | -0.08 | 48% | pass | +0.11 (+0.4) | 72 / 123 / 94 / 65 / 76 / 118 |  |
| veteran (16+) | 448 | +1.37 (+4.9) | +0.00 | 48% | pass | -0.00 (-0.0) | 76 / 80 / 78 / 58 / 98 / 58 |  |
| role lead-only | 116 | +1.20 (+1.6) | -0.38 | 47% | - | -0.62 (-0.8) | 16 / 35 / 19 / 6 / 26 / 14 | thin |
| role pass-only | 93 | +0.98 (+1.8) | -0.19 | 47% | - | -0.74 (-1.2) | 11 / 24 / 17 / 8 / 17 / 16 | thin |
| role both | 190 | +2.28 (+3.7) | +0.95 | 56% | pass | +1.05 (+1.6) | 26 / 24 / 37 / 33 / 34 / 36 | thin |
| role other | 597 | +1.28 (+6.2) | -0.08 | 46% | pass | -0.03 (-0.1) | 95 / 120 / 99 / 76 / 97 / 110 |  |
| first starts (<16) × role lead-only | 57 | +1.34 (+1.5) | +0.25 | 54% | - |  | 7 / 17 / 10 / 1 / 14 / 8 | thin |
| first starts (<16) × role pass-only | 46 | +0.93 (+1.3) | -0.34 | 48% | - |  | 5 / 10 / 9 / 1 / 11 / 10 | thin |
| first starts (<16) × role both | 110 | +2.31 (+2.7) | +0.40 | 52% | pass |  | 18 / 19 / 19 / 19 / 13 / 22 | thin |
| first starts (<16) × role other | 335 | +1.31 (+4.6) | -0.14 | 46% | pass |  | 42 / 77 / 56 / 44 / 38 / 78 |  |
| veteran (16+) × role lead-only | 59 | +1.07 (+0.9) | -1.84 | 41% | - |  | 9 / 18 / 9 / 5 / 12 / 6 | thin |
| veteran (16+) × role pass-only | 47 | +1.03 (+1.2) | -0.18 | 47% | - |  | 6 / 14 / 8 / 7 / 6 / 6 | thin |
| veteran (16+) × role both | 80 | +2.25 (+2.7) | +1.86 | 62% | pass |  | 8 / 5 / 18 / 14 / 21 / 14 | thin |
| veteran (16+) × role other | 262 | +1.24 (+4.2) | -0.03 | 45% | pass |  | 53 / 43 / 43 / 32 / 59 / 32 | thin |
| *not targeted (reference)* | 6971 | +1.37 (+18.8) | +0.00 | 48% | | | 1222 / 1240 / 1194 / 1216 / 1206 / 893 | |

- **9 of 15 pre-declared cells crossed |z| 2**, all positive. About one in twenty would by chance (under one cell of 15), so this is not chance. It is the skew: we serve a median, points are skewed right, and the mean residual is about +1.4 on every kind of RB row.
- **Against its reference no cell is 2 SE away** (0 cells). Nearest: the lead-and-pass back, +1.05 (z +1.6), scoring over the number 56% of the time against 50%; n 190, thin, and his usage in section 1 goes the other way.
- **Thin cells (under 300):** role lead-only, role pass-only, role both, first starts (<16) × role lead-only, first starts (<16) × role pass-only, first starts (<16) × role both, veteran (16+) × role lead-only, veteran (16+) × role pass-only, veteran (16+) × role both, veteran (16+) × role other. Every cross cell except first starts × other is thin.
- All targeted rows by season, mean residual (z): 2021 +0.84 (+1.7), 2022 +1.48 (+3.6), 2023 +1.12 (+2.6), 2024 +1.37 (+3.2), 2025 +1.80 (+4.7), 2026 +1.86 (+3.6).
- By start number, mean (median): start 1 +1.63 (+0.13, n 195); start 2 +1.61 (-0.13, n 369); starts 3-4 +1.20 (-0.01, n 432).

## 4. Every variant

Only shift_all could adopt. The registry refuses every diagnostic ("not the pre-registered primary variant").

| Variant | Role | Run | Miss size gain, all rows, seasons equal (z) | Miss size gain, rows it moves, seasons equal (z, n) | Pick-right, 1+ targeted (z) | Pick-right, all close (z) | Seasons + / − on miss size | Note |
|---|---|---|---|---|---|---|---|---|
| shift_all | primary | yes | -0.0000, -0.00% (-0.03) | -0.0011 (-0.17, 996) | -0.56 (-1.66) | -0.135 (-1.63) | 3 / 2 | c in section 2 |
| shift_cell | diagnostic | yes | +0.0005, +0.01% (+0.25) | +0.0057 (+0.37, 996) | -0.85 (-1.95) | -0.206 (-1.93) | 3 / 2 | one constant per passed gate cell; each row takes its most specific passed cell |
| shift_role | diagnostic | yes | +0.0019, +0.04% (+1.30) | +0.0160 (+1.43, 996) | -0.06 (-0.14) | -0.014 (-0.14) | 5 / 0 | lead-and-pass back's constant +0.62 / +0.58 / +0.86 / +0.91 (2023-26); the only variant positive in all five scored seasons, still under 2 SE |
| shift_first_starts | diagnostic | yes | -0.0001, -0.00% (-0.10) | -0.0028 (-0.21, 548) | -0.80 (-1.90) | -0.192 (-1.95) | 2 / 3 | new QB with under 16 career starts only |
| shift_starts_1_2 | diagnostic | yes | +0.0001, +0.00% (+0.12) | -0.0004 (-0.05, 564) | -0.14 (-0.60) | -0.034 (-0.61) | 3 / 2 | first 2 starts only |
| scale_rec | diagnostic | yes | +0.0006, +0.01% (+0.75) | +0.0044 (+0.79, 996) | -0.06 (-0.24) | -0.014 (-0.24) | 3 / 2 | b by season -0.03 / +0.05 / +0.05 / +0.05 / +0.08 (2022-26) |
| own_input | diagnostic | **not run** | | | | | | needs the own_model harness rebuilt with one more input (own_model_exp.py, a full rolling-origin refit); not cheap, and own_model.py is not to be edited in this job |

- shift_cell's 2026 pick-right is -2.56 points (z -2.0): cell constants hurt the close calls.
- 2021 scores exactly 0 for every variant (no earlier rows), and the control (the served number against itself) scores exactly 0 on miss size and pick-right.

Registry table (`protocol.registry_table`), result column shortened to the headline keys; the full results are in `reports/registry/qb_checkdowns.jsonl`:

| Idea | Variant | Role | Spec | Registered (UTC) | Result |
|---|---|---|---|---|---|
| qb_checkdowns | shift_all | primary | served + c on every targeted (new-QB) RB row, floored at 0; c for season Y = median of (actual − served) over targeted rows of earlier seasons, 0 under 40 rows; gate, rows, cells and scoring as registered (full text in the registry file) | 2026-12-25T02:40:03 | run; adopt True; path sound; MAE all z -0.03; MAE targeted z -0.03; pick-right z -1.66; season_check []; registry None |
| qb_checkdowns | shift_cell | diagnostic | diagnostic: as the primary but one constant per gate cell that passed step 1 (each from earlier seasons' rows of that cell, 40-row minimum); only cells that passed | 2026-12-25T02:40:03 | run; adopt False; path None; MAE all z 0.25; MAE targeted z 0.42; pick-right z -1.95; season_check []; registry not the pre-registered primary variant (diagnostic variant) |
| qb_checkdowns | shift_role | diagnostic | diagnostic: as the primary, one constant per role cell (lead-only, pass-only, both, other) | 2026-12-25T02:40:03 | run; adopt False; path None; MAE all z 1.3; MAE targeted z 1.34; pick-right z -0.14; season_check []; registry not the pre-registered primary variant (diagnostic variant) |
| qb_checkdowns | shift_first_starts | diagnostic | diagnostic: as the primary, targeted rows limited to a new QB with < 16 career starts | 2026-12-25T02:40:03 | run; adopt False; path None; MAE all z -0.1; MAE targeted z -0.03; pick-right z -1.90; season_check []; registry not the pre-registered primary variant (diagnostic variant) |
| qb_checkdowns | shift_starts_1_2 | diagnostic | diagnostic: as the primary, targeted rows limited to the new starter's first 2 starts | 2026-12-25T02:40:03 | run; adopt False; path None; MAE all z 0.12; MAE targeted z 0.15; pick-right z -0.60; season_check []; registry not the pre-registered primary variant (diagnostic variant) |
| qb_checkdowns | scale_rec | diagnostic | diagnostic: served x (1 + b x his season-to-date receiving share of his own PPR points), b by least absolute deviations on earlier seasons' targeted rows, 40-row minimum | 2026-12-25T02:40:03 | run; adopt False; path None; MAE all z 0.75; MAE targeted z 0.74; pick-right z -0.24; season_check []; registry not the pre-registered primary variant (diagnostic variant) |
| qb_checkdowns | own_input | diagnostic | diagnostic (only if cheap): om_newqb x RB target share as one extra input in the own_model harness (own_model_exp.py), rolling origin, Base MAE on RB rows | 2026-12-25T02:40:03 | not run: needs the own_model harness rebuilt with one more input (own_model_exp.py, a full rolling-origin refit); not cheap, and own_model.py is not to be edited in this job |

Registered 2026-12-25T02:40:03 UTC (04:40 SAST, 25 Dec), result 2026-12-25T02:52:20 UTC (04:52 SAST): the registration predates the result.

## 5. What our models already carry at RB for a QB change

- **Served source:** all 7967 rows are the Blend's walk-forward this-week RB number through `blend_model.lean_weight_for` / `lean` (source "blend" 7967, own_model fallback 0).
- **own_model inputs** (a Blend member), share of targeted rows where the input is switched on:

| Input | Targeted rows nonzero | At start 1 | Mean on targeted | Mean elsewhere |
|---|---|---|---|---|
| `om_newqb` | 9% | 36% | +0.094 | +0.000 |
| `om_qbdown` | 74% | 88% | +0.053 | +0.005 |
| `qb_good_delta` | 98% | 100% | -0.045 | +0.007 |

- QB volume and catch rate (`om_qvol`, `om_qcr`) follow the expected starter on every row.
- **The Blend's QB-change lean is WR/TE only;** an RB row gets no QB lean.
- own_model alone on the targeted rows: mean residual +1.32, median +0.00, the same picture as the served number.

## 6. What was not checked

- **Off-season QB changes and Week 1:** excluded by the registered event (it needs 2+ team games this season under another QB).
- **Floors and ranges.** Round 1 tested only the median and the mean. The owner's second question ("higher floor maybe?") is answered in "Round 2: the floor" above: not shown for backs in general, a weak hint for the lead-and-pass back.
- **Backs who changed role at the same time.** Only flagged (another back with 25%+ of RB touches in or out); not modelled.
- **Expected against actual starter.** The expected starter did not start in 93 of 370 targeted team-games (25%), and 131 of 452 actual new-QB games were not flagged before kickoff. Residual where he did start: +1.62 (n 745); where he did not: +0.88 (n 251).
- **True first starts are few before 2025.** Actual first starts flagged before kickoff, by season: 2021 3/25, 2022 6/33, 2023 9/33, 2024 4/29, 2025 16/32, 2026 21/29. Start-1 rows: 195 in all.
- **2026 sample:** 176 targeted rows of 1069; one season of six, not the final call.
- **The event also catches a returning starter** (the original QB back after a long absence has 0-3 earlier starts with another QB in the majority).
- **Choices that were mine or the workers', not registered:** a role needs 2+ earlier team games; the usage pairing needs 2+ old games and 1+ new; the 25% rotation flag; shift_cell's most-specific-cell rule; scale_rec's season-to-date receiving share.
- **Statistics:** targeted-minus-reference treats the two sets of clusters as separate; pick-right SE is a week-clustered bootstrap (2,000 resamples), ties count half; career starts before 2019 come from ESPN's weekly QBR file (most plays), not attempts.
- **Actual points are league scoring** (return yards and bonuses included), while the usage table's receiving points are plain PPR from nflverse.
- Depth charts and injury reports for the row's week are taken as known before kickoff, as `qb_context` does. `own_input` was not run. `scripts/dev/gate.py` and the unit suites were not run (only `scripts/dev/checkdown/` and `reports/` changed).

## 7. Nothing is wired; no change is proposed

- No model file, switch, export, input or page text changed. `own_model.py`, `blend_model.py` and `qb_context.py` are untouched.
- shift_all is not proposed for adoption: its derived value is 0, which is today's behaviour.
- If anything is pursued later it is the lead-and-pass back under a new QB (median residual +0.95, 56% over, n 190), as a fresh registration; shift_role is the only variant with a consistent sign. Today it is thin and under 2 SE, and his usage data reads as regression to the mean.

## 8. Rerun and files

From the worktree root (numpy; `export OPENBLAS_NUM_THREADS=1`):

```
python scripts/dev/checkdown/cd_measure.py   # about 30 s: usage, residual cells, gate; writes the measure JSON and .cache/checkdown/rows.json.gz
python scripts/dev/checkdown/cd_score.py     # about 4 s: shift_all and the diagnostics from those rows; never re-appends a registry result
python scripts/dev/checkdown/cd_floor.py        # round 2: the card's range rebuilt point in time, under-p10 and over-p90 rates, the gate; writes .cache/checkdown/floor_rows.json.gz
python scripts/dev/checkdown/cd_floor_score.py  # round 2: floor_shift and its two diagnostics from those rows; never re-appends a registry result
```

- `scripts/dev/checkdown/cd_common.py` (event, roles, loaders), `cd_measure.py`, `cd_score.py`
- `reports/qb_checkdowns_measure.json`, `reports/qb_checkdowns_score.json`
- `reports/registry/qb_checkdowns.jsonl` (registration and results)
- Round 2: `scripts/dev/checkdown/cd_floor.py`, `cd_floor_score.py`; `reports/qb_checkdowns_floor.json`, `reports/qb_checkdowns_floor_score.json`; `reports/registry/qb_checkdowns_floor.jsonl`. `cd_floor.py` reads the own model's walk-forward means from `.cache/checkdown/sim_proj_pregame.json` (rebuilt there if missing).
- Blend matrices and walk-forward files are read from the first of `.cache/blend`, `../basecheap/.cache/blend`, `../tridirect/.cache/blend` that loads (`CD_BLEND` overrides); this run used basecheap's.

**Verification, 25 Dec 2026 (independent rerun).** Both scripts rerun: the two JSON files and the registry file are byte-identical. The self-check rebuilt 2973 team-games and 197 usage episodes from data cut off before their own week with the same event, role, expected starter and baseline; starters match `History.starter_of` on 3678 team-games (0 differ). The shift for season Y uses only seasons before Y (asserted, and recomputed by hand from the rows file: same constants and gains). Five targeted rows checked by hand against the nflverse weekly file (starters by week, start number, old QB, the back's role from carries and targets a game): all agree. Three of the five backs had a stat line that week and their targets match; two scored 0 with no line. Actual points are league scoring: one row is 9.67 points of kick-return yards over plain PPR, one is 1.0 over (not traced, consistent with a bonus). Control scores exactly 0.

**Project review, 25 Dec 2026.** `cd_score.py` rerun again: score JSON, measure JSON and registry file byte-identical, no registry line appended. The branch's four commits change only `scripts/dev/checkdown/` and `reports/` (no `data/` file, switch, model file, page or backlog). `tests.test_protocol` and `tests.test_qb_context` pass with numpy hidden (58 tests, 4 skipped). No switch exists for this idea, so none is on. Verdict stands: `protocol.verdict` returns adopt True on the sound path only because nothing is harmed; the derived shift is 0, so nothing is adopted. The card's floor (p10) under a new QB, open at that review, is now measured: see "Round 2: the floor".
