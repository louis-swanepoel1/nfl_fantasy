# Later weeks, RB and WR: the 30% Base lean on the median basis too

**Decision: switch on.** All four registered checks pass. Nothing is switched on by this step: the build
(`later_weeks.R1_FLAT_BASES` gains `"median"`) is the next step.

**Not a fresh sample.** Every figure here was seen on 24–26 Dec 2026, before the registration. This run only
applies the rule fixed in advance to those figures. The first fresh evidence is weeks graded after switch-on,
which starts in 2027 (no week after next is left in 2026).

## What was tested
- Weeks after next (2 to 5 weeks ahead), RB and WR only. TE is unmoved and scores exactly 0.
- Control: today's served later week on the median basis. It scores exactly 0.
- Candidate: 70% of that + 30% of the Base model's own later value. Nothing is fitted; 30% is the share
  this week's number already carries.
- 55,658 player-weeks, 20,228 player-origins, 2021–26.
- Registered before any score: `reports/registry/later_median.jsonl`, primary `median_flat_030_rbwr`, four
  diagnostics. Scored by `scripts/dev/latermedian/score.py`; all numbers in `reports/later_median.json`.
- **No re-walk.** No model was run. The record is round 1's saved table (`reports/later_weeks_r1_flat.json`).
  That file keeps each season as percent and z only, so the per-season gain, SE and rows the adoption rule needs
  were recomputed from the saved rows with round 1's own helpers. They match the saved table exactly (every
  season, the pooled line, pick-right, 55,658 rows).

## Result
- **Miss size:** weekly error 4.7799 → 4.7633 points, **0.32% smaller (z 5.95)**, seasons weighted equally.
  Better in all six seasons.
- **Pick-right on close pairs:** the right player picked **2.29 points more often (z 5.55)**, 73,444 pairs
  within 10%. Better in all six seasons.
- Moved starters (top 24 RB and WR): +0.21% (z 1.88), 10,043 rows. Starter pairs: +1.03 points (z 2.16).
- Path: small win (over 2 SE; under the 0.5% size floor of the 2-SE path; 6 of 6 seasons won or tied, 4
  needed). Expected realised gain about 0.05%.

| Season | Miss size | z | Rows | Pick-right (points) | z |
|---|---|---|---|---|---|
| 2021 | +0.28% | 1.78 | 10,201 | +1.99 | 2.19 |
| 2022 | +0.56% | 4.21 | 10,012 | +2.18 | 2.05 |
| 2023 | +0.47% | 3.47 | 10,184 | +2.86 | 2.39 |
| 2024 | +0.45% | 3.52 | 9,876 | +1.08 | 1.31 |
| 2025 | +0.15% | 1.33 | 10,070 | +3.53 | 3.09 |
| 2026 | +0.05% | 0.40 | 5,315 | +1.95 | 1.80 |
| **Pooled** | **+0.32%** | **5.95** | 55,658 | **+2.29** | **5.55** |

2026 is one season among six. With every player-week weighted the same (so the short 2026 counts less) the
miss-size figure is +0.35% (z 6.24); it decides nothing.

## RB and WR on their own (miss size; pick-right in brackets)
| Season | RB | RB z | WR | WR z |
|---|---|---|---|---|
| 2021 | +0.03% (+1.55) | 0.14 | +0.55% (+2.52) | 2.10 |
| 2022 | +1.14% (+4.71) | 4.34 | +0.38% (+1.61) | 1.74 |
| 2023 | +0.57% (+2.18) | 1.99 | +0.57% (+3.57) | 2.89 |
| 2024 | +0.77% (−0.31) | 3.54 | +0.42% (+1.85) | 2.06 |
| 2025 | +0.05% (+1.45) | 0.30 | +0.28% (+4.91) | 1.28 |
| 2026 | **−0.34%** (+0.29) | **−1.64** | +0.34% (+2.76) | 1.41 |
| Pooled | +0.42% (+1.75, z 2.83) | 4.29 | +0.43% (+2.93, z 5.67) | 4.68 |

- RB 2026 is the weak cell: 0.34% worse, z −1.64, on 1,455 rows. It is above the −2 cut, so it does not block,
  but it is the first thing to watch in 2027. RB pick-right in 2026 is level (+0.29, z 0.20).
- Starters: RB +0.16% (z 1.02), WR +0.27% (z 1.63).

## The four checks
| # | Check | Numbers | Result |
|---|---|---|---|
| 1 | The adoption rule passes a path and no season is below z −2 | small win; +0.32%, z 5.95; 6 of 6; lowest season z 0.40 | pass |
| 2 | No RB or WR season below z −2 | lowest RB −1.64 (2026); lowest WR 1.28 (2025) | pass |
| 3 | Pick-right pooled z at least −1 | z 5.55 | pass |
| 4 | Numbers reproduce the recorded ones | +0.32% / z 5.95 (recorded +0.32%, 6.0); +2.292 (recorded +2.29) | pass |

## Diagnostics (registered, never adoptable)
- **Rest-of-season sum on the median basis:** +0.84% (z 6.22), 20,228 player-origins; every season positive
  (2021 +0.80%, 2022 +1.29%, 2023 +1.14%, 2024 +1.04%, 2025 +0.60%, 2026 +0.15%).
- **The other frame** (`future_same_model.md` on `claude/future-same-model`, variant `lean_only_held`; read,
  not re-run; 72,151 player-weeks, weeks +1 to +5): miss size +0.27% (z 6.24), close calls +1.20 points
  (z 6.99). Seasons: 2021 +0.22%, 2022 +0.43%, 2023 +0.36%, 2024 +0.35%, 2025 +0.12%, 2026 +0.04%.

## Said plainly
- A first run of the scoring script printed "stop": it compared the every-row figure (+0.35%, z 6.24) with the
  recorded seasons-equal one (+0.32%, z 6.0). That was a mistake in the script's check, not in the data. Its five
  result lines were never committed; they were removed, the check was fixed to compare like with like, and the
  script was run again. No score changed between the two runs.
- Open item for the build: two comments in `scripts/model.py` (near lines 957 and 1924) will still say "mean
  basis only" after the switch. This job does not edit `model.py`.

## Build
**What changed (26 Dec 2026).** One constant in `scripts/later_weeks.py`: `R1_FLAT_BASES = ("mean",)` became
`("mean", "median")`. `DERIVED_R1_FLAT` stays True, `R1_FLAT_POS` stays ("RB", "WR"), `R1_FLAT_SHARE` stays 0.30.
No other switch changed; `model.py` needed nothing (it already passes own_model's own later value on both bases).
The comment block above the constant now gives the owner's words (25 Dec "Apply to median too"; 26 Dec "Today's
method + lean + 2 tests (Recommended)") and this report's evidence.

**What it does.** On the median basis (the shown weeks), an RB's or WR's week after next and every week after it is
0.70 x today's later value + 0.30 x own_model's own later value on the median (0.5 its next week + 0.5 its neutral
game). TE, QB, K and DEF don't move on either basis. This week and next week never move. Without an own_model number
the week keeps today's value. R1's share takes precedence over `CHEAP_SHARE` and `DERIVED_BASE` on the median basis:
one Base share, never two.

Synthetic example (start Week 5, `later_weeks.weekly`, median basis):

| | next week | neutral game | own_model's own later value | Week 7 before | Week 7 after | Weeks 5, 6 |
|---|---|---|---|---|---|---|
| RB | 14.0 | 10.0 | 16.0 | 12.0 | 13.2 | unchanged |
| WR | 9.0 | 11.0 | 8.0 | 10.0 | 9.4 | unchanged |

**2026 boards are unchanged.** The current week is 16, so no week after next is left. Proof: the owner's board
was built on the base commit (bc498a16, a separate `git worktree`) and on this branch from the same offline
snapshot (clock frozen at 24 Dec 2026 11:45 UTC, 13:45 SAST; `scripts/dev/boards.py build --teams 11`). Then
`boards.py diff --ignore generated_at` said: "11 | identical; 1 of 1 identical" (exit 0). Test (e) below also
checks this: start Week 16 or 17, `weekly` and `skill_ros_live` give the same result with the switch on or off,
on both bases.

**First touch.** The median basis first changes a board from Week 1 of 2027, when weeks after next exist again.

**Tests.** `tests/test_r1_flat.py`: the pins now read ("mean", "median"). The tests that used to say "median is not
wired" now check that it is. With `R1_FLAT_BASES` patched back to ("mean",), the median basis is exactly today's.
New class `MedianBasis`:
- (a) RB and WR weeks after next = round(0.7 x today's + 0.3 x own_model's, 1). Unchanged with the switch off or
  with the bases patched back.
- (b) TE, QB, K and DEF never move, on either basis.
- (c) This week and next week never move.
- (d) One share, never two, on the median basis: R1's 0.30 wins over `CHEAP_SHARE` and `DERIVED_BASE`.
- (e) 2026 is untouched at start Week 16 and 17, and Week 1 differs (weeks 3 to 17 move, weeks 1 and 2 don't).

`tests/test_derived_base.py`, class `On`: these tests check `DERIVED_BASE`'s own mechanism on the median basis.
Now that R1's share wins there, they patch `R1_FLAT_BASES` back to ("mean",). This keeps what they test; the first
gate run flagged two of them.

**Break-it check.** With the constant set back to ("mean",), `tests.test_r1_flat` fails 12 of 26 tests. Restored:
26 of 26 pass.

**Results.**
- Touched suites with numpy hidden (test_r1_flat, test_derived_base, test_base_cheap, test_later_weeks,
  test_future): OK.
- `scripts/dev/gate.py --no-numpy`: 4,254 tests OK (89 skipped). The first run failed only the two
  `test_derived_base` tests fixed above.
- `scripts/dev/docs_check.py`: exit 0, nothing missing.
- Docs: the Future lineups bullet in CLAUDE.md now says "mean and median". The replaced bullet is archived word for
  word at the end of `reports/rules_detail.md`.

**Open items.**
- `scripts/model.py`'s comments near lines 951/957 (in `skill_ros_live`) and near line 1924 still say R1's flat
  share is "mean basis only". `model.py` was off limits to this job, so the chief of staff should reword them.
- Re-check after 4 graded weeks in 2027, as for any adopted change. Those weeks are the first fresh evidence.
