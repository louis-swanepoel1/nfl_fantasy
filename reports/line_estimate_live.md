# The later-week line estimate in the live readers (K, DEF, team volume)

Idea `line_estimate_live`, primary `nested_pick_into_live_readers` (`reports/registry/line_estimate_live.jsonl`,
registered in 267c8499 before any scoring; the contract is `scripts/dev/lineest/register.py`). Owner, 26 Dec 2026:
"Test K/DEF/volume (Recommended)". Scored by `scripts/dev/lineest/score.py` (3 seconds on the saved frame; a re-run
reproduces every number below). **Task 3 wired the estimate behind `data/line_estimate_switch.json`, every reader
OFF; nothing live changed** (section "Wired, all switches off").

## Result

The question: for games with no posted line (two or more weeks out), does a team rating solved from results and
posted lines make the board's later-week numbers closer to the points scored than today's estimate (each side's
last 8 games)? Control = today's estimate, scores exactly 0 (asserted). Six seasons 2021-26 weighted equally, 2026
one among them; build weeks 3..15, target weeks +2..+5.

| Reader | Result | Path | Miss size (MAE) | Startable rows | Pick-right, close pairs | Expected realised gain |
|---|---|---|---|---|---|---|
| **DEF** later weeks | **PASS** | 2-SE | **+2.33%** closer (z 5.2), better in all six seasons | +3.73% (z 5.92, top 12) | **51.6% -> 56.1%** (+4.49 points, z 5.76) | +1.61% |
| **K** later weeks | **PASS** | sound (not harmful; no measured win) | +0.15% (z 0.97); four seasons up, 2025 and 2026 slightly down | +0.11% (z 0.48, top 12) | 51.7% -> 51.7% (+0.00, z 0.01) | +0.02% |
| **RB/WR/TE** numbers that read the line | **PASS only as "sound, with a 2024 guard"** under the owner's rule; **FAIL** on this branch's `protocol.py` | sound + guard / none | +0.04% (z 0.32); 2024 clearly worse (z -2.54) | +0.01% (z 0.04, top 24, **253 rows: a thin cell**) | 51.1% -> 50.6% (-0.50, z -0.89) | +0.01% |
| All three together (reported, decides nothing) | | | +1.33% (z 5.0, 16,495 rows) | | | |

- **DEF is the real result.** The better estimate takes 0.12 points off a 5.18-point average miss and gets 4.5 more
  close defence-against-defence calls right in every hundred, in every season, at every distance and in every
  build-week band. It keeps most of what a perfect line would give (closing line: +3.81%).
- **K passes because it does no harm, not because it helps.** A kicker's later-week number moves by 0.2 on average
  and the miss barely changes. A perfect line would only be worth +0.73% here.
- **RB/WR/TE: wiring it would change almost nothing, and the two readings of the rule differ.** Only 2.4% of
  served RB/WR/TE later-week numbers read the estimated line at all (players with no model row: hurt, reserve,
  inactive); 531 of those 1,510 move at the 0.1 the page shows (above the registered 300, so it gets a verdict, not
  "thin"). Miss size is level, close pairs are slightly worse (inside the -1 bar), and 2024 is clearly worse.
  - This branch's `protocol.py` (rule `season-equal-r2-2026-12-24`, the registered reading: "protocol.verdict
    decides") returns **no adoption**: "2024 clearly worse (z -2.54, below -2)" blocks every path.
  - The brief's wording is "one season below z -2 is adopted with a guard; two block", and that is the owner's
    rule in force: `reports/owner_decisions.jsonl` on main, 2026-12-25, **"Adopt as written (Recommended)": "one
    season clearly worse is remembered with a guard, not a veto"**. Main's `protocol.py` (rule
    `season-guard-r3-2026-12-25`) on the same numbers returns **"adopt with guard"** (sound path, guard 2024,
    z -2.54). This branch is simply behind that change. The job's rules put an owner decision over the brief and
    the registration's wording, so the recorded result is PASS (sound, 2024 guard), with the registered reading
    (FAIL) recorded beside it.
  - **Recommendation for task 3: wire DEF and K; leave RB/WR/TE on today's estimate** unless the project manager
    says otherwise. A pass only allows wiring. Here it would buy +0.01% expected, on a startable cell of 253 rows
    whose own seasons include two below -2 (2021 z -3.31 on 24 rows, 2024 z -2.26 on 45), and on these rows no
    line at all (0, 44) beats both estimates (+0.36%, z 2.19). That last point is a separate finding, not tested
    as a change here.

**How each reader was scored (stated in `score.py` before any score was read).** K and DEF with the matrix scale
that `waivers.kdef_ros_live` applies (point-in-time in the frame; the number the board serves), startable = top 12
on the served control; K rows graded when that kicker kicked for that team. RB/WR/TE = the rows whose served number
reads the line; close pairs there are every pair with at least one such row. Miss size is paired and clustered by
team-game; close pairs (control numbers within 10%, same origin, position and target week) are clustered by target
week. Nothing was tuned on these rows and no unregistered variant was run.

## Review (project manager, 26 Dec 2026)

- **Verdict: passes.** The registered primary `nested_pick_into_live_readers`, by `protocol.verdict`: DEF adopts on
  the 2-SE path; K on the sound path; RB/WR/TE on the sound path with a 2024 guard under main's `protocol.py`
  (`season-guard-r3-2026-12-25`), and not at all under this branch's older copy (`season-equal-r2-2026-12-24`).
- **Which rule decides RB/WR/TE.** The registration says this branch's `protocol.verdict` decides (FAIL). The owner's
  decisions bind over it: `reports/owner_decisions.jsonl` on main, 2026-12-24 "Equal season, veto only if clearly
  worse (Recommended)", then 2026-12-25 **"Adopt as written (Recommended)": "one season clearly worse is remembered
  with a guard, not a veto"**. The later line is the rule in force, so the recorded result is PASS (sound, 2024
  guard); the registered reading stays beside it. The pass buys nothing measurable (+0.04%, z 0.32; close pairs
  -0.50 points, z -0.89), so the recommendation is to leave `volume` off for good.
- **Reproduced.** I re-ran `score.py` on the saved frame (3 s): every number in the tables above. A fresh checker
  rebuilt lines, rows, frame and score from committed inputs in a clean clone: RB/WR/TE identical; 2021-25 identical
  at K and DEF; 2026 gained 24 DEF and 28 K rows (Week 16 actuals that arrived after the scoring run), which moves
  DEF to +2.37% (z 5.31; 2026 z 2.56; startable +3.78%, z 6.0; close pairs +4.49, z 5.77) and K to +0.16% (z 1.01;
  2026 z -0.38; close pairs +0.02, z 0.05). Same verdict and path for every reader. The tables keep the registered
  run's numbers.
- **Checker's gaps: none.** Offline gate with numpy hidden: 4,228 tests OK (89 skipped); with numpy: 4,228 OK.
  `tests.test_line_estimate` re-run here with numpy hidden: 16 OK. Two hand mutations (switch ignored; next week
  let through) each fail it.
- **Switches as they stand.** `data/line_estimate_switch.json`: K false, DEF false, volume false (new file; owner,
  26 Dec 2026, "Test K/DEF/volume (Recommended)": "wire behind an OFF switch only on a pass"). Nothing else was
  touched by this project: `data/next_week_switch.json` (all false) comes from the future-next-week commits this
  branch is stacked on; `data/blend_switch.json`, `protocol.py`, `later_weeks.py`, `index.html`, `BACKLOG.md` and
  `CLAUDE.md` have no change in this project's commits (267c8499..HEAD).
- **Open before any switch-on:** a full check (not run); the Week 12 replay had no plan steps on either side, so
  plan steps under the switch are untested; `waivers.usage_priced` reads team volume and would move with `volume`
  on (not in the frame); `data/line_estimate_params.json` must be re-exported each season (a stale file falls back
  to today's line with a page warning).
- **Steps that ran on Opus because Fable was limited:** none.

## Miss size

| Miss size (MAE gain; + = closer) | K | DEF | SKILL |
|---|---|---|---|
| Rows (served number changed) | 7,071 (5,833) | 7,914 (7,616) | 1,510 (531) |
| Control MAE -> candidate | 3.732 -> 3.726 | 5.178 -> 5.057 | 4.850 -> 4.848 |
| **Pooled, six seasons equal** | **+0.15% (z 0.97, n 7,071)** | **+2.33% (z 5.2, n 7,914)** | **+0.04% (z 0.32, n 1,510)** |
| 2021 | +0.25% (z 0.46, n 1,158) | +2.16% (z 2.59, n 1,358) | -0.60% (z -1.75, n 285) |
| 2022 | +0.11% (z 0.32, n 1,250) | +2.90% (z 2.87, n 1,348) | +0.45% (z 1.38, n 290) |
| 2023 | +0.24% (z 0.96, n 1,285) | +2.77% (z 2.93, n 1,366) | +0.82% (z 2.0, n 231) |
| 2024 | +0.81% (z 2.08, n 1,187) | +1.33% (z 1.01, n 1,366) | -0.60% (z -2.54, n 220) |
| 2025 | -0.33% (z -0.83, n 1,184) | +1.79% (z 1.63, n 1,362) | +0.16% (z 0.72, n 283) |
| 2026 | -0.16% (z -0.48, n 1,007) | +3.12% (z 2.33, n 1,114) | -0.08% (z -0.41, n 201) |
| **Startable** | **+0.11% (z 0.48, n 2,827)** | **+3.73% (z 5.92, n 3,220)** | **+0.01% (z 0.04, n 253)** |
| startable 2021 | +0.00% (z 0.0, n 489) | +2.07% (z 1.64, n 552) | -2.33% (z -3.31, n 24) |
| startable 2022 | -0.19% (z -0.41, n 460) | +5.50% (z 3.5, n 552) | +1.28% (z 1.49, n 48) |
| startable 2023 | +0.56% (z 1.67, n 509) | +3.43% (z 2.93, n 552) | +3.03% (z 2.31, n 44) |
| startable 2024 | +0.73% (z 1.29, n 458) | +4.00% (z 2.19, n 552) | -1.25% (z -2.26, n 45) |
| startable 2025 | -0.29% (z -0.46, n 469) | +3.52% (z 2.39, n 552) | +0.72% (z 1.13, n 70) |
| startable 2026 | -0.19% (z -0.37, n 442) | +4.08% (z 2.15, n 460) | +0.06% (z 0.12, n 22) |
| Not startable | +0.18% (z 0.94, n 4,244) | +1.28% (z 2.21, n 4,694) | -0.07% (z -0.8, n 1,257) |
| h2-3 | +0.11% (z 0.66, n 3,899) | +2.41% (z 5.21, n 4,302) | -0.11% (z -0.66, n 582) |
| h4-5 | +0.21% (z 1.17, n 3,172) | +2.24% (z 4.31, n 3,612) | +0.14% (z 0.98, n 928) |
| w3-6 | +0.32% (z 1.13, n 2,474) | +3.95% (z 4.95, n 2,754) | +0.33% (z 1.74, n 856) |
| w7-12 | +0.11% (z 0.62, n 3,705) | +1.34% (z 2.62, n 4,170) | -0.37% (z -3.52, n 572) |
| w13-15 | -0.09% (z -0.22, n 892) | +1.26% (z 1.29, n 990) | -0.66% (z -2.28, n 82) |
| SKILL: RB | | | -0.03% (z -0.24, n 665) |
| SKILL: WR | | | +0.12% (z 0.53, n 635) |
| SKILL: TE | | | +0.14% (z 0.33, n 210) |

h = weeks ahead; w = build-week band. 2026 is a part season (K and DEF to Week 16, RB/WR/TE to Week 12).

## Pick-right on close pairs

| Pick-right on close pairs (control -> candidate) | K | DEF | SKILL |
|---|---|---|---|
| **Pooled** | **51.7% -> 51.7% (+0.00, z 0.01, 54,090 pairs)** | **51.6% -> 56.1% (+4.49, z 5.76, 29,680 pairs)** | **51.1% -> 50.6% (-0.50, z -0.89, 4,784 pairs)** |
| 2021 | 51.5% -> 51.6% (+0.08, z 0.06, 6,673 pairs) | 50.9% -> 57.9% (+6.94, z 4.64, 5,151 pairs) | 51.3% -> 47.1% (-4.22, z -3.11, 888 pairs) |
| 2022 | 50.9% -> 51.2% (+0.27, z 0.24, 10,024 pairs) | 50.2% -> 54.6% (+4.36, z 1.69, 6,358 pairs) | 49.8% -> 51.0% (+1.16, z 0.74, 773 pairs) |
| 2023 | 51.6% -> 51.7% (+0.13, z 0.15, 12,645 pairs) | 51.2% -> 57.1% (+5.89, z 3.65, 5,965 pairs) | 53.8% -> 57.3% (+3.56, z 3.35, 688 pairs) |
| 2024 | 53.1% -> 53.5% (+0.43, z 0.38, 9,427 pairs) | 52.4% -> 54.3% (+1.92, z 1.28, 4,483 pairs) | 49.6% -> 46.4% (-3.20, z -1.89, 531 pairs) |
| 2025 | 52.8% -> 52.5% (-0.27, z -0.23, 7,735 pairs) | 51.9% -> 56.0% (+4.04, z 2.22, 4,081 pairs) | 50.2% -> 51.0% (+0.80, z 0.97, 1,182 pairs) |
| 2026 | 50.2% -> 49.6% (-0.63, z -0.59, 7,586 pairs) | 52.7% -> 56.5% (+3.80, z 1.73, 3,642 pairs) | 51.9% -> 50.8% (-1.11, z -0.72, 722 pairs) |
| Both startable | 52.6% -> 52.6% (+0.07, z 0.09, 11,987 pairs) | 51.3% -> 55.1% (+3.86, z 3.52, 9,772 pairs) | 52.4% -> 51.9% (-0.46, z -0.38, 1,237 pairs) |
| h2-3 | 51.8% -> 51.6% (-0.22, z -0.44, 29,883 pairs) | 51.2% -> 56.0% (+4.75, z 5.34, 16,060 pairs) | 51.7% -> 50.4% (-1.31, z -1.6, 1,831 pairs) |
| h4-5 | 51.6% -> 51.9% (+0.29, z 0.54, 24,207 pairs) | 52.0% -> 56.2% (+4.19, z 4.53, 13,620 pairs) | 50.8% -> 50.7% (-0.07, z -0.1, 2,953 pairs) |
| w3-6 | 51.1% -> 51.5% (+0.46, z 0.6, 18,911 pairs) | 51.2% -> 55.7% (+4.53, z 3.32, 8,178 pairs) | 50.9% -> 51.1% (+0.19, z 0.25, 3,159 pairs) |
| w7-12 | 52.2% -> 51.8% (-0.38, z -0.69, 28,731 pairs) | 51.9% -> 56.1% (+4.26, z 4.33, 17,372 pairs) | 50.4% -> 48.4% (-1.98, z -1.57, 1,431 pairs) |
| w13-15 | 51.2% -> 50.8% (-0.41, z None, 6,448 pairs) | 51.0% -> 57.0% (+6.03, z None, 4,130 pairs) | 58.8% -> 55.6% (-3.25, z -1.31, 194 pairs) |
| SKILL: RB | | | 52.8% -> 52.1% (-0.73, z -0.81, 1,689 pairs) |
| SKILL: WR | | | 49.8% -> 50.0% (+0.19, z 0.22, 2,661 pairs) |
| SKILL: TE | | | 50.4% -> 48.1% (-2.36, z -1.64, 434 pairs) |

"n/a"-style gaps: the w13-15 cells for K and DEF have no z because one season has too few target weeks to cluster.

## Diagnostics (never adoptable)

| Diagnostic (vs today's estimate) | Reader | MAE gain | Startable | Close pairs |
|---|---|---|---|---|
| closing_line_ceiling | K | +0.73% (z 3.23) | +0.67% (z 2.09) | +2.32 (z 4.45) |
| closing_line_ceiling | DEF | +3.81% (z 6.0) | +3.84% (z 4.4) | +8.08 (z 9.07) |
| closing_line_ceiling | SKILL | +0.07% (z 0.43) | +0.07% (z 0.17) | -0.33 (z -0.47) |
| neutral_line | K | -0.22% (z -0.87) | +0.10% (z 0.25) | -1.13 (z -1.73) |
| neutral_line | DEF | -1.57% (z -2.3) | +2.42% (z 2.74) | -3.09 (z -4.9) |
| neutral_line | SKILL | +0.36% (z 2.19) | +0.89% (z 1.65) | +1.68 (z 2.26) |
| r_pts_only | K | +0.21% (z 1.62) | +0.11% (z 0.6) | +0.23 (z 0.53) |
| r_pts_only | DEF | +1.93% (z 4.97) | +3.24% (z 5.88) | +3.34 (z 4.17) |
| r_pts_only | SKILL | +0.00% (z 0.02) | -0.15% (z -0.53) | -0.60 (z -1.23) |
| r_mkt_only | K | +0.05% (z 0.23) | +0.02% (z 0.05) | -0.27 (z -0.51) |
| r_mkt_only | DEF | +2.10% (z 3.65) | +3.50% (z 4.4) | +4.47 (z 5.57) |
| r_mkt_only | SKILL | +0.07% (z 0.47) | +0.21% (z 0.5) | -0.56 (z -0.87) |
| r_mix_only | K | +0.16% (z 0.99) | +0.09% (z 0.41) | +0.04 (z 0.09) |
| r_mix_only | DEF | +2.33% (z 5.13) | +3.69% (z 5.77) | +4.56 (z 5.95) |
| r_mix_only | SKILL | +0.04% (z 0.35) | +0.03% (z 0.08) | -0.43 (z -0.77) |
| kdef_unscaled | K | +0.19% (z 1.22) | +0.27% (z 1.15) | -0.13 (z -0.25) |
| kdef_unscaled | DEF | +2.07% (z 4.94) | +2.50% (z 4.07) | +4.66 (z 5.44) |
| skill_volume_number | all RB/WR/TE rows, pick | +0.02% (z 0.8) | +0.03% (z 0.47) | +0.33 (z 3.28) |
| skill_volume_number | all RB/WR/TE rows, cl | +0.24% (z 5.95) | +0.39% (z 4.81) | +0.70 (z 4.29) |
| skill_volume_number | all RB/WR/TE rows, neutral | +0.07% (z 1.71) | +0.05% (z 0.62) | +0.35 (z 2.81) |
| qb_later_weeks | | not run | | |

- **What a perfect line would be worth** (`closing_line_ceiling`): DEF +3.81% and 8.1 more close calls right per
  hundred; K +0.73% and 2.3; the RB/WR/TE rows that read the line, nothing measurable (+0.07%). The nested pick
  captures about 60% of the DEF ceiling on miss size (2.33 of 3.81).
- **Does today's estimate beat no line at all?** (`neutral_line`, spread 0, total 44, against today's): for DEF yes
  overall (no line is 1.57% worse, z -2.3, and loses 3.1 close calls per hundred), but among the top-12 defences no
  line is *better* than today's estimate (+2.42%, z 2.74): today's estimate overstates the best matchups. The
  nested pick beats both. For K today's estimate is worth a little (no line -0.22%, z -0.87; close pairs -1.13,
  z -1.73). For the RB/WR/TE rows no line is better than today's (+0.36%, z 2.19).
- **Which rating carries it** (`r_pts_only`, `r_mkt_only`, `r_mix_only`): for DEF the average of the two (+2.33%,
  z 5.13) equals the nested pick; scores alone +1.93%, posted lines alone +2.10%. For K scores alone is the best
  (+0.21%, z 1.62), still under 2 SE.
- **Without the matrix scale** (`kdef_unscaled`, the K/DEF model's own number): DEF +2.07% (z 4.94), K +0.19%
  (z 1.22): the same answers, so the result does not depend on the scale.
- **Team volume from a better line, before today's method averages it away** (`skill_volume_number`, the volume
  model's own later-week number on all 57,175 RB/WR/TE rows): nested pick +0.02% (z 0.8) on miss size and +0.33
  close calls per hundred (z 3.28); a perfect line +0.24% (z 5.95). So the line matters little to volume, and the
  number the board actually serves (today's method) is already 0.99% closer than the volume number (z 6.61).
- **`qb_later_weeks`: not run.** QB later weeks never read this estimate (`qb_proj.py:243`, `:409`: the posted
  line, else 0 / 44), so swapping it changes nothing. Making QB read an estimate would be a new reader.

## Wired, all switches off (task 3)

**Every switch is false** (`data/line_estimate_switch.json`: `{"K": false, "DEF": false, "volume": false}`; "a switch
changes only on the owner's word"). A switch file that is missing or unreadable is off.

- **Readers wired: K, DEF and team volume (RB/WR/TE)**, the three that passed. Volume is wired because its recorded
  result is PASS under the owner's rule in force (`reports/owner_decisions.jsonl` on main, 2026-12-25: "Adopt as
  written (Recommended)": "one season clearly worse is remembered with a guard, not a veto"); the registered
  reading on this branch's `protocol.py` is FAIL (2024 z -2.54). Wiring only allows a switch-on; **the
  recommendation stands: switch on DEF (and K, harmless) and leave volume off** (+0.01% expected, close pairs
  slightly worse, a 2024 guard).
- **One method:** `scripts/line_estimate.py` `lines(d, team, week, reader, ctx)`, called at `kdef.py`
  `KickerModel.project` (K), `DefenseModel.project` (DEF) and `model.py` `TeamModel.project` (volume). It returns
  `model.Data.lines` unless that reader's switch is on **and** the week is after next **and** no line is posted.
  `Data.lines` itself and every other caller (`matrix.py`, `qb_proj`, `trades.py` display, `start_sit`) are
  unchanged; this week and next week never change.
- **The estimate:** lines.py's nested pick for 2026 (R_mix: points rating lam 8, carry 0.55, shrink 0.9625; market
  rating lam 0.707, carry 0.45, shrink 1.0125; picked on 2016-25 line error only), ridge solved in plain Python
  (64 unknowns, twice) from this season's games and posted lines in `model.Data`. Last season's final ratings and
  game sums come from `data/line_estimate_params.json`, exported by `scripts/dev/lineest/export.py` (re-run each
  season after `lines.py run`). **It reproduces lines.py's numpy pick exactly on 2026 origins: max difference 0.0
  over 1,346 team lines** (fixture `tests/data/line_estimate_2026.json`).
- **Any doubt keeps today's line** and, with a switch on, adds a plain page warning: parameters missing, parameters
  for another season (a new season needs the export), a solve that fails, a team with under 2 games this season.
  The settings were picked on 2..5 weeks ahead; beyond 5 weeks the same formula is extrapolated (the frame graded
  +2..+5 only).
- **Tests** (`tests/test_line_estimate.py`, 16 tests, numpy hidden, in `OFFLINE_TESTS`): repo switch all off;
  off, missing or unreadable = the fixture board byte for byte as `Data.lines` makes it; a hook that ignores the
  switch fails that check (and two hand mutations, "estimate for next week too" and "switch ignored", each fail 4-5
  tests); one reader on moves only its positions' weeks after next, never this week, next week or another
  position; each doubt case; the solver; the fixture match. Offline gate with numpy hidden: 4,228 tests OK.

## What switching on would move (saved-board diff)

A live board today (Week 16) holds no week after next, so switching on changes nothing on it. The diff is a
**pre-kickoff replay of Week 12** (`build_board.py --replay 12`, owner's board) with the schedule's lines for Weeks
14+ blanked, as on a live build, and waivers built from today's rosters (both scratch-only changes, applied to
both sides). Before = the tree before the hook; off = this branch, switch off; on = every reader on.

- **Off vs before: identical** (`scripts/dev/boards.py diff`, owner's board: "identical").
- **On vs off, my roster:** only weeks 14-17 of the K and DEF move; this week and Week 13 do not; no RB/WR/TE moves
  (every one has a model row, so none reads the line).

| Player | Week | Before | After | Move |
|---|---|---|---|---|
| Buccaneers (DEF) | 14 | 9.5 | 7.4 | -2.1 |
| Buccaneers (DEF) | 17 | 7.3 | 6.7 | -0.6 |
| Buccaneers (DEF) | 16 | 8.3 | 7.9 | -0.4 |
| Buccaneers (DEF) | 15 | 9.1 | 9.0 | -0.1 |
| Jake Bates (K) | 16 | 7.43 | 7.77 | +0.34 |
| Jake Bates (K) | 17 | 7.03 | 7.28 | +0.25 |
| Jake Bates (K) | 14 | 8.33 | 8.51 | +0.18 |

- **Free agents:** the DEF rest-of-season switch list reorders: Bills 9.07 -> 8.22 a week, Steelers 8.32 -> 8.75,
  so the top switch becomes the Steelers (Bills "starter now" -> "bench" on the importance line); kickers move by
  0.0-0.2 (Zvada 8.07 -> 7.90) and their order holds.
- **Decisions:** no plan step changes (neither side has one on this replay), the best adds and the drop list are
  unchanged, and this week's K/DEF streams are unchanged (this week never moves). One suggestion's numbers move:
  "Playoff schedule hurts Buccaneers (-14%)" -> "(-11%)". Future lineups change 17 fields (the K/DEF numbers above).
  No new warning.
- **Cost:** the estimate takes about 4 ms a build (plain-Python solve, measured on 2026 origins); the replay builds
  ran 148 s (off) and 150 s (on), inside the noise.

The frame's 2026 moves (task 2) are kept below for scale: built Week 15, DEF Week 17 numbers move up to 1.9
(NO 8.1 -> 6.2, PIT 7.6 -> 9.5), K up to 0.5 (Slye 8.0 -> 7.5); RB/WR/TE rows that read the line, 2026 build weeks
3..10, up to 0.7 (Jacobs, built Week 3, Week 8: 11.8 -> 12.5).

## Cost

- **Scoring:** 3 seconds on the saved frame. The frame itself is about 90 seconds once plus 15 seconds a season.
- **The estimate at build time (task 3: about 4 ms a build in plain Python):** one ridge solve of 64 team ratings (attack
  and defence for 32 teams) per build, twice (scores, posted lines), from the nflverse schedule the build already
  caches (scores and posted lines this season before the build week, last season's final ratings as the prior). The
  research code uses numpy; the runtime (`scripts/line_estimate.py`) solves it in plain Python. No new data source
  and no Sleeper input.
- **Settings:** the candidate and settings each season uses were picked on line error in earlier seasons only; none
  was touched here. Live, 2026 uses the pick made on 2016-25 (`data/line_estimate_params.json`).

## What was not run

- `qb_later_weeks` (reason above).
- A saved-board diff on a live week after next: none exists this late in the season (task 3 used a Week 12 replay).
- `waivers.usage_priced` (the second look's usage number) reads the estimate directly but is not a served card
  number and is not in the frame.
- RB/WR/TE group A's level is the research stand-in (own_model mean fit), which sets only the top-24 rank and the
  `skill_volume_number` scale; it enters no paired difference of the primary.
- A full check (rows rebuilt from raw, live replay) has not been run; it is due before any switch-on.

## Registry

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| line_estimate_live | nested_pick_into_live_readers | primary | QUESTION. Does the nested-picked point-in-time line estimate of reports/future_next_week.md test B (scripts/dev/futurenext/lines.py; feed .cache/futurenext/lines_b.json.gz) make the board's own later-week numbers closer to the fantasy points scored, when it replaces today's estimate (model.Data.lines, scripts/model.py:226: each side's points scored and allowed over its last 8 games; (0, 44) under 2 games) for games with no posted line? FRAME. Rolling origin, seasons 2021-26, build weeks w0 = 3..15, target weeks w0+h, h = 2..5, to Week 17; every value made from facts before week w0's kickoff only; the line estimate of season Y uses the candidate and settings picked on line error in seasons before Y only (2016..Y-1), exactly as lines.py's nested pick stores them; no fantasy-point row chooses anything and no constant is tuned here. Week w0 and w0+1 are untouched (their lines are posted). Every variant on identical rows; actual = league-scoring fantasy points (the league's scoring_settings as the repo's offline harnesses read them). Six seasons weighted equally, 2026 one season among them. READERS, each scored and decided on its own. K: kdef.KickerModel.project (scripts/kdef.py:255, weeks from kdef.py:261) for the team's kicker as known at w0 (kdef.team_kickers); a row is graded when that kicker kicked for the same team in week w0+h. DEF: kdef.DefenseModel.project (scripts/kdef.py:335, weeks from kdef.py:344) for every team defence with a game in week w0+h. For K and DEF the matrix scale k of waivers.kdef_ros_live (scripts/waivers.py:2809) is the same on both sides; it is applied if the frame can make it point-in-time, else the model's own number is scored and the report says so. SKILL (RB, WR, TE): the later-week number today's method serves (model.Ctx.skill_ros_live, later_weeks.weekly, with the R1 lean as it is on main), re-made with team volume (model.TeamVolume.project, scripts/model.py:661, read by Ctx.skill_week at model.py:834) on the candidate line. Only rows whose served number reads the estimated line can change; the reader map (task 1) names them and the report gives their share of all served RB/WR/TE later-week rows. If fewer than 300 player-weeks change (derivation_protocol section 2), SKILL is reported as thin: no verdict and no wiring. CONTROL (scores exactly 0): each reader on today's estimate. CANDIDATE (the primary): the same reader, same code, with the nested pick in the estimate's place and nothing else changed. LOSSES, reported in this order: (1) miss size: MAE against actual points, weeks +2..+5, paired, clustered by team-game; (2) pick-right on close pairs (scripts/pairwise.py: same origin, position and target week, control values within 10%). Each pooled, season by season (2021..2026), by position (K, DEF, RB, WR, TE), by weeks ahead (2-3, 4-5), by build-week band (3-6, 7-12, 13-15) and for the startable subset (top 12 at K and DEF, top 24 at RB/WR/TE, ranked on the control at the origin). RULE, per reader (K, DEF, SKILL) and reported for all together: a reader passes only if (a) protocol.verdict on loss 1 (per-season paired gains, subset = the startable rows, the sound statement below, protocol.py's defaults and season handling exactly as the file stands at this commit: protocol.season_check, a season counts against the change only below z -2, 2026 like any other; the project brief's wording is 'one season below z -2 is adopted with a guard; two block', and where protocol.verdict's output differs from that wording the report quotes both and protocol.verdict decides) adopts by some path, and (b) close pairs pooled z >= -1. The path, the expected realised gain and any season guard are reported. A reader that passes may be wired behind data/line_estimate_switch.json, OFF for every reader; no switch is turned on by this test. A reader that fails or is thin keeps today's estimate. SOUND: a team rating solved from results and posted lines known before the build is a real point-in-time estimate of an unposted game's line; it missed the closing line by 1.98 implied points against today's 2.60 on seasons its settings never saw. | 2026-12-26T12:59:45 | K PASS (sound) MAE +0.15% z 0.97, startable z 0.48, close pairs +0.00 pts z 0.01; DEF PASS (2-SE) MAE +2.33% z 5.2, startable z 5.92, close pairs +4.49 pts z 5.76; SKILL PASS (sound, guard 2024 z -2.54) [registered reading on this branch's protocol.py: FAIL] MAE +0.04% z 0.32, startable z 0.04, close pairs -0.50 pts z -0.89 |
| line_estimate_live | closing_line_ceiling | diagnostic | DIAGNOSTIC, never adoptable. each reader on the real closing line of week w0+h (not point-in-time): the most a perfect line estimate could be worth to that reader. | 2026-12-26T12:59:45 | K MAE +0.73% z 3.23, startable z 2.09, close pairs +2.32 pts z 4.45; DEF MAE +3.81% z 6.0, startable z 4.4, close pairs +8.08 pts z 9.07; SKILL MAE +0.07% z 0.43, startable z 0.17, close pairs -0.33 pts z -0.47 |
| line_estimate_live | neutral_line | diagnostic | DIAGNOSTIC, never adoptable. each reader on no line at all (spread 0, total 44): whether today's estimate helps the reader in the first place. | 2026-12-26T12:59:45 | K MAE -0.22% z -0.87, startable z 0.25, close pairs -1.13 pts z -1.73; DEF MAE -1.57% z -2.3, startable z 2.74, close pairs -3.09 pts z -4.9; SKILL MAE +0.36% z 2.19, startable z 1.65, close pairs +1.68 pts z 2.26 |
| line_estimate_live | r_pts_only | diagnostic | DIAGNOSTIC, never adoptable. the ridge rating from scores alone, at its own nested settings. | 2026-12-26T12:59:45 | K MAE +0.21% z 1.62, startable z 0.6, close pairs +0.23 pts z 0.53; DEF MAE +1.93% z 4.97, startable z 5.88, close pairs +3.34 pts z 4.17; SKILL MAE +0.00% z 0.02, startable z -0.53, close pairs -0.60 pts z -1.23 |
| line_estimate_live | r_mkt_only | diagnostic | DIAGNOSTIC, never adoptable. the ridge rating from posted lines alone, at its own nested settings. | 2026-12-26T12:59:45 | K MAE +0.05% z 0.23, startable z 0.05, close pairs -0.27 pts z -0.51; DEF MAE +2.10% z 3.65, startable z 4.4, close pairs +4.47 pts z 5.57; SKILL MAE +0.07% z 0.47, startable z 0.5, close pairs -0.56 pts z -0.87 |
| line_estimate_live | r_mix_only | diagnostic | DIAGNOSTIC, never adoptable. the average of the two ratings in every season (no per-season pick of the candidate). | 2026-12-26T12:59:45 | K MAE +0.16% z 0.99, startable z 0.41, close pairs +0.04 pts z 0.09; DEF MAE +2.33% z 5.13, startable z 5.77, close pairs +4.56 pts z 5.95; SKILL MAE +0.04% z 0.35, startable z 0.08, close pairs -0.43 pts z -0.77 |
| line_estimate_live | qb_later_weeks | diagnostic | DIAGNOSTIC, never adoptable. QB later weeks (model.qb_ros through qb_proj's implied-points term, scripts/qb_proj.py:409) on the nested pick: a live reader the owner's decision does not name; reported only, never wired by this project. May be reported as not run if it does not fit the budget. | 2026-12-26T12:59:45 | not run: model.qb_ros reads qb_proj's own schedule line (qb_proj.py:243, :409: the posted line, else 0 / 44), never model.Data.lines, so the estimate cannot reach it by a swap; making QB read an estimate would be a new reader, not this test (reader map, task 1) |
| line_estimate_live | skill_volume_number | diagnostic | DIAGNOSTIC, never adoptable. RB/WR/TE: the volume model's own later-week number (Ctx.skill_ros weeks x k) on the nested pick, on every row, whether or not the board serves it: what team volume from a better line is worth before today's method averages it away. | 2026-12-26T12:59:45 | volume number x k on all 57175 RB/WR/TE rows: nested pick MAE +0.020% z 0.8, close pairs +0.33 pts z 3.28; closing line +0.240% z 5.95 |
| line_estimate_live | kdef_unscaled | diagnostic | DIAGNOSTIC, never adoptable. K and DEF without the matrix scale k (the model's own number), if the primary is scored with k; the other way round if it is scored without. | 2026-12-26T12:59:45 | K MAE +0.19% z 1.22, startable z 1.15, close pairs -0.13 pts z -0.25; DEF MAE +2.07% z 4.94, startable z 4.07, close pairs +4.66 pts z 5.44 |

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
| RB/WR/TE, all | 10,486 | 10,297 | 10,427 | 10,096 | 10,353 | 5,516 | 57,175 | 16,455 / 14,924 / 13,558 / 12,238 | all | 18,432 (top 24) |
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
  102 such cases). Group A's served number is identical under every variant by construction.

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

## Full check (26 Dec 2026)

**FULL CHECK: HOLDS.** K, DEF and RB/WR/TE team volume each hold on the registered rule, on a frame rebuilt from
raw, with the guard set expected (none, none, {2024}). No switch was turned on in this task. Registered before any
score: idea `line_estimate_on`, primary `full_check_nested_pick_into_live_readers`
(`reports/registry/line_estimate_on.jsonl`, commit c142422e, 16:37 SAST); its one result line is in the same file.
Decisions followed (`reports/owner_decisions.jsonl`): 26 Dec 2026 "Def, k and volume on" (switch on "after a full
check; volume carries a season-guard entry for 2024"); 25 Dec 2026 "Adopt as written (Recommended)" (one season
clearly worse is a guard, two block).

### Miss size and pick-right (the registered primary, re-scored)

`scripts/dev/lineest/score.py` unchanged, `scripts/protocol.py` of this branch (`protocol.RULE` =
`season-guard-r3-2026-12-25`; branch and main now give the same reading). Control = today's estimate, scores exactly
0 for every reader (`control_zero` true). Pooled = six seasons weighted equally; 2026 is one season among them.

| Reader | Rows (served number changed) | Miss size, pooled | Startable, pooled | Close pairs, pooled | Path (`protocol.verdict`) | Guard | Expected realised | Holds |
|---|---|---|---|---|---|---|---|---|
| DEF | 7,938 (7,640) | **+2.37% (z 5.31)**, 5.171 -> 5.049 | +3.78% (z 6.0, n 3,229) | **51.6% -> 56.1% (+4.49 points, z 5.77, 29,705 pairs)** | 2-SE (6 of 6 seasons) | none | +1.635% | yes |
| K | 7,099 (5,859) | **+0.16% (z 1.01)**, 3.730 -> 3.724 | +0.10% (z 0.47, n 2,829) | **51.7% -> 51.7% (+0.02, z 0.05, 54,170 pairs)** | sound | none | +0.026% | yes |
| RB/WR/TE (SKILL) | 1,510 (531) | **+0.04% (z 0.32)**, 4.850 -> 4.848 | +0.01% (z 0.04, n 253: a thin cell) | **51.1% -> 50.6% (-0.50, z -0.89, 4,785 pairs)** | sound | 2024 (z -2.54) | +0.006% | yes |

| Miss size by season (MAE gain; + = closer) | K | DEF | SKILL |
|---|---|---|---|
| 2021 | +0.25% (z 0.46, n 1,158) | +2.16% (z 2.59, n 1,358) | -0.60% (z -1.75, n 285) |
| 2022 | +0.11% (z 0.32, n 1,250) | +2.90% (z 2.87, n 1,348) | +0.45% (z 1.38, n 290) |
| 2023 | +0.24% (z 0.96, n 1,285) | +2.77% (z 2.93, n 1,366) | +0.82% (z 2.0, n 231) |
| 2024 | +0.81% (z 2.08, n 1,187) | +1.33% (z 1.01, n 1,366) | **-0.60% (z -2.54, n 220)** |
| 2025 | -0.33% (z -0.83, n 1,184) | +1.79% (z 1.63, n 1,362) | +0.16% (z 0.72, n 283) |
| 2026 | -0.12% (z -0.38, n 1,035) | +3.41% (z 2.56, n 1,138) | -0.08% (z -0.41, n 201) |
| Startable 2021 / 22 / 23 | 0.00 / -0.19 / +0.56% (z 0.0 / -0.41 / 1.67) | +2.07 / +5.50 / +3.43% (z 1.64 / 3.5 / 2.93) | -2.33 / +1.28 / +3.03% (z -3.31 / 1.49 / 2.31; n 24 / 48 / 44) |
| Startable 2024 / 25 / 26 | +0.73 / -0.29 / -0.21% (z 1.29 / -0.46 / -0.4) | +4.00 / +3.52 / +4.36% (z 2.19 / 2.39 / 2.32) | -1.25 / +0.72 / +0.06% (z -2.26 / 1.13 / 0.12; n 45 / 70 / 22) |

| Pick-right on close pairs by season (control -> candidate) | K | DEF | SKILL |
|---|---|---|---|
| 2021 | +0.08 (z 0.06, 6,673 pairs) | +6.94 (z 4.64, 5,151) | **-4.22 (z -3.11, 888)** |
| 2022 | +0.27 (z 0.24, 10,024) | +4.36 (z 1.69, 6,358) | +1.16 (z 0.74, 773) |
| 2023 | +0.13 (z 0.15, 12,645) | +5.89 (z 3.65, 5,965) | +3.56 (z 3.35, 688) |
| 2024 | +0.43 (z 0.38, 9,427) | +1.92 (z 1.28, 4,483) | -3.20 (z -1.89, 531) |
| 2025 | -0.27 (z -0.23, 7,735) | +4.04 (z 2.22, 4,081) | +0.80 (z 0.97, 1,182) |
| 2026 | -0.50 (z -0.48, 7,666) | +3.80 (z 1.75, 3,667) | -1.11 (z -0.72, 723) |
| Both startable, pooled | +0.07 (z 0.09, 11,987) | +3.88 (z 3.54, 9,782) | -0.46 (z -0.38, 1,238) |

- **The registered rule, per reader.** (a) `protocol.verdict` adopts: DEF 2-SE, K sound, SKILL sound with one
  season below z -2 (2024), which the owner's rule turns into a guard. (b) Close pairs pooled z >= -1: DEF 5.77,
  K 0.05, SKILL -0.89. (c) Guard set as expected: none, none, {2024}. SKILL has 531 changed player-weeks (bar 300).
  The control scores exactly 0. Every frame reader rebuilt. No adopting path changed from the first run.
- **What the numbers say, plainly.** DEF is a clear win on both measures in every season. K is level (no measurable
  gain, no harm). RB/WR/TE volume is level on miss size and slightly worse on close pairs, 0.11 inside the bar
  (z -0.89 against -1); it buys nothing measurable (+0.006% expected) and carries the 2024 guard. Two things the
  rule does not read, shown so they are not hidden: the SKILL close pairs of 2021 (z -3.11) and its startable rows
  of 2021 (z -3.31 on 24 rows) and 2024 (z -2.26 on 45 rows); the season check reads all-row miss size by season,
  where only 2024 is below -2.
- **`score.py` also prints the first registration's diagnostics** (closing line, neutral line, each rating alone).
  They are that scorer's fixed output, not new variants; none is recorded under `line_estimate_on` and none can
  adopt.

### Rebuilt from raw against the saved frame

The saved files were moved aside first (`.cache/lineest/saved_r1/`, `.cache/futurenext/lines_b.saved_r1.json.gz`)
and compared only after the score was written. Rebuild: `lines.py run`, `frame.py rows`, `frame.py run 2021 ... 2026`,
`frame.py summary` (about 5 minutes in all; every check in the summary is 0.0: today's estimate against lines.py's
e0 on every team-week, volume against the rows).

| | First run (saved frame) | Checker's clean rebuild | This rebuild |
|---|---|---|---|
| DEF | +2.33% (z 5.2), 2-SE, 7,914 rows | +2.37% (z 5.31) | +2.37% (z 5.31), 2-SE, 7,938 rows (+24) |
| K | +0.15% (z 0.97), sound, 7,071 rows | +0.16% (z 1.01) | +0.16% (z 1.01), sound, 7,099 rows (+28) |
| SKILL | +0.04% (z 0.32), 2024 z -2.54, sound + guard, 1,510 rows | identical | identical: 1,510 rows, 531 changed |
| Close pairs | DEF +4.49 (z 5.76); K 0.00 (z 0.01); SKILL -0.50 (z -0.89) | DEF +4.49 (z 5.77); K +0.02 (z 0.05) | DEF +4.49 (z 5.77); K +0.02 (z 0.05); SKILL -0.50 (z -0.89) |

- **2021-25: every frame file identical** to the saved one (rows and lines, all four readers).
- **2026 differs only by games played since the first run.** K and DEF: Week 16 rows are now graded (+28 K, +24 DEF
  graded rows) and 16 new rows each for the Week 17 games already played; on rows both frames hold, the control
  and the nested pick are unchanged (only the closing-line diagnostic moved, 53 K and 44 DEF values). 2026 moves
  from z 2.33 to 2.56 at DEF and from -0.48 to -0.38 at K. SKILL: no line-reading value moved; 128 group A rows
  (which read no line and enter no paired difference) show a different served number from today's refit.
- This rebuild equals the checker's clean rebuild to the last digit shown.

### Live replay, switch on against off (descriptive; decides nothing)

Pre-kickoff replays of Weeks 12, 13 and 14 of 2026, owner's board, full builds, network blocked, each side on its
own copy of the tree and of the cache. Same two scratch-only changes as the first diff, on both sides: posted
lines for weeks after next blanked (as a live build sees them), waivers built from today's rosters. On = a scratch
switch file with K, DEF and volume true; the repo's switch file is untouched. **No reader raised; no fallback
warning** (the estimate was built each time, kind R_mix, 0 warnings from `line_estimate`; the page warnings are
the same three on both sides: RB, WR and TE "use the earlier model this build", the replay's own, unrelated).
The estimate answered 2,207 / 1,719 / 1,146 calls (K 100 / 75 / 50, DEF 78 / 60 / 42, volume 2,029 / 1,584 / 1,054).

| | Week 12 (weeks 14-17 move) | Week 13 (15-17) | Week 14 (16-17) |
|---|---|---|---|
| Board fields changed (of ~28,000) | 1,236 | 1,159 | 1,470 |
| This week and next week, any player | none | none | none |
| My RB/WR/TE/QB rest of season | none | none | none |
| My K (Bates) | W14 8.33 -> 8.51, W16 7.43 -> 7.77, W17 7.03 -> 7.28; value 7.95 -> 8.08 | W16 7.52 -> 7.70; value 7.85 -> 7.88 | W16 7.53 -> 7.71; value 7.83 -> 7.88 |
| My DEF (Buccaneers) | W14 9.5 -> 7.4, W15 9.1 -> 9.0, W16 8.3 -> 7.9, W17 7.3 -> 6.7; value 8.88 -> 8.35 | W15 9.2 -> 9.1, W16 8.5 -> 7.9, W17 6.8 -> 6.6; value 8.44 -> 8.26 | W16 10.1 -> 8.2, W17 7.6 -> 7.2; value 8.72 -> 8.15 |
| Free-agent K listed: rest of season moved | 6 of 7, mean 0.11 (Santos 7.21 -> 7.39) | 6 of 7, mean 0.05 (Zvada 8.10 -> 7.93) | 7 of 8, mean 0.12 (Slye 7.84 -> 7.58) |
| Free-agent DEF listed: rest of season moved | 6 of 6, mean 0.61 (Patriots 6.87 -> 8.12, Bills 9.07 -> 8.22) | 5 of 5, mean 0.62 (Eagles 7.72 -> 8.72, Commanders 8.04 -> 7.24) | 6 of 6, mean 0.50 (Eagles 5.72 -> 6.70, Browns 9.57 -> 8.75) |
| K/DEF streams (this week) | same order, same numbers | same | same |
| K rest-of-season switch list | same order | Santos in, Boswell out | Dicker passes Zvada; Santos in, Slye out |
| DEF rest-of-season switch list | Steelers pass Bills; Patriots, Eagles in | Eagles up to 2nd; Ravens in | **Steelers pass Browns**; Falcons, Patriots in |
| Plan steps | none, both sides | none, both sides | none, both sides |
| Plan, other lines | identical | on adds "Switch to Steelers not claimed ... Worth under $1" | considered switch **Browns (+2.2) -> Steelers (+0.8)**, both "Worth under $1 · no claim" |
| K/DEF cards | same | DEF: "no free agent is clearly better" -> "switching to Steelers isn't worth a claim" | DEF: "switching to Browns ..." -> "switching to Steelers isn't worth a claim" |
| Bids | same ($0) | none | none |
| Best adds, drop list, held | same (Rodriguez; Strange, Etienne) | same (0 adds; 3 drops) | same (0 adds; 3 drops) |
| Suggestions | "Playoff schedule hurts Buccaneers (-14%)" -> "(-11%)" | "Playoff schedule hurts Bates (-8%)" -> "hurts Buccaneers (-11%)" | same |
| Future lineups | same starters; totals W14 110.9 -> 109.0, W17 111.9 -> 111.6 | same starters; W16 114.1 -> 113.7 | same starters; W16 119.5 -> 117.8 |

- Week 12 reproduces the first diff number for number (Bates, Buccaneers, Bills 9.07 -> 8.22, Steelers 8.32 -> 8.75,
  "-14%" -> "-11%").
- **Why no plan step: my FAAB today is $0**, and the replay's waivers come from today's rosters, so every move is
  "worth under $1 · no claim" on all three weeks, either side. On the method as written, **plan steps stay
  untested.**
- **One extra pair, a third scratch change (my FAAB put back to $250, both sides), Week 14.** Both sides then have
  one plan step, and it differs: off **"Claim Browns for $2, drop Buccaneers"** ("Rest of season 9.6 a week vs
  8.7"), on **"Claim Steelers for $2, drop Buccaneers"** ("9.3 vs 8.2"). Same bid, same drop, different defence.
  So the switch does change a claim when one is affordable. One case proves nothing about which is right (Week 15,
  the only graded week after next: Steelers 11, Browns 4); the frame's 29,705 DEF close pairs are the evidence.
- The Week 12-14 moves are all K and DEF. No RB/WR/TE card moved because every rostered and listed one has a model
  row (group A), which reads no line.

### `waivers.usage_priced` (the second look's usage number; not in the frame)

It prices `Ctx.skill_ros(prof, wk, 1.0)`, which reads team volume, for every free-agent RB/WR/TE target with a
model row. Recorded on every call of the three replays:

| | Week 12 | Week 13 | Week 14 |
|---|---|---|---|
| Free agents priced | 172 | 148 | 160 |
| Value moved | 137 (WR 68, TE 42, RB 27) | 109 (WR 48, TE 41, RB 20) | 107 (WR 52, TE 31, RB 24) |
| Mean move, movers (points a week) | 0.047 | 0.050 | 0.053 |
| Largest move | -0.18 (Hollins 9.30 -> 9.12) | -0.19 (Lemon 8.33 -> 8.14) | -0.20 (Goedert 5.42 -> 5.22; Croskey-Merritt 13.11 -> 12.91) |
| Largest single week | 0.43 (Douglas W17 8.98 -> 8.55) | 0.45 (Fields W15 9.50 -> 9.05) | 0.53 (K. Allen W17 11.64 -> 11.11) |
| This week or next week moved | none | none | none |
| Second-look rows, off / on | 0 / 0 | 0 / 0 | 0 / 0 |

- **No second-look decision flips**: the list is empty on both sides of every replay (and of the FAAB pair), so
  there was also none to flip. The moves are at most a fifth of a point a week, so only a free agent that close to
  the second look's bar over the drop could cross it.

### Not run

- The live Week 16 board: it holds no week after next, so nothing moves on it.
- Other teams' boards: the replays are the owner's board only.
- A plan step on the method as written (FAAB $0 today); the one step seen needed the extra FAAB change.
- A graded check of plan steps or streams (the replays describe what moves, not whether it was right).
- `qb_later_weeks` (reads no estimate) and anything beyond +5 weeks (the frame grades +2..+5; the formula is
  extrapolated further out, as before).
- Nothing was tuned, and no variant other than the registered primary was scored for `line_estimate_on`.
- The switch file, `data/season_guard.json`, tests, runtime scripts and `CLAUDE.md` are unchanged: the switch-on
  (K, DEF, volume true, with the 2024 guard entry for volume) is the next task's, by the owner's decision above.
- Reproduce: `python scripts/dev/lineest/score.py` on the rebuilt frame, then
  `python scripts/dev/lineest/record_on.py` (prints the per-reader hold; `--record` appended the registry line).

## Switched on (26 Dec 2026)

**K, DEF and RB/WR/TE team volume are ON** in `data/line_estimate_switch.json` (`{"K": true, "DEF": true,
"volume": true}`), by the owner's word (`reports/owner_decisions.jsonl`, 2026-12-26: "Def, k and volume on"),
after the full check above held for all three (precondition met: "FULL CHECK: HOLDS" and the primary's result line
in `reports/registry/line_estimate_on.jsonl`). The evidence it rests on, miss size first: DEF +2.37% MAE (z 5.31,
2-SE path, expected realised +1.635%), pick-right on close pairs +4.49 points (z 5.77); K +0.16% (z 1.01, sound
path, expected realised +0.026%), close pairs +0.02 (z 0.05); volume +0.04% (z 0.32, sound path, expected realised
+0.006%), close pairs -0.50 points (z -0.89), with one season clearly worse, 2024 (z -2.54), so volume carries a
season-guard entry (owner, 25 Dec 2026: "Adopt as written (Recommended)": one season clearly worse is adopted with a
guard; two block). Nothing else in `data/` switches moved: `data/next_week_switch.json` (all false) and
`data/blend_switch.json` are untouched by this task. The note in the switch file names the owner's word, the
evidence, the guard and "a switch changes only on the owner's word".

### The guard entry

`data/season_guard.json`, fifth entry:

```
{"id": "line_estimate_volume", "label": "Later-week line estimate (RB/WR/TE)", "pos": "RB,WR,TE",
 "adopted": "2026-12-26",
 "owner": ["Def, k and volume on (owner's own answer, 26 Dec 2026)",
           "Adopt as written (Recommended) (option chosen, 25 Dec 2026)"],
 "remembers": {"season": 2024, "pair": "last-8 estimate->nested pick", "z": -2.54},
 "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"},
 "switch": {"kind": "line_estimate_reader", "remove": ["volume"]}, "seasons": {}}
```

`season_guard.load("data/season_guard.json")` returns five changes and no warning.

**Why the standard monitor and not `monitor_cases`.** `monitor_cases` is the case form: a chance against what
happened (1 played, 0 not), loss squared, with a case count (`GUARD_MIN_CASES` 6) derived by nested walk-forward on
the hurt-family cases. The volume reader's rows are points against actual fantasy points, the points form the
monitor reads (|off - actual| - |on - actual|), and a case count derived on hurt cases does not transfer; deriving a
new one would mean tuning a threshold on these same rows, which the brief forbids. The SKILL rows are few (201-290 a
season, 66-117 of them changed), but the monitor's own guards already cover thin data: no fire before the 6th
graded week, and stats.paired_diff's z is None (never a fire) with too few team-games. So: the registered monitor
(min_weeks 6, cut `protocol.SEASON_BLOCK_Z`), unchanged. Its measured false-alarm rate (7.5% a season, 3.6) was
measured on RB rows, not these; the back-test below is descriptive only.

**Applied (`season_guard.APPLIED["line_estimate_reader"]`).** True once none of `switch.remove` is on in
`data/line_estimate_switch.json`, read through `line_estimate.load_switch` (the live reader), so true only after the
owner's "off" has landed as a switch PR; false today (volume on). A reader the live code does not know (anything but
K, DEF, volume) or an empty remove list reads pending, never "switched off". The guard only tells (page and Wrap
lines); nothing in it flips the switch.

### Where its pairs come from

Neither existing route fits with a small change: the ledger route needs both numbers frozen at every build (a build
serves only one), and the arm route is a second walk-forward model file (the blend). The off and on numbers already
exist, point-in-time, in the frame this check rebuilt from raw (`scripts/dev/lineest/frame.py`). So:

- `season_guard.frame_pairs(entry, frame_rows)` (standard library; kind in `season_guard.FRAME_KINDS`): one guard
  row per RB/WR/TE frame row whose served later-week number reads the estimated line (group C, `reads_line`) and has
  an actual. off = round(vol["e0"], 1) (today's estimate, each side's last 8 games), on = round(vol["pick"], 1)
  (lines.py's nested pick), the served number exactly as `score.py` serves it; week = the target week (a row is
  graded when that week is played); cluster = the target game's team-game key.
- `scripts/dev/lineest/guard_pairs.py pairs [SEASON ...]` writes them in the guard's one pairs format
  (`reports/season_guard_arm.md`, "The pairs file"; gzip, mtime 0) to `.cache/guard/line_estimate_volume/` (the
  folder `train_weekly.guard_dir(.cache/guard, id)` names); `guard_pairs.py eval` runs `season_guard.update` (the
  one evaluator) per season.

**Back-test of the guard on the six seasons (descriptive; decides nothing).** Each season's final season-to-date z
equals the full check's SKILL season z exactly (2021 -1.75, 2022 +1.38, 2023 +2.00, 2024 -2.54, 2025 +0.72, 2026
-0.41), so the guard reads the same quantity the check scored. The monitor fires once: **2024, after Week 12** (the
8th graded week, z -2.14; the season ended at -2.54, 6.4 points more miss over 220 rows). No fire in the other five
seasons (lowest from the 6th graded week on: 2021 -1.75 at Week 17).

| Season | Rows (changed) | Graded weeks | Final z | Points (+ = estimate closer) | Fire |
|---|---|---|---|---|---|
| 2021 | 285 (94) | 13 | -1.75 | -7.7 | none |
| 2022 | 290 (95) | 13 | +1.38 | +5.6 | none |
| 2023 | 231 (92) | 13 | +2.00 | +10.1 | none |
| 2024 | 220 (67) | 13 | -2.54 | -6.4 | after Week 12 |
| 2025 | 283 (117) | 13 | +0.72 | +2.4 | none |
| 2026 | 201 (66) | 8 (to Week 12) | -0.41 | -0.8 | none |

### Files a later blend-train push would need (not pushed; blend-train not touched)

Written under `.cache/guard/line_estimate_volume/` from the frame rebuilt in the full check; on the data branch they
go to `guard/line_estimate_volume/`:

| Path on the data branch | Bytes | Holds |
|---|---|---|
| `guard/line_estimate_volume/pairs_2021.json.gz` | 2,025 | 285 guard rows of 2021 (week, team-game, off, on, actual) + player keys |
| `guard/line_estimate_volume/pairs_2022.json.gz` | 2,172 | 290 rows of 2022 |
| `guard/line_estimate_volume/pairs_2023.json.gz` | 1,938 | 231 rows of 2023 |
| `guard/line_estimate_volume/pairs_2024.json.gz` | 1,694 | 220 rows of 2024, the remembered season (the comparison) |
| `guard/line_estimate_volume/pairs_2025.json.gz` | 2,278 | 283 rows of 2025 |
| `guard/line_estimate_volume/pairs_2026.json.gz` | 1,565 | 201 rows of 2026, target weeks 5-12 graded in the frame |

Each file: `{"version": 1, "id": "line_estimate_volume", "pos": "RB,WR,TE", "season", "through_week", "arms": {"off":
"e0", "on": "pick"}, "rows": [[week, team_game, off, on, actual], ...], "keys": [gsis id, ...]}`. Only
`pairs_2024.json.gz` is needed to compare a new season with the remembered one; the others are the back-test above.
None is read by a build today.

### What the weekly job still needs (for the project manager's backlog; BACKLOG.md not edited)

Until these land, the entry loads cleanly, has no season, and its Wrap and page lines are silent (no season graded
yet): the guard watches nothing in 2027 yet.

1. **A frame step in the Tuesday job** (`train_blend.yml`, the numpy job; `train_weekly.py`): for the current season,
   `scripts/dev/futurenext/lines.py run` (the line feed), `scripts/dev/lineest/frame.py rows` and `run <season>`
   (about 90 s plus 15 s a season, plus the line feed; a few minutes a run, not timed on a runner), then
   `guard_pairs.py pairs <season>`, the pairs file committed to `guard/line_estimate_volume/` with the exports, only
   from `main`, only after every step passes.
2. **A state writer for the frame kind:** `train_weekly.guard_change` refuses every switch kind but
   `share_split_pos` (only RB's arm is wired), so the frame kind needs its own branch that runs
   `season_guard.update(entry, season, pairs)` and writes the season into the weekly state
   (`guard/season_guard_state.json`, taken by CI into `.cache/season_guard.json`; `load_merged` already merges a
   held id of any kind), keeping a flag for the season (`keep_flag`).
3. **The frame's actuals for the new season:** `frame.py` grades against the row store (and nflverse for K/DEF);
   the new season's rows must be in it by Tuesday (they are for the blend's training today).
4. **Each new season:** `data/line_estimate_params.json` re-exported (`scripts/dev/lineest/export.py` after
   `lines.py run`); without it every reader falls back to today's line with a page warning (the live reader, not the
   guard).

### Tests and mutations

- `tests/test_line_estimate.py` (19 tests): the shipped switch reads true for all three readers and its note names
  the owner's word and the guard; with the shipped switch, K, DEF and RB/WR/TE weeks after next with no posted line
  read the estimate while this week, next week, this week's number and range, QBs and the page warnings never move;
  stale (last season's) or missing `data/line_estimate_params.json` gives today's line exactly with a page warning;
  flipping any one reader to false restores today's numbers exactly at its positions (and all off = the old board
  byte for byte); posted lines never change (the Hook test).
- `tests/test_season_guard.py` (50 tests; new class `LineEstimateGuard`): the live file loads five changes with no
  warning; the entry's remembers, rule, switch and empty seasons; applied() false while volume is on, true once it is
  false, false (pending) for an unknown reader, an empty remove list or an unknown switch kind; off reads "switched
  off" in the Wrap and nothing on the page; an unknown rule kind is refused ("not evaluated", one warning);
  `frame_pairs` keeps only graded line-reading RB/WR/TE rows, rounds as the board does, and refuses another kind.
- **Numpy hidden** (`PYTHONPATH=.../nonp`): `tests.test_line_estimate tests.test_season_guard
  tests.test_season_guard_tell tests.test_guard_arm`: 151 tests OK; with numpy: 151 OK. The full gate was not run
  (task 3 runs it once).
- **Hand mutations, each reverted:** (1) switch ignored (`line_estimate.lines` serves the estimate whatever the
  switch): 6 failures (Off identity, K/DEF/volume only, a reader off restores today's number, Hook). (2a) the entry's
  switch kind unknown (`line_estimate_switch`): 3 failures and 1 error (live entry, applied, off words, frame pairs).
  (2b) the entry's rule kind unknown (`monitor_line`): 12 failures and 2 errors across the three guard suites (the
  file no longer loads clean).

### Local replay with the shipped switch

`build_board.py --replay 14` (owner's board, numpy hidden, output to scratch), twice: as is (posted lines for every
week, so the estimate is never needed: K 141, DEF 133, volume 2,134 calls, all today's line) and with lines after
next week blanked as a live build sees them (scratch wrapper only): the shipped switch read `{"K": true, "DEF":
true, "volume": true}`; the estimate served K 6, DEF 6 and volume 202 calls; **no line-estimate warning and no
failed section**. The page warnings were the same three on both runs (RB, WR and TE "use the earlier model this
build": the replay's blend exports are fitted after Week 14, unrelated). `data/trade_values_history.json` and
`reports/challenger_log.json` reverted (unchanged).

Not done here: CLAUDE.md and `reports/rules_detail.md` (task 3), the full gate (task 3), other teams' boards, the
blend-train push and the weekly job's frame step (above).

## Docs and gate (26 Dec 2026)

**Clause added** to CLAUDE.md, Page › Future lineups, after "this week and next week never move.": weeks after
next with no posted line, K, DEF and RB/WR/TE team volume read the estimated line, not each side's last 8 games
(`scripts/line_estimate.py`, `data/line_estimate_switch.json`: K, DEF, volume on; owner, 26 Dec 2026: "Def, k and
volume on"; this report); posted lines never change; `data/line_estimate_params.json` is re-exported each season
(stale: today's line, page warning); volume is under season guard (2024, `data/season_guard.json`). No other rule
changed. CLAUDE.md is not split in this worktree, so the edit is in CLAUDE.md itself.

**Old line archived** verbatim at the end of `reports/rules_detail.md`, "Replaced in CLAUDE.md, 26 Dec 2026
(Future lineups: before the line estimate was switched on ...)" (checked byte for byte against HEAD's line 170).

**docs_check:** 0 missing lines and tokens (CLAUDE.md 212 lines, 1,488 rule tokens).

**Tests.** The touched suites with numpy hidden (`test_line_estimate`, `test_season_guard`,
`test_season_guard_tell`, `test_guard_arm`): 151 tests, OK. The deploy gate (`gate.py --no-numpy`, 175 modules,
network blocked) first ran 4,339 tests with 3 failures, 103 skipped. All three pass with the switch read off
and fail with it on, and every number that moved came through `line_estimate.lines`: the synthetic fixture league
(fictional teams AAA–DDD) has proxy lines after next week, and the estimate replaces them (AAA Week 7: spread
10.0, total 44.0 today → 6.7, 46.4 estimated; 83 of 521 calls moved in the streams fixture, 449 of 563 in the QB
one; none with the switch off). No fault in the runtime code:
- `test_waiver_streams.DropsUseTheNoTimelineRule.test_build_values_my_out_player_on_his_own_return_curve`: "9"'s
  later weeks 7.8 → 7.1 a week from Week 7, so on the cost-ranked drop list he replaces "2" (drops `3, 2, 8` →
  `3, 8, 9`; his row 5.44); the test asserts he is not listed.
- `test_waivers_qb.QBJobsBeforeTheCut.test_many_waiver_qbs_leave_the_rb_wr_te_rows_alone` and
  `QBFilterInTheCut.test_valuable_failing_qbs_take_no_place`: the RB/WR/TE free agents' gains move (402 and 408
  0.51 → under the bar; 400 and 406 1.31 → 1.72; 20 3.17 → 3.64), so 3 rows are listed instead of 5 and the
  4-row cut the tests need no longer binds.

Fix, in the tests only: those three tests read the estimate off (`LINE_ESTIMATE_OFF`, a patch of
`line_estimate.load_switch`), since they test the return curve and the QB cut, not the lines, and
`tests.test_line_estimate` covers the switch on. Every assertion is unchanged. Gate re-run: **4,339 tests, OK,
103 skipped** (26 Dec 2026, about 17:55 SAST).

`git diff --stat` for this task: CLAUDE.md, `reports/rules_detail.md`, this report, `tests/test_waivers_qb.py`,
`tests/test_waiver_streams.py`. Switch files, `data/season_guard.json` and runtime scripts untouched.

## Review of the switch-on (project manager, 26 Dec 2026)

**Passes.** The registered primary (`line_estimate_on` / `full_check_nested_pick_into_live_readers`) holds for all
three readers under `protocol.verdict` (rule `season-guard-r3-2026-12-25`), and the numbers reproduce from this
branch's last commit with the switch on.

| Reader | Miss size (MAE), pooled | Startable | Pick-right, close pairs | Path (`protocol.verdict`) | Guard | Expected realised |
|---|---|---|---|---|---|---|
| DEF | +2.37%, z 5.31 (7,938 rows) | +3.78%, z 6.0 | +4.49 pts, z 5.77 (29,705 pairs) | 2-SE | none | +1.635% |
| K | +0.16%, z 1.01 (7,099 rows) | +0.10%, z 0.47 | +0.02 pts, z 0.05 (54,170 pairs) | sound | none | +0.026% |
| RB/WR/TE volume | +0.04%, z 0.32 (1,510 rows, 531 changed) | +0.01%, z 0.04 | −0.50 pts, z −0.89 (4,785 pairs) | sound | 2024 (z −2.54) | +0.006% |

Season by season (z, 2021..2026, 2026 one season among them): DEF 2.59/2.87/2.93/1.01/1.63/2.56; K
0.46/0.32/0.96/2.08/−0.83/−0.38; volume −1.75/1.38/2.0/−2.54/0.72/−0.41. One variant was registered and run; the
other frame columns (closing line, neutral line, points-only, market-only, mix-only) are diagnostics in the scorer's
output and cannot adopt. Volume's close pairs sit 0.11 inside the −1 bar, and its 2021 close pairs alone are z −3.11
(the registered rule reads miss size by season, not close pairs): the volume reader is level, kept on the owner's
word with the 2024 guard.

### The fresh checker's two gaps, both closed (one cause, one fix)

1. **The guard's pairs would be empty of any difference for the current season once the switch is on**, and
2. **the scorer did not reproduce from the committed tree** (2026 scored exactly 0 for every reader).

Cause: `frame.py` swaps `model.Data.lines` itself and runs the live K, DEF and team-volume code; since the switch
went on that code reads `line_estimate.lines`, which, for the season of `data/line_estimate_params.json` (2026),
replaced the control (each side's last 8 games) and every other variant with the nested pick. The committed
verdict and pairs were right only because the frames were built before the switch commit.

Fix: `scripts/dev/lineest/control.py` (`force_off`: every reader reads as off for the frame's own process; the
switch file is not touched). `frame.py` calls it on import, before any model code, and `LineSwap` asserts it;
`guard_pairs.py pairs` now refuses a season whose arms never differ instead of writing it. Tests
(`tests/test_line_estimate.py`, `FrameControl`, numpy-free): with the switch on the forced-off hook returns today's
line for every reader and the real switch is back afterwards; `frame.py` forces off before `kdef`/`matrix`/
`own_model` are imported and checks it; a frame built with the reader on is refused by `guard_pairs`.

Re-run from a clean copy of this tree (`git archive HEAD` plus the fix, switch on as shipped, fresh
`.cache/lineest`; `later_rows` and the line feed as the full check built them; `frame.py run 2021..2026`,
`summary`, `score.py`, `guard_pairs.py pairs` and `eval`):
- first DEF 2026 row: e0 4.7173, pick 4.8765 (the checker's leak: both 4.8765); RB/WR/TE 2026 line-reading rows
  201, off ≠ on 66 (the leak: 0);
- all 18 frame files have the same rows as the full check's, and the score is the table above to every digit
  (the only differences in `score.json` are the run time and the main-protocol cross-reading, which needs git);
- all six pairs files are byte-identical to the committed run's; the guard walk flags only 2024, after Week 12.

Gate with numpy hidden after the fix: 175 modules, **4,343 tests, OK, 103 skipped** (4 more than task 3's 4,339).

### Switches at this commit

- `data/line_estimate_switch.json`: K, DEF, volume **true** (owner, 26 Dec 2026: "Def, k and volume on"; the file is
  not on main, where a missing file reads as all off).
- `data/season_guard.json`: fifth entry `line_estimate_volume` (remembers 2024, z −2.54; standard monitor rule;
  switch kind `line_estimate_reader`, remove volume), by the same decision and 25 Dec 2026 "Adopt as written
  (Recommended)".
- `data/next_week_switch.json`: all false (brief; new on this branch from an earlier project, reads as off on main).
- `data/blend_switch.json`, `scripts/protocol.py`, `later_weeks.py`, `index.html`, `BACKLOG.md`: as on main.

### Still open (not blockers for the switch)

- The guard watches nothing in 2027 until the weekly job gets the four steps listed under "What the weekly job
  still needs"; the frame step there is now safe with the switch on. Nothing was pushed; blend-train not touched.
- Plan steps were not exercised by the replay as registered (my FAAB is $0); the one affordable-claim scratch pair
  did change the claim (Browns to Steelers at Week 14).
- The decision line "Def, k and volume on" is on `origin/claude/derive-constants`, not yet in this branch's or
  main's `reports/owner_decisions.jsonl`; it arrives with that branch's merge.
- No step ran on Opus. Workers' commits carry mixed attribution trailers (task 1 the session's, task 2 the
  brief's); this commit carries the session's.

## Weekly guard wiring (26 Dec 2026)

The four items under "What the weekly job still needs" are now in the Tuesday job, so `line_estimate_volume` gets
its pairs every week of 2027 and is evaluated by the same evaluator and state file as the RB arm. Nothing here
changes what a build serves; no switch, `season_guard.json`, `protocol.py` or docs file was touched; nothing pushed.

**What was added**

- `scripts/dev/train_weekly.py`, section "season guard: line estimate":
  - `guard_write`: the one state writer, taken out of `guard_eval` unchanged (season_guard.update on the entry's
    own rule, keep_flag through the earlier seasons, read-back checks, atomic pairs + `season_guard_state.json`).
    `guard_eval` (RB arm) now calls it; its tests pass unchanged.
  - `le_state` (the frame kind's state writer): the frame's SKILL rows of target weeks <= W, `guard_pairs.pairs_doc`
    (off e0, on pick; refuses no rows or arms that never differ), then `guard_write`. `guard_change` takes the kind
    and positions (default still `share_split_pos` at RB, so the RB arm is unchanged).
  - `le_setup`: a skip (one log line, never a failure) when the entry does not read, its volume reader is switched
    off (`season_guard.applied`), `protocol.CURRENT` is not the season, there is no schedule, the params are not
    this season's (the live reader then serves today's line, so there is nothing to compare) or no target week is
    graded yet (the first is Week 5).
  - `le_guard_run` (CLI `guard-line`, needs an ok run report): setup, then two child processes with
    `calibrate.LAST_WEEK` pinned to {S: W}: the line feed (`futurenext/lines.py run`) and the season's frame
    (`frame.py run S`), then `le_state`. Never raises; result in the run report under `guard_line_estimate`.
  - Yearly params: `le_params` (CLI `line-params`): a no-op unless `protocol.CURRENT` is the season and neither
    `data/line_estimate_params.json` nor the branch's copy is this season's; then the feed and
    `export.py` (params only, no fixture) write it. `save_line_params` puts it on blend-train
    (`line_estimate/line_estimate_params.json`) when it is a later season; `le_params_overlay` (CLI
    `line-params-overlay`) takes the branch's copy over the checkout's only when it reads and is a later season.
    The live fallback is unchanged and confirmed: params for another season give today's line with a page warning
    (`line_estimate.py`, `int(params.get("season", 0)) != int(d.season)`; `tests.test_line_estimate`).
  - Stores: `save_store` saves the guard files per report key (`guard` for the RB arm, `guard_line_estimate` here)
    and the params; `restore_store` restores this guard's pairs (the shared state file once).
- `scripts/dev/lineest/frame.py`: `LINEEST_GROUP_C_ONLY=1` (set by the weekly child) reads no group-A rows file
  and makes no group-A row. The guard reads group C only, made from the row store alone, so the ~10-minute
  `frame.py rows` step is not needed. Checked on 2026: the group-C rows match the committed frame field for field
  except the diagnostic `rank` (it ranks within all SKILL rows), and the pairs are identical.
- `scripts/dev/futurenext/lines.py`: `LAST` follows `protocol.CURRENT` (was 2026 hard-coded), so the feed and the
  nested pick cover the season in play. With CURRENT 2026 the feed and the nested picks are byte-identical to the
  cached ones (re-run into scratch: 92 s).
- `scripts/dev/lineest/export.py`: `export(season, out=None, fixture=True)`; the weekly job passes
  `fixture=False`.
- `.github/workflows/train_blend.yml`: the overlay of the branch's params after the stores step; two new steps
  after the RB guard, each `continue-on-error` with its own limit: "Line-estimate params (once a season)" (15 min)
  and "Season guard (line estimate, volume)" (30 min). The job limit goes from 90 to 130 minutes so the training
  plus every guard step's limit still fits before the commit step. This is a ceiling, not minutes used.
- `.github/workflows/board.yml`: step "Line-estimate params from the training branch" (continue-on-error; no
  file on the branch → the checkout's file stays); `tests.test_line_guard_wiring` added to the gate list.

**Real-data checks (local, numpy hidden for the writer)**

- `le_state` on the committed frames 2021..2026 through Week 17: pairs **byte-identical** to `guard_pairs.py
  pairs` for every season; states: 2021 watch (z −1.75), 2022 watch (1.38), 2023 watch (2.00), **2024 flag after
  Week 12 (z −2.54, 220 rows)**, 2025 watch (0.72), 2026 watch (−0.41). This matches the guard walk in the review.
- `le_setup(2026, 16)`: ready. `le_setup(2027, 6)` today: skip ("protocol.CURRENT is 2026"). `line-params
  --season 2026`: "up to date: params for 2026". `line-params-overlay data/line_estimate_params.json`: kept.
- Group-C-only frame for 2026 written to scratch: 67 s locally, pairs identical (above).

**Files a later blend-train push would hold** (written by the job itself from main; not pushed here):
`guard/line_estimate_volume/pairs_<season>.json.gz`, the line-estimate entry inside
`guard/season_guard_state.json`, and once a season `line_estimate/line_estimate_params.json`. No one-off seed file
is needed: unlike the RB arm, both arms are rebuilt from raw each week.

**Actions minutes:** locally the weekly step is about 2.7 minutes (feed 92 s, frame 67 s, pairs and state under a
second). Allowing 1.5 to 2 times that on a runner gives about 4 to 5 minutes a run. About 4.3 Tuesday runs a month
in season gives **about 20 minutes a month** (at most about 25), plus about 3 minutes once a season for the params.
A skipped run costs seconds. The total goes from about 1,650 to about 1,675 of 2,000.

**Tests:** `tests/test_line_guard_wiring.py` (22 tests, standard library, in the gate list). Touched modules (numpy hidden,
`gate.py --only` test_line_guard_wiring, test_guard_arm, test_season_guard, test_season_guard_tell,
test_train_workflow, test_line_estimate): 232 tests OK, 2 skipped. **Full gate, numpy hidden: 177 modules, 4,378
tests, OK, 103 skipped** (455 s). The tests cover:
- a synthetic 2027 where volume is clearly worse flags after its sixth graded week. The state reads back through
  `season_guard.load`, `fired` is true and `take` accepts it.
- five graded weeks stay on watch, and rows after the graded week never count.
- level volume never flags, a flag stays for the season, and other entries in the state file are kept.
- an empty frame, identical arms or a failed child: no flag, no file, no exception.
- skips without running a child when CURRENT is another season, the params are another season's, there is no
  schedule, no target week is graded or the reader is off. The CLI needs an ok run report.
- save_guard copies only on its own ok key; the params re-export runs only when no copy is this season's, and the
  overlay takes only a later, readable season.
- the workflow steps are continue-on-error, have their own limits and come before the commit; the build's overlay
  step; the feed follows CURRENT.

Hand mutations, each reverted: arms swapped in `le_state` (1 failure); state file not written in `guard_write` (1
failure, 1 error); no week cut (1 failure); setup ignores CURRENT (1 failure); earlier seasons dropped in
`guard_write` (caught by `tests.test_guard_arm`, 3 failures, the shared writer).

**Open**
- Not run on a GitHub runner. The frame's inputs (the board's data cache with the row store, nflverse files) are
  restored by the job's existing cache steps, but the first 2027 Tuesday is the first real run. A failure is
  recorded in the run report and leaves the branch's guard files alone.
- `lines.py run` keeps its research assertion that the pooled optimum is off the grid edge. If a new season's data
  ever moves an optimum to the edge, the feed step fails, and that week has no pairs and no params (recorded, never
  failing the job).
- The first guard pairs come from the Tuesday after Week 5 is graded. The params arrive from graded Week 2, the
  first week the job fits, which is before any team has the 2 games the estimate needs.
