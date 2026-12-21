# Keeper prospect model: last-6 opportunity share in place of last-4 (21 Dec 2026)

Owner (21 Dec 2026): "Start this now: For next season: replacing his last-4 share with his last-6 share showed
a positive sign, winning or tying all five seasons, but it fell short of the 2-SE bar."

Script: `python scripts/research_keeper_last6.py` (`register`, then no argument to score; `wire` writes the
switched-off fit). Registry: `reports/registry/keeper_last6.jsonl`, results `keeper_last6.json`. Harness:
`scripts/research_keeper_recent_role.py` (rows, fit and projection are `keepers_fit`'s and `keepers`' own).

## Registered before scoring (commit f7cb862)

- **Primary, `l6_for_l4`:** at WR and TE the prospect model reads his opportunity share (targets + carries of
  the team's) over his last 6 games of the season in place of his last 4 (`osh_l4` → `osh_l6`); every other
  input, the ridge and the weights unchanged.
- **Rows and scoring:** `keepers_fit.prospect_rows` as the live fit builds them (PR 119's games fixes in),
  WR + TE, held out by target season 2022–26, each fitted on earlier target seasons only; paired row by row
  against today's model on identical rows; error in expected points above replacement; `protocol.verdict`
  (latest 2026). **Targeted rows:** last-6 and last-4 shares differ by 20%+ of the larger.
- **Diagnostics (never adoptable):** `cut14` and `cut10` (every input of season s read through Week 14 / 10
  only, against today's model on the same cut), `l5_for_l4`, `l8_for_l4` (window neighbours). Also reported:
  the pooled SE clustered by player (a player has a rookie and a second-year row).

**Not a clean out-of-sample test.** This exact form was run as a diagnostic in
`reports/research_keeper_recent_role.md` on the same rows and seasons (z 1.25, Brier z 1.89, 5 of 5), and that
result is why it was chosen. The primary's numbers below reproduce it and add no new evidence. The new
evidence is the two cuts, the neighbours, the player-clustered SE and the targeted rows.

## Results

613 held-out rows (744 built; 417 players). Gain = today's error − the variant's; + = last 6 better.

### Primary `l6_for_l4`

| Target season | Rows | Gain | z | Brier gain (rounds 7–10) | z | WR z | TE z |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 129 | +0.131 | 2.21 | +0.0015 | 1.75 | 2.21 | 0.53 |
| 2023 | 118 | −0.035 | −0.78 | −0.0003 | −0.71 | −0.83 | 1.45 |
| 2024 | 124 | +0.036 | 1.15 | +0.0014 | 1.77 | 1.26 | −0.67 |
| 2025 | 126 | −0.031 | −0.78 | +0.0001 | 0.23 | −1.08 | 1.05 |
| 2026 | 116 | +0.019 | 0.56 | +0.0002 | 0.23 | **−1.71** | 1.52 |
| **Pooled** (`protocol.verdict`) | 613 | **+0.024 (+0.78%)** | **1.25** | +0.0006 (+1.6%) | 1.89 | 0.79 | 1.73 |
| Pooled, SE clustered by player (417) | 613 | +0.025 | 1.41 | | 1.95 | | |
| Targeted rows (shares differ 20%+) | 105 | +0.048 (+2.8%) | 1.16 | | 0.66 | | |

Raw-points MAE +0.11 (z 1.67). Won or tied (within 1 SE) in 5 of 5 seasons; outright better in 3.
Calibration of `p_worth` barely moves (25–50% said: 34% said, 59% happened today; 37% and 62% with it on).

**Verdict (`protocol.verdict`, registered primary): adopt on the sound-and-not-harmful path.** Pooled z 1.25,
2026 z 0.56, targeted z 1.16, all ≥ −1; the reason: a share over six games is the same measured role with
less noise from one game. 2-SE and small-win paths fail (z under 2). Not on the watch list (z under 1.5).
Expected realised gain about +0.1% of the error.

### The checks the previous job did not do

| Variant | Rows | Pooled gain | z | Clustered z | 2026 z | Targeted z (n) | Seasons won/tied | Brier z |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `l6_for_l4` (primary) | 613 | +0.024 | 1.25 | 1.41 | 0.56 | 1.16 (105) | 5/5 | 1.89 |
| `cut14` (inputs to Week 14) | 575 | +0.010 | 0.43 | 0.47 | 0.78 | −0.73 (96) | 5/5 | 0.64 |
| `cut10` (inputs to Week 10) | 507 | −0.016 | **−1.04** | −0.88 | −0.34 | 0.29 (62) | 3/5 | 0.57 |
| `l5_for_l4` | 613 | 0.000 | 0.00 | 0.09 | −1.30 | 0.90 | 3/5 | 0.01 |
| `l8_for_l4` | 613 | +0.031 | 1.49 | 1.65 | 0.34 | 0.91 | 5/5 | 1.53 |

What they say:
- **The gain is a full-season one.** At a Week 14 cut it is level (z 0.4); at a Week 10 cut it is slightly
  worse (z −1.0; WR 2022 and 2023 both about z −1.8). The keeper choice is made in August on the full season,
  so the full-season row is the one that decides, but the page's keeper number in November would be a little
  worse with it on, not better.
- **Longer is smoother, not "6 is special":** last 8 scores like last 6, last 5 like last 4.
- **TE carries it.** TE +0.032 (z 1.73), better in 4 of 5 seasons; WR +0.022 (z 0.79) with 2026 at z −1.71.
  The registered judgment is WR + TE pooled, and that passes; a TE-only form was not registered.
- Clustering by player does not weaken it (z 1.41 against 1.25).

## Wired, switched off
- `keepers.KEEPER_L6_POS = ()` (off). A position named there reads the `prospect_l6` fit in
  `data/keepers_params.json` through `keepers.prospect_model`; no such fit, or a position not in
  `L6_OK_POS` (WR, TE): today's fit. `opportunity_share` and `prospect_features` now also carry `osh_l6`
  (unread while off). `keepers_fit.fit_prospect(..., l6=)`, `fit_l6`; `keepers_fit.py prospect` writes both.
- `prospect_l6` was written by `research_keeper_last6.py wire` from rows that reproduce today's served
  coefficients to 0.001 (asserted); every other key in the params file is byte-for-byte the same.
  WR last-6 weight 169.4 (last-4 today 168.7), TE 219.0 (198.0); SD 39.16 / 24.48 (39.09 / 24.57).
- Tests: `tests.test_keepers.Last6Switch` (off serves today's exactly; on reads the last-6 fit only at named
  positions; no fit → today's; the share itself; the params hold both fits). Deliberate break: the switch
  set to ("WR", "TE") fails `test_off_by_default_serves_todays_model`. `tests.test_keepers` +
  `tests.test_keeper_stash` pass with numpy hidden (90 tests).

## What it reads with the switch on (2026 through Week 15; `p_worth` at round 7 for comparison)

| Player | Games | Share last 4 → last 6 | Projection today → on | p_worth rd 7 today → on |
|---|---:|---|---|---|
| Tetairoa McMillan (WR) | 14 | 12.1% → 12.4% | 154.2 → 155.2 | 47.4% → 48.5% |
| Matthew Golden (WR) | 14 | 12.4% → 14.7% | 147.5 → 150.8 | 40.8% → 44.0% |
| Carnell Tate (WR) | 12 | 13.6% → 12.7% | 136.7 → 136.0 | 30.4% → 29.9% |
| Luther Burden (WR) | 14 | 12.6% → 13.1% | 133.8 → 134.1 | 27.9% → 28.2% |
| KC Concepcion (WR) | 14 | 12.6% → 13.4% | 114.3 → 116.1 | 13.9% → 15.0% |
| Emeka Egbuka (WR) | 12 | 10.8% → 10.6% | 114.0 → 113.4 | 13.7% → 13.5% |
| **Tyler Warren (TE)** | 12 | 15.4% → 13.9% | **111.5 → 107.9** | **23.4% → 19.0%** |
| Harold Fannin (TE) | 14 | 15.6% → 13.8% | 111.5 → 108.1 | 23.3% → 19.2% |
| **Pat Bryant (WR)** | 10 | 13.5% → 11.6% | **103.1 → 100.8** | **8.5% → 7.7%** |
| **Caleb Douglas (WR)** | 11 | 10.7% → 13.0% | **85.6 → 89.4** | **3.5% → 4.3%** |

De'Zhaun Stribling (WR, SF): no 2026 games in the published stats, so no row here. Of 123 young WR/TE, three
move 5+ points (Boston 87.4 → 93.5, Dike 87.2 → 81.7, Felton 41.6 → 48.0). **Bryant goes down, not up:** his
last 4 games are a bigger share than his last 6, so this is no route to a higher Bryant number. Warren drops
4 points of `p_worth` for the same reason.

## Recommendation
By the letter the registered primary passes the sound path, and the switch is the owner's word. The honest
weight of the evidence: the pass rests on numbers seen before the registration; the gain is small (+0.8%,
about +0.1% expected realised); WR alone is level with 2026 at z −1.7; a midseason build is no better with it.
Either choice is defensible: **(a) leave it off and re-run once the 2026 season is complete** (one more
season of rows, the first unseen one), or (b) switch it on at the off-season refit, when the full-season rows
it was tested on are the ones served. Not recommended: on now, midseason (`cut10`, `cut14`).

Limits: five target seasons; `cut` rows keep the season-end team scoring and dynasty rank; the targeted
subset was defined in this job, after the diagnostic was known.
