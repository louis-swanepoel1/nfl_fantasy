# Independent review: blendfix2 round (derived inputs, TE QB-change lean) and the PR 64 H5 finding

Branch `claude/blend-fix2` at e606209 (diff `origin/main...HEAD`), store commit 868ff03 on the local `blend-train`
(bt worktree, not pushed). Everything below was run by the reviewer. Scratch output is in
`.cache/blend/review_fix2/`, and nothing in the shared live state was written.

## Verdict: fix first. The fixes are small and code-only, with no refit. Then merge the PR and push the store together, before Tuesday 13:17 UTC.

The evidence reproduces to the second decimal, parity is exact, and both gates pass on their own and merged with
`claude/nextweek-guard`. Every adopted piece passes the sound path on its own. None of the gains is evidence of
improvement (pooled +0.04 / +0.05%, inside selection noise). They are adopted as "sound and not harmful", which the
owner's rule allows. Four things should change before merging. None needs a refit or a new store:

1. **S1:** the input guard now trips on a status outage that it ignored before.
2. **S2:** this week's wind, listing and QB change are carried into every later week through the neutral game.
3. **S3:** no test covers the derive-before-guard step.
4. **S4 (main, independent of this PR, before Tuesday):** pin H5's columns. The builder's PR 64 finding is
   **confirmed**.

A data hole needs the chief of staff's attention beyond this round (S5). Since 2026 Week 5, nflverse's schedule has
no wind for outdoor games, so every 2026 history row from W5 on carries the default 8 mph. The wind input therefore
has no 2026 evidence at all, and the champion's own `wind` input (QB, K, DEF) is affected too.

## Findings

### Blockers
None.

### Should-fix

**S4. PR 64's H5 column drift is confirmed: RB's fit changes silently at Tuesday's run (fix on main before Tuesday 13:17 UTC).**

- **How confirmed:**
  - Column sets:
    - RB's matrix has `qb_good`, `om_qvol` and `om_newqb`.
    - The pre-PR 64 WR/TE matrices (`.cache/blend/mat`) don't; PR 64's do (`.cache/blend/fix2/mat_*`).
    - So `fit_h5`'s `common` goes from 1,634 to 1,637 columns. After the zero-variance drop, the member has 1,628
      columns before and 1,631 after.
    - This branch's derived inputs don't touch H5: they are WR/TE only, and the common set is the same with
      `mat2_*`.
  - `fit_h5(RB, 2026, 13)` with main's code (fit week 10):
    - On the old WR/TE matrices it reproduces the shipped `blend_RB/H5.json` (b differs by 1e-14).
    - On PR 64's matrices it gives a 1,631-column member, with new betas qb_good +0.107, om_qvol +0.096,
      om_newqb −0.064.
    - The H5 member moves by SD 0.16 and up to 0.72 on 2026 W10–12 RB rows.
  - Main's own `train_blend.extend RB 2026 12 --force`, on scratch copies of the old store:
    - With the old WR/TE matrices it reproduces the stored week to 8e-13 (control).
    - With PR 64's matrices, the week's H5 series moves by up to 1.04 (mean 0.13), and the served series E3 and R3
      by up to 0.20 (mean 0.027) on 87 rows. L2, M1 and E6 are unchanged.
    - **The extend finished "ok", with no warning, and no check caught it:** RB has no `INPUT_EXTRA`, so its
      walk-forward tag is empty, and the preflight, `wf_input_problem`, verify and overlay all pass.
- **How serious:**
  - The effect on the served RB number is small: about 0.03 points on average, at most about 0.2.
  - But from Tuesday, RB's walk-forward file would mix two H5 designs: history weeks on 1,628 columns, new weeks and
    the W14 export on 1,631. Its stack weights would be fitted on the old series, and no rebuild would reproduce the
    file.
  - It is not harmful enough to stop the run, but it is cheap to prevent, and each week it runs makes the file less
    consistent.
- **Fix (recommended): pin H5 to the old set.** In `fit_h5`, build
  `common = [c for c in RB.cols if c in WR.ci and c in TE.ci and c not in set(INPUT_EXTRA["WR"]) | set(INPUT_EXTRA["TE"])]`.
  - The excluded set is exactly `{qb_good, om_qvol, om_newqb}` plus the derived names, which RB lacks anyway. It
    gives the identical column list and order, so the fit equals the shipped one and the stored walk-forward series
    stay valid.
  - Add a test: `fit_h5`'s column list does not change when WR/TE gain an extra input.
  - Rebuilding RB's history on the new set instead is not supported by any evidence and would change RB's stacks.
  - This has to land on main before Tuesday's run, because the workflow runs main's code.

**S1. The input guard now trips WR/TE to own_model when the week's report can't be read (new fragility).**

- **How confirmed:**
  - On a copy of the Week 13 saved state (`blend_facts_2026_13.pkl`), the rows were built by
    `blend_live._kinds_from` and `a_rep_qd` was set to null, as when no team has a readable report.
  - The new exports' `input_guard` trips on `qd_x` (null share 1.0 against 0.0 in the profile).
  - Main's code with main's exports passes the same rows, because `a_rep_*` is in `LIVE_DIFFERENT_PREFIX`.
  - The derived name `qd_x` doesn't match that prefix, so a status-dependent column has entered the guard that its
    source was deliberately kept out of.
- **When it happens:**
  - A live build without Sleeper's statuses (a failed player-file fetch: `statuses = None`, so no merged report)
    before the nflverse final report.
  - Every WR and TE number then falls back to own_model for that build.
  - Normal builds are unaffected: every team has a Sleeper status line, and the as-built rows pass.
- **Fix:** `_live_different(c)` is true for a derived input whose flag field is live-different (`a_rep_qd`, `wind`,
  `q_swap`; that is, every derived input today). Or, in the guard, read a derived input's null share from its level
  field. Add a test with an unread report.

**S2. Later weeks carry this week's wind, listing and QB change through the neutral game.**

- **How confirmed:**
  - `fs_live.neutral` keeps the legacy weather and the status columns: decision 8, "weather and rest kept".
  - `_score` derives the inputs for every kind, so `w15_x`, `qd_x`, `qbd_x` and `qsw_x` on the neutral row are this
    week's.
  - On the Week 13 state, scored with main's and the new exports, the neutral game moves as much as this week's
    game. WR: 10 rows over 0.25, at most −0.48 (HOU, listed and wind 15.7). TE: −0.41 (HOU TE, wind 15.7).
  - With `NEXT_WEIGHT` 0.5, that is about −0.2 a week in every week after next, the playoff weeks included. Those
    weeks feed rest-of-season value, waivers and trades.
  - This is the pattern the owner flagged on 30 Nov, when Williams's Week 12 shootout was carried into Week 13.
  - Training never saw a derived input that wasn't the row's own game. The builder's live table covers "this" and
    "next" only.
- **Fix (code only):** for the neutral kind, null the event fields before `derive`, or set the derived inputs to
  None so they take the training mean, an average game. A one-week Questionable or a one-day wind says nothing about
  Week 16. Keeping `qbd_x` for a lasting QB change is defensible, but `qsw_x` (a one-week swap) is not.
- Main already keeps the raw `wind` and `a_rep_qd` on neutral rows with small coefficients. The derived forms were
  fitted to be large: `qd_x` is penalised at λ/100.

**S3. No test fails if the derive-before-guard call in `_score` is removed.**

- **How confirmed:** 15 mutations, each run against `test_blend_derived`, `test_blend_live`, `test_blend_lean`,
  `test_fs_champ`, `test_blend_model`, `test_train_workflow` and `test_blend_extra_train`.

  | Mutation | Result |
  |---|---|
  | Threshold 15 → 14, and `>=` → `>` | fails |
  | WR `qd_x` penalty 0.01 → 1 | fails |
  | `QB_LEAN_POS` plus WR; `QB_LEAN_KINDS` plus next | fails |
  | Skip the float32 rounding; the scorer reads a stored value | fails |
  | `ROW_KEEP` without the QB fields | fails |
  | `QB_LEAN_DELTA` 0.08 → 0.05; `om_newqb` dropped from the rule | fails |
  | The matrix threshold losing NaN | fails |
  | `from_members` back to `lean_weight` | fails |
  | `champ.STORED` storing the derived names | fails |
  | WR level field changed | fails |
  | **Removing `BM.derive(...)` in `_score`** | **passes** |

- **Impact of the untested step:** the scores are unaffected (`member_numbers` computes the inputs), but every live
  week from Week 3 the input guard would see `qd_x` and the others as 100% null and fall back.
- **Fix:** a `_score`/`apply` test with an export whose input profile holds a derived name: the guard passes, and
  `rows["this"][pos]` carries the computed values.

**S5. Wind: 2026 history has no wind events, and live serves forecasts (data hole beyond this round).**

- **How confirmed:**
  - In the WR matrix, wind ≥ 15 is 5–11% of rows in 2020–25 and **0% in 2026**.
  - From 2026 W5, 57–81% of rows each week are exactly 8.0 (`features.game_weather`'s default), and the maximum is
    8.0.
  - `games.csv` has empty `wind` for 84 of 128 played outdoor 2026 games; 2025 has 4 of 180.
  - The new WR export's input profile has wind q99.5 = 8.0 and `w15_x` range 0..0.
- **Consequences:**
  - The adopted wind inputs (WR `w15_x`; TE `w15_x` at λ/100) are fitted on 2020–25 as-played wind only.
  - The "2026, z ≥ −1" part of their sound check is vacuous: 2026 has no wind rows.
  - Live serves Open-Meteo forecasts. The Week 13 build had HOU and PIT at 15.7, and several teams at the default
    8.0.
  - The champion's own `wind` input at QB, K and DEF trains on the same defaults for 2026. That is pre-existing and
    outside this branch, but bigger than it.
- **Fix:**
  - Backfill 2026 as-played wind; Open-Meteo's archive is free and has the same field as the live forecast. Or treat
    a defaulted wind as missing (null, not 8.0) in history and live alike.
  - Until then, record in the report that the wind piece has no 2026 evidence.
  - BACKLOG §3 item for the chief of staff.

### Notes

- **N1. Reproduction (independent comparator, identical rows, paired, team-game clusters):**

  | | Pooled | z | 2021 .. 2026 | 2026 |
  |---|---|---|---|---|
  | WR | +0.041% | 1.77 | +0.09 +0.12 +0.02 −0.01 +0.00 +0.02 | +0.02% (z 0.68) |
  | TE | +0.046% | 1.07 | −0.07 +0.20 −0.01 −0.08 +0.13 +0.11 | +0.11% (z 0.95) |

  - Base: PR 64's served number, rebuilt from store 77de5da (`TB.stored_numbers`, line lean). It equals the
    builder's cached `series_WR.pkl`.
  - New: store 868ff03 on `mat2_*`, served through `lean_weight_for`.
  - The control is exactly 0, and the champion is identical in both stores.
  - Targeted:

    | Rows | WR | TE |
    |---|---|---|
    | Listed starters | +1.52% (z 1.69) | +1.23% (z 2.24) |
    | Any-gap starters | +0.68% (z 1.83) | +0.60% (z 1.02) |
    | Top 24 | +0.13% (z 2.36) | +0.10% (z 1.55) |

    These match the report within rounding (starter sets differ slightly).
  - Parity re-run, `parity_new.py` at 2026:12 for both positions: L2 against numpy 6e-14, M1 against LightGBM 0, the
    recipes against the file 3e-13.
  - The rank-member table also reproduces per season (r_age3 2026 −0.31%, z −1.07).
- **N2. Registration and selection:**
  - The 12 per-gap forms, the λ/100 value and qbm1 were committed (7ddd2d1, 22:35) before any candidate file existed
    (23:23 on). λ/100 is one registered value, not tuned.
  - But the choice among 2–4 forms per gap, and between λ and λ/100 per column, was made on pooled gain after
    scoring. About 42 candidates were scored (WR 16, TE 16, RB 10).
  - With pooled gains of 0.00–0.03% per gap, the selection effect is as large as the effect. Read WR +0.04% (z 1.8)
    and TE +0.05% (z 1.1) as "not harmful", not as gains.
  - The adoption is legitimate only under the sound path. Each piece passes it alone: WR q_l2f, c_l2 and w_l2; TE
    q_l2f and w_l2f (block-refit tables); the TE QB lean alone on top of the rebuilt members (below).
- **N3. The TE QB-change lean is a post-hoc rescue with no measurable effect:**
  - It was the third TE combination, after combo_TE and combo_TE2 failed, and was chosen after its reference result
    was seen (leanref 23:24).
  - On the rebuilt history it adds +0.002% pooled (z 0.05), 2026 +0.07% (z 0.62), QB-change starters +1.0%
    (z 0.58). That passes the sound path, but it is noise.
  - On the rebuilt history the members alone already pass on the QB-change starters (−0.13%, z −0.69, by the
    reviewer's starter set), so "the in-model forms fail" holds only for the block refits.
  - It moves the largest live numbers (NO TE +0.71).
  - "QB changed" uses the same three store columns (`qb_good_delta`, `q_swap`, `om_newqb`) in history and live, and
    is this-week only. Live, `q_swap` and the expected starter follow Sleeper's status, so the flag can flip between
    builds and is earlier than history's final report. This is the store's existing status-dependent design.
  - Keep it if the owner wants the rule applied as written, but the report should say the effect is nil.
- **N4. WR QB-change derived inputs are inert:**
  - `qbd_x` standardized beta −0.002, `qsw_x` −0.021: about 0.01 points per unit.
  - Harmless, but they add two rare-event inputs (and their guard and profile surface) for nothing. The report
    already says the WR QB-change gap is not closed.
- **N5. Dropping the WR rank member is a fair reading:**
  - The registered primary (r_age3) fails 2026 at z −1.07.
  - Picking r_all or r_age2 afterwards would be post-hoc, and every form loses in both 2025 and 2026.
  - Inconsistency: the same round accepted a post-hoc rescue at TE (N3) for a nil effect, while refusing one here
    for a +0.3% (z ≥ 3.4) pooled gain.
  - Worth a recorded hypothesis: the fade starts exactly when the rank source changes. DynastyProcess's archive runs
    to Aug 2025; after that come git-history scrapes dated by the later of scrape and commit. Freshness or coverage
    may differ.
- **N6. Next-week rows:**
  - `a_rep_qd` and `q_swap` are status-dependent, so they are null on next week's rows. `qd_x` and `qsw_x` take the
    training fill (mean), worth −0.04 points at WR `qd_x` against "not listed". Negligible.
  - Wind next week is an 8–10-day forecast.
  - The builder measured next week's moves at 0.12 or less.
- **N7. Guards:**
  - The derived inputs are in the input profile and outside the per-column list, as stated.
  - A null or non-finite field gives None, which takes the fill.
  - An absurd level is clipped at z ±6 in the scorer: at most about 1.2 points on L2 (WR `qd_x`; TE `w15_x` about
    1.3). That is bounded, and the level is itself an L2 input under the same clip.
- **N8. Merge and push order (preflight run 2 × 2 on scratch copies of both stores):**

  | Code | Store | Preflight |
  |---|---|---|
  | Old (main) | Old (77de5da) | todo |
  | New (branch) | New (868ff03) | todo |
  | Old | New | refused (WR tag) |
  | New | Old | refused (WR tag) |

  - A refusal fails the job at once for all three positions, so no new export is published anywhere and the board
    keeps the W13 exports.
  - Overlay:
    - New code refuses an old-format export.
    - **Old code's `check_export` accepts a new-format export.** The live build then refuses it at `missing_cols`
      (file_mismatch), so WR and TE fall back.
    - That only bites if a new-format export dated after W13 reaches `blend-train` while main is old: never
      dispatch the training workflow from this branch.
    - Today both stores hold W13 exports (a tie keeps `data/models`), so nothing overlays.
  - **Safe order, all before Tue 13:17 UTC:**
    1. Land S4 (H5 pin) on main.
    2. Merge this PR (with S1–S3).
    3. Push 868ff03 to `blend-train` right after.
  - If either of steps 2 and 3 misses, Tuesday's run fails loudly. Wednesday 13:17 is the retry slot.
- **N9. Merge with `origin/claude/nextweek-guard` (scratch worktree):**
  - One conflict, the `OFFLINE_TESTS` line in `board.yml`. Resolved by keeping both `tests.test_blend_derived` and
    `tests.test_fs_unpublished`.
  - Merged gates: no numpy, 2,348 tests OK (57 skipped); with numpy, 2,348 OK (4 skipped).
  - No code overlap with this branch's derived inputs. Their fields are champion and avail columns, not
    `fsg/player.py` or `fsg/team.py`.
  - nextweek-guard changes two store groups' hashes. The next store step rebuilds them, and any history value they
    change would make both rebuilt walk-forward files stale. That is for its own review.
- **N10. Tests:**
  - `python3 scripts/dev/gate.py --no-numpy`: 2,339 OK (57 skipped).
  - With numpy (OFFLINE + TRAIN): 2,339 OK (4 skipped).
  - `test_blend_derived`: 16 tests, 3 numpy-only, which run in the numpy job. It is in `OFFLINE_TESTS`.
  - The `test_fs_champ` change is legitimate: derived names are asserted not stored, the rest unchanged.
  - No player-specific code; no model names (only branch names) in files.
- **N11. Reproducibility hazard (dev only):** `scripts/dev/blendfix2/common2.py` defaults its base walk-forward
  file to `/home/user/nfl_fantasy/.claude/worktrees/bt/wf`, a mutable worktree that now holds the new store. Once
  the cached `series_*.pkl` is gone, re-running `eval2.py` would use the new store as the "base". Point it at
  77de5da explicitly.
- **N12. Report wording:**
  - "Every season level or better" means "won or tied": TE is −0.07% in 2021 and −0.08% in 2024, and WR −0.01% in
    2024, all within 1 SE.

## What was run

- **Preflight:** main's and the branch's code against both stores (scratch copies).
- **H5 drift:**
  - `fit_h5` with main's code on the old and PR 64 WR/TE matrices.
  - Main's `extend RB 2026 12 --force` on both, with scratch walk-forward copies.
- **Evidence:**
  - Independent reproduction of the WR and TE combined tables from the two stores (`TB.stored_numbers`, served
    through `blend_model`), the TE QB lean and members split, and the WR rank forms.
  - `parity_new.py` WR and TE at 2026:12.
- **Live state:** on a copy of the Week 13 saved state, this week and the neutral game scored with old and new
  exports, the input guard with an unread report, and the live wind values.
- **Exports:** export hashes compared (branch `data/models` = 868ff03 models; RB and M1 unchanged), and the overlay
  check both ways.
- **Tests:**
  - Both gates.
  - 15 single mutations in a scratch worktree.
  - A scratch merge with `claude/nextweek-guard` and both gates on it.

## Not checked

- A fresh live build, full and fast (not run, so the shared live state wasn't overwritten). The builder's full vs
  fast and kicked-off-frozen results were not re-run.
- Other teams' boards and ledger fields were checked by reading the code only.
- The block-refit candidate tables, beyond the files already on disk: the rank forms and the combined result were
  re-scored; the per-gap refits were not re-fitted.
- How often Sleeper's midweek status differs from the final report for listed WRs (the live and history listing
  base rates aren't comparable from one Monday build).
