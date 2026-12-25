# RB check-downs under a new QB: independent review

Reviewed: `reports/rb_checkdowns.md`, `reports/rb_checkdowns.json`, `reports/registry/rb_checkdowns.jsonl`,
`scripts/dev/rbcheck/{reg,flags,measure,score}.py` (commits f67c5b2f..182716c1 on `claude/rb-checkdowns`).
Method: my own script (scratch, not in the repo) rebuilt the flag from the raw weekly stat rows without
`own_model.History`, recomputed both gate legs, refitted the walk-forward slope with a separate weighted-median
routine, and rescored the primary and the placebo with its own clustered SE and its own pair loop.

**Result: no blocking finding. Every number recomputed matches the report. The verdict stands unchanged: there is
nothing here, no path adopts, nothing live changed.** No script, report number or registry line was altered.

## Checks

| # | check | result |
|---|---|---|
| 1 | Registration order | pass |
| 2 | Point in time | pass |
| 3 | Gate | pass (numbers match; decision follows the registered rule) |
| 4 | Score | pass |
| 5 | Report honesty | pass |
| 6 | Scope | pass |

### 1. Registration order: pass
- Registry lines 1-8 are the register lines (16:47:40 UTC, commit f67c5b2f); the 8 result lines are later (gate
  16:54:11, the seven scores 16:57:03). Exactly one primary (`newqb4_xtgt_served`).
- `git diff f67c5b2f HEAD -- scripts/dev/rbcheck/reg.py` is empty; the first 8 registry lines are unchanged (no
  removed line in the diff).
- All 8 registered variants have a result; the report shows no unregistered variant. The role cells and the hindsight
  G1 are labelled descriptive and are not scored as candidates.

### 2. Point in time: pass
- D recomputed from the raw nflverse weekly rows (QB attempts per team game, the team's last 16 played games before
  the week, stored `qb_start` = 1 starter read by my own loop): **0 mismatches in k or D on all 2,971 team-weeks with
  a starter, 0 starter mismatches on 3,262 team-weeks**; a printed random sample of 20 agrees. On the frame's rows:
  0 mismatches in 2021-26, graded D rows 1,240 (reported 1,240).
- The expected starter is the stored point-in-time one, not the QB who then started; the report says so in its
  caveats and Method. The hindsight version is reported separately and labelled as such.
- Start 1: 55 graded rows, all 55 with stored `om_newqb` = 1; `om_newqb` = 1 on 97 graded rows (reported 55 / 97).

### 3. Gate: pass
| leg | reported | recomputed |
|---|---|---|
| G1 mean | −0.10 points, z −0.2, 208 spells, 129 team-seasons (18.6% → 18.5%) | −0.096 points, z −0.202, 208 spells, 129 clusters (18.61% → 18.52%) |
| G2 mean | +1.04, z +2.3, 287 rows, median −0.06 | +1.041, z +2.295, 287 rows (255 team-games), median −0.063 |
| G2 context: non-D pass-catching backs | +1.53, z +6.7 | +1.530, z +6.68, 1,425 rows |

G1 fails, G2 passes the letter of the rule (> 0 with z ≥ 2), so "gate: true" and scoring the primary follow the
registration. The report's reading of G2 (a mean against a median number, positive for every group) is correct.

### 4. Score: pass
- Slope for three weeks, refitted from rows of earlier weeks only (reported in brackets): Week 10 of 2022 −0.113610
  from 280 rows, latest Week 9 of 2022 (−0.11361, 280); Week 9 of 2024 −0.102760 from 717 rows (−0.10276, 717);
  Week 12 of 2026 −0.041902 from 1,067 rows (−0.041902, 1,067). First fitted week: Week 3 of 2022. Fitted slopes run
  −0.186 to −0.019: negative in every fitted week, as reported.
- Control v control exactly 0; no row moves where D = 0; same 7,967 rows on both sides.
- Pooled MAE 4.4476 → 4.4485, −0.0198%, z −0.796 (reported −0.020%, z −0.80). Seasons 2021-26: 0.000 / −0.024 /
  +0.049 / −0.077 / −0.048 / −0.016%, z 0.00 / −0.27 / +0.51 / −1.37 / −1.53 / −0.48: identical to the report.
- D rows: 4.3328 → 4.3384, −0.131%, z −0.80, 1,240 rows (reported the same).
- Pick-right on close pairs, `rainx.pick_right` and my own pair loop agree: all 53.90% → 53.99% (19,095 pairs);
  holding a D row 53.21% → 53.49% (5,686). Reported the same.
- `protocol.verdict` on my per-season numbers, sound closed: path None, not on the watch list; wins or ties 4 of 6;
  `season_check` blocks nothing. Reported the same.
- Placebo recomputed: −0.0202%, z −1.23; pairs holding a flagged row 54.90% → 54.67% (4,888). Reported the same, and
  read correctly (the primary cannot be told from it).
- Floor: 43.0% of D games under 5 against 41.8% of control and 42.8% of candidate numbers. Reported the same.
- Receiving points, D v matched non-D: −0.327, z −3.28, 1,240 rows (reported −0.33, z −3.3).

### 5. Report honesty: pass
Leads with pick-right on close pairs, then miss size; pooled and all six seasons shown with 2026 as one of six; thin
cells named; the floor question answered ("no"); says plainly that nothing is there; no claim that anything is wired
or switched on. No clock times appear in the report.

### 6. Scope: pass
`git diff --stat origin/main..HEAD`: only `scripts/dev/rbcheck/{reg,flags,measure,score}.py`,
`reports/rb_checkdowns.md`, `reports/rb_checkdowns.json`, `reports/registry/rb_checkdowns.jsonl`. No file outside
`scripts/dev/rbcheck` and `reports`, so the offline gate was not run (as the brief allows).

## Findings

**Blocking:** none.

**Should fix (not fixed; none changes a number or the verdict):**
1. `reports/rb_checkdowns.md`, Verdict, "`protocol.verdict`: no path" bullet. "No path" rests on the registered
   condition that the sound path is open only if G1 passed. With the sound path open the same numbers would return
   `sound` (pooled z −0.8 and targeted z −0.8 are both above −1). The verdict is right as registered, and a term whose
   fitted slope is negative has no sound basis anyway, but the report should say in one line that it is the failed
   G1, not the z bars, that keeps the sound path shut.
2. `scripts/dev/rbcheck/measure.py` line 77 (`len(base) < 3`). G1 drops spells with fewer than 3 baseline games,
   which the registration does not mention. Disclosed in Method; recomputed: it drops 0 of 208 spells, so no effect.

**Notes:**
3. `reports/registry/rb_checkdowns.jsonl` lines 1-8: the `commit` field reads 73df9225, the HEAD when `reg.py` ran;
   the lines were then committed as f67c5b2f. Order is intact (timestamps and git history).
4. `scripts/dev/rbcheck/flags.py` line 173: rows of 2020 get D = False (404 of them would be D). They are outside the
   2021-26 frame and never fitted or scored; no effect.
5. `flags.py` line 137: for a spell first seen at k > 0 the anchor is his first counted game in the 16-game window,
   which can be an old spot start, so G1's "6 games before start 1" may sit well before the D games. Disclosed as
   bookkeeping. G1 is z −0.2 and the hindsight version z +1.2; neither reading passes.
6. Start 1 holds only 55 graded rows because a first start is seldom expected beforehand, so the test is mostly of
   starts 2-4. The report says so.
7. Not rechecked independently: the top-24 `pairwise.hit_rate` figures, the six diagnostics other than the placebo
   (read from the JSON; they agree with the report's table), and the Step 1 share-v-expected cells.

## Verdict as it stands (unchanged)

"There is nothing here: a new QB does not mean more check-downs to the backs, and it does not raise a back's floor.
Nothing is adopted and nothing live changes."
