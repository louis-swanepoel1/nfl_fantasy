# WR QB-change lean (Dec 2026)

Branch `claude/wr-qb-lean`, 7 Dec 2026. BACKLOG plan row 6: WR starters on a QB change were still served about 2.8
points too high by the Blend after the blendfix2 round; its in-model forms (`qbd_x`, `qsw_x` in L2) got weights of
about zero. The TE already has a QB-change lean (`reports/blendfix2_round.md`); this tests the same lean at WR.

## Verdict

**Adopted on the sound path.** WR joins `blend_model.QB_LEAN_POS` (now `("TE", "WR")`): this week's WR row of a team
whose expected QB changed takes max(line lean, 0.5) toward own_model, exactly TE's rule.

| Against main's served WR number | Pooled | W/T | 2021 .. 2026 % | 2026 | QB-change rows | QB-change starters | Top 24 |
|---|---|---|---|---|---|---|---|
| control | 0.00% (exactly) | 6/6 | 0 0 0 0 0 0 | 0 | 0 | 0 | 0 |
| **WR QB lean, w 0.5 (primary)** | **+0.08% (z 2.7)** | **6/6** | +0.11 +0.14 +0.04 +0.00 −0.05 +0.26 | **+0.26% (z 2.7)** | **+0.95% (z 2.5)**, n 1,286 | **+1.35% (z 1.0)**, n 112 | +0.04% (z 0.8) |

- Sound path: pooled, 2026 and targeted z are all ≥ −1 (lowest +1.0). Passes.
- 2-SE path: fails only on size (pooled +0.08% is under the 0.5% bar; z 2.7, 6/6, 2026 better).
- The earlier reference (blendfix2, on PR 64's number) was pooled −0.00%, starters +2.07%. On the PR 76 Blend the
  lean does better on all rows (+0.08%) and a little less on the starters (+1.35%).

## Method

- **Base:** main's served WR number after PR 76. The walk-forward file `origin/blend-train:wf/WR.json.gz` (commit
  4dc562e, FIELDS_VERSION 14) on the matrix it was fitted on (the league-points build's rebuilt `mat_WR.npz`, copied
  to `.cache/wrqb/mat`), the shipped series (`train_blend.stored_numbers` "ship", E4+s), served through
  `blend_model.lean_weight_for` / `lean` (blendfix2 `final_eval.served`, the live build's functions).
- **Candidate:** the same, with WR in `QB_LEAN_POS`. QB change is `blend_model.qb_change`: |`qb_good_delta`| ≥ 0.08,
  `q_swap`, or `om_newqb`.
- **Registered before scoring** (`scripts/dev/wrqb/lean_eval.py`, committed first, 40375a9): the primary is w 0.5,
  TE's form; weights 0.25, 0.75 and 1.0 are references only and were never selectable.
- Rolling origin 2021–26 (the walk-forward numbers are point-in-time); identical graded rows (13,068), paired, SE
  clustered by team-game, seasons pooled equally (`score.compare`). The control scores exactly 0. Starters: the
  week's top 24 WR by base or candidate. The code as wired was then run on the same rows: equal to the primary on
  every row.

## Tables

**References (not selectable):**

| Weight | Pooled | W/T | 2026 | QB-change rows | Starters |
|---|---|---|---|---|---|
| 0.25 | +0.05% (z 3.4) | 6/6 | +0.13% (z 2.9) | +0.56% (z 3.2) | +0.90% (z 1.5) |
| **0.5 (primary)** | +0.08% (z 2.7) | 6/6 | +0.26% (z 2.7) | +0.95% (z 2.5) | +1.35% (z 1.0) |
| 0.75 | +0.08% (z 1.7) | 5/6 | +0.35% (z 2.5) | +0.88% (z 1.5) | +1.20% (z 0.6) |
| 1.0 | +0.05% (z 0.8) | 5/6 | +0.41% (z 2.1) | +0.45% (z 0.6) | +1.13% (z 0.4) |

0.5 is at the top of the curve on the rows it touches; no reason to revisit the registered weight.

**By part of the rule (primary; the parts overlap except "delta only"):**

| Part | Rows | Gain | Starters |
|---|---|---|---|
| quality index change only | 900 | +0.72% (z 1.5) | +0.96% (z 0.5), n 64 |
| last game's passer ruled out (`q_swap`) | 328 | +1.25% (z 1.8) | +2.24% (z 0.8), n 43 |
| new starter (`om_newqb`) | 154 | +1.28% (z 1.0) | −0.00%, n 20 |

**Event subsets (`own_views`), primary vs base:**

| Subset | Rows | Gain | Starters |
|---|---|---|---|
| QB change | 1,286 | +0.95% (z 2.5) | +1.35% (z 1.0), n 112 |
| A key teammate out | 3,526 | +0.16% (z 2.2) | +0.16% (z 1.2), n 539 |
| Returners | 1,734 | +0.12% (z 0.8) | +0.64% (z 1.0), n 73 |
| A new team | 30 | −3.72% (z −2.1) | none |

The new-team subset is 30 fringe rows (8 moved, −2.1 points in all, mean error 2.3); it is not a bar and has no
starter.

**What is left of the gap.** Leftover on the QB-change flag (actual regressed on the number and the flag; points, z
by team-game), and mean number − actual on QB-change starters (n 104, top 24 by base):

| | Base | With the lean | own_model |
|---|---|---|---|
| Leftover, starters | −2.72 (z −3.6) | −2.55 (z −3.4) | −2.58 (z −3.4) |
| Leftover, all rows | −0.30 (z −1.8) | −0.36 (z −2.2) | −0.31 (z −1.9) |
| Starters, number − actual | +1.12 | +0.95 | +0.81 |

The lean takes the Blend to about own_model's level on these starters, and no further: **own_model is itself too high
on WR QB-change starters by about 2.6 points given its number.** Closing the rest is a champion (own_model) question
about how a QB change moves a lead receiver, not a Blend one. Recorded for the research queue.

## Live rows (Week 13's saved build)

`scripts/dev/wrqb/live_check.py` re-finishes the saved Week 13 member copy (`blend_live_2026_13.json`, every row's
members and kept fields) with main's exports, before and after:

| Kind | WR rows | Moved | > 0.5 | > 1 | Largest |
|---|---|---|---|---|---|
| this week | 182 | 36 | 12 | 3 | +1.55 |
| next week | 199 | 0 | 0 | 0 | 0 |
| TE (both kinds) | 216 | 0 | 0 | 0 | 0 |

Largest movers this week: Kevin Austin Jr. 0.75 → 2.30, Jaylin Lane 5.09 → 3.90, Drake London 14.63 → 15.78, Josh
Downs 7.53 → 6.62, Jordyn Tyson 6.77 → 7.52 (each half way to own_model's number). The copy's champion is the
pre-PR 76 own_model, so the sizes are indicative; the mechanism is the served one.

## Served path

- One function: `blend_model.lean_weight_for` (called by `Blend.from_members` and `blend_live.finish`), now with WR
  in `QB_LEAN_POS`. Scope as TE: this week only (`blend_live.QB_LEAN_KINDS = ("this",)`). Next week and the neutral
  game get the line lean only, which is what was tested (the walk-forward history is this week's number; a
  next-week QB-change lean has no history to test on). Live and next week therefore treat the QB change exactly as
  TE's already do.
- Fast = full: the QB-change fields are already in `blend_live.ROW_KEEP`, so a fast build re-leans from the private
  copy; a test pins it for WR.
- **Output guard:** unaffected. `_output_guards` compares `median_raw` (the number before any lean) with own_model,
  so the band check (WR next week +0.50 against +0.87) does not move; next week isn't QB-leaned anyway. The lean
  pulls this week's served number toward own_model, so if anything the served gap narrows.
- The ledger already records `lean` and `median_raw`, so `grade_ledger.lean_vs_raw` grades it apart.
- **No store rebuild.** The lean is applied at serving; members, exports and walk-forward files are unchanged.
  Nothing to push to `blend-train`.

## Tests

`tests/test_blend_derived.py` `QBLean`: registration `("TE", "WR")`; the weight at WR (QB change 0.5, none 0, next
week 0, max with the line lean, RB 0); `finish` at WR this week and next; a new `test_wr_fast_equals_full`. Removing
WR from `QB_LEAN_POS` fails four tests; extending the lean to next week fails two.

## Files

- `scripts/blend_model.py` (`QB_LEAN_POS`, comments), `tests/test_blend_derived.py`.
- Gate: `python3 scripts/dev/gate.py --no-numpy`: 2,557 tests OK (67 skipped), network blocked, numpy hidden.
- `scripts/dev/wrqb/lean_eval.py` (research, numpy), `scripts/dev/wrqb/live_check.py` (live rows, standard library).

## CLAUDE.md line (for the chief of staff)

Under the Blend gaps line: "A WR or TE row whose team's QB changed this week takes the line lean's full weight, 0.5,
toward own_model (`QB_LEAN_POS`; WR from Dec 2026, `reports/research_wr_qb_lean.md`: +0.08% z 2.7, 6/6, QB-change
starters +1.35%). What's left on WR QB-change starters (about 2.6 points) is own_model's own."
