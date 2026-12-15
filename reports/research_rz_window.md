# Red-zone window mean: an empty game was skipped, not counted 0 (15 Dec 2026)

**Status (15 Dec 2026, later): ON for RB, WR and TE on the owner's word ("On for all three now", a fact fix).**
`matrix.RZ_ZERO_FILL_POS = ("RB", "WR", "TE")`, `own_model.FIELDS_VERSION` 16, training rows repacked, Blend
stores and exports rebuilt locally (branch `blend-train-rz`, not pushed). Sections 1-4 below are the research as
first reported (fix off); sections 5-8 are the turn-on.

**Research verdict (Base model):** level. RB passes the sound path, TE passes, WR fails it (changed rows z −1.3).

## 1. The bug
`features.pbp_aggregates` stores a player-week in `rz` / `gl` only when he had a red-zone (inside the 20) or
goal-line (inside the 5) touch. `matrix._window_mean` skips a window game with no entry, so `rz` and `gl` read
"touches a game in the games he had one". Same in training rows and live. Week 14 of 2026: Perine `rz` 3.0
(true 2.25), `gl` 2.0 (true 1.0); A.J. Brown `rz` 2.0 (true 1.0); Chase Brown `gl` 3.0 (true 0.75).

Size, every RB/WR/TE row 2020-26 rebuilt from raw: 70% of rows change (RB 77%, WR 71%, TE 62%). Mean `rz`:
RB 2.36 → 1.87, WR 1.09 → 0.59, TE 0.87 → 0.44. Mean `gl`: RB 1.00 → 0.51, WR 0.36 → 0.12, TE 0.34 → 0.11.

## 2. What reads it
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

## 3. The fix
`matrix.touch_window_mean(pbp, key, gsis, window, zero_fill)`: over the role window (`model.role`: games he
played, each with published team stats), a game whose play-by-play is published (`matrix.pbp_published`: his
team has a neutral or red-zone play in the aggregates for that week) and holds no touch of his counts 0. A game
whose play-by-play isn't out yet is skipped (stats arrive before play-by-play); a game he didn't play is never in
the window. `week_rows` passes `rz_zero_fill(pos)`, per position.
Tests: `tests/test_matrix.py` `TouchWindow` (7 touches in 2 of 4 games → 1.75; unpublished game skipped; missed
game not counted; last-season fill; the switch, on since the owner's decision). Removing the zero branch, or counting an unpublished game
as 0, fails a test. Gate with numpy hidden: `test_matrix`, `test_matrix_pit`, `test_own_model` pass.

## 4. Measurement (Base model)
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

## 5. Turned on (owner, 15 Dec 2026)
- `matrix.RZ_ZERO_FILL_POS = ("RB", "WR", "TE")`; `own_model.FIELDS_VERSION` 15 → 16. `tests/test_matrix.py` pins
  the switch on; `test_own_model`, `test_fs_champ` pin version 16.
- `data/training/rows_2020..2025.json.gz`: only `rz` and `gl` replaced (`scripts/dev/rz_repack.py`), from rows
  rebuilt from raw; every other packed value is as committed. 26,859 of 38,193 RB/WR/TE rows changed; 9 rows had
  no match and 2 had a rebuilt value above the packed one (kept as they were). A plain `matrix.py pack` was not
  used: it would also have rewritten every other column from today's raw files (row counts differ by 14-29 a season).
- Shadow challenger prior re-run on the new champion (`research_player_effect.py`, `banded`, `pack`), as the
  version change requires (`test_challengers`, `test_own_model`).
- `train_weekly.py` `overlay` now passes the module's models folder at call time; its test read the real
  `data/models` by accident and failed once the exports moved to Week 15.
- Offline gate, numpy hidden: 3,111 tests, all pass after that fix (one failure before it, that test).

## 6. The weight on red-zone and goal-line work
Owner, 15 Dec: "Goal line/red zone work/targets need to be in the model, but likely as a small-ish input. The
weight should be investigated/determined." Today they are a small input, and the fix makes RB's larger.

Base model, fit on every row (rank-free inputs), `scripts/dev/rz_window.py weights`
(`reports/research_rz_window_weights.json`). Points = the input's contribution against an average player, 2026
graded rows; top 12 = the 12 highest-level players at the position each week.

| | RB before | RB after | WR before | WR after | TE before | TE after |
|---|---|---|---|---|---|---|
| `rz`: points per touch a game | +0.12 | **+0.27** | −0.17 | −0.06 | −0.02 | **+0.11** |
| `rz`: rank among the inputs (by size) | 25 of 59 | 16 of 59 | 36 of 55 | 48 of 55 | 33 of 44 | 26 of 44 |
| `gl`: points per touch a game | +0.01 | +0.08 | +0.31 | +0.60 | +0.11 | +0.44 |
| `gl`: rank among the inputs | 57 | 46 | 31 | 34 | 24 | 22 |
| Both, mean \|points\|, starters (level 10+) | 0.16 | **0.40** | 0.15 | 0.11 | 0.06 | 0.14 |
| Both, mean \|points\|, top 12 | 0.26 | **0.64** | 0.14 | 0.13 | 0.06 | 0.15 |
| Top 12's mean projection | 16.0 | 16.0 | 14.6 | 14.5 | 8.9 | 8.9 |
| Both, largest \|points\| on a row | 0.84 | 1.62 | 0.61 | 0.74 | 0.17 | 0.59 |
| Both, share of the projection's variance | 0.13% | 0.66% | 0.13% | 0.06% | 0.03% | 0.14% |
| Drop both inputs (rolling origin, fixed rows): what they add | | +0.02% (z 0.4) | | −0.04% (z −1.7) | | −0.05% (z −1.2) |

- RB: the true rate earns more than twice the weight, and a top back now gets about +0.5 points from it.
- WR and TE: `rz` was fitted with the wrong sign; after the fix it is near 0 at WR and positive at TE. Goal-line
  touches carry the weight there (0.4 to 0.6 points per touch a game, but the mean is 0.1 a game).
- The drop test says the two inputs add nothing measurable to the Base model at any position: volume, touchdown
  history (`om_td`, `om_ntd`) and expected points already carry it. So "small-ish" is what the fit chooses.
- **Targets and carries are not separate in the Base model:** `rz` is any target or carry inside the 20, `gl`
  inside the 5. The Blend's store does separate them (`p_tgt_i10_*`, `p_tgt_i5_*`, `p_car_i10_*`: targets and
  carries inside the 10 and the 5, as shares and per game, several windows); those never had the bug. A Base test
  worth registering: red-zone targets and carries as separate inputs, as shares of the team's (BACKLOG idea).

Blend members (exports as of Week 15, old → new). Linear members: standardised weight and its rank among the
member's columns; trees: splits on the column out of all splits.

| Member | RB | WR | TE |
|---|---|---|---|
| Champion (the Base model) | reads both; in this week's stack and later weeks | reads both; not in WR's recipe, reaches the number only through the leans | reads both; in every recipe |
| L2 (median regression) | `rz` rank 572 → 217 of 1,805; `gl` 101 → 785 | `rz` 159 → 1,551 of 1,731; `gl` 42 → 403 | `rz` 1,464 → 121 of 1,711; `gl` 1,613 → 275 |
| L3 (RB) | weight 0 on both | – | – |
| H5 (RB pooled) | `rz` 246 → 730 of 1,628; `gl` 319 → 1,535 | – | – |
| M1 (trees) | `rz` 3 → 4 of 5,600 splits; `gl` 0 → 1 | not columns | `rz` 2 of 1,200 → not a column |
| A4, R3m | don't read them | R3m doesn't | R3m doesn't |

Each is under 0.15% of its member's total weight: in the Blend the legacy `rz`/`gl` are two of about 1,700
columns, beside the store's own inside-10 and inside-5 columns.

## 7. Blend stores rebuilt (not pushed)
`scripts/dev/rzfix/rebuild_blend.sh` (the FIELDS_VERSION 14/15 sequence plus refresh, the ledger's rank scrapes
read only, and the job's own extend for RB's last week): restore the branch's stores, refresh 2026 sources,
`setup_champ` (champion walk and benchmarks), feature store built cold 2020-26, labels, matrices, walk-forward
files from scratch (WR and TE `rebuild_wf.py`, RB `rebuild_rb.py` to Week 13 then `extend` Week 14), WR's rank
series checked (0 of 98 weeks missing), exports as of 2026 Week 15, `verify`: RB, WR and TE load in the live loader.
- Exports are committed on this branch in `data/models/` (so the Blend serves at merge; the old exports carry
  the version 15 champion and would be refused).
- Local branch **`blend-train-rz`**, one commit on `origin/blend-train` (7a8133d; Tuesday's 13:17 UTC job had
  not committed there by 16:21 UTC, 18:21 SAST): champion walk, `bm_*`, `lb_2026`, the three walk-forward files,
  `models/`. `train_weekly.py preflight` accepts it (nothing to fit) and refuses the old branch by name.
- **Order:** merge this branch to main first, then `git push origin blend-train-rz:blend-train` (owner's OK).
  Until the push, the training job stops at preflight. If `blend-train` moves first, the same tree is committed on
  its new tip (the stores replace, they don't merge).
- Not measured: the Blend's rolling-origin accuracy on the rebuilt store (owner's decision: no gate).

## 8. Served numbers, Week 15 (before → after)
Two live builds an hour apart, 15 Dec: main as it is, and this branch with the rebuilt exports
(`data/ledger_wide.json`, about 216 players: every rostered player and shown free agent). Read with care: the
"after" Blend is also refitted through Week 14 (main's exports were two weeks old, as its page warned), and lines
and statuses moved between the builds (QB, K and DEF, which the fix can't touch, moved 0.05 to 0.12 on average).

| If he plays | Players | Mean change | Mean \|change\| | Starters (10+) | Moved 0.5+ | Moved 1.0+ |
|---|---|---|---|---|---|---|
| RB, served (Blend) | 54 | +0.05 | 0.21 | 0.25 | 6 | 0 |
| WR, served (Blend) | 71 | +0.08 | 0.35 | 0.47 | 24 | 5 |
| TE, served (Blend) | 26 | −0.04 | 0.14 | 0.23 | 0 | 0 |
| RB, Base model only (the fix alone) | 54 | −0.02 | 0.17 | 0.20 | 2 | 0 |
| WR, Base model only | 71 | −0.03 | 0.14 | 0.15 | 1 | 0 |
| TE, Base model only | 26 | −0.06 | 0.12 | 0.10 | 0 | 0 |
| QB (no change expected: build noise) | 24 | −0.02 | 0.12 | 0.13 | 4 | 0 |

Largest served movers: RB Gibbs 20.4 → 21.1, Croskey-Merritt 10.2 → 10.8, Hampton 12.1 → 12.6, Monangai
14.8 → 14.3, Hubbard 19.9 → 20.4, Irving 17.3 → 17.8. WR Lamb 17.5 → 19.1, D. Smith 10.4 → 11.8, Metcalf
9.2 → 10.4, Diggs 11.6 → 10.6, Adams 14.3 → 13.3. TE Warren 10.1 → 9.7, Kraft 8.3 → 7.9, Higbee 6.8 → 7.2.
WR's larger moves are mostly the refit, not the fix (Metcalf's `rz` and `gl` are 0 both ways).

Largest Base-model movers (the fix alone): RB Charbonnet 14.4 → 13.9 (`rz` 11.0 → 5.5, `gl` 6.0 → 1.5), Hubbard
20.1 → 20.6 (same `rz`, more weight), Irving 16.9 → 17.3, Etienne 11.4 → 11.8. WR Vele 6.8 → 6.2 (`gl` 4.0 → 1.0),
St. Brown 17.8 → 17.4, Pickens 13.5 → 13.1, Moore 12.7 → 13.1. TE Kincaid 9.8 → 9.4, Bowers 13.8 → 13.5
(`rz` 4.0 → 1.0). The after build served the Blend at all three positions with no fallback warning.

Follow-ups: full check after 4 graded weeks; the Blend's rolling-origin table on the rebuilt store; WR, where the
Base test was against the fix (changed rows z −1.3).
