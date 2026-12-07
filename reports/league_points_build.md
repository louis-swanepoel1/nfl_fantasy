# League points history: the build (phase 2)

Branch `claude/league-points`, 7 Dec 2026. Research and plan: `reports/research_league_points.md` (§5). Numbers:
`reports/league_points_build/full_check.json` (Base), `reports/league_points_build/blend_{RB,WR,TE}.json` (Blend).

## Verdict

**Adopt.** `own_model._game` now scores RB and WR games on the league's own `scoring_settings` (`model.total_points`:
return yards, 40+ plays, 200-yard bonuses, 2-pt, fumbles), TE stays on nflverse PPR, and WR adds `om_ret` (return
points a game, point-in-time). Full check, rows rebuilt from raw data, rolling origin 2021–26:

- **RB +1.01% (z 6.3), WR +1.68% (z 9.1)**, both 2-SE path, both win all six seasons, 2026 +1.67% / +2.31%.
- Returners (20+ return yards a game) RB +4.4% (z 5.2), WR +8.5% (z 8.2). QB, TE, K and DEF are identical, row for row.
- **WR now passes `switch_verdict`** (−0.38% → +1.31% vs the matrix, z 3.7, 5/6). RB still fails, but the gap halves
  (−2.16% → −1.12%).
- The Blend: served number RB +0.17% (z 2.7, 6/6), WR +0.08% (z 1.6, 6/6), TE level; returners RB +0.89% (z 2.9), WR +0.61% (z 2.8). Sound path, not 2-SE, as phase 1 found (RB +0.05%, WR +0.11%); one WR flag: bonus-heavy rows −0.09% (z −1.01).
- At merge the live Blend exports are refused by their `champion_version` until rebuilt ones are on main; this branch
  carries rebuilt W13 exports in `data/models/`. The training branch's stores must be pushed **after** the merge and
  before Tuesday's run; the training job refuses old stores loudly rather than mixing them (§4).

## 1. What changed

| Piece | Before | After |
|---|---|---|
| Game points in `History` (RB, WR) | nflverse `fantasy_points_ppr` | `model.total_points(row, scoring_settings)` (`own_model.league_points`); the switch is `LEAGUE_PTS = {"RB": True, "WR": True, "TE": False}` |
| TE, or no scoring given | PPR | PPR, exactly (tested) |
| `ntd` | from PPR | from the same points |
| Scoring source | – | live: `U.scoring` (Sleeper's `scoring_settings`) given to `History` at construction (`history_for`); offline: the cached league file (`fs_facts.league_scoring`), never hard-coded |
| WR input `om_ret` | – | return points a game: (Σ this season + 0.7 · Σ last season) / (games + 0.7 · last season's games + 1), games strictly before the row; label "Kick and punt return points a game" |
| `FIELDS_VERSION` | 13 | 14; rows are stamped (`om_fv`) and `ensure_fields` refills skill rows stamped otherwise, so cached `matrix_rows_*` from before the build are refilled, never mixed |
| Blend | `om_ret` would have entered L2/M1 as a new store column | `om_ret` is a champion-only input (`blend_model.CHAMPION_ONLY`): kept in the legacy block for the champion, dropped from the members' X (phase 1: the members gain nothing from it) |
| Walk-forward tag | `{extra, l2_penalty}` | adds `fields` (the champion's FIELDS_VERSION); `wf_input_problem` refuses a file or week fitted on another one |
| `bakeoff/champ.json.gz` | – | the matrices step (`data.champ_fields_ok`) and `train_weekly` (preflight and `run`) refuse one made under another FIELDS_VERSION |

`sources.PLAYER_COLS` already kept every column `total_points` reads; the offline column list is `own_model.HIST_COLS`
(= the old list + `_PTS_COLS`), used by `own_model_eval.history_from_cache` and `fsg/champ.py`. The feature store's
champion fold hash now includes the league scoring (`fsg/champ.scoring_hash`), so a scoring change refolds it.

## 2. Full check (Base model, rows rebuilt from raw data)

`scripts/dev/lpts/full_check.py`: the row cache dropped and rebuilt; "before" = the same rows with every `om_*` field
re-added by a History with no scoring (nflverse PPR, no `om_ret`); 54,946 rows, 31,502 graded.

**Controls.** Before walked twice: identical. After walked twice: identical. Before against the pre-build row cache
(FIELDS_VERSION 13, saved before the build): identical on every row, every field difference 0, so the "before" side
is exactly the code before. QB, K, DEF and TE: identical before and after (0 rows differ).

| Pos | Pooled (z) | MAE | W/T | 2021 .. 2026 % | Returners (z, n) | Bonus-heavy (z, n) | Verdict |
|---|---|---|---|---|---|---|---|
| RB | **+1.01% (6.26)** | 4.830 → 4.781 | 6/6 | +1.17 +0.29 +0.33 +0.58 +1.85 +1.67 | +4.42% (5.23, 978) | +0.56% (1.86, 719) | adopt, 2-SE |
| WR | **+1.68% (9.07)** | 4.869 → 4.787 | 6/6 | +2.29 +1.29 +1.41 +0.51 +2.30 +2.31 | +8.53% (8.20, 1540) | +0.60% (2.11, 2649) | adopt, 2-SE |
| TE | 0.00% | 3.767 | – | identical | – | – | unchanged (switch off) |
| QB, K, DEF | 0.00% | – | – | identical | – | – | unchanged |
| All | +0.82% (10.83) | 4.872 → 4.832 | 6/6 | +1.08 +0.53 +0.57 +0.30 +1.21 +1.19 | +6.95% (9.82) | +0.57% (2.57) | |

2026: RB +1.67% (z 3.1), WR +2.31% (z 3.5). Week by week (all skill rows), every 2026 week gains: +0.03% (W6) to
+3.72% (W11).

**WR, A then B** (phase 1's split):

| Step | Pooled (z) | W/T | 2026 | Returners | Path |
|---|---|---|---|---|---|
| A: the swap to league points | +1.29% (8.96) | 6/6 | +2.09% | +6.86% (10.1) | 2-SE |
| B: `om_ret` on top of A | +0.39% (3.51) | 6/6 | +0.22% (0.65) | +1.80% (3.16) | small win |

Phase 1's numbers reproduce: the swap carries most of it, and `om_ret` adds a real but smaller gain.
(Phase 1 reported RB returners +3.7% with seasons pooled equally; this table's subset is pooled over rows, n is the
same 978.)

**Event subsets** (own_views; z in brackets):

| Subset | RB | WR | TE |
|---|---|---|---|
| QB change | +2.43% (3.86), n 714 | +3.12% (3.98), n 1050 | 0 |
| A teammate out | +0.86% (2.86), n 1955 | +2.31% (7.05), n 3268 | 0 |
| Returners (after an absence) | +0.98% (1.38), n 701 | +0.15% (0.23), n 1202 | 0 |
| A new team | +1.66% (1.93), n 362 | +2.90% (3.56), n 638 | 0 |

**Player-season view.** Over-performers (top 10% of residuals, 160 player-seasons): late residual 6.06 → 5.79
(gain 0.26, z 2.9); their bias in games 1–4 falls 5.42 → 5.04. Under-performers: −1.75 → −1.58 (z 4.0); those whose
gap never halves 12 → 7.

**`switch_verdict`** (own_model vs the matrix's live design, before → after):

| Pos | Before | After |
|---|---|---|
| QB | pass +0.10% | pass +0.10% (unchanged) |
| RB | fail −2.16% (z −4.23, 1/6) | fail −1.12% (z −2.18, 3/6) |
| WR | fail −0.38% (z −1.23, 3/6) | **pass +1.31% (z 3.74, 5/6)** |
| TE | pass +1.18% | pass +1.18% (unchanged) |
| K | pass +0.06% | pass +0.06% |
| DEF | pass +0.21% | pass +0.21% |

`data/own_switch.json` keeps every position on; its WR `owner_override` note ("on by the owner's rule") is now stale:
WR passes on its own. That file is outside this build's brief, so it is left for the chief of staff.

**Live replay, Week 12** (`scripts/dev/lpts/replay.py 12`, `build_board --replay 12`, before = the same build with
the switch off, `om_ret` out and FIELDS_VERSION 13). Both replays serve own_model at RB/WR/TE (the Blend's exports are
refused in both: in-sample for Week 12 before, `champion_version` after), so this isolates the Base change. The live
numbers match the offline walk within about 0.2 points. My roster: Odunze 10.9 → 9.9, Smith 13.2 → 11.9, McConkey
9.5 → 8.9, Pickens 14.2 → 14.8, Etienne 8.5 → 8.8, Brown 16.1 → 16.2; TE, QB, K and DEF unchanged.

## 3. The Blend (RB/WR/TE served number)

`scripts/dev/lpts/blend_check.py`. Before: the training branch's walk-forward files (`origin/blend-train`, as
the live build serves them) on the matrix made before the build. After: the walk-forward files **rebuilt from
scratch** on the rebuilt matrix (league-scored `om_*` columns, `om_ret` in WR's legacy block, the FIELDS_VERSION 14
champion), served the way the live build serves them (champion lean by implied total; WR/TE's QB-change lean). Rows
matched by season, week and player; graded rows 2021–26; paired, SE by team-game, seasons pooled equally.

| Pos | Comparison | Pooled (z) | W/T | 2021 .. 2026 % | 2026 (z) | Returners (z) | Bonus-heavy (z) | Top 12 | Sound |
|---|---|---|---|---|---|---|---|---|---|
| RB | **served** | **+0.17% (2.7)** | 6/6 | +0.06 −0.01 +0.03 +0.11 +0.35 +0.44 | +0.44% (2.1) | +0.89% (2.9) | +0.19% (1.4) | +0.12% (1.3) | pass |
| RB | members, unleaned | +0.16% (2.8) | 6/6 | +0.06 +0.04 +0.02 +0.15 +0.27 +0.39 | +0.39% (2.1) | +0.89% (3.3) | +0.19% (1.5) | +0.14% | pass |
| RB | champion column | +0.99% (6.3) | 6/6 | +0.84 +0.37 +0.36 +0.51 +1.89 +1.80 | +1.80% (3.4) | +3.09% (3.1) | +0.62% (2.0) | +0.41% | – |
| WR | **served** | **+0.08% (1.6)** | 6/6 | +0.05 −0.01 +0.04 +0.11 +0.12 +0.20 | +0.20% (1.1) | +0.61% (2.8) | −0.09% (−1.01) | −0.06% (−0.5) | pass on pooled, 2026, returners* |
| WR | members, unleaned | +0.03% (0.7) | 6/6 | −0.03 −0.03 −0.00 +0.12 +0.01 +0.14 | +0.14% (0.8) | +0.36% (1.9) | −0.07% (−0.9) | −0.05% | pass |
| WR | champion column | +1.70% (9.4) | 6/6 | +2.14 +1.41 +1.33 +0.57 +2.39 +2.31 | +2.31% (3.6) | +7.79% (7.7) | +0.38% (1.4) | −0.26% | – |
| TE | served | +0.01% (1.1) | 5/6 | −0.00 +0.01 −0.01 +0.00 −0.02 +0.09 | +0.09% (1.6) | – | −0.00% (−0.9) | −0.00% | pass |
| TE | members, unleaned | 0.00% | – | identical | – | – | – | – | – |

Controls: before against itself is exactly 0 at every position. TE's members rebuilt from scratch are **identical**
to the branch's (TE's inputs don't change), so the rebuild itself adds no noise; RB and WR members move only through
their inputs. Rows moved more than 0.5 points: RB 355 of 7,717, WR 680 of 13,068, TE 4.

Against phase 1's B2 (RB +0.05% z 2.0; WR +0.11% z 2.2 on K3): RB comes out stronger (+0.17%: this build also
refits RB's M1 and H5 from scratch on the new columns, which phase 1 left at main's), WR a little weaker (+0.08%,
z 1.6), both 6/6 and positive on 2026 and on returners. As in phase 1, most of the Base gain is already in the Blend
(it reads the champion and the same raw columns), so the served number moves little.

\* WR flags: bonus-heavy rows −0.09% (z −1.01), a hair past the −1 bar; returners who start (top 24, a thin
group, no season SE) −1.5% served, +2.1% unleaned; phase 1 saw the same returner-starter flag (n 75, −1.2%). The
targeted rows the change is for (returners) gain +0.61% (z 2.8). The Blend change isn't a separate adoption: it is
the Base change, which passes the 2-SE path, carried through; I report the flag and don't treat it as blocking.

**Player effect (shadow challenger, never served).** Its priors were made on the old champion, so they had to be
re-run (`research_player_effect.py`, `banded`, `pack`; `test_challengers` refuses a prior of another champion). On
the league-scored champion the effect earns much less: WR pe30 +0.46% (z 4.3, small win) → −0.06% (z −0.6), RB
+0.38% (z 2.8) → +0.17% (z 1.3), both now worse on 2026; pe30_lt8 (WR) +0.13% (z 2.1) but worse on 2026.
League scoring explains part of what the per-player effect was catching (returners and big-play players).
`own_model.PLAYER_EFFECT` stays off everywhere, so no board number changes.

## 4. Training compatibility: what happens at merge, and the safe order

**Live builds after the merge.**
- `blend_live.load_models` compares each export's `champion_version` (a hash of FIELDS_VERSION, FEATURES[pos], ...)
  with the code's. The exports on main before this branch were made for FIELDS_VERSION 13, so without new exports
  every Blend position falls back to own_model and the page says "RB/WR/TE numbers use the earlier model this
  build…". This branch therefore commits **rebuilt W13 exports** to `data/models/blend_{RB,WR,TE}/` (new
  `champion_version`, made by `train_weekly.py _step current 2026 12` and passed by `_step verify`).
- `train_weekly.overlay` takes the training branch's export only when it is as of a **later** week; a tie keeps
  main's. Until Tuesday's run the branch holds old W13 exports, so main's new W13 exports stay (and an old one would
  be refused by `check_export` anyway).
- Current-season `matrix_rows_<s>_<w>.json` cached before the merge carry no `om_fv` stamp (or 13), so
  `ensure_fields` refills their skill rows on the first build: the history is never mixed.
- The feature store's champion fold hash changes (code + scoring), so CI's legacy group is refolded on the next
  store step.

**Training after the merge, if the stores were not pushed.** The Tuesday job (`train_blend.yml`, 13:17 UTC) restores
the branch's stores, then:
- the preflight raises on `bakeoff/champ.json.gz` (`check_champ_fields`: fields_version 13, now 14), and `ready`
  refuses the walk-forward files (`wf_input_problem`: "fitted on the champion's fields version 13 …");
- nothing is committed (the commit step runs only on success); live builds keep main's W13 exports.

Without these guards the job would have extended the old walk-forward files (fitted on PPR `om_*` columns and the
FIELDS_VERSION 13 champion) with new-version weeks and an old `champ.json.gz` column beside new columns: a silent mix.
The `FIELDS_VERSION` bump alone does not trip the old preflight or loader; the guards are what stops it.

**Pushing the stores before the merge is unsafe:** main's code doesn't read the `fields` tag, so it would extend the
new files with old-version rows.

**Safe order.**
1. Merge this branch into `main` (code, tests, rebuilt W13 exports in `data/models/`, refreshed player-effect pack).
2. Push the rebuilt stores to `blend-train`, before Tuesday 8 Dec 13:17 UTC. The branch tree is ready in this
   worktree's `.cache/lpts/bt_new/` (made by `train_weekly.py save-store`; same files as `origin/blend-train`, with
   `bakeoff/champ.json.gz`, `fstore/bm_*`, `fstore/lb_2026`, `wf/{RB,WR,TE}.json.gz` and `models/` changed):
   ```
   git fetch origin blend-train
   git worktree add /tmp/bt origin/blend-train
   cp -r .claude/worktrees/lpts/.cache/lpts/bt_new/. /tmp/bt/
   cd /tmp/bt && git add -A && git commit -m "Stores rebuilt for own_model FIELDS_VERSION 14 (league points)" && git push origin HEAD:blend-train
   ```
   (Equivalent: `python scripts/dev/train_weekly.py save-store /tmp/bt` from this worktree.)
3. Tuesday's run then extends W13 into the walk-forward files and fits W14 exports. If step 2 is late, the run fails
   loudly; Wednesday's 13:17 retry picks it up once the stores are pushed. A manual run:
   `gh workflow run train_blend.yml` (or the Actions tab).

## 5. Stores prepared (not pushed)

Rebuilt in this worktree (`scripts/dev/lpts/rebuild_blend.sh .cache/lpts/bt_old 2026 12`, where `bt_old` is
`git archive origin/blend-train`):

| Store | Path (this worktree) | Branch path |
|---|---|---|
| Champion walk-forward numbers (FIELDS_VERSION 14) | `.cache/bakeoff/champ.json.gz` | `bakeoff/champ.json.gz` |
| Feature store labels and benchmarks | `.cache/fstore/lb_*.jsonl.gz`, `.cache/fstore/bm_*.jsonl.gz` | `fstore/` |
| Walk-forward files, rebuilt from scratch | `.cache/blend/wf/{RB,WR,TE}.json.gz` (built in `.cache/lpts/wf_new/`) | `wf/` |
| RB family picks | `.cache/bakeoff/E3/RB_2026_final.npz` (the branch's, unchanged) | `bakeoff/E3/` |
| Exports as of W13 | `data/models/blend_{RB,WR,TE}/` (committed here) | `models/` |
| The whole branch tree, ready | `.cache/lpts/bt_new/` | – |

Commands, in order (venv: numpy, scikit-learn, LightGBM; `OMP_NUM_THREADS=1 PYTHONHASHSEED=0`):
```
git archive origin/blend-train | tar -x -C .cache/lpts/bt_old
.cache/venv/bin/python scripts/dev/train_weekly.py restore-store .cache/lpts/bt_old
.cache/venv/bin/python scripts/dev/bakeoff/setup_champ.py
.cache/venv/bin/python scripts/dev/train_weekly.py _step store 2026 12      # then labels, matrices
.cache/venv/bin/python scripts/dev/blendfix/rebuild_wf.py WR .cache/blend/mat .cache/lpts/wf_new .cache/lpts/bt_old/wf/WR.json.gz 2026 12   # and TE
.cache/venv/bin/python scripts/dev/blendrb/rebuild_rb.py .cache/blend/mat .cache/lpts/wf_new .cache/lpts/bt_old/wf/RB.json.gz 2026 12
cp .cache/lpts/wf_new/{RB,WR,TE}.json.gz .cache/blend/wf/
.cache/venv/bin/python scripts/dev/train_weekly.py _step current 2026 12
.cache/venv/bin/python scripts/dev/train_weekly.py _step verify 2026 12
.cache/venv/bin/python scripts/dev/train_weekly.py save-store .cache/lpts/bt_new
```

**Limitations.**
- RB's members without an exporter in the rebuild (A3, H3, L5) keep their stale series in the RB file; they carry no
  weight in the shipped recipe.
- RB's champion column at 2020 W3 holds absurd values before and after (a degenerate first-week fit); 2020 is outside
  the fitted targets (2021+), so it is never used.
- The store step rebuilt every feature group, not only the legacy one, so columns from live-scraped sources (the
  participation feed 404s here) can drift slightly from the branch's copies.

## 6. Tests

New `tests/test_league_points.py` (in `OFFLINE_TESTS`):
- scoring is read from the settings: a changed weight changes the points, and `history_for` reads `U.scoring`;
- with the switch on, nflverse's PPR number is never read: **putting hard-coded PPR back fails 4 tests** (checked);
- with the switch off, or no scoring, `_game` reproduces PPR exactly; TE stays PPR;
- `om_ret` excludes the week itself, weights last season at 0.7, needs scoring, is registered (WR only);
- the offline column list covers every column `total_points` reads;
- cached rows of another FIELDS_VERSION are refilled;
- `om_ret` is a champion-only Blend input; `check_champ_fields` refuses champion numbers of another version.

Edited: `test_own_model` (fixtures stamped), `test_fs_champ` (version 14, league scoring fixture),
`test_blend_derived` (fields tag; another champion's file refused), `test_train_workflow`, `test_blend_extra_train`,
`test_blendrb_rebuild`.

**Gate:** `python scripts/dev/gate.py --no-numpy`: 2,488 tests, OK (67 skipped), network blocked, numpy hidden. The feature store's numpy suites (TRAIN_TESTS, venv): 142 tests, OK.

## 7. Files changed

- `scripts/own_model.py`, `scripts/own_model_eval.py`, `scripts/fsg/champ.py`, `scripts/blend_model.py`,
  `scripts/dev/bakeoff/data.py`, `scripts/dev/train_weekly.py`, `scripts/dev/blendrb/rebuild_rb.py`
- `.github/workflows/board.yml` (OFFLINE_TESTS: `tests.test_league_points`)
- `scripts/dev/lpts/full_check.py`, `replay.py`, `rebuild_blend.sh`, `blend_check.py`
- `data/models/blend_{RB,WR,TE}/` (W13 exports, new champion_version), `data/training/player_effect.json.gz`
  (repacked on the new champion), `reports/research_player_effect.json`, `reports/research_player_effect_banded.json`
  (the shadow challengers' priors, re-run on the new champion)
- tests listed in §6, `tests/fixtures/fs_champ/sleeper_league_1313900125680054272.json`
- `reports/league_points_build.md`, `reports/league_points_build/`

No page string is needed: `om_ret`'s factor label comes from `own_model.LABELS`.
