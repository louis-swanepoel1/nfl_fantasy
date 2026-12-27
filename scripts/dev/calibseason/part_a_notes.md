### Reading the result

- **QB RIDGE 1 → 1000 passes, thinly.** Held for every season it lowers the QB miss by 0.24% (z +1.58) and the
  gain sits among starters (+0.49%, z +2.79). The nested path, which is what the verdict reads, gains almost nothing
  (z +0.03): the value picked on earlier seasons moved between 100 and 3000, so most of the fixed gain is hindsight.
  Close-pair pick-right falls 0.25 points (z -0.95, just inside the bar). 1000 is the second-last value of a grid
  already extended twice and 3000 is within 1 SE of it, so the top of the optimum is not pinned (bootstrap 10 to
  3000).
- **DEF RIDGE 1 → 100 passes** (fixed +0.09%, z +1.46; nested z +0.99; pick-right level). Its curve is not smooth
  (30 is worse than both 10 and 100): the ridge value moves rows across the shift's fixed bins.
- **WR RIDGE 1 → 3 passes on a flat curve** (+0.01%, z +0.22; pick-right +0.09 points, z +2.58). It moves the
  Blend's Base member, so it would need a FIELDS_VERSION bump and a blend-train rebuild for a gain inside the noise.
- **The QB shift is finer than the data supports, but the two measures disagree.** One equal-count bin (a single
  offset) and a high CALIB_MIN (few or no bins qualify) both lower the QB miss (+0.34%, z +2.78 and +0.49%,
  z +3.40; nested z +2.28 and +3.03) and both order close pairs worse (z -2.08 and -2.22). Both picks also sit at
  an edge the registration cannot move past (one bin is the family's floor; CALIB_MIN 320 after two extensions).
  They stand. The scaled-edges diagnostic is level (every scale within 1 SE). A follow-up with its own
  registration would test the form of the QB shift (one offset, none) with miss size and pick-right named together.
- **LAD_EPS and SNAP_DEFAULT stand**: today's values are inside the plateau and the plateau centre is no better
  (LAD_EPS 0.125: -0.01%, z -1.09; SNAP_DEFAULT 0.3: +0.67% on the 309 rows where it fired, z +0.98, but -0.01% on
  all rows and pick-right z -2.50).
- **K**: RIDGE's derived value is today's; no other constant is read at K.
- **matrix.RIDGE** passes at QB (1000), K (10) and DEF (3) on the matrix model's own miss. The matrix model is a
  benchmark, so nothing served moves.

### How the registration was applied where its wording left a choice

- A plateau with an even count takes the middle value nearer the best (the lower on a tie).
- The position test compares optima in grid steps: a position keeps its own pick when its optimum is more than 2 SE
  (joint team-game bootstrap of the difference) from the pooled optimum; otherwise it takes the pooled pick.
- Every nested step reads the final (extended) grid. A nested pick may be that grid's edge.
- A targeted season with one team-game has no standard error and is left out of the targeted pool (SNAP_DEFAULT WR
  2026, 2 rows).
- Seasons before 2021 at QB, K and DEF count in the pooled gain and SE only (`pooled_only`).
- Pick-right is pooled with seasons at equal weight; its z comes from position-week groups.

### Every variant run

Every grid value in the tables was walked at every reader position, plus the probes of the inventory, the four
scaled-edge walks at QB and DEF, and the three single-cell combined walks. Three walks are outside the registered
grids and are not read by the rule: RIDGE 948.7 and 3000.1 at QB (a first run stepped the ridge by the square root
of 10; that run stopped on an error before it finished; with 948.7 as the top value the QB cell read "edge, stands":
fixed +0.24%, z +1.61, nested z +0.22) and CALIB_MIN 427 at QB and DEF (a third extension made by a resumed run;
QB pooled MAE 8.2301 against 8.2216 at 320). The grids were then fixed at two extensions and re-scored.

### Not finished

- No switch is wired for the three passing Base cells or the matrix cells: this task measures; wiring belongs to the
  later task.
- `sim_fit.py` fits its spread around a `matrix.Models` projection when its projection cache is rebuilt. Whether
  the served `data/sim_params.json` depends on matrix.RIDGE was not traced and not scored.
- The protocol's half-step refinement around an optimum was not run (the registration lists the grids and the two
  extensions only).
- The passing values were not re-scored through the Blend. Base only is measured.
