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
| B · `model.SHARE_WEIGHTS` length (`SHARE_WINDOW`) | 4 games | stands (the pick is 4) | chasing each season's best length: −0.05% (z −2.2) | +0.03 pts (z 0.3) | MEASURED-STANDS |
| B · `model.SHARE_WEIGHTS` shape | 4-3-2-1 | geometric r = 1.2 (1, 1.2, 1.44, 1.73: older games weigh a little more) | +0.01% (z 0.4): flat | −0.03 pts (z −0.5) | **DERIVED**, off (sound bar, no measured gain; the optimum sits at the grid's upper edge 1.3) |
| B · `model.HEALTHY_FLOOR` | 0.20 | stands (the pick is 0.20) | chasing each season's best: −0.13% (z −3.6) | −0.16 pts (z −2.0) | MEASURED-STANDS |
| B · `model.HEALTHY_REL` | 0.60 | 0.70 picked, fails | −0.02% (z −0.8) | −0.15 pts (z −1.8, under the −1 bar) | MEASURED-STANDS |
| B · `model.PREV_SEASON_FACTOR` | 0.5 | 0.0 picked, fails | +0.00% (z 0.3) | −0.09 pts (z −2.1, under the −1 bar) | MEASURED-STANDS |
| B · `model.TEAM_WINDOW` | 5 games | 1 game | +0.01% (z 1.1) | 0.00 pts (z 0.1) | **DERIVED**, off (sound bar, no measured gain) |
| B · `matrix.ALLOWED_WINDOW` | 5 games | stands (the pick is 5) | chasing each season's best: −0.01% (z −1.8) | −0.05 pts (z −1.3) | MEASURED-STANDS |
| B · `matrix.ALLOWED_K` | 3 games | 50 picked, fails (rows it moves: z −1.4) | −0.01% (z −1.2) | +0.02 pts (z 0.7) | MEASURED-STANDS |
| B · rule 1's matchup cap (`model.py`, a literal until now) | ±10% | 0 (no matchup nudge) | −0.00% (z −0.7): flat | +0.01 pts (z 0.4) | **DERIVED**, off (sound bar, no measured gain) |
| B · `key_role.joint_B` | | shape 1.2, team window 1, cap 0 together | +0.01% (z 0.45); rows moved 9,968, z 0.6; no season below z −1.3 | 54.34% → 54.31% (z −0.3); TE alone 55.9% → 55.5% (z −1.2) | passes: the set stays |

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

## Group B: share window, healthy-game cuts, team and opponent windows, matchup cap

**In one line: nothing in this group has a measurable effect on the number.** Every curve is flat (the largest pooled change at any grid value is 0.06% of the miss, most are 0.01%). Three values pass the registered bar because the sound bar only asks "not harmful": the weights' shape, the team window and the matchup cap. They are in `scripts/derived_keyrole.py`, off. Six stand.

### What was done, and where it departs from the brief
- **Seasons.** Verdicts use 2021–26 only, seasons equal, 2026 one among them (owner, 26 Dec 2026: "QB, K, DEF only (Recommended)", which narrows the wide window to those positions and overrides the project brief's "plus pooled-only 2013–2020" at RB, WR and TE). **The registered 2013–20 diagnostic (`pooled_with_2013_20`) was not run** for any group B constant: each grid value would need `matrix.week_rows` re-run on the wide universe (nine seasons, one process each, 81 values) and the Base walk refitted on the wide rows. It is recorded as NOT RUN with that reason; no verdict reads it.
- **Seeds.** 0 refit arms: every arm is the Base model's ridge/median refit, which is deterministic; no trees or boosted models, so no 3-seed run applies.
- **Family.** All nine are F1 (a served-number input), scored on the Base number: `own_model` refitted each week on earlier weeks, rolling origin, 23,298 graded RB/WR/TE rows 2021–26 (RB 6,888, WR 11,304, TE 5,106) that every grid value could score. The constants are one number for all three positions, so the verdict is on the three together; position, week-band and top-24/36/12 cells are reported and no cell earned its own value (none past 2 SE of the difference).
- **How a value was applied.** `matrix.week_rows` was run for every week 2020–26 as it stands (the reference) and again with the constant set in memory (`scripts/dev/keyrole/b_rows.py`; `model.py` and `matrix.py` were not edited for the measurement). A variant row is the stored training row plus (variant − reference) on every field that moved, the `om_*` fields included (the healthy-game cuts move them); Base is then refitted and walked (`b_score.py`, Stage 11's machinery). The reference was re-run after the variants each week and had to match (no state leaks). 99.9% of moved rows joined to a stored row.
- **Control.** Today's value was run through the same path for all nine constants and reproduced the control walk exactly (difference 0.0); the joint's 2021 setting (all three at today's value) also matched to 0.0.
- **Grid extensions** (logged in `grid_B.json` before the recorded score; the first read is not in the registry): shape extended past 1.0 to 1.3 with half-steps; team window to 1; `ALLOWED_K` to 30, 50, 100 and 1000; half-step refines for `HEALTHY_REL`, the cap and `PREV_SEASON_FACTOR`. Picks at 0 (cap, `PREV_SEASON_FACTOR`) and 1 (team window) are natural bounds, stated in the grid file before scoring, not edges to extend. **The shape's pooled optimum is still at the grid's upper edge (1.3)**; the nested pick (1.2) is inside the grid, and the curve is level from 0.8 to 1.3 (+0.01%), so a further extension would not change the reading, but it was not run.
- **The Blend number was not scored.** No Blend store is rebuilt in this project. Every value here moves Blend inputs (`vol`, `exp_targets`, `opp_allowed` and the fields built on them), so each passer **needs a Blend rebuild** and a `FIELDS_VERSION` bump (21 → 22, with a repack) before a switch-on.
- **Commit trailer.** As in group A: the session's attribution line (Claude Fable 5.2), not the brief's.

### Where each constant came from
| Constant | Source found |
|---|---|
| `SHARE_WINDOW` 4, `SHARE_WEIGHTS` 4-3-2-1 | Rule 1 as first written ("his last four healthy games, weighted to recent", `reports/rules_detail.md`, Rules › Volume before matchup). Hand-set. `reports/research_share_games.md` §6 held them ("a 6-game window better on the share in games 1-3 ... should be re-read, as its own job"): this is that re-read. |
| `HEALTHY_FLOOR` 0.20, `HEALTHY_REL` 0.60 | Hand-set with the first role model (`model.player_games`); no report derives them (`reports/constants_status.md` row 13: NOT-DONE). |
| `PREV_SEASON_FACTOR` 0.5 | Hand-set ("at half weight", `model.role`'s docstring); held in `research_share_games.md` §6. |
| `TEAM_WINDOW` 5, `ALLOWED_WINDOW` 5 | Rule 1: "the opponent's last five games, never season-long numbers" (owner's rule, not fitted). |
| `ALLOWED_K` 3 | Hand-set shrinkage in `matrix.allowed_ratio`; no report. |
| Matchup cap ±10% | Rule 1: "Matchup only nudges ... capped ±10%". In code it was the literal `max(0.9, min(1.1, ...))` in `model.Matchups.factor` (no named constant; `grep -n '0\.9, min(1\.1' scripts/*.py` found that line only). `reports/research_matchup.md` does not exist; CLAUDE.md records that matchups are priced by the lines. |

### Outcomes
- **MEASURED-STANDS (6).** Window length 4, `HEALTHY_FLOOR` 0.20 and `ALLOWED_WINDOW` 5: the nested pick for 2027 is today's value; chasing each season's best value on the seasons before it loses (−0.05%, −0.13%, −0.01%), which is what a flat curve with season-to-season noise looks like. `HEALTHY_REL` (0.70 picked) and `PREV_SEASON_FACTOR` (0.0 picked) pass on miss size but lose close-pair pick-right past the −1 bar (z −1.8 and −2.1). `ALLOWED_K` (50 picked) fails on the rows it moves (z −1.4).
- **DERIVED, off (3), together (`key_role.joint_B` passes).** Shape r = 1.2, team window 1, cap 0. Each passes the sound bar only: pooled gains +0.01%, +0.01% and −0.00%, none past 2 SE; together +0.01% (z 0.45), pick-right 54.34% → 54.31% (z −0.3), no season below z −1.3. At TE alone the joint's pick-right falls 55.9% → 55.5% (z −1.2), inside the all-rows bar that the registration set.
- **No cell gets its own value.** RB's best length is 7 and WR's 3, RB's best floor 0.35 and WR's 0, but none is past 2 SE of the difference (largest z 1.55, and that z is biased upward because the cell's optimum is chosen on the same rows).

### What the owner should know before a switch-on
1. **These three values are "not harmful", not "better".** The data cannot tell a one-game team window from a five-game one, older-heavy weights from recent-heavy ones, or a ±10% matchup nudge from none: the Base model's own fit absorbs the difference. The derived values read oddly (older games weighing more; one game of team context) because the curve is flat, not because the game works that way. My recommendation is to leave group B off unless the owner wants the constants to be "the data's pick" on principle.
2. **The cap at 0 agrees with what is already on record:** matchups are priced by the lines and opponent inputs add nothing on top. Of the three it is the one with a reason behind it.
3. **A switch-on changes live board numbers beyond the Base model:** `model.role` and the team projection feed expected targets, later weeks, waivers and trades. It needs `FIELDS_VERSION` 21 → 22, a repack with the switch on, a Base refit and a Blend rebuild on `blend-train`; the served Blend number has not been scored for any of them.
4. **Rule text.** If the cap or the windows go on, rule 1's wording ("opponent's last 5, capped ±10%") and `ALLOWED_WINDOW`'s label change with them (CLAUDE.md is the chief of staff's to edit).
5. **For the joint_all task:** group B's three move the same matrix fields as group C's rule-3 constants (`vol` through the role window), so the all-groups joint should rebuild rows with B and C set together, not add the two paths.

### Tables
Miss size change is against today's value on identical rows (+ = smaller miss). Pick-right is on the control's top 24 RB / 36 WR / 12 TE each week, pairs with both numbers within 3 points. "Own value?" is the cell's best value against the pooled pick inside the cell.

#### `matrix.ALLOWED_K`: today 3.0

Outcome: **MEASURED-STANDS: the picked value fails the bar**. Control difference 0.0; largest move of a number on the grid 10.37 points; Base inputs moved: opp_allowed.

Three readings (all rows): nested pick for 2027 **50.0** (picks by season [3.0, 0.0, 0.0, 50.0, 50.0, 50.0]); pooled optimum 50.0, 90% bootstrap interval [0.0, 100.0]; plateau centre 6.5.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 50.0 | 54.3% → 54.4% | 0.74 | -0.01% | -1.18 | 2,773 | -1.36 | not adopted (None) | 50.0 (0–100) | — |
| RB | 6,888 | 30.0 | 54.2% → 54.3% | 1.14 | -0.03% | -1.31 | 2,267 | -1.29 | not adopted (None) | 30.0 (0–1000) | no (z 0.16) |
| WR | 11,304 | 50.0 | 54.2% → 54.2% | -0.70 | -0.01% | -0.59 | 916 | -0.42 | adopt (sound) | 50.0 (0–1000) | no (z 0.00) |
| TE | 5,106 | 0.0 | 55.9% → 55.9% | 0.00 | +0.00% | 0.10 | 268 | 0.33 | adopt (sound) | 0.0 (0–1000) | no (z 0.18) |
| weeks 1-6 | 7,584 | 20.0 | n/a | n/a | -0.01% | -0.77 | 767 | -0.97 | adopt (sound) | 20.0 (0–1000) | no (z 0.10) |
| weeks 7-12 | 8,986 | 0.0 | n/a | n/a | +0.00% | 0.47 | 735 | 0.19 | adopt (sound) | 0.0 (0–1000) | no (z 0.83) |
| weeks 13-18 | 6,728 | 30.0 | n/a | n/a | -0.00% | -0.15 | 878 | -0.09 | not adopted (None) | 30.0 (0–100) | no (z 0.08) |
| top 24/36/12 | 6,552 | 1000.0 | n/a | n/a | +0.04% | 1.48 | 2,121 | 1.22 | adopt (sound) | 1000.0 (0–1000) | no (z 1.10) |
| the rest | 16,746 | 2.0 | n/a | n/a | -0.01% | -1.36 | 1,113 | -1.31 | not adopted (None) | 2.0 (0–50) | no (z 0.47) |

Season by season (all rows; each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 3.0 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 0.0 | 55.4% → 55.4% | -0.01% | -0.50 |
| 2023 | 0.0 | 53.4% → 53.3% | -0.02% | -0.82 |
| 2024 | 50.0 | 53.8% → 53.9% | -0.02% | -1.72 |
| 2025 | 50.0 | 54.5% → 54.6% | -0.01% | -0.44 |
| 2026 | 50.0 | 55.2% → 55.3% | +0.01% | 0.85 |
| 2021–26 | | 54.3% → 54.4% (z 0.74) | -0.01% | -1.18 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.0 | 1.0 | 100.0 | 1000.0 | 12.0 | 2.0 | 20.0 | 3.0 | 30.0 | 5.0 | 50.0 | 8.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | -0.00% (z -0.39) | -0.00% (z -0.04) | -0.00% (z -0.22) | -0.03% (z -1.33) | +0.00% (z 0.24) | +0.00% (z 0.16) | +0.00% (z 0.38) | +0.00% (z 0.00) | +0.00% (z 0.47) | +0.00% (z 0.03) | +0.00% (z 0.45) | +0.00% (z 0.15) |
| RB | -0.01% (z -0.37) | -0.00% (z -0.07) | -0.01% (z -0.34) | -0.06% (z -1.06) | +0.00% (z 0.15) | +0.00% (z 0.12) | +0.00% (z 0.20) | +0.00% (z 0.00) | +0.00% (z 0.25) | +0.00% (z 0.01) | +0.00% (z 0.15) | +0.00% (z 0.09) |
| WR | -0.00% (z -0.45) | -0.00% (z -0.19) | +0.00% (z 0.12) | -0.01% (z -0.92) | +0.00% (z 0.34) | -0.00% (z -0.06) | +0.00% (z 0.51) | +0.00% (z 0.00) | +0.00% (z 0.57) | +0.00% (z 0.15) | +0.00% (z 0.69) | +0.00% (z 0.24) |
| TE | +0.00% (z 0.23) | +0.00% (z 0.21) | +0.00% (z 0.08) | -0.00% (z -0.08) | +0.00% (z 0.02) | +0.00% (z 0.18) | +0.00% (z 0.05) | +0.00% (z 0.00) | +0.00% (z 0.06) | -0.00% (z -0.11) | +0.00% (z 0.08) | -0.00% (z -0.01) |

#### `matrix.ALLOWED_WINDOW`: today 5

Outcome: **MEASURED-STANDS: the nested pick for 2027 is today's value**. Control difference 0.0; largest move of a number on the grid 1.31 points; Base inputs moved: opp_allowed.

Three readings (all rows): nested pick for 2027 **5** (picks by season [5, 4, 4, 4, 5, 6]); pooled optimum 5, 90% bootstrap interval [3.0, 8.0]; plateau centre 5.0.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 5 | 54.3% → 54.3% | -1.31 | -0.01% | -1.75 | 2,690 | -1.44 | not adopted (None) | 5 (3–8) | — |
| RB | 6,888 | 4 | 54.2% → 54.1% | -0.41 | -0.03% | -1.55 | 2,513 | -1.18 | not adopted (None) | 4 (3–8) | no (z 0.36) |
| WR | 11,304 | 5 | 54.2% → 54.2% | -0.36 | -0.00% | -1.42 | 274 | -0.55 | not adopted (None) | 5 (2–8) | no (z 0.00) |
| TE | 5,106 | 5 | 55.9% → 55.9% | 0.00 | +0.00% | 0.00 | 0 | n/a | adopt (sound) | 5 (4–8) | no (z 0.00) |
| weeks 1-6 | 7,584 | 3 | n/a | n/a | -0.01% | -1.06 | 847 | -1.50 | not adopted (None) | 3 (2–6) | no (z 0.43) |
| weeks 7-12 | 8,986 | 3 | n/a | n/a | -0.02% | -1.12 | 1,496 | -1.13 | not adopted (None) | 3 (2–6) | no (z 0.35) |
| weeks 13-18 | 6,728 | 5 | n/a | n/a | -0.02% | -1.23 | 831 | -1.12 | not adopted (None) | 5 (5–8) | no (z 0.00) |
| top 24/36/12 | 6,552 | 3 | n/a | n/a | -0.00% | -0.07 | 1,671 | 0.08 | adopt (sound) | 3 (2–8) | no (z 1.30) |
| the rest | 16,746 | 5 | n/a | n/a | -0.01% | -1.62 | 2,098 | -1.57 | not adopted (None) | 5 (4–6) | no (z 0.00) |

Season by season (all rows; each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 5 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 4 | 55.4% → 55.4% | -0.01% | -0.20 |
| 2023 | 4 | 53.4% → 53.3% | -0.01% | -0.41 |
| 2024 | 4 | 53.8% → 53.8% | -0.03% | -1.92 |
| 2025 | 5 | 54.5% → 54.5% | +0.00% | 0.00 |
| 2026 | 6 | 55.2% → 55.2% | -0.02% | -1.97 |
| 2021–26 | | 54.3% → 54.3% (z -1.31) | -0.01% | -1.75 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|
| ALL | -0.02% (z -1.49) | -0.01% (z -0.58) | -0.00% (z -0.15) | +0.00% (z 0.00) | -0.00% (z -0.30) | -0.01% (z -1.21) | -0.01% (z -0.76) |
| RB | -0.04% (z -0.84) | -0.00% (z -0.05) | +0.01% (z 0.36) | +0.00% (z 0.00) | +0.00% (z 0.25) | -0.02% (z -0.85) | -0.01% (z -0.25) |
| WR | -0.01% (z -0.92) | -0.00% (z -0.11) | -0.00% (z -0.71) | +0.00% (z 0.00) | -0.00% (z -0.78) | -0.00% (z -0.45) | -0.00% (z -0.55) |
| TE | -0.03% (z -1.74) | -0.03% (z -2.09) | -0.01% (z -1.23) | +0.00% (z 0.00) | -0.01% (z -1.03) | -0.01% (z -1.19) | -0.02% (z -1.31) |

#### rule 1's matchup cap (`model.Matchups.factor`): today 0.1

Outcome: **PASSES its own primary (DERIVED after the joint)**. Control difference 0.0; largest move of a number on the grid 0.96 points; Base inputs moved: recent, vacated, vol, xfp.

Three readings (all rows): nested pick for 2027 **0.0** (picks by season [0.1, 0.0, 0.3, 0.5, 0.3, 0.0]); pooled optimum 0.0, 90% bootstrap interval [0.0, 0.5]; plateau centre 0.1.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 0.0 | 54.3% → 54.4% | 0.44 | -0.00% | -0.66 | 2,754 | -0.26 | adopt (sound) | 0.0 (0–0.5) | — |
| RB | 6,888 | 0.5 | 54.2% → 54.2% | -0.24 | +0.00% | 0.24 | 1,238 | 0.32 | adopt (sound) | 0.5 (0–0.5) | no (z 0.55) |
| WR | 11,304 | 0.0 | 54.2% → 54.2% | 0.66 | +0.01% | 1.45 | 930 | 0.76 | adopt (sound) | 0.0 (0–0.05) | no (z 0.00) |
| TE | 5,106 | 0.025 | 55.9% → 55.9% | -0.12 | -0.01% | -0.72 | 1,021 | -0.81 | adopt (sound) | 0.025 (0–0.5) | no (z 0.21) |
| weeks 1-6 | 7,584 | 0.0 | n/a | n/a | +0.00% | 0.32 | 1,436 | 0.08 | adopt (sound) | 0.0 (0–0.3) | no (z 0.00) |
| weeks 7-12 | 8,986 | 0.025 | n/a | n/a | -0.01% | -0.77 | 1,294 | -0.39 | adopt (sound) | 0.025 (0–0.5) | no (z 0.50) |
| weeks 13-18 | 6,728 | 0.5 | n/a | n/a | -0.00% | -0.45 | 447 | -0.88 | not adopted (None) | 0.5 (0–0.5) | no (z 0.97) |
| top 24/36/12 | 6,552 | 0.5 | n/a | n/a | -0.01% | -0.68 | 1,125 | -0.20 | adopt with guard (sound), guard 2026 (z -2.19) | 0.5 (0–0.5) | no (z 0.63) |
| the rest | 16,746 | 0.0 | n/a | n/a | +0.00% | 0.72 | 1,925 | 1.06 | adopt (sound) | 0.0 (0–0.2) | no (z 0.00) |

Season by season (all rows; each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 0.1 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 0.0 | 55.4% → 55.4% | -0.01% | -0.62 |
| 2023 | 0.3 | 53.4% → 53.3% | +0.00% | 0.12 |
| 2024 | 0.5 | 53.8% → 53.8% | -0.01% | -0.43 |
| 2025 | 0.3 | 54.5% → 54.7% | -0.02% | -1.64 |
| 2026 | 0.0 | 55.2% → 55.4% | +0.01% | 0.95 |
| 2021–26 | | 54.3% → 54.4% (z 0.44) | -0.00% | -0.66 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.0 | 0.0125 | 0.025 | 0.05 | 0.1 | 0.15 | 0.2 | 0.3 | 0.5 |
|---|---|---|---|---|---|---|---|---|---|
| ALL | +0.01% (z 0.93) | +0.01% (z 1.02) | +0.01% (z 1.10) | +0.00% (z 1.10) | +0.00% (z 0.00) | -0.00% (z -0.37) | -0.00% (z -0.27) | -0.00% (z -0.20) | -0.00% (z -0.33) |
| RB | -0.00% (z -0.12) | -0.00% (z -0.16) | -0.00% (z -0.23) | -0.00% (z -0.19) | +0.00% (z 0.00) | +0.00% (z 0.70) | +0.01% (z 0.77) | +0.01% (z 0.86) | +0.01% (z 0.77) |
| WR | +0.01% (z 1.55) | +0.01% (z 1.74) | +0.01% (z 1.89) | +0.01% (z 1.90) | +0.00% (z 0.00) | -0.00% (z -1.44) | -0.01% (z -1.62) | -0.01% (z -1.54) | -0.01% (z -1.53) |
| TE | +0.01% (z 0.24) | +0.01% (z 0.30) | +0.01% (z 0.37) | +0.01% (z 0.41) | +0.00% (z 0.00) | -0.00% (z -0.22) | +0.00% (z 0.03) | +0.00% (z 0.04) | -0.00% (z -0.06) |

#### `model.HEALTHY_FLOOR`: today 0.2

Outcome: **MEASURED-STANDS: the nested pick for 2027 is today's value**. Control difference 0.0; largest move of a number on the grid 23.70 points; Base inputs moved: broken, drops, gl, nw_r_inj, nw_r_inj_shr, om_csh_c, om_lead, om_newqb, om_qbdown, om_qcr, om_qvol, om_rb_esh, om_tsh, om_tsh_c, om_xcar_cq, om_xpts_cq, om_xpts_imp_cq, om_xpts_imp_q, om_xpts_q, om_xtgt_cq, om_xtgt_q, opp_x_imp, qb_good_delta, qb_up, recent, rz, snap4, snap_x_imp, vacated, vol, xfp, yac.

Three readings (all rows): nested pick for 2027 **0.2** (picks by season [0.2, 0.3, 0.0, 0.0, 0.2, 0.0]); pooled optimum 0.2, 90% bootstrap interval [0.0, 0.35]; plateau centre 0.2.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 0.2 | 54.3% → 54.2% | -2.03 | -0.13% | -3.56 | 11,504 | -3.32 | not adopted (None) | 0.2 (0–0.35) | — |
| RB | 6,888 | 0.35 | 54.2% → 54.5% | 1.19 | -0.12% | -1.36 | 3,765 | -1.53 | not adopted (None) | 0.35 (0.15–0.35) | no (z 0.12) |
| WR | 11,304 | 0.0 | 54.2% → 54.1% | -0.44 | +0.01% | 0.27 | 6,889 | 0.48 | adopt (sound) | 0.0 (0–0.3) | no (z 1.15) |
| TE | 5,106 | 0.0 | 55.9% → 55.6% | -0.86 | -0.11% | -1.61 | 2,892 | -1.46 | not adopted (None) | 0.0 (0–0.35) | no (z 0.39) |
| weeks 1-6 | 7,584 | 0.3 | n/a | n/a | -0.12% | -1.90 | 4,839 | -1.86 | not adopted (None) | 0.3 (0–0.35) | no (z 1.38) |
| weeks 7-12 | 8,986 | 0.2 | n/a | n/a | +0.00% | 0.00 | 0 | n/a | adopt (sound) | 0.2 (0–0.35) | no (z 0.00) |
| weeks 13-18 | 6,728 | 0.2 | n/a | n/a | -0.11% | -2.25 | 2,957 | -2.26 | not adopted (None) | 0.05 (0–0.35) | no (z 0.04) |
| top 24/36/12 | 6,552 | 0.35 | n/a | n/a | +0.05% | 0.83 | 4,311 | 0.77 | adopt (sound) | 0.35 (0.2–0.35) | no (z 1.55) |
| the rest | 16,746 | 0.0 | n/a | n/a | -0.12% | -2.05 | 10,040 | -1.92 | not adopted (None) | 0.0 (0–0.2) | no (z 0.51) |

Season by season (all rows; each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 0.2 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 0.3 | 55.4% → 55.4% | -0.20% | -1.19 |
| 2023 | 0.0 | 53.4% → 53.1% | -0.09% | -0.90 |
| 2024 | 0.0 | 53.8% → 53.4% | -0.28% | -3.54 |
| 2025 | 0.2 | 54.5% → 54.5% | +0.00% | 0.00 |
| 2026 | 0.0 | 55.2% → 55.1% | -0.23% | -2.56 |
| 2021–26 | | 54.3% → 54.2% (z -2.03) | -0.13% | -3.56 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.0 | 0.05 | 0.1 | 0.15 | 0.2 | 0.25 | 0.3 | 0.35 |
|---|---|---|---|---|---|---|---|---|
| ALL | -0.03% (z -0.63) | -0.05% (z -1.10) | -0.06% (z -1.61) | -0.04% (z -1.57) | +0.00% (z 0.00) | -0.04% (z -1.23) | -0.04% (z -0.86) | -0.03% (z -0.69) |
| RB | -0.19% (z -1.80) | -0.23% (z -2.19) | -0.16% (z -1.90) | -0.10% (z -1.57) | +0.00% (z 0.00) | -0.03% (z -0.43) | -0.08% (z -0.84) | +0.01% (z 0.12) |
| WR | +0.05% (z 0.96) | +0.04% (z 0.79) | -0.02% (z -0.40) | -0.02% (z -0.79) | +0.00% (z 0.00) | -0.06% (z -1.11) | -0.03% (z -0.47) | -0.06% (z -1.00) |
| TE | +0.02% (z 0.23) | +0.01% (z 0.14) | +0.00% (z 0.03) | +0.02% (z 0.42) | +0.00% (z 0.00) | -0.03% (z -0.57) | +0.00% (z 0.05) | -0.03% (z -0.34) |

#### `model.SHARE_WEIGHTS` length (`SHARE_WINDOW`): today 4

Outcome: **MEASURED-STANDS: the nested pick for 2027 is today's value**. Control difference 0.0; largest move of a number on the grid 5.32 points; Base inputs moved: broken, drops, gl, om_qbdown, opp_x_imp, qb_good_delta, qb_up, recent, rz, snap4, snap_x_imp, vacated, vol, xfp, yac.

Three readings (all rows): nested pick for 2027 **4** (picks by season [4, 5, 5, 5, 7, 4]); pooled optimum 4, 90% bootstrap interval [2.0, 7.0]; plateau centre 5.0.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 4 | 54.3% → 54.4% | 0.34 | -0.05% | -2.18 | 11,896 | -2.16 | not adopted (None) | 4 (2–7) | — |
| RB | 6,888 | 7 | 54.2% → 54.3% | 0.46 | +0.01% | 0.16 | 4,543 | -0.13 | adopt (sound) | 7 (3–8) | no (z 0.99) |
| WR | 11,304 | 3 | 54.2% → 54.1% | -0.41 | +0.01% | 0.18 | 6,903 | -0.22 | adopt (sound) | 3 (2–5) | no (z 0.76) |
| TE | 5,106 | 5 | 55.9% → 55.4% | -1.73 | +0.00% | 0.04 | 2,631 | 0.25 | adopt (sound) | 5 (2–7) | no (z 0.69) |
| weeks 1-6 | 7,584 | 7 | n/a | n/a | -0.12% | -2.11 | 4,850 | -2.16 | not adopted (None) | 7 (2–8) | no (z 0.57) |
| weeks 7-12 | 8,986 | 3 | n/a | n/a | -0.05% | -1.62 | 2,273 | -1.56 | not adopted (None) | 3 (2–7) | no (z 0.27) |
| weeks 13-18 | 6,728 | 7 | n/a | n/a | -0.03% | -0.65 | 3,794 | -0.57 | not adopted (None) | 7 (3–8) | no (z 0.18) |
| top 24/36/12 | 6,552 | 3 | n/a | n/a | -0.04% | -0.73 | 4,473 | -0.76 | adopt (sound) | 3 (2–7) | no (z 0.92) |
| the rest | 16,746 | 4 | n/a | n/a | -0.03% | -1.21 | 5,935 | -1.17 | not adopted (None) | 5 (2–8) | no (z 0.00) |

Season by season (all rows; each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 4 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 5 | 55.4% → 55.1% | -0.03% | -0.36 |
| 2023 | 5 | 53.4% → 53.4% | -0.09% | -1.49 |
| 2024 | 5 | 53.8% → 54.0% | -0.08% | -1.52 |
| 2025 | 7 | 54.5% → 54.9% | -0.10% | -1.22 |
| 2026 | 4 | 55.2% → 55.2% | +0.00% | 0.00 |
| 2021–26 | | 54.3% → 54.4% (z 0.34) | -0.05% | -2.18 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|
| ALL | -0.01% (z -0.31) | -0.01% (z -0.18) | +0.00% (z 0.00) | -0.02% (z -0.61) | -0.02% (z -0.66) | -0.00% (z -0.10) | -0.02% (z -0.46) |
| RB | -0.09% (z -0.91) | -0.06% (z -0.87) | +0.00% (z 0.00) | -0.04% (z -0.81) | +0.00% (z 0.06) | +0.09% (z 1.08) | +0.07% (z 0.70) |
| WR | +0.04% (z 0.69) | +0.04% (z 1.06) | +0.00% (z 0.00) | -0.02% (z -0.50) | -0.04% (z -0.86) | -0.06% (z -1.04) | -0.05% (z -0.91) |
| TE | -0.04% (z -0.35) | -0.05% (z -0.56) | +0.00% (z 0.00) | +0.04% (z 0.56) | -0.02% (z -0.16) | -0.01% (z -0.09) | -0.07% (z -0.64) |

#### `model.PREV_SEASON_FACTOR`: today 0.5

Outcome: **MEASURED-STANDS: the picked value fails the bar**. Control difference 0.0; largest move of a number on the grid 4.20 points; Base inputs moved: vacated, vol.

Three readings (all rows): nested pick for 2027 **0.0** (picks by season [0.5, 1.0, 1.0, 1.0, 1.0, 0.0]); pooled optimum 0.0, 90% bootstrap interval [0.0, 1.0]; plateau centre 0.3125.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 0.0 | 54.3% → 54.2% | -2.06 | +0.00% | 0.31 | 2,818 | 0.38 | adopt (sound) | 0.0 (0–1) | — |
| RB | 6,888 | 1.0 | 54.2% → 54.2% | -0.24 | +0.00% | 0.02 | 418 | 0.14 | adopt (sound) | 1.0 (0–1) | no (z 0.80) |
| WR | 11,304 | 0.0 | 54.2% → 54.1% | -1.24 | +0.03% | 1.37 | 4,761 | 1.36 | adopt (sound) | 0.0 (0–1) | no (z 0.00) |
| TE | 5,106 | 1.0 | 55.9% → 55.7% | -1.48 | -0.07% | -2.36 | 912 | -2.48 | not adopted (None) | 1.0 (0–1) | no (z 0.21) |
| weeks 1-6 | 7,584 | 0.0 | n/a | n/a | +0.02% | 0.81 | 1,433 | 0.73 | adopt (sound) | 0.0 (0–1) | no (z 0.00) |
| weeks 7-12 | 8,986 | 1.0 | n/a | n/a | +0.00% | 0.32 | 426 | 0.15 | adopt (sound) | 1.0 (0–1) | no (z 1.04) |
| weeks 13-18 | 6,728 | 0.0 | n/a | n/a | +0.01% | 0.25 | 3,180 | 0.10 | not adopted (None) | 0.0 (0–0.375) | no (z 0.00) |
| top 24/36/12 | 6,552 | 0.0 | n/a | n/a | +0.04% | 1.53 | 3,195 | 1.60 | adopt (sound) | 0.0 (0–0) | no (z 0.00) |
| the rest | 16,746 | 1.0 | n/a | n/a | +0.01% | 1.46 | 805 | 1.25 | adopt (sound) | 1.0 (0–1) | no (z 1.20) |

Season by season (all rows; each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 0.5 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 1.0 | 55.4% → 55.2% | +0.01% | 0.91 |
| 2023 | 1.0 | 53.4% → 53.3% | +0.00% | 0.41 |
| 2024 | 1.0 | 53.8% → 53.8% | -0.01% | -1.17 |
| 2025 | 1.0 | 54.5% → 54.5% | -0.01% | -0.86 |
| 2026 | 0.0 | 55.2% → 55.0% | +0.02% | 0.36 |
| 2021–26 | | 54.3% → 54.2% (z -2.06) | +0.00% | 0.31 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.0 | 0.0625 | 0.125 | 0.25 | 0.375 | 0.5 | 0.75 | 1.0 |
|---|---|---|---|---|---|---|---|---|
| ALL | +0.01% (z 0.47) | -0.01% (z -0.79) | -0.01% (z -0.85) | -0.00% (z -0.84) | -0.00% (z -0.68) | +0.00% (z 0.00) | +0.00% (z 0.64) | +0.00% (z 0.61) |
| RB | -0.03% (z -0.54) | -0.01% (z -0.33) | -0.01% (z -0.39) | -0.00% (z -0.40) | -0.00% (z -0.24) | +0.00% (z 0.00) | +0.00% (z 0.20) | +0.00% (z 0.14) |
| WR | +0.05% (z 1.37) | -0.00% (z -0.10) | -0.00% (z -0.19) | -0.00% (z -0.33) | -0.00% (z -0.45) | +0.00% (z 0.00) | +0.00% (z 0.57) | +0.00% (z 0.70) |
| TE | -0.02% (z -0.32) | -0.02% (z -1.16) | -0.02% (z -1.04) | -0.01% (z -0.82) | -0.00% (z -0.59) | +0.00% (z 0.00) | +0.00% (z 0.42) | +0.00% (z 0.24) |

#### `model.HEALTHY_REL`: today 0.6

Outcome: **MEASURED-STANDS: the picked value fails the bar**. Control difference 0.0; largest move of a number on the grid 25.08 points; Base inputs moved: broken, drops, gl, nw_r_inj, nw_r_inj_shr, om_csh_c, om_lead, om_qbdown, om_tsh, om_tsh_c, om_xcar_cq, om_xpts_cq, om_xpts_imp_cq, om_xpts_imp_q, om_xpts_q, om_xtgt_cq, om_xtgt_q, opp_x_imp, qb_good_delta, qb_up, recent, rz, snap4, snap_x_imp, vacated, vol, xfp, yac.

Three readings (all rows): nested pick for 2027 **0.7** (picks by season [0.6, 0.9, 0.9, 0.65, 0.65, 0.65]); pooled optimum 0.65, 90% bootstrap interval [0.6, 0.9]; plateau centre 0.675.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 0.7 | 54.3% → 54.2% | -1.80 | -0.02% | -0.76 | 8,535 | -0.82 | adopt (sound) | 0.65 (0.6–0.9) | — |
| RB | 6,888 | 0.9 | 54.2% → 54.0% | -1.04 | -0.01% | -0.25 | 3,430 | -0.43 | adopt (sound) | 0.9 (0.495–0.9) | no (z 0.32) |
| WR | 11,304 | 0.6 | 54.2% → 54.1% | -0.52 | -0.04% | -1.61 | 3,897 | -1.73 | not adopted (None) | 0.6 (0.3–0.9) | no (z 0.25) |
| TE | 5,106 | 0.65 | 55.9% → 55.5% | -2.62 | +0.02% | 0.68 | 756 | 0.54 | adopt (sound) | 0.65 (0.6–0.9) | no (z 0.73) |
| weeks 1-6 | 7,584 | 0.7 | n/a | n/a | -0.04% | -1.01 | 2,735 | -1.06 | not adopted (None) | 0.7 (0.3–0.9) | no (z 0.00) |
| weeks 7-12 | 8,986 | 0.6 | n/a | n/a | -0.05% | -1.23 | 3,304 | -1.16 | not adopted (None) | 0.6 (0.3–0.9) | no (z 0.10) |
| weeks 13-18 | 6,728 | 0.75 | n/a | n/a | -0.03% | -0.57 | 3,403 | -0.67 | not adopted (None) | 0.75 (0.3–0.9) | no (z 1.29) |
| top 24/36/12 | 6,552 | 0.7 | n/a | n/a | -0.00% | -0.24 | 2,067 | -0.27 | adopt (sound) | 0.7 (0.3–0.9) | no (z 0.00) |
| the rest | 16,746 | 0.9 | n/a | n/a | -0.01% | -0.36 | 8,351 | -0.37 | adopt (sound) | 0.9 (0.495–0.9) | no (z 0.63) |

Season by season (all rows; each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 0.6 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 0.9 | 55.4% → 54.9% | +0.03% | 0.28 |
| 2023 | 0.9 | 53.4% → 53.0% | -0.14% | -1.56 |
| 2024 | 0.65 | 53.8% → 53.7% | -0.02% | -0.99 |
| 2025 | 0.65 | 54.5% → 54.5% | +0.02% | 0.77 |
| 2026 | 0.65 | 55.2% → 55.5% | +0.00% | 0.14 |
| 2021–26 | | 54.3% → 54.2% (z -1.80) | -0.02% | -0.76 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.3 | 0.4 | 0.5 | 0.6 | 0.65 | 0.7 | 0.75 | 0.8 | 0.9 |
|---|---|---|---|---|---|---|---|---|---|
| ALL | -0.03% (z -1.19) | -0.02% (z -1.42) | -0.02% (z -1.31) | +0.00% (z 0.00) | +0.01% (z 0.46) | +0.01% (z 0.41) | -0.01% (z -0.54) | -0.02% (z -0.83) | -0.00% (z -0.06) |
| RB | -0.02% (z -0.62) | -0.03% (z -0.95) | -0.01% (z -0.29) | +0.00% (z 0.00) | +0.00% (z 0.00) | +0.02% (z 0.47) | +0.02% (z 0.45) | -0.00% (z -0.02) | +0.04% (z 0.49) |
| WR | -0.05% (z -0.88) | -0.02% (z -0.89) | -0.02% (z -1.32) | +0.00% (z 0.00) | -0.00% (z -0.35) | -0.01% (z -0.25) | -0.02% (z -0.58) | -0.01% (z -0.38) | -0.01% (z -0.18) |
| TE | -0.02% (z -0.57) | -0.02% (z -0.48) | -0.02% (z -0.48) | +0.00% (z 0.00) | +0.05% (z 1.10) | +0.03% (z 0.57) | -0.06% (z -0.90) | -0.09% (z -1.20) | -0.05% (z -0.53) |

#### `model.SHARE_WEIGHTS` shape (geometric r): today 0.657

Outcome: **PASSES its own primary (DERIVED after the joint)**. Control difference 0.0; largest move of a number on the grid 1.40 points; Base inputs moved: vacated, vol.

Three readings (all rows): nested pick for 2027 **1.2** (picks by season [0.657, 1.2, 1.3, 1.3, 1.3, 1.3]); pooled optimum 1.3, 90% bootstrap interval [0.4, 1.3]; plateau centre 0.975.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 1.2 | 54.3% → 54.3% | -0.50 | +0.01% | 0.41 | 5,960 | 0.58 | adopt (sound) | 1.3 (0.4–1.3) | — |
| RB | 6,888 | 1.2 | 54.2% → 54.2% | -0.16 | +0.02% | 0.50 | 3,382 | 0.46 | adopt (sound) | 1.3 (0.4–1.3) | no (z 0.07) |
| WR | 11,304 | 0.4 | 54.2% → 54.2% | -0.06 | -0.00% | -0.13 | 1,599 | -0.35 | adopt with guard (sound), guard 2023 (z -2.24) | 1.3 (0.4–1.3) | no (z 0.30) |
| TE | 5,106 | 0.9 | 55.9% → 55.7% | -1.76 | -0.01% | -0.82 | 400 | 0.08 | adopt (sound) | 0.95 (0.4–1.3) | no (z 0.15) |
| weeks 1-6 | 7,584 | 1.3 | n/a | n/a | +0.01% | 0.55 | 2,036 | 0.77 | adopt (sound) | 1.3 (0.4–1.3) | no (z 0.19) |
| weeks 7-12 | 8,986 | 1.2 | n/a | n/a | -0.01% | -0.29 | 2,181 | -0.47 | adopt (sound) | 1.2 (0.4–1.3) | no (z 0.00) |
| weeks 13-18 | 6,728 | 1.3 | n/a | n/a | +0.01% | 0.26 | 1,438 | 0.29 | not adopted (None) | 1.3 (0.4–1.3) | no (z 0.32) |
| top 24/36/12 | 6,552 | 1.0 | n/a | n/a | -0.01% | -0.43 | 1,701 | -0.12 | adopt (sound) | 1.0 (0.4–1.3) | no (z 0.36) |
| the rest | 16,746 | 1.3 | n/a | n/a | +0.02% | 1.04 | 3,912 | 0.86 | adopt (sound) | 1.3 (0.4–1.3) | no (z 0.70) |

Season by season (all rows; each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 0.657 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 1.2 | 55.4% → 55.3% | +0.05% | 1.54 |
| 2023 | 1.3 | 53.4% → 53.3% | -0.00% | -0.15 |
| 2024 | 1.3 | 53.8% → 53.9% | +0.02% | 0.55 |
| 2025 | 1.3 | 54.5% → 54.5% | -0.01% | -0.34 |
| 2026 | 1.3 | 55.2% → 55.2% | -0.02% | -0.53 |
| 2021–26 | | 54.3% → 54.3% (z -0.50) | +0.01% | 0.41 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.4 | 0.5 | 0.6 | 0.657 | 0.7 | 0.8 | 0.9 | 0.95 | 1.0 | 1.05 | 1.1 | 1.2 | 1.3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | -0.01% (z -0.70) | -0.00% (z -0.75) | -0.00% (z -0.74) | +0.00% (z 0.00) | +0.00% (z 1.24) | +0.01% (z 1.54) | +0.01% (z 1.35) | +0.01% (z 1.28) | +0.01% (z 1.20) | +0.01% (z 1.12) | +0.01% (z 1.08) | +0.01% (z 0.98) | +0.01% (z 0.85) |
| RB | -0.02% (z -0.91) | -0.02% (z -1.07) | -0.01% (z -1.43) | +0.00% (z 0.00) | +0.00% (z 0.85) | +0.02% (z 1.48) | +0.02% (z 1.30) | +0.03% (z 1.24) | +0.03% (z 1.16) | +0.03% (z 1.11) | +0.03% (z 1.09) | +0.04% (z 1.02) | +0.04% (z 0.89) |
| WR | +0.01% (z 0.69) | +0.00% (z 0.78) | +0.00% (z 1.00) | +0.00% (z 0.00) | +0.00% (z 1.79) | +0.00% (z 0.80) | +0.00% (z 0.60) | +0.00% (z 0.58) | +0.00% (z 0.58) | +0.00% (z 0.56) | +0.00% (z 0.54) | +0.01% (z 0.51) | +0.01% (z 0.48) |
| TE | -0.02% (z -0.95) | -0.01% (z -0.85) | -0.00% (z -0.64) | +0.00% (z 0.00) | -0.00% (z -0.41) | +0.00% (z 0.10) | +0.00% (z 0.14) | +0.00% (z 0.12) | +0.00% (z 0.07) | +0.00% (z 0.03) | -0.00% (z -0.01) | -0.00% (z -0.07) | -0.00% (z -0.10) |

#### `model.TEAM_WINDOW`: today 5

Outcome: **PASSES its own primary (DERIVED after the joint)**. Control difference 0.0; largest move of a number on the grid 1.00 points; Base inputs moved: recent, vacated, vol, xfp.

Three readings (all rows): nested pick for 2027 **1** (picks by season [5, 1, 1, 1, 1, 1]); pooled optimum 1, 90% bootstrap interval [1.0, 5.0499999999999545]; plateau centre 1.0.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 1 | 54.3% → 54.3% | 0.08 | +0.01% | 1.10 | 5,285 | 0.65 | adopt (sound) | 1 (1–5.05) | — |
| RB | 6,888 | 7 | 54.2% → 54.1% | -0.46 | +0.00% | 0.08 | 244 | -0.96 | adopt (sound) | 7 (1–7) | no (z 0.65) |
| WR | 11,304 | 1 | 54.2% → 54.3% | 1.01 | +0.02% | 1.58 | 2,457 | 1.12 | adopt (sound) | 1 (1–3) | no (z 0.00) |
| TE | 5,106 | 2 | 55.9% → 55.7% | -1.12 | +0.02% | 0.61 | 1,469 | 0.39 | adopt with guard (sound), guard 2025 (z -2.11) | 2 (1–5) | no (z 0.46) |
| weeks 1-6 | 7,584 | 1 | n/a | n/a | +0.00% | 0.21 | 1,670 | 0.37 | adopt (sound) | 1 (1–7) | no (z 0.00) |
| weeks 7-12 | 8,986 | 1 | n/a | n/a | +0.01% | 0.45 | 2,142 | 0.18 | adopt (sound) | 1 (1–6) | no (z 0.00) |
| weeks 13-18 | 6,728 | 3 | n/a | n/a | +0.02% | 1.98 | 746 | 1.98 | not adopted (None) | 3 (1–3) | no (z 0.50) |
| top 24/36/12 | 6,552 | 2 | n/a | n/a | -0.00% | -0.65 | 681 | -1.00 | adopt (sound) | 3 (1–8) | no (z 0.05) |
| the rest | 16,746 | 1 | n/a | n/a | +0.01% | 0.84 | 2,981 | 0.38 | adopt (sound) | 1 (1–2) | no (z 0.00) |

Season by season (all rows; each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 5 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 1 | 55.4% → 55.4% | +0.00% | 0.00 |
| 2023 | 1 | 53.4% → 53.1% | +0.03% | 1.27 |
| 2024 | 1 | 53.8% → 54.1% | +0.04% | 1.52 |
| 2025 | 1 | 54.5% → 54.7% | -0.03% | -1.10 |
| 2026 | 1 | 55.2% → 55.1% | +0.02% | 0.79 |
| 2021–26 | | 54.3% → 54.3% (z 0.08) | +0.01% | 1.10 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| ALL | +0.02% (z 1.66) | +0.01% (z 1.19) | +0.01% (z 1.28) | -0.00% (z -0.13) | +0.00% (z 0.00) | +0.00% (z 0.18) | +0.00% (z 0.49) | -0.00% (z -0.22) |
| RB | -0.00% (z -0.10) | -0.00% (z -0.36) | +0.00% (z 0.54) | -0.00% (z -0.08) | +0.00% (z 0.00) | +0.01% (z 1.52) | +0.01% (z 1.45) | +0.01% (z 0.94) |
| WR | +0.03% (z 1.98) | +0.01% (z 0.70) | +0.00% (z 0.30) | +0.00% (z 0.08) | +0.00% (z 0.00) | -0.00% (z -0.63) | -0.00% (z -0.03) | +0.00% (z 0.19) |
| TE | +0.03% (z 0.73) | +0.04% (z 1.45) | +0.03% (z 1.26) | -0.00% (z -0.26) | +0.00% (z 0.00) | -0.00% (z -0.13) | -0.01% (z -0.46) | -0.02% (z -1.26) |

#### key_role.joint_B (b_joint_j1.json)

Settings by season: `{"JOINT_2021": {"model.SHARE_WEIGHTS.shape": 0.657, "model.TEAM_WINDOW": 5, "rule1.MATCHUP_CAP": 0.1}, "JOINT_2022": {"model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "rule1.MATCHUP_CAP": 0.0}, "JOINT_2023": {"model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "rule1.MATCHUP_CAP": 0.3}, "JOINT_2024": {"model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "rule1.MATCHUP_CAP": 0.5}, "JOINT_2025": {"model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "rule1.MATCHUP_CAP": 0.3}, "JOINT_2026": {"model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "rule1.MATCHUP_CAP": 0.0}}`

| Cell | Pick-right, close pairs | z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Passes |
|---|---|---|---|---|---|---|---|---|
| ALL | 54.3% → 54.3% | -0.30 | +0.01% | 0.45 | 9,968 | 0.63 | adopt (sound) | True |
| RB | 54.2% → 54.3% | 0.47 | +0.01% | 0.15 | 3,589 | 0.16 | adopt (sound) | True |
| WR | 54.2% → 54.2% | -0.10 | +0.01% | 0.60 | 3,968 | 0.79 | adopt (sound) | True |
| TE | 55.9% → 55.5% | -1.19 | +0.01% | 0.12 | 2,411 | 0.17 | adopt (sound) | False |

| Season | Pick-right | Miss size change | z |
|---|---|---|---|
| 2021 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 55.4% → 55.4% | +0.03% | 0.73 |
| 2023 | 53.4% → 53.2% | +0.02% | 0.40 |
| 2024 | 53.8% → 53.9% | +0.07% | 1.32 |
| 2025 | 54.5% → 54.5% | -0.07% | -1.28 |
| 2026 | 55.2% → 55.3% | +0.00% | 0.06 |
