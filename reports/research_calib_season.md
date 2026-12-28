# Calib-season: calibration constants and side-fit season weights

<!-- verdicts:start -->
## What the owner decides

Nothing is live. One switch, `scripts/derived_calib.py` `ON = False`, holds every value that passed; off, every number is byte-identical to main (tests/test_derived_calib.py). Turning it on is one decision with three parts the owner may take or leave (a part left out is removed from the table before the switch goes on):

1. **Switch on own_model.RIDGE at QB (1 → 1000) and DEF (1 → 100).** Base QB and DEF numbers move (QB +0.24% fixed, z +1.58, nested z +0.03, pick-right z -0.95; DEF +0.09%, z +1.46, nested z +0.99). No FIELDS_VERSION bump or blend-train rebuild (not Blend positions); the cached median fits and residual packs re-key themselves (the fingerprints follow the switch). No season guard needed: no scored season from 2021 is below z -2 (DEF 2017 z -2.26 is pooled only).
2. **Switch on own_model.RIDGE at WR (1 → 3)** (+0.01%, z +0.22, nested z +0.28; pick-right z +2.58): **needs a FIELDS_VERSION bump and a blend-train rebuild** (the Blend's Base member is fitted by train_blend.py with own_model.RIDGE and blend_model.py records it in each export's spec; both keep today's value until then), and the owner's OK for the push. The gain is inside the noise.
3. **Switch on sim.fit's season weights (d = 0.9)** (mean pinball +0.19%, z +4.72; nested +0.16%, z +6.74; top-projected rows z +5.66; p10-p90 coverage 0.83 → 0.84 as fitted): **needs a data refit** (`sim_fit.py params` for data/sim_params.json, then `research_ranges.py prep` and `params` for data/range_params.json, and the spread re-tuned); nothing live reads sim.fit until then. corr_fit keeps today's table (unscored; it would need the win-odds Brier).

matrix.RIDGE (QB 1000, K 10, DEF 3) rides on the same switch but moves only the benchmark matrix number: no served number reads matrix.fit. No other decision is needed: every other cell stands.

## Verdict table

MAE against fantasy points actually scored and close-pair pick-right first (pooled, seasons at equal weight; the derived value held fixed); z is the fixed pooled MAE z; the path column gives the registered nested path the verdict read. Seasons before 2021 at QB, K and DEF count in the pool only and can never block alone.

| constant | today | derived | pooled gain | z | seasons below -2 | path | decision |
|---|---|---|---|---|---|---|---|
| own_model.CALIB_EDGES QB | today's edges (3,5,7,9,12,15,20) | 1 bin | MAE 8.2618 → 8.2339 (+0.34%); close-pair pick-right 54.52% → 54.22% (z -2.08); n 6,756 (2013-2026) | +2.78 | none | small win: nested +0.28% (z +2.28), targeted z -0.06; verdict adopt | MEASURED-stands: the derived value is a grid edge after the allowed extensions; close-pair pick-right worse (z -2.08) |
| own_model.CALIB_EDGES DEF | today's edges (3,5,7,9,12,15,20) | 1 bin | MAE 5.1591 → 5.1469 (+0.24%); close-pair pick-right 56.48% → 56.44% (z -0.32); n 6,495 (2013-2026) | +2.68 | none | sound: nested +0.11% (z +1.26), targeted z +0.13; verdict adopt | MEASURED-stands: the derived value is a grid edge after the allowed extensions |
| own_model.CALIB_EDGES POOL | today's edges (3,5,7,9,12,15,20) | 1 bin | MAE 6.7404 → 6.7202 (+0.30%); close-pair pick-right 55.80% → 55.68% (z -1.39); n 13,251 (2013-2026) | +3.52 | none | small win: nested +0.22% (z +2.54), targeted z +0.01; verdict adopt | MEASURED-stands: the derived value is a grid edge after the allowed extensions; close-pair pick-right worse (z -1.39) |
| own_model.CALIB_EDGES RB, WR, TE, K | - | - | the probe moves no prediction (asserted) | - | none | - | not read |
| own_model.CALIB_MIN QB | 30 | 320 | MAE 8.2618 → 8.2216 (+0.49%); close-pair pick-right 54.52% → 54.21% (z -2.22); n 6,756 (2013-2026) | +3.40 | none | small win: nested +0.32% (z +3.03), targeted z +1.44; verdict adopt | MEASURED-stands: the derived value is a grid edge after the allowed extensions; close-pair pick-right worse (z -2.22) |
| own_model.CALIB_MIN DEF | 30 | 180 | MAE 5.1591 → 5.1626 (-0.07%); close-pair pick-right 56.48% → 56.30% (z -1.95); n 6,495 (2013-2026) | -0.59 | 2020 z -3.06 (pooled only) | -: nested -0.11% (z -1.02), targeted z -1.57; verdict not adopted | MEASURED-stands: the nested path does not pass the sound path; the derived value held for every season is worse than today's; close-pair pick-right worse (z -1.95) |
| own_model.CALIB_MIN POOL | 30 | 180 | MAE 6.7404 → 6.7272 (+0.20%); close-pair pick-right 55.80% → 55.56% (z -3.07); n 13,251 (2013-2026) | +2.46 | none | small win: nested +0.16% (z +2.12), targeted z -0.00; verdict adopt | MEASURED-stands: close-pair pick-right worse (z -3.07) |
| own_model.CALIB_MIN RB, WR, TE, K | - | - | the probe moves no prediction (asserted) | - | none | - | not read |
| own_model.LAD_EPS RB | 0.25 | 0.125 | MAE 4.6945 → 4.6942 (+0.01%); close-pair pick-right 59.04% → 58.98% (z -1.54); n 6,888 (2021-2026) | +0.48 | none | sound: nested +0.01% (z +0.30), targeted z +0.44; verdict adopt | MEASURED-stands: close-pair pick-right worse (z -1.54) |
| own_model.LAD_EPS WR | 0.25 | 0.125 | MAE 4.6961 → 4.6969 (-0.02%); close-pair pick-right 58.09% → 58.07% (z -1.16); n 11,304 (2021-2026) | -1.80 | none | -: nested -0.01% (z -1.19), targeted z -1.12; verdict not adopted | MEASURED-stands: the nested path does not pass the sound path; the derived value held for every season is worse than today's; close-pair pick-right worse (z -1.16) |
| own_model.LAD_EPS TE | 0.25 | 0.125 | MAE 3.7109 → 3.7114 (-0.01%); close-pair pick-right 59.87% → 59.83% (z -0.96); n 5,106 (2021-2026) | -0.63 | none | -: nested -0.03% (z -1.80), targeted z +0.05; verdict not adopted | MEASURED-stands: the nested path does not pass the sound path; the derived value held for every season is worse than today's |
| own_model.LAD_EPS POOL | 0.25 | 0.125 | MAE 4.4784 → 4.4788 (-0.01%); close-pair pick-right 58.59% → 58.55% (z -2.17); n 23,298 (2021-2026) | -1.09 | none | -: nested -0.01% (z -1.75), targeted z -0.26; verdict not adopted | MEASURED-stands: the nested path does not pass the sound path; the derived value held for every season is worse than today's; close-pair pick-right worse (z -2.17) |
| own_model.LAD_EPS QB, K, DEF | - | - | the probe moves no prediction (asserted) | - | none | - | not read |
| own_model.RIDGE QB | 1 | 1000 | MAE 8.2618 → 8.2422 (+0.24%); close-pair pick-right 54.52% → 54.27% (z -0.95); n 6,756 (2013-2026) | +1.58 | none | sound: nested +0.00% (z +0.03), targeted z +1.50; verdict adopt | PASSES (wired OFF in derived_calib) |
| own_model.RIDGE RB | 1 | 1 | MAE 4.6945 → 4.6945 (+0.00%); close-pair pick-right 59.04% → 59.04% (z +0.00); n 6,888 (2021-2026) | +0.00 | none | sound: nested -0.03% (z -0.31), targeted z -0.12; verdict adopt | MEASURED-stands: the derived value is today's |
| own_model.RIDGE WR | 1 | 3 | MAE 4.6961 → 4.6958 (+0.01%); close-pair pick-right 58.09% → 58.17% (z +2.58); n 11,304 (2021-2026) | +0.22 | none | sound: nested +0.01% (z +0.28), targeted z +0.32; verdict adopt | PASSES (wired OFF in derived_calib) |
| own_model.RIDGE TE | 1 | 1 | MAE 3.7109 → 3.7109 (+0.00%); close-pair pick-right 59.87% → 59.87% (z +0.00); n 5,106 (2021-2026) | +0.00 | none | -: nested -0.01% (z -0.87), targeted z -1.43; verdict not adopted | MEASURED-stands: the derived value is today's; the nested path does not pass the sound path |
| own_model.RIDGE K | 1 | 1 | MAE 3.6650 → 3.6650 (+0.00%); close-pair pick-right 55.60% → 55.60% (z +0.00); n 6,095 (2013-2026) | +0.00 | none | sound: nested +0.00% (z +0.00), targeted z +1.54; verdict adopt | MEASURED-stands: the derived value is today's |
| own_model.RIDGE DEF | 1 | 100 | MAE 5.1591 → 5.1546 (+0.09%); close-pair pick-right 56.48% → 56.46% (z -0.19); n 6,495 (2013-2026) | +1.46 | 2017 z -2.26 (pooled only) | sound: nested +0.05% (z +0.99), targeted z -0.72; verdict adopt | PASSES (wired OFF in derived_calib) |
| matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4'] RB | 0.6 | 0.3 | MAE 4.6945 → 4.6954 (-0.02%); close-pair pick-right 59.04% → 59.02% (z -0.56); n 6,888 (2021-2026) | -1.05 | none | sound: nested +0.00% (z -0.13), targeted z -0.59; verdict adopt | thin (pooled value borrowed; stands): the derived value held for every season is worse than today's |
| matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4'] WR | 0.6 | 0.3 | MAE 4.6961 → 4.6961 (+0.00%); close-pair pick-right 58.09% → 58.02% (z -2.42); n 11,304 (2021-2026) | +0.00 | none | sound: nested +0.00% (z -0.06), targeted z +0.19; verdict adopt | thin (pooled value borrowed; stands): close-pair pick-right worse (z -2.42) |
| matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4'] TE | 0.6 | 0.3 | MAE 3.7109 → 3.7114 (-0.01%); close-pair pick-right 59.87% → 59.86% (z -0.31); n 5,106 (2021-2026) | -0.52 | none | -: nested -0.02% (z -1.86), targeted z -2.17; verdict not adopted | thin (pooled value borrowed; stands): the nested path does not pass the sound path; the derived value held for every season is worse than today's |
| matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4'] POOL | 0.6 | 0.3 | MAE 4.4784 → 4.4788 (-0.01%); close-pair pick-right 58.59% → 58.53% (z -2.50); n 23,298 (2021-2026) | -0.75 | none | sound: nested +0.00% (z -0.84), targeted z -0.16; verdict adopt | MEASURED-stands: the derived value held for every season is worse than today's; close-pair pick-right worse (z -2.50) |
| matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4'] QB, K, DEF | - | - | the probe moves no prediction (asserted) | - | none | - | not read |
| matrix.RIDGE QB | 1 | 1000 | MAE 7.8972 → 7.8749 (+0.28%); close-pair pick-right 54.32% → 54.15% (z -0.31); n 2,953 (2021-2026) | +1.00 | none | sound: nested -0.04% (z -0.23), targeted z +0.50; verdict adopt | PASSES (wired OFF in derived_calib) |
| matrix.RIDGE RB | 1 | 1 | MAE 5.1253 → 5.1253 (+0.00%); close-pair pick-right 56.80% → 56.80% (z +0.00); n 6,888 (2021-2026) | +0.00 | none | sound: nested +0.00% (z -0.26), targeted z +0.47; verdict adopt | MEASURED-stands: inert: the whole grid is within 1 SE of the best; the derived value is today's |
| matrix.RIDGE WR | 1 | 10 | MAE 4.9538 → 4.9543 (-0.01%); close-pair pick-right 57.32% → 57.36% (z +1.36); n 11,304 (2021-2026) | -0.52 | none | sound: nested +0.00% (z -0.12), targeted z -0.16; verdict adopt | MEASURED-stands: the derived value held for every season is worse than today's |
| matrix.RIDGE TE | 1 | 10 | MAE 3.8873 → 3.8858 (+0.04%); close-pair pick-right 58.83% → 58.86% (z +0.58); n 5,106 (2021-2026) | +1.45 | none | -: nested -0.13% (z -1.65), targeted z -1.35; verdict not adopted | MEASURED-stands: the nested path does not pass the sound path |
| matrix.RIDGE K | 1 | 10 | MAE 3.7161 → 3.7157 (+0.01%); close-pair pick-right 54.62% → 54.60% (z -0.89); n 2,594 (2021-2026) | +0.56 | none | sound: nested +0.01% (z +0.74), targeted z +0.39; verdict adopt | PASSES (wired OFF in derived_calib) |
| matrix.RIDGE DEF | 1 | 3 | MAE 4.9184 → 4.9172 (+0.02%); close-pair pick-right 57.21% → 57.22% (z +0.15); n 2,716 (2021-2026) | +0.80 | none | sound: nested +0.05% (z +1.42), targeted z -0.85; verdict adopt | PASSES (wired OFF in derived_calib) |
| sim.SEASON_SHARE (sim.fit: spread and marginals) | [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02] | d = 0.9 (w = 0.9^b) | mean pinball p10-p90 1.9287 → 1.9250 (+0.19%); a range fit has no MAE or pick-right; p10-p90 coverage 0.8307 → 0.8405 (target 0.80); n 24,177 (2021-2026) | +4.72 | none | sound: nested +0.16% (z +6.74), top-projected rows z +5.66; verdict adopt | PASSES (wired OFF in derived_calib) |
| keepers.SEASON_SHARE (keepers_fit carryover and prospect) | [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02] | not derivable from this run | registered rows not buildable offline (Sleeper week-1 stat lines 2020-25 and league drafts: API 403). Diagnostic (Weeks 2-14 rows, n 2,361, targets 2022-26, player SE): MAE 36.58, d 1.0 +0.27% (z +1.84), derived 1.0 = grid edge; close-pair pick-right 62.86% → 62.97% | - | none | not scored as registered | thin (registered rows not scoreable offline): needs the Sleeper week-1 stat lines of 2020-25 and the league's drafts to build the registered rows |
| def_absences.DATA_POLICY (fit_effects, fit_effects_fe) DEF | [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02] | not read | the registered loss (DEF MAE on def_components_eval) does not read DATA_POLICY (static probe, asserted). Diagnostic on points allowed (n 2,982, game SE): fit_effects_fe d 1.0 +0.15% (z +3.58), nested z +3.11, derived 1.0 = grid edge | - | none | not read by the registered loss | not read |

### Every season, per row (derived value fixed; 2026 is one season among them)

- **own_model.CALIB_EDGES QB**: 2013 (pooled only): n 448, MAE 8.749 → 8.730 (z +0.58), pick-right 53.0% → 53.3%; 2014 (pooled only): n 447, MAE 8.568 → 8.565 (z +0.12), pick-right 55.9% → 55.7%; 2015 (pooled only): n 477, MAE 8.295 → 8.283 (z +0.46), pick-right 55.5% → 54.4%; 2016 (pooled only): n 486, MAE 7.785 → 7.724 (z +2.26), pick-right 55.5% → 55.6%; 2017 (pooled only): n 479, MAE 8.446 → 8.394 (z +1.68), pick-right 54.6% → 55.2%; 2018 (pooled only): n 482, MAE 8.713 → 8.707 (z +0.26), pick-right 54.2% → 53.7%; 2019 (pooled only): n 479, MAE 8.983 → 8.912 (z +1.19), pick-right 53.7% → 53.3%; 2020 (pooled only): n 505, MAE 8.766 → 8.686 (z +1.82), pick-right 52.7% → 52.9%; 2021: n 525, MAE 8.199 → 8.174 (z +0.74), pick-right 54.7% → 53.2%; 2022: n 497, MAE 7.566 → 7.569 (z -0.09), pick-right 54.8% → 54.2%; 2023: n 533, MAE 7.849 → 7.795 (z +1.80), pick-right 55.2% → 54.4%; 2024: n 531, MAE 7.924 → 7.976 (z -1.17), pick-right 54.7% → 55.1%; 2025: n 526, MAE 7.928 → 7.864 (z +1.48), pick-right 53.4% → 53.5%; 2026: n 341, MAE 7.894 → 7.894 (z -0.01), pick-right 55.2% → 54.7%.
- **own_model.CALIB_EDGES DEF**: 2013 (pooled only): n 470, MAE 5.516 → 5.515 (z +0.05), pick-right 56.0% → 56.3%; 2014 (pooled only): n 479, MAE 5.590 → 5.572 (z +1.25), pick-right 55.0% → 55.1%; 2015 (pooled only): n 479, MAE 5.503 → 5.493 (z +1.16), pick-right 56.3% → 56.0%; 2016 (pooled only): n 477, MAE 5.106 → 5.075 (z +1.47), pick-right 57.1% → 57.3%; 2017 (pooled only): n 481, MAE 5.322 → 5.321 (z +0.08), pick-right 56.8% → 57.3%; 2018 (pooled only): n 452, MAE 5.274 → 5.264 (z +0.63), pick-right 56.5% → 56.1%; 2019 (pooled only): n 474, MAE 5.559 → 5.556 (z +0.32), pick-right 56.0% → 56.1%; 2020 (pooled only): n 467, MAE 4.924 → 4.917 (z +0.38), pick-right 55.5% → 55.6%; 2021: n 478, MAE 5.058 → 5.051 (z +0.36), pick-right 56.5% → 55.8%; 2022: n 478, MAE 4.709 → 4.711 (z -0.20), pick-right 55.2% → 55.0%; 2023: n 480, MAE 5.205 → 5.192 (z +0.92), pick-right 57.5% → 57.0%; 2024: n 479, MAE 4.809 → 4.811 (z -0.25), pick-right 58.3% → 58.7%; 2025: n 478, MAE 5.050 → 5.008 (z +1.62), pick-right 57.3% → 57.7%; 2026: n 323, MAE 4.603 → 4.570 (z +1.46), pick-right 56.7% → 56.3%.
- **own_model.CALIB_EDGES POOL**: 2013 (pooled only): n 918, MAE 7.093 → 7.084 (z +0.55), pick-right 55.0% → 55.4%; 2014 (pooled only): n 926, MAE 7.027 → 7.017 (z +0.84), pick-right 55.3% → 55.3%; 2015 (pooled only): n 956, MAE 6.896 → 6.885 (z +0.82), pick-right 56.1% → 55.6%; 2016 (pooled only): n 963, MAE 6.458 → 6.412 (z +2.62), pick-right 56.5% → 56.7%; 2017 (pooled only): n 960, MAE 6.881 → 6.854 (z +1.46), pick-right 56.0% → 56.6%; 2018 (pooled only): n 934, MAE 7.049 → 7.041 (z +0.53), pick-right 55.6% → 55.2%; 2019 (pooled only): n 953, MAE 7.280 → 7.243 (z +1.22), pick-right 55.2% → 55.1%; 2020 (pooled only): n 972, MAE 6.920 → 6.875 (z +1.74), pick-right 54.6% → 54.7%; 2021: n 1003, MAE 6.702 → 6.686 (z +0.81), pick-right 55.9% → 54.9%; 2022: n 975, MAE 6.165 → 6.168 (z -0.14), pick-right 55.1% → 54.8%; 2023: n 1013, MAE 6.596 → 6.562 (z +2.15), pick-right 56.8% → 56.1%; 2024: n 1010, MAE 6.447 → 6.475 (z -1.22), pick-right 57.1% → 57.4%; 2025: n 1004, MAE 6.558 → 6.504 (z +1.95), pick-right 55.8% → 56.1%; 2026: n 664, MAE 6.293 → 6.277 (z +0.52), pick-right 56.2% → 55.7%.
- **own_model.CALIB_MIN QB**: 2013 (pooled only): n 448, MAE 8.749 → 8.699 (z +1.25), pick-right 53.0% → 53.3%; 2014 (pooled only): n 447, MAE 8.568 → 8.515 (z +1.15), pick-right 55.9% → 55.7%; 2015 (pooled only): n 477, MAE 8.295 → 8.262 (z +1.30), pick-right 55.5% → 54.4%; 2016 (pooled only): n 486, MAE 7.785 → 7.800 (z -0.39), pick-right 55.5% → 55.6%; 2017 (pooled only): n 479, MAE 8.446 → 8.394 (z +0.71), pick-right 54.6% → 55.2%; 2018 (pooled only): n 482, MAE 8.713 → 8.692 (z +0.60), pick-right 54.2% → 53.7%; 2019 (pooled only): n 479, MAE 8.983 → 8.931 (z +0.91), pick-right 53.7% → 53.3%; 2020 (pooled only): n 505, MAE 8.766 → 8.625 (z +2.42), pick-right 52.7% → 52.9%; 2021: n 525, MAE 8.199 → 8.175 (z +0.78), pick-right 54.7% → 53.3%; 2022: n 497, MAE 7.566 → 7.564 (z +0.03), pick-right 54.8% → 54.2%; 2023: n 533, MAE 7.849 → 7.803 (z +1.87), pick-right 55.2% → 54.4%; 2024: n 531, MAE 7.924 → 7.938 (z -0.49), pick-right 54.7% → 55.1%; 2025: n 526, MAE 7.928 → 7.834 (z +2.79), pick-right 53.4% → 53.5%; 2026: n 341, MAE 7.894 → 7.873 (z +0.53), pick-right 55.2% → 54.5%.
- **own_model.CALIB_MIN DEF**: 2013 (pooled only): n 470, MAE 5.516 → 5.514 (z +0.07), pick-right 56.0% → 56.3%; 2014 (pooled only): n 479, MAE 5.590 → 5.575 (z +1.03), pick-right 55.0% → 55.1%; 2015 (pooled only): n 479, MAE 5.503 → 5.484 (z +2.15), pick-right 56.3% → 56.2%; 2016 (pooled only): n 477, MAE 5.106 → 5.048 (z +2.67), pick-right 57.1% → 56.3%; 2017 (pooled only): n 481, MAE 5.322 → 5.314 (z +0.63), pick-right 56.8% → 56.6%; 2018 (pooled only): n 452, MAE 5.274 → 5.291 (z -0.83), pick-right 56.5% → 56.1%; 2019 (pooled only): n 474, MAE 5.559 → 5.547 (z +0.52), pick-right 56.0% → 56.0%; 2020 (pooled only): n 467, MAE 4.924 → 5.023 (z -3.06), pick-right 55.5% → 55.5%; 2021: n 478, MAE 5.058 → 5.082 (z -0.98), pick-right 56.5% → 56.2%; 2022: n 478, MAE 4.709 → 4.715 (z -0.34), pick-right 55.2% → 55.0%; 2023: n 480, MAE 5.205 → 5.175 (z +1.70), pick-right 57.5% → 56.5%; 2024: n 479, MAE 4.809 → 4.800 (z +0.62), pick-right 58.3% → 58.2%; 2025: n 478, MAE 5.050 → 5.090 (z -1.71), pick-right 57.3% → 57.7%; 2026: n 323, MAE 4.603 → 4.620 (z -0.52), pick-right 56.7% → 56.3%.
- **own_model.CALIB_MIN POOL**: 2013 (pooled only): n 918, MAE 7.093 → 7.083 (z +0.53), pick-right 55.0% → 55.4%; 2014 (pooled only): n 926, MAE 7.027 → 7.023 (z +0.28), pick-right 55.3% → 55.3%; 2015 (pooled only): n 956, MAE 6.896 → 6.882 (z +1.08), pick-right 56.1% → 55.7%; 2016 (pooled only): n 963, MAE 6.458 → 6.403 (z +2.65), pick-right 56.5% → 56.0%; 2017 (pooled only): n 960, MAE 6.881 → 6.838 (z +1.97), pick-right 56.0% → 56.2%; 2018 (pooled only): n 934, MAE 7.049 → 7.061 (z -0.78), pick-right 55.6% → 55.2%; 2019 (pooled only): n 953, MAE 7.280 → 7.249 (z +0.95), pick-right 55.2% → 55.0%; 2020 (pooled only): n 972, MAE 6.920 → 6.938 (z -0.71), pick-right 54.6% → 54.5%; 2021: n 1003, MAE 6.702 → 6.698 (z +0.21), pick-right 55.9% → 55.2%; 2022: n 975, MAE 6.165 → 6.176 (z -0.49), pick-right 55.1% → 54.7%; 2023: n 1013, MAE 6.596 → 6.545 (z +3.42), pick-right 56.8% → 55.8%; 2024: n 1010, MAE 6.447 → 6.449 (z -0.19), pick-right 57.1% → 57.0%; 2025: n 1004, MAE 6.558 → 6.553 (z +0.28), pick-right 55.8% → 56.1%; 2026: n 664, MAE 6.293 → 6.282 (z +0.52), pick-right 56.2% → 55.6%.
- **own_model.LAD_EPS RB**: 2021: n 1225, MAE 4.874 → 4.873 (z +0.55), pick-right 58.6% → 58.7%; 2022: n 1295, MAE 4.502 → 4.500 (z +0.83), pick-right 60.0% → 59.9%; 2023: n 1206, MAE 4.347 → 4.348 (z -0.88), pick-right 59.7% → 59.7%; 2024: n 1177, MAE 4.577 → 4.578 (z -0.89), pick-right 59.0% → 58.9%; 2025: n 1219, MAE 4.921 → 4.922 (z -0.54), pick-right 59.2% → 59.0%; 2026: n 766, MAE 4.947 → 4.944 (z +1.64), pick-right 57.7% → 57.7%.
- **own_model.LAD_EPS WR**: 2021: n 2065, MAE 4.746 → 4.747 (z -1.06), pick-right 57.3% → 57.3%; 2022: n 1952, MAE 4.751 → 4.753 (z -1.50), pick-right 58.1% → 58.1%; 2023: n 2027, MAE 4.536 → 4.535 (z +0.95), pick-right 58.6% → 58.6%; 2024: n 1945, MAE 4.801 → 4.800 (z +0.10), pick-right 58.6% → 58.7%; 2025: n 1978, MAE 4.592 → 4.593 (z -1.39), pick-right 57.6% → 57.6%; 2026: n 1337, MAE 4.751 → 4.752 (z -1.15), pick-right 58.3% → 58.2%.
- **own_model.LAD_EPS TE**: 2021: n 915, MAE 3.745 → 3.748 (z -1.57), pick-right 59.6% → 59.6%; 2022: n 942, MAE 3.524 → 3.527 (z -1.60), pick-right 60.2% → 60.1%; 2023: n 867, MAE 3.563 → 3.562 (z +0.84), pick-right 60.2% → 60.1%; 2024: n 860, MAE 3.743 → 3.741 (z +1.70), pick-right 60.6% → 60.6%; 2025: n 910, MAE 3.805 → 3.806 (z -0.54), pick-right 59.6% → 59.5%; 2026: n 612, MAE 3.885 → 3.885 (z +0.31), pick-right 59.1% → 59.2%.
- **own_model.LAD_EPS POOL**: 2021: n 4205, MAE 4.566 → 4.566 (z -0.93), pick-right 58.0% → 58.0%; 2022: n 4189, MAE 4.398 → 4.399 (z -1.15), pick-right 58.9% → 58.9%; 2023: n 4100, MAE 4.275 → 4.275 (z +0.34), pick-right 59.0% → 59.0%; 2024: n 3982, MAE 4.506 → 4.506 (z +0.14), pick-right 59.0% → 59.0%; 2025: n 4107, MAE 4.516 → 4.516 (z -1.37), pick-right 58.2% → 58.2%; 2026: n 2715, MAE 4.611 → 4.611 (z +0.57), pick-right 58.3% → 58.3%.
- **own_model.RIDGE QB**: 2013 (pooled only): n 448, MAE 8.749 → 8.711 (z +0.64), pick-right 53.0% → 54.1%; 2014 (pooled only): n 447, MAE 8.568 → 8.485 (z +1.87), pick-right 55.9% → 56.0%; 2015 (pooled only): n 477, MAE 8.295 → 8.311 (z -0.39), pick-right 55.5% → 55.7%; 2016 (pooled only): n 486, MAE 7.785 → 7.677 (z +3.10), pick-right 55.5% → 56.2%; 2017 (pooled only): n 479, MAE 8.446 → 8.547 (z -1.68), pick-right 54.6% → 54.6%; 2018 (pooled only): n 482, MAE 8.713 → 8.671 (z +1.79), pick-right 54.2% → 54.3%; 2019 (pooled only): n 479, MAE 8.983 → 8.963 (z +0.54), pick-right 53.7% → 53.5%; 2020 (pooled only): n 505, MAE 8.766 → 8.708 (z +1.79), pick-right 52.7% → 51.5%; 2021: n 525, MAE 8.199 → 8.135 (z +1.07), pick-right 54.7% → 54.9%; 2022: n 497, MAE 7.566 → 7.655 (z -1.17), pick-right 54.8% → 52.9%; 2023: n 533, MAE 7.849 → 7.869 (z -0.43), pick-right 55.2% → 54.0%; 2024: n 531, MAE 7.924 → 7.920 (z +0.16), pick-right 54.7% → 53.4%; 2025: n 526, MAE 7.928 → 7.898 (z +0.92), pick-right 53.4% → 54.9%; 2026: n 341, MAE 7.894 → 7.840 (z +1.24), pick-right 55.2% → 53.9%.
- **own_model.RIDGE RB**: 2021: n 1225, MAE 4.874 → 4.874 (z +0.00), pick-right 58.6% → 58.6%; 2022: n 1295, MAE 4.502 → 4.502 (z +0.00), pick-right 60.0% → 60.0%; 2023: n 1206, MAE 4.347 → 4.347 (z +0.00), pick-right 59.7% → 59.7%; 2024: n 1177, MAE 4.577 → 4.577 (z +0.00), pick-right 59.0% → 59.0%; 2025: n 1219, MAE 4.921 → 4.921 (z +0.00), pick-right 59.2% → 59.2%; 2026: n 766, MAE 4.947 → 4.947 (z +0.00), pick-right 57.7% → 57.7%.
- **own_model.RIDGE WR**: 2021: n 2065, MAE 4.746 → 4.751 (z -1.08), pick-right 57.3% → 57.4%; 2022: n 1952, MAE 4.751 → 4.753 (z -0.37), pick-right 58.1% → 58.2%; 2023: n 2027, MAE 4.536 → 4.535 (z +0.31), pick-right 58.6% → 58.7%; 2024: n 1945, MAE 4.801 → 4.799 (z +0.70), pick-right 58.6% → 58.8%; 2025: n 1978, MAE 4.592 → 4.589 (z +1.74), pick-right 57.6% → 57.6%; 2026: n 1337, MAE 4.751 → 4.749 (z +1.26), pick-right 58.3% → 58.3%.
- **own_model.RIDGE TE**: 2021: n 915, MAE 3.745 → 3.745 (z +0.00), pick-right 59.6% → 59.6%; 2022: n 942, MAE 3.524 → 3.524 (z +0.00), pick-right 60.2% → 60.2%; 2023: n 867, MAE 3.563 → 3.563 (z +0.00), pick-right 60.2% → 60.2%; 2024: n 860, MAE 3.743 → 3.743 (z +0.00), pick-right 60.6% → 60.6%; 2025: n 910, MAE 3.805 → 3.805 (z +0.00), pick-right 59.6% → 59.6%; 2026: n 612, MAE 3.885 → 3.885 (z +0.00), pick-right 59.1% → 59.1%.
- **own_model.RIDGE K**: 2013 (pooled only): n 369, MAE 3.616 → 3.616 (z +0.00), pick-right 54.3% → 54.3%; 2014 (pooled only): n 445, MAE 3.821 → 3.821 (z +0.00), pick-right 55.2% → 55.2%; 2015 (pooled only): n 439, MAE 3.755 → 3.755 (z +0.00), pick-right 54.2% → 54.2%; 2016 (pooled only): n 446, MAE 3.561 → 3.561 (z +0.00), pick-right 55.8% → 55.8%; 2017 (pooled only): n 442, MAE 3.859 → 3.859 (z +0.00), pick-right 58.4% → 58.4%; 2018 (pooled only): n 449, MAE 3.557 → 3.557 (z +0.00), pick-right 55.0% → 55.0%; 2019 (pooled only): n 452, MAE 3.393 → 3.393 (z +0.00), pick-right 56.2% → 56.2%; 2020 (pooled only): n 459, MAE 3.547 → 3.547 (z +0.00), pick-right 58.7% → 58.7%; 2021: n 457, MAE 3.666 → 3.666 (z +0.00), pick-right 55.5% → 55.5%; 2022: n 462, MAE 3.574 → 3.574 (z +0.00), pick-right 52.8% → 52.8%; 2023: n 472, MAE 3.627 → 3.627 (z +0.00), pick-right 54.6% → 54.6%; 2024: n 458, MAE 3.802 → 3.802 (z +0.00), pick-right 56.2% → 56.2%; 2025: n 456, MAE 3.747 → 3.747 (z +0.00), pick-right 56.6% → 56.6%; 2026: n 289, MAE 3.785 → 3.785 (z +0.00), pick-right 54.8% → 54.8%.
- **own_model.RIDGE DEF**: 2013 (pooled only): n 470, MAE 5.516 → 5.497 (z +1.16), pick-right 56.0% → 55.9%; 2014 (pooled only): n 479, MAE 5.590 → 5.584 (z +0.55), pick-right 55.0% → 55.1%; 2015 (pooled only): n 479, MAE 5.503 → 5.486 (z +1.77), pick-right 56.3% → 56.5%; 2016 (pooled only): n 477, MAE 5.106 → 5.097 (z +0.86), pick-right 57.1% → 57.0%; 2017 (pooled only): n 481, MAE 5.322 → 5.335 (z -2.26), pick-right 56.8% → 56.9%; 2018 (pooled only): n 452, MAE 5.274 → 5.275 (z -0.24), pick-right 56.5% → 56.5%; 2019 (pooled only): n 474, MAE 5.559 → 5.562 (z -0.25), pick-right 56.0% → 56.2%; 2020 (pooled only): n 467, MAE 4.924 → 4.934 (z -0.85), pick-right 55.5% → 55.5%; 2021: n 478, MAE 5.058 → 5.050 (z +0.51), pick-right 56.5% → 56.3%; 2022: n 478, MAE 4.709 → 4.700 (z +0.75), pick-right 55.2% → 55.4%; 2023: n 480, MAE 5.205 → 5.201 (z +0.43), pick-right 57.5% → 57.4%; 2024: n 479, MAE 4.809 → 4.791 (z +1.21), pick-right 58.3% → 57.7%; 2025: n 478, MAE 5.050 → 5.036 (z +0.96), pick-right 57.3% → 57.4%; 2026: n 323, MAE 4.603 → 4.615 (z -1.11), pick-right 56.7% → 56.8%.
- **matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4'] RB**: 2021: n 1225, MAE 4.874 → 4.876 (z -0.66), pick-right 58.6% → 58.6%; 2022: n 1295, MAE 4.502 → 4.505 (z -1.88), pick-right 60.0% → 59.9%; 2023: n 1206, MAE 4.347 → 4.348 (z -0.66), pick-right 59.7% → 59.7%; 2024: n 1177, MAE 4.577 → 4.576 (z +0.47), pick-right 59.0% → 59.1%; 2025: n 1219, MAE 4.921 → 4.925 (z -1.68), pick-right 59.2% → 59.2%; 2026: n 766, MAE 4.947 → 4.943 (z +1.45), pick-right 57.7% → 57.8%.
- **matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4'] WR**: 2021: n 2065, MAE 4.746 → 4.750 (z -1.39), pick-right 57.3% → 57.2%; 2022: n 1952, MAE 4.751 → 4.748 (z +1.01), pick-right 58.1% → 58.0%; 2023: n 2027, MAE 4.536 → 4.536 (z -0.12), pick-right 58.6% → 58.5%; 2024: n 1945, MAE 4.801 → 4.800 (z +0.44), pick-right 58.6% → 58.6%; 2025: n 1978, MAE 4.592 → 4.591 (z +0.54), pick-right 57.6% → 57.5%; 2026: n 1337, MAE 4.751 → 4.751 (z -0.38), pick-right 58.3% → 58.3%.
- **matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4'] TE**: 2021: n 915, MAE 3.745 → 3.746 (z -0.56), pick-right 59.6% → 59.5%; 2022: n 942, MAE 3.524 → 3.522 (z +0.55), pick-right 60.2% → 60.2%; 2023: n 867, MAE 3.563 → 3.566 (z -1.53), pick-right 60.2% → 60.2%; 2024: n 860, MAE 3.743 → 3.742 (z +0.48), pick-right 60.6% → 60.6%; 2025: n 910, MAE 3.805 → 3.806 (z -0.62), pick-right 59.6% → 59.6%; 2026: n 612, MAE 3.885 → 3.886 (z -1.17), pick-right 59.1% → 59.2%.
- **matrix.SNAP_DEFAULT + own_model.DEFAULTS['snap4'] POOL**: 2021: n 4205, MAE 4.566 → 4.568 (z -1.56), pick-right 58.0% → 57.9%; 2022: n 4189, MAE 4.398 → 4.397 (z +0.46), pick-right 58.9% → 58.9%; 2023: n 4100, MAE 4.275 → 4.276 (z -1.07), pick-right 59.0% → 59.0%; 2024: n 3982, MAE 4.506 → 4.505 (z +0.76), pick-right 59.0% → 59.0%; 2025: n 4107, MAE 4.516 → 4.516 (z -0.86), pick-right 58.2% → 58.2%; 2026: n 2715, MAE 4.611 → 4.610 (z +0.86), pick-right 58.3% → 58.3%.
- **matrix.RIDGE QB**: 2021: n 525, MAE 8.190 → 8.130 (z +1.01), pick-right 52.1% → 55.0%; 2022: n 497, MAE 7.622 → 7.642 (z -0.25), pick-right 55.7% → 53.4%; 2023: n 533, MAE 7.831 → 7.826 (z +0.09), pick-right 54.6% → 53.5%; 2024: n 531, MAE 7.937 → 7.920 (z +0.56), pick-right 55.3% → 54.3%; 2025: n 526, MAE 7.898 → 7.898 (z +0.01), pick-right 53.3% → 54.9%; 2026: n 341, MAE 7.906 → 7.834 (z +1.50), pick-right 55.0% → 53.9%.
- **matrix.RIDGE RB**: 2021: n 1225, MAE 5.431 → 5.431 (z +0.00), pick-right 56.9% → 56.9%; 2022: n 1295, MAE 5.089 → 5.089 (z +0.00), pick-right 55.2% → 55.2%; 2023: n 1206, MAE 4.671 → 4.671 (z +0.00), pick-right 58.1% → 58.1%; 2024: n 1177, MAE 5.024 → 5.024 (z +0.00), pick-right 55.2% → 55.2%; 2025: n 1219, MAE 5.258 → 5.258 (z +0.00), pick-right 56.5% → 56.5%; 2026: n 766, MAE 5.280 → 5.280 (z +0.00), pick-right 58.9% → 58.9%.
- **matrix.RIDGE WR**: 2021: n 2065, MAE 4.956 → 4.961 (z -1.24), pick-right 57.4% → 57.5%; 2022: n 1952, MAE 5.018 → 5.017 (z +0.68), pick-right 57.4% → 57.5%; 2023: n 2027, MAE 4.850 → 4.852 (z -1.17), pick-right 57.8% → 57.9%; 2024: n 1945, MAE 5.011 → 5.011 (z -0.03), pick-right 57.4% → 57.3%; 2025: n 1978, MAE 4.890 → 4.887 (z +1.61), pick-right 56.4% → 56.5%; 2026: n 1337, MAE 4.998 → 4.997 (z +0.99), pick-right 57.5% → 57.5%.
- **matrix.RIDGE TE**: 2021: n 915, MAE 3.899 → 3.893 (z +1.35), pick-right 58.3% → 58.3%; 2022: n 942, MAE 3.675 → 3.673 (z +0.82), pick-right 59.8% → 59.9%; 2023: n 867, MAE 3.803 → 3.806 (z -1.37), pick-right 59.7% → 59.8%; 2024: n 860, MAE 3.891 → 3.889 (z +1.04), pick-right 59.1% → 59.0%; 2025: n 910, MAE 3.959 → 3.957 (z +1.08), pick-right 56.6% → 56.8%; 2026: n 612, MAE 4.097 → 4.097 (z -0.53), pick-right 59.4% → 59.4%.
- **matrix.RIDGE K**: 2021: n 457, MAE 3.682 → 3.679 (z +1.06), pick-right 55.2% → 55.1%; 2022: n 462, MAE 3.594 → 3.593 (z +0.08), pick-right 52.7% → 52.7%; 2023: n 472, MAE 3.624 → 3.625 (z -1.71), pick-right 53.8% → 53.8%; 2024: n 458, MAE 3.783 → 3.782 (z +0.93), pick-right 56.4% → 56.5%; 2025: n 456, MAE 3.793 → 3.792 (z +0.79), pick-right 56.4% → 56.4%; 2026: n 289, MAE 3.821 → 3.822 (z -0.35), pick-right 53.2% → 53.1%.
- **matrix.RIDGE DEF**: 2021: n 478, MAE 5.087 → 5.086 (z +0.34), pick-right 56.5% → 56.3%; 2022: n 478, MAE 4.685 → 4.685 (z +0.14), pick-right 55.5% → 55.6%; 2023: n 480, MAE 5.212 → 5.212 (z -0.04), pick-right 57.4% → 57.2%; 2024: n 479, MAE 4.847 → 4.852 (z -1.63), pick-right 58.8% → 58.8%; 2025: n 478, MAE 5.042 → 5.040 (z +1.41), pick-right 59.1% → 59.2%; 2026: n 323, MAE 4.636 → 4.628 (z +1.26), pick-right 56.1% → 56.2%.
- **sim.SEASON_SHARE (sim.fit: spread and marginals)**: 2021: n 4343, pinball 1.9787 (nested gain z +0.00, fixed z -1.33); 2022: n 4245, pinball 1.9089 (nested gain z +2.36, fixed z +0.48); 2023: n 4175, pinball 1.9086 (nested gain z +1.48, fixed z +0.47); 2024: n 4210, pinball 1.9255 (nested gain z +6.33, fixed z +4.36); 2025: n 4260, pinball 1.9422 (nested gain z +3.06, fixed z +2.70); 2026: n 2944, pinball 1.9081 (nested gain z +4.37, fixed z +3.88).
- **keepers.SEASON_SHARE (keepers_fit carryover and prospect)**: see Part B, B2 (diagnostic only).
- **def_absences.DATA_POLICY (fit_effects, fit_effects_fe) DEF**: see Part B, B3 (diagnostic only).

Not finished: keepers on the registered rows (needs Sleeper access); corr_fit's Brier; the half-step refinement; the passing values re-scored through the Blend. The other readers of model.season_share (listed in Part B) are not done.
<!-- verdicts:end -->

<!-- part-a:start -->
## Part A: the Base calibration and shrinkage constants

Registered in `reports/registry/calib_season_20261227.jsonl` (idea `base_calib`, primary `nested_rule`) before any score. Base only (own_model through `own_model_eval.walk_window`), rolling origin, paired on identical graded rows, SE clustered by team-game, seasons at equal weight. Window: QB, K, DEF 2013-26 (2013-20 pooled only), RB, WR, TE 2021-26. Today's value is the control and scores exactly 0 (asserted). Nothing live changed: no switch, no file under `data/`.

### Result

6 of 26 cells pass the registered rule: RIDGE QB 1 → 1000 (MAE 8.2618 → 8.2422, +0.24%, z +1.58; nested z +0.03; pick-right z -0.95); RIDGE WR 1 → 3 (MAE 4.6961 → 4.6958, +0.01%, z +0.22; nested z +0.28; pick-right z +2.58); RIDGE DEF 1 → 100 (MAE 5.1591 → 5.1546, +0.09%, z +1.46; nested z +0.99; pick-right z -0.19); matrix.RIDGE QB 1 → 1000 (MAE 7.8972 → 7.8749, +0.28%, z +1.00; nested z -0.23; pick-right z -0.31); matrix.RIDGE K 1 → 10 (MAE 3.7161 → 3.7157, +0.01%, z +0.56; nested z +0.74; pick-right z -0.89); matrix.RIDGE DEF 1 → 3 (MAE 4.9184 → 4.9172, +0.02%, z +0.80; nested z +1.42; pick-right z +0.15). Every other cell is MEASURED-stands. No switch was wired or changed by this task.

### Reader inventory (before any score)

| Constant | Moves the walk at | Not read at | Largest move of the probe (points) |
|---|---|---|---|
| CALIB_EDGES (probe 4) | QB, DEF | RB, WR, TE, K | QB 6.36, DEF 2.05 |
| CALIB_MIN (probe 120) | QB, DEF | RB, WR, TE, K | QB 7.33, DEF 1.90 |
| LAD_EPS (probe 2) | RB, WR, TE | QB, K, DEF | RB 2.35, WR 1.96, TE 2.26 |
| RIDGE (probe 100) | QB, RB, WR, TE, K, DEF | none | QB 6.95, RB 7.18, WR 6.44, TE 4.27, K 1.65, DEF 2.13 |
| SNAP_DEFAULT (probe 0.2) | RB, WR, TE | QB, K, DEF | RB 1.38, WR 1.99, TE 1.72 |

- CALIB_EDGES and CALIB_MIN are read only where the fit is mean + shift and the position is in `CALIB_POS` (QB, RB, WR, TE, DEF): QB and DEF. RB, WR and TE fit the median directly (no shift) and K has no shift, so the constants are not read there (asserted: the probe moves no prediction).
- LAD_EPS is read only by the median fit: RB, WR, TE.
- SNAP_DEFAULT: `snap4` and `snap_x_imp` are inputs at RB, WR and TE only. Rows where it fired: stored snap4 exactly matrix.SNAP_DEFAULT (0.6) with snap_slope 0 (no snap in the window); own_model.DEFAULTS['snap4'] fires only where the field is absent. Graded rows where it fired, by season: RB 128 (2021: 20, 2022: 20, 2023: 15, 2024: 21, 2025: 33, 2026: 19); WR 111 (2021: 27, 2022: 25, 2023: 15, 2024: 18, 2025: 24, 2026: 2); TE 70 (2021: 3, 2022: 22, 2023: 15, 2024: 15, 2025: 15). Training rows where it fired (today's rows): RB 195, WR 192, TE 89. The twin `own_model.DEFAULTS['snap4']` fires only where the field is absent, which is no RB, WR or TE graded row (the row builder always writes the field); it was moved together with the matrix value.
- matrix.RIDGE is read only by `matrix.fit`. Callers of `matrix.Models`: `matrix.py` (the live board's matrix number, a benchmark while every `data/own_switch.json` position is on, and the row cache), `wrap.py` (benchmark and checks), `challengers.py` (bench), `sim_fit.board_projections` (marked benchmark only, never a fit: `write_params` refuses its rows). No served number reads `matrix.fit` today, so matrix.RIDGE is scored on the matrix model's own miss only.
- Blend: `train_blend.py` fits the Base member with `own_model.RIDGE` and `own_model.LAD_EPS`; `blend_model.py` records ridge, LAD settings, CALIB_MODE, CALIB_EDGES and CALIB_MIN in each export's spec. Per constant, below.

### One row per constant x position

MAE is against fantasy points actually scored; pick-right is `pairwise.hit_rate` on close pairs (numbers within 3 points, same position-week). "Fixed" holds the derived value for every season (in-sample); the nested gain scores each season at the value picked on the seasons before it and is what the verdict reads. Targeted rows: starters (top 12 at QB, K, DEF; top 24 at RB, WR, TE on today's number), and for SNAP_DEFAULT the rows where the default fired. POOL = the reader positions together.

| Constant | Pos | n (window) | Today | Nested picks (season scored) | Optimum [95% bootstrap] | Plateau (within 1 SE) | Derived | MAE today → derived (fixed) | Close-pair pick-right today → derived | Nested gain (z) | Targeted z | Seasons below z -2 | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CALIB_EDGES | QB | 6,756 (2013-2026) | today's edges | today's edges (2013), 6 bins (2014-15), 4 bins (2016-17), 1 bin (2018-26) | 1 bin [1 bin, 5 bins] | 1 bin | **1 bin** (lowest, pooled) | 8.2618 → 8.2339 (+0.34%, z +2.78) | 54.52% → 54.22% (z -2.08) | +0.28% (z +2.28) | -0.06 (n 2,628) | none | MEASURED-stands: the derived value is a grid edge after the allowed extensions; close-pair pick-right worse (z -2.08) |
| CALIB_EDGES | DEF | 6,495 (2013-2026) | today's edges | today's edges (2013), 6 bins (2014-15), 4 bins (2016), 1 bin (2017-26) | 1 bin [1 bin, 8 bins] | 1 bin, 2 bins | **1 bin** (lowest, pooled) | 5.1591 → 5.1469 (+0.24%, z +2.68) | 56.48% → 56.44% (z -0.32) | +0.11% (z +1.26) | +0.13 (n 2,628) | none | MEASURED-stands: the derived value is a grid edge after the allowed extensions |
| CALIB_EDGES | POOL | 13,251 (2013-2026) | today's edges | today's edges (2013), 6 bins (2014-15), 4 bins (2016), 1 bin (2017-26) | 1 bin [1 bin, 3 bins] | 1 bin | **1 bin** (lowest, own) | 6.7404 → 6.7202 (+0.30%, z +3.52) | 55.80% → 55.68% (z -1.39) | +0.22% (z +2.54) | +0.01 (n 5,256) | none | MEASURED-stands: the derived value is a grid edge after the allowed extensions; close-pair pick-right worse (z -1.39) |
| CALIB_MIN | QB | 6,756 (2013-2026) | 30 | 30 (2013), 90 (2014), 240 (2015), 180 (2016-20), 320 (2021), 180 (2022-25), 320 (2026) | 320 [180, 320] | 240, 320 | **320** (lowest, own) | 8.2618 → 8.2216 (+0.49%, z +3.40) | 54.52% → 54.21% (z -2.22) | +0.32% (z +3.03) | +1.44 (n 2,628) | none | MEASURED-stands: the derived value is a grid edge after the allowed extensions; close-pair pick-right worse (z -2.22) |
| CALIB_MIN | DEF | 6,495 (2013-2026) | 30 | 30 (2013), 90 (2014), 240 (2015), 180 (2016-20), 120 (2021), 180 (2022-26) | 120 [15, 180] | 15, 20, 30, 60, 120 | **180** (lowest, pooled) | 5.1591 → 5.1626 (-0.07%, z -0.59) | 56.48% → 56.30% (z -1.95) | -0.11% (z -1.02) | -1.57 (n 2,628) | none | MEASURED-stands: the nested path does not pass the sound path; the derived value held for every season is worse than today's; close-pair pick-right worse (z -1.95) |
| CALIB_MIN | POOL | 13,251 (2013-2026) | 30 | 30 (2013), 90 (2014), 240 (2015), 180 (2016-20), 120 (2021), 180 (2022-26) | 180 [90, 240] | 90, 120, 180 | **180** (lowest, own) | 6.7404 → 6.7272 (+0.20%, z +2.46) | 55.80% → 55.56% (z -3.07) | +0.16% (z +2.12) | -0.00 (n 5,256) | none | MEASURED-stands: close-pair pick-right worse (z -3.07) |
| LAD_EPS | RB | 6,888 (2021-2026) | 0.25 | 0.25 (2021-22), 0.03 (2023), 0.5 (2024), 0.125 (2025-26) | 0.06 [0.03, 1] | 0.03, 0.06, 0.125, 0.25, 0.5, 1 | **0.125** (plateau centre, pooled) | 4.6945 → 4.6942 (+0.01%, z +0.48) | 59.04% → 58.98% (z -1.54) | +0.01% (z +0.30) | +0.44 (n 2,184) | none | MEASURED-stands: close-pair pick-right worse (z -1.54) |
| LAD_EPS | WR | 11,304 (2021-2026) | 0.25 | 0.25 (2021-23), 0.5 (2024), 0.125 (2025), 0.5 (2026) | 1 [0.125, 1] | 0.25, 0.5, 1 | **0.125** (plateau centre, pooled) | 4.6961 → 4.6969 (-0.02%, z -1.80) | 58.09% → 58.07% (z -1.16) | -0.01% (z -1.19) | -1.12 (n 2,184) | none | MEASURED-stands: the nested path does not pass the sound path; the derived value held for every season is worse than today's; close-pair pick-right worse (z -1.16) |
| LAD_EPS | TE | 5,106 (2021-2026) | 0.25 | 0.25 (2021-23), 0.5 (2024), 0.125 (2025), 0.5 (2026) | 0.25 [0.03, 1] | 0.03, 0.06, 0.125, 0.25, 0.5 | **0.125** (plateau centre, pooled) | 3.7109 → 3.7114 (-0.01%, z -0.63) | 59.87% → 59.83% (z -0.96) | -0.03% (z -1.80) | +0.05 (n 2,184) | none | MEASURED-stands: the nested path does not pass the sound path; the derived value held for every season is worse than today's |
| LAD_EPS | POOL | 23,298 (2021-2026) | 0.25 | 0.25 (2021-23), 0.5 (2024), 0.125 (2025), 0.5 (2026) | 0.5 [0.03, 1] | 0.03, 0.06, 0.125, 0.25, 0.5 | **0.125** (plateau centre, own) | 4.4784 → 4.4788 (-0.01%, z -1.09) | 58.59% → 58.55% (z -2.17) | -0.01% (z -1.75) | -0.26 (n 6,552) | none | MEASURED-stands: the nested path does not pass the sound path; the derived value held for every season is worse than today's; close-pair pick-right worse (z -2.17) |
| RIDGE | QB | 6,756 (2013-2026) | 1 | 1 (2013), 300 (2014), 1000 (2015), 100 (2016), 1000 (2017), 300 (2018-19), 3000 (2020-22), 300 (2023-26) | 1000 [10, 3000] | 100, 300, 1000, 3000 | **1000** (lowest, own) | 8.2618 → 8.2422 (+0.24%, z +1.58) | 54.52% → 54.27% (z -0.95) | +0.00% (z +0.03) | +1.50 (n 2,628) | none | **PASSES** |
| RIDGE | RB | 6,888 (2021-2026) | 1 | 1 (2021), 30 (2022-24), 1 (2025-26) | 1 [0.03, 30] | 0.1, 0.3, 1, 3, 10, 30 | **1** (plateau centre, own) | 4.6945 → 4.6945 (+0.00%, z +0.00) | 59.04% → 59.04% (z +0.00) | -0.03% (z -0.31) | -0.12 (n 2,184) | none | MEASURED-stands: the derived value is today's |
| RIDGE | WR | 11,304 (2021-2026) | 1 | 1 (2021), 10 (2022), 1 (2023-25), 3 (2026) | 30 [0.03, 100] | 0.03, 0.1, 0.3, 1, 3, 10, 30, 100 | **3** (plateau centre, own) | 4.6961 → 4.6958 (+0.01%, z +0.22) | 58.09% → 58.17% (z +2.58) | +0.01% (z +0.28) | +0.32 (n 2,184) | none | **PASSES** |
| RIDGE | TE | 5,106 (2021-2026) | 1 | 1 (2021), 3 (2022), 1 (2023-26) | 0.3 [0.03, 100] | 0.03, 0.1, 0.3, 1, 3, 10, 30 | **1** (plateau centre, own) | 3.7109 → 3.7109 (+0.00%, z +0.00) | 59.87% → 59.87% (z +0.00) | -0.01% (z -0.87) | -1.43 (n 2,184) | none | MEASURED-stands: the derived value is today's; the nested path does not pass the sound path |
| RIDGE | K | 6,095 (2013-2026) | 1 | 1 (2013), 300 (2014-21), 3 (2022), 1 (2023-26) | 0.3 [0.03, 300] | 0.03, 0.1, 0.3, 1, 3, 10, 300 | **1** (plateau centre, own) | 3.6650 → 3.6650 (+0.00%, z +0.00) | 55.60% → 55.60% (z +0.00) | +0.00% (z +0.00) | +1.54 (n 2,628) | none | MEASURED-stands: the derived value is today's |
| RIDGE | DEF | 6,495 (2013-2026) | 1 | 1 (2013), 100 (2014-20), 1 (2021), 100 (2022-26) | 100 [3, 300] | 100, 300 | **100** (lowest, own) | 5.1591 → 5.1546 (+0.09%, z +1.46) | 56.48% → 56.46% (z -0.19) | +0.05% (z +0.99) | -0.72 (n 2,628) | none | **PASSES** |
| SNAP_DEFAULT | RB | 6,888 (2021-2026) (thin: pooled value) | 0.6 | 0.6 (2021-22), 0.3 (2023), 0.6 (2024), 0.4 (2025-26) | 0.2 [0, 1] | 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1 | **0.3** (plateau centre, pooled) | 4.6945 → 4.6954 (-0.02%, z -1.05) | 59.04% → 59.02% (z -0.56) | -0.00% (z -0.13) | -0.59 (n 128) | none | MEASURED-stands: the derived value held for every season is worse than today's |
| SNAP_DEFAULT | WR | 11,304 (2021-2026) (thin: pooled value) | 0.6 | 0.6 (2021-22), 0.3 (2023), 0.6 (2024), 0.4 (2025-26) | 0 [0, 0.3] | 0 | **0.3** (plateau centre, pooled) | 4.6961 → 4.6961 (+0.00%, z +0.00) | 58.09% → 58.02% (z -2.42) | -0.00% (z -0.06) | +0.19 (n 109) | none | MEASURED-stands: close-pair pick-right worse (z -2.42) |
| SNAP_DEFAULT | TE | 5,106 (2021-2026) (thin: pooled value) | 0.6 | 0.6 (2021-22), 0.3 (2023), 0.6 (2024), 0.4 (2025-26) | 1 [0, 1] | 1 | **0.3** (plateau centre, pooled) | 3.7109 → 3.7114 (-0.01%, z -0.52) | 59.87% → 59.86% (z -0.31) | -0.02% (z -1.86) | -2.17 (n 70) | none | MEASURED-stands: the nested path does not pass the sound path; the derived value held for every season is worse than today's |
| SNAP_DEFAULT | POOL | 23,298 (2021-2026) | 0.6 | 0.6 (2021-22), 0.3 (2023), 0.6 (2024), 0.4 (2025-26) | 0.3 [0, 0.9] | 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6 | **0.3** (plateau centre, own) | 4.4784 → 4.4788 (-0.01%, z -0.75) | 58.59% → 58.53% (z -2.50) | -0.00% (z -0.84) | -0.16 (n 309) | none | MEASURED-stands: the derived value held for every season is worse than today's; close-pair pick-right worse (z -2.50) |

Position rule: one value across positions unless the position's optimum differs from the pooled optimum by more than 2 SE of the difference (joint team-game bootstrap, in grid steps). Own values kept: CALIB_MIN QB (gap 2 steps, SE 0.949). Thin cells (under 300 graded rows on the curve, pooled value borrowed): SNAP_DEFAULT RB (128), SNAP_DEFAULT WR (111), SNAP_DEFAULT TE (70).

### Season by season (derived value held fixed; 2026 is one season among them)

- **CALIB_EDGES QB** (today today's edges → 1 bin): 2013 (pooled only): n 448, MAE 8.749 → 8.730 (z +0.58; nested z +0.00), pick-right 53.0% → 53.3%; 2014 (pooled only): n 447, MAE 8.568 → 8.565 (z +0.12; nested z +0.22), pick-right 55.9% → 55.7%; 2015 (pooled only): n 477, MAE 8.295 → 8.283 (z +0.46; nested z -0.56), pick-right 55.5% → 54.4%; 2016 (pooled only): n 486, MAE 7.785 → 7.724 (z +2.26; nested z +1.26), pick-right 55.5% → 55.6%; 2017 (pooled only): n 479, MAE 8.446 → 8.394 (z +1.68; nested z +1.52), pick-right 54.6% → 55.2%; 2018 (pooled only): n 482, MAE 8.713 → 8.707 (z +0.26; nested z +0.26), pick-right 54.2% → 53.7%; 2019 (pooled only): n 479, MAE 8.983 → 8.912 (z +1.19; nested z +1.19), pick-right 53.7% → 53.3%; 2020 (pooled only): n 505, MAE 8.766 → 8.686 (z +1.82; nested z +1.82), pick-right 52.7% → 52.9%; 2021: n 525, MAE 8.199 → 8.174 (z +0.74; nested z +0.74), pick-right 54.7% → 53.2%; 2022: n 497, MAE 7.566 → 7.569 (z -0.09; nested z -0.09), pick-right 54.8% → 54.2%; 2023: n 533, MAE 7.849 → 7.795 (z +1.80; nested z +1.80), pick-right 55.2% → 54.4%; 2024: n 531, MAE 7.924 → 7.976 (z -1.17; nested z -1.17), pick-right 54.7% → 55.1%; 2025: n 526, MAE 7.928 → 7.864 (z +1.48; nested z +1.48), pick-right 53.4% → 53.5%; 2026: n 341, MAE 7.894 → 7.894 (z -0.01; nested z -0.01), pick-right 55.2% → 54.7%.
- **CALIB_EDGES DEF** (today today's edges → 1 bin): 2013 (pooled only): n 470, MAE 5.516 → 5.515 (z +0.05; nested z +0.00), pick-right 56.0% → 56.3%; 2014 (pooled only): n 479, MAE 5.590 → 5.572 (z +1.25; nested z -1.78), pick-right 55.0% → 55.1%; 2015 (pooled only): n 479, MAE 5.503 → 5.493 (z +1.16; nested z +0.18), pick-right 56.3% → 56.0%; 2016 (pooled only): n 477, MAE 5.106 → 5.075 (z +1.47; nested z -0.24), pick-right 57.1% → 57.3%; 2017 (pooled only): n 481, MAE 5.322 → 5.321 (z +0.08; nested z +0.08), pick-right 56.8% → 57.3%; 2018 (pooled only): n 452, MAE 5.274 → 5.264 (z +0.63; nested z +0.63), pick-right 56.5% → 56.1%; 2019 (pooled only): n 474, MAE 5.559 → 5.556 (z +0.32; nested z +0.32), pick-right 56.0% → 56.1%; 2020 (pooled only): n 467, MAE 4.924 → 4.917 (z +0.38; nested z +0.38), pick-right 55.5% → 55.6%; 2021: n 478, MAE 5.058 → 5.051 (z +0.36; nested z +0.36), pick-right 56.5% → 55.8%; 2022: n 478, MAE 4.709 → 4.711 (z -0.20; nested z -0.20), pick-right 55.2% → 55.0%; 2023: n 480, MAE 5.205 → 5.192 (z +0.92; nested z +0.92), pick-right 57.5% → 57.0%; 2024: n 479, MAE 4.809 → 4.811 (z -0.25; nested z -0.25), pick-right 58.3% → 58.7%; 2025: n 478, MAE 5.050 → 5.008 (z +1.62; nested z +1.62), pick-right 57.3% → 57.7%; 2026: n 323, MAE 4.603 → 4.570 (z +1.46; nested z +1.46), pick-right 56.7% → 56.3%.
- **CALIB_EDGES POOL** (today today's edges → 1 bin): 2013 (pooled only): n 918, MAE 7.093 → 7.084 (z +0.55; nested z +0.00), pick-right 55.0% → 55.4%; 2014 (pooled only): n 926, MAE 7.027 → 7.017 (z +0.84; nested z -0.61), pick-right 55.3% → 55.3%; 2015 (pooled only): n 956, MAE 6.896 → 6.885 (z +0.82; nested z -0.41), pick-right 56.1% → 55.6%; 2016 (pooled only): n 963, MAE 6.458 → 6.412 (z +2.62; nested z +1.00), pick-right 56.5% → 56.7%; 2017 (pooled only): n 960, MAE 6.881 → 6.854 (z +1.46; nested z +1.46), pick-right 56.0% → 56.6%; 2018 (pooled only): n 934, MAE 7.049 → 7.041 (z +0.53; nested z +0.53), pick-right 55.6% → 55.2%; 2019 (pooled only): n 953, MAE 7.280 → 7.243 (z +1.22; nested z +1.22), pick-right 55.2% → 55.1%; 2020 (pooled only): n 972, MAE 6.920 → 6.875 (z +1.74; nested z +1.74), pick-right 54.6% → 54.7%; 2021: n 1003, MAE 6.702 → 6.686 (z +0.81; nested z +0.81), pick-right 55.9% → 54.9%; 2022: n 975, MAE 6.165 → 6.168 (z -0.14; nested z -0.14), pick-right 55.1% → 54.8%; 2023: n 1013, MAE 6.596 → 6.562 (z +2.15; nested z +2.15), pick-right 56.8% → 56.1%; 2024: n 1010, MAE 6.447 → 6.475 (z -1.22; nested z -1.22), pick-right 57.1% → 57.4%; 2025: n 1004, MAE 6.558 → 6.504 (z +1.95; nested z +1.95), pick-right 55.8% → 56.1%; 2026: n 664, MAE 6.293 → 6.277 (z +0.52; nested z +0.52), pick-right 56.2% → 55.7%.
- **CALIB_MIN QB** (today 30 → 320): 2013 (pooled only): n 448, MAE 8.749 → 8.699 (z +1.25; nested z +0.00), pick-right 53.0% → 53.3%; 2014 (pooled only): n 447, MAE 8.568 → 8.515 (z +1.15; nested z -0.85), pick-right 55.9% → 55.7%; 2015 (pooled only): n 477, MAE 8.295 → 8.262 (z +1.30; nested z +1.11), pick-right 55.5% → 54.4%; 2016 (pooled only): n 486, MAE 7.785 → 7.800 (z -0.39; nested z +1.64), pick-right 55.5% → 55.6%; 2017 (pooled only): n 479, MAE 8.446 → 8.394 (z +0.71; nested z +1.89), pick-right 54.6% → 55.2%; 2018 (pooled only): n 482, MAE 8.713 → 8.692 (z +0.60; nested z -0.36), pick-right 54.2% → 53.7%; 2019 (pooled only): n 479, MAE 8.983 → 8.931 (z +0.91; nested z +0.83), pick-right 53.7% → 53.3%; 2020 (pooled only): n 505, MAE 8.766 → 8.625 (z +2.42; nested z +1.43), pick-right 52.7% → 52.9%; 2021: n 525, MAE 8.199 → 8.175 (z +0.78; nested z +0.78), pick-right 54.7% → 53.3%; 2022: n 497, MAE 7.566 → 7.564 (z +0.03; nested z -0.38), pick-right 54.8% → 54.2%; 2023: n 533, MAE 7.849 → 7.803 (z +1.87; nested z +2.38), pick-right 55.2% → 54.4%; 2024: n 531, MAE 7.924 → 7.938 (z -0.49; nested z -0.55), pick-right 54.7% → 55.1%; 2025: n 526, MAE 7.928 → 7.834 (z +2.79; nested z +1.86), pick-right 53.4% → 53.5%; 2026: n 341, MAE 7.894 → 7.873 (z +0.53; nested z +0.53), pick-right 55.2% → 54.5%.
- **CALIB_MIN DEF** (today 30 → 180): 2013 (pooled only): n 470, MAE 5.516 → 5.514 (z +0.07; nested z +0.00), pick-right 56.0% → 56.3%; 2014 (pooled only): n 479, MAE 5.590 → 5.575 (z +1.03; nested z +0.98), pick-right 55.0% → 55.1%; 2015 (pooled only): n 479, MAE 5.503 → 5.484 (z +2.15; nested z -1.01), pick-right 56.3% → 56.2%; 2016 (pooled only): n 477, MAE 5.106 → 5.048 (z +2.67; nested z +2.67), pick-right 57.1% → 56.3%; 2017 (pooled only): n 481, MAE 5.322 → 5.314 (z +0.63; nested z +0.63), pick-right 56.8% → 56.6%; 2018 (pooled only): n 452, MAE 5.274 → 5.291 (z -0.83; nested z -0.83), pick-right 56.5% → 56.1%; 2019 (pooled only): n 474, MAE 5.559 → 5.547 (z +0.52; nested z +0.52), pick-right 56.0% → 56.0%; 2020 (pooled only): n 467, MAE 4.924 → 5.023 (z -3.06; nested z -3.06), pick-right 55.5% → 55.5%; 2021: n 478, MAE 5.058 → 5.082 (z -0.98; nested z -0.87), pick-right 56.5% → 56.2%; 2022: n 478, MAE 4.709 → 4.715 (z -0.34; nested z -0.34), pick-right 55.2% → 55.0%; 2023: n 480, MAE 5.205 → 5.175 (z +1.70; nested z +1.70), pick-right 57.5% → 56.5%; 2024: n 479, MAE 4.809 → 4.800 (z +0.62; nested z +0.62), pick-right 58.3% → 58.2%; 2025: n 478, MAE 5.050 → 5.090 (z -1.71; nested z -1.71), pick-right 57.3% → 57.7%; 2026: n 323, MAE 4.603 → 4.620 (z -0.52; nested z -0.52), pick-right 56.7% → 56.3%.
- **CALIB_MIN POOL** (today 30 → 180): 2013 (pooled only): n 918, MAE 7.093 → 7.083 (z +0.53; nested z +0.00), pick-right 55.0% → 55.4%; 2014 (pooled only): n 926, MAE 7.027 → 7.023 (z +0.28; nested z +0.03), pick-right 55.3% → 55.3%; 2015 (pooled only): n 956, MAE 6.896 → 6.882 (z +1.08; nested z +0.40), pick-right 56.1% → 55.7%; 2016 (pooled only): n 963, MAE 6.458 → 6.403 (z +2.65; nested z +2.65), pick-right 56.5% → 56.0%; 2017 (pooled only): n 960, MAE 6.881 → 6.838 (z +1.97; nested z +1.97), pick-right 56.0% → 56.2%; 2018 (pooled only): n 934, MAE 7.049 → 7.061 (z -0.78; nested z -0.78), pick-right 55.6% → 55.2%; 2019 (pooled only): n 953, MAE 7.280 → 7.249 (z +0.95; nested z +0.95), pick-right 55.2% → 55.0%; 2020 (pooled only): n 972, MAE 6.920 → 6.938 (z -0.71; nested z -0.71), pick-right 54.6% → 54.5%; 2021: n 1003, MAE 6.702 → 6.698 (z +0.21; nested z -0.33), pick-right 55.9% → 55.2%; 2022: n 975, MAE 6.165 → 6.176 (z -0.49; nested z -0.49), pick-right 55.1% → 54.7%; 2023: n 1013, MAE 6.596 → 6.545 (z +3.42; nested z +3.42), pick-right 56.8% → 55.8%; 2024: n 1010, MAE 6.447 → 6.449 (z -0.19; nested z -0.19), pick-right 57.1% → 57.0%; 2025: n 1004, MAE 6.558 → 6.553 (z +0.28; nested z +0.28), pick-right 55.8% → 56.1%; 2026: n 664, MAE 6.293 → 6.282 (z +0.52; nested z +0.52), pick-right 56.2% → 55.6%.
- **LAD_EPS RB** (today 0.25 → 0.125): 2021: n 1225, MAE 4.874 → 4.873 (z +0.55; nested z +0.00), pick-right 58.6% → 58.7%; 2022: n 1295, MAE 4.502 → 4.500 (z +0.83; nested z +0.00), pick-right 60.0% → 59.9%; 2023: n 1206, MAE 4.347 → 4.348 (z -0.88; nested z -0.30), pick-right 59.7% → 59.7%; 2024: n 1177, MAE 4.577 → 4.578 (z -0.89; nested z +0.63), pick-right 59.0% → 58.9%; 2025: n 1219, MAE 4.921 → 4.922 (z -0.54; nested z -0.54), pick-right 59.2% → 59.0%; 2026: n 766, MAE 4.947 → 4.944 (z +1.64; nested z +1.64), pick-right 57.7% → 57.7%.
- **LAD_EPS WR** (today 0.25 → 0.125): 2021: n 2065, MAE 4.746 → 4.747 (z -1.06; nested z +0.00), pick-right 57.3% → 57.3%; 2022: n 1952, MAE 4.751 → 4.753 (z -1.50; nested z +0.00), pick-right 58.1% → 58.1%; 2023: n 2027, MAE 4.536 → 4.535 (z +0.95; nested z +0.00), pick-right 58.6% → 58.6%; 2024: n 1945, MAE 4.801 → 4.800 (z +0.10; nested z -0.51), pick-right 58.6% → 58.7%; 2025: n 1978, MAE 4.592 → 4.593 (z -1.39; nested z -1.39), pick-right 57.6% → 57.6%; 2026: n 1337, MAE 4.751 → 4.752 (z -1.15; nested z -0.40), pick-right 58.3% → 58.2%.
- **LAD_EPS TE** (today 0.25 → 0.125): 2021: n 915, MAE 3.745 → 3.748 (z -1.57; nested z +0.00), pick-right 59.6% → 59.6%; 2022: n 942, MAE 3.524 → 3.527 (z -1.60; nested z +0.00), pick-right 60.2% → 60.1%; 2023: n 867, MAE 3.563 → 3.562 (z +0.84; nested z +0.00), pick-right 60.2% → 60.1%; 2024: n 860, MAE 3.743 → 3.741 (z +1.70; nested z -1.10), pick-right 60.6% → 60.6%; 2025: n 910, MAE 3.805 → 3.806 (z -0.54; nested z -0.54), pick-right 59.6% → 59.5%; 2026: n 612, MAE 3.885 → 3.885 (z +0.31; nested z -1.33), pick-right 59.1% → 59.2%.
- **LAD_EPS POOL** (today 0.25 → 0.125): 2021: n 4205, MAE 4.566 → 4.566 (z -0.93; nested z +0.00), pick-right 58.0% → 58.0%; 2022: n 4189, MAE 4.398 → 4.399 (z -1.15; nested z +0.00), pick-right 58.9% → 58.9%; 2023: n 4100, MAE 4.275 → 4.275 (z +0.34; nested z +0.00), pick-right 59.0% → 59.0%; 2024: n 3982, MAE 4.506 → 4.506 (z +0.14; nested z -0.46), pick-right 59.0% → 59.0%; 2025: n 4107, MAE 4.516 → 4.516 (z -1.37; nested z -1.37), pick-right 58.2% → 58.2%; 2026: n 2715, MAE 4.611 → 4.611 (z +0.57; nested z -1.34), pick-right 58.3% → 58.3%.
- **RIDGE QB** (today 1 → 1000): 2013 (pooled only): n 448, MAE 8.749 → 8.711 (z +0.64; nested z +0.00), pick-right 53.0% → 54.1%; 2014 (pooled only): n 447, MAE 8.568 → 8.485 (z +1.87; nested z +1.13), pick-right 55.9% → 56.0%; 2015 (pooled only): n 477, MAE 8.295 → 8.311 (z -0.39; nested z -0.39), pick-right 55.5% → 55.7%; 2016 (pooled only): n 486, MAE 7.785 → 7.677 (z +3.10; nested z +1.58), pick-right 55.5% → 56.2%; 2017 (pooled only): n 479, MAE 8.446 → 8.547 (z -1.68; nested z -1.68), pick-right 54.6% → 54.6%; 2018 (pooled only): n 482, MAE 8.713 → 8.671 (z +1.79; nested z +1.62), pick-right 54.2% → 54.3%; 2019 (pooled only): n 479, MAE 8.983 → 8.963 (z +0.54; nested z +0.39), pick-right 53.7% → 53.5%; 2020 (pooled only): n 505, MAE 8.766 → 8.708 (z +1.79; nested z +2.08), pick-right 52.7% → 51.5%; 2021: n 525, MAE 8.199 → 8.135 (z +1.07; nested z +0.26), pick-right 54.7% → 54.9%; 2022: n 497, MAE 7.566 → 7.655 (z -1.17; nested z -1.21), pick-right 54.8% → 52.9%; 2023: n 533, MAE 7.849 → 7.869 (z -0.43; nested z -0.59), pick-right 55.2% → 54.0%; 2024: n 531, MAE 7.924 → 7.920 (z +0.16; nested z -0.88), pick-right 54.7% → 53.4%; 2025: n 526, MAE 7.928 → 7.898 (z +0.92; nested z +0.17), pick-right 53.4% → 54.9%; 2026: n 341, MAE 7.894 → 7.840 (z +1.24; nested z +1.27), pick-right 55.2% → 53.9%.
- **RIDGE WR** (today 1 → 3): 2021: n 2065, MAE 4.746 → 4.751 (z -1.08; nested z +0.00), pick-right 57.3% → 57.4%; 2022: n 1952, MAE 4.751 → 4.753 (z -0.37; nested z +0.05), pick-right 58.1% → 58.2%; 2023: n 2027, MAE 4.536 → 4.535 (z +0.31; nested z +0.00), pick-right 58.6% → 58.7%; 2024: n 1945, MAE 4.801 → 4.799 (z +0.70; nested z +0.00), pick-right 58.6% → 58.8%; 2025: n 1978, MAE 4.592 → 4.589 (z +1.74; nested z +0.00), pick-right 57.6% → 57.6%; 2026: n 1337, MAE 4.751 → 4.749 (z +1.26; nested z +1.26), pick-right 58.3% → 58.3%.
- **RIDGE DEF** (today 1 → 100): 2013 (pooled only): n 470, MAE 5.516 → 5.497 (z +1.16; nested z +0.00), pick-right 56.0% → 55.9%; 2014 (pooled only): n 479, MAE 5.590 → 5.584 (z +0.55; nested z +0.55), pick-right 55.0% → 55.1%; 2015 (pooled only): n 479, MAE 5.503 → 5.486 (z +1.77; nested z +1.77), pick-right 56.3% → 56.5%; 2016 (pooled only): n 477, MAE 5.106 → 5.097 (z +0.86; nested z +0.86), pick-right 57.1% → 57.0%; 2017 (pooled only): n 481, MAE 5.322 → 5.335 (z -2.26; nested z -2.26), pick-right 56.8% → 56.9%; 2018 (pooled only): n 452, MAE 5.274 → 5.275 (z -0.24; nested z -0.24), pick-right 56.5% → 56.5%; 2019 (pooled only): n 474, MAE 5.559 → 5.562 (z -0.25; nested z -0.25), pick-right 56.0% → 56.2%; 2020 (pooled only): n 467, MAE 4.924 → 4.934 (z -0.85; nested z -0.85), pick-right 55.5% → 55.5%; 2021: n 478, MAE 5.058 → 5.050 (z +0.51; nested z +0.00), pick-right 56.5% → 56.3%; 2022: n 478, MAE 4.709 → 4.700 (z +0.75; nested z +0.75), pick-right 55.2% → 55.4%; 2023: n 480, MAE 5.205 → 5.201 (z +0.43; nested z +0.43), pick-right 57.5% → 57.4%; 2024: n 479, MAE 4.809 → 4.791 (z +1.21; nested z +1.21), pick-right 58.3% → 57.7%; 2025: n 478, MAE 5.050 → 5.036 (z +0.96; nested z +0.96), pick-right 57.3% → 57.4%; 2026: n 323, MAE 4.603 → 4.615 (z -1.11; nested z -1.11), pick-right 56.7% → 56.8%.
- **SNAP_DEFAULT RB** (today 0.6 → 0.3): 2021: n 1225, MAE 4.874 → 4.876 (z -0.66; nested z +0.00), pick-right 58.6% → 58.6%; 2022: n 1295, MAE 4.502 → 4.505 (z -1.88; nested z +0.00), pick-right 60.0% → 59.9%; 2023: n 1206, MAE 4.347 → 4.348 (z -0.66; nested z -0.66), pick-right 59.7% → 59.7%; 2024: n 1177, MAE 4.577 → 4.576 (z +0.47; nested z +0.00), pick-right 59.0% → 59.1%; 2025: n 1219, MAE 4.921 → 4.925 (z -1.68; nested z -1.58), pick-right 59.2% → 59.2%; 2026: n 766, MAE 4.947 → 4.943 (z +1.45; nested z +1.71), pick-right 57.7% → 57.8%.
- **SNAP_DEFAULT WR** (today 0.6 → 0.3): 2021: n 2065, MAE 4.746 → 4.750 (z -1.39; nested z +0.00), pick-right 57.3% → 57.2%; 2022: n 1952, MAE 4.751 → 4.748 (z +1.01; nested z +0.00), pick-right 58.1% → 58.0%; 2023: n 2027, MAE 4.536 → 4.536 (z -0.12; nested z -0.12), pick-right 58.6% → 58.5%; 2024: n 1945, MAE 4.801 → 4.800 (z +0.44; nested z +0.00), pick-right 58.6% → 58.6%; 2025: n 1978, MAE 4.592 → 4.591 (z +0.54; nested z +0.42), pick-right 57.6% → 57.5%; 2026: n 1337, MAE 4.751 → 4.751 (z -0.38; nested z -0.54), pick-right 58.3% → 58.3%.
- **SNAP_DEFAULT TE** (today 0.6 → 0.3): 2021: n 915, MAE 3.745 → 3.746 (z -0.56; nested z +0.00), pick-right 59.6% → 59.5%; 2022: n 942, MAE 3.524 → 3.522 (z +0.55; nested z +0.00), pick-right 60.2% → 60.2%; 2023: n 867, MAE 3.563 → 3.566 (z -1.53; nested z -1.53), pick-right 60.2% → 60.2%; 2024: n 860, MAE 3.743 → 3.742 (z +0.48; nested z +0.00), pick-right 60.6% → 60.6%; 2025: n 910, MAE 3.805 → 3.806 (z -0.62; nested z -0.76), pick-right 59.6% → 59.6%; 2026: n 612, MAE 3.885 → 3.886 (z -1.17; nested z -1.08), pick-right 59.1% → 59.2%.
- **SNAP_DEFAULT POOL** (today 0.6 → 0.3): 2021: n 4205, MAE 4.566 → 4.568 (z -1.56; nested z +0.00), pick-right 58.0% → 57.9%; 2022: n 4189, MAE 4.398 → 4.397 (z +0.46; nested z +0.00), pick-right 58.9% → 58.9%; 2023: n 4100, MAE 4.275 → 4.276 (z -1.07; nested z -1.07), pick-right 59.0% → 59.0%; 2024: n 3982, MAE 4.506 → 4.505 (z +0.76; nested z +0.00), pick-right 59.0% → 59.0%; 2025: n 4107, MAE 4.516 → 4.516 (z -0.86; nested z -0.89), pick-right 58.2% → 58.2%; 2026: n 2715, MAE 4.611 → 4.610 (z +0.86; nested z +0.96), pick-right 58.3% → 58.3%.

Cells whose derived value is today's (RIDGE RB, RIDGE TE, RIDGE K) score 0 in every season.

### Views (derived value fixed against today's)

| Constant | Pos | Derived | Weeks 1-6 | Weeks 7-12 | Weeks 13-17 | Starters | Rest | Default fired |
|---|---|---|---|---|---|---|---|---|
| CALIB_EDGES | QB | 1 bin | +0.25% (z +1.16, n 2,109) | +0.29% (z +1.40, n 2,461) | +0.51% (z +2.48, n 2,186) | +0.02% (z +0.10, n 2,628) | +0.58% (z +3.58, n 4,128) |  |
| CALIB_EDGES | DEF | 1 bin | +0.16% (z +1.01, n 2,112) | +0.34% (z +2.43, n 2,361) | +0.16% (z +1.03, n 2,022) | +0.19% (z +1.52, n 2,628) | +0.27% (z +2.25, n 3,867) |  |
| CALIB_EDGES | POOL | 1 bin | +0.22% (z +1.46, n 4,221) | +0.31% (z +2.18, n 4,822) | +0.37% (z +2.57, n 4,208) | +0.08% (z +0.67, n 5,256) | +0.46% (z +4.17, n 7,995) |  |
| CALIB_MIN | QB | 320 | +0.45% (z +1.57, n 2,109) | +0.70% (z +2.80, n 2,461) | +0.30% (z +1.50, n 2,186) | +0.28% (z +1.70, n 2,628) | +0.64% (z +3.00, n 4,128) |  |
| CALIB_MIN | DEF | 180 | -0.40% (z -1.50, n 2,112) | +0.19% (z +1.34, n 2,361) | -0.00% (z -0.02, n 2,022) | -0.18% (z -1.12, n 2,628) | +0.02% (z +0.10, n 3,867) |  |
| CALIB_MIN | POOL | 180 | -0.07% (z -0.44, n 4,221) | +0.37% (z +2.79, n 4,822) | +0.25% (z +2.13, n 4,208) | +0.00% (z +0.05, n 5,256) | +0.34% (z +2.81, n 7,995) |  |
| LAD_EPS | RB | 0.125 | -0.02% (z -0.62, n 2,182) | +0.01% (z +0.33, n 2,664) | +0.02% (z +0.99, n 2,042) | +0.01% (z +0.44, n 2,184) | +0.00% (z +0.24, n 4,704) |  |
| LAD_EPS | WR | 0.125 | +0.00% (z +0.19, n 3,715) | -0.02% (z -1.44, n 4,338) | -0.03% (z -2.25, n 3,251) | -0.01% (z -0.36, n 2,184) | -0.02% (z -2.16, n 9,120) |  |
| LAD_EPS | TE | 0.125 | -0.03% (z -0.98, n 1,687) | +0.01% (z +0.42, n 1,984) | -0.03% (z -0.75, n 1,435) | -0.03% (z -1.23, n 2,184) | +0.01% (z +0.45, n 2,922) |  |
| LAD_EPS | POOL | 0.125 | -0.01% (z -0.60, n 7,584) | -0.01% (z -0.55, n 8,986) | -0.01% (z -1.08, n 6,728) | -0.01% (z -0.52, n 6,552) | -0.01% (z -1.06, n 16,746) |  |
| RIDGE | QB | 1000 | +0.33% (z +1.19, n 2,109) | +0.15% (z +0.65, n 2,461) | +0.21% (z +0.75, n 2,186) | +0.49% (z +2.79, n 2,628) | +0.06% (z +0.27, n 4,128) |  |
| RIDGE | WR | 3 | -0.04% (z -0.68, n 3,715) | +0.07% (z +1.31, n 4,338) | -0.03% (z -0.53, n 3,251) | +0.01% (z +0.15, n 2,184) | +0.00% (z +0.11, n 9,120) |  |
| RIDGE | DEF | 100 | +0.06% (z +0.50, n 2,112) | +0.17% (z +1.79, n 2,361) | +0.06% (z +0.57, n 2,022) | +0.03% (z +0.42, n 2,628) | +0.13% (z +1.41, n 3,867) |  |
| SNAP_DEFAULT | RB | 0.3 | -0.03% (z -0.88, n 2,182) | -0.02% (z -0.69, n 2,664) | -0.03% (z -0.82, n 2,042) | -0.01% (z -0.55, n 2,184) | -0.02% (z -0.94, n 4,704) | +0.31% (z +0.51, n 128) |
| SNAP_DEFAULT | WR | 0.3 | -0.01% (z -0.44, n 3,715) | +0.01% (z +0.50, n 4,338) | +0.00% (z +0.05, n 3,251) | -0.00% (z -0.17, n 2,184) | +0.00% (z +0.14, n 9,120) | +3.41% (z n/a, n 111) |
| SNAP_DEFAULT | TE | 0.3 | +0.05% (z +0.98, n 1,687) | -0.07% (z -2.19, n 1,984) | -0.01% (z -0.19, n 1,435) | -0.03% (z -1.81, n 2,184) | +0.02% (z +0.45, n 2,922) | -3.65% (z n/a, n 70) |
| SNAP_DEFAULT | POOL | 0.3 | -0.01% (z -0.31, n 7,584) | -0.01% (z -0.73, n 8,986) | -0.01% (z -0.49, n 6,728) | -0.01% (z -1.27, n 6,552) | -0.00% (z -0.23, n 16,746) | +0.67% (z +0.98, n 309) |

### The curves (pooled MAE at each grid value, seasons at equal weight)

- CALIB_EDGES QB (today 8.2618): 1 bin: 8.2339, 2 bins: 8.2404, 3 bins: 8.2423, 4 bins: 8.2461, 5 bins: 8.2513, 6 bins: 8.2527, 8 bins: 8.2581, 10 bins: 8.2768, 12 bins: 8.2841, 16 bins: 8.2824.
- CALIB_EDGES DEF (today 5.1591): 1 bin: 5.1469, 2 bins: 5.1488, 3 bins: 5.1533, 4 bins: 5.1572, 5 bins: 5.1563, 6 bins: 5.1670, 8 bins: 5.1584, 10 bins: 5.1618, 12 bins: 5.1620, 16 bins: 5.1600.
- CALIB_MIN QB (today 8.2618): 5: 8.2640, 10: 8.2642, 15: 8.2649, 20: 8.2671, 30: 8.2618, 45: 8.2516, 60: 8.2486, 90: 8.2448, 120: 8.2397, 180: 8.2329, 240: 8.2249, 320: 8.2216.
- CALIB_MIN DEF (today 5.1591): 5: 5.1621, 10: 5.1630, 15: 5.1593, 20: 5.1587, 30: 5.1591, 45: 5.1591, 60: 5.1585, 90: 5.1577, 120: 5.1555, 180: 5.1626, 240: 5.1827, 320: 5.2207.
- LAD_EPS RB (today 4.6945): 0.03: 4.6938, 0.06: 4.6936, 0.125: 4.6942, 0.25: 4.6945, 0.5: 4.6948, 1: 4.6965, 2: 4.7018, 4: 4.7184.
- LAD_EPS WR (today 4.6961): 0.03: 4.6979, 0.06: 4.6974, 0.125: 4.6969, 0.25: 4.6961, 0.5: 4.6954, 1: 4.6953, 2: 4.6988, 4: 4.7182.
- LAD_EPS TE (today 3.7109): 0.03: 3.7118, 0.06: 3.7117, 0.125: 3.7114, 0.25: 3.7109, 0.5: 3.7113, 1: 3.7139, 2: 3.7247, 4: 3.7515.
- RIDGE QB (today 8.2618): 0.03: 8.2619, 0.1: 8.2619, 0.3: 8.2620, 1: 8.2618, 3: 8.2611, 10: 8.2558, 30: 8.2534, 100: 8.2507, 300: 8.2462, 1000: 8.2422, 3000: 8.2434.
- RIDGE RB (today 4.6945): 0.03: 4.6981, 0.1: 4.6969, 0.3: 4.6952, 1: 4.6945, 3: 4.6947, 10: 4.6973, 30: 4.7010, 100: 4.7113, 300: 4.7316.
- RIDGE WR (today 4.6961): 0.03: 4.6970, 0.1: 4.6969, 0.3: 4.6965, 1: 4.6961, 3: 4.6958, 10: 4.6944, 30: 4.6936, 100: 4.6950, 300: 4.7046.
- RIDGE TE (today 3.7109): 0.03: 3.7101, 0.1: 3.7101, 0.3: 3.7101, 1: 3.7109, 3: 3.7123, 10: 3.7127, 30: 3.7135, 100: 3.7186, 300: 3.7340.
- RIDGE K (today 3.6650): 0.03: 3.6650, 0.1: 3.6650, 0.3: 3.6649, 1: 3.6650, 3: 3.6652, 10: 3.6662, 30: 3.6671, 100: 3.6674, 300: 3.6673.
- RIDGE DEF (today 5.1591): 0.03: 5.1592, 0.1: 5.1592, 0.3: 5.1591, 1: 5.1591, 3: 5.1589, 10: 5.1582, 30: 5.1610, 100: 5.1546, 300: 5.1565.
- SNAP_DEFAULT RB (today 4.0024): 0: 3.9919, 0.1: 3.9888, 0.2: 3.9888, 0.3: 3.9898, 0.4: 3.9910, 0.5: 3.9948, 0.6: 4.0024, 0.7: 4.0105, 0.8: 4.0191, 0.9: 4.0272, 1: 4.0340.
- SNAP_DEFAULT WR (today 4.4872): 0: 4.2978, 0.1: 4.3078, 0.2: 4.3182, 0.3: 4.3341, 0.4: 4.3736, 0.5: 4.4277, 0.6: 4.4872, 0.7: 4.5463, 0.8: 4.5995, 0.9: 4.6471, 1: 4.6868.
- SNAP_DEFAULT TE (today 3.2931): 0: 3.4771, 0.1: 3.4813, 0.2: 3.4555, 0.3: 3.4135, 0.4: 3.3680, 0.5: 3.3290, 0.6: 3.2931, 0.7: 3.2582, 0.8: 3.2275, 0.9: 3.1980, 1: 3.1697.
- SNAP_DEFAULT POOL (today 4.0112): 0: 4.0003, 0.1: 3.9957, 0.2: 3.9894, 0.3: 3.9842, 0.4: 3.9860, 0.5: 3.9958, 0.6: 4.0112, 0.7: 4.0284, 0.8: 4.0461, 0.9: 4.0632, 1: 4.0786.

SNAP_DEFAULT curves are on the rows where the default fired (as registered); its MAE columns in the table are on every row of the position, because the default also moves the fit.

### Diagnostic: combined set (fixed values, in-sample)

- QB: {'RIDGE': 1000} against today's: MAE 8.2618 → 8.2422 (+0.24%, z +1.58), seasons below z -2: none, pick-right z -0.95: kept.
- RB: no passing cell, nothing to combine.
- WR: {'RIDGE': 3} against today's: MAE 4.6961 → 4.6958 (+0.01%, z +0.22), seasons below z -2: none, pick-right z +2.58: kept.
- TE: no passing cell, nothing to combine.
- K: no passing cell, nothing to combine.
- DEF: {'RIDGE': 100} against today's: MAE 5.1591 → 5.1546 (+0.09%, z +1.46), seasons below z -2: none, pick-right z -0.19: kept.

Each position has at most one passing cell, so the combined set is that cell alone.

### Diagnostic: today's CALIB_EDGES scaled (fixed edges, every season)

| Pos | Scale | n | MAE today → scaled | Gain (z) | Seasons below z -2 |
|---|---|---|---|---|---|
| QB | x0.5 | 6,756 | 8.2618 → 8.2584 | +0.04% (z +0.28) | none |
| QB | x0.75 | 6,756 | 8.2618 → 8.2570 | +0.06% (z +0.67) | none |
| QB | x1.5 | 6,756 | 8.2618 → 8.2617 | +0.00% (z +0.00) | none |
| QB | x2 | 6,756 | 8.2618 → 8.2549 | +0.08% (z +0.66) | none |
| DEF | x0.5 | 6,495 | 5.1591 → 5.1597 | -0.01% (z -0.10) | none |
| DEF | x0.75 | 6,495 | 5.1591 → 5.1607 | -0.03% (z -0.38) | none |
| DEF | x1.5 | 6,495 | 5.1591 → 5.1555 | +0.07% (z +0.70) | none |
| DEF | x2 | 6,495 | 5.1591 → 5.1553 | +0.07% (z +0.72) | none |

### matrix.RIDGE (the matrix model's own MAE; design "own", 2021-26, today's rows)

Not a served number: the matrix model is a benchmark. Scored through `calibrate.walk_seasons` (`calibrate.fit_np`, with the matrix's own median offsets).

| Constant | Pos | n (window) | Today | Nested picks (season scored) | Optimum [95% bootstrap] | Plateau (within 1 SE) | Derived | MAE today → derived (fixed) | Close-pair pick-right today → derived | Nested gain (z) | Targeted z | Seasons below z -2 | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| matrix.RIDGE | QB | 2,953 (2021-2026) | 1 | 1 (2021), 1000 (2022), 10 (2023), 30 (2024), 3 (2025), 10 (2026) | 1000 [1, 1000] | 1, 10, 30, 1000 | **1000** (lowest, own) | 7.8972 → 7.8749 (+0.28%, z +1.00) | 54.32% → 54.15% (z -0.31) | -0.04% (z -0.23) | +0.50 (n 1,092) | none | **PASSES** |
| matrix.RIDGE | RB | 6,888 (2021-2026) | 1 | 1 (2021), 30 (2022), 1 (2023), 3 (2024), 1 (2025-26) | 3000 [0.3, 3000] | 0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000, 3000 | **1** (inert, own) | 5.1253 → 5.1253 (+0.00%, z +0.00) | 56.80% → 56.80% (z +0.00) | -0.00% (z -0.26) | +0.47 (n 2,184) | none | MEASURED-stands: inert: the whole grid is within 1 SE of the best; the derived value is today's |
| matrix.RIDGE | WR | 11,304 (2021-2026) | 1 | 1 (2021), 3 (2022), 10 (2023), 30 (2024-25), 10 (2026) | 30 [0.03, 3000] | 0.03, 0.1, 0.3, 1, 10, 30, 100, 300, 1000 | **10** (plateau centre, own) | 4.9538 → 4.9543 (-0.01%, z -0.52) | 57.32% → 57.36% (z +1.36) | -0.00% (z -0.12) | -0.16 (n 2,184) | none | MEASURED-stands: the derived value held for every season is worse than today's |
| matrix.RIDGE | TE | 5,106 (2021-2026) | 1 | 1 (2021), 3000 (2022), 1 (2023-25), 10 (2026) | 1000 [1, 3000] | 0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000 | **10** (plateau centre, own) | 3.8873 → 3.8858 (+0.04%, z +1.45) | 58.83% → 58.86% (z +0.58) | -0.13% (z -1.65) | -1.35 (n 2,184) | none | MEASURED-stands: the nested path does not pass the sound path |
| matrix.RIDGE | K | 2,594 (2021-2026) | 1 | 1 (2021), 30 (2022), 1 (2023), 10 (2024), 3 (2025-26) | 30 [0.03, 3000] | 0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000 | **10** (plateau centre, own) | 3.7161 → 3.7157 (+0.01%, z +0.56) | 54.62% → 54.60% (z -0.89) | +0.01% (z +0.74) | +0.39 (n 1,092) | none | **PASSES** |
| matrix.RIDGE | DEF | 2,716 (2021-2026) | 1 | 1 (2021), 10 (2022-23), 3 (2024), 10 (2025-26) | 30 [0.1, 3000] | 0.03, 0.1, 0.3, 3, 10, 30 | **3** (plateau centre, own) | 4.9184 → 4.9172 (+0.02%, z +0.80) | 57.21% → 57.22% (z +0.15) | +0.05% (z +1.42) | -0.85 (n 1,092) | none | **PASSES** |

- **matrix.RIDGE QB** (today 1 → 1000): 2021: n 525, MAE 8.190 → 8.130 (z +1.01; nested z +0.00), pick-right 52.1% → 55.0%; 2022: n 497, MAE 7.622 → 7.642 (z -0.25; nested z -0.25), pick-right 55.7% → 53.4%; 2023: n 533, MAE 7.831 → 7.826 (z +0.09; nested z +0.70), pick-right 54.6% → 53.5%; 2024: n 531, MAE 7.937 → 7.920 (z +0.56; nested z -1.10), pick-right 55.3% → 54.3%; 2025: n 526, MAE 7.898 → 7.898 (z +0.01; nested z +0.77), pick-right 53.3% → 54.9%; 2026: n 341, MAE 7.906 → 7.834 (z +1.50; nested z +0.46), pick-right 55.0% → 53.9%.
- **matrix.RIDGE WR** (today 1 → 10): 2021: n 2065, MAE 4.956 → 4.961 (z -1.24; nested z +0.00), pick-right 57.4% → 57.5%; 2022: n 1952, MAE 5.018 → 5.017 (z +0.68; nested z -0.71), pick-right 57.4% → 57.5%; 2023: n 2027, MAE 4.850 → 4.852 (z -1.17; nested z -1.17), pick-right 57.8% → 57.9%; 2024: n 1945, MAE 5.011 → 5.011 (z -0.03; nested z -0.44), pick-right 57.4% → 57.3%; 2025: n 1978, MAE 4.890 → 4.887 (z +1.61; nested z +0.93), pick-right 56.4% → 56.5%; 2026: n 1337, MAE 4.998 → 4.997 (z +0.99; nested z +0.99), pick-right 57.5% → 57.5%.
- **matrix.RIDGE TE** (today 1 → 10): 2021: n 915, MAE 3.899 → 3.893 (z +1.35; nested z +0.00), pick-right 58.3% → 58.3%; 2022: n 942, MAE 3.675 → 3.673 (z +0.82; nested z -1.63), pick-right 59.8% → 59.9%; 2023: n 867, MAE 3.803 → 3.806 (z -1.37; nested z +0.00), pick-right 59.7% → 59.8%; 2024: n 860, MAE 3.891 → 3.889 (z +1.04; nested z +0.00), pick-right 59.1% → 59.0%; 2025: n 910, MAE 3.959 → 3.957 (z +1.08; nested z +0.00), pick-right 56.6% → 56.8%; 2026: n 612, MAE 4.097 → 4.097 (z -0.53; nested z -0.53), pick-right 59.4% → 59.4%.
- **matrix.RIDGE K** (today 1 → 10): 2021: n 457, MAE 3.682 → 3.679 (z +1.06; nested z +0.00), pick-right 55.2% → 55.1%; 2022: n 462, MAE 3.594 → 3.593 (z +0.08; nested z +0.47), pick-right 52.7% → 52.7%; 2023: n 472, MAE 3.624 → 3.625 (z -1.71; nested z +0.00), pick-right 53.8% → 53.8%; 2024: n 458, MAE 3.783 → 3.782 (z +0.93; nested z +0.93), pick-right 56.4% → 56.5%; 2025: n 456, MAE 3.793 → 3.792 (z +0.79; nested z +1.09), pick-right 56.4% → 56.4%; 2026: n 289, MAE 3.821 → 3.822 (z -0.35; nested z -0.79), pick-right 53.2% → 53.1%.
- **matrix.RIDGE DEF** (today 1 → 3): 2021: n 478, MAE 5.087 → 5.086 (z +0.34; nested z +0.00), pick-right 56.5% → 56.3%; 2022: n 478, MAE 4.685 → 4.685 (z +0.14; nested z +0.58), pick-right 55.5% → 55.6%; 2023: n 480, MAE 5.212 → 5.212 (z -0.04; nested z -0.76), pick-right 57.4% → 57.2%; 2024: n 479, MAE 4.847 → 4.852 (z -1.63; nested z -1.63), pick-right 58.8% → 58.8%; 2025: n 478, MAE 5.042 → 5.040 (z +1.41; nested z +0.64), pick-right 59.1% → 59.2%; 2026: n 323, MAE 4.636 → 4.628 (z +1.26; nested z +2.26), pick-right 56.1% → 56.2%.

### Would a passing value change Blend inputs?

- **CALIB_EDGES**: moves QB and DEF only; no RB, WR or TE Base number moves. The Blend's export spec still records CALIB_EDGES (blend_model.py, `spec["calib"]`), so a changed module value would change that fingerprint: a per-position value would be needed. Nothing passes, so nothing to do.
- **CALIB_MIN**: as CALIB_EDGES: QB and DEF only; recorded in the Blend's export spec. Nothing passes.
- **LAD_EPS**: read by the Blend's Base member (train_blend.py fits it with own_model.LAD_EPS): a change needs a FIELDS_VERSION bump and a blend-train rebuild, a separate owner decision. Nothing passes.
- **RIDGE**: RB, WR and TE values are read by the Blend's Base member (train_blend.py, own_model.RIDGE): a change there needs a FIELDS_VERSION bump and a blend-train rebuild, a separate owner decision. QB and DEF are not Blend positions.
- **SNAP_DEFAULT**: snap4 and snap_x_imp are Base inputs at RB, WR and TE and store fields: a change needs a FIELDS_VERSION bump and a blend-train rebuild, a separate owner decision. Nothing passes.
- **matrix.RIDGE**: not read by the Blend or by Base.

### Reading the result

- **QB RIDGE 1 → 1000 passes, thinly.** Held for every season it lowers the QB miss by 0.24% (z +1.58) and the
  gain sits among starters (+0.49%, z +2.79). The nested path, which is what the verdict reads, gains almost nothing
  (z +0.03): the value picked on earlier seasons moved between 100 and 3000, so most of the fixed gain is hindsight.
  Close-pair pick-right falls 0.25 points (z -0.95, just inside the bar). 1000 is the second-last value of a grid
  already extended twice and 3000 is within 1 SE of it, so the top of the optimum is not pinned (bootstrap 10 to
  3000).
- **DEF RIDGE 1 → 100 passes** (fixed +0.09%, z +1.46; nested z +0.99; pick-right level). Its curve is not smooth
  (30 is worse than both 10 and 100): the ridge value moves rows across the shift's fixed bins.
- **WR RIDGE 1 → 3 passes on a flat curve** (+0.01%, z +0.22; pick-right +0.09 points, z +2.58). It moves the
  Blend's Base member, so it would need a FIELDS_VERSION bump and a blend-train rebuild for a gain inside the noise.
- **The QB shift is finer than the data supports, but the two measures disagree.** One equal-count bin (a single
  offset) and a high CALIB_MIN (few or no bins qualify) both lower the QB miss (+0.34%, z +2.78 and +0.49%,
  z +3.40; nested z +2.28 and +3.03) and both order close pairs worse (z -2.08 and -2.22). Both picks also sit at
  an edge the registration cannot move past (one bin is the family's floor; CALIB_MIN 320 after two extensions).
  They stand. The scaled-edges diagnostic is level (every scale within 1 SE). A follow-up with its own
  registration would test the form of the QB shift (one offset, none) with miss size and pick-right named together.
- **LAD_EPS and SNAP_DEFAULT stand**: today's values are inside the plateau and the plateau centre is no better
  (LAD_EPS 0.125: -0.01%, z -1.09; SNAP_DEFAULT 0.3: +0.67% on the 309 rows where it fired, z +0.98, but -0.01% on
  all rows and pick-right z -2.50).
- **K**: RIDGE's derived value is today's; no other constant is read at K.
- **matrix.RIDGE** passes at QB (1000), K (10) and DEF (3) on the matrix model's own miss. The matrix model is a
  benchmark, so nothing served moves.

### How the registration was applied where its wording left a choice

- A plateau with an even count takes the middle value nearer the best (the lower on a tie).
- The position test compares optima in grid steps: a position keeps its own pick when its optimum is more than 2 SE
  (joint team-game bootstrap of the difference) from the pooled optimum; otherwise it takes the pooled pick.
- Every nested step reads the final (extended) grid. A nested pick may be that grid's edge.
- A targeted season with one team-game has no standard error and is left out of the targeted pool (SNAP_DEFAULT WR
  2026, 2 rows).
- Seasons before 2021 at QB, K and DEF count in the pooled gain and SE only (`pooled_only`).
- Pick-right is pooled with seasons at equal weight; its z comes from position-week groups.

### Every variant run

Every grid value in the tables was walked at every reader position, plus the probes of the inventory, the four
scaled-edge walks at QB and DEF, and the three single-cell combined walks. Three walks are outside the registered
grids and are not read by the rule: RIDGE 948.7 and 3000.1 at QB (a first run stepped the ridge by the square root
of 10; that run stopped on an error before it finished; with 948.7 as the top value the QB cell read "edge, stands":
fixed +0.24%, z +1.61, nested z +0.22) and CALIB_MIN 427 at QB and DEF (a third extension made by a resumed run;
QB pooled MAE 8.2301 against 8.2216 at 320). The grids were then fixed at two extensions and re-scored.

### Not finished

- The three passing Base cells and the three matrix cells are wired OFF in task 3 (`scripts/derived_calib.py`, one
  switch with sim.fit's season weights; see the top of this report).
- The protocol's half-step refinement around an optimum was not run (the registration lists the grids and the two
  extensions only).
- The passing values were not re-scored through the Blend. Base only is measured.

<!-- part-a:end -->

## Part B: season weights in the sim, keeper and DEF-absence side fits

Registered as idea `side_fit_season_share`, primary `nested_decay` (reports/registry/calib_season_20261227.jsonl); harness `scripts/dev/calibseason/side_fits.py`, scoring `report_b.py`, numbers in `research_calib_season.json` key `part_b`. Nothing live changed: no switch, no `data/` file, no served module.

**Result in one line.** One cell passes as registered: **sim.fit, d = 0.9** (pinball 1.9287 → 1.9250, +0.19%, z +4.72 held; nested path +0.16%, z +6.74; no season below z −2; top-projected rows z +5.66; n 24,177). Its p10–p90 range gets wider, not better covered (0.831 → 0.841 as fitted, target 0.80). The keeper and DEF-absence cells **cannot be scored as registered** from this machine, are scored as named diagnostics instead, and stand.

| side fit | scored on | n | today's loss | best d (gain, z) | ramp | nested path z | derived d | verdict |
|---|---|---|---|---|---|---|---|---|
| sim.fit (`sim.SEASON_SHARE`) | registered loss: pinball at p10/25/50/75/90, range as fitted | 24,177 | 1.9287 | 0.9 (+0.19%, +4.72) | +0.29%, z +6.43 | +6.74 | **0.9** | **PASSES** (coverage 0.831 → 0.841) |
| same, served spread (diagnostic) | pinball under `sim_params` spread | 24,177 | 1.9274 | 1.0 (+0.22%, +4.63) | +0.31%, z +6.84 | +6.91 | 1.0, a grid edge | stands (diagnostic) |
| keepers (`keepers.SEASON_SHARE`) | diagnostic rows: Weeks 2–14, proxy subset | 2,361 | 36.58 | 1.0 (+0.27%, +1.84) | = d 0.7: +0.10%, z +2.59 | +1.75 | 1.0, a grid edge | registered cell not scoreable offline; stands |
| def_absences (`DATA_POLICY`), fit_effects_fe | diagnostic: points allowed | 2,982 | 7.2351 | 1.0 (+0.15%, +3.58) | = d 0.7: +0.05%, z +3.08 | +3.11 | 1.0, a grid edge | not read by the registered loss; stands |
| def_absences, fit_effects (window) | diagnostic: points allowed | 2,982 | 7.2286 | 0.5 (+0.01%, +0.52) | = d 0.7: 0.00%, z −0.38 | 0 | today's (inert) | stands |

Pick-right on close pairs: a range fit does not move a projection, so it has none at the sim; at keepers it is 62.86% → 62.97% on close pairs (d = 1.0 against today's, 41,000 pairs), level; the DEF-absence effects reach no ranked number.

### What each fit is (step 1)

- **sim.fit** (`scripts/sim.py`). Rows: 51,581 attached player-weeks 2020–26 with a pre-kickoff projection (`sim_fit.load_rows`, `pregame_projections`, `attach`; 2026 through Week 12, the weeks in the offline cache). Scored: 24,177 rows of 2021–26 with a chance above 0 and a fantasy-relevant projection (the rows of `sim_fit.coverage`), each from a fit on everything before its (season, week): 107 refits a scheme. The weights: each season's share ÷ the sum of the shares present ÷ the season's rows, so the fit **renormalises**, and it **has current-season rows** (the current season takes share 0 of the table however few weeks it has). With two seasons in the fit today's table is d = 0.4 exactly (0.20 / 0.50), which is why 2021 scores 0 there.
- **sim_fit.corr_fit** reads the same table through `sim.season_share`. The registered loss is one player's range, which no correlation enters: **not read by this loss**. It would need the matchup win-odds Brier (`sim_fit.brier`) under each scheme; not scored.
- **keepers** (`keepers_fit.fit_carryover`, `fit_prospect`). Rows: season s → s+1 pairs (carryover: 4+ games and a relevant points-a-game; prospect: first- and second-year RB, WR, TE). Weight: `K.season_share(target, latest + 1)` ÷ the target season's rows, so index 0 of the table is never read and the fit has **no current-season rows**; the ridge scales with the weight sum, so the fit is scale-free (renormalised in effect). Target seasons with a fit: 2022–26; 2022 is fitted on one season, so every scheme is identical there (4 informative seasons).
- **def_absences** (`fit_effects`, `fit_effects_fe`). Rows: defense games of the seasons before the target; weight `_policy(target, season)` ÷ the season's rows (× dropbacks or attempts in the within-team fit), seasons back 1–6 only: **no current-season rows**, scale-free. Target seasons 2021–26; 2021 is fitted on 2020 alone.
- For the two fits without current-season rows the data policy's ramp is d = 0.7 exactly (asserted in `tests/test_calib_season.py`), scored once.

### Where the run departs from the registration (said before any score, each registered as a diagnostic)

1. **def_absences: the registered loss does not read the constant.** DEF MAE on the evaluator behind `reports/research_def_gone.md` (`def_components_eval.py`) never calls `fit_effects`, `fit_effects_fe`, `load_effects` or `multipliers` (static probe, asserted in the harness and the tests; the only reader is `qb_defense_eval.py`). The fitted effects feed the QB card's opponent factors and `qb_proj.ABS_EXP`, which is 0. So the registered cell is **not read**, not inert. Diagnostic `defabs_outcome_loss` scores the effects on their own target (points allowed against the implied total × the fitted multiplier; other outcomes beside it). The DEF component model has its own copy, `def_components.DATA_POLICY`, which this registration did not name.
2. **keepers: the registered rows and subset cannot be rebuilt offline.** Sleeper's week-1 stat lines of 2020–25 and the league's drafts are not in the cache, and the API answers 403 from here. Diagnostic `keepers_offline_rows` reads every season from week 2 (target Weeks 2–14) and uses a proxy for "keeper round 7 or later" (outside the base season's top 84 QB/RB/WR/TE by points). It never adopts; the registered cell needs one run with network access.
3. **sim: "the fitted range" is read as sim.fit's own range**, without the tuned per-position spread, because that spread was tuned under today's table. Diagnostic `sim_served_spread` lays the served spread over the same refits.


### B1. sim.fit (sim.SEASON_SHARE), the registered loss: the range as fitted

- Loss: mean pinball loss at p10, p25, p50, p75, p90 (points); SE clustered by team-game; n 24,177 (2021: 4,343, 2022: 4,245, 2023: 4,175, 2024: 4,210, 2025: 4,260, 2026: 2,944). Today's table: 1.9287 pooled (2021 1.9787, 2022 1.9089, 2023 1.9086, 2024 1.9255, 2025 1.9422, 2026 1.9081).
- Targeted rows: projected top 24 at RB, WR, TE and top 12 at QB, K, DEF in the position-week.

| scheme | loss | gain vs today | % | z | z 2021 | z 2022 | z 2023 | z 2024 | z 2025 | z 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| today's table (control) | 1.9287 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| d = 0.4 | 1.9306 | -0.0019 | -0.10% | -7.15 | +0.00 | -0.60 | -1.63 | -5.06 | -3.05 | -4.78 |
| d = 0.5 | 1.9285 | +0.0002 | +0.01% | +1.28 | +0.05 | +2.36 | +0.46 | +1.04 | -0.89 | +0.26 |
| d = 0.6 | 1.9268 | +0.0018 | +0.10% | +6.75 | -0.43 | +2.36 | +1.48 | +6.33 | +3.31 | +5.34 |
| d = 0.7 | 1.9257 | +0.0030 | +0.15% | +6.63 | -0.77 | +1.62 | +1.26 | +5.54 | +3.38 | +5.13 |
| d = 0.8 | 1.9251 | +0.0035 | +0.18% | +5.68 | -1.08 | +1.06 | +0.93 | +4.87 | +3.06 | +4.37 |
| d = 0.9 | 1.9250 | +0.0036 | +0.19% | +4.72 | -1.33 | +0.48 | +0.47 | +4.36 | +2.70 | +3.88 |
| d = 1.0 | 1.9252 | +0.0035 | +0.18% | +3.85 | -1.53 | +0.19 | +0.16 | +3.86 | +2.47 | +3.26 |
| ramp (diagnostic) | - | +0.0056 | +0.29% | +6.43 | +0.41 | +3.04 | +1.02 | +4.97 | +3.35 | +3.79 |

- Nested picks: 2021 table, 2022 0.5, 2023 0.6, 2024 0.6, 2025 0.8, 2026 0.8.
- Nested path against today's: +0.0031 (+0.16%), z +6.74; by season z 2021 +0.00, 2022 +2.36, 2023 +1.48, 2024 +6.33, 2025 +3.06, 2026 +4.37; targeted rows z +5.66 (n 9,827). Seasons below z -2: none. protocol.verdict: adopt.
- Derived, R(all target seasons): **d = 0.9** (lowest; lowest at 0.9, within 1 SE: [0.8, 0.9, 1.0]); seven-season table [0.1917, 0.1725, 0.1553, 0.1397, 0.1258, 0.1132, 0.1019]; held for every season +0.0036 (+0.19%), z +4.72.
- **PASSES**.

p10-p90 coverage (target 0.80), seasons equal:

| scheme | cover | error | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| today | 0.8307 | 0.0307 | 0.839 | 0.841 | 0.833 | 0.825 | 0.823 | 0.824 |
| d0.4 | 0.8271 | 0.0271 | 0.839 | 0.838 | 0.825 | 0.822 | 0.820 | 0.819 |
| d0.5 | 0.8302 | 0.0302 | 0.840 | 0.842 | 0.831 | 0.825 | 0.822 | 0.822 |
| d0.6 | 0.8335 | 0.0335 | 0.841 | 0.845 | 0.834 | 0.828 | 0.825 | 0.827 |
| d0.7 | 0.8357 | 0.0357 | 0.842 | 0.847 | 0.838 | 0.830 | 0.828 | 0.830 |
| d0.8 | 0.8381 | 0.0381 | 0.842 | 0.850 | 0.841 | 0.835 | 0.830 | 0.831 |
| d0.9 | 0.8405 | 0.0405 | 0.843 | 0.852 | 0.845 | 0.837 | 0.833 | 0.833 |
| d1.0 | 0.8426 | 0.0426 | 0.843 | 0.854 | 0.847 | 0.841 | 0.836 | 0.835 |
| ramp | 0.8386 | 0.0386 | 0.846 | 0.849 | 0.841 | 0.834 | 0.831 | 0.830 |

By position (pooled gain in pinball points and z against today's table):

| position | n | today | d0.4 | d0.5 | d0.6 | d0.7 | d0.8 | d0.9 | d1.0 | ramp |
|---|---|---|---|---|---|---|---|---|---|---|
| QB | 2,596 | 2.9555 | -0.0056 (z -3.4) | -0.0010 (z -1.2) | +0.0025 (z +1.7) | +0.0042 (z +1.8) | +0.0052 (z +1.5) | +0.0040 (z +0.9) | +0.0026 (z +0.5) | +0.0093 (z +2.0) |
| RB | 5,139 | 1.9492 | -0.0016 (z -2.6) | +0.0004 (z +1.6) | +0.0021 (z +3.7) | +0.0031 (z +3.0) | +0.0037 (z +2.6) | +0.0037 (z +2.1) | +0.0034 (z +1.6) | +0.0051 (z +2.7) |
| WR | 8,323 | 1.9264 | -0.0011 (z -3.5) | +0.0002 (z +1.1) | +0.0013 (z +3.4) | +0.0022 (z +3.5) | +0.0025 (z +3.0) | +0.0026 (z +2.5) | +0.0024 (z +2.0) | +0.0044 (z +3.8) |
| TE | 2,744 | 1.7298 | -0.0020 (z -3.7) | +0.0005 (z +1.7) | +0.0025 (z +3.8) | +0.0040 (z +3.8) | +0.0046 (z +3.2) | +0.0050 (z +2.9) | +0.0057 (z +2.8) | +0.0076 (z +3.9) |
| K | 2,651 | 1.3168 | -0.0018 (z -4.4) | +0.0004 (z +1.5) | +0.0016 (z +3.5) | +0.0024 (z +3.7) | +0.0031 (z +3.7) | +0.0036 (z +3.7) | +0.0038 (z +3.4) | +0.0045 (z +3.4) |
| DEF | 2,724 | 1.7264 | -0.0014 (z -2.7) | +0.0004 (z +1.9) | +0.0020 (z +3.9) | +0.0035 (z +4.0) | +0.0041 (z +3.5) | +0.0047 (z +3.3) | +0.0051 (z +3.1) | +0.0051 (z +3.0) |

### B1b. Diagnostic sim_served_spread: the same refits under the served spread

- Loss: mean pinball loss at p10, p25, p50, p75, p90 (points); SE clustered by team-game; n 24,177 (2021: 4,343, 2022: 4,245, 2023: 4,175, 2024: 4,210, 2025: 4,260, 2026: 2,944). Today's table: 1.9274 pooled (2021 1.9776, 2022 1.9052, 2023 1.9081, 2024 1.9253, 2025 1.9413, 2026 1.9069).
- Targeted rows: projected top 24 at RB, WR, TE and top 12 at QB, K, DEF in the position-week.

| scheme | loss | gain vs today | % | z | z 2021 | z 2022 | z 2023 | z 2024 | z 2025 | z 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| today's table (control) | 1.9274 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| d = 0.4 | 1.9296 | -0.0022 | -0.11% | -7.94 | +0.00 | -1.16 | -2.22 | -5.68 | -3.28 | -4.76 |
| d = 0.5 | 1.9273 | +0.0001 | +0.01% | +0.86 | +0.06 | +2.67 | +0.35 | +0.32 | -1.37 | -0.19 |
| d = 0.6 | 1.9254 | +0.0020 | +0.10% | +7.12 | -0.41 | +3.06 | +1.85 | +6.44 | +3.35 | +5.30 |
| d = 0.7 | 1.9241 | +0.0033 | +0.17% | +7.12 | -0.74 | +2.27 | +1.79 | +5.76 | +3.60 | +5.03 |
| d = 0.8 | 1.9233 | +0.0040 | +0.21% | +6.33 | -1.02 | +1.64 | +1.60 | +5.17 | +3.28 | +4.38 |
| d = 0.9 | 1.9231 | +0.0043 | +0.22% | +5.44 | -1.21 | +1.01 | +1.16 | +4.72 | +2.95 | +3.93 |
| d = 1.0 | 1.9231 | +0.0043 | +0.22% | +4.63 | -1.33 | +0.65 | +0.81 | +4.29 | +2.74 | +3.36 |
| ramp (diagnostic) | - | +0.0060 | +0.31% | +6.84 | +0.62 | +3.37 | +1.36 | +5.14 | +3.49 | +3.69 |

- Nested picks: 2021 table, 2022 0.5, 2023 0.6, 2024 0.7, 2025 0.8, 2026 0.9.
- Nested path against today's: +0.0038 (+0.20%), z +6.91; by season z 2021 +0.00, 2022 +2.67, 2023 +1.85, 2024 +5.76, 2025 +3.28, 2026 +3.93; targeted rows z +5.60 (n 9,827). Seasons below z -2: none. protocol.verdict: adopt.
- Derived, R(all target seasons): **d = 1.0** (lowest; lowest at 1.0, within 1 SE: [0.8, 0.9, 1.0]; a grid edge); seven-season table [0.1429, 0.1429, 0.1429, 0.1429, 0.1429, 0.1429, 0.1429]; held for every season +0.0043 (+0.22%), z +4.63.
- **MEASURED-stands**: the derived value is a grid edge after the allowed extensions.

Coverage under the served spread: today 0.8015, d0.4 0.7982, d0.5 0.8008, d0.6 0.8037, d0.7 0.8059, d0.8 0.8083, d0.9 0.8107, d1.0 0.8127, ramp 0.8081.

### B2. Keepers (keepers.SEASON_SHARE), diagnostic keepers_offline_rows (the registered rows are not scoreable offline)

- Loss: MAE of next-season points (Weeks 2-14, offline rows); SE clustered by player; n 2,361 (2022: 498, 2023: 471, 2024: 450, 2025: 472, 2026: 470). Today's table: 36.5826 pooled (2022 34.8812, 2023 36.1530, 2024 36.4823, 2025 38.5243, 2026 36.8724).
- Targeted rows: proxy: outside the base season's top 84 QB/RB/WR/TE by points.

| scheme | loss | gain vs today | % | z | z 2022 | z 2023 | z 2024 | z 2025 | z 2026 |
|---|---|---|---|---|---|---|---|---|---|
| today's table (control) | 36.5826 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| d = 0.4 | 36.7316 | -0.1489 | -0.41% | -3.27 | +0.00 | -0.61 | -1.01 | -1.90 | -2.46 |
| d = 0.5 | 36.6546 | -0.0720 | -0.20% | -2.99 | +0.00 | -0.50 | -0.89 | -1.80 | -2.24 |
| d = 0.6 | 36.5951 | -0.0125 | -0.03% | -2.53 | +0.00 | +0.00 | -0.90 | -1.79 | -1.61 |
| d = 0.7 | 36.5480 | +0.0346 | +0.10% | +2.59 | +0.00 | +0.29 | +0.66 | +1.52 | +2.19 |
| d = 0.8 | 36.5160 | +0.0666 | +0.18% | +2.34 | +0.00 | +0.22 | +0.57 | +1.40 | +1.95 |
| d = 0.9 | 36.4965 | +0.0861 | +0.24% | +2.07 | +0.00 | +0.10 | +0.53 | +1.21 | +1.75 |
| d = 1.0 | 36.4852 | +0.0975 | +0.27% | +1.84 | +0.00 | +0.02 | +0.50 | +1.04 | +1.59 |
| ramp (diagnostic) | = d 0.7: d0.7 (the fits have no current-season rows) | +0.0346 | +0.10% | +2.59 | | | | | |

- Nested picks: 2022 table, 2023 table, 2024 table, 2025 table, 2026 0.9.
- Nested path against today's: +0.0493 (+0.14%), z +1.75; by season z 2022 +0.00, 2023 +0.00, 2024 +0.00, 2025 +0.00, 2026 +1.75; targeted rows z +1.53 (n 1,533). Seasons below z -2: none. protocol.verdict: adopt.
- Derived, R(all target seasons): **d = 1.0** (lowest; lowest at 1.0, within 1 SE: [0.9, 1.0]; a grid edge); seven-season table [0.1429, 0.1429, 0.1429, 0.1429, 0.1429, 0.1429, 0.1429]; held for every season +0.0975 (+0.27%), z +1.84.
- **MEASURED-stands**: the derived value is a grid edge after the allowed extensions.

Pick-right within position and target season: today 72.63% of 70,802 pairs, close pairs (within 42 points) 62.86% of 41,048; d1.0 72.71%, close 62.97% of 41,092.

- carryover: n 1,473, today's 43.26; d 0.4 -0.40% (z -2.8), d 0.5 -0.20% (z -2.6), d 0.6 -0.04% (z -2.4), d 0.7 +0.09% (z +2.2), d 0.8 +0.19% (z +2.1), d 0.9 +0.25% (z +1.9), d 1.0 +0.29% (z +1.7); R picks 1.0 (lowest); nested z +1.57.
- prospect: n 888, today's 25.53; d 0.4 -0.43% (z -1.9), d 0.5 -0.21% (z -1.8), d 0.6 -0.03% (z -1.0), d 0.7 +0.11% (z +1.6), d 0.8 +0.18% (z +1.2), d 0.9 +0.22% (z +1.0), d 1.0 +0.23% (z +0.8); R picks 0.8 (plateau centre); nested z -1.06.

### B3. def_absences (DATA_POLICY), diagnostic defabs_outcome_loss: fit_effects_fe, the fit load_effects serves

- Loss: MAE of points allowed against the implied total x the fitted multiplier; SE clustered by game; n 2,982 (2021: 512, 2022: 510, 2023: 512, 2024: 512, 2025: 512, 2026: 424). Today's table: 7.2351 pooled (2021 7.6533, 2022 6.9577, 2023 7.3582, 2024 7.1070, 2025 7.2438, 2026 7.0908).
- Targeted rows: games with a key defender out (d_rush >= 0.10 or d_cov >= 0.15).

| scheme | loss | gain vs today | % | z | z 2021 | z 2022 | z 2023 | z 2024 | z 2025 | z 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| today's table (control) | 7.2351 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| d = 0.4 | 7.2396 | -0.0045 | -0.06% | -2.04 | +0.00 | -2.19 | -1.41 | +0.03 | -2.73 | +0.00 |
| d = 0.5 | 7.2374 | -0.0023 | -0.03% | -1.95 | +0.00 | -2.15 | -1.21 | +0.02 | -2.73 | +0.00 |
| d = 0.6 | 7.2357 | -0.0005 | -0.01% | -2.09 | +0.00 | +0.00 | -1.08 | +0.00 | -2.73 | +0.00 |
| d = 0.7 | 7.2314 | +0.0037 | +0.05% | +3.08 | +0.00 | +2.14 | +1.08 | +0.01 | +2.77 | +0.00 |
| d = 0.8 | 7.2280 | +0.0071 | +0.10% | +2.99 | +0.00 | +2.11 | +1.09 | +0.03 | +2.75 | +0.00 |
| d = 0.9 | 7.2263 | +0.0088 | +0.12% | +3.37 | +0.00 | +2.03 | +1.35 | +0.02 | +2.69 | +0.00 |
| d = 1.0 | 7.2246 | +0.0106 | +0.15% | +3.58 | +0.00 | +1.95 | +1.84 | +0.01 | +2.64 | +0.37 |
| ramp (diagnostic) | = d 0.7: d0.7 (the fits have no current-season rows) | +0.0037 | +0.05% | +3.08 | | | | | | |

- Nested picks: 2021 table, 2022 table, 2023 1.0, 2024 1.0, 2025 1.0, 2026 1.0.
- Nested path against today's: +0.0087 (+0.12%), z +3.11; by season z 2021 +0.00, 2022 +0.00, 2023 +1.84, 2024 +0.01, 2025 +2.64, 2026 +0.37; targeted rows z +3.03 (n 1,963). Seasons below z -2: none. protocol.verdict: adopt.
- Derived, R(all target seasons): **d = 1.0** (lowest; lowest at 1.0, within 1 SE: [1.0]; a grid edge); seven-season table [0.1429, 0.1429, 0.1429, 0.1429, 0.1429, 0.1429, 0.1429]; held for every season +0.0106 (+0.15%), z +3.58.
- **MEASURED-stands**: the derived value is a grid edge after the allowed extensions.

Today's effects against no effects at all on these rows: -0.0062 (-0.09%), z -0.94; 2,943 of 2,982 games have any absence share. Other outcomes (pooled gain, z against today's):

| outcome | n | today MAE | d0.4 | d0.5 | d0.6 | d0.7 | d0.8 | d0.9 | d1.0 |
|---|---|---|---|---|---|---|---|---|---|
| sack | 2,982 | 1.3022 | -0.0018 (z -1.8) | -0.0012 (z -1.6) | -0.0001 (z -0.9) | +0.0002 (z +0.6) | +0.0003 (z +0.5) | +0.0003 (z +0.3) | +0.0002 (z +0.2) |
| prs | 2,982 | 3.0132 | -0.0004 (z -0.1) | +0.0006 (z +0.3) | +0.0002 (z +0.5) | -0.0011 (z -0.9) | -0.0009 (z -0.5) | -0.0006 (z -0.3) | -0.0009 (z -0.3) |
| scr | 2,982 | 1.2155 | +0.0007 (z +1.9) | +0.0004 (z +2.2) | +0.0001 (z +1.4) | +0.0001 (z +0.8) | +0.0004 (z +1.3) | +0.0007 (z +1.8) | +0.0012 (z +2.2) |
| yds | 2,982 | 44.8208 | -0.0150 (z -0.9) | -0.0107 (z -1.3) | -0.0036 (z -1.6) | +0.0063 (z +1.2) | +0.0165 (z +1.3) | +0.0222 (z +1.1) | +0.0222 (z +1.1) |
| td | 2,982 | 0.9176 | -0.0015 (z -3.6) | -0.0008 (z -3.3) | -0.0001 (z -2.5) | +0.0005 (z +3.7) | +0.0011 (z +3.3) | +0.0016 (z +3.2) | +0.0022 (z +3.1) |
| int | 2,982 | 0.7054 | -0.0003 (z -2.3) | -0.0001 (z -1.5) | -0.0000 (z -0.7) | +0.0001 (z +1.1) | +0.0002 (z +1.0) | +0.0002 (z +0.9) | +0.0002 (z +0.7) |
| pts | 2,982 | 7.2396 | -0.0045 (z -2.0) | -0.0023 (z -2.0) | -0.0005 (z -2.1) | +0.0037 (z +3.1) | +0.0071 (z +3.0) | +0.0088 (z +3.4) | +0.0106 (z +3.6) |

### B3. def_absences (DATA_POLICY), diagnostic defabs_outcome_loss: fit_effects, the window fit (report only)

- Loss: MAE of points allowed against the implied total x the fitted multiplier; SE clustered by game; n 2,982 (2021: 512, 2022: 510, 2023: 512, 2024: 512, 2025: 512, 2026: 424). Today's table: 7.2286 pooled (2021 7.7176, 2022 6.9177, 2023 7.3467, 2024 7.1070, 2025 7.1987, 2026 7.0838).
- Targeted rows: games with a key defender out (d_rush >= 0.10 or d_cov >= 0.15).

| scheme | loss | gain vs today | % | z | z 2021 | z 2022 | z 2023 | z 2024 | z 2025 | z 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| today's table (control) | 7.2286 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| d = 0.4 | 7.2281 | +0.0005 | +0.01% | +0.29 | +0.00 | +0.00 | +0.00 | -0.19 | +1.69 | +0.35 |
| d = 0.5 | 7.2280 | +0.0005 | +0.01% | +0.52 | +0.00 | +0.00 | +0.00 | -0.13 | +1.74 | +0.34 |
| d = 0.6 | 7.2283 | +0.0003 | +0.00% | +1.16 | +0.00 | +0.00 | +0.00 | +0.32 | +1.66 | +0.37 |
| d = 0.7 | 7.2288 | -0.0003 | -0.00% | -0.38 | +0.00 | +0.00 | +0.00 | -0.11 | +1.42 | -0.47 |
| d = 0.8 | 7.2295 | -0.0010 | -0.01% | -0.65 | +0.00 | +0.00 | +0.00 | -0.22 | -1.86 | -0.52 |
| d = 0.9 | 7.2298 | -0.0013 | -0.02% | -0.82 | +0.00 | -0.55 | +0.00 | -0.25 | -1.87 | -0.54 |
| d = 1.0 | 7.2304 | -0.0019 | -0.03% | -1.10 | +0.00 | -0.73 | +0.00 | -0.26 | -1.83 | -0.55 |
| ramp (diagnostic) | = d 0.7: d0.7 (the fits have no current-season rows) | -0.0003 | -0.00% | -0.38 | | | | | | |

- Nested picks: 2021 table, 2022 table, 2023 table, 2024 table, 2025 table, 2026 table.
- Nested path against today's: +0.0000 (+0.00%), z +0.00; by season z 2021 +0.00, 2022 +0.00, 2023 +0.00, 2024 +0.00, 2025 +0.00, 2026 +0.00; targeted rows z +0.00 (n 1,963). Seasons below z -2: none. protocol.verdict: adopt.
- Derived, R(all target seasons): **today's table stands** (inert; lowest loss at d = 0.5, within 1 SE: [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]).
- **MEASURED-stands**: inert: the whole grid is within 1 SE of the best; the derived value is today's; the derived value held for every season is worse than today's.

Today's effects against no effects at all on these rows: +0.0004 (+0.01%), z +0.04; 2,943 of 2,982 games have any absence share. Other outcomes (pooled gain, z against today's):

| outcome | n | today MAE | d0.4 | d0.5 | d0.6 | d0.7 | d0.8 | d0.9 | d1.0 |
|---|---|---|---|---|---|---|---|---|---|
| sack | 2,982 | 1.3045 | -0.0012 (z -3.4) | -0.0009 (z -3.7) | -0.0002 (z -3.4) | +0.0004 (z +3.5) | +0.0008 (z +3.3) | +0.0012 (z +3.2) | +0.0015 (z +3.2) |
| prs | 2,982 | 2.9969 | -0.0004 (z -0.4) | -0.0004 (z -0.7) | -0.0002 (z -1.0) | -0.0003 (z -0.6) | -0.0008 (z -0.9) | -0.0015 (z -1.3) | -0.0021 (z -1.5) |
| scr | 2,982 | 1.2197 | +0.0005 (z +1.8) | +0.0002 (z +1.8) | +0.0000 (z +0.0) | +0.0000 (z +0.0) | +0.0000 (z +0.0) | -0.0000 (z -2.6) | -0.0001 (z -2.6) |
| yds | 2,982 | 44.7652 | -0.0075 (z -0.9) | -0.0034 (z -0.7) | -0.0007 (z -0.7) | +0.0015 (z +0.5) | +0.0037 (z +0.5) | +0.0055 (z +0.5) | +0.0082 (z +0.5) |
| td | 2,982 | 0.9129 | +0.0000 (z +0.0) | +0.0000 (z +0.0) | +0.0000 (z +0.0) | +0.0000 (z +0.0) | +0.0000 (z +0.0) | +0.0000 (z +0.0) | +0.0000 (z +0.0) |
| int | 2,982 | 0.7061 | -0.0001 (z -0.8) | -0.0002 (z -1.9) | -0.0000 (z -1.7) | +0.0001 (z +1.6) | +0.0003 (z +2.3) | +0.0005 (z +2.4) | +0.0006 (z +2.4) |
| pts | 2,982 | 7.2331 | +0.0005 (z +0.3) | +0.0005 (z +0.5) | +0.0003 (z +1.2) | -0.0003 (z -0.4) | -0.0010 (z -0.7) | -0.0013 (z -0.8) | -0.0019 (z -1.1) |

### Diagnostic common_d: one d for all three

| d | sim | keepers | defabs | sum_z |
|---|---|---|---|---|
| 0.4 | -7.15 | -3.27 | -2.04 | -12.46 |
| 0.5 | +1.28 | -2.99 | -1.95 | -3.67 |
| 0.6 | +6.75 | -2.53 | -2.09 | +2.12 |
| 0.7 | +6.63 | +2.59 | +3.08 | +12.30 |
| 0.8 | +5.68 | +2.34 | +2.99 | +11.01 |
| 0.9 | +4.72 | +2.07 | +3.37 | +10.15 |
| 1.0 | +3.85 | +1.84 | +3.58 | +9.26 |

Highest summed z: d = 0.7; each fit's own derived value: {'sim': 'd0.9', 'keepers': 'd1.0', 'defabs': 'd1.0'}.

### What a passing table would need beyond the constant (not done here)

- **sim, d = 0.9.** The table [0.1917, 0.1725, 0.1553, 0.1397, 0.1258, 0.1132, 0.1019] in `sim.SEASON_SHARE` (behind a switch) is not enough: `data/sim_params.json` is a fit under today's table and must be refitted (`python scripts/sim_fit.py params`), then `data/range_params.json` (`research_ranges.py prep`, `params`), which is a live change to every card range, the odds, trades and the auto-sub range. The served settings (spread per position, `lineup_dnp_factor`, `corr_scale`; owner, 23 Dec "Switch on (Recommended)" and 24 Dec "Switch all five on (Recommended)": both files stay as on main) were tuned under today's table and would be re-tuned on the new fit. The same table moves `sim_fit.corr_fit`, which is unscored here (needs the win-odds Brier).
- **Read before deciding.** (a) The gain is 0.004 pinball points (0.19%); it is consistent (five of six seasons positive, 2021 z −1.33), not large. (b) Coverage moves away from 0.80: 0.8307 → 0.8405 as fitted and 0.8015 → 0.8107 under the served spread, so the spread would need re-deriving with it. (c) The plateau is 0.8–1.0 and under the served spread R lands on the edge 1.0: the data say "flatter than today", not "0.9" sharply. (d) The ramp, a diagnostic that cannot adopt, beats every d (+0.29%, z +6.43): what the fit wants is a smaller share for a young current season and flatter past seasons, which a one-parameter decay only half gives. (e) 2026 is scored through Week 12.
- **keepers, def_absences.** Nothing to wire. Keepers: rerun `side_fits.py keepers` where Sleeper is reachable (the registered rows and the league-draft subset), with d = 1.1 impossible, so an edge pick at 1.0 means "seasons equal" and stays a stands under the rule; the off-season refit is the natural place. def_absences: a served reader first (`qb_proj.ABS_EXP` above 0, or the QB card's factors graded), then that reader's loss.

### Other readers of the season table, not scored here

| reader | what it weights | the loss it would need |
|---|---|---|
| `kdef.py` (`season_share`, lines 164, 232) | kicker and defense rates by season | K and DEF MAE, rolling origin (`kdef_eval.py`), team-game SE |
| `features.py` (lines 183, 386) | season-weighted player and team rates that feed the rows | Base MAE on rows rebuilt from raw (a full check: it changes inputs) |
| `model.py` line 699 (wls weights) and 844 (points per touch) | the wls fits and points per touch | Base MAE on rebuilt rows, per position |
| `bid_value.py` (own copy, lines 571–604) | league bid history by season | winning-bid error on held-out seasons' claims (log FAAB), clustered by player |
| `fit_script_adj.py` line 138 | the game-script layer's rows | the layer's MAE gain, rolling origin |
| `def_components.py` (`DATA_POLICY`, own copy, line 628) | the DEF component model's training rows | DEF component MAE (`def_components_eval.py`): the loss this registration attached to def_absences |
| `matrix.py`, `calibrate.py` | the matrix fit (ramp) | out of scope: `reports/season_weighting.md` |
| `returns.py` line 477, `returns_fit.py` line 242 | the return curves' and role-after-return rows by season | the return fits' own tests: chance-of-playing Brier and week / later-week MAE (`returns_fit.py` verdicts), clustered by player |
| `waivers.py` line 478 | similar past pickups by season (closeness × season share) | error of the predicted pickup outcome on held-out seasons, clustered by player |
| evaluators (`kdef_eval`, `qb_context_eval`, `qb_proj_eval`, `def_components_eval`, `prospect_eval`, `research_prospect_profile`) | their own refits | each follows the fit it evaluates |

`protocol.SEASON_SHARE` (how seasons pool in scoring) is a different thing and was not touched.

## Review: the fresh checker's gaps and how each was answered (27 Dec 2026)

The checker re-scored the passing cells from committed code (own_model.RIDGE QB 1000, DEF 100, WR 3; sim d = 0.9): every number reproduced. Its offline gate with numpy hidden passed (4,458 tests). It found two gaps; neither changes a verdict, both are closed.

1. **The switch's ON path missed `scripts/challengers.py`** (closed). Its model fingerprint (`model_config`), its standard-library fit and its walks read `OM.RIDGE` directly, so with the switch on the challengers would have kept caches and fits at ridge 1 while the champion moved. All three now read `own_model.ridge(pos)`. Off, `model_config()` hashes exactly as before the edit (925733d233c9b136 before and after). New tests (`tests/test_derived_calib.py`, `TestChallengersFollowTheSwitch`): off, the fingerprint's ridge is today's table; on, QB 1000, WR 3, DEF 100, RB unchanged and the fingerprint differs; no raw `OM.RIDGE` reader is left in the file.
2. **The Part B scorer's ramp diagnostic no longer reproduced on HEAD** (closed). Since the wiring `sim.fit` reads `sim.fit_share`; `side_fits.run_sim`'s ramp scheme patched only `sim.season_share`, so a re-run silently scored today's table. It now patches both (`side_fits.ramp_share_fn`). Re-run on HEAD: the ramp arrays are identical to the worker's cache and differ from today's (mean pinball 1.92477 against today's 1.93004, n 24,177). New tests (`tests/test_calib_season.py`, `TestRampSchemeReachesSimFit`): `sim.fit` ignores a patched `season_share` and follows a patched `fit_share`.

Left as they are, on purpose: `train_blend.py` and `blend_model.py` keep reading `own_model.RIDGE` (the Blend's Base member moves only with a FIELDS_VERSION bump and a blend-train rebuild, the owner's decision 2 above). Past research scripts (`research_*.py`, `scripts/dev/*`) also read `OM.RIDGE` directly: they replay recorded results at the value they were scored at; anyone re-running one with the switch on must pass `OM.ridge(pos)`.
