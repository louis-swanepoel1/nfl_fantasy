# Foundation wire-in

## Phase 5 job 1: the model package (6 Dec 2026)

**Spec:** the owner's decisions of 6 Dec 2026.
- WR: E4+s.
- TE: E6 plus the weekly-rank member (R3), then the shift.
- RB this week: E3 plus the rank member (R3), then the shift, **only if its live replay holds**. RB later weeks and rest of season: E6+s.
- QB, K and DEF are unchanged.
- Mean: the unshifted blend plus the champion's own mean − median, floored at 0.

**Branch:** `claude/foundation-p5`. Nothing is switched on live; job 2 wires it in.

### Verdict first
- **Parity holds.** 81 position-weeks (2026 Weeks 2–11 and 2025 Weeks 2–18, RB/WR/TE, 7,962 rows) were each refitted from scratch and scored by the standard-library scorer.
  - Trees differ by exactly 0.
  - Every linear member, recipe and mean differs by at most 7.3e-12, against the 1e-9 bar.
  - Refits are byte-identical.
- **Shipped recipes, rolling origin 2021–26:** better than the champion at all three positions, in every season (WR +2.37%, TE +1.80%, RB +2.13%; z 6.8–9.5).
- **RB E3 live replay: it holds on Sunday morning and does not hold midweek.**
  - Sunday: live equals offline to 0.03% of MAE.
  - Wednesday: the stale weekly ranks make the ranked recipe lose to both rank-free recipes (vs E3+s −3.4%, z −2.7; vs E6+s −2.8%, z −2.1) and to the champion (−1.3%).
  - The full 2021–26 history agrees: with Wednesday ranks, RB ship vs E3+s is −2.38% (z −7.4), and every season loses.
  - TE does not have this problem: its Wednesday ship still beats E6+s (+1.0%).
  - **Not decided here.** The owner chooses between three options:
    - (a) ship E3+R3+s for RB this week on every build;
    - (b) use it only when the weekly scrape is fresh (for example within 3 days of the game), with E3+s otherwise;
    - (c) ship E3+s, or E6+s, for RB this week.
  - The numbers for each option are below.
- **Later weeks** run through the same scorer. They match Phase 4's records except where Phase 4 itself had a bug (explained below).

### Review corrections and fixes (6 Dec 2026)
An independent review confirmed the scorer, the exports and the numbers, and asked for the fixes below (all on this branch, each with tests that fail when the guard is removed).

| Item | What changed |
|---|---|
| Rank key | One convention: rows carry `pid` = the store's gsis id; `add_ranks(key=...)` returns the id in the ECR's own key space (`ecr_hist.provider()`: Sleeper id; `feats.source()`: gsis). A key mismatch used to give every row "not on the page" and the **ranked** recipe with the rank member at its floor (it did not fall back). Now a coverage guard: among rows with a usable scrape and a key, under 30% on the page (checked from 8 rows; none at all from 3) switches ranks off for the whole call (rank-free recipe) and returns a warning the build must show. A row with no key is "no usable record" (rank-free), not "not on the page". Training rows match 71–100% a week (RB median 87%). |
| Per-player state | A4's state and H1's intercepts and slopes are keyed by gsis. Under 30% of a call's rows known (from 8 rows; none from 3), the state is not used (every player scored as an unknown one, as fitted) and a warning is returned. Live-shaped history rows: 98% known. |
| Export week vs build week | `load(..., build=(season, week))` is required (None only for offline checks). An export fitted on rows from the build's week or later (in sample: a `--replay N` build with the current export) or for another season is refused; more than one week old, it warns. `score(..., build=)` re-checks. |
| Weekly `extend` | Built (below). `fit` refuses (`WalkForwardGap`) when its walk-forward inputs miss any graded row before the fit week, or the matrix has no graded rows for the week before. |
| Scrape at build time | A scrape counts from when a build first had it: the ledger's `first_seen` (the live file from its fetch time), so a Friday-evening build gets that day's scrape. A scrape with no sighting (the history) counts from the day after its date. The game-date rule stays (strictly before the game's date), and `MAX_AGE` is now measured from the game's date, as in training. The 2026 W8–11 replays are unchanged to the last digit. |
| Per-row recipe rule | `score(..., ranked_rule=row -> bool)`: the caller's rule (for example a scrape-age gate) can send a ranked row to the rank-free recipe. Every series is still returned. No gate is implemented here; the registered gate test runs separately. |
| Repo growth | Exports are folders of uncompressed sorted JSON, one file per member (below). |
| Nits | `flat_tree` refuses a categorical split; byte-identical refits are proven on this machine only (same library builds, single thread). |

**The `extend` step (`scripts/train_blend.py`)**
- `freeze POS`, once: the bake-off's units (indexed by matrix row, so only valid on the matrix they were built on) and each season's chosen hyperparameters are copied, keyed by (season, week, player), into `.cache/blend/wf/<pos>.json.gz`. From then on the fits read only that file, so the matrix can be rebuilt with new weeks. A unit that indexes past the matrix or into another season is refused.
- `extend POS S W`, each week after its games are in the store and the matrix is rebuilt: fits the export as of (S, W) (the one the live build used that week), scores week W's graded rows with the scorer and appends every member, the champion (used only where the matrix's own champion column is empty), and each recipe's unshifted series (the ranked series with the ranks test's fill where a row has no rank). Restartable (a week already in the file is skipped) and deterministic (sorted keys, gzip mtime 0).
- `check POS S W` lists what a fit would miss.
- **Proof on covered data** (`extend-check POS 2026 11`, files `.cache/blend/extend_check_*.json`): units frozen before 2026 W11, then W11 rebuilt by `extend`, twice.

| 2026 W11 rebuilt | WR | TE | RB |
|---|---|---|---|
| Two rebuilds byte-identical | yes | yes | yes |
| Rebuilt vs stored numbers (rows; max abs) | 123; trees 0, linear ≤ 4.5e-13 | 83; trees 0, ≤ 2.6e-13 | 72; trees 0, ≤ 4.0e-13 |
| Export as of W12 from the rebuilt file vs from the stored units | byte-identical | byte-identical | 67 of 56,019 numbers differ, all A4 residual sums, ≤ 3.4e-13; shifts, stack weights and trees identical |

- The keyed file reproduces the current exports byte for byte (refit as of 2026 W12 from it, all three positions).
- **A 2026 Week 12/13 run needs** (not done here: it needs the network fetch and a store rebuild):
  1. the nflverse caches refreshed through Week 12 (stats, snaps, injuries, rosters, schedules and lines, play-by-play) and `calibrate.LAST_WEEK` set to {2026: 12}, so the champion's legacy rows reach Week 12;
  2. the store rebuilt for 2026 (`python3 scripts/features_store.py build 2026`);
  3. the matrices rebuilt into their own folder, never over the bake-off's: `data.build(pos, out=".cache/blend/mat")` (the job's rank columns then go to `.cache/blend/ranks/`);
  4. `train_blend.py extend POS 2026 12 --root .cache/blend/mat` for RB, WR and TE (W11 is already covered);
  5. `train_blend.py current 2026 13 --root .cache/blend/mat` for the Week 13 exports. A Week 12 build keeps today's exports (as of W12).
  Each later week repeats 1–5 for one more week.

### What was built
| File | Runs on | What it does |
|---|---|---|
| `scripts/train_blend.py` | offline (numpy, scipy, sklearn, LightGBM) | The weekly training job. It refits every member on graded rows before (season, week), with each member's registered refit and its hyperparameters chosen on seasons Y−2 and Y−1. It writes one deterministic export per position: sorted-key JSON, gzip with mtime 0, single-threaded, fixed seeds. |
| `scripts/blend_model.py` | standard library | The scorer: `load`, `Blend.score`, `add_ranks`. It refuses an export whose format, position, columns or versions don't match. |
| `data/models/blend_{RB,WR,TE}/` | | The current exports, fitted on graded rows before 2026 Week 12: `export.json` (recipes, versions, each member file's sha256) and one uncompressed JSON file per member (`blend_model.save`). |
| `tests/test_blend_model.py` | | Synthetic tests, standard library (count in the status block). The training-job tests skip without numpy or scipy. |
| `scripts/dev/bakeoff/wirein.py` | numpy | The shipped-recipe tables, Wednesday ranks, the offline dump and later weeks. |
| `scripts/dev/bakeoff/wirein_live.py` | standard library | The live replay. |

**Members per export:**

| | Members |
|---|---|
| WR | champion, L2, M1 |
| TE | champion, L2, M1, R3m (rank member) |
| RB | champion, L2, M1, the season's family picks (2026: L3, A4, H5; 2025: L3, A4, H1), R3m |

**Recipes in each export:**
- `this_week`:
  - TE and RB: a `ranked` spec (R3, the mean of the members including R3m, plus its shift) and an `unranked` spec (E6 for TE, the E3 stack for RB, plus its own shift);
  - WR: plain E4+s.
- `later`: E6+s for TE and RB; E4+s for WR.
- Each spec carries its walk-forward median shift and the rows behind it. The RB stack also carries its weights and its three context splits.
- The champion member is `own_model`'s median and mean on the legacy columns. Job 2 can pass the board's own numbers instead (`champ=`).

**Version checks stored in each export:**
- `registry_hash` (store registry);
- `store_manifest` (sha of the feature-store manifest);
- `bakeoff_registry`;
- `champion_version` (sha of own_model's fields version, features, ridge, fit mode, LAD constants, calibration and the QB-upgrade layer);
- `columns`, the full input list.

`load(path, expect)` raises `ExportMismatch` on any difference.

### Parity (deliverable 3)
Each export was refitted and scored with the scorer, then compared with the stored rolling-origin numbers on the same rows.
- Tolerance: trees exact; linear ≤ 1e-9.
- The table shows the largest absolute difference over all weeks.

| | Weeks | Rows | Trees (M1) | Champion | Champion mean | Linear members | Shipped / later recipes |
|---|---|---|---|---|---|---|---|
| WR 2026 | 2–11 | 1,306 | 0 | 3.0e-12 | 1.4e-14 | ≤ 8.2e-13 | ≤ 4.1e-13 |
| WR 2025 | 2–18 | 2,304 | 0 | 7.3e-12 | 1.4e-14 | ≤ 1.2e-12 | ≤ 5.9e-13 |
| TE 2026 | 2–11 | 820 | 0 | 7.1e-13 | 7.1e-15 | ≤ 9.8e-13 | ≤ 3.1e-13 |
| TE 2025 | 2–18 | 1,420 | 0 | 7.0e-13 | 7.1e-15 | ≤ 7.2e-13 | ≤ 3.8e-13 |
| RB 2026 (L3, A4, H5) | 2–11 | 732 | 0 | 1.4e-12 | 1.8e-14 | ≤ 5.6e-13 | ≤ 7.6e-13 |
| RB 2025 (L3, A4, H1) | 2–18 | 1,380 | 0 | 2.3e-12 | 1.2e-14 | ≤ 8.5e-13 | ≤ 8.3e-13 |

- Covered: the RB stacks (E3), the rank member and its fill, and the shifts.
- Determinism: a second refit of TE 2026 Week 8 produced a byte-identical export (same sha256).
- Result file: `.cache/blend/parity.json`.

### Shipped recipes on the full rolling origin (deliverable 4)
- Graded rows 2021–26; paired MAE gain in % of the baseline's MAE.
- z is clustered by team-game.
- "Seasons" counts the seasons won or tied.
- Result file: `.cache/blend/recipes.json` (`wirein.py recipes`).

| | WR (E4+s) | TE (R3+s, E6+s without a scrape) | RB (R3+s, E3+s without a scrape) |
|---|---|---|---|
| Rows | 12,918 | 7,701 (99.7% ranked) | 7,630 (99.7% ranked) |
| MAE: champion → ship | 4.607 → 4.498 | 3.017 → 2.964 | 4.594 → 4.495 |
| **Ship vs champion** | **+2.37% (z 9.5), 6/6** | **+1.80% (z 6.8), 6/6** | **+2.13% (z 6.9), 6/6** |
| Per season, 2021–26 | 2.9, 1.8, 1.6, 1.7, 3.7, 2.5 | 2.9, 1.2, 1.6, 1.7, 1.1, 2.2 | 2.5, 2.6, 2.1, 1.2, 2.5, 2.0 |
| Ship vs rank-free | n/a (+0.08% vs unshifted E4, z 1.7) | vs E6+s +0.88% (z 7.4), 6/6 | vs E3+s +0.68% (z 3.3), 6/6; vs E6+s +0.89% (z 4.0) |
| Top 12 a week: vs champion | +0.54% (z 0.9) | −0.13% (z −0.3) | +0.30% (z 0.5) |
| Top 12 a week: vs rank-free | | +0.12% (z 0.7) | +0.01% (z 0.0) |
| Top 24 a week: vs champion | +0.77% (z 1.7) | +0.97% (z 2.5) | +0.52% (z 1.2) |
| Top 24 a week: vs rank-free | | +0.34% (z 2.3) | +0.38% (z 1.3) |
| Thursday: vs champion | +4.09% (z 5.3) | +1.37% (z 1.5) | **−1.85% (z −1.2)** |
| Thursday: vs rank-free | | +0.30% (z 0.7) | **−2.12% (z −1.9)** |
| Not Thursday: vs rank-free | | +0.92% (z 7.5) | +0.88% (z 4.2) |
| Share scoring under the median, all / 2026 | 48.8% / 48.4% | 49.1% / 50.1% | 48.6% / 48.1% |
| Mean: squared-error gain vs the champion's mean | +2.32% (z 5.7) | +1.69% (z 3.8) | +1.77% (z 3.4) |

- Matches the earlier phases: R3+s and the ship differ by 0.00% on both TE and RB, so the rank-free fallback (20 rows with no weekly scrape) changes nothing measurable. The ranks test's weighted shift (R3s) scores the same (TE +1.79%, RB +2.13% vs the champion).
- **Thursday at RB is a warning.** The ranked recipe loses to E3+s on Thursday rows (544 rows), and it is negative in all six seasons. This is the same effect as the midweek replay below: a Thursday game reads a scrape from earlier in the week.

**Midweek (Wednesday) ranks, TE**
- Each row reads the latest scrape dated before Wednesday of its week. R3m is refitted per week; the controls are exact (0.0).
- Ranked share: 96.7% (99.7% with fresh scrapes).
- Wednesday ship vs champion +1.30% (z 4.5); vs E6+s +0.37% (z 2.2); vs the fresh ship −0.51% (z −3.4).
- Top 12: +0.02% vs E6+s; top 24: +0.07%.
- Conclusion: TE's rank member keeps a small edge midweek.
- File: `.cache/blend/midweek.json`.
**Midweek (Wednesday) ranks, RB.** The same setup; the stack weights are refitted per season. Controls are exact. Ranked share on Wednesday: 96.3%.

| RB, gain in % (z) | Pooled | Seasons won or tied | Per season, 2021–26 |
|---|---|---|---|
| Wednesday ship vs champion | −0.89 (−2.2) | 3/6 | −1.4, −1.5, −0.8, −2.2, +0.4, −0.1 |
| **Wednesday ship vs E3+s** | **−2.38 (−7.4)** | **0/6** | −2.4, −3.3, −2.2, −2.7, −1.7, −2.0 |
| Wednesday ship vs the fresh ship | −3.08 (−10.5) | 0/6 | |
| Top 12 a week: Wednesday ship vs E3+s | −2.94 (−4.1) | 2/6 | |
| Top 24 a week: Wednesday ship vs E3+s | −3.05 (−5.9) | 0/6 | |

- **RB's rank member hurts on a stale scrape, in every season.** This is the full-history version of the replay below.
- TE's doesn't: its Wednesday ship still beats E6+s.

### RB E3 live replay (deliverable 5)
**Setup**
- Phase 4's live-build rows for 2026 Weeks 8–11 (`.cache/champcheck/live/`), 298 graded rows, every one ranked.
- Scored by the exports with numpy hidden.
- Ranks read point-in-time at the build's own time: the latest scrape dated strictly before min(game date, build date).
- States:
  - Sunday morning: the final report;
  - Wednesday 16:10 UTC with no report;
  - Wednesday with synthetic Sleeper statuses.
- Files: `.cache/blend/replay_RB_2026.json`, `wirein_live.py replay 2026 8 11 RB`.

| RB, 2026 Weeks 8–11, gain in % (z) | Sunday | Wednesday | Wednesday + statuses | Sunday, scrape ≤ 3 days* |
|---|---|---|---|---|
| MAE: live vs offline, ship | 4.872 vs 4.873 (−0.03%) | | | |
| Ship (E3+R3+s) vs champion | +0.80 (0.67); offline +0.78 | **−1.32 (−0.88)** | **−2.36 (−1.51)** | +1.04 |
| E3+s vs champion | +1.27 (1.14) | +2.05 (1.80) | | |
| E6+s vs champion | +0.37 (0.35) | +1.47 (1.49) | | |
| Ship vs E3+s | −0.47 (−0.70) | **−3.44 (−2.73)** | **−3.72 (−2.98)** | |
| Ship vs E6+s | +0.43 (0.55) | **−2.83 (−2.14)** | −3.22 | |
| Top 12: ship vs champion | −0.69 (−0.40) | −4.09 (−1.38) | | |
| Top 24: ship vs champion | −1.33 (−0.84) | −3.61 (−1.59) | | |
| Top 12 / 24: ship vs E6+s | +1.53 / +1.54 | −2.37 / −2.30 | | |

\* Informational, not part of the tested recipe: `add_ranks(max_age_days=3)`. A Wednesday row then takes the rank-free recipe, giving +2.05% vs the champion and +0.59% vs E6+s on Wednesday.

**How far live moved from offline on Sunday**
- The champion is identical (≤ 1e-12).
- The ship moves 0.009 points on average (maximum 0.29), from the depth-chart snapshot.

**Plainly:**
- The RB E3+R3+s recipe **holds on Sunday morning builds**: live equals offline, and it beats E6+s and the champion there.
- It **does not hold on Wednesday builds**. The weekly scrape it reads is from the previous week, and the member then hurts. It loses about 3.4% to E3+s, the same recipe without ranks (z −2.7).
- Over just these four weeks, E3+s beat the ship even on Sunday (−0.47%, z −0.7). The full rolling origin says the opposite (+0.68%, z 3.3), so four weeks don't overturn it.
- The decision is the owner's:
  - (a) ship as specified;
  - (b) ship with a freshness gate: ranked only when the scrape is within N days of the game, E3+s otherwise. This needs a registered rolling-origin test first; the 3-day version is informational;
  - (c) ship E3+s (or E6+s) for RB this week.
- Until he decides, job 2 should wire option (c) as the fallback switch. The scorer already returns every series (`series["E3+s"]`, `series["E6+s"]`), so no refit is needed to switch.

**TE replay, same setup (`replay_TE_2026.json`), gain in % (z)**

| | Sunday | Wednesday | Wednesday + statuses |
|---|---|---|---|
| Live vs offline MAE | 2.6331 vs 2.6329 | | |
| Ship vs champion | +2.28 (1.87); offline +2.28 | +0.65 (0.45) | +1.61 (1.05) |
| Ship vs E6+s | +1.24 (2.36) | +0.99 (1.00) | +0.80 (0.81) |

TE holds in every state.

**WR replay (E4+s)**

| | Sunday | Wednesday | Wednesday + statuses |
|---|---|---|---|
| Live vs offline | 4.5864 vs 4.5859 | | |
| Ship vs champion | +2.18 (1.96) | +2.49 (2.15) | +2.50 (2.25) |

### Later weeks (deliverable 6)
**Setup**
- The `later` recipe: E6+s at TE and RB, E4+s at WR. Each 2026 build week (Weeks 2–10) was scored on two rows:
  - next week's row: week w with next week's game (`review.regame`);
  - a neutral-game row (`fs_live.neutral`).
- As Phase 4 defined it, next week is the next-week number, and weeks w+2 to w+5 average the next-week and neutral numbers.
- Graded against the points scored. File: `.cache/blend/later_2026.json`.

| 2026, gain vs champion % (z) | Next week | Weeks w+2 to w+5 |
|---|---|---|
| RB (E6+s) | +1.02 (1.24), n 576 | +2.62 (4.76), n 1,347 |
| WR (E4+s) | +2.00 (2.35), n 1,036 | +2.56 (3.36), n 2,505 |
| TE (E6+s) | +0.96 (1.42), n 651 | +0.47 (0.75), n 1,582 |

**Agreement with Phase 4's later-weeks records (`.cache/review/later/recs_*.json`)**
- Champion: within 2.3e-12 on all 7,697 rows.
- Candidate: the same on every row except two kinds.
  1. **Phase 4's bug, not this package's.** Phase 4's `review.later_export` stored the shift as `const[k][0]`, the shift of the week's first row. When that row has no candidate number, the stored shift is 0 instead of the week's real constant (about −0.1). This covers 49 position-weeks over 2021–26 (RB 13, WR 27, TE 9); in 2026, TE Weeks 6–9 and WR Week 4. The export uses the real constant, which is the shift `champcheck.shift` applies to every other row. Corrected section 8d numbers (see `reports/foundation_champion_check.md`, 8d, "Review corrections"): next week RB +1.04%, WR +1.83%, TE +0.74% (z 2.93); weeks w + 2..w + 5 RB +1.80%, WR +2.20%, TE +1.12%. No conclusion changes.
  2. One row in each of three weeks (WR W5, RB W3 and W8) moves by 0.02–0.14. This is consistent with a tree split at a threshold: this scorer rounds store columns to float32, as the training matrix does, and Phase 4's live scorer did not. Parity against the stored numbers is exact.

### Sizes, timings, memory
| | Export (gzip, as first measured) | Fit (current, as of W12) | Fit range across parity weeks | Score this week + later, no numpy |
|---|---|---|---|---|
| RB | 346 KB | 47.5 s (M1 17.5, recipes/stack 10.0, H5 9.8, L2 6.2) | 14–49 s | load 0.06 s, ranks 0.13 s, score 0.35 s (96 rows) |
| WR | 213 KB | 38.3 s (M1 23.7, L2 12.4) | 8–36 s | load 0.02 s, score 0.41 s (170 rows) |
| TE | 106 KB | 14.3 s (M1 6.9, L2 6.4) | 4–23 s | load 0.01 s, ranks 0.12 s, score 0.19 s (98 rows) |

- Weekly job, all three positions: about 100 s, peak 1.97 GB.
- On non-block weeks M1 and H-type members are reused, so a week takes 4–29 s.
- Scorer peak: 72 MB, most of it the 67 MB replay rows file it read.
- Exports with H1 (2025) are about 250 KB at RB.
- **Repository growth.** The live exports are now folders of uncompressed JSON (RB 924 KB, WR 589 KB, TE 295 KB on disk), one file per member, so git deltas them and the block members (M1, L3, H5, H1) keep identical bytes between refits. Simulated by committing the 2026 W2–11 exports week by week and repacking: about **315 KB a week** (233 KB on ordinary weeks, about 600 KB on block weeks), against 664 KB a week for the gzip files; about 5 MB a season. Most of an ordinary week is L2's coefficients, which change every week. Determinism is kept: the same export writes the same bytes, and `load` checks each member file against the sha256 in `export.json`.

### For job 2: the API
```python
import blend_model as BM
model = BM.load(BM.model_path("RB"), build=(season, week), warnings=inp.warnings,
                expect={"pos": "RB", "registry_hash": ..., "store_manifest": ..., "champion_version": "current",
                        "columns": available_names})
rk = BM.add_ranks(rows, ecr_hist.provider(), "RB", now=build_utc,             # RB/TE only; never stored or shown
                  key=lambda r: r["sleeper_id"], warnings=inp.warnings)      # provider() is keyed by Sleeper id
out = model.score(rows, recipe="this_week", champ={pid: (median, mean)},     # or recipe="later"
                  warnings=inp.warnings, ranked_rule=None)                  # ranked_rule: row -> bool, optional
out[pid]["median"], out[pid]["mean"], out[pid]["recipe"]        # "ranked" / "unranked" / "plain"
out[pid]["this_week"], out[pid]["later"], out[pid]["series"]    # every recipe and series, e.g. series["E3+s"]
```

- **Rows** are dicts with `pid` (the store's gsis id), `season`, `week`, `team`, `gameday` or `kickoff_utc`, the store columns and the legacy columns (`own_model` FIELDS).
  - Missing, NaN, Infinity, None and text all read as missing.
- **`champ`** is optional. Without it, the export's champion is used. Passing the board's own `own_model` numbers keeps one champion.
  - Parity was measured with the export's champion.
- **`BM.champion_version(pos)`** returns the hash to compare with the export's.
- **`BM.RANK_COLS[pos]`** lists the columns `add_ranks` fills.
- **Training job:**
  - `python scripts/train_blend.py current SEASON WEEK [POS...]` writes `data/models/` (weekly, Tuesday, with numpy).
  - `fit POS S W [--out DIR]` fits one export.
  - `parity S W0 W1 [POS...]` re-runs the check.
  - In Python: `train_blend.fit(pos, s, w)` returns `(export, timings)`.
- **Midweek RB:** whichever option the owner picks, read it from `out[pid]["series"]` and don't refit.
- **Reviewer's notes for job 2:**
  - Whitelist only `median`, `mean` and `recipe` from the scorer's output. Members, series, the `ecr_*` columns and `om_rb_esh` never reach the board JSON, the ledger or the factor tables.
  - `add_ranks` mutates the rows it is given: pass copies.
  - Call `add_ranks` on each team's full RB universe in one call: `om_rb_esh` is normalised over the rows passed.
  - `champ=` is the healthy own-model median and mean, before the chance of playing and absence pricing.
  - Surface every warning: `load(..., warnings=)`, `add_ranks(..., warnings=)` and `score(..., warnings=)` append to the build's list (also on `.warnings` of the result).
  - Rank age: RB loses on scrapes 4 or more days old; TE gains at every age. A registered gate test is running separately; when it reports, pass its rule as `ranked_rule`. No gate is implemented here.
  - CI: adding `tests.test_blend_model` to the offline suites in `board.yml` is job 3's (owed).

### Open risks
- **RB rank staleness** (the replay above, plus the Thursday rows). This is the main open decision.
- **Dependence on the bake-off code.** The weekly job imports the dev bake-off modules (`scripts/dev/bakeoff/`) and the stored walk-forward units in `.cache/bakeoff` and `.cache/bakeoff_ranks`, which feed the shifts and stack weights.
  - A fresh runner has neither. The keyed walk-forward file (`.cache/blend/wf/`, about 3.5 MB for the three positions) replaces the units after `freeze`, and `extend` carries it forward week by week, so that file (plus the tuning units for a new season) is what must be carried.
- **2027 needs new tuning units** (seasons 2025 and 2026) and new RB family picks. Until they exist, `picks` raises for 2027 rather than guessing.
- **Data range.** The matrices and legacy rows stop at 2026 Week 11 (`LAST_WEEK`). The current exports are fitted on graded rows through Week 11. Each new week needs the store rows and the champion's legacy rows rebuilt first.
- **H5 is pooled across RB, WR and TE.** An RB fit loads all three matrices; this sets the 1.97 GB peak.
- **ECR keys.** Rows carry `pid` = the store's gsis id (the per-player state needs it). `ecr_hist.provider()` (the live build's ranks) is keyed by Sleeper id, so job 2 passes `key=` returning the row's Sleeper id; only the research source `feats.source()` keys by gsis. The coverage guards (ranks and state, above) turn a mismatch into the rank-free recipe or unknown-player scoring plus a warning, never silent numbers.
- **Determinism** (byte-identical refits, exports and `extend` files) is proven on this machine only: the same numpy, scipy and LightGBM builds, one thread. Another machine or library version may differ in the last bits.
- **Phase 4's later-weeks table** carries the first-row shift bug above. Its conclusions stand (the shift is about −0.1), but its numbers are slightly off on four weeks.

## Phase 5 job 2: the live build (6 Dec 2026)

**Verdict first.** The blend is wired into the live values behind `data/blend_switch.json`, shipped **off**. With it off the board is byte-identical to before. With it on (checked locally, live, 2026 Week 13), every RB, WR and TE number on the board comes from the blend with no warning and no fallback. After the review fixes, a team-news (fast) build rebuilds this week's rows with today's statuses: it adds 12.8 s and peaks at 2.5 GB (whole fast build 174 s), and its numbers equal a full build's on the same news (0.00 on every forced teammate). A full build adds about 98 s and peaks at 4.4 GB (2.2 GB without the blend).

### Review fixes (6 Dec 2026)
The independent review confirmed: off gives the same board; on gives 100% coverage, nothing leaks to the public board, and ranges are rebuilt around the new number. Its findings, and what was done:

| # | Finding | Fix | Test (fails with the fix removed) |
|---|---|---|---|
| 1 | Team-news (fast) builds didn't carry news into the blend: only the champion member was refreshed, so a WR (no champion member) never moved, and RB/TE moved 25–45% of a full build's change | **(a) fitted.** The full build saves `.cache/blend_facts_<season>_<week>.pkl` (pickle: the 11 sources the status-dependent and champion features read, plus this week's result; 311 MB, 3.6 s). A fast build loads it (3.3 s), makes fresh champion rows with today's statuses, runs `fs_live.fast_rows` on the full build's universe, refreshes the weekly ranks and scores. Keyed by week, the full build's id (the member copy's `saved_at`) and the facts loader version; the season's facts stamp is logged; over 30 h old it warns. Any failure re-finishes the copy's members with a page line (the old path). (b) was not needed and not built | `FastBuild.test_team_news_moves_wr_rb_and_te_as_a_full_build_does` (TOL 0.01), `test_rebuild_failure_refinishes_the_copy_and_says_so`, `FastState` (4) |
| 2 | with/without scaled by blend ÷ own, unbounded (48 of 363 rows outside [0.5, 2], up to 16.5×) | Additive: own_model's what-if + (blend − own), floored at 0; the expected number is that × the what-if's chance of playing. Off: exactly the old numbers | `WithWithout` (3, `matrix.live` the only fake): a backup with own 0.1 and blend 1.6 shows 5.5 / 1.6, not 64 |
| 3 | No guard against silent drift (the registry hash moves on every code edit) | Input profile and output band in each export (below); a trip leaves that position on own_model with a page line | `Guards` (9) |
| 4 | Stale exports served forever | Served with a warning for 1 or 2 missed weekly fits, refused after (`blend_model.MAX_MISSED_FITS`) | `test_export_two_missed_fits_still_served_three_refused` |
| 5 | Jargon and exception text on the page | `blend_live.Report`: page lines in plain words, the technical detail in `summary["log"]` (the build log) | `PlainWords`: 23 distinct page lines from every fallback, none with `export`, `member`, `champion`, `ECR`, `recipe`, `blend`, an exception name, a file name or `_` |
| 6 | Grader counted blend rows as own_model | Blend rows leave the `own_model (fit)` buckets and `n_own`; `blend_vs_own` per position: MAE each, difference, SE clustered by team-game, and a scorecard table | `Grader` (2) |
| 7 | A failure after the try re-ran for every team; a failed full build reusing an old copy had no stale flag; raw input names in `wrap.challengers[*].change` | `model.blend_values` caches a failure on the shared Ctx; the copy's 30 h flag applies on that path; `display._strip` drops `change` under `wrap.challengers` (the page never read it) | `OtherTeams.test_a_failure_is_cached_for_every_team`, `FastBuild.test_failed_full_build_with_an_old_copy_is_flagged_stale`, `DisplayStrip` |
| 8 | No test of other teams' boards with the switch on; with/without mocked | Owner's board plus the other team's from the shared Ctx, the blend run once | `OtherTeams.test_other_teams_boards_build_with_the_switch_on`, `WithWithout` |

**Forced team news (live, 2026 Week 13, Sunday 10:13 UTC).** A full build; then a fast build with Jahmyr Gibbs (RB, DET) and Jaxon Smith-Njigba (WR, SEA) ruled Out in the player table (`blend_check.py --fast --force-out 9221,9488`); then a full build with the same news. "Before" is the first full build (blank: the player was not in that build's sample).

| Out | Teammate | Pos | own before | own after | blend before | fast blend | full blend | fast − full |
|---|---|---|---|---|---|---|---|---|
| Gibbs | Amon-Ra St. Brown | WR | 18.32 | 20.08 | 17.53 | 17.96 | 17.96 | 0.00 |
| Gibbs | Jameson Williams | WR | | 12.61 | | 12.53 | 12.53 | 0.00 |
| Gibbs | Isaac TeSlaa | WR | 4.02 | 4.40 | 3.50 | 3.89 | 3.89 | 0.00 |
| Gibbs | Sam LaPorta | TE | 10.44 | 11.30 | 9.71 | 9.98 | 9.98 | 0.00 |
| Gibbs | Sione Vaki | RB | | 14.04 | | 10.37 | 10.37 | 0.00 |
| Smith-Njigba | Cooper Kupp | WR | | 11.65 | | 8.20 | 8.20 | 0.00 |
| Smith-Njigba | Rashid Shaheed | WR | | 8.60 | | 11.39 | 11.39 | 0.00 |
| Smith-Njigba | Tory Horton | WR | | 5.85 | | 6.27 | 6.27 | 0.00 |
| Smith-Njigba | AJ Barner | TE | 9.17 | 11.38 | 7.73 | 8.50 | 8.50 | 0.00 |
| Smith-Njigba | Zach Charbonnet | RB | | 15.73 | | 13.38 | 13.38 | 0.00 |
| Smith-Njigba | Emanuel Wilson | RB | | 13.97 | | 9.36 | 9.36 | 0.00 |
| Smith-Njigba | Jadarian Price | RB | 6.45 | 7.21 | 6.22 | 6.76 | 6.76 | 0.00 |

Every teammate in both lists (20) matches the full build to 0.00. Fast against full on the same morning without news: at most 0.01 (rounding) over 96 sampled rows. With the fix the WRs move (St. Brown +0.43, TeSlaa +0.39); before it, a WR could not move on a fast build at all.

**Ranks on a fast build:** the rank lookup is re-read (`ecr_hist.provider`, cache and ledger only), so a newer scrape seen since the full build counts.

**Guards** (`train_blend.input_profile`, `output_band`; `blend_live.input_guard`, `output_guard`):
- *Inputs.* Per used column, over the 8 weeks before the export's week: mean of weekly means, their SD, the 0.5% and 99.5% quantiles, null share (4 significant digits). The brief's example rule (live mean more than 4 SD of the weekly means away; null share up 0.2) trips on 16–23 columns in **every** history week (rare events such as international games, trend counts, heavy-tailed ratios), so it was not used. The guard instead trips when **25 or more** columns have under half their live values inside the profile's range, or any column's null share rises by **more than 0.6**. On 2022–26 history (each week from Week 3 against its 8 weeks before) the worst week had 6 such columns and a null rise of 0.48, so history never trips. It runs from Week 3 (weeks 1–2 compare with last season). Not read: lines and what is built on them (`g_*`, `t_g_*`, `implied`, `spread`, `total`, `li`, `opp_implied`, `snap_x_imp`, `opp_x_imp`, `om_opp_x_imp`, `om_xpts_imp_q`, `om_xpts_imp_cq`, `om_k_imp2`), weather (`wind`, `cold`, `dome`), PFR a week late (`p_pfr*`, `p_den_pfr*`, `p_den_targets_w_pfr*`, `o_pfr*`, `xfp`, `yac`, `broken`, `drops`, `rz`, `gl`), mid-week reports (`a_rep*`, `a_report*`), live-only flags (`a_unplayed*`, `p_role_pbp_missing*`, `t_pbp_missing*`), ranks (`ecr_*`, `om_rb_esh`) and formulas (`x_*`). Live Week 13: RB 1 column out of range of 1,799, WR 0, TE 0; no null rise.
- *Outputs.* Per recipe, each history week's mean of (blend − champion) and mean absolute difference (walk-forward, 2021–26, 96 weeks); the band is mean ± 4 SD. A position trips when its week's mean difference is outside the band or its mean absolute difference is above the top. Bands and live Week 13:

| | mean difference band | live | mean abs. difference ceiling | live |
|---|---|---|---|---|
| RB this week / next | −1.15 to 0.89 / −0.93 to 0.61 | −0.26 / 0.04 | 2.03 / 1.42 | 1.01 / 1.02 |
| WR this week / next | −1.50 to 1.19 | 0.21 / 0.47 | 1.75 | 1.05 / 1.14 |
| TE this week / next | −0.76 to 0.41 / −0.60 to 0.40 | −0.26 / −0.19 | 0.93 / 0.77 | 0.49 / 0.36 |

- The exports were re-written with `train_blend.py guards 2026 13 --root .cache/blend/mat` (no refit: members and recipes keep their bytes; two runs byte-identical). `fit` now adds the guards itself (about 4 s a position). `export.json` grows from 39 KB to about 130 KB a position (36 KB gzipped): about +100 KB of repository growth a week on top of the 315 KB.

### What is wired, and where
| File | Function | Change |
|---|---|---|
| `scripts/blend_live.py` (new) | `healthy`, `finish`, `apply` | `healthy` is the one function for the blended healthy value per (position, kind): `this` (recipe `this_week`), `next` and `neutral` (recipe `later`). `apply` puts it into the three values dicts every view reads. |
| `scripts/model.py` | `blend_values` (new), `build_board` (one call after next week's values), `with_without_rows` | `build_board` calls `blend_values` once per build on the shared Ctx (`shared(ctx, ("blend", wk))`), so it runs once for every team's board. It replaces `ctx.matrix_values`, `ctx.pregame_values` and `ctx.next_values`. `p["matrix"]["recipe"]` goes to the ledger only. `with_without_rows` moves own_model's what-if numbers by blend − own, floored at 0 (exactly the old numbers when off). |
| `scripts/blend_model.py` | `Blend.from_members` (split out of `score_row`) | Recipes from member numbers already in hand. The numbers are identical; this is what the fast build uses. Each recipe result also names its `series`. |
| `scripts/ledger.py` | `update` | A blended entry records `own_model: "blend"` and `recipe` (for example `"E4+s"`). No member number or rank is recorded. |
| `scripts/grade_ledger.py` | rows, `grade` | Blend rows are graded as their own model (`by_model[pos]["blend"]`). |
| `scripts/build_board.py` | `main` | Prints the blend's counts and cost to the build log. |
| `data/blend_switch.json` (new) | | Each of RB, WR and TE is `false`. |
| `scripts/dev/blend_check.py` (new) | | The live check below. |

`matrix.py` is not changed.

**What a blended entry changes.** Only `healthy` (the shifted median), `mean`, `value` (= healthy × the row's own chance of playing), `neutral` (the blend's mean on a neutral game) and `recipe` change.
- Everything else stays own_model's: `p_play`, `p_basis`, `status`, the factor table, `own` and `base`.
- So the chance of playing, absence pricing (`waivers.priced_ros`), return curves, ranges and the QB layers act on top exactly as before.
- `Ctx.live_values`, `Ctx.skill_ros_live`/`ros_live`, `later_weeks`, Future lineups, waivers and trades read the same dicts. There is no second path.
- The factor table stays own_model's (it explains `own_pts`). It is ledger-only anyway: `public_board` strips `matrix`.

**Spec mapping**
- **WR:** E4+s for every number.
- **TE:** this week R3+s (the rank member on every build; E6+s only when there is no usable scrape). Next week and the neutral game use E6+s, the export's `later` recipe.
- **RB this week:** R3+s when the latest weekly scrape is at most 3 days before the game's date (`add_ranks(max_age_days=3)`), else E3+s. **RB next and later weeks:** E6+s.
- **Mean:** the unshifted blend + own_model's mean − median for that row, floored at 0.
- **The champion member** is the board's own healthy own_model median and mean, before the chance of playing:
  - `matrix_values` for this week;
  - `pregame_values` for games under way;
  - `next_values` for next week.
- **On a neutral game** the board has no own_model median, so the export's champion member is used on the neutral row's legacy columns. Job 1's later-weeks test scored it the same way.

**Rows.** `fs_build.load([season])`, then:
- `fs_live.live_rows` for this week (keyed by gsis `pid`; the RB universe per team is passed whole to `add_ranks`, on copies, with `key=sleeper_id`);
- `fs_live.neutral` on each row;
- `fs_live.next_week_rows` for next week.

The champion rows take `matrix.without_statuses(sleeper, locked_teams)`. A team whose game has kicked off therefore reads the pre-game report. Its healthy blend value is the pre-kickoff one in both the `pregame` and `now` entries (`fs_live.live_facts` already keeps the pre-game report for kicked-off teams).

### Switch off: identical board
- **Replay.** `build_board.py --replay 12` with the code before this job (ce61f4a, extracted to the scratchpad) and with this branch, on the same cache: the boards are identical except `sources.Sleeper.fetched_at` (the fetch time).
- **Offline.** `test_blend_live.Board.test_switch_off_board_identical_to_no_blend_step`: build_board on the fixture league with the blend step against the step removed gives the same JSON. `SwitchOff.test_off_returns_the_same_values_and_loads_nothing`: the same objects are returned and no rows or ranks are loaded.

### Fail soft, owner first
Every failure leaves that position on own_model and adds one plain line to `inp.warnings` (no file, column or exception names; the technical detail goes to the build log as `summary["log"]`). The board is never failed; a failure is cached on the shared Ctx, so other teams' boards don't re-run it.

| Failure | What happens |
|---|---|
| Export missing or unreadable | The position falls back. |
| Export refused: in sample, another season, champion version, columns missing from the live rows, more than 2 weekly fits missed | The position falls back. |
| Export 1 or 2 weekly fits behind | Used, with a page line. |
| Input guard or output guard trips | The position falls back. |
| Facts or rows fail, or the memory guard trips (< 3.5 GB free) | The last full build's copy is used if one exists for this week and exports, with a warning naming its time (and the 30 h flag). Otherwise all switched positions fall back. |
| Fast build: the saved state is missing, refused or fails (< 2 GB free, another week or full build, another facts loader) | The copy's members are re-finished with today's own_model, with a page line that team news is only in part. |
| Rank key space wrong | The rank-free recipe, with a warning (blend_model's guard). |
| Per-player state guard trips | The scorer's warning. |
| Coverage: the blend serves under 80% of a position's own_model values | That position falls back for that dict (this week or next week). |
| A single player with no blend row (no game columns, not in the rows) | He keeps own_model's number. A count line is added. |

- **Registry hash.** The legacy group's hash folds every module that `matrix.py` and `own_model.py` import, transitively. That now includes `model.py` and `blend_live.py`, so any code edit moves it. Following design 3.9 (`fs_live.check_export`: a warning, never an error), a moved registry hash is **not** a refusal. It is recorded as `summary.registry_changed` in the build log. Refusals come from the champion version and the column list. **For the chief of staff:** decide whether this deserves a page warning.

### Cost (local, 4 cores, live 2026 Week 13, owner's board only)
| Build | Data | Owner's board | Total | Peak memory | Blend step |
|---|---|---|---|---|---|
| Full, switch off | 108.5 s | 194.2 s | 302.7 s | 2.19 GB | n/a |
| Full, switch on (before the fixes) | 91.7 s | 241.3 s | 333.0 s | 4.29 GB | 107.1 s |
| Fast, switch on (before the fixes: members re-finished only) | 89.9 s | 81.3 s | 171.2 s | 1.90 GB | 0.1 s |
| **Full, switch on (after)** | 107.9 s | 212.0 s | 319.9 s | **4.44 GB** | 97.8 s (rows 95.0 s incl. saving the fast state 3.6 s, scoring 2.5 s) |
| **Fast, switch on (after)** | 88.6 s | 85.5 s | **174.1 s** | **2.54 GB** | **12.8 s** (state 3.3 s, champion rows, `fast_rows`, scoring) |

- **Fast path (corrected):** a fast build loads no facts from the sources. It reads the full build's member copy (`.cache/blend_live_<season>_<week>.json`, 136 KB) and the saved state (`.cache/blend_facts_<season>_<week>.pkl`, 311 MB), rebuilds this week's rows with today's statuses and scores them. Team news therefore reaches every member through the rows (the status-dependent features and the champion's columns), as on a full build, not only through own_model. Next week's members stay the full build's (next week's rows carry no statuses).
  - Both files are refused for another week, a changed export or another full build; over 30 hours old, a page line says so.
  - Without a member copy, the fast build stays on own_model with a page line; without the saved state, it re-finishes the copy's members (the old path) with a page line.
  - Budget held: the fast build stays under 5 minutes (174 s) and 4.5 GB (2.54 GB).
- **Full builds** (04:10 daily, 16:10 Mon–Sat): about +98 s and +2.2 GB peak (4.44 GB), inside a 7 GB runner; plus 311 MB written to `.cache`.

### Data refresh (step 6)
- `calibrate.LAST_WEEK` is now `{2026: 12}`. This constant is read only by the offline calibration (`calibrate.load_rows`, not re-run) and by the store's champion rows. **No live or published champion number changes.**
- The store was rebuilt for 2026 (all 15 parts) and the legacy group for 2020–25 (its hash moved). Labels were rewritten. The cache already held Week 12 complete (fetched 4 Dec), and the store build refreshed it.
- **Matrices:** rebuilt into `.cache/blend/mat` (RB 11,608 rows, 8,923 graded).
- **`extend` 2026 W12:** RB 87, WR 150 and TE 100 graded rows; no walk-forward gap.
- **`current 2026 13`:** the exports in `data/models` are now "fitted on graded rows before 2026 week 13". They load cleanly for a Week 13 build, with no warning.
- The validator still calls legacy parts "stale" whenever a module in the champion's code closure is edited (see Registry hash above). Their content does not depend on those edits.

### Live check (switch on, local, not committed on; 2026 Week 13, Sunday morning)
- **Warnings:** none. No fallback. (Re-run after the review fixes in `.cache/blend/j2fix/`: the same coverage and recipes, no warnings, no NaN or negative values; guards as above.)
- **Coverage:** 100% at every position.
  - This week: WR 182 (all E4+s); TE 104 (all R3+s); RB 105 (98 R3+s, 7 E3+s).
  - Games under way (Thursday): WR 15; TE 7 (R3+s); RB 7, **all E3+s**. Thursday's scrape is more than 3 days before the game, so the gate works.
  - Next week: WR 198, TE 112 and RB 111 (E6+s at TE and RB).
- **Sanity:** no NaN or negative values in any dict. Future lineups and waivers ran. The page smoke test (`tests/test_page`, the live board as `data/board.json`) passed: 49 tests, OK.

**The owner's roster**

| Player | Pos | Today | Blend | Recipe | Mean today → blend | Next week today → blend | Chance of playing |
|---|---|---|---|---|---|---|---|
| Chase Brown | RB | 12.17 | 12.23 | R3+s | 13.76 → 13.94 | 11.69 → 11.81 | 1.0 |
| Travis Etienne Jr. | RB | 8.86 | 9.20 | R3+s | 10.33 → 10.80 | 8.90 → 9.47 | 0.92 |
| Chig Okonkwo | TE | 8.89 | 8.53 | R3+s | 10.51 → 10.21 | 8.42 → 7.53 | 0.92 |
| DeVonta Smith | WR | 13.40 | 13.39 | E4+s | 14.39 → 14.51 | 14.23 → 14.32 | 0.63 |
| George Pickens | WR | 10.26 | 13.80 | E4+s | 13.53 → 17.20 | bye | 1.0 |
| Rome Odunze | WR | 9.69 | 11.59 | E4+s | 11.49 → 13.52 | 10.38 → 10.74 | 1.0 |
| Ladd McConkey | WR | 9.43 | 7.55 | E4+s | 11.07 → 9.32 | 10.22 → 7.19 | 1.0 |
| Caleb Douglas | WR | 6.44 | 9.08 | E4+s | 8.08 → 10.85 | 7.46 → 8.24 | 1.0 |

QB, K and DEF are unchanged (Daniels 18.0, Williams 16.9, Bates 8.6, TB 8.8).

**Matchup:** my mean 109.7 → 115.5, win 30% → 32%.

**Sample of about 30 a position** (the 12 highest by own_model's number, then spread): `.cache/blend/check_on/check.json`.

| | Rows | Blend − today, mean | Mean absolute difference | Largest | Top 6 |
|---|---|---|---|---|---|
| RB | 30 | −0.36 | 1.01 | −4.3 | Gibbs, McCaffrey, Robinson, Irving, Cook, Hubbard (two swap places) |
| WR | 27 | −0.09 | 1.24 | −4.4 | JSN, Nacua, Chase, Lamb, St. Brown, London |
| TE | 29 | −0.25 | 0.57 | −2.9 | McBride, Kittle, Fannin, Likely, Kelce, LaPorta |

**Pre-existing, not from the blend.** The public board's weekly wrap names past challenger experiments in text ("remove ecr_wk_l, ...", "remove om_rb_esh, ..."). These are names, not values, and they appear with the switch off too. No rank value, member or series reaches the public board (tested).

### Tests (`tests/test_blend_live.py`, 61 after the review fixes, standard library, numpy hidden)
- After the fixes: the 35 below (messages now plain words, detail checked in the log) plus 26 for the fixes (table above). Each new guard was removed by hand and its test failed (input guard: 4 tests; output guard: 2; missed fits: 1; additive shift: 2; challenger strip: 1; fast rows ignored: 1; failure cache: 1; grader split: 1); then restored.
- Suites: `scripts/dev/gate.py --no-numpy --extra tests.test_blend_live tests.test_blend_model`: 1,931 OK (43 skipped). The venv: blend, live-blend and bake-off tests (incl. rank gate), 158 OK. `tests.test_page` on the switched-on live board: 49 OK (1 skipped).

Before the fixes:
- **Switch off:** the same objects come back, nothing is loaded, and the fixture board is identical. A missing or broken switch file reads as off. The committed switch is off.
- **Switch on, with synthetic exports and rows:**
  - this week, games under way, next week, the neutral game and the mean each equal the scorer's numbers, with the right champion;
  - value = healthy × chance of playing;
  - QB, K, DEF and unswitched positions are untouched;
  - `Ctx.skill_ros_live` reads the blended this-week, next-week and neutral numbers;
  - the with/without ratio.
- **RB and TE ranks:** RB is ranked at scrape ages of 2 and 3 days and rank-free at 4 and 6; TE is ranked at every age.
- **Each fallback warns and keeps own_model:**
  - missing export;
  - in-sample export;
  - stale export (warns, still used);
  - champion version refused;
  - export column missing from the rows;
  - registry moved (noted only);
  - rows fail;
  - memory guard;
  - coverage guard;
  - one player with no row;
  - rank key space wrong;
  - own_model not the champion.
- **Fast build:**
  - reuses members with today's champion and loads no rows;
  - with no copy, falls back;
  - an old copy warns;
  - a changed export refuses the copy;
  - a failed full build reads the copy.
- **Whitelist:** `merged` reads only `KEEP`. The blended dicts add only `recipe`. A scan of the public board finds no member, series or rank column. **Deliberately injecting `members` or `ecr_wk_l` fails the scan.** Copying the scorer's output whole into the values also fails it (checked by hand, then restored). The ledger records `own_model: "blend"` and the recipe only, and is unchanged when off. The grader splits out blend rows.
- **Breaking a rule by hand fails a test:** RB's gate set to `None` (1 failure); value not multiplied by the chance of playing (3 failures).
- **Suites run:**
  - `scripts/dev/gate.py --no-numpy --extra tests.test_blend_live tests.test_blend_model`: 1,905 tests OK (43 skipped).
  - The venv: blend, live-blend and bake-off tests, 132 OK.
  - `tests.test_page` on the live board: 49 OK.

### Second-review fixes (S1, S2, N1, N4; 6 Dec 2026)
From `reports/foundation_wirein_review2.md`. The switch stays off.

**S1. A per-column guard on each export's most influential columns.**
- *Which columns* (`train_blend.influence`, `influential`). On the 8 guard weeks' rows (2026 W5–12), each input column in turn is multiplied by 10 and by 1/100, and the rows are re-scored. Only the members that read the column are re-scored, with the scorer's own functions; a test checks the result against a full re-score. A column's influence is the larger mean absolute change in the recipe's median. Kept: the top 15 per recipe (`this_week`, `later`) with at least 0.02 points. That gives RB 23 columns, WR 15 and TE 16.
- *own_model's number is held fixed in the scan.* Live, the champion member is own_model's own number, which the blend's rows don't feed. Falling back to own_model can't help with a column that moves only own_model. That is why the review's RB `snap4`, `om_shr`, `recent` and `om_b_kal` and TE `om_lead` are not on the list. With own_model held, they move the blend by only 0.01–0.10 points (RB ranks 59–1,082 of about 1,800); the review's 0.5–0.9 came through the champion member.
- *Columns that were exempt are included and checked like the others*: the ranks `ecr_wk_l` and `om_rb_esh`, the lines `om_opp_x_imp`, `om_xpts_imp_cq`, `snap_x_imp` and `opp_x_imp`, and PFR `p_pfr_rushing_yards_before_contact_h4`.
  - Lines and PFR differ live only in timing: lines of the moment against closing lines, and PFR a week later. Their scale is the same.
  - The rank columns exist only after `add_ranks`, so the guard reads the rows with the ranks added (`blend_live.ranked_rows`, the same function `healthy` uses). The history side comes from the ranks file the fits read.
  - No influential column had to be skipped.
- *Rule* (`blend_live.column_guard`, after the existing input guard, on full and fast builds, from Week 3). A column trips on any of three tests:
  - under 75% of its live values inside the profile's 0.5–99.5% range;
  - its live mean more than 10 weekly SDs from the profile's mean;
  - its mean |x| more than a factor of 3 from the profile's (|log ratio| > ln 3).

  A trip leaves the position on own_model with the existing line ("its player data looks unusual (a data feed may have changed)"); the column and the numbers go to the build log. A column with under 20 live values is skipped; the null-share rule covers a column that has gone null.
- *Thresholds from history* (2022–26, every week from Week 3, each against its own 8 weeks before, the exports' 54 columns; 222 position-weeks): **no week trips.** The worst week on each test:

  | Test | Worst history week | Bar |
  |---|---|---|
  | share inside the range | 0.898 (RB `t_rb1_share_hc`, 2026 W3) | 0.75 |
  | mean in weekly SDs | 7.82 (WR `a_room_best_act_sh`, 2025 W18) | 10 |
  | scale, \|log ratio\| | 0.549, a factor of 1.73 (RB `om_b_snap_jump`, 2026 W3) | 1.10, a factor of 3 |

  Live 2026 Week 13 rows (from the saved state, ranks added) against the committed profiles: nothing trips (RB 23 columns checked, WR 15, TE 16). The worst clean scale log is 0.17.
- *Corruption* (live Week 13 rows, one column at a time, ×10 and ÷100). Every one of the 54 columns is caught at RB, WR and TE, 108 of 108 cases, and the scale test alone catches each one (|log ratio| ≥ 2.13). The old input guard caught none of them. A ÷100 often stays inside the range (inside share 1.0) and leaves a mean near 0 within 10 SDs (for example RB `om_b_snap_jump`: 0.23 SD), so the range and mean tests alone would miss it.

  | Position | Columns | ×10 caught | ÷100 caught |
  |---|---|---|---|
  | RB | 23 | 23 | 23 |
  | WR | 15 | 15 | 15 |
  | TE | 16 | 16 | 16 |

- *Residual.* A units change in a column below the top 15 is not checked one by one. Each such column moves the blend at most 0.19 (RB), 0.20 (WR) or 0.06 points (TE) on the guard weeks.
- *Export size:* `export.json` grows by about 2 KB a position (RB 134.7 → 136.8 KB, WR 127.3 → 129.0, TE 126.0 → 127.8). The member files are unchanged, and two runs are byte-identical.

**S2.** A full build calls `load_models` first. When every export is refused, it skips the facts load and the pickle and returns each position's reason. The column check against the rows now runs after the rows (`missing_cols`, shared with the fast path) and still refuses that position as `file_mismatch`. `load_models` lost its `row_cols` argument.

**N1.** `add_guards` (the `guards` command) runs fit's completeness rule (`check_coverage`) first: no graded rows for week w − 1, or a gap in a walk-forward series, raises `WalkForwardGap`, and nothing is written. The message now says to pass `--root .cache/blend/mat`.

**N4.**
- The state's version and week check stays. A code deploy between a full build and a fast build keeps the same build id, so this check is the only one that catches a changed state format. It is now tested (version bumped; the same build's file under another week's name).
- The fast path's own 30-hour flag is removed. It read the same timestamp as the copy's `saved_at`, which `_read_copy` already flags.

**Live check** (switch on in process, 2026 Week 13, Sunday; network open).
- `blend_check.py --switch on --fast` run first fell back with "the new model's weekly file changed since the last full build". That is correct: the re-written exports refuse the old copy.
- A full build (`--switch on`) and then the fast build both run with **no warning and no fallback**: 100% coverage (this week RB 105, WR 182, TE 104; next week 111, 198, 112), and no bad row or value.
- Column guard: RB 23 columns checked, WR 15, TE 16, none tripped. The fast build rebuilt its rows (`fast_rows: true`).
- Time and memory: full build 97.7 s, peak 4.45 GB; fast build 13.5 s, peak 2.54 GB (unchanged).

**Suites:** `scripts/dev/gate.py --no-numpy`: 76 modules, 2,223 tests OK (46 skipped). The venv: `tests.test_blend_live tests.test_blend_model`, 132 OK.

**Tests.**
- `tests.test_blend_live`: 71 (was 61). Column guard: 7, of which 1 checks the committed exports. S2: 2. N4: 1.
- `tests.test_blend_model`: 61 (was 58). The scan matches a full re-score and holds the champion: 1. Profile and determinism: 1. N1: 1.
- Mutations, each in a scratch copy and then thrown away; every one fails tests:

  | Mutation | Tests that fail |
  |---|---|
  | column guard always passes | 4 |
  | column guard not called | 2 |
  | scale test removed | 2 |
  | S2 order reverted | 1 |
  | N1 check removed | 1 |
  | N4 check removed | 1 |
  | champion not held in the scan | 1 |

### Third-review fixes (SF1, SF2, SF3, N-d, N-b; 6 Dec 2026)
From `reports/foundation_wirein_review3.md`. The switch stays off. Scripts of the checks: `.cache/blend/rev4/` (`hist_scan2.py`, `live_grid.py`, `next_scan.py`, `mg.py`).

**SF1. The mean test needs a real shift.** It now trips only when the live mean is more than 10 weekly SDs from the profile's **and** more than `COL_MEAN_REL` = 0.25 of the profile's mean |x| away. The weekly SD comes from 8 weekly means and is tiny for share columns, so 10 SDs alone was a few per cent of the level.
- History (2022–26, every week from Week 3 against its 8 weeks before, 222 position-weeks): no trip. The worst week by SDs is 7.82 (WR `a_room_best_act_sh`, 2025 W18), a shift of 5.8% of the level. Among weeks over 5 SDs the largest shift is 17.7% (RB `om_b_snap_jump`, 2024 W3, 5.0 SDs). Both bars together: worst 0.62 of the way (RB `a_room_best_act_sh`, 2024 W18: 6.2 SDs, 15%).
- Live Week 13: TE `a_room_best_act_sh` is 6.72 SDs out but a shift of 12% of the level (0.48 of the combined bar).
- ×2 and ÷3 are caught where they were before (RB 5 of 6 each, WR and TE 6 of 6; the misses below are the same columns as the review's).

**SF2. A column stuck at one value, or half gone null.** Two tests added to `column_guard`, and the export's per-column profile gains two fields (`sd_within`, the mean of the weekly within-week SDs, and `null`, the mean weekly null share; `train_blend.COLUMN_FIELDS`):
- *Spread:* trips when the live within-week SD is under 1/3 of the profile's or over 4 times it. The high side is 4 rather than 3: RB `o_qbr_s` (opponent QBR, about 16 games a week) reached 2.77 times in 2023 W3 on clean data. The high side catches nothing in the grid that the scale test misses.
- *Near-constant columns:* a column whose within-week SD is under 5% of its mean |x| gets no spread test. Two columns qualify, RB `om_qvol` (3.0%; its live SD was 0.00001 in 2023 W3 because it is legitimately constant early in a season) and WR `p_ybc_per_car_l1_shr` (1.2%, a shrunk league average). The next smallest is RB `t_rb1_share_hc` at 9.7%. A stuck value can't move these two much, since every value already sits within a few per cent of the level.
- *Null share:* an influential column's null share up by more than `COL_NULL_JUMP` = 0.3 trips (the all-column input guard's bar stays 0.6). This test runs before the "under 20 values, skipped" rule, so a column gone wholly null trips too.
- *Rank columns:* their null share is read only on the rows with a usable scrape (`ecr_wk_na` set), in the profile and live alike. A row without a scrape takes the rank-free recipe by design. With RB's 3-day rule and the build moved to 1–5 Dec, RB has no ranks at all: both rank columns are skipped and nothing trips. TE is ranked on 104 of 104 rows. Ranks missing where the row has a scrape do trip.
- *History (222 position-weeks), no trip.* The worst week on each test, as a share of its bar:

  | Test | Worst history week | Share of the bar |
  |---|---|---|
  | inside the range | RB `t_rb1_share_hc` 2026 W3 (0.898) | 0.41 |
  | mean (both bars) | RB `a_room_best_act_sh` 2024 W18 | 0.62 |
  | scale | RB `om_b_snap_jump` 2026 W3 (×1.73) | 0.50 |
  | spread | RB `o_qbr_s` 2026 W10 (low side, ÷2.32) | 0.77 |
  | null-share rise | RB `a_depth_ord` 2022 W11 (+0.136) | 0.45 |

- Live 2026 Week 13 (saved state, ranks added): no trip. Worst share of a bar: spread 0.62 (RB `o_qbr_s`), mean 0.48 (TE `a_room_best_act_sh`), null 0.29 (RB `a_depth_ord`), inside 0.20, scale 0.15.
- *Corruption grid* (saved Week 13 rows, ranks added, the top 6 this-week columns per position, one at a time; caught by the column guard or the input guard; the blend move is with own_model held, mean and largest single row):

  | Pos | ÷100 | ×10 | ×2 | ÷3 | sign flip | the week's median | one value (the mode) | +2 SD | half null |
  |---|---|---|---|---|---|---|---|---|---|
  | RB | 6/6 | 6/6 | 5/6 (`om_rb_esh` 0.17, 0.63) | 5/6 (`a_room_act_sh` 0.19, 0.56) | 6/6 | 6/6 | 6/6 | 5/6 (`a_room_act_sh` 0.25, 0.50) | 6/6 |
  | WR | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 5/6 (`a_room_n` 0.10, 0.31) | 6/6 |
  | TE | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |

  The largest move among the misses is 0.25 points on average (RB `a_room_act_sh` +2 SD) and 0.63 on one row (RB `om_rb_esh` ×2). The review's uncaught 0.94 (constant) and 0.27 (half null) are now caught.

**SF3.** `_refresh_fast` returns `(models, why)` before the rebuild when no export loads, so a fast build after a full build that refused every export shows only the fallback lines. Tested.

**N-d. Missing columns are checked per position.** `_full` compared every position's export with the first switched-on position's rows, and skipped the check for all of them when that position had no rows. `_refresh_fast` used the last position's rows for all. Each position's export is now compared with its own rows (a position with no rows is left to the coverage rule). Tested on both paths.

**N-b. Next week's rows are checked too** (full builds; a fast build keeps the full build's next-week members). They are checked against the same this-week profile. The like-for-like history exists: `.cache/champcheck/later/next_*` holds next-week rows built point-in-time at every build week 2021–26 (`live_replay.build_later`, `fs_live.next_week_rows`).
- Scan: 2022–26, build weeks 3–16, against the profile of the 8 weeks before the build week, 210 position-builds.
- The only trips are the null shares of the three status columns (`a_room_act_sh`, `a_room_best_act_sh`, `a_room_n`). They are wholly None on next week's rows by design, because those rows carry no statuses. So the null share is not read for the store's status-dependent columns (`status_dependent_cols`, from the registry; if the registry can't be read, no null share is read on next week's rows).
- With that: no trip. Worst share of a bar: spread 0.82, null 0.54, mean 0.50, inside 0.44, scale 0.39.
- Caveat: those history rows' legacy columns are week w + 1's from the full cache, one game fresher than live. The range and scale tests barely notice that.
- A trip sends the whole position to own_model with the same line, as the output guard does for next week.
- *Neutral rows are not checked.* They are this week's rows with the game columns set to a neutral game (`fs_live.neutral`), so their store inputs are the ones the this-week check has just read. Their champion comes from the rows' legacy columns, the same fault the review's N-a notes for own_model's own neutral number.

**Guards rewritten:** `train_blend.py guards 2026 13 --root .cache/blend/mat`. Two runs are byte-identical; only `export.json` changes (about +0.3 KB a position), and the member files are unchanged.

**Tests.**
- `tests.test_blend_live`: 83 (was 71). SF1: 1. SF2: 6, plus the committed-export check updated to 7 fields. SF3: 1. N-d: 2. N-b: 2.
- `tests.test_blend_model`: 62 (was 61); the profile's spread and null share (rank columns on rows with a scrape): 1.
- Mutations, each in a scratch copy; every one fails tests:

  | Mutation | Tests that fail |
  |---|---|
  | relative floor removed | 1 |
  | spread test removed / low side / high side | 3 / 2 / 1 |
  | near-constant exemption removed | 1 |
  | null test removed | 2 |
  | rank null share read on every row | 1 |
  | SF3 early return removed | 1 |
  | full: columns from the first position | 1 |
  | fast: columns from the last position | 1 |
  | profile: rank null share on every row / SD with ddof 1 | 1 / 1 |
  | next-week check not called | 2 |
  | next week: status columns' null share read / registry gone and null read | 2 / 1 |
  | `no_null` ignored | 2 |

**Live check** (switch on in process, 2026 Week 13, Sunday; network open). A full build (`blend_check.py --switch on`) and then a fast build (`--fast`) both run with **no warning and no fallback**, 100% valued: this week RB 105, WR 182, TE 104; next week 111, 198, 112; no bad row or value.
- Column guard, this week: RB checked 23 columns, WR 15, TE 16; none tripped.
- Column guard, next week: RB 18, WR 12, TE 13; none tripped. Skipped as wholly None: the status columns (by design, as in history) and the rank columns (next week has none).
- The fast build rebuilt its rows (`fast_rows: true`). The blend step took 87.1 s at a 4.45 GB peak on the full build, and 11.8 s at 2.54 GB on the fast build.

**Suites:** venv `tests.test_blend_live tests.test_blend_model`: 145 OK. `scripts/dev/gate.py --no-numpy`: 77 modules, 2,282 tests OK (48 skipped). An earlier run while the reviewer's `board.yml` edit was in progress failed one `tests.test_train_workflow` test; it passes on the committed tree.

### For job 3
1. **CI lists:** add `tests.test_blend_live` and `tests.test_blend_model` to `OFFLINE_TESTS` in `.github/workflows/board.yml`. Both run with numpy hidden and no network.
2. **Board build:**
   - Only a full build with a switch on loads the facts. It calls `fs_build.load([season], fetch=True)`.
   - **Hard-failure risk: the cold-cache facts download on a fresh Actions runner has never been timed.** The Actions `.cache` must hold the facts' sources: play-by-play history 2019 on, depth charts, rosters, injuries, schedules, PFR from 2018, participation and play callers. On a cold cache the first full build downloads them inside the build; time it once on a fresh runner (and the job's timeout) before the switch goes on. A failure there falls back softly, but a timeout kills the job.
   - `.cache` entries that must persist (`actions/cache` already covers `.cache`): `blend_live_<season>_<week>.json` and `blend_facts_<season>_<week>.pkl` (311 MB; only the current week's is kept) between full and fast builds; `next_values_*` as before; the facts' source files above. The cache's 10 GB limit holds them.
   - Peak memory with the blend: full 4.44 GB, fast 2.54 GB.
3. **Weekly training workflow** (Tuesday, after the week is graded; numpy, scipy, scikit-learn, LightGBM, single thread):
   1. Refresh the nflverse caches.
   2. Set `calibrate.LAST_WEEK` to the last played week. It is a hand-edited constant today; the workflow should set it.
   3. `features_store.py build <season>`, plus `build 2020-<season-1> --groups legacy` whenever the legacy hash moved.
   4. `fs_facts.write_labels([season])`.
   5. `data.build(pos, out=".cache/blend/mat")` for RB, WR and TE.
   6. `train_blend.py extend POS S W --root .cache/blend/mat` for each position.
   7. `train_blend.py current S W+1 --root .cache/blend/mat`.
   8. Commit `data/models/`.

   `fit` and `current` now also write the drift guards, the per-column scan included (about 20 s for TE, 75 s for RB and WR); `guards S W --root .cache/blend/mat` adds them to existing exports without a refit, and refuses a matrix without last week's graded rows (always pass `--root`).

   It needs, carried between runs: `.cache/fstore`, `.cache/blend/wf/*.json.gz` (the keyed walk-forward file, now through 2026 W12; it must never be lost), `.cache/bakeoff/champ.json.gz`, and the tuning units for a new season.
   - Wall time here: store about 3 min, matrices about 3 min, extend about 2 min, current about 2 min. Peak about 2 GB.
4. **Turning the switch on** is the owner's call (`data/blend_switch.json`). Ledger grading of the blend starts the first week it publishes.

### Open
- **Registry-hash churn**, above: decide whether a moved hash should warn on the page. (The drift guards now cover what the hash could not.)
- **Exports a fit or two behind** serve with a page line; a third missed fit refuses (falls back).
- **The saved fast-build state is a pickle** of our own cache file. It is only ever read from `.cache`, written by the same code; a changed facts loader refuses it.
