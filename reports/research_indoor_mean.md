# Indoor mean lift: task T1, the served mean by roof and role, and the gate

T1 and T2 are research only and changed nothing live; T3 wired the primary behind a new switch, OFF (section below). Script `scripts/research_indoor_mean.py measure` (`--ledger --record`), gate file `reports/runs/indoor-mean/t1-gate.json`, registry `reports/registry/indoor_mean.jsonl` (`mean_gate`). Pre-registration: commit ed0c51e9, before any measurement on the served mean.

## Project manager's review (26 Dec 2026): inconclusive; keep the switch off

**Miss size and pick-right first.** Pick-right on close pairs is exactly unchanged in every form (0 changed picks of 433,430 pairs, 57.24%): only the mean moves, and the ranking number is the median. Miss size of the mean does not improve: the registered primary moves indoor-RB mean MAE 4.7342 to 4.7360 and RMSE 6.8031 to 6.8032 (all rows 4.2364 to 4.2366, RMSE 6.0083 unchanged); the form the live layer runs moves dome-RB MAE 4.7829 to 4.7852 and RMSE 6.7280 to 6.7284.

**The registered primary's verdict (`protocol.verdict`, season check):** `indoor_mean_mult` = **adopt, sound path**, with no measured gain: pooled −0.0001 squared points on 36.1 (z −0.04), indoor-RB rows z −0.12, seasons 2021-26 z −0.91, −1.48, −1.28, −0.90, +0.38, +0.73 (2026 one season among six; none below −2, no guard). Companion: win-odds Brier 0.2278 in both arms, z +0.95. Every variant is in the T2 table below (k600, k0, per_role, all_skill, lead_only, dome_only, additive, flat_all_weeks, control = exactly 0), plus the one added here.

**Why the project is inconclusive, not a pass.** Two things the fresh checker raised, answered here:

1. **The wired layer is not the primary that passed (open; the owner's call).** The primary lifts dome and closed-roof rows (2,458). The live layer can lift fixed domes only (1,429 rows), because a retractable roof's `closed` is known only after the game. That form was not pre-registered. It is now scored and recorded as the diagnostic `live_dome_rows` (`python scripts/research_indoor_mean.py live_form --record`, `reports/runs/indoor-mean/pm-live-form.json`, registry line marked POST-HOC, never adoptable): pooled −0.0001 squared points (z −0.2), dome rows z −0.36, seasons z +0.22, −1.16, −0.95, −0.89, −0.56, +1.36. `protocol.verdict` on its registry entry: **not adopted** (only the primary can adopt). The bars alone would read "sound path" (nothing below −1 pooled or on the dome rows, no season below −2), but that is a harmless-not-helpful reading of a form chosen after the results, with a lift of 0.43% (0.04 points on a 9-point mean). The registered dome form (`dome_only`, g refitted on domes) is worse: pooled z −1.89, 2026 z −2.00. So nothing that can run before kickoff carries an adopt verdict, and none shows a gain. The switch stays **off**; the layer is inert while off (boards identical). Recommendation: do not switch on. The measured effect is the role split (lead backs about +4.8%, other backs about −4.0%, difference z +2.6), which needs its own registration with a roof known before kickoff.
2. **The scorer needed scratch files (closed for the frame; the league replay still needs its caches).** The frame (every array the scorer reads from the version 21 matrices, the walk-forward series and the champion-mean arrays) is now committed as `reports/runs/indoor-mean/frame_v21.npz` (1.4 MB, written by `research_indoor_mean.py pack`, round trip checked exact, text columns stored as text, no pickle). With the matrices absent, or with `INDOOR_MEAN_FRAME=pack`, `score`, `params` and `live_form` read the pack. Re-run from the pack with the scratch work folder pointed at a path that does not exist: `score` gave the same decision (adopt, sound, companion z 0.9545) and a byte-identical `t2-score.json`; `params` gave a byte-identical `data/indoor_mean.json` (g 0.004269, k 4,800). Rebuild path for the rest: the matrices are the weekly training job's (`scripts/dev/train_weekly.py`, `--root .cache/blend/mat`; `own_model.FIELDS_VERSION` is 21 on main), pointed to with `INDOOR_MEAN_MAT`; the champion means then come from `research_indoor_mean.py champ <POS>` (`INDOOR_MEAN_WORK`). Still outside git: `measure`'s lead-backs sanity check reads the matrices directly, and the Brier companion reads the league's cached Sleeper matchups (`sim_matchups_<season>_<week>.json`, 2023-26, `INDOOR_MEAN_SIM` or `.cache`; refetchable through `sim_fit.league_weeks`), `.cache/checkdown/sim_proj_pregame.json` and `.cache/games.csv`. Those are league and nflverse caches, which this repo does not commit.

**Switches.** `data/indoor_mean_switch.json` is new and `"on": false`, as the brief sets it ("A pass is wired OFF ... switching on is the owner's"); no line in `reports/owner_decisions.jsonl` turns it on. No existing switch file, `data/models`, `protocol.py`, CLAUDE.md, rules_detail.md, BACKLOG.md or index.html was touched. No step ran on Opus in place of Fable.

## Task T3: Wiring (26 Dec 2026), wired OFF

T2's top line passed both conditions T3 needs (`protocol.verdict` adopt on the sound path, and the win-odds companion holds, z +0.95), so the registered primary is wired as a live layer on this week's mean, behind a new switch that is **OFF**. Switching on is the owner's (22 Dec 2026: "Yes, continue with the stages. Ask me only for decisions needed"). It is built now because of the owner's 25 Dec 2026 rule: "If we found something that could improve or could be helpful, it should be implemented regardless of when it's necessary." No owner decision conflicts with the brief.

**Miss size and pick-right first.** With the switch off, nothing changes. Switched on, pick-right on close pairs stays exactly the same (0 changed picks: the ranking number is the median, and this layer never touches it). The mean's miss on lifted rows moves by about 0.000 squared points (T2: indoor RB RMSE 6.8031 to 6.8032). At the latest g, a 9-point back's mean rises 0.04 points.

### What it does
- **Factor** (`data/indoor_mean.json`, written by `python scripts/research_indoor_mean.py params`, offline, numpy): **g = +0.4269%** for the target set T = lead and other backs, which is every RB. g = n/(n+k) x (R_in/R_out - 1), clipped to ±15%. It is fitted on every graded T row in the frame (2021 to 2026 Week 15). n_in = 2,458 indoor rows and n_out = 5,509 outdoor rows; R_in 1.0161, R_out 1.0035, raw +1.26%, shrink 0.339. **k = 4,800** is the primary's nested choice for 2026 (lowest squared error on indoor T rows over 2021-25, ties to the larger k; the k table matches T2's). The minimums are 300 indoor and 600 outdoor rows. The fit serves `for_season` 2026, only for weeks after Week 15. A fit through Week 17 would serve the next season.
- **Switch** (`data/indoor_mean_switch.json`): `{"on": false}`. Only JSON true counts as on.
- **Layer** (`scripts/indoor_mean.py`, standard library: `switch_on`, `load`, `applies`, `lift`, `apply_values`). It is applied in one place, `model.indoor_mean_values`, which runs right after `blend_values` and `teammate_doubt_mix` on `ctx.matrix_values`. So the blend's mean and own_model's fallback mean both pass through it, and every sum reads the result: team totals, win odds, ranges, league odds, waivers and trades. It runs once per build on the shared Ctx (`shared(ctx, ("indoor_mean", wk))`, and a lifted value carries its g so it is never lifted twice).
  - Only `"mean"` moves. `healthy` (healthy_pts), `value` (exp_pts), `p_play`, the factors, next week (`next_values`), later weeks and the neutral game never move.
  - It applies only to a player at a T position and role whose game's schedule roof is in `live_roofs` = **dome** (a fixed dome). An outdoor, open, closed, blank or unknown roof gets no lift.
  - A kicked-off player (his team in `locked_teams`) is never lifted. His pre-kickoff number stays, from `ctx.pregame_values` or the ledger's frozen `mean_pts`.
  - **Any doubt means no lift:** the file is missing, unreadable or incomplete; g is outside the clip; the fit serves another season; or it was fitted on this week or later (point in time, so a replay of an earlier week is never lifted). While the switch is on, a plain line goes to `inp.warnings` ("Indoor mean lift off this build (...): team totals and win odds use the unlifted mean."). An exception leaves the unlifted values and says so.
- **Ledger** (`scripts/ledger.py`): when the lift applies, `p["matrix"]["indoor_mean"]` = g, and the pre-kickoff entry records `indoor_mean: g` beside `mean_pts`, so the grader can score the lifted mean apart. `display.public_board` strips `matrix`, so g never reaches a published board, and no page text changes. Note: `mean_pts` itself is a published key (it is not in `MODEL_KEYS`' strip list; `index.html` does not read it). With the switch on, its value on the public JSON is the lifted mean, as it already is for every other mean change.

### The roof known before kickoff (T2's warning, applied)
nflverse fills a retractable roof's `closed` only as played (blank before kickoff), so the live layer lifts **fixed domes only**. That is the registered primary's g applied to the subset of its rows known before kickoff. It is not the `dome_only` diagnostic: that diagnostic also refits g on domes alone, which scored pooled z −1.89. On T2's own rows the primary restricted to dome rows scores gain −0.0046 squared points (SE 0.0129, z −0.36, 1,429 rows), inside the sound bar (z ≥ −1). The closed-roof rows the live layer gives up scored +0.0036 (z +0.23, 1,029 rows). This is a judgement for the owner's switch-on. The project manager's review has since scored and recorded this form as the post-hoc, never-adoptable diagnostic `live_dome_rows` (see the review section at the top): it has no adopt verdict of its own.

### Tests
- `tests/test_indoor_mean_switch.py` (16 tests, numpy hidden, in `OFFLINE_TESTS` in `.github/workflows/board.yml`) checks:
  - the repo's switch is off and the parameters are the registered primary (T from the gate file, clip, minimums, k on the grid, g reproduced from the stored counts);
  - only JSON true counts as on;
  - lift and clip;
  - roles and roofs (outdoors, open, closed, blank, None and retractable never lifted; WR, TE, QB, K and DEF never lifted);
  - a role-split T needs the lead flag;
  - `load` refuses every doubt;
  - switch off: the same values object, byte-identical, and no parameters read;
  - switch on: only the indoor back's mean is multiplied (`healthy`, `value`, `p_play` unchanged), and the outdoor, closed, unknown-roof, WR and kicked-off players, `pregame_values` and `next_values` are untouched;
  - no double lift;
  - missing, broken or stale parameters fall back with one warning;
  - a failure never fails the board;
  - the public board has no new key;
  - the ledger records g.
- Mutation run (`scripts/dev/mutate.py`): **11 of 11 caught**: the lift applied to the median, an outdoor game lifted, the switch ignored, a kicked-off player lifted, the clip dropped, another season's fit served, a fit on this week served, the ledger dropping g, a WR lifted, next week lifted, a missing file serving with no warning.
- **Gate:** `python scripts/dev/gate.py --no-numpy --timeout 3000` ran 178 modules and 4,394 tests: OK (103 skipped), with the network blocked and numpy hidden.
- **Boards, switch off:** `scripts/dev/boards.py` built the owner's board on the 24 Dec snapshot (Week 16, clock 13:45 SAST) from the base commit 4c7a0ba3 and from this branch. Result: **1 of 1 identical** (`diff --ignore generated_at`), and `ledger_board.json` and `ledger_wide.json` are identical too. This is the only board path the layer touches with the switch off: it returns before reading anything.
- **Board, switch on** (a scratch copy of the tree; the repo stays off): one rostered RB at a fixed dome carried `matrix.indoor_mean` 0.004269 in the private ledger board, and his `mean_pts` did not move at one decimal (+0.43% of his mean). `healthy_pts` and `exp_pts` did not move. The public `board.json` has no `indoor_mean` key, and no warning was raised (Week 16 is after the fit's Week 15). The other differences in that build came from the scratch copy leaving out `reports/` (the challengers' evidence and the stream record), not from the switch.

### What switching on needs (the owner's switch-on PR)
1. Set `data/indoor_mean_switch.json` `"on": true` and flip `Files.test_switch_in_the_repo_is_off` to on.
2. Re-run `python scripts/research_indoor_mean.py params` after the weekly graded week so g and `fit.through_week` stay current. At the start of a new season the file serves nothing until a fit with `for_season` equal to that season is written (a fit through Week 17). Note that `params` reads the research frame (the v21 matrices and the walk-forward series in scratch), so a standing refresh needs those stores or a port to the weekly training job.
3. Refit the simulator and the card ranges on the lifted mean: `python scripts/sim_fit.py params`, then `python scripts/research_ranges.py prep` and `params`. Both read the mean, and this task did not refit them, as the brief required.
4. Add the grader's split on the ledger's `indoor_mean` field (lifted against unlifted rows) so the four-week full check can run.

### Proposed CLAUDE.md wording (for the chief of staff; CLAUDE.md not edited)
> **Indoor mean lift** (switch `data/indoor_mean_switch.json`, **off**; `scripts/indoor_mean.py`, `model.indoor_mean_values`, `reports/research_indoor_mean.md`): while on, this week's mean (`mean_pts`, every sum) of an RB at a fixed dome × (1 + g). g comes from `data/indoor_mean.json` (`research_indoor_mean.py params`; +0.43%, k 4,800, clip ±15%). The median, `healthy_pts`, `exp_pts`, later weeks and the page never move. Closed retractable roofs are not lifted (known only as played), and kicked-off players keep their pre-kickoff number. A missing or stale fit means no lift, with a warning. The ledger keeps `indoor_mean`. Adopted on the sound path with no measured gain (pooled z −0.04); the effect is in the role split (lead +4.8%, others −4.0%), which needs its own registration. Switching on also refits `sim_fit.py params` and `research_ranges.py`.

## Task T2: the registered multiplier scored (26 Dec 2026)

Research only; nothing live changed, nothing under `data/` touched. `scripts/research_indoor_mean.py score --record`, results `reports/runs/indoor-mean/t2-score.json`, registry `reports/registry/indoor_mean.jsonl` (ten results). Target set from the gate file: lead and other backs, which is every RB (2,458 indoor rows of 29,530 scored).

**PASS by the registered rule, and the pass is empty.** `protocol.verdict` returns **adopt, sound path** (pooled z −0.04 and indoor-RB z −0.12, both above −1; no season below −2, so no guard), and the win-odds companion holds (z +0.95, bar −1). But the lift it passes is about nothing: the multiplier is +0.1% to +0.5% of an indoor back's mean (about 0.03 points on a 9-point mean), the pooled gain is −0.0001 squared points on an error of 36.1 (0.000%), and four of six seasons are slightly negative. It passes because it does no measurable harm, not because it helps.

- **Why it is empty:** the gate opened on two cells with opposite signs. One multiplier for every RB averages them away, and the nested choice of the shrink took the largest grid value (4,800) in every season from 2022: the data asks for the lift to be shrunk to nothing.
- **The signal is by role, and that form cannot adopt here:** lead backs' own optimum is +4.8% (interval +0.4% to +8.9%), other backs' −4.0% (−9.1% to +0.9%); they differ at z +2.6. The diagnostic `per_role` gains +0.0027 squared points (z +0.3) and `lead_only` +0.0089 (z +1.1): the right direction, not past noise. An adoptable role form is a new idea with its own registration.
- **What can be wired before kickoff fails:** a retractable roof's `closed` is only known as played (the nine unplayed 2026 games at retractable stadiums have a blank roof in the schedule; `features.game_weather(game, live=True)` then reads the forecast, as for an outdoor game). Only fixed domes are known ahead, and `dome_only` is worse: pooled z −1.89, dome rows z −1.79, 2026 z −2.00. So T3 would be wiring a lift of under half a percent that, in the only form known before kickoff, scores below the sound bar.
- **For the project manager:** the registered conditions for T3 are met as written. Before T3 runs, weigh that the pass carries no gain, that its as-played roof is not known live, and that the measured effect sits in the role split the primary does not have.

### Miss size and pick-right (first, per the owner)

| Rows | Mean MAE before | after | Mean RMSE before | after | Mean leftover before | after |
|---|---|---|---|---|---|---|
| Indoor RB rows (2,458) | 4.7342 | 4.7360 | 6.8031 | 6.8032 | +0.1376 | +0.1267 |
| All RB/WR/TE rows (29,530) | 4.2364 | 4.2366 | 6.0083 | 6.0083 | -0.0009 | -0.0018 |

- **Pick-right on close pairs is exactly unchanged: 0 changed picks.** The ranking number is the median, which no variant moves: 57.24% right on 433,430 close pairs (same week and position, medians within 2 points); 58.18% on the 36,605 pairs with an indoor back.
- The mean's absolute miss is a hair worse on indoor backs (4.7342 to 4.7360): a lift raises the mean further above the median, and absolute error is the median's measure, not the mean's. The squared error, the mean's measure, is level (RMSE 6.8031 to 6.8032).

### Verdict: the primary, season by season (2026 is one season among six, through Week 15)

Gain = control squared error minus lifted squared error per row, on every RB/WR/TE row with a known roof (+ = the lift is better); SEs clustered by team-game.

| Season | Rows | Gain (squared points) | SE | z | k used | g, first to last week |
|---|---|---|---|---|---|---|
| 2021 | 5082 | -0.00048 | 0.00052 | -0.91 | 600 | +0.00% to +0.09% |
| 2022 | 5094 | -0.00125 | 0.00084 | -1.48 | 4800 | -0.13% to +0.22% |
| 2023 | 5101 | -0.00098 | 0.00076 | -1.28 | 4800 | +0.23% to -0.21% |
| 2024 | 5010 | -0.00097 | 0.00108 | -0.90 | 4800 | -0.18% to +0.25% |
| 2025 | 5104 | +0.00152 | 0.00398 | +0.38 | 4800 | +0.34% to +0.25% |
| 2026 | 4139 | +0.00194 | 0.00265 | +0.73 | 4800 | +0.21% to +0.45% |
| Pooled (seasons equal) | 29530 | -0.0000 | 0.0008 | -0.04 | | |
| Indoor RB rows (the subset) | 2458 | -0.00116 | 0.00999 | -0.12 | | |

- **`protocol.verdict`: adopt, path sound.** 2-SE path: pooled gain not above 2 SE (z -0.04); pooled gain under 0.5% of the error (-0.0%). Small-win path: pooled gain not above 2 SE (z -0.04). Sound path: no failing condition. Season check: no season below z −2 (`season_guard` state `none`); 4 of 6 seasons won or tied. Registry: the pre-registered primary, registered before its result.
- The lift starts in 2021 Week 17 (300 earlier indoor RB rows); 2021 used k 600 as registered.
- The nested k sits on the top edge of the registered grid in every chosen season. The grid is frozen, so it was not extended; a larger k only moves g closer to 0.

### Companion: weekly matchup win odds through the sim

`sim_fit.brier`'s method (the league's lineups, `sim.fit` on rows before the week, the live spread and `lineup_dnp_factor`, `simulate_matchup` seed 7, 5,000 draws), control means against lifted means on the same draws and the same fitted parameters, paired by matchup. Lifted: every RB row whose team played under a dome or closed roof that week (2,499 rows).

| Season | Matchups | Brier control | Brier lifted | Gain (×1e-6) | SE (×1e-6) | z | Matchups with a lifted starter |
|---|---|---|---|---|---|---|---|
| 2023 | 78 | 0.2288 | 0.2288 | +38 | 33 | +1.17 | 56 |
| 2024 | 78 | 0.2111 | 0.2111 | +23 | 14 | +1.57 | 66 |
| 2025 | 78 | 0.2418 | 0.2416 | +107 | 85 | +1.27 | 62 |
| 2026 | 66 | 0.2299 | 0.2300 | -79 | 62 | -1.27 | 49 |
| All | 300 | 0.2278 | 0.2278 | +26 | 28 | +0.95 | 233 |

- **Holds: z +0.95 against the bar of −1.** The largest move in any matchup's win chance is 0.28 points; at 5,000 draws one draw is 0.02 points, so most moves are a handful of draws.
- **Replayed:** the league's 2023, 2024 and 2025 Weeks 2-14 and 2026 Weeks 2-12 (300 matchups), from cached league matchups and the cached pre-kickoff projection file. **Not replayed:** 2021-22 (no league), Weeks 15-17 of 2023-25 (no cached matchups), 2026 Weeks 13-15 (the cached pre-kickoff file stops at Week 12).
- **A limit:** the replay's means are the Base model's walk-forward means (source `own` in the pre-kickoff file), not the Blend's served mean, because no served mean is frozen for whole weeks. The multiplier is the one measured on the served mean, applied to the replay's RB means.
- **Team-total check (the registered fallback, run as well):** 924 team-weeks with an indoor back, actual minus the sum of RB/WR/TE means +0.382 before, +0.353 after (toward 0); squared error z -0.15. Holds.

### Every variant (diagnostics can never adopt; each is recorded)

| Variant | Rows changed | Pooled gain | Pooled z | Target-rows z (rows) | Season z, 2021 to 2026 | Leftover on its rows, before to after | Team-total z | Verdict |
|---|---|---|---|---|---|---|---|---|
| additive | 2131 | -0.0009 | -0.70 | -0.77 (2458) | -1.06 -1.51 -1.54 -0.72 +0.36 +0.43 | +0.138 to +0.111 | -0.53 | diagnostic, not adoptable |
| all_skill | 8721 | +0.0012 | +0.26 | +0.21 (9095) | -0.01 -0.52 +0.89 +0.03 -0.12 +0.73 | +0.039 to -0.019 | -1.64 | diagnostic, not adoptable |
| control | 0 | +0.0000 | +0.00 | +0.00 (2458) | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.138 to +0.138 | +0.00 | control: scores exactly 0 |
| dome_only | 1119 | -0.0017 | -1.89 | -1.79 (1429) | +0.00 -0.22 -0.82 -1.07 -0.57 -2.00 | +0.086 to +0.069 | -2.21 | diagnostic, not adoptable |
| flat_all_weeks | 2069 | -0.0010 | -0.44 | -0.53 (2458) | +0.00 -1.02 -0.47 -1.86 +0.32 +1.22 | +0.138 to +0.123 | +1.12 | diagnostic, not adoptable |
| indoor_mean_mult (primary) | 2123 | -0.0000 | -0.04 | -0.12 (2458) | -0.91 -1.48 -1.28 -0.90 +0.38 +0.73 | +0.138 to +0.127 | -0.15 | adopt |
| k0 | 2123 | -0.0023 | -0.71 | -0.79 (2458) | -0.93 -1.38 -1.34 -1.05 +0.34 +0.65 | +0.138 to +0.100 | -0.82 | diagnostic, not adoptable |
| k600 | 2123 | -0.0008 | -0.36 | -0.43 (2458) | -0.91 -1.45 -1.31 -0.99 +0.35 +0.68 | +0.138 to +0.109 | -0.46 | diagnostic, not adoptable |
| lead_only | 571 | +0.0089 | +1.15 | +1.13 (871) | +0.00 +0.00 +0.18 +1.58 +0.20 +0.78 | +0.747 to +0.507 | +0.22 | diagnostic, not adoptable |
| per_role | 2123 | +0.0027 | +0.33 | +0.31 (2458) | -0.91 -1.45 -1.31 +0.58 +0.21 +0.31 | +0.138 to +0.127 | -1.37 | diagnostic, not adoptable |

- **per_role:** the two roles' earlier gaps differed by 2 SE in 42 of 99 weeks (from late 2024); before that it is k600. By the end g is about +3.4% for lead backs and −3.7% for other backs. SEs by the delta method, the two roles taken as independent.
- **dome_only:** closed-roof rows are not lifted and are in neither ratio. Its g changes sign between seasons (−0.4% to +1.0%): on fixed domes alone there is no steady all-RB gap. 2026 is at z −2.00002, a hair past the cut, so `season_check` lists it as clearly worse.
- **all_skill:** a general +0.4% to +1.4% lift on every indoor RB, WR and TE: level (z +0.3). The lift is not general.
- **k0, k600, additive, flat_all_weeks:** the same one-value lift with less shrink or another form: all slightly negative (z −0.4 to −0.7).

### The three readings of the constant (derivation protocol, section 1)

One constant g on the indoor rows of each cell, grid −10% to +15% in steps of 1% (no edge is the best). Pooled optimum = least squares on squared error; interval = 1,000 team-game resamples.

| Cell | Indoor rows | Nested pick for 2026 (2021-25) | Nested picks by season | Nested gain z | Pooled optimum | 95% interval | Plateau (within 1 SE) | Plateau centre | Control (0) inside the interval |
|---|---|---|---|---|---|---|---|---|---|
| Every RB (T) | 2458 | +2% | +0 -4 +0 +0 +2 +2 | -0.48 | +2.7% | -1.0% to +6.3% | -1% to +6% | +2.5% | yes |
| Lead backs | 871 | +4% | +0 -1 +3 +2 +5 +4 | +0.85 | +4.8% | +0.4% to +8.9% | +0% to +9% | +4.5% | no |
| Other backs | 1587 | -5% | +0 -9 -6 -8 -6 -5 | -0.30 | -4.0% | -9.1% to +0.9% | -9% to +1% | -4.0% | yes |

- **The cells differ:** lead minus other backs +8.8 points of g, SE 3.4, z +2.58 (over 2 SE), so by section 2 they would each keep their own value. The registered primary has one.
- **The registered form's own value:** k 4,800 for 2026 and g +0.45% in the latest week. It is far below the constant readings (+2% to +3% for every RB) because the registered g is the indoor ratio against the outdoor ratio (outdoor backs also run 0.4% over their mean), shrunk by n/(n+k); the constant readings are against the mean itself.
- Nested, the every-RB constant loses a little (z −0.5): its pick moves between −4% and +2% from season to season.

### Subsets of the indoor RB rows (own_views' events where the frame has the columns)

| Subset | Rows | Primary gain | z | Leftover before to after | per_role gain | z |
|---|---|---|---|---|---|---|
| QB change (q_swap or om_newqb) (thin) | 68 | +0.0938 | +1.88 | +0.531 to +0.517 | +1.0805 | +2.36 |
| closed | 1029 | +0.0036 | +0.23 | +0.210 to +0.199 | +0.0859 | +0.57 |
| dome | 1429 | -0.0046 | -0.36 | +0.086 to +0.074 | -0.0105 | -0.09 |
| lead | 871 | +0.0054 | +0.20 | +0.747 to +0.728 | +0.1698 | +0.68 |
| median 10+ | 769 | +0.0067 | +0.22 | +0.917 to +0.897 | +0.2466 | +0.88 |
| median under 10 | 1689 | -0.0047 | -1.17 | -0.217 to -0.224 | -0.0688 | -1.40 |
| other_rb | 1587 | -0.0048 | -1.10 | -0.197 to -0.203 | -0.0469 | -0.94 |
| weeks 1-6 | 638 | +0.0091 | +0.50 | +0.350 to +0.340 | +0.1100 | +0.69 |
| weeks 13+ | 890 | -0.0269 | -1.95 | -0.103 to -0.114 | -0.0151 | -0.12 |
| weeks 7-12 | 930 | +0.0165 | +0.86 | +0.222 to +0.211 | +0.0179 | +0.10 |

- The frame carries the QB-change and returner columns only; teammate-out and new-team are not in it. No indoor back is flagged a returner (`om_ret`), so that row is absent.
- Weeks 13 on: the primary is worse at z −1.9 on 890 rows (the leftover there is already negative, −0.10, and a positive lift widens it).

### Card range

Share of indoor RB rows inside the card's p10-p90 (`sim.published_range` on the mean, the served median as the shown number, expected to play; `data/range_params.json` read only).

| | Inside | Below p10 | Above p90 | Average width |
|---|---|---|---|---|
| Before | 81.57% | 8.30% | 10.13% | 13.94 |
| Primary | 81.61% | 8.30% | 10.09% | 13.95 |
| per_role (diagnostic) | 81.24% | 8.22% | 10.54% | 13.93 |

No visible change: 81.57% to 81.61% inside.

### Point in time: what the live build knows about the roof

- **Fixed domes are known ahead** (the schedule lists `dome` for unplayed games: 8 of the 2026 games still to play). **A retractable roof is not:** the 9 unplayed 2026 games at retractable stadiums have a blank roof; history shows them closed in 207 of 250 games (83%) since 2021.
- `features.game_weather(game, live=True)` returns source `dome` only when the roof field already says dome or closed; with a blank roof it takes the forecast, like an outdoor game. Read from the code and the cached schedule; no live call was made.
- So the scored primary used the as-played roof for 1,029 of its 2,458 rows (closed). The form known before kickoff is `dome_only`, and it is the worst variant here (pooled z −1.89, 2026 z −2.00). Treating a retractable stadium as indoor by default is not a registered variant.

### Owner decisions followed (T2)

- 23 Dec 2026, "We want to be correct as frequently as possible": miss size and pick-right lead; pick-right is exactly unchanged.
- 24 Dec 2026, "2026 should not be the final call every time" and "Equal season, veto only if clearly worse (Recommended)"; 25 Dec 2026, "Keep seasons equal (Recommended)" and "Adopt as written (Recommended)": `protocol.verdict` with the season check, seasons equal, 2026 one of six; no season is below −2 for the primary, so no guard entry.
- 22 Dec 2026, "Yes, continue with the stages. Ask me only for decisions needed": no switch was created or touched; a switch-on is the owner's.
- 25 Dec 2026, "If we found something that could improve or could be helpful, it should be implemented regardless of when it's necessary.": the rule's pass is reported as a pass; whether a lift with no measured gain counts as "could improve" is for the project manager and the owner.
- No decision in `reports/owner_decisions.jsonl` (79 lines; the worktree copy and origin/main are identical) conflicts with the brief.

---

## T1 result

**The gate is open: two role cells pass, with opposite signs. Not stopped at the gate.**

- **Lead backs indoors score more than their mean says:** +0.93 points given the mean (z +2.57, 871 indoor rows, 5 of 6 seasons positive). Raw: indoor lead backs score 5.1% over the sum of their means (leftover +0.75, z +2.4); outdoors 0.8% under (−0.11).
- **Other backs indoors score less than their mean says:** −0.31 points given the mean (z −2.03, 1,587 indoor rows, 5 of 6 seasons negative). Raw: indoors 3.7% under their means (−0.20, z −1.6); outdoors 2.0% over (+0.11, z +1.2). This cell clears the bar by 0.03 of a z.
- **WR, TE, all RB and all three together are closed** (|z| 0.7 to 1.0).
- **Target set T = lead backs and other backs** (the registered rule: the union of the open role cells), which is every RB.

**What the next task must know.** The registered primary applies **one** multiplier to all of T. On all RBs the indoor gap is small (+0.11 points, z +0.72; ratio indoors 1.016 against 1.004 outdoors, about +1.3%), because the two open cells pull in opposite directions (lead about +6%, other backs about −6% in ratio terms). So the primary as registered is expected to move the mean by about 1% for every indoor RB, which helps lead backs a little and hurts the others a little. The role-specific form is the registered diagnostic `per_role`, which can never adopt; making it adoptable would be a new idea with a new name and its own registration. T1 changes neither: the rule and the primary stand as registered.

**How much to trust it.** Six cells were tested; about 0.3 are expected past |z| 2 by chance, two were. The lead cell is the one the lead-backs report already pointed at (that was on the median number: +0.82, z +2.3; on the real mean it is +0.93, z +2.57), so it is a confirmation on the right number, not a new search. The other-RB cell was not predicted, sits at the bar, and about a third of its raw gap is the outdoor side running over. Clustering by game instead of team-game gives the same reading (lead z +2.67, other RB z −2.06). The median is level in both cells (lead: 51.7% of indoor rows finish above the median number against 50.7% outdoors), so this is a gap in the mean only; the ranking number does not move.

### Miss size of the mean, by gate cell (points; all seasons 2021-26)

| Cell | Roof | Rows | MAE of mean | RMSE of mean | Mean leftover (z) | Points / mean | Above the median number |
|---|---|---|---|---|---|---|---|
| RB+WR+TE | indoor | 9095 | 4.36 | 6.25 | +0.04 (+0.6) | 1.005 | 47.7% |
| RB+WR+TE | outdoor | 20435 | 4.18 | 5.90 | -0.02 (-0.5) | 0.997 | 47.0% |
| Lead RB (om_lead >= 0.5) | indoor | 871 | 6.93 | 9.24 | +0.75 (+2.4) | 1.051 | 51.7% |
| Lead RB (om_lead >= 0.5) | outdoor | 1938 | 6.35 | 8.15 | -0.11 (-0.6) | 0.992 | 50.7% |
| Other RB | indoor | 1587 | 3.53 | 4.99 | -0.20 (-1.6) | 0.963 | 46.0% |
| Other RB | outdoor | 3571 | 3.78 | 5.28 | +0.11 (+1.2) | 1.020 | 47.4% |
| All RB | indoor | 2458 | 4.73 | 6.80 | +0.14 (+1.0) | 1.016 | 48.0% |
| All RB | outdoor | 5509 | 4.68 | 6.44 | +0.03 (+0.3) | 1.004 | 48.6% |
| TE | indoor | 2513 | 3.21 | 4.77 | -0.02 (-0.2) | 0.997 | 43.3% |
| TE | outdoor | 5571 | 3.04 | 4.51 | +0.09 (+1.4) | 1.020 | 44.4% |
| WR | indoor | 4124 | 4.84 | 6.68 | +0.01 (+0.1) | 1.002 | 50.2% |
| WR | outdoor | 9355 | 4.56 | 6.28 | -0.11 (-1.7) | 0.986 | 47.6% |

Pick-right on close pairs is untouched by anything here: it reads the median number, which this project never moves.

### The registered gate

d = the indoor coefficient in points on [1, served mean, indoor flag] (role intercepts in the group cells), SEs clustered by team-game (season-week-team). Open = pooled |z| >= 2, 300+ indoor rows, and 4 of 6 seasons with the pooled sign.

| Cell | Indoor rows | Outdoor rows | d | SE | z | z (game clusters) | Seasons with the sign | Verdict |
|---|---|---|---|---|---|---|---|---|
| RB+WR+TE | 9095 | 20435 | +0.066 | 0.073 | +0.89 | +0.81 | 4/6 | closed |
| Lead RB (om_lead >= 0.5) | 871 | 1938 | +0.926 | 0.361 | +2.57 | +2.67 | 5/6 | **OPEN** |
| Other RB | 1587 | 3571 | -0.311 | 0.153 | -2.03 | -2.06 | 5/6 | **OPEN** |
| All RB | 2458 | 5509 | +0.114 | 0.159 | +0.72 | +0.75 | 3/6 | closed |
| TE | 2513 | 5571 | -0.097 | 0.113 | -0.86 | -0.86 | 2/6 | closed |
| WR | 4124 | 9355 | +0.128 | 0.122 | +1.04 | +0.97 | 5/6 | closed |

Target set: **lead, other_rb** (the union of the open role cells). Cells expected past |z| 2 by chance: about 0.27 of 6.

### The gate by season (d, z in brackets, indoor rows in square brackets; 2026 is one season, through Week 15)

| Cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| RB+WR+TE | +0.17 (+0.9) [1440] | -0.01 (-0.1) [1500] | +0.03 (+0.2) [1527] | -0.02 (-0.1) [1731] | +0.18 (+1.0) [1710] | +0.01 (+0.1) [1187] |
| Lead RB (om_lead >= 0.5) | +0.19 (+0.2) [136] | +1.58 (+1.8) [148] | -0.42 (-0.6) [146] | +2.10 (+2.6) [170] | +0.87 (+0.9) [158] | +1.15 (+1.1) [113] |
| Other RB | -0.21 (-0.5) [244] | -0.17 (-0.5) [293] | -0.49 (-1.6) [267] | -0.24 (-0.7) [294] | -0.68 (-1.9) [295] | +0.06 (+0.1) [194] |
| All RB | -0.07 (-0.2) [380] | +0.39 (+1.1) [441] | -0.48 (-1.5) [413] | +0.62 (+1.7) [464] | -0.15 (-0.4) [453] | +0.44 (+1.0) [307] |
| TE | +0.22 (+0.8) [388] | +0.02 (+0.1) [416] | +0.25 (+0.9) [403] | -0.75 (-2.9) [485] | +0.09 (+0.3) [476] | -0.43 (-1.4) [345] |
| WR | +0.28 (+0.9) [672] | -0.31 (-1.1) [643] | +0.18 (+0.6) [711] | +0.06 (+0.2) [782] | +0.44 (+1.6) [781] | +0.04 (+0.1) [535] |

A single season of indoor lead backs is 113 to 170 rows, so every season cell there is thin (under 300); only the pooled cell is not. Lead backs: five seasons positive, 2023 negative (−0.42, z −0.6). Other backs: five negative, 2026 level (+0.06). TE 2024 is −0.75 (z −2.9) on its own, but TE pooled is level and only 2 of 6 seasons share its sign.

## Beside the gate (never a gate)

### Fixed dome against closed retractable roof; open roof against outdoors

Same regression with dome and closed as separate flags (reference: outdoors and open together); the open flag is fitted inside the outdoor rows.

| Cell | Dome d (z) [rows] | Closed d (z) [rows] | Dome − closed (z) | Open vs outdoors d (z) [rows] |
|---|---|---|---|---|
| RB+WR+TE | +0.05 (+0.6) [5337] | +0.08 (+0.8) [3758] | -0.03 (-0.3) | +0.36 (+1.8) [819] |
| Lead RB (om_lead >= 0.5) | +0.82 (+1.9) [522] | +1.09 (+2.0) [349] | -0.28 (-0.4) | +1.22 (+1.4) [80] thin |
| Other RB | -0.35 (-1.9) [907] | -0.26 (-1.2) [680] | -0.09 (-0.3) | +0.52 (+0.9) [136] thin |
| All RB | +0.06 (+0.3) [1429] | +0.18 (+0.8) [1029] | -0.12 (-0.4) | +0.79 (+1.7) [216] thin |
| TE | -0.01 (-0.0) [1467] | -0.22 (-1.6) [1046] | +0.22 (+1.2) | +0.36 (+1.1) [240] thin |
| WR | +0.07 (+0.5) [2441] | +0.21 (+1.2) [1683] | -0.13 (-0.6) | +0.12 (+0.4) [363] |

Dome and closed agree in every cell (largest difference z 1.2, at TE). For lead backs both are positive (dome +0.82, closed +1.09). Open retractable roofs lean positive in every cell (RB+WR+TE +0.36, z +1.8), but the role cells there are thin (80 to 363 rows); they stay on the outdoor side, as registered.

### Raw numbers by roof class and role

| Cell | Roof | Rows | Mean leftover (z) | Points / mean | Squared error of mean | RMSE | MAE of mean | Above the median number |
|---|---|---|---|---|---|---|---|---|
| RB+WR+TE | closed | 3758 | +0.06 (+0.6) | 1.008 | 38.2 | 6.18 | 4.22 | 48.0% |
| RB+WR+TE | dome | 5337 | +0.02 (+0.3) | 1.003 | 39.6 | 6.29 | 4.46 | 47.5% |
| RB+WR+TE | open | 819 | +0.33 (+1.7) | 1.047 | 35.6 | 5.97 | 4.30 | 50.3% |
| RB+WR+TE | outdoors | 19616 | -0.03 (-0.8) | 0.995 | 34.8 | 5.90 | 4.18 | 46.9% |
| Lead RB (om_lead >= 0.5) | closed | 349 | +0.89 (+1.7) | 1.060 | 93.6 | 9.68 | 7.02 | 52.7% |
| Lead RB (om_lead >= 0.5) | dome | 522 | +0.65 (+1.7) | 1.045 | 79.8 | 8.93 | 6.88 | 51.0% |
| Lead RB (om_lead >= 0.5) | open (thin) | 80 | +1.02 (+1.2) | 1.072 | 62.3 | 7.89 | 6.26 | 58.8% |
| Lead RB (om_lead >= 0.5) | outdoors | 1858 | -0.16 (-0.9) | 0.988 | 66.7 | 8.17 | 6.36 | 50.4% |
| Other RB | closed | 680 | -0.14 (-0.7) | 0.973 | 24.1 | 4.91 | 3.46 | 46.9% |
| Other RB | dome | 907 | -0.24 (-1.5) | 0.956 | 25.4 | 5.04 | 3.58 | 45.3% |
| Other RB | open (thin) | 136 | +0.60 (+1.1) | 1.104 | 39.6 | 6.29 | 4.46 | 50.0% |
| Other RB | outdoors | 3435 | +0.09 (+1.0) | 1.016 | 27.4 | 5.24 | 3.75 | 47.3% |
| All RB | closed | 1029 | +0.21 (+1.0) | 1.025 | 47.7 | 6.91 | 4.67 | 48.9% |
| All RB | dome | 1429 | +0.09 (+0.5) | 1.010 | 45.3 | 6.73 | 4.78 | 47.4% |
| All RB | open (thin) | 216 | +0.75 (+1.7) | 1.085 | 48.0 | 6.93 | 5.12 | 53.2% |
| All RB | outdoors | 5293 | -0.00 (-0.0) | 1.000 | 41.2 | 6.42 | 4.66 | 48.4% |
| TE | closed | 1046 | -0.14 (-1.1) | 0.969 | 18.7 | 4.32 | 2.98 | 42.5% |
| TE | dome | 1467 | +0.07 (+0.5) | 1.015 | 25.6 | 5.06 | 3.37 | 43.8% |
| TE | open (thin) | 240 | +0.43 (+1.4) | 1.097 | 21.6 | 4.65 | 3.20 | 49.2% |
| TE | outdoors | 5331 | +0.07 (+1.2) | 1.017 | 20.3 | 4.50 | 3.04 | 44.2% |
| WR | closed | 1683 | +0.09 (+0.6) | 1.011 | 44.6 | 6.68 | 4.73 | 50.8% |
| WR | dome | 2441 | -0.04 (-0.3) | 0.995 | 44.7 | 6.69 | 4.92 | 49.7% |
| WR | open | 363 | +0.00 (+0.0) | 1.001 | 37.5 | 6.13 | 4.54 | 49.3% |
| WR | outdoors | 8992 | -0.11 (-1.8) | 0.985 | 39.6 | 6.29 | 4.56 | 47.5% |

### Raw numbers by season, the four role cells (indoor against outdoor)

| Cell | Season | Indoor rows | Indoor leftover (z) | Indoor points / mean | Indoor RMSE | Indoor MAE | Indoor above median | Outdoor rows | Outdoor leftover | Outdoor points / mean | Outdoor RMSE | Outdoor MAE | Outdoor above median | Dome leftover [rows] | Closed leftover [rows] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lead RB (om_lead >= 0.5) | 2021 | 136 | +0.23 (+0.3) | 1.016 | 9.27 | 7.32 | 49.3% | 337 | +0.17 | 1.012 | 8.56 | 6.60 | 53.7% | +0.21 [84] | +0.25 [52] |
| Lead RB (om_lead >= 0.5) | 2022 | 148 | +1.03 (+1.4) | 1.073 | 9.21 | 7.17 | 51.3% | 339 | -0.47 | 0.965 | 8.03 | 6.18 | 50.7% | +1.45 [95] | +0.28 [53] |
| Lead RB (om_lead >= 0.5) | 2023 | 146 | +0.34 (+0.6) | 1.026 | 7.41 | 5.88 | 53.4% | 351 | +0.81 | 1.062 | 8.19 | 6.48 | 54.1% | +0.25 [89] | +0.49 [57] |
| Lead RB (om_lead >= 0.5) | 2024 | 170 | +1.38 (+2.0) | 1.094 | 9.23 | 6.67 | 54.1% | 319 | -0.72 | 0.950 | 7.41 | 6.14 | 48.0% | +0.74 [92] | +2.14 [78] |
| Lead RB (om_lead >= 0.5) | 2025 | 158 | +0.53 (+0.7) | 1.035 | 10.22 | 7.38 | 52.5% | 320 | -0.29 | 0.980 | 8.79 | 6.56 | 47.5% | +0.01 [89] | +1.20 [69] |
| Lead RB (om_lead >= 0.5) | 2026 | 113 | +0.87 (+0.9) | 1.056 | 9.89 | 7.30 | 47.8% | 272 | -0.28 | 0.980 | 7.79 | 6.11 | 49.6% | +1.26 [73] | +0.15 [40] |
| Other RB | 2021 | 244 | -0.28 (-0.8) | 0.955 | 5.83 | 4.32 | 46.3% | 653 | +0.01 | 1.001 | 5.96 | 4.32 | 46.2% | -0.08 [147] | -0.58 [97] |
| Other RB | 2022 | 293 | -0.32 (-1.1) | 0.936 | 5.12 | 3.68 | 43.7% | 663 | -0.15 | 0.972 | 5.20 | 3.79 | 46.6% | -0.60 [178] | +0.12 [115] |
| Other RB | 2023 | 267 | -0.62 (-2.6) | 0.865 | 3.89 | 2.78 | 42.3% | 602 | -0.16 | 0.969 | 4.75 | 3.40 | 42.7% | -0.62 [163] | -0.62 [104] |
| Other RB | 2024 | 294 | -0.09 (-0.3) | 0.981 | 4.95 | 3.38 | 44.6% | 556 | +0.15 | 1.029 | 5.04 | 3.60 | 48.4% | +0.21 [146] | -0.39 [148] |
| Other RB | 2025 | 295 | -0.02 (-0.1) | 0.996 | 4.80 | 3.48 | 49.8% | 607 | +0.66 | 1.123 | 5.54 | 3.80 | 51.6% | -0.44 [144] | +0.37 [151] |
| Other RB | 2026 | 194 | +0.25 (+0.6) | 1.042 | 5.30 | 3.63 | 50.5% | 490 | +0.18 | 1.031 | 4.96 | 3.64 | 49.4% | +0.27 [129] | +0.20 [65] |
| WR | 2021 | 672 | -0.01 (-0.0) | 0.999 | 6.67 | 5.07 | 49.4% | 1703 | -0.28 | 0.964 | 6.38 | 4.68 | 46.2% | +0.03 [416] | -0.08 [256] |
| WR | 2022 | 643 | -0.51 (-2.1) | 0.941 | 6.39 | 4.87 | 47.7% | 1597 | -0.20 | 0.974 | 6.49 | 4.71 | 45.9% | -0.24 [406] | -0.99 [237] |
| WR | 2023 | 711 | +0.20 (+0.7) | 1.025 | 7.03 | 4.83 | 50.3% | 1696 | -0.00 | 1.000 | 6.11 | 4.36 | 49.1% | +0.07 [439] | +0.40 [272] |
| WR | 2024 | 782 | +0.14 (+0.6) | 1.017 | 6.59 | 4.68 | 52.7% | 1504 | +0.07 | 1.009 | 6.52 | 4.67 | 47.8% | +0.54 [418] | -0.32 [364] |
| WR | 2025 | 781 | +0.04 (+0.2) | 1.005 | 6.49 | 4.73 | 51.0% | 1523 | -0.35 | 0.954 | 5.93 | 4.35 | 46.9% | -0.47 [416] | +0.63 [365] |
| WR | 2026 | 535 | +0.21 (+0.7) | 1.025 | 6.99 | 4.96 | 49.0% | 1332 | +0.14 | 1.019 | 6.24 | 4.62 | 50.1% | -0.23 [346] | +1.00 [189] |
| TE | 2021 | 388 | +0.10 (+0.4) | 1.020 | 4.97 | 3.47 | 41.2% | 949 | -0.12 | 0.975 | 4.60 | 3.15 | 44.7% | +0.32 [238] | -0.26 [150] |
| TE | 2022 | 416 | -0.01 (-0.0) | 0.998 | 4.93 | 3.11 | 45.4% | 995 | -0.01 | 0.998 | 4.52 | 2.99 | 41.8% | +0.07 [251] | -0.13 [165] |
| TE | 2023 | 403 | +0.33 (+1.5) | 1.071 | 4.79 | 3.35 | 48.1% | 925 | +0.09 | 1.021 | 4.26 | 2.89 | 45.5% | +0.25 [246] | +0.47 [157] |
| TE | 2024 | 485 | -0.35 (-1.6) | 0.923 | 4.58 | 3.06 | 40.6% | 900 | +0.40 | 1.091 | 4.53 | 3.10 | 46.3% | -0.12 [261] | -0.61 [224] |
| TE | 2025 | 476 | +0.16 (+0.7) | 1.034 | 4.72 | 3.05 | 45.0% | 944 | +0.07 | 1.015 | 4.68 | 3.13 | 45.1% | +0.11 [248] | +0.21 [228] |
| TE | 2026 | 345 | -0.33 (-1.3) | 0.931 | 4.62 | 3.29 | 38.6% | 858 | +0.13 | 1.030 | 4.44 | 2.99 | 43.0% | -0.19 [223] | -0.57 [122] |

Every lead-back season cell and most dome/closed season cells are thin (under 300 rows); they are shown for the sign only. Group cells (all RB, all three) by season are in the gate file.

## The frame

- **Matrices:** own_model FIELDS_VERSION 21, read in place: `/tmp/claude-0/s/411218860976/scratchpad/wrcarry_on/arms/WRC21/.cache/blend/mat` (`mat_RB.npz`, `mat_WR.npz`, `mat_TE.npz`).
- **Walk-forward series:** `git show ca55a27d:wf/<POS>.json.gz` (origin/blend-train, "Blend exports as of 2026 week 16"; inputs.fields 21 at all three), copied to scratch.
- **Champion mean:** the series carries no champion-mean series and no `champ_mean_<pos>.npy` exists on this machine, so it was computed: `champcheck.champ_mean`'s method (own_model's ridge fit, QB layer kept, no median pass, weekly walk-forward) on the version 21 matrices, arrays kept in scratch only. No row lacks it.
- **Served mean:** `blend_model.from_members`: v = the rank recipe's unshifted value where it differs from the rank-free one, else the rank-free one; mean = max(v + champion mean − champion median, 0), leaned to the champion mean by `lean_weight_for` (the same weights as the served median's lean).
- **Not rebuilt:** triggered recency (a live layer on both numbers) and the live export of each week. The high-line and back-out lifts touch the median only.
- **Roof:** nflverse `roof` from `.cache/games.csv`; indoor = dome or closed, outdoor = outdoors or open; no frame row has a blank roof.
- **Rows:** 2021 Week 2 on (the series has no Week 1), 2026 through Week 15.

| Position | Served rows | No champion mean | Unknown roof | Rows used | Median MAE | Mean MAE | Mean RMSE | Mean leftover | Points / mean | Sq. error: served mean | Sq. error: Base mean | Average lean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RB | 7967 | 0 | 0 | 7967 | 4.4476 | 4.6985 | 6.5533 | +0.063 | 1.0074 | 42.95 | 42.92 | 0.31 |
| TE | 8084 | 0 | 0 | 8084 | 2.9371 | 3.0946 | 4.5908 | +0.056 | 1.0126 | 21.08 | 21.48 | 0.09 |
| WR | 13479 | 0 | 0 | 13479 | 4.4535 | 4.6481 | 6.4081 | -0.073 | 0.9907 | 41.06 | 42.07 | 0.34 |

Mean leftover by season: RB 2021 +0.02 2022 -0.14 2023 +0.05 2024 +0.05 2025 +0.28 2026 +0.15; TE 2021 -0.06 2022 -0.01 2023 +0.16 2024 +0.13 2025 +0.10 2026 -0.00; WR 2021 -0.20 2022 -0.29 2023 +0.06 2024 +0.09 2025 -0.22 2026 +0.16.

### Sanity (checked before any cell was read; all hold)

- **RB served-median MAE 4.4476** (band 4.40-4.50; `reports/rb_split_on.md` 4.447). The RB frame's median equals the lead-backs frame row for row.
- **The lead-backs figure reproduces:** indoor lead backs, mean leftover given the MEDIAN number +0.8153 (z +2.29, 871 rows) against the reported +0.82 (z +2.3), with that report's own regression (wind flag, game clusters).
- **WR served-median MAE 4.4535** (`reports/wr_fix.md` 4.4517, `reports/wr_carry_on.md` 4.458-4.460, each on its own arm); **TE 2.9371** (`reports/share_split_r4_rebuild.md` 2.9372).
- **The served mean's own leftover is near 0:** RB +0.063, WR -0.073, TE +0.056 points. At RB the served mean's squared error is level with the Base model's mean (42.95 against 42.92); at WR and TE it is lower.
- **Live ledger check (done):** 27 RB/WR/TE player-weeks on the private ledger (the owner's roster, 2026 Weeks 12-15, `own_model: "blend"`), frozen `mean_pts` against the rebuilt mean: correlation 0.968, mean absolute difference 0.55 points (the medians differ by 0.61, the same size: the live export and layers, not the mean's construction). The mean sits 1.46 over the median on the ledger and 1.45 in the frame. A small sample; it checks the construction, nothing more.

## Owner decisions followed

- 23 Dec 2026, "We want to be correct as frequently as possible": miss size leads the Result; pick-right cannot move here.
- 24 Dec 2026, "2026 should not be the final call every time" and "Equal season, veto only if clearly worse (Recommended)": every table shows six seasons, 2026 as one of them.
- 22 Dec 2026, "Yes, continue with the stages. Ask me only for decisions needed": nothing here asks for a decision; no switch was touched.
- No decision in `reports/owner_decisions.jsonl` (79 lines, the worktree copy and origin/main identical) conflicts with the brief.
