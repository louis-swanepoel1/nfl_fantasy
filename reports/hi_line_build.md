# The high-line lift: build and full check (16 Dec 2026)

Owner, 16 Dec 2026, on the option card ("RBs and TEs on teams expected to score 25+ beat our number about 55-57% of
the time ... It would need the weekly training job changed and a full check"): **"Build it now"**.
Research: `reports/research_starters_over.md` (registered primaries `rb_hi_line`, `te_hi_line`).

## What was built

- **Switch** `blend_model.HI_LINE_POS = ("RB", "TE")` (on, the owner's word); `HI_LINE_IMPLIED = 25.0` (the team's
  implied total for that game); `HI_LINE_MIN_ROWS = 100`; `HI_LINE_CLIP = 0.3`.
- **Serving** (`blend_model.hi_line_lift`, one block in `Blend.from_members`): after the line lean, every recipe's
  median × (1 + g) when the game's implied total is 25+. Only where a line is passed: this week's and next week's game
  (`blend_live.LEAN_KINDS`); a neutral later-weeks game, a row without a line, WR, QB, K and DEF never. The mean, the
  lean weight and `median_raw` (the output guard's number, before the lean) are unchanged.
- **Training** (`train_blend.hi_line_g`, called by `train_blend.fit` at HI_LINE_POS positions): on every graded
  target-season row before the export's week, the served number rebuilt as this week's recipe made it (ranked series
  where a fresh rank is served, else E3 at RB / E6 at TE; each week's own walk-forward median shift; the line and
  QB-change lean toward the champion), then g = served-weighted median of scored/served − 1 on rows at 25+ minus the
  same on the other rows (rows served 1+), 0 under 100 rows a side, clipped ±0.3. Written as
  `exp["hi_line"] = {"g", "rows_hi", "rows_other", "implied"}`. An export without it serves g 0 (no change, nothing
  refused). The walk-forward files and their tag are untouched (g is read from them, never fitted into them).
- **Ledger**: `hi_line` (the g applied) beside `lean` and `median_raw` (`blend_live.finish`/`merged`/`KEEP`,
  `model.py` matrix copy, `ledger.py`, `ledger_wide.py`); absent when no lift applied. `display.public_board` strips
  `matrix`, so nothing reaches the page.

g from the training function on the blend matrix (last week of each season; the research's own re-implementation in
brackets): RB 2021 +0.055 (+0.050), 2022 +0.016 (+0.017), 2023 +0.042 (+0.045), 2024 +0.066 (+0.068), 2025 +0.057
(+0.056), 2026 W15 +0.054 (+0.054); TE +0.052 (+0.051), +0.078 (+0.081), +0.066 (+0.070), +0.070 (+0.066), +0.074
(+0.075), 2026 W15 +0.080 (+0.075).

## Full check

Served path: the starters-over research frame (`research_starters_over.py frame`: blend-train's walk-forward series,
each week's walk-forward shift, WR's level table, the line / QB-change / return lean; it reproduces the measure's
served number to 1e-9), with g per week from the wired `train_blend.hi_line_g` on the blend matrix and the lift through
the wired `blend_model.hi_line_lift`. Rolling origin 2021–26, paired by team-game. The feature store was not rebuilt
from raw for this check (the served path and its rows are the measure's; the change reads no new input).
Tool: `scripts/dev/hiline_check.py`; numbers in `reports/registry/hi_line_check_20261216.json`.

| Position | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted (top at 25+) | Targeted 2026 | Above the number | Verdict |
|---|---|---|---|---|---|---|---|---|
| RB | -0.010% (z -0.16) | 4/6 | -0.23 -0.12 +0.12 +0.29 -0.01 -0.09 | z -0.38 | +0.25% (z 0.6) | +0.12% (z 0.09) | 54.6% -> 51.2% | sound |
| TE | -0.010% (z -0.09) | 6/6 | -0.39 -0.11 +0.15 +0.22 +0.17 -0.11 | z -0.4 | +0.47% (z 0.59) | +0.12% (z 0.06) | 57.1% -> 52.2% | sound |

Views (gain % of the error, z):

| View | RB n | RB | TE n | TE |
|---|---|---|---|---|
| implied 25+ | 1961 | -0.03% (z -0.13) | 1430 | -0.03% (z -0.07) |
| implied 25+, 2026 | 190 | -0.35% (z -0.38) | 164 | -0.40% (z -0.4) |
| QB change | 775 | -0.06% (z -0.55) | 415 | +0.18% (z 0.59) |
| teammate out | 2119 | +0.04% (z 0.29) | 1626 | +0.01% (z 0.03) |
| returner | 769 | -0.09% (z -0.56) | 798 | -0.40% (z -1.46) |
| new team | 369 | -0.12% (z -0.6) | 240 | -0.52% (z -1.53) |

Rows moved: RB 1,816 (+0.41 on average), TE 1,298 (+0.49). Both positions pass the sound-and-not-harmful path
(pooled, 2026 and targeted z all ≥ −1), so both stay on. Expected realised gain on accuracy: nil; the gain is the
centring of the 25+ rows. Watch at the 4-week check: TE returners and new-team rows (z −1.5, not a bar).

## Live replay (Week 15, the ledger's published numbers of the 16 Dec 17:31 UTC build)

Re-scored with the wired lift and the export's g as of Week 15 (RB 0.0537, TE 0.0797): 27 of 154 blend RB/TE/WR rows
move (RB 17, TE 10, WR 0), +0.64 on average, at most +1.18.

| Player | Pos | Team | Implied | Today | With lift | Roster |
|---|---|---|---|---|---|---|
| Christian McCaffrey | RB | SF | 30.5 | 21.9 | 23.1 | 3 |
| Chuba Hubbard | RB | CAR | 26.0 | 20.6 | 21.7 | 6 |
| James Cook III | RB | BUF | 29.8 | 19.5 | 20.6 | 10 |
| George Kittle | TE | SF | 30.5 | 12.9 | 13.9 | 8 |
| Tony Pollard | RB | TEN | 25.0 | 16.5 | 17.4 | 1 |
| Zach Charbonnet | RB | SEA | 25.5 | 14.2 | 15.0 | 5 |
| Blake Corum | RB | LA | 27.5 | 14.1 | 14.9 | 4 |
| T.J. Hockenson | TE | MIN | 25.0 | 9.4 | 10.2 | 9 |
| Dalton Kincaid | TE | BUF | 29.8 | 8.7 | 9.4 | 12 |
| Josh Jacobs | RB | GB | 28.0 | 12.5 | 13.2 | 2 |
| Tucker Kraft | TE | GB | 28.0 | 8.3 | 9.0 | 5 |
| AJ Barner | TE | SEA | 25.5 | 7.4 | 8.0 | FA |
| Tyler Higbee | TE | LA | 27.5 | 7.1 | 7.7 | FA |

## After merge

Nothing needs pushing to `blend-train` first: the walk-forward files, labels and penalties are unchanged. The exports
on `blend-train` and `main` carry no `hi_line`, so the board is unchanged (g 0) until an export is refitted by the
merged code: dispatch `train_blend.yml` on `main` with `force: true` (week W re-extended and refit; the new exports
carry g), or wait for Tuesday's scheduled run. The next build that takes the newer export serves the lift.

Not done: the mean is not lifted (sums keep today's mean; untested); no rebuild of the feature store from raw.
