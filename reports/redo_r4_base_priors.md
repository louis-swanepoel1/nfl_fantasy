# Redo R4: the Base priors and the WR starter weight, derived by cell

23 Dec 2026. Owner: "Our thumb sucking value can't be what we use. It must be derived from data. I think the test
groups are too massive." Method: `reports/derivation_protocol.md`. This redoes Stage 11
(`reports/stage11_base_priors.md`: every prior "stands") and Stage 2 (`reports/stage2_wr_starter_weight.md`: weight 1).
Code: `scripts/dev/r4/` (`r4run.py`, `cells.py`, `wrcells.py`); registry `reports/registry/redo_r4_base_priors.jsonl`
(grids, cells, the proposal rule and the verdict registered before any score); every number:
`reports/registry/redo_r4_base_priors.json`.

**Nothing live changes.** Two switches, both OFF: `own_model.DERIVED_R4` (values in `own_model.R4_VALUES`) and
`blend_model.STARTER_W_POS` (its `STARTER_W` is now the derived 5.0, was the chosen 2.0). Tests:
`tests/test_derived_r4.py` (in `OFFLINE_TESTS`).

## What the owner decides
1. **Base priors (`DERIVED_R4`).** Seven derived values pass the sound path, all tiny. All seven on together, Base
   error: RB +0.04% (z 1.1), WR +0.03% (z 1.4), TE +0.03% (z 1.3); 2026 +0.02%, −0.03% (z −0.6), +0.07%; a player's
   first four games +0.05%, +0.10% (z 1.7), +0.03%. Every one changes fields the Blend reads, so switching on needs a
   `FIELDS_VERSION` bump and a `blend-train` rebuild, and the served gain is not measured until then. Recommended:
   batch it with the next field change rather than rebuild for it alone.
2. **WR starter weight.** Derived 5x (was "1, no weighting" on a grid that stopped at 4x). Top 36 +0.09% (z 1.1), all
   WRs +0.00%, top-36 pick-right 59.04% → 59.15% (z 1.0), 2026 better on each. Sound path, level. The cost: WRs ranked
   37+ −0.05% (z −0.7) and their pairs picked right less often (z −1.5). Needs WR's walk-forward file rebuilt with the
   weights and a `blend-train` push.
3. **Corrected from Stage 11: `LEVEL_K` is not moot.** No Base input reads it, but the Blend's store builds
   `p_lvl_pl`, `p_lvl_pl_rel` and `p_lvl_top` on it (`fsg/player.py` calls `own_model.level_fields`) and the RB, WR
   and TE members read them. A proxy says it is inert (below); a real answer needs a store rebuild.

## Derived values (today → derived), per constant and position
Base MAE, rolling origin 2021–26, identical rows, paired, clustered by team-game, seasons at equal weight. Today's value
is the control (exactly 0). Readings on 2021–25; 2026 held out. Rule (registered): derived = the plateau centre when
half the grid or more is within 1 SE of the best (flat), else the 2021–25 nested pick; it passes when pooled, 2026 and
the bound cell are all z ≥ −1 and it is not a grid edge. QB and DEF read none of these constants (no input moved);
K reads `PREV_W` only. `PRIOR_PPG`, `PPC_PPT` and `COND_CORE` are scales on today's numbers.

| Constant | Pos | Rows | Today | Nested picks 2022→26 | Optimum 21–25 [95% interval] | Plateau (within 1 SE) | Flat | Derived | Pooled 21–26 | 2026 (held out) | Bound cell | Nested path 22–26 | Pick-right today → derived | Passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SHRINK_K | RB | 6887 | 3 | 1, 0.25, 9, 0.25, 0.25 | 0.25 [0.25, 18] | 0.25–18 (12/12) | yes | **2.5** (edge) | +0.00% (z +0.2) | +0.00% (z +0.4) | early: -0.01% (z -0.9) | -0.03% (z -0.8) | 74.64% (close 59.05%) → 74.64% (close 59.04%) | no |
| SHRINK_K | WR | 11238 | 3 | 13, 13, 13, 13, 13 | 13 [0.25, 18] | 0.25–18 (12/12) | yes | **3** | +0.00% (z +0.0) | +0.00% (z +0.0) | early: +0.00% (z +0.0) | -0.03% (z -0.6) | – | no |
| SHRINK_K | TE | 5114 | 3 | 1, 1.5, 1.5, 2, 2 | 2 [0.25, 9] | 0.5–4.5 (7/12) | yes | **2** | +0.02% (z +1.1) | +0.04% (z +1.2) | early: +0.03% (z +0.6) | -0.00% (z -0.2) | 71.71% (close 59.87%) → 71.72% (close 59.87%) | yes |
| PREV_W | RB | 6887 | 0.5 | 0.375, 0.5, 0.25, 0.25, 0.25 | 0.25 [0.0625, 1] | 0.0625–0.75 (8/12) | yes | **0.3125** | -0.00% (z -0.0) | -0.05% (z -0.9) | early: +0.01% (z +0.1) | -0.02% (z -0.9) | 74.64% (close 59.05%) → 74.64% (close 59.04%) | yes |
| PREV_W | WR | 11238 | 0.5 | 0.3125, 0.3125, 0.25, 0.25, 0.25 | 0.25 [0.0625, 0.625] | 0.0625–0.3125 (5/12) | no | **0.25** | +0.04% (z +1.2) | -0.04% (z -0.3) | early: +0.07% (z +1.1) | +0.03% (z +1.0) | 71.95% (close 57.97%) → 71.97% (close 57.99%) | yes |
| PREV_W | TE | 5114 | 0.5 | 1.25, 1.25, 1.25, 1, 1 | 1 [0.1875, 1.5] | 0.25–1.5 (9/12) | yes | **0.625** | +0.01% (z +1.4) | +0.04% (z +1.6) | early: +0.00% (z +0.2) | +0.02% (z +0.7) | 71.71% (close 59.87%) → 71.70% (close 59.84%) | yes |
| PREV_W | K | 2594 | 0.5 | 1.5, 0.3125, 0.0625, 0.0625, 0.0625 | 0.0625 [0.0625, 0.625] | 0.0625–0.25 (4/12) | no | **0.0625** (edge) | +0.02% (z +1.6) | +0.05% (z +1.1) | early: +0.02% (z +1.6) | +0.02% (z +1.2) | 55.32% (close 55.08%) → 55.36% (close 55.12%) | no |
| COND_K | RB | 6887 | 3 | 0.09, 0.09, 1.5, 1.5, 3 | 3 [0.09, 18] | 0.09–18 (12/12) | yes | **3** | +0.00% (z +0.0) | +0.00% (z +0.0) | mate_out: +0.00% (z +0.0) | -0.03% (z -0.9) | – | no |
| COND_K | WR | 11238 | 3 | 0.1875, 0.09, 0.1875, 0.1875, 0.375 | 0.375 [0.09, 18] | 0.09–3 (7/12) | yes | **0.75** | +0.02% (z +1.0) | -0.00% (z -0.1) | mate_out: -0.01% (z -0.3) | -0.01% (z -0.3) | 71.95% (close 57.97%) → 71.96% (close 58.01%) | yes |
| PART_N | WR | 11238 | 4 | 12, 12, 12, 12, 12 | 12 [1, 16] | 6–24 (6/12) | yes | **12** | +0.01% (z +2.1) | -0.01% (z -0.7) | mate_out: -0.00% (z -0.2) | +0.01% (z +1.0) | 71.95% (close 57.97%) → 71.96% (close 58.00%) | yes |
| PART_N | TE | 5114 | 4 | 4, 1, 2, 1, 2 | 2 [1, 12] | 1–4 (3/12) | no | **2** | +0.00% (z +0.4) | -0.02% (z -1.1) | mate_out: +0.02% (z +1.0) | -0.01% (z -1.1) | 71.71% (close 59.87%) → 71.71% (close 59.91%) | no |
| PRIOR_PPG | RB | 6887 | 1 | 1.25, 1.25, 1.25, 1.25, 1.25 | 1.25 [0.25, 2] | 0.5–2 (6/9) | yes | **1.25** | +0.00% (z +0.2) | -0.00% (z -0.1) | early: -0.04% (z -1.0) | -0.00% (z -0.2) | 74.64% (close 59.05%) → 74.62% (close 59.02%) | no |
| PRIOR_PPG | WR | 11238 | 1 | 0.25, 0.25, 0.25, 0, 0 | 0 [0, 1.25] | 0–0.5 (4/9) | no | **0** (edge) | +0.07% (z +1.6) | -0.06% (z -0.9) | early: +0.09% (z +1.1) | -0.00% (z -0.0) | 71.95% (close 57.97%) → 71.96% (close 57.96%) | no |
| PRIOR_PPG | TE | 5114 | 1 | 2, 1.5, 1.25, 0.75, 0.75 | 0.75 [0, 2] | 0.125–1.5 (7/9) | yes | **0.75** | +0.01% (z +0.3) | +0.00% (z +0.1) | early: +0.06% (z +1.2) | -0.06% (z -1.9) | 71.71% (close 59.87%) → 71.73% (close 59.94%) | yes |
| PPC_PPT | RB | 6887 | 1 | 1.5, 0.25, 0.25, 0.125, 0.25 | 0.25 [0.125, 4] | 0.125–2 (8/10) | yes | **0.75** | +0.03% (z +1.3) | +0.07% (z +1.7) | lowvol: +0.01% (z +0.3) | +0.04% (z +0.8) | 74.64% (close 59.05%) → 74.65% (close 59.14%) | yes |
| PPC_PPT | WR | 11238 | 1 | 4, 4, 4, 4, 4 | 4 [0.125, 4] | 4–4 (1/10) | no | **4** (edge) | +0.06% (z +1.9) | -0.03% (z -0.4) | lowvol: -0.03% (z -0.5) | +0.05% (z +1.3) | 71.95% (close 57.97%) → 71.98% (close 58.02%) | no |
| PPC_PPT | TE | 5114 | 1 | 0.125, 0.125, 0.125, 0.125, 0.125 | 0.125 [0.125, 4] | 0.125–1.5 (7/10) | yes | **0.75** (edge) | +0.02% (z +1.0) | +0.02% (z +0.3) | lowvol: +0.02% (z +0.9) | -0.01% (z -0.1) | 71.71% (close 59.87%) → 71.68% (close 59.82%) | no |
| COND_CORE | RB | 6887 | 1 | 0.25, 1.25, 1.25, 1.25, 1.25 | 1.25 [0.25, 2] | 0.75–2 (5/7) | yes | **1.25** | +0.02% (z +1.1) | +0.04% (z +0.6) | mate_out: +0.06% (z +1.6) | -0.00% (z -0.0) | 74.64% (close 59.05%) → 74.66% (close 59.07%) | yes |
| COND_CORE | WR | 11238 | 1 | 0.75, 0.75, 0.75, 0.75, 0.75 | 0.75 [0.25, 2] | 0.75–2 (4/7) | yes | **1.25** | +0.01% (z +0.8) | +0.01% (z +0.2) | mate_out: -0.02% (z -0.8) | +0.00% (z +0.1) | 71.95% (close 57.97%) → 71.96% (close 57.96%) | yes |

**Wired (`own_model.R4_VALUES`):** `SHRINK_K` TE 2; `PREV_W` RB 0.3125, TE 0.625; `PPC_PPT` RB ×0.75; `COND_K` WR
0.75; `COND_CORE` WR ×1.25; `PART_N` WR 12.

**Passed the registered bars but not wired** (two screens added after the read, which only remove; say if you want
them in):
- `PREV_W` WR 0.25: rookies −0.12% (z −2.3) and returners from 2+ missed games −0.40% (z −2.0) get worse.
- `COND_CORE` RB ×1.25: new-team backs −0.15% (z −2.2), returners −0.18% (z −1.9).
- `PRIOR_PPG` TE ×0.75: starters (top 24) −0.04% (z −1.9); its nested path is −0.06% (z −1.9).

**Not derived, and why:**
- **Edge after two extensions:** `PPC_PPT` WR still rising at ×4 (+0.06%, z 1.9); `PPC_PPT` TE best at ×0.125. Next:
  extend to ×6, ×8 and ×0.06.
- **Boundary at zero:** `PREV_W` K improves all the way down (0.0625: +0.02%, z 1.6; every step below 0.5 is z 1.6 to
  2.1), and `PRIOR_PPG` WR is best at ×0 (+0.07%, z 1.6; 2026 −0.06%, z −0.9). The answer may be "last season's
  kicks don't count" and "no prior points for a WR", but `PREV_W` = 0 cannot run today (the code divides by it). Next
  job: make 0 runnable, then test 0 itself. K is the one position this reaches without a Blend rebuild
  (0.0005 points a kicker-week).
- **Inert (the whole grid within 1 SE):** `SHRINK_K` RB (0.25 to 18) and WR, `COND_K` RB (0.09 to 18). The data cannot
  place the value, so today's stays; the "derived" figure the rule prints there is only the grid's middle.
- **Fails the bars:** `PART_N` TE 2 (2026 z −1.1), `PRIOR_PPG` RB ×1.25 (first-four-games rows z −1.0).

### Curves (pooled 2021–26, % of MAE against today's, + = better)
- SHRINK_K RB: 0.25: +0.02% (z +0.5); 0.5: +0.02% (z +0.5); 1.0: +0.01% (z +0.4); 1.5: +0.01% (z +0.3); 2.0: +0.00% (z +0.2); 2.5: +0.00% (z +0.2); 3.0: +0.00% (z +0.0); 4.5: +0.00% (z +0.2); 6.0: +0.01% (z +0.3); 9.0: +0.00% (z +0.0); 13.0: -0.00% (z -0.1); 18.0: -0.01% (z -0.3)
- SHRINK_K WR: 0.25: -0.03% (z -0.5); 0.5: -0.02% (z -0.4); 1.0: -0.02% (z -0.6); 1.5: -0.02% (z -0.6); 2.0: -0.00% (z -0.2); 2.5: +0.00% (z +0.0); 3.0: +0.00% (z +0.0); 4.5: +0.04% (z +1.5); 6.0: +0.03% (z +1.1); 9.0: +0.02% (z +0.4); 13.0: +0.05% (z +0.8); 18.0: +0.04% (z +0.6)
- SHRINK_K TE: 0.25: -0.03% (z -0.4); 0.5: -0.01% (z -0.1); 1.0: +0.02% (z +0.4); 1.5: +0.02% (z +0.8); 2.0: +0.02% (z +1.1); 2.5: +0.01% (z +1.1); 3.0: +0.00% (z +0.0); 4.5: -0.02% (z -1.4); 6.0: -0.04% (z -1.4); 9.0: -0.07% (z -1.6); 13.0: -0.11% (z -1.9); 18.0: -0.15% (z -2.2)
- PREV_W RB: 0.0625: -0.02% (z -0.3); 0.125: -0.02% (z -0.3); 0.1875: -0.02% (z -0.5); 0.25: +0.00% (z +0.1); 0.3125: -0.00% (z -0.0); 0.375: +0.01% (z +0.4); 0.5: +0.00% (z +0.0); 0.625: -0.01% (z -1.5); 0.75: -0.02% (z -1.0); 1.0: -0.03% (z -1.3); 1.25: -0.04% (z -1.2); 1.5: -0.05% (z -1.3)
- PREV_W WR: 0.0625: +0.00% (z +0.0); 0.125: +0.02% (z +0.4); 0.1875: +0.03% (z +0.5); 0.25: +0.04% (z +1.2); 0.3125: +0.04% (z +1.5); 0.375: +0.03% (z +1.5); 0.5: +0.00% (z +0.0); 0.625: -0.01% (z -0.9); 0.75: -0.03% (z -1.5); 1.0: -0.07% (z -1.9); 1.25: -0.09% (z -2.2); 1.5: -0.12% (z -2.6)
- PREV_W TE: 0.0625: -0.12% (z -2.1); 0.125: -0.10% (z -2.1); 0.1875: -0.07% (z -2.0); 0.25: -0.05% (z -1.9); 0.3125: -0.03% (z -1.7); 0.375: -0.02% (z -1.6); 0.5: +0.00% (z +0.0); 0.625: +0.01% (z +1.4); 0.75: +0.02% (z +1.3); 1.0: +0.03% (z +1.1); 1.25: +0.03% (z +0.9); 1.5: +0.02% (z +0.7)
- PREV_W K: 0.0625: +0.02% (z +1.6); 0.125: +0.02% (z +1.7); 0.1875: +0.02% (z +1.8); 0.25: +0.01% (z +1.9); 0.3125: +0.01% (z +2.0); 0.375: +0.01% (z +2.1); 0.5: +0.00% (z +0.0); 0.625: -0.01% (z -2.3); 0.75: -0.01% (z -2.4); 1.0: -0.02% (z -2.5); 1.25: -0.03% (z -2.5); 1.5: -0.03% (z -2.6)
- COND_K RB: 0.09: -0.07% (z -1.5); 0.1875: -0.06% (z -1.4); 0.375: -0.05% (z -1.4); 0.75: -0.03% (z -1.3); 1.5: -0.01% (z -1.1); 2.0: -0.01% (z -1.2); 3.0: +0.00% (z +0.0); 4.5: +0.00% (z +0.6); 6.0: +0.01% (z +0.5); 9.0: +0.01% (z +0.3); 13.0: +0.01% (z +0.3); 18.0: +0.01% (z +0.3)
- COND_K WR: 0.09: +0.03% (z +0.9); 0.1875: +0.02% (z +1.0); 0.375: +0.02% (z +1.0); 0.75: +0.02% (z +1.0); 1.5: +0.01% (z +1.1); 2.0: +0.01% (z +1.1); 3.0: +0.00% (z +0.0); 4.5: -0.01% (z -1.1); 6.0: -0.01% (z -1.1); 9.0: -0.02% (z -1.0); 13.0: -0.02% (z -0.9); 18.0: -0.02% (z -0.8)
- PART_N WR: 1: -0.01% (z -0.6); 2: +0.00% (z +0.3); 3: -0.00% (z -0.7); 4: +0.00% (z +0.0); 5: +0.00% (z +1.1); 6: +0.01% (z +2.5); 8: +0.01% (z +2.0); 9: +0.01% (z +1.9); 10: +0.01% (z +2.0); 12: +0.01% (z +2.1); 16: +0.01% (z +2.1); 24: +0.01% (z +2.1)
- PART_N TE: 1: +0.01% (z +0.4); 2: +0.00% (z +0.4); 3: -0.01% (z -0.9); 4: +0.00% (z +0.0); 5: -0.00% (z -0.2); 6: -0.00% (z -0.1); 8: +0.00% (z +0.1); 9: +0.00% (z +0.1); 10: +0.00% (z +0.1); 12: -0.00% (z -0.1); 16: -0.00% (z -0.2); 24: -0.00% (z -0.2)
- PRIOR_PPG RB: 0.0: -0.10% (z -2.1); 0.125: -0.08% (z -2.0); 0.25: -0.07% (z -1.8); 0.5: -0.04% (z -1.6); 0.75: -0.02% (z -1.2); 1.0: +0.00% (z +0.0); 1.25: +0.00% (z +0.2); 1.5: -0.01% (z -0.2); 2.0: -0.04% (z -0.9)
- PRIOR_PPG WR: 0.0: +0.07% (z +1.6); 0.125: +0.05% (z +1.4); 0.25: +0.06% (z +1.5); 0.5: +0.05% (z +1.6); 0.75: +0.01% (z +0.5); 1.0: +0.00% (z +0.0); 1.25: +0.00% (z +0.2); 1.5: -0.01% (z -0.4); 2.0: -0.03% (z -0.9)
- PRIOR_PPG TE: 0.0: -0.04% (z -0.6); 0.125: -0.02% (z -0.4); 0.25: -0.01% (z -0.3); 0.5: +0.00% (z +0.1); 0.75: +0.01% (z +0.3); 1.0: +0.00% (z +0.0); 1.25: -0.01% (z -0.4); 1.5: -0.02% (z -0.5); 2.0: -0.07% (z -1.0)
- PPC_PPT RB: 0.125: +0.07% (z +1.1); 0.25: +0.07% (z +1.2); 0.5: +0.05% (z +1.1); 0.75: +0.03% (z +1.3); 1.0: +0.00% (z +0.0); 1.25: -0.02% (z -0.8); 1.5: -0.03% (z -0.8); 2.0: -0.07% (z -1.1); 3.0: -0.14% (z -1.6); 4.0: -0.17% (z -1.8)
- PPC_PPT WR: 0.125: -0.00% (z -0.1); 0.25: -0.00% (z -0.2); 0.5: -0.01% (z -0.3); 0.75: -0.01% (z -0.7); 1.0: +0.00% (z +0.0); 1.25: +0.01% (z +1.4); 1.5: +0.03% (z +1.5); 2.0: +0.04% (z +1.7); 3.0: +0.06% (z +1.9); 4.0: +0.06% (z +1.9)
- PPC_PPT TE: 0.125: +0.04% (z +0.8); 0.25: +0.04% (z +0.9); 0.5: +0.03% (z +0.9); 0.75: +0.02% (z +1.0); 1.0: +0.00% (z +0.0); 1.25: -0.02% (z -0.8); 1.5: -0.02% (z -0.6); 2.0: -0.03% (z -0.6); 3.0: -0.04% (z -0.6); 4.0: -0.04% (z -0.6)
- COND_CORE RB: 0.25: -0.02% (z -0.6); 0.5: -0.01% (z -0.2); 0.75: +0.01% (z +0.6); 1.0: +0.00% (z +0.0); 1.25: +0.02% (z +1.1); 1.5: +0.01% (z +0.3); 2.0: +0.01% (z +0.4)
- COND_CORE WR: 0.25: -0.02% (z -0.9); 0.5: -0.01% (z -0.8); 0.75: +0.00% (z +0.4); 1.0: +0.00% (z +0.0); 1.25: +0.01% (z +0.8); 1.5: +0.01% (z +0.9); 2.0: -0.00% (z -0.0)

## Cells
Cells: first four games of a season (early), rookies, new team, back from 2+ missed games (back2), low volume
(control number under 6), starters (top 24) and the rest, week bands 1–6 / 7–12 / 13–17, a key teammate out. Each
cell's own optimum was compared with its position's by a joint team-game bootstrap (400 draws, log scale); a cell
keeps its own value only beyond 2 SE. 195 cells of 300+ rows were tested; **8 flag**, about what chance gives
(5% of 195 is 10):

| Constant | Pos | Cell | Rows | Position optimum | Cell optimum [95%] | Plateau | log2 difference | SE | Own value | Cell value v position's, cell rows 21–25 | 2026 (held out) | Today → derived on the cell 21–26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SHRINK_K | RB | rest | 4201 | 0.25 | 18 [0.5, 18] | 1–18 | +6.17 | 2.39 | YES | +0.12% (z +1.2) | -0.12% (z -1.1) | +0.00% (z +0.3) |
| SHRINK_K | RB | wk1_6 | 1831 | 0.25 | 18 [0.25, 18] | 0.25–18 | +6.17 | 2.80 | YES | +0.10% (z +0.7) | -0.02% (z -0.2) | -0.01% (z -0.5) |
| PREV_W | WR | rookie | 1288 | 0.25 | 1.5 [0.75, 1.5] | 1.25–1.5 | +2.58 | 1.06 | YES | +0.37% (z +2.6) | +0.02% (z +0.1) | -0.12% (z -2.3) |
| PREV_W | WR | back2 | 455 | 0.25 | 1.5 [0.375, 1.5] | 0.75–1.5 | +2.58 | 1.15 | YES | +0.91% (z +1.9) | +0.61% (z +0.6) | -0.40% (z -2.0) |
| PART_N | WR | new_team | 557 | 12 | 1 [1, 12] | 1–24 | -3.58 | 1.78 | YES | +0.03% (z +0.7) | -0.09% (z -1.0) | +0.05% (z +1.7) |
| PART_N | WR | wk1_6 | 3088 | 12 | 1 [1, 12] | 1–24 | -3.58 | 1.71 | YES | +0.01% (z +0.4) | +0.05% (z +1.2) | +0.02% (z +1.7) |
| PPC_PPT | TE | early | 1348 | 0.125 | 1.5 [0.125, 2] | 0.125–1.5 | +3.58 | 1.56 | YES | +0.17% (z +0.9) | -0.28% (z -0.9) | -0.02% (z -0.4) |
| COND_CORE | RB | rookie | 864 | 1.25 | 0.25 [0.25, 2] | 0.25–0.25 | -2.32 | 1.11 | YES | +0.12% (z +1.2) | +0.18% (z +1.1) | -0.03% (z -0.7) |

- **None is given its own value.** These cell readings come from the position-wide walks, so they show where a value
  helps, not what a cell-only value would score; that needs its own walk. None is confirmed on 2026 beyond noise
  (largest held-out z 1.2).
- **Not realisable:** `PREV_W` × WR rookies (a rookie has no last-season game to weigh; the cell is reading the
  model's coefficients).
- **Worth one exact walk each:** `PREV_W` for returners from 2+ missed games (WR cell +0.91%, z 1.9, 2026 +0.61%;
  RB's returners also dislike a lower value, z −1.6): last season counting more for a man just back is plausible.
- Thin cells (under 300 rows, borrow the position's value): K back2 (0), K lowvol (105), K mate_out (0), K new_team (0), K rookie (0), TE back2 (284), TE new_team (205)
- The full cell table (every constant × position × cell, intervals, plateaus) is in the registry JSON.

## The switch, checked
- **Wiring is exact:** with one value on (`PREV_W` WR, `PART_N` WR, `COND_CORE` RB), that position's walk equals the
  family's own walk to 0.0, and every other position equals today's to 0.0.
- **Joint walk (the committed table on together):** the numbers in decision 1. By season, RB +0.00, +0.07, +0.06,
  +0.09, −0.02, +0.02; WR +0.22, −0.02, +0.01, −0.01, +0.03, −0.03; TE +0.08, +0.02, +0.01, −0.05, +0.02, +0.07.
- **Blend input change:** yes, at RB, WR and TE (`om_*` fields the champion and the stores read). Switch-on order:
  move `fsg/player.py`'s own reads of `SHRINK_K` and `PREV_W` to `own_model.r4`, bump `FIELDS_VERSION`, rebuild
  stores and walk-forward files, full check on the served number, then `blend-train`. Owner approves.

## WR starter weight (`blend_model.STARTER_W`), by cell
Stage 2's eight rebuilt frames plus five new full rebuilds (5x, 6x, 7.5x, 9x, 13x; 98 weekly refits each): the grid now
runs past the point where the curve falls. Served WR number, 13,331 rows; cells by the control's served rank and week
band; a = weight − 1. Each cell: MAE % against no weighting (z), then pick-right z.

| Cell | Rows 21–25 | MAE optimum a [95%] | Plateau a | Nested picks 22→26 | Pick-right optimum a (rate v a = 0) | log2 weight difference v top 36 | SE | Own value | a 0.25 | a 0.5 | a 0.75 | a 1 | a 1.5 | a 2 | a 3 | a 4 | a 5 | a 6.5 | a 8 | a 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1-12 | 1020 | 0 [0, 12] | 0–12 (11/13) | 0, 0, 0, 0, 0 | 0.75 (57.92% v 57.50%) | -2.32 | 1.25 | no | -0.02% (z -0.3); pick z +1.6 | -0.02% (z -0.4); pick z +1.8 | -0.03% (z -0.6); pick z +2.0 | -0.06% (z -0.9); pick z +0.9 | -0.09% (z -1.0); pick z +0.5 | -0.03% (z -0.3); pick z +0.8 | -0.12% (z -1.0); pick z +0.0 | -0.04% (z -0.3); pick z -0.1 | -0.06% (z -0.4); pick z -0.0 | -0.10% (z -0.6); pick z +0.4 | -0.12% (z -0.7); pick z +0.0 | -0.20% (z -1.0); pick z +0.0 |
| 13-24 | 1020 | 4 [0, 12] | 0.25–12 (11/13) | 3, 3, 3, 4, 4 | 0 (52.57% v 52.57%) | +0.00 | 1.19 | no | +0.03% (z +0.7); pick z -0.7 | +0.01% (z +0.2); pick z -0.1 | +0.06% (z +1.1); pick z -0.8 | +0.05% (z +0.7); pick z -0.8 | +0.09% (z +1.0); pick z -0.7 | +0.09% (z +0.8); pick z -0.6 | +0.12% (z +0.9); pick z -0.2 | +0.14% (z +1.0); pick z -0.1 | +0.12% (z +0.8); pick z -0.6 | +0.12% (z +0.7); pick z -0.5 | +0.13% (z +0.7); pick z -0.5 | +0.11% (z +0.5); pick z -0.2 |
| 25-36 | 1020 | 12 [0, 12] | 0–12 (6/13) | 5, 5, 12, 12, 12 | 8 (53.22% v 52.13%) | +1.38 | 1.16 | no | -0.04% (z -0.7); pick z -0.1 | -0.11% (z -1.6); pick z -0.1 | -0.03% (z -0.6); pick z +0.3 | -0.01% (z -0.1); pick z +0.5 | +0.01% (z +0.1); pick z +0.7 | -0.03% (z -0.3); pick z +0.7 | -0.04% (z -0.3); pick z +1.0 | +0.20% (z +1.1); pick z +1.2 | +0.21% (z +1.1); pick z +1.3 | +0.21% (z +1.0); pick z +1.5 | +0.19% (z +0.8); pick z +1.4 | +0.19% (z +0.7); pick z +1.0 |
| 37+ | 8552 | 0 [0, 4] | 0–1.5 (4/13) | 1.5, 0, 0, 0, 0 | 0 (68.81% v 68.81%) | -2.32 | 1.25 | no | -0.00% (z -0.4); pick z -1.3 | -0.00% (z -0.3); pick z +0.0 | -0.00% (z -0.0); pick z -1.0 | -0.01% (z -0.2); pick z -1.0 | -0.00% (z -0.0); pick z -0.8 | -0.06% (z -1.3); pick z -1.0 | -0.08% (z -1.4); pick z -1.6 | -0.05% (z -0.7); pick z -1.5 | -0.08% (z -0.9); pick z -1.9 | -0.13% (z -1.4); pick z -2.2 | -0.18% (z -1.9); pick z -2.2 | -0.34% (z -2.9); pick z -2.6 |
| top 24 | 2040 | 4 [0, 12] | 0–4 (9/13) | 2, 0.75, 4, 4, 4 | 0.5 (58.47% v 58.41%) | +0.00 | 1.00 | no | +0.01% (z +0.2); pick z +0.8 | -0.01% (z -0.2); pick z +1.2 | +0.01% (z +0.3); pick z +0.6 | -0.01% (z -0.2); pick z -0.1 | -0.01% (z -0.1); pick z -0.1 | +0.02% (z +0.3); pick z -0.1 | -0.01% (z -0.1); pick z -0.2 | +0.05% (z +0.5); pick z -0.2 | +0.02% (z +0.2); pick z -0.7 | +0.00% (z +0.0); pick z -0.3 | -0.01% (z -0.0); pick z -0.4 | -0.05% (z -0.4); pick z -0.0 |
| top 36 | 3060 | 4 [0, 12] | 0–12 (6/13) | 4, 4, 4, 4, 4 | 6.5 (58.81% v 58.69%) | +0.00 | 0.00 | no | -0.01% (z -0.3); pick z +0.3 | -0.04% (z -1.1); pick z +0.7 | -0.00% (z -0.0); pick z +0.4 | -0.01% (z -0.2); pick z +0.2 | -0.00% (z -0.0); pick z +0.6 | +0.01% (z +0.1); pick z +0.7 | -0.02% (z -0.2); pick z +0.8 | +0.09% (z +1.1); pick z +1.0 | +0.08% (z +0.8); pick z +0.7 | +0.06% (z +0.6); pick z +0.9 | +0.05% (z +0.5); pick z +0.8 | +0.02% (z +0.1); pick z +0.6 |
| all | 11612 | 0 [0, 4] | 0–5 (7/13) | 0, 0.75, 4, 0, 0 | 0 (73.31% v 73.31%) | -2.32 | 1.19 | no | -0.01% (z -0.5); pick z -1.0 | -0.02% (z -1.0); pick z +0.4 | -0.00% (z -0.0); pick z -0.6 | -0.01% (z -0.3); pick z -0.8 | -0.00% (z -0.0); pick z -0.5 | -0.03% (z -0.9); pick z -0.6 | -0.06% (z -1.2); pick z -1.2 | +0.00% (z +0.1); pick z -1.2 | -0.02% (z -0.3); pick z -1.7 | -0.05% (z -0.8); pick z -1.9 | -0.09% (z -1.2); pick z -2.0 | -0.20% (z -2.3); pick z -2.5 |
| wk 1-6 | 3326 | 0.25 [0, 5] | 0–6.5 (10/13) | 0, 0.75, 4, 4, 0.25 | 0 (73.08% v 73.08%) | -2.00 | 1.26 | no | +0.02% (z +1.3); pick z -1.1 | +0.02% (z +0.8); pick z -0.5 | +0.01% (z +0.4); pick z -0.6 | +0.00% (z +0.1); pick z -0.7 | -0.02% (z -0.4); pick z -0.9 | -0.06% (z -0.9); pick z -1.3 | -0.11% (z -1.2); pick z -1.6 | -0.03% (z -0.3); pick z -1.7 | -0.06% (z -0.5); pick z -1.8 | -0.14% (z -1.0); pick z -2.0 | -0.22% (z -1.5); pick z -2.0 | -0.38% (z -2.2); pick z -2.3 |
| wk 7-12 | 3951 | 0 [0, 0.75] | 0–0 (1/13) | 0, 0, 0, 0, 0 | 0.5 (73.21% v 73.20%) | -2.32 | 1.05 | YES | -0.03% (z -1.4); pick z +0.2 | -0.07% (z -2.5); pick z +0.7 | -0.03% (z -1.1); pick z +0.0 | -0.04% (z -1.1); pick z +0.4 | -0.06% (z -1.2); pick z +0.0 | -0.05% (z -0.9); pick z +0.2 | -0.09% (z -1.3); pick z -0.0 | -0.12% (z -1.4); pick z -0.0 | -0.15% (z -1.5); pick z -0.3 | -0.17% (z -1.6); pick z -0.4 | -0.19% (z -1.6); pick z -0.2 | -0.29% (z -2.2); pick z -0.4 |
| wk 13-17 | 4335 | 4 [0, 8] | 1.5–6.5 (4/13) | 5, 4, 4, 4, 4 | 0.5 (73.57% v 73.57%) | +0.00 | 1.10 | no | -0.01% (z -0.4); pick z -0.8 | -0.01% (z -0.5); pick z +0.5 | +0.00% (z +0.0); pick z -0.4 | +0.01% (z +0.2); pick z -0.9 | +0.05% (z +1.0); pick z +0.3 | +0.01% (z +0.1); pick z +0.2 | +0.03% (z +0.3); pick z -0.3 | +0.16% (z +1.6); pick z -0.1 | +0.16% (z +1.5); pick z -0.7 | +0.15% (z +1.2); pick z -0.5 | +0.12% (z +1.0); pick z -0.9 | +0.07% (z +0.5); pick z -1.2 |
| 1-12 x wk 1-6 | 300 | 2 [0.25, 12] | 0.5–12 (10/13) | 0.5, 1.5, 1.5, 1.5, 2 | 0.5 (58.79% v 57.88%) | -0.74 | 1.29 | no | +0.05% (z +1.2); pick z +1.5 | +0.10% (z +1.6); pick z +1.9 | +0.12% (z +1.3); pick z +2.1 | +0.13% (z +1.1); pick z +1.7 | +0.21% (z +1.4); pick z +1.3 | +0.22% (z +1.2); pick z +1.3 | +0.13% (z +0.6); pick z +0.2 | +0.18% (z +0.7); pick z +0.4 | +0.14% (z +0.5); pick z +0.4 | +0.09% (z +0.3); pick z +0.1 | +0.10% (z +0.3); pick z +0.1 | +0.03% (z +0.1); pick z +0.1 |
| 1-12 x wk 7-12 | 360 | 0 [0, 8] | 0–0 (1/13) | 0, 0, 0, 0, 0 | 0.75 (58.21% v 57.65%) | -2.32 | 1.15 | YES | -0.19% (z -2.0); pick z +0.2 | -0.25% (z -2.5); pick z +0.8 | -0.21% (z -2.7); pick z +1.3 | -0.25% (z -2.5); pick z +1.0 | -0.39% (z -2.6); pick z +0.1 | -0.25% (z -1.9); pick z +0.0 | -0.27% (z -1.6); pick z +0.4 | -0.30% (z -1.5); pick z -0.1 | -0.31% (z -1.5); pick z -0.5 | -0.34% (z -1.4); pick z +0.2 | -0.34% (z -1.4); pick z -0.6 | -0.42% (z -1.5); pick z -0.1 |
| 1-12 x wk 13-17 | 360 | 0.25 [0, 12] | 0–12 (9/13) | 0.25, 0.25, 0.25, 0.25, 0.25 | 8 (57.27% v 57.02%) | -2.00 | 1.28 | no | +0.08% (z +0.8); pick z +0.9 | +0.07% (z +0.7); pick z -0.2 | +0.01% (z +0.2); pick z -0.3 | -0.03% (z -0.3); pick z -1.0 | -0.09% (z -0.5); pick z -0.7 | -0.03% (z -0.2); pick z -0.2 | -0.16% (z -0.8); pick z -0.6 | +0.02% (z +0.1); pick z -0.7 | +0.02% (z +0.1); pick z +0.0 | -0.03% (z -0.1); pick z +0.4 | -0.07% (z -0.2); pick z +0.6 | -0.15% (z -0.4); pick z +0.1 |
| 13-24 x wk 1-6 | 300 | 12 [0, 12] | 0–12 (10/13) | 12, 4, 4, 12, 12 | 8 (53.24% v 52.82%) | +1.38 | 1.34 | no | +0.04% (z +0.9); pick z +0.3 | +0.03% (z +0.5); pick z +0.6 | +0.05% (z +0.5); pick z +0.4 | +0.07% (z +0.6); pick z +0.6 | +0.05% (z +0.3); pick z +0.4 | +0.03% (z +0.2); pick z +0.0 | +0.02% (z +0.1); pick z -0.1 | +0.23% (z +0.9); pick z -0.2 | +0.22% (z +0.7); pick z -0.4 | +0.22% (z +0.7); pick z -0.4 | +0.24% (z +0.7); pick z +0.1 | +0.24% (z +0.6); pick z +0.3 |
| 13-24 x wk 7-12 | 360 | 3 [0, 3] | 0–3 (8/13) | 3, 3, 3, 3, 3 | 0 (52.37% v 52.37%) | -0.32 | 1.32 | no | -0.05% (z -0.6); pick z -0.3 | -0.12% (z -1.3); pick z -0.9 | -0.04% (z -0.4); pick z -1.1 | -0.04% (z -0.4); pick z -1.9 | +0.01% (z +0.1); pick z -2.1 | +0.04% (z +0.2); pick z -2.2 | +0.10% (z +0.5); pick z -1.3 | -0.22% (z -0.9); pick z -1.3 | -0.27% (z -1.0); pick z -1.6 | -0.30% (z -1.0); pick z -1.3 | -0.33% (z -1.1); pick z -1.4 | -0.41% (z -1.2); pick z -1.3 |
| 13-24 x wk 13-17 | 360 | 12 [0.5, 12] | 0.75–12 (9/13) | 12, 12, 4, 4, 12 | 4 (53.51% v 52.55%) | +1.38 | 1.34 | no | +0.09% (z +1.1); pick z -1.1 | +0.11% (z +1.0); pick z +0.3 | +0.13% (z +1.2); pick z -0.5 | +0.08% (z +0.8); pick z -0.2 | +0.17% (z +1.1); pick z +0.2 | +0.17% (z +1.0); pick z +0.7 | +0.21% (z +0.9); pick z +0.9 | +0.43% (z +1.8); pick z +1.1 | +0.44% (z +1.7); pick z +0.7 | +0.48% (z +1.6); pick z +0.8 | +0.49% (z +1.6); pick z +0.2 | +0.54% (z +1.5); pick z +0.6 |
| 25-36 x wk 1-6 | 300 | 4 [0, 12] | 0–12 (7/13) | 5, 3, 5, 5, 4 | 8 (53.36% v 52.39%) | +0.00 | 1.38 | no | +0.08% (z +1.5); pick z +0.2 | -0.02% (z -0.2); pick z +0.6 | -0.07% (z -0.6); pick z +0.8 | -0.05% (z -0.4); pick z +1.3 | -0.03% (z -0.2); pick z +1.5 | -0.17% (z -0.8); pick z +1.3 | -0.16% (z -0.6); pick z +1.3 | +0.30% (z +0.9); pick z +0.9 | +0.28% (z +0.7); pick z +1.1 | +0.24% (z +0.6); pick z +1.3 | +0.19% (z +0.4); pick z +1.2 | +0.10% (z +0.2); pick z +0.6 |
| 25-36 x wk 7-12 | 360 | 6.5 [0, 12] | 0–12 (13/13) | 12, 1.5, 6.5, 5, 6.5 | 4 (52.75% v 51.49%) | +0.58 | 1.35 | no | +0.06% (z +0.7); pick z +0.3 | -0.00% (z -0.0); pick z +0.0 | +0.02% (z +0.2); pick z -0.2 | +0.05% (z +0.4); pick z +0.4 | +0.11% (z +0.8); pick z +0.3 | +0.09% (z +0.5); pick z +0.1 | +0.12% (z +0.5); pick z +0.6 | +0.15% (z +0.6); pick z +0.6 | +0.15% (z +0.5); pick z +0.4 | +0.16% (z +0.5); pick z +0.3 | +0.12% (z +0.4); pick z +0.2 | +0.09% (z +0.2); pick z +0.2 |
| 25-36 x wk 13-17 | 360 | 12 [0, 12] | 0–12 (2/13) | 5, 5, 12, 12, 12 | 12 (53.81% v 52.55%) | +1.38 | 1.47 | no | -0.25% (z -2.0); pick z -0.8 | -0.34% (z -2.1); pick z -1.3 | -0.11% (z -1.0); pick z -0.3 | -0.07% (z -0.7); pick z -1.0 | -0.11% (z -0.6); pick z -0.7 | -0.08% (z -0.4); pick z -0.4 | -0.16% (z -0.6); pick z -0.4 | +0.15% (z +0.4); pick z +0.5 | +0.19% (z +0.5); pick z +0.9 | +0.22% (z +0.6); pick z +0.9 | +0.24% (z +0.6); pick z +1.1 | +0.37% (z +0.8); pick z +1.2 |
| top 36 x wk 1-6 | 900 | 4 [0.25, 12] | 4–12 (5/13) | 8, 4, 4, 4, 4 | 8 (57.48% v 57.25%) | +0.00 | 1.00 | no | +0.06% (z +2.1); pick z +0.9 | +0.05% (z +1.2); pick z +1.3 | +0.04% (z +0.8); pick z +1.1 | +0.06% (z +0.8); pick z +1.6 | +0.09% (z +1.0); pick z +1.6 | +0.05% (z +0.4); pick z +1.5 | +0.01% (z +0.1); pick z +1.0 | +0.23% (z +1.4); pick z +0.8 | +0.21% (z +1.1); pick z +0.7 | +0.18% (z +0.9); pick z +0.6 | +0.17% (z +0.8); pick z +0.7 | +0.12% (z +0.5); pick z +0.3 |
| top 36 x wk 7-12 | 1080 | 0 [0, 4] | 0–3 (2/13) | 3, 3, 0, 0, 0 | 3 (60.11% v 60.08%) | -2.32 | 1.24 | no | -0.07% (z -1.3); pick z +0.1 | -0.13% (z -2.4); pick z -0.3 | -0.09% (z -1.6); pick z -0.1 | -0.09% (z -1.5); pick z -0.3 | -0.10% (z -1.2); pick z -0.5 | -0.05% (z -0.6); pick z -0.8 | -0.03% (z -0.3); pick z +0.4 | -0.14% (z -1.0); pick z +0.0 | -0.16% (z -1.1); pick z -0.6 | -0.17% (z -1.1); pick z -0.2 | -0.19% (z -1.1); pick z -0.5 | -0.26% (z -1.3); pick z -0.4 |
| top 36 x wk 13-17 | 1080 | 12 [0, 12] | 0–12 (10/13) | 4, 4, 12, 4, 12 | 8 (58.77% v 58.51%) | +1.38 | 1.18 | no | -0.01% (z -0.2); pick z -0.6 | -0.03% (z -0.4); pick z -0.1 | +0.02% (z +0.4); pick z -0.5 | -0.00% (z -0.1); pick z -1.2 | -0.01% (z -0.1); pick z -0.4 | +0.02% (z +0.2); pick z +0.0 | -0.03% (z -0.2); pick z -0.2 | +0.19% (z +1.2); pick z +1.0 | +0.21% (z +1.2); pick z +1.3 | +0.21% (z +1.1); pick z +1.7 | +0.21% (z +1.0); pick z +1.6 | +0.23% (z +1.0); pick z +1.4 |

Guard candidates (all WRs 2021-25 not worse than a = 0 by over 1 SE): [0.0, 0.25, 0.75, 1.0, 1.5, 4.0, 5.0]; top-36 MAE optimum 4, plateau [0.0, 4.0, 5.0] (centre 4); top-36 pick-right 2021-25 by a: 0: 58.69%, 4: 58.78%, 5: 58.77% -> **a = 4 (weight 5x)**
- All WRs 2021-26 +0.00% (z +0.1); 2026 +0.09% (z +0.7)
- Top 36 2021-26 +0.09% (z +1.1); 2021-25 +0.09% (z +0.9); 2026 +0.10% (z +0.5)
- Top-36 pick-right 2021-26 59.04% → 59.15% (z +1.0); 2026 61.34% → 61.60% (z +1.1); close calls 54.70% → 54.87% (z +1.0)
- Sound path (all, 2026, top 36 and pick-right z >= -1, a != 0): PASSES

- **Derived: 5x (a = 4).** Top-36 error against weight, 4x to 13x: −0.02%, +0.09%, +0.08%, +0.06%, +0.05%, +0.02%;
  all WRs: −0.06%, +0.00%, −0.02%, −0.05%, −0.09% (z −1.2), −0.20% (z −2.3). Interval on the top-36 optimum: 1x to 13x,
  so this is a level change with the optimum inside the grid, not a proven gain. The step from 4x (−0.02%) to 5x
  (+0.09%) shows the noise in one rebuild.
- **By rank:** the top 12 want none (5x: −0.04%), 13–24 and 25–36 want it heavy (+0.14%, z 1.0; +0.20%, z 1.1). No
  band's optimum differs from the top 36's beyond 2 SE, so one weight. Weeks 7–12 flag (optimum 1x, all WRs −0.12%,
  z −1.4 at 5x); 1 flag in 22 cells is chance, and a weight by week band has no mechanism.
- **Caution:** pick-right over every WR pair falls (z −1.2 at 5x, −2.0 at 9x); the gain is confined to the top 36.
- 2026 was already seen in Stage 2, so it is a confirmation, not a blind holdout.

## Blend-only constants: `LEVEL_K` and `FORM_HL` (proxy)
No Base input reads them; the Blend's members read `p_lvl_*` and `p_form_*` built on them. **A store rebuild is
needed for a real answer** (one rebuild per value, about 7 values each). Estimated here by a proxy: the Base model with
the fields added as inputs (`om_pl`, `om_pl_rel`; the 12 `om_ew*` fields), its own control at today's value, the
same walks and cells. `FORM_HL` is tested as a scale on (1, 2, 3, 4).

| Constant | Pos | Rows | Today | Nested picks 2022→26 | Optimum 21–25 [95% interval] | Plateau (within 1 SE) | Flat | Derived | Pooled 21–26 | 2026 (held out) | Bound cell | Nested path 22–26 | Pick-right today → derived | Passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LEVEL_K | RB | 6887 | 1 | 6, 3, 6, 1, 1 | 1 [0.25, 9] | 0.25–9 (7/7) | yes | **2** | -0.00% (z -0.1) | +0.01% (z +0.6) | early: -0.02% (z -0.7) | -0.01% (z -0.4) | 74.62% (close 59.01%) → 74.63% (close 59.04%) | yes |
| LEVEL_K | WR | 11238 | 1 | 3, 0.5, 0.5, 0.5, 0.5 | 0.5 [0.25, 9] | 0.25–9 (7/7) | yes | **2** | -0.01% (z -0.6) | -0.01% (z -0.3) | early: +0.02% (z +0.6) | -0.04% (z -2.0) | 71.91% (close 57.92%) → 71.91% (close 57.90%) | yes |
| LEVEL_K | TE | 5114 | 1 | 6, 6, 6, 6, 6 | 6 [0.25, 9] | 0.25–9 (7/7) | yes | **2** | -0.01% (z -0.6) | -0.04% (z -1.9) | early: -0.12% (z -1.8) | -0.01% (z -0.4) | 71.69% (close 59.91%) → 71.68% (close 59.85%) | no |
| FORM_HL | RB | 6887 | 1 | 3, 3, 3, 3, 3 | 3 [0.25, 3] | 0.25–3 (3/7) | no | **3** (edge) | +0.05% (z +1.0) | -0.06% (z -0.5) | early: +0.15% (z +1.3) | +0.03% (z +0.6) | 74.57% (close 58.86%) → 74.61% (close 58.99%) | no |
| FORM_HL | WR | 11238 | 1 | 0.25, 0.25, 0.25, 2, 1.5 | 1.5 [0.25, 3] | 0.25–3 (6/7) | yes | **1.5** | +0.02% (z +0.9) | +0.01% (z +0.2) | early: -0.02% (z -0.5) | -0.02% (z -0.7) | 71.98% (close 58.06%) → 71.98% (close 58.07%) | yes |
| FORM_HL | TE | 5114 | 1 | 0.25, 3, 3, 3, 3 | 3 [0.25, 3] | 0.25–3 (7/7) | yes | **1** (edge) | +0.00% (z +0.0) | +0.00% (z +0.0) | early: +0.00% (z +0.0) | -0.02% (z -0.3) | – | no |

- LEVEL_K RB: 0.25: -0.01% (z -0.4); 0.5: -0.00% (z -0.3); 1.0: +0.00% (z +0.0); 2.0: -0.00% (z -0.1); 3.0: -0.00% (z -0.1); 6.0: -0.01% (z -0.1); 9.0: -0.01% (z -0.2)
- LEVEL_K WR: 0.25: +0.00% (z +0.0); 0.5: +0.00% (z +0.2); 1.0: +0.00% (z +0.0); 2.0: -0.01% (z -0.6); 3.0: -0.01% (z -0.5); 6.0: -0.02% (z -0.6); 9.0: -0.03% (z -0.8)
- LEVEL_K TE: 0.25: +0.02% (z +1.2); 0.5: +0.02% (z +1.2); 1.0: +0.00% (z +0.0); 2.0: -0.01% (z -0.6); 3.0: -0.00% (z -0.0); 6.0: +0.03% (z +0.5); 9.0: +0.02% (z +0.3)
- FORM_HL RB: 0.25: -0.02% (z -0.3); 0.5: +0.00% (z +0.0); 0.75: +0.00% (z +0.1); 1.0: +0.00% (z +0.0); 1.5: +0.01% (z +0.2); 2.0: +0.02% (z +0.5); 3.0: +0.05% (z +1.0)
- FORM_HL WR: 0.25: +0.03% (z +0.7); 0.5: -0.01% (z -0.3); 0.75: -0.01% (z -1.1); 1.0: +0.00% (z +0.0); 1.5: +0.02% (z +0.9); 2.0: +0.01% (z +0.5); 3.0: +0.00% (z +0.0)
- FORM_HL TE: 0.25: -0.01% (z -0.2); 0.5: -0.04% (z -1.1); 0.75: -0.02% (z -0.9); 1.0: +0.00% (z +0.0); 1.5: +0.02% (z +0.5); 2.0: +0.02% (z +0.4); 3.0: +0.04% (z +0.6)

- **`LEVEL_K`: inert in the proxy** at all three positions (0.25 to 9 all within 1 SE; largest move 0.03%). The 2 the
  rule prints is the grid's middle, not a finding. Not worth a rebuild on its own.
- **`FORM_HL`:** RB leans to longer half-lives (×3: +0.05%, z 1.0, a grid edge, not extended); WR and TE flat. The
  Blend already fits a weight on each of the four half-lives, so the open question is the basis (for example
  2, 4, 8, 12 at RB). A rebuild is justified only alongside another field change.

## Method notes
- **Walks:** Stage 11's machinery and its 36 saved walks, plus 34 new ones (grids extended past both edges, then
  refined at half the step), 14 proxy walks and 5 switch walks. A variant changes one module constant, re-makes every
  `om_*` field, refits the Base model weekly on earlier weeks. Per-position values are exact because each position has
  its own model.
- **Objective:** Base MAE (RB, WR and TE are served by the Blend; K by Base). Pick-right (`scripts/pairwise.py`) is in
  the table: no derived value moves it by more than a few hundredths of a point.
- **Multiple tests:** about 20 position readings and 195 cells. Gains of 0.01% to 0.07% at z 1 to 2 are what the sound
  path allows, not proof; expect the realised gain to be smaller.
- **Post-hoc screens** (after the read, removing only): no cell of 300+ rows worse at z ≤ −2, starters z ≥ −1.
- `COND_CORE_TGT`/`CAR` now have a 7-point grid (Stage 11 had ±50% only). Unnamed literals beside these (20 carries,
  15 targets, `om_ret`'s one game) are still chosen: next round.

## Reproduce
`R4_OUT=<scratch>/s11 python scripts/dev/r4/r4run.py vars | proxy | joint`, `python scripts/dev/r4/cells.py [--proxy]`,
`python scripts/dev/r4/wrcells.py <frames>` (frames: `scripts/dev/wrtests/fullcheck.py rebuild`, `stage2.py frame`).
Set `OPENBLAS_NUM_THREADS=1` on a shared machine. Numpy; reads `.cache`; writes only to the scratch folder.
