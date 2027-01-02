# nflverse: what we read, what we don't, and whether the unused data lines up with our misses

Research only, 2 January 2027. Nothing live changed and no adoption is claimed anywhere below.

**What the owner asked** (29 Dec 2026): "Nflverse.com was mentioned in a post. Saying it contains a multitude of data.
Ensure we have a connection to it. In the offseason I want a review on what we're not using and where we could
incorporate it to add value".

## The answer in five lines

1. **The connection works.** 22 of the 23 nflverse files our code asks for answer and are current (2026 Week 17).
   The one missing file, 2026 participation, is published only after the post-season.
2. **There are 30 datasets; we read 18.** Play by play has 372 columns and we read 72 live. Weekly player stats
   have 150 and we read 90.
3. **Six ideas from the unused columns were checked against our misses. None is a signal.** As a one-number
   correction, every one of the six leaves the miss size level or slightly larger (+0.01% to +0.08%) and none
   improves pick-right on close pairs beyond noise.
4. **Ranked by what the check showed:** kicker stalled drives (weak, z −1.35, 3 of 6 seasons), then RB
   touchdown-chance share, defence havoc, WR neutral-script target share, QB air EPA, TE YAC over expected (all none).
5. **So the unused nflverse columns are not where points are hiding today.** The next round is small: two cheap
   deterministic tests at most, and the owner's addition-and-replacement rule for one RB input. Details below.

The ranked table of all 31 dataset and column families (dataset, columns, decision, point-in-time, seasons, size,
signal check, recommendation) is Part 3; the six that were checked lead it, and their numbers are in Part 4.

Files: `reports/nflverse_unused_screen.json` (every number below), `reports/nflverse_unused_inventory.json`,
`reports/nflverse_unused_coverage.json`, `reports/registry/nflverse_unused_20270102.jsonl`,
`scripts/dev/nflverse_unused/` (`inventory.py`, `register_candidates.py`, `build_indicators.py`, `check_lag.py`,
`screen.py`).

## Verdict and review (project manager, round 1)

- **Verdict of the pre-registered primary** (`nflverse_unused_screen` / `resid_slope_target_pos`, registered in
  commit 2683ed0d before any scoring): **no candidate is a signal** (0 signal, 1 weak, 5 none, by the reading rule
  fixed in the registration). `protocol.verdict` was **not called** and no adoption verdict exists: the primary is
  a research screen registered with no adoption claim. Each of the 12 `nfu_*` primaries (still "not run") goes
  through `protocol.verdict` with `protocol.season_check` in a later build round, with 3 seeds on the three Blend
  arms.
- **Miss size and pick-right:** as a one-number correction, all six leave the miss level or slightly larger
  (+0.01% to +0.08% of MAE, 2022-26) and none moves pick-right on close pairs beyond noise (-0.32 to +0.03 points
  of %, largest |z| 1.34).
- **Every variant is reported:** the primary and its five registered diagnostics (Part 4), 24 registry lines.
- **Switches:** none touched. `data/blend_switch.json` (RB, WR, TE on) and `data/own_switch.json` are identical
  to main. The branch changes only `reports/` and `scripts/dev/nflverse_unused/`.
- **What changed this round and why:** new project, so there was no earlier round to correct. The chief of
  staff asked for the inventory first, then a ranked shortlist with quick signal checks and no builds; that is
  the order of tasks 1 to 3.
- **Independent re-run** (a fresh checker): `build_indicators.py` and `screen.py` rebuilt
  `nflverse_unused_coverage.json` and `nflverse_unused_screen.json` byte-identical to the committed files; the
  full gate without numpy ran 4,862 tests OK. The checker raised no gaps.
- **Steps run on Opus because Fable was limited:** none.
- **Known and not fixed here:** `docs_check` against origin/main fails with 17 missing lines and tokens, all
  added on main after this branch's base (0 missing against the merge-base 77d7c8d4; no merge conflicts). It
  clears when the branch is brought up to main. The scorer needs the 26 Dec served frame, which lives in scratch,
  not in the repo. The backlog note and the two owner-decision lines under "For the chief of staff" are still to
  be written.

## Part 4: Signal check (the registered screen)

**What was measured.** For each candidate, at its one registered position: does the indicator line up with the
error of today's served number (actual fantasy points minus served)? Rows: the rolling-origin served frame,
32,954 graded rows, 2021-26, rows where the indicator is known. Registered before any miss was read
(idea `nflverse_unused_screen`, commit 2683ed0d); formulas fixed in task 2. Nothing was changed after a miss was
read. Ordinary least squares, so one run and no seeds.

**Miss size and pick-right lead.** "Miss size" is the change in MAE against served when the served number gets
a one-number correction learned from earlier seasons only (2022-26; 2021 has no earlier season, so it is
uncorrected and its change is 0). Plus means a bigger miss. "Pick-right" is the change in close calls right, in
percentage points, on close pairs set once from the served numbers (`protocol.pick_right`, 3-point band). The z
beside each is positive when the corrected number is better.

| Candidate | Pos | Rows | Miss size 2022-26 | z | Pick-right, close pairs | z | Pairs | Slope, pts per SD | z | Seasons with the pooled sign | Reading |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `xyac_te` | TE | 5368 | +0.0017 (+0.05%) | -1.55 | -0.09 | -1.05 | 54968 | -0.014 | -0.19 | 4 of 6 | none |
| `neutral_tsh_wr` | WR | 11712 | +0.0012 (+0.03%) | -2.14 | +0.03 | +1.11 | 210716 | +0.005 | +0.07 | 3 of 6 | none |
| `tdprob_rb` | RB | 7302 | +0.0030 (+0.07%) | -3.45 | -0.06 | -1.34 | 73431 | +0.056 | +0.62 | 4 of 6 | none |
| `k_stall` | K | 2594 | +0.0002 (+0.01%) | -0.04 | -0.18 | -0.45 | 29234 | -0.122 | -1.35 | 3 of 6 | weak |
| `def_havoc` | DEF | 2716 | +0.0017 (+0.04%) | -1.23 | -0.10 | -0.66 | 22917 | +0.075 | +0.60 | 3 of 6 | none |
| `qb_air_epa` | QB | 2953 | +0.0062 (+0.08%) | -1.97 | -0.32 | -1.12 | 11502 | -0.038 | -0.21 | 3 of 6 | none |

Reading rule, fixed beforehand: signal = pooled |z| of 2 or more, the pooled sign in at least 4 of 6 seasons, and
no season beyond z 2 the other way; weak = |z| 1 to 2; none otherwise. **No candidate is a signal. One is weak.**
The two miss-size z values beyond −2 (RB, WR) are real but tiny: the correction adds 0.003 and 0.001 points of
miss, because a slope learned on earlier seasons is mostly noise when the true slope is near 0.

### Season by season (2026 is one season among six)

Slope is points per 1 SD of the indicator; miss size and pick-right as above.

**`xyac_te` (TE)**

| Season | Rows | Slope | z | Miss size change | % | z | Pick-right | z | Pairs |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 970 | -0.108 | -0.68 | 0 (uncorrected) | 0 | | 0 | |  |
| 2022 | 991 | -0.086 | -0.49 | +0.0011 | +0.03% | -0.35 | +0.01 | +0.03 | 13723 |
| 2023 | 910 | -0.015 | -0.09 | +0.0043 | +0.12% | -1.47 | -0.34 | -1.67 | 10754 |
| 2024 | 915 | +0.089 | +0.50 | +0.0017 | +0.04% | -0.64 | -0.10 | -0.48 | 11083 |
| 2025 | 976 | +0.103 | +0.54 | +0.0009 | +0.02% | -0.94 | +0.05 | +0.45 | 12214 |
| 2026 | 606 | -0.051 | -0.23 | +0.0002 | +0.01% | -0.68 | -0.06 | -0.64 | 7194 |

**`neutral_tsh_wr` (WR)**

| Season | Rows | Slope | z | Miss size change | % | z | Pick-right | z | Pairs |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 2171 | -0.089 | -0.58 | 0 (uncorrected) | 0 | | 0 | |  |
| 2022 | 2049 | -0.037 | -0.21 | +0.0030 | +0.07% | -1.46 | +0.08 | +0.91 | 43714 |
| 2023 | 2123 | +0.141 | +0.85 | +0.0010 | +0.02% | -0.70 | +0.03 | +0.43 | 48238 |
| 2024 | 2029 | +0.036 | +0.21 | -0.0001 | -0.00% | +0.48 | +0.01 | +0.62 | 43905 |
| 2025 | 2061 | -0.260 | -1.50 | +0.0005 | +0.01% | -1.13 | +0.04 | +1.09 | 46218 |
| 2026 | 1279 | +0.389 | +1.78 | +0.0020 | +0.04% | -1.99 | -0.01 | -0.11 | 28641 |

**`tdprob_rb` (RB)**

| Season | Rows | Slope | z | Miss size change | % | z | Pick-right | z | Pairs |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 1305 | -0.102 | -0.41 | 0 (uncorrected) | 0 | | 0 | |  |
| 2022 | 1386 | +0.057 | +0.28 | +0.0057 | +0.13% | -2.07 | -0.10 | -0.86 | 18214 |
| 2023 | 1288 | +0.273 | +1.29 | +0.0014 | +0.03% | -2.71 | +0.01 | +0.12 | 15674 |
| 2024 | 1255 | +0.002 | +0.01 | +0.0024 | +0.05% | -1.11 | -0.03 | -0.23 | 15009 |
| 2025 | 1302 | -0.057 | -0.27 | +0.0030 | +0.06% | -1.90 | -0.13 | -1.41 | 15807 |
| 2026 | 766 | +0.193 | +0.60 | +0.0019 | +0.04% | -1.52 | -0.05 | -0.43 | 8727 |

**`k_stall` (K)**

| Season | Rows | Slope | z | Miss size change | % | z | Pick-right | z | Pairs |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 457 | -0.275 | -1.34 | 0 (uncorrected) | 0 | | 0 | |  |
| 2022 | 462 | -0.303 | -1.46 | -0.0099 | -0.28% | +0.79 | +0.17 | +0.18 | 6446 |
| 2023 | 472 | -0.312 | -1.59 | -0.0132 | -0.36% | +1.12 | +0.19 | +0.21 | 6712 |
| 2024 | 458 | +0.119 | +0.50 | +0.0141 | +0.37% | -0.99 | -1.27 | -1.24 | 6362 |
| 2025 | 456 | +0.005 | +0.02 | +0.0027 | +0.07% | -0.31 | +0.13 | +0.19 | 6077 |
| 2026 | 289 | +0.121 | +0.45 | +0.0126 | +0.33% | -1.44 | -0.11 | -0.14 | 3637 |

**`def_havoc` (DEF)**

| Season | Rows | Slope | z | Miss size change | % | z | Pick-right | z | Pairs |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 478 | -0.023 | -0.07 | 0 (uncorrected) | 0 | | 0 | |  |
| 2022 | 478 | -0.099 | -0.29 | +0.0004 | +0.01% | -0.44 | +0.08 | +0.57 | 5310 |
| 2023 | 480 | +0.267 | +0.88 | +0.0042 | +0.08% | -1.32 | -0.09 | -0.28 | 5412 |
| 2024 | 479 | +0.285 | +1.07 | -0.0021 | -0.04% | +1.05 | +0.00 | +0.00 | 5081 |
| 2025 | 478 | -0.125 | -0.40 | +0.0054 | +0.11% | -1.15 | -0.30 | -0.69 | 3937 |
| 2026 | 323 | +0.293 | +0.81 | -0.0001 | -0.00% | +0.02 | -0.19 | -0.51 | 3177 |

**`qb_air_epa` (QB)**

| Season | Rows | Slope | z | Miss size change | % | z | Pick-right | z | Pairs |
|---|---|---|---|---|---|---|---|---|---|
| 2021 | 525 | -0.004 | -0.01 | 0 (uncorrected) | 0 | | 0 | |  |
| 2022 | 497 | -0.452 | -1.13 | -0.0001 | -0.00% | +0.95 | +0.04 | +0.33 | 2337 |
| 2023 | 533 | +0.238 | +0.56 | +0.0192 | +0.24% | -1.69 | -1.49 | -1.47 | 2490 |
| 2024 | 531 | -0.481 | -1.08 | +0.0018 | +0.02% | -0.63 | -0.12 | -0.29 | 2556 |
| 2025 | 526 | +0.152 | +0.33 | +0.0033 | +0.04% | -0.47 | +0.21 | +0.32 | 2393 |
| 2026 | 341 | +0.341 | +0.75 | +0.0061 | +0.08% | -0.97 | -0.23 | -0.38 | 1726 |

### Controls (both hold)

- **x = 0 changes nothing:** slope exactly 0 and the largest change to any served number exactly 0, all six.
- **x shuffled within season and position** (seed 20270102): pooled |z| under 2 for all six (largest 1.01).

| Candidate | x = 0: slope | x = 0: largest change | Shuffled x: slope | z |
|---|---|---|---|---|
| `xyac_te` | 0.0 | 0.0 | -0.016 | -0.23 |
| `neutral_tsh_wr` | 0.0 | 0.0 | -0.000 | -0.00 |
| `tdprob_rb` | 0.0 | 0.0 | +0.079 | +1.01 |
| `k_stall` | 0.0 | 0.0 | -0.045 | -0.50 |
| `def_havoc` | 0.0 | 0.0 | -0.003 | -0.02 |
| `qb_air_epa` | 0.0 | 0.0 | -0.114 | -0.60 |

### Diagnostics (all registered, all reported)

**Other positions.** The same slope where the formula is defined for another position (300+ rows). The team
formulas (K, DEF) and the QB formula have no other position.

| Candidate | Other position | Rows | Slope | z | Seasons | Reading |
|---|---|---|---|---|---|---|
| `xyac_te` | WR | 11917 | +0.109 | +1.72 | 3 of 6 | weak |
| `xyac_te` | RB | 7182 | +0.077 | +0.87 | 5 of 6 | none |
| `neutral_tsh_wr` | TE | 5327 | +0.074 | +0.84 | 4 of 6 | none |
| `neutral_tsh_wr` | RB | 7198 | -0.094 | -0.99 | 3 of 6 | none |
| `tdprob_rb` | WR | 11965 | +0.086 | +1.14 | 3 of 6 | weak |
| `tdprob_rb` | TE | 5404 | +0.061 | +0.72 | 3 of 6 | none |

**Against the general stat it would replace** (owner, 2 Dec: additions and replacements). Same rows. "Seasons x
ahead" counts seasons where the indicator tracks actual points more closely than the general stat.

| Candidate | General stat | Rows | corr(x, g) | corr(actual, x) | corr(actual, g) | Seasons x ahead | x given g: slope | z | g given x: z |
|---|---|---|---|---|---|---|---|---|---|
| `xyac_te` | `om_ppg` | 5368 | +0.076 | +0.002 | +0.465 | 0 of 6 | -0.013 | -0.18 | -0.09 |
| `neutral_tsh_wr` | `om_tsh` | 11712 | +0.864 | +0.476 | +0.499 | 2 of 6 | -0.242 | -1.89 | +2.24 |
| `tdprob_rb` | `rz` | 7302 | +0.687 | +0.535 | +0.385 | 6 of 6 | +0.074 | +0.62 | -0.21 |
| `k_stall` | `implied` | 2594 | +0.105 | -0.008 | +0.122 | 1 of 6 | -0.125 | -1.38 | +0.35 |
| `def_havoc` | `recent` | 0 | not computable: `recent` is unknown on every DEF row of the frame; no other stat was put in its place | | | | | | |
| `qb_air_epa` | `om_ppg` | 2953 | +0.440 | +0.227 | +0.392 | 0 of 6 | +0.254 | +1.22 | -3.13 |

- `tdprob_rb` tracks RB points better than the red-zone count `rz` in 6 of 6 seasons (0.535 against 0.385), yet
  adds nothing to the served number: the model already has that information from other inputs.
- `neutral_tsh_wr` is nearly the same number as `om_tsh` (correlation 0.864) and slightly worse.
- `xyac_te` does not track TE points at all (0.002). This is the dated form of the NGS TE YAC-over-expected
  watch-list item (z 1.80); on dated data it shows nothing.
- `def_havoc`: its registered general stat `recent` is not a row fact for defences in this frame, so the
  comparison could not be made. Nothing was put in its place. Its `__replace` registration names a stat that
  DEF rows don't have; if it is ever run it needs a new registration.

**Rows a manager could start** (within twice the starter count by served number).

| Candidate | Rosterable rows | Slope | z | Seasons | Reading | By season z 2021 .. 2026 |
|---|---|---|---|---|---|---|
| `xyac_te` | 2304 | -0.018 | -0.13 | 4 of 6 | none | -0.25, -0.12, -0.01, +0.02, +0.66, -0.52 |
| `neutral_tsh_wr` | 6873 | -0.053 | -0.54 | 4 of 6 | none | -0.26, -0.32, +0.62, -1.50, -0.94, +1.31 |
| `tdprob_rb` | 4606 | +0.019 | +0.16 | 3 of 6 | none | -0.06, +0.51, +0.41, -0.23, -0.54, +0.28 |
| `k_stall` | 2180 | -0.096 | -0.97 | 3 of 6 | none | -1.72, -0.96, -1.55, +0.50, +0.70, +0.35 |
| `def_havoc` | 2184 | +0.079 | +0.55 | 3 of 6 | none | -0.18, -0.61, +0.79, +0.79, -0.02, +0.74 |
| `qb_air_epa` | 2184 | +0.268 | +1.23 | 3 of 6 | weak | +1.32, -0.54, +2.03, -0.92, +1.32, -0.05 |


### Registry

`protocol.registry_table` output. Specs are cut at 150 characters here; the full text is in the registry file.
Six screen variants recorded; **12 later primaries registered** (six additions, six replacements), all "not run".

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| nflverse_unused_screen | resid_slope_target_pos | primary | RESEARCH SCREEN, no adoption claim, nothing live changes (deterministic OLS; no trees or boosted refits, so no seeds). Question: does a point-in-time ... | 2027-01-02T11:57:43 | xyac_te TE: none, b -0.014 z -0.19, 4/6 seasons; neutral_tsh_wr WR: none, b +0.005 z +0.07, 3/6 seasons; tdprob_rb RB: none, b +0.056 z +0.62, 4/6 seasons; k_stall K: weak, b -0.122 z -1.35, 3/6 seasons; def_havoc DEF: none, b +0.075 z +0.60, 3/6 seasons; qb_air_epa QB: none, b -0.038 z -0.21, 3/6 seasons. Screen only, no adoption claim. |
| nflverse_unused_screen | fwd_corr_mae | diagnostic | Diagnostic, miss size: served + b_prev*z(x), b_prev fitted on the 2021..(s-1) seasons only for season s (2021 has no earlier season: uncorrected, delt ... | 2027-01-02T11:57:43 | xyac_te: +0.05% (z -1.55); neutral_tsh_wr: +0.03% (z -2.14); tdprob_rb: +0.07% (z -3.45); k_stall: +0.01% (z -0.04); def_havoc: +0.04% (z -1.23); qb_air_epa: +0.08% (z -1.97). MAE change vs served 2022-26, minus = smaller miss; z + = better. |
| nflverse_unused_screen | fwd_corr_pick_right | diagnostic | Diagnostic, pick-right: protocol.pick_right, control = served, arm = the fwd_corr_mae number, the function's default close band, by season, cluster = ... | 2027-01-02T11:57:43 | xyac_te: -0.09 pts of % (z -1.05, 54968 pairs); neutral_tsh_wr: +0.03 pts of % (z +1.11, 210716 pairs); tdprob_rb: -0.06 pts of % (z -1.34, 73431 pairs); k_stall: -0.18 pts of % (z -0.45, 29234 pairs); def_havoc: -0.10 pts of % (z -0.66, 22917 pairs); qb_air_epa: -0.32 pts of % (z -1.12, 11502 pairs). Close pairs from served, 2022-26. |
| nflverse_unused_screen | resid_slope_other_pos | diagnostic | Diagnostic: the primary statistic at the other positions the candidate could touch (not its registered target). | 2027-01-02T11:57:43 | xyac_te at WR: b +0.109 z +1.72 (weak); xyac_te at RB: b +0.077 z +0.87 (none); neutral_tsh_wr at TE: b +0.074 z +0.84 (none); neutral_tsh_wr at RB: b -0.094 z -0.99 (none); tdprob_rb at WR: b +0.086 z +1.14 (weak); tdprob_rb at TE: b +0.061 z +0.72 (none). Team formulas and the QB formula have no other position. |
| nflverse_unused_screen | replace_vs_general | diagnostic | Diagnostic for the replacement form (owner 2 Dec: own-built indicators as additions and replacements): on identical rows, (a) corr(actual, x) against ... | 2027-01-02T11:57:43 | xyac_te vs om_ppg: corr with actual +0.002 vs +0.465, x given g z -0.18; neutral_tsh_wr vs om_tsh: corr with actual +0.476 vs +0.499, x given g z -1.89; tdprob_rb vs rz: corr with actual +0.535 vs +0.385, x given g z +0.62; k_stall vs implied: corr with actual -0.008 vs +0.122, x given g z -1.38; def_havoc vs recent: not computable (recent unknown at its position); qb_air_epa vs om_ppg: corr with actual +0.227 vs +0.392, x given g z +1.22. |
| nflverse_unused_screen | rosterable_rows | diagnostic | Diagnostic: the primary statistic on rows a manager could start (research_gap_hunt.py 'rosterable' rule). | 2027-01-02T11:57:43 | xyac_te: b -0.018 z -0.13 (none, n 2304); neutral_tsh_wr: b -0.053 z -0.54 (none, n 6873); tdprob_rb: b +0.019 z +0.16 (none, n 4606); k_stall: b -0.096 z -0.97 (none, n 2180); def_havoc: b +0.079 z +0.55 (none, n 2184); qb_air_epa: b +0.268 z +1.23 (weak, n 2184). |
| nfu_xyac_te__add | add | primary, 3 seeds | Indicator nfu_xyac_te, target position TE. FORMULA: x = S / (n + 10), over the player's last 8 games with at least one catch that has an expected-YAC ... | 2027-01-02T12:21:17 | not run |
| nfu_xyac_te__replace | replace | primary, 3 seeds | Indicator nfu_xyac_te, target position TE. FORMULA: x = S / (n + 10), over the player's last 8 games with at least one catch that has an expected-YAC ... | 2027-01-02T12:21:17 | not run |
| nfu_neutral_tsh_wr__add | add | primary, 3 seeds | Indicator nfu_neutral_tsh_wr, target position WR. FORMULA: x = T_player / T_team, over the player's last 6 games in which he was targeted or carried t ... | 2027-01-02T12:21:17 | not run |
| nfu_neutral_tsh_wr__replace | replace | primary, 3 seeds | Indicator nfu_neutral_tsh_wr, target position WR. FORMULA: x = T_player / T_team, over the player's last 6 games in which he was targeted or carried t ... | 2027-01-02T12:21:17 | not run |
| nfu_tdprob_rb__add | add | primary, 3 seeds | Indicator nfu_tdprob_rb, target position RB. FORMULA: x = W_player / W_team, over the player's last 4 games in which he was targeted or carried the ba ... | 2027-01-02T12:21:17 | not run |
| nfu_tdprob_rb__replace | replace | primary, 3 seeds | Indicator nfu_tdprob_rb, target position RB. FORMULA: x = W_player / W_team, over the player's last 4 games in which he was targeted or carried the ba ... | 2027-01-02T12:21:17 | not run |
| nfu_k_stall__add | add | primary | Indicator nfu_k_stall, target position K. FORMULA: x = D / G, over the last 8 games of the row's team: D = its offensive drives (game_id, posteam, fix ... | 2027-01-02T12:21:17 | not run |
| nfu_k_stall__replace | replace | primary | Indicator nfu_k_stall, target position K. FORMULA: x = D / G, over the last 8 games of the row's team: D = its offensive drives (game_id, posteam, fix ... | 2027-01-02T12:21:17 | not run |
| nfu_def_havoc__add | add | primary | Indicator nfu_def_havoc, target position DEF. FORMULA: x = H / P, over the last 8 games of the row's team on defence (defteam): P = scrimmage plays (p ... | 2027-01-02T12:21:17 | not run |
| nfu_def_havoc__replace | replace | primary | Indicator nfu_def_havoc, target position DEF. FORMULA: x = H / P, over the last 8 games of the row's team on defence (defteam): P = scrimmage plays (p ... | 2027-01-02T12:21:17 | not run |
| nfu_qb_air_epa__add | add | primary | Indicator nfu_qb_air_epa, target position QB. FORMULA: x = A / (n + 100), over the player's last 8 games with at least one pass: A = sum of air_epa ov ... | 2027-01-02T12:21:17 | not run |
| nfu_qb_air_epa__replace | replace | primary | Indicator nfu_qb_air_epa, target position QB. FORMULA: x = A / (n + 100), over the player's last 8 games with at least one pass: A = sum of air_epa ov ... | 2027-01-02T12:21:17 | not run |

### Limits

- **A screen on misses is not an adoption test.** It asks whether a straight-line add-on to today's number
  helps. It cannot see an input that only helps inside the trees, or as a replacement after a refit.
- **Six readings.** About two of six would read "weak" by chance alone; one did. None reached |z| 2.
- **Frame date.** The served frame was built on 26 Dec 2026. Model changes merged since are not in it.
- **Standardising uses all six seasons' mean and SD** (as registered). That is a scale, not an outcome.
- **Each indicator is one formula.** A different window or cut is a new idea for a new registration, not a
  re-score. None is proposed: nothing here hints that a nearby formula would do better.

### Proposed order for the next round (the owner decides; nothing is built yet)

| Order | Test | Size | Chance | Why |
|---|---|---|---|---|
| 1 | `nfu_k_stall__add` (own_model, K) | S | low | The only weak reading; but the sign is there in 2021-23 and gone in 2024-26. Deterministic, hours. |
| 2 | `nfu_qb_air_epa__add` (own_model, QB) | S | low | None on all rows; weak on rosterable rows (z +1.23, 3 of 6). Deterministic, hours. |
| 3 | `nfu_tdprob_rb__replace` (Blend, RB, 3 seeds) | M | low | A better-made stat than `rz` (6 of 6 seasons), so a fair test of the replacement rule; no sign it moves the miss. Needs a Blend refit. |
| - | `xyac_te`, `neutral_tsh_wr`, `def_havoc` (both arms) | - | - | Leave "not run": no reading at any view. |
| next screen | ffopportunity actual-minus-expected splits; kicking detail | S each | low | Ranks 7 and 10 in Part 3; pass both tests, not screened this round. |
| own job | transactions and trades as a cross-check for "gone, not out" | S | medium | A fact source, not a projection input (Part 3, ranks 18-19). |

Plainly: on this evidence none of the six earns a Blend refit on its own. Rows 1 and 2 are cheap enough to run
for completeness; row 3 is there because the owner asked for replacements to be tested, not because the screen
points to it.

### For the chief of staff

1. The owner's 29 Dec 2026 request and the 2 Dec 2026 own-built-indicators rule are **not lines in
   `reports/owner_decisions.jsonl`** (worktree copy and origin/main). They come from the brief and `BACKLOG.md`
   line 732.
2. `BACKLOG.md` has **no "nflverse: what we don't use yet" section**. The backlog note (section 3, with his
   words, what we do today, what was tested here, and the tests above) is still to be written. This job did not
   touch `BACKLOG.md`.
3. Connection check, what may need a fix job:
   - **NGS and ESPN QBR** were reported stuck at Week 13 in December. Upstream both now hold Weeks 1-17. This job
     did not check whether our cached copies refreshed; if the next full build still warns, the fault is our
     cache, a small fix job.
   - **2026 participation** answers 404 until after the post-season, so route share stays dormant (expected).
   - **PFR advanced stats and FTN charting** run a week behind (Week 16 on 2 Jan). The Blend trains on both;
     worth confirming its live rows treat the newest week as unknown, not as zero.
4. `CLAUDE.md` says "NGS and participation tested, not inputs". True for `own_model.py` only: the Blend trains on
   NGS, FTN, PFR, QBR, ffopportunity and past-season participation. A wording fix for the owner to approve.
5. `nfu_def_havoc__replace` names `recent`, which DEF rows don't carry (see above).

---

Parts 1 to 3 below are tasks 1 and 2 as written, with Part 3's signal column now filled.

### Task 1 in short (inventory and connection)

- **The connection works.** 22 of the 23 files our code asks for answer 200 and are current. The one 404 is 2026
  play-by-play participation, which nflverse publishes only after the post-season (expected, not a fault).
- **Next Gen Stats and ESPN QBR are current again.** The board reported them stuck at Week 13; both files now hold
  2026 Weeks 1 to 17 with no week missing (changed Sat 2 Jan 09:01 and Fri 1 Jan 14:01 SAST).
- **Week 17 is under way** (1 of 16 games played, Thu 31 Dec). Play by play, stats, snaps, NGS, QBR and ffopportunity
  already hold that game. PFR advanced stats and FTN charting stop at Week 16 (last changed 31 Dec and 30 Dec).
- **26 of 26 nflreadr `load_*` functions are in the inventory**: 30 datasets (some functions serve two or three
  files) plus `load_from_url`, a helper with no data. 18 datasets are read by a build or the Blend training, 12 are
  not read at all. nflverse.com's own dictionary lists 29 tables; every one is served by an nflreadr function.
- **Play by play: 372 columns, 72 read live, 11 research only, 289 unused** (372 of 372 dictionary columns, each in
  exactly one family). **Player stats (week): 150 columns, 90 read live, 60 unused** (150 of 150).
- **Never read:** season rosters, players, contracts, officials, NFL trades, transactions, teams, season-level
  player and team stats, season-level PFR and QBR, ffopportunity per-play files.


## Part 1: Connection

One row per file our code reads today, at the URL exactly as the code builds it for 2026. HEAD requests, 2 Jan 2027
early afternoon SAST. "Newest rows" is read from the file itself.

| Dataset | Our code builds it at | HTTP | Size MB | Last changed (SAST) | Newest rows | 2026 weeks in the file |
|---|---|---|---|---|---|---|
| player stats (week) | `scripts/sources.py:155` | 200 | 7.43 | Sat 02 Jan 2027 12:02 | 2026 Week 17 | 1-17 |
| team stats (week) | `scripts/sources.py:160` | 200 | 0.2 | Sat 02 Jan 2027 12:02 | 2026 Week 17 | 1-17 |
| snap counts (PFR) | `scripts/sources.py:164` | 200 | 2.03 | Fri 01 Jan 2027 14:01 | 2026 Week 17 | 1-17 |
| injury reports | `scripts/sources.py:169` | 200 | 0.64 | Sat 02 Jan 2027 09:01 | 2026 Week 17 | 1-17 |
| rosters (weekly) | `scripts/sources.py:176` | 200 | 13.95 | Sat 02 Jan 2027 09:02 | 2026 Week 17 | 1-17 |
| schedules, results and lines (nfldata games.csv) | `scripts/sources.py:22` | 200 | 2.2 | not sent | 2026 Week 17 (latest game with a result) |  |
| depth charts | `scripts/qb_context.py:425` | 200 | 95.0 | Sat 02 Jan 2027 09:01 | snapshot 2027-01-02T07:00:59Z (first and last 256 KB of the file; over 50 MB, not fetched whole) |  |
| play by play (.csv) | `scripts/qb_context.py:106` | 200 | 84.43 | Sat 02 Jan 2027 12:01 | 2026 Week 17 (first and last 256 KB of the file; over 50 MB, not fetched whole) |  |
| play by play (.csv.gz) | `scripts/fs_facts_pbp.py:90` | 200 | 16.84 | Sat 02 Jan 2027 12:01 | 2026 Week 17 | 1-17 |
| play-by-play participation | `scripts/fs_facts_scheme.py:96` | 404 |  | not sent | no file |  |
| FTN charting | `scripts/fs_facts_scheme.py:97` | 200 | 6.92 | Wed 30 Dec 2026 16:01 | 2026 Week 16 | 1-16 |
| PFR advanced stats week pass | `scripts/def_components.py:156` | 200 | 0.06 | Thu 31 Dec 2026 14:02 | 2026 Week 16 | 1-16 |
| PFR advanced stats week rush | `scripts/features.py:249` | 200 | 0.17 | Thu 31 Dec 2026 14:02 | 2026 Week 16 | 1-16 |
| PFR advanced stats week rec | `scripts/features.py:249` | 200 | 0.33 | Thu 31 Dec 2026 14:02 | 2026 Week 16 | 1-16 |
| PFR advanced stats week def | `scripts/def_absences.py:110` | 200 | 0.79 | Thu 31 Dec 2026 14:03 | 2026 Week 16 | 1-16 |
| Next Gen Stats passing | `scripts/fs_facts.py:109` | 200 | 0.63 | Sat 02 Jan 2027 09:01 | 2026 Week 17 | 1-17 |
| Next Gen Stats receiving | `scripts/ngs.py:32` | 200 | 1.06 | Sat 02 Jan 2027 09:01 | 2026 Week 17 | 1-17 |
| Next Gen Stats rushing | `scripts/ngs.py:32` | 200 | 0.36 | Sat 02 Jan 2027 09:01 | 2026 Week 17 | 1-17 |
| ESPN QBR (week level) | `scripts/fs_facts_game.py:63` | 200 | 3.75 | Fri 01 Jan 2027 14:01 | 2026 Week 17 | 1-17 |
| draft picks (PFR) | `scripts/calibrate.py:47` | 200 | 1.66 | Wed 30 Dec 2026 07:03 | season 2026 |  |
| combine (PFR) | `scripts/fs_facts.py:764` | 200 | 0.89 | Thu 12 Mar 2026 19:51 | season 2026 |  |
| ffopportunity expected points (weekly) | `scripts/features.py:29` | 200 | 4.55 | Fri 01 Jan 2027 15:59 | 2026 Week 17 | 1-17 |
| player id map (DynastyProcess) | `scripts/sources.py:24` | 200 | 2.65 | not sent | 12558 rows (no season or week column) |  |

Notes:
- `raw.githubusercontent.com` sends no last-modified header (games.csv, the id map). The same schedule on the
  release (`schedules/games.csv`) was last changed Sat 2 Jan 14:06 SAST.
- Depth charts for 2026 are 95 MB: since 2025 every daily update is appended with a timestamp. The newest snapshot
  is 2 Jan 2027 09:00 SAST.
- Participation exists for 2016 to 2025; the 2025 file was published on 10 Feb 2026.
- Refused here, not retried: the GitHub API, the github.com releases pages and status.nflverse.com (nflverse's
  own update-status page). So release tags that no nflreadr function serves could not be listed.

## Part 2: Inventory

One row per dataset. Sizes are the .csv content-length from HEAD (2021 to 2026 summed; for a one-file dataset the
whole file). We can read csv and csv.gz on the standard library; parquet, rds and qs we cannot. Seasons were probed
at 1999 and 2016 to 2026, and bisected in between when 1999 was missing.

| Dataset (nflreadr function) | Status | Columns | Read live | Research only | Unused | Seasons | MB 2021-26 | Formats | A week's rows before its kickoffs? | First citation |
|---|---|---|---|---|---|---|---|---|---|---|
| play by play (`load_pbp`) | read_live | 372 | 72 | 11 | 289 | 1999-2026 | 582.47 | csv, csv.gz, parquet, rds | no | `scripts/coverage.py:56` |
| play-by-play participation (`load_participation`) | read_live | 26 | 10 | 1 | 15 | 2016-2025 | 193.5 | csv, parquet, rds | no | `scripts/coverage.py:54` |
| player stats (week) (`load_player_stats`) | read_live | 150 | 90 | 0 | 60 | 1999-2026 | 49.74 | csv, csv.gz, parquet, rds | no | `scripts/build_board.py:109` |
| player stats (reg/post/regpost season totals) (`load_player_stats`) | unused | 148 | 0 | 0 | 148 | 1999-2026 | 5.26 | csv, csv.gz, parquet, rds | no |  |
| team stats (week) (`load_team_stats`) | read_live | 138 | 78 | 0 | 60 | 1999-2026 | 1.34 | csv, csv.gz, parquet, rds | no | `scripts/build_board.py:116` |
| team stats (reg/post/regpost season totals) (`load_team_stats`) | unused | 136 | 0 | 0 | 136 | 1999-2026 | 0.12 | csv, csv.gz, parquet, rds | no |  |
| snap counts (PFR) (`load_snap_counts`) | read_live | 16 | 16 | 0 | 0 | 2012-2026 | 14.0 | csv, csv.gz, parquet, rds | no | `scripts/def_absences.py:188` |
| injury reports (`load_injuries`) | read_live | 16 | 16 | 0 | 0 | 2009-2026 | 4.38 | csv, csv.gz, parquet, rds | yes | `scripts/def_absences.py:188` |
| rosters (season) (`load_rosters`) | unused | 36 | 0 | 0 | 36 | 1999-2026 | 6.05 | csv, csv.gz, parquet, rds | yes |  |
| rosters (weekly) (`load_rosters_weekly`) | read_live | 36 | 25 | 0 | 11 | 2002-2026 | 90.57 | csv, csv.gz, parquet, rds | unknown | `scripts/features_store.py:101` |
| depth charts (`load_depth_charts`) | read_live | 12 | 7 | 0 | 5 | 2001-2026 | 161.65 | csv, csv.gz, parquet, rds | yes from 2025 | `scripts/features.py:123` |
| Next Gen Stats (passing, receiving, rushing) (`load_nextgen_stats`) | read_live | 51 | 41 | 1 | 9 | 2016-2026 | 6.17 (one file, all seasons) | csv, csv.gz, parquet, rds | no | `scripts/features_store.py:99` |
| PFR advanced stats (week: pass, rush, rec, def) (`load_pfr_advstats`) | read_live | 50 | 33 | 0 | 17 | 2018-2026 | 9.47 | csv, csv.gz, parquet, rds | no | `scripts/def_absences.py:188` |
| PFR advanced stats (season: pass, rush, rec, def) (`load_pfr_advstats`) | unused | 78 | 0 | 0 | 78 | unknown | 1.78 (one file, all seasons) | csv, csv.gz, parquet, rds | no |  |
| ESPN QBR (week level) (`load_espn_qbr`) | read_live | 32 | 20 | 0 | 12 | 2006-2026 | 3.75 (one file, all seasons) | csv, csv.gz, parquet, rds | no | `scripts/features_store.py:105` |
| ESPN QBR (season level) (`load_espn_qbr`) | unused | 24 | 0 | 0 | 24 | unknown | 0.57 (one file, all seasons) | csv, csv.gz, parquet, rds | no |  |
| FTN charting (`load_ftn_charting`) | read_live | 29 | 19 | 0 | 10 | 2022-2026 | 38.53 | csv, parquet, rds | no | `scripts/fs_facts_scheme.py:140` |
| schedules, results and lines (`load_schedules`) | read_live | 46 | 42 | 0 | 4 | 1999-2026 | 2.2 (one file, all seasons) | csv, csv.gz, parquet, rds | yes for kickoff, rest, lines, roof, surface, coaches, stadium; no for scores, overtime, as-played temp and wind | `scripts/actuals.py:93` |
| draft picks (PFR) (`load_draft_picks`) | read_live | 36 | 18 | 0 | 18 | 1980-2026 | 1.66 (one file, all seasons) | csv, csv.gz, parquet, rds | yes for the pick itself; career totals | `scripts/calibrate.py:71` |
| combine (PFR) (`load_combine`) | read_live | 18 | 17 | 0 | 1 | 2000-2026 | 0.89 (one file, all seasons) | csv, csv.gz, parquet, rds | yes | `scripts/features_store.py:101` |
| contracts (OverTheCap) (`load_contracts`) | unused | 26 | 0 | 0 | 26 | unknown | 2.12 (one file, all seasons) | csv.gz, parquet, rds | unknown |  |
| officials (`load_officials`) | unused | 8 | 0 | 0 | 8 | unknown | 3.45 (one file, all seasons) | csv, csv.gz, parquet, rds | unknown |  |
| players (ids and bio) (`load_players`) | unused | 39 | 0 | 0 | 39 | unknown | 7.71 (one file, all seasons) | csv, csv.gz, parquet, rds | yes |  |
| teams (names, colours, logos) (`load_teams`) | unused | 16 | 0 | 0 | 16 | unknown | 0.02 (one file, all seasons) | csv, csv.gz, parquet, rds | yes |  |
| NFL trades (`load_trades`) | unused | 11 | 0 | 0 | 11 | unknown | 0.29 (one file, all seasons) | csv, csv.gz, parquet, rds | yes |  |
| transactions (`load_transactions`) | unused | 12 | 0 | 0 | 12 | 1999-2026 | 4.68 | csv, csv.gz, parquet, rds | yes |  |
| ffopportunity expected points (weekly) (`load_ff_opportunity`) | read_live | 159 | 43 | 0 | 116 | 2006-2026 | 31.71 | csv, parquet, rds | no | `scripts/features.py:106` |
| ffopportunity expected points (per pass play, per rush play) (`load_ff_opportunity`) | unused | 75 | 0 | 0 | 75 | 2006-2026 | 92.33 | csv, parquet, rds | no |  |
| player id map (DynastyProcess) (`load_ff_playerids`) | read_live | 35 | 14 | 0 | 21 | unknown | 2.65 (one file, all seasons) | csv, rds | yes | `scripts/build_board.py:595` |
| FantasyPros expert ranks (DynastyProcess: draft, week, all) (`load_ff_rankings`) | read_live | 25 | 11 | 0 | 14 | unknown | 0.96 (one file, all seasons) | csv, rds | yes, dated by scrape; policy | `scripts/ci_gate.py:351` |
| (helper: loads any URL; no dataset) (`load_from_url`) | not a dataset | | | | | | | | | |

How "read" was decided: a column counts as read when its name is a string, or a word in a field list, in one of
our files that reads that dataset. Read live = that file is imported by a board build or the weekly Blend training
(or is an offline fit whose saved parameters are live). Research only = named only by a research script. The
feature store keeps every column of the files it loads, so for those datasets a column is read only when a feature
generator (`scripts/fsg/*.py`) names it. A name shared by two datasets in one file counts for both, so the unused
lists are if anything short.

### Play by play: unused columns by family (289)

| Family | Unused | Read live | Examples of what is unused |
|---|---|---|---|
| Expected pass | 1 | 1 | `xpass` (we read `pass_oe`) |
| Completion probability | 1 | 1 | `cp` (we read `cpoe`) |
| Expected YAC | 5 | 0 | `xyac_mean_yardage`, `xyac_epa`, `xyac_success`, `xyac_fd` |
| Win probability | 26 | 1 | `wpa`, `vegas_wp`, `home_wp_post`, air and YAC WPA |
| Expected points and EPA | 28 | 2 | `ep`, `air_epa`, `yac_epa`, `comp_air_epa`, scoring chances (`td_prob`, `fg_prob`) |
| Drive and series | 20 | 4 | `drive_play_count`, `drive_time_of_possession`, `drive_inside20`, `drive_start_yard_line`, `series_result` |
| Penalties and replay | 9 | 0 | `penalty_type`, `penalty_yards`, `penalty_player_id` |
| Pressure, sacks and hits | 15 | 2 | who hit or sacked (`qb_hit_1_player_id`, `sack_player_id`), `tackled_for_loss` |
| Tackles and pass defence | 33 | 0 | tackler and `pass_defense_1_player_id` ids |
| Fumbles | 24 | 1 | `fumble_forced`, who fumbled and recovered |
| Special teams | 32 | 1 | punt and kickoff outcomes, returner ids |
| Kicks and conversions | 6 | 3 | `two_point_conv_result` (4 more are research only: `kick_distance`, `kicker_player_id`) |
| Clock, down, field position | 13 | 4 | `qtr`, `play_clock`, `end_yard_line` (3 research only: `goal_to_go`, `ydstogo`, `game_seconds_remaining`) |
| Personnel and formation | 2 | 0 | `shotgun`, `no_huddle` (personnel itself is in participation) |
| Pass and run detail | 4 | 17 | `pass_length`, `yards_after_catch`, `incomplete_pass` |
| Timeouts, score state, scoring plays, down conversions | 26 | 6 | `posteam_timeouts_remaining`, `third_down_converted`, `td_player_id` |
| Ids, names, laterals, venue, description | 44 | 29 | `receiver_id`, `fantasy_player_id`, `desc`, `surface`, lateral ids |

### Other unused columns worth knowing

- **Player stats (week), 60 unused:** defensive player lines (`def_tackles_solo`, `def_qb_hits`, `def_pass_defended`:
  11), kicking detail (`fg_long`, `fg_missed_40_49`, `gwfg_att`, `pat_blocked`: 20), punting (13), fumble detail (12),
  penalties and misc yards (3), `position_group`.
- **Participation (2016-2025), 15 unused:** `offense_formation`, `defense_players`, `players_on_play`, `n_offense`,
  `n_defense`, `time_to_throw`, `ngs_air_yards`, position lists. `was_pressure` is research only.
- **FTN charting, 10 unused:** `read_thrown`, `is_interception_worthy`, `is_throw_away`, `is_qb_fault_sack`,
  `is_trick_play`, `n_offense_backfield`, `starting_hash`, `is_qb_sneak`.
- **PFR advanced stats (week), 17 unused:** coverage allowed by each defender (`def_adot`, `def_yards_allowed_per_tgt`,
  `def_passer_rating_allowed`, `def_completions_allowed`), `def_missed_tackles`, and rate versions of counts we read.
- **ffopportunity weekly, 116 unused:** 73 are the team-level `*_team` columns; the rest are actuals and
  actual-minus-expected splits (`*_yards_gained_diff`, `*_touchdown_diff`, `*_first_down_diff`, two-point).
- **Next Gen Stats, 9 unused:** plain totals we already have elsewhere; `avg_rush_yards` is rebuilt as a rate.
- **Injuries:** the dictionary lists `date_modified` (when a line was posted); the 2026 file no longer has it.

## Part 3: Ranked shortlist (written before any scoring; signal column filled by Part 4)

Every unused or research-only dataset and column family from Part 2, ranked by chance of helping against build
time (S hours, M a day, L days). Written and committed before any residual was read; the signal-check column is
filled by the screen (task 3). A candidate is screened only if it is point-in-time (built from games finished
before the row's week, or published before kickoff) and reaches back to 2021. "Lagged" means the file appears
after the games, so only earlier weeks' rows are used. What the earlier tests set as the bar: route share and
targets per route as additions at WR +0.19% (z 1.8), nothing at RB or TE; estimated routes closed on 25 Dec
(snap share does the same job); NGS TE YAC over expected +0.25% (z 1.80) on the watch list, with the NGS file
not dated; matchups are priced by the lines, so opponent inputs start with a low chance.

### Shortlisted (6 candidates, 12 later tests: one addition and one replacement each)

| Rank | Dataset | Columns | Decision | Point-in-time | Seasons | Size | Signal check | Recommendation |
|---|---|---|---|---|---|---|---|---|
| 1 | play by play, expected YAC | `xyac_mean_yardage` with `yards_after_catch` | This week's projection, TE (`xyac_te`) | lagged: per-game rows, dated by the game | 1999-2026 (xYAC from 2006) | in the 582 MB we already cache | Miss size +0.05% (worse, z −1.55); pick-right −0.09 points (z −1.05). Slope −0.014, z −0.19, 4 of 6 seasons. **None.** | Don't build. Was: screen, S, medium: the dated form of the NGS TE YAC-over-expected watch-list item (z 1.80, 6 of 6 seasons), whose only stated flaw was the undated file. Refines `om_ppg`. |
| 2 | play by play, win probability | `vegas_wp` | This week's projection, WR (`neutral_tsh_wr`): target share on plays with the game still open | lagged | 1999-2026 | cached | Miss size +0.03% (worse, z −2.14); pick-right +0.03 points (z +1.11). Slope +0.005, z +0.07, 3 of 6 seasons. **None.** | Don't build. Was: screen, S, medium: rule 3 already halves 45+ pass games as noise; this measures the same thing per play. Refines `om_tsh`. |
| 3 | play by play, EP and EPA | `td_prob` | This week's projection, RB (`tdprob_rb`): his share of the team's scoring-chance-weighted touches | lagged | 1999-2026 | cached | Miss size +0.07% (worse, z −3.45); pick-right −0.06 points (z −1.34). Slope +0.056, z +0.62, 4 of 6 seasons. **None.** | Build last, as a replacement only (M, low). Was: screen, S, medium: touchdowns are the largest RB miss and the red-zone share (`rz`) is a hard cut at the 20; this weights every touch by the chance the drive scores. Refines `rz`. |
| 4 | play by play, drive and series | `drive_inside20`, `fixed_drive`, `fixed_drive_result` | K (`k_stall`): drives inside the 20 that don't end in a touchdown | lagged, team-week | 1999-2026 | cached | Miss size +0.01% (level, z −0.04); pick-right −0.18 points (z −0.45). Slope −0.122, z −1.35, 3 of 6 seasons. **Weak.** | Build first if anything is built (S, low). Was: screen, S, low to medium: the kicker model reads implied points and attempts; the field-goal versus touchdown mix of a team's scoring chances isn't read. Refines `implied`. |
| 5 | play by play, pressure, tackles, fumbles | `tackled_for_loss`, `fumble_forced`, `pass_defense_1_player_id` with `qb_hit`, `sack`, `interception` | DEF (`def_havoc`): disruptive plays per defensive snap | lagged, team-week | 1999-2026 | cached | Miss size +0.04% (worse, z −1.23); pick-right −0.10 points (z −0.66). Slope +0.075, z +0.60, 3 of 6 seasons. **None.** | Don't build. Was: screen, S, low to medium: DEF points come from sacks and turnovers, which are noisy; the plays that lead to them are more frequent. Refines `recent`. |
| 6 | play by play, EP and EPA | `air_epa` | This week's projection, QB (`qb_air_epa`): value of his throws before the catch | lagged | 1999-2026 (air EPA from 2006) | cached | Miss size +0.08% (worse, z −1.97); pick-right −0.32 points (z −1.12). Slope −0.038, z −0.21, 3 of 6 seasons. **None.** | Build second if anything is built (S, low). Was: screen, S, low to medium: no challenger has beaten the QB model; this splits his passing value from his receivers' YAC. Refines `om_ppg`. |

### Ranked, not screened

| Rank | Dataset | Columns | Decision | Point-in-time | Seasons | Size | Signal check | Recommendation |
|---|---|---|---|---|---|---|---|---|
| 7 | ffopportunity weekly | actual-minus-expected splits (`*_yards_gained_diff`, `*_touchdown_diff`, `*_first_down_diff`) | This week's projection, RB/WR/TE efficiency | lagged | 2006-2026 | 32 MB, cached | not screened | Next round. S, low to medium: the Blend already reads expected points and the actuals, so the difference is a linear mix of inputs trees have; passes both tests, left out to keep the screen to six. |
| 8 | play by play, pass and run detail | `pass_length`, `yards_after_catch`, `incomplete_pass` | WR deep-target share | lagged | 1999-2026 | cached | not screened | Next round. S, low: air yards and aDOT are already read, and this is a coarser cut of them. |
| 9 | ffopportunity weekly | 73 `*_team` columns | Team volume (rule 1) | lagged | 2006-2026 | cached | not screened | Next round. S, low: team totals are rebuilt from team stats and the lines price volume. |
| 10 | player stats (week) | kicking detail (`fg_long`, made and missed by distance, `gwfg_att`, `pat_blocked`) | K, distance-weighted | lagged | 1999-2026 | 50 MB, cached | not screened | Next round. S, low: kickers are distance-weighted here and `om_k_ppa` already reads points per attempt; few attempts per kicker. |
| 11 | PFR advanced stats (week) | coverage allowed per defender (`def_adot`, `def_yards_allowed_per_tgt`, `def_passer_rating_allowed`), `def_missed_tackles` | Matchup for WR/TE; DEF | lagged; stops a week behind (Week 16 on 2 Jan) | 2018-2026 | 9 MB | not screened | Later. M, low: matchups are priced by the lines (opponent inputs added nothing), and it needs who covers whom. |
| 12 | play by play, clock, formation, timeouts, score state | `shotgun`, `no_huddle`, `qtr`, `play_clock`, `third_down_converted` | Team pace and pass volume | lagged | 1999-2026 | cached | not screened | Later. S, low: pass attempts come from spread and total (rule 2); pass rate over expected is already read. |
| 13 | play by play, special teams, penalties, kicks | punt and kickoff outcomes, returner ids, `penalty_type`, `two_point_conv_result` | DEF return scores; K | lagged | 1999-2026 | cached | not screened | Later. S, low: return touchdowns are too rare to predict; penalties have no fantasy points. |
| 14 | player stats (week) | defensive player lines (`def_tackles_solo`, `def_qb_hits`, `def_pass_defended`), punting, fumble detail | DEF, through who is out | lagged | 1999-2026 | cached | not screened | Later. M, low: `def_absences` already prices missing defenders from snaps; a quality weight per defender is a bigger build. |
| 15 | ESPN QBR (week) | 12 unused of 32 (`qb_plays`, `epa_total`, `pass`, `run`, `sack`, `penalty` parts) | QB | lagged | 2006-2026 | 4 MB | not screened | Later. S, low: the Blend reads the other 20; at QB no challenger beat the model. |
| 16 | Next Gen Stats | 9 unused totals | none new | lagged, weekly file not dated | 2016-2026 | 6 MB | not screened | Skip: plain totals we have elsewhere. |
| 17 | rosters (weekly) | 11 unused (`years_exp`, `entry_year`, `draft_number`, `status_description_abbr`) | Injuries and chance of playing; prospects | unknown whether a week's rows are out before kickoff | 2002-2026 | 91 MB | not screened | Fails point-in-time until a week's publication time is measured. S, low. |
| 18 | transactions | all 12 | Traded or released players; waivers | yes, dated | 1999-2026 | 5 MB | not screened | Not a projection screen: a fact source. S, medium as a cross-check for "gone, not out" (Sleeper and snaps do this today); propose as its own small job. |
| 19 | NFL trades | all 11 | Traded players; keepers | yes, dated | unknown | 0.3 MB | not screened | As 18; first season unknown, so it fails the 2021 test until fetched whole. |
| 20 | contracts (OverTheCap) | all 26 (`apy`, `guaranteed`, `years`) | Keepers and prospects: pay as the team's view of a role | not dated per week (one current file) | unknown | 2 MB, csv.gz | not screened | Fails both tests: no history of what was known when. M, medium for the prospect model if a dated signing year is enough; off-season job. |
| 21 | players (ids and bio) | all 39 (`birth_date`, `draft_pick`, `rookie_season`, `height`, `weight`) | Keepers and prospects; id matching | yes for bio | unknown | 8 MB | not screened | Not a weekly screen. S, low: age and draft pick are already read from draft picks and the combine; useful as a spare id map. |
| 22 | draft picks, combine | 18 and 1 unused (career totals, `cfb_player_id`) | Prospects | career totals are as of today, not dated | 1980-2026 | 2 MB | not screened | Fails point-in-time (totals include later seasons). Skip. |
| 23 | FTN charting | 10 unused (`read_thrown`, `is_interception_worthy`, `is_throw_away`, `is_qb_fault_sack`) | QB; DEF interceptions | lagged; stops a week behind | 2022-2026 | 39 MB | not screened | Fails the 2021 test. S, medium for QB interception-worthy throws once five seasons are enough; the Blend reads the other 19. |
| 24 | participation | 15 unused (`offense_formation`, `time_to_throw`, `defense_players`, `n_offense`); `was_pressure` research only | Routes, personnel, pressure | lagged by a season: 2026 is published after the post-season | 2016-2025 | 194 MB | not screened | Fails the seasons test (no 2026 rows, so 0% coverage in one of six seasons); route share +0.19% at WR (z 1.8) and estimated routes are closed. Re-look when 2026 is published. |
| 25 | depth charts | 5 unused (`dt`, `pos_rank` detail, `elias_id`) | Starters, QB changes | dated only from 2025 | 2001-2026 | 162 MB | not screened | Fails point-in-time before 2025. The timestamps are worth a live check of our QB-change alert, not a screen. |
| 26 | ffopportunity per play | all 75 | Expected points per play | lagged | 2006-2026 | 92 MB | not screened | Skip. L, low: the weekly file is these rows summed, and play by play carries the same plays. |
| 27 | officials | all 8 | Penalties, pace | crew assignment timing unknown | unknown | 3 MB | not screened | Fails both tests as known today. S, low. |
| 28 | season totals: player stats, team stats, PFR advanced, QBR | 148, 136, 78, 24 | none | no: a season's total includes weeks after the row | 1999-2026 | 8 MB | not screened | Fails point-in-time. Skip: the weekly files hold the same numbers, dated. |
| 29 | rosters (season), teams | 36, 16 | none | yes | 1999-2026 | 6 MB | not screened | Skip: nothing the weekly rosters and our team table lack. |
| 30 | schedules; player id map; FantasyPros file | 4, 21, 14 unused | none | yes | to 2026 | 6 MB | not screened | Skip: ids we don't need; unused rank columns are barred by the expert-ranks rule (one use only). |
| 31 | play by play, ids, names, description, win-probability and EPA columns not named above | about 150 | none directly | lagged | 1999-2026 | cached | not screened | Skip for now: `desc` text could date in-game injuries (L, low); the rest repeat columns above. |

How the six were picked: all are built from play-by-play files already on disk (no new download), each takes
hours, each aims at a different position, and each refines a named general stat, so the owner's 2 Dec rule
(addition and replacement) can be tested for every one. Build time is the same for all six, so the order is
chance alone. The formulas, windows and target positions are fixed in
`reports/registry/nflverse_unused_20270102.jsonl` (ideas `nfu_<candidate>__add` and `nfu_<candidate>__replace`).

### Registered, built and checked (task 2; still no residual read)

- **Registered:** 12 primaries, so 12 later tests: for each of the six candidates one addition
  (`nfu_<c>__add`) and one replacement of the general stat it refines (`nfu_<c>__replace`; owner, 2 Dec 2026).
  The three that would join the Blend (`xyac_te`, `neutral_tsh_wr`, `tdprob_rb`) are registered with 3 seeds; the
  three on own_model (`k_stall`, `def_havoc`, `qb_air_epa`) are deterministic. All read "not run";
  `scripts/dev/nflverse_unused/register_candidates.py` holds the exact wording.
- **Built:** `scripts/dev/nflverse_unused/build_indicators.py` reads only key, season, week, pos, team and name
  from the frame and writes one column per candidate for all 54,946 rows (every indicator is filled wherever it
  is defined, so the other-position diagnostic can read it). No new download: play by play 2020-25 from the
  cache, 2026 from task 1's copy.
- **Lag check:** `scripts/dev/nflverse_unused/check_lag.py` recomputes 3 rows per candidate from raw plays of
  earlier weeks only, with separate code: 18 of 18 match.
- **Coverage** (`reports/nflverse_unused_coverage.json`; rows known / frame rows at the target position; the
  frame's graded mask is not read in this task, so the denominator is every frame row at that position). No
  candidate is under 50% in any season, so none is dropped from the screen.

| Candidate | Position | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Screen |
|---|---|---|---|---|---|---|---|---|
| `xyac_te` | TE | 1568 / 1648 | 1638 / 1715 | 1544 / 1621 | 1563 / 1644 | 1666 / 1746 | 988 / 1053 | kept |
| `neutral_tsh_wr` | WR | 3012 / 3147 | 2943 / 3049 | 2861 / 2954 | 2865 / 2996 | 2894 / 3001 | 1758 / 1873 | kept |
| `tdprob_rb` | RB | 1817 / 1833 | 1897 / 1897 | 1790 / 1798 | 1656 / 1660 | 1754 / 1808 | 1042 / 1045 | kept |
| `k_stall` | K | 555 / 555 | 553 / 553 | 527 / 527 | 556 / 556 | 553 / 553 | 339 / 339 | kept |
| `def_havoc` | DEF | 512 / 512 | 510 / 510 | 512 / 512 | 512 / 512 | 512 / 512 | 326 / 326 | kept |
| `qb_air_epa` | QB | 912 / 912 | 875 / 875 | 924 / 924 | 925 / 925 | 904 / 904 | 527 / 527 | kept |

## Found on the way (tasks 1 and 2)

- `CLAUDE.md` says "NGS and participation tested, not inputs". That holds for `own_model.py`. The Blend (live at RB,
  WR and TE) does train on Next Gen Stats, FTN charting, PFR advanced stats, ESPN QBR, ffopportunity and past-season
  participation through the feature store (export features such as `p_ngs_rush_*`, `p_ftn_*`, `o_ftn_blitz_*`).
- nflreadr's own dictionary for player stats is the old 48-column one; nflverse.com/dictionary has the current 150.
- `BACKLOG.md` has no section "nflverse: what we don't use yet" (checked in this worktree and on origin/main); none
  was created. The owner's 29 Dec request and the 2 Dec own-indicators rule are not lines in
  `reports/owner_decisions.jsonl`; they come from the brief and `BACKLOG.md` line 732.
- Downloads for this step: 44 requests, 72.8 MB (log in the scratch folder), every file under 50 MB.
