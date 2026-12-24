# Season rule: forward replay (diagnostic, 24 Dec 2026)

Registered as `forward_replay` in `reports/registry/season_rule_20261224.jsonl`. It never decides: the rule is the owner's ("2026 should not be the final call every time"; "Equal season, veto only if clearly worse"). No constant changes; `protocol.REALISED` stays.

**The question:** when the old rule stopped a change only because the latest season it could see was down, what did that change do the season after?

## Answer

- **Miss size, the changes the new rule admits and the old one rejected (small-win bar):** 9 adoptions from 4 ideas. Measured gain +0.63% of the error; **the next season they gained +0.27%** (family bootstrap SE 0.10, so about +0.07% to +0.46%); 8 of 9 were positive the next season and none was clearly worse (z < -2).
- **2-SE bar:** 4 such adoptions, all one idea (so no interval): measured +0.97%, next season +0.42%, all 4 positive.
- **The reverse (old admits, new rejects): none,** on either bar. No change that passed a pooled bar with two thirds of its seasons won or tied had a season at z < -2.
- **Whole bars barely move:** small win 156 to 165 adoptions, next-season gain +0.556% to +0.540%; 2-SE 114 to 118, +0.728% to +0.718%. The extra adoptions are a little weaker than the average adoption and clearly better than nothing.
- **Pick-right on close pairs: not available.** The harvest holds only per-season miss sizes (paired MAE gains). Each new adoption still reports pick-right in its own test.

## The table

Gain the season after adoption, % of the position's error (MAE); in brackets the number of adoptions scored on that season. Decided after 2022, 2023, 2024 and 2025; no season is the judge.

| Bar | Season rule | Adopted | Ideas | Measured | Next season (SE) | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| 2-SE | old | 114 | 8 | +1.067 | +0.728 (0.120) | +0.516 (33) | +0.990 (24) | +0.752 (30) | +0.729 (27) |
| 2-SE | new | 118 | 8 | +1.064 | +0.718 (0.117) | +0.516 (33) | +0.909 (28) | +0.752 (30) | +0.729 (27) |
| Small win | old | 156 | 18 | +0.867 | +0.556 (0.141) | +0.321 (46) | +0.820 (31) | +0.575 (39) | +0.605 (40) |
| Small win | new | 165 | 18 | +0.854 | +0.540 (0.138) | +0.321 (46) | +0.726 (38) | +0.575 (39) | +0.582 (42) |
| 2-SE | new only | 4 | 1 | +0.973 | +0.422 (one idea) | none | +0.422 (4) | none | none |
| Small win | new only | 9 | 4 | +0.626 | +0.267 (0.098) | none | +0.310 (7) | none | +0.115 (2) |
| either | old only | 0 | 0 | | | | | | |

The old rows equal `reports/research_small_wins.json` (bars A and B, whole pool) to rounding: adoptions, ideas, measured, next season, its SE, and the one-per-idea stack.

## What the nine were

| Change | Decided after | Pooled z | Latest seen season z | Next season |
|---|---|---|---|---|
| RB expert-rank inputs, 4 variants (one idea) | 2023 | 2.3 to 2.9 | -0.4 to -0.5 | +0.15 to +0.72 |
| RB usage spikes, 3 variants (one idea) | 2023 | 2.0 to 2.3 | -0.0 to -0.2 | +0.03 to +0.38 |
| RB spikes: last snaps | 2025 | 2.1 | -0.1 | -0.19 |
| TE median shift, interpolated | 2025 | 2.3 | -1.2 | +0.42 |

Every one of them was stopped by a latest season that was down by noise (z -0.03 to -1.16). None was near the new -2 cut.

## What this does and does not show

- **It supports dropping the latest-season veto.** The changes it stopped went on to gain the next season, at about 40% of their measured gain; the changes the old rule let through kept about 64%.
- **It is small.** Nine adoptions, four ideas, all RB or TE, seven of them decided after 2023. The interval excludes zero, but only just.
- **It does not test the -2 cut.** Nothing in this pool is blocked by a clearly worse season, at -1.5, -2.0 or -2.5 alike (same counts at each). The cut is the owner's judgment, the same 2 SE used everywhere else.
- **Same ideas, earlier.** Counting each idea once (its first pass), old and new adopt the same 18 ideas (8 on the 2-SE bar) in the same seasons, because a sibling variant of each idea passed anyway. The new rule changes which variants pass, not which ideas.
- **Not replayed:** the sound path (its "models something real" reason cannot be replayed), mid-season decisions, and the 4-graded-weeks check.
- The pool is 873 one-change variants with six seasons of paired gains from saved reports; gains are equal-weighted across seasons, as in `research_small_wins.py`.

Run: `python3 scripts/dev/seasonrule/replay.py` (numpy, offline, seconds). Numbers: `reports/season_rule_replay.json`.
