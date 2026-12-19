# Rain input switched on at WR and TE: the build (19 Dec 2026)

> **Resume note.** Everything in the brief is done and committed on `claude/rain-blend`; nothing is pushed.
> Left for the chief of staff: review, the PR, and after the merge the blend-train push and training run below.
> The rebuilt stores are in this worktree's private `.cache` (a real folder, not the shared one): do not delete
> the worktree before the push.

Owner, 16 Dec 2026: "rain is much more relevant. It makes it much harder to catch the ball." Option card, 19 Dec:
"Build switch-on now (Recommended)". Research: `reports/research_rain_blend.md`.

## Results first

Full check: the Blend's stores rebuilt twice from the same raw files by the training job's own code (weekly
refits), the switch off and on; served numbers compared row by row, rolling origin 2021-26, SEs clustered by
team-game (`scripts/dev/rainx/fullcheck.py score`). Top rows: our top 24 WR / 12 TE of the week. Close calls: two
of the week's top 48 WR / 24 TE within 2 points.

| | WR | TE |
|---|---|---|
| Miss, all rows | 4.4451 → 4.4439, **+0.03%** (z 1.5, 13,331 rows) | 2.9422 → 2.9422, **+0.00%** (z 0.0, 7,984 rows) |
| Seasons 2021..2026 (%) | +0.16 +0.03 −0.03 −0.02 −0.00 +0.01 (3 of 6) | −0.04 +0.03 +0.04 −0.03 −0.01 +0.01 (3 of 6) |
| 2026 | +0.01% (z 0.4) | +0.01% (z 0.4) |
| Rows in 1+ mm | **+0.81%** (z 1.7, 423 rows) | +0.13% (z 0.4, 262 rows) |
| Any rain (0.1+ mm) | +0.20% (z 1.5, 1,675 rows) | +0.04% (z 0.5, 989 rows) |
| Top rows, any weather | +0.09% (z 2.7, 2,352 rows) | +0.00% (z 0.2, 1,176 rows) |
| Top rows in 1+ mm | **+2.65%** (z 2.5, 65 rows) | 36 rows, too few to score |
| Close calls picked right, all | 53.83% → 53.88% (43,039 pairs) | 54.50% → 54.49% (12,669 pairs) |
| Close calls, one player in 1+ mm | **53.01% → 53.69%** (2,342 pairs) | 54.34% → 54.34% (783 pairs) |
| Move on a 1+ mm row | −0.32 points, −0.54 on top rows | −0.10, −0.20 on top rows |
| 1+ mm rows above the number | 45.6% → 47.3% | 39.3% → 40.8% |
| `protocol.verdict` (registered primary) | **sound path** | **sound path** |
| Clearly harmful (pooled or 1+ mm z < −2) | no | no |

- **Verdict: on at both.** WR matches the research (+0.03%, 1+ mm rows +0.9%); TE is level and rides along. Neither
  is near the "clearly worse" bar.
- **RB:** its matrix is identical off and on, array for array (and byte for byte after a second build); it has no
  rain input, no flag column, and `train_blend.H5_COLS_SHA` is unchanged (the pooled member fitted and loaded).
  **But the rebuilt RB file is not the published version 17 file with a new tag:** see "RB" below.
- **Two faults found by the check and fixed:** (1) with `rain_mm` dropped from the matrix, the job's scorer made
  every rain input from a missing field, so the first rebuild had no rain effect at all (WR +0.003%); the flag is
  now kept beside the matrix and a matrix without it is refused. (2) The live Week 15 build sent WR back to the
  Base model: next week's rain inputs are null by design and the column guard read a null share of 1.00; next
  week's guard no longer reads their nulls.

## This week (live Week 15 builds, off exports against on, same hour)

One game has 1+ mm forecast at kickoff: MIA at GB, 1.1 mm. All three positions are served by the Blend in both
builds, no fallback. RB: no number moves. WR: 6 of 214 move 0.2+; TE: none (largest 0.15).

| Player | Off | On | Move |
|---|---|---|---|
| Matthew Golden (GB, WR) | 15.71 | 15.31 | −0.40 |
| Christian Watson (GB, WR) | 14.34 | 13.95 | −0.39 |
| Caleb Douglas (MIA, WR) | 8.58 | 8.23 | −0.35 |
| Jayden Reed (GB, WR) | 2.22 | 1.95 | −0.27 |
| Malik Washington (MIA, WR) | 4.75 | 4.51 | −0.24 |
| Chris Bell (MIA, WR) | 5.73 | 5.51 | −0.22 |
| Greg Dulcich (MIA, TE) | 5.61 | 5.46 | −0.15 |
| Tucker Kraft (GB, TE) | 4.96 | 4.82 | −0.14 |

Every other row moves under 0.15 (the refit's noise: mean |move| WR 0.03, TE 0.01). Both builds warn that Next Gen
Stats and QBR stop at Week 13 in this cache (as in `reports/wr_fix.md`).

## What was built

1. `blend_model.RAIN_X_POS = ("WR", "TE")`; `FLAG_ONLY` names `rain_mm` at those positions.
2. `rain_mm` is stored by the feature store at WR and TE only (`fsg/champ.STORED`), taken out of the matrix's
   member columns after the derived inputs are made (`dev/bakeoff/data.drop_flag_only`) and kept beside it
   (`flags`, `flag_names`) for the job's scorer rows (`train_blend.hist_rows`). No member, export column or
   guard profile holds raw rain. WR's matrix: 1,742 → 1,744 columns (`rn1t_x`, `rn1_x`), every shared column equal.
3. History rows are joined to `game_wx.rain_at` by game (`Champion.rain`), whatever a cached row says;
   `rain_at` reads the committed history, then a build's archive fill; `matrix.PACK_KEYS` gains `rain_mm`;
   `FIELDS_VERSION` 18; `blend_live.FAST_STATE_VERSION` 2. The training job's refresh fills the archive for
   games 6+ days old (`train_weekly.refresh_weather`, never fatal).
4. Next week's and the neutral game's rows read no rain (`blend_live.no_rain`, `rain_cols`).
5. Each build records the kickoff-hour forecast it served per game in the ledger's signals (`wx`: fetched,
   rain, wind, temperature; a line when the forecast changes; never one fetched after kickoff;
   `game_wx.served_forecasts`, `ledger.update_signals`, `wx_forecast_before`). A game to come with no forecast is
   named in the build log and in `wx_missing`, not on the page.

Fitted effect in the Week 15 exports, per unit in 1+ mm: WR −0.087 a target, −0.108 a point of level; TE +0.101 a
target, −0.163 a point of level.

## RB (for the reviewer)

Against the published version 17 file (blend-train 7b64861), RB's rebuilt members are equal except Week 14 (refit
here by the job's extend, as in the version 17 round) and about 10 rows of 2026, but the recipe series E3, E6 and
R3 differ in every season (up to 1.6 points on a row). Traced as far as: the champion's walk-forward numbers at RB
(`champ.json.gz`, `bm_*`) differ from the published ones in most rows (mean 0.07), while WR's and TE's are equal;
`own_model`, `matrix` and the packed rows have not changed on main since that round. Cause not established (the
version 17 round rebuilt RB once with its share fix on, then off). Accuracy is level: E3 +0.008%, R3 −0.006%,
E6 −0.001% (7,876 rows). The two rebuilds here agree with each other exactly.

**Cause (review, 19 Dec): the published version 17 RB stores carry the share fix at RB, which main has off.**
`own_model_eval.augmented_rows` caches the champion's rows in `.cache/own_model_rows.json.gz` keyed on row counts,
`NEW_FIELDS` and `FIELDS_VERSION` only. In the version 17 round that file was written at 23:29 UTC on 16 Dec with
`PART_POS = ("RB", "WR", "TE")` (a919b54); RB was switched off (f6d8ca7), but the champion walk at 23:49 read the
cached rows under the same key, so the published `champ.json.gz` and `bm_*` (identical to that worktree's cache) hold
RB rows with the RB share reading. Comparing the two row caches: only RB rows differ (9,553 of 11,608), in exactly the
share fields (`om_tsh`, `om_xtgt`, `om_xpts*`, `om_opp_x_imp`); QB, WR, TE, K and DEF are equal. Version 18 changed the
key, so this branch's rebuild is the first with RB really off: **its RB stores are the correct ones and pushing them
fixes the published files.** The cache key now also holds a hash of `own_model.py`, `news.py` and `status.py`
(review fix), so a switch flipped at the same version rebuilds the rows.

## After the merge: what goes to blend-train, in order

The weekly job runs Tuesday 22 Dec at 15:17 SAST and stops at preflight on version 17 stores (Wednesday's run is
the catch-up). Merge first, then push; aim to have both done by Tuesday midday SAST. Until the push the board is
fine: main's `data/models` (as of Week 15, version 18) serve, and one missed weekly fit is allowed.

1. Merge `claude/rain-blend` to main. Never push stores before it (main's code would extend them on the old inputs).
2. From this worktree: `python3 scripts/dev/train_weekly.py save-store <a checkout of origin/blend-train>`,
   commit there, `git push origin HEAD:blend-train`. It copies, from `.cache` and `data/models`:
   `bakeoff/champ.json.gz`, `bakeoff/E3/RB_2026_final.npz`, `fstore/bm_2020..2026.jsonl.gz`,
   `fstore/lb_2020..2026.jsonl.gz`, `facts/defrates_pbp_*.json`, `wf/RB.json.gz`, `wf/WR.json.gz`,
   `wf/TE.json.gz`, `models/blend_RB|WR|TE/`. If blend-train has moved, commit the same tree on its new tip.
3. Dispatch `train_blend.yml` once with `force: true` for Week 14: it refreshes (these stores were built without
   a refresh; Next Gen Stats and QBR stop at Week 13 here), fills Week 14's rain from the archive (12 games the
   committed history lacks, so their rows read the fill today), rewrites the 2026 store parts and the exports.
4. Tuesday's run then extends Week 15.

## Tests

`tests/test_rain_switch.py` (25; run in the deploy gate through `tests/test_blend_lean.py`, `board.yml`
untouched) and `tests/test_rain_x.py`: the switch per position, the flag-only column (stored at WR and TE, never
RB, never a member or export column), the job's rows carrying the flag and a matrix without it refused, next week
and the neutral game without rain, next week's guard, the forecast log (dated, point-in-time, missing games, the
build's log line), the archive fallback, version 17 files and an older fast state refused. 17 deliberate breaks
on a scratch copy, each failing a test. Pinned expectations updated in `test_blend_derived`,
`test_blend_event_rate`, `test_fs_champ`, `test_own_model`; the player-effect pack re-run for version 18.
Gate (`scripts/dev/gate.py --no-numpy`): 3,382 tests, OK, 86 skipped (run before the guard fix; the rain and
blend-live modules re-run after it). `docs_check.py --base origin/main`: 0 missing.

## Open

- Forecast against as-played rain by lead time: the log starts now; too few games to size it.
- The last graded week reads the fill at the Tuesday job (the archive is about 6 days behind).
- Full check after 4 graded weeks: 1+ mm rows, lead receivers, Thursday against Sunday builds.

## Full check, raw output (`fullcheck.py score`, off against on, weekly refits, 19 Dec)

```

### WR: rows 13331, 1+ mm rows 423, top rows in 1+ mm 65
miss, all rows: 4.4451 -> 4.4439, +0.025% (z +1.52); won/tied 3/6; seasons +0.16 +0.03 -0.03 -0.02 -0.00 +0.01; 2026 +0.01% (z +0.4)
1+ mm rows: +0.81% (z +1.7, n 423); any rain 0.1+: +0.20% (z +1.5, n 1675); top rows: +0.09% (z +2.7, n 2352); top rows in 1+ mm: +2.65% (z +2.5, n 65)
the member alone (L2, weekly refits): +0.02% (z +0.4, n 13331)
close calls picked right: 53.83% -> 53.88% (43039 pairs); one player in 1+ mm: 53.01% -> 53.69% (2342 pairs)
moves on 1+ mm rows: mean -0.317, top rows -0.541; share of 1+ mm rows above the number 45.6% -> 47.3%; largest move on an indoor row 0.206; mean |move| off rain rows 0.0166
protocol.verdict: sound; clearly harmful (pooled or 1+ mm rows z < -2): False

### TE: rows 7984, 1+ mm rows 262, top rows in 1+ mm 36
miss, all rows: 2.9422 -> 2.9422, +0.000% (z +0.03); won/tied 3/6; seasons -0.04 +0.03 +0.04 -0.03 -0.01 +0.01; 2026 +0.01% (z +0.4)
1+ mm rows: +0.13% (z +0.4, n 262); any rain 0.1+: +0.04% (z +0.5, n 989); top rows: +0.00% (z +0.2, n 1176); top rows in 1+ mm: n/a
the member alone (L2, weekly refits): -0.00% (z -0.1, n 7984)
close calls picked right: 54.50% -> 54.49% (12669 pairs); one player in 1+ mm: 54.34% -> 54.34% (783 pairs)
moves on 1+ mm rows: mean -0.096, top rows -0.195; share of 1+ mm rows above the number 39.3% -> 40.8%; largest move on an indoor row 0.086; mean |move| off rain rows 0.0083
protocol.verdict: sound; clearly harmful (pooled or 1+ mm rows z < -2): False

```
