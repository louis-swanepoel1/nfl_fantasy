# Starter bias: do starters still score above our number? (26 Dec 2026, closed)

Research only: nothing live changed, no switch moved, nothing pushed. Registry
`reports/registry/starter_bias_20261226.jsonl`, idea `starter_bias` (pre-registered at 9a606e96, before any score).
Gate file: `reports/runs/starter-bias/t1-gate.json`.

## What remains / what does not (closed 26 Dec 2026, task 3)

**Closed with no change.** The pre-registered fix was never built because its gate failed, so task 3 wires
nothing: no new switch, no `own_model.TDEN_CAP_POS`, no change to `scripts/own_model.py`, no test module, no
switch file touched, nothing pushed. Main's numbers stay exactly as they are (served WR number: version 21).

- **Miss size and pick-right (today's numbers, the baseline that stands).** Starters' MAE v points scored: QB top 12
  8.63, RB top 24 6.65, WR top 36 6.75, TE top 12 5.61. Close pairs (two starters within 3 points) picked right:
  QB 53.9%, RB 54.5%, WR 54.9%, TE 57.5%. Nothing scored this round changes either number.
- **Does a gap remain? No.** No cell is over its registered bar. WR top 24 51.5% of starters score above our number
  (z +1.4, bar +2.0; it was z +2.6 when the idea was registered), WR top 36 51.3% (z +1.4). The nearest other cell,
  TE top 24, is 52.3% (z +2.2, bar +2.6), and z +1.0 with the 25+ points layer that is already live. Season by
  season (2026 one of six), no cell is 2 SE over in more than one season.
- **Median or mean? The median's level.** Against a walk-forward mean, starters run over by the same amount as the
  rest (RB top 24 +0.44 v +0.45, WR top 36 +0.56 v +0.44, TE top 12 +0.25 v +0.12): no extra starter gap in the
  mean. The only pattern left is a tilt by level (top of a position a little low, bottom a little high: WR top 36
  minus the rest z +2.6, TE top 24 z +4.1). That is what the WR level shift addressed, and the owner switched it off
  on 22 Dec ("Switch off (Recommended)"), so it is not re-proposed. It does not change the order inside a position.
- **Which input? None strong enough to act on.** The denominator (the gate) fails: z -0.14 against a bar of +1.5
  (team targets drawn run only 2% to 5% over expected). Rank member z +0.1 (WR), recency z -1.35 (the wrong way),
  WR return points z -0.06. RB return points is the strongest, z +1.46, under 2 SE: the one thing to watch, and
  it would need its own registered idea and a fresh measurement before any fix.
- **What was scored.** Control-only diagnostics on version-21 served numbers, graded rows 2021 Week 2 to 2026
  Week 12 (QB 2,953, RB 7,309, WR 11,976, TE 5,406). The primary `wr_tden_cap_served_seedmean` was recorded
  "not run (gate)": no arms built, no seed runs, no verdict (`reports/runs/starter-bias/t2-verdict.json`:
  `ran: false`, `adopt: false`).
- **Owner decisions.** Every line in `reports/owner_decisions.jsonl` (worktree and `origin/main` are identical,
  79 lines) was read; none conflicted with closing. The 22 Dec "Switch off (Recommended)" is why the level tilt
  is not offered as this round's fix.

**Every registered variant** (from `protocol.registry_table`; results shortened, the full JSON is in the registry
`reports/registry/starter_bias_20261226.jsonl`):

| Variant | Role | Result |
|---|---|---|
| wr_tden_cap_served_seedmean | primary | not run (gate): diag_denominator z -0.14 under +1.5; gap_remains False |
| gate_starters_remeasure | diagnostic | no cell over its bar; WR top 24 z +1.4, WR top 36 z +1.4, TE top 24 z +2.2 (bar +2.6) |
| mean_vs_median | diagnostic | the tilt is the median's level; starters' mean miss the same as the rest |
| diag_denominator | diagnostic | -0.21 points of above-rate, z -0.14: FAIL (the gate) |
| diag_rank_member | diagnostic | WR +0.3 points (z +0.1), RB -1.6 (z -0.5) |
| diag_recency | diagnostic | -5.3 points, z -1.35 (below the rest) |
| diag_return_points | diagnostic | WR z -0.06; RB +3.7 points, z +1.46 |
| base_only_wr_tden_cap | diagnostic | not run (gate) |
| served_seed1 | diagnostic | not run (gate) |
| served_seed2 | diagnostic | not run (gate) |
| served_noise_s1_s2 | diagnostic | not run (gate) |
| served_changed_rows | diagnostic | not run (gate) |
| served_te_rb_untouched | diagnostic | not run (gate) |
| top_rows | diagnostic | not run (gate) |
| close_pairs_by_season | diagnostic | control only: close pairs picked right QB 53.9%, RB 54.5%, WR 54.9%, TE 57.5% |
| gate_with_hi_line | diagnostic | added before it ran (primary=False): TE top 24 z +1.0, RB cells under 50% above |

**Not done, and why:** the WR denominator cap (built, scored or wired), its seed runs and the switch-on dry run,
all by the gate; 2026 Weeks 13 to 15 (the rows file ends at Week 12); the triggered recency replay. Nothing here
goes to `BACKLOG.md` from this job (the chief of staff integrates); the RB return-points watch is the only note.

## The answer (task 1)

**Decision line: nothing remains. By the rule fixed before the run, no gap remains (no cell is over its bar) and
the denominator diagnostic fails (z -0.14 against a bar of +1.5). The primary `wr_tden_cap_served_seedmean` is
recorded "not run (gate)". Nothing is adopted this round and nothing is proposed for switching on.**

1. **Miss size and pick-right on today's numbers (the baseline for later tasks).** Starters' miss size (MAE v
   points scored): QB top 12 8.63, RB top 24 6.65, WR top 36 6.75, TE top 12 5.61. On close pairs (two starters
   within 3 points) we pick the higher scorer 53.9% (QB), 54.5% (RB), 54.9% (WR) and 57.5% (TE) of the time.
2. **Starters no longer score above the number more than chance.** WR top 24: 51.5% above (z +1.4; it read z +2.6
   when this was registered); WR top 36: 51.3% (z +1.4); bar z +2.0. Every other cell is under its bar of z +2.6:
   QB 48.6% and 49.3%, RB 49.6% to 50.6%, WR top 12 50.7%, TE top 12 51.6% (z +1.1), TE top 24 52.3% (z +2.2).
   With the 25+ points layer that is already live at RB and TE (not in the registered frame) TE top 24 reads
   51.1% (z +1.0).
3. **Season by season, 2026 as one of six:** no cell is 2 SE over in more than one season. WR top 24 is over in
   2026 (56.8%, z +2.2, 264 rows to Week 12), 2023 and 2024 (53.9%, 53.7%, z +1.5 each) and under 50% in 2021,
   2022 and 2025. TE top 24 is over in 2024 (55.4%, z +2.3).
4. **Median or mean: it is the median's level, not a starter problem in the mean.** Against the median number
   starters' median miss is -0.3 (QB top 12), +0.1 (RB top 24), +0.3 (WR top 36) and +0.4 (TE top 12) points, and
   at RB, WR and TE everybody's mean miss is +1.1 to +1.6 (the skew of scoring, the same size for starters and the
   rest). Against a walk-forward mean, starters run +0.44 (RB top 24), +0.56 (WR top 36) and +0.25 (TE top 12)
   over, the rest +0.45, +0.44 and +0.12: no extra gap for starters. QB top 12 is 0.64 under its mean (z -1.9). Slope of scored on served among starters:
   QB 0.83, RB 0.96, WR 1.09, TE 1.02 (1 = no shrinkage).
5. **The four input diagnostics: none is strong.**
   - Denominator (the gate): WR rows served 5+ on teams that drew 10%+ more targets than our expected targets over
     their last 4 weeks score above the number 50.6% of the time, against 50.8% where the team drew no more than
     expected: -0.2 points, **z -0.14: FAIL**. Miss size is the same in both bands (5.82 v 5.83). Team targets
     drawn run only 2% to 5% over the expected targets in every season, so there is little to fix. 2026 points
     the other way (-12.0 points, z -2.9).
   - Rank member: served v rank-free starters differ by +0.3 points at WR (z +0.1) and -1.6 at RB (z -0.5).
   - Recency: the 173 WR starters whose last-4 share is 6+ points above the share input score above the number
     46.2% of the time, **below** the rest (51.5%): -5.3 points, z -1.35. The 16 Dec "input lags" reading (53%,
     z +1.1) is gone on version 21.
   - Return points: WR level (-0.1 points, z -0.06). RB starters with return points 53.3% above against 49.6%
     (+3.7 points, z +1.46): the strongest of the four, and still under 2 SE.
6. **One pattern to know about, outside the registered rule.** The number sits a little low for the top of a
   position and a little high for the bottom: WR top 36 minus the rest +2.7 points of above-rate (z +2.6), TE top
   24 minus the rest +5.5 (z +4.1). That is the tilt by level the WR level shift was built for, and the owner
   switched that off on 22 Dec after its full check ("Switch off (Recommended)"), so it is not re-proposed here.
   It does not change the order inside a position.

**For the next round:** nothing needs registering on this evidence. If one thing is watched it is RB return points
(z +1.46), which would need its own registered idea and a new measurement before any fix is described.

## Task 2: not run (26 Dec 2026)

**The WR denominator cap was not built and not scored.** The rule fixed before any score says the primary
`wr_tden_cap_served_seedmean` is built only if `diag_denominator` passes (z +1.5 or more). Task 1 measured z -0.14,
and no cell is over its "gap remains" bar, so `reports/runs/starter-bias/t1-gate.json` reads
`primary_goes_ahead: false`.

- Checked: the registry (`reports/registry/starter_bias_20261226.jsonl`) holds one primary, registered once, with
  the result "not run (gate)" (diag_denominator z -0.14 under the bar +1.5; gap_remains False).
- No miss-size or pick-right number exists for the cap: the baseline stands (WR top 36 MAE 6.75, close pairs
  54.9% picked right).
- Not written: `own_model.TDEN_CAP_POS`, `scripts/dev/starterbias/extra.py`, the CAP arms, any score.py run,
  the switch-on dry run. `scripts/own_model.py` is untouched, so main's numbers are unchanged.
- Nothing adopted, nothing wired, no switch moved, nothing pushed. Verdict file:
  `reports/runs/starter-bias/t2-verdict.json` (`ran: false`).
- No owner decision conflicted with this.

## Acceptance checks on the frame (before any table)

- **Version:** the three walk-forward files at `origin/blend-train` ca55a27d (26 Dec 18:25 SAST) carry
  `inputs.fields` = 21; the rows file's signature is FIELDS_VERSION 21 with the source hash of this checkout's
  `own_model.py`, `news.py`, `status.py` (9e68aa75...), which are main's. `LEVEL_SHIFT_POS = ()`, `DERIVED_R1 = True`.
- **RB and TE** rebuild the strong-wind measure to the last bit (largest difference 0.0e+00 and
  0.0e+00; bar 1e-9).
- **WR against the carry-over report** (`reports/wr_carry_on.md`, seed 1 shipped files, 4.4587 on 13,479 rows to
  Week 15): its own frame rebuilt here on the head's files gives **4.4586 on 13,479 rows** (within 0.002: PASS).
  This job's frame holds 11,976 of those rows (all of its WR rows; the other 1,503 are 2026 Weeks 13 to 15 and
  rows the Base model's weekly rows do not carry). On the 11,976 shared rows: carry-over frame 4.6892,
  this frame **4.6892** (difference 0.000004: PASS). The 4.69 v 4.46 gap is the rows covered: the
  shared rows are the Base model's rows, who score more. Row by row the two differ by 0.033 points on average
  (largest 0.77): the median shift is learned from each frame's own earlier rows, and the carry-over frame
  still applied the retired return lean on 1,281 rows (without it that frame reads 4.4580; today's WR export does
  not serve it, and this frame does not either).
- **Rows and weeks:** QB 2,953, RB 7,309, WR 11,976, TE 5,406 graded rows, 2021 Week 2 to **2026 Week 12** (the rows
  file ends there, `calibrate.LAST_WEEK`; the walk-forward files run to Week 15). Served MAE on all rows: QB 7.8963,
  RB 4.6656, WR 4.6849, TE 3.7046.
- **QB** is own_model's rolling-origin number: `own_model_eval.walk` with `OM.FEATURES` on these rows, run in this
  checkout (the measure's Base walk), whose own_model is the one the rows' signature names.

## Tables

### 1. gate_starters_remeasure: scored minus served, pooled 2021-26

| Position | Rows | n | MAE | Median miss | Mean miss | Above the number (z v 50%) | Seasons equal: above (z) | Bar | Over the bar | Above-rate, top N minus the rest (z) |
|---|---|---|---|---|---|---|---|---|---|---|
| QB | top 12 | 1092 | 8.633 | -0.30 | +0.11 | 48.6% (z -0.9) | 48.7% (z -0.8) | z +2.6 | no | -0.5 (z -0.3) |
| QB | the rest (below top 12) | 1861 | 7.464 | -0.21 | +1.16 | 49.1% (z -0.8) | 49.0% (z -0.8) | | | |
| QB | top 24 | 2184 | 8.319 | -0.22 | +0.26 | 49.3% (z -0.6) | 49.3% (z -0.6) | z +2.6 | no | +1.5 (z +0.7) |
| QB | the rest (below top 24) | 769 | 6.697 | -0.40 | +2.24 | 47.9% (z -1.2) | 47.8% (z -1.2) | | | |
| QB | all | 2953 | 7.896 | -0.25 | +0.77 | 48.9% (z -1.1) | 48.9% (z -1.1) | | | |
| RB | top 12 | 1152 | 7.199 | -0.09 | +1.10 | 49.6% (z -0.3) | 49.7% (z -0.2) | z +2.6 | no | +0.1 (z +0.0) |
| RB | the rest (below top 12) | 6157 | 4.192 | +0.00 | +1.48 | 49.5% (z -0.8) | 49.6% (z -0.7) | | | |
| RB | top 24 | 2304 | 6.646 | +0.10 | +1.41 | 50.5% (z +0.5) | 50.4% (z +0.4) | z +2.6 | no | +1.4 (z +1.1) |
| RB | the rest (below top 24) | 5005 | 3.754 | +0.00 | +1.42 | 49.1% (z -1.4) | 49.3% (z -1.0) | | | |
| RB | top 36 | 3456 | 6.194 | +0.10 | +1.51 | 50.6% (z +0.7) | 50.6% (z +0.7) | z +2.6 | no | +2.1 (z +1.7) |
| RB | the rest (below top 36) | 3853 | 3.295 | +0.00 | +1.33 | 48.5% (z -1.9) | 48.8% (z -1.5) | | | |
| RB | all | 7309 | 4.666 | +0.00 | +1.42 | 49.5% (z -0.9) | 49.6% (z -0.7) | | | |
| WR | top 12 | 1152 | 7.624 | +0.27 | +1.64 | 50.7% (z +0.5) | 50.7% (z +0.5) | z +2.6 | no | +1.5 (z +1.0) |
| WR | the rest (below top 12) | 10824 | 4.372 | -0.04 | +1.39 | 49.2% (z -1.7) | 49.1% (z -1.7) | | | |
| WR | top 24 | 2304 | 7.029 | +0.36 | +1.45 | 51.5% (z +1.4) | 51.8% (z +1.7) | z +2.0 | no | +2.7 (z +2.2) |
| WR | the rest (below top 24) | 9672 | 4.127 | -0.07 | +1.40 | 48.8% (z -2.3) | 48.8% (z -2.3) | | | |
| WR | top 36 | 3456 | 6.745 | +0.30 | +1.52 | 51.3% (z +1.4) | 51.6% (z +1.6) | z +2.0 | no | +2.7 (z +2.6) |
| WR | the rest (below top 36) | 8520 | 3.849 | -0.08 | +1.37 | 48.5% (z -2.7) | 48.6% (z -2.5) | | | |
| WR | all | 11976 | 4.685 | -0.04 | +1.41 | 49.3% (z -1.4) | 49.4% (z -1.3) | | | |
| TE | top 12 | 1152 | 5.606 | +0.38 | +1.38 | 51.6% (z +1.1) | 51.6% (z +1.0) | z +2.6 | no | +3.1 (z +1.9) |
| TE | the rest (below top 12) | 4254 | 3.190 | -0.01 | +1.23 | 48.5% (z -2.0) | 48.2% (z -2.3) | | | |
| TE | top 24 | 2304 | 5.127 | +0.38 | +1.47 | 52.3% (z +2.2) | 52.1% (z +1.9) | z +2.6 | no | +5.5 (z +4.1) |
| TE | the rest (below top 24) | 3102 | 2.648 | -0.06 | +1.11 | 46.8% (z -3.6) | 46.6% (z -3.7) | | | |
| TE | all | 5406 | 3.705 | +0.00 | +1.26 | 49.1% (z -1.3) | 48.7% (z -1.6) | | | |

### 1b. The same cells by season (n; MAE; median miss; mean miss; above, z v 50%)

| Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| QB top 12 | 192; 9.65; -0.81; -0.77; 46.9% (z -0.8) | 192; 7.75; +0.87; +1.13; 52.1% (z +0.5) | 192; 8.17; -0.77; -0.28; 47.4% (z -0.7) | 192; 8.88; +0.28; +1.01; 50.5% (z +0.1) | 192; 8.61; -1.16; -1.02; 44.8% (z -1.4) | 132; 8.78; +0.13; +0.83; 50.8% (z +0.2) |
| QB rest of top 12 | 333; 7.36; -0.15; +1.19; 48.9% (z -0.4) | 305; 7.45; +0.94; +1.93; 53.8% (z +1.3) | 341; 7.67; -0.84; +0.88; 47.5% (z -0.9) | 339; 7.38; -0.64; +1.55; 49.0% (z -0.4) | 334; 7.53; -0.57; +0.61; 48.5% (z -0.5) | 209; 7.34; -0.55; +0.70; 46.4% (z -1.0) |
| QB top 24 | 384; 8.53; -0.89; -0.76; 46.1% (z -1.4) | 384; 7.79; +0.67; +1.20; 52.3% (z +0.9) | 384; 8.36; -0.57; -0.11; 48.2% (z -0.7) | 384; 8.28; +0.32; +0.89; 51.6% (z +0.6) | 384; 8.65; -0.49; -0.32; 48.2% (z -0.7) | 264; 8.30; -0.09; +0.81; 49.6% (z -0.1) |
| QB rest of top 24 | 141; 7.30; +0.70; +3.83; 53.9% (z +0.9) | 113; 6.79; +1.29; +3.07; 55.8% (z +1.2) | 149; 6.54; -1.05; +1.93; 45.6% (z -1.1) | 147; 7.01; -1.22; +2.59; 44.2% (z -1.4) | 142; 5.96; -0.91; +0.91; 44.4% (z -1.3) | 77; 6.52; -1.18; +0.54; 42.9% (z -1.2) |
| QB all | 525; 8.20; -0.25; +0.47; 48.2% (z -0.8) | 497; 7.57; +0.94; +1.62; 53.1% (z +1.3) | 533; 7.85; -0.84; +0.46; 47.5% (z -1.1) | 531; 7.92; -0.22; +1.36; 49.5% (z -0.2) | 526; 7.93; -0.76; +0.02; 47.1% (z -1.2) | 341; 7.89; -0.32; +0.75; 48.1% (z -0.7) |
| RB top 12 | 204; 7.29; +0.26; +0.74; 50.5% (z +0.1) | 204; 7.43; -1.18; +0.65; 45.6% (z -1.3) | 204; 6.76; -0.61; +0.13; 47.5% (z -0.7) | 204; 6.62; +0.48; +1.75; 52.0% (z +0.5) | 204; 7.73; -0.04; +1.52; 50.0% (z +0.0) | 132; 7.45; +0.65; +2.16; 53.0% (z +0.7) |
| RB rest of top 12 | 1106; 4.48; -0.03; +1.64; 48.7% (z -0.9) | 1182; 3.96; -0.05; +1.23; 48.5% (z -1.2) | 1084; 3.84; +0.00; +1.40; 48.5% (z -1.0) | 1051; 4.18; -0.01; +1.32; 48.8% (z -0.8) | 1100; 4.36; +0.26; +1.70; 52.4% (z +1.7) | 634; 4.44; +0.07; +1.64; 50.6% (z +0.4) |
| RB top 24 | 408; 6.70; +0.42; +1.41; 52.2% (z +0.9) | 408; 6.46; -0.11; +0.89; 49.0% (z -0.4) | 408; 6.59; +0.37; +1.25; 51.2% (z +0.5) | 408; 6.37; +0.73; +1.77; 52.2% (z +0.9) | 408; 7.03; -0.20; +1.55; 48.8% (z -0.5) | 264; 6.76; -0.04; +1.65; 48.9% (z -0.4) |
| RB rest of top 24 | 902; 4.10; -0.13; +1.54; 47.6% (z -1.5) | 978; 3.64; -0.08; +1.26; 47.6% (z -1.7) | 880; 3.24; -0.01; +1.18; 47.0% (z -1.7) | 847; 3.71; -0.04; +1.20; 47.9% (z -1.3) | 896; 3.92; +0.30; +1.73; 53.5% (z +2.3) | 502; 4.01; +0.42; +1.77; 52.2% (z +1.1) |
| RB top 36 | 612; 6.34; +0.32; +1.52; 51.1% (z +0.6) | 612; 6.20; +0.09; +1.19; 50.5% (z +0.2) | 612; 6.06; +0.52; +1.59; 53.1% (z +1.6) | 612; 6.05; +0.06; +1.58; 50.2% (z +0.1) | 612; 6.35; -0.24; +1.49; 48.2% (z -0.9) | 396; 6.15; +0.05; +1.80; 50.5% (z +0.2) |
| RB rest of top 36 | 698; 3.67; -0.12; +1.48; 47.1% (z -1.6) | 774; 3.11; -0.12; +1.11; 46.1% (z -2.4) | 676; 2.71; -0.06; +0.85; 44.1% (z -2.9) | 643; 3.17; -0.00; +1.21; 48.5% (z -0.8) | 692; 3.60; +0.44; +1.83; 55.3% (z +3.1) | 370; 3.69; +0.27; +1.66; 51.6% (z +0.7) |
| RB all | 1310; 4.91; -0.02; +1.50; 49.0% (z -0.8) | 1386; 4.47; -0.08; +1.15; 48.1% (z -1.7) | 1288; 4.30; +0.00; +1.20; 48.4% (z -1.2) | 1255; 4.58; -0.00; +1.39; 49.3% (z -0.5) | 1304; 4.89; +0.22; +1.67; 52.0% (z +1.5) | 766; 4.96; +0.13; +1.73; 51.0% (z +0.7) |
| WR top 12 | 204; 7.38; +0.85; +2.16; 52.5% (z +0.7) | 204; 7.97; -0.21; +1.92; 48.5% (z -0.4) | 204; 8.17; +0.52; +2.08; 51.5% (z +0.4) | 204; 7.38; +0.79; +1.58; 52.5% (z +0.7) | 204; 7.33; -0.50; +0.65; 48.5% (z -0.4) | 132; 7.43; +0.50; +1.33; 50.8% (z +0.2) |
| WR rest of top 12 | 2012; 4.47; -0.12; +1.28; 48.0% (z -1.8) | 1885; 4.32; -0.17; +1.29; 47.3% (z -2.4) | 1956; 4.23; +0.00; +1.43; 50.0% (z +0.0) | 1861; 4.54; +0.13; +1.71; 51.1% (z +0.9) | 1905; 4.25; -0.04; +1.20; 49.2% (z -0.7) | 1205; 4.46; +0.00; +1.46; 49.9% (z -0.1) |
| WR top 24 | 408; 6.91; -0.09; +1.23; 49.3% (z -0.3) | 408; 6.89; -0.19; +1.32; 48.8% (z -0.5) | 408; 7.58; +0.74; +2.07; 53.9% (z +1.5) | 408; 6.88; +1.05; +1.55; 53.7% (z +1.5) | 408; 6.62; -0.45; +0.52; 48.3% (z -0.7) | 264; 7.43; +1.37; +2.33; 56.8% (z +2.2) |
| WR rest of top 24 | 1808; 4.25; -0.10; +1.39; 48.2% (z -1.5) | 1681; 4.14; -0.17; +1.36; 47.1% (z -2.4) | 1752; 3.91; -0.02; +1.36; 49.3% (z -0.6) | 1657; 4.31; +0.07; +1.74; 50.6% (z +0.5) | 1701; 4.05; -0.02; +1.29; 49.3% (z -0.5) | 1073; 4.09; -0.17; +1.23; 48.3% (z -1.1) |
| WR top 36 | 612; 6.77; -0.10; +1.33; 48.9% (z -0.6) | 612; 6.55; -0.02; +1.39; 50.0% (z +0.0) | 612; 7.19; +0.84; +2.12; 54.1% (z +1.9) | 612; 6.81; +0.96; +1.89; 53.9% (z +1.8) | 612; 6.38; -0.37; +0.72; 48.9% (z -0.5) | 396; 6.78; +0.70; +1.72; 52.3% (z +0.9) |
| WR rest of top 36 | 1604; 3.97; -0.09; +1.37; 48.2% (z -1.4) | 1477; 3.90; -0.20; +1.33; 46.4% (z -2.7) | 1548; 3.57; -0.09; +1.24; 48.6% (z -1.1) | 1453; 3.98; +0.00; +1.62; 50.1% (z +0.1) | 1497; 3.80; -0.02; +1.32; 49.2% (z -0.6) | 941; 3.90; -0.10; +1.33; 49.0% (z -0.6) |
| WR all | 2216; 4.74; -0.09; +1.36; 48.4% (z -1.5) | 2089; 4.68; -0.17; +1.35; 47.4% (z -2.4) | 2160; 4.60; +0.01; +1.49; 50.1% (z +0.1) | 2065; 4.82; +0.15; +1.70; 51.2% (z +1.0) | 2109; 4.55; -0.06; +1.14; 49.1% (z -0.8) | 1337; 4.75; +0.00; +1.44; 50.0% (z -0.0) |
| TE top 12 | 204; 5.64; +0.82; +1.36; 53.4% (z +1.0) | 204; 5.28; -0.16; +0.65; 49.0% (z -0.3) | 204; 5.61; +0.61; +1.89; 53.4% (z +1.0) | 204; 5.87; +0.90; +1.82; 53.9% (z +1.2) | 204; 5.52; -0.21; +1.31; 48.0% (z -0.6) | 132; 5.77; +0.54; +1.16; 51.5% (z +0.3) |
| TE rest of top 12 | 772; 3.25; -0.11; +1.18; 48.3% (z -0.9) | 800; 3.08; -0.03; +1.34; 47.8% (z -1.3) | 718; 2.99; +0.00; +1.24; 49.4% (z -0.3) | 712; 3.20; +0.00; +1.31; 48.9% (z -0.6) | 772; 3.31; +0.13; +1.22; 50.8% (z +0.4) | 480; 3.37; -0.28; +1.03; 44.2% (z -2.8) |
| TE top 24 | 408; 5.07; +0.46; +1.42; 52.9% (z +1.2) | 408; 5.09; +0.07; +1.28; 50.5% (z +0.2) | 408; 5.03; +0.59; +1.78; 54.2% (z +1.6) | 408; 5.34; +0.89; +1.89; 55.4% (z +2.3) | 408; 5.15; +0.20; +1.38; 51.2% (z +0.5) | 264; 5.09; -0.62; +0.82; 48.1% (z -0.6) |
| TE rest of top 24 | 568; 2.80; -0.18; +1.07; 46.8% (z -1.5) | 596; 2.46; -0.06; +1.14; 46.3% (z -1.8) | 514; 2.41; +0.00; +1.07; 47.3% (z -1.2) | 508; 2.56; -0.03; +1.05; 45.7% (z -1.9) | 568; 2.79; -0.03; +1.13; 49.5% (z -0.2) | 348; 2.98; -0.17; +1.23; 44.0% (z -2.4) |
| TE all | 976; 3.75; -0.01; +1.22; 49.4% (z -0.4) | 1004; 3.52; -0.04; +1.20; 48.0% (z -1.3) | 922; 3.57; +0.07; +1.38; 50.3% (z +0.2) | 916; 3.80; +0.00; +1.42; 50.0% (z +0.0) | 976; 3.77; +0.06; +1.24; 50.2% (z +0.1) | 612; 3.89; -0.25; +1.05; 45.8% (z -2.2) |

Registered rule: a gap remains if WR top 24 or top 36 is at z >= +2.0, or any other listed cell at z >= +2.6. Cells over their bar: none.

### 2. mean_vs_median: the same cells against a walk-forward mean

| Position | Rows | n | MAE v the mean | Mean miss v the mean (z) | Above the mean | Median-number mean miss (z) |
|---|---|---|---|---|---|---|
| QB | top 12 | 1092 | 8.670 | -0.64 (z -1.9) | 46.3% | +0.11 (z +0.3) |
| QB | the rest (below top 12) | 1861 | 7.513 | +0.41 (z +1.7) | 45.4% | +1.16 (z +5.0) |
| QB | top 24 | 2184 | 8.353 | -0.50 (z -2.0) | 46.1% | +0.26 (z +1.1) |
| QB | the rest (below top 24) | 769 | 6.772 | +1.49 (z +4.4) | 44.6% | +2.24 (z +6.6) |
| RB | top 12 | 1152 | 7.256 | +0.13 (z +0.5) | 45.5% | +1.10 (z +4.0) |
| RB | the rest (below top 12) | 6157 | 4.276 | +0.51 (z +6.9) | 41.9% | +1.48 (z +20.0) |
| RB | top 24 | 2304 | 6.685 | +0.44 (z +2.5) | 45.8% | +1.41 (z +8.0) |
| RB | the rest (below top 24) | 5005 | 3.853 | +0.45 (z +5.9) | 41.0% | +1.42 (z +18.5) |
| RB | top 36 | 3456 | 6.236 | +0.54 (z +4.0) | 45.5% | +1.51 (z +11.3) |
| RB | the rest (below top 36) | 3853 | 3.409 | +0.36 (z +4.5) | 39.8% | +1.33 (z +16.6) |
| WR | top 12 | 1152 | 7.633 | +0.69 (z +2.3) | 47.2% | +1.64 (z +5.6) |
| WR | the rest (below top 12) | 10824 | 4.452 | +0.45 (z +7.3) | 42.0% | +1.39 (z +22.3) |
| WR | top 24 | 2304 | 7.037 | +0.50 (z +2.5) | 47.2% | +1.45 (z +7.3) |
| WR | the rest (below top 24) | 9672 | 4.215 | +0.47 (z +7.6) | 41.4% | +1.40 (z +22.8) |
| WR | top 36 | 3456 | 6.757 | +0.56 (z +3.6) | 47.0% | +1.52 (z +9.6) |
| WR | the rest (below top 36) | 8520 | 3.947 | +0.44 (z +7.1) | 40.7% | +1.37 (z +22.2) |
| TE | top 12 | 1152 | 5.634 | +0.25 (z +1.2) | 45.5% | +1.38 (z +6.4) |
| TE | the rest (below top 12) | 4254 | 3.332 | +0.12 (z +1.7) | 38.2% | +1.23 (z +17.1) |
| TE | top 24 | 2304 | 5.150 | +0.34 (z +2.4) | 45.2% | +1.47 (z +10.3) |
| TE | the rest (below top 24) | 3102 | 2.837 | +0.01 (z +0.1) | 35.7% | +1.11 (z +15.4) |

### 2b. Starters' mean miss v the walk-forward mean, by season (z)

| Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| QB top 12 | -1.03 (z -1.1) | +0.31 (z +0.4) | -1.20 (z -1.5) | +0.15 (z +0.2) | -1.91 (z -2.4) | +0.02 (z +0.0) |
| RB top 24 | +0.45 (z +1.0) | -0.17 (z -0.4) | +0.31 (z +0.8) | +0.83 (z +2.2) | +0.60 (z +1.4) | +0.70 (z +1.2) |
| WR top 36 | +0.52 (z +1.5) | +0.39 (z +1.0) | +1.13 (z +3.0) | +0.90 (z +2.3) | -0.25 (z -0.7) | +0.76 (z +1.6) |
| TE top 12 | +0.35 (z +0.7) | -0.48 (z -1.0) | +0.71 (z +1.4) | +0.66 (z +1.3) | +0.16 (z +0.3) | +0.03 (z +0.0) |

### 2c. Slope of scored on served (median regression; 1 = no shrinkage)

| Position | Starters | All rows | Starters by season |
|---|---|---|---|
| QB (top 12) | 0.829 | 0.996 | 2021: 0.71 2022: 0.86 2023: 0.80 2024: 1.10 2025: 0.47 2026: 1.20 |
| RB (top 24) | 0.955 | 1.006 | 2021: 1.01 2022: 0.75 2023: 0.76 2024: 0.99 2025: 0.97 2026: 1.12 |
| WR (top 36) | 1.090 | 1.026 | 2021: 1.23 2022: 0.95 2023: 0.79 2024: 1.03 2025: 1.10 2026: 1.31 |
| TE (top 12) | 1.016 | 1.038 | 2021: 0.59 2022: 1.08 2023: 0.77 2024: 1.01 2025: 1.44 2026: 1.22 |

### 7. Close pairs on the control: pick-right among each position's starters (pairs inside a week)

| Position | All pairs | Picked right | Close pairs (within 3) | Picked right (SE) | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| QB top 12 | 6006 | 57.37% | 3392 | 53.91% (1.09) | 54.9% (524) | 55.2% (528) | 53.6% (554) | 52.5% (672) | 51.8% (692) | 57.2% (422) |
| RB top 24 | 26496 | 59.42% | 14229 | 54.50% (0.56) | 56.9% (2286) | 54.5% (2639) | 52.9% (2823) | 53.4% (2785) | 54.8% (2336) | 55.5% (1360) |
| WR top 36 | 60480 | 58.98% | 38207 | 54.86% (0.45) | 55.7% (6825) | 55.4% (6805) | 53.0% (6582) | 54.0% (7023) | 54.6% (6920) | 57.5% (4052) |
| TE top 12 | 6336 | 60.57% | 4575 | 57.49% (0.91) | 55.8% (801) | 54.9% (715) | 58.6% (816) | 59.6% (860) | 58.1% (868) | 57.3% (515) |

### 1c. gate_with_hi_line (registered as a diagnostic before it was run): RB and TE cells with the implied-25+ layer

| Position | Rows | n | MAE | Median miss | Mean miss | Above the number (z v 50%) |
|---|---|---|---|---|---|---|
| RB | top 12 | 1152 | 7.196 | -0.34 | +0.77 | 48.3% (z -1.2) |
| RB | top 24 | 2304 | 6.643 | -0.10 | +1.17 | 49.4% (z -0.6) |
| RB | top 36 | 3456 | 6.194 | -0.04 | +1.33 | 49.8% (z -0.2) |
| TE | top 12 | 1152 | 5.598 | -0.06 | +1.05 | 49.7% (z -0.2) |
| TE | top 24 | 2304 | 5.125 | +0.13 | +1.25 | 51.1% (z +1.0) |

### 3. diag_denominator: WR rows served 5+, by the team's trailing-4-week drawn / expected targets

| Rows | Group | n | MAE | Median miss | Mean miss | Above the number (z v 50%) |
|---|---|---|---|---|---|---|
| WR served 5+ | lag4 <= 0 (expected at or above drawn) (44% of rows) | 2789 | 5.834 | +0.13 | +1.35 | 50.8% (z +0.9) |
| WR served 5+ | 0 to +10% (26% of rows) | 1648 | 5.866 | +0.07 | +1.66 | 50.2% (z +0.2) |
| WR served 5+ | lag4 >= +10% (drew more than expected) (30% of rows) | 1898 | 5.820 | +0.08 | +1.54 | 50.6% (z +0.5) |

**Above-rate, lag4 >= +10% minus lag4 <= 0: -0.21 points, z -0.14** (bar z >= +1.5: FAIL); seasons equal -1.15, z -0.78; median miss difference -0.04; MAE difference -0.015 (z -0.1).

| Season | WR rows served 5+ | lag4 <= 0 | 0 to +10% | >= +10% | Mean lag4 (rows) | Mean lag4 (team-weeks) | Above: hi minus lo (z) |
|---|---|---|---|---|---|---|---|
| 2021 | 1151 | 44% | 26% | 30% | +2.3% | +2.7% | +1.2 (z +0.4) |
| 2022 | 1139 | 47% | 25% | 28% | +2.2% | +2.0% | +3.6 (z +1.0) |
| 2023 | 1115 | 45% | 29% | 26% | +1.8% | +2.3% | -6.1 (z -1.7) |
| 2024 | 1094 | 41% | 24% | 35% | +4.5% | +4.9% | +2.7 (z +0.8) |
| 2025 | 1115 | 48% | 24% | 28% | +2.3% | +2.7% | +3.7 (z +1.0) |
| 2026 | 721 | 36% | 30% | 34% | +4.6% | +4.3% | -12.0 (z -2.9) |

Robustness (four full earlier weeks only): -0.09 points, z -0.05 (n 1456 v 2092).

Robustness (WR top 36 only): +0.28 points, z +0.14 (n 967 v 1395).

Robustness (every WR row (no served floor)): +0.19 points, z +0.17 (n 3421 v 4931).

### 4. diag_rank_member: starters where the rank member is served v the rank-free recipe

| Rows | Group | n | MAE | Median miss | Mean miss | Above the number (z v 50%) |
|---|---|---|---|---|---|---|
| RB top 24 | rank member served | 2015 | 6.668 | +0.08 | +1.38 | 50.3% (z +0.3) |
| RB top 24 | rank-free recipe served | 289 | 6.495 | +0.39 | +1.61 | 51.9% (z +0.7) |
| RB top 24 | difference in above-rate | | | | | -1.6 points (z -0.53); seasons z +0.8 +0.0 -1.7 +1.5 -0.6 n/a |
| RB top 24 | rank member minus rank-free, low third (under -0.18) | 768 | 6.778 | -0.09 | +1.44 | 49.5% (z -0.3) |
| RB top 24 | middle third | 768 | 6.536 | +0.57 | +1.62 | 52.0% (z +1.1) |
| RB top 24 | high third (+0.12+) | 768 | 6.625 | +0.01 | +1.16 | 50.0% (z +0.0) |
| RB top 24 | high third minus low third, above-rate | | | | | +0.5 points (z +0.21) |
| WR top 36 | rank member served | 3009 | 6.695 | +0.30 | +1.51 | 51.3% (z +1.4) |
| WR top 36 | rank-free recipe served | 447 | 7.079 | +0.20 | +1.57 | 51.0% (z +0.4) |
| WR top 36 | difference in above-rate | | | | | +0.3 points (z +0.12); seasons z -1.2 +0.9 +0.4 +0.6 +0.1 -0.9 |
| WR top 36 | rank member minus rank-free, low third (under +0.00) | 857 | 6.892 | +0.04 | +1.38 | 50.4% (z +0.2) |
| WR top 36 | middle third | 1447 | 6.686 | +0.34 | +1.36 | 51.1% (z +0.8) |
| WR top 36 | high third (+0.57+) | 1152 | 6.710 | +0.62 | +1.81 | 52.2% (z +1.4) |
| WR top 36 | high third minus low third, above-rate | | | | | +1.8 points (z +0.76) |
| TE top 12 | rank member served | 1148 | 5.595 | +0.38 | +1.36 | 51.5% (z +1.0) |
| TE top 12 | rank-free recipe served | n/a |
| TE top 12 | difference in above-rate | | | | | n/a; seasons z n/a n/a n/a n/a n/a n/a |
| TE top 12 | rank member minus rank-free, low third (under -0.14) | 384 | 5.619 | +0.67 | +1.37 | 53.4% (z +1.3) |
| TE top 12 | middle third | 384 | 5.601 | +0.27 | +1.42 | 51.0% (z +0.4) |
| TE top 12 | high third (+0.19+) | 384 | 5.598 | +0.05 | +1.35 | 50.3% (z +0.1) |
| TE top 12 | high third minus low third, above-rate | | | | | -3.1 points (z -0.87) |

### 5. diag_recency: WR starters whose last-4 target share is 6+ points above the share input

| Rows | Group | n | MAE | Median miss | Mean miss | Above the number (z v 50%) |
|---|---|---|---|---|---|---|
| WR top 36 | last-4 share 6+ points above the input (4 games this season) | 173 | 6.292 | -0.71 | +1.28 | 46.2% (z -1.0) |
| WR top 36 | the rest | 3283 | 6.769 | +0.40 | +1.53 | 51.5% (z +1.7) |
| WR top 36 | difference in above-rate | | | | | -5.3 points (z -1.35); seasons z n/a -1.2 n/a +0.7 -1.2 n/a |
| WR top 24 | last-4 share 6+ points above the input | 123 | 6.290 | -0.68 | +1.23 | 47.2% (z -0.6) |
| WR top 24 | the rest | 2181 | 7.071 | +0.45 | +1.46 | 51.7% (z +1.6) |
| WR top 24 | difference in above-rate | | | | | -4.6 points (z -0.96); seasons z n/a n/a n/a n/a n/a n/a |

### 6. diag_return_points: starters with return points in the Base input (om_ret > 0) v without

| Rows | Group | n | MAE | Median miss | Mean miss | Above the number (z v 50%) |
|---|---|---|---|---|---|---|
| WR top 36 | om_ret > 0 | 887 | 6.259 | +0.12 | +1.20 | 51.2% (z +0.7) |
| WR top 36 | no return points | 2569 | 6.913 | +0.34 | +1.62 | 51.3% (z +1.3) |
| WR top 36 | difference in above-rate | | | | | -0.1 points (z -0.06); seasons z +2.7 +0.5 +0.4 -1.8 -0.8 -0.6 |
| RB top 24 | om_ret > 0 | 552 | 6.269 | +0.59 | +1.90 | 53.3% (z +1.5) |
| RB top 24 | no return points | 1752 | 6.765 | -0.05 | +1.25 | 49.6% (z -0.3) |
| RB top 24 | difference in above-rate | | | | | +3.7 points (z +1.46); seasons z -0.5 -0.5 +1.7 +1.0 +1.2 +0.9 |

## How it was measured

- `scripts/research_starter_bias.py` (frame, bias, diag, record), importing `research_starters_over.py` (frame,
  clustered SEs, slope, the 25+ layer) and `research_strong_wind.py measure`; nothing in either was edited.
- Served number: the Blend's walk-forward series at blend-train's head: the recipe (RB E3, WR E4, TE E6), or the
  rank recipe where the member is in the file and the weekly scrape passes the 3-day gate (`own_model.rank_fresh`),
  plus the walk-forward median shift (a constant from earlier graded rows; the level shift is off), leaned to the
  Base model by `blend_model.lean_weight_for` (DERIVED_R1 on; no return lean at WR, whose rank member reads
  returns). QB: own_model.
- Starters: each week's top N by the served number among graded rows (players who played). "The rest" is every
  other graded row at the position that week.
- Above-rate z is against 50%, rows pooled, SEs clustered by team-game (the reading the registered bars came from);
  the seasons-equal reading is beside it and agrees on every cell. A tie with the number counts as not above.
- Walk-forward mean: the unshifted number plus the mean miss of earlier rows, leaned alike (QB: the number plus the
  mean miss of earlier QB rows).
- lag4: per team-week, targets drawn by the team's graded RB, WR and TE rows divided by their Base expected targets
  (`om_xtgt_cq`; TE `om_xtgt_q`), summed over the team's last 4 graded weeks this season strictly before the row's
  week (fewer if the season is younger; a row with no earlier week is left out), minus 1. Three robustness reads
  (four full weeks only, WR top 36 only, no served floor) give z -0.05, +0.14, +0.17.
- Last-4 share (recency): his targets over his team's in his last 4 games this season before the week, 4 games
  required; from the nflverse weekly stats.
- Close pairs: `scripts/pairwise.py`, pairs inside a week among the position's starters, numbers within 3 points;
  SE by a bootstrap over weeks (500 draws).
- Variant added by this task, registered as a diagnostic before it was run: `gate_with_hi_line`.
- Test: `tests/test_research_starter_bias.py` (15 tests; synthetic rows; skips with numpy hidden): the top-N
  mask, the above-rate z, and lag4 reading only earlier weeks (a deliberately leaked current week fails it). Run
  with `scripts/dev/gate.py --only` (with and without numpy) for this file and `tests.test_protocol`; the full gate
  was not run, since no runtime file changed.

## Not done

- 2026 Weeks 13 to 15 are not in the tables: the Base model's rows file ends at Week 12 and was not rebuilt.
- The primary and its seven scoring diagnostics (`base_only_wr_tden_cap`, `served_seed1`, `served_seed2`,
  `served_noise_s1_s2`, `served_changed_rows`, `served_te_rb_untouched`, `top_rows`) were not run: the gate failed.
- Triggered recency (live at RB, WR, TE, weight 0.10) is not replayed: the rows file does not carry its inputs. The
  25+ layer is replayed only in `gate_with_hi_line`, from earlier rows, not from the export's own factor.
- The walk-forward mean is a stand-in for the served mean, as on 16 Dec.
- No fix was built, and nothing was wired.

## Project manager's review (26 Dec 2026)

**Verdict: the project fails to produce a fix, by its own gate; the baseline stands.** The pre-registered primary
`wr_tden_cap_served_seedmean` has no `protocol.verdict` result: it was recorded "not run (gate)" because the
control-only diagnostic `diag_denominator` read z -0.14 against the registered bar of +1.5, and no starter cell is
over its bar. Nothing is adopted, wired or pushed.

- **Miss size and pick-right (unchanged).** Starters' MAE: QB top 12 8.63, RB top 24 6.65, WR top 36 6.75, TE top
  12 5.61. Close pairs picked right: QB 53.9%, RB 54.5%, WR 54.9%, TE 57.5%.
- **Checked against the files.** `t1-gate.json`: `gap_remains` false, `primary_goes_ahead` false, ten cells with
  their bars (WR top 24 z +1.38 and top 36 z +1.42 against +2.0; TE top 24 z +2.21 against +2.6). The registry has
  16 registrations (one primary, written before any score) and 9 results; the table at the top of this report
  lists every variant. The fresh checker re-ran frame, bias and diag from committed inputs and reproduced every
  registered value (0 numeric differences); it reported no gaps.
- **One reading note.** `t1-gate.json` `diagnostic_z.diag_rank_member` is -0.87: that is the largest contrast in the
  rank-member result (TE top 12, high third minus low third), not the WR (z +0.12) or RB (z -0.53) served-v-rank-free
  differences quoted above. All are under 2 SE; the conclusion does not change.
- **Switches.** None touched. `scripts/blend_model.py`, `scripts/model.py`, `scripts/own_model.py`,
  `scripts/protocol.py` and all of `data/` are identical to `origin/main`: `LEVEL_SHIFT_POS = ()` (owner, 22 Dec
  2026: "Switch off (Recommended)"), `WR_CARRY_POS = ("WR",)` (owner, 26 Dec 2026: "Switch on, push when ready
  (Recommended)"), `FIELDS_VERSION` 21, `data/blend_switch.json` and `data/own_switch.json` as on main. No
  `TDEN_CAP_POS` exists.
- **Tests.** With numpy hidden: `tests.test_research_starter_bias`, `tests.test_protocol`,
  `tests.test_wr_fit_switches`, `tests.test_switch_inputs`: 132 tests OK (21 skipped). With numpy, `gate.py --only`
  for the research test and `tests.test_protocol`: 66 OK. The checker's full numpy-hidden gate: 4,356 tests OK.
- **Steps that ran on Opus because Fable was limited:** none.
- **Open.** 2026 Weeks 13 to 15 are not in the tables (rows file ends at Week 12); the WR carry-over acceptance
  check needs an uncommitted matrix and was not reproduced by the checker (it does not feed the gate); the level
  tilt (WR top 36 minus the rest z +2.6, TE top 24 z +4.1) and RB return points (z +1.46) are noted, not acted on.
