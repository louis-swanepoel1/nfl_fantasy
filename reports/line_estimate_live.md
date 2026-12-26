# The later-week line estimate in the live readers (K, DEF, team volume)

Idea `line_estimate_live`, primary `nested_pick_into_live_readers` (`reports/registry/line_estimate_live.jsonl`,
registered in 267c8499 before any scoring; the contract is `scripts/dev/lineest/register.py`). Owner, 26 Dec 2026:
"Test K/DEF/volume (Recommended)". This file so far holds task 1 only: where the estimate is read, and the
point-in-time values frame. **Nothing is scored against fantasy points here and nothing live changed.**

## Where the estimate is read

`model.Data.lines(team, week)` (`scripts/model.py:226`) returns the posted line when the schedule has one, else the
estimate (`model.py:234-240`: each side's points scored and allowed over its last 8 games, `_ppg` at `model.py:222`;
spread 0, total 44 under 2 games), with `is_proxy` true. Every call in the runtime code (`grep "\.lines("`):

| Reader (file:line) | Reads the estimate on weeks +2 and later? | What it feeds |
|---|---|---|
| `kdef.KickerModel.project` (`kdef.py:255`), looped over the weeks left by `KickerModel.ros` (`kdef.py:261`) | **Yes, every kicker, every later week** (implied team points) | `Ctx.ros_live` (`model.py:1002-1003`) and the board's own K rows (`model.py:1919`), then `waivers.kdef_ros_live` (`waivers.py:2809`: every week x k, next week replaced by our matrix's number): rest of season, drop cost, bids, K streams and switches (`waivers.py:3562`, `3575`, `3602`), Future lineups, trades (`trades.ros_weekly`) |
| `kdef.DefenseModel.project` (`kdef.py:335`), looped by `DefenseModel.ros` (`kdef.py:344`); `components` is off (`kdef.py:331`), so the line is always read | **Yes, every defence, every later week** (opponent implied points) | The same path as K (`model.py:1002`, `1923`; `waivers.py:3562`) |
| `model.TeamVolume.project` (`model.py:661`), read by `Ctx.skill_week` (`model.py:834`) and `Ctx.skill_ros` (`model.py:858-864`) | Yes inside the volume model, **but the served RB/WR/TE number mostly does not use it** (below) | See "RB, WR and TE" |
| `matrix.week_rows` (`matrix.py:860`, `867`) | No for weeks +2 and later: it builds one week's rows. This week's line is posted; next week's run (`model.next_week_values`, `model.py:1434`) reads the estimate only on a build made before next week's line is posted. The own_model run on each later week's game (`ctx.base_later_values`, `model.py:1933-1935`) is behind `later_weeks.DERIVED_BASE`, off | This week's and next week's numbers |
| `model.build_board` (`model.py:1857`) | No: this week's line for the player entry (`proxy` flag) | Display |
| `start_sit.py:147` | No: this week's and next week's game tile; an estimated line shows `px`, the 0 / 44 stand-in shows nothing | Display |
| `trades.py:1006` | Yes, **display only**: the schedule's implied points per later week, marked "estimated" | Trades schedule strip; nothing decides on it |
| QB later weeks: `model.qb_ros` (`model.py:1058`) through `qb_proj.QBProjector.project` | **No.** `qb_proj` keeps its own games from the schedule's `spread_line` / `total_line` (`qb_proj.py:243-245`) and reads `(tot or 44) / 2 + (sp or 0) / 2` (`qb_proj.py:409`): a later week with no posted line is the neutral 0 / 44 there, never `Data.lines`' estimate (`QBProjector.as_of`, `qb_proj.py:642-647`, says the same) | QB rest of season. The registered diagnostic `qb_later_weeks` therefore cannot be run by swapping the estimate: reported as not run |

### RB, WR and TE: which served numbers read the line

`Ctx.skill_ros_live` (`model.py:925-965`) first makes the volume model's weeks (`skill_ros(prof, start, k)`,
`model.py:939`, which does read the estimate), then:

- **No value from our model at all** (`not m and not nv`, `model.py:940-941`: no matrix row this week and none next
  week): it returns the volume model's weeks as they are (k = 1). **This is the only RB/WR/TE served later-week
  number that reads the estimated line.**
- **Otherwise** every week after next is replaced by `later_weeks.weekly` (`model.py:960-963`; `later_weeks.py:256`,
  `later_value` at `later_weeks.py:238`): next week's number and our model on a neutral game (spread 0, total 44,
  `later_weeks.neutral_row`), with R1's 30% lean at RB and WR on the mean basis. None of its inputs is a later
  week's line, so **the served number does not move when the estimate changes** (confirmed on the frame: 55,665
  rows, the same number under every line variant; `frame.py live` rebuilds them through `Ctx.skill_ros_live`).

Two more places read the volume model's later weeks:

- `waivers.priced_ros` (`waivers.py:582-592`): on an absence-priced card the return curve's effect is applied as the
  ratio (adjusted volume week / unadjusted volume week); both sides read the same line, so the line all but cancels.
- `waivers.usage_priced` (`waivers.py:1187-1190`, `Ctx.skill_ros(prof, wk, 1.0)`): the second look's usage number
  for a free agent, which reads the estimate directly. Not a served card number; not in the frame.

**Share of served RB/WR/TE later-week rows that read the line.** On the frame (graded player-weeks, weeks +2..+5,
2021-26): 1,510 of 63,796 = **2.4%** (group C below; 55,665 have a matrix row at the origin, 6,621 only next week's,
a bye at the origin). Another 1,167 graded player-weeks had no row at the origin or the week after and could not be
placed on their target-week team from facts before the origin (a new team, or no line this or last season); live
they would also be on the volume path, which puts the ceiling at 4.1%. Of the 1,510, the served number (rounded to
0.1) changes under the nested pick on 531 (0.8% of all served rows). By position: RB 665, WR 635, TE 210. They are
players the board has no model row for (hurt, on a reserve list, inactive), so few are startable: 253 rank in the
top 24 of their origin, week and position.

A saved board could not answer this: the only one in the cache (`.cache/boards/11.json`, Week 16 of 2026) has no
week after next. Of its 11 rostered RB/WR/TE, 10 are on the own-model path (`later: "own_neutral"`) and one, on IR
with 0.0 in both weeks, is on the volume path.

## Frame

`python scripts/dev/lineest/frame.py rows | run <season> | summary | live <season> <w0>` (offline; about 90 seconds
for `rows`, 15 seconds a season). Output, not committed: `.cache/lineest/frame_{K,DEF,SKILL,LINES}_<season>.json`,
`frame_summary.json`. Seasons 2021-26, build weeks 3..15, target weeks +2..+5 to Week 17.

**How a row is made.** The origin is `research_later_weeks.Source.ctx(season, w0)`: `model.Ctx` on the stats before
week w0, lines posted for w0 and w0 + 1 only. Each reader is then called once per line variant with only the answer
of `ctx.cur.lines` swapped for weeks w0 + 2 and later (`frame.LineSwap`; no live file is edited): `e0` (control),
`pick` (primary), `cl` (closing line), `neutral` (0, 44), `pts`, `mkt`, `mix`. The lines come from
`scripts/dev/futurenext/lines.py` (`e0()` and the feed `.cache/futurenext/lines_b.json.gz`) and are stored beside
the rows (`frame_LINES_<season>.json`).

**Rows** (every row carries season, w0, h, week, team, opponent, game id, position, id, the value under each
variant, actual points and its control rank within origin, week and position):

| Reader | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | All | h = 2 / 3 / 4 / 5 | Gradable | Startable and gradable |
|---|---|---|---|---|---|---|---|---|---|---|
| K | 1,473 | 1,497 | 1,397 | 1,485 | 1,482 | 1,411 | 8,745 | 2,461 / 2,275 / 2,094 / 1,915 | 7,071 (kicked for that team) | 2,857 (top 12) |
| DEF | 1,358 | 1,348 | 1,366 | 1,366 | 1,362 | 1,346 | 8,146 | 2,298 / 2,120 / 1,948 / 1,780 | 7,914 | 3,220 (top 12) |
| RB/WR/TE, all | 10,486 | 10,297 | 10,427 | 10,096 | 10,353 | 5,516 | 57,175 | 15,455 / 13,924 / 12,558 / 11,238 | all | 18,432 (top 24) |
| of which served number reads the line (group C) | 285 | 290 | 231 | 220 | 283 | 201 | 1,510 | | all | 253 |

- **K**: the kickers `kdef.team_kickers` counts at w0. Sleeper's roster of the day is not stored, so the candidates
  are rebuilt from facts: every kicker with a stat line that season before w0, on the team he last kicked for, no
  depth chart. A team with two kickers in the last three weeks has two rows (`n_team`; 1,171 rows); `incumbent`
  marks who kicked its latest game; `kicked` = he has a kicking line for that team in the target week. The nested
  pick moves the served number (0.1) on 5,833 of the 7,071 gradable rows; mean move of the model's number 0.22.
- **DEF**: every team with a game in the target week. Served number moves on 7,616 of 7,914; mean move 0.88.
- **The matrix scale k** of `waivers.kdef_ros_live` **is point-in-time on 6,925 K and 7,027 DEF rows**:
  `matrix.scale(base, mean)` with base = the K/DEF model on week w0's game and mean = own_model's walk-forward mean
  for that row (`own_model_eval.walk`, fitted on rows before the origin). It is not made (stored `null`, read as 1)
  on a bye at w0 or with no graded own_model row at w0: live the scale then comes from next week's row, which the
  walk-forward fits one week too late to use. Served = `round(round(value, 1) * k, 1)`; the rows hold the unrounded
  value and k, so task 2 can score with k (`rank_k`) and without (`rank`; diagnostic `kdef_unscaled`).
- **RB/WR/TE group A** (55,665; a matrix row at the origin): `served` is `later_weeks.weekly` on the mean basis
  with R1's lean as on main (`served_median` beside it); it is the same number under every variant. `vol` is the
  volume model's week under each variant and `k` its scale, for the diagnostic `skill_volume_number` (vol x k).
  **Group C** (1,510): `served` = the volume model's week on e0 rounded to 0.1, `vol[variant]` rounded the same way
  is the candidate's. **Group B** (6,621; a bye at the origin) is counted, not valued: its served number comes from
  next week's row and reads no line.
- **QB**: not run. `model.qb_ros` never reads `Data.lines` (see the map), so swapping the estimate changes nothing.

**Checks (all pass).**

- *The frame's line is the estimate and equals lines.py's e0*: at every origin `Data.lines` returns `is_proxy` true
  for every later week and the same (spread, total) as `lines.e0`, 8,146 team-weeks, max abs difference 0.0; the
  two posted weeks equal the closing lines (4,608 team-weeks); no score or stat line at or after w0 is in the
  origin's Data. Any failure stops the run.
- *The control reproduces the live functions* (`frame.py live`, 2026 Week 8 and 2023 Week 11): `KickerModel.ros` /
  `DefenseModel.ros` weeks and `waivers.kdef_ros_live` (the frame's base and mean as the matrix row) against the
  stored control, max abs difference 0.0 on 124 + 114 and 127 + 120 rows; `Ctx.skill_ros_live` against `served`,
  0.0 on 608 + 13 and 878 + 9 rows, every group A row returning `later: "own_neutral"`. The K/DEF model's number
  for week w0 equals the `model` column of the stored matrix rows (built by `matrix.week_rows` on its own inputs)
  to 0.0005, the rows' rounding.
- *Variants differ only where the line differs*: a variant whose line equals e0's must return e0's value (asserted;
  122 such cases). Group A's served number is identical under every variant by construction.

**What is not point-in-time or not complete.**

- `cl` is the closing line: a ceiling, never a candidate.
- **2026 is a part season.** RB/WR/TE rows stop at target Week 12 (the matrix-row store, `calibrate.LAST_WEEK`).
  K and DEF run to Week 16 on nflverse stat lines: 1,020 of 1,411 K rows and 1,114 of 1,346 DEF rows have an
  actual; Week 17 has not been played (16 team-weeks left out, as the line feed has no row for them).
- **Two actuals for K and DEF.** `actual` is the matrix row's (league scoring on Sleeper's stat lines, the
  objective) where the row exists, else `actual_nfl` (`kdef.kicker_points` / `kdef.defense_points` on nflverse
  lines; `actual_src` says which). Where both exist they agree on 95% of K rows (mean abs difference 0.05) and 82%
  of DEF rows (0.47). Both are stored on every row.
- **Group A's level is a stand-in.** L, next week and the neutral game come from `research_later_weeks.build()`
  re-run on today's code (`frame.py rows`): own_model's mean fit with the shift, not the live median fit or the
  blend (its own spot check differs from the walk-forward by up to 5.7 points on single rows). Those rows read no
  line, so this enters no paired difference; it matters only for the top-24 rank and the diagnostic's k. The cache
  that harness left on 23 Dec was stale (28% of 2026 rows off by more than 0.05), so it is not used.
- **k on a bye, and the K candidates**, as said above.
- 1,167 graded RB/WR/TE player-weeks with no row at the origin could not be placed on a team from facts before the
  origin and are left out (counted in `skill_groups`).

**For the scorer (task 2).** SKILL's registered reader is the served number; only group C changes: 1,510 rows, 531
of them at the 0.1 the board shows, 253 startable. That is above the registered 300 as changed player-weeks, but
it is 2.4% of served rows and under 300 on the startable subset the rule reads, so the scorer must say which count
it applies before scoring. Cluster by `game`. Rank fields: `rank` (control), `rank_k` (K/DEF served control),
`rank_level` (RB/WR/TE, this week's level among the origin's rows).
