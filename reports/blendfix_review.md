# Review: blendfix round (line lean + expected-starter quality inputs), 6 Dec 2026

Independent review of `claude/blend-lines` (build commits 78785d2..c4739a1) and the unpushed `blend-train`
commit 94aaeb5 in the `bt` worktree. Everything below was re-run or spot-checked, not read off the builder's
report (`reports/blendfix_round.md`).

## Verdict: merge, but follow a fixed order for merging and pushing (blocker B1), and fix S1–S3 soon after (S6 is older than this PR but showed up here)

The code is correct as far as I could break it. The lean is applied once, on every path that serves a blend
number. The guards still catch what they caught before. The adoption tables reproduce to the digit, with the
no-change control at exactly 0. Every new rule except one fails a test when deliberately broken. Standard-library
runtime with numpy hidden is fine, and the gate passes.

The one blocker is about rollout, not code. Which goes first, the PR merge or the `blend-train` push, decides
whether Tuesday's training run (13:17 UTC, 8 Dec) fails safely or quietly corrupts the walk-forward store.

## Blocker

### B1. Merge the PR first, then push `blend-train` 94aaeb5, both before Tue 8 Dec 13:17 UTC (and never push it first)

Scheduled training runs use **main's** code against the `blend-train` stores. I ran both orders:

| State on Tuesday | What happens (preflights run; extend behaviour read from main's code) |
|---|---|
| PR merged, 94aaeb5 pushed | New code, tagged walk-forward files: the preflight for week 13 says `{'RB': [13], 'WR': [13], 'TE': [13]}`, todo=true. Correct. |
| PR merged, 94aaeb5 **not** pushed | New code, untagged files: the preflight stops with "fitted with extra inputs [] ... rebuild it from scratch". A safe, loud failure. Pushing 94aaeb5 (still a fast-forward of `origin/blend-train` 40c7f7d) and re-running by hand fixes it. Exports stay at W13: W14 builds serve them normally, W15 and W16 with a warning, and W17 refuses them (`MAX_MISSED_FITS` 2). |
| 94aaeb5 pushed, PR **not** merged | Main's old code accepts the tagged files (I ran main's `train_weekly.py preflight` on the `bt` worktree: todo=true, weeks [13]). Old `extend` rewrites the store dict in place, so it **keeps** the `inputs: {extra: [...]}` tag but fits week 13's L2 without the extra columns. The result is a file tagged "with extras" that holds one week from the old design. After the merge, `check_wf_inputs` and `check_inputs` both pass it, so the shift and the stacks quietly mix two designs. Old code also writes an old-style W14 export to the branch. |
| Neither | Main trains a W14 old-style export on the old file. After a later merge, `blend-train` has moved, so 94aaeb5 is no longer a fast-forward. Its binary walk-forward files can't be rebased, so they must be rebuilt (WR about 16 min, TE about 9). Until then the new code's preflight fails every week. |

How I confirmed it: `train_weekly.py preflight` from the new code on the `bt` worktree (weeks 12, 13 and 14) and
on an archive of `origin/blend-train`; the same from a `git archive origin/main` snapshot on the `bt` worktree;
read `train_blend.extend` on main (it mutates `st` and writes it back).

**Fix:** a procedure, not code:
1. Merge the PR.
2. Push 94aaeb5 straight away (it fast-forwards now).
3. Run one full board build (a manual dispatch) before the next team-news window. See N1.

Do all of this before Tuesday 13:17 UTC; the Wednesday catch-up has the same exposure. To guard against the bad
order for good, tag each week entry with its inputs as well (`st["weeks"][tag]["inputs"]`). Then `check_inputs`
can refuse a file in which any week was extended without the extras. Old code wouldn't write that field, so a
week it added would show up.

## Should fix

### S1. Next week's lean, and its half share in later weeks, was never evaluated

`LEAN_KINDS = ("this", "next")`. The research tested the lean only on this-week rows: `evaltab.py` and
`cand_eval` score the shipped this-week number. The research report leaves next week open ("Decide whether next
week takes it too", `research_blend_lines.md` line 357). Two things follow:
- Next week's value uses the `later` recipe (E4 at WR, E6 at RB and TE), on look-ahead lines that are noisier
  than the closing lines the research scored.
- `later_weeks.later_value` makes every week after next 0.5 × next week's mean + 0.5 × the neutral value. So half
  of next week's lean carries into the rest of season, and from there into waivers, trades, Future lineups and
  league odds (all through `Ctx.ros_live`).

The effect is small in practice: the builder's live Week 14 had no WR or TE row moving more than 1 point. But it
was never measured. **Fix:** score the lean on the history's next-week rows (the guard notes say next-week rows
exist point-in-time from 2022), or set `LEAN_KINDS = ("this",)` until that is done. The tests pin
`{"this", "next"}`, so change them with it.

### S2. The ledger can't tell a leaned number from an unleaned one

`merged()` copies only `median`, `mean` and `recipe`, and the recipe string is unchanged (for example "E4+s").
The ledger records `own_model: "blend"`, the recipe, `own_pts` (own_model's number, correct) and `healthy_pts` /
`mean_pts` (now leaned). Nothing records w or the number before the lean. Both parts went in on the
sound-and-not-harmful path, which requires a full check after 4 graded weeks. `grade_ledger.py` can grade blend
against own_model, but it can't isolate the lean or show its live effect.

**Fix:** carry `lean` (w) and `median_raw` into the values entry and the ledger entry, or mark the recipe (for
example "E4+s+l"). The factor table and `adjustments()` already explain own_model's number rather than the
served one. That predates this PR, but the lean widens the gap (see N6).

### S3. The overlay quietly accepts a newer export without the extra inputs

`train_weekly.check_export`, used by `overlay` in both board.yml and the training job, calls only `BM.load`. A
newer old-style WR or TE export on `blend-train` would replace the new one in data/models with no warning. I
confirmed that new code loads and scores an old export with numpy hidden (it leans, with no extras). That is
exactly the W14 export the "neither" or "push first" orders in B1 would produce. Part B would then be silently off
in production while the PR description says it is on. **Fix:** call `check_export_inputs` in `check_export` (or
in `overlay`), so the overlay keeps data/models' export and logs why.

### S4. One new rule has no test: the matrices step's null-share check

I deliberately broke 21 rules in a copy of the tree. All but one failed at least one test (see Tests). The
survivor: `if any(v > 0.5 for v in null.values())` replaced by `if False:` in `train_weekly.step("matrices")`
passes every suite. **Fix:** a small test that feeds `step("matrices")` a stub `D.Mat` whose extra column is
mostly NaN.

### S5. CLAUDE.md and BACKLOG don't record the new rules yet

The working agreement says to update CLAUDE.md briefly when a rule changes. Neither part is in it: the lean (its
constants, this and next week, never on a neutral game) and the starter-quality inputs (L2 only, WR and TE).
Also missing: the sound-path follow-up, a full check after 4 graded weeks for both parts at all three positions,
with TE's lean −0.02% (z −0.6) on watch. The BACKLOG item "Owner's call: wire `c_imp`..." is still open.
Reviewers don't edit these files; the chief of staff should.

### S6. Found in passing, and outside this PR: full and fast builds disagree on the RB rank gate, after kickoff too

On the live check, the full build (21:19 UTC) served every RB on the rank-free recipe. The fast build about 30
minutes later, reading the same rank file, served 98 of 105 on the ranked recipe. Its this-week numbers moved by
up to 3.1 points with own_model unchanged, including players whose games had kicked off at 18:00 (Loveland,
Gainwell, Tuten). That breaks "pre-kickoff values don't change after kickoff" for `pv` and the sims; the page
itself shows the ledger's frozen entry. The lean isn't involved (w 0 on every large mover), and this PR doesn't
touch the rank code. A likely suspect is a field the 3-day gate reads (`blend_model.game_date`: `gameday` against
`kickoff_utc`, or `now`) that differs between `facts_rows` and `fast_rows`. **Fix:** a separate job. Compare one
RB row's `add_ranks` inputs on the two paths, and freeze the ranked/unranked choice for a kicked-off game at its
pre-kickoff value.

## Notes

### N1. The first team-news build after the merge falls back to own_model for RB, WR and TE
`_read_copy` rejects a saved copy whose export sha differs, so the whole copy goes ("copy_changed"). The WR and
TE exports change in this PR, and the copy in `.cache` now dates from the old exports: before my run, the
17:15 UTC copy held `WR 28603f6c…` against the new `713b5640…`. So a fast build before the first full build
after the merge serves own_model for all three positions, with a page warning. This is the existing design for
any export change, but it argues for a manual full build right after merging (B1, step 3). An old-format copy
also lacks `implied`, so even without the sha change a fast build would serve it unleaned until the next full
build.

### N2. The argument that M1's loss was seed noise: what a fair reading is
I recomputed it from the builder's saved block refits (WR, 13,068 rows; low-QB-tercile starters n 481):

| M1 comparison | Pooled | Low-QB starters |
|---|---|---|
| with inputs vs without, seed 1 | −0.10% (z −1.2) | −1.36% (z −3.5) |
| without inputs, seed 2 vs seed 1 | −0.05% (z −0.6) | −0.78% (z −2.2) |
| with inputs vs without, seed 2 | +0.04% (z +0.4) | +0.38% (z +1.1) |
| with inputs seed 2 vs without seed 1 | −0.01% (z −0.1) | −0.40% (z −1.0) |

A reseed alone moves the subset by 0.78% at z −2.2. So M1's effect can't be told from refit noise with two seeds,
and the two-seed average is mildly negative (pooled −0.03%, subset −0.49%). This does **not** show the inputs are
harmless in M1; it shows the test can't tell. The choice of "L2 only" was made after seeing results, but
it is the conservative arm: M1 stays byte-identical to the shipped member, and only L2's change needs evidence,
which it has on its own (+0.02%, z 2.5, 6/6, deterministic, no seed). The multiplicity is small, since two
designs were compared. A fair reading is that part B is a sound-path adoption at WR, level at TE, and M1 with the
inputs is untested rather than shown worse.

A wider lesson for future rounds: clustered SEs on a tree member's subset understate refit-seed variance (z −2.2
from a seed alone). Use two or more seeds for any tree-member decision on a subset.

### N3. The lean's constants: in-sample selection is limited
The research says the three weight forms (`c_imp`, `c_sp`, `c_both`) were registered before scoring, and `c_imp`
was picked as the best behaved. That is mild selection on the same 2021–26 rows, and it is consistent with the
sound path. It is not a 2-SE result anywhere, as the builder states.

### N4. History scores closing lines; live builds use current lines
`implied` in history is nflverse's closing line (`t_g_implied`). Live it is today's line, and next week's row uses
a line a week ahead. This applies to every line input (they sit in `LIVE_DIFFERENT`), not just the lean. Lines
that move toward the extremes by kickoff mean the live w is a little smaller than the w the research measured.

### N5. A row with no expected starter can't produce a null input
`qb_quality.row_factors` gives `now = 1.0` when there is no starter. So `qb_good` is 0.0 (a league-average QB) and
both products are 0, never null. The training null share of all five columns is 0.0. "No expected starter"
therefore reads as "average QB", not as missing, and the column guard's null test (a jump over 0.3) can't fire
on it. That is acceptable, but a QB-change week with an unknown starter isn't flagged to L2.

### N6. Factor table and adjustments
`p["matrix"]["factors"]` and `adjustments()` still explain own_model's number, as a percentage of `healthy −
points`, where `healthy` is the blend's served number. This predates the PR (the blend went in on 6 Dec), but
the ledger comment "intercept + each factor's points = healthy_pts" was already untrue for blend rows and is
further off now.

### N7. Things checked that are correct
- **Exactly one lean, on every path.** `finish()` is the only caller of `from_members(implied=...)` at runtime.
  `healthy()` results feed only the saved copy; the served numbers come from `_entry_blend` → `finish` in
  `_merge_kind`, once for each of mv, pv and nv. `model.blend_values` runs once per shared Ctx (`shared(ctx,
  ("blend", wk))`), so other teams' boards reuse it, and a second `build_board` call can't lean twice. The
  next-week cache (`next_values_*`) is written before the blend, as raw own_model, so a fast build doesn't lean
  twice. Waivers, trades, Future lineups, league odds and `Ctx.ros_live` all read `ctx.matrix_values` /
  `pregame_values` / `next_values`.
- **Coherent numbers.** The median and the mean lean toward the champion's median and mean by the same w. Both
  are floored at 0, and the gap between mean and median becomes (1−w)·blend gap + w·champion gap. Ranges are
  rebuilt downstream from `healthy_pts` and `exp_pts` (`sim.published_range`), so they follow. In my live check
  every leaned median sits between the unleaned blend and the champion (see below).
- **A neutral game, a missing line, a fallback position.** A neutral row never leans (`LEAN_KINDS`). A game with
  no line gets implied = 44/2 = 22 in `matrix.common` (w 0), and a None or NaN implied total gives w 0. A
  position that fell back (load, inputs, column, output or coverage guard) is left out of `models` before
  `_merge_kind`, so it isn't leaned. An absurd total (0 or 60) gives w = 0.5, the cap, which is bounded.
- **Kicked-off players.** The page shows the ledger's frozen pre-kickoff entry (`use_published`). `pv` is
  re-blended each build with the copy's members and the row's implied total. That total is the schedule line,
  fixed after kickoff, so the lean adds no change after kickoff beyond what the blend already had.
- **Output guard on the unleaned number.** Right: the band was fitted on unleaned walk-forward numbers, and the
  lean only moves the number toward own_model, so a fault in the blend still shows in `median_raw`. It is tested,
  and a mutation that guards on the leaned number fails `test_output_guard_reads_the_number_before_the_lean`.
- **Influential lists.** WR: `om_qvol`, `qbq_x_tsh`, `qbq_x_xtgt` in both recipes (18 columns). TE later weeks:
  `qbq_x_tsh`, `qbq_x_xtgt`, `qb_good`. TE this week: none, since the ranked recipe's influence sits elsewhere.
  The input profile has all five columns at both positions.
- **Point-in-time.** The five inputs are the champion's own fields (`own_model.add_fields`; `qb_good` from
  `qb_quality.row_factors` on `qb_context.expected_starter`), stored through the same legacy group as the
  champion's inputs. In history they are as point-in-time as the champion's RB inputs, which already use them.
  I didn't re-audit `qb_context`'s history.
- **Training store.** `champ.py`'s bytes are in every legacy feature's src_hash, and the group hash includes the
  names. Tuesday's job therefore rebuilds the legacy group (and `unplayed`) for 2020–26: about 2–3 minutes going
  by the builder's log, well inside the 90-minute limit. RB's matrix columns are sorted by name and RB's set is
  unchanged, so RB's M1 is not reshuffled. RB's export now reports `registry_changed: true` (verify step); that
  is a log note by design.
- **Walk-forward files.** The rebuilt files are a third the size because they drop the old bake-off series (A3,
  A4, E3, H1, H3, H5, L3, L5) that WR and TE no longer read (`stored_numbers` reads champ, L2, M1, E4 / E6, R3,
  R3m). M1 is identical to the old file (max |diff| 0.0 at WR and TE), and `champ` now covers every row.

## What I ran

| Check | Result |
|---|---|
| `python3 scripts/dev/gate.py --no-numpy` | 2,306 tests OK (51 skipped), 222 s |
| The six relevant suites with numpy (`test_blend_lean`, `_extra_train`, `test_fs_champ`, `test_train_workflow`, `test_blend_live`, `test_blend_model`) | 236 OK (1 skipped) |
| 21 deliberate breaks, in a copy of the tree | 20 caught, 1 missed (S4) |
| `evaltab.py A WR RB TE` and `evaltab.py B WR` on the builder's rebuilt files (the same sha256 as `bt`'s) | Every number in the builder's tables reproduced; controls exactly 0; clustered by team-game (`score.compare`, `M.cluster`) |
| The M1 seed check (N2) | Recomputed from the saved refits |
| Cross-loads with numpy hidden: new code with old export, new with new, old (main) with new | All load and score. Old code with the new export: the live rows lack the extras, so `missing_cols` gives `file_mismatch` and own_model serves (a graceful fallback). The overlay never pulls `bt`'s W13 export into main (a tie keeps data/models). |
| `train_weekly.py preflight` (new code: `bt` at weeks 12/13/14, `origin/blend-train` at weeks 12/13; main's code: `bt` at week 13) | See B1 |
| `train_weekly.py _step verify 2026 12` | All three load; RB `registry_changed` true |
| Live check, Week 13: one full build and one fast build | See below |

The deliberate breaks, each caught unless marked: the formula without a dead zone, centred on 21 or one-sided; a
missing total read as 0; QB/K/DEF leaned; the mean not leaned; the champion's median and mean swapped; neutral
leaned; next week not leaned; the copy without `implied`; the guard reading the leaned number; raw equal to
leaned in `finish`; M1 reading the extras; extras beyond the top 15 dropped from the guard; `train_blend.check_inputs`,
`check_wf_inputs` and `check_export_inputs` made no-ops; the store without the extras; a product built on the
wrong factor; TE dropped from `INPUT_EXTRA`; **the matrices null check off (missed)**.

## Live check (Week 13)

I ran one full live build with `blend_check.py --switch on` (21:19 UTC, 6 Dec, 395 rows). It took 291 s, with a
peak of 4.45 GB and a blend step of 75.9 s. Every RB, WR and TE row was served: mv, pv and nv were all at full
coverage. There were no warnings, every input, column and output guard passed (next week included), and RB was
flagged `registry_changed` (log only). I reverted `data/trade_values_history.json` afterwards.

I measured the lean on its own: each row in the build's saved copy was finished with and without its implied
total, through the same `finish()` the build uses.

| Kind | Rows | Leaned (w > 0) | Moved > 1 point | `median_raw` = unleaned number | Leaned median between blend and own_model |
|---|---|---|---|---|---|
| This week | 394 | 175 | 5 | all | all |
| Next week | 423 | 37 | 1 | all | all |

The biggest movers:

| Player | Kind | Implied | w | Blend → served | own_model | Makes sense? |
|---|---|---|---|---|---|---|
| Kevin Coleman Jr. (MIA WR) | this | 10.0 | 0.50 | 5.13 → 3.83 | 2.53 | Yes: the lowest implied total of the week, a depth receiver |
| Jahmyr Gibbs (DET RB) | this | 30.5 | 0.31 | 28.20 → 29.27 | 31.70 | Yes: the top offense, the blend's flatter line slope |
| Jaylen Wright (MIA RB) | this | 10.0 | 0.50 | 5.96 → 4.89 | 3.83 | Yes |
| DJ Herman (MIA RB) | this | 10.0 | 0.50 | 1.35 → 2.40 | 3.46 | Questionable: the lean moves him **up** at a 10-point total, because own_model is above the blend there. The lean pulls toward own_model, not toward "fewer points"; correct as specified, but it shows the lean is a model blend, not a line effect. |
| Jaxon Smith-Njigba (SEA WR) | this | 29.25 | 0.24 | 21.77 → 22.83 | 26.24 | Yes |
| Chris Bell (MIA WR) | this | 10.0 | 0.50 | 4.45 → 3.48 | 2.50 | Yes |
| Caleb Douglas (MIA WR) | this | 10.0 | 0.50 | 7.54 → 7.00 | 6.46 | Yes |
| Jahmyr Gibbs (DET RB) | **next** | 31.1 | 0.34 | 25.87 → 28.10 | 32.45 | The single biggest move of the build, on a recipe and line the lean was never scored on (S1) |

The owner's pair, served: McConkey 7.66 (w 0.07 at implied 17.75; own_model 9.40) and Douglas 7.00 (own_model
6.46). McConkey now starts at FLEX and Douglas sits on the bench. Etienne 8.94 and Chase Brown 12.26 are
unleaned (w 0). Douglas's unleaned blend is 7.54 on this build, against 8.97 (with B) on the builder's earlier build; that
difference is between builds, not from this PR. The lean's own share of the flip is 0.54 points.

Then I ran a fast team-news build from that build's saved state (`--fast`, about 30 minutes later). It was
fast end to end (`fast_rows: true`), took 10.8 s with a peak of 2.5 GB, served every row, and gave no warnings
and no fallback. Next week's numbers matched the full build exactly (max |diff| 0.0), so the copy's `implied`
re-leans as the full build did. This week, 156 rows moved while own_model didn't, by up to 3.12 points (Loveland
9.08 → 5.96, Pierce 7.20 → 4.66, Gainwell, Tuten, Mitchell). **The lean is not the cause:** w is 0 on all five of
those rows (implied totals 19.75–23.75). The cause is the rank member. The full build served RB on the rank-free
recipe (E3+s, 105 of 105); the fast build served the ranked one (R3+s, 98 of 105) from the same
`db_fpecr_latest.csv`, which wasn't refetched. TE's rank input moved too. See S6.

## What I couldn't check

- **A real weekly run end to end.** Week 13 isn't graded yet (MNF is still to play), and the job writes into a
  `.cache` shared with other worktrees. I ran the preflight and the verify step, not refresh → store → extend →
  current. Tuesday's run is the first real one.
- **A cold rebuild of the legacy group in CI.** Only the builder's local timings (2–3 minutes).
- **The lean on history's next-week rows** (S1).
- **A re-audit of `qb_context.expected_starter`'s point-in-time behaviour.** I relied on the champion's earlier
  audits.
