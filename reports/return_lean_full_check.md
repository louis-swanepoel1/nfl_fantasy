# WR return lean: independent full check (13 Dec 2026)

Checked: branch `claude/return-points` at 1ca9d7a, switch off (`blend_model.RET_LEAN_POS = ()`). The switch is unchanged by this check.
Scripts: `scripts/dev/retcheck/`. Rows rebuilt from raw data on FIELDS_VERSION 15, graded through 2026 Week 13 (Week 14 is not graded yet).

## Verdict

**Adopt on the sound-and-not-harmful path, for WR this-week rows as wired.** It does not meet the 2-SE path: the gain is +0.28%, under the 0.5% size bar.

| Bar | Result | Pass |
|---|---|---|
| Control exactly 0 | 0.0000 | yes |
| Pooled z ≥ −1 | +0.28%, z +5.6 | yes |
| 2026 z ≥ −1 | +0.27%, z +1.8 | yes |
| Targeted rows z ≥ −1 (returners, 20+ return yards a game) | +2.10%, z +5.1 | yes |
| 2-SE path: z > 2 | z +5.6 | yes |
| 2-SE path: ≥ 0.5% of the error | 0.28% | **no** |
| 2-SE path: win or tie in 4 of 6 seasons | 6 of 6 | yes |
| 2-SE path: not worse on 2026 | +0.27% | yes |

Four things to know before switching it on:

1. **The gain is return-specific only where the rank member is served.** On the rank-free recipe the lean is no better than the same weights handed to random players. The rank member is what under-rates return men (experts rank receivers, not returners), so the lasting fix belongs in the training job.
2. **A flat lean toward the Base model on every WR row gains more** (+0.56%, z 5.3 at weight 0.5). That is a separate finding about the WR mix, not about returns. It goes to the research queue.
3. **Midweek builds (rank gate closed) move returners with no measured benefit.** Not harmful (−0.01%, z −0.2 on rows with no fresh rank), but half the moves go down.
4. **An absent returner's later weeks move by about 0.1**, because an absence is priced from his this-week level. Healthy players' later weeks do not move.

## 1. Headline, rebuilt rows

13,194 WR rows, 2021–26 (2026 Weeks 2–13). Paired on identical rows, SEs clustered by team-game, seasons pooled equally.

| | MAE off | MAE on | Gain | z | Seasons won |
|---|---|---|---|---|---|
| All rows | 4.4798 | 4.4674 | +0.28% | +5.6 | 6 of 6 |
| Control (off vs off) | | | 0.0000 | | |
| Rows the lean doesn't move (9,780) | | | 0.0000 | | |

| Season | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Gain | +0.41% | +0.20% | +0.15% | +0.23% | +0.39% | +0.27% (z +1.8) |

The builder's quick check said +0.28% (z 5.5), 6 of 6, 2026 +0.28% (z 1.8), returners +2.10%. It reproduces.

| Rows | n | Gain | z |
|---|---|---|---|
| Moved by the lean | 3,414 | +1.12% | +5.7 |
| Returners, 20+ return yards a game | 1,765 | +2.10% | +5.1 (6 of 6) |
| Return points a game 1+ | | +1.89% | +5.3 |
| Return points a game 2.67+ (full weight) | | +3.03% | +4.0 |
| Returner and a starter | 75 | +2.32% | |
| Returner and a starter, 2026 | 30 | +4.54% | +1.7 |
| Top 12 by projection | | −0.02% | −0.3 |
| Top 24 | | +0.10% | +1.5 |
| Outside the top 24 | | +0.35% | +5.4 |

Size of the moves: 700 rows by more than 0.5 points, 260 by more than 1; largest +3.02 and −1.06; mean +0.064.

### Event subsets (`own_views.events`)

| Subset | Rows | Gain | z |
|---|---|---|---|
| QB change | 1,240 (10 moved) | −0.00% | −0.2 |
| A teammate out | 3,874 | +0.41% | +4.5 |
| Back from an absence | 1,755 | +0.01% | 0.0 |
| New team | 744 | +0.34% | +1.7 |

### Player-season view (903 player-seasons)

| Group | Late-season gain, points | z |
|---|---|---|
| Top 10% over-performers | +0.162 | +3.8 |
| Bottom 10% under-performers | −0.006 | −1.2 |

### 2026 week by week

| Week | Rows | Moved | MAE off | MAE on | Gain | z |
|---|---|---|---|---|---|---|
| 2 | 127 | 33 | 5.004 | 4.934 | +1.41% | +4.7 |
| 3 | 138 | 36 | 4.579 | 4.575 | +0.10% | +0.2 |
| 4 | 143 | 37 | 5.136 | 5.097 | +0.77% | +1.5 |
| 5 | 131 | 38 | 4.710 | 4.684 | +0.55% | +1.0 |
| 6 | 125 | 36 | 4.116 | 4.113 | +0.08% | +0.1 |
| 7 | 125 | 45 | 4.046 | 4.097 | −1.26% | −1.7 |
| 8 | 127 | 46 | 4.320 | 4.314 | +0.14% | +0.4 |
| 9 | 136 | 47 | 4.336 | 4.358 | −0.50% | −1.2 |
| 10 | 131 | 48 | 5.115 | 5.105 | +0.21% | +0.4 |
| 11 | 123 | 31 | 4.434 | 4.373 | +1.38% | +2.0 |
| 12 | 150 | 46 | 4.313 | 4.318 | −0.11% | −0.3 |
| 13 | 126 | 37 | 5.188 | 5.182 | +0.11% | +0.3 |

### Calibration: share of rows scoring over the number

| Return points a game | Rank-free, no lean | With rank member, no lean | Served today (off) | Lean on | Base model |
|---|---|---|---|---|---|
| 0 | 47.3% | 47.2% | 47.1% | 47.1% | 45.8% |
| 0–1 | 49.5% | 51.0% | 50.5% | 50.4% | 48.5% |
| 1–2.67 | 54.6% | 58.9% | 57.2% | 55.1% | 50.5% |
| 2.67+ | 57.1% | **65.5%** | 63.8% | **57.0%** | 48.7% |

The owner's read (returners over-valued) is the opposite of the data: return men beat the served number 64% of the time. The rank member takes that from 57% to 66%; the lean brings it back to 57%.

## 2. Interaction with the other leans and the rank member

Of the 4,986 rows with return points above 0:

| What happens | Rows | Gain | z |
|---|---|---|---|
| Already at full QB-change weight (lean changes nothing) | 654 | 0 | |
| Line lean already as large (lean changes nothing) | 918 | 0 | |
| Moved from no lean | 2,431 | +1.08% | +4.8 |
| Moved on top of a smaller line lean | 983 | +1.20% | +3.0 |

| Recipe | Gain | z | 2026 |
|---|---|---|---|
| As served (rank member where a fresh rank) | +0.28% | +5.6 | +0.27% |
| Rank-free recipe on every row | +0.10% | +2.5 | +0.14% |
| Rows with no fresh rank | −0.01% | −0.2 | |
| 2025–26, fresh rank | +0.35% | +3.2 | |

| Rank member's own gain | Lean off | Lean on |
|---|---|---|
| Pooled | +0.28% (z 2.7) | +0.45% (z 4.8) |
| 2026 starters (top 24) | −0.50% (z −2.1) | −0.37% (z −1.9) |
| 2026 top 12 | −0.23% | −0.19% |

The lean itself on 2026 starters: +0.37% (z 1.5); on the 2026 top 12: +0.16% (z 0.7). So the gain is still there with the rank member served, and the lean softens the rank member's weak 2026 cells a little without fixing them.

### Is it about returns? Placebo tests

| Test | Gain | z |
|---|---|---|
| Wired return lean | +0.276% | +5.6 |
| Same weights shuffled across rows, 500 draws | mean +0.096%, SD 0.034, max +0.190% | 0 of 500 reach the wired gain |
| Flat lean to the Base model, every row, weight 0.1 | +0.15% | +8.0 |
| Flat, weight 0.25 | +0.36% | +7.2 |
| Flat, weight 0.5 | +0.56% (6 of 6; 2026 +0.62%, z 2.1) | +5.3 |
| Flat 0.5 on non-returners only | +0.20% | +2.6 |
| Base model alone vs served | +0.08% | +0.4 |
| **Rank-free recipe:** wired lean | +0.104% | |
| **Rank-free recipe:** shuffled, 500 draws | mean +0.125% | 360 of 500 at or above the wired gain |
| 2025–26 only: wired vs shuffled | +0.33% vs +0.127% | 0 of 500 |

About +0.18% of the +0.28% is specific to returners; the rest is what any lean toward the Base model earns at WR. On the rank-free recipe none of it is specific to returners.

### Other weights and shapes

| Form | Gain | z |
|---|---|---|
| Weight 0.25 | +0.16% | +6.7 |
| Weight 0.5 (wired) | +0.28% | +5.6 |
| Weight 0.75 | +0.32% | +4.2 |
| Weight 1.0 | +0.27% | +2.6 |
| Full weight at 20 yards a game | +0.30% | |
| Full weight at 60 yards a game | +0.24% | |
| Return lean alone vs no lean at all | +0.42% | +6.9 |

The wired constants sit on a flat top; nothing here argues for changing them.

## 3. Live replay, switch on

Offline replay of Week 14 (clock 8 Dec 2026 15:00 UTC, blend-train's Week 14 models, an empty scratch ledger). Off and on each: a full build of 12 boards, then a fast build. The switch was patched only in a scratch copy.

| Check | Result |
|---|---|
| A live WR row carries `om_ret` into `finish` | 199 of 199 rows, all finite, 93 above 0 |
| Members and kept fields the same off and on | 199 of 199 |
| The lean is the max of the three | asserted: lean = max(off weight, 0.5 × clip(om_ret / 2.67)) |
| The unleaned number (`median_raw`) the same off and on | yes |
| Rows moved | 74 (15 by more than 0.5, 3 by more than 1; 30 up, 44 down; mean −0.07) |
| Next-week rows moved | 0 of 213 |
| Neutral-game rows moved | 0 of 199 |
| Fast build re-leans the same way (`ROW_KEEP`) | 199 rows, `om_ret` and served number identical (max difference 0.0) |
| Output guard reads the unleaned number | identical off and on (WR this week: mean difference 0.319, MAD 1.002; no fallback) |
| Ledger records the lean | `lean` and `median_raw` on each entry (e.g. lean 0.1111 → 0.5, `median_raw` 5.13 unchanged, served 5.4 → 5.6) |
| 12 boards, before and after | every rostered player whose number changed is a WR with a raised return lean: 8 players on 6 boards, 0 unexplained |

Other board differences all follow from those numbers: trade chart order and replacement level (3 other WRs' rest-of-season value ±0.1), waiver gains against a returner, league odds, the matchup, Future lineups and a few texts.

**Side finding:** three absent (Out) returners' later weeks moved by about 0.1, through the absence pricing. No healthy player's later week moved (0 of 166).

**That Tuesday build had the rank gate closed** (all 199 rows on the rank-free recipe), so its moves are the kind with no measured return-specific benefit. A second replay on Saturday 12 Dec (187 rows on the ranked recipe) moved 74 rows: 39 up, 35 down, mean +0.06, and +0.26 on full-weight returners. Shaheed, the owner's example: 7.95 → 8.65 (rank member 5.47, Base model 9.34).

Tests: the three lean suites pass with numpy hidden (167 tests) and with it. Six deliberate breaks, six caught (next-week leak, `om_ret` dropped from `ROW_KEEP`, switch on, replace instead of max, full weight at 20 yards, guard reading the leaned number; the last is caught by `tests.test_blend_lean`, not `tests.test_ret_lean`).

## 4. Later weeks (not wired, measured only)

Proxy: the rank-free unleaned number at the origin week, held, with the return lean alone, graded h weeks later on the same team.

| Weeks ahead | Gain | z | Note |
|---|---|---|---|
| 0 (reference) | +0.18% | +3.6 | |
| 1 | +0.20% | +3.7 | 6 of 6; 2026 +0.36% (z 2.3); returners +1.14% (z 3.0) |
| 1, with next week's line lean on both sides | +0.16% | +3.4 | 2026 +0.36% (z 2.6) |
| 2 | +0.14% | +2.5 | |
| 3 | +0.05% | +0.9 | |
| 4 | 0.00% | | |
| 5 | +0.03% | | |
| 2–5 pooled, weight 0.5 | +0.06% | +1.3 | 5 of 6; 2026 −0.03% |
| 2–5 pooled, weight 0.25 | +0.06% | +2.3 | 2026 +0.01% |

It holds for next week and is gone by the third. Next week's row is a candidate for the same lean (sound path); weeks after next are not worth it.

## 5. RB (report only)

7,792 rows, 1,094 returners.

| Variant | Gain | z | Note |
|---|---|---|---|
| Same lean as WR | +0.04% | +1.3 | not return-specific (61 of 500 shuffles at or above) |
| Fitted add | +0.19% | +2.9 | 6 of 6; 2026 +0.68% (z 2.0); returners +0.66% (z 1.4); new team −2.08% |
| Shrink 25% | −0.62% | −8.2 | |
| Flat lean 0.5, every row | +0.08% | +0.9 | |
| Base model vs served | −0.30% | −1.6 | |

The builder's RB numbers reproduce. The lean does nothing at RB; the fitted add is the one to take to the training job, with the new-team rows watched.

## How it was checked

- **Rows:** the Base model's rows and walk were rebuilt from raw data in a private copy of the cache (calibration pinned at 2026 Week 13), then the store, labels and matrices. Against the 8 Dec matrix the quick check read: points, return points and implied totals identical on the 13,068 shared rows; the Base model's number differs by more than 0.005 on 884 rows (largest 0.24, republished data); 126 new rows (Week 13).
- **Limit:** the unleaned Blend numbers are blend-train's stored walk-forward (7a8133d), not refitted on the rebuilt rows, because Blend stores must not be rebuilt. All 13,194 keys match. Everything else (Base model, return points, lines, QB fields, labels) is from the rebuild.
- **Return points are point-in-time:** the column equals a recomputation from weekly stats within 0.01 on every row; 0 of 12,026 rows sit closer to a version that includes the game being predicted.
- **The measured lean is the live one:** the numpy lean equals `blend_model.lean_weight_for` and `lean` on every row (largest difference 0.0); the scorer equals `score.compare`.
- **Nothing shared was written:** no Blend store, no blend-train, no shared cache. Results and replays are in the session scratch area and are not kept.

## Reproduce

```
python3 scripts/dev/retcheck/rc_measure.py            # sections 1, 2, 4
python3 scripts/dev/retcheck/rc_pit.py                # point-in-time check
python3 scripts/dev/retcheck/rc_placebo.py [--rank-free] [--from 2025]
bash scripts/dev/retcheck/replay.sh WORK TREE SNAP MODELS LEDGER NOW off|on
python3 scripts/dev/retcheck/rc_replay_check.py OUT TREE MODELS
```

`RC_ROOT`, `RC_MAT` and `RC_WF` point the scripts at the rebuilt tree, its matrices and a blend-train archive; they refuse a symlinked cache.
