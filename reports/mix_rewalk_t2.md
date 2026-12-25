# Mix re-walk T2: the teammate-in-doubt mix on the served number (worker note, 25 Dec 2026)

Research only. Nothing live changed, no switch touched. Registry: `reports/registry/mix_rewalk.jsonl` (primaries
registered in 559da1ba; one diagnostic added in 1950e2b9, both before any score). Tool:
`scripts/dev/mixrewalk/mix.py` (`register`, `walk`, `score`, `check`). Numbers: `reports/mix_rewalk.json`.

**Reading:** the live mix passes today's rule (sound path, 24 Dec season rule) on the served number at RB, WR, TE
and all three together. It moves the miss size by nothing measurable and pick-right slightly up. The pass for all
three together is narrow: 2022 is at z −1.97 against a block below −2. On the Base model's own number 2022 is still
below −2 (z −2.21) for all three together, so the 7 Dec form would be blocked there today.

A = the served this-week Blend number without the mix; B = max(0, A + delta), mix on. + = the mix is better.
2021-26, identical graded rows, paired, SE clustered by team-game, seasons pooled equally. Control (A against A)
exactly 0 in every comparison. Nothing was tuned.

## 1. Miss size and pick-right, primaries (`served_mix_p_play`)

| | RB+WR+TE | RB | WR | TE |
|---|---|---|---|---|
| Rows (moved by the mix) | 23,238 (3,086) | 6,888 (862) | 11,244 (1,502) | 5,106 (722) |
| MAE without → with (seasons equal) | 4.4651 → 4.4651 | 4.6838 → 4.6831 | 4.6780 → 4.6785 | 3.7078 → 3.7077 |
| Gain, pts (% of MAE) | −0.00004 (−0.001%) | +0.00074 (+0.016%) | −0.00049 (−0.010%) | +0.00007 (+0.002%) |
| Pooled z | −0.05 | +0.30 | −0.44 | +0.05 |
| Pick-right, close pairs, A → B | 53.25 → 53.30% | 53.68 → 53.79% | 52.87 → 52.90% | 54.10 → 54.13% |
| Close pairs (re-ordered: right with mix / without) | 141,271 (4,018: 2,041.5 / 1,976.5) | 29,350 (1,219: 625 / 594) | 87,332 (2,395: 1,211.5 / 1,183.5) | 24,589 (404: 205 / 199) |
| Pick-right, close pairs with a moved row, A → B | 53.35 → 53.53% (35,791) | 53.70 → 54.13% (7,115) | 53.05 → 53.18% (22,205) | 53.99 → 54.09% (6,471) |

Close pairs: two rows of one position and week whose A numbers are within 1.0. Score ties count half.

## 2. By season (z; 2026 is one season of six, Weeks 2-12)

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled | moved rows z | won or tied |
|---|---|---|---|---|---|---|---|---|---|
| RB+WR+TE | −0.16 | **−1.97** | −0.05 | +1.16 | −0.23 | +1.29 | −0.05 | +0.11 | 5 of 6 |
| RB | −0.15 | −1.47 | +0.11 | +0.49 | +0.31 | +1.57 | +0.30 | +0.55 | 5 of 6 |
| WR | −0.66 | −0.61 | −0.08 | +0.29 | −0.86 | +0.74 | −0.44 | −0.24 | 6 of 6 |
| TE | +0.99 | −1.85 | −1.04 | +1.31 | +0.00 | −0.68 | +0.05 | −0.24 | 4 of 6 |

("Won or tied" is `protocol.verdict`'s count, which treats a season inside its noise as a tie.)

Moved rows by season, z (rows): 
- RB+WR+TE: −0.16 (701), −2.03 (508), −0.05 (643), +1.16 (562), −0.23 (433), +1.28 (239).
- RB: −0.15 (184), −1.50 (148), +0.11 (189), +0.49 (157), +0.30 (120), +1.58 (64).
- WR: −0.66 (359), −0.61 (238), −0.08 (307), +0.29 (273), −0.87 (211), +0.73 (114).
- TE: +0.99 (158), −1.91 (122), −1.04 (147), +1.30 (132), +0.00 (102), −0.69 (61).

The verdict's season check reads all rows (table above), not the moved rows; on the moved rows alone 2022 for
RB+WR+TE is −2.03.

## 3. Verdicts (`protocol.verdict`, sound = `research_teammate_doubt.SOUND_MIX`, season rule of 24 Dec)

| Idea | Verdict | Path | Why not 2-SE / small win | Season block |
|---|---|---|---|---|
| `mix_rewalk_ALL` (project primary) | passes | sound | pooled z −0.05 | none (2022 z −1.972) |
| `mix_rewalk_RB` | passes | sound | pooled z +0.30 | none |
| `mix_rewalk_WR` | passes | sound | pooled z −0.44 | none |
| `mix_rewalk_TE` | passes | sound | pooled z +0.05 | none |

Each verdict recomputed from its saved per-season numbers equals the recorded one (`mix.py check`, all 28 lines;
registered before the result on every line).

## 4. Against the 7 Dec table (z by season, mix on the number named)

| | rows | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | pooled |
|---|---|---|---|---|---|---|---|---|
| RB, 7 Dec, Base number | 6,910 | −1.16 | **−2.08** | +0.50 | +0.62 | +0.13 | +2.05 | −0.07 |
| RB, today, Base number, 7 Dec form | 6,910 | −0.31 | −1.87 | +0.20 | +0.20 | +0.36 | +1.51 | −0.01 |
| RB, today, served number | 6,888 | −0.15 | −1.47 | +0.11 | +0.49 | +0.31 | +1.57 | +0.30 |
| RB+WR+TE, 7 Dec, Base number | 23,278 | −1.22 | **−2.32** | +0.01 | +1.68 | −0.28 | +1.23 | −0.36 |
| RB+WR+TE, today, Base number, 7 Dec form | 23,260 | −0.43 | **−2.21** | +0.19 | +0.73 | +0.02 | +1.22 | −0.28 |
| RB+WR+TE, today, served number | 23,238 | −0.16 | −1.97 | −0.05 | +1.16 | −0.23 | +1.29 | −0.05 |

- RB: 2022 is no longer below −2 on either number.
- RB+WR+TE: 2022 is still below −2 on the Base number (the rule would block that form), and just above it on the
  served number.
- Rows then and now: 51,926 rows and 441 doubt flips both times; rows with a flip 3,093 then, 3,091 now. The Base
  model itself has changed since 7 Dec, which is why the Base seasons moved.

**What drove 2022 on the Base number (a description, not a tuning input).** 67 team-weeks were moved, 40 of them
for the worse, 21.2 points of miss size in all. The ten largest:

| Week | Team | Teammate in doubt | Served chance | Played | Miss size change, pts (rows) |
|---|---|---|---|---|---|
| 7 | BAL | Mark Andrews (TE, Q) | 72% | yes | −3.18 (8) |
| 6 | DAL | CeeDee Lamb (WR, Q) | 36% | yes | −3.06 (7) |
| 3 | LV | Josh Jacobs (RB, Q) | 36% | yes | −2.55 (6) |
| 14 | LV | Josh Jacobs (RB, Q) | 72% | yes | −2.50 (5) |
| 5 | DAL | CeeDee Lamb (WR, Q) | 72% | yes | −2.13 (8) |
| 2 | TB | Leonard Fournette (RB, Q), Mike Evans (WR, Q) | 72%, 72% | yes, yes | −1.90 (7) |
| 4 | CAR | Christian McCaffrey (RB, Q) | 72% | yes | −1.74 (7) |
| 2 | NO | Alvin Kamara (RB, Q) | 36% | no | −1.48 (7) |
| 3 | TB | Leonard Fournette (RB, Q) | 72% | yes | −1.44 (6) |
| 13 | LV | Josh Jacobs (RB, Q) | 72% | yes | −1.37 (6) |

Nine of the ten are a Questionable star who played, so the share of "he sits" in the mix cost his teammates.

## 5. Every variant (pooled gain as % of MAE, z; moved-rows z; 2022 z; pick-right A → B)

| Variant | RB+WR+TE | RB | WR | TE |
|---|---|---|---|---|
| `served_mix_p_play` (primary) | −0.001%, z −0.05; moved +0.11; 2022 −1.97; 53.25 → 53.30% | +0.016%, +0.30; +0.55; −1.47; 53.68 → 53.79% | −0.010%, −0.44; −0.24; −0.61; 52.87 → 52.90% | +0.002%, +0.05; −0.24; −1.85; 54.10 → 54.13% |
| `base_mix_p_play` (Base number, same rows) | −0.006%, −0.28; −0.08; **−2.21**; 53.16 → 53.12% | −0.000%, −0.00; +0.25; −1.87; 53.31 → 53.33% | −0.013%, −0.51; −0.29; −0.70; 52.94 → 52.89% | +0.009%, +0.24; −0.00; −1.84; 53.72 → 53.71% |
| `served_plays` (p = 1) | −0.095%, −4.17; −4.32; −1.77; 53.25 → 53.14% | −0.171%, −3.36; −3.44; −1.94; 53.68 → 53.37% | −0.069%, −2.62; −2.76; −0.32; 52.87 → 52.80% | −0.037%, −1.12; −0.89; −1.07; 54.10 → 54.07% |
| `served_sits` (p = 0) | −0.181%, −2.82; −2.57; −2.60; 53.25 → 53.02% | −0.262%, −1.77; −1.47; −1.97; 53.68 → 53.51% | −0.138%, −1.87; −1.59; −1.17; 52.87 → 52.61% | −0.150%, −1.49; −1.68; −2.40; 54.10 → 53.90% |
| `served_oracle` (outcome known; never adoptable) | +0.083%, +3.03; +2.95; +1.21; 53.25 → 53.42% | +0.182%, +2.61; +2.71; +1.42; 53.68 → 54.02% | +0.060%, +2.06; +1.96; +0.75; 52.87 → 53.04% | −0.022%, −0.49; −0.66; −0.88; 54.10 → 54.08% |
| `served_mix_all_rows_with_base` | −0.001%, −0.05; +0.11; −1.97; 53.26 → 53.31% (23,260 rows) | +0.015%, +0.29; +0.54; −1.47; 53.71 → 53.81% (6,910) | same rows as the primary | same rows as the primary |
| `base_mix_p_play_7dec_form` (added) | −0.006%, −0.28; −0.08; **−2.21**; 53.16 → 53.13% | −0.001%, −0.01; +0.24; −1.87; 53.34 → 53.35% | as `base_mix_p_play` | as `base_mix_p_play` |

- The mix beats both fixed readings (always plays, always sits) at every position.
- Knowing the outcome would gain about 0.08% (0.18% at RB, nothing at TE): the ceiling for a better chance.
- Only the primaries can adopt; diagnostics carry `adopt False` by registration.

## 6. Join and dropped rows

Joined within position by season, week and gsis id. Points scored agree on every joined row (largest difference
0.0). Team-game labels are written differently in the two sources but define the same 1,362 games one to one; the
rows' labels are used.

| | Blend frame rows 2021-26 | Base graded rows with a walk number | Scored (both) | Base rows with no served number | Frame rows outside the Base graded set |
|---|---|---|---|---|---|
| RB | 7,967 | 6,910 | 6,888 (99.7% of Base) | 22 (5 moved) | 377 with a base row, 702 with none |
| WR | 13,479 | 11,244 | 11,244 (100%) | 0 | 1,062 with a base row, 1,173 with none |
| TE | 8,084 | 5,106 | 5,106 (100%) | 0 | 2,246 with a base row, 732 with none |

- By season the share of Base rows scored is 99.0-100% at RB (2023 lowest: 1,203 of 1,215) and 100% at WR and TE.
- The share of the Blend frame scored is 88-90% at RB, 83-87% at WR and 62-68% at TE in 2021-25; in 2026 it is
  72% at RB and WR and 51% at TE. Per position and season: `reports/mix_rewalk.json` → `join`.
- The Blend frame grades more rows than the Base model does (the Base walk predicts only its own graded rows:
  played, level 3+). Those extra rows have no Base walk number, so the registered rule drops them from A and B alike.
  **539 of them have a teammate-in-doubt flip**: live, the mix moves such rows, and this run does not score them.

## 7. Deviations from the registered spec, and differences from the live arithmetic

1. **The Base walk uses `own_model_eval.fit_gated` / `predict_gated`, not `main_check`'s single `fit_np`.** The
   7 Dec loop no longer equals `own_model_eval.walk` on this branch (the assertion failed on the first run):
   `own_model.NEEDS` is not empty here, so the walk fits the rank-gated pair. With that walk's own two calls the
   hand walk equals it on every row. Side finding: `research_teammate_doubt.py check` would report the walks
   unequal if run today.
2. **Graded rows are the Base model's** (section 6); the spec says rows without a Base walk number are dropped.
3. **The floor at 0 is applied to every served diagnostic too**, though the registered wording of `served_plays`,
   `served_sits` and `served_oracle` shows none. It binds on 2 rows of the primary (8, 1 and 4 rows of those three,
   all positions together).
4. **One diagnostic added** (`base_mix_p_play_7dec_form`, registered first): Base number, no floor, every Base row;
   it is the 7 Dec comparison exactly.
5. **Pairs are grouped by position, season and week**, so the three-position reading never pairs an RB with a WR.
6. origin/blend-train's tip is still f70a1bd8, the commit `trig.py` names; A is its frame times the trigger factor,
   floored at 0, the number main serves.
7. Live (`with_without.mix`, `model.teammate_doubt_mix`) differs from the scored B in ways this run does not
   capture: it moves three fields (`healthy`, `mean`, `own`) and rounds each to 2 decimals, then sets value =
   healthy × the player's own chance; its what-ifs come from the live fit, not a rolling-origin one; and the
   teammate's chance is read after `matrix.hurt_this_week`. Scored here: the if-he-plays number, unrounded.
8. Not scored, as registered: the "hurt" idea and next week's mix (`MIX_NEXT`).

## 8. Checks

- 107 of 107 week files present before any `record()`; the hand walk equals `own_model_eval.walk`; control
  exactly 0 in all 28 comparisons.
- 28 result lines (7 variants × 4 ideas); each verdict recomputed agrees; registered before the result on all.
- No file under `.cache/blend` changed (file times equal before and after); no `.cache/research_teammate_doubt`
  exists. Scratch: `/tmp/claude-0/s/411218860976/scratchpad/mixrewalk/` (`mix_walk.npz`, `mix_rows.npz`,
  `mix_results.json`, `trig/`).
- `tests.test_protocol` passes with numpy hidden (42 tests, 4 skipped).
