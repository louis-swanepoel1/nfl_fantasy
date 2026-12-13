# WR rank member in the Blend: independent review (8 Dec 2026)

Reviewed: branch `claude/wr-rank-member` at 9d3d2bd (7 commits on `claude/daily-bundle-1208`), build report
`reports/wr_rank_member_build.md`. One fix added here (4fdb25e). Nothing pushed.

## Verdict

**Adopt, on the sound-and-not-harmful path, as a "not harmful" change and not as a gain.**

- The build report's numbers reproduce exactly, the weight is fitted point-in-time, and the live path serves
  what was measured.
- The +0.28% is a six-season figure that comes entirely from 2021–24. On 2025–26 alone the member is level:
  −0.09% (z −0.65, 3,760 rows). At today's weight (0.15) the expected live gain is about zero.
- It should be recorded as "level since 2025, weight 0.15 and learned weekly", never as "+0.28%".
- Before merging: publish the WR stores with the code (finding 2), or the Tuesday training job stops for all
  three positions.

## Reproduced

`measure.py walk`, `score` and `stored`, re-run in the worktree's private cache. Every table line in the build
report matches my run character for character; the walk arrays match to 0.0.

| Variant | Pooled | 2021 .. 2026 (%) | 2025 | 2026 |
|---|---|---|---|---|
| control | +0.00% (z 0.0) | all 0.00 | 0 | 0 |
| (c) season weight, 3-day gate | +0.28% (z 2.7) | +0.34 +0.56 +0.75 +0.22 −0.11 −0.06 | −0.11% (z −0.6) | −0.06% (z −0.3) |
| (b) quarter weight, 3-day gate | +0.28% (z 3.6) | +0.55 +0.53 +0.58 +0.27 −0.07 −0.16 | −0.07% (z −0.4) | −0.16% (z −0.6) |
| wired series (`stored`) | +0.28% (z 2.7) | same as (c) | −0.11% | −0.06% |

- Rows: 13,068 graded; gate open 11,326, closed 1,742. Closed rows: max abs difference from today's number 0.0.
- Subsets match the build report: starters 2026 −0.46% (z −1.5), top 12 −0.45% (z −1.5), QB change −0.56%
  (z −1.4), 3-day-old scrape 2026 −1.04% (z −2.0); every pooled subset z ≥ −0.4.
- Checks of my own:
  - I recomputed the statistic separately (per-season paired difference, SE clustered by team-game, equal season
    weights): same numbers. Clustered by week instead, pooled z is 2.5.
  - I rebuilt the rank columns and scrape ages from the history pack and the ledger: identical to the cached file.
- Not independent: the WR matrix and the L2, M1 and Base walk-forward series are the builder's stores; I did not
  refit those members.

## Point 2: is the adoption honest?

It passes the sound path as written: pooled z 2.7, 2026 z −0.3, and the targeted rows (those served the rank)
pooled z 2.7 and 2026 z −0.3. The weight, the shift and the member for week w are all fitted on rows before
week w (`train_blend.rank_weight`, `M.before`); the only hindsight is the choice of 2025 as the break, and that
choice buys almost nothing: a learned weight with no season term gives +0.26% (z 2.4), and placebo breaks at
2022, 2023, 2024 and 2026 give +0.25% to +0.28%. Form and gate were chosen after seeing results, but the room
was about 0.1%: every form I tried lands between +0.17% and +0.30% pooled, positive in 2021–24 and between
−0.2% and +0.03% in 2025–26. The 5 Dec drop is explained and not contradicted: its failing cell (2026 z −1.1)
was marginal and now reads z −0.6 on today's Base, but its real finding, that the member gains only in 2021–24,
still holds for every form including (c).

The 2026 cells below −1 (starters, top 12, QB change, Monday rows) have the opposite sign in 2025 (starters
+0.56%, z 1.8; QB change +0.50%, z 1.5), so I read them as noise, not as a targeted failure.

### Variants I ran (gated unless said; same rows, same statistic)

| Variant | Pooled | 2025 | 2026 | Learned weight 2025 / 2026 |
|---|---|---|---|---|
| (c) as built | +0.28% (z 2.7) | −0.11% | −0.06% | 0.21 / 0.17 |
| Learned weight, no season term | +0.26% (z 2.4) | −0.17% | −0.12% | 0.30 / 0.21 |
| Break at 2022 / 2023 / 2024 / 2026 | +0.25 / +0.27 / +0.28 / +0.27% | −0.18 to −0.12% | −0.11 to −0.08% | |
| Cap 0.33 (as built 0.5) | +0.30% (z 3.7) | −0.09% | −0.05% | 0.19 / 0.17 |
| Cap 1.0 | +0.26% (z 2.4) | −0.11% | −0.06% | |
| Fixed 0.10 | +0.17% (z 5.4) | +0.03% | +0.03% | |
| Fixed 0.15 | +0.23% (z 4.8) | +0.02% | +0.01% | |
| Fixed 0.40 | +0.21% (z 1.7) | −0.47% (z −1.6) | −0.58% (z −1.4) | |
| (c), 2-day gate | +0.22% (z 2.2) | −0.14% | −0.01% | |
| (b), 2-day gate | +0.24% (z 3.3) | −0.09% | −0.08% | |
| 2025–26 rows only: (c) / (b) / no season term | −0.09% (z −0.65) / −0.11% (z −0.68) / −0.15% (z −0.84) | | | |

- A 2-day gate is not better pooled; the Monday 2026 cell does not justify one.
- A small fixed weight (0.10–0.15) is the only form that is not negative in 2025 and 2026. It was found after
  the fact, so it is a research line, not a replacement.

## Findings

1. **Medium, fixed (4fdb25e).** `scripts/blend_live.py:1065` and `:1112` loaded the rank history only when RB or
   TE was on. With both off or refused, a WR export with the member served its rank-free number with no warning.
   - Now loaded for every position whose export has the member (`_ranked_pos`, `blend_live.py:926`).
   - The unreadable-ranks page line names those positions instead of "RB and TE".
   - Tests: WR alone on; no member loads no ranks; the page line; fast and full builds agree on a fresh and a
     stale scrape (not covered before). Mutation W19.
2. **Medium, operational, not a code bug.** `train_weekly.ready` (`scripts/dev/train_weekly.py:418–419`) refuses
   the published WR walk-forward file (96 weeks without R3), and that stops the job for RB and TE too.
   - Confirmed: the old file is refused with the backfill command; the backfilled file passes.
   - `verify` refuses the committed WR export and passes the refit one.
   - Merge and store publication must go together.
3. **Low.** The ranked recipe's shift is the median miss of the stored R3 series (`train_blend.py:807`), whose
   earlier seasons were mixed at weights of 0.40–0.46. The served mix is at 0.15.
   - The export's shift is −0.29; calibrated at the current weight it would be about −0.21.
   - Re-measured with the shift at the current weight: +0.28% (z 2.6) on all rows, +0.26% on open rows only.
     No measurable effect, so left as is. Serve and measurement agree on it.
4. **Low, wording.** "Won or tied 6 of 6" counts a season with z ≥ −1 as a tie (`research_ranks_back.compare`).
   Four seasons are positive and two are negative.
5. **Low.** The training-side scrape age (`scripts/dev/bakeoff/ranks/feats.py:63`) is pinned by a test only for
   the served reading. The research-only midweek reading (`min_age` 3) is not pinned; my mutation there survived.
   It does not reach the served path.
6. **Note.** In 2025 the season term starts at 0 and the weight opens at 0.40 until 2025 rows are graded. That is
   correct point-in-time behaviour; in a future season the break term carries over, so this does not repeat.

## Serve matches test

- Refit export (as of 2026 W13): ranked weights 0.425, 0.425, 0.15 (a 0.25, b −0.10), the measurement's last
  weight. Its unranked and later recipes equal the committed export's recipe; L2 and M1 are identical.
- 2026 W11 and W12 history rows scored by both exports: every closed or scrape-less row is bit-identical
  (79 rows, max difference 0.0); every open row (301) equals max(weighted members + ranked shift, 0); later
  weeks identical.
- The committed export (no member) is never given ranks (`blend_live.rank_member`).
- The gate is `own_model.rank_fresh` on both sides: `blend_model.add_ranks(fresh=)` live, `Inputs.fresh` in
  training. There is no second copy.
- Fast and full builds agree (new test).

## Tests

- `python3 scripts/dev/gate.py --no-numpy`: 2,727 tests OK (75 skipped).
- With numpy: `tests.test_wr_rank_member`, `test_blend_live`, `test_blend_rankdrift`, `test_blend_model`: OK.
- Mutation spec: 19 of 19 caught (18 of the builder's, plus W19).
- Rules I broke by hand, each restored from git with `__pycache__` cleared and a clean tree after:
  - look-ahead in the weight (dropped `M.before`): 2 tests fail;
  - the ranked recipe takes the rank-free shift: 1 test fails;
  - the column profile keeps stale ranks: 1 test fails;
  - training age measured from the wrong date: survived (finding 5; equivalent on the served path).

## For the chief of staff

- CLAUDE.md wording, if adopted: "WR rank member, gated, weight learned weekly (0.15 now); +0.28% over 2021–26,
  all of it 2021–24; level in 2025–26".
- 4-week full check: drop it if 2026 on the rows served the rank falls below z −1; watch starters and Monday
  rows.
- Research queue: a small fixed weight (0.10–0.15), tested rolling origin, registered before scoring.
