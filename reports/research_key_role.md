# Key-role constants derived from data (job 5 of "every number derived")

Research only: nothing live changed. `scripts/derived_keyrole.py` is **off** (`ON = False`); each switch-on is the owner's word (24 Dec 2026: "Re-score, then ask me (Recommended)"). Registry: `reports/registry/key_role_20261228.jsonl` (registered before any score, commit 354d4b41). Rule: `reports/derivation_protocol.md`.

## Summary (all groups)

"Miss size" is the mean absolute error against actual league points (+ = smaller miss). "Pick-right" is how often the higher of two close numbers (within 3 points) scored more. For a display sign there is no number, so the table gives extra hits per candidate row instead.

| Constant | Today | Derived (2027) | Miss size change | Pick-right change (close pairs) | Verdict |
|---|---|---|---|---|---|
| A · `returns.INFLATED` | RB 0.10, WR 0.05, TE 0.05 | RB 0.0125, WR 0.00625, TE 0.0125 | RB +2.18% (z 3.2), WR +1.77% (z 4.5), TE +2.59% (z 2.5) | RB +2.4 pts (z 2.7), WR +0.9 (z 3.0), TE +1.2 (z 3.1) | **DERIVED**, off |
| A · `returns.LEAD` | RB 0.30, WR 0.15, TE 0.12 | RB 0.10, WR 0.10, TE 0.04 | RB +0.98% (z 0.7), WR +1.54% (z 2.7), TE +3.31% (z 2.4) | RB −0.1 pts (z −0.3), WR +0.6 (z 1.9), TE −0.1 (z −0.2) | **DERIVED**, off; RB with a 2021 season guard |
| A · `returns.WINDOW` | 4 games | 5 picked, fails | −0.12% (z −0.3) | −0.3 pts (z −1.8, under the −1 bar) | MEASURED-STANDS |
| A · `spikes.SNAP_STEP` | 0.15 | 0.0 | display sign: +0.0130 extra hits a row (z 7.8); flagged 3,768 → 11,641, hit rate 52.4% → 51.3% | none (no number) | **DERIVED**, off; `spikes.RATE` must be re-measured first |
| A · `spikes.SHARE_STEP` | RB 0.12, WR 0.07, TE 0.07 | RB 0.03, WR 0.025, TE 0.025 | display sign: RB +0.0116 a row (z 4.5), WR +0.0013 (z 1.5), TE −0.0008 (z −0.3); hit rate RB 59% → 57%, WR 56% → 51%, TE 53% → 50% | none (no number) | **DERIVED**, off; WR and TE on the sound bar only, each with a 2023 season guard |
| A · `spikes.TREND_MIN` | 1000 adds | none | cannot be scored: 5 dated weeks, no row under the cut | none | NEEDS-LOGGING |
| A · `own_model.KAL_RATIOS` (the ratio behind `om_b_kal`) | 0.02 | 0.04 | RB −0.01% (z −0.35): flat | RB +0.04 pts (z 0.3) | **DERIVED**, off, not wired (sound bar, no measured gain); 0.05 and 0.15 are MOOT |
| A · `own_model.KAL_SEASON` | 4.0 | stands | RB −0.03% (z −1.2; 2024 z −2.7), WR 0.00% (z −0.4) | RB −0.1 pts (z −0.6) | MEASURED-STANDS |
| A · `own_model.OBS_VAR` | RB 45, WR 45, TE 25 | none | no number moves (largest move 3e-12 points) | none | MOOT |
| A · `own_model.TREND.usage` | RB 0.15, WR 0.07, TE 0.07 | none | proxy only: RB −0.01%, WR +0.01%, TE −0.13% | none | MOOT (no served reader) |
| A · `own_model.TREND.pass_rate` | 0.05 | 0.03 picked, fails | WR −0.01% (z −0.4; 2026 z −3.4) | WR −0.1 pts (z −1.7, under the −1 bar) | MEASURED-STANDS |
| A · `own_model.TREND.form` | 0.30 | 0.20 | WR +0.02% (z 1.6) | WR +0.03 pts (z 0.4) | **DERIVED**, off, not wired |
| A · `key_role.joint_A` | | the set above together | returns block +4.01% (z 6.5), every season ahead; Base block +0.01% (z 0.8) | returns +1.6 pts (z 3.3); Base RB +0.04, WR +0.03 pts | passes: the set stays |

## Group A: spike triggers, the returns gates, Kalman and trend cuts

### What was done, and where it departs from the brief
- **Seasons.** Verdicts use 2021–26 only, seasons equal, 2026 one among them. The project brief asked for "plus pooled-only 2013–2020"; the later owner decision narrows the wide window (26 Dec 2026: "QB, K, DEF only (Recommended)"), so at RB, WR and TE the older seasons are a registered diagnostic only. **That diagnostic (`pooled_with_2013_20`) was not run** for any group A constant: the Base walks would need the wide rows re-fielded per variant, and the spikes and returns rows need history before 2020 that the loaders do not hold. It is recorded as NOT RUN with the reason; no verdict reads it.
- **Seeds.** 0 refit arms: no arm refits trees or boosted models (Base is a ridge-type fit, the signs and gates are counts), so every result is deterministic and no 3-seed run applies.
- **Control.** Today's value scores exactly 0 in every cell (asserted in `a_common.nested`); for the Base walks today's value was also walked through the variant path and matched the control walk to 0.0.
- **The returns gates are scored on the number they decide, not on the Base number.** The registration scores a served-number input on the Base model's this-week number, but no Base input reads `returns.LEAD`, `INFLATED` or `WINDOW`: they decide the fill-in's later-weeks card (`Returns.absent_leaders` → `Returns.adjust` → `waivers.returns_adjust`) and which events `returns_fit.fit_lam` learns from. This was written in `families_A.json` before any score. Number scored: the fill-in's league points per game over the 4 team games after the first choice returns = his points per game in his last 4 games during the absence × min(1, share after ÷ share during) when gated, unchanged when not; lam refitted on gated events of earlier seasons only. Universe: 2,685 (return, teammate) rows 2021–26 (RB 494, WR 1,729, TE 462), from `returns_fit.season_rows` with the gates open. The pick-right SE for this family is taken across the 6 seasons (pairs share rows), which is coarse.
- **The spike signs** are scored on every RB/WR/TE player-week of the Base rows (23,297 with a snap step, 23,178 with a usage step, 2021–26), with `spikes.triggers`' own step formulas and the published hit ("beats his prior level `om_shr` over his next 4 games", `reports/own_model.md`). Two approximations, stated before scoring: every played game counts as healthy, and games run back to last season. The hit rates here are lower than `spikes.RATE` (RB snap 61% here, 70% published) because the published rate counts only a player-season's first fire of `own_model_breakout`'s 3-game step, not every flagged week of the sign the page shows.
- **Grid extensions** (logged in `grid_A.json`): both spike cuts and four returns cells first picked the lower grid edge; the grids were extended below it until the curve fell, with half-steps; the Kalman ratio and TREND.form got a half-step refine.
- **Commit trailer.** Commits carry the session's attribution line (Claude Fable 5.2), not the brief's "Claude Opus 5.5": the session's own attribution rule takes precedence over a brief.

### Where each constant came from
| Constant | Source found |
|---|---|
| `spikes.SNAP_STEP` 0.15, `SHARE_STEP` | No report derives them (`reports/constants_status.md` row 25: "No report names them"). 0.15 is `own_model_breakout.THR["snap"]`, a case-study threshold; the RB usage step was set to 0.12 by hand beside `TREND.usage` 0.15. |
| `spikes.TREND_MIN` 1000 | Hand-set; no report. |
| `returns.LEAD`, `INFLATED`, `WINDOW` | `reports/returns.md` §3–4 defines the first choice and the fill-in's share after the return; the three numbers were chosen, not fitted. |
| `own_model.KAL_RATIOS`, `KAL_SEASON`, `OBS_VAR` | `reports/own_model.md` (breakout section) tested the three ratios as given; none was searched. Readers: `own_model.py` only; `blend_model.py` and `go_for_it.py` read none of group A's constants (grep, in `families_A.json`). |
| `own_model.TREND` | Owner's case studies, 27 Nov 2026 (`own_model_breakout.py`); thresholds set by hand. |

### Outcomes
- **DERIVED, wired behind the off switch:** `returns.LEAD`, `returns.INFLATED`, `spikes.SNAP_STEP`, `spikes.SHARE_STEP`.
- **DERIVED, recorded, not wired (integration):** `own_model.KAL_RATIOS` 0.04, `own_model.TREND.form` 0.20. Both pass the registered sound bar; neither shows a gain the data can tell from zero (the Kalman curve is flat from 0.01 to 0.08).
- **MEASURED-STANDS:** `returns.WINDOW` (5 picked; pick-right z −1.84), `own_model.KAL_SEASON` (RB pooled z −1.2 and 2024 z −2.7; one constant, so WR's harmless 2.0 cannot go in alone), `own_model.TREND.pass_rate` (pick-right z −1.67, 2026 z −3.4).
- **MOOT:** `own_model.OBS_VAR` (the filter starts at the observation variance, so its gain is scale-free: no Base number moves at any scale), `own_model.TREND.usage` (only `own_model_breakout.py` reads it; as an added Base input it does nothing), the 0.05 and 0.15 Kalman ratios (they feed no `om_*` field).
- **NEEDS-LOGGING:** `spikes.TREND_MIN`. `origin/ledger` holds 5 dated scrapes (2026 Weeks 12–16), about 50 players each, the lowest count about 1,600, so no row sits under the cut. Logging to add: ask Sleeper's trending endpoint for its full list (limit 200) and keep it through 2027; re-run once 300 flagged rows have four later games.

### What the owner should know before a switch-on
- **The spike cuts are a different sign at the derived values.** The registered objective counts every flagged row that beats the position's usual rate, so it loosens the cuts until "any step up" is flagged: two to three times the rows, at a hit rate up to 6 points lower (RB snap 61% → 56%). The page's "hit N%" (`spikes.RATE`) would overstate those rows until it is re-measured, and the list is capped at 6 rows ranked by rate, so the gain on the page is smaller than the table suggests. Recommended: leave the two spike cuts out of the first switch-on, or re-measure `RATE` in the same change.
- **TE's SHARE_STEP passed with a small loss** (−0.0008 a row, z −0.3) on the sound bar; WR's gain is inside the noise (z 1.5). Only RB's is a clear gain.
- **Season guards a switch-on would add** (proposed, not written): `returns.LEAD` RB 2021 (z −2.12), `spikes.SHARE_STEP` WR 2023 (z −2.38) and TE 2023 (z −2.28).
- **Switch-on needs:** the returns gates need `data/returns_params.json` "lam" refitted with the switch on (no FIELDS_VERSION bump, no Blend rebuild); the spike cuts need `spikes.RATE` re-measured; the two own_model values need wiring in `scripts/own_model.py`, a FIELDS_VERSION bump, a repack and a Blend rebuild.

### Tables
Each block leads with close-pair pick-right and miss size, per season and pooled. Display signs show hit rate, lift and flagged count instead.

#### spikes.SNAP_STEP (F2)

**SNAP_STEP, ALL (the primary: one value)** — today 0.15, value for 2027 **0.0**; pooled optimum 0.0 (90% interval -0.025 to 0), plateau centre 0. Verdict: adopt (small win).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021–26 |
|---|---|---|---|---|---|---|---|
| Today's cut: flagged · hit rate · lift | 742 · 54% · 1.15 | 704 · 50% · 1.14 | 595 · 53% · 1.21 | 657 · 51% · 1.04 | 644 · 53% · 1.13 | 426 · 52% · 1.02 | 3768 · 52% · 1.12 |
| 2027 value: flagged · hit rate · lift | 2175 · 52% · 1.10 | 2073 · 48% · 1.09 | 2040 · 50% · 1.15 | 2026 · 54% · 1.10 | 2068 · 50% · 1.07 | 1259 · 54% · 1.05 | 11641 · 51% · 1.10 |
| Excess hits per candidate row, nested − today (z) | +0.0000 (+0.00) | -0.0005 (-0.25) | +0.0026 (+1.24) | +0.0340 (+6.96) | +0.0113 (+2.25) | +0.0305 (+4.71) | +0.0130 (+7.78) |
| cut scored (picked on earlier seasons) | 0.15 | 0.1 | 0.1 | 0.0 | 0.0 | 0.0 | |

Rows whose flag changes: 4314, z +7.57. By cut (flagged · hit rate · lift, 2021–26): -0.1: 17305 · 49% · 1.06; -0.05: 14825 · 50% · 1.07; -0.025: 13140 · 51% · 1.08; 0.0: 11641 · 51% · 1.10; 0.0125: 10659 · 51% · 1.10; 0.025: 9781 · 52% · 1.10; 0.0375: 8915 · 52% · 1.11; 0.05: 8277 · 52% · 1.11; 0.075: 6725 · 52% · 1.11; 0.1: 5682 · 52% · 1.12; 0.125: 4577 · 52% · 1.12; 0.15: 3768 · 52% · 1.12; 0.175: 2994 · 53% · 1.13; 0.2: 2470 · 53% · 1.13; 0.25: 1626 · 53% · 1.14; 0.3: 1123 · 55% · 1.17.

**SNAP_STEP, RB (cell)** — today 0.15, value for 2027 **0.0**; pooled optimum 0.025 (90% interval -0.02625 to 0.0375), plateau centre 0.0125. Verdict: adopt (small win).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021–26 |
|---|---|---|---|---|---|---|---|
| Today's cut: flagged · hit rate · lift | 222 · 60% · 1.20 | 207 · 57% · 1.22 | 183 · 64% · 1.35 | 184 · 55% · 1.14 | 157 · 73% · 1.37 | 109 · 60% · 0.99 | 1062 · 61% · 1.22 |
| 2027 value: flagged · hit rate · lift | 606 · 55% · 1.09 | 617 · 51% · 1.09 | 596 · 55% · 1.16 | 567 · 55% · 1.13 | 562 · 60% · 1.11 | 325 · 62% · 1.03 | 3273 · 56% · 1.11 |
| Excess hits per candidate row, nested − today (z) | +0.0000 (+0.00) | -0.0025 (-0.87) | +0.0000 (+0.00) | +0.0138 (+2.04) | +0.0170 (+2.38) | +0.0291 (+3.45) | +0.0096 (+4.32) |
| cut scored (picked on earlier seasons) | 0.15 | 0.175 | 0.15 | 0.0375 | 0.0375 | 0.0375 | |

Rows whose flag changes: 714, z +3.97. By cut (flagged · hit rate · lift, 2021–26): -0.1: 5091 · 53% · 1.06; -0.05: 4264 · 54% · 1.07; -0.025: 3725 · 55% · 1.09; 0.0: 3273 · 56% · 1.11; 0.0125: 2976 · 56% · 1.12; 0.025: 2735 · 57% · 1.13; 0.0375: 2501 · 57% · 1.14; 0.05: 2333 · 57% · 1.14; 0.075: 1912 · 58% · 1.14; 0.1: 1627 · 58% · 1.16; 0.125: 1311 · 59% · 1.18; 0.15: 1062 · 61% · 1.22; 0.175: 819 · 62% · 1.24; 0.2: 669 · 63% · 1.25; 0.25: 418 · 65% · 1.28; 0.3: 283 · 67% · 1.32.

**SNAP_STEP, WR (cell)** — today 0.15, value for 2027 **0.0**; pooled optimum 0.0 (90% interval -0.02625 to 0.0125), plateau centre 0. Verdict: adopt with guard (small win), season guard {'season': 2024, 'z': -2.22}.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021–26 |
|---|---|---|---|---|---|---|---|
| Today's cut: flagged · hit rate · lift | 354 · 53% · 1.16 | 352 · 51% · 1.14 | 298 · 48% · 1.15 | 333 · 49% · 0.98 | 340 · 44% · 1.00 | 239 · 54% · 1.04 | 1916 · 50% · 1.08 |
| 2027 value: flagged · hit rate · lift | 1068 · 51% · 1.12 | 993 · 48% · 1.09 | 1029 · 48% · 1.15 | 1015 · 53% · 1.06 | 1004 · 47% · 1.06 | 658 · 55% · 1.06 | 5767 · 50% · 1.09 |
| Excess hits per candidate row, nested − today (z) | +0.0000 (+0.00) | -0.0020 (-0.61) | -0.0011 (-0.35) | -0.0074 (-2.22) | +0.0096 (+1.43) | +0.0367 (+4.31) | +0.0060 (+2.94) |
| cut scored (picked on earlier seasons) | 0.15 | 0.25 | 0.25 | 0.25 | 0.0 | 0.0 | |

Rows whose flag changes: 1592, z +2.12. By cut (flagged · hit rate · lift, 2021–26): -0.1: 8359 · 48% · 1.06; -0.05: 7279 · 49% · 1.07; -0.025: 6501 · 49% · 1.08; 0.0: 5767 · 50% · 1.09; 0.0125: 5283 · 50% · 1.09; 0.025: 4837 · 50% · 1.09; 0.0375: 4402 · 50% · 1.09; 0.05: 4093 · 50% · 1.10; 0.075: 3336 · 51% · 1.11; 0.1: 2816 · 51% · 1.11; 0.125: 2298 · 50% · 1.09; 0.15: 1916 · 50% · 1.08; 0.175: 1558 · 50% · 1.09; 0.2: 1310 · 50% · 1.09; 0.25: 908 · 51% · 1.11; 0.3: 653 · 51% · 1.12.

**SNAP_STEP, TE (cell)** — today 0.15, value for 2027 **0.0**; pooled optimum 0.0 (90% interval -0.05 to 0), plateau centre -0.025. Verdict: adopt (small win).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021–26 |
|---|---|---|---|---|---|---|---|
| Today's cut: flagged · hit rate · lift | 166 · 48% · 1.04 | 145 · 41% · 0.99 | 114 · 50% · 1.13 | 140 · 50% · 1.04 | 147 · 53% · 1.19 | 78 · 37% · 0.91 | 790 · 47% · 1.06 |
| 2027 value: flagged · hit rate · lift | 501 · 50% · 1.07 | 463 · 44% · 1.08 | 415 · 51% · 1.15 | 444 · 54% · 1.13 | 502 · 48% · 1.07 | 276 · 43% · 1.04 | 2601 · 48% · 1.09 |
| Excess hits per candidate row, nested − today (z) | +0.0000 (+0.00) | -0.0056 (-0.48) | +0.0230 (+2.22) | +0.0419 (+4.10) | -0.0052 (-0.48) | +0.0007 (+0.06) | +0.0091 (+2.23) |
| cut scored (picked on earlier seasons) | 0.15 | -0.1 | -0.025 | 0.0 | -0.025 | 0.0 | |

Rows whose flag changes: 1828, z +2.29. By cut (flagged · hit rate · lift, 2021–26): -0.1: 3855 · 47% · 1.05; -0.05: 3282 · 47% · 1.07; -0.025: 2914 · 48% · 1.08; 0.0: 2601 · 48% · 1.09; 0.0125: 2400 · 48% · 1.09; 0.025: 2209 · 48% · 1.09; 0.0375: 2012 · 48% · 1.09; 0.05: 1851 · 48% · 1.09; 0.075: 1477 · 48% · 1.09; 0.1: 1239 · 48% · 1.09; 0.125: 968 · 48% · 1.09; 0.15: 790 · 47% · 1.06; 0.175: 617 · 47% · 1.06; 0.2: 491 · 48% · 1.08; 0.25: 300 · 46% · 1.03; 0.3: 187 · 50% · 1.12.

#### spikes.SHARE_STEP (F2, per position)

**SHARE_STEP, RB** — today 0.12, value for 2027 **0.03**; pooled optimum 0.03 (90% interval 0.01 to 0.03), plateau centre 0.02. Verdict: adopt (small win).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021–26 |
|---|---|---|---|---|---|---|---|
| Today's cut: flagged · hit rate · lift | 276 · 55% · 1.09 | 225 · 60% · 1.29 | 244 · 61% · 1.27 | 205 · 56% · 1.13 | 217 · 65% · 1.21 | 172 · 60% · 1.03 | 1339 · 59% · 1.18 |
| 2027 value: flagged · hit rate · lift | 510 · 56% · 1.11 | 458 · 55% · 1.19 | 493 · 57% · 1.20 | 456 · 54% · 1.09 | 449 · 62% · 1.13 | 299 · 63% · 1.07 | 2665 · 57% · 1.14 |
| Excess hits per candidate row, nested − today (z) | +0.0000 (+0.00) | +0.0006 (+0.11) | +0.0119 (+1.92) | +0.0075 (+1.11) | +0.0180 (+2.91) | +0.0313 (+3.35) | +0.0116 (+4.46) |
| cut scored (picked on earlier seasons) | 0.12 | 0.03 | 0.03 | 0.03 | 0.03 | 0.03 | |

Rows whose flag changes: 1092, z +4.09. By cut (flagged · hit rate · lift, 2021–26): -0.04: 4124 · 54% · 1.06; -0.02: 3718 · 54% · 1.08; -0.01: 3501 · 55% · 1.08; 0.0: 3294 · 55% · 1.09; 0.01: 3059 · 56% · 1.11; 0.02: 2863 · 56% · 1.12; 0.03: 2665 · 57% · 1.14; 0.04: 2463 · 57% · 1.14; 0.06: 2158 · 57% · 1.14; 0.08: 1856 · 58% · 1.15; 0.1: 1581 · 59% · 1.17; 0.12: 1339 · 59% · 1.18; 0.15: 1088 · 60% · 1.19; 0.18: 852 · 61% · 1.21; 0.22: 623 · 62% · 1.24; 0.26: 439 · 62% · 1.24.

**SHARE_STEP, WR** — today 0.07, value for 2027 **0.025**; pooled optimum 0.06 (90% interval 0.01 to 0.06), plateau centre 0.025. Verdict: adopt with guard (sound), season guard {'season': 2023, 'z': -2.38}.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021–26 |
|---|---|---|---|---|---|---|---|
| Today's cut: flagged · hit rate · lift | 267 · 57% · 1.26 | 266 · 53% · 1.20 | 223 · 55% · 1.32 | 286 · 60% · 1.22 | 254 · 52% · 1.17 | 155 · 59% · 1.15 | 1451 · 56% · 1.23 |
| 2027 value: flagged · hit rate · lift | 658 · 53% · 1.16 | 650 · 46% · 1.04 | 611 · 46% · 1.11 | 661 · 57% · 1.16 | 611 · 48% · 1.09 | 402 · 57% · 1.11 | 3593 · 51% · 1.12 |
| Excess hits per candidate row, nested − today (z) | +0.0000 (+0.00) | -0.0016 (-0.59) | -0.0063 (-2.38) | +0.0046 (+2.35) | +0.0008 (+0.45) | +0.0102 (+4.30) | +0.0013 (+1.49) |
| cut scored (picked on earlier seasons) | 0.07 | 0.1 | 0.1 | 0.06 | 0.06 | 0.06 | |

Rows whose flag changes: 407, z +0.70. By cut (flagged · hit rate · lift, 2021–26): -0.03: 7595 · 47% · 1.03; -0.02: 6920 · 47% · 1.03; -0.01: 6181 · 48% · 1.05; -0.005: 5743 · 48% · 1.06; 0.0: 5329 · 49% · 1.08; 0.005: 4893 · 49% · 1.08; 0.01: 4604 · 50% · 1.09; 0.015: 4268 · 50% · 1.10; 0.02: 3934 · 50% · 1.10; 0.025: 3593 · 51% · 1.12; 0.03: 3261 · 52% · 1.13; 0.04: 2697 · 52% · 1.15; 0.05: 2213 · 53% · 1.17; 0.06: 1796 · 56% · 1.22; 0.07: 1451 · 56% · 1.23; 0.08: 1130 · 57% · 1.25; 0.1: 703 · 57% · 1.25; 0.12: 412 · 56% · 1.23; 0.15: 180 · 60% · 1.31.

**SHARE_STEP, TE** — today 0.07, value for 2027 **0.025**; pooled optimum 0.025 (90% interval 0.015 to 0.05), plateau centre 0.025. Verdict: adopt with guard (sound), season guard {'season': 2023, 'z': -2.28}.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021–26 |
|---|---|---|---|---|---|---|---|
| Today's cut: flagged · hit rate · lift | 84 · 45% · 0.98 | 86 · 54% · 1.30 | 79 · 63% · 1.40 | 78 · 60% · 1.25 | 89 · 55% · 1.23 | 58 · 38% · 0.92 | 474 · 53% · 1.19 |
| 2027 value: flagged · hit rate · lift | 295 · 48% · 1.03 | 253 · 47% · 1.14 | 279 · 53% · 1.17 | 268 · 55% · 1.14 | 295 · 51% · 1.14 | 169 · 41% · 1.00 | 1559 · 50% · 1.11 |
| Excess hits per candidate row, nested − today (z) | +0.0000 (+0.00) | -0.0076 (-1.51) | -0.0095 (-2.28) | +0.0209 (+2.41) | +0.0005 (+0.06) | -0.0092 (-0.85) | -0.0008 (-0.28) |
| cut scored (picked on earlier seasons) | 0.07 | 0.04 | 0.1 | 0.015 | 0.015 | 0.02 | |

Rows whose flag changes: 798, z -0.11. By cut (flagged · hit rate · lift, 2021–26): -0.03: 3741 · 45% · 1.01; -0.02: 3382 · 46% · 1.02; -0.01: 2984 · 46% · 1.03; -0.005: 2772 · 46% · 1.04; 0.0: 2563 · 46% · 1.03; 0.005: 2333 · 47% · 1.05; 0.01: 2136 · 48% · 1.06; 0.015: 1951 · 48% · 1.08; 0.02: 1757 · 49% · 1.10; 0.025: 1559 · 50% · 1.11; 0.03: 1386 · 50% · 1.12; 0.04: 1064 · 51% · 1.14; 0.05: 811 · 52% · 1.17; 0.06: 616 · 53% · 1.18; 0.07: 474 · 53% · 1.19; 0.08: 367 · 53% · 1.19; 0.1: 208 · 61% · 1.35; 0.12: 117 · 60% · 1.34; 0.15: 34 · 68% · 1.51.

#### returns.LEAD (F1 on the fill-in's later-weeks number, per position)

**LEAD, RB** — today 0.3, value for 2027 **0.1**; pooled optimum 0.0 (90% interval 0 to 0.3), plateau centre 0.05. Verdict: adopt with guard (sound), season guard {'season': 2021, 'z': -2.12}.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.589 → 0.5844 | 0.5884 → 0.6027 | 0.6074 → 0.5982 | 0.5637 → 0.5551 | 0.6122 → 0.6194 | 0.6029 → 0.6086 | 0.5915 → 0.5902 (z -0.32, 7463 pairs) |
| miss size change, + better (z) | -1.66% (-2.12) | -0.08% (-0.12) | +3.84% (+1.20) | +4.58% (+0.83) | +4.73% (+0.96) | -4.93% (-1.36) | +0.98% (+0.68) |
| rows | 119 | 90 | 88 | 77 | 75 | 45 | 494 |
| value scored (picked on earlier seasons) | 0.25 | 0.35 | 0.05 | 0.05 | 0.1 | 0.1 | |

Targeted rows (the number moves 0.05+): 121 rows, +5.31% (z +0.89). Curve, each value against today's, pooled: 0.0: +1.86%, 0.05: +1.86%, 0.1: +1.88%, 0.125: +1.51%, 0.15: +0.77%, 0.175: +0.31%, 0.2: +0.59%, 0.25: +0.68%, 0.3: +0.00%, 0.35: -0.90%, 0.4: -6.47%, 0.45: -8.89%, 0.5: -11.27%.

**LEAD, WR** — today 0.15, value for 2027 **0.1**; pooled optimum 0.1 (90% interval 0.08 to 0.11), plateau centre 0.095. Verdict: adopt (2-SE).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.5662 → 0.5825 | 0.573 → 0.573 | 0.6019 → 0.6 | 0.5581 → 0.5653 | 0.567 → 0.575 | 0.5503 → 0.5582 | 0.5736 → 0.5795 (z +1.87, 81134 pairs) |
| miss size change, + better (z) | +3.28% (+1.90) | +1.75% (+0.99) | +0.29% (+0.51) | +2.14% (+1.02) | +0.76% (+1.22) | +0.77% (+1.28) | +1.54% (+2.66) |
| rows | 321 | 298 | 339 | 281 | 344 | 146 | 1729 |
| value scored (picked on earlier seasons) | 0.09 | 0.09 | 0.09 | 0.09 | 0.1 | 0.1 | |

Targeted rows (the number moves 0.05+): 360 rows, +7.77% (z +2.66). Curve, each value against today's, pooled: 0.08: +1.47%, 0.09: +1.49%, 0.1: +1.59%, 0.11: +1.34%, 0.12: +1.09%, 0.15: +0.00%, 0.18: -2.29%, 0.2: -3.45%, 0.22: -4.62%, 0.25: -6.48%.

**LEAD, TE** — today 0.12, value for 2027 **0.04**; pooled optimum 0.04 (90% interval 0.02 to 0.08), plateau centre 0.045. Verdict: adopt (2-SE).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.6085 → 0.606 | 0.5741 → 0.5684 | 0.6607 → 0.6679 | 0.6182 → 0.6122 | 0.588 → 0.5944 | 0.5208 → 0.5069 | 0.6034 → 0.6029 (z -0.19, 7467 pairs) |
| miss size change, + better (z) | +0.80% (+0.31) | +6.21% (+1.61) | +7.61% (+1.47) | +4.16% (+0.90) | +1.62% (+0.90) | +0.04% (+0.10) | +3.31% (+2.41) |
| rows | 95 | 94 | 71 | 76 | 99 | 27 | 462 |
| value scored (picked on earlier seasons) | 0.08 | 0.1 | 0.02 | 0.06 | 0.06 | 0.06 | |

Targeted rows (the number moves 0.05+): 47 rows, +27.33% (z +2.56). Curve, each value against today's, pooled: 0.0: +5.97%, 0.02: +6.16%, 0.04: +6.72%, 0.05: +4.50%, 0.06: +4.52%, 0.07: +4.35%, 0.08: +4.10%, 0.1: +2.36%, 0.12: +0.00%, 0.14: -0.56%, 0.16: -1.06%, 0.18: -2.52%, 0.2: -2.70%.

#### returns.INFLATED (F1 on the fill-in's later-weeks number, per position)

**INFLATED, RB** — today 0.1, value for 2027 **0.0125**; pooled optimum 0.0125 (90% interval -0.1 to 0.025), plateau centre -0.0125. Verdict: adopt (2-SE).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.589 → 0.633 | 0.5884 → 0.5968 | 0.6074 → 0.6181 | 0.5637 → 0.5947 | 0.6122 → 0.6134 | 0.6029 → 0.6171 | 0.5915 → 0.6157 (z +2.69, 7463 pairs) |
| miss size change, + better (z) | +5.59% (+1.99) | +2.11% (+1.80) | +0.89% (+1.03) | +3.30% (+1.42) | +1.33% (+1.14) | -0.15% (-0.20) | +2.18% (+3.15) |
| rows | 119 | 90 | 88 | 77 | 75 | 45 | 494 |
| value scored (picked on earlier seasons) | 0.0125 | 0.0125 | 0.0125 | 0.0125 | 0.0125 | 0.0125 | |

Targeted rows (the number moves 0.05+): 149 rows, +9.64% (z +3.20). Curve, each value against today's, pooled: -0.1: +2.12%, -0.05: +2.13%, -0.025: +2.13%, -0.0125: +2.13%, 0.0: +2.14%, 0.0125: +2.18%, 0.025: +2.10%, 0.05: +1.63%, 0.075: +0.72%, 0.1: +0.00%, 0.125: -0.85%, 0.15: -1.88%, 0.2: -4.65%.

**INFLATED, WR** — today 0.05, value for 2027 **0.00625**; pooled optimum 0.0125 (90% interval 0.00625 to 0.0125), plateau centre 0.009375. Verdict: adopt (2-SE).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.5662 → 0.5751 | 0.573 → 0.5795 | 0.6019 → 0.6131 | 0.5581 → 0.574 | 0.567 → 0.5661 | 0.5503 → 0.5851 | 0.5736 → 0.5827 (z +2.99, 81134 pairs) |
| miss size change, + better (z) | +0.57% (+0.78) | +1.39% (+1.48) | +2.06% (+2.76) | +1.14% (+1.86) | +1.42% (+1.46) | +4.28% (+2.73) | +1.77% (+4.51) |
| rows | 321 | 298 | 339 | 281 | 344 | 146 | 1729 |
| value scored (picked on earlier seasons) | 0.00625 | 0.025 | 0.00625 | 0.0125 | 0.0125 | 0.0125 | |

Targeted rows (the number moves 0.05+): 286 rows, +10.44% (z +4.45). Curve, each value against today's, pooled: -0.0125: +1.70%, 0.0: +1.70%, 0.00625: +1.89%, 0.0125: +1.88%, 0.01875: +1.66%, 0.025: +1.59%, 0.0375: +0.27%, 0.05: +0.00%, 0.0625: -0.72%, 0.075: -1.32%, 0.1: -2.57%.

**INFLATED, TE** — today 0.05, value for 2027 **0.0125**; pooled optimum 0.0 (90% interval -0.05 to 0.0125), plateau centre -0.025. Verdict: adopt (2-SE).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.6085 → 0.6204 | 0.5741 → 0.5822 | 0.6607 → 0.6598 | 0.6182 → 0.6481 | 0.588 → 0.6002 | 0.5208 → 0.5208 | 0.6034 → 0.6152 (z +3.05, 7467 pairs) |
| miss size change, + better (z) | +2.05% (+1.52) | +0.44% (+0.57) | +3.08% (+0.80) | +5.22% (+2.15) | +2.68% (+1.11) | +2.20% (+0.71) | +2.59% (+2.48) |
| rows | 95 | 94 | 71 | 76 | 99 | 27 | 462 |
| value scored (picked on earlier seasons) | 0.0 | -0.05 | 0.00625 | 0.0 | 0.0 | 0.0 | |

Targeted rows (the number moves 0.05+): 74 rows, +17.29% (z +2.74). Curve, each value against today's, pooled: -0.05: +2.55%, -0.025: +2.61%, -0.0125: +2.64%, -0.00625: +2.64%, 0.0: +2.65%, 0.00625: +2.50%, 0.0125: +2.68%, 0.025: +2.19%, 0.0375: +0.60%, 0.05: +0.00%, 0.0625: -0.46%, 0.075: -1.57%, 0.1: -2.45%.

#### returns.WINDOW (one value, all three positions)

**WINDOW** — today 4, value for 2027 **5**; pooled optimum 5 (90% interval 2 to 8), plateau centre 4. Verdict: adopt (sound).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.5726 → 0.5717 | 0.5737 → 0.5662 | 0.6052 → 0.5995 | 0.5628 → 0.5662 | 0.5697 → 0.5663 | 0.5533 → 0.5533 | 0.5769 → 0.574 (z -1.84, 95999 pairs) |
| miss size change, + better (z) | +1.31% (+1.15) | -0.71% (-0.40) | -1.08% (-1.09) | +0.36% (+0.88) | +0.43% (+0.75) | -1.15% (-0.77) | -0.12% (-0.26) |
| rows | 535 | 482 | 498 | 434 | 518 | 218 | 2685 |
| value scored (picked on earlier seasons) | 2 | 2 | 2 | 5 | 5 | 5 | |

Targeted rows (the number moves 0.05+): 476 rows, +0.03% (z +0.01). Curve, each value against today's, pooled: 1: -13.02%, 2: -0.47%, 3: -0.33%, 4: +0.00%, 5: +0.01%, 6: -0.20%, 8: -0.26%.

#### key_role.joint_A, returns block (LEAD and INFLATED together at each season's nested picks)

| cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled | targeted | pick-right close pairs | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| ALL | +3.88% (+2.73) | +3.83% (+2.25) | +4.31% (+3.63) | +5.11% (+2.74) | +3.20% (+2.68) | +3.69% (+2.45) | +4.01% (+6.54) | 869 rows, z +6.58 | 0.5769 → 0.5927 (z +3.29) | adopt (2-SE) |
| RB | +3.28% (+1.34) | +1.93% (+1.40) | +4.90% (+1.47) | +7.44% (+1.25) | +9.32% (+1.83) | -4.98% (-1.41) | +3.47% (+2.22) | 160 rows, z +2.72 | 0.5902 → 0.6135 (z +4.75) | adopt (2-SE) |
| TE | +3.23% (+1.25) | +6.78% (+1.67) | +17.60% (+2.23) | +10.27% (+1.89) | +4.65% (+1.08) | +6.51% (+1.38) | +8.08% (+3.90) | 133 rows, z +3.89 | 0.6018 → 0.6224 (z +2.72) | adopt (2-SE) |
| WR | +4.18% (+2.17) | +3.80% (+1.60) | +2.18% (+2.22) | +3.65% (+1.78) | +1.85% (+1.53) | +5.94% (+3.66) | +3.59% (+4.99) | 576 rows, z +4.61 | 0.5734 → 0.588 (z +2.67) | adopt (2-SE) |

#### own_model.KAL_RATIOS, the ratio behind om_b_kal

Control check: today's value walked through the variant path differs from the control walk by at most 0 points (exactly 0).

**KALR, RB** — today 0.02, value for 2027 **0.04**; pooled optimum 0.04 (90% interval 0.01 to 0.08), plateau centre 0.0275. Verdict: adopt (sound).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.5318 → 0.5318 | 0.5647 → 0.5647 | 0.524 → 0.5256 | 0.5319 → 0.5323 | 0.556 → 0.5564 | 0.5443 → 0.5436 | 0.5418 → 0.5422 (z +0.33, 13053 pairs) |
| Base miss size change, + better (z) | +0.00% (+0.00) | +0.02% (+0.25) | -0.02% (-0.77) | +0.03% (+1.45) | -0.03% (-0.33) | -0.04% (-0.87) | -0.01% (-0.35) |
| rows | 1225 | 1295 | 1206 | 1177 | 1219 | 766 | 6888 |
| value scored (picked on earlier seasons) | 0.02 | 0.04 | 0.04 | 0.03 | 0.05 | 0.04 | |

Targeted rows (the number moves 0.05+): 1984 rows, -0.03% (z -0.43). Curve, each value against today's, pooled: 0.005: -0.03%, 0.01: -0.02%, 0.015: -0.01%, 0.02: +0.00%, 0.025: +0.01%, 0.03: +0.01%, 0.04: +0.01%, 0.05: +0.01%, 0.08: -0.00%, 0.15: -0.03%.

#### own_model.KAL_SEASON

Control check: today's value walked through the variant path differs from the control walk by at most 0 points (exactly 0).

**KALS, RB** — today 4.0, value for 2027 **8.0**; pooled optimum 8.0 (90% interval 0 to 16), plateau centre 5. Verdict: not adopted (no path).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.5318 → 0.5318 | 0.5647 → 0.5618 | 0.524 → 0.5244 | 0.5319 → 0.5304 | 0.556 → 0.556 | 0.5443 → 0.5443 | 0.5418 → 0.541 (z -0.64, 13053 pairs) |
| Base miss size change, + better (z) | +0.00% (+0.00) | -0.05% (-0.49) | +0.04% (+0.54) | -0.15% (-2.73) | +0.00% (+0.00) | +0.00% (+0.00) | -0.03% (-1.20) |
| rows | 1225 | 1295 | 1206 | 1177 | 1219 | 766 | 6888 |
| value scored (picked on earlier seasons) | 4.0 | 0.0 | 0.0 | 0.0 | 4.0 | 4.0 | |

Targeted rows (the number moves 0.05+): 2030 rows, -0.08% (z -1.02). Curve, each value against today's, pooled: 0.0: -0.04%, 1.0: -0.02%, 2.0: -0.02%, 4.0: +0.00%, 6.0: -0.00%, 8.0: +0.01%, 12.0: +0.00%, 16.0: +0.01%.

**KALS, WR** — today 4.0, value for 2027 **2.0**; pooled optimum 2.0 (90% interval 0 to 16), plateau centre 5. Verdict: adopt (sound).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.5437 → 0.5437 | 0.5527 → 0.5529 | 0.5322 → 0.5301 | 0.5372 → 0.537 | 0.534 → 0.535 | 0.5562 → 0.5562 | 0.542 → 0.5418 (z -0.35, 33051 pairs) |
| Base miss size change, + better (z) | +0.00% (+0.00) | +0.04% (+0.97) | -0.02% (-1.40) | -0.01% (-0.64) | -0.02% (-0.78) | -0.01% (-1.21) | -0.00% (-0.37) |
| rows | 2065 | 1952 | 2027 | 1945 | 1978 | 1337 | 11304 |
| value scored (picked on earlier seasons) | 4.0 | 0.0 | 2.0 | 0.0 | 0.0 | 2.0 | |

Targeted rows (the number moves 0.05+): 776 rows, -0.03% (z -0.24). Curve, each value against today's, pooled: 0.0: -0.00%, 1.0: +0.00%, 2.0: +0.00%, 4.0: +0.00%, 6.0: -0.00%, 8.0: -0.00%, 12.0: -0.00%, 16.0: -0.00%.

#### own_model.TREND.pass_rate

Control check: today's value walked through the variant path differs from the control walk by at most 0 points (exactly 0).

**TPASS, WR** — today 0.05, value for 2027 **0.03**; pooled optimum 0.03 (90% interval 0.02 to 0.06), plateau centre 0.04. Verdict: adopt with guard (sound), season guard {'season': 2026, 'z': -3.38}.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.5437 → 0.5437 | 0.5527 → 0.5498 | 0.5322 → 0.5313 | 0.5372 → 0.5386 | 0.534 → 0.5333 | 0.5562 → 0.5534 | 0.542 → 0.5411 (z -1.67, 33051 pairs) |
| Base miss size change, + better (z) | +0.00% (+0.00) | +0.04% (+0.67) | +0.00% (+0.04) | +0.01% (+0.62) | -0.01% (-0.16) | -0.08% (-3.38) | -0.01% (-0.37) |
| rows | 2065 | 1952 | 2027 | 1945 | 1978 | 1337 | 11304 |
| value scored (picked on earlier seasons) | 0.05 | 0.03 | 0.03 | 0.03 | 0.03 | 0.03 | |

Targeted rows (the number moves 0.05+): 2429 rows, -0.03% (z -0.58). Curve, each value against today's, pooled: 0.02: -0.00%, 0.03: +0.01%, 0.04: -0.01%, 0.05: +0.00%, 0.06: -0.01%, 0.08: -0.03%, 0.1: -0.03%.

#### own_model.TREND.form

Control check: today's value walked through the variant path differs from the control walk by at most 0 points (exactly 0).

**TFORM, WR** — today 0.3, value for 2027 **0.2**; pooled optimum 0.2 (90% interval 0.1 to 0.7), plateau centre 0.25. Verdict: adopt (sound).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Pick-right, close pairs: today → nested | 0.5437 → 0.5437 | 0.5527 → 0.5552 | 0.5322 → 0.5313 | 0.5372 → 0.5365 | 0.534 → 0.5348 | 0.5562 → 0.5562 | 0.542 → 0.5423 (z +0.44, 33051 pairs) |
| Base miss size change, + better (z) | +0.00% (+0.00) | +0.07% (+1.51) | -0.00% (-0.03) | -0.01% (-0.55) | -0.01% (-0.35) | +0.05% (+2.21) | +0.02% (+1.60) |
| rows | 2065 | 1952 | 2027 | 1945 | 1978 | 1337 | 11304 |
| value scored (picked on earlier seasons) | 0.3 | 0.2 | 0.2 | 0.2 | 0.2 | 0.2 | |

Targeted rows (the number moves 0.05+): 1150 rows, +0.10% (z +1.39). Curve, each value against today's, pooled: 0.1: +0.02%, 0.15: +0.02%, 0.175: +0.02%, 0.2: +0.02%, 0.25: +0.01%, 0.3: +0.00%, 0.4: -0.01%, 0.5: -0.01%, 0.7: -0.01%.

#### own_model.TREND.usage (F4 proxy: Base plus the trigger as two added inputs)

**TU, RB** — today 0.15, value for 2027 **0.08**; pooled optimum 0.08 (90% interval 0.05 to 0.22), plateau centre 0.15. Verdict: adopt (sound).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Base miss size change, + better (z) | +0.00% (+0.00) | +0.02% (+0.36) | -0.02% (-0.46) | -0.07% (-0.98) | +0.02% (+0.46) | -0.03% (-0.37) | -0.01% (-0.56) |
| rows | 1225 | 1295 | 1206 | 1177 | 1219 | 766 | 6888 |
| value scored (picked on earlier seasons) | 0.15 | 0.18 | 0.18 | 0.08 | 0.08 | 0.08 | |

Targeted rows (the number moves 0.05+): 400 rows, +0.14% (z +0.94). Curve, each value against today's, pooled: 0.05: +0.03%, 0.08: +0.03%, 0.1: +0.00%, 0.12: +0.00%, 0.15: +0.00%, 0.18: +0.03%, 0.22: +0.01%.

**TU, WR** — today 0.07, value for 2027 **0.14**; pooled optimum 0.14 (90% interval 0.05 to 0.14), plateau centre 0.14. Verdict: adopt (sound).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Base miss size change, + better (z) | +0.00% (+0.00) | -0.09% (-1.71) | +0.00% (+0.08) | +0.12% (+1.70) | +0.03% (+0.60) | +0.01% (+0.15) | +0.01% (+0.59) |
| rows | 2065 | 1952 | 2027 | 1945 | 1978 | 1337 | 11304 |
| value scored (picked on earlier seasons) | 0.07 | 0.05 | 0.14 | 0.14 | 0.14 | 0.14 | |

Targeted rows (the number moves 0.05+): 640 rows, +0.04% (z +0.26). Curve, each value against today's, pooled: 0.03: -0.00%, 0.04: -0.00%, 0.05: +0.00%, 0.07: +0.00%, 0.09: +0.00%, 0.11: +0.02%, 0.14: +0.04%.

**TU, TE** — today 0.07, value for 2027 **0.07**; pooled optimum 0.07 (90% interval 0.05 to 0.14), plateau centre 0.07. Verdict: not adopted (no path).

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|
| Base miss size change, + better (z) | +0.00% (+0.00) | -0.15% (-0.76) | -0.63% (-0.86) | +0.00% (+0.00) | +0.00% (+0.00) | +0.00% (+0.00) | -0.13% (-1.02) |
| rows | 915 | 942 | 867 | 860 | 910 | 612 | 5106 |
| value scored (picked on earlier seasons) | 0.07 | 0.11 | 0.14 | 0.07 | 0.07 | 0.07 | |

Targeted rows (the number moves 0.05+): 89 rows, +0.50% (z +0.30). Curve, each value against today's, pooled: 0.03: -0.04%, 0.04: -0.06%, 0.05: -0.02%, 0.07: +0.00%, 0.09: -0.03%, 0.11: -0.02%, 0.14: -0.01%.

#### own_model.OBS_VAR

MOOT: no Base number moves at any grid value (largest move 3.3e-12 points; fields differ by rounding only). om_* fields moved at each scale (any position): {"0.25": {"RB": 0, "TE": 0, "WR": 0}, "0.5": {"RB": 0, "TE": 0, "WR": 0}, "0.75": {"RB": 1, "TE": 1, "WR": 1}, "1.0": {"RB": 0, "TE": 0, "WR": 0}, "1.5": {"RB": 1, "TE": 1, "WR": 1}, "2.0": {"RB": 0, "TE": 0, "WR": 0}, "4.0": {"RB": 0, "TE": 0, "WR": 0}}.

