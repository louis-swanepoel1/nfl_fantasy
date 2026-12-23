# QB priors, derived by cell (inventory row 12)

23 Dec 2026. Owner: "Every metric and dimension we use needs to show how it was derived... Our thumb sucking value
can't be what we use. It must be derived from data. I think the test groups are too massive and should be done
better." Method: `reports/derivation_protocol.md`; template `reports/redo_r4_base_priors.md` (on
`claude/share-split-rebuild`, not yet on main).

- Code: `scripts/dev/qbpriors/` (`qbrun.py` walks, `cells.py` readings, `qctx.py` the qb_context half).
- Registry: `reports/registry/derive_qb_priors.jsonl` (grids, cells, the proposal rule and the bars registered before
  any score; round 2 registered before its scores).
- Every number: `reports/registry/derive_qb_priors.json`, `derive_qb_priors_qctx.json`; full printed tables:
  `derive_qb_priors_cells.md`, `derive_qb_priors_qctx.md`.

**Switches (updated 23 Dec, after the owner's card "Test the rating as an input"):**
- `qb_context.DERIVED` is **ON** (reader `qb_context.prior`): the split quality, EPA and form priors. No projection
  and no page number changes; the private ledger board's `players[].qb.quality` does. The card asked for the test;
  the switch-on is the chief of staff's instruction that came with it.
- `own_model.DERIVED_QB` stays **OFF** (reader `own_model.qbv`, `QB_K` 6): **fold in at the next `FIELDS_VERSION`
  bump.** Not bumped here (the share-split rebuild, v19, is in progress).
- The rating as a model input (Part 3): **tested, fails, nothing wired.**
- Test: `tests/test_derived_qb.py` (in `OFFLINE_TESTS`).

## Verdict
0. **(Added after the owner's card.) The truer rating does not make projections truer:** as a Base input it fails at
   RB/WR/TE (−0.04%, z −1.3) and at QB (−0.10%, z −1.0). See Part 3.
1. **The seven `own_model` QB priors barely matter.** Across every grid the Base error of RB, WR and TE moves by at
   most 0.02%. One derived value differs from today's and passes: `QB_K` 6 (today 8), gain −0.00%. Not worth a Blend
   rebuild on its own.
2. **The `qb_context` prior is not one number.** A new QB (under 8 starts) plays at 0.70 of the league's passing
   points per dropback, a veteran at 1.05; today's single 0.85 is wrong for both. The split cuts the quality index's
   error 1.65% (z 4.2; 2026 +2.49%). The form window is too short and too trusting (3 games, 100 dropbacks → 6 and
   300: +3.5%, z 5.5). **These indices feed no model input and no page number**, so no projection moves.
3. **QB projections and QB ranks do not move** under either switch: no QB input reads any row-12 constant.

## What the owner decides
- **`own_model.DERIVED_QB` (QB_K 6).** Recommended: leave off until the next `FIELDS_VERSION` bump, then fold it in.
  It changes `om_qvol` and the `om_x*_q` / `_cq` fields the Blend's stores read, so switching on needs the bump and a
  `blend-train` rebuild; the bump is not made here. Expected realised gain: 0.
- **`qb_context.DERIVED`.** Safe to switch on at any time: it changes only `players[].qb.quality` (kept in the private
  ledger board; `display.STRIP_QB` removes it from the page), `quality_delta` (also stripped) and `qb_form`, which
  nothing reads. No Blend input. The gain is a truer index, not a truer projection.
- **`QB_MIN_ATT` 15** passes the registered bars but is held back by a screen added after the read (new-QB rows
  z −1.5). Say if you want it in.

## Part 1: `own_model` QB priors (`own_model.py:334-343`)
What they do: `History.qb_index` gives each QB a team-volume index and a catch-rate index from his own starts, shrunk
toward what QBs of his draft group did early. Receivers on a team whose expected starter differs from the QB behind
its recent games read the ratio (`om_qvol`, `om_qcr`, `om_x*_q`, `om_x*_cq`: rule 1's "team volume and catch rate
follow the expected starter").

- **Harness:** `scripts/dev/stage11/run.py` (`own_model_eval.walk`): a variant is `own_model` with one constant
  changed, every `om_*` field re-made from history, the Base model refitted each week on earlier weeks, rolling origin
  2021–26, scored against today's value on identical rows; paired, clustered by team-game, seasons at equal weight.
- **Rows:** 23,237 graded RB/WR/TE player-weeks (RB 6,887, WR 11,237, TE 5,113). One value for the three positions
  (the constant shapes the QB's index, which all his receivers read); position is a cell.
- **Objective:** Base MAE, with pick-right on all and close pairs (`pairwise.py`, rates only, no z). The Blend serves
  RB, WR and TE and reads the same fields; a served verdict needs rebuilt stores.
- **Cells (graded rows 2021–26):** QB-change weeks 545; new QB (expected starter under 8 starts) 3,835, veteran
  20,785; weeks 1–6 7,578, 7–12 8,967, 13–17 8,075; starters (top 24) 6,552, the rest 18,068. No cell is thin.
- **Rule (registered):** derived = the plateau centre when half the grid or more is within 1 SE of the best (flat),
  else the 2021–25 nested pick; it passes when pooled, 2026 (held out) and QB-change rows are all z ≥ −1
  (`protocol.verdict`, sound path) and it is not a grid edge.
- **Which positions' inputs move:** RB, WR and TE for all seven. QB and K: none. DEF: `def_nq_late` moves only at
  `QB_MIN_ATT` 20+ or `QB_START_SHARE` under 0.55 or over 0.8 (largest +0.02%, z 0.9); not at any derived value.

| Constant | Today | Grid (round 1 + 2) | Nested picks 2022→26 | Optimum 21–25 [95%] | Plateau (within 1 SE) | Derived | Pooled 21–26 | 2026 (held out) | QB-change rows | New-QB rows | Nested path 22–26 | Pick-right today → derived | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `QB_K` | 8 | 1–80, 1e6 (14) | 12, 1, 8, 1, 5 | 5 [1, 16] | 1–16 (10/14), flat | **6** | −0.00% (z −0.0) | −0.00% (z −0.3) | −0.05% (z −0.6) | −0.00% (z −0.0) | −0.00% (z −1.1) | 72.55% (close 58.50%) → 72.55% (58.50%) | passes (sound); **wired** |
| `QB_K_CR` | 120 | 15–2000, 1e6 (11) | 180, 180, 180, 180, 240 | 240 [15, 1e6] | 15–1e6 (11/11), inert | 180 (grid middle) | +0.00% (z +0.3) | −0.00% (z −0.6) | +0.01% (z +0.9) | −0.00% (z −0.2) | −0.00% (z −0.1) | unchanged | inert: not placeable |
| `QB_DECAY` | 0.75 | 0.25–1 (7) | 0.25, 0.875, 1, 1, 1 | 1 [0.25, 1] | 0.5–1 (5/7), flat | **0.75** | 0 | 0 | 0 | 0 | −0.00% (z −0.8) | – | derived = today's |
| `QB_MAX_STARTS` | 50 | 8–1000 (9) | 12, 12, 75, 25, 50 | 50 [12, 100] | 12–1000 (7/9), flat | **50** | 0 | 0 | 0 | 0 | −0.01% (z −1.8) | – | derived = today's |
| `QB_PRIOR_STARTS` | 8 | 2–1000 (10) | 3, 3, 3, 3, 4 | 4 [2, 1000] | 2–1000 (10/10), inert | 6 (grid middle) | +0.00% (z +0.3) | +0.00% (z +1.3) | +0.06% (z +0.9) | +0.00% (z +0.4) | −0.00% (z −0.2) | unchanged | inert: not placeable |
| `QB_MIN_ATT` | 10 | 1–50 (11) | 50, 30, 40, 30, 30 | 30 [1, 50] | 1–50 (10/11), flat | **15** | +0.00% (z +0.4) | +0.01% (z +1.4) | −0.01% (z −0.1) | −0.02% (z −1.5) | −0.04% (z −2.1) | 72.55% (58.50%) → 72.55% (58.50%) | passes the bars; screened, not wired |
| `QB_START_SHARE` | 0.8 | 0.4–1 (11) | 0.55 ×5 | 0.55 [0.4, 0.8] | 0.5–0.6 (3/11), not flat | **0.55** | +0.01% (z +1.5) | −0.00% (z −0.5) | −0.07% (z −1.1) | +0.01% (z +0.3) | +0.00% (z +0.9) | 72.55% (58.50%) → 72.55% (58.49%) | fails: QB-change rows |

Pick-right on QB-change rows only: `QB_K` 76.57% (close 61.14%) → 76.57% (61.22%); `QB_MIN_ATT` → 76.50% (60.87%);
`QB_START_SHARE` → 76.57% (60.95%).

**Wired (`own_model.QB_VALUES`):** `QB_K` 6.0.

**Reading each one:**
- **`QB_K`.** Level from 1 to 16 starts; the centre is 6. On QB-change rows the curve leans the other way (1: −0.15%,
  6: −0.05%, 10: +0.01%; none past z 0.6). At 80 the pooled error is worse (−0.02%, z −2.3).
- **`QB_K_CR`.** Inert end to end, including 1e6, which is "no catch-rate index of his own at all" (−0.00%, z −0.1;
  QB-change rows +0.07%, z 0.9). **The QB catch-rate index adds nothing measurable to the Base model.** Today's value
  stays because the data cannot place it; 180 is only the grid's middle.
- **`QB_PRIOR_STARTS`.** Inert. QB-change rows lean toward "every start of his draft group" (1000: +0.15%, z 2.4,
  one cell of 77 read, so not a finding).
- **`QB_DECAY`, `QB_MAX_STARTS`.** Flat, and the plateau centre is today's value. The best single value of
  `QB_DECAY` is 1.0, its natural bound (an old start counts as a new one), by under 0.01%.
- **`QB_MIN_ATT`.** Flat from 1 to 50 on all rows, but QB-change rows fall steadily above 15 (30: −0.27%; 50: −0.67%,
  z −1.8). 15 passes the registered bars; held back because new-QB rows are z −1.5 and its nested path is z −2.1.
- **`QB_START_SHARE`.** The one curve with a shape: 0.55–0.6 is best on all rows (+0.01%, z 1.5–1.6), but QB-change
  rows are worse there (z −1.1) and their own optimum is 1.0, the opposite end (a flagged cell). Round 1's coarser
  pick, 0.6, passed (QB-change z −0.8); the refined pick does not. Today's value stays.
- **`QB_K` at 1e6** (no volume index of his own) is not a clean run: `om_qvol` becomes near-constant and one
  season's fit blows up (−14.5%, z −1.2). It is a bound, not a candidate.

**Cells.** 77 cells read (7 constants × 11), none thin. 4 flag an own value, about what chance gives (5% of 77 is 4):
`QB_DECAY` × new QB and × weeks 7–12 (0.25 against 1.0; worth +0.01% on the cell), `QB_MIN_ATT` × QB-change rows
(1 against 30; +0.13%, z 0.6 in 2021–25, +0.87%, z 2.2 in 2026), `QB_START_SHARE` × QB-change rows (1.0 against 0.55;
+0.11%, z 0.9). None is given its own value: none is confirmed beyond noise in both periods, and a cell-only value
needs its own walk.

### The switch, walked
| Rows | n | Pooled 21–26 | 2026 | QB-change rows | New-QB rows | Mean change in the number | Rows moved 0.5+ pts |
|---|---|---|---|---|---|---|---|
| RB+WR+TE | 23,237 | −0.00% (z −0.0) | −0.00% (z −0.3) | −0.05% (z −0.6) | −0.00% (z −0.0) | 0.004 pts (QB-change rows 0.012) | 0.0% |
| RB | 6,887 | −0.00% (z −0.4) | −0.00% (z −0.4) | −0.21% (z −0.9) | −0.01% (z −0.5) | 0.007 (0.029) | 0.0% |
| WR | 11,237 | +0.00% (z +0.7) | −0.00% (z −0.0) | +0.03% (z +1.4) | +0.00% (z +1.1) | 0.003 (0.007) | 0.0% |
| TE | 5,113 | +0.00% (z +1.0) | +0.00% (z +0.3) | +0.03% (z +1.7) | +0.00% (z +1.0) | 0.002 (0.003) | 0.0% |
| QB, DEF | 2,953, 2,716 | not moved | | | | | |

- `protocol.verdict`: adopt, sound path, at each position; expected realised gain 0.
- **Wiring is exact:** switch off against today's walk, largest difference 0.0; the switch with `QB_K` alone against
  the family's own walk at 6, largest difference 0.0.
- **Jointly, the three that move** (`QB_K` 6, `QB_START_SHARE` 0.55, `QB_MIN_ATT` 15; a registered diagnostic):
  pooled +0.01% (z 1.8), 2026 −0.00%, QB-change rows −0.02% (z −0.2). RB carries it (+0.03%, z 1.8; RB QB-change
  rows −0.13%, z −0.6; their close pairs 57.78% → 56.04%). No interaction worth a second grid.
- **Blend input change: yes** at RB, WR and TE (`om_qvol` is one of the Blend's QB extras; WR and TE lean on
  `om_xpts_cq` / `om_xpts_q`). `FIELDS_VERSION` is not bumped here.

## Part 2: `qb_context` priors (`qb_context.py:48-60`)
**What reads them.** None is a model input (`model.py:1864`: "display only"). `SHRINK_DB`, `PRIOR` and `EPA_PRIOR`
shape `players[].qb.quality` and `quality_delta`, both stripped from the published board (`display.STRIP_QB`,
`display.py:126, 139`); `FORM_*` shape `qb_form` and `qb_form_pts`, which no module reads. So no player-points error
exists to score, and the objective is what each index estimates.

- **Rows:** 3,164 started games 2021–26 (the QB with the most dropbacks for his team, 10+), each rated only on games
  before it by the module's own readers. Cells: QB-change weeks 464, new QB 464, veteran 2,700, weeks 1–6 1,118,
  7–12 1,033, 13–17 1,013.
- **Objective:** dropback-weighted squared error of the index against what he then did (passing points per dropback
  over the league's; EPA per dropback); absolute error for points a start. Paired, clustered by QB-season. Same
  readings, rule and bars as Part 1.

| Index | Constants | Today | Nested picks 2022→26 | Optimum 21–25 [95%] | Derived | Pooled 21–26 | 2026 (held out) | QB-change rows | New QB | Veteran | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Quality, one prior | `SHRINK_DB`, `PRIOR` | 150, 0.85 | 200→175; 0.85→0.9 | 175 [125, 250]; 0.9 [0.85, 0.95] | 175, 0.90 | +0.14% (z 1.3) | +0.21% (z 0.8) | −1.87% (z −3.6) | −2.43% (z −4.3) | +0.49% (z 6.2) | **fails** its targeted rows |
| Quality, split | `SHRINK_DB`, `PRIOR` new, veteran | 150, 0.85, 0.85 | 250–300; 0.70–0.75; 0.95→1.05 | 250 [175, 450]; 0.70 [0.65, 0.80]; 1.05 [1.00, 1.10] | **250, 0.70, 1.05** | +1.65% (z 4.2) | +2.49% (z 2.4) | +2.96% (z 1.8) | +4.60% (z 3.2) | +1.28% (z 3.2) | adopt, 2-SE; realised +1.14% |
| EPA, one prior | `SHRINK_DB`, `EPA_PRIOR` | 150, −0.08 | 150–250; −0.06→−0.04 | 150 [100, 200]; −0.04 [−0.08, −0.02] | 150, −0.04 | +0.43% (z 1.8) | +0.70% (z 1.0) | −3.05% (z −3.0) | −4.85% (z −4.3) | +1.26% (z 6.2) | **fails** its targeted rows |
| EPA, split | `SHRINK_DB`, `EPA_PRIOR` new, veteran | 150, −0.08, −0.08 | 200–300; −0.10/−0.12; −0.02→0 | 200 [150, 300]; −0.12 [−0.14, −0.08]; 0 [−0.02, 0.02] | **200, −0.12, 0.00** | +1.89% (z 4.8) | +3.44% (z 3.1) | +4.12% (z 3.0) | +2.05% (z 1.6) | +1.88% (z 4.6) | adopt, 2-SE; realised +1.30% |
| Form rate | `FORM_GAMES`, `FORM_SHRINK_DB` | 3, 100 | 2→6; 400/300 | 6 [2, 10]; 300 [200, 600] | **6, 300** | +3.54% (z 5.5) | +2.11% (z 1.0) | +2.85% (z 1.7) | +3.44% (z 1.9) | +3.52% (z 5.1) | adopt, 2-SE; realised +2.44% |
| Form points a start | `FORM_SHRINK_GAMES` | 3 | 4, 5, 5, 5, 5 | 5 [3, 6] | **5** | +0.33% (z 1.7) | +0.49% (z 0.8) | +0.78% (z 1.3) | +0.08% (z 0.1) | +0.36% (z 1.9) | adopt, sound; realised +0.05% |
| `WINDOW` | 6 | | | | not derivable | | | | | | see below |

**Wired (`qb_context.DERIVED_VALUES`):** `SHRINK_DB` 250, `SHRINK_DB_EPA` 200, `PRIOR` new 0.70 / veteran 1.05,
`EPA_PRIOR` new −0.12 / veteran 0.00, `FORM_GAMES` 6, `FORM_SHRINK_DB` 300, `FORM_SHRINK_GAMES` 5.

**Reading them:**
- **The single prior cannot be right.** The pooled optimum (0.90) is good for veterans and worse for the rows the
  prior exists for. The interaction test flags both groups well past 2 SE: new QBs want 0.70 (log2 difference
  −0.36, SE 0.08), veterans 1.05 (+0.22, SE 0.05). The split was registered after that read, before its scores.
- **How far to trust the split.** It is not the registered primary: the primary was the single prior, which fails.
  The split is a second variant, registered after round 1 showed the interaction (the registered cell rule asked for
  it) and after round 1's cell table had shown 2026 by cell, so 2026 is not blind for it. Its out-of-sample support
  is the nested path (each season at the values the seasons before it chose): +1.53% (z 4.2). `protocol.verdict`
  was called without the registry check; under "only the primary can adopt" this is a finding for the owner to
  switch on, not an automatic adoption. The same holds for the EPA split.
- **Why it makes sense.** A QB with a short record is usually a backup or a rookie; a QB who has kept a job for 8+
  starts was selected for being good. What they then did: new QBs in 2026 scored 0.557 of the league rate (index
  today 0.777, derived 0.673); veterans 1.063 (today 0.978, derived 1.054).
- **The cut of 8 starts is the brief's, not derived.** Cuts of 4, 8, 12, 16 and 24 score +1.13%, +1.65%, +1.65%,
  +1.30%, +1.54%: 8 to 12 is best and they are within noise of each other.
- **Curves around the split** (others at today's): new 0.60 +0.32%, 0.70 +0.43%, 0.80 +0.22%, 0.90 −0.30%; veteran
  0.95 +0.70%, 1.05 +0.86%, 1.15 +0.50%, 1.30 −1.05%. `SHRINK_DB` alone: 100 −0.22%, 200 −0.16%, 300 −0.88%.
- **Absolute-error view** agrees in sign but is weaker for quality (+0.27%, z 0.9); EPA +1.21% (z 4.6), form +1.66%
  (z 3.9).
- **Form.** Three games at 100 dropbacks of shrinkage is noise: 25 is −10.5%, 400 is +3.5%, "his baseline only" is
  +1.9% (z 2.0). So recent form carries a little information, at about a third of today's weight.
- **Cell flags inside the split tables** (a new-QB cell "preferring" a veteran prior) are artefacts: that cell holds
  no rows the value applies to.

**`WINDOW` (6 team games) is not derivable from the injury reports.**
- What it decides: `out_starter` looks back this far for the last game an absent QB was not ruled out for (so
  whether he is still priced as the starter), and `team_week` counts his starts for the "new QB" flag.
- What was measured: 99 spells of a starter (not a fill-in) listed Out or Doubtful, 2021–26. No spell runs past 5
  team games: a QB out longer goes to IR and leaves the report, which is exactly the case `WINDOW` is for.
- Shorter spells cannot stand in. "Back" cannot tell healthy from on IR without a line, so the start rates on
  return are too low to trust (1 game out: 24 of 41 back; 2: 11 of 19; 3: 5 of 11; 4–5: 2 of 4).
- **What would make it derivable:** Sleeper's status history per QB-week (IR included). The ledger has kept the
  status fields since 2026; a job that packs them per week would give the return curve in about two seasons.

## Part 3: the split rating as a model input (owner's card, 23 Dec 2026)
Question: the rating is 1.65% truer; does it make projections truer when the Base model reads it?

- **Fields** (`scripts/dev/qbpriors/qinput.py`): `qb_context` joined to every `own_model` row point-in-time (the
  expected starter from the depth chart and report before kickoff, rated on games before the week), under the split
  priors and, as a diagnostic, the old single prior.
- **Primary, RB/WR/TE:** `qc_dvol` = (expected starter's quality − the dropback-weighted quality of the QBs in the
  team's last 4 games) × the row's volume number, added to each position's Base inputs.
- **Primary, QB:** `qc_qrec` = (his own quality − 1) × his recent average, added to the QB model (served by
  `own_model`).
- **Harness:** `scripts/dev/stage11/run.py` machinery (`own_model_eval.walk`), rolling origin 2021–26, identical
  rows, paired, clustered by team-game. RB/WR/TE is Base MAE (the Blend serves them); QB is the served model.
- **Targeted rows:** QB-change weeks or a new QB (under 8 starts): 3,865 RB/WR/TE rows, 797 QB rows.
- Registered before any score: two primaries, eight diagnostics.

| Variant | Rows | n | Pooled 21–26 | 2026 | Targeted | QB-change rows | New-QB rows | Pick-right before → after (close) | `protocol.verdict` | Expected realised |
|---|---|---|---|---|---|---|---|---|---|---|
| **`qc_dvol` (primary)** | RB+WR+TE | 23,237 | −0.04% (z −1.3) | −0.06% (z −1.1) | −0.11% (z −0.8) | −0.40% (z −0.7) | −0.10% (z −0.8) | 72.55% (58.50%) → 72.55% (58.56%) | **no**: pooled and 2026 worse beyond noise | −0.006% |
| | RB | 6,887 | −0.09% (z −1.5) | −0.02% (z −0.1) | −0.19% (z −0.8) | −0.08% | −0.27% (z −1.0) | | no | |
| | WR | 11,237 | −0.00% (z −0.1) | −0.06% (z −1.6) | +0.04% (z +0.2) | −0.58% | +0.04% | | no | |
| | TE | 5,113 | −0.08% (z −1.5) | −0.12% (z −1.2) | −0.36% (z −1.8) | −0.74% | −0.24% (z −1.1) | | no | |
| `qc_d` (delta alone) | RB+WR+TE | 23,237 | −0.00% (z −0.2) | −0.01% (z −0.4) | +0.02% (z +0.2) | +0.01% | +0.01% | 72.55% (58.50%) → 72.55% (58.53%) | passes sound bars, gains nothing | 0 |
| `qc_d` + `qc_dvol` | RB+WR+TE | 23,237 | −0.04% (z −1.1) | −0.08% (z −1.3) | −0.08% (z −0.6) | −0.39% | −0.06% | → 72.55% (58.54%) | no | |
| `qc_dvol`, old single prior | RB+WR+TE | 23,237 | −0.03% (z −0.7) | −0.04% (z −1.2) | −0.12% (z −0.8) | −1.12% (z −2.1) | −0.09% | → 72.54% (58.54%) | no | |
| `qc_qvol` ((quality − 1) × volume) | RB+WR+TE | 23,237 | −0.01% (z −0.6) | −0.05% (z −1.6) | −0.00% | −0.28% (z −1.0) | −0.01% | → 72.55% (58.53%) | no | |
| `qc_dvol` + form × volume | RB+WR+TE | 23,237 | −0.08% (z −2.0) | −0.09% (z −1.1) | −0.13% (z −0.9) | −0.51% | −0.10% | → 72.54% (58.50%) | no | |
| **`qc_qrec` (primary)** | QB | 2,953 | −0.10% (z −1.0) | −0.00% (z −0.0) | +0.03% (z +0.2) | −0.21% (z −0.8) | +0.28% (z +0.9) | 66.97% (54.67%) → 66.94% (54.67%) | **no**: pooled worse beyond noise (z −1.01) | −0.015% |
| `qc_qrec`, old single prior | QB | 2,953 | +0.01% (z +0.1) | +0.01% (z +0.1) | +0.29% (z +1.5) | −0.04% | +0.44% (z +1.6) | → 66.90% (54.51%) | passes sound bars, gains nothing | 0.002% |
| `qc_qrec` + form points × recent | QB | 2,953 | −0.24% (z −2.4) | −0.05% (z −0.4) | −0.34% (z −1.3) | −0.13% | −0.30% | → 66.96% (54.84%) | no | |
| `qc_q` (the plain ratio) | QB | 2,953 | −0.22% (z −1.4) | +0.02% | +0.07% | −0.03% | +0.58% (z +1.0) | → 66.85% (54.38%) | no | |

- **Verdict: no.** Neither primary passes; no variant gains anything. Nothing is wired and no Blend input changes.
- **It was not a dead field:** `qc_dvol` moves the average receiver 0.10 points (0.19 on targeted rows, 8.7% of them by
  0.5+); `qc_qrec` moves 10% of QB rows by 0.5+. The model used it and got slightly worse.
- **Why, most likely:** the model already has the QB. The lines (`implied`, `total`, `spread`) price who starts;
  RB reads `qb_good`, `qb_good_delta`, `qb_up`, `om_qbdown`, `om_newqb`; every receiver reads the QB-adjusted
  expected points (`om_x*_cq` / `_q`); the QB model reads `qb_own`. A truer rating of the same thing adds nothing on
  top. This matches the earlier finding in `reports/qb_context.md` (no QB factor beat the matrix by 2 SE).
- **The split prior does not beat the old one here either:** on the primary's QB-change rows the old prior is worse
  (−1.12%, z −2.1, against −0.40%), but at QB the old prior does slightly better (+0.01% against −0.10%). Both
  inside noise of zero.
- **Pick-right:** flat everywhere (largest move on close pairs +0.06 points; rates only).
- **One side effect of the switch-on, found in the tests:** with six games as "recent" and a 250-dropback prior, a QB
  with a short record reads `qb_form` above 1 while playing level (a steady 7-game QB reads 1.19), because his
  baseline is mostly the new-QB prior. Nothing reads `qb_form`; if anything ever does, it needs a minimum baseline.
- Numbers: `reports/registry/derive_qb_priors_input.json`, table `derive_qb_priors_input.md`.

## Tests
- `tests/test_derived_qb.py` (13 tests, standard library, in `OFFLINE_TESTS`): `qb_context.DERIVED` on and
  `own_model.DERIVED_QB` off are the shipped states (flipping either fails); `tests/test_qb_context.py`'s four
  old-prior expectations now state the split rule; off,
  every reader returns today's constant and the quality and form numbers equal the old formulas exactly; on, the
  derived values and formulas; for each of the seven `own_model` priors the switch at a value equals the constant
  changed to that value, field for field; QB rows unchanged.
- Deploy gate offline, numpy hidden (`scripts/dev/gate.py --no-numpy`): 143 modules, 3,687 tests, OK (89 skipped).
- 14 deliberate breaks (a switch turned on, each reader put back to its constant, a wired value changed, the
  new/veteran values swapped, the 8-start bar off by one): every one fails a test.

## Not covered
- **Served (Blend) error.** Part 1 is Base MAE; the Blend's verdict needs rebuilt stores.
- **Pick-right has rates only,** no paired z.
- **`QB_K_POS` and `QB_CAP`** sit beside these constants but are not in row 12: untouched.
- **`FORM_BASE` (10), `QUALITY_GAMES`, `MIN_DROPBACKS`, `PREV_SEASON_WEIGHT`, `RECENT_TEAM_GAMES`:** not gridded.
- **Form was derived with its baseline at today's priors.** With the switch on, the baseline reads the split prior;
  that combination was not re-read.
- **The registry holds two result lines for the qb_context round-1 entries** (the script was recorded twice; the
  later line is the final grid).

## Registry
`reports/registry/derive_qb_priors.jsonl`: 7 primaries for Part 1 (one per constant, the derived value by cell), 66
grid values as diagnostics (49 in round 1, 17 in round 2), the `DERIVED_QB` joint (primary) and the three-movers
joint (diagnostic); for Part 2 one primary (quality) and seven diagnostics (EPA, form, form points, `WINDOW`, the two
splits, the cut). Every grid value walked has its result line; the cut diagnostic's numbers are in `derive_qb_priors_qctx.json`
only. The control scores exactly 0.
