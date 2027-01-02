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

## Summary (all five items)

| Item | What | Verdict | Live setting | Corrected numbers | Can't check |
|---|---|---|---|---|---|
| 1 | `waivers.NEIGHBOURS` 12 vs 36 (derive-small-bars) | CONFIRMED | stands (36, ON) | 0 | 1 (sim_budget replays, part B) |
| 2 | Delivery served switch and rest-of-season guard (PR 173) | CONFIRMED | stands (`derived_later` ON) | 0 | 0 |
| 3 | Shared pick-right re-score (PR 171) | CONFIRMED | stands (no verdict flips) | 0 | 5 (skipped entries, inputs missing) |
| 4 | Waiver reasons r1 (PR 180, merged 2 Jan 13:41 SAST) | CORRECTED | stands (no accuracy claim; not OVERTURNED) | 1 | 0 |
| 5 | Keeper experts' price r2 (PR 181, open) | CONFIRMED | nothing live (display only, not merged) | 0 | 0 |

Registered primary `reproduce_all` expected all five confirmed: **4 CONFIRMED, 1 CORRECTED, 0 OVERTURNED, 0 owner
cards.** The one correction is a wording defect, not a number in the model: in the final week 4 of 22 K/DEF texts
print the rest-of-season mean as "this week" (`scripts/waivers.py:2337`), on main since PR 180 merged.
origin/main's `reports/owner_decisions.jsonl` gained a line while this task ran (102 lines: the owner's 1 Jan 2027
waiver answer, merged with PR 180); the worktree's copy has 101.

```json
{
 "items": [
  {
   "item": 1,
   "key": "neighbours_12_vs_36",
   "verdict": "CONFIRMED",
   "corrected": [],
   "cant_check": [
    "sim_budget replays (part B, task 2 of derive-small-bars): about 17 minutes a week, three weeks; its score step on the saved Week 11-13 files is identical"
   ],
   "live_overturned": false
  },
  {
   "item": 2,
   "key": "delivery_served_switch",
   "verdict": "CONFIRMED",
   "corrected": [],
   "cant_check": [],
   "live_overturned": false
  },
  {
   "item": 3,
   "key": "pick_right_rescore",
   "verdict": "CONFIRMED",
   "corrected": [],
   "cant_check": [
    "wr_carry_over: blend off/on directories per seed not located",
    "rb_split: the same",
    "share_split_wr_te: one arm only",
    "derived_r4_base: /tmp/r4/s11 missing",
    "qb_context_rating: /tmp/qbpriors missing"
   ],
   "live_overturned": false
  },
  {
   "item": 4,
   "key": "waiver_reason_gate",
   "verdict": "CORRECTED",
   "corrected": [
    {
     "what": "B2: final-week K/DEF texts whose 'this week' number equals the row's This week number, 12 rebuilt boards",
     "old": "fixed by PM commit 049f0548 (source test only, no rebuild)",
     "new": "18 of 22; the 4 fallback 'Second choice' step lines (scripts/waivers.py:2337; boards 3, 4, 5, 12) print the rest-of-season mean as this week (board 4: 10.0 vs 8.2 where the rows read 8.9 and 7.5)"
    }
   ],
   "cant_check": [],
   "live_overturned": false
  },
  {
   "item": 5,
   "key": "keeper_adp_r2",
   "verdict": "CONFIRMED",
   "corrected": [],
   "cant_check": [],
   "live_overturned": false
  }
 ],
 "owner_cards": [],
 "decisions_not_in_file": [
  "owner, 29 Dec 2026: \"For the work completed on opus, if a fable check can ensure accuracy on what opus did, I want it to run when the limit resets\" (brief only)",
  "owner, 1 Jan 2027: \"Leave all work where fable is needed for tomorrow\" (brief only)",
  "owner, 29 Dec 2026: \"Switch on (Recommended)\" for waivers.NEIGHBOURS 36, cited by scripts/derived_bars.py; no 29 Dec line for derived_bars in the file",
  "owner, 29 Dec 2026, keeper experts' price: \"For our keepers, I want them compared to the pro's adp projection. I.e. bryant adp according to experts is 56 so keeping him for a 7th could be worth it as an example\" and the option cards \"Show it, and test it (Recommended)\", \"Redraft PPR ADP (Recommended)\", \"Experts' rank as a round, judge on 2027 (Recommended)\": in the keeper-adp briefs only, on no copy of the file (worktree, origin/main, keeper-adp branch)"
 ],
 "for_chief_of_staff": [
  "PR 180 is on main since 2 Jan 13:41 SAST: fix scripts/waivers.py:2337 (final-week fallback line reads this week's two numbers) and add a test on the built step's text; the source-scan test cannot see that line",
  "page mutant N3d' (Best adds' own gamble filter on targets) still fails no test",
  "item 1: league transaction files are not in inputs_manifest.json",
  "item 3: four re-scored entries read a research cache that is not frozen in the repo"
 ]
}
```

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

## Item 3: shared pick-right re-score (shared-pick-right, PR 171)

**Verdict: CONFIRMED.** All six committed result files reproduce with 0 differing leaves, the frozen-rows check
passes, and every headline figure equals the committed one. **No verdict flips; no live setting is overturned, every
live setting stands.** Seed count 0 (ridge walks and a fitted table, no tree or boosted refit; the bootstrap is the
scorer's fixed seed 20261229, 200 draws), as the original.

Plainly: on the control's close pairs no re-scored change picks the better player more or less often beyond noise
(every pooled |z| under 1.1); each stands on miss size. WR shrinkage (`own_model.RIDGE` WR 3) keeps no pick-right
support (+0.02 points, z +0.37 against the per-arm z +2.56) and stays on the sound path on miss size (z +0.22).
The two kicker values held off on per-arm pick-right (`K_SEASONS`, `K_LONG_PRIOR`) are not clearly worse on identical
pairs (z -0.59, -0.74; bar -1); they are not live, and the report's owner card for them is unchanged by this re-run.

### What was re-run (never `record`; committed `results/` copied aside, `git status` clean after)

```
export OPENBLAS_NUM_THREADS=1 DERIVED_LATER_CACHE=/tmp/claude-0/s/411218860976/scratchpad/job7chk
for n in job7_frozen delivery_table_job7 derived_calib_ridge kdef_priors_job3 qb_statline_job4 \
         longer_history_window kdef_held_off; do python3 scripts/dev/pickright/rescore.py $n; done      # 1 min 42 s
python3 /tmp/claude-0/s/411218860976/scratchpad/recheckA/t2/leafdiff.py <committed results/X.json> <re-run>
python3 /tmp/claude-0/s/411218860976/scratchpad/recheckA/t2/indep_pr.py    # own pick-right on the frozen job 7 rows
python3 -m unittest tests.test_pick_right_shared      # with numpy and with PYTHONPATH=.../scratchpad/nonp
# mutation on a scratch copy (recheckA/t2/mut/scripts/protocol.py, line 809: _pairs(rs, "a0", close)); worktree untouched
```

`indep_pr.py` uses none of `protocol.py`: pairs from the control within 3.0 per (season, origin week, position,
target week), numpy. It finds the same 2,124,639 close and 4,557,609 total pairs and the same hit rates.

### Old vs new, identical pairs (close pairs from the control, 2021-26, seasons equal)

Gain in points of pick-right (arm hit % minus control hit %); season z in order 2021 / 22 / 23 / 24 / 25 / 26.

| Comparison | Committed | Re-run | Season z (re-run = committed) | File leaves differing |
|---|---|---|---|---|
| Inventory | 23 changes; class A 10, C 9, D 4; 5 re-scored (9 comparisons), 5 skipped | 23; A 10, B 0, C 9, D 4; 5 + 5 of the 10 class A | n/a | n/a |
| Job 7 delivery table (cell arm) | per-arm +0.25 z 7.39 -> -0.02, z -0.72 | per-arm +0.25 z 7.39 (2,124,639 vs 2,234,670); identical -0.02, z -0.72 on 2,124,639; all pairs -0.03, z -1.49 | 0.00 / -1.50 / -0.75 / -0.08 / -0.59 / +1.42 | 0 of 161 |
| Job 7, own code | n/a | 54.62% -> 54.58%, -0.025 on 2,124,639; all pairs 62.38% -> 62.35% on 4,557,609 | gains 0.00 / -0.19 / -0.05 / -0.01 / -0.05 / +0.14 | n/a |
| Job 7 from committed frozen rows | identical to results file | "identical to committed" (167,439 rows, exit 0) | n/a | n/a |
| Job 7 weekly miss size (cell arm) | +0.63%, z 5.97, 2022 z -2.24 | 6.068 -> 6.0297, +0.63%, z 5.97; `season_check`: 2022 z -2.24 | n/a | same file |
| `own_model.RIDGE` WR 3 | per-arm z +2.56 -> +0.02, z +0.37; miss size z +0.22 | per-arm +0.09, z +2.56; identical +0.02, z +0.37 on 243,558; miss size z +0.22 | -0.29 / -0.40 / +0.66 / +1.46 / +0.18 / -0.19 | 0 of 978 |
| `own_model.RIDGE` QB 1000 | +0.30, z 0.61 | +0.30, z +0.61 on 13,901; miss size z +1.58 (2013-26) | +1.25 / +0.07 / -0.57 / -0.17 / +0.94 / -0.10 | same file |
| `own_model.RIDGE` DEF 100 | -0.08, z -0.67 | -0.08, z -0.67 on 27,596; miss size z +1.46 | -0.34 / -0.10 / +0.57 / -0.18 / -0.41 / -1.28 | same file |
| K/DEF priors, K | +0.06, z 0.23 | +0.06, z +0.23 on 35,284 | +0.57 / 0.00 / -0.67 / +1.19 / +0.56 / -0.62 | 0 of 416 |
| K/DEF priors, DEF | +0.06, z 0.45 | +0.06, z +0.45 on 27,596 | -0.34 / +0.09 / +0.87 / -0.25 / +0.88 / -0.37 | same file |
| QB stat line (joint) | -0.14, z -0.57 | -0.14, z -0.57 on 13,297 | +0.23 / -0.99 / -0.93 / -0.78 / +0.06 / +0.91 | 0 of 274 |
| Longer history, QB | +0.25, z 1.07 | +0.25, z +1.07 on 10,792 | +1.86 / +0.06 / +0.15 / -0.73 / 0.00 / -0.78 | 0 of 326 |
| Longer history, RB | +0.06, z 0.29 | +0.06, z +0.29 on 13,060 | -0.39 / +0.48 / +0.43 / +0.21 / 0.00 / +0.13 | same file |
| Held off: `K_SEASONS` | z -0.59 (2013-26 frame, bar -1) | -0.04, z -0.59 on 81,131; 2021-26: -0.04, z -0.28 on 35,284; miss size z -0.32, sound path | in the file, identical | 0 of 1,152 |
| Held off: `K_LONG_PRIOR` | z -0.74 | -0.02, z -0.74 on 81,131; 2021-26: -0.04, z -0.70; miss size z -0.93, sound path | identical | same file |
| Held off: `K_BUCKET_D` | stands on miss size | identical pairs z -1.05 (2013-26), -0.45 (2021-26); miss size z -1.02, targeted z -1.04, not adopted | identical | same file |
| Test (a), shared set | 8,941 pairs, gain -0.0024, z -0.45 | 8,941 pairs, -0.0024, z -0.45 (own-set 57.35% on 8,941 vs 63.08% on 16,469) | n/a | n/a |
| `tests.test_pick_right_shared` | 11 tests, both modes | 11 OK with numpy, 11 OK without | n/a | n/a |
| Mutation: `_pairs` from the arm | 1 failure (`test_e_hand_case`) + 8 errors | 1 failure (`test_e_hand_case`) + 8 errors, `test_b_pair_count_identical_and_from_control` among them | n/a | n/a |
| Verdict flips | none | none: each re-scored change's miss-size verdict is unchanged | n/a | n/a |

**CAN'T CHECK (the 5 skipped class A entries; inputs still not on disk, as the inventory says):**
`wr_carry_over`, `rb_split` (paired off/on blend matrix and walk-forward directories per seed, not located);
`share_split_wr_te` (one arm only, under `/home/user/nfl_fantasy/.claude/worktrees/splitrebuild/.cache/blend/`);
`derived_r4_base` (`/tmp/r4/s11`, missing); `qb_context_rating` (`/tmp/qbpriors`, missing). Each needs a model or
blend refit, which this re-check does not do.

Two notes, neither a correction. Job 7's control here (2,124,639 close pairs) is the cell arm's control, item 2's
(2,126,937) today's served numbers: two pair sets from two controls, both right. The other four entries read the
shared research cache (`.cache/calib_season`, `kdefpriors`, `qbstat`, `longhist`), which is not frozen in the repo;
it has not moved since the original run (0 differing leaves).

### pr_ready after items 2 and 3

`python3 scripts/dev/pr_ready.py --only tests.test_derived_later tests.test_delivery tests.test_season_guard_ros tests.test_season_guard_ros_ledger tests.test_pick_right_shared tests.test_protocol`

```
gate: PASS | numpy: Ran 134 tests in 2.942s OK | no numpy: Ran 134 tests in 2.309s OK (skipped=5)
docs: PASS | missing lines and tokens: 0
merge: PASS | no conflicts with origin/main
```

## Item 4: waiver reasons, round 1 (waiver-reasons r1, PR 180; merged to main during this re-check)

**Verdict: CORRECTED** (1 number). Every gate count, test and mutant reproduces, and all three mutants the Opus check
missed are now caught; but the PM's fix for B2 is incomplete: on the rebuilt boards **4 of 22 final-week K/DEF texts
still print the rest-of-season mean as "this week"** (the fallback step's "Second choice" line, `scripts/waivers.py:2337`,
boards 3, 4, 5 and 12). **The change is now live and stands**: PR 180 was merged to main at 13:41 SAST on 2 Jan (11:41 UTC), while this
re-check ran; main's tree (77d7c8d4) is identical to the head tested here (`git diff 9a21cc79 origin/main` is empty),
so the 4 texts are on main (`scripts/waivers.py:2337`). Not OVERTURNED: the change makes no accuracy claim and no
number moves, so the rule (`protocol.verdict` + `season_check`) has nothing to reverse; no owner card, nothing
switched. It goes to the chief of staff as one wording fix with a test (final week only, 4 of 12 boards). Miss size and pick-right: no numeric leaf moves on
any of the 12 boards, so MAE against actual points and pick-right on the control's close pairs are exactly 0 apart,
pooled and in every season (2026 as one among them); `protocol.verdict` does not apply (no accuracy claim, as the
registered primary `reason_gate` says). Seed count 0.

Owner line in force, on that branch's `reports/owner_decisions.jsonl` and, since the merge, origin/main's (2027-01-01): "How is this a suggested
waiver? This player would not start, would he? If he would, state that as the reason. Every waiver needs a reason. If
no reason, it's a \"gamble\". Also, no more weeks after this one."

### What was re-run (detached checkout of origin/claude/waiver-reasons at 9a21cc79, shared `.cache` linked; branch untouched)

```
git worktree add --detach /tmp/claude-0/s/411218860976/scratchpad/recheckA/wr origin/claude/waiver-reasons
python3 -m unittest tests.test_waiver_rules tests.test_suggestions tests.test_waiver_streams          # and with PYTHONPATH=.../scratchpad/nonp
python3 -m unittest tests.test_page.Page.test_waiver_rows_lead_with_their_reason tests.test_page.Page.test_plan_board   # both modes
timeout 1500 python3 tests/run_smoke.py --set guard  --workers 3 tests.test_page    # the whole module, as CI splits it
timeout 1500 python3 tests/run_smoke.py --set breaks --workers 3 tests.test_page
python3 /tmp/claude-0/s/411218860976/scratchpad/recheckA/t3/mut.py     # the check's ten mutants (its own mut2 table) + 2 on the PM fix; each applied, tests run, git checkout -- <file>
# boards: clean trees by `git archive` of 8299ba61 (before), 9a21cc79 (after) and 49b42b3d (origin/main, merged into the head)
python3 .../wreason/tools/lbuild.py .../recheckA/wr/scripts/dev/boards.py build --tree .../t3/tree_<rev> --cache .../wreason/snap --out .../t3/b_<rev> --teams all --now 2026-12-29T16:00:00Z
NODE_PATH=/opt/node22/lib/node_modules node .../wreason/render.cjs <tree>/index.html <boards> <out.json>   # Waivers view text, 12 boards, before and after
python3 .../t3/score.py 8299ba61 ; python3 .../t3/score.py 49b42b3d ; python3 .../t3/extra.py      # the check's own score.py with the paths changed; extra.py = rendered Gamble rows and B2
```

Three notes on the method. (1) The brief names the snapshot `/tmp/claude-0/s/411218860976/scratchpad/snap`; that one is
a different, older snapshot (its `SNAPSHOT.json` says 2026-12-27T21:30Z). The check's own snapshot is
`.../scratchpad/wreason/snap` (taken 2026-12-29T19:30Z, built at clock 16:00Z), and that is the one used, so the counts
compare like with like. (2) The rebuilt "before" boards are byte-identical to the check's (`md5sum` of all 12). (3) The
three builds took 178 s, 156 s and 143 s; the snapshot was hard-linked, 0 files written in place.

The brief's labels M2, M3, M5, M6 appear only in PR 180's description ("mutation checks M2, M3, M5, M6 and the page
filter all caught"); no record, report or registry line on the branch defines them (the records use N1..N4b). So all ten
N-mutants were run, N2a, N3b and N3d first.

### Tests, old vs new

| What | Old (recorded) | New (this re-run, head 9a21cc79) |
|---|---|---|
| `test_waiver_rules` + `test_suggestions` + `test_waiver_streams` | no old figure for this set (PR: 332 tests on 8 suites) | 210 OK with numpy (skipped 7), 210 OK without (skipped 7) |
| `Page.test_waiver_rows_lead_with_their_reason`, `test_plan_board` | pass | 2 OK with numpy, 2 OK without |
| Full `tests.test_page` | timed out at 1500 s, serial (check's N3) | the whole module, as CI splits it, 3 workers: guard set 111 tests in 838 s OK (skipped 2), breaks set 26 tests in 515 s OK; 137 of 137. The serial run was stopped after 5 tests in 2 minutes (137 tests would pass 1500 s) |

### Mutants, old vs new (Python mutants against the three suites above; page mutants against the two page tests plus the PM's `test_kdef_tables_list_only_reasoned_rows`)

| Mutant | Old (Opus check, 4622dd78) | New (head) | Failing test now |
|---|---|---|---|
| N2a `add_reason` final-week guard dropped | MISSED | **caught** | `test_waiver_rules.AddReason.test_final_week_never_a_later_week` |
| N3b `build_plan` keeps a gamble | MISSED | **caught** | `test_waiver_rules.PlanNeverClaimsAGamble.test_build_plan_drops_gambles_before_choosing` |
| N3d page `isGamble` always false (the page filter) | MISSED | **caught** | `test_page.Page.test_kdef_tables_list_only_reasoned_rows` |
| N1 no reason reads start_now | caught | caught | `AddReason.test_auto_sub_keeper_block_gamble` |
| N2b rest-of-season words in the claim why | caught | caught | `FinalWeekWords.test_claim_and_no_move_words_say_this_week_only` |
| N2c page ignores the final-week flag | caught | caught | `Page.test_waiver_rows_lead_with_their_reason` |
| N3a `on_list` accepts a gamble | caught | caught | `ClaimSuggestionReason.test_gamble_is_never_a_claim` |
| N3c claim suggestion keeps a gamble | caught | caught | `ClaimSuggestionReason.test_gamble_is_never_a_claim` |
| N4 claim without its reason lead | caught | caught | `ClaimSuggestionReason.test_after_kickoff_drops_this_weeks_reason` |
| N4b page row without its reason lead | caught | caught | `Page.test_waiver_rows_lead_with_their_reason` |
| Total | 7 of 10 | **10 of 10** | |
| P1 (new) K/DEF tables list gamble rows again (B1 fix undone) | n/a | caught | `Page.test_kdef_tables_list_only_reasoned_rows` |
| P2 (new) step why prints `ros` again (B2 fix undone at line 2161) | n/a | caught | `FinalWeekNumbersAreThisWeeks.test_no_rest_of_season_figure_under_this_week` |
| N3d' (new, narrower) Best adds' own filter off: `(w.targets).filter(isGamble)` dropped from `gambleIds` | n/a | MISSED (3 page tests pass) | none; the check's non-blocking N2, still open. Python already keeps a gamble off `targets` (N3a caught) |

### reason_gate on 12 rebuilt boards (before 8299ba61, after 9a21cc79), old vs new

| Part | Count | Old | New |
|---|---|---|---|
| 1 | Best adds rows with a non-gamble reason leading a shown line | 13 | 13 |
| 1 | Plan steps, the same | 13 | 13 |
| 1 | Advised or planned K/DEF rows, the same | 18 | 18 |
| 1 | Claim suggestions with a reason, each 140 characters or fewer | 9 | 9 |
| 1 | K/DEF stream and rest-of-season rows whose reason is Gamble, in the board data | 136 (and 86 start_now) | 136 (and 86) |
| 1 | The same rows shown on the page as table rows reading "Gamble ·" | 136 at 4622dd78; 0 after the PM fix (re-rendered, not rebuilt) | **0** (rebuilt and rendered) |
| 1 | "Gamble: <names>" lines under the K/DEF tables | 17 | 17 |
| 2 | Gamble rows in Best adds, plan claim steps or claim suggestions | 0 (`waivers.gamble` empty on 12 boards) | 0 (empty on 12) |
| 3 | Banned-phrase hits, Waivers view + waiver suggestions, after | 0 | 0 |
| 3 | The same on the before boards (rendered) | 787 | 787 |
| 3 | Boards with `final_week` true | 12 of 12 | 12 of 12 |
| 4 | Numeric, true/false and empty leaves changed, after vs 8299ba61 | 0 | 0 |
| 4 | The same, after vs origin/main 49b42b3d (merged into the head since) | n/a | 0 |
| 4 | Miss size (MAE) and pick-right deltas | exactly 0 | exactly 0 (no number moved) |
| B2 | Final-week K/DEF texts whose "this week" number equals the row's This week number | "fixed ... verified by unit/source tests, not by a board rebuild" | **18 of 22**: 9 of 9 "Switch to X: a vs b this week", 9 of 9 "This week a vs b for Y", **0 of 4 "Second choice: a this week vs b for Y"** |

### CORRECTED (1)

| What | Old | New |
|---|---|---|
| B2, final-week K/DEF text number equals the row's This week number | fixed (049f0548; source test only) | 18 of 22 texts. The fallback step still reads the mean: board 4 "Second choice: 10.0 this week vs 8.2 for Bengals" beside the same step's "Starts at DEF over Bengals · +1.4 this week" (Steelers 8.9 this week, Bengals 7.5; 10.0 and 8.2 are the rest-of-season means). Boards 3 (Browns 10.0 vs Lions 5.0; rows 8.9 and 3.6), 5 and 12 the same. The 4 were on the Opus check's boards too (4622dd78) and were not flagged. |

Why no test sees it: `FinalWeekNumbersAreThisWeeks` scans `waivers.py` for a line holding both the words "this week" and
an f-string `['ros']`; line 2337 builds the words from pieces (`{' this' if kd.get('final_week') else ' a'} week`), so
the scan passes. The fix is text only (this week's two numbers when `final_week`), plus a test on the built step's why;
it is the build's job, not this re-check's, and nothing was changed on the branch.

## Item 5: keeper experts' price, round 2 (keeper-adp r2, PR 181; branch not merged)

**Verdict: CONFIRMED.** Every compared count equals the recorded one, the Opus check's missed break (B2) now fails a
test, and the three build mutations still fail tests. **Nothing live to overturn**: PR 181 is open, display only, and
its diff leaves `scripts/keepers.py`, `data/models` and every `data/*switch*.json` as on origin/main. No score: the
registered primary `ecr_pre_round_2027` (`reports/registry/keeper_ecr_2027_20270101.jsonl`, 2 register lines, 0 result
lines) is judged on 2027; `protocol.verdict` does not apply. Seed count 0.

Opus-run steps, named in words by the run records (no `ran_on_opus` key): the r2 PM plan and the r2 t3 check
(`r2-keeperadp-r2-t3-check.json`: "It ran on Opus because the Fable call failed"; owner, 26 Dec 2026, "Carry on on
Opus (Recommended)").

### What was re-run (detached checkout of origin/claude/keeper-adp at 61b8a6e8, shared `.cache` linked; branch untouched)

```
git worktree add --detach /tmp/claude-0/s/411218860976/scratchpad/recheckA/ka origin/claude/keeper-adp
python3 -m unittest tests.test_adp tests.test_keepers tests.test_public_board tests.test_ledger tests.test_research_keeper_adp
PYTHONPATH=/tmp/claude-0/s/411218860976/scratchpad/nonp python3 -m unittest <the same five>
python3 -m unittest tests.test_adp tests.test_keepers tests.test_public_board tests.test_display tests.test_ledger tests.test_rank_ledger tests.test_words   # the 7-module run, both modes, and once at the check's commit 5b3630ee
python3 /tmp/claude-0/s/411218860976/scratchpad/recheckA/t3/mut_ka.py     # 5 breaks, each applied, the five modules run, then git checkout -- <file>
git diff --name-only origin/main 61b8a6e8 ; git diff --quiet origin/main 61b8a6e8 -- scripts/keepers.py data/models scripts/assets.py
```

### Old vs new

| What | Old (recorded) | New (this re-run) |
|---|---|---|
| 7-module run at the check's commit 5b3630ee | 167 tests OK, numpy and no numpy | 167 OK (skipped 5) |
| 7-module run at the branch head 61b8a6e8 | 167 + the PM's one 0-sources test (6c9580ed) | 168 OK with numpy (skipped 5), 168 OK without (skipped 5) |
| Five modules named for this re-check, head | no old figure for this set | 154 OK with numpy (skipped 4), 154 OK without (skipped 14) |
| Break B2: `out["sources"] < 1` -> `< 0` in `adp.classify` | MISSED at the Opus check | **caught**: 1 failure, `tests.test_adp.Published.test_zero_sources_with_full_rows_is_not_yet` |
| t1 mutation: `attach` moves a row's value | fails tests | caught: 2 failures (`test_adp.Attach.test_attach_changes_nothing_else`, `test_keepers.ExpertsPrice.test_attach_leaves_the_verdict_alone`) |
| t1 mutation: `price_round` always None | fails tests | caught: 5 failures (`test_adp.Attach.*`) |
| t1 mutation: the 200-row rule off | fails tests | caught: 1 failure (`test_adp.Published.test_five_rows_with_sources_fails_with_warning`) |
| Check's B7: `display.public_board` keeps `adp.adp` | caught | caught: 1 failure (`test_public_board.ExpertsPrice.test_no_fantasypros_number_published`) |
| Breaks caught, of those re-run | 4 of 5 (B2 missed) | 5 of 5 |
| `scripts/keepers.py`, `scripts/assets.py`, `data/models` vs origin/main | identical | identical (`git diff --quiet` exit 0) |
| `data/*switch*.json` vs origin/main | identical | identical; the only `data/` file in the diff is `data/training/adp/adp_hist.json.gz` |
| FantasyPros' ADP number on a public board | none (`test_public_board`) | none: `tests.test_public_board` passes in both modes and the B7 break fails it |
| Score | none (primary judged on 2027) | none; registry has no result line for `ecr_pre_round_2027` |

One note, not a correction. The check wrote ".github are identical to origin/main"; that was true at its commit. The
PM commit after it (6c9580ed) adds `tests.test_adp` to the gate list in `.github/workflows/board.yml` (one line), so the
head's diff does touch `.github`. Seven of the check's 11 breaks were not re-run (B1a, B1b, B4, B5, B6b, B8, B9): the task names B2 and the three
build mutations; B3 (the 200-row rule) and B6a (attach moves value) are two of those three, and B7 was added.

### pr_ready after items 4 and 5 and the summary

`python3 scripts/dev/pr_ready.py --only tests.test_protocol`

```
gate: PASS | numpy: Ran 61 tests in 1.446s OK | no numpy: Ran 61 tests in 0.379s OK (skipped=4)
docs: FAIL | missing lines and tokens: 33
merge: PASS | no conflicts with origin/main
```

The docs line fails only because origin/main moved while this task ran: PR 180 merged at 13:41 SAST and added its
rules text (33 lines and tokens such as `waivers.add_reason`, `reports/waiver_reasons.md`), which this branch, forked
at 49b42b3d, does not hold. This branch changes no rules file (its whole diff is five files under `reports/`).
`python3 scripts/dev/docs_check.py --base 49b42b3d` prints `missing lines and tokens: 0`. Bringing main in is the chief
of staff's step (workers never merge).

## Project manager's review (2 Jan 2027)

**Result in miss size and pick-right.** Nothing in the model moved: all re-scored numbers equal the committed ones.

| Measure | Committed | Re-run | Verdict (`protocol.verdict` + `season_check`) |
|---|---|---|---|
| Bid replay, 36 vs 12 comparables, points a team-season | +2.31 ±0.47, z 4.91 | +2.3075 ±0.4697, z 4.91 (today's 1,053 claims: +2.2994 ±0.4708, z 4.88) | adopt, 2-SE, no season block: same |
| Delivery, weekly miss size (MAE) | 6.0644 -> 6.0002, +1.06%, z 9.21 | the same | adopt, 2-SE, 6 of 6 seasons: same |
| Delivery, rest-of-season sum MAE | 24.584 -> 24.950, -1.49%, z -2.61 | the same (2023 z -3.35, 2024 z -2.31) | guarded (`ros_sum`), as the owner set it |
| Delivery, pick-right on the control's close pairs | 0.000 | 0.000 on 2,126,937 pairs | unmoved |
| Pick-right re-score (K, DEF, WR RIDGE 3) | +0.06 z 0.23, +0.06 z 0.45, +0.02 z +0.37 | the same; no verdict flips | same |
| Waiver reasons and keeper experts' price | no accuracy claim | 0 numeric leaves changed on 12 boards; no score (judged on 2027) | not applicable |

**Registered primary `reproduce_all`** (deterministic, seed count 0): expected five confirmed; got 4 CONFIRMED,
1 CORRECTED, 0 OVERTURNED. It is a reproduction check, so `protocol.verdict` applies per item (table above), and
every item that has one returns the committed verdict and path. Every variant is reported: `neighbours_12_vs_36`
CONFIRMED, `delivery_served_switch` CONFIRMED, `pick_right_rescore` CONFIRMED (5 skipped entries can't be checked),
`waiver_reason_gate` CORRECTED, `keeper_adp_r2` CONFIRMED.

**What I checked myself.** The registry holds 6 registrations and 6 result lines (5 diagnostics, 1 primary). The
branch changes 6 files, all under `reports/`. The corrected finding is real on origin/main (77d7c8d4):
`scripts/waivers.py:2337` builds the fallback line from `c['ros']` and `my_ros` and writes " this week" after them in
the final week. The fresh checker re-ran four scorers and two mutants in its own pad and found no gaps; its full
gate with numpy hidden ran 4,847 tests OK (skipped 104).

**Switches at this branch's head (none touched; all equal origin/main).**

| Switch | Value | Set by |
|---|---|---|
| `derived_bars.ON` / `DERIVED["waivers.NEIGHBOURS"]` | True / 36 (the module constant `waivers.NEIGHBOURS` stays 12) | the code cites owner, 29 Dec 2026, "Switch on (Recommended)"; no such line for derived_bars is in `reports/owner_decisions.jsonl`: a recording gap for the chief of staff, unchanged from main |
| `derived_later.ON` (delivery served values) | True | owner, 2026-12-29: "Switch on anyway" |
| `data/season_guard.json` `later_delivery` | monitor on `ros_sum`, 2023 z -3.35 and 2024 z -2.31 remembered, min_weeks 6 | owner, 2026-12-29: "Rest-of-season totals (Recommended)" |
| `data/blend_switch.json`, `data/own_switch.json` | unchanged from main | not in this project's scope |

**Steps that ran on Opus this round:** none. **Open for the chief of staff:** the wording fix at
`scripts/waivers.py:2337` with a test on the built text (now on main); the page mutant N3d' that no test catches;
league transaction files missing from the item 1 inputs manifest; the unfrozen research cache behind four item 3
entries; the 29 Dec NEIGHBOURS decision and the two brief quotes not recorded in `reports/owner_decisions.jsonl`;
`docs_check` against origin/main reads 33 missing lines only because main gained PR 180's rules text after this
branch forked (0 against the fork point 49b42b3d; the branch changes no rules file).
