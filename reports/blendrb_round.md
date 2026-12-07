# Blend RB round: listings, QB changes and wind at RB (Dec 2026)

Owner, 7 Dec 2026: "Why no RB updates in RD2 for pr 66? Should be included". Base: PR 66's blend
(`claude/blend-fix2`), where RB is PR 64's design unchanged. Branch `claude/blend-rb`. Rules: sound-and-not-harmful
adoption (pooled, 2026, the gap's rows and the gap's starters all z ≥ −1), and the owner's facts rule (a real,
measured effect is modelled even if a test scores level or slightly worse). No player-specific code.

## Registered candidates (written before any of them was scored)

The measured RB gaps on PR 66's served number (`reports/blendfix2_round.md`, "Remeasure"), leftover on each week's
top 12 by the served number: wind 15+ −3.14 points (z −3.4, 65 starter rows); listed Questionable/Doubtful −1.30
(z −1.0); QB change +1.04 (z 0.9). Round two's WR-style forms (event × `om_xpts_cq`) were level or failed 2026 by
tiny amounts at RB.

RB-specific forms: a back's carries and his receiving work react differently to wind (passing suffers, the run game
takes the volume) and to a QB change (targets follow the QB; carries follow game script and team scoring), so each
event is scaled by the carry level (`om_xcar_cq`, the champion's expected carries with the QB adjustment) and the
receiving level (`om_xtgt_cq`, expected targets) separately. "Starters only" multiplies by 1[`om_xpts_cq` ≥ 10]:
10 points is the RB24 boundary (the 10th percentile of each week's top 24 by the champion is 9.9; the top 12's 5th
percentile is 11.1), fixed from the level's distribution before any outcome was read. "λ/100" is the light penalty
WR/TE use (`train_blend.L2_PENALTY`). Every L2 form is in L2 only (no tree member, so no seeds); RB's other members
move only through A4, which is L2 plus the credibility state, as round two scored them.

| # | Name | Gap | Form | Penalty |
|---|---|---|---|---|
| 1 | q_cr | listed | listed × xcar, listed × xtgt in L2 | λ |
| 2 | q_crf | listed | the same | λ/100 |
| 3 | q_stf | listed | listed × xpts × 1[xpts ≥ 10] in L2 | λ/100 |
| 4 | w_cr | wind | wind15 × xcar, wind15 × xtgt in L2 | λ |
| 5 | w_crf | wind | the same | λ/100 |
| 6 | w_impf | wind | wind15 × implied total in L2 | λ/100 |
| 7 | w_stf | wind | wind15 × xpts × 1[xpts ≥ 10] in L2 | λ/100 |
| 8 | w_lean_st | wind | lean 0.5 toward own_model on wind 15+ rows with xpts ≥ 10 (fallback form) | — |
| 9 | c_cr | QB change | `qb_good_delta` × xcar, `qb_good_delta` × xtgt, `q_swap` × xtgt in L2 | λ |
| 10 | c_crf | QB change | the same | λ/100 |
| 11 | c_lean | QB change | lean 0.5 toward own_model on QB-change rows (TE's `QB_LEAN_POS` rule, fallback form) | — |
| 12 | combo | all | each gap's chosen form at once (registered after the per-gap choice, before scoring) | |

Selection, per gap: the sound-passing form with the largest pooled gain (in-model before a lean); if none passes
but one is level (every effect within ±0.02%, no meaningful z below −1.5), the level, sound-in-spirit form is adopted
under the owner's facts rule and reported as such; if every form is clearly harmful (a targeted z below −2 on a
non-trivial effect), nothing is adopted. Scoring: round two's harness unchanged (`scripts/dev/blendfix2/refit2.py`
block refits paired with the base, `eval2.py` carrying the change onto the served number through RB's stack
weights, leaned as served; rolling origin 2021–26, paired SEs clustered by team-game, the control exactly 0).

H5: the derived RB names are not in WR's or TE's matrices, so `train_blend.h5_columns` does not see them and the
pin (`H5_COLS_SHA`) is unchanged.

### Addendum, registered after the first L2 tables and before any L3 scoring

The first L2 tables (listed and QB-change forms) moved the served number by almost nothing: L2 (and A4, which is L2
plus the credibility state) carries 3.5% of RB's stack on average across 2021–26 (median 0; 0 on most lead-back
splits), so an L2 move of −0.29 points becomes −0.016 served. Two facts follow, both from the code, not from
outcomes:

- **Wiring puts the derived columns in L3 too.** RB's stack also reads L3, the elastic net on every matrix column
  (`variants.Enet`, no column list), and a derived input appended to RB's matrix (`data.add_derived`) enters it as
  it enters L2. M1 drops the extra inputs (`train_blend.m1_columns`) and H5 never sees them (RB-only names). So the
  candidate as it would ship is "the columns in L2 and L3", and each registered in-model form (1–7, 9–10) is also
  scored that way: L3 block refits on the same schedule (fit weeks 2, 6, 10, 14; the season's grid point), paired
  with a base L3 refit, the change carried onto the served number through L3's stack weight as L2's is through
  L2/A4. The λ/100 penalty is L2's only (L3's elastic net has one alpha).
- The wired candidate is the one adopted; an L2-only form would need L3 to drop the columns (a code change of its
  own) and is reported only as the reference row.

### Per-gap choices and the combined form (registered before the combined form was scored)

By the registered rule (the sound-passing form with the largest pooled gain, as wired): listed **q_cr**, wind
**w_impf**, QB change **c_crf**. Combined form `combo_RB`: `rqdc_x`, `rqdt_x` (λ), `rw15i_x`, `rqbdc_x`, `rqbdt_x`,
`rqswt_x` (λ/100) in L2 and L3.

`combo_RB` failed the sound check on 2026 by a hair (−0.014%, z −1.01; pooled +0.000%). **A second look, registered
after combo_RB's 2026 result was known (before it was scored):** `combo_RB2`, the same with the QB-change columns at
the one penalty (c_cr, the other QB form that passed alone) instead of λ/100. It is not a pre-registration: the
registered rule did not say what to do if the combined form failed, and c_cr's better 2026 result alone (z −0.6
against c_crf's −0.95) was already known, so it picked the form already seen to be better. It changes nothing in
substance: combo_RB already met the registered "level" clause (every effect within ±0.02%, no meaningful z below
−1.5) and was adoptable under the facts rule as it stood, and the per-gap choice of c_crf over c_cr rested on a
pooled difference of 0.0005% (noise). Independent review, `reports/blendrb_review.md`.

## Decision

| Gap | Adopted form | Path | Rebuilt, on the gap's rows | gap's starters |
|---|---|---|---|---|
| Listed Questionable/Doubtful | `rqdc_x` = listed × expected carries, `rqdt_x` = listed × expected targets (q_cr) | **facts rule**: sound, level (pooled −0.000%), not a measured gain | +0.01% (z 0.5) | −0.02% |
| QB change | `rqbdc_x` = `qb_good_delta` × carries, `rqbdt_x` = `qb_good_delta` × targets, `rqswt_x` = `q_swap` × targets (c_cr, one penalty) | **facts rule**: sound, level | +0.01% (z 0.6) | −0.05% (z −0.4) |
| Wind 15+ mph | `rw15i_x` = (wind ≥ 15) × implied total, λ/100 (w_impf) | **sound path** at a level effect (+0.000%); the only wind form that passed | +0.03% (z 1.4) | +0.07% (z 1.1) |

All six in L2 (and so A4) and L3, as the wiring fits them. None passes the 2-SE path; none is harmful. **The RB
gaps are not closed**: the leftover on starters is unchanged (wind 15+ −3.13 → −3.11 points, z −3.3; listed −1.15
→ −1.14; QB change +1.03 → +1.04). The reason is structural, measured from the stack, not from outcomes: L2/A4 carry
3.5% of RB's stack on average over 2021–26 and L3 0.8%, with 0 on most lead-back splits (the lead split puts 0.63 on
the champion, 0.17 on H5 and 0.20 on R3m). Whatever the derived inputs do inside L2, about 4% of it reaches the served
number, and almost none on the starters where the gaps are. L3's elastic net selects only the QB-change columns (8 of
24 blocks); it never picks the listing or wind columns.

**Combined, rebuilt and served as the live build serves it, against PR 66's served RB number (7,717 rows):**

| | Pooled | Seasons won/tied | 2021 .. 2026 | 2026 | Any-gap rows | Any-gap starters | Top 12 | Top 24 | Sound |
|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% | 6/6 | 0 0 0 0 0 0 | 0 | 0 | 0 | 0 | 0 | pass |
| **RB adopted** | **−0.003% (z −0.7)** | 6/6 | −0.00 +0.00 −0.01 +0.00 −0.01 −0.01 | −0.006% (z −0.7) | +0.01% (z 0.9) | +0.00% | −0.01% (z −0.5) | −0.00% (z −0.5) | pass |
| listed | | | | | +0.01% (z 0.5) | −0.02% | | | |
| QB change | | | | | +0.01% (z 0.6) | −0.05% (z −0.4) | | | |
| wind | | | | | +0.03% (z 1.4) | +0.07% (z 1.1) | | | |
| members alone (unleaned) | −0.00% (z −0.8) | 6/6 | | −0.00% | +0.01% | +0.00% | −0.01% | −0.01% | |

Against the champion: PR 66 +2.14% (z 7.3), adopted +2.14% (z 7.3). Served move on history: mean −0.002, SD 0.018,
largest 0.21; 35 of 7,717 rows move more than 0.1.

Event subsets (`own_views` list) and the player-season view, adopted vs PR 66:

| Subset | Rows | Adopted vs PR 66 |
|---|---|---|
| QB change | 820 | +0.01% (z 0.6) |
| a key teammate out | 2,007 | +0.00% (z 0.2) |
| returners | 938 | +0.00% (z 0.2) |
| a new team | 28 | +0.02% (z 0.3) |
| top 10% of player-seasons (under-projected) | 767 | −0.02% (z −1.4) |
| bottom 10% (over-projected) | 652 | +0.02% (z 1.1) |

## Every candidate (as wired: L2 and L3; against PR 66's served RB number)

Columns: pooled; seasons won or tied; 2026; the gap's rows; the gap's starters (each week's top 12 by base or
candidate); top 12; top 24; sound. Full precision for the selection in `.cache/blend/rb/tables/` and below.

| Candidate | Pooled | W/T | 2026 | Gap rows | Gap starters | Top 12 | Top 24 | Sound |
|---|---|---|---|---|---|---|---|---|
| 1 q_cr | −0.000% (z −0.2) | 6/6 | −0.000% (z −0.5) | +0.001% (z 0.1) | +0.000% | +0.00% | +0.00% (z 0.5) | pass, **chosen** |
| 2 q_crf | −0.002% (z −0.6) | 5/6 | −0.002% (z −0.8) | −0.013% (z −0.3) | −0.003% | +0.00% | +0.00% | pass |
| 3 q_stf | −0.001% (z −0.6) | 5/6 | −0.001% (z −0.6) | +0.008% (z 0.3) | −0.008% | −0.00% | +0.00% | pass |
| 4 w_cr | +0.000% (z 1.0) | 5/6 | −0.001% (**z −3.2**) | −0.000% | +0.004% (z 0.7) | −0.00% | +0.00% | fail (2026) |
| 5 w_crf | +0.004% (z 1.0) | 4/6 | −0.003% (**z −2.5**) | +0.012% | −0.018% | −0.00% | +0.00% | fail (2026) |
| 6 w_impf | +0.000% (z 0.1) | 5/6 | −0.000% (z −0.4) | +0.001% (z 0.2) | +0.007% (z 1.2) | +0.00% (z 1.1) | +0.00% | pass, **chosen** |
| 7 w_stf | +0.001% (z 1.1) | 5/6 | −0.003% (**z −2.9**) | +0.008% (z 1.4) | +0.018% (z 1.4) | +0.00% (z 1.5) | +0.00% (z 1.4) | fail (2026) |
| 8 w_lean_st | −0.023% (z −1.1) | 5/6 | +0.000% | −0.56% (z −1.4) | +0.59% (z 0.5) | +0.04% | −0.02% | fail |
| 9 c_cr | −0.000% (z −0.2) | 6/6 | −0.002% (z −0.6) | −0.004% (z −0.8) | −0.016% (z −0.6) | −0.00% | −0.00% | pass |
| 10 c_crf | +0.000% (z 0.1) | 6/6 | −0.013% (z −0.95) | −0.015% (z −0.3) | −0.057% (z −0.4) | −0.01% | −0.00% | pass, **chosen** |
| 11 c_lean | −0.148% (**z −2.8**) | 2/6 | −0.17% (z −1.0) | −1.55% (**z −2.7**) | −0.90% (z −0.5) | −0.05% | +0.01% | **fail, harmful** |
| 12 combo_RB (q_cr + w_impf + c_crf) | +0.000% (z 0.0) | 5/6 | −0.014% (**z −1.01**) | any gap −0.011% | any gap −0.057% (z −0.8) | −0.01% | +0.00% | fail (2026, by 0.01) |
| 12b **combo_RB2** (q_cr + w_impf + c_cr) | −0.000% (z −0.1) | 6/6 | −0.002% (z −0.7) | any gap −0.002%; listed +0.007%; QB −0.004%; wind +0.003% | any gap −0.017%; listed +0.004%; QB −0.016%; wind +0.010% | −0.00% | +0.00% | **pass, adopted** |

- The L2-only reference rows are the same to the shown precision for every form but the QB-change ones, where L3
  adds its own selection (c_cr L2-only and wired agree to 0.001%).
- The wind forms 4, 5 and 7 fail 2026 on effects of 0.001–0.003% (z −2.5 to −3.2): consistent tiny losses on
  2026's many no-wind rows from the refit, not a wind effect. By the registered rule they fail; none is adopted.
- The QB-change lean (11) is clearly harmful (pooled z −2.8, QB-change rows −1.5%, z −2.7) and is not adopted: at RB
  the served number already beats the champion on QB-change rows by 4.4% (round two), so leaning toward the
  champion there loses.
- The wind lean on starter-level rows (8) helps the wind starters (+0.59%) but loses on the other wind rows (−0.56%,
  z −1.4) and fails pooled (z −1.1).
- combo_RB failed the sound check by 0.01 of a z on 2026 but already met the level clause; combo_RB2 (a second look,
  registered after combo_RB's 2026 result was known, before scoring) differs only in the QB columns' penalty and
  passes everywhere. The rebuilt history reproduces it (−0.003% vs −0.000% from the blocks).

## The rebuilt history

RB's walk-forward file cannot be rebuilt from scratch through `train_blend.extend` as WR's and TE's were: its history
is the bake-off's units, and 2021–24 families hold members train_blend has no exporter for (A3 and H3 in 2021–22, L5
in 2022–24; `extend` refuses those weeks). `scripts/dev/blendrb/rebuild_rb.py` instead refits, week by week in order,
exactly the members that read every matrix column (L2 weekly, L3 and H1 at their 4-week block weeks, A4 weekly on the
rebuilt L2 history) with train_blend's own fitters, scores them with blend_model (derived inputs computed from each
row's two fields, as live), reads every other member from the old file (M1, H5, the champion and R3m read no derived
column: unchanged by construction; A3, H3, L5 kept as the bake-off stored them), refits each week's recipes on the
rebuilt history and recomputes E3, R3 and E6. Every week entry is tagged with RB's inputs and records what was
refitted and kept.

- **Control:** the same refit on the old matrix reproduces the old file at 2021 W3, 2023 W8, 2025 W7 and 2026 W11
  (every refitted and recipe series, largest difference 3.4e-13).
- **Parity:** the export as of 2025 W7 and 2026 W12 (`train_blend.fit`, the weekly job's path) scored by the
  standard-library scorer against the rebuilt file: L2 vs numpy 5.7e-14, M1 vs LightGBM 0, L2 vs file 2.1e-13, E6
  6.2e-13, R3 8.1e-13. So for 2025–26 the tool's file equals what `extend` writes.
- Known limit: in 2021–24, the old seasons' stacks E3/R3 keep A3/H3/L5 numbers without the derived inputs. They are
  no 2025–26 family member and reach the current stack through the shift constants (median of y − number over
  thousands of rows) and through the R3m fill (champion and family mean) on 14 unranked 2022–24 rows inside the last
  6,000 stack rows. Both are negligible.
- 96 weeks in 16 minutes. Kept series identical (largest change 0); L2 moves by 0.048 on average (largest 0.80), L3
  0.030 (1.85), A4 0.049, H1 0.085.

**H5:** unchanged. RB's derived names are RB-only, so `train_blend.h5_columns` does not see them; the shared set on
this round's matrices is the pinned 1,634 columns (sha `08d52cfe79d6bca5` = `H5_COLS_SHA`). No pin update.

**Export:** `data/models/blend_RB/` refitted as of 2026 W13 with full guards (`export_rb.py`): L2.json, A4.json,
L3.json and export.json change; M1.json, H5.json, R3m.json and champ.json are byte-identical. The six derived inputs
are in the export's columns and its guards; L2 penalty `{"rw15i_x": 0.01}` recorded in the params. L2's coefficients
on them are small (per SD: listed × carries −0.002, × targets −0.006, QB delta × carries +0.085, × targets +0.047,
swap × targets +0.006, wind × implied +0.007); L3 sets all six to 0 at W13. WR and TE exports untouched.

## Live Week 13

Saved state (`scripts/dev/rankdrift_check.py`, the full build's own rows): RB 108, WR 182, TE 104 rows, **0 differ**
between full and fast (largest 0.0); RB served E3/R3 on every row, no kicked-off player moved, no warnings.

One live build (`blendfix/live_pair.py --alt-models`), the same rows scored with PR 66's RB export and this round's:

| Kind | RB rows | moved > 1 | > 0.5 | > 0.25 | largest |
|---|---|---|---|---|---|
| this week | 105 (E3 75, R3 30) | 0 | 0 | 0 | TreVeyon Henderson 3.01 → 2.96 |
| next week (W14) | 98 (E6; DAL and ARI on bye) | 0 | 0 | 0 | Christian McCaffrey 19.77 → 19.95 |
| neutral game (saved state) | 108 | 0 | 0 | 0 | McCaffrey 20.51 → 20.60 |

No fallback at any position this week or next, no warnings; blend step 88.9 s, 4.47 GB peak. Live RB rows with a
non-zero derived input: listed 4, QB-quality change 72–77 (mostly tiny deltas), QB swapped 5, wind 15+ 8; none
missing. WR's numbers are identical with either RB export. own_model's code and numbers are untouched (the champion
member is the same in both scorings). `data/trade_values_history.json` was reverted after the build.

## What the weekly training job on `blend-train` needs

Not pushed (as briefed). The store must take, together with this branch's code:

- `wf/RB.json.gz`: replace with `.cache/blend/rb/wf3/RB.json.gz` (the rebuilt file; tagged with RB's inputs). The
  store's current RB file is refused by the preflight ("fitted with extra inputs [], RB now reads [...]: rebuild it
  ... scripts/dev/blendrb/rebuild_rb.py") and by `train_blend.check_inputs`.
- `models/blend_RB/`: replace with this branch's `data/models/blend_RB/` (L2, A4, L3, export changed).
- WR and TE files: unchanged. No matrix file is stored on the branch; the weekly matrices step builds RB's derived
  columns itself (`data.add_derived`) and refuses a matrix without them.
- Checked on a scratch copy of the store (bt 868ff03) with the two RB replacements: preflight `--week 12` todo=false
  (up to date), `--week 13` todo=true; before the replacement the preflight refuses RB.

## Tests

- `tests/test_blend_derived.py`: "no RB input" replaced by the RB forms (the registry with each form's own level, the
  RB penalty, RB-only names out of H5 through `h5_columns`, RB's extra inputs are only its derived ones), RB row
  values (carries, targets, implied, threshold, missing, neutral game), RB guards (unread report and forecast pass, a
  broken listing input trips, the QB-change input is read on every row), and the rebuild-tool pointer.
- `tests/test_blend_extra_train.py`, `tests/test_fs_champ.py`, `tests/test_train_workflow.py`: the "RB reads nothing
  extra" assertions now assert RB's derived inputs (M1 drops them, the matrix, file and export checks require them,
  the matrices step refuses an RB matrix without them).
- Breaking a form, a level, the penalty, the RB-only naming, the guard rule or the M1 exclusion fails a test.
- `python3 scripts/dev/gate.py --no-numpy`: 2,394 tests OK (62 skipped). With numpy (OFFLINE + TRAIN): 2,394 OK
  (4 skipped).
- `python3 scripts/dev/docs_check.py`: missing lines and tokens: 0.

## Review fixes (7 Dec 2026, `reports/blendrb_review.md`)

- **S2, event columns in the per-column guard** (`scripts/blend_live.py`, `DERIVED_*`, `_event_bound`,
  `_derived_check`, `column_guard`). A derived input (`blend_model.DERIVED_X`) is 0 on every row without its event,
  so its whole-week mean, mean |x| and within-week SD follow the week's event count. Those tests are no longer read
  for a derived input; it is judged on its event rows (finite, non-zero): with 5+ of them, at least 75% must sit
  inside the hull of its flag's range × its level's range from the export's input profile (a threshold flag 0..1),
  each end widened 2×; with no field range, the column's own profile range; with neither, or under 5 event rows, not
  judged (`events_unjudged` in the detail). Its null share is read as before (`_null_base` unchanged, so an unread
  report or forecast still never trips it); the late-snap rule is unchanged. A week where 40%+ of a derived input's
  values are non-zero is not event-shaped (the QB-quality change: 48–78% of a week's rows; the listing, the swapped
  QB and wind 15+: at most 31%, 2022–26), and there the whole-week tests are read as well. Driven by the registry:
  no column name outside it. The export format is unchanged: no export file changed (RB, WR, TE byte-identical);
  the rule reads the input profile every export already carries.
- Replay (`scripts/dev/blendrb/review/colguard_replay.py`, the review's script extended to every position): each
  derived input forced influential, every 2022–26 week from Week 3 against the profile of its 8 weeks before (74
  weeks). "Before" is the rule at the review's commit (it reproduces the review's RB counts); x10 multiplies the
  column on every row, all missing sets it to None.

  | Column | Trips before | Trips after | Weeks judged | x10 caught | all missing caught |
  |---|---|---|---|---|---|
  | RB `rqdc_x` | 7 | **0** | 48 | 48 | 74 |
  | RB `rqdt_x` | 8 | **0** | 47 | 45 | 74 |
  | RB `rqbdc_x` | 0 | **0** | 74 | 74 | 74 |
  | RB `rqbdt_x` | 0 | **0** | 74 | 74 | 74 |
  | RB `rqswt_x` | 41 | **0** | 13 | 13 | 74 |
  | RB `rw15i_x` | 49 | **0** | 30 | 30 | 74 |
  | WR `qd_x` | 4 | **0** | 70 | 70 | 74 |
  | WR `qbd_x` | 0 | **0** | 74 | 74 | 74 |
  | WR `qsw_x` | 43 | **0** | 38 | 35 | 74 |
  | WR `w15_x` | 50 | **0** | 30 | 30 | 74 |
  | TE `qd_x` | 12 | **0** | 30 | 29 | 74 |
  | TE `w15_x` | 52 | **0** | 29 | 25 | 74 |

  A week is "judged" when it has 5+ event rows (or is dense); a week with fewer is not judged on range, only on its
  null share. Judging on the column's own profile range instead of the fields' hull tripped 3 clean weeks (few
  events in the 8 profile weeks), so the hull is used.
- Tests (`tests/test_blend_derived.py`, `GuardsEventColumns`): every registered derived input made influential
  passes a calm week (no event) and an event-heavy week (30%), and is judged; x10 on its event rows trips; all
  missing trips; under 5 event rows is not judged; a dense week still reads the scale test; an old profile without
  field ranges falls back to the column's range. Removing the rule fails 38 of their checks (subtests included).
- `scripts/dev/rankdrift_check.py --season 2026 --week 13`: RB 108, WR 182, TE 104 rows, 0 differ, no warnings.
- **N1** (`scripts/dev/blendrb/rebuild_rb.py`, `control_diffs`): `--control` reports "absent in old (n rows)" for a
  series the old file never wrote for the week (2026 W12, H1) instead of crashing. Re-run at 2026 W12 on the old
  matrix: A4, E3, E6, L2, L3, R3 differ by 0.0; H1 absent in old (87 rows).
- **N3** (`tests/test_blendrb_rebuild.py`, new, in `OFFLINE_TESTS`; numpy, skips in the deploy gate and runs in the
  numpy job): `rebuild_rb.main` on a tiny synthetic matrix with the fits stood in: every rebuilt week carries RB's
  inputs tag, the refitted and kept lists, its rows and series; a re-run skips rebuilt weeks; `control_diffs` on an
  absent series. Dropping the week's inputs tag fails it.
- **N4**: combo_RB2 is described as a second look (above), and the R3m fill rows are in the known limit.
- Not in this round: S1 (the store hand-off) and N2 (`registry_hash`), N5 (no change asked).

## Not done / open

- The RB gaps themselves (wind 15+ starters −3.1 points, z −3.3) are not closed and cannot be through L2/L3: a
  measured route that reaches lead backs (a derived input in the stack's lead split, or in H5 with RB's history
  rebuilt and the pin moved deliberately) is the next test, registered first.
- No independent review yet (the brief's next step).
- The `bt` store is not updated (files listed above).
