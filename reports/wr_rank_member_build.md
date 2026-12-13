# WR rank member in the Blend: build report (8 Dec 2026)

Step 2 of `reports/research_ranks_back.md` section 8. Branch `claude/wr-rank-member` (from `claude/daily-bundle-1208`), not pushed.

## Verdict

**Wired, form (c): a season-varying weight behind the 3-day freshness gate.** Adopted on the sound-and-not-harmful
path; the 2-SE path fails on size (under 0.5%).

- Re-measured on today's code (the Base already reads the ranks, FIELDS_VERSION 15): 13,068 graded WR rows,
  2021 W2 to 2026 W12, rolling origin, identical rows, paired SEs clustered by team-game. Control exactly 0.
- **(c) gated: +0.28% (z 2.7), won or tied 6 of 6 seasons.** 2025 −0.11% (z −0.6); 2026 −0.06% (z −0.3).
- Research had +0.31% (z 3.1) on the rank-free Base. The gain is not gone: about a fifth of it was already counted
  by the ranked Base (member on the rank-free Base +0.35%, on today's +0.28%).
- A row whose gate is closed, or which has no scrape, serves today's WR number exactly (max abs difference 0.0 on the
  1,742 closed rows; tested bit for bit on the live path).
- **Nothing is live until the training job refits WR.** The committed WR export has no rank member, so the page
  serves today's number until the stores in section 6 are rebuilt and published. That is a separate, owner-approved
  step.

**Read before approving (not a pass on every cell):**

- The gain comes from 2021–24. 2025 and 2026 are slightly negative, inside noise. The learned weight shows the
  same fade: about 0.40–0.46 in 2021–24, 0.21 in 2025, 0.17 in 2026 (0.15 as of 2026 W13).
- Every pooled subset has z ≥ −1 (the worst is teammate out, −0.07%, z −0.4). Single-season 2026 cells do go
  below −1: starters (top 24) −0.46% (z −1.5), top 12 −0.45% (z −1.5), QB change −0.56% (z −1.4). I read
  "targeted-rows z" as the pooled subset, as the adoption rule is written; a reviewer who reads it as each
  2026 subset cell would drop this.
- Rows served a 3-day-old scrape (Monday games, n 932) gain +0.80% pooled (z 1.7) but lose in 2026: −1.04%
  (z −2.0). A 2-day gate for WR might be better. I did not add one: the brief asks for the one rule in
  `own_model`, and a WR-only gate chosen on one season's cell would be fitted to it. Worth a research line.
- (b), the fixed quarter weight, is level with (c) pooled (+0.28%, z 3.6) and worse on 2026 (−0.16%, z −0.6)
  and on 2026 starters (−0.66%, z −1.7). It stays the documented fallback.

## 1. What was measured

`scripts/dev/wrrank/measure.py` (`walk`, then `score`). Each graded week is predicted from rows before it with
the training job's own functions (`train_blend.fit_r3m`, `rank_weight`, `shift_const`; scored by
`blend_model.score_rank`). Today's number is the served WR recipe: max((L2 + M1)/2 + shift, 0), leaned to the
Base as served. A variant row with a served rank is max(mix + its own shift, 0), leaned the same; every other
row is today's number.

- Gate open on 11,326 rows, closed on 1,742.
- Form (c): w = clip(a + b·[season ≥ 2025], 0, 0.5), (a, b) on a 0.025 grid, refit each week on earlier graded
  rows. Form (b): w = 0.25.
- Learned (c) weight, season means: 2021 0.40, 2022 0.42, 2023 0.46, 2024 0.46, 2025 0.21, 2026 0.17.
  As of 2026 W13: a 0.25, b −0.10, w 0.15; ranked shift −0.29 (rank-free shift −0.14).

### All graded rows

| Variant | Pooled | Won/tied | 2021 .. 2026 (%) | 2025 | 2026 | Rows | Pooled and 2026 z >= -1 |
|---|---|---|---|---|---|---|---|
| control (today vs today) | +0.00% (z 0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z 0.0) | +0.00% (z 0.0) | 13068 | pass |
| (c) season weight, 3-day gate | +0.28% (z 2.7) | 6/6 | +0.34 +0.56 +0.75 +0.22 -0.11 -0.06 | -0.11% (z -0.6) | -0.06% (z -0.3) | 13068 | pass |
| (b) quarter weight, 3-day gate | +0.28% (z 3.6) | 6/6 | +0.55 +0.53 +0.58 +0.27 -0.07 -0.16 | -0.07% (z -0.4) | -0.16% (z -0.6) | 13068 | pass |
| (c) season weight, no gate | +0.21% (z 2.1) | 6/6 | +0.04 +0.62 +0.60 +0.12 -0.13 +0.01 | -0.13% (z -0.7) | +0.01% (z 0.1) | 13068 | pass |
| (b) quarter weight, no gate | +0.25% (z 2.9) | 6/6 | +0.37 +0.58 +0.53 +0.20 -0.18 -0.04 | -0.18% (z -0.8) | -0.04% (z -0.1) | 13068 | pass |

### Subsets, gated

| Rows | (c) pooled | (c) 2025 | (c) 2026 | (b) pooled | (b) 2026 | n |
|---|---|---|---|---|---|---|
| QB change | +0.23% (z 1.0) | +0.50% (z 1.5) | -0.56% (z -1.4) | +0.16% (z 1.0) | -0.96% (z -1.8) | 1286 |
| teammate out | -0.07% (z -0.4) | -0.43% (z -1.2) | -0.18% (z -0.4) | -0.07% (z -0.4) | -0.59% (z -1.1) | 3837 |
| returners | +1.61% (z 3.6) | +0.77% (z 1.0) | +0.85% (z 1.2) | +1.26% (z 3.7) | +1.24% (z 1.2) | 1734 |
| new team | +1.63% (z 2.9) | +0.30% (z 0.3) | -0.87% (z -1.0) | +1.42% (z 3.6) | -1.01% (z -0.9) | 743 |
| backups | +0.18% (z 1.3) | -0.44% (z -1.8) | -0.06% (z -0.2) | +0.24% (z 2.3) | -0.16% (z -0.5) | 10243 |
| weeks 2-4 | +0.38% (z 1.4) | -0.32% (z -0.6) | -0.15% (z -0.4) | +0.49% (z 2.6) | -0.21% (z -0.4) | 2420 |
| starters (top 24) | +0.23% (z 1.4) | +0.56% (z 1.8) | -0.46% (z -1.5) | +0.13% (z 1.1) | -0.66% (z -1.7) | 2304 |
| top 12 | +0.09% (z 0.4) | +0.40% (z 1.2) | -0.45% (z -1.5) | +0.12% (z 0.9) | -0.55% (z -1.5) | 1152 |
| gate open (served the rank) | +0.33% (z 2.7) | -0.13% (z -0.6) | -0.07% (z -0.3) | +0.33% (z 3.7) | -0.18% (z -0.6) | 11326 |
| scrape 1 day old | +0.46% (z 0.7) | +0.29% (z 0.2) | n/a | +0.34% (z 0.8) | n/a | 448 |
| scrape 2 days old | +0.28% (z 2.2) | -0.14% (z -0.6) | -0.01% (z -0.0) | +0.30% (z 3.2) | -0.11% (z -0.4) | 9946 |
| scrape 3 days old | +0.80% (z 1.7) | -0.04% (z -0.0) | -1.04% (z -2.0) | +0.60% (z 1.9) | -1.46% (z -2.1) | 932 |
| gate closed (midweek rows) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | 1742 |

### Midweek state (the rank a build before Friday's scrape reads)

| Variant | Pooled | Won/tied | 2021 .. 2026 (%) | 2025 | 2026 | Rows | Pooled and 2026 z >= -1 |
|---|---|---|---|---|---|---|---|
| (c) gated, midweek state | +0.06% (z 1.9) | 5/6 | +0.14 +0.06 +0.11 +0.10 -0.00 -0.05 | -0.00% (z -0.0) | -0.05% (z -1.8) | 13068 | fail |
| (c) no gate, midweek state | -0.67% (z -4.3) | 1/6 | -0.70 -0.27 -0.94 -1.33 -0.55 -0.25 | -0.55% (z -2.2) | -0.25% (z -1.0) | 13068 | fail |
| (b) gated, midweek state | +0.05% (z 2.1) | 5/6 | +0.11 +0.05 +0.09 +0.08 +0.02 -0.07 | +0.02% (z 0.2) | -0.07% (z -1.6) | 13068 | fail |
| (b) no gate, midweek state | -0.34% (z -2.7) | 2/6 | +0.23 +0.13 -0.30 -0.54 -0.91 -0.70 | -0.91% (z -3.0) | -0.70% (z -1.6) | 13068 | fail |

### Double counting: the member on the rank-free Base and on today's

| Variant | Pooled | Won/tied | 2021 .. 2026 (%) | 2025 | 2026 | Rows | Pooled and 2026 z >= -1 |
|---|---|---|---|---|---|---|---|
| ranked Base alone in today's number (vs the rank-free Base) | +0.11% (z 3.1) | 6/6 | +0.14 +0.09 +0.20 +0.06 +0.18 -0.03 | +0.18% (z 2.3) | -0.03% (z -0.3) | 13068 | pass |
| (c) season weight, 3-day gate, on the rank-free Base | +0.35% (z 3.3) | 6/6 | +0.42 +0.67 +0.79 +0.32 -0.06 -0.04 | -0.06% (z -0.3) | -0.04% (z -0.2) | 13068 | pass |
| (c) season weight, 3-day gate, on the ranked Base | +0.28% (z 2.7) | 6/6 | +0.34 +0.56 +0.75 +0.22 -0.11 -0.06 | -0.11% (z -0.6) | -0.06% (z -0.3) | 13068 | pass |
| (b) quarter weight, 3-day gate, on the rank-free Base | +0.33% (z 4.2) | 6/6 | +0.60 +0.59 +0.61 +0.32 -0.02 -0.13 | -0.02% (z -0.1) | -0.13% (z -0.5) | 13068 | pass |
| (b) quarter weight, 3-day gate, on the ranked Base | +0.28% (z 3.6) | 6/6 | +0.55 +0.53 +0.58 +0.27 -0.07 -0.16 | -0.07% (z -0.4) | -0.16% (z -0.6) | 13068 | pass |

Notes on the tables:

- The last column of the midweek table says "fail" for the gated rows because of the 2026 cell (−0.05%, z −1.8).
  That state is artificial: it gives every row the previous scrape, so only the 952 rows whose previous scrape
  is still 3 days old are served a rank. A real build before Friday's scrape reads a scrape 6 or more days old,
  the gate is closed everywhere, and it serves today's number exactly. The same 2026 weakness is the
  "scrape 3 days old" row above.
- Without the gate the midweek state loses outright: (c) −0.67% (z −4.3), (b) −0.34% (z −2.7). The gate is what
  makes the member safe.

## 2. What was wired

General mechanism, no player or team cases. Ranks never reach the page as a number.

| File | Change |
|---|---|
| `scripts/blend_model.py` | Recipe kind `weighted` (members and weights from the export). WR rank columns. `add_ranks(..., fresh=)` takes the freshness rule as an argument; no copy of it here. `wf_rank_problem`, `export_rank_problem` checks. |
| `scripts/blend_live.py` | Its own `RANK_MAX_AGE` removed. Passes `own_model.rank_fresh`, only for an export that has the member and only for this week's rows (never next week or neutral). |
| `scripts/train_blend.py` | `RANK_WEIGHT["WR"]` (form, break season, cap, step, fixed fallback). WR members champ, L2, M1, R3m. Ranked recipe: weights (1−w)/2, (1−w)/2, w with its own shift. Unranked and later recipes are today's, unchanged. Gate through `own_model.rank_fresh`. Closed rows store the rank-free number. |
| `scripts/dev/train_weekly.py` | Preflight and verify check that the WR walk-forward file and export carry the rank series and member. |
| `scripts/dev/bakeoff/ranks/feats.py` | Training-side scrape age column (`rk_wk_age`). |
| `scripts/dev/wrrank/` | `measure.py`, `backfill.py` (adds R3m and R3 to an existing WR walk-forward file), `mutations.json`. |
| `tests/test_wr_rank_member.py` | New, 33 tests. Added to the offline list in `.github/workflows/board.yml`. |
| `tests/test_blend_live.py`, `tests/test_train_workflow.py` | Fixtures follow the new argument and member list. |

**Fallback to (b):** set `RANK_WEIGHT["WR"]["form"] = "fixed"` in `scripts/train_blend.py` and refit. No other
code changes.

**Not edited, as briefed:** `CLAUDE.md`, `BACKLOG.md`, `index.html`, week-timing, wrap and draft code.

## 3. The wired path reproduces the measurement

- `measure.py stored` reads the backfilled walk-forward file and gives the same table. R3 against the measured
  mix: max abs difference 3.6e-15; R3m 0.0. On closed rows R3 equals E4 exactly.
- Backfill changes nothing else in the file (other series, tags, parameters identical).
- Refit export as of 2026 W13: L2, M1 and champ are byte-identical to the committed ones; the unranked and
  later recipes are identical to today's. It passes the live loader, `check_export` and the column guard.
- On 2026 W12 history rows: 101 ranked rows = 101 fresh rows. The 49 closed rows are bit-identical to the
  committed export. Open rows move by 0.23 points on average (max 1.11). Later weeks identical.
- The old walk-forward file is refused at preflight, with the backfill command named.

## 4. Tests

- `python3 scripts/dev/gate.py --no-numpy`: 2,723 tests OK (75 skipped; network blocked, numpy hidden).
- With the training environment (numpy), the 9 affected suites: 286 tests OK.
- Mutations (`python3 scripts/dev/mutate.py scripts/dev/wrrank/mutations.json`): **18 of 18 caught.**

| Id | Broken rule | Caught |
|---|---|---|
| W1 | Live rows pass no freshness rule | yes |
| W2 | `add_ranks` ignores the rule | yes |
| W3 | A second copy of the gate (fixed 3 days) | yes |
| W4 | 4-day gate in `own_model` | yes |
| W5 | WR not gated in `own_model` | yes |
| W6 | Weighted recipe ignores the weights | yes |
| W7 | Ranks given to an export without the member | yes |
| W8 | Ranks read for next week or neutral | yes |
| W9 | Training gate ignored | yes |
| W10 | History rows keep a stale rank | yes |
| W11 | Season term dropped | yes |
| W12 | Weight not capped | yes |
| W13 | Unranked recipe takes the ranked shift | yes |
| W14 | Later weeks take the ranked recipe | yes |
| W15 | Closed rows not the rank-free number | yes |
| W16 | Coverage ignores the rank series | yes |
| W17 | Preflight skips the rank series check | yes |
| W18 | WR member dropped from the export | yes |

Two of these (W12, W13) survived the first test file; the tests were strengthened until both were caught.

## 5. What a reviewer should re-run

All in the worktree, one at a time, foreground. `PY` is the training environment's Python.

1. `python3 scripts/dev/gate.py --no-numpy`
2. `PY -m unittest tests.test_wr_rank_member tests.test_blend_live tests.test_train_workflow` (the 7 training
   tests skip without numpy).
3. `python3 scripts/dev/mutate.py scripts/dev/wrrank/mutations.json`
4. The measurement, from a private copy of the stores (FV15 WR matrix, walk-forward file, ledger):
   `LEDGER_DIR=<ledger copy> python3 scripts/dev/wrrank/measure.py walk --root <mat> --wf <wf>` then
   `... measure.py score ...`. Check: control exactly 0; closed rows exactly 0; the tables above.
5. `python3 scripts/dev/wrrank/measure.py stored --root <mat> --wf <wf>` after the backfill: same table.
6. Worth an independent look: my reading of "targeted z" (pooled subsets), the 3-day-old 2026 cell, and that
   `blend_live` has no path that gives a WR row ranks when the export lacks the member.

## 6. What must be rebuilt for the training branch

Only the WR walk-forward file and the WR export. RB and TE stores, `champ.json.gz`, the feature store and the
matrices are unchanged. Not pushed; this needs the owner's go-ahead. It sits on top of step 1's stores
(`bt_ranksback` at 298a8f7), which must be published first.

1. Restore the stores and have the FV15 matrices in `.cache/blend/mat`
   (`python3 scripts/dev/train_weekly.py _step matrices 2026 13` if absent).
2. `LEDGER_DIR=<ledger copy> python3 scripts/dev/wrrank/backfill.py WR --root .cache/blend/mat`
   About 75 s, numpy only. Changes only `wf/WR.json.gz` (adds R3m and R3).
3. `.cache/venv/bin/python scripts/train_blend.py current 2026 13 WR --root .cache/blend/mat`
   About 2 minutes. Rewrites `data/models/blend_WR/` and adds `R3m.json`.
4. `python3 scripts/dev/train_weekly.py _step verify`
5. Save `wf/WR.json.gz` and `models/blend_WR/` to the training branch.

A prebuilt private pair, as of 2026 W13, is in the worktree's ignored cache:
`.cache/wrrank/blend-train/wf/WR.json.gz` and `.cache/wrrank/blend-train/models/blend_WR/`.

**Order matters.** If this code merges before the stores are published, the page still serves today's WR number
(tested), but the Tuesday training job stops at preflight for WR, naming the backfill. Publish the stores with,
or right after, the merge.

## 7. Follow-ups for the chief of staff

- `CLAUDE.md` lines to change (not edited here): the expert-ranks paragraph (WR now also has a Blend rank
  member, gated, season-weighted); the WR Blend recipe line; any "dropped: weekly rank as a quarter-weight WR
  member" line; the fallback coverage line, to cover WR (a fresh rank on at least 69% of a week's rows,
  median 86%).
- Full check after 4 graded weeks, as for any adopted change. Watch 2026 starters and the Monday (3-day) rows.
- Research line: a 2-day gate at WR, tested rolling origin, not chosen on the 2026 cell.
- Existing before this branch: a refit export's `registry_hash` differs from the committed exports' because the
  code hash is folded in. Not caused by this change.

## 8. 13 Dec integration

The owner adopted the member on 13 Dec 2026. Branch `claude/wr-rank-member-1213`: `origin/main` (49b87a2) with
`claude/wr-rank-member` merged in. Not pushed.

**Conflict.** One, in `.github/workflows/board.yml`'s train-test list: kept main's newer suites
(`test_blend_event_rate`, plus `test_waivers_qb` and `test_waivers_plays` above it) and added
`test_wr_rank_member`. `blend_live.py`, `blend_model.py` and `train_blend.py` merged on their own. Main's side of
them is the event-rate guard (`event_guard`, `event_inputs`, `event_profile`), which does not touch the rank member.

**Tests** (numpy hidden, network blocked, as CI runs them):

- `python3 scripts/dev/gate.py --no-numpy`: 98 modules, 2,831 tests OK (76 skipped).
- In the pinned training venv: `test_wr_rank_member`, `test_blend_live`, `test_train_workflow`, `test_blend_model`,
  `test_blend_rankdrift`, `test_blend_event_rate`: 281 tests OK (1 skipped).
- `python3 scripts/dev/mutate.py scripts/dev/wrrank/mutations.json`: 19 of 19 caught.
- The merge broke nothing, so no fix was needed.

**Stores rebuilt on the current training branch** (`origin/blend-train` 3cd1397, graded through 2026 W13, exports
as of W14). This replaces the stale W13 pair in `.cache/wrrank/`. Built in a private tree, `.cache/wrrank2/tree`
(a detached worktree of this branch, with a copy of the data cache). The ledger's signals files were archived
read-only to `.cache/wrrank2/ledger`, as the training job does.

1. `train_weekly.py restore-store <blend-train copy>`, then `_step refresh 2026 13`, `_step store 2026 13`,
   `_step labels 2026 13` and `_step matrices 2026 13`. No local store had graded W13, so the chain was rebuilt.
2. `LEDGER_DIR=<ledger copy> python3 scripts/dev/wrrank/backfill.py WR --root .cache/blend/mat`: 97 of 97 weeks.
   - Only R3m and R3 were added, plus each week's tag (its series and rank weight). The other series are identical.
   - Every R3m and R3 value the W13 prebuilt file also holds is identical: 11,326 and 13,068 values, max diff 0.0.
   - 2026 W13 is new: 126 rows, 118 with a fresh rank, weight 0.15.
3. `LEDGER_DIR=... <training venv> scripts/train_blend.py current 2026 14 WR --root .cache/blend/mat`.
   - Ranked recipe weights are 0.425, 0.425, 0.15 (a 0.25, b −0.10) with shift −0.289.
   - The unranked and later recipes are unchanged: E4, shift −0.139, on the same 13,194 rows.
4. `train_weekly.py _step verify 2026 13`: RB, WR and TE all load.
   - `preflight` on the new branch: OK.
   - `preflight` on the old branch: refuses WR and names the backfill.

**Local commit `7a8133d` on branch `blend-train-wrrank`** (parent 3cd1397). It changes only `wf/WR.json.gz` and
`models/blend_WR/` (adds `R3m.json`). Not pushed: that needs the owner's approval.

**The members moved a little (read before pushing).** The training branch's W14 export was fitted on 9 Dec data;
this rebuild refreshed on 13 Dec. The store manifest hash differs because nflverse republished files. So the
refit L2, M1 and champ differ slightly from the CI run's: L2's intercept is 6.497 → 6.500, its coefficients move by
up to 0.06, and some M1 tree splits differ. On the live check, WR rows still on today's recipe moved by 0.19 points
on average (max 0.60), next week's WR by 0.17 (max 0.57). Part of that is live data moving between the two builds:
other positions moved by 0.02 on average (max 0.9). The next Tuesday training run refits every member on fresh data
anyway. The alternative, keeping CI's L2 and M1 files beside a new R3m, would need a hand-edited export, so it was
not done.

**Live path** (`scripts/dev/blend_check.py --switch on`, a full live build for 2026 W15, in the private tree):

| WR export | This week (mv) | Kicked-off rows (pv) | Next week (nv) | Fallback or warnings |
|---|---|---|---|---|
| Rebuilt (member) | R3+s 187, E4+s 12 | E4+s 11, R3+s 1 | E4+s 213 | none (weather fetch only) |
| Training branch as is (no member) | E4+s 199 | E4+s 12 | E4+s 213 | none (weather fetch only) |

- Rows with a fresh scrape get the member; the rest, and every next-week row, get today's recipe.
- With the old export the page serves today's WR number everywhere and nothing breaks.
- On the member rows, numbers moved by 0.35 points on average (max 2.87) against the old export.
- Both builds: 428 rows checked, 0 bad.

**Open.** The push of `blend-train-wrrank` to `blend-train` needs the owner's go-ahead, with or right after the code
merge. Until the stores are published, the Tuesday job stops at preflight (finding 2 of the review). The CLAUDE.md
lines in section 7 are still to do.
