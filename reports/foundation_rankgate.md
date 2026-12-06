# Rank gate: when to use the weekly-rank member (RB, TE; 6 Dec 2026)

**Question:** which rule for using the rank member gives the best numbers in every build state? The owner chose the weekly expert rank as one blend member at RB and TE. At RB it helps on a fresh scrape and hurts on last week's. This is a test only; the owner decides.

## The plain answer

- **RB: gate the member on freshness.** Use it only when the scrape is from the game's own week; otherwise use E3+s. The age rule (scrape at most 3 days old) and the own-week rule are level in every state.
  - Final build: +0.92% to +0.93% vs E3+s (z 5.0, 6 of 6 seasons). That beats always-on (+0.68%), because Thursday and Week 18 rows no longer read a stale scrape.
  - Midweek build and Thursday rows: level with E3+s (0.00% to +0.02%; Thursday −0.06%, z −0.8). Always-on loses −2.38% (z −7.4) midweek and −2.12% on Thursday.
  - A missed Friday file: +0.02% to +0.04% (level). Always-on loses −2.20% (z −6.9).
- **TE: keep "always".** It is best or level in every state, and its worst state (Thursday) is still +0.30%. Any gate throws away TE's midweek edge (+0.37%, z 2.1, gone to 0).
- **Recommended scorer rule (RB only):** use the ranked recipe when the scrape is dated strictly before the game date, strictly before the build, and **at most 3 days before the game date**; otherwise use the rank-free recipe. This is `blend_model.add_ranks(..., max_age_days=3)` for RB, which exists already. **No refit and no new export.**
- The fancier rules buy nothing worth having. G3 (member fitted on fresh rows only) adds +0.04% (z 2.6) in the final state and needs a new export. G4 (an age-aware weight) is worse than the plain gate at RB in every state.

## Protocol

- **Rows:** the bake-off's graded rows, Weeks 2–18 of 2021–26 (2026 to Week 11). RB 7,630, TE 7,701.
- **Rolling origin:** every number for week w is fitted on rows before w.
- **Scoring:** paired |error| gain in % of the reference's error, with SEs clustered by team-game. Seasons are weighted equally. "Won or tied" means season z ≥ −1.
- **Registry:** `scripts/dev/bakeoff/rankgate/registry.json`, committed before any run (commit fc90a88). No second wave.
- **Bases:** RB E3+s and TE E6+s, both rank-free. The champion is own_model's median.

### The build states

| State | The scrape a row reads |
|---|---|
| Final | The latest scrape dated strictly before the game date (the backtest). |
| Midweek | Wednesday 16:10 UTC of the game week (first Sunday − 4 days): the latest scrape strictly before min(game date, that Wednesday). Normally last Friday's. |
| Thursday | Thursday-game rows only. The Thursday build reads the latest scrape strictly before the game, which is the final state's scrape for those rows (normally last Friday's). |
| Missed (check) | The game week's own scrape is absent, so the row reads the one before it, within 10 days of the game. |

- In every state the week's fitted member and stack weights are applied to the ranks that state reads.
- Each recipe's shift is learned on the backtest history and carried unchanged, as an export carries it.
- Scrapes are almost all Fridays: 91 Fridays, 15 Thursdays, and one each on Saturday (two), Monday, Tuesday and Wednesday.

### Variants (as registered)

- **G0:** always use the member (the shipped recipe).
- **G1:** use it only when the scrape is dated after the last game of week w − 1. No refit.
- **G2:** use it only when the scrape is at most 3 days old at the game date. No refit.
- **G3:** G1's gate, with the rank member fitted only on fresh-scrape rows. RB stacks and the shift are refitted.
- **G4:** the member on every ranked row, with a weight that depends on age (fresh = 3 days or less).
  - RB: two stack columns (fresh and stale), with weights learned walk-forward.
  - TE: (1 − a) × E6 + a × member, with a per age bin chosen weekly.

## Control

All controls are exact. Files: `.cache/rankgate/control_*.json` and `results.json` → `controls`.

- R3m refitted here equals the stored R3m: largest difference 0.0, 0 null mismatches, both positions.
- RB R3 rebuilt from the stack weights equals the stored R3: 0.0.
- **Re-scoring G0 in the final state reproduces the earlier tests exactly:**
  - RB vs E3+s: +0.6810% (z 3.269), equal to the wire-in's "ship vs E3+s";
  - TE vs E6+s: +0.8777% (z 7.404).
  - The stored R3 vs its winner gives +0.688% (RB) and +0.980% (TE), the ranks test's own figures.
- **G0 midweek reproduces the wire-in's Wednesday run:** RB −2.379% (z −7.374), TE +0.373% (z 2.148).
- The midweek rank columns equal the wire-in's cache (difference 0.0). A variant scored against itself gives 0.

## RB (base E3+s)

| Variant | Final | Midweek | Thursday rows | Worst state | Missed scrape (check) |
|---|---|---|---|---|---|
| G0 always | +0.68% (z 3.3) | **−2.38% (z −7.4)** | −2.12% (z −1.9) | −2.38% | −2.20% (z −6.9) |
| **G1 own week** | **+0.93% (z 5.0)** | +0.02% (z 1.7) | −0.06% (z −0.8) | −0.06% | +0.04% (z 1.2) |
| **G2 age ≤ 3** | **+0.92% (z 5.0)** | +0.00% (z 0.2) | −0.06% (z −0.8) | −0.06% | +0.02% (z 0.6) |
| G3 | +0.97% (z 5.1) | +0.02% (z 1.9) | −0.08% (z −0.9) | −0.08% | +0.05% (z 1.4) |
| G4 | +0.77% (z 3.7) | −0.16% (z −1.3) | −0.37% (z −0.8) | −0.37% | −0.11% (z −0.9) |

**Vs the champion:** G0 +2.13% / −0.89% / −1.85% (final / midweek / Thursday). G1 +2.37% / +1.47% / +0.20%. G2 +2.36% / +1.46% / +0.20%.

**Head to head vs G1:**
- G2: −0.01% (z −0.7) final, −0.02% (z −1.7) midweek. Level.
- G3: +0.04% (z 2.6) final, level elsewhere.
- G4: −0.16% (z −2.7) final.
- G0: −0.25% (z −2.6) final, −2.40% midweek.

| RB, vs E3+s | G0 | G1 | G2 | G3 | G4 |
|---|---|---|---|---|---|
| Top 12 a week, final | +0.01% | +0.28% (z 0.9) | +0.24% | +0.27% | +0.07% |
| Top 12, midweek | **−2.94% (z −4.1)** | +0.03% | 0.00% | +0.04% | −0.61% (z −2.1) |
| Top 24, final | +0.38% (z 1.3) | +0.49% (z 2.0) | +0.45% (z 1.8) | +0.51% (z 2.0) | +0.25% |
| Top 24, midweek | **−3.05% (z −5.9)** | +0.03% | 0.00% | +0.03% | −0.49% (z −2.3) |
| Backups, final | +1.23% (z 3.7) | +1.44% (z 4.9) | +1.46% (z 4.9) | +1.51% (z 5.0) | +1.40% (z 4.3) |
| Backups, midweek | −2.19% (z −5.0) | −0.01% | 0.00% | −0.00% | +0.01% |
| Backups, Thursday | −2.36% (z −1.4) | −0.27% (z −1.5) | −0.27% | −0.30% | −0.17% |

Per season, final state vs E3+s (%, z):

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| G0 | +1.47 (2.4) | +0.73 (1.3) | +0.70 (1.3) | +0.70 (1.6) | +0.33 (0.9) | +0.12 (0.3) |
| G1 | +1.83 (3.7) | +0.95 (1.9) | +1.20 (2.5) | +0.79 (1.9) | +0.57 (1.6) | +0.22 (0.5) |
| G2 | +1.77 (3.7) | +0.95 (1.9) | +1.20 (2.5) | +0.79 (1.9) | +0.57 (1.6) | +0.22 (0.5) |
| G3 | +2.00 (4.0) | +0.94 (1.8) | +1.24 (2.4) | +0.81 (1.9) | +0.57 (1.6) | +0.21 (0.5) |
| G4 | +1.54 (3.4) | +0.92 (1.7) | +1.05 (1.8) | +0.67 (1.3) | +0.47 (1.1) | −0.01 (0.0) |

- G0 midweek loses in all six seasons (−1.7% to −3.3%).
- G1 and G2 midweek are 0.00% in every season except 2021 (+0.09% G1, +0.00% G2).
- G1 and G2 win or tie 6 of 6 seasons in every state.
- **2026 is still weak at RB:** even gated, the final-state gain is +0.22% (z 0.5). The gate fixes the stale-scrape loss; it does not restore the early seasons' gain.

## TE (base E6+s)

| Variant | Final | Midweek | Thursday rows | Worst state | Missed scrape (check) |
|---|---|---|---|---|---|
| **G0 always** | **+0.88% (z 7.4)** | **+0.37% (z 2.1)** | +0.30% (z 0.7) | **+0.30%** | +0.42% (z 2.4) |
| G1 | +0.79% (z 7.2) | −0.03% (z −2.1) | −0.06% (z −0.7) | −0.06% | −0.02% (z −0.8) |
| G2 | +0.79% (z 7.2) | −0.00% (z −1.4) | −0.06% (z −0.7) | −0.06% | +0.03% (z 2.0) |
| G3 | +0.79% (z 7.2) | −0.04% (z −2.3) | −0.06% (z −0.7) | −0.06% | −0.02% (z −1.0) |
| G4 | +1.09% (z 5.0) | −0.02% (z −0.1) | −0.20% (z −0.3) | −0.20% | +0.08% (z 0.3) |

**Vs the champion:** G0 +1.80% / +1.30% / +1.37% (final / midweek / Thursday). G4 +2.01% / +0.91% / +0.87%.

**Views:**
- **Backups:** G0 +1.25% final and +0.82% midweek. The gates take midweek to 0.
- **Top 12:**
  - G0: +0.12% final, +0.02% midweek, −0.90% (z −1.5) on Thursday.
  - G4: −2.11% (z −2.1) on Thursday.
- **Top 24:** G0 +0.34% (z 2.3) final.

**G4 against G0** (from the head-to-head vs G1; about):
- Final: about +0.2% better.
- Midweek: about −0.4% worse.
- Thursday: about −0.5% worse.
- Missed: about −0.35% worse.

G4's age-aware weight learns a large fresh weight from Saturday and Sunday rows. It then gives up the stale-scrape edge that G0's fixed weight keeps. It is not level in every state, so "always" stands.

## Which rule, and what the scorer must do

- **RB: G2 (or G1; level).** G1 is ahead of G2 by 0.01–0.02% (z −0.7 to −1.7 the other way), which is within noise.
  - The two disagree on only 12 final-state rows (2021, a scrape 4 days old in the game's own week) and on about 1% of midweek rows.
  - G2 is already in the scorer, so it is the simpler of the two to run.
- **The condition, per RB row:** let d be the weekly scrape the build reads: the latest scrape dated strictly before min(game date, build date), within 10 days.
  - If d exists and **(game date − d) ≤ 3 days**, use the ranked recipe (E3 + rank member + its shift).
  - Otherwise use the rank-free recipe (E3+s).
- **G1's condition, if preferred:** d is dated strictly after the last game date of week w − 1, league-wide.
- **Expressible without a refit: yes.** G1 and G2 are per-row choices between two recipes the export already carries: `this_week` `ranked` and `unranked` (`series["E3+s"]`). Each keeps its own shift.
  - G2 is `BM.add_ranks(rows, ecr, "RB", now=build_utc, key=..., max_age_days=3)`. That blanks the rank inputs for rows over 3 days, so the scorer picks the unranked spec.
  - The backfield share is then computed among the gated rows. Teammates share a game date, so they gate together, and the result equals this test's.
  - G1 would need one extra input to `add_ranks` (week w − 1's last game date), still no refit.
- **TE: no gate.** Call `add_ranks` without `max_age_days`.
- G3 and G4 would need new exports; neither is recommended.

## Operational

- **Worst state per variant** (vs the base, among final, midweek and Thursday):
  - RB: G0 −2.38%, G1 −0.06%, G2 −0.06%, G3 −0.08%, G4 −0.37%.
  - TE: G0 +0.30%, G1 to G3 −0.06%, G4 −0.20%.
- **A week of builds as the site runs them:** most builds are midweek and their numbers are what the page shows on those days. Under G2, RB midweek and Thursday builds simply show E3+s, and the ranks switch on once the Friday file lands (Saturday and Sunday builds, Monday games).

## Anything suspicious

- **Small non-zero gated numbers in midweek and on Thursday** come from two odd scrape dates. A Tuesday scrape (2021-10-05) made 81 midweek rows "own week". A Wednesday scrape (2024-11-27, Thanksgiving week) made 19 Thursday rows fresh. Both are real, point-in-time dated versions, not leaks.
- **G1 gives a slightly worse TE midweek (−0.03%, z −2.1).** These are the same 2021 rows: the Tuesday scrape was used on them, with a member fitted on Friday-fresh rows. This is tiny, but a reminder that "fresh" scrapes from odd days behave differently.
- **G4's RB stack puts large weight on the fresh column (0.35–0.65).** The fresh and stale columns are filled with the mean of the other members where they don't apply, so they are collinear with the rest. The weights are not unique, but the predictions are deterministic. G4 is worse anyway.
- **The Thursday state equals the final state on those rows by construction.** The backtest already gives a Thursday game last Friday's scrape. A Thursday-dated scrape is never read for a Thursday game (strictly before).
- **The missed-scrape case** is almost the midweek ranks: 96.3% of rows are ranked, and 2.7% are own-week under G1 because of a second in-week scrape.

## Reproduce

- Commands:
  - `.cache/venv/bin/python scripts/dev/bakeoff/rankgate/gate_run.py inputs RB TE`
  - then `members RB TE`, then `stacks`, then `score TE RB`, then `tables`.
- Each step is resumable; files on disk are reused.
- Outputs are in `.cache/rankgate/` (`inputs_*.npz`, `member_*`, `stackw_G3_*` and `stackw_G4_*`, `results.json`, `tables.md`). G0's stack weights are the wire-in's (`.cache/blend/stackw_RB_*.json`, read only).
- Tests: `python3 -m unittest tests.test_bakeoff_rankgate`. There are 8 tests; 1 is skipped with numpy hidden. They cover:
  - the gate conditions;
  - strictly before;
  - each state's scrape on synthetic dates;
  - the shift constant.
