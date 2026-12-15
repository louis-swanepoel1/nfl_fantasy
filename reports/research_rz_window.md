# Red-zone window mean: an empty game was skipped, not counted 0 (15 Dec 2026)

**Verdict: the fix is built, tested and wired OFF (`matrix.RZ_ZERO_FILL_POS = ()`); no served number changes.**
On the Base model it is level: RB passes the sound path, TE passes, WR fails it. Turning any position on changes
the Blend's stores, which needs the owner's OK (below).

## The bug
`features.pbp_aggregates` stores a player-week in `rz` / `gl` only when he had a red-zone (inside the 20) or
goal-line (inside the 5) touch. `matrix._window_mean` skips a window game with no entry, so `rz` and `gl` read
"touches a game in the games he had one". Same in training rows and live. Week 14 of 2026: Perine `rz` 3.0
(true 2.25), `gl` 2.0 (true 1.0); A.J. Brown `rz` 2.0 (true 1.0); Chase Brown `gl` 3.0 (true 0.75).

Size, every RB/WR/TE row 2020-26 rebuilt from raw: 70% of rows change (RB 77%, WR 71%, TE 62%). Mean `rz`:
RB 2.36 → 1.87, WR 1.09 → 0.59, TE 0.87 → 0.44. Mean `gl`: RB 1.00 → 0.51, WR 0.36 → 0.12, TE 0.34 → 0.11.

## What reads it
`matrix.py` builds the rows every model reads, so this is not benchmark-only.

| Path | Reads `rz`, `gl`? |
|---|---|
| Base model RB, WR, TE (`own_model._SKILL_BASE`) | Yes, both, as fitted inputs: this week, next week, the neutral later-weeks game, so rest of season too |
| Base model QB, K, DEF | No (QB reads `xfp` only; the rows carry `rz`/`gl` unused) |
| Blend RB, WR, TE | Yes: the feature store's legacy group (`fsg/champ.py`) stores both; the champion member is the Base model, and the other members read the columns. Training (`blend-train` stores) and live (`blend_live`) |
| Matrix benchmark designs (`matrix.FACTORS["skill"]`) | Yes (benchmark only) |
| `matrix.usage_form` (`rz_slope`) | Not affected: it already reads a missing game as 0 |
| `xfp` (same `_window_mean`) | Left as is: a missing ffopportunity row is a missing source, not a 0 |
| Research scripts (`research_rb`, `research_models2`, `research_news`, `arch_eval`, `faab_breakouts/panel`) | Read the row columns; nothing served |

No copy of the pattern exists in `own_model.py`, `features_store.py` or `blend_*`: they take the row's columns.

## The fix
`matrix.touch_window_mean(pbp, key, gsis, window, zero_fill)`: over the role window (`model.role`: games he
played, each with published team stats), a game whose play-by-play is published (`matrix.pbp_published`: his
team has a neutral or red-zone play in the aggregates for that week) and holds no touch of his counts 0. A game
whose play-by-play isn't out yet is skipped (stats arrive before play-by-play); a game he didn't play is never in
the window. `week_rows` passes `rz_zero_fill(pos)`, per position, off for all.
Tests: `tests/test_matrix.py` `TouchWindow` (7 touches in 2 of 4 games → 1.75; unpublished game skipped; missed
game not counted; last-season fill; the switch off). Removing the zero branch, or counting an unpublished game
as 0, fails a test. Gate with numpy hidden: `test_matrix`, `test_matrix_pit`, `test_own_model` pass.

## Measurement (Base model)
`scripts/dev/rz_window.py side` rebuilt every row 2020-26 from raw with `matrix.week_rows` and recorded both
readings; the old reading matched the stored rows on 42,145 of 42,155 joined rows (the 10 keep their stored
value). `walk`: `own_model_eval.walk`, rolling origin 2021-26, identical graded rows, paired, clustered by
team-game. Pre-registered (`reports/registry/rz_window_20261215.json`): one primary, `zero_fill`; the control
(old reading through the same swap) scored exactly 0 at every position. + = the fix is better.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled | z | MAE |
|---|---|---|---|---|---|---|---|---|---|
| RB | +0.28% | −0.04% | −0.07% | +0.16% | −0.07% | +0.10% (z 1.0) | **+0.06%** | 1.29 | 4.7001 → 4.6970 |
| WR | +0.05% | −0.05% | −0.01% | −0.03% | −0.14% (z −2.2) | +0.02% (z 0.5) | **−0.03%** | −0.94 | 4.7117 → 4.7129 |
| TE | −0.13% | −0.01% | +0.02% | +0.02% | −0.01% | −0.07% (z −0.6) | **−0.03%** | −0.70 | 3.7076 → 3.7087 |
| All three | +0.09% | −0.04% | −0.02% | +0.04% | −0.09% | +0.03% | 0.00% | 0.03 | 4.4859 → 4.4859 |

Subsets (z; gain as % of the error):

| | RB | WR | TE |
|---|---|---|---|
| Changed rows (the targeted rows) | +0.05%, z 0.9 (n 5,769) | −0.04%, z −1.3 (n 8,854) | −0.03%, z −0.6 (n 4,082) |
| Red-zone heavy (old `rz` 3+) | +0.09%, z 1.0 (n 2,569) | −0.09%, z −0.4 (n 451) | −0.36%, z −1.1 (n 124) |
| `rz` cut by half or more | z 0.2 | −0.07%, z −1.9 (n 6,245) | z 0.4 |
| Starters (level 10+) | z 0.3 | z −0.6 | z −0.5 |
| QB change | z −0.3 | z 0.1 | z 0.9 |
| Teammate out | z 1.5 | z −1.2 | z −0.3 |
| Returner | z 0.8 | z −1.5 | z 1.3 |
| New team | z 0.1 | z −1.4 | z 1.8 |

Player-season view (late-season residual, top and bottom 10%): RB over z 0.5, under z 0.3; WR over z 1.1,
under z −1.3; TE over z −1.7, under z 1.7. Nothing beyond noise.

`protocol.verdict` (sound reason: a bug fix that makes the input true):
- **RB: adopt, sound path** (pooled z 1.29, 2026 z 1.0, targeted z 0.9; 3 of 6 seasons, so not a small win).
- **TE: adopt, sound path** (pooled z −0.7, 2026 z −0.6, targeted z −0.6).
- **WR: not adopted**: worse on the rows it targets (z −1.34). The skipped mean at WR is "how often he is the
  red-zone target when he gets there", and the fit uses that a little better than the true rate.

Every effect is under 0.1% of the error: the model already has volume inputs that carry the same information.
Full JSON: `reports/research_rz_window.json`.

## Why it stays off, and what turning it on takes
All three positions serve the Blend, so the Base result alone doesn't settle the served number, and a row
change can't go live on its own: training rows and live rows must read the same definition.
1. Set `matrix.RZ_ZERO_FILL_POS` (RB and TE on this evidence) and bump `own_model.FIELDS_VERSION` (15 → 16).
2. Rebuild and commit `data/training/rows_2020..2025.json.gz` (`matrix.py build --rebuild`, `pack`).
3. Merge, then rebuild the Blend's stores and walk-forward files and push them to `blend-train` (**owner's OK
   needed; not done, `blend-train` and `ledger` untouched**). Until the stores are pushed, training refuses the
   old ones.
4. Before step 1: the Blend's own rolling-origin check on the rebuilt store (RB stack, TE and WR simple blend),
   then the full check with a live replay, since rows change.

Not done here: the Blend measurement (needs the store rebuild), a live replay.
