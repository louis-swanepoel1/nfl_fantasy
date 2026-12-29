# Key-role constants derived from data (job 5 of "every number derived")

Research only: nothing live changed. `scripts/derived_keyrole.py` is **off** (`ON = False`); each switch-on is the owner's word (24 Dec 2026: "Re-score, then ask me (Recommended)"). Registry: `reports/registry/key_role_20261228.jsonl` (registered before any score, commit 354d4b41). Rule: `reports/derivation_protocol.md`.

## Summary (all groups)

"Miss size" is the mean absolute error against actual league points (+ = smaller miss). "Pick-right" is how often the higher of two close numbers (within 3 points) scored more. For a display sign there is no number, so the table gives extra hits per candidate row instead.

| Constant | Today | Derived (2027) | Miss size change | Pick-right change (close pairs) | Verdict |
|---|---|---|---|---|---|
| A · `returns.INFLATED` | RB 0.10, WR 0.05, TE 0.05 | RB 0.0125, WR 0.00625, TE 0.0125 | RB +2.18% (z 3.2), WR +1.77% (z 4.5), TE +2.59% (z 2.5) | RB +2.4 pts (z 2.7), WR +0.9 (z 3.0), TE +1.2 (z 3.1) | **DERIVED**, off; chosen for switch-on (owner, 29 Dec 2026: "Just these two (Recommended)"), round 2 re-score passes (section "Round 2" below), switch not yet on (lam refit pending) |
| A · `returns.LEAD` | RB 0.30, WR 0.15, TE 0.12 | RB 0.10, WR 0.10, TE 0.04 | RB +0.98% (z 0.7), WR +1.54% (z 2.7), TE +3.31% (z 2.4) | RB −0.1 pts (z −0.3), WR +0.6 (z 1.9), TE −0.1 (z −0.2) | **DERIVED**, off; chosen for switch-on (owner, 29 Dec 2026: "Just these two (Recommended)"), round 2 re-score passes (section "Round 2" below), switch not yet on (lam refit pending); RB with a 2021 season guard |
| A · `returns.WINDOW` | 4 games | 5 picked, fails | −0.12% (z −0.3) | −0.3 pts (z −1.8, under the −1 bar) | MEASURED-STANDS |
| A · `spikes.SNAP_STEP` | 0.15 | 0.0 | display sign: +0.0130 extra hits a row (z 7.8); flagged 3,768 → 11,641, hit rate 52.4% → 51.3% | none (no number) | **DERIVED**, off; `spikes.RATE` must be re-measured first; held off (not in the 29 Dec 2026 switch-on) |
| A · `spikes.SHARE_STEP` | RB 0.12, WR 0.07, TE 0.07 | RB 0.03, WR 0.025, TE 0.025 | display sign: RB +0.0116 a row (z 4.5), WR +0.0013 (z 1.5), TE −0.0008 (z −0.3); hit rate RB 59% → 57%, WR 56% → 51%, TE 53% → 50% | none (no number) | **DERIVED**, off; WR and TE on the sound bar only, each with a 2023 season guard; held off (not in the 29 Dec 2026 switch-on) |
| A · `spikes.TREND_MIN` | 1000 adds | none | cannot be scored: 5 dated weeks, no row under the cut | none | NEEDS-LOGGING |
| A · `own_model.KAL_RATIOS` (the ratio behind `om_b_kal`) | 0.02 | 0.04 | RB −0.01% (z −0.35): flat | RB +0.04 pts (z 0.3) | **DERIVED**, off, not wired (sound bar, no measured gain); 0.05 and 0.15 are MOOT; held off (not in the 29 Dec 2026 switch-on) |
| A · `own_model.KAL_SEASON` | 4.0 | stands | RB −0.03% (z −1.2; 2024 z −2.7), WR 0.00% (z −0.4) | RB −0.1 pts (z −0.6) | MEASURED-STANDS |
| A · `own_model.OBS_VAR` | RB 45, WR 45, TE 25 | none | no number moves (largest move 3e-12 points) | none | MOOT |
| A · `own_model.TREND.usage` | RB 0.15, WR 0.07, TE 0.07 | none | proxy only: RB −0.01%, WR +0.01%, TE −0.13% | none | MOOT (no served reader) |
| A · `own_model.TREND.pass_rate` | 0.05 | 0.03 picked, fails | WR −0.01% (z −0.4; 2026 z −3.4) | WR −0.1 pts (z −1.7, under the −1 bar) | MEASURED-STANDS |
| A · `own_model.TREND.form` | 0.30 | 0.20 | WR +0.02% (z 1.6) | WR +0.03 pts (z 0.4) | **DERIVED**, off, not wired; held off (not in the 29 Dec 2026 switch-on) |
| A · `key_role.joint_A` | | the set above together | returns block +4.01% (z 6.5), every season ahead; Base block +0.01% (z 0.8) | returns +1.6 pts (z 3.3); Base RB +0.04, WR +0.03 pts | passes: the set stays |
| B · `model.SHARE_WEIGHTS` length (`SHARE_WINDOW`) | 4 games | stands (the pick is 4) | chasing each season's best length: −0.05% (z −2.2) | +0.03 pts (z 0.3) | MEASURED-STANDS |
| B · `model.SHARE_WEIGHTS` shape | 4-3-2-1 | geometric r = 1.2 (1, 1.2, 1.44, 1.73: older games weigh a little more) | +0.01% (z 0.4): flat | −0.03 pts (z −0.5) | **DERIVED**, off (sound bar, no measured gain; the optimum sits at the grid's upper edge 1.3); held off (not in the 29 Dec 2026 switch-on) |
| B · `model.HEALTHY_FLOOR` | 0.20 | stands (the pick is 0.20) | chasing each season's best: −0.13% (z −3.6) | −0.16 pts (z −2.0) | MEASURED-STANDS |
| B · `model.HEALTHY_REL` | 0.60 | 0.70 picked, fails | −0.02% (z −0.8) | −0.15 pts (z −1.8, under the −1 bar) | MEASURED-STANDS |
| B · `model.PREV_SEASON_FACTOR` | 0.5 | 0.0 picked, fails | +0.00% (z 0.3) | −0.09 pts (z −2.1, under the −1 bar) | MEASURED-STANDS |
| B · `model.TEAM_WINDOW` | 5 games | 1 game | +0.01% (z 1.1) | 0.00 pts (z 0.1) | **DERIVED**, off (sound bar, no measured gain); held off (not in the 29 Dec 2026 switch-on) |
| B · `matrix.ALLOWED_WINDOW` | 5 games | stands (the pick is 5) | chasing each season's best: −0.01% (z −1.8) | −0.05 pts (z −1.3) | MEASURED-STANDS |
| B · `matrix.ALLOWED_K` | 3 games | 50 picked, fails (rows it moves: z −1.4) | −0.01% (z −1.2) | +0.02 pts (z 0.7) | MEASURED-STANDS |
| B · rule 1's matchup cap (`model.py`, a literal until now) | ±10% | 0 (no matchup nudge) | −0.00% (z −0.7): flat | +0.01 pts (z 0.4) | **DERIVED**, off (sound bar, no measured gain); held off (not in the 29 Dec 2026 switch-on) |
| B · `key_role.joint_B` | | shape 1.2, team window 1, cap 0 together | +0.01% (z 0.45); rows moved 9,968, z 0.6; no season below z −1.3 | 54.34% → 54.31% (z −0.3); TE alone 55.9% → 55.5% (z −1.2) | passes: the set stays |
| C · `model.NOISE_WEIGHT` | 0.5 (a noisy game counts half) | 1.0 picked (counts fully: rule 3's weight off), fails | −0.03% (z −1.4; rows moved z −1.3) | −0.09 pts (z −0.95) | MEASURED-STANDS |
| C · `model.BIG_PASS_GAME` | 45 attempts | 24 picked, fails | −0.00% (z −0.3) | −0.04 pts (z −1.4, under the −1 bar) | MEASURED-STANDS |
| C · `model.RB_CORE_SHARE` | 0.30 of carries | 0.05 (nearly every back counts as core) | RB +0.00% (z 0.7); 56 rows moved, z 1.3 | RB −0.02 pts (z −0.5) | **DERIVED**, off (sound bar, no measured gain); held off (not in the 29 Dec 2026 switch-on) |
| C · `model.RANK_RATIO` | 0.9 | 0.5 | +0.00% (z 0.4): flat | +0.01 pts (z 2.0) | **DERIVED**, off (sound bar, no measured gain); held off (not in the 29 Dec 2026 switch-on) |
| C · `model.RB_INFLATED_JUMP` | 0.10 of carries | 0.30 | RB −0.00% (z −0.3); 67 rows moved, z −1.0 (on the bar) | 0.00 pts (z 0.0) | **DERIVED**, off (sound bar, no measured gain); held off (not in the 29 Dec 2026 switch-on) |
| C · `model.CORE_MIN_GAMES` | 3 games | 4 games | −0.00% (z −0.4); 19 rows moved, z −0.1 | −0.00 pts (z −0.2) | **DERIVED**, off (sound bar, no measured gain); held off (not in the 29 Dec 2026 switch-on) |
| C · `model.BIG_FAVOURITE` (rule 2's depth flag) | 7 points | 1 (any favourite) | display sign: +0.0025 extra hits a row (z 0.9); flagged 1,318 → 4,662, hit rate 51.0% → 51.7% against 50.8% for all candidates | none (no number) | **DERIVED**, off (sound bar); the flag is barely a sign at any cut (lift 1.00–1.02); held off (not in the 29 Dec 2026 switch-on) |
| C · `own_model.USAGE_HL` | RB 6, TE 6 games | RB 1000 (no decay); TE stands (the pick is 6) | RB −0.00% (z −0.1; 2024 z −2.0, on the line); TE chasing each season's best: −0.07% (z −2.9) | RB −0.05 pts (z −0.3); TE −0.55 pts (z −3.7) | RB **DERIVED**, off, not wired (sound bar, no measured gain); TE MEASURED-STANDS; held off (not in the 29 Dec 2026 switch-on) |
| C · `own_model.LEVEL_PPO_PRIOR` | RB 0.8, WR 1.7, TE 1.5 | none | no served reader; `om_ppo` added to Base: RB −0.03% (z −1.2), WR +0.01% (z 0.3), TE −0.01% (z −0.5) | none | MOOT |
| C · `own_model.LEVEL_TOP` | RB 11.9, WR 11.2, TE 8.3 | none | no served reader; `om_top` added to Base: RB −0.06% (z −1.3), WR +0.03% (z 0.6), TE −0.03% (z −0.5) | none | MOOT |
| C · `own_model.BRK_K` | 60 carries | none | no number moves: the broken-tackle fields are the league rate on every row (the Base history holds no PFR extras) | none | MOOT |
| C · `key_role.joint_C` | | core share 0.05, rank ratio 0.5, jump 0.30, core games 4, RB half-life 1000 together | −0.00% (z −0.52); rows moved 2,540 (z −0.34); seasons z 0.00, −0.17, 1.87, −2.15, −0.13, −0.01 | 54.34% → 54.32% (z −0.24) | passes, with a 2024 season guard (z −2.15): the set stays |
| ALL · `key_role.joint_all` (the whole switch, Base rows) | | every served-number value of groups A, B and C together, each season at its own nested picks | +0.01% (z 0.42); rows moved 10,800 (z 0.58); seasons z 0.00, 1.13, 0.84, 0.33, −1.49, 0.26 | 54.34% → 54.23% (z −1.19) | **FAILS** (pick-right under the −1 bar); leaving any one group out passes, group B recovers the most; the switch stays OFF |
| ALL · the same at the final 2027 values (diagnostic, in-sample) | | | +0.04% (z 1.76); rows moved 11,834 (z 1.85); seasons z 0.95, 1.76, 1.00, −0.53, 0.52, 0.39 | 54.34% → 54.33% (z −0.04) | passes |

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

## Group C: rule 3 noise, rule 2's flag, Base usage priors

### What was done, and where it departs from the brief
- **Seasons.** Verdicts use 2021–26 only, seasons equal, 2026 one among them. The project brief asked for "plus pooled-only 2013–2020"; the later owner decision narrows the wide window (26 Dec 2026: "QB, K, DEF only (Recommended)"), so at RB, WR and TE the older seasons are a registered diagnostic only. **That diagnostic (`pooled_with_2013_20`) was not run** for any group C constant and is recorded as NOT RUN with the reason: rule 3 reads each player's game-by-game role window, which the long-history rows do not hold, and the Stage 11 store has no `om_*` rows before 2020. No verdict reads it.
- **Seeds.** 0 refit arms: no arm refits trees or boosted models, so every result is deterministic and no 3-seed run applies.
- **Control.** Today's value scores exactly 0 in every cell (asserted); every constant's today's value was also run through the variant path and moved 0 rows.
- **Rows.** 23,298 graded RB, WR and TE Base rows 2021–26 (RB 6,888, WR 11,304, TE 5,106) with a number at every grid value; 81 rule 3 grid values rebuilt through `matrix.week_rows` and walked, 14 `USAGE_HL` walks, 24 added-input walks. Rule 2's flag: 9,400 candidate rows.
- **`BIG_PASS_GAME` is one constant with two readers** (the noise mark, and the team's pass-attempt mean that leaves such games out); both were moved together, as the registration names one constant.
- **`RB_CORE_SHARE` and `RB_INFLATED_JUMP` are judged on RB rows**: only a back's noise mark reads them. WR and TE numbers at these picks do not move at all (0.0 on 16,410 rows).
- **Rule 2's flag (`BIG_FAVOURITE`) cannot be replayed exactly**: `model._depth_rank` ranks the live role window. The stand-in, fixed in `families_C.json` before any score: the 3rd or later WR / 2nd or later TE of his team that week by stored volume. The module publishes no hit rate, so the hit was also fixed in advance: actual points below the Base number. For 2021 there is no earlier scored season, so its base rate is the season's own.
- **Grids were extended after two unrecorded reads** (the registered edge rule), each logged in `grid_C.json`: `BIG_FAVOURITE` down to 0, `BIG_PASS_GAME` down to 20, `RB_CORE_SHARE` down to 0, `RB_INFLATED_JUMP` up to 1.0, `USAGE_HL` up to 1000 (no decay), and a half-step either side of `RANK_RATIO` 0.5. Only the final runs are in the registry. `USAGE_HL` was recorded twice: the first record's outcome line called the natural bound an edge; the numbers are the same.
- **F4.** `om_ppo`, `om_top`, `b_brk` and `b_yaco` are read by no served model (`own_model.FEATURES` holds none of them; the Blend's field lists neither). Each was scored as an added Base input, as registered, and can only end MOOT or MEASURED-STANDS.
- **Commits** carry the session's attribution trailer (Claude Fable 5.2), as in groups A and B, not the brief's "Claude Opus 5.5".

### Where each constant came from
- `NOISE_WEIGHT` 0.5 and `RANK_RATIO` 0.9: `scripts/role_eval.py` section 0 compared two settings each (0 against 0.5, 0 against 0.9) and `reports/research_noise_by_usage.md` is a case study from before Stage 1. Neither was a grid.
- `BIG_PASS_GAME` 45, `BIG_FAVOURITE` 7: the wording of rules 3 and 2. No derivation in `reports/`.
- `RB_CORE_SHARE` 0.30, `RB_INFLATED_JUMP` 0.10, `CORE_MIN_GAMES` 3: set with the RB carry-share noise change. No grid in `reports/`.
- `USAGE_HL` 6: adopted 27 Nov 2026 on the sound path (`own_model.py` comment); `reports/redo_r4_base_priors.md` left it out of its grids.
- `LEVEL_PPO_PRIOR`, `LEVEL_TOP`: `reports/research_2026_11_28.md` ("computed, not inputs (none passed)"). `BRK_K` 60: `own_model.py` comment "tested, not an input".

### Outcomes
- **DERIVED, off, wired in `scripts/model.py`:** `RB_CORE_SHARE` 0.05, `RANK_RATIO` 0.5, `RB_INFLATED_JUMP` 0.30, `CORE_MIN_GAMES` 4, `BIG_FAVOURITE` 1.
- **DERIVED, off, recorded, not wired (integration):** `USAGE_HL` RB 1000.
- **MEASURED-STANDS:** `NOISE_WEIGHT` 0.5 (the pick, 1.0, fails the miss-size bar), `BIG_PASS_GAME` 45 (the pick, 24, fails pick-right), `USAGE_HL` TE 6 (the pick is 6).
- **MOOT:** `LEVEL_PPO_PRIOR`, `LEVEL_TOP`, `BRK_K`.
- **No cell earns its own value** (position, week band, top 24/36/12 against the rest, a teammate out, a 45+ pass game): the one cell flagged (`USAGE_HL` RB, Weeks 13–18, z 2.3) is chosen on its own rows and is not carried.

### What the owner should know before a switch-on
1. **Nothing in group C has a measured gain.** Every curve is flat: the largest pooled change at any rule 3 grid value is 0.03% of the miss. The five values pass as "not harmful", like group B's. Rule 3 as a whole is close to inert on the Base number: switching the noise weight off entirely (1.0) costs 0.00%, and a 45+ pass game counted fully (999) costs 0.00%.
2. **The derived values read oddly because the curve is flat.** A core share of 0.05 makes nearly every back "core"; a half-life of 1000 is no decay at all. They are the nested picks, not findings. Recommendation: leave group C off with group B.
3. **`RB_INFLATED_JUMP` 0.30 sits on the bar** (the 67 rows it moves: z −1.0), and `USAGE_HL` RB has 2024 at z −2.0 on its own (on the line). Together (`joint_C`) 2024 falls to z −2.15: one season clearly worse, so the set passes with a 2024 season guard. It comes from the RB half-life (RB rows 2024: z −2.19).
4. **Rule 2's flag is barely a sign.** At today's cut the flagged players fall short of their number 51.0% of the time against 50.8% for all candidates; at the derived cut 51.7%. TE alone would keep 7. A switch-on flags 3.5 times the rows as "Volume risk" for a 1-point lift: recommend leaving `BIG_FAVOURITE` out of a first switch-on, or dropping the flag.
5. **The served Blend number was not scored.** Every rule 3 value moves Blend inputs (`vol`, `exp_targets` and what is built on them).

### Tables
All tables lead with close-pair pick-right and miss size; + means a smaller miss or more pairs right.

#### `model.NOISE_WEIGHT`: today 0.5

Outcome: **MEASURED-STANDS: the picked value fails the bar**. Control difference 0.0; largest move of a number on the grid 4.94 points.

Three readings: nested pick for 2027 **1.0** (picks by season [0.5, 0.0, 0.125, 0.125, 0.125, 0.125]); pooled optimum 1.0, 90% bootstrap interval [0.0, 1.0]; plateau centre 0.4375.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 1.0 | 54.3% → 54.2% | -0.95 | -0.03% | -1.42 | 5,981 | -1.32 | not adopted (None) | 1.0 (0–1) | — |
| RB | 6,888 | 1.0 | 54.2% → 54.1% | -0.79 | -0.03% | -1.86 | 1,583 | -2.15 | not adopted (None) | 1.0 (0–1) | no (z 0.00) |
| TE | 5,106 | 0.125 | 55.9% → 55.6% | -1.08 | -0.09% | -1.82 | 1,747 | -1.74 | not adopted (None) | 0.125 (0–1) | no (z 0.82) |
| WR | 11,304 | 0.0 | 54.2% → 54.3% | 1.13 | -0.01% | -0.18 | 5,642 | -0.10 | adopt (sound) | 0.0 (0–1) | no (z 0.09) |
| a 45+ pass game in his window or his team's | 23,113 | 1.0 | n/a | n/a | -0.03% | -1.43 | 5,928 | -1.33 | not adopted (None) | 1.0 (0–1) | no (z 0.00) |
| a teammate out (vacated > 0) | 9,168 | 1.0 | n/a | n/a | -0.03% | -1.13 | 2,814 | -1.32 | not adopted (None) | 1.0 (0–1) | no (z 0.00) |
| the rest | 16,746 | 1.0 | n/a | n/a | +0.01% | 0.96 | 2,060 | 0.75 | adopt (sound) | 1.0 (0.125–1) | no (z 0.00) |
| top 24/36/12 | 6,552 | 0.0 | n/a | n/a | +0.01% | 0.27 | 4,267 | 0.44 | adopt (sound) | 0.0 (0–0.125) | no (z 0.98) |
| weeks 1-6 | 7,584 | 1.0 | n/a | n/a | -0.03% | -1.14 | 2,012 | -1.33 | not adopted (None) | 1.0 (0–1) | no (z 0.00) |
| weeks 13-18 | 6,728 | 1.0 | n/a | n/a | -0.04% | -1.13 | 1,637 | -0.88 | not adopted (None) | 1.0 (0–1) | no (z 0.00) |
| weeks 7-12 | 8,986 | 0.125 | n/a | n/a | -0.04% | -1.07 | 2,310 | -1.08 | not adopted (None) | 0.125 (0–1) | no (z 0.93) |

Season by season (each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 0.5 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 0.0 | 55.4% → 55.1% | -0.14% | -1.29 |
| 2023 | 0.125 | 53.4% → 53.3% | +0.03% | 2.01 |
| 2024 | 0.125 | 53.8% → 53.8% | -0.01% | -0.46 |
| 2025 | 0.125 | 54.5% → 54.5% | -0.03% | -1.46 |
| 2026 | 0.125 | 55.2% → 55.0% | -0.02% | -1.10 |
| 2021–26 | | 54.3% → 54.2% (z -0.95) | -0.03% | -1.42 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.0 | 0.125 | 0.25 | 0.375 | 0.5 | 0.625 | 0.75 | 0.875 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|
| ALL | -0.03% (z -0.75) | +0.00% (z 0.09) | +0.00% (z 0.14) | +0.00% (z 0.23) | +0.00% (z 0.00) | -0.00% (z -0.25) | -0.00% (z -0.09) | +0.00% (z 0.17) | +0.00% (z 0.44) |
| RB | -0.11% (z -1.39) | +0.00% (z 0.02) | +0.00% (z 0.10) | +0.00% (z 0.34) | +0.00% (z 0.00) | -0.00% (z -0.39) | -0.00% (z -0.21) | -0.00% (z -0.00) | +0.00% (z 0.19) |
| WR | +0.01% (z 0.21) | -0.00% (z -0.16) | -0.00% (z -0.18) | -0.00% (z -0.32) | +0.00% (z 0.00) | +0.00% (z 0.51) | +0.00% (z 0.63) | +0.00% (z 0.78) | +0.01% (z 0.96) |
| TE | -0.00% (z -0.01) | +0.01% (z 0.47) | +0.01% (z 0.46) | +0.00% (z 0.41) | +0.00% (z 0.00) | -0.00% (z -0.57) | -0.01% (z -0.63) | -0.01% (z -0.58) | -0.01% (z -0.53) |

#### `model.BIG_PASS_GAME`: today 45

Outcome: **MEASURED-STANDS: the picked value fails the bar**. Control difference 0.0; largest move of a number on the grid 1.31 points.

Three readings: nested pick for 2027 **24** (picks by season [45, 42, 42, 42, 33, 24]); pooled optimum 24, 90% bootstrap interval [20.0, 55.0]; plateau centre 42.0.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 24 | 54.3% → 54.3% | -1.37 | -0.00% | -0.26 | 2,146 | 0.15 | adopt (sound) | 24 (20–55) | — |
| RB | 6,888 | 20 | 54.2% → 54.2% | 0.08 | -0.01% | -0.52 | 1,638 | -0.57 | adopt (sound) | 24 (20–55) | no (z 0.00) |
| TE | 5,106 | 30 | 55.9% → 55.8% | -0.95 | -0.01% | -0.93 | 412 | -0.84 | adopt with guard (sound), guard 2025 (z -2.25) | 30 (24–51) | no (z 0.11) |
| WR | 11,304 | 42 | 54.2% → 54.2% | -0.11 | -0.01% | -1.80 | 209 | -0.47 | not adopted (None) | 42 (23.8–999) | no (z 0.50) |
| a 45+ pass game in his window or his team's | 23,113 | 24 | n/a | n/a | -0.00% | -0.37 | 2,136 | 0.08 | adopt (sound) | 24 (20–55) | no (z 0.00) |
| a teammate out (vacated > 0) | 9,168 | 20 | n/a | n/a | +0.00% | 0.27 | 792 | 0.43 | adopt (sound) | 20 (20–999) | no (z 0.21) |
| the rest | 16,746 | 24 | n/a | n/a | +0.00% | 0.45 | 2,759 | 0.24 | adopt (sound) | 24 (20–999) | no (z 0.00) |
| top 24/36/12 | 6,552 | 42 | n/a | n/a | +0.01% | 1.65 | 356 | 2.40 | adopt (sound) | 42 (27–48) | no (z 1.46) |
| weeks 1-6 | 7,584 | 30 | n/a | n/a | +0.01% | 0.69 | 1,804 | 0.56 | adopt (sound) | 30 (20–51.2) | no (z 0.14) |
| weeks 13-18 | 6,728 | 20 | n/a | n/a | +0.01% | 0.62 | 588 | 0.41 | not adopted (None) | 20 (20–60) | no (z 0.71) |
| weeks 7-12 | 8,986 | 51 | n/a | n/a | +0.00% | 0.23 | 285 | 0.93 | adopt (sound) | 51 (24–999) | no (z 0.93) |

Season by season (each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 45 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 42 | 55.4% → 55.2% | +0.00% | 0.07 |
| 2023 | 42 | 53.4% → 53.4% | -0.01% | -1.68 |
| 2024 | 42 | 53.8% → 53.8% | -0.01% | -0.54 |
| 2025 | 33 | 54.5% → 54.5% | +0.01% | 0.41 |
| 2026 | 24 | 55.2% → 55.2% | +0.00% | 0.10 |
| 2021–26 | | 54.3% → 54.3% (z -1.37) | -0.00% | -0.26 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 20 | 24 | 27 | 30 | 33 | 36 | 39 | 42 | 45 | 48 | 51 | 55 | 60 | 999 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | +0.00% (z 0.40) | +0.01% (z 0.65) | +0.00% (z 0.32) | +0.00% (z 0.48) | +0.00% (z 0.47) | -0.00% (z -0.09) | -0.01% (z -1.23) | +0.00% (z 0.30) | +0.00% (z 0.00) | -0.00% (z -0.22) | +0.00% (z 0.06) | +0.00% (z 0.29) | +0.00% (z 0.21) | +0.00% (z 0.21) |
| RB | +0.02% (z 0.97) | +0.02% (z 0.84) | +0.01% (z 0.66) | +0.01% (z 0.51) | +0.02% (z 0.99) | +0.01% (z 0.69) | -0.01% (z -1.21) | +0.01% (z 0.60) | +0.00% (z 0.00) | -0.00% (z -0.29) | +0.01% (z 0.54) | +0.02% (z 1.52) | +0.01% (z 1.49) | +0.01% (z 1.41) |
| WR | -0.00% (z -0.10) | -0.00% (z -0.20) | +0.00% (z 0.00) | -0.00% (z -0.17) | -0.00% (z -0.37) | -0.00% (z -0.16) | -0.00% (z -0.19) | +0.00% (z 0.45) | +0.00% (z 0.00) | -0.00% (z -0.07) | -0.00% (z -0.26) | -0.00% (z -0.64) | -0.00% (z -0.51) | -0.00% (z -0.35) |
| TE | -0.01% (z -0.55) | +0.01% (z 0.34) | -0.01% (z -0.28) | +0.01% (z 0.43) | +0.00% (z 0.10) | -0.02% (z -0.75) | -0.01% (z -0.67) | -0.01% (z -0.80) | +0.00% (z 0.00) | -0.00% (z -0.20) | -0.00% (z -0.27) | -0.01% (z -0.49) | -0.01% (z -0.76) | -0.01% (z -0.91) |

#### `model.RB_CORE_SHARE` (judged on RB rows): today 0.3

Outcome: **PASSES its own primary (DERIVED after the joint)**. Control difference 0.0; largest move of a number on the grid 0.83 points. Other positions' numbers at these picks: +0.00% (z 0.00, 16,410 rows).

Three readings: nested pick for 2027 **0.05** (picks by season [0.3, 0.05, 0.05, 0.05, 0.05, 0.05]); pooled optimum 0.0, 90% bootstrap interval [0.0, 0.6]; plateau centre 0.1.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 6,888 | 0.05 | 54.2% → 54.2% | -0.50 | +0.00% | 0.68 | 56 | 1.30 | adopt (sound) | 0.0 (0–0.6) | — |
| a 45+ pass game in his window or his team's | 6,725 | 0.05 | n/a | n/a | +0.00% | 0.53 | 55 | 1.22 | adopt (sound) | 0.0 (0–0.6) | no (z 0.00) |
| a teammate out (vacated > 0) | 2,804 | 0.05 | n/a | n/a | +0.00% | 0.78 | 45 | 0.77 | adopt (sound) | 0.0 (0–0.6) | no (z 0.00) |
| the rest | 4,704 | 0.05 | n/a | n/a | +0.00% | 0.13 | 32 | 0.80 | adopt with guard (sound), guard 2025 (z -2.12) | 0.0 (0–0.6) | no (z 0.00) |
| top 24/36/12 | 2,184 | 0.05 | n/a | n/a | +0.00% | 0.86 | 2 | -11.17 | not adopted (None) | 0.0 (0–0.6) | no (z 0.00) |
| weeks 1-6 | 2,182 | 0.6 | n/a | n/a | +0.00% | 0.21 | 245 | -0.49 | adopt (sound) | 0.6 (0–0.6) | no (z 0.49) |
| weeks 13-18 | 2,042 | 0.05 | n/a | n/a | -0.00% | -0.21 | 2 | -14.71 | not adopted (None) | 0.0 (0–0.6) | no (z 0.00) |
| weeks 7-12 | 2,664 | 0.05 | n/a | n/a | -0.00% | -0.79 | 31 | 1.09 | adopt (sound) | 0.0 (0–0.6) | no (z 0.00) |

Season by season (each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 0.3 | 53.2% → 53.2% | +0.00% | 0.00 |
| 2022 | 0.05 | 56.5% → 56.3% | -0.00% | -0.00 |
| 2023 | 0.05 | 52.4% → 52.3% | -0.00% | -0.01 |
| 2024 | 0.05 | 53.2% → 53.2% | +0.00% | 0.07 |
| 2025 | 0.05 | 55.6% → 55.6% | -0.00% | -1.08 |
| 2026 | 0.05 | 54.4% → 54.5% | +0.01% | 1.89 |
| 2021–26 | | 54.2% → 54.2% (z -0.50) | +0.00% | 0.68 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.0 | 0.05 | 0.1 | 0.15 | 0.2 | 0.25 | 0.3 | 0.35 | 0.4 | 0.5 | 0.6 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | +0.01% (z 1.39) | +0.01% (z 1.39) | +0.00% (z 1.68) | +0.00% (z 0.48) | +0.00% (z 0.32) | -0.00% (z -0.79) | +0.00% (z 0.00) | +0.00% (z 0.24) | +0.00% (z 0.40) | -0.01% (z -1.38) | -0.01% (z -0.54) |

#### `model.RANK_RATIO`: today 0.9

Outcome: **PASSES its own primary (DERIVED after the joint)**. Control difference 0.0; largest move of a number on the grid 0.69 points.

Three readings: nested pick for 2027 **0.5** (picks by season [0.9, 0.9, 0.9, 0.9, 0.9, 0.5]); pooled optimum 0.5, 90% bootstrap interval [0.0, 1.6]; plateau centre 0.7.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 0.5 | 54.3% → 54.3% | 2.02 | +0.00% | 0.37 | 0 | n/a | adopt (sound) | 0.5 (0–1.6) | — |
| RB | 6,888 | 0.9 | 54.2% → 54.2% | -1.35 | -0.00% | -0.65 | 2 | -0.14 | adopt (sound) | 0.9 (0–1.6) | no (z 0.29) |
| TE | 5,106 | 0.8 | 55.9% → 55.9% | 0.00 | -0.00% | -1.31 | 1 | n/a | not adopted (None) | 0.8 (0–1.6) | no (z 0.46) |
| WR | 11,304 | 1.6 | 54.2% → 54.2% | 0.87 | +0.00% | 0.88 | 77 | 0.30 | adopt (sound) | 1.6 (0–1.6) | no (z 0.28) |
| a 45+ pass game in his window or his team's | 23,113 | 0.5 | n/a | n/a | +0.00% | 0.29 | 0 | n/a | adopt (sound) | 0.5 (0–1.6) | no (z 0.00) |
| a teammate out (vacated > 0) | 9,168 | 0.4 | n/a | n/a | -0.00% | -0.46 | 0 | n/a | adopt (sound) | 0.0 (0–1.6) | no (z 0.15) |
| the rest | 16,746 | 1.6 | n/a | n/a | +0.00% | 0.00 | 55 | -1.14 | not adopted (None) | 1.6 (0.6–1.6) | no (z 0.34) |
| top 24/36/12 | 6,552 | 0.5 | n/a | n/a | -0.00% | -0.24 | 14 | -1.08 | not adopted (None) | 0.5 (0–1.1) | no (z 0.00) |
| weeks 1-6 | 7,584 | 1.6 | n/a | n/a | +0.00% | 0.33 | 465 | -0.65 | adopt (sound) | 1.6 (0.5–1.6) | no (z 0.66) |
| weeks 13-18 | 6,728 | 1.0 | n/a | n/a | +0.00% | 0.50 | 6 | -1.02 | not adopted (None) | 1.0 (0.5–1.6) | no (z 0.19) |
| weeks 7-12 | 8,986 | 0.9 | n/a | n/a | +0.00% | 0.00 | 0 | n/a | adopt (sound) | 0.9 (0–0.9) | no (z 1.21) |

Season by season (each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 0.9 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 0.9 | 55.4% → 55.4% | +0.00% | 0.00 |
| 2023 | 0.9 | 53.4% → 53.4% | +0.00% | 0.00 |
| 2024 | 0.9 | 53.8% → 53.8% | +0.00% | 0.00 |
| 2025 | 0.9 | 54.5% → 54.5% | +0.00% | 0.00 |
| 2026 | 0.5 | 55.2% → 55.3% | +0.00% | 0.34 |
| 2021–26 | | 54.3% → 54.3% (z 2.02) | +0.00% | 0.37 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.0 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 | 1.1 | 1.3 | 1.6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | +0.00% (z 0.09) | +0.00% (z 0.09) | +0.00% (z 0.09) | +0.00% (z 0.12) | -0.00% (z -0.12) | -0.00% (z -0.20) | -0.00% (z -0.71) | +0.00% (z 0.00) | -0.00% (z -0.47) | -0.00% (z -0.78) | -0.00% (z -1.30) | -0.00% (z -0.71) |
| RB | -0.00% (z -0.21) | -0.00% (z -0.21) | -0.00% (z -0.21) | -0.00% (z -0.21) | -0.00% (z -0.15) | -0.00% (z -0.19) | -0.00% (z -1.04) | +0.00% (z 0.00) | -0.00% (z -0.84) | -0.00% (z -0.91) | -0.01% (z -1.71) | -0.01% (z -1.29) |
| WR | +0.00% (z 0.52) | +0.00% (z 0.52) | +0.00% (z 0.52) | +0.00% (z 0.56) | +0.00% (z 0.13) | +0.00% (z 0.14) | -0.00% (z -0.13) | +0.00% (z 0.00) | +0.00% (z 0.57) | -0.00% (z -0.03) | +0.00% (z 0.17) | +0.00% (z 0.50) |
| TE | -0.00% (z -0.34) | -0.00% (z -0.34) | -0.00% (z -0.34) | -0.00% (z -0.34) | -0.00% (z -0.34) | -0.00% (z -0.42) | +0.00% (z 0.11) | +0.00% (z 0.00) | -0.00% (z -1.67) | -0.01% (z -1.36) | -0.01% (z -1.60) | -0.00% (z -0.56) |

#### `model.RB_INFLATED_JUMP` (judged on RB rows): today 0.1

Outcome: **PASSES its own primary (DERIVED after the joint)**. Control difference 0.0; largest move of a number on the grid 0.84 points. Other positions' numbers at these picks: +0.00% (z 0.00, 16,410 rows).

Three readings: nested pick for 2027 **0.3** (picks by season [0.1, 0.2, 0.2, 0.2, 0.2, 0.3]); pooled optimum 0.3, 90% bootstrap interval [0.05, 1.0]; plateau centre 0.125.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 6,888 | 0.3 | 54.2% → 54.2% | 0.00 | -0.00% | -0.28 | 67 | -1.00 | adopt (sound) | 0.3 (0.05–1) | — |
| a 45+ pass game in his window or his team's | 6,725 | 0.3 | n/a | n/a | +0.00% | 0.35 | 224 | 0.04 | adopt (sound) | 0.3 (0.05–1) | no (z 0.00) |
| a teammate out (vacated > 0) | 2,804 | 0.3 | n/a | n/a | +0.00% | 0.16 | 111 | 0.39 | adopt (sound) | 0.3 (0.05–1) | no (z 0.00) |
| the rest | 4,704 | 0.3 | n/a | n/a | -0.01% | -0.69 | 274 | -0.46 | adopt with guard (sound), guard 2026 (z -2.02) | 0.4 (0.025–1) | no (z 0.19) |
| top 24/36/12 | 2,184 | 0.2 | n/a | n/a | +0.00% | 1.00 | 11 | -0.72 | adopt (sound) | 0.2 (0.075–1) | no (z 0.08) |
| weeks 1-6 | 2,182 | 1.0 | n/a | n/a | +0.01% | 0.34 | 599 | -0.08 | adopt (sound) | 1.0 (0.05–1) | no (z 0.60) |
| weeks 13-18 | 2,042 | 0.2 | n/a | n/a | +0.01% | 1.17 | 10 | -0.02 | not adopted (None) | 0.2 (0.15–1) | no (z 0.09) |
| weeks 7-12 | 2,664 | 0.125 | n/a | n/a | -0.01% | -0.80 | 112 | -1.64 | not adopted (None) | 0.125 (0.05–0.5) | no (z 0.52) |

Season by season (each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 0.1 | 53.2% → 53.2% | +0.00% | 0.00 |
| 2022 | 0.2 | 56.5% → 56.2% | +0.01% | 0.71 |
| 2023 | 0.2 | 52.4% → 52.4% | +0.01% | 1.51 |
| 2024 | 0.2 | 53.2% → 53.4% | -0.01% | -1.13 |
| 2025 | 0.2 | 55.6% → 55.6% | +0.01% | 1.62 |
| 2026 | 0.3 | 54.4% → 54.6% | -0.02% | -1.76 |
| 2021–26 | | 54.2% → 54.2% (z 0.00) | -0.00% | -0.28 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 0.0 | 0.025 | 0.05 | 0.075 | 0.1 | 0.125 | 0.15 | 0.2 | 0.3 | 0.4 | 0.5 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | -0.00% (z -0.11) | +0.00% (z 0.38) | +0.00% (z 0.51) | +0.00% (z 0.09) | +0.00% (z 0.00) | +0.00% (z 1.06) | +0.00% (z 0.67) | +0.00% (z 0.97) | +0.00% (z 0.53) | -0.00% (z -0.23) | -0.01% (z -0.66) | -0.01% (z -0.60) |

#### `model.CORE_MIN_GAMES`: today 3

Outcome: **PASSES its own primary (DERIVED after the joint)**. Control difference 0.0; largest move of a number on the grid 0.51 points.

Three readings: nested pick for 2027 **4** (picks by season [3, 3, 4, 3, 3, 4]); pooled optimum 4, 90% bootstrap interval [2.0, 8.0]; plateau centre 4.0.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 23,298 | 4 | 54.3% → 54.3% | -0.24 | -0.00% | -0.44 | 19 | -0.12 | adopt (sound) | 4 (2–8) | — |
| RB | 6,888 | 4 | 54.2% → 54.2% | 0.00 | +0.00% | 0.95 | 5 | -0.01 | adopt (sound) | 4 (1–8) | no (z 0.00) |
| TE | 5,106 | 3 | 55.9% → 55.9% | -1.00 | -0.01% | -2.17 | 24 | -3.02 | not adopted (None) | 3 (2–8) | no (z 0.31) |
| WR | 11,304 | 8 | 54.2% → 54.2% | 0.78 | +0.00% | 0.49 | 108 | 0.41 | adopt (sound) | 8 (1–8) | no (z 0.18) |
| a 45+ pass game in his window or his team's | 23,113 | 4 | n/a | n/a | -0.00% | -0.44 | 19 | -0.12 | adopt (sound) | 4 (2–8) | no (z 0.00) |
| a teammate out (vacated > 0) | 9,168 | 4 | n/a | n/a | +0.00% | 0.32 | 37 | -1.52 | not adopted (None) | 4 (2–8) | no (z 0.00) |
| the rest | 16,746 | 8 | n/a | n/a | +0.00% | 0.51 | 594 | -0.24 | adopt (sound) | 8 (2–8) | no (z 0.53) |
| top 24/36/12 | 6,552 | 3 | n/a | n/a | +0.00% | 0.00 | 0 | n/a | adopt (sound) | 3 (1–8) | no (z 0.40) |
| weeks 1-6 | 7,584 | 8 | n/a | n/a | -0.00% | -0.68 | 352 | -0.52 | adopt (sound) | 8 (1–8) | no (z 0.20) |
| weeks 13-18 | 6,728 | 1 | n/a | n/a | +0.00% | 0.72 | 22 | 1.06 | not adopted (None) | 1 (1–8) | no (z 0.07) |
| weeks 7-12 | 8,986 | 3 | n/a | n/a | -0.00% | -1.44 | 1 | n/a | not adopted (None) | 3 (2–8) | no (z 0.93) |

Season by season (each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 3 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 3 | 55.4% → 55.4% | +0.00% | 0.00 |
| 2023 | 4 | 53.4% → 53.3% | -0.00% | -0.38 |
| 2024 | 3 | 53.8% → 53.8% | +0.00% | 0.00 |
| 2025 | 3 | 54.5% → 54.5% | +0.00% | 0.00 |
| 2026 | 4 | 55.2% → 55.3% | -0.00% | -0.16 |
| 2021–26 | | 54.3% → 54.3% (z -0.24) | -0.00% | -0.44 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 1 | 2 | 3 | 4 | 5 | 6 | 8 |
|---|---|---|---|---|---|---|---|
| ALL | -0.00% (z -0.61) | -0.00% (z -0.13) | +0.00% (z 0.00) | +0.00% (z 0.56) | -0.00% (z -0.17) | -0.00% (z -0.40) | -0.00% (z -0.18) |
| RB | -0.00% (z -0.50) | -0.00% (z -0.66) | +0.00% (z 0.00) | +0.00% (z 0.74) | +0.00% (z 0.21) | -0.00% (z -0.19) | -0.00% (z -0.45) |
| WR | +0.00% (z 0.56) | +0.00% (z 1.23) | +0.00% (z 0.00) | +0.00% (z 0.81) | -0.00% (z -0.05) | -0.00% (z -0.32) | +0.00% (z 0.39) |
| TE | -0.01% (z -1.23) | -0.00% (z -0.54) | +0.00% (z 0.00) | -0.00% (z -0.30) | -0.00% (z -0.40) | -0.00% (z -0.14) | -0.01% (z -0.38) |

#### `own_model.USAGE_HL` RB: today 6

Outcome: **PASSES its own primary (DERIVED after the joint)**. Control difference 0.0; largest move of a number on the grid 1.94 points.

Three readings: nested pick for 2027 **1000** (picks by season [6, 2, 1000, 1000, 96, 1000]); pooled optimum 1000, 90% bootstrap interval [2.0, 1000.0]; plateau centre 5.0.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 6,888 | 1000 | 54.2% → 54.1% | -0.33 | -0.00% | -0.13 | 2,277 | -0.28 | adopt (sound) | 1000 (2–1000) | — |
| a 45+ pass game in his window or his team's | 6,725 | 1000 | n/a | n/a | -0.01% | -0.24 | 2,241 | -0.40 | adopt (sound) | 1000 (2–1000) | no (z 0.00) |
| a teammate out (vacated > 0) | 2,804 | 96 | n/a | n/a | -0.01% | -0.15 | 820 | -0.36 | adopt (sound) | 1000 (2–1000) | no (z 0.00) |
| the rest | 4,704 | 2 | n/a | n/a | -0.01% | -0.18 | 1,587 | -0.26 | adopt with guard (sound), guard 2024 (z -2.36) | 2 (2–1000) | no (z 0.65) |
| top 24/36/12 | 2,184 | 10 | n/a | n/a | +0.01% | 0.41 | 548 | 0.08 | adopt (sound) | 10 (6–1000) | no (z 0.20) |
| weeks 1-6 | 2,182 | 24 | n/a | n/a | +0.06% | 1.61 | 659 | 1.61 | adopt (sound) | 24 (2–1000) | no (z 0.19) |
| weeks 13-18 | 2,042 | 4 | n/a | n/a | -0.02% | -0.35 | 195 | -0.48 | not adopted (None) | 4 (4–1000) | no (z 1.24) |
| weeks 7-12 | 2,664 | 96 | n/a | n/a | +0.03% | 0.67 | 876 | 0.64 | adopt (sound) | 96 (2–1000) | no (z 0.93) |

Season by season (each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 6 | 53.2% → 53.2% | +0.00% | 0.00 |
| 2022 | 2 | 56.5% → 55.8% | -0.00% | -0.04 |
| 2023 | 1000 | 52.4% → 52.7% | +0.15% | 2.02 |
| 2024 | 1000 | 53.2% → 52.9% | -0.19% | -2.00 |
| 2025 | 96 | 55.6% → 56.0% | -0.01% | -0.13 |
| 2026 | 1000 | 54.4% → 54.6% | +0.03% | 0.80 |
| 2021–26 | | 54.2% → 54.1% (z -0.33) | -0.00% | -0.13 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 10 | 1000 | 12 | 16 | 2 | 24 | 3 | 32 | 4 | 48 | 5 | 6 | 8 | 96 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | +0.00% (z 0.15) | +0.04% (z 1.06) | -0.00% (z -0.04) | +0.01% (z 0.40) | -0.03% (z -0.54) | +0.00% (z 0.14) | -0.02% (z -0.48) | +0.01% (z 0.45) | +0.00% (z 0.13) | +0.02% (z 0.78) | +0.01% (z 0.45) | +0.00% (z 0.00) | -0.01% (z -0.98) | +0.03% (z 1.07) |

#### `own_model.USAGE_HL` TE: today 6

Outcome: **MEASURED-STANDS: the nested pick for 2027 is today's value**. Control difference 0.0; largest move of a number on the grid 1.94 points.

Three readings: nested pick for 2027 **6** (picks by season [6, 2, 12, 10, 8, 6]); pooled optimum 6, 90% bootstrap interval [2.0, 10.0]; plateau centre 4.0.

| Cell | Rows | Pick 2027 | Pick-right, close pairs | Pick-right z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Pooled optimum (90%) | Own value? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 5,106 | 6 | 55.9% → 55.4% | -3.66 | -0.07% | -2.90 | 637 | -2.64 | not adopted (None) | 6 (2–10) | — |
| a 45+ pass game in his window or his team's | 5,099 | 6 | n/a | n/a | -0.07% | -2.90 | 637 | -2.64 | not adopted (None) | 6 (2–10) | no (z 0.00) |
| a teammate out (vacated > 0) | 1,944 | 10 | n/a | n/a | -0.06% | -1.19 | 455 | -1.34 | not adopted (None) | 2 (2–12.2) | no (z 0.11) |
| the rest | 4,014 | 6 | n/a | n/a | -0.05% | -1.80 | 387 | -1.62 | not adopted (None) | 6 (2–24.4) | no (z 0.00) |
| top 24/36/12 | 1,092 | 6 | n/a | n/a | -0.06% | -1.74 | 218 | -1.58 | not adopted (None) | 6 (2–48) | no (z 0.00) |
| weeks 1-6 | 1,687 | 12 | n/a | n/a | +0.03% | 1.51 | 151 | 1.62 | adopt (sound) | 12 (2–32) | no (z 1.48) |
| weeks 13-18 | 1,435 | 6 | n/a | n/a | -0.12% | -1.61 | 320 | -1.32 | not adopted (None) | 2 (2–12.2) | no (z 0.00) |
| weeks 7-12 | 1,984 | 6 | n/a | n/a | -0.09% | -1.99 | 226 | -1.94 | not adopted (None) | 5 (2–1000) | no (z 0.01) |

Season by season (each season scored at the value picked on the seasons before it):

| Season | Value used | Pick-right, close pairs | Miss size change | z |
|---|---|---|---|---|
| 2021 | 6 | 52.3% → 52.3% | +0.00% | 0.00 |
| 2022 | 2 | 52.3% → 50.7% | -0.21% | -1.76 |
| 2023 | 12 | 58.6% → 58.4% | -0.02% | -0.58 |
| 2024 | 10 | 56.8% → 56.0% | -0.06% | -1.37 |
| 2025 | 8 | 59.0% → 58.5% | -0.15% | -1.93 |
| 2026 | 6 | 54.6% → 54.6% | +0.00% | 0.00 |
| 2021–26 | | 55.9% → 55.4% (z -3.66) | -0.07% | -2.90 |

The curve (each value against today's, whole history at that value; miss size change, + = smaller miss):

| Value | 10 | 1000 | 12 | 16 | 2 | 24 | 3 | 32 | 4 | 48 | 5 | 6 | 8 | 96 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL | -0.02% (z -1.22) | -0.07% (z -1.81) | -0.04% (z -1.61) | -0.07% (z -2.15) | -0.03% (z -0.74) | -0.08% (z -2.29) | -0.05% (z -1.43) | -0.06% (z -1.67) | -0.04% (z -1.64) | -0.07% (z -1.85) | -0.02% (z -1.13) | +0.00% (z 0.00) | -0.02% (z -1.21) | -0.07% (z -1.89) |

#### `model.BIG_FAVOURITE`, rule 2's depth flag (F2): today 7.0

Outcome: **PASSES its own primary (DERIVED; a display sign, no joint)**. 0 and 1 flag the same rows (no stored spread lies between), so the tie goes to 1, the value nearer today's; 1 = any favourite, the natural bound. The flagged hit rate is within about a point of the candidates' own at every cut.

| Cell | Candidate rows | Their hit rate | Pick 2027 | Extra hits a row against today's cut | z | Rows whose flag changes | their z | Verdict | Pooled optimum (90%) |
|---|---|---|---|---|---|---|---|---|---|
| ALL | 9,400 | 50.8% | 1.0 | +0.0025 | 0.93 | 2,112 | 0.78 | adopt (sound) | 0.0 (0–10) |
| WR | 6,680 | 51.7% | 1.0 | +0.0061 | 1.79 | 1,847 | 1.69 | adopt (sound) | 0.0 (0–5) |
| TE | 2,720 | 48.6% | 7.0 | -0.0045 | -1.38 | 292 | -1.36 | not adopted (None) | 7.0 (0–12) |

By cut (all candidates 2021–26): flagged rows, their hit rate, lift over the candidates' rate, extra hits a row; then flagged (hit rate) by season.

| Cut | Flagged | Hit rate | Lift | Extra hits a row | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 4,662 | 51.7% | 1.02 | +0.0046 | 865 (53%) | 828 (51%) | 807 (52%) | 784 (51%) | 838 (51%) | 540 (53%) |
| 1.0 | 4,662 | 51.7% | 1.02 | +0.0046 | 865 (53%) | 828 (51%) | 807 (52%) | 784 (51%) | 838 (51%) | 540 (53%) |
| 10.0 | 564 | 51.2% | 1.01 | +0.0002 | 172 (53%) | 113 (47%) | 79 (53%) | 48 (46%) | 97 (58%) | 55 (46%) |
| 12.0 | 284 | 48.2% | 0.95 | -0.0008 | 70 (47%) | 45 (40%) | 50 (50%) | 28 (39%) | 66 (56%) | 25 (52%) |
| 14.0 | 146 | 46.6% | 0.92 | -0.0007 | 37 (43%) | 32 (41%) | 25 (52%) | 15 (33%) | 28 (61%) | 9 (44%) |
| 2.0 | 4,202 | 51.5% | 1.01 | +0.0034 | 799 (52%) | 720 (52%) | 734 (51%) | 715 (52%) | 743 (51%) | 491 (52%) |
| 2.5 | 4,104 | 51.4% | 1.01 | +0.0029 | 777 (52%) | 703 (52%) | 695 (50%) | 695 (52%) | 743 (51%) | 491 (52%) |
| 3.0 | 3,589 | 51.2% | 1.01 | +0.0017 | 704 (53%) | 613 (51%) | 598 (49%) | 607 (51%) | 631 (51%) | 436 (53%) |
| 3.5 | 2,914 | 51.5% | 1.01 | +0.0023 | 587 (52%) | 474 (52%) | 457 (51%) | 487 (50%) | 559 (51%) | 350 (52%) |
| 4.0 | 2,448 | 51.3% | 1.01 | +0.0013 | 521 (53%) | 405 (52%) | 375 (50%) | 425 (50%) | 443 (52%) | 279 (50%) |
| 5.0 | 2,056 | 51.6% | 1.01 | +0.0017 | 461 (54%) | 326 (52%) | 310 (50%) | 349 (50%) | 393 (52%) | 217 (52%) |
| 6.0 | 1,759 | 51.3% | 1.01 | +0.0010 | 413 (54%) | 273 (52%) | 261 (50%) | 296 (49%) | 317 (50%) | 199 (52%) |
| 7.0 | 1,318 | 51.0% | 1.00 | +0.0003 | 345 (53%) | 213 (51%) | 199 (49%) | 170 (48%) | 254 (51%) | 137 (50%) |
| 8.0 | 831 | 50.4% | 0.99 | -0.0003 | 234 (53%) | 154 (49%) | 134 (51%) | 89 (47%) | 128 (52%) | 92 (49%) |
| 9.0 | 678 | 50.0% | 0.98 | -0.0006 | 193 (52%) | 124 (48%) | 117 (50%) | 73 (45%) | 105 (56%) | 66 (44%) |

| Season | Cut used | Extra hits a row against today's | z |
|---|---|---|---|
| 2021 | 7.0 | +0.0000 | 0.00 |
| 2022 | 3.0 | -0.0015 | -0.27 |
| 2023 | 5.0 | -0.0003 | -0.10 |
| 2024 | 1.0 | +0.0055 | 0.66 |
| 2025 | 1.0 | +0.0005 | 0.06 |
| 2026 | 1.0 | +0.0108 | 1.13 |

#### `own_model.LEVEL_PPO_PRIOR` (F4: om_ppo added to the Base inputs)

Outcome: **MOOT: nothing served reads the field, and added to the Base inputs it earns no place at any grid value**.

| Position | Rows | Added input at today's value against plain Base | z | Nested pick 2027 | Nested path against today's value | z | Largest move between grid values | Pooled optimum (90%) |
|---|---|---|---|---|---|---|---|---|
| RB | 6,888 | -0.03% | -1.21 | 2.0 | -0.02% | -2.41 | 1.802 pts | 2.0 (0.25–3) |
| WR | 11,304 | +0.01% | 0.31 | 2.0 | +0.00% | 0.05 | 1.188 pts | 3.0 (0.25–3) |
| TE | 5,106 | -0.01% | -0.45 | 0.25 | +0.01% | 0.56 | 1.682 pts | 0.25 (0.25–3) |

RB curve (against today's value): 0.25: -0.00%, 0.5: +0.00%, 0.75: +0.00%, 1.0: +0.00%, 1.25: +0.00%, 1.5: +0.00%, 2.0: +0.00%, 3.0: +0.00%

WR curve (against today's value): 0.25: -0.01%, 0.5: -0.01%, 0.75: -0.00%, 1.0: +0.00%, 1.25: +0.00%, 1.5: +0.00%, 2.0: +0.00%, 3.0: +0.00%

TE curve (against today's value): 0.25: +0.03%, 0.5: +0.03%, 0.75: +0.02%, 1.0: +0.00%, 1.25: -0.02%, 1.5: -0.02%, 2.0: -0.02%, 3.0: -0.01%

#### `own_model.LEVEL_TOP` (F4: om_top added to the Base inputs)

Outcome: **MOOT: nothing served reads the field, and added to the Base inputs it earns no place at any grid value**.

| Position | Rows | Added input at today's value against plain Base | z | Nested pick 2027 | Nested path against today's value | z | Largest move between grid values | Pooled optimum (90%) |
|---|---|---|---|---|---|---|---|---|
| RB | 6,888 | -0.06% | -1.32 | 0.6 | -0.01% | -0.37 | 2.448 pts | 0.6 (0.6–1.4) |
| WR | 11,304 | +0.03% | 0.61 | 1.0 | -0.02% | -1.01 | 2.591 pts | 1.1 (0.6–1.2) |
| TE | 5,106 | -0.03% | -0.50 | 1.4 | +0.02% | 0.28 | 3.201 pts | 1.4 (0.6–1.4) |

RB curve (against today's value): 0.6: +0.02%, 0.7: +0.02%, 0.8: +0.01%, 0.9: +0.00%, 1.0: +0.00%, 1.1: -0.00%, 1.2: +0.01%, 1.4: +0.02%

WR curve (against today's value): 0.6: -0.01%, 0.7: -0.00%, 0.8: -0.00%, 0.9: -0.00%, 1.0: +0.00%, 1.1: -0.00%, 1.2: -0.02%, 1.4: -0.07%

TE curve (against today's value): 0.6: -0.01%, 0.7: -0.01%, 0.8: -0.01%, 0.9: -0.00%, 1.0: +0.00%, 1.1: +0.01%, 1.2: +0.02%, 1.4: +0.05%

#### `own_model.BRK_K` (F4: kr_brk + kr_yaco added to the Base inputs)

Outcome: **MOOT: nothing served reads the field, and added to the Base inputs it earns no place at any grid value**.

| Position | Rows | Added input at today's value against plain Base | z | Nested pick 2027 | Nested path against today's value | z | Largest move between grid values | Pooled optimum (90%) |
|---|---|---|---|---|---|---|---|---|
| RB | 6,888 | -0.00% | -1.12 | 60.0 | +0.00% | 0.00 | 0.000 pts | 10.0 (10–10) |

RB curve (against today's value): 10.0: +0.00%, 120.0: +0.00%, 180.0: +0.00%, 20.0: +0.00%, 300.0: +0.00%, 40.0: +0.00%, 60.0: +0.00%, 90.0: +0.00%

#### c_joint_CALL (groups A, B, C)

Settings by season: `{"2021": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.3, "model.RB_INFLATED_JUMP": 0.1, "model.SHARE_WEIGHTS.shape": 0.657, "model.TEAM_WINDOW": 5, "own_model.KAL_RATIOS": 0.02, "own_model.TREND.form": 0.3, "own_model.USAGE_HL.RB": 6, "rule1.MATCHUP_CAP": 0.1}, "2022": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 2, "rule1.MATCHUP_CAP": 0.0}, "2023": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.3}, "2024": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.03, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.5}, "2025": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.05, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 96, "rule1.MATCHUP_CAP": 0.3}, "2026": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.0}}`

| Cell | Pick-right, close pairs | z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Passes |
|---|---|---|---|---|---|---|---|---|
| ALL | 54.3% → 54.2% | -1.19 | +0.01% | 0.42 | 10,800 | 0.58 | adopt (sound) | False |
| RB | 54.2% → 53.9% | -1.56 | -0.01% | -0.14 | 4,080 | -0.11 | adopt (sound) | False |
| WR | 54.2% → 54.2% | 0.28 | +0.02% | 1.01 | 4,319 | 1.10 | adopt (sound) | True |
| TE | 55.9% → 55.4% | -1.32 | +0.00% | 0.04 | 2,401 | 0.13 | adopt (sound) | False |

| Season | Pick-right | Miss size change | z |
|---|---|---|---|
| 2021 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 55.4% → 55.1% | +0.07% | 1.13 |
| 2023 | 53.4% → 53.1% | +0.05% | 0.84 |
| 2024 | 53.8% → 53.8% | +0.02% | 0.33 |
| 2025 | 54.5% → 54.5% | -0.09% | -1.49 |
| 2026 | 55.2% → 55.2% | +0.01% | 0.26 |

#### c_joint_CFIX (groups A, B, C)

Settings by season: `{"2021": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.0}, "2022": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.0}, "2023": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.0}, "2024": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.0}, "2025": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.0}, "2026": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.0}}`

| Cell | Pick-right, close pairs | z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Passes |
|---|---|---|---|---|---|---|---|---|
| ALL | 54.3% → 54.3% | -0.04 | +0.04% | 1.76 | 11,834 | 1.85 | adopt (sound) | True |
| RB | 54.2% → 54.2% | -0.04 | +0.06% | 1.21 | 4,866 | 1.30 | adopt (sound) | True |
| WR | 54.2% → 54.2% | 0.49 | +0.04% | 1.65 | 4,543 | 1.52 | adopt (sound) | True |
| TE | 55.9% → 55.5% | -1.65 | -0.01% | -0.18 | 2,425 | 0.00 | adopt (sound) | False |

| Season | Pick-right | Miss size change | z |
|---|---|---|---|
| 2021 | 53.9% → 53.5% | +0.06% | 0.95 |
| 2022 | 55.4% → 55.6% | +0.10% | 1.76 |
| 2023 | 53.4% → 53.4% | +0.04% | 1.00 |
| 2024 | 53.8% → 54.0% | -0.02% | -0.53 |
| 2025 | 54.5% → 54.6% | +0.02% | 0.52 |
| 2026 | 55.2% → 55.2% | +0.02% | 0.39 |

#### c_joint_CJ (groups C)

Settings by season: `{"2021": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.3, "model.RB_INFLATED_JUMP": 0.1, "own_model.USAGE_HL.RB": 6}, "2022": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "own_model.USAGE_HL.RB": 2}, "2023": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "own_model.USAGE_HL.RB": 1000}, "2024": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "own_model.USAGE_HL.RB": 1000}, "2025": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "own_model.USAGE_HL.RB": 96}, "2026": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "own_model.USAGE_HL.RB": 1000}}`

| Cell | Pick-right, close pairs | z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Passes |
|---|---|---|---|---|---|---|---|---|
| ALL | 54.3% → 54.3% | -0.24 | -0.00% | -0.52 | 2,540 | -0.34 | adopt with guard (sound), guard 2024 (z -2.15) | True |
| RB | 54.2% → 54.2% | 0.09 | -0.01% | -0.39 | 2,324 | -0.26 | adopt with guard (sound), guard 2024 (z -2.19) | True |
| WR | 54.2% → 54.2% | -0.21 | -0.00% | -0.36 | 191 | -0.20 | adopt (sound) | True |
| TE | 55.9% → 55.8% | -1.62 | -0.00% | -0.64 | 25 | -1.35 | not adopted (None) | False |

| Season | Pick-right | Miss size change | z |
|---|---|---|---|
| 2021 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 55.4% → 55.3% | -0.01% | -0.17 |
| 2023 | 53.4% → 53.4% | +0.04% | 1.87 |
| 2024 | 53.8% → 53.7% | -0.06% | -2.15 |
| 2025 | 54.5% → 54.6% | -0.00% | -0.13 |
| 2026 | 55.2% → 55.4% | -0.00% | -0.01 |

#### c_joint_CLOOA (groups B, C)

Settings by season: `{"2021": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.3, "model.RB_INFLATED_JUMP": 0.1, "model.SHARE_WEIGHTS.shape": 0.657, "model.TEAM_WINDOW": 5, "own_model.USAGE_HL.RB": 6, "rule1.MATCHUP_CAP": 0.1}, "2022": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "own_model.USAGE_HL.RB": 2, "rule1.MATCHUP_CAP": 0.0}, "2023": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.3}, "2024": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.5}, "2025": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.USAGE_HL.RB": 96, "rule1.MATCHUP_CAP": 0.3}, "2026": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.USAGE_HL.RB": 1000, "rule1.MATCHUP_CAP": 0.0}}`

| Cell | Pick-right, close pairs | z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Passes |
|---|---|---|---|---|---|---|---|---|
| ALL | 54.3% → 54.3% | -0.68 | +0.00% | 0.18 | 10,276 | 0.32 | adopt (sound) | True |
| RB | 54.2% → 54.0% | -0.70 | -0.00% | -0.10 | 3,890 | -0.20 | adopt (sound) | True |
| WR | 54.2% → 54.2% | 0.35 | +0.01% | 0.54 | 3,985 | 0.80 | adopt (sound) | True |
| TE | 55.9% → 55.4% | -1.32 | +0.00% | 0.04 | 2,401 | 0.13 | adopt (sound) | False |

| Season | Pick-right | Miss size change | z |
|---|---|---|---|
| 2021 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 55.4% → 55.1% | +0.03% | 0.55 |
| 2023 | 53.4% → 53.2% | +0.06% | 1.12 |
| 2024 | 53.8% → 53.9% | +0.02% | 0.32 |
| 2025 | 54.5% → 54.5% | -0.08% | -1.40 |
| 2026 | 55.2% → 55.2% | -0.00% | -0.02 |

#### c_joint_CLOOB (groups A, C)

Settings by season: `{"2021": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.3, "model.RB_INFLATED_JUMP": 0.1, "own_model.KAL_RATIOS": 0.02, "own_model.TREND.form": 0.3, "own_model.USAGE_HL.RB": 6}, "2022": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 2}, "2023": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000}, "2024": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "own_model.KAL_RATIOS": 0.03, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000}, "2025": {"model.CORE_MIN_GAMES": 3, "model.RANK_RATIO": 0.9, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.2, "own_model.KAL_RATIOS": 0.05, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 96}, "2026": {"model.CORE_MIN_GAMES": 4, "model.RANK_RATIO": 0.5, "model.RB_CORE_SHARE": 0.05, "model.RB_INFLATED_JUMP": 0.3, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "own_model.USAGE_HL.RB": 1000}}`

| Cell | Pick-right, close pairs | z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Passes |
|---|---|---|---|---|---|---|---|---|
| ALL | 54.3% → 54.3% | 0.13 | +0.00% | 0.20 | 4,454 | 0.10 | adopt (sound) | True |
| RB | 54.2% → 54.2% | 0.04 | -0.01% | -0.42 | 3,152 | -0.44 | adopt (sound) | True |
| WR | 54.2% → 54.2% | 0.39 | +0.01% | 1.26 | 1,277 | 1.14 | adopt (sound) | True |
| TE | 55.9% → 55.8% | -1.62 | -0.00% | -0.64 | 25 | -1.35 | not adopted (None) | False |

| Season | Pick-right | Miss size change | z |
|---|---|---|---|
| 2021 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 55.4% → 55.4% | +0.04% | 0.82 |
| 2023 | 53.4% → 53.4% | +0.04% | 1.19 |
| 2024 | 53.8% → 53.8% | -0.06% | -1.89 |
| 2025 | 54.5% → 54.5% | -0.01% | -0.31 |
| 2026 | 55.2% → 55.4% | +0.01% | 0.51 |

#### c_joint_CLOOC (groups A, B)

Settings by season: `{"2021": {"model.SHARE_WEIGHTS.shape": 0.657, "model.TEAM_WINDOW": 5, "own_model.KAL_RATIOS": 0.02, "own_model.TREND.form": 0.3, "rule1.MATCHUP_CAP": 0.1}, "2022": {"model.SHARE_WEIGHTS.shape": 1.2, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "rule1.MATCHUP_CAP": 0.0}, "2023": {"model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "rule1.MATCHUP_CAP": 0.3}, "2024": {"model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.03, "own_model.TREND.form": 0.2, "rule1.MATCHUP_CAP": 0.5}, "2025": {"model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.05, "own_model.TREND.form": 0.2, "rule1.MATCHUP_CAP": 0.3}, "2026": {"model.SHARE_WEIGHTS.shape": 1.3, "model.TEAM_WINDOW": 1, "own_model.KAL_RATIOS": 0.04, "own_model.TREND.form": 0.2, "rule1.MATCHUP_CAP": 0.0}}`

| Cell | Pick-right, close pairs | z | Miss size change | z | Rows moved 0.05+ | their z | Verdict | Passes |
|---|---|---|---|---|---|---|---|---|
| ALL | 54.3% → 54.3% | -0.82 | +0.01% | 0.66 | 10,672 | 0.76 | adopt (sound) | True |
| RB | 54.2% → 54.0% | -0.95 | -0.00% | -0.06 | 3,915 | -0.03 | adopt (sound) | True |
| WR | 54.2% → 54.2% | 0.14 | +0.03% | 1.18 | 4,346 | 1.18 | adopt (sound) | True |
| TE | 55.9% → 55.5% | -1.19 | +0.01% | 0.12 | 2,411 | 0.17 | adopt (sound) | False |

| Season | Pick-right | Miss size change | z |
|---|---|---|---|
| 2021 | 53.9% → 53.9% | +0.00% | 0.00 |
| 2022 | 55.4% → 55.4% | +0.07% | 1.45 |
| 2023 | 53.4% → 53.2% | +0.01% | 0.20 |
| 2024 | 53.8% → 53.9% | +0.07% | 1.25 |
| 2025 | 54.5% → 54.3% | -0.09% | -1.50 |
| 2026 | 55.2% → 55.1% | +0.02% | 0.37 |

## The whole switch: `key_role.joint_all`

The registered primary, run once: every DERIVED value that moves a served number, all three groups together, each test season at that season's own nested picks, one Base walk per season with those values on every row (matrix side rebuilt with groups B and C set together, as group B's note asked; own_model side re-made in memory). In the set: group A's Kalman ratio and `TREND.form`; group B's weight shape, team window and matchup cap; group C's four rule 3 values and RB half-life. Not in it: `returns.LEAD` and `returns.INFLATED` (they move the fill-in's later-weeks number, not a Base row; `joint_A` scored them on their own rows) and the three display signs (`SNAP_STEP`, `SHARE_STEP`, `BIG_FAVOURITE`).

| Run | Miss size change (2021–26, then rows moved, then each season's z) | Pick-right, close pairs | By position | Result |
|---|---|---|---|---|
| `joint_all` primary (nested picks) | +0.01% (z 0.42); rows moved 10,800 (z 0.58); seasons z 0.00, 1.13, 0.84, 0.33, −1.49, 0.26 | 54.34% → 54.23% (z −1.19) | RB 54.2% → 53.9% (z −1.56), miss -0.01% (z −0.14); WR 54.2% → 54.2% (z 0.28), miss +0.02% (z 1.01); TE 55.9% → 55.4% (z −1.32), miss +0.00% (z 0.04) | **FAILS** |
| the final 2027 values on every season (diagnostic, in-sample) | +0.04% (z 1.76); rows moved 11,834 (z 1.85); seasons z 0.95, 1.76, 1.00, −0.53, 0.52, 0.39 | 54.34% → 54.33% (z −0.04) | RB 54.2% → 54.2% (z −0.04), miss +0.06% (z 1.21); WR 54.2% → 54.2% (z 0.49), miss +0.04% (z 1.65); TE 55.9% → 55.5% (z −1.65), miss -0.01% (z −0.18) | passes |
| `joint_C` (group C alone) | −0.00% (z −0.52); rows moved 2,540 (z −0.34); seasons z 0.00, −0.17, 1.87, −2.15, −0.13, −0.01 | 54.34% → 54.32% (z −0.24) | RB 54.2% → 54.2% (z 0.09), miss -0.01% (z −0.39); WR 54.2% → 54.2% (z −0.21), miss -0.00% (z −0.36); TE 55.9% → 55.8% (z −1.62), miss -0.00% (z −0.64) | passes, with a 2024 season guard (z −2.15) |

Leave one group out (registered diagnostics, run because the primary failed):

| Left out | Miss size change | Pick-right, close pairs | Passes |
|---|---|---|---|
| group A | +0.00% (z 0.18); rows moved 10,276 (z 0.32); seasons z 0.00, 0.55, 1.12, 0.32, −1.40, −0.02 | 54.34% → 54.28% (z −0.68) | True |
| group B | +0.00% (z 0.20); rows moved 4,454 (z 0.10); seasons z 0.00, 0.82, 1.19, −1.89, −0.31, 0.51 | 54.34% → 54.34% (z 0.13) | True |
| group C | +0.01% (z 0.66); rows moved 10,672 (z 0.76); seasons z 0.00, 1.45, 0.20, 1.25, −1.50, 0.37 | 54.34% → 54.26% (z −0.82) | True |

**Reading.** The miss size is level (+0.01%), but the three flat sets together cost close-pair pick-right 0.10 points (z −1.19), under the −1 bar, so the set did not pass together. Each leave-one-group-out run passes. Leaving **group B** out recovers the most (pick-right back to 54.34%, z +0.13), so group B (the weight shape, team window 1 and matchup cap 0) is the group to leave out. TE is the weak spot in every run that holds group B (55.9% → 55.4%). The final 2027 values on every season pass, but that run is in-sample and is not the verdict.

**The switch stays OFF either way** (`ON = False`); a switch-on is the owner's word. Group B's three names are in `derived_keyrole.HELD`, so they keep today's value even if `ON` is set (added in review).

## What a switch-on needs (all groups)
- **`FIELDS_VERSION` bump, `data/training` repack, Base refit, Blend rebuild on `blend-train`:** `model.SHARE_WEIGHTS`, `model.TEAM_WINDOW`, the matchup cap (group B); `model.RB_CORE_SHARE`, `model.RANK_RATIO`, `model.RB_INFLATED_JUMP`, `model.CORE_MIN_GAMES` (group C). They move `vol`, `exp_targets` and the fields built on them, which Base and the Blend both read. The served Blend number was not scored in this project.
- **The same, plus the reader wired in `scripts/own_model.py` by the integrator:** Kalman ratio 0.04, `TREND.form` 0.20 (group A), `USAGE_HL` RB 1000 (group C).
- **`data/returns_params.json` "lam" refitted with the switch on; nothing else:** `returns.LEAD`, `returns.INFLATED`.
- **No stored field, no rebuild:** `spikes.SNAP_STEP`, `spikes.SHARE_STEP` (but `spikes.RATE` re-measured first), `model.BIG_FAVOURITE`.
- **Season guards proposed, not written to `data/season_guard.json`:** `returns.LEAD` RB 2021 (z −2.12); `spikes.SHARE_STEP` WR 2023 and TE 2023; group C's set (`joint_C`) 2024 (z −2.15, from the RB half-life).
- **Rule wording.** Rule 1 ("capped ±10%", "opponent's last 5"), rule 2 ("favoured by 7+") and rule 3 in `CLAUDE.md` would change with a switch-on; nothing was edited.
- **One switch, group B held.** `ON` turns on every wired value except the three in `derived_keyrole.HELD` (group B: the whole-switch test failed with them in). To switch on a smaller part (the returns gates are the only values with a measured gain: +4.01%, z 6.5), add the other names to `HELD` first.

## Review (project manager) and the fresh checker's gap

**What the review checked.** The registry (72 registrations, 36 primaries, every one with a result, none unregistered; the registration commit 354d4b41 is dated 28 Dec 19:25 UTC (21:25 SAST) and the first walk file 19:35 UTC); the verdict code (`a_common.nested` calls `protocol.verdict` with `protocol.selection_seasons`); the switch (`ON = False`; no line in `reports/owner_decisions.jsonl` on the worktree, `origin/main` or `origin/claude/derive-constants` names this job, so off is right); the don't-touch list (clean); the tests with numpy hidden.

**The checker's one gap: the group B and C Base walks were not reproduced.** Answered in three parts, all without `--record` (the registry is unchanged):

1. *The three joints, rebuilt from raw into a scratch folder* (`matrix.week_rows` re-run for every week 2020-26 under each season's settings, columns, one Base walk per season, the registered score; the worker's stored walks were not read, only the control walk and its row file, which the checker had already reproduced fresh: identical on every RB, TE and 2021-25 WR row, 2026 WR differing by up to 0.36 points on 1,019 rows because three 2026 rows arrived after the worker's run):

| Run | Recorded | Re-run from raw |
|---|---|---|
| `joint_all` (whole switch) | +0.01% (z 0.42); rows moved 10,800 (z 0.58); seasons z 0, 1.13, 0.84, 0.33, −1.49, 0.26; pick-right 54.34% → 54.23% (z −1.19): fails | the same in every figure: fails |
| `joint_C` | −0.00% (z −0.52); rows moved 2,540 (z −0.34); 2024 z −2.15; pick-right z −0.24: passes with a 2024 guard | the same in every figure |
| `joint_B` | +0.01% (z 0.45); rows moved 9,968 (z 0.63); seasons z 0, 0.73, 0.40, 1.32, −1.28, 0.06; pick-right z −0.3; TE alone z −1.2: passes | the same in every figure |

2. *Twelve single values re-walked from raw and compared with the worker's stored walk, row by row:* the three group B passers (shape 1.2, team window 1, cap 0), three group B picks that failed (`HEALTHY_REL` 0.7, `PREV_SEASON_FACTOR` 0, `ALLOWED_K` 50), the four rule 3 passers (core share 0.05, rank ratio 0.5, jump 0.30, core games 4) and two rule 3 picks that failed (`NOISE_WEIGHT` 1.0, `BIG_PASS_GAME` 24). Eleven are identical to the stored walk on all 23,298 rows (largest difference 0.0), as are all 18 joint walks of part 1. **One differs: `HEALTHY_REL` 0.7, on 702 RB rows of 2026 only (up to 0.31 points);** the 2020-25 row changes are identical and the 2026 ones are not. Cause not pinned down in review: most likely the 2026 raw files moved after the worker's run (as the control walk's 2026 WR rows did), but that was not shown. It changes that value's fixed-value miss size from +0.005% (z 0.24) to +0.004% (z 0.20) and no verdict: `HEALTHY_REL` stands at 0.60 either way.

3. *Every per-constant score re-run from the stored walks:* `b_score.py score` and `c_score.py score` write result files identical to the worker's (`b_result.json`, `c_result.json`: equal as parsed JSON), so the nine group B verdicts, the six rule 3 verdicts, `USAGE_HL`, the two level priors and `BRK_K` follow from the walks as recorded.

Not re-walked from raw: the other grid values of the single-constant curves (about 100 walks) and the leave-one-group-out runs. They share the row builder, the column step and the walker with the runs above; nothing live rests on them.

**One change made in review: group B is held back in code.** The whole-switch test failed with group B in, and the file as delivered relied on a note ("remove group B's names before ON is set"). `scripts/derived_keyrole.py` now has `HELD` (the weight shape, team window 1, matchup cap 0): a held name keeps today's value even with `ON` set, and `state()` leaves it out. So setting `ON` can never serve the set that failed. The wraps stay in place and are tested with the hold lifted; emptying `HELD` fails a test. Off is unchanged: every reader gets the very object it passed.

**Late registrations, stated.** The four whole-switch diagnostics (leave one group out, final 2027 values) were registered on 29 Dec 00:23 UTC (02:23 SAST), after the group results but before their own runs (commit 00ef28b7); none is a primary and none sets a verdict.

## The wide window
The project brief asked for 2013–2020 rows as well. The owner's later decisions bind: 25 Dec 2026 "Widen; old seasons pooled only (Recommended)", narrowed on 26 Dec 2026 by "QB, K, DEF only (Recommended)". So every verdict here is 2021–26 at RB, WR and TE, and `pooled_with_2013_20` is a registered diagnostic that no verdict reads. It was not run for any of the 32 constants; each is recorded as NOT RUN with its reason.

## Registry
`reports/registry/key_role_20261228.jsonl`; full specs: `protocol.registry_table(...)`. 72 entries, 0 without a result.

| Idea | Variant | Role | Result (short) |
|---|---|---|---|
| key_role.spikes.SNAP_STEP | nested_pick | primary | ALL: adopt; RB: adopt; TE: adopt; WR: adopt with guard |
| key_role.spikes.SNAP_STEP | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.spikes.SHARE_STEP | nested_pick | primary | RB: adopt; TE: adopt with guard; WR: adopt with guard |
| key_role.spikes.SHARE_STEP | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.spikes.TREND_MIN | nested_pick | primary | NEEDS-LOGGING |
| key_role.spikes.TREND_MIN | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.returns.LEAD | nested_pick | primary | RB: adopt with guard; TE: adopt; WR: adopt |
| key_role.returns.LEAD | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.returns.INFLATED | nested_pick | primary | RB: adopt; TE: adopt; WR: adopt |
| key_role.returns.INFLATED | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.returns.WINDOW | nested_pick | primary | ALL: adopt |
| key_role.returns.WINDOW | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.KAL_RATIOS | nested_pick | primary | RB: adopt |
| key_role.own_model.KAL_RATIOS | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.KAL_SEASON | nested_pick | primary | RB: not adopted; WR: adopt |
| key_role.own_model.KAL_SEASON | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.OBS_VAR | nested_pick | primary | MOOT: no Base number moves at any grid value (largest move 3.3e-12 points; fields differ by rounding only) |
| key_role.own_model.OBS_VAR | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.TREND.usage | nested_pick | primary | RB: adopt; TE: not adopted; WR: adopt |
| key_role.own_model.TREND.usage | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.TREND.pass_rate | nested_pick | primary | WR: adopt with guard |
| key_role.own_model.TREND.pass_rate | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.TREND.form | nested_pick | primary | WR: adopt |
| key_role.own_model.TREND.form | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.joint_A | joint_nested_served | primary | passes |
| key_role.model.SHARE_WEIGHTS.length | nested_pick | primary | MEASURED-STANDS: the nested pick for 2027 is today's value |
| key_role.model.SHARE_WEIGHTS.length | pooled_with_2013_20 | diagnostic | NOT RUN. Rows before 2021 would need matrix.week_rows re-run under every grid value on the wide universe (scri |
| key_role.model.SHARE_WEIGHTS.shape | nested_pick | primary | PASSES its own primary (DERIVED after the joint) |
| key_role.model.SHARE_WEIGHTS.shape | pooled_with_2013_20 | diagnostic | NOT RUN. Rows before 2021 would need matrix.week_rows re-run under every grid value on the wide universe (scri |
| key_role.model.HEALTHY_FLOOR | nested_pick | primary | MEASURED-STANDS: the nested pick for 2027 is today's value |
| key_role.model.HEALTHY_FLOOR | pooled_with_2013_20 | diagnostic | NOT RUN. Rows before 2021 would need matrix.week_rows re-run under every grid value on the wide universe (scri |
| key_role.model.HEALTHY_REL | nested_pick | primary | MEASURED-STANDS: the picked value fails the bar |
| key_role.model.HEALTHY_REL | pooled_with_2013_20 | diagnostic | NOT RUN. Rows before 2021 would need matrix.week_rows re-run under every grid value on the wide universe (scri |
| key_role.model.PREV_SEASON_FACTOR | nested_pick | primary | MEASURED-STANDS: the picked value fails the bar |
| key_role.model.PREV_SEASON_FACTOR | pooled_with_2013_20 | diagnostic | NOT RUN. Rows before 2021 would need matrix.week_rows re-run under every grid value on the wide universe (scri |
| key_role.model.TEAM_WINDOW | nested_pick | primary | PASSES its own primary (DERIVED after the joint) |
| key_role.model.TEAM_WINDOW | pooled_with_2013_20 | diagnostic | NOT RUN. Rows before 2021 would need matrix.week_rows re-run under every grid value on the wide universe (scri |
| key_role.matrix.ALLOWED_WINDOW | nested_pick | primary | MEASURED-STANDS: the nested pick for 2027 is today's value |
| key_role.matrix.ALLOWED_WINDOW | pooled_with_2013_20 | diagnostic | NOT RUN. Rows before 2021 would need matrix.week_rows re-run under every grid value on the wide universe (scri |
| key_role.matrix.ALLOWED_K | nested_pick | primary | MEASURED-STANDS: the picked value fails the bar |
| key_role.matrix.ALLOWED_K | pooled_with_2013_20 | diagnostic | NOT RUN. Rows before 2021 would need matrix.week_rows re-run under every grid value on the wide universe (scri |
| key_role.rule1.MATCHUP_CAP | nested_pick | primary | PASSES its own primary (DERIVED after the joint) |
| key_role.rule1.MATCHUP_CAP | pooled_with_2013_20 | diagnostic | NOT RUN. Rows before 2021 would need matrix.week_rows re-run under every grid value on the wide universe (scri |
| key_role.joint_B | joint_nested_served | primary | passes |
| key_role.model.NOISE_WEIGHT | nested_pick | primary | MEASURED-STANDS: the picked value fails the bar |
| key_role.model.NOISE_WEIGHT | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.model.BIG_PASS_GAME | nested_pick | primary | MEASURED-STANDS: the picked value fails the bar |
| key_role.model.BIG_PASS_GAME | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.model.RB_CORE_SHARE | nested_pick | primary | PASSES its own primary (DERIVED after the joint) |
| key_role.model.RB_CORE_SHARE | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.model.RANK_RATIO | nested_pick | primary | PASSES its own primary (DERIVED after the joint) |
| key_role.model.RANK_RATIO | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.model.RB_INFLATED_JUMP | nested_pick | primary | PASSES its own primary (DERIVED after the joint) |
| key_role.model.RB_INFLATED_JUMP | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.model.CORE_MIN_GAMES | nested_pick | primary | PASSES its own primary (DERIVED after the joint) |
| key_role.model.CORE_MIN_GAMES | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.model.BIG_FAVOURITE | nested_pick | primary | PASSES its own primary (DERIVED; a display sign, no joint) |
| key_role.model.BIG_FAVOURITE | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.USAGE_HL | nested_pick | primary | RB: PASSES its own primary (DERIVED after the joint); TE: MEASURED-STANDS: the nested pick for 2027 is today's value |
| key_role.own_model.USAGE_HL | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.LEVEL_PPO_PRIOR | nested_pick | primary | MOOT: nothing served reads the field, and added to the Base inputs it earns no place at any grid value |
| key_role.own_model.LEVEL_PPO_PRIOR | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.LEVEL_TOP | nested_pick | primary | MOOT: nothing served reads the field, and added to the Base inputs it earns no place at any grid value |
| key_role.own_model.LEVEL_TOP | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.own_model.BRK_K | nested_pick | primary | MOOT: nothing served reads the field, and added to the Base inputs it earns no place at any grid value |
| key_role.own_model.BRK_K | pooled_with_2013_20 | diagnostic | NOT RUN |
| key_role.joint_C | joint_nested_served | primary | passes |
| key_role.joint_all | all_groups_served | primary | fails |
| key_role.joint_all | all_groups_fixed_2027_values | diagnostic | passes |
| key_role.joint_all | leave_out_group_A | diagnostic | passes |
| key_role.joint_all | leave_out_group_B | diagnostic | passes |
| key_role.joint_all | leave_out_group_C | diagnostic | passes |


## Round 2: the two returns gates switched on

**State of the tree: the switch is still off.** Round 2's task 1 stopped at its proof gate (run record `reports/runs/key-role/r2-key-role-r2-1-switch.json`), so `derived_keyrole.ON` is `False`, `data/returns_params.json` is origin/main's and no guard entry is written. This section is the registered re-score, which does not depend on the tree, plus a **preview** of the refit table and of the boards built from a scratch copy with the two gates on. Nothing live changed. Scorer `scripts/dev/keyrole/r2_score.py`, result `scripts/dev/keyrole/r2_result.json`, idea `key_role.switch_on_returns` (registered at f3404fbe before any score). Seeds: 0 refit arms (no trees or boosted models; lam is a closed-form ratio), deterministic, 1 run.

Number: the fill-in's league points per game over the 4 team games after the first choice returns, on the same 2,685 (return, teammate) rows 2021-26 (RB 494, WR 1,729, TE 462), identical rows both arms. Arm: `returns.LEAD` RB 0.10, WR 0.10, TE 0.04 and `returns.INFLATED` RB 0.0125, WR 0.00625, TE 0.0125 in every season, lam from earlier seasons only. Control: today's gates, same lam method; it scores exactly 0 against itself (asserted). Miss size + = smaller miss; each season cell is change (z); SE clustered by team-game. Pick-right SE is across the 6 seasons (coarse).

| PRIMARY `final_gates_walk_lam` | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled (seasons equal) | rows moved 0.05+ | verdict |
|---|---|---|---|---|---|---|---|---|---|
| ALL miss size (2685 rows; counted as a share change 523 → 1054) | +1.97% (z +1.28) | +7.61% (z +3.69) | +3.89% (z +3.32) | +5.62% (z +3.17) | +3.58% (z +2.95) | +5.33% (z +2.75) | +4.64% (z +6.89) | 891 rows, z +6.81 | adopt (2-SE), no season clearly worse; passes |
| ALL pick-right, close pairs (95,999) | 57.3% → 59.2% | 57.4% → 59.4% | 60.5% → 61.1% | 56.3% → 59.0% | 57.0% → 57.8% | 55.3% → 60.4% | 57.69% → 59.36% (z +4.00) | | pick-right bar (z ≥ −1): met |
| RB miss size (494 rows; counted as a share change 160 → 258) | -4.70% (z -1.31) | +8.76% (z +2.46) | +4.56% (z +1.34) | +8.77% (z +1.49) | +9.32% (z +1.83) | -4.97% (z -1.41) | +3.61% (z +2.09) | 162 rows, z +2.04 | adopt (2-SE), no season clearly worse; passes |
| RB pick-right, close pairs (7,472) | 58.9% → 58.2% | 58.8% → 63.0% | 60.4% → 60.3% | 56.1% → 59.4% | 60.9% → 65.5% | 60.5% → 62.0% | 59.02% → 60.52% (z +1.35) | | pick-right bar (z ≥ −1): met |
| WR miss size (1729 rows; counted as a share change 323 → 646) | +3.70% (z +1.94) | +4.96% (z +1.98) | +1.84% (z +1.90) | +4.31% (z +2.24) | +2.03% (z +1.64) | +6.19% (z +3.83) | +3.81% (z +5.30) | 599 rows, z +4.86 | adopt (2-SE), no season clearly worse; passes |
| WR pick-right, close pairs (81,093) | 56.6% → 58.9% | 57.2% → 59.0% | 60.2% → 60.8% | 55.8% → 58.5% | 56.7% → 57.2% | 55.0% → 60.4% | 57.34% → 58.96% (z +3.41) | | pick-right bar (z ≥ −1): met |
| TE miss size (462 rows; counted as a share change 40 → 150) | +3.72% (z +1.36) | +17.84% (z +2.62) | +16.49% (z +2.13) | +8.66% (z +1.65) | +6.26% (z +1.43) | +21.13% (z +1.65) | +12.36% (z +4.03) | 130 rows, z +4.78 | adopt (2-SE), no season clearly worse; passes |
| TE pick-right, close pairs (7,434) | 60.9% → 63.5% | 57.5% → 60.2% | 66.1% → 67.4% | 61.5% → 64.2% | 58.2% → 60.5% | 52.1% → 55.6% | 60.18% → 62.58% (z +10.67) | | pick-right bar (z ≥ −1): met |

**Verdict (the ALL cell decides): PASS.** adopt on the 2-SE path: miss size +4.64% pooled (z +6.89; 3.896 → 3.716 points), every season 2021-26 ahead, 2026 one among them (+5.33%, z +2.75); the 891 rows whose number moves 0.05+ points improve by 14.1% (z +6.81); close-pair pick-right 57.69% → 59.36% (z +4.00). No season is clearly worse (below z −2) in any cell, so **this test names no guard season**. RB, WR and TE each pass by the same rule. The weakest cells are RB 2021 (−4.70%, z −1.31) and RB 2026 (−4.97%, z −1.41): behind, not clearly worse. The RB 2021 guard known from round 1 (`returns.LEAD` at RB alone, z −2.12) is not reproduced with both gates on together; whether to keep that guard entry is the chief of staff's call.

Harness check (`r1_joint_reproduced`): round 1's joint_A returns block re-run unchanged gives +4.01% (z 6.54), pick-right 0.5769 → 0.5927: reproduced exactly.

### The number as served: not scored yet (preview only)

`final_gates_shipped_lam` is recorded **NOT RUN**: no refitted table is written. The preview below (`final_gates_candidate_lam_preview`, a diagnostic registered after the primary, never adoptable) uses the table the refit would write: `returns_fit.fit_lam` on the returns rows task 1 rebuilt in scratch with the gates on (current 2026, before Week 12), in-sample, against today's gates with origin/main's table.

| PREVIEW `final_gates_candidate_lam_preview` | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled (seasons equal) | rows moved 0.05+ | verdict |
|---|---|---|---|---|---|---|---|---|---|
| ALL miss size (2685 rows; counted as a share change 523 → 1054) | +2.78% (z +1.99) | +7.31% (z +3.34) | +3.69% (z +3.09) | +4.90% (z +2.78) | +3.43% (z +2.94) | +6.29% (z +3.36) | +4.70% (z +7.06) | 844 rows, z +6.90 | adopt (2-SE), no season clearly worse; passes |
| ALL pick-right, close pairs (96,389) | 57.8% → 59.5% | 57.5% → 59.4% | 60.4% → 60.8% | 56.3% → 59.2% | 57.4% → 58.4% | 55.6% → 60.8% | 57.90% → 59.54% (z +3.84) | | pick-right bar (z ≥ −1): met |
| RB miss size (494 rows; counted as a share change 160 → 258) | +1.08% (z +0.47) | +7.14% (z +2.09) | +4.44% (z +1.31) | +6.59% (z +1.08) | +8.11% (z +2.10) | -1.10% (z -0.43) | +4.33% (z +2.78) | 131 rows, z +2.96 | adopt (2-SE), no season clearly worse; passes |
| RB pick-right, close pairs (7,241) | 58.3% → 58.7% | 58.0% → 60.7% | 60.1% → 59.6% | 56.2% → 56.9% | 60.5% → 65.2% | 62.3% → 64.4% | 58.68% → 59.90% (z +1.74) | | pick-right bar (z ≥ −1): met |
| WR miss size (1729 rows; counted as a share change 323 → 646) | +3.03% (z +1.59) | +5.05% (z +1.93) | +1.86% (z +1.70) | +3.82% (z +1.99) | +2.16% (z +1.73) | +6.12% (z +3.69) | +3.64% (z +4.94) | 607 rows, z +4.52 | adopt (2-SE), no season clearly worse; passes |
| WR pick-right, close pairs (81,721) | 57.4% → 59.2% | 57.4% → 59.2% | 60.1% → 60.6% | 55.8% → 58.8% | 57.1% → 57.9% | 55.1% → 60.5% | 57.62% → 59.22% (z +3.49) | | pick-right bar (z ≥ −1): met |
| TE miss size (462 rows; counted as a share change 40 → 150) | +4.37% (z +1.35) | +17.77% (z +2.28) | +14.63% (z +1.97) | +8.81% (z +1.64) | +5.60% (z +1.33) | +23.15% (z +1.81) | +12.38% (z +4.00) | 106 rows, z +4.61 | adopt (2-SE), no season clearly worse; passes |
| TE pick-right, close pairs (7,427) | 60.6% → 63.8% | 57.4% → 60.6% | 65.8% → 66.0% | 61.6% → 64.8% | 58.8% → 60.6% | 52.5% → 60.9% | 60.22% → 62.75% (z +4.90) | | pick-right bar (z ≥ −1): met |

Old against new lam (the share of an inflated role that stays after the return; `ratio` is used when the teammate has no games with the first choice):

| cell | origin/main lam | origin/main ratio | refit lam (not written) | refit ratio |
|---|---|---|---|---|
| RB|carry_share | 0.148 (n 153) | 0.666 (n 40) | 0.147 (n 220) | 0.832 (n 77) |
| RB|share | 0.062 (n 153) | 0.638 (n 40) | 0.058 (n 220) | 0.641 (n 77) |
| TE|share | 0.136 (n 41) | 0.19 (n 6) | 0.137 (n 155) | 0.17 (n 18) |
| WR|share | 0.19 (n 312) | 0.483 (n 52) | 0.257 (n 596) | 0.503 (n 111) |

The origin/main table is the 24 Nov fit and can no longer be reproduced from today's data (task 1's finding: RB share 0.062 in the file, 0.009 from today's rows at today's gates). One more variant was run and is reported here, not recorded: the same preview with the table fitted on this report's row pack instead of task 1's rebuild (RB carry 0.19, RB share 0.13, WR 0.257, TE 0.137; the pack is the 28 Dec cache, which differs in two 2026 ARI RB events) gives ALL +4.60% (z 6.94), RB +3.79% (z 2.48), WR +3.65% (z 4.96), TE +12.38% (z 4.00), pick-right ALL 57.90% → 59.56% (z 3.88). The RB lam moves a lot on two events; the score barely does.

### Board replay (preview: scratch copy with the two gates on, all 12 teams)

Not the registered replay of HEAD (HEAD is still off, so HEAD against origin/main moves nothing by construction: `derived_keyrole.get` hands back today's object). BEFORE = origin/main (3694f317). AFTER = this branch with, in a scratch copy only, `ON = True`, every `DERIVED` name except the two gates in `HELD`, and the refit lam above in `data/returns_params.json`. Same cache snapshot (`scratchpad/snap`, from 27 Dec), `boards.py build --teams all --now 2026-12-26T14:00:00Z` (the snapshot's own clock finds its schedule file stale; at this clock both builds run), Week 16, later weeks = Week 17 only. Both builds are the degraded offline kind (no live statuses, the decision matrix off, the earlier RB/WR/TE model), the same in both arms; a full live build was not replayed.

12 of 12 boards built both times; 0 of 12 identical. 295,877 fields compared, 293,731 unchanged, 2,146 changed: waivers 2,056 (mostly list rows shifting), `players[].ros` 66, `players[].flags` 10, `future` 10, `suggestions.waivers` 4. Unchanged on every board: lineup, start/sit, late swaps and auto-subs, every this-week projection, chance and range, QB changes, Coming weeks, League odds, the wrap, warnings, K and DEF cards. No Trades section is built at this clock.

**Leak check of the held names: clean.** "Players to gamble on" has the same rows, signs, rates and order on every board (only a row's later-weeks number and its target mark move); no volume-risk flag, expected-targets or this-week projection field moves.

**One thing outside the brief's expectation:** `ros.weekly` for the week under way (Week 16) moves for 4 rostered players (below). It is the same share factor, already applied to that field on origin/main for a counted fill-in; the page's this-week number does not read it and did not move. Named for the chief of staff, not a held value.

Rostered players whose numbers move (before → after):

| team | player | what changed | Week 16 `ros.weekly` | Week 17 `ros.weekly` (if plays) | `value` | `playoff_avg` |
|---|---|---|---|---|---|---|
| 2 | Mike Gesicki TE | newly counted ("Role inflated: All on IR ... 8% → ~7%"), new flag and note | same | 6.34 → 6.16 (6.9 → 6.7) | 5.62 → 5.53 | 5.6 → 5.5 |
| 5 | Josh Downs WR | newly counted ("Thornton on IR ... 16% → ~8%"), new flag, new drop reason | 9.4 → 9.0 | 7.81 → 6.89 (8.5 → 7.5) | 8.61 → 7.95 | 8.6 → 7.9 |
| 7 | Sean Tucker RB | a second absent teammate now counts ("Irving out ..., and 1 more") | same | 11.03 → 7.72 (12.0 → 8.4) | 12.66 → 11.01 | 12.7 → 11.0 |
| 10 | Konata Mumpfield WR | counted before; new lam only (21% → ~10% becomes ~11%) | 6.8 → 6.9 | 6.71 → 6.98 (7.3 → 7.6) | 6.75 → 6.94 | 6.8 → 6.9 |
| 11 | Quentin Johnston WR | counted before; new lam only (27% → ~13% becomes ~14%) | 7.1 → 7.3 | 5.33 → 5.51 (5.8 → 6.0) | 6.21 → 6.40 | 6.2 → 6.4 |
| 12 | Harrison Wallace III WR | two more absent teammates count ("Wilson on IR ..., and 2 more"; ~5% becomes ~7%) | 13.1 → 12.4 | 8.82 → 7.72 (9.6 → 8.4) | 10.96 → 10.06 | 11.0 → 10.1 |

Future lineups (Week 17 tab): team 2 total 123.5 → 123.3; team 5 121.2 → 120.2; team 7 127.2 → 123.6; team 12 91.5 → 90.3; teams 10 and 11 a bench row only (Mumpfield 7.3 → 7.6, Johnston 5.8 → 6.0). No lineup changes hands.

Free agents (every board): replacement TE in the bid model 8.2 → 7.9 (7.8 on team 5). On the gamble list Tommy Tremble's later-weeks number 8.2 → 5.9, Reggie Virgil 7.9 → 7.2, Max Klare 2.7 → 1.8. Free agents on some board's "Role inflated" list after and on none before (the list shows 5 rows): Reggie Virgil, Makai Lemon, Tutu Atwell, Elijah Moore, Max Klare, Xavier Smith, Ja'Tavion Sanders, Josh Williams, Tyler Higbee, Cyrus Allen, Tommy Tremble; on one before and none after: CJ Daniels, Chris Bell, Derius Davis, Kaytron Allen, Kevin Coleman Jr., Romeo Doubs, Simi Fehoko; Jawhar Jordan's note reads 43% → ~36% (was ~29%).

Waivers and suggestions, team by team:

| team | what moves |
|---|---|
| 1, 4 | "Role inflated" list (5 rows): Reggie Virgil and Makai Lemon in; Colby Parkinson out, and Kevin Coleman Jr. (1) or Romeo Doubs (4) out. No target, drop, plan or suggestion changes. |
| 2 | Targets 4 → 6: Tommy Tremble (worth $25, bid $2, "+3.9 over Gesicki") and Eli Raridon (bid $3) join; Cade Otton moves from 4th to 6th. |
| 3, 8 | Only the replacement TE level. |
| 5 | Drop candidates: Josh Downs 8.61 → 7.95 with the new reason. "Role inflated" list 2 → 5 (Tutu Atwell, Elijah Moore, Max Klare in). |
| 6 | "Role inflated" list 2 → 5 (Xavier Smith, Tutu Atwell, Elijah Moore in). |
| 7 | Suggestion: "Best is Marks, +1.2 a week over Dell ..." → "+1.4 a week"; the plan's skipped line the same. Drop candidates: Jordan Addison in, Josh Cameron out. "Role inflated" list 3 → 5 (Elijah Moore, Max Klare, Ja'Tavion Sanders in; CJ Daniels out). |
| 9 | "Role inflated" list: Josh Williams, Tyler Higbee, Cyrus Allen in; Simi Fehoko, Derius Davis, Kaytron Allen out. |
| 10 | **The largest move.** Mumpfield 6.75 → 6.94 passes Justin Herbert (6.8) in the drop order, so the cheapest drop is no longer Mumpfield. Targets 5 → 0 (Anthony Gould, Xavier Restrepo, Keenan Allen, Adonai Mitchell, Justice Hill, each "over Mumpfield" before); "Role inflated" list 5 → 0; suggestion "Best is Gould, +1.8 a week over Mumpfield, but worth under $1 to your lineup" → "No free agent adds 0.5+ points a week to your lineup". No claim was suggested before or after (each was worth under $1). The cascade from one rank flip was not traced further. |
| 11 (owner) | Drop candidates: Johnston 6.21 → 6.40, order unchanged. "Role inflated" list: Jaylen Wright, Raheim Sanders, Tommy Tremble, Tyler Higbee in; Simi Fehoko, Derius Davis, Kaytron Allen, Eli Stowers out. No target, plan or suggestion changes. |
| 12 | Targets 2 → 3 (Rashid Shaheed joins). Plan step 1 (Justice Hill over Denzel Boston): rest-of-season gain 0.92 → 1.38 a week, worth $22 → $25, bid $4 unchanged; Emanuel Wilson gain 1.6 → 2.0, worth $9.8 → $12.6. Suggestion "+0.9 a week rest of season" → "+1.4 a week". Drop order changes (Wallace 10.96 → 10.06). |

Mechanism on the row pack, current season: of the 218 rows of 2026, the gates count 52 today and 96 at the final values (RB 18 → 24, WR 32 → 62, TE 2 → 10); 2021-26, 523 → 1,054.

### Round 2 variants

| idea | variant | kind | outcome |
|---|---|---|---|
| key_role.switch_on_returns | r1_joint_reproduced | diagnostic | reproduced |
| key_role.switch_on_returns | final_gates_walk_lam | primary | passes (2-SE), no guard season |
| key_role.switch_on_returns | final_gates_shipped_lam | diagnostic | NOT RUN (no table written) |
| key_role.switch_on_returns | final_gates_candidate_lam_preview | diagnostic (added after the primary) | ALL +4.70% (z 7.06), pick-right z +3.84 |

## Round 2 review (project manager, 29 Dec 2026)

**Verdict: inconclusive.** The registered primary passes; the switch-on build the brief asks for has not landed. Nothing live changed: `derived_keyrole.ON` is `False`, `data/returns_params.json` and `data/season_guard.json` equal origin/main's.

- **Primary `final_gates_walk_lam` (protocol.verdict with protocol.season_check, ALL cell): adopt, 2-SE path, no guard season.** Miss size +4.64% pooled (z +6.89; 3.896 → 3.716 points; 2,685 rows); seasons 2021 +1.97% (z 1.28), 2022 +7.61% (z 3.69), 2023 +3.89% (z 3.32), 2024 +5.62% (z 3.17), 2025 +3.58% (z 2.95), 2026 +5.33% (z 2.75); 891 rows moving 0.05+ points, z +6.81. Close-pair pick-right 57.69% → 59.36% (z +4.00). RB +3.61% (z 2.09, pick-right z 1.35), WR +3.81% (z 5.30, z 3.41), TE +12.36% (z 4.03, z 10.67). Seeds: 0 refit arms, 1 deterministic run. The fresh checker re-ran the scorer and reproduced every figure.
- **Variants:** `final_gates_shipped_lam` NOT RUN (no lam written); `r1_joint_reproduced` +4.01% (z 6.54), reproduced; `final_gates_candidate_lam_preview` +4.70% (z 7.06) from a scratch lam table, not reproducible from committed inputs; unregistered row-pack-lam preview +4.60% (z 6.94). None adoptable.
- **Steps that ran on Opus because Fable was limited:** none.

How the fresh checker's five gaps were answered:

1. **Task 1 never landed: open.** Not a small gap: it needs the lam decision (gap 3), the write, the guard decision (gap 4), a shipped-lam score and a replay of the 12 boards on HEAD. A fresh build task.
2. **Latent leak under ON: closed.** `derived_keyrole.SERVED = ("returns.LEAD", "returns.INFLATED")` and `HELD` is now every other derived name (spike cuts, `model.BIG_FAVOURITE`, groups B and C, the unwired own_model values). `ON` is still `False`, so no number moves. `tests.test_derived_keyrole.On.test_on_serves_only_the_two_returns_gates` fails if a held name is served or moves its reader with ON patched True, or if either gate is not served. Three mutations each fail it: HELD back to group B only; SERVED cut to LEAD; `get` always returning today's value. The test that the tree's switch is ON replaces `test_switch_is_off_in_the_tree` in the commit that flips it.
3. **Lam proof failure: open (owner's or chief of staff's call).** The stored lam is the 24 Nov fit and cannot be reproduced: the data moved (2026 returns whose 4-game windows were cut short at Week 11 now have full windows and drop out at `before=12`), the code did not (05f47339's own code on today's data gives today's numbers). So a refit moves lam even with today's gates: RB share 0.062 → 0.009, WR 0.19 → 0.262. With the two gates on: RB carry 0.147, RB share 0.058, WR 0.257, TE 0.137. The WR move (0.19 → 0.257) is the data, not the gates.
4. **RB 2021 guard: open, recommendation: do not write it.** The registered round 2 primary, with both gates on as they would be served, has no season below z −2 in any cell (RB 2021 z −1.31, RB 2026 z −1.41). Under the 24-25 Dec season rule a guard remembers a season clearly worse in the adopted test; round 1's z −2.12 was `returns.LEAD` alone, which is not what would be switched on. The brief says to write it, so this is put to the owner with the lam question.
5. **Owner lines missing from `reports/owner_decisions.jsonl`: open.** "Just these two (Recommended)" (29 Dec) and "Keep it simple stupid" (28 Dec) are in neither copy (92 lines each). They reach this job only through the brief; the chief of staff adds them from the owner's own answer before any PR. Not written here.

## Round 3: the switch-on build

Round 3 task 1 (29 Dec 2026, claude/derive-key-role). `derived_keyrole.ON` is True, serving only `returns.LEAD`
(RB 0.10, WR 0.10, TE 0.04) and `returns.INFLATED` (RB 0.0125, WR 0.00625, TE 0.0125); every other derived name is held.
`data/returns_params.json` `lam` is refitted with the two gates on, on all the data we have. Seeds: none (0 refit arms,
lam is a closed-form ratio; 1 deterministic run) beside every score here.

### Miss size and close-pair pick-right

**The adopted primary, unchanged** (`key_role.switch_on_returns` / `final_gates_walk_lam`, re-recorded in round 3 with
identical numbers; nested walk-forward lam; 2,685 rows 2021-26, MAE against actual league points, paired, SE clustered
by team-game, close pairs within 3 points; 0 refit arms, 1 run): miss size +4.64%, z 6.89, every season ahead;
close-pair pick-right 57.69% → 59.36%, z 4.00.

| Cell | Rows | Miss size, pooled | Pick-right, pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| ALL | 2685 | +4.64% (z 6.89) | 57.69% → 59.36% (z 4.00) | +1.97% (z 1.28); pick 57.3→59.2% | +7.61% (z 3.69); pick 57.4→59.4% | +3.89% (z 3.32); pick 60.5→61.1% | +5.62% (z 3.17); pick 56.3→59.0% | +3.58% (z 2.95); pick 57.0→57.8% | +5.33% (z 2.75); pick 55.3→60.4% |
| RB | 494 | +3.61% (z 2.09) | 59.02% → 60.52% (z 1.35) | -4.70% (z -1.31); pick 58.9→58.2% | +8.76% (z 2.46); pick 58.8→63.0% | +4.56% (z 1.34); pick 60.4→60.3% | +8.77% (z 1.49); pick 56.1→59.4% | +9.32% (z 1.83); pick 60.9→65.5% | -4.97% (z -1.41); pick 60.5→62.0% |
| WR | 1729 | +3.81% (z 5.30) | 57.34% → 58.96% (z 3.41) | +3.70% (z 1.94); pick 56.6→58.9% | +4.96% (z 1.98); pick 57.2→59.0% | +1.84% (z 1.90); pick 60.2→60.8% | +4.31% (z 2.24); pick 55.8→58.5% | +2.03% (z 1.64); pick 56.7→57.2% | +6.19% (z 3.83); pick 55.0→60.4% |
| TE | 462 | +12.36% (z 4.03) | 60.18% → 62.58% (z 10.67) | +3.72% (z 1.36); pick 60.9→63.5% | +17.84% (z 2.62); pick 57.5→60.2% | +16.49% (z 2.13); pick 66.1→67.4% | +8.66% (z 1.65); pick 61.5→64.2% | +6.26% (z 1.43); pick 58.2→60.5% | +21.13% (z 1.65); pick 52.1→55.6% |

**The number as served** (`final_gates_shipped_lam`, diagnostic, never adoptable): the same rows and score with the one
lam table now written to `data/returns_params.json`, against today's gates with origin/main's table. **In-sample** (the
table is fitted on every season): only a bad number would count, and none of it is quoted as a gain. 0 refit arms,
1 run. ALL cell: miss size z 7.06 (≥ −1), pick-right z 3.84 (≥ −1), lowest season z 1.99 (2021): no season below
z −2. No position season is below z −2 (lowest RB 2026 z −0.43, RB 2021 z 0.47). 2026 is one season among the six.

| Cell | Rows | Miss size, pooled | Pick-right, pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| ALL | 2685 | +4.70% (z 7.06) | 57.90% → 59.54% (z 3.84) | +2.78% (z 1.99); pick 57.8→59.5% | +7.31% (z 3.34); pick 57.5→59.4% | +3.69% (z 3.09); pick 60.4→60.8% | +4.90% (z 2.78); pick 56.3→59.2% | +3.43% (z 2.94); pick 57.4→58.4% | +6.29% (z 3.36); pick 55.6→60.8% |
| RB | 494 | +4.33% (z 2.78) | 58.68% → 59.90% (z 1.74) | +1.08% (z 0.47); pick 58.3→58.7% | +7.14% (z 2.09); pick 58.0→60.7% | +4.44% (z 1.31); pick 60.1→59.6% | +6.59% (z 1.08); pick 56.2→56.9% | +8.11% (z 2.10); pick 60.5→65.2% | -1.10% (z -0.43); pick 62.3→64.4% |
| WR | 1729 | +3.64% (z 4.94) | 57.62% → 59.22% (z 3.49) | +3.03% (z 1.59); pick 57.4→59.2% | +5.05% (z 1.93); pick 57.4→59.2% | +1.86% (z 1.70); pick 60.1→60.6% | +3.82% (z 1.99); pick 55.8→58.8% | +2.16% (z 1.73); pick 57.1→57.9% | +6.12% (z 3.69); pick 55.1→60.5% |
| TE | 462 | +12.38% (z 4.00) | 60.22% → 62.75% (z 4.90) | +4.37% (z 1.35); pick 60.6→63.8% | +17.77% (z 2.28); pick 57.4→60.6% | +14.63% (z 1.97); pick 65.8→66.0% | +8.81% (z 1.64); pick 61.6→64.8% | +5.60% (z 1.33); pick 58.8→60.6% | +23.15% (z 1.81); pick 52.5→60.9% |

### The lam table, old → new

Old: origin/main (24 Nov fit with today's gates). New: `returns_fit.fit_lam` on the events the two gates choose, at the
file's own current season 2026 and before week 12. Every value is within 0.005 of the registered expectation (exactly
equal: RB carry 0.147, RB share 0.058, WR 0.257, TE 0.137).

| Key | Old lam (n) | New lam (n) |
|---|---|---|
| RB|carry_share | 0.148 (153) | 0.147 (220) |
| RB|share | 0.062 (153) | 0.058 (220) |
| TE|share | 0.136 (41) | 0.137 (155) |
| WR|share | 0.19 (312) | 0.257 (596) |

### Reproducibility

`scripts/dev/keyrole/write_lam.py` reads the committed pack `scripts/dev/keyrole/lam_events.json.gz` (1,234 return
events 2020-26, the events of `returns_fit.all_rows` rebuilt with `derived_keyrole.ON` forced True, from round 2's
scratch rebuild; `--rebuild DIR` documents and performs that rebuild into a scratch `RET_CACHE`) and replaces only the
`lam` value by text substitution, asserting every other key equal and the key order unchanged. Two `--check` runs
passed; a second write left the file byte for byte (same md5); `git diff origin/main -- data/returns_params.json`
changes `lam` only. `tests/test_derived_keyrole.py` `Lam` fails the gate if the file and the pack disagree (numpy
hidden too).

### The round 3 gate (`key_role.switch_on_returns_r3` / `shipped_state_gate`): PASS

Recorded by `scripts/dev/keyrole/record_r3.py --record` (seeds: none, 0 refit arms, 1 deterministic run).
1. Reproducible: two runs of the committed script on the committed pack equal the file's `lam`; the file differs from
   origin/main in `lam` only, key order unchanged. Pass.
2. As served: `final_gates_shipped_lam` ALL pooled miss size +4.70% (z 7.06), pick-right 57.90% → 59.54% (z 3.84), no
   season below z −2. Pass (in-sample; not a gain).
3. Only the two: with ON True every HELD name reads today's very object, the two SERVED names the derived value, and
   `r1_joint_reproduced` gives +4.01% (z 6.54), pick-right 57.69% → 59.27%. Pass.

Deliberate breaks, each run and reverted, each failing `tests.test_derived_keyrole`: ON back to False (1 failure);
SERVED cut to `returns.LEAD` alone (2 failures); WR lam 0.257 → 0.258 in the data file (1 failure).

One scorer fix: `r2_score.py` now scores with the switch off. Its arms set the gates themselves (`a_returns.gated`
writes `R.LEAD`/`R.INFLATED`); with ON True in the tree `derived_keyrole.get` handed every arm, the control included,
the derived gates. The first `--record` run (08:33 SAST) therefore logged `r1_joint_reproduced` as 0.0% (control =
arm) and stopped at its harness check; that entry stays in the registry, the next run reproduced +4.01% (z 6.54).
Also `tree_state` compared the served names sorted against an unsorted tuple; it now compares sorted.

### What changed from round 2, and why (chief of staff's five points)

1. Lam: the refit on today's data with both gates on is written (WR 0.19 → 0.257); the script is committed under
   `scripts/dev/keyrole/`, with its event pack, so it reproduces from committed inputs.
2. No RB 2021 guard (below).
3. `derived_keyrole.ON = True`, serving only SERVED; the test pinning ON False is replaced by one pinning it True; docs
   `not yet on` → `on` in `.claude/rules/injuries.md` and `reports/constants_status.md` (rows 25 and job 5). CLAUDE.md
   has no such line, so nothing was added there. Replaced wording archived in
   `reports/archive/2026-12-29-claude-derive-key-role.md`.
4. The 12-board replay is task 2 (placeholder below).
5. origin/main merged (already up to date); the 28-29 Dec owner lines from `claude/derive-constants` appended to this
   branch's `reports/owner_decisions.jsonl` (7 lines, ending with "Just these two (Recommended)").

### RB 2021 season guard: written (project manager's review, after the fresh checker)

The 29 Dec owner line reads: `{"date": "2026-12-29", "quote": "Just these two (Recommended)", "decision": "Job 5:
returns.LEAD and returns.INFLATED on with lam refit and an RB 2021 season guard; every other job 5 value held off",
"binds": "scripts/returns.py, data/returns_params.json, data/season_guard.json", "source": "option card"}`.

Task 1 wrote no guard, on the chief of staff's round 2 review (point 2: with both gates on, as served, no season is
below z −2; RB 2021 z −1.31, shipped-lam diagnostic z 0.47; round 1's z −2.12 was `returns.LEAD` alone). The fresh
checker flagged that as against the decision in force: an owner decision binds over the brief, the 29 Dec line is later
and more specific than the 24-25 Dec rule, it binds `data/season_guard.json`, and no later line supersedes it. The
checker is right, so the guard is written as the owner chose it:

- `data/season_guard.json` entry `returns_lead_rb`: RB, adopted 2026-12-29, remembers 2021, z −2.12 (`returns.LEAD` RB
  0.30 → 0.10 alone, the figure on the owner's option card), with `as_served_z` −1.31 beside it so the record says both;
  rule `monitor`, 6 graded weeks, `protocol.SEASON_BLOCK_Z`; switch kind `derived_keyrole_value`, remove
  `returns.LEAD`.
- `scripts/season_guard.py`: `_derived_keyrole_applied` in `APPLIED` (off = `derived_keyrole.ON` False or
  `returns.LEAD` no longer in `SERVED`; an unknown name stays pending).
- `tests/test_season_guard.py` `ReturnsLeadGuard`, and the live-entry count and id set (7 entries).

A guard is watch and tell (owner, 25 Dec 2026: "Watch and tell (Recommended)"): it switches nothing and changes no
number. The weekly job has no pair feed for this kind yet (as for `qb_rush_k_scr_db`), so the entry shows no season
state until one is built; that feed is open work for 2027, before its 6th graded week. If the owner would rather
drop the guard because the served pair never fell below z −2, that is his word (one question, below), not ours.

### Registry rows (both ideas)

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| key_role.switch_on_returns | final_gates_walk_lam | primary | PRIMARY (round 2, the switch-on check; one variant). WHAT IS SWITCHED: scripts/derived_keyrole.py with ON set and every other DERIVED name in HELD, so derived_keyrole.get serves only returns.LEAD (RB 0.10, WR 0.10, TE 0.04) and returns.INFLATED (RB 0.0125, WR 0.00625, TE 0.0125); the scorer asserts that no other name differs from today's value. NUMBER: the served fill-in later-weeks number exactly as round 1 defined it (scripts/dev/keyrole/a_returns.py, written in families_A.json before any score): the fill-in's league points per game over the 4 team games after the first choice returns = his points per game in his last 4 games during the absence x min(1, share after / share during) when gated, unchanged when not; returns.WINDOW stays 4. ROWS: the same universe, 2,685 (return, teammate) rows 2021-26 (RB 494, WR 1,729, TE 462), identical rows in both arms. ARM: both gates at the FINAL 2027 values above in every test season (not each season's nested pick: this is what will be served), lam from returns_fit.fit_lam on the gated events of seasons before the test season only (walk-forward; the same function that writes data/returns_params.json 'lam'). CONTROL: today's gates (LEAD RB 0.30, WR 0.15, TE 0.12; INFLATED RB 0.10, WR 0.05, TE 0.05) with lam fitted the same way; it scores exactly 0 against itself (asserted). SCORE: miss size = MAE against actual league fantasy points, paired differences, SE clustered by team-game (season+team+week); close-pair pick-right as round 1 (pairs within 3 points, SE across the 6 seasons, which is coarse). Lead with miss size and close-pair pick-right, pooled and for every season 2021-26, 2026 one season among them, for ALL and for RB, WR, TE. PASS (the ALL cell decides): protocol.verdict with protocol.season_check on 2021-26, seasons equal (2-SE and small-win need two thirds of seasons won or tied; sound path pooled and targeted z >= -1; a single season blocks only below z -2, and one such season passes with a season-guard entry named), targeted rows = rows whose number moves 0.05+ points, AND pooled close-pair pick-right change z >= -1. The RB, WR and TE cells are reported with the same rule; a position cell that fails it is named for the owner but does not change this verdict (the switch is by name, not by position). SEEDS: 0 refit arms (no trees or boosted models are refitted; lam is a closed-form ratio), so the result is deterministic and 1 run is the whole evidence; the 3-seed rule does not apply. OUTCOME: passes -> ON stays set with the refitted lam and the guard entries the season check names (RB 2021 for returns.LEAD is already known, z -2.12). Fails -> ON goes back to False, data/returns_params.json is restored from origin/main, nothing is served, and the failure is reported to the chief of staff. Every variant run is recorded. | 2026-12-29T05:10:19 | {"ALL":{"adopt":true,"gated_arm":1054,"gated_by_season":{"2021":[112,217],"2022":[93,190],"2023":[77,165],"2024":[90,191],"2025":[99,195],"2026":[52,96]},"gated_control":523,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.08067,"mae_a":4.0919,"mae_b":4.0113,"n":535,"pct":0.01972,"se":0.06304,"z":1.28},"2022":{"gain":0.28851,"mae_a":3.7894,"mae_b":3.5009,"n":482,"pct":0.07614,"se":0.07828,"z":3.69},"2023":{"gain":0.1504,"mae_a":3.8671,"mae_b":3.7167,"n":498,"pct":0.03889,"se":0.04534,"z":3.32},"2024":{"gain":0.22192,"mae_a":3.9477,"mae_b":3.7258,"n":434,"pct":0.05622,"se":0.07011,"z":3.17},"2025":{"gain":0.13843,"mae_a":3.8613,"mae_b":3.7229,"n":518,"pct":0.03585,"se":0.04694,"z":2.95},"2026":{"gain":0.20361,"mae_a":3.8198,"mae_b":3.6162,"n":218,"pct":0.0533,"se":0.07394,"z":2.75}},"pick_right":{"change":0.01668,"control":0.5769,"pairs":95999,"path":0.5936,"se":0.00417,"se_clusters":"season","seasons":{"2021":{"change":0.01908,"control":0.5726,"pairs":19631,"path":0.5917},"2022":{"change":0.02061,"control":0.5737,"pairs":16303,"path":0.5943},"2023":{"change":0.00565,"control":0.6052,"pairs":20784,"path":0.6108},"2024":{"change":0.0275,"control":0.5628,"pairs":14545,"path":0.5903},"2025":{"change":0.00817,"control":0.5697,"pairs":20694,"path":0.5778},"2026":{"change":0.05047,"control":0.5533,"pairs":4042,"path":0.6038}},"z":4.0},"pick_right_ok":true,"pooled":{"gain":0.1806,"mae_a":3.8962,"mae_b":3.7156,"n":2685,"pct":0.0464,"se":0.0262,"seasons":6,"z":6.89},"pooled_rows":{"gain":0.17487,"mae_a":3.906,"mae_b":3.7312,"n":2685,"pct":0.04477,"se":0.02596,"z":6.74},"reasons":[],"rows":2685,"season_block":[],"season_check":[],"targeted":{"gain":0.52645,"mae_a":3.7456,"mae_b":3.2192,"n":891,"pct":0.14055,"se":0.07731,"z":6.81},"verdict":"adopt"},"RB":{"adopt":true,"gated_arm":258,"gated_by_season":{"2021":[47,68],"2022":[24,42],"2023":[21,40],"2024":[29,46],"2025":[21,38],"2026":[18,24]},"gated_control":160,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":-0.17834,"mae_a":3.7932,"mae_b":3.9715,"n":119,"pct":-0.04702,"se":0.13567,"z":-1.31},"2022":{"gain":0.37818,"mae_a":4.3158,"mae_b":3.9376,"n":90,"pct":0.08763,"se":0.15366,"z":2.46},"2023":{"gain":0.17785,"mae_a":3.9031,"mae_b":3.7253,"n":88,"pct":0.04557,"se":0.13262,"z":1.34},"2024":{"gain":0.34722,"mae_a":3.9587,"mae_b":3.6115,"n":77,"pct":0.08771,"se":0.23247,"z":1.49},"2025":{"gain":0.30418,"mae_a":3.2638,"mae_b":2.9596,"n":75,"pct":0.0932,"se":0.16611,"z":1.83},"2026":{"gain":-0.19379,"mae_a":3.9027,"mae_b":4.0965,"n":45,"pct":-0.04966,"se":0.1372,"z":-1.41}},"pick_right":{"change":0.01499,"control":0.5902,"pairs":7472,"path":0.6052,"se":0.01107,"se_clusters":"season","seasons":{"2021":{"change":-0.00651,"control":0.589,"pairs":2613,"path":0.5825},"2022":{"change":0.04125,"control":0.5884,"pairs":1188,"path":0.6296},"2023":{"change":-0.00152,"control":0.6042,"pairs":1315,"path":0.6027},"2024":{"change":0.03339,"control":0.5608,"pairs":1168,"path":0.5942},"2025":{"change":0.04518,"control":0.6094,"pairs":841,"path":0.6546},"2026":{"change":0.01441,"control":0.6052,"pairs":347,"path":0.6196}},"z":1.35},"pick_right_ok":true,"pooled":{"gain":0.1392,"mae_a":3.8562,"mae_b":3.717,"n":494,"pct":0.0361,"se":0.0667,"seasons":6,"z":2.09},"pooled_rows":{"gain":0.14027,"mae_a":3.8634,"mae_b":3.7231,"n":494,"pct":0.03631,"se":0.06872,"z":2.04},"reasons":[],"rows":494,"season_block":[],"season_check":[],"targeted":{"gain":0.42702,"mae_a":3.62,"mae_b":3.193,"n":162,"pct":0.11796,"se":0.20903,"z":2.04},"verdict":"adopt"},"TE":{"adopt":true,"gated_arm":150,"gated_by_season":{"2021":[6,25],"2022":[10,36],"2023":[8,25],"2024":[7,27],"2025":[7,27],"2026":[2,10]},"gated_control":40,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.10849,"mae_a":2.9195,"mae_b":2.811,"n":95,"pct":0.03716,"se":0.08004,"z":1.36},"2022":{"gain":0.49688,"mae_a":2.7852,"mae_b":2.2883,"n":94,"pct":0.1784,"se":0.18987,"z":2.62},"2023":{"gain":0.47734,"mae_a":2.8955,"mae_b":2.4181,"n":71,"pct":0.16486,"se":0.22374,"z":2.13},"2024":{"gain":0.23108,"mae_a":2.6685,"mae_b":2.4374,"n":76,"pct":0.0866,"se":0.13966,"z":1.65},"2025":{"gain":0.19746,"mae_a":3.1544,"mae_b":2.957,"n":99,"pct":0.0626,"se":0.13849,"z":1.43},"2026":{"gain":0.65194,"mae_a":3.0852,"mae_b":2.4333,"n":27,"pct":0.21131,"se":0.39604,"z":1.65}},"pick_right":{"change":0.02394,"control":0.6018,"pairs":7434,"path":0.6258,"se":0.00224,"se_clusters":"season","seasons":{"2021":{"change":0.02704,"control":0.6085,"pairs":1590,"path":0.6355},"2022":{"change":0.02714,"control":0.5745,"pairs":1732,"path":0.6016},"2023":{"change":0.01259,"control":0.661,"pairs":1112,"path":0.6736},"2024":{"change":0.02654,"control":0.6152,"pairs":1168,"path":0.6417},"2025":{"change":0.02251,"control":0.5823,"pairs":1688,"path":0.6049},"2026":{"change":0.03472,"control":0.5208,"pairs":144,"path":0.5556}},"z":10.67},"pick_right_ok":true,"pooled":{"gain":0.3605,"mae_a":2.9181,"mae_b":2.5575,"n":462,"pct":0.1236,"se":0.0895,"seasons":6,"z":4.03},"pooled_rows":{"gain":0.31519,"mae_a":2.9072,"mae_b":2.592,"n":462,"pct":0.10842,"se":0.0704,"z":4.48},"reasons":[],"rows":462,"season_block":[],"season_check":[],"targeted":{"gain":1.11999,"mae_a":3.3152,"mae_b":2.1952,"n":130,"pct":0.33783,"se":0.23442,"z":4.78},"verdict":"adopt"},"WR":{"adopt":true,"gated_arm":646,"gated_by_season":{"2021":[59,124],"2022":[59,112],"2023":[48,100],"2024":[54,118],"2025":[71,130],"2026":[32,62]},"gated_control":323,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.16846,"mae_a":4.5497,"mae_b":4.3812,"n":321,"pct":0.03703,"se":0.08667,"z":1.94},"2022":{"gain":0.1957,"mae_a":3.9472,"mae_b":3.7515,"n":298,"pct":0.04958,"se":0.09873,"z":1.98},"2023":{"gain":0.0748,"mae_a":4.0613,"mae_b":3.9865,"n":339,"pct":0.01842,"se":0.03932,"z":1.9},"2024":{"gain":0.18512,"mae_a":4.2907,"mae_b":4.1056,"n":281,"pct":0.04314,"se":0.08254,"z":2.24},"2025":{"gain":0.0853,"mae_a":4.195,"mae_b":4.1097,"n":344,"pct":0.02033,"se":0.05186,"z":1.64},"2026":{"gain":0.24318,"mae_a":3.9301,"mae_b":3.6869,"n":146,"pct":0.06188,"se":0.06351,"z":3.83}},"pick_right":{"change":0.01617,"control":0.5734,"pairs":81093,"path":0.5896,"se":0.00475,"se_clusters":"season","seasons":{"2021":{"change":0.02259,"control":0.5662,"pairs":15428,"path":0.5888},"2022":{"change":0.01793,"control":0.5723,"pairs":13383,"path":0.5902},"2023":{"change":0.00575,"control":0.6019,"pairs":18357,"path":0.6076},"2024":{"change":0.02703,"control":0.558,"pairs":12209,"path":0.585},"2025":{"change":0.00512,"control":0.5667,"pairs":18165,"path":0.5718},"2026":{"change":0.05463,"control":0.5496,"pairs":3551,"path":0.6042}},"z":3.41},"pick_right_ok":true,"pooled":{"gain":0.1588,"mae_a":4.1623,"mae_b":4.0036,"n":1729,"pct":0.0381,"se":0.03,"seasons":6,"z":5.3},"pooled_rows":{"gain":0.14726,"mae_a":4.1851,"mae_b":4.0378,"n":1729,"pct":0.03519,"se":0.03033,"z":4.86},"reasons":[],"rows":1729,"season_block":[],"season_check":[],"targeted":{"gain":0.42452,"mae_a":3.873,"mae_b":3.4485,"n":599,"pct":0.10961,"se":0.08731,"z":4.86},"verdict":"adopt"}} |
| key_role.switch_on_returns | final_gates_shipped_lam | diagnostic | DIAGNOSTIC, never adoptable: the same rows, gates and score with the one lam table actually written to data/returns_params.json by the refit (fitted on every season, so in-sample for 2021-26), against today's gates with origin/main's lam table. Shows the number as the page will serve it; no verdict reads it. | 2026-12-29T05:10:19 | {"ALL":{"adopt":true,"gated_arm":1054,"gated_by_season":{"2021":[112,217],"2022":[93,190],"2023":[77,165],"2024":[90,191],"2025":[99,195],"2026":[52,96]},"gated_control":523,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.11363,"mae_a":4.0841,"mae_b":3.9705,"n":535,"pct":0.02782,"se":0.05704,"z":1.99},"2022":{"gain":0.27649,"mae_a":3.7805,"mae_b":3.504,"n":482,"pct":0.07314,"se":0.0828,"z":3.34},"2023":{"gain":0.14282,"mae_a":3.8715,"mae_b":3.7287,"n":498,"pct":0.03689,"se":0.04621,"z":3.09},"2024":{"gain":0.19337,"mae_a":3.9431,"mae_b":3.7497,"n":434,"pct":0.04904,"se":0.06968,"z":2.78},"2025":{"gain":0.13217,"mae_a":3.8532,"mae_b":3.7211,"n":518,"pct":0.0343,"se":0.04499,"z":2.94},"2026":{"gain":0.24048,"mae_a":3.8256,"mae_b":3.5851,"n":218,"pct":0.06286,"se":0.07154,"z":3.36}},"pick_right":{"change":0.0164,"control":0.579,"pairs":96389,"path":0.5954,"se":0.00427,"se_clusters":"season","seasons":{"2021":{"change":0.0171,"control":0.5779,"pairs":19703,"path":0.595},"2022":{"change":0.01981,"control":0.5746,"pairs":16381,"path":0.5944},"2023":{"change":0.0036,"control":0.6044,"pairs":20704,"path":0.608},"2024":{"change":0.02851,"control":0.563,"pairs":14589,"path":0.5915},"2025":{"change":0.01042,"control":0.574,"pairs":20931,"path":0.5844},"2026":{"change":0.0517,"control":0.5565,"pairs":4081,"path":0.6082}},"z":3.84},"pick_right_ok":true,"pooled":{"gain":0.1832,"mae_a":3.893,"mae_b":3.7098,"n":2685,"pct":0.047,"se":0.0259,"seasons":6,"z":7.06},"pooled_rows":{"gain":0.17505,"mae_a":3.9018,"mae_b":3.7268,"n":2685,"pct":0.04486,"se":0.02569,"z":6.81},"reasons":[],"rows":2685,"season_block":[],"season_check":[],"targeted":{"gain":0.55648,"mae_a":3.6807,"mae_b":3.1242,"n":844,"pct":0.15119,"se":0.08062,"z":6.9},"verdict":"adopt"},"RB":{"adopt":true,"gated_arm":258,"gated_by_season":{"2021":[47,68],"2022":[24,42],"2023":[21,40],"2024":[29,46],"2025":[21,38],"2026":[18,24]},"gated_control":160,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.04233,"mae_a":3.9108,"mae_b":3.8684,"n":119,"pct":0.01082,"se":0.08978,"z":0.47},"2022":{"gain":0.30715,"mae_a":4.304,"mae_b":3.9968,"n":90,"pct":0.07136,"se":0.14678,"z":2.09},"2023":{"gain":0.17412,"mae_a":3.9196,"mae_b":3.7455,"n":88,"pct":0.04442,"se":0.13306,"z":1.31},"2024":{"gain":0.25884,"mae_a":3.9271,"mae_b":3.6683,"n":77,"pct":0.06591,"se":0.23952,"z":1.08},"2025":{"gain":0.26441,"mae_a":3.2609,"mae_b":2.9964,"n":75,"pct":0.08108,"se":0.12597,"z":2.1},"2026":{"gain":-0.04269,"mae_a":3.8676,"mae_b":3.9103,"n":45,"pct":-0.01104,"se":0.10032,"z":-0.43}},"pick_right":{"change":0.01222,"control":0.5868,"pairs":7241,"path":0.599,"se":0.00701,"se_clusters":"season","seasons":{"2021":{"change":0.00396,"control":0.5831,"pairs":2526,"path":0.5871},"2022":{"change":0.02778,"control":0.5795,"pairs":1170,"path":0.6073},"2023":{"change":-0.00562,"control":0.6012,"pairs":1245,"path":0.5956},"2024":{"change":0.0062,"control":0.5624,"pairs":1129,"path":0.5686},"2025":{"change":0.04676,"control":0.6049,"pairs":834,"path":0.6517},"2026":{"change":0.02077,"control":0.6231,"pairs":337,"path":0.6439}},"z":1.74},"pick_right_ok":true,"pooled":{"gain":0.1674,"mae_a":3.865,"mae_b":3.6976,"n":494,"pct":0.0433,"se":0.0602,"seasons":6,"z":2.78},"pooled_rows":{"gain":0.17377,"mae_a":3.8839,"mae_b":3.7101,"n":494,"pct":0.04474,"se":0.05975,"z":2.91},"reasons":[],"rows":494,"season_block":[],"season_check":[],"targeted":{"gain":0.65463,"mae_a":3.4098,"mae_b":2.7552,"n":131,"pct":0.19198,"se":0.22085,"z":2.96},"verdict":"adopt"},"TE":{"adopt":true,"gated_arm":150,"gated_by_season":{"2021":[6,25],"2022":[10,36],"2023":[8,25],"2024":[7,27],"2025":[7,27],"2026":[2,10]},"gated_control":40,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.12654,"mae_a":2.896,"mae_b":2.7695,"n":95,"pct":0.04369,"se":0.09386,"z":1.35},"2022":{"gain":0.49307,"mae_a":2.775,"mae_b":2.2819,"n":94,"pct":0.17769,"se":0.2164,"z":2.28},"2023":{"gain":0.42436,"mae_a":2.8999,"mae_b":2.4755,"n":71,"pct":0.14634,"se":0.21505,"z":1.97},"2024":{"gain":0.2352,"mae_a":2.6699,"mae_b":2.4347,"n":76,"pct":0.0881,"se":0.14374,"z":1.64},"2025":{"gain":0.17817,"mae_a":3.1796,"mae_b":3.0014,"n":99,"pct":0.05604,"se":0.13379,"z":1.33},"2026":{"gain":0.70411,"mae_a":3.0414,"mae_b":2.3373,"n":27,"pct":0.23151,"se":0.39006,"z":1.81}},"pick_right":{"change":0.02531,"control":0.6022,"pairs":7427,"path":0.6275,"se":0.00517,"se_clusters":"season","seasons":{"2021":{"change":0.03195,"control":0.6062,"pairs":1596,"path":0.6382},"2022":{"change":0.03235,"control":0.5739,"pairs":1731,"path":0.6063},"2023":{"change":0.0018,"control":0.6577,"pairs":1113,"path":0.6595},"2024":{"change":0.03168,"control":0.616,"pairs":1168,"path":0.6477},"2025":{"change":0.01789,"control":0.5877,"pairs":1677,"path":0.6055},"2026":{"change":0.08451,"control":0.5246,"pairs":142,"path":0.6092}},"z":4.9},"pick_right_ok":true,"pooled":{"gain":0.3602,"mae_a":2.9103,"mae_b":2.55,"n":462,"pct":0.1238,"se":0.0902,"seasons":6,"z":4.0},"pooled_rows":{"gain":0.30958,"mae_a":2.904,"mae_b":2.5945,"n":462,"pct":0.1066,"se":0.07318,"z":4.23},"reasons":[],"rows":462,"season_block":[],"season_check":[],"targeted":{"gain":1.34906,"mae_a":3.3227,"mae_b":1.9736,"n":106,"pct":0.40601,"se":0.29248,"z":4.61},"verdict":"adopt"},"WR":{"adopt":true,"gated_arm":646,"gated_by_season":{"2021":[59,124],"2022":[59,112],"2023":[48,100],"2024":[54,118],"2025":[71,130],"2026":[32,62]},"gated_control":323,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.13624,"mae_a":4.5,"mae_b":4.3638,"n":321,"pct":0.03028,"se":0.08543,"z":1.59},"2022":{"gain":0.19892,"mae_a":3.9395,"mae_b":3.7406,"n":298,"pct":0.05049,"se":0.10306,"z":1.93},"2023":{"gain":0.07573,"mae_a":4.0625,"mae_b":3.9868,"n":339,"pct":0.01864,"se":0.04444,"z":1.7},"2024":{"gain":0.16412,"mae_a":4.2918,"mae_b":4.1277,"n":281,"pct":0.03824,"se":0.0823,"z":1.99},"2025":{"gain":0.0901,"mae_a":4.1762,"mae_b":4.0861,"n":344,"pct":0.02158,"se":0.0521,"z":1.73},"2026":{"gain":0.24202,"mae_a":3.9577,"mae_b":3.7156,"n":146,"pct":0.06115,"se":0.0656,"z":3.69}},"pick_right":{"change":0.01596,"control":0.5762,"pairs":81721,"path":0.5922,"se":0.00458,"se_clusters":"season","seasons":{"2021":{"change":0.01771,"control":0.5742,"pairs":15581,"path":0.5919},"2022":{"change":0.01751,"control":0.5743,"pairs":13480,"path":0.5918},"2023":{"change":0.00433,"control":0.6013,"pairs":18346,"path":0.6057},"2024":{"change":0.03026,"control":0.558,"pairs":12292,"path":0.5883},"2025":{"change":0.00809,"control":0.5713,"pairs":18420,"path":0.5794},"2026":{"change":0.0533,"control":0.5515,"pairs":3602,"path":0.6048}},"z":3.49},"pick_right_ok":true,"pooled":{"gain":0.1512,"mae_a":4.1546,"mae_b":4.0034,"n":1729,"pct":0.0364,"se":0.0306,"seasons":6,"z":4.94},"pooled_rows":{"gain":0.13946,"mae_a":4.1736,"mae_b":4.0341,"n":1729,"pct":0.03342,"se":0.0309,"z":4.51},"reasons":[],"rows":1729,"season_block":[],"season_check":[],"targeted":{"gain":0.39689,"mae_a":3.8016,"mae_b":3.4047,"n":607,"pct":0.1044,"se":0.08782,"z":4.52},"verdict":"adopt"},"lam_new":{"RB/carry_share":{"lam":0.147,"n":220,"n_no_with":77,"ratio_no_with":0.832},"RB/share":{"lam":0.058,"n":220,"n_no_with":77,"ratio_no_with":0.641},"TE/share":{"lam":0.137,"n":155,"n_no_with":18,"ratio_no_with":0.17},"WR/share":{"lam":0.257,"n":596,"n_no_with":111,"ratio_no_with":0.503}},"lam_new_source":"data/returns_params.json","lam_old":{"RB/carry_share":{"lam":0.148,"n":153,"n_no_with":40,"ratio_no_with":0.666},"RB/share":{"lam":0.062,"n":153,"n_no_with":40,"ratio_no_with":0.638},"TE/share":{"lam":0.136,"n":41,"n_no_with":6,"ratio_no_with":0.19},"WR/share":{"lam":0.19,"n":312,"n_no_with":52,"ratio_no_with":0.483}}} |
| key_role.switch_on_returns | r1_joint_reproduced | diagnostic | DIAGNOSTIC, never adoptable (harness check): round 1's key_role.joint_A returns block re-run unchanged (each season at its nested picks); it must reproduce +4.01% (z 6.54) pooled and pick-right 0.5769 -> 0.5927, else the scorer or the row pack has drifted and no round 2 number is reported until that is explained. | 2026-12-29T05:10:19 | {"expected":{"control":0.5769,"path":0.5927,"pct":0.0401,"z":6.54},"got":{"control":0.5769,"path":0.5927,"pct":0.0401,"z":6.54},"reproduced":true} |
| key_role.switch_on_returns | final_gates_candidate_lam_preview | diagnostic | DIAGNOSTIC, never adoptable (registered after the primary was scored, because the switch-on refit was not written): final_gates_shipped_lam's comparison with the lam table the switch-on refit would write (returns_fit.fit_lam on events gated at the final values), in-sample. | 2026-12-29T05:18:21 | {"ALL":{"adopt":true,"gated_arm":1054,"gated_by_season":{"2021":[112,217],"2022":[93,190],"2023":[77,165],"2024":[90,191],"2025":[99,195],"2026":[52,96]},"gated_control":523,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.11363,"mae_a":4.0841,"mae_b":3.9705,"n":535,"pct":0.02782,"se":0.05704,"z":1.99},"2022":{"gain":0.27649,"mae_a":3.7805,"mae_b":3.504,"n":482,"pct":0.07314,"se":0.0828,"z":3.34},"2023":{"gain":0.14282,"mae_a":3.8715,"mae_b":3.7287,"n":498,"pct":0.03689,"se":0.04621,"z":3.09},"2024":{"gain":0.19337,"mae_a":3.9431,"mae_b":3.7497,"n":434,"pct":0.04904,"se":0.06968,"z":2.78},"2025":{"gain":0.13217,"mae_a":3.8532,"mae_b":3.7211,"n":518,"pct":0.0343,"se":0.04499,"z":2.94},"2026":{"gain":0.24048,"mae_a":3.8256,"mae_b":3.5851,"n":218,"pct":0.06286,"se":0.07154,"z":3.36}},"pick_right":{"change":0.0164,"control":0.579,"pairs":96389,"path":0.5954,"se":0.00427,"se_clusters":"season","seasons":{"2021":{"change":0.0171,"control":0.5779,"pairs":19703,"path":0.595},"2022":{"change":0.01981,"control":0.5746,"pairs":16381,"path":0.5944},"2023":{"change":0.0036,"control":0.6044,"pairs":20704,"path":0.608},"2024":{"change":0.02851,"control":0.563,"pairs":14589,"path":0.5915},"2025":{"change":0.01042,"control":0.574,"pairs":20931,"path":0.5844},"2026":{"change":0.0517,"control":0.5565,"pairs":4081,"path":0.6082}},"z":3.84},"pick_right_ok":true,"pooled":{"gain":0.1832,"mae_a":3.893,"mae_b":3.7098,"n":2685,"pct":0.047,"se":0.0259,"seasons":6,"z":7.06},"pooled_rows":{"gain":0.17505,"mae_a":3.9018,"mae_b":3.7268,"n":2685,"pct":0.04486,"se":0.02569,"z":6.81},"reasons":[],"rows":2685,"season_block":[],"season_check":[],"targeted":{"gain":0.55648,"mae_a":3.6807,"mae_b":3.1242,"n":844,"pct":0.15119,"se":0.08062,"z":6.9},"verdict":"adopt"},"RB":{"adopt":true,"gated_arm":258,"gated_by_season":{"2021":[47,68],"2022":[24,42],"2023":[21,40],"2024":[29,46],"2025":[21,38],"2026":[18,24]},"gated_control":160,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.04233,"mae_a":3.9108,"mae_b":3.8684,"n":119,"pct":0.01082,"se":0.08978,"z":0.47},"2022":{"gain":0.30715,"mae_a":4.304,"mae_b":3.9968,"n":90,"pct":0.07136,"se":0.14678,"z":2.09},"2023":{"gain":0.17412,"mae_a":3.9196,"mae_b":3.7455,"n":88,"pct":0.04442,"se":0.13306,"z":1.31},"2024":{"gain":0.25884,"mae_a":3.9271,"mae_b":3.6683,"n":77,"pct":0.06591,"se":0.23952,"z":1.08},"2025":{"gain":0.26441,"mae_a":3.2609,"mae_b":2.9964,"n":75,"pct":0.08108,"se":0.12597,"z":2.1},"2026":{"gain":-0.04269,"mae_a":3.8676,"mae_b":3.9103,"n":45,"pct":-0.01104,"se":0.10032,"z":-0.43}},"pick_right":{"change":0.01222,"control":0.5868,"pairs":7241,"path":0.599,"se":0.00701,"se_clusters":"season","seasons":{"2021":{"change":0.00396,"control":0.5831,"pairs":2526,"path":0.5871},"2022":{"change":0.02778,"control":0.5795,"pairs":1170,"path":0.6073},"2023":{"change":-0.00562,"control":0.6012,"pairs":1245,"path":0.5956},"2024":{"change":0.0062,"control":0.5624,"pairs":1129,"path":0.5686},"2025":{"change":0.04676,"control":0.6049,"pairs":834,"path":0.6517},"2026":{"change":0.02077,"control":0.6231,"pairs":337,"path":0.6439}},"z":1.74},"pick_right_ok":true,"pooled":{"gain":0.1674,"mae_a":3.865,"mae_b":3.6976,"n":494,"pct":0.0433,"se":0.0602,"seasons":6,"z":2.78},"pooled_rows":{"gain":0.17377,"mae_a":3.8839,"mae_b":3.7101,"n":494,"pct":0.04474,"se":0.05975,"z":2.91},"reasons":[],"rows":494,"season_block":[],"season_check":[],"targeted":{"gain":0.65463,"mae_a":3.4098,"mae_b":2.7552,"n":131,"pct":0.19198,"se":0.22085,"z":2.96},"verdict":"adopt"},"TE":{"adopt":true,"gated_arm":150,"gated_by_season":{"2021":[6,25],"2022":[10,36],"2023":[8,25],"2024":[7,27],"2025":[7,27],"2026":[2,10]},"gated_control":40,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.12654,"mae_a":2.896,"mae_b":2.7695,"n":95,"pct":0.04369,"se":0.09386,"z":1.35},"2022":{"gain":0.49307,"mae_a":2.775,"mae_b":2.2819,"n":94,"pct":0.17769,"se":0.2164,"z":2.28},"2023":{"gain":0.42436,"mae_a":2.8999,"mae_b":2.4755,"n":71,"pct":0.14634,"se":0.21505,"z":1.97},"2024":{"gain":0.2352,"mae_a":2.6699,"mae_b":2.4347,"n":76,"pct":0.0881,"se":0.14374,"z":1.64},"2025":{"gain":0.17817,"mae_a":3.1796,"mae_b":3.0014,"n":99,"pct":0.05604,"se":0.13379,"z":1.33},"2026":{"gain":0.70411,"mae_a":3.0414,"mae_b":2.3373,"n":27,"pct":0.23151,"se":0.39006,"z":1.81}},"pick_right":{"change":0.02531,"control":0.6022,"pairs":7427,"path":0.6275,"se":0.00517,"se_clusters":"season","seasons":{"2021":{"change":0.03195,"control":0.6062,"pairs":1596,"path":0.6382},"2022":{"change":0.03235,"control":0.5739,"pairs":1731,"path":0.6063},"2023":{"change":0.0018,"control":0.6577,"pairs":1113,"path":0.6595},"2024":{"change":0.03168,"control":0.616,"pairs":1168,"path":0.6477},"2025":{"change":0.01789,"control":0.5877,"pairs":1677,"path":0.6055},"2026":{"change":0.08451,"control":0.5246,"pairs":142,"path":0.6092}},"z":4.9},"pick_right_ok":true,"pooled":{"gain":0.3602,"mae_a":2.9103,"mae_b":2.55,"n":462,"pct":0.1238,"se":0.0902,"seasons":6,"z":4.0},"pooled_rows":{"gain":0.30958,"mae_a":2.904,"mae_b":2.5945,"n":462,"pct":0.1066,"se":0.07318,"z":4.23},"reasons":[],"rows":462,"season_block":[],"season_check":[],"targeted":{"gain":1.34906,"mae_a":3.3227,"mae_b":1.9736,"n":106,"pct":0.40601,"se":0.29248,"z":4.61},"verdict":"adopt"},"WR":{"adopt":true,"gated_arm":646,"gated_by_season":{"2021":[59,124],"2022":[59,112],"2023":[48,100],"2024":[54,118],"2025":[71,130],"2026":[32,62]},"gated_control":323,"guard":null,"passes":true,"path":"2-SE","per_season":{"2021":{"gain":0.13624,"mae_a":4.5,"mae_b":4.3638,"n":321,"pct":0.03028,"se":0.08543,"z":1.59},"2022":{"gain":0.19892,"mae_a":3.9395,"mae_b":3.7406,"n":298,"pct":0.05049,"se":0.10306,"z":1.93},"2023":{"gain":0.07573,"mae_a":4.0625,"mae_b":3.9868,"n":339,"pct":0.01864,"se":0.04444,"z":1.7},"2024":{"gain":0.16412,"mae_a":4.2918,"mae_b":4.1277,"n":281,"pct":0.03824,"se":0.0823,"z":1.99},"2025":{"gain":0.0901,"mae_a":4.1762,"mae_b":4.0861,"n":344,"pct":0.02158,"se":0.0521,"z":1.73},"2026":{"gain":0.24202,"mae_a":3.9577,"mae_b":3.7156,"n":146,"pct":0.06115,"se":0.0656,"z":3.69}},"pick_right":{"change":0.01596,"control":0.5762,"pairs":81721,"path":0.5922,"se":0.00458,"se_clusters":"season","seasons":{"2021":{"change":0.01771,"control":0.5742,"pairs":15581,"path":0.5919},"2022":{"change":0.01751,"control":0.5743,"pairs":13480,"path":0.5918},"2023":{"change":0.00433,"control":0.6013,"pairs":18346,"path":0.6057},"2024":{"change":0.03026,"control":0.558,"pairs":12292,"path":0.5883},"2025":{"change":0.00809,"control":0.5713,"pairs":18420,"path":0.5794},"2026":{"change":0.0533,"control":0.5515,"pairs":3602,"path":0.6048}},"z":3.49},"pick_right_ok":true,"pooled":{"gain":0.1512,"mae_a":4.1546,"mae_b":4.0034,"n":1729,"pct":0.0364,"se":0.0306,"seasons":6,"z":4.94},"pooled_rows":{"gain":0.13946,"mae_a":4.1736,"mae_b":4.0341,"n":1729,"pct":0.03342,"se":0.0309,"z":4.51},"reasons":[],"rows":1729,"season_block":[],"season_check":[],"targeted":{"gain":0.39689,"mae_a":3.8016,"mae_b":3.4047,"n":607,"pct":0.1044,"se":0.08782,"z":4.52},"verdict":"adopt"},"lam_new":{"RB/carry_share":{"lam":0.147,"n":220,"n_no_with":77,"ratio_no_with":0.832},"RB/share":{"lam":0.058,"n":220,"n_no_with":77,"ratio_no_with":0.641},"TE/share":{"lam":0.137,"n":155,"n_no_with":18,"ratio_no_with":0.17},"WR/share":{"lam":0.257,"n":596,"n_no_with":111,"ratio_no_with":0.503}},"lam_new_source":"returns_fit.fit_lam on returns rows rebuilt with the two gates on (round 2 task 1's scratch rebuild, current 2026, before 12); not written to data/","lam_old":{"RB/carry_share":{"lam":0.148,"n":153,"n_no_with":40,"ratio_no_with":0.666},"RB/share":{"lam":0.062,"n":153,"n_no_with":40,"ratio_no_with":0.638},"TE/share":{"lam":0.136,"n":41,"n_no_with":6,"ratio_no_with":0.19},"WR/share":{"lam":0.19,"n":312,"n_no_with":52,"ratio_no_with":0.483}}} |
| key_role.switch_on_returns_r3 | shipped_state_gate | primary | PRIMARY (round 3, the shipped-state gate; one variant; it can only BLOCK the switch-on, never adopt: the adoption evidence is key_role.switch_on_returns / final_gates_walk_lam, +4.64% miss size, z 6.89, pick-right 57.69% -> 59.36%, accepted by the chief of staff on 29 Dec 2026). WHAT SHIPS: derived_keyrole.ON = True serving only derived_keyrole.SERVED (returns.LEAD RB 0.10, WR 0.10, TE 0.04; returns.INFLATED RB 0.0125, WR 0.00625, TE 0.0125), every other derived name HELD at today's value; data/returns_params.json 'lam' replaced by returns_fit.fit_lam on the return events gated at those values, fitted on all the data we have (the file's own current 2026 and before 12), every other key of the file byte for byte as on origin/main. The events are a committed pack in scripts/dev/keyrole/ and the table is written by a committed script there, so the lam is reproducible from committed inputs. Expected table (round 2 task 1's rebuild): RB/carry_share 0.147, RB/share 0.058, WR/share 0.257, TE/share 0.137; a table further than 0.005 from any of these is still written (the data-derived value is the fit on the data we have) and the difference and its cause are reported. PASS, all three: (1) REPRODUCIBLE: the committed script run on the committed pack gives a 'lam' equal to the file's, exactly, on two runs, and the file differs from origin/main's in 'lam' only. (2) AS SERVED: the registered diagnostic key_role.switch_on_returns / final_gates_shipped_lam (scripts/dev/keyrole/r2_score.py --record: the same 2,685 rows 2021-26, both gates at the final values with the file's lam table in every season, against today's gates with origin/main's table; miss size = MAE against actual league fantasy points, paired, SE clustered by team-game; close-pair pick-right on pairs within 3 points) has, in the ALL cell, pooled miss size z >= -1, pooled close-pair pick-right z >= -1, and no season 2021-26 below z -2 (2026 one season among them). The table is in-sample for 2021-26, so a good number here proves nothing and is not quoted as a gain; only a bad one counts. RB, WR and TE cells are reported pooled and season by season with the same three bars; a position season below z -2 is named for the chief of staff (it would need a season-guard entry under the 24-25 Dec rule) but does not change this verdict, as in round 2 (the switch is by name, not by position). (3) ONLY THE TWO: with ON True, derived_keyrole.get returns today's object for every HELD name and the derived value for the two SERVED names (tests.test_derived_keyrole), and the harness check r1_joint_reproduced still gives +4.01% (z 6.54). SEEDS: 0 refit arms (no trees or boosted models; lam is a closed-form ratio): deterministic, 1 run is the whole evidence, the 3-seed rule does not apply. OUTCOME: passes -> ON stays True with this table and no season-guard entry (the adopted test, final_gates_walk_lam, has no season below z -2 in any cell: RB 2021 z -1.31; round 1's z -2.12 was returns.LEAD alone, which is not what is served). Fails -> ON back to False, data/returns_params.json restored from origin/main, the failure reported to the chief of staff. Every variant run is recorded. | 2026-12-29T06:28:15 | {"as_served":{"cells":{"ALL":{"miss_pct":0.047,"miss_z":7.06,"pick_right":[0.579,0.5954],"pick_right_z":3.84,"rows":2685,"seasons_pct":{"2021":0.02782,"2022":0.07314,"2023":0.03689,"2024":0.04904,"2025":0.0343,"2026":0.06286},"seasons_z":{"2021":1.99,"2022":3.34,"2023":3.09,"2024":2.78,"2025":2.94,"2026":3.36}},"RB":{"miss_pct":0.0433,"miss_z":2.78,"pick_right":[0.5868,0.599],"pick_right_z":1.74,"rows":494,"seasons_pct":{"2021":0.01082,"2022":0.07136,"2023":0.04442,"2024":0.06591,"2025":0.08108,"2026":-0.01104},"seasons_z":{"2021":0.47,"2022":2.09,"2023":1.31,"2024":1.08,"2025":2.1,"2026":-0.43}},"TE":{"miss_pct":0.1238,"miss_z":4.0,"pick_right":[0.6022,0.6275],"pick_right_z":4.9,"rows":462,"seasons_pct":{"2021":0.04369,"2022":0.17769,"2023":0.14634,"2024":0.0881,"2025":0.05604,"2026":0.23151},"seasons_z":{"2021":1.35,"2022":2.28,"2023":1.97,"2024":1.64,"2025":1.33,"2026":1.81}},"WR":{"miss_pct":0.0364,"miss_z":4.94,"pick_right":[0.5762,0.5922],"pick_right_z":3.49,"rows":1729,"seasons_pct":{"2021":0.03028,"2022":0.05049,"2023":0.01864,"2024":0.03824,"2025":0.02158,"2026":0.06115},"seasons_z":{"2021":1.59,"2022":1.93,"2023":1.7,"2024":1.99,"2025":1.73,"2026":3.69}}},"note":"in-sample (one lam table for every season): only a bad number counts; never quoted as a gain","pass":true,"position_seasons_below_z_minus_2":{}},"only_the_two":{"ON":true,"SERVED":["returns.LEAD","returns.INFLATED"],"held_read_today":true,"pass":true,"r1_joint_reproduced":{"control":0.5769,"path":0.5927,"pct":0.0401,"z":6.54},"r1_reproduced":true,"served_read_derived":true},"pass":true,"reproducible":{"file_equals_fit":true,"key_order_same":true,"keys_changed_vs_origin_main":["lam"],"lam_new":{"RB/carry_share":{"lam":0.147,"n":220,"n_no_with":77,"ratio_no_with":0.832},"RB/share":{"lam":0.058,"n":220,"n_no_with":77,"ratio_no_with":0.641},"TE/share":{"lam":0.137,"n":155,"n_no_with":18,"ratio_no_with":0.17},"WR/share":{"lam":0.257,"n":596,"n_no_with":111,"ratio_no_with":0.503}},"lam_old":{"RB/carry_share":{"lam":0.148,"n":153,"n_no_with":40,"ratio_no_with":0.666},"RB/share":{"lam":0.062,"n":153,"n_no_with":40,"ratio_no_with":0.638},"TE/share":{"lam":0.136,"n":41,"n_no_with":6,"ratio_no_with":0.19},"WR/share":{"lam":0.19,"n":312,"n_no_with":52,"ratio_no_with":0.483}},"pass":true,"two_runs_equal":true},"seeds":"none (0 refit arms, 1 deterministic run)"} |
| key_role.switch_on_returns_r3 | board_replay_12 | diagnostic | DIAGNOSTIC, never adoptable: all 12 boards built offline from one cache snapshot at one clock, HEAD (ON True, refitted lam) against origin/main (scripts/dev/boards.py build and diff). Every number and suggestion that moves is listed. Expected to move: later-weeks numbers of counted fill-ins and what reads them (ros.weekly, value, playoff_avg, waiver rows, drops, bids, trades, future lineups, their suggestions). Must NOT move: any this-week projection, chance or range; anything a HELD name feeds (gamble-list signs, the volume-risk flag); any number of a kicked-off player for the week under way. Two traces are owed with numbers: Week 16 ros.weekly moving for 4 rostered players while Week 16 is under way, and team 10's waiver targets 5 -> 0. Each is either a bug (fixed generally, with a synthetic test that fails without the fix) or a correct consequence explained with the numbers. No verdict reads the replay; an unexplained move outside the expected list stops the PR. | 2026-12-29T06:28:15 | not run |

## Round 3: 12-board replay

Registered diagnostic `board_replay_12` (never adoptable; 0 refit arms, 1 deterministic run). Recorded 29 Dec 2026.

**Builds.** BEFORE = origin/main (c9c39aa9). AFTER = this branch (ON True, the refit lam, and the WeekMoves fix below). Same snapshot (`scratchpad/snap`), `boards.py build --teams all --now 2026-12-26T14:00:00Z`. Both sides: 12 of 12 boards, Week 16. Both are the degraded offline kind: no decision matrix, no live statuses, no pre-kickoff projections, the earlier RB/WR/TE model. Warnings are the same on both sides.

**What moved.** 0 of 12 boards identical. 2,170 fields changed: waivers 2,080, players 76, future 10, suggestions 4. This is the same set as round 2's preview, row for row. The fix changes nothing on AFTER (12 of 12 identical with and without it).

Rostered players whose numbers move (before → after):

| team | player | W16 `ros.weekly` | W17 `ros.weekly` | `value` | `playoff_avg` |
|---|---|---|---|---|---|
| 2 | Mike Gesicki TE (newly counted) | 4.9 (same) | 6.34 → 6.16 | 5.62 → 5.53 | 5.6 → 5.5 |
| 5 | Josh Downs WR (newly counted) | 9.4 → 9.0 | 7.81 → 6.89 | 8.61 → 7.95 | 8.6 → 7.9 |
| 7 | Sean Tucker RB (one more absent teammate counts) | 14.3 (same) | 11.03 → 7.72 | 12.66 → 11.01 | 12.7 → 11.0 |
| 10 | Konata Mumpfield WR (new lam; kicked off, final) | 6.8 → 6.9 | 6.71 → 6.98 | 6.75 → 6.94 | 6.8 → 6.9 |
| 11 | Quentin Johnston WR (new lam) | 7.1 → 7.3 | 5.33 → 5.51 | 6.21 → 6.40 | 6.2 → 6.4 |
| 12 | Harrison Wallace III WR (two more count) | 13.1 → 12.4 | 8.82 → 7.72 | 10.96 → 10.06 | 11.0 → 10.1 |

Waivers, suggestions and Future lineups move as in the preview table above:
- Targets: team 2 goes 4 → 6 (Tremble, Raridon join). Team 12 goes 2 → 3 (Shaheed joins; Hill +1.75 → +2.0, Wilson +1.6 → +2.0). Team 10 goes 5 → 0 (trace B).
- Team 7: Marks goes +1.2 → +1.4.
- Drop orders change for teams 5, 7, 10, 11 and 12. The "Role inflated" lists change on 9 boards.
- Suggestions, each quoted before → after:
  - team 7: "Best is Marks, +1.2 a week over Dell, but worth under $1 to your lineup." → "+1.4 a week".
  - team 10: "Best is Gould, +1.8 a week over Mumpfield, but worth under $1 to your lineup." → "No free agent adds 0.5+ points a week to your lineup".
  - team 12: "+0.9 a week rest of season" → "+1.4 a week".
- Future lineups, Week 17 totals: team 2 123.5 → 123.3, team 5 121.2 → 120.2, team 7 127.2 → 123.6, team 12 91.5 → 90.3.

**Must not move: holds.**
- This-week projection, chance and range: 0 fields moved on 12 boards.
- "Players to gamble on": same names, signs, rates and order on all 12 boards.
- Volume-risk flag: 0 moved.
- A kicked-off player's number for the week under way: one moved on this offline build only (Mumpfield, trace A). It cannot move on a live build.

**Trace A: Week 16 `ros.weekly` for 4 players. Verdict: correct consequence (offline build only).**
- Numbers: Downs 9.4 → 9.0, Johnston 7.1 → 7.3 and Wallace 13.1 → 12.4 (none of them kicked off). Mumpfield 6.8 → 6.9 (kicked off, game final).
- Code path: `Returns.adjust` scales every week from this one by the share factor. `waivers.absence_ros` then sets `ros.weekly[this week] = mean(this) × p_play`. Here `this` comes from `Ctx.live_values`, which is `pregame_values` once his team is locked, so on a live build the entry is the frozen pre-kickoff number and the share factor never reaches it.
- Why it moved here: offline the decision matrix is unavailable, so `this` is None and the factor stays in the entry.
- Readers checked:
  - `DropCost` reads this week from `this_vals` (lineup_entry), never `ros.weekly`.
  - The page's this-week number reads the row's own projection, and 0 of those moved.
  - `ros.value` and `playoff_avg` include the entry, so they are frozen with it on a live build.
- Origin/main already applies the same factor to a counted fill-in. The switch only counts more fill-ins.
- Residue for the chief of staff: a live build whose decision matrix fails has the same gap (every this-week number is then the volume model, already flagged by a warning).

**Trace B: team 10's targets 5 → 0. Verdict: bug, fixed generally** (commit f9a59359; test `tests.test_sub_slot_value.WeekMovesLockedDrop`, fails without the fix).
- The tie: `DropCost.key` gives Mumpfield and Herbert the same loss for every one of the 5 adds. For Gould it is −1.10 for both. Herbert has no Week 16 number offline, and Mumpfield's Week 16 points are banked (locked).
- The tie-break is rest of season. Before, Mumpfield 6.75 < Herbert 6.8, so the drop was Mumpfield. After, Mumpfield 6.94 > 6.8, so the drop is Herbert.
- The bug: `WeekMoves` took the kicked-off Mumpfield out of this week's plan, so each add "replaced" his banked 7.7 points:
  - Gould +3.5, Restrepo +3.2, Allen +2.5, Mitchell and Hill also "over Mumpfield";
  - row gains 1.75, 1.6, 1.25, 1.2 and 1.05 a week.
  - `DropCost` already banks a kicked-off drop, so the two methods disagreed.
- Over Herbert the honest gains are 0.2, 0.05, 0.0, 0.0 and 0.55 a week. The first four miss the 0.5 bar. Hill reaches it only in a later run's alternatives.
- Fix: `WeekMoves.gone` keeps a kicked-off drop in this week's plan, as `DropCost` does.
- Proof: origin/main with only the fix also has 0 targets for team 10 (724 waiver fields and 1 suggestion change; every other board identical). The 5 rows came from the bug, not the switch.
- New warnings: none on either side.


## Round 3: project manager's review (29 Dec 2026)

- **Verdict: passes.** The registered primary `key_role.switch_on_returns_r3` / `shipped_state_gate` is a blocking gate, not an adoption test, and it passed all three parts. The adoption evidence stays round 2's `final_gates_walk_lam` (`protocol.verdict` with `protocol.season_check`: adopt, 2-SE path): miss size +4.64% (z 6.89), every season ahead; close-pair pick-right 57.69% → 59.36% (z 4.00). Seeds: 0 refit arms, 1 deterministic run.
- **Re-checked here:** `write_lam.py --check` ("lam matches the pack"); `data/returns_params.json` differs from origin/main in `lam` only, same key order; `ON` True, `SERVED` the two names, all 13 `HELD` names hand back today's object.
- **The checker's one gap, closed (commit f41edaf0):** the RB 2021 season guard the owner's 29 Dec line asks for is now written (section "RB 2021 season guard: written" above). This departs from the round 3 pre-registration's "no season-guard entry" clause and from the chief of staff's point 2; the owner's line binds over both. The guard changes no number.
- **The checker's provenance note:** the scorer's row pack (`.cache/research/keyrole/a_return_rows.json.gz`) is not committed; rebuilt from today's raw data it has one more TE 2026 row (3,095 against 3,094), so `r2_score.py`'s frozen assert stops. With the checks bypassed the numbers are the same to 0.01 (primary +4.64%, z 6.90). Not fixed here.
- **origin/main moved again (PR 165, one-source totals) and was merged in** (conflicts in `.claude/rules/injuries.md` and `reports/owner_decisions.jsonl`, resolved by hand: main's lines, plus this branch's key-role line and the 4 decision lines main lacks). The 12-board replay above was against origin/main c9c39aa9 and was not re-run on the new main.
- **pr_ready on the merged HEAD (full gate):**
  - gate: PASS | numpy: Ran 4592 tests in 544.818s OK (skipped=3) | no numpy: Ran 4592 tests in 504.865s OK (skipped=104)
  - docs: PASS | missing lines and tokens: 0
  - merge: PASS | no conflicts with origin/main
- **Still open for the chief of staff:** an independent review of the `WeekMoves.gone` waiver fix (decision logic); the guard's weekly pair feed for kind `derived_keyrole_value`; the fallback-build gap task 2 named (a kicked-off fill-in's current-week `ros.weekly` when the decision matrix fails).
