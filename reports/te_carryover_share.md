# TE carry-over share: does last season belong in a TE's season target share?

Follow-up to `reports/wr_carryover_share.md` (owner, 25 Dec 2026: "I believe recent targets matter").
Registry: `reports/registry/te_carryover_share.jsonl` (one primary, `served_seedmean_g`, registered in 2b11c392
before any TE points score). Driver: `scripts/dev/tecarry/search.py`. Result file: `scripts/dev/tecarry/stage1.json`.
Research only: nothing live changed, no switch touched.

## In short

**Call: not adopted.** The adopt rule was never reached: the stage-1 gate failed (test 4: the Base TE number's miss
size, pooled z -1.2 and vol-moved rows z -1.1, against a bar of -1). The TE share improves (+1.36%, z +4.2), but the
TE points do not follow. No switch, no code, no test was added; `TE_CARRY_ON` does not exist (see "Wiring: none").

**Stage-1 gate: FAIL (test 4). Recorded as "no form passes stage 1". Nothing is wired; no Blend arm is built;
stage 2 does not run.**

G, the form tested on points, is **W = WR's wired form**: (p) c 0.4, fade to game 24, last 17 games.

1. **Miss size (MAE) of the Base TE number: slightly worse.** G against today: **-0.035% (z -1.2)**, which is
   -0.0013 points (SE 0.0011) on a MAE of 3.7109 over 5,106 graded TE rows (2021 to 2026 Week 12, six seasons
   weighted equally). The gate needed z -1 or better. Rows whose vol moved 0.05+ (3,135): -0.041% (z -1.1), also
   under the bar.
2. **Close-pair pick-right of the Base number: level.** -0.05 points of a per cent (SE 0.13; today 55.55% on 14,457
   pairs within 3 points in the control's weekly top 24 TE). All pairs: -0.02 (SE 0.07; today 61.10% on 25,116).
3. **Share error: clearly better.** Forms picked season by season on earlier seasons only: **+1.36% of the share
   error on 2022-26 (z +4.2)**; G fixed in every season: +1.29% on 2021-26 (z +3.4); 4,676 rows. No season negative.
4. **So the TE reads like the WR, one notch lower.** The share is better predicted, and the Base number does not
   take it up. At WR the Base number was level (+0.004%, z +0.4) and passed; at TE it leans the wrong way and
   misses the registered bar by a small margin. Every other form tried on points lands in the same place
   (z -1.1 to -1.7), so this is not about which form was chosen.

**Season by season, all six equal, 2026 one among them** (% of the error, z in brackets; + = better than today):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to Week 12) |
|---|---|---|---|---|---|---|
| G in the Base model, miss size | -0.01% (-0.0) | -0.03% (-0.8) | -0.20% (-2.5) | +0.03% (+0.4) | +0.08% (+1.9) | -0.10% (-1.9) |
| G in the Base model, a week's top 12 TE | -0.05% (-0.3) | -0.04% (-0.5) | -0.17% (-1.2) | +0.09% (+0.8) | +0.08% (+0.9) | -0.08% (-0.7) |
| G in the Base model, a week's top 24 TE | -0.03% (-0.2) | +0.01% (+0.2) | -0.21% (-2.1) | -0.05% (-0.5) | +0.11% (+1.7) | -0.06% (-0.8) |
| G in the Base model, rows whose vol moved 0.05+ | +0.01% (+0.1) | -0.03% (-0.6) | -0.24% (-2.2) | +0.01% (+0.1) | +0.06% (+1.1) | -0.08% (-1.1) |
| G in the Base model, the rows it changes | +0.05% (+0.4) | -0.03% (-0.7) | -0.22% (-2.1) | +0.03% (+0.3) | +0.06% (+1.2) | -0.10% (-1.4) |
| G, close-pair pick-right, points (SE) | -0.07 (0.45) | +0.19 (0.23) | +0.08 (0.38) | -0.41 (0.35) | -0.19 (0.19) | +0.22 (0.14) |
| Season-by-season picks, share error | (no earlier season) | +1.57% (+2.5) | +0.19% (+0.3) | +1.68% (+2.8) | +0.43% (+0.7) | +2.91% (+2.9) |
| G fixed, share error | +0.41% (+0.5) | +1.43% (+1.8) | +0.17% (+0.2) | +2.26% (+2.7) | +0.42% (+0.5) | +3.04% (+2.4) |
| F_TE fixed, share error | +0.94% (+1.5) | +1.48% (+2.4) | +0.48% (+0.7) | +2.28% (+3.6) | +0.49% (+0.8) | +2.91% (+2.9) |

Pooled, 2021-26: top 12 -0.026% (z -0.5; 1,092 rows), top 24 -0.038% (z -1.0; 2,184 rows), rows G changes -0.035% (z -0.9;
3,441 rows). One season is below z -2 on the Base number (2023); 2025 is the best (+1.9), 2026 is -1.9.
The Base number moves 0.048 points a row on average (largest 0.91).

## The gate, as registered

| Test | Needed | Got | Call |
|---|---|---|---|
| 1. F_TE is not the control | a candidate | (p) c 0.25, fade to game 60, last 12 games | PASS |
| 2. Nested picks, share error, 2022-26 | gain > 0, z 2 or more | +1.36%, z +4.2 | PASS |
| 2. G fixed, share error, 2021-26 | gain > 0, z 2 or more | +1.29%, z +3.4 | PASS |
| 3. Seasons below z -2 on share (nested picks; G) | at most one on each | none; none (lowest 2023, +0.3 and +0.2) | PASS |
| 4. Base refit, G fixed: pooled z | -1 or more | **-1.2** (-0.035%) | **FAIL** |
| 4. Base refit: rows whose vol moved 0.05+ (3,135) | z -1 or more | **-1.1** (-0.041%) | **FAIL** |
| 4. Base refit: a week's top 12 TE | z -1 or more | -0.5 (-0.026%) | PASS |
| 4. Base refit: seasons below z -2 | at most one | one (2023, z -2.5) | PASS |
| 5. Close-pair pick-right, Base number | not lower by more than 1 SE | -0.05 points (SE 0.13) | PASS |

Call: **FAIL**. The primary `served_seedmean_g` is recorded as "no form passes stage 1"; the six stage-2
diagnostics are recorded "not run".

## The derived form (share level; derivation_protocol 1)

The form: from a TE's 3rd healthy game, each of last season's healthy games (latest first, at most L) sits inside
his season share at c of a game, fading to zero at game k. The 4-game window and its fill are unchanged.

| Constant | Nested pick (2021-25, proposed for 2026) | Pooled optimum, bootstrap 5-95% | Plateau (within 1 SE), centre | W (WR's form) |
|---|---|---|---|---|
| c, weight of a game last season | 0.25 | 0.25, 0.25 to 0.5 | 0.25 to 0.4, centre 0.25 | 0.4: inside the plateau, upper end |
| k, game the carry fades out at | 60 | 24, 10 to no fade | 12 to no fade, centre 24 | 24: the pooled optimum and the centre |
| L, games of last season used | 12 | 17, 8 to 17 | 8 to 17, centre 12 | 17: the pooled optimum |

- Nested picks over all 197 cells: 2022 (p) 0.4/17/8, 2023 (p) 0.5/14/8, 2024 (p) 0.4/17/8, 2025 (p) 0.25/no
  fade/12, 2026 (p) 0.25/60/12 = **F_TE**.
- Pooled optimum of all cells: (p) 0.25/24/17, +1.43% (z +4.8). The plateau holds 22 cells (20 in (p), 2 in (q)).
- k is flat from 12 upward: a fade at 44, 60 or none at all scores the same (+1.42% to +1.43% at c 0.25). The TE
  extension closed the open edge at k 34: the curve does not rise past it, it stays level. F_TE sits inside the
  grid on every constant (c 0.15 and 0.4 either side, k 44 and no fade either side, L 8 and 17 either side), so no
  further extension was registered.
- (q), last season as pseudo-games: kappa 3 (+1.42%, z +4.5; bootstrap 2 to 3), level with (p).
- (w), the 6-game window to game k: far behind (+0.45%, z +3.1 at its best).
- No fade (k 10000) differs from a true no-fade by at most 0.00002 of share: a bound, as registered.

## The choice of G (derivation_protocol 2: a separate value only where the cells differ)

- W fixed against today: +1.29% (z +3.4). F_TE fixed against today: +1.43% (z +5.0).
- **Interaction test, F_TE minus W on TE share error (2021-26, paired, clustered by team-game): +0.14% (z +1.1)**;
  gain 0.000065 of share, SE 0.000056. By season z: +1.9, +0.2, +1.1, +0.1, +0.3, -0.3.
- Under 2 SE, so **G = W: one form for WR and TE.** The pooled-best (p) cell against W: +0.14% (z +1.5), also under.

## Bands (share error against today; diagnostics, they choose nothing)

| Segment | rows (2026) | G = W | F_TE | best (w) 1/6 | best (p) 0.25/24/17 | best (q) 3 |
|---|---|---|---|---|---|---|
| game 3 | 595 (93) | +2.69% (+1.7) | +2.81% (+2.3) | +1.28% (+1.8) | +2.89% (+2.2) | +3.21% (+2.4) |
| game 4 | 555 (86) | +4.13% (+2.9) | +4.18% (+3.7) | +1.79% (+3.4) | +4.20% (+3.6) | +4.16% (+3.4) |
| game 5 | 536 (79) | +0.61% (+0.5) | +1.04% (+1.1) | -0.05% (-0.1) | +0.99% (+1.0) | +0.66% (+0.6) |
| games 6-8 | 1,388 (194) | +0.51% (+0.9) | +0.72% (+1.6) | +0.04% (+0.2) | +0.73% (+1.6) | +0.73% (+1.5) |
| games 9+ | 1,602 (44) | +0.50% (+0.9) | +0.49% (+1.2) | +0.00% (+0.0) | +0.49% (+1.2) | +0.44% (+0.9) |
| has a game last season | 4,026 (440) | +1.48% (+3.4) | +1.64% (+5.0) | +0.45% (+2.8) | +1.65% (+4.8) | +1.64% (+4.4) |
| no game last season | 650 (56) | 0 (identical) | 0 | +0.38% (+1.3) | 0 | 0 |
| same team as last season | 3,229 (379) | +2.03% (+4.5) | +2.00% (+5.8) | +0.42% (+2.4) | +2.01% (+5.6) | +2.03% (+5.3) |
| changed team | 797 (61) | -1.43% (-1.0) | -0.08% (-0.1) | +0.46% (+1.1) | -0.23% (-0.2) | -0.33% (-0.2) |
| a week's top 12 TE | 885 (89) | +3.07% (+4.0) | +2.97% (+4.9) | +0.18% (+0.6) | +2.94% (+4.7) | +3.04% (+4.6) |
| a week's top 24 TE | 1,766 (178) | +2.18% (+3.8) | +2.22% (+4.9) | +0.34% (+1.6) | +2.15% (+4.6) | +2.19% (+4.5) |

- **Thin cells: none.** Every band has 300 rows or more over the six seasons (smallest: game 5, 536). The 2026
  columns alone are small (44 to 440 rows) and are not read on their own.
- The gain is at games 3 and 4, on TEs who stayed with their team, and on starters.
- A TE who changed team gains nothing from last season's share, and W (c 0.4) leans negative there (-1.43%,
  z -1.0; 797 rows). A lead for a later idea, not a finding: it was not registered as a test.

## Every form on points (Base refit, own_model refitted every week, TE)

| Form | Close pairs, points (SE) | All pairs | Base MAE 2021-26 | top 12 | top 24 | moved 0.05+ (rows) | rows it changes (rows) | seasons below -2 |
|---|---|---|---|---|---|---|---|---|
| G = W, (p) 0.4/24/17 | -0.05 (0.13) | -0.02 (0.07) | -0.035% (-1.2) | -0.026% (-0.5) | -0.038% (-1.0) | -0.041% (-1.1) (3,135) | -0.035% (-0.9) (3,441) | 2023 |
| F_TE, (p) 0.25/60/12 | -0.10 (0.11) | -0.05 (0.06) | -0.025% (-1.1) | -0.027% (-0.7) | -0.022% (-0.7) | -0.031% (-1.0) (3,069) | -0.023% (-0.8) (3,441) | 2023 |
| best (p), 0.25/24/17 | -0.06 (0.11) | -0.02 (0.06) | -0.027% (-1.2) | -0.026% (-0.7) | -0.028% (-0.9) | -0.028% (-0.9) (2,984) | -0.027% (-0.9) (3,441) | 2023 |
| best (q), kappa 3 | -0.12 (0.13) | -0.07 (0.07) | -0.029% (-1.2) | -0.019% (-0.4) | -0.026% (-0.8) | -0.029% (-0.8) (2,990) | -0.024% (-0.7) (3,276) | 2023 |
| best (w), 1.0 R6 to game 6 | -0.28 (0.09) | -0.13 (0.05) | -0.024% (-1.7) | +0.000% (+0.0) | -0.024% (-1.3) | -0.074% (-2.1) (1,570) | -0.068% (-2.2) (1,779) | 2026 |

Season z of the Base MAE, 2021 to 2026: F_TE +0.1, -0.8, -2.5, +0.2, +2.1, -1.8;
best (p) -0.1, -0.7, -2.4, +0.3, +2.0, -1.8; best (q) -0.1, -0.6, -2.4, +0.4, +1.8, -1.9; best (w) -0.3, -0.7,
-1.2, -0.7, +0.6, -2.2. These are diagnostics: only G is read by the gate, and no other form would have passed it.

## Checks

- Control against itself: exactly 0 (share and Base).
- Control recomputed from the dump against the served TE share: largest difference 5.3e-06 (bar 1e-5), 10,917 TE
  rows; 4,676 share rows with 3+ healthy games (the WR run's count), 1,220 more under 3 games (identical).
- Control refit against the Base number as served: largest difference 9.3e-07.
- The vol move against the model itself (`modelcheck`): model.role's carry form pointed at TE in the process only
  (nothing edited), 9 sample weeks, 906 TE rows (590 change): share against the driver's W within 4.2e-06, points
  within 0.0001, no row over 0.01; 2,530 WR and RB rows unchanged (0.0).
- The registry's first 16 lines (the registrations) are unchanged; every registered variant has a result line.

## Named TEs, 2026 Week 12 (the Base rows' latest week; names only illustrate)

Top 12 by the Base number, today against G: expected targets move 0.24 on average (largest 1.02), the Base number
0.06 points (largest 0.15). The full list is in the registry (`named_latest_week`).

## Hindsight, disclosed

TE share had been seen before this job: the WR registry's `share_te_diag` scored the 179 WR cells on TE share
(nested +1.37%, z +4.3; the 2021-25 pick (p) 0.25/34/12 on the open edge k 34). The family, the TE extension, the
rule for G and the gate were all registered after that reading and before any TE Base or served number. W was
derived on WR rows and never chosen on TE.

## Not run

- Stage 2 (the served TE Blend, arms ON and OFF, seeds 1 and 2): not run, by the registered rule. The primary and
  `served_seed1`, `served_seed2`, `served_noise_s1_s2`, `served_changed_rows`, `served_trigger_overlap`,
  `served_wr_rb_untouched` are recorded as such.
- Nothing wired: no switch, no test, no FIELDS_VERSION change.
- Base rows stop at 2026 Week 12 (the rows the Base store holds); Weeks 13 on are not in this reading.
- The changed-team lead (carry only for a TE on the same team) was not tested: it would be a new registered idea,
  and it was seen here first, so it carries hindsight.

## Not adopted: why

1. The registered order is share first, Base points second, served Blend third. The share passed (tests 1-3); the
   Base TE number did not (test 4): pooled -0.035% (z -1.2) and rows whose vol moved 0.05+ -0.041% (z -1.1), both
   under the sound-path bar of z -1. Close pairs were level (-0.05 points, SE 0.13), the top 12 were level (z -0.5).
2. By the registered rule a stage-1 fail records the primary as "no form passes stage 1" and forbids the Blend arm,
   so the primary's adopt rule (seed-mean MAE path, each seed z >= -1, top 12, rows G changes, close pairs, season
   count) was never evaluated. There is no served TE number to report, pooled or by season.
3. It is not a form problem: every other form scored on points (F_TE, the pooled-best (p), (q) and (w)) lands at
   z -1.1 to -1.7 with 2023 below -2, so none would have passed either.
4. Reading: a better share does not reach TE points here. Why is not measured; a guess, untested, is that the gain
   sits at games 3-4 and on same-team TEs, where the Base model's other inputs already carry the information. The
   WR switch (approved by the owner) is unaffected: this result is TE only.

## Every registered variant and its result

| Variant | Result |
|---|---|
| `served_seedmean_g` (PRIMARY) | no form passes stage 1 (gate FAIL, test 4); not adopted; no served arm |
| `share_cells_all` | 197 cells on TE share; pooled optimum (p) 0.25/24/17 +1.43% (z +4.8); plateau 22 cells |
| `extension_te_1` | k 44 / 60 / no fade all level with k 24-34 (+1.42% to +1.43% at c 0.25): the open edge closed |
| `share_nested_all` | nested picks 2022-26 +1.36% (z +4.2); F_TE = (p) 0.25/60/12 |
| `share_form_choice` | F_TE minus W +0.14% (z +1.1), under 2 SE: G = W = (p) 0.4/24/17 |
| `share_bands` | gain at games 3-4, same team (+2.03%, z +4.5), top 12 (+3.07%, z +4.0); changed team W -1.43% (z -1.0) |
| `base_points_g` | Base MAE -0.035% (z -1.2); moved 0.05+ z -1.1; top 12 z -0.5; close pairs -0.05 (SE 0.13); 2023 z -2.5 |
| `base_points_others` | F_TE z -1.1, best (p) z -1.2, best (q) z -1.2, best (w) z -1.7: none would pass |
| `stage1_gate` | FAIL (tests 1, 2, 3, 5 PASS; 4 FAIL) |
| `served_seed1` | not run (stage-1 gate FAIL; no Blend arm built) |
| `served_seed2` | not run (stage-1 gate FAIL; no Blend arm built) |
| `served_noise_s1_s2` | not run (stage-1 gate FAIL; no Blend arm built) |
| `served_changed_rows` | not run (stage-1 gate FAIL; no Blend arm built) |
| `served_trigger_overlap` | not run (stage-1 gate FAIL; no Blend arm built) |
| `served_wr_rb_untouched` | not run (stage-1 gate FAIL; no Blend arm built) |
| `named_latest_week` | on the Base rows' latest week (2026 Week 12), top 12 TE: targets move 0.24 (max 1.02), points 0.06 (max 0.15) |

## Wiring: none

- `scripts/model.py`, `scripts/own_model.py` (FIELDS_VERSION 20), `tests/`, `.github/workflows/board.yml`: unchanged
  on this branch. The WR carry-over lines (`WR_CARRY_ON`, `WR_CARRY_POS`, `WR_CARRY_FORM`) are untouched, so this
  branch merges with `claude/wr-carryover-share` without conflict.
- Nothing to switch on, so there is no switch-on cost. Should a later idea pass, the WR switch-on
  (`reports/wr_carryover_share.md`, "What switching on needs") is the pattern: an OFF switch beside the WR lines, a
  FIELDS_VERSION bump one above main's, TE stores and walk-forward rebuilt and saved to `blend-train` on the owner's
  word.

## For the chief of staff (BACKLOG.md note; this job edits neither BACKLOG.md nor CLAUDE.md)

> TE carry-over share (owner, 25 Dec: "I believe recent targets matter"): tested 26 Dec, **not adopted** — TE share
> +1.36% (z +4.2), but the Base TE number -0.035% (z -1.2), gate test 4 failed; no served arm, nothing wired.
> Lead only (hindsight, unregistered): carry for same-team TEs only; `reports/te_carryover_share.md`.

## PM review (26 Dec 2026)

- **Primary's verdict from `protocol.verdict`: none.** `served_seedmean_g` has no served score, so `protocol.verdict`
  (with `protocol.season_check`) was never called on it; the registered stage-1 gate stopped the job first. The
  registry's result line for the primary (line 25) reads "no form passes stage 1", call FAIL. Not adopted.
- Re-run of the Base points table and the gate from the saved predictions (`search.py ptable`, no record): every
  figure in this report reproduces, including the two that fail (pooled z -1.20, vol-moved rows z -1.07), the
  control at exactly 0 and the control refit within 9.3e-07 of the Base number as served.
- Registry: 32 lines; the 16 registration lines are byte-identical to 2b11c392; each of the 16 variants has one
  result line. `stage1.json` and line 25 hold the same gate numbers.
- Switches: `WR_CARRY_ON` False on this branch (unchanged from its base), no `TE_CARRY_ON`, `FIELDS_VERSION` 20;
  `scripts/model.py`, `scripts/own_model.py`, `tests/`, `.github/` and `data/` have no diff since a63d00f9.
- Tests with numpy hidden: `test_carry_games`, `test_wr_carry`, `test_protocol`: 64 run, OK (4 skipped).
- Margin, said plainly: the fail is narrow (z -1.20 and -1.07 against a bar of -1) and close pairs are level, so
  this reads "no measurable effect on TE points, leaning slightly worse", not "harmful". The bar was registered
  before scoring and is kept.
