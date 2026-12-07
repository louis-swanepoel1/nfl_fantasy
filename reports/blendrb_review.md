# Blend RB round: independent review (7 Dec 2026)

Branch `claude/blend-rb`, commits 007dfa6..ad00157 on PR 66's head 231b9f8. Builder's report: `reports/blendrb_round.md`.
I reviewed and re-ran checks only; I changed no code. Scratch scripts are in `scripts/dev/blendrb/review/`.

**Verdict: merge-ready after the listed fixes.** There are no blockers. The two should-fix items are process items for
the store hand-off and a latent guard risk; neither changes this week's or next week's numbers.

## What I re-ran

| Check | How | Result |
|---|---|---|
| The old matrix vs the new matrix | `review/mat_cmp.py` | Same rows, y, keys and all 1,805 shared columns (NaN-aware). The new matrix only appends the 6 derived columns, each equal to `data.add_derived` on the old matrix |
| Control: the old matrix reproduces the old file | `rebuild_rb.py --control` 2022 W6 and 2024 W5; `review/control2.py` 2025 W9 and 2026 W12 | Largest difference 5.9e-13; 2026 W12 exactly 0. H1 is absent from the old file at W12 because `extend` doesn't write it |
| Point in time | `review/control2.py` on the **finished** rebuilt file, at 2023 W10 and 2026 W12 | Exactly 0 on every refitted and recipe series. During the rebuild, the later weeks still held the old L2/L3 numbers; after it, they hold the new ones. The same result both times means no week reads later weeks. `_write_store` clears `I._wf`, so A4 reads the freshly rebuilt L2 |
| Kept members | wf3 vs the old file | M1, H5, R3m, champ, A3, H3, L5 and E4 differ by 0. Exactly-equal refitted rows are floor-0 values or L3 blocks where the derived columns were zeroed (no stale old values left) |
| Export parity | `export_rb.py 2026 13` into scratch | L2, A4, L3, M1, H5, R3m and champ are byte-identical to `data/models/blend_RB/`. export.json differs only in `registry_hash` (N2) |
| `extend` (the weekly job's path) vs the rebuild tool | `review/extend_parity.py`: `train_blend.extend RB 2026 12 --force` on a copy of wf3 | Difference 0.0 on all 11 series; the week is tagged with RB's inputs; `wf_input_problem` is None; no guard warnings |
| Final evaluation | `final_eval_rb.py` | Reproduced exactly (table below) |
| H5 pin | `h5_columns` on the mat3 matrices | 1,634 columns, sha 08d52cfe79d6bca5 = `H5_COLS_SHA` |
| WR/TE exports, RB M1/H5/R3m/champ | `git diff 231b9f8 HEAD` | Unchanged |
| Saved-state live run | `rankdrift_check.py --season 2026 --week 13` | RB 108 rows (E3 77, R3 31), full vs fast 0 differ, no warnings, no kicked-off moves. WR 182 and TE 104 rows: 0 differ |
| Next week and `snap_pending` | the builder's `live_pair.json` (live build) | RB next week E6 on 124 rows; 70 of 128 rows marked `snap_pending`; next-week column guard checked 20 columns, 0 trips |
| Preflight on the store (bt 868ff03, scratch copy) | `train_weekly.py preflight` | Before the replacement: refused, naming `rebuild_rb.py`. After replacing wf/RB and models/blend_RB: W12 todo=false, W13 todo=true |
| Gate | `python3 scripts/dev/gate.py --no-numpy` | 2,394 tests OK (62 skipped) |
| Docs | `python3 scripts/dev/docs_check.py` | missing lines and tokens: 0 |

### Final number (re-run, adopted vs PR 66's served RB, 7,717 rows, SE clustered by team-game)

| | Pooled | 2026 | Seasons won/tied | Gap rows | Gap starters | Sound |
|---|---|---|---|---|---|---|
| control | 0.00% (z 0.0) | 0.00% (z 0.0) | 6/6 | 0 | 0 | pass |
| any gap | −0.003% (z −0.7) | −0.006% (z −0.7) | 6/6 | +0.01% (z 0.9) | +0.00% (z 0.0) | pass |
| listed | | | | +0.01% (z 0.5) | −0.02% | pass |
| QB change | | | | +0.01% (z 0.6) | −0.05% (z −0.4) | pass |
| wind 15+ | | | | +0.03% (z 1.4) | +0.07% (z 1.1) | pass |

Served move: mean −0.002, SD 0.018, largest 0.21. Leftover on wind-15+ starters: −3.13 → −3.11 (z −3.3).

### Mutation tests (scratch copy; 4 suites, with numpy)

| Rule broken | Fails a test? |
|---|---|
| wind threshold 15 → 14 | yes (2) |
| a form's level field (rqdt_x reads carries) | yes (3) |
| RB's L2 penalty removed | yes (4) |
| derived inputs put into M1 | yes (4) |
| `_null_base` reads every row | yes (5) |
| `_null_base` also requires the level field | yes (3) |
| `rebuild_tool` returns the WR/TE tool | yes (1) |
| `h5_columns` stops excluding the extra inputs | yes (1) |
| neutral-game rule removed | yes (5) |
| `rebuild_rb.py` stops tagging weeks with inputs | **no**, but preflight and `check_inputs` refuse the result loudly (N3) |

## The evaluation

- **Order of registration and scoring.** Commit times against the mtimes of the result files: the candidates were
  registered at 04:47:31 and the first lean results came after (04:47:48). The L3 addendum was committed at 05:04:28;
  the L3 logs end at 05:05–05:07 (each takes about a minute). The per-gap choices were committed at 05:22:58, after
  the wired tables (05:22:26) they were picked from, as registered; combo_RB ran about 05:23:00–05:24:01. combo_RB2
  was registered at 05:24:20 and ran about 05:24:22–05:24:57. The order holds.
- **Identical rows** (`base_mask & ~isnan(new)`, 7,717 rows); **control exactly 0**; **SE clustered by team-game**
  (`data.Mat.cluster` = season-week-game). Confirmed.
- **combo_RB2 was a second look, but a harmless one.** The registered rule did not say what to do if the combined form
  failed, and c_cr's better 2026 result (z −0.6 vs c_crf's −0.95) was already known when combo_RB2 was registered.
  So it picked the form already seen to be better. It changes nothing, though:
  - combo_RB (−0.014%, z −1.01 on 2026) already met the registered "level" clause (every effect within ±0.02%, no
    meaningful z below −1.5). Under the facts rule it was adoptable as it stood.
  - The per-gap choice of c_crf over c_cr rested on a pooled difference of 0.0005%, which is noise.
  - The report should call combo_RB2 a second look, not a pre-registration (N4).
- **Does the shipped number meet the sound path, and is "level, facts-rule adoption" honest?**
  - By the letter, it passes: pooled z −0.7, 2026 z −0.7, the gaps' rows z +0.9 and the gaps' starters z 0.0, all at
    or above −1.
  - In substance, only wind is a measured gap (z −3.4), and the adopted wind form does not close it. The listing gap
    (z −1.0) and the QB-change gap at RB (+1.04, z 0.9) are not measured effects.
  - So "level, kept under the facts rule (the events are facts), gaps not closed" is the honest description, and it
    is what the report, CLAUDE.md and BACKLOG say. The served number barely moves (35 of 7,717 rows move by more than
    0.1).
  - The worst event subset is the top 10% of player-seasons (under-projected): −0.02% (z −1.4). It is not a sound-path
    criterion, but the report shows it and it is worth keeping an eye on.

## Should-fix

**S1. The rebuilt RB file exists only in a shared, symlinked cache.** `.cache/blend/rb/wf3/RB.json.gz` (sha256
02a7e078…c07f) lives in `.cache`, which links to `worktrees/delivery/.cache`. It isn't committed anywhere, local
`blend-train` included.
- If main merges before the store takes this file and the export, Tuesday's job fails at preflight (loud, checked).
  The live build then serves the W13 export with a "fitted N weeks ago" note from W14 on.
- If the cache is cleaned first, the 16-minute rebuild has to be redone.
- Fix: commit wf3/RB.json.gz and `data/models/blend_RB/` to `blend-train` in the same round as the merge, and record
  the sha in `reports/blendrb_round.md`.

**S2. Event-shaped derived columns would trip the per-column guard if they ever become influential.**
- The trigger: `train_blend.influential` (train_blend.py:1063–1067) adds every INPUT_EXTRA column whose influence is
  0.02 or more to `guards.columns`.
- At W13, RB's guard holds `rqbdc_x` and `rqbdt_x` (the `later` recipe). I replayed `blend_live.column_guard` on
  2022–26 history, each week against the profile of its 8 weeks before (`review/colguard_replay.py`). Over 74 weeks,
  those two columns trip 0 times. The other four would trip often:

  | Column | Trips (of 74 weeks) |
  |---|---|
  | `rqdc_x` | 7 |
  | `rqdt_x` | 8 |
  | `rqswt_x` | 41 |
  | `rw15i_x` | 49 |

- Why: a sparse event column's mean |x| and within-week SD swing with how many events a week has. One example:
  2022 W3, "mean |x| 0 vs 0.04225".
- `rw15i_x` sits on the freer λ/100 penalty, and its guard-week profile is currently all zeros (no wind 15+ in the 8
  weeks). As windy weeks enter, a weekly refit can push its influence past 0.02. Then any calm week trips the column
  guard and RB falls back to own_model.
- The same latent risk applies to WR's `qd_x`, `qsw_x` and `w15_x` (none is influential today).
- Fix (a test plus one rule): skip the scale and spread tests, or the whole column guard, for derived columns whose
  event field is live-different or sparse, leaving the input guard's null rule. Add an offline test that replays one
  calm week against a windy profile.

## Nits

- **N1.** `rebuild_rb.py:142`: `--control` crashes with `ValueError: max() iterable argument is empty` on a week where
  a refitted series is missing from the old file (2026 W12, no H1). Use `default=` or skip the series.
  `review/control2.py` shows the fixed form.
- **N2.** The committed `data/models/blend_RB/export.json` has `registry_hash` 6a74995720014d39. A fresh fit at HEAD
  gives 528864f9b9bd47f0, and every member file is byte-identical to it.
  - So the export was written from a tree or cache state that differs from HEAD in something `fs_live.registry_hash`
    reads; I didn't find the cause.
  - The only effect is `registry_changed` in the build summary. WR and TE carry 22dd28912ce1cdae, so they already
    differ too.
- **N3.** No test covers `rebuild_rb.py` itself. Dropping its per-week `inputs` tag passes the tests, though preflight
  and `check_inputs` refuse the resulting file. A small synthetic test of the week entry's fields would close this.
- **N4.** The report's "Known limit" says that A3/H3/L5 reach the current stack "only through the shift constants".
  They also reach it through the R3m fill on 14 unranked 2022–24 rows inside the last 6,000 stack rows. That is
  negligible, but the sentence should say so. Also describe combo_RB2 as a second look (see above).
- **N5.** `rw15i_x`'s level is `implied`, which is live-different. A row with a wind reading but no line (a game off
  the board) gets `rw15i_x` missing: it takes the training fill (about the mean, a small "windy" amount) and counts
  toward the input guard's null share (bar 0.6). The tests pin this behaviour (mutation above). It has no practical
  effect today.

## Points confirmed with no defect

- **Point in time and correctness of `rebuild_rb.py`:**
  - Each week's fit uses `M.before(s, w)` (block members `fw_of(w)`).
  - A4's Bühlmann bands use seasons before s, and its state uses earlier weeks of seasons s−1 and s, from the rebuilt
    L2.
  - The recipes use earlier rows only. The grid choices are the frozen old ones (chosen without the derived inputs,
    which is conservative).
  - An interrupted run leaves weeks without the tag, so the file is refused.
- **Keeping M1/H5/champ/R3m is valid:**
  - M1 drops INPUT_EXTRA, which is exactly the old column set (the export's M1.json is byte-identical).
  - H5's shared set excludes RB-only names (pin unchanged).
  - champ and R3m read no matrix column.
- **The 2021–24 limit is harmless:** 2025–26 families (L3, A4, H1/H5, M1) are all refitted or kept members. The old
  A3/H3/L5 numbers reach 2025–26 only through the shift medians and the 14 fill rows (N4).
- **Live safety:**
  - Neutral rows give None for every RB derived input.
  - `_null_base` excuses the unread report and wind, while the QB-change columns are read on every row.
  - `check_export_inputs`, `check_inputs` and the matrices step all refuse an old-style RB export, file or matrix.
  - own_model's code is untouched (the diff touches only blend_model, train_blend and train_weekly). No
    player-specific code.
- **Training job:**
  - With the two replacements, preflight passes and `extend` writes RB weeks identical to the rebuild tool's, tagged.
  - Without them, preflight fails loudly, naming the RB tool.
  - Main's code with the new store is also refused (main wants `[]`, the file carries six names). Neither order of
    merging and storing trains RB wrong silently.
- **Docs:** CLAUDE.md's RB sentence matches the numbers (−0.003%, z −0.7; |effect| ≤ 0.07%; wind starters −3.1) and
  doesn't overstate them. The old line is archived in `rules_detail.md`.

## Review of the review fixes (7 Dec 2026, commits 1321951..b2d1e50)

**Verdict: ready after one small fix (R1).** Nothing here can move a served number by 0.5 points today.

**What I re-ran**
- Old vs new `column_guard`, every 2022–26 week from Week 3 (74 a position), with the profile of the 8 weeks before. It covered every column the RB, WR and TE exports guard today plus every derived input. Non-derived columns: **0 decisions differ**. The derived inputs differ only on the clean false trips the fix removes (RB `rqswt_x` 41, `rw15i_x` 49, `rqdt_x` 8, `rqdc_x` 7; WR 43/50/4; TE 12/52). Today's guarded derived inputs, RB `rqbdc_x` and `rqbdt_x`, are dense in all 74 weeks, so clean decisions there are identical. `colguard_replay.py` reproduces the round's table.
- Matching is by the registry only (`BM.DERIVED_X[pos].get(c)`), never by prefix or suffix. `_null_base`, `_pending_rows` and the old-profile fallback are unchanged; their tests still bite.
- Mutations of the rule, each failing `test_blend_derived`:
  - rule removed: 38 of 39 fail;
  - `DERIVED_WIDEN` 10: 13 fail;
  - `DERIVED_MIN_EVENTS` 1000: 15 fail;
  - `COL_INSIDE` 0: 13 fail;
  - never dense: 1 fails (the dense test).
- `gate.py --no-numpy`: 2404 tests OK (65 skipped).
- `rankdrift_check --season 2026 --week 13`: RB, WR and TE all differ 0, with no warnings or fallback (everything served).
- `tests.test_blendrb_rebuild`: 3 OK.
- The saved state (`live_cache/blend_live_2026_13.json`) holds no store columns in `x`, so the guards can't be replayed on it. The history replay above stands in for it.

**Broken derived columns: which are caught**

Trips over 74 weeks, new rule / old rule. A flag stuck at 0 is upstream; for the QB-quality change that means `qb_good_delta` = 0.

| Break | Sparse inputs (listing, swap, wind) | RB `rqbdc_x`/`rqbdt_x` (dense, guarded today) |
|---|---|---|
| sign flipped | caught when judged (flag 0..1 and level ≥ 0); better than old | not caught, old or new (symmetric bound and profile) |
| level ×100 | caught in every judged week | 74 / 74 |
| level ×3 | mostly missed (e.g. `rqswt_x` 0 / 62): the 2× hull admits it | 28–34 / 28–34 (same as old) |
| flag stuck at 1 | 74 / 74 (dense, so the whole-week tests run) | 74 / 74 |
| flag stuck at 0 | **0 / 74** (logged `events_unjudged`) | **0 / 74, old 74 / 74** |
| NaN on event rows only | **0 / 74** (the null-share rise is under 0.3) | 74 / 74 |

**R1 (fix): a dense derived input that collapses to all zeros now passes silently.** At `scripts/blend_live.py:591`, density is read from the live week (`sum(v != 0) < DERIVED_DENSE * len(vals)`). A broken all-zero `rqbdc_x` therefore counts as sparse. It then has 0 event rows, so it isn't judged (`events_unjudged`, log only), and the whole-week scale test that used to catch it (mean |x| 0) is skipped.

Concrete case: `qb_good_delta` stuck at 0 for every row, a broken starter-quality join. The old guard tripped in 74 of 74 weeks; the new one trips in none. These are two of RB's 25 guarded columns today.

Served effect is bounded:
- L2's maximum |effect| at the clip is 0.51 + 0.28 points.
- L2 is a third of the `later` mean (about 0.26 points).
- It reaches `this_week` only through A4 (stack weight ≤ 0.26, about 0.2 points). L3's weight on it is 0.
- Typical values (|x| ≤ 0.3) move a few hundredths.

Fix: decide "dense" from the training profile, not the week. One way is to store each derived input's non-zero share in the column profile and read the whole-week tests when the profile is dense. Another is to trip a profile-dense derived input that has under `DERIVED_DENSE / 2` non-zero values while its fields are known. Add a test where WR `qbd_x` is all zeros on a dense profile.

**N1 (note, no served effect today): silent loss of a sparse event is not caught.** A flag stuck at 0, NaN on event rows only, or level ×3 on the listing, swap or wind inputs is not caught, and the old guard did catch these. RB's coefficients on those inputs are tiny (|effect| ≤ 0.04 at the clip). WR's and TE's derived inputs are not column-guarded at all, old or new, because they aren't influential. Yet WR `qd_x` (L2 −0.09 a unit, up to 1.19 at the clip, half of WR's served mean) could move a Questionable WR's served number by about 0.6 if it dropped silently. TE `w15_x` could move it by about 0.33–0.44. That's an old gap, not this fix's: if those inputs gain weight, a flag-field check would cover it ("event share this week vs the profile's", trip at 0 when the profile's share is ≥ 5%).

**`rebuild_rb --control` and `test_blendrb_rebuild`: sane.**
- `control_diffs` reports a series absent for the week instead of `max()` of nothing.
- The new test runs in the numpy job: a numpy skip fails that job, and the module is listed in `OFFLINE_TESTS`.

## Chief of staff: R1 fixed
A derived input whose flag is a quantity (`blend_model.DERIVED_QUANTITY`: the QB-quality change) always reads the whole-week tests, so an all-zero week trips as it did before the event rule (`blend_live.column_guard`; `tests/test_blend_derived.py::GuardsEventColumns::test_a_quantity_column_collapsed_to_zero_trips`; emptying the set fails that test). N1 (a sparse event input losing its event silently, WR/TE derived inputs not among the guarded columns) is an older gap, logged in `BACKLOG.md` §3.
