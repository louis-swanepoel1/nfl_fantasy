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
- **Floors and ranges.** Only the median and the mean were tested. The owner's second question ("higher floor maybe?") is about the p10 on the card; whether a new-QB back's range is narrower or its floor higher was not measured. No usage change makes it unlikely, but it is not shown.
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
```

- `scripts/dev/checkdown/cd_common.py` (event, roles, loaders), `cd_measure.py`, `cd_score.py`
- `reports/qb_checkdowns_measure.json`, `reports/qb_checkdowns_score.json`
- `reports/registry/qb_checkdowns.jsonl` (registration and results)
- Blend matrices and walk-forward files are read from the first of `.cache/blend`, `../basecheap/.cache/blend`, `../tridirect/.cache/blend` that loads (`CD_BLEND` overrides); this run used basecheap's.

**Verification, 25 Dec 2026 (independent rerun).** Both scripts rerun: the two JSON files and the registry file are byte-identical. The self-check rebuilt 2973 team-games and 197 usage episodes from data cut off before their own week with the same event, role, expected starter and baseline; starters match `History.starter_of` on 3678 team-games (0 differ). The shift for season Y uses only seasons before Y (asserted, and recomputed by hand from the rows file: same constants and gains). Five targeted rows checked by hand against the nflverse weekly file (starters by week, start number, old QB, the back's role from carries and targets a game): all agree. Three of the five backs had a stat line that week and their targets match; two scored 0 with no line. Actual points are league scoring: one row is 9.67 points of kick-return yards over plain PPR, one is 1.0 over (not traced, consistent with a bonus). Control scores exactly 0.

**Project review, 25 Dec 2026.** `cd_score.py` rerun again: score JSON, measure JSON and registry file byte-identical, no registry line appended. The branch's four commits change only `scripts/dev/checkdown/` and `reports/` (no `data/` file, switch, model file, page or backlog). `tests.test_protocol` and `tests.test_qb_context` pass with numpy hidden (58 tests, 4 skipped). No switch exists for this idea, so none is on. Verdict stands: `protocol.verdict` returns adopt True on the sound path only because nothing is harmed; the derived shift is 0, so nothing is adopted. Still open for the owner: the card's floor (p10) under a new QB was not measured.
