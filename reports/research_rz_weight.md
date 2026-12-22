# Red-zone weight: how much goal-line and red-zone work should count (18 Dec 2026)

Owner, 15 Dec 2026: "Goal line/red zone work/targets need to be in the model, but likely as a small-ish input. The
weight should be investigated/determined." Owner, 18 Dec 2026 (option card): fold in the RB mate-out lead
(`reports/research_rb_mate_out.md`: the red-zone work an absent lead back leaves behind).

Code: `scripts/research_rz_weight.py` (`pbp | frame | base | measure | register | score`) and
`scripts/research_rz_weight_score.py`. Registry: `reports/registry/research_rz_weight.jsonl` (registered and
committed, e88dba4, before scoring). Numbers: `reports/research_rz_weight.json`, `_measure.json`, `_score.md`,
`_inventory.json`. Wiring, **off**: `own_model.RZ10_POS = ()`.

## Verdict

**Small is right, and it is already in. Nothing is switched on.** Red-zone work is worth about 0.4 points on a
starting back's number (3% of it), and about 0.1 point at WR and TE. No registered form adds accuracy: the best is
level (RB +0.03%, z 0.5). WR gets worse with any more red-zone detail. The mate-out form fails: it lifts a new
lead back by 1.4 points and the error on those rows rises 6.9%.

## Result (Base model, rolling origin 2021-26, identical rows, paired, clustered by team-game)

The control (the same inputs walked twice) scored exactly 0. + = the form is better. Targeted rows: heavy red-zone
users (30%+ of the team's inside-10 work at RB, 20%+ at WR and TE); for the mate-out idea, the first games after a
40%+ carry back goes out. "Above" = share of targeted rows that scored over our number, before -> after.

| Form | Pos | Pooled | z | Seasons won or tied | 2026 z | Targeted rows | Above, targeted | Top 24 | Weight it ends with | `protocol.verdict` |
|---|---|---|---|---|---|---|---|---|---|---|
| **Share of team's inside-10 carries** (primary) | RB | +0.03% | 0.48 | 5/6 | 0.54 | +0.10% (z 1.0, n 1,908) | 50.2% -> 49.6% | +0.09% (z 1.1) | +1.27 points per unit of share; `rz` stays +0.26 a touch | sound path only |
| **Share of team's inside-10 targets** (primary) | WR | -0.06% | -2.50 | 2/6 | -1.62 | -0.44% (z -2.4, n 440) | 43.9% -> 43.0% | -0.10% (z -2.3) | +0.29 per unit of share | **fail** |
| **Share of team's inside-10 targets** (primary) | TE | 0.00% | 0.18 | 5/6 | 0.60 | +0.21% (z 1.2, n 190) | 55.3% -> 55.3% | +0.03% (z 1.4) | +0.92 per unit of share | sound path only |
| **Inherited inside-10 carries, first games after a lead back out** (primary) | RB | -0.01% | -0.15 | 5/6 | -0.01 | -6.85% (z -1.4, n 69) | 55.1% -> 43.5% | -0.04% (z -0.5) | +0.68 points per inherited carry a game | **fail** (worse on its rows) |

Diagnostics (registered, never adoptable):

| Form | RB | WR | TE |
|---|---|---|---|
| Share of the team's red-zone opportunities (inside the 20), added | +0.04% (z 0.8), 2026 z 0.0 | -0.03% (z -2.0) | +0.05% (z 1.3) |
| Replace `rz` and `gl` with inside-10 carries and targets (RB) / inside-10 and end-zone targets (WR, TE) | -0.06% (z -0.9) | +0.07% (z 1.2), heavy users -0.53% (z -1.5) | -0.02% (z -0.4) |
| Expected inside-10 work a game (share x team's a game), added | -0.02% (z -0.7) | -0.02% (z -0.5), heavy users -0.62% (z -2.1) | -0.01% (z -0.4) |
| Drop `rz` and `gl` altogether (+ = better without them) | -0.02% (z -0.4) | **+0.05% (z 2.1)**, 2026 z 1.5 | +0.06% (z 1.4) |
| Mate out, no first-games gate | 0.00% (z 0.1); first games -9.2% (z -1.7), 55.1% -> 42.0% | | |
| Mate out, any back out (no 40% bar) | +0.03% (z 0.4); first games -7.2% (z -1.4) | | |
| Mate out, a plain flag on the primary's rows (no red-zone sizing) | 0.00% (z -0.1); first games -0.9% (z -0.4), 55.1% -> 50.7% | | |

RB on the served number (the Blend's walk-forward number from the mate-out frame, moved by 0.6 x the Base member's
change; an approximation, the stack was not refitted): inside-10 carry share +0.03% (z 1.0), heavy users +0.07%
(z 1.2); mate-out primary 0.00% (z 0.2), first games -1.7% (z -0.6), 56.5% -> 49.3% above.

## The weight (the owner's question)

Base model fitted on every row to date, rank-free inputs; points against an average player, 2026 graded rows.

| | RB | WR | TE |
|---|---|---|---|
| `rz` (touches inside the 20 a game): points per touch | +0.27 | -0.06 | +0.06 |
| `gl` (touches inside the 5 a game): points per touch | +0.10 | +0.53 | +0.37 |
| Both, on a starter (level 10+), mean absolute points | about 0.40 | about 0.14 | about 0.11 |
| Largest on one row | about 1.5 | 0.7 | 0.3 |
| With the inside-10 share added: its weight | +1.27 per unit (a 60% share: +0.36 over the average back) | +0.29 (0.04 on a starter) | +0.92 (0.14 on a starter) |
| With it added: `rz`, `gl` | +0.26, -0.02 | -0.06, +0.53 | +0.06, +0.37 |
| With it added: red-zone inputs together, starter | about 0.6 | about 0.17 | about 0.26 |
| Mean number of a top-12 player | 16.0 | 14.5 | 8.9 |

- **RB: 3-4% of a lead back's number.** The fit puts the weight on volume inside the 20; goal-line touches add
  almost nothing beyond it. A share of the team's inside-10 carries takes a weight as large as `rz`'s (rank 17 of
  60 inputs) but the number hardly moves: mean move on heavy users +0.07 points.
- **WR: about 1%.** Touches inside the 5 carry it; the inside-20 count has the wrong sign and the model is slightly
  better with neither (z 2.1). More detail made WR worse in every form.
- **TE: 1-2%.** Inside-5 touches, and the inside-10 target share if added.

## Where the served number gets red-zone signal today (step 1)

| Path | RB | WR | TE |
|---|---|---|---|
| Base model (`own_model`), live export Week 15: `rz` points per touch, rank | +0.23, 17 of 59 | -0.10, 47 of 55 | +0.16, 21 of 44 |
| Base model: `gl` | +0.26, 29 of 59 | +0.57, 37 of 55 | +0.42, 22 of 44 |
| Base model: `xfp` (expected points, red zone inside it) | rank 11 | rank 19 | rank 8 |
| Base model: touchdown history (`om_ntd`, `om_td`) | ranks 12 and 6 | 14 and 36 | 9 and 19 |
| Blend L2 (median regression): red-zone columns, share of all weight | 70 of 1,805 columns, 3.8%; top `p_car_i10_tsh_s` (rank 64) | 48 of 1,732, 2.2% | 48 of 1,711, 3.2% |
| Blend H5 (RB pooled) | 48 of 1,628, 3.5%; top `p_tgt_i10_tsh_l4` (rank 13) | | |
| Blend L3 (RB) | 0 weight on all 70 | | |
| Blend M1 (trees): splits on red-zone columns | 123 of 5,600 (2.2%) | 125 of 5,600 (2.2%) | 7 of 1,200 (0.6%) |

- The Base model reads red-zone work three ways: the two counts, expected points, and touchdown history.
- The Blend's store already separates carries from targets, inside the 10 from the 5, per game and as team shares,
  over four windows (`p_car_i10_*`, `p_tgt_i10_*`, `p_tgt_i5_*`, `p_tgt_ez_*`), plus team and opponent red-zone
  columns. Its fitted members give them 2-4% of their weight. So the served RB, WR and TE numbers already hold the
  forms tested here; the Base test asks only whether the Base member should too.

## What predicts touchdowns and points beyond our number (step 2)

Raw play-by-play 2019-26, point-in-time: last 4 played games for counts, last 8 for shares, a played game with no
touch counted 0. Graded rows 2021-26 (RB 6,887, WR 11,238, TE 5,114). Full table: `research_rz_weight_measure.json`.

| Column | RB: corr with next-game TDs | RB: points per SD beyond the Base number | RB: beyond the served number | WR: corr / beyond Base | TE: corr / beyond Base |
|---|---|---|---|---|---|
| `rz` (today) | 0.26 | +0.06 (z 0.6) | -0.07 (z -0.7) | 0.17 / +0.05 (z 0.8) | 0.13 / -0.10 (z -1.2) |
| `gl` (today) | 0.20 | -0.01 (z -0.1) | -0.14 (z -1.5) | 0.14 / +0.06 (z 0.8) | 0.08 / -0.13 (z -1.6) |
| Carries inside the 20 / 10 / 5 a game | 0.30 / 0.28 / 0.25 | +0.12 / +0.11 / +0.08 (z 1.2 / 1.1 / 0.8) | all about -0.06 | | |
| Targets inside the 20 / 10 / 5 a game | 0.16 / 0.12 / 0.09 | +0.03 / +0.02 / -0.08 | about -0.03 to -0.12 | 0.20 / 0.16 / 0.14; +0.05 / +0.06 / +0.03 | 0.12 / 0.10 / 0.06; -0.18 / -0.11 / -0.18 |
| End-zone targets a game | 0.05 | -0.08 (z -0.9) | -0.09 | 0.17 / -0.10 (z -1.3) | 0.09 / -0.14 (z -1.6) |
| Share of team's red-zone opportunities (20) | **0.31** | **+0.15 (z 1.7)** | +0.04 (z 0.4) | 0.20 / +0.02 | 0.14 / +0.06 |
| Share of team's inside-10 carries | 0.29 | +0.14 (z 1.6) | +0.03 (z 0.4) | | |
| Share of team's inside-10 targets | 0.13 | -0.02 | -0.06 | 0.17 / +0.01 | 0.12 / +0.03 |
| Inherited inside-10 carries (any back out) | 0.05 | **+0.32 (z 3.0)** | **+0.33 (z 3.1)** | | |
| Inherited, a 40%+ back out, first games | 0.03 | +0.25 (z 2.3) | +0.26 (z 2.3) | | |

- **Carries beat targets at RB; the 20 beats the 10 beats the 5.** A wider zone has more plays, so it is the more
  stable read of the role. Goal-line counts alone are the weakest.
- **Shares beat counts,** slightly, at RB. Nothing reaches z 2 beyond the Base number, and beyond the served number
  every usage column is at 0: the Blend already has them.
- **WR and TE: nothing.** End-zone targets lean negative beyond our number (a deep-shot role is already priced by
  the points history).
- **The one live signal is the inherited work** (z 3 on the mean miss, Base and served). That is the mate-out gap
  again, and it is a gap in the mean: see the cause below.

## Why (cause)

- **The information is already in.** Expected points, touchdown history, carries and targets carry the red-zone
  role; a sharper red-zone column moves a number by under 0.1 point on the rows it targets.
- **WR:** red-zone targets are few (0.26 inside the 10 a game) and noisy; a share built on them adds variance.
- **Mate out:** rows with inherited work do score more on average (+0.3 points per SD), but the extra is a few big
  games. We are graded on the median: 55% of those rows beat our number before, 43.5% after a 1.4-point lift.
  The plain flag (a 0.6-point lift) centres them (50.7%) and still gains nothing. With about 12 graded first
  games a season the weight is also unstable: +0.68 a carry on all rows, but the walked seasons moved the rows by
  twice that.

## Wiring (off)

- `features.inside10`, `features.pbp_aggregates`: carries and targets inside the 10 per player-week and
  team-week (`c10`, `t10`, `team_c10`, `team_t10`) on any fresh download; an older cache is read as it is unless
  the switch is on (`need_i10`).
- `matrix.inside10_share(pbp, pos, gsis, window)`, `matrix.rz10_pos`; `week_rows` writes `rz10` only for a position
  in the switch.
- `own_model.RZ10_POS = ()`, `own_model.rz10_features`: the input joins `FEATURES` only where listed.
- With the switch off no row, input, cached fit or export changes. The mate-out form was not wired (it failed).
- Tests: `tests/test_matrix.py` `Inside10Share` (in the deploy gate), numpy hidden. Seven deliberate breaks each
  fail it: switch on by default, an unpublished game counted 0, WR reading carries, the 20 for the 10, the rusher
  credited on a pass, a per-game count for the share, the input added at every position.
- **Before any switch-on** (RB or TE; never WR without a new test): bump `FIELDS_VERSION`, refetch the
  play-by-play aggregates with the new keys, repack `data/training` with `rz10`, rebuild the Blend's stores
  (the champion member reads the Base inputs), and re-test on the role window. The test read his last 8 played
  games; `week_rows` passes the role window (about 4 healthy games). **No stores were rebuilt for this job and
  nothing was pushed to `blend-train`.**

## Dropped, and not done

- Dropped: every form above. RB and TE primaries pass only the sound path at a level effect (expected realised
  gain 0.005% and 0%), so they stay off; WR fails; all three mate-out forms fail on their own rows.
- The forms were chosen after the step 2 screen was read on the same rows (the brief's order), so the walk is, if
  anything, flattering.
- The usage ridge is the Base model's own (one penalty for every input); a lighter per-input penalty was not
  tried, as `own_model` has none.
- Not done: the Blend refitted with a changed Base member (the served RB view is an approximation); WR and TE
  served views (no walk-forward files here); a full check (rows rebuilt from raw, a live replay); `own_views.py`'s
  player-season view; next week's number.
- Rows: 42,164 RB/WR/TE rows, 42,140 with a play-by-play history. Backs with inherited work: 316 rows, 98 in
  first games (69 graded 2021-26).
- If picked up again: the mate-out gap is a mean gap, so it belongs in `mean_pts` and the range (ceiling) of a new
  lead back, not in his median.
