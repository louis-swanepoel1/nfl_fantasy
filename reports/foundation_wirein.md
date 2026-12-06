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

### What was built
| File | Runs on | What it does |
|---|---|---|
| `scripts/train_blend.py` | offline (numpy, scipy, sklearn, LightGBM) | The weekly training job. It refits every member on graded rows before (season, week), with each member's registered refit and its hyperparameters chosen on seasons Y−2 and Y−1. It writes one deterministic export per position: sorted-key JSON, gzip with mtime 0, single-threaded, fixed seeds. |
| `scripts/blend_model.py` | standard library | The scorer: `load`, `Blend.score`, `add_ranks`. It refuses an export whose format, position, columns or versions don't match. |
| `data/models/blend_{RB,WR,TE}.json.gz` | | The current exports, fitted on graded rows before 2026 Week 12. |
| `tests/test_blend_model.py` | | 29 synthetic tests, standard library. The training-job tests skip without numpy or scipy. |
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
- **Thursday at RB is a warning.** The ranked recipe loses to E3+s on Thursday rows (544 rows; 5 of 6 seasons won or tied, but 2021, 2023 and 2026 all negative). This is the same effect as the midweek replay below: a Thursday game reads a scrape from earlier in the week.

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
  1. **Phase 4's bug, not this package's.** In TE Weeks 6–8 and WR Week 4, Phase 4's `review.later_export` stored the shift as `const[k][0]`, the shift of the week's first row. When that row has no candidate number, the stored shift is 0 instead of the week's real −0.09 (TE) or −0.14 (WR). The export uses the real constant, which is the shift `champcheck.shift` applies to every other row. Phase 4's later-weeks table is therefore off by up to 0.14 points on those weeks. It is not re-run here.
  2. One row in each of three weeks (WR W5, RB W3 and W8) moves by 0.02–0.14. This is consistent with a tree split at a threshold: this scorer rounds store columns to float32, as the training matrix does, and Phase 4's live scorer did not. Parity against the stored numbers is exact.

### Sizes, timings, memory
| | Export | Fit (current, as of W12) | Fit range across parity weeks | Score this week + later, no numpy |
|---|---|---|---|---|
| RB | 346 KB | 47.5 s (M1 17.5, recipes/stack 10.0, H5 9.8, L2 6.2) | 14–49 s | load 0.06 s, ranks 0.13 s, score 0.35 s (96 rows) |
| WR | 213 KB | 38.3 s (M1 23.7, L2 12.4) | 8–36 s | load 0.02 s, score 0.41 s (170 rows) |
| TE | 106 KB | 14.3 s (M1 6.9, L2 6.4) | 4–23 s | load 0.01 s, ranks 0.12 s, score 0.19 s (98 rows) |

- Weekly job, all three positions: about 100 s, peak 1.97 GB.
- On non-block weeks M1 and H-type members are reused, so a week takes 4–29 s.
- Scorer peak: 72 MB, most of it the 67 MB replay rows file it read.
- Exports with H1 (2025) are about 250 KB at RB.

### For job 2: the API
```python
import blend_model as BM
model = BM.load(BM.model_path("RB"), expect={"pos": "RB", "registry_hash": ..., "store_manifest": ...,
                                              "champion_version": "current", "columns": available_names})
rk = BM.add_ranks(rows, ecr_hist.provider(), "RB", now=build_utc,             # RB/TE only; never stored or shown
                  key=lambda r: r["sleeper_id"], warnings=inp.warnings)      # provider() is keyed by Sleeper id
out = model.score(rows, recipe="this_week", champ={pid: (median, mean)})    # or recipe="later"
out[pid]["median"], out[pid]["mean"], out[pid]["recipe"]        # "ranked" / "unranked" / "plain"
out[pid]["this_week"], out[pid]["later"], out[pid]["series"]    # every recipe and series, e.g. series["E3+s"]
```

- **Rows** are dicts with `pid`, `season`, `week`, `team`, `gameday` or `kickoff_utc`, the store columns and the legacy columns (`own_model` FIELDS).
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

### Open risks
- **RB rank staleness** (the replay above, plus the Thursday rows). This is the main open decision.
- **Dependence on the bake-off code.** The weekly job imports the dev bake-off modules (`scripts/dev/bakeoff/`) and the stored walk-forward units in `.cache/bakeoff` and `.cache/bakeoff_ranks`, which feed the shifts and stack weights.
  - A fresh CI runner has neither. Either the job runs where the caches live, or the caches are carried (or rebuilt by `train_blend` extending the series week by week).
  - The overlay reader for `.cache/blend/wf/` exists. The `extend` step that appends each new week's walk-forward numbers is designed but **not implemented**.
- **2027 needs new tuning units** (seasons 2025 and 2026) and new RB family picks. Until they exist, `picks` raises for 2027 rather than guessing.
- **Data range.** The matrices and legacy rows stop at 2026 Week 11 (`LAST_WEEK`). The current exports are fitted on graded rows through Week 11. Each new week needs the store rows and the champion's legacy rows rebuilt first.
- **H5 is pooled across RB, WR and TE.** An RB fit loads all three matrices; this sets the 1.97 GB peak.
- **ECR keys.** Rows carry `pid` = the store's gsis id (the per-player state needs it). `ecr_hist.provider()` (the live build's ranks) is keyed by Sleeper id, so job 2 passes `key=` returning the row's Sleeper id; only the research source `feats.source()` keys by gsis. A key in the wrong space would make every row "not on the page" (the ranked recipe with the rank member at its floor), so `add_ranks` has a coverage guard: under 30% of keyed rows on the page (from 8 rows; or none from 3), ranks are switched off for the call and a warning is returned, which the build must show.
- **Phase 4's later-weeks table** carries the first-row shift bug above. Its conclusions stand (the shift is about −0.1), but its numbers are slightly off on four weeks.
