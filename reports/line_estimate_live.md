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
| `matrix.week_rows` (`matrix.py:860`, `867`) | No for weeks +2 and later: it builds one week's rows. This week's line is posted; next week's run (`model.next_week_values`) reads the estimate only on a build made before next week's line is posted. The own_model run on each later week's game (`ctx.base_later_values`, `model.py:1933-1935`) is behind `later_weeks.DERIVED_BASE`, off | This week's and next week's numbers |
| `model.build_board` (`model.py:1857`) | No: this week's line for the player entry (`proxy` flag) | Display |
| `start_sit.py:147` | No: this week's and next week's game tile; an estimated line shows `px`, the 0 / 44 stand-in shows nothing | Display |
| `trades.py:1006` | Yes, **display only**: the schedule's implied points per later week, marked "estimated" | Trades schedule strip; nothing decides on it |
| QB later weeks: `model.qb_ros` (`model.py:1061`) through `qb_proj.QBProjector.project` | **No.** `qb_proj` keeps its own games from the schedule's `spread_line` / `total_line` (`qb_proj.py:243-245`) and reads `(tot or 44) / 2 + (sp or 0) / 2` (`qb_proj.py:409`): a later week with no posted line is the neutral 0 / 44 there, never `Data.lines`' estimate (`QBProjector.as_of`, `qb_proj.py:642-647`, says the same) | QB rest of season. The registered diagnostic `qb_later_weeks` therefore cannot be run by swapping the estimate: reported as not run |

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
