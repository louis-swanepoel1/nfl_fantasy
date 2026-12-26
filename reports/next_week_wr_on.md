# Next week's WR number on this week's model: the re-check on version 21

Owner, 26 Dec 2026: "Re-check, then on (Recommended)" (`reports/owner_decisions.jsonl`, line 81 on
`origin/claude/derive-constants`, commit 22a50e9f; not yet in main's copy): re-run next week's WR number from this
week's model on top of version 21 after the WR carry-over merges; switch on (WR only) in its own PR if it still
passes. Registered before any version-21 score: `reports/registry/next_week_wr_on_20261226.jsonl` (commit bc7d52b9),
idea `next_week_only_wr_v21`, primary `this_week_recipe_at_plus1_wr_v21`. It is a confirmation of the WR result in
`reports/future_next_week.md` (test A), not a new idea.

**Status: task 1 of 3 done. The version-21 values exist; nothing has been scored against actual points yet.**

## Version-21 inputs

Made by `scripts/dev/futurenext/wr_v21.py` (new; it runs `scripts/dev/futuremodel/frame.py`'s `score` unchanged with
its paths pointed at a version-21 tree). Files: `.cache/futurenext/v21/` (git-ignored); run record
`reports/runs/next-week-wr-on/r1-task1.json`.

**1. The tree is the shipped version 21.** The scratch arm `wrcarry_on/arms/WRC21` (own_model `FIELDS_VERSION` 21,
`model.WR_CARRY_ON` true) against `origin/blend-train` 79b266bf, sha256, all identical: `wf/WR.json.gz`
(a01cf1e2...), `bakeoff/champ.json.gz` (8923ff68...), `fstore/bm_2020..2026.jsonl.gz` (7 files),
`models/blend_WR/{export,champ,L2,M1,R3m}.json` (also identical to main's). No rebuild was needed. The arm's code
the frame runs is the worktree's: `train_blend`, `blend_model`, `fs_live`, `fs_build`, `features`, `matrix`,
`review`, `research_later_weeks` byte-identical; `blend_live.healthy` identical (the file differs only by the
next-week switch added later); `own_model.py` differs by a comment; `model.py`, `later_weeks.py` and
`own_model_eval.py` differ by later, switched-off additions (a limit, below).

**2. Column check** (`wr_v21.py check` -> `.cache/futurenext/v21/check.json`): the WR matrix store, 20,237 rows,
1,744 store columns + 57 champion columns, the same rows and column names in all three trees.

| Compared with version 21 | Columns that differ | Kind | Rows |
|---|---|---|---|
| version 20 arm (OFF20) | `vol`, `vacated` | champion ("legacy") | 9,438 and 3,368 (largest move 6.16 and 2.16) |
| version 19 tree (basecheap) | `vol`, `vacated` | champion ("legacy") | the same 9,438 and 3,368 |

No store column differs at WR in either comparison (the `x_` and derived columns included); labels, played flags
and Sleeper's number identical; the champion's own number differs on 12,285 rows, as it should. Feature-store files
by group: version 20 against 21 differ only in `pw__legacy` and `bm` (the champion's columns and numbers); version
19 against 21 also in `pw__cross` and `pw__player` (the version-20 RB change), which the matrix check shows do not
touch a WR row.

A next-week row (1,748 keys) carries all 57 champion columns of the matrix: `review.regame` overwrites every one
from the version-21 week-w0 matrix row. Six champion-sourced keys are not in that list: `om_newqb`, `om_qvol`,
`qb_good`, `qbq_x_tsh`, `qbq_x_xtgt` (the export reads all five) and `rain_mm` (not read). All five are matrix
store columns shown identical on every WR row across versions 19, 20 and 21, so they are version-free;
`om_newqb` is also the one kept column (`blend_live.ROW_KEEP`) the matrix row lacks, and it was re-made anyway
(below).

**3. What was re-made on version 21**

| Input | How | Check |
|---|---|---|
| The Blend refits, N, the neutral game, this week's level, P[1], NT, RO | `frame.score("WR")` in the arm: `train_blend.fit` as of each of 78 origins (2021-26, weeks 3-15), `blend_live.healthy` | six files, no warnings, recipe `E4+s` everywhere |
| Champion columns of every scored row | week w0's version-21 matrix row (`regame`) | column check above |
| `om_newqb` at week w0 (`gap0`) | read from the arm's store (`fs_live.stored_week`), not from the version-19 file | 13,586 values, 0 differ from the earlier file |
| own_model's own level / next week / neutral, median and mean (the control's 0.30 share in weeks +2..+5) | `research_later_weeks.build` and the mean fit of `scripts/dev/rosstack/mean_frame.py`, unchanged, in the arm (`wr_v21.py own`, 2 minutes) -> `.cache/futurenext/v21/own/` | TE rows reproduce the version-19 files exactly (17,558 rows, largest difference 0.0); WR moved (mean 0.035, largest 0.79) |

So bar (d) can be judged: own_model's own later-week WR numbers are version 21.

**4. What was reused, and why it is version-free**

- Next-week rows (`basecheap/.cache/champcheck/later/next_<s>_<w>.json.gz`): only their store columns and week
  +1's game (lines, rest, weather, opponent) are used; see the column check.
- `old` in each entry: the version-19 frame's numbers (`blend_recheck/vals_WR_*.json`), kept only to show the move.
- Week +2..+5 rows: emptied, as `rb_v20.py` does (test A never reads them); `P` holds h = 1 only.

**5. Self-test of the path.** The same script in the version-20 arm (`WR_SELFTEST=1`, season 2021) reproduces the
stored file exactly: 2,321 entries, every field (N, neu, P[1], L_this, L_later, this0, NT, RO, own) identical,
largest difference 0.0. A difference on version 21 is therefore the version, not the path.

**6. Counts** (stored = `.cache/futuremodel/fm_WR_<season>.json`)

| Season | Entries stored / v21 | N and P[1] present | `own` present stored / v21 |
|---|---|---|---|
| 2021 | 2,321 / 2,321 | 2,124 / 2,124 | 1,931 / 1,936 |
| 2022 | 2,275 / 2,275 | 2,083 / 2,083 | 1,738 / 1,746 |
| 2023 | 2,204 / 2,204 | 2,007 / 2,007 | 1,825 / 1,854 |
| 2024 | 2,228 / 2,228 | 2,030 / 2,030 | 1,739 / 1,753 |
| 2025 | 2,225 / 2,225 | 2,040 / 2,040 | 1,841 / 1,843 |
| 2026 | 2,333 / 2,333 | 2,140 / 2,140 | 1,091 / 1,092 |

No player-origin is missing or extra (13,586 in both); N, neu, P[1], L_this, L_later, this0 and NT are present
wherever the stored file has them. Two entries lose `own`: `2026|8|00-0040646` and `2026|9|00-0040646` (own_model
has no graded later week for him on version 21). 2026's `own` stops at build week 10 in both versions (the
own-model frame's last origin), as in the first run.

**7. How far version 21 moved the values** (version 21 minus stored, points, all player-origins with both; no
actual points read; `.cache/futurenext/v21/moves.json`)

| Number | n | Mean move | 90th pct | Largest | Moved 0.05+ | Moved 0.5+ |
|---|---|---|---|---|---|---|
| N, today's next week (median) | 12,424 | 0.125 | 0.301 | 0.908 | 63.5% | 1.6% |
| N (mean basis) | 12,424 | 0.136 | 0.317 | 1.044 | 67.8% | 2.1% |
| P[1], this week's recipe on next week (median) | 12,424 | 0.091 | 0.216 | 0.655 | 56.9% | 0.2% |
| P[1] (mean basis) | 12,424 | 0.100 | 0.234 | 0.806 | 60.2% | 0.4% |
| Neutral game (median) | 13,586 | 0.107 | 0.259 | 0.833 | 59.1% | 0.9% |
| This week's level (median) | 13,586 | 0.066 | 0.163 | 0.894 | 45.4% | 0.2% |
| own_model's own next week (median) | 9,291 | 0.035 | 0.089 | 0.793 | 22.3% | 0.0% |
| own_model's own next week (mean) | 9,291 | 0.053 | 0.121 | 1.013 | 35.9% | 0.2% |

By season, N / P[1] mean move: 2021 0.024 / 0.026, 2022 0.103 / 0.075, 2023 0.141 / 0.101, 2024 0.134 / 0.094,
2025 0.153 / 0.110, 2026 0.195 / 0.139 (2021 moves least). The switch itself
(P[1] minus N) moves 15.3% of version-21 next-week numbers by half a point or more (15.7% on the stored values;
all player-origins, not only graded rows).

**8. Limits, and open points for the scoring task**

- The graded rows and actual points come from the version-19 frame file
  (`basecheap/.cache/tridirect/frame/research_later_weeks_rows.json.gz`), which the scorer reads. The own-model
  frame's row set is itself version-dependent: on version 21 it holds 8,023 WR week +1 rows at build weeks 3-15
  against the frame's 7,954; 9 of the frame's week +1 rows (7 players) have no version-21 own-model row and 78
  version-21 rows are not in the frame (`.cache/futurenext/v21/own_rowset.json` names them). The registration
  fixes the scored rows at the first run's 7,943; the scorer must keep that set and count these.
- The five next-week champion-sourced columns above (`om_newqb`, `om_qvol`, `qb_good`, `qbq_x_tsh`, `qbq_x_xtgt`)
  were not re-made in a version-21 next-week build; they are shown version-free on the matrix rows (all 20,237 WR
  rows, three versions), which is the evidence, not a rebuild of the next-week rows.
- The arm's `model.py`, `later_weeks.py` and `own_model_eval.py` are the WR carry-over branch's, older than main's
  (main added switched-off or default-preserving code since: fit seasons, history window). The exports and stores
  they produced are byte-identical to the shipped ones.
- RB and TE values are not re-made (version 21 changed WR only); the scorer completes its frame with the stored
  ones.
