# Fable re-check, batch A (2 Jan 2027)

Re-runs of steps first run on Opus (and one on Fable), research only: nothing live changes, no switch moves.
Pre-registered in `reports/registry/fable_recheck_a_20270102.jsonl` (commit 239b0dce): idea `fable_recheck_a`,
primary `reproduce_all`. Deterministic re-runs, no refits: **seed count 0**, as the originals.

**Owner decisions.** The brief quotes the owner, 29 Dec 2026, "For the work completed on opus, if a fable check can
ensure accuracy on what opus did, I want it to run when the limit resets", and 1 Jan, "Leave all work where fable is
needed for tomorrow". Neither is a line in `reports/owner_decisions.jsonl` (worktree and origin/main copies, 101 lines
each); nothing was appended. From the file: 2026-12-26 "Carry on on Opus (Recommended)" (why these steps ran on Opus);
2026-12-27 "Harness: Build both (Recommended)" (pr_ready, three seeds for retrained arms; none here).

Verdict words: CONFIRMED / CORRECTED / CAN'T CHECK; a live setting is OVERTURNED only if the re-run no longer adopts
under `protocol.verdict` + `protocol.season_check`.

## Item 1: waivers.NEIGHBOURS 12 vs 36 bid replay (derive-small-bars, job 8)

**Verdict: CONFIRMED.** The committed result reproduces byte for byte from the inputs as they stood at the original
run. **The live NEIGHBOURS 36 stands** (adopt, 2-SE path, on the original inputs and on today's).

One thing for the chief of staff to read first: a plain re-run today does **not** print the committed figures,
because the shared cache has gained 5 won claims of 2026 (Weeks 16-17, dated 30 Dec and 1 Jan, after the original run
of 29 Dec 16:21 UTC = 18:21 SAST). With those 5 claims cut, the result equals the registry's line exactly (every
field). Both columns are below. The league's transaction files are read from the shared cache and are **not in
`inputs_manifest.json`**, so the manifest check passes while this input has moved.

### What was re-run (no `--record` anywhere)

```
python3 scripts/dev/smallbars/inputs.py check /tmp/claude-0/s/411218860976/scratchpad/smallbars     # check: PASS (73 files)
# a second pad with the same inputs linked and its own out/, so the original out/ is not overwritten
python3 scripts/dev/smallbars/stakes_claims.py claims /tmp/claude-0/s/411218860976/scratchpad/recheckA/pad
# scratch (recheckA/cut.py): the same claims() with claim_rows cut at the original run time, and claims won /
# FAAB spent per arm from the same loop
python3 /tmp/claude-0/s/411218860976/scratchpad/recheckA/cut.py cut  /tmp/claude-0/s/411218860976/scratchpad/recheckA/pad_cut
python3 /tmp/claude-0/s/411218860976/scratchpad/recheckA/cut.py full /tmp/claude-0/s/411218860976/scratchpad/recheckA/pad_cut
python3 -m unittest tests.test_derived_bars            # with numpy and with PYTHONPATH=.../scratchpad/nonp
```

Pad: the manifest's sha256 check passes for all 73 files (matchup files by parsed JSON, the rest by bytes; the spikes
row pack is `.cache/research/keyrole/a_spike_rows.json.gz`, sha 9723a125...). No rebuild was needed.

### Old vs new: 36 against 12 comparables, won claims 2023-26

Lead measure: points a team-season (seat value less the bid, x 0.39); bid miss size (MAE of the likely bid, dollars)
beside it. Pick-right does not apply: the arm changes a bid's size, not which of two candidates ranks first.

| Figure | Committed | Re-run, original inputs (5 later claims cut) | Re-run, today's data |
|---|---|---|---|
| Team-seasons | 48 | 48 | 48 |
| Won claims scored | 1,048 | 1,048 of 1,054 | 1,053 of 1,059 |
| By season 2023 / 24 / 25 / 26 | not printed | 220 / 264 / 273 / 291 | 220 / 264 / 273 / 296 |
| Control (12) | exactly 0 | exactly 0 | exactly 0 |
| **Pooled gain, points a team-season** | **+2.31 +/- 0.47, z 4.91** | **+2.3075 +/- 0.4697, z 4.91** | **+2.2994 +/- 0.4708, z 4.88** |
| 2023 | +0.23, z 0.48 | +0.2275, z 0.48 | +0.2275, z 0.48 |
| 2024 | +6.18, z 5.51 | +6.1750, z 5.51 | +6.1750, z 5.51 |
| 2025 | +2.34, z 2.20 | +2.3400, z 2.20 | +2.3400, z 2.20 |
| 2026 | +0.49, z 0.51 | +0.4875, z 0.51 | +0.4550, z 0.47 |
| Targeted (claims where the two bid differently) | 316 claims, z 4.05 | 316, +2.3566, z 4.05 | 317, +2.3483, z 4.03 |
| Bid miss size (MAE, dollars) 12 -> 36 | $8.50 -> $8.33 | 8.504 -> 8.327 | 8.525 -> 8.347 |
| Bid MAE gain per team-season | not in the summary (registry 3.87, z 2.63) | 3.87032, z 2.63 | 3.8835, z 2.64 |
| Nested picks 2023 / 24 / 25 / 26 | 36 (2026's pick; registry 36 / 50 / 75 / 36) | 36 / 50 / 75 / 36 | 36 / 50 / 75 / 36 |
| Nested walk-forward gain | registry +2.15312, z 3.50 | +2.15312, z 3.50 | +2.1450, z 3.48 |
| Pooled optimum | all | all | all |
| Bootstrap 95% | 36 to all | 36 to all | 36 to all |
| Plateau centre | all | all | all |
| `protocol.verdict` | adopt, 2-SE, no guard | adopt, 2-SE, season_guard none, season_block [] | adopt, 2-SE, season_guard none, season_block [] |
| Expected realised (0.69 x gain) | 1.59 | 1.59 | 1.59 (1.587) |
| Claims won, arm 12 / arm 36 | registry seats_won 840 / 838 | 840 / 838 | 844 / 842 |
| Overpaid dollars, 12 / 36 | registry 2,795 / 2,481 | 2,795 / 2,481 | 2,798 / 2,485 |
| FAAB spent at the replayed bids, 12 / 36 | new, no old figure | $3,034 / $2,674 | $3,038 / $2,679 |
| FAAB spent by season, arm 12 | new, no old figure | 560 / 924 / 814 / 736 | 560 / 924 / 814 / 740 |
| FAAB spent by season, arm 36 | new, no old figure | 538 / 705 / 722 / 709 | 538 / 705 / 722 / 714 |
| Claims won by season, arm 12 | new, no old figure | 190 / 216 / 215 / 219 | 190 / 216 / 215 / 223 |
| Claims won by season, arm 36 | new, no old figure | 189 / 216 / 213 / 220 | 189 / 216 / 213 / 224 |
| Stream chain / contest fallback diagnostic | registry line 23 | identical | identical (every field) |

The cut re-run's `claim_shape.json` equals the registry's result line for `claim_shape / neighbours_nested` in every
field (checked as sorted JSON). Seasons: three of four won, 2026 won on both readings (z 0.51 / 0.47); no season
below z -2, so no guard and no block. 2026 is one season among the four.

On today's data the pooled gain is 0.008 points a team-season lower (z 4.91 -> 4.88) and 2026 reads +0.46 (z 0.47);
that is 5 new claims, not an error in the committed figures, and the verdict and path are the same.

### The live setting and its tests

| Check | Expected | Found |
|---|---|---|
| `scripts/derived_bars.py` `DERIVED` | exactly `waivers.NEIGHBOURS`: 36 | `{'waivers.NEIGHBOURS': 36}`, `ON = True` |
| `tests.test_derived_bars`, with numpy | 12 tests pass | **13** tests, OK (the brief's count is one short) |
| `tests.test_derived_bars`, numpy hidden | 12 tests pass | **13** tests, OK |

**Decision-record gap (for the chief of staff; nothing appended).** `scripts/derived_bars.py` cites the owner, 29 Dec
2026, "Switch on (Recommended)" for `ON = True` (commit c52789a4, PR 169). `reports/owner_decisions.jsonl` has five
lines dated 2026-12-29 (build status, PR 164, job 5 returns, "Switch on anyway" for delivery, "Rest-of-season
totals"); none is "Switch on (Recommended)" and none names `derived_bars` or NEIGHBOURS, in the worktree copy or
origin/main's. The switch is not questioned by this re-check; its decision line is missing from the file.

### Part B: the Opus-run scorers of task 2

```
python3 scripts/dev/smallbars/spikes_gates.py
python3 scripts/dev/smallbars/trade_bars.py /tmp/claude-0/s/411218860976/scratchpad/recheckA/pad
python3 scripts/dev/smallbars/sim_budget.py score /tmp/claude-0/s/411218860976/scratchpad/recheckA/pad   # the saved week files only
```

| Figure | Committed | Re-run |
|---|---|---|
| Spikes, snap sign: RB / WR / TE lift z | 8.18 / 4.50 / 1.66 (TE fails) | 8.18 / 4.50 / 1.66 (TE fails) |
| Spikes, usage sign: RB / WR / TE lift z | 7.70 / 8.71 / 3.88 | 7.70 / 8.71 / 3.88 |
| Spikes output file, every field | registry line | identical (27,092 rows, 2021-26) |
| MIN_CAL_TRADES: implied against the default | z -1.37 | gain -0.0147, z -1.37 (29 trades) |
| MIN_CAL_TRADES: nested walk-forward | -0.001, z -0.63 | -0.00099, z -0.63 (picks 20 / 6 / 6 / 20) |
| Trade output file, every field | registry line | identical; control (n = 10) exactly 0 |
| sim_budget `score` on the saved Week 11-13 replays | `sim_budget.json` | identical (every field) |
| sim_budget `run` (the replays themselves) | 3 weeks | **CAN'T CHECK**: one week took 1,030 s in the original log (sim12.log), three are over the 20-minute limit set for this task |

`spikes_gates.py` writes to a hard-coded path in the original pad (`smallbars/out/spikes_gates.json`); the re-run
overwrote that file with identical content (a copy taken beforehand was compared and put back).

Part B verdict: spikes_gates and trade_bars CONFIRMED; sim_budget scoring step CONFIRMED, its replays CAN'T CHECK.

### pr_ready (`python3 scripts/dev/pr_ready.py --only tests.test_protocol tests.test_derived_bars`)

```
gate: PASS | numpy: Ran 74 tests in 1.665s OK | no numpy: Ran 74 tests in 0.134s OK (skipped=4)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## Item 2: delivery settings served switch and its rest-of-season guard (delivery-on r1 + r2, PR 173)

**Verdict: CONFIRMED.** Every compared number equals the committed one; `protocol.verdict` with
`protocol.season_check` returns the same verdict and path (adopt, 2-SE, 6 of 6 seasons). **The live setting stands**
(`derived_later.ON` True, all six delivery values served; nothing switched). Seed count 0, as the original.

Plainly: **the weekly miss is better** (6.0644 -> 6.0002, +1.06%, z 9.21, better in all six seasons), **the
rest-of-season sum is worse** (24.584 -> 24.950, -1.49%, z -2.61; clearly worse in 2023 and 2024), and **pick-right
does not move** (0.000 on the control's close pairs; one pooled factor per horizon never reorders a pair). The
registered rule reads the weekly measure, as the original did: it adopts, so the switch is not overturned. The sum
conflict is the one the owner switched on over (29 Dec 2026, "Switch on anyway"); the guard on it is in place (owner,
29 Dec 2026, "Rest-of-season totals (Recommended)", which supersedes the "2022 season-guard entry" wording). Both lines
are in `reports/owner_decisions.jsonl` (lines 100 and 101).

### What was re-run (no `--record`; committed outputs copied aside first)

```
python3 scripts/research_delivery_on.py score --cache /tmp/claude-0/s/411218860976/scratchpad/job7t1      # 3.6 s
python3 scripts/dev/deliveryguard/backtest.py --cache /tmp/claude-0/s/411218860976/scratchpad/job7t1      # 5.5 s
python3 /tmp/claude-0/s/411218860976/scratchpad/recheckA/t2/leafdiff.py <committed> <re-run>               # both files
python3 /tmp/claude-0/s/411218860976/scratchpad/recheckA/t2/indep.py     # own miss-size code, standard library
python3 /tmp/claude-0/s/411218860976/scratchpad/recheckA/t2/refit.py     # own refit of the pooled table
python3 scripts/season_guard.py show
python3 -m unittest tests.test_derived_later tests.test_delivery tests.test_season_guard_ros tests.test_season_guard_ros_ledger
```

- `reports/delivery_on.json`: **0 differing leaves of 1,004** (the three served blocks rewritten by the re-run).
  `reports/delivery_guard_ros.json`: **0 differing leaves of 1,229**. `git status` clean after both runs.
- `indep.py` imports none of the scorer: it rebuilds each later week's published number from the 47,739 rows, fits
  both pooled tables on the seasons before each scored season and scores today's population. It prints the same
  weekly and sum MAE in every season (columns "own code" below).
- `scripts/dev/season_guard.py` does not exist; the entry loads with `scripts/season_guard.py show`
  ("later_delivery: no season graded yet", no warnings).

### Old vs new

Miss size = MAE of each later week's delivered value against points scored (zeros included), seasons at equal weight;
+ = switched on better. 167,439 later player-weeks, 23,347 rest-of-season sums, 2021-26 (2020 trains only).

| Figure | Committed | Re-run (committed scorer) | Own code |
|---|---|---|---|
| **Weekly MAE, pooled** | 6.0644 -> 6.0002, +1.06%, z 9.21 | 6.0644 -> 6.0002, +1.06%, z 9.21 | 6.0644 -> 6.0002, +1.06% |
| 2021 | +2.01, z 8.23 | +2.008, z 8.23 | 6.2396 -> 6.1143, +2.01 |
| 2022 | +0.82, z 2.71 | +0.820, z 2.71 | 5.9816 -> 5.9325, +0.82 |
| 2023 | +0.77, z 2.54 | +0.774, z 2.54 | 5.9315 -> 5.8856, +0.77 |
| 2024 | +0.38, z 1.38 | +0.381, z 1.38 | 6.1621 -> 6.1387, +0.38 |
| 2025 | +1.48, z 5.41 | +1.483, z 5.41 | 6.0924 -> 6.0020, +1.48 |
| 2026 | +0.85, z 2.96 | +0.854, z 2.96 | 5.9791 -> 5.9281, +0.85 |
| Starters weekly | +0.79, z 3.80 | +0.79, z 3.80 (56,156 weeks) | not computed |
| **Pick-right, control's close pairs** | 0.000 on 2,126,937 | 0.000 on 2,126,937 (54.647% both arms), every season 0.000 | by construction |
| Pick-right, all pairs | 0.000 on 4,557,609 | 0.000 on 4,557,609 (62.383% both) | by construction |
| Control (today against itself) | 0 | 0 in every season: weekly, sum, pick-right | n/a |
| **Rest-of-season sum MAE, pooled** | 24.584 -> 24.950, -1.49%, z -2.61 | 24.584 -> 24.9499, -1.49%, z -2.61 | 24.584 -> 24.950, -1.49% |
| 2021 sum | 26.768 -> 25.955, z +2.61 | 26.768 -> 25.955, z +2.61 | 26.768 -> 25.955 |
| 2022 sum | 25.576 -> 26.257, z -1.53 | 25.5757 -> 26.2568, z -1.53 | 25.576 -> 26.257 |
| 2023 sum | 23.909 -> 25.038, z -3.35 | 23.9091 -> 25.0378, z -3.35 | 23.909 -> 25.038 |
| 2024 sum | 27.256 -> 28.128, z -2.31 | 27.2557 -> 28.1281, z -2.31 | 27.256 -> 28.128 |
| 2025 sum | 25.793 -> 26.055, z -0.79 | 25.7933 -> 26.0545, z -0.79 | 25.793 -> 26.055 |
| 2026 sum | 18.202 -> 18.267, z -0.30 | 18.202 -> 18.267, z -0.30 | 18.202 -> 18.267 |
| Verdict (`protocol.verdict`, weekly) | adopt, 2-SE, 6 of 6, expected realised +0.73% | adopt, 2-SE, 6 of 6 (4 needed), no season block, expected realised 0.00731 | n/a |
| `season_check` on the sum | 2023 z -3.35, 2024 z -2.31 | 2023 z -3.3475, 2024 z -2.3057; no other season | n/a |
| Guard `ros_sum_monitor_N6` | fires 2023 Week 8 (z -2.76), 2024 Week 15 (z -2.04), no other | 2023 Week 8 z -2.7618; 2024 Week 15 z -2.0390; 2021, 2022 (lowest -1.92), 2025, 2026 none | n/a |
| `data/season_guard.json` later_delivery (read only) | measure ros_sum; remembers 2023 -3.35 / 2024 -2.31; min_weeks 6 | the same; rule kind monitor, z `protocol.SEASON_BLOCK_Z` | n/a |
| `delivery.TABLE` pooled, 15 horizons | 0.940 0.910 0.883 0.856 0.848 0.829 0.822 0.803 0.801 0.791 0.790 0.790 0.778 0.766 0.715 | scorer's own check passes | own refit: 0.94022 0.91035 0.88324 0.85579 0.84798 0.82929 0.82177 0.80308 0.80118 0.79137 0.78954 0.78971 0.77820 0.76552 0.71536, 0 of 15 differ at 3 dp |
| Tests (4 modules) | pass | 62 OK with numpy; 62 OK (1 skipped) without | n/a |

Nothing corrected. One path in the brief does not exist (`scripts/dev/season_guard.py`); the live module's `show`
was used.
