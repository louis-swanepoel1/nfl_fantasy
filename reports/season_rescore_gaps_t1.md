# Season re-score gaps, T1: triggered recency by season (25 Dec 2026)

Owner, 25 Dec 2026, to "Should I re-score WR triggered recency season by season to close that last gap?": "Yes".
Research only: nothing live changed, no switch touched.

Tool: `scripts/dev/rescoregaps/trig.py` (`prep`, `register`, `score`), helpers `scripts/dev/rescoregaps/common.py`
(`per_season`, `pooled`, `close_pairs`, `result`, `record`). Registry: `reports/registry/season_rescore_gaps.jsonl`
(primaries registered in ea817751, the flat-weight diagnostic in da460cf9, both before any score). Numbers:
`/tmp/claude-0/s/411218860976/scratchpad/rescore2/trig/results.json` (scratch; the registry lines hold the same).

## Answer

- **WR: no season is below z −2 for the trigger as main serves it today.** The worst is 2023 (z −1.72).
- **RB: no season is below z −2.** The worst is 2025 (z −1.54).
- **TE: no season is below z −2.** The worst is 2026 (z −1.39).
- **But the WR decision as it was recorded on 16 Dec (a flat 0.10 on every moved row) does have one: 2023, z −2.46**
  (z −2.55 on the 16 Dec walk-forward). Main no longer serves that form: since 23 Dec `DERIVED_R1` gives a WR row
  whose trigger is a QB change a weight of 0.5 (`R1_DERIVED["trigger_w"]`), 634 of the 3,821 moved rows. With it,
  2023 reads z −1.72 and the rule passes. So the "not re-checkable" WR line would have been a reverse flip in the
  form it was recorded in, and is a pass in the form that is live.

A = the served this-week number with the trigger off, B = the same with the trigger on. Gain + = B better.

| Pos | Rows (moved) | Base MAE | Pooled gain | Pooled z | Pick-right, close pairs A → B (pairs) | Pairs re-ordered: right A / B | z by season 2021 .. 2026 | Moved rows z | Seasons won or tied | protocol.verdict | Live |
|---|---|---|---|---|---|---|---|---|---|---|---|
| WR, as served (primary) | 13,479 (3,821) | 4.440 | +0.0004 pts (+0.008%) | +0.26 | 53.24% → 53.21% (119,688) | 4,360: 2,192.5 / 2,167.5 | +0.88 −0.16 −1.72 +0.46 −0.12 +0.81 | +0.31 | 5 of 6 | adopt, sound path; no season blocks | on |
| RB (primary) | 7,967 (2,366) | 4.447 | +0.0008 pts (+0.018%) | +0.56 | 54.50% → 54.49% (36,951) | 1,235: 618 / 617 | +1.60 −0.62 +0.84 +0.05 −1.54 +0.83 | +0.65 | 5 of 6 | adopt, sound path; no season blocks | on |
| TE (primary) | 8,084 (2,140) | 2.933 | −0.0003 pts (−0.009%) | −0.40 | 56.16% → 56.10% (81,415) | 577: 313 / 264 | −0.54 −0.48 +1.13 −0.21 −0.08 −1.39 | −0.46 | 5 of 6 | adopt, sound path; no season blocks | on |
| WR, flat 0.10 (diagnostic) | 13,479 (3,821) | 4.440 | −0.0004 pts (−0.009%) | −0.49 | 53.24% → 53.20% (119,688) | 2,839: 1,443.5 / 1,395.5 | −0.22 −1.22 **−2.46** +1.59 −1.08 +1.90 | −0.18 | 3 of 6 | no path: 2023 clearly worse (diagnostic, never adoptable) | not served |
| WR, flat 0.10, 16 Dec base (diagnostic) | 13,331 (3,759) | 4.443 | −0.0003 pts (−0.008%) | −0.43 | 53.00% → 52.98% (118,402) | 2,658: 1,345 / 1,313 | −0.06 −1.35 **−2.55** +1.63 −1.03 +1.96 | −0.01 | 3 of 6 | no path: 2023 clearly worse (diagnostic) | not served |

- Miss size: level at every position (pooled z between −0.5 and +0.6; the largest effect is 0.02% of the error).
- Pick-right on close pairs (same position and week, A's two numbers within 1.0): the trigger is level to slightly
  worse everywhere, 0.02 to 0.06 points of a percent. On the pairs it re-orders it is a coin: WR 49.7% right against
  50.3% for no trigger, RB 50.0%, TE 45.8% (264 of 577; the only one that leans, about 2 SE of a coin if the pairs were independent, which they are not).
- The control (A against A) is exactly 0 at every position and season, asserted in `compare` and recorded.
- The verdict is `protocol.verdict` only (rule `season-equal-r2-2026-12-24`, `season_check`), with the registry entry.
  Every recorded result holds six seasons with gain, SE, z and n, the pooled reading, the moved rows (pooled and by
  season), wins or ties, the season check, pick-right, the base MAE, the verdict and the source.

## Data source

- Walk-forward: `origin/blend-train` **f70a1bd8** (`wf/<pos>.json.gz`), the tip on 25 Dec and the export a build on
  main takes today. It differs from the FIELDS_VERSION 19 rebuild **c599230e** only in the 2026 Week 15 rows (one
  `extend` run: WR 146, RB 87, TE 98 keys). The files in the tridirect, basecheap and splitrebuild caches are all
  c599230e, identical to each other, so the tip was read from git into scratch.
- Matrices and rank columns: the FIELDS_VERSION 19 store in `tridirect/.cache/blend` (the same `mat_*.npz` in all
  three worktrees), linked or copied into scratch; nothing was written outside scratch.
- Leans as served: `trigrec/score.py base_served` (imported, `main()` never called) with main's `blend_model`
  (`DERIVED_R1` on).

## Row counts against 16 Dec (WR 13,331 rows, 3,756 moved)

- Today: 13,479 rows, 3,821 moved. The 148 new rows are 2026 Week 15, graded since (2026: 1,867 rows against 1,719).
- On the 16 Dec walk-forward the same 13,331 rows come back; 3,759 move, 3 more than then, because the trigger
  columns are read from the rebuilt store (FIELDS_VERSION 19), not the 16 Dec matrix, which no longer exists.
- RB 7,967 (2,366 moved) against 7,876 (2,323); TE 8,084 (2,140) against 7,984 (2,103): the same extra week.

## Tie-back to the 16 Dec numbers (WR, flat 0.10, d5ba8d2 walk-forward)

| | Pooled | 2026 z | Won or tied | 2021 .. 2026, % of the error |
|---|---|---|---|---|
| Recorded 16 Dec | −0.01% (z −0.4) | +2.05 | 3 of 6 | −0.00 −0.06 −0.10 +0.09 −0.05 +0.08 |
| Rebuilt today | −0.008% (z −0.43) | +1.96 | 3 of 6 | −0.00 −0.06 −0.10 +0.08 −0.05 +0.08 |

A partial rebuild: the 16 Dec walk-forward series and leans (`DERIVED_R1` off), on today's matrix rows and Base
number. It reproduces the record to the rounding, so the missing z values can be read from it: 2022 −1.35,
2023 −2.55, 2025 −1.03.

## Deviations from the registered spec

1. **The WR primary's wording holds two things that are no longer both true**: "as main serves it" and "weight
   0.10". Main serves 0.5 on QB-change rows at WR. The primary was scored as main serves it (the live function,
   default arguments), which is also "blend_model.trigger_recent unchanged". The flat 0.10 reading was registered as
   a diagnostic (`wr_w010_flat_no_r1`) before scoring and is reported beside it.
2. The 16 Dec diagnostic is a partial rebuild (above), not the 16 Dec matrix.
3. The base is `base_served` as registered: it has no high-line lift (RB, TE; 16 Dec's base had none either). The
   lift multiplies the number before the trigger, so it scales both sides of the comparison on those rows.
4. One primary per idea, as the brief read it; three primaries were scored (WR the project primary).

## For the coordinator

- The WR line in `season_rule_rescore` can move from "not re-checkable" to a recorded pass on the live form, with
  the note that its flat form fails the season check in 2023. If `DERIVED_R1` were ever turned off, WR triggered
  recency would go back to the flat form and its 2023 block (I did not check whether a test covers that).
- TE: 2026 is the weakest season (z −1.39), inside the rule. The trigger loses 49 of the 577 close pairs it
  re-orders; worth a look at season end, not a block.

## Tests

`python3 -m unittest tests.test_trigger_recent tests.test_protocol`: 63 tests, OK. The two new scripts import numpy
and the repo's own modules only, and no build imports them.
