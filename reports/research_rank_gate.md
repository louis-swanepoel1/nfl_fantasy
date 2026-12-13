# Rank freshness gate: 2 days instead of 3 at WR? (13 Dec 2026)

Research only; nothing is adopted or wired. Branch `claude/rank-gate`, not pushed.

## Verdict

**Keep the 3-day gate at WR (and RB). No gate passes either adoption path, so no constant or switch was added.**

| WR, against today's 3-day gate | Pooled | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Monday rows, pooled | Monday rows, 2026 | Starters (top 24) | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **2-day gate, served number** (13,068 rows) | −0.08% (z −2.4) | −0.13 | −0.06 | −0.15 | −0.11 | −0.06 | +0.01 (z 0.2) | −1.21% (z −2.3), n 932 | +0.21% (z 0.2), n 91 | −0.03% (z −0.5); 2026 +0.04% (z 0.5) | fail / fail |
| **2-day gate, Base** (11,238 graded rows) | −0.15% (z −2.4) | +0.02 | −0.09 | −0.23 | −0.35 | −0.12 | −0.15 (z −1.1) | −2.11% (z −2.3), n 852 | −2.44% (z −1.2), n 96 | +0.11% (z 0.9); 2026 +0.50% (z 1.9) | fail / fail |
| 1-day gate, served number | −0.38% (z −3.3) | −0.44 | −0.67 | −0.86 | −0.34 | −0.08 | +0.09 (z 0.4) | | | | fail / fail |
| 4-day gate, served number (20 rows change, all 2021) | −0.01% (z −1.3) | −0.03 | +0.00 | −0.02 | −0.00 | +0.00 | −0.00 | | | | fail / fail |
| 6-day gate (opens Thursday games), served number | −0.06% (z −1.5) | −0.22 | +0.07 | −0.05 | −0.06 | −0.09 | −0.01 | Thursday rows −1.03% (z −2.0), n 938 | Thursday rows −0.03% (z −0.0) | −0.10% (z −1.2) | fail / fail |
| Rolling-origin rule (best gate on earlier weeks), served number | −0.00% (z −0.4) | picks 3 days in 94 of 96 weeks, 2 days in two weeks of 2022 | | | | | | | | | no change |
| Weight by scrape age, free per age bucket, served number | +0.01% (z 0.3) | −0.06 | −0.00 | −0.04 | +0.04 | +0.05 | +0.06 | learned weight at 3 days: 1.0 every season; at 6+ days: 0.0 | | | fail / pass (no gain) |

Season columns are % of the error, + = the variant is better. The control (today against today) scores exactly 0 on
every table below.

- **Monday rows are where the ranks help most, not least.** On the 932 rows served a 3-day-old scrape, the ranks
  (member and ranked Base together) improve the served number by +1.20% (z 2.3), won or tied in 6 of 6 seasons.
  Sunday rows gain +0.39% (z 2.7). In the Base alone the rank model beats the rank-free one by +2.07% (z 2.3) on
  Monday rows, +1.69% (z 6.6) on Sunday rows.
- **The 2026 cell that prompted this is the member alone, and it is one cell.** The build report's −1.04% (z −2.0)
  reproduces here as −0.98% (z −2.0) for the member on 2026 Monday rows with the Base held rank-free. Pooled, the
  same member gains +0.90% (z 1.9) on Monday rows. In 2026 the ranked Base on those rows gains +0.82% (z 1.0), so
  the served number's 2026 Monday cell is −0.21% (z −0.2). A 2-day gate chosen on that cell would have been fitted
  to it: chosen on all seasons, or week by week on the past, the answer is 3 days.
- **Thursday stays rank-free.** With a 6-day-old scrape the served number loses −1.05% (z −2.0) on Thursday rows.
  The Base alone is level there at WR (+0.87%, z 0.9) and loses at RB (−2.21%, z −1.6).
- **No decay with age to fit.** A weight per age bucket, refitted weekly on earlier rows, learns 1.0 at 3 days and
  0.0 at 6+ days on the served number, which is the 3-day gate. The one-parameter decay is worse (−0.03%, z −1.7).
- **RB, for reference (Base only):** 2 days −0.05% (z −0.6); Monday rows −0.81% (z −0.8). No RB change proposed.

## What was measured

- **Rolling origin 2021–26**, each week predicted from rows before it; identical rows; d = |today's miss| −
  |variant's miss|; SEs clustered by team-game; seasons pooled with equal weights
  (`research_ranks_back.compare`, as the rank member's build). Data through 2026 Week 12, the rows the build
  report measured.
- **The Base** (`scripts/dev/wrgate/base.py`, `score_base.py`). own_model trains the rank model on every earlier
  row with ranks, fresh or not, and the rank-free model on every earlier row; the gate only chooses which one a row
  is served. So one walk keeps both numbers per row and any gate is a selection. The 3-day selection equals
  `own_model_eval`'s number (max abs 4e-15). Headline rows: `own_model_eval`'s graded rows, Weeks 2–17.
- **The served WR number** (`score_blend.py`): max(mix + shift, 0), leaned to the Base as served
  (`dev/wrrank/measure.Frame`). A gate of g days moves both halves of the one rule: the member's rows (its weight and
  shift refitted each week with `train_blend.rank_weight` and `shift_const` on the rows open under g) and the
  Base the line leans to. Today's member series equals the walk-forward file's own R3 to 3.6e-15. Read from a
  private copy of the stores (matrix, walk-forward file with R3m and R3, rank columns; W12). Nothing was rebuilt
  or written to a store.
- **Scrape age** is days from the weekly scrape to the game's date: 2 = Sunday, 3 = Monday, 1 = Saturday, 6 =
  Thursday. A 4-day gate changes 20 rows (2021 only) and a 5-day gate 58, so "4 days" is today's gate in practice.
- **Rolling-origin rule:** each week takes the gate with the lowest error on every earlier week (seasons weighted
  equally), today's gate until a season is behind it.
- **Continuous alternative:** number = rank-free + lam(age) × (ranked − rank-free). Free form: one lam per age bucket
  (1–2, 3, 4–5, 6+ days) on a 0.1 grid, refitted each week on that bucket's earlier walk-forward rows, today's rule
  under 200 rows. One parameter: lam = exp(−(age − 2)/tau).
- **Targeted rows** for a gate are the rows whose gate changes (Monday rows for 2 days, Thursday rows for 6).
- **Not measured:** RB's served number (its stores were not at hand; RB's member is gated only in the live build).

## What a gate change would need (described, not done)

Nothing is proposed. For the record, if the gate were ever moved:

1. `own_model.RANK_FRESH_DAYS` is one number for RB and WR. A WR-only gate needs it per position (read in
   `rank_fresh` only; `blend_live` and `train_blend.Inputs.fresh` call that function, so they follow).
   `tests/test_own_model.py` and `test_wr_rank_member.py` pin 3 and mutation W4 covers it.
2. Full check: `own_model` fits don't change (both models train on the same rows); only which rows are served
   the rank. So: `own_model_eval` walk with every view, a live replay, then the Blend chain.
3. Blend stores, WR only if the gate is WR-only: the Base's walk-forward numbers (`setup_champ.py` →
   `bakeoff/champ.json.gz`), the matrices (`train_weekly.py _step matrices`), then the WR walk-forward file,
   where R3m is kept on gate-open rows only and R3 and each week's rank weight depend on the gate
   (`scripts/dev/wrrank/backfill.py WR`, after dropping R3m and R3), then the WR export
   (`train_blend.py current`) and `_step verify`. An RB gate change also moves the champion column the RB stacks
   read, so RB's walk-forward file would need rebuilding too.

## Reproduce

```
export RANKGATE_OUT=<scratch dir>
python3 scripts/dev/wrgate/base.py walk                      # ~40 s; reads .cache/own_model_rows.json.gz
python3 scripts/dev/wrgate/score_base.py [--all-rows]        # WR and RB tables
LEDGER_DIR=<ledger copy> python3 scripts/dev/wrgate/score_blend.py --store <dir with mat/ wf/ ranks/> \
    --walk <dev/wrrank/measure.py walk's walk.npz>           # ~1 minute
python3 -m unittest tests.test_wrgate                        # numpy; listed in the numpy job
```

# Full tables

## WR: the served number (13068 graded rows; Blend with the rank member, leaned to the Base)

Checks: today's member series against the walk-forward file's R3, max abs 3.6e-15; the Base's 3-day selection against the stored Base, max abs 0.107; scrape ages agree on 99.9% of rows.

### What the ranks add to the served number on the rows of each scrape age (member and ranked Base, against neither)

| Scrape age | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 day (Saturday games) | +0.52% (z 0.8) | 4/5 | +2.58% (z 2.0) | -0.66% (z -0.5) | +2.84% (z 1.7) | -3.28% (z -2.1) | +0.54% (z 0.4) | n/a | 438 | fail / pass |
| 2 days (Sunday) | +0.39% (z 2.7) | 6/6 | +0.27% (z 0.8) | +0.81% (z 2.0) | +0.98% (z 2.5) | +0.32% (z 0.8) | +0.05% (z 0.2) | -0.10% (z -0.4) | 9946 | fail / pass |
| 3 days (Monday) | +1.20% (z 2.3) | 6/6 | +2.27% (z 1.6) | +1.15% (z 0.8) | +1.95% (z 1.5) | +1.57% (z 1.3) | +0.28% (z 0.3) | -0.21% (z -0.2) | 932 | fail / pass |
| 6 days (Thursday), served under a 6 days rule | -1.05% (z -2.0) | 3/6 | -3.10% (z -1.9) | +0.53% (z 0.4) | -0.33% (z -0.3) | -1.50% (z -1.1) | -1.39% (z -1.3) | -0.44% (z -0.5) | 880 | fail / fail |
| 7+ days, served under a no gate rule | -0.63% (z -1.2) | 4/5 | -0.91% (z -0.8) | -0.21% (z -0.1) | -1.15% (z -1.0) | -0.24% (z -0.2) | -0.51% (z -0.7) | n/a | 761 | fail / fail |

The same Monday rows, one part at a time (against neither):

| Monday rows | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| member only (Base rank-free) | +0.90% (z 1.9) | 5/6 | +1.84% (z 1.4) | +1.22% (z 0.8) | +1.74% (z 1.4) | +1.40% (z 1.3) | -0.05% (z -0.1) | -0.98% (z -2.0) | 932 | fail / fail |
| ranked Base only (no member) | +0.40% (z 2.2) | 6/6 | +0.47% (z 0.9) | +0.07% (z 0.4) | +0.39% (z 1.4) | +0.34% (z 1.2) | +0.32% (z 1.5) | +0.82% (z 1.0) | 932 | fail / pass |
| both (today) | +1.20% (z 2.3) | 6/6 | +2.27% (z 1.6) | +1.15% (z 0.8) | +1.95% (z 1.5) | +1.57% (z 1.3) | +0.28% (z 0.3) | -0.21% (z -0.2) | 932 | fail / pass |

### Gates against today's 3-day gate (one rule: the member and the Base move together)

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound | Rows that change | On those rows (pooled) | On those rows, 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| never (rank-free) | -0.39% (z -3.4) | 3/6 | -0.48% (z -1.7) | -0.65% (z -2.0) | -0.96% (z -3.1) | -0.28% (z -0.9) | -0.07% (z -0.3) | +0.09% (z 0.4) | 13068 | fail / fail | 11326 | -0.45% (z -3.4) | +0.10% (z 0.4) |
| 1 day | -0.38% (z -3.3) | 2/6 | -0.44% (z -1.6) | -0.67% (z -2.1) | -0.86% (z -2.8) | -0.34% (z -1.1) | -0.08% (z -0.4) | +0.09% (z 0.4) | 13068 | fail / fail | 10878 | -0.45% (z -3.3) | +0.11% (z 0.4) |
| 2 days | -0.08% (z -2.4) | 3/6 | -0.13% (z -1.6) | -0.06% (z -0.8) | -0.15% (z -1.6) | -0.11% (z -1.1) | -0.06% (z -0.7) | +0.01% (z 0.2) | 13068 | fail / fail | 932 | -1.21% (z -2.3) | +0.21% (z 0.2) |
| control: 3 days (today) | +0.00% (z 0.0) | 6/6 | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | 13068 | fail / pass | 0 | n/a | n/a |
| 4 days | -0.01% (z -1.3) | 4/6 | -0.03% (z -1.0) | +0.00% (z 0.6) | -0.02% (z -2.4) | -0.00% (z -1.5) | +0.00% (z 0.8) | -0.00% (z -0.1) | 13068 | fail / fail | 20 | -3.70% (z -0.8) | n/a |
| 5 days | -0.01% (z -0.5) | 4/6 | -0.08% (z -1.1) | +0.03% (z 2.1) | -0.02% (z -1.7) | -0.02% (z -0.4) | +0.02% (z 1.9) | +0.02% (z 0.6) | 13068 | fail / fail | 58 | -8.23% (z -1.2) | n/a |
| 6 days | -0.06% (z -1.5) | 4/6 | -0.22% (z -1.8) | +0.07% (z 0.7) | -0.05% (z -0.6) | -0.06% (z -0.6) | -0.09% (z -1.0) | -0.01% (z -0.1) | 13068 | fail / fail | 938 | -1.03% (z -2.0) | -0.03% (z -0.0) |
| no gate | -0.10% (z -1.9) | 3/6 | -0.28% (z -2.0) | +0.04% (z 0.3) | -0.16% (z -1.3) | -0.09% (z -0.6) | -0.11% (z -1.0) | +0.02% (z 0.2) | 13068 | fail / fail | 1709 | -0.73% (z -2.0) | +0.29% (z 0.4) |

A gate change also moves the other rows a little (the member's weight and shift are refitted on the rows open under it). Rows whose number moves: never (rank-free) 11068, 1 day 11072, 2 days 10616, 4 days 8025, 5 days 9139, 6 days 11378, no gate 12131.

### The 2-day gate, one part at a time

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| 2-day gate on the member only (Base stays at 3) | -0.06% (z -1.8) | 4/6 | -0.11% (z -1.3) | -0.06% (z -0.7) | -0.12% (z -1.4) | -0.08% (z -0.9) | -0.03% (z -0.4) | +0.05% (z 1.6) | 13068 | fail / fail |
| 2-day gate on the Base only (member stays at 3) | -0.02% (z -1.8) | 5/6 | -0.02% (z -0.8) | +0.00% (z 0.4) | -0.01% (z -0.8) | -0.01% (z -0.6) | -0.02% (z -1.5) | -0.04% (z -0.9) | 13068 | fail / fail |
| 2-day gate on both | -0.08% (z -2.4) | 3/6 | -0.13% (z -1.6) | -0.06% (z -0.8) | -0.15% (z -1.6) | -0.11% (z -1.1) | -0.06% (z -0.7) | +0.01% (z 0.2) | 13068 | fail / fail |
| 6-day gate on the member only | -0.04% (z -1.1) | 5/6 | -0.21% (z -1.9) | +0.06% (z 0.6) | -0.05% (z -0.6) | -0.07% (z -0.6) | -0.03% (z -0.5) | +0.06% (z 0.9) | 13068 | fail / fail |
| 6-day gate on the Base only | -0.01% (z -0.8) | 4/6 | +0.01% (z 0.2) | +0.02% (z 1.4) | +0.02% (z 1.0) | +0.00% (z 0.2) | -0.05% (z -1.2) | -0.06% (z -1.2) | 13068 | fail / fail |
| 6-day gate on both | -0.06% (z -1.5) | 4/6 | -0.22% (z -1.8) | +0.07% (z 0.7) | -0.05% (z -0.6) | -0.06% (z -0.6) | -0.09% (z -1.0) | -0.01% (z -0.1) | 13068 | fail / fail |

### The member's learned weight under each gate (season mean)

| Gate | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | last week |
|---|---|---|---|---|---|---|---|
| 1 day | 0.12 | 0.50 | 0.50 | 0.47 | 0.25 | 0.00 | 0.000 |
| 2 days | 0.40 | 0.42 | 0.45 | 0.44 | 0.21 | 0.18 | 0.175 |
| 3 days (today) | 0.40 | 0.42 | 0.46 | 0.46 | 0.21 | 0.17 | 0.150 |
| 6 days | 0.36 | 0.38 | 0.41 | 0.40 | 0.17 | 0.15 | 0.150 |
| no gate | 0.36 | 0.36 | 0.40 | 0.39 | 0.16 | 0.13 | 0.125 |

### The rolling-origin rule (each week served the gate that was best on every earlier week)

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| rolling choice among never, 1, 2, 3, 6 days, no gate | -0.00% (z -0.4) | 6/6 | +0.00% (z 0.0) | -0.01% (z -0.4) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | 13068 | fail / pass |

Gate chosen, weeks by season: 2021: 3 days x17; 2022: 2 days x2, 3 days x15; 2023: 3 days x17; 2024: 3 days x17; 2025: 3 days x17; 2026: 3 days x11

### A weight by scrape age instead of a gate (fitted each week on earlier walk-forward rows)

The served number is the rank-free number + lam(age) x (the ranked number - the rank-free number); lam 1 at 1-3 days and 0 older is today's number (max abs difference 0.0e+00).

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| free weight per age bucket (1-2, 3, 4-5, 6+ days) | +0.01% (z 0.3) | 6/6 | -0.06% (z -1.0) | -0.00% (z -0.1) | -0.04% (z -0.9) | +0.04% (z 1.2) | +0.05% (z 1.1) | +0.06% (z 1.2) | 13068 | fail / pass |
| one parameter: exp(-(age - 2) / tau) | -0.03% (z -1.7) | 5/6 | -0.13% (z -1.6) | -0.01% (z -0.3) | -0.01% (z -0.4) | -0.04% (z -0.8) | -0.02% (z -0.8) | +0.02% (z 0.7) | 13068 | fail / fail |

| Learned weight | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | last week |
|---|---|---|---|---|---|---|---|
| 1-2 days | 0.81 | 0.84 | 0.88 | 0.89 | 0.81 | 0.80 | 0.8 |
| 3 days | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.0 |
| 4-5 days | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.0 |
| 6+ days | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.0 |
| tau (days) | 0 | 0/1.5/2/3 | 2/3 | 3 | 3 | 2 | 2.0 |

### Subsets: pooled, then 2026 (against today's 3-day gate)

| Rows | n | 2 days | 2 days, 2026 | 6 days | 6 days, 2026 | no gate | no gate, 2026 | weight per age | weight per age, 2026 |
|---|---|---|---|---|---|---|---|---|---|
| QB change | 1286 | -0.25% (z -1.9) | -0.22% (z -0.5) | -0.39% (z -2.1) | -0.38% (z -0.8) | -0.46% (z -2.0) | -0.12% (z -0.2) | -0.07% (z -0.7) | +0.25% (z 1.4) |
| teammate out | 3837 | +0.01% (z 0.2) | +0.11% (z 0.7) | -0.05% (z -0.7) | +0.01% (z 0.1) | -0.14% (z -1.4) | +0.01% (z 0.0) | +0.07% (z 2.0) | +0.07% (z 0.8) |
| returners | 1734 | -0.56% (z -3.9) | -0.02% (z -0.1) | -0.42% (z -1.7) | +0.05% (z 0.3) | -0.53% (z -1.9) | +0.01% (z 0.0) | -0.17% (z -2.0) | -0.06% (z -0.3) |
| new team | 743 | -0.35% (z -1.7) | +0.78% (z 1.7) | -0.40% (z -1.8) | +0.36% (z 0.5) | -0.42% (z -1.8) | +0.45% (z 0.6) | -0.26% (z -2.2) | +0.19% (z 0.8) |
| backups | 10243 | -0.09% (z -2.0) | -0.03% (z -0.4) | -0.02% (z -0.5) | -0.08% (z -0.7) | -0.08% (z -1.4) | -0.02% (z -0.2) | +0.02% (z 0.8) | +0.08% (z 1.3) |
| weeks 2-4 | 2420 | -0.23% (z -2.3) | -0.10% (z -1.2) | +0.02% (z 0.3) | -0.05% (z -0.4) | +0.01% (z 0.1) | -0.09% (z -0.6) | -0.01% (z -0.2) | +0.08% (z 0.9) |
| starters (top 24) | 2304 | -0.03% (z -0.5) | +0.04% (z 0.5) | -0.10% (z -1.2) | +0.05% (z 0.4) | -0.02% (z -0.2) | +0.05% (z 0.4) | +0.01% (z 0.4) | +0.06% (z 0.9) |
| top 12 | 1152 | +0.02% (z 0.2) | +0.08% (z 0.5) | -0.11% (z -0.8) | +0.21% (z 0.8) | +0.01% (z 0.1) | +0.19% (z 0.8) | +0.02% (z 0.4) | +0.06% (z 0.6) |
| Monday rows (scrape 3 days old) | 932 | -1.21% (z -2.3) | +0.21% (z 0.2) | +0.01% (z 0.1) | +0.12% (z 1.3) | -0.01% (z -0.2) | +0.21% (z 1.7) | -0.00% (z -1.1) | -0.00% (z -1.0) |
| Thursday rows (scrape 6 days old) | 880 | +0.00% (z 0.0) | +0.00% (z 0.0) | -1.05% (z -2.0) | -0.44% (z -0.5) | -1.02% (z -2.0) | -0.43% (z -0.5) | -0.00% (z -0.8) | +0.00% (z 0.0) |
| Sunday rows (scrape 2 days old) | 9946 | -0.01% (z -0.9) | -0.01% (z -0.3) | +0.02% (z 1.2) | -0.01% (z -0.3) | +0.01% (z 0.5) | -0.02% (z -0.3) | +0.01% (z 0.4) | +0.07% (z 1.2) |

### Player-season view (top and bottom 10% of season residuals, 8+ games)

| Variant | Player-seasons | Over-performers: late residual, today -> variant | Under-performers |
|---|---|---|---|
| 2 days | 896 | 6.01 -> 5.999 (gain +0.011, z 1.12; halves in 5 -> 5 games) | 1.43 -> 1.439 (gain -0.010, z -1.42; halves in 5 -> 5 games) |
| 6 days | 896 | 5.991 -> 6.044 (gain -0.053, z -4.46; halves in 5 -> 5 games) | 1.403 -> 1.404 (gain -0.001, z -0.15; halves in 5 -> 5 games) |
| no gate | 896 | 5.965 -> 6.052 (gain -0.086, z -5.41; halves in 5 -> 5 games) | 1.389 -> 1.375 (gain +0.015, z 1.57; halves in 5 -> 5.0 games) |
| weight per age | 896 | 6.01 -> 5.991 (gain +0.019, z 2.31; halves in 5 -> 5 games) | 1.404 -> 1.407 (gain -0.003, z -0.57; halves in 5 -> 5 games) |

## WR: the Base (graded rows, Weeks 2-17, 11238 rows)

### Rows by scrape age (days from the weekly scrape to the game's date)

| Season | none | 1 | 2 | 3 | 4 | 5 | 6 | 7+ |
|---|---|---|---|---|---|---|---|---|
| 2021 | 0 | 132 | 1643 | 136 | 18 | 10 | 132 | 0 |
| 2022 | 7 | 110 | 1562 | 131 | 0 | 0 | 135 | 0 |
| 2023 | 8 | 53 | 1614 | 164 | 0 | 0 | 149 | 7 |
| 2024 | 8 | 67 | 1560 | 153 | 0 | 14 | 116 | 0 |
| 2025 | 8 | 40 | 1584 | 172 | 0 | 0 | 159 | 8 |
| 2026 | 0 | 0 | 1107 | 96 | 0 | 9 | 117 | 9 |

### What the rank model adds over the rank-free model, on the rows of each scrape age

| Scrape age | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 day (Saturday games) | +1.00% (z 0.9) | 5/5 | +1.74% (z 1.0) | +1.69% (z 0.8) | +1.23% (z 0.7) | +1.85% (z 0.6) | -1.64% (z -0.4) | n/a | 402 | fail / pass |
| 2 days (Sunday) | +1.69% (z 6.6) | 6/6 | +1.10% (z 1.6) | +1.51% (z 2.4) | +2.31% (z 4.2) | +2.16% (z 3.5) | +2.14% (z 3.8) | +0.96% (z 1.4) | 9070 | pass / pass |
| 3 days (Monday) | +2.07% (z 2.3) | 6/6 | -0.34% (z -0.1) | +1.61% (z 0.7) | +2.89% (z 1.5) | +3.95% (z 1.9) | +1.44% (z 0.7) | +2.38% (z 1.2) | 852 | pass / pass |
| 4-5 days | -2.23% (z -0.5) | 1/1 | -2.23% (z -0.5) | n/a | n/a | n/a | n/a | n/a | 28 | fail / pass |
| 6 days (Thursday) | +0.87% (z 0.9) | 6/6 | +3.14% (z 1.2) | +2.05% (z 1.0) | -1.62% (z -0.9) | -0.08% (z -0.0) | +0.81% (z 0.4) | +1.09% (z 0.4) | 808 | fail / pass |
| 7+ days | n/a | | | | | | | | 0 | |
| 1-2 days | +1.68% (z 6.8) | 6/6 | +1.14% (z 1.8) | +1.52% (z 2.5) | +2.27% (z 4.3) | +2.15% (z 3.5) | +2.05% (z 3.7) | +0.96% (z 1.4) | 9472 | pass / pass |
| any age | +1.65% (z 7.1) | 6/6 | +1.15% (z 1.9) | +1.56% (z 2.7) | +2.08% (z 4.2) | +2.06% (z 3.6) | +1.88% (z 3.6) | +1.16% (z 1.8) | 11207 | pass / pass |

### Gates against today's 3-day gate (all rows; the rows that change are the targeted rows)

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound | Rows that change | On those rows (pooled) | On those rows, 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| never (rank-free) | -1.59% (z -7.2) | 0/6 | -0.98% (z -1.7) | -1.44% (z -2.6) | -2.16% (z -4.5) | -2.19% (z -3.9) | -1.85% (z -3.7) | -0.96% (z -1.6) | 11238 | fail / fail | 10234 | -1.74% (z -7.1) | -1.07% (z -1.6) |
| 1 day | -1.55% (z -7.0) | 0/6 | -0.87% (z -1.6) | -1.34% (z -2.5) | -2.13% (z -4.5) | -2.13% (z -3.9) | -1.88% (z -3.8) | -0.96% (z -1.6) | 11238 | fail / fail | 9840 | -1.75% (z -7.0) | -1.07% (z -1.6) |
| 2 days | -0.15% (z -2.4) | 3/6 | +0.02% (z 0.1) | -0.09% (z -0.7) | -0.23% (z -1.5) | -0.35% (z -1.8) | -0.12% (z -0.7) | -0.15% (z -1.1) | 11238 | fail / fail | 852 | -2.11% (z -2.3) | -2.44% (z -1.2) |
| control: 3 days (today) | +0.00% (z 0.0) | 6/6 | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | 11238 | fail / pass | 0 | n/a | n/a |
| 4 days | -0.00% (z -0.1) | 6/6 | -0.00% (z -0.1) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | 11238 | fail / pass | 18 | n/a | n/a |
| 5 days | -0.01% (z -0.4) | 5/6 | -0.02% (z -0.6) | +0.00% (z 0.0) | +0.00% (z 0.0) | -0.08% (z -1.0) | +0.00% (z 0.0) | +0.07% (z 1.3) | 11238 | fail / pass | 51 | -2.23% (z -0.5) | n/a |
| 6 days | +0.06% (z 0.8) | 6/6 | +0.19% (z 1.0) | +0.14% (z 1.0) | -0.13% (z -0.9) | -0.09% (z -0.5) | +0.07% (z 0.4) | +0.16% (z 0.7) | 11238 | fail / pass | 850 | +0.65% (z 0.7) | +1.75% (z 0.7) |
| no gate | +0.08% (z 1.0) | 6/6 | +0.19% (z 1.0) | +0.14% (z 1.0) | -0.05% (z -0.3) | -0.09% (z -0.5) | +0.06% (z 0.3) | +0.21% (z 0.9) | 11238 | fail / pass | 874 | +0.85% (z 0.9) | +2.10% (z 0.9) |

### The rolling-origin rule (each week served the gate that was best on every earlier week)

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| rolling choice among never, 1, 2, 3, 6 days, no gate | +0.02% (z 0.3) | 6/6 | +0.00% (z 0.0) | +0.07% (z 0.5) | -0.13% (z -0.9) | -0.09% (z -0.5) | +0.06% (z 0.3) | +0.21% (z 0.9) | 11238 | fail / pass |

Gate chosen, weeks by season: 2021: 3 days x16; 2022: 2 days x2, 3 days x1, 6 days x13; 2023: 6 days x11, no gate x5; 2024: no gate x16; 2025: no gate x16; 2026: no gate x11

### A weight by scrape age instead of a gate (fitted each week on earlier walk-forward rows)

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| free weight per age bucket (1-2, 3, 4-5, 6+ days) | +0.02% (z 0.3) | 5/6 | +0.10% (z 0.8) | +0.08% (z 0.5) | -0.24% (z -1.3) | -0.06% (z -0.4) | +0.08% (z 0.6) | +0.16% (z 1.0) | 11238 | fail / pass |
| one parameter: exp(-(age - 2) / tau) | +0.07% (z 1.1) | 6/6 | +0.02% (z 0.1) | +0.17% (z 1.0) | -0.05% (z -0.3) | -0.04% (z -0.2) | +0.12% (z 1.0) | +0.18% (z 1.2) | 11238 | fail / pass |

| Learned weight | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | last week |
|---|---|---|---|---|---|---|---|
| 1-2 days | 0.76 | 0.79 | 0.87 | 0.95 | 1.00 | 0.99 | 0.9 |
| 3 days | 1.00 | 0.76 | 0.93 | 0.99 | 0.98 | 0.93 | 1.0 |
| 4-5 days | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.0 |
| 6+ days | 0.00 | 0.38 | 1.00 | 0.83 | 0.70 | 0.70 | 0.7 |
| tau (days) | 0 | 0/inf | inf | 8/inf | 8 | 8 | 8.0 |

### Subsets: pooled, then 2026 (against today's 3-day gate)

| Rows | n | 2 days | 2 days, 2026 | no gate | no gate, 2026 | 6 days | 6 days, 2026 | weight per age | weight per age, 2026 |
|---|---|---|---|---|---|---|---|---|---|
| QB change | 1050 | -0.43% (z -1.9) | -0.67% (z -1.0) | -0.26% (z -0.9) | -0.61% (z -0.7) | -0.29% (z -1.0) | -0.80% (z -1.0) | -0.15% (z -0.6) | -0.44% (z -0.8) |
| teammate out | 3268 | +0.06% (z 0.5) | +0.28% (z 0.9) | +0.08% (z 0.5) | +0.06% (z 0.1) | +0.08% (z 0.5) | +0.06% (z 0.1) | +0.07% (z 0.5) | +0.25% (z 0.5) |
| returners | 1202 | -0.62% (z -2.1) | -0.87% (z -1.4) | -0.54% (z -1.6) | +0.07% (z 0.3) | -0.58% (z -1.7) | +0.02% (z 0.1) | -0.36% (z -1.3) | +0.08% (z 0.5) |
| new team | 638 | -0.43% (z -1.2) | +1.37% (z 0.9) | -0.11% (z -0.2) | +1.67% (z 0.9) | -0.11% (z -0.2) | +1.67% (z 0.9) | -0.19% (z -0.5) | +1.55% (z 1.2) |
| backups | 8548 | -0.22% (z -2.7) | -0.41% (z -2.1) | +0.06% (z 0.8) | +0.00% (z 0.0) | +0.05% (z 0.6) | -0.05% (z -0.2) | +0.01% (z 0.2) | +0.07% (z 0.4) |
| weeks 2-4 | 2264 | -0.41% (z -2.3) | -0.10% (z -0.6) | +0.27% (z 1.8) | +0.30% (z 1.2) | +0.27% (z 1.8) | +0.30% (z 1.2) | +0.00% (z 0.0) | +0.22% (z 1.2) |
| starters (top 24) | 2184 | +0.11% (z 0.9) | +0.50% (z 1.9) | +0.02% (z 0.1) | +0.25% (z 0.7) | -0.01% (z -0.1) | +0.25% (z 0.7) | +0.06% (z 0.5) | +0.24% (z 0.9) |
| Monday rows (scrape 3 days old) | 852 | -2.11% (z -2.3) | -2.44% (z -1.2) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | -0.22% (z -2.0) | -0.04% (z -0.2) |
| Thursday rows (scrape 6 days old) | 808 | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.87% (z 0.9) | +1.09% (z 0.4) | +0.87% (z 0.9) | +1.09% (z 0.4) | +0.35% (z 0.5) | +1.35% (z 0.7) |

### Player-season view (top and bottom 10% of season residuals, 8+ games)

| Variant | Player-seasons | Over-performers: late residual, today -> variant | Under-performers |
|---|---|---|---|
| 2 days | 784 | 5.954 -> 5.953 (gain +0.001, z 0.06; halves in 5.0 -> 5.0 games) | 2.082 -> 2.065 (gain +0.018, z 1.21; halves in 5 -> 5 games) |
| no gate | 784 | 5.944 -> 5.997 (gain -0.053, z -1.96; halves in 5.0 -> 5.0 games) | 2.123 -> 2.154 (gain -0.031, z -1.8; halves in 5 -> 5 games) |
| 6 days | 784 | 5.944 -> 5.997 (gain -0.053, z -1.96; halves in 5.0 -> 5.0 games) | 2.123 -> 2.143 (gain -0.020, z -1.26; halves in 5 -> 5 games) |
| weight per age | 784 | 6.028 -> 6.079 (gain -0.051, z -2.15; halves in 5.0 -> 5.0 games) | 2.07 -> 2.062 (gain +0.009, z 0.41; halves in 5 -> 5.0 games) |

## RB: the Base (graded rows, Weeks 2-17, 6887 rows)

### Rows by scrape age (days from the weekly scrape to the game's date)

| Season | none | 1 | 2 | 3 | 4 | 5 | 6 | 7+ |
|---|---|---|---|---|---|---|---|---|
| 2021 | 0 | 75 | 972 | 85 | 11 | 6 | 76 | 0 |
| 2022 | 7 | 86 | 1033 | 82 | 0 | 0 | 89 | 0 |
| 2023 | 3 | 28 | 977 | 102 | 0 | 0 | 88 | 5 |
| 2024 | 4 | 46 | 948 | 97 | 0 | 12 | 70 | 0 |
| 2025 | 6 | 23 | 983 | 107 | 0 | 0 | 95 | 5 |
| 2026 | 0 | 0 | 635 | 56 | 0 | 6 | 65 | 4 |

### What the rank model adds over the rank-free model, on the rows of each scrape age

| Scrape age | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 day (Saturday games) | +0.22% (z 0.1) | 5/5 | +2.99% (z 0.8) | +1.40% (z 0.4) | +0.37% (z 0.1) | -3.49% (z -0.8) | -0.52% (z -0.1) | n/a | 258 | fail / pass |
| 2 days (Sunday) | +2.01% (z 6.0) | 6/6 | +2.77% (z 2.6) | +2.78% (z 3.1) | +2.07% (z 2.3) | +1.21% (z 1.7) | +1.32% (z 2.3) | +1.88% (z 2.6) | 5548 | pass / pass |
| 3 days (Monday) | +0.81% (z 0.8) | 5/6 | +2.84% (z 0.9) | +3.99% (z 1.0) | -3.35% (z -0.9) | +2.63% (z 1.6) | -1.97% (z -1.3) | +0.32% (z 0.2) | 529 | fail / pass |
| 4-5 days | n/a | | | | | | | | 0 | |
| 6 days (Thursday) | -2.21% (z -1.6) | 4/6 | -4.72% (z -1.0) | -2.27% (z -0.6) | -6.69% (z -2.1) | -1.29% (z -0.4) | +1.27% (z 0.7) | -0.20% (z -0.1) | 483 | fail / fail |
| 7+ days | n/a | | | | | | | | 0 | |
| 1-2 days | +1.95% (z 5.9) | 6/6 | +2.79% (z 2.7) | +2.69% (z 3.1) | +2.02% (z 2.2) | +1.02% (z 1.4) | +1.27% (z 2.2) | +1.88% (z 2.6) | 5806 | pass / pass |
| any age | +1.50% (z 4.8) | 6/6 | +2.42% (z 2.6) | +2.54% (z 3.1) | +0.97% (z 1.1) | +1.08% (z 1.7) | +0.95% (z 1.9) | +1.01% (z 1.4) | 6867 | pass / pass |

### Gates against today's 3-day gate (all rows; the rows that change are the targeted rows)

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound | Rows that change | On those rows (pooled) | On those rows, 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| never (rank-free) | -1.73% (z -5.8) | 0/6 | -2.65% (z -2.9) | -2.70% (z -3.3) | -1.49% (z -1.8) | -1.12% (z -1.8) | -0.86% (z -1.7) | -1.57% (z -2.6) | 6887 | fail / fail | 6262 | -1.88% (z -5.8) | -1.76% (z -2.6) |
| 1 day | -1.70% (z -5.9) | 0/6 | -2.46% (z -2.8) | -2.62% (z -3.3) | -1.48% (z -1.8) | -1.24% (z -2.0) | -0.87% (z -1.8) | -1.57% (z -2.6) | 6887 | fail / fail | 6007 | -1.93% (z -5.9) | -1.76% (z -2.6) |
| 2 days | -0.05% (z -0.6) | 4/6 | -0.20% (z -0.9) | -0.26% (z -1.0) | +0.25% (z 0.9) | -0.24% (z -1.6) | +0.19% (z 1.3) | -0.03% (z -0.2) | 6887 | fail / pass | 522 | -0.82% (z -0.8) | -0.32% (z -0.2) |
| control: 3 days (today) | +0.00% (z 0.0) | 6/6 | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | 6887 | fail / pass | 0 | n/a | n/a |
| 4 days | +0.01% (z 0.7) | 6/6 | +0.06% (z 0.7) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | 6887 | fail / pass | 11 | n/a | n/a |
| 5 days | -0.04% (z -0.6) | 5/6 | +0.15% (z 1.2) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.04% (z 1.1) | +0.00% (z 0.0) | -0.40% (z -1.3) | 6887 | fail / fail | 35 | n/a | n/a |
| 6 days | -0.18% (z -1.7) | 4/6 | -0.16% (z -0.5) | -0.11% (z -0.6) | -0.47% (z -2.0) | -0.03% (z -0.2) | +0.10% (z 0.7) | -0.42% (z -1.1) | 6887 | fail / fail | 510 | -2.38% (z -1.7) | -3.86% (z -1.1) |
| no gate | -0.21% (z -1.9) | 4/6 | -0.16% (z -0.5) | -0.11% (z -0.6) | -0.51% (z -2.2) | -0.03% (z -0.2) | +0.10% (z 0.7) | -0.54% (z -1.3) | 6887 | fail / fail | 524 | -2.60% (z -1.9) | -4.84% (z -1.4) |

### The rolling-origin rule (each week served the gate that was best on every earlier week)

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| rolling choice among never, 1, 2, 3, 6 days, no gate | +0.02% (z 0.4) | 5/6 | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.17% (z 0.7) | +0.00% (z 0.0) | -0.06% (z -1.5) | +0.00% (z 0.0) | 6887 | fail / pass |

Gate chosen, weeks by season: 2021: 3 days x16; 2022: 3 days x16; 2023: 2 days x8, 3 days x8; 2024: 3 days x16; 2025: 2 days x2, 3 days x14; 2026: 3 days x11

### A weight by scrape age instead of a gate (fitted each week on earlier walk-forward rows)

| Variant | Pooled | Won/tied | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Rows | 2-SE / sound |
|---|---|---|---|---|---|---|---|---|---|---|
| free weight per age bucket (1-2, 3, 4-5, 6+ days) | -0.04% (z -1.4) | 4/6 | -0.07% (z -0.6) | -0.03% (z -1.2) | -0.00% (z -0.0) | -0.02% (z -0.4) | +0.02% (z 0.3) | -0.14% (z -1.7) | 6887 | fail / fail |
| one parameter: exp(-(age - 2) / tau) | -0.04% (z -0.8) | 6/6 | -0.20% (z -0.9) | +0.06% (z 0.4) | -0.05% (z -0.5) | -0.05% (z -0.7) | +0.11% (z 2.0) | -0.12% (z -0.9) | 6887 | fail / pass |

| Learned weight | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | last week |
|---|---|---|---|---|---|---|---|
| 1-2 days | 0.92 | 0.99 | 1.00 | 0.97 | 0.90 | 0.95 | 0.9 |
| 3 days | 1.00 | 1.00 | 0.83 | 0.81 | 0.81 | 0.71 | 0.7 |
| 4-5 days | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.0 |
| 6+ days | 0.00 | 0.00 | 0.05 | 0.00 | 0.06 | 0.15 | 0.2 |
| tau (days) | 0 | 0/3/5 | 3/5 | 2/3 | 3 | 3 | 3.0 |

### Subsets: pooled, then 2026 (against today's 3-day gate)

| Rows | n | 2 days | 2 days, 2026 | no gate | no gate, 2026 | 6 days | 6 days, 2026 | weight per age | weight per age, 2026 |
|---|---|---|---|---|---|---|---|---|---|
| QB change | 714 | +0.06% (z 0.2) | -0.07% (z -0.1) | -0.57% (z -1.7) | -0.49% (z -0.9) | -0.51% (z -1.6) | -0.02% (z -0.1) | -0.09% (z -0.9) | -0.24% (z -0.8) |
| teammate out | 1955 | -0.06% (z -0.3) | -0.14% (z -0.3) | +0.03% (z 0.2) | +0.15% (z 0.4) | +0.03% (z 0.2) | +0.15% (z 0.4) | -0.02% (z -0.4) | -0.05% (z -0.2) |
| returners | 701 | -0.61% (z -1.2) | -1.50% (z -1.0) | -0.25% (z -0.6) | +0.76% (z 0.8) | -0.20% (z -0.5) | +1.19% (z 1.3) | -0.22% (z -1.3) | -0.28% (z -0.5) |
| new team | 362 | -0.35% (z -0.9) | +0.49% (z 1.0) | -0.23% (z -0.7) | +0.02% (z 0.0) | -0.23% (z -0.7) | +0.02% (z 0.0) | +0.08% (z 0.7) | -0.05% (z -0.1) |
| backups | 4296 | -0.25% (z -2.2) | -0.44% (z -1.4) | -0.33% (z -2.3) | -0.65% (z -1.3) | -0.31% (z -2.2) | -0.53% (z -1.0) | -0.07% (z -1.7) | -0.18% (z -1.4) |
| weeks 2-4 | 1325 | -0.00% (z -0.0) | +0.12% (z 0.3) | -0.68% (z -2.9) | -0.95% (z -2.0) | -0.68% (z -2.9) | -0.95% (z -2.0) | -0.10% (z -2.0) | -0.41% (z -2.0) |
| starters (top 12) | 1092 | +0.21% (z 1.0) | +0.62% (z 1.5) | -0.10% (z -0.6) | -0.32% (z -1.1) | -0.08% (z -0.5) | -0.23% (z -0.8) | -0.01% (z -0.1) | +0.05% (z 0.4) |
| Monday rows (scrape 3 days old) | 529 | -0.81% (z -0.8) | -0.32% (z -0.2) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | +0.00% (z 0.0) | -0.01% (z -0.1) | -0.11% (z -0.2) |
| Thursday rows (scrape 6 days old) | 483 | +0.00% (z 0.0) | +0.00% (z 0.0) | -2.21% (z -1.6) | -0.20% (z -0.1) | -2.21% (z -1.6) | -0.20% (z -0.1) | -0.03% (z -0.3) | -0.15% (z -0.3) |

### Player-season view (top and bottom 10% of season residuals, 8+ games)

| Variant | Player-seasons | Over-performers: late residual, today -> variant | Under-performers |
|---|---|---|---|
| 2 days | 469 | 6.078 -> 6.097 (gain -0.019, z -1.16; halves in 5 -> 5 games) | 2.074 -> 2.052 (gain +0.022, z 1.03; halves in 5 -> 5.0 games) |
| no gate | 469 | 6.102 -> 6.131 (gain -0.029, z -0.77; halves in 5 -> 5 games) | 1.994 -> 2.073 (gain -0.079, z -3.09; halves in 5 -> 5.0 games) |
| 6 days | 469 | 6.102 -> 6.124 (gain -0.022, z -0.59; halves in 5 -> 5 games) | 1.994 -> 2.072 (gain -0.078, z -3.03; halves in 5 -> 5 games) |
| weight per age | 469 | 6.078 -> 6.077 (gain +0.001, z 0.11; halves in 5 -> 5 games) | 2.105 -> 2.087 (gain +0.018, z 1.25; halves in 5 -> 5 games) |

## The Base on every played row (the Blend's universe, Week 18 included)

| | 2-day gate, pooled | 2026 | Monday rows | Thursday rows under a 6-day gate |
|---|---|---|---|---|
| WR (13,068 rows) | −0.15% (z −2.5) | −0.18% (z −1.4) | −2.11% (z −2.4); 2026 −2.99% (z −1.4) | +0.41% (z 0.5) |
| RB (7,717 rows) | −0.05% (z −0.6) | −0.03% (z −0.2) | −0.86% (z −0.8); 2026 −0.31% (z −0.2) | −2.49% (z −1.8) |
