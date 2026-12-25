# RB share split on (owner, 25 Dec 2026): scored, shipped

**Decision: ships.** The pre-registered primary (H -> H+RB, tree seed 1) passes the ship rule fixed before any
score: `protocol.verdict` returns the **sound path** and no season 2021-26 is below z -2 (lowest 2022, z -1.16).
Seeds 2 and 3 agree (sound path on the rule, no season below -2). On points the change is level: it neither
helps nor hurts RB's served number beyond what a reseed alone does.

## Results first

- **Miss size (RB served MAE, every graded row 2021 to 2026 Week 15, 7,967 rows):** 4.4472 -> 4.4476,
  **-0.008%** (z -0.60). Seeds 2 and 3: -0.007% (z -0.55), -0.002% (z -0.14). Mean of three seeds -0.006%,
  about 0.0003 points a row.
- **Pick-right** (scripts/pairwise.py on H's top 24 RB a week): all pairs 59.38% -> 59.45% (27,324 pairs);
  close pairs (within 3 points) 54.37% -> 54.49%; rainx close calls 53.78% -> 53.95% (19,114 pairs).
- **2026 as one season among six:** +0.06% (z +2.08) on seed 1; the other five seasons are slightly worse
  (z -0.14 to -1.16), none near the -2 block.
- **Why it is in:** the share itself is predicted better (RB target share +2.79% of the share error, z 6.4;
  carries +0.80%, z 3.4; `research_share_games.md`), and the served number is not harmed (pooled, 2026 and
  targeted-rows z all >= -1). That is the sound-and-not-harmful path, as expected from arm G (-0.009%, z -0.65).
- **Seed noise for scale:** H refitted on seed 2 with no change at all moves MAE +0.009% (z +0.83), as much as
  the split does. The split's effect on points is inside a reseed's noise.

| Tree seed | Served MAE, H -> H+RB | Won/tied | Rows whose volume moved 0.05+ | First four games | Top 24 | Base member alone | Pick-right | Close pairs | Rule's path |
|---|---|---|---|---|---|---|---|---|---|
| 1 (primary) | 4.4472 -> 4.4476, **-0.008%** (z -0.60) | 1 of 6 | +0.00% (z +0.2, n 3961) | -0.04% (z -1.4, n 2285) | -0.02% (z -1.1, n 2376) | -0.01% (z -0.4) | 59.38% -> 59.45% | 54.37% -> 54.49% | **sound** |
| 2 | 4.4468 -> 4.4471, -0.007% (z -0.55) | 3 of 6 | +0.00% (z +0.3) | -0.02% (z -0.8) | -0.02% (z -1.0) | -0.01% (z -0.4) | 59.38% -> 59.38% | 54.52% -> 54.50% | sound (diagnostic) |
| 3 | 4.4470 -> 4.4471, -0.002% (z -0.14) | 3 of 6 | +0.00% (z +0.1) | +0.01% (z +0.6) | -0.01% (z -0.6) | -0.01% (z -0.4) | 59.23% -> 59.26% | 54.35% -> 54.41% | sound (diagnostic) |
| noise: H s1 -> H s2 | 4.4472 -> 4.4468, +0.009% (z +0.83) | 3 of 6 | n/a | -0.02% (z -1.0) | +0.01% (z +0.6) | +0.00% | 59.38% -> 59.47% | 54.37% -> 54.58% | (no change) |

**z by season** (2026 one season among six; a season blocks only below z -2):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | season_check |
|---|---|---|---|---|---|---|---|
| Seed 1 (primary) | -0.60 | -1.16 | -0.36 | -0.43 | -0.14 | +2.08 | none blocks |
| Seed 2 | -0.09 | -1.72 | +0.02 | +0.34 | -0.63 | +0.92 | none blocks |
| Seed 3 | +0.25 | -1.04 | -0.46 | +0.12 | -1.15 | +2.18 | none blocks |
| Noise H s1 -> s2 | -0.21 | -0.23 | +0.68 | -1.73 | +2.35 | +1.74 | none blocks |

% of the error by season, seed 1: 2021 -0.02, 2022 -0.04, 2023 -0.01, 2024 -0.01, 2025 -0.00, 2026 +0.06.

- **Verdict:** `protocol.verdict` (with `protocol.season_check`, registered primary): **sound**. The 2-SE and
  small-win paths fail (pooled z -0.60; 1 of 6 seasons won or tied). Ship rule: path and no season below z -2:
  **met**. Watch list: no.
- **Closest to the line:** seed 2's 2022 (z -1.72) and the primary's first-four-games rows (z -1.4), where the
  split acts. Neither blocks. Re-check after 4 graded weeks as for every adopted change.

## Checks (task T1, recorded in the registry)

- **WR and TE untouched:** PASS. H+RB's WR and TE walk-forward files equal H's on every number (WR 79,702,
  TE 48,584; largest difference 0.0; only the version tag 20 v 19 and export hashes differ); served frames equal
  (WR 13,479 rows, TE 8,084).
- **RB close to arm G:** PASS. Mean absolute difference 0.00042 points over 7,967 rows, largest 0.036
  (expected about 0.0005 and 0.03): the packs' RB rows moved once, not twice.

## Replay: 2026 Week 15 (the last week both arms hold)

- RB, 91 graded rows: mean move 0.034 points (0.027 on the week's top rows), largest 0.15 (Rivers 4.42 -> 4.27;
  scored 2.7), none 0.3+. Week 15 MAE 3.749 -> 3.738. Top 24: the same 24 backs; 4 of 24 ranks change hands.
- WR and TE: every number unchanged.

## What changed (branch claude/rb-split-on), files

- **Code** (4fccfc48): `scripts/model.py` `SHARE_SPLIT_POS = ("WR", "TE", "RB")` with the owner's words;
  `scripts/own_model.py` `FIELDS_VERSION = 20` with its comment. RB's values were already in `model.py` (targets
  75% season from his 4th healthy game, carries 35% from his 6th); nothing tuned.
- **Tests**: version pins 19 -> 20 in `tests/test_fs_champ.py`, `tests/test_own_model.py`, `tests/test_rain_switch.py`;
  `tests/test_share_split.py` pins the shipped state `(True, ("WR", "TE", "RB"))` and RB's real behaviour (window
  alone to three games, targets 75/25 from the 4th, carries waiting for the 6th). `tests/test_waiver_streams.py`
  (T3): two `DropsUseTheNoTimelineRule` tests read one player's drop row off the top 3 drops; the split moved
  another player's drop cost (5.6 v 6.6) ahead of his, so his row fell off the list. They now list every drop
  (`_every_drop_listed`: order and start-weeks filter unchanged), so a fixture's other costs never decide whether
  the row under test is there. No decision logic changed.
- **Tools**: `scripts/dev/splitr4/rows.py`, `arm.sh` (PACK_POS, CODE), `score.py` (SPLITR4_REG, z by season,
  ship rule); new `tests/test_splitr4_rows.py`.
- **Exports** `data/models/blend_RB|WR|TE` "fitted on graded rows before 2026 week 16", fitted inside arm HRB
  (`train_weekly.py _step current 2026 15`, then `_step verify`: all three loaded, champion = today's
  own_model). RB's member files change; WR's and TE's member files are byte-identical to main's, only
  `export.json` hashes move. The live loader (`blend_live.load_models`, numpy hidden) loads all three for Week 16
  and Week 17 builds. `registry_changed` reads true (a build-log note, never a refusal; the next weekly fit from
  main clears it).
- **Packs** `data/training/rows_2020..2025.json.gz`: RB rows moved once (825 to 921 a season), every non-RB row
  unchanged byte for byte; RB rows equal arm G's.
- **Player-effect pack** (T3) `data/training/player_effect.json.gz`, `reports/research_player_effect.json`,
  `reports/research_player_effect_banded.json`: re-run at version 20 in arm HRB (`research_player_effect.py
  main`, `banded`, `pack`), as after every version bump; the pack's tag and the shadow challengers' prior must
  read today's version. The split does not touch these numbers: a pack re-run with RB taken out of the split
  is identical to the one with it, on every residual. Against the 23 Dec pack, RB and TE residuals move about
  0.03 points on average (WR and QB under 0.001): today's rows rebuilt from raw versus the 23 Dec cached rows,
  not the split. The player effect stays off at every position (shadow challengers only).
- **Docs**: `CLAUDE.md` rule 1 (RB on, owner's words, headline numbers, version 20); the replaced line archived
  verbatim at the end of `reports/rules_detail.md`; a dated note under Rules > Volume before matchup there.

## Gate, browser, docs (numpy hidden, network blocked)

- **Offline gate** (`scripts/dev/gate.py --no-numpy`, 164 modules from board.yml's lists): first run (before the
  T3 fixes, 12:56 SAST) 4,050 tests, 2 failures and 2 errors, all caused by this change: the player-effect pack's
  version tag (`test_own_model.PlayerEffect.test_the_shipped_pack`), the shadow challengers' prior tagged version
  19 (`test_challengers.Shadow.test_prior_evidence_is_fed_like_other_challengers`), and the two waiver drop-row
  tests above. After the fixes (13:15 SAST): **4,050 tests OK, 89 skipped**.
- **The rule breaks a test:** with RB taken out of `SHARE_SPLIT_POS`,
  `test_share_split.ShareSplit.test_shipped_on_at_all_three_positions` fails; restored, it passes.
- **Browser suite** (`tests.test_page`, `tests.test_week_timing_page`, REQUIRE_BROWSER=1, Playwright Chromium,
  as board.yml runs it): **119 tests OK, 2 skipped** (the dev check that needs PAGE_BOARDS, and the check that reads a locally built `data/board.json`; no local board was built). Run 13:41 to 14:31 SAST on the shared machine; an earlier run alongside the gate hit its own 25-minute timeout with no failure.
- **docs_check:** `scripts/dev/docs_check.py`: missing lines and tokens 0.

## After the merge: what goes to blend-train (the owner approves the push; never done by an agent)

1. **Merge first.** main's code must read version 20 before the stores arrive.
2. From a checkout of this branch with arm HRB's stores (the scratch arm
   `/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/arms/HRB`, where it was dry-run):
   `python3 scripts/dev/train_weekly.py save-store <a checkout of origin/blend-train>`, commit, push. Against
   blend-train's head f70a1bd8 (the training job's 24 Dec run) it changes exactly these 26 files:

```
bakeoff/champ.json.gz
fstore/bm_2020.jsonl.gz
fstore/bm_2021.jsonl.gz
fstore/bm_2022.jsonl.gz
fstore/bm_2023.jsonl.gz
fstore/bm_2024.jsonl.gz
fstore/bm_2025.jsonl.gz
fstore/bm_2026.jsonl.gz
models/blend_RB/A4.json
models/blend_RB/H5.json
models/blend_RB/L2.json
models/blend_RB/L3.json
models/blend_RB/M1.json
models/blend_RB/champ.json
models/blend_RB/export.json
models/blend_TE/L2.json
models/blend_TE/M1.json
models/blend_TE/champ.json
models/blend_TE/export.json
models/blend_WR/L2.json
models/blend_WR/M1.json
models/blend_WR/champ.json
models/blend_WR/export.json
wf/RB.json.gz
wf/TE.json.gz
wf/WR.json.gz
```

   That is the 23 Dec list of 30 (`reports/share_split_r4_rebuild.md`, "After the merge") less four files already
   equal on the head: `models/blend_RB|TE|WR/R3m.json` and `fstore/lb_2026.jsonl.gz`. Pushing replaces the job's
   own 24 Dec fit.
3. **Then one dispatch of `train_blend.yml` with `force: true`** before the next Tuesday run (Tuesday 15:17
   SAST): it brings the stores to the latest graded week (the arm ends at 2026 Week 15).
4. **Until the push** the board serves main's `data/models`, i.e. this branch's version-20 exports once merged;
   a build takes a blend-train export only when it is newer and passes the live loader.
5. **From January the training job has no cron**, so the push can also wait for the off-season rebuild if the
   owner prefers.

## Not done here

- The season guard (`reports/season_guard.md`): design only, not built.
- No switch file changed (`data/blend_switch.json` and the rest untouched).
- Nothing pushed or merged; blend-train untouched (the list above is a dry run on a copy).

## Limits

- Scored through 2026 Week 15 (the raw cache's last week); stores and walk-forward files end there.
- RB's 2021-24 families keep three members, as published.
- The split's effect on points is inside a reseed's noise (seed noise +0.009%, z +0.83); it ships on the sound
  path for the share it predicts better, not for points. Re-check after 4 graded weeks as for every adopted change.

## Raw output (`score.py pair`, SPLITR4_REG = this run's registry)

```
### RB H_to_HRB_seed1: /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/H -> /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRB; rows 7967, targeted 3961, vol moved 0.05+ 3961
served MAE: 4.4472 -> 4.4476, -0.008% (z -0.60); won/tied 1/6; seasons -0.02 -0.04 -0.01 -0.01 -0.00 +0.06; 2026 +0.06% (z +2.1)
targeted rows: +0.00% (z +0.2, n 3961); vol-moved rows: +0.00% (z +0.2, n 3961); first four games: -0.04% (z -1.4, n 2285); top rows: -0.02% (z -1.1, n 2376); the Base member alone: -0.01% (z -0.4, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.38% -> 59.45% (27324 pairs); close 54.37% (14690) -> 54.49% (14639); close calls (rainx) 53.78% -> 53.95% (19114 pairs)
moves: mean |move| 0.0382, largest 0.49, rows moved 0.5+ 0
z by season: 2021 -0.60 2022 -1.16 2023 -0.36 2024 -0.43 2025 -0.14 2026 +2.08; season_check (blocks below z -2.0): none
the rule alone (registration aside): sound; registry: None
protocol.verdict: sound; sound-path z (pooled, 2026, targeted): -0.60, +2.08, +0.19; all >= -1: True
SHIP RULE (path and no season below z -2): True

### RB H_to_HRB_seed2: /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/Hs2 -> /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRBs2; rows 7967, targeted 3961, vol moved 0.05+ 3961
served MAE: 4.4468 -> 4.4471, -0.007% (z -0.55); won/tied 3/6; seasons -0.00 -0.05 +0.00 +0.01 -0.02 +0.03; 2026 +0.03% (z +0.9)
targeted rows: +0.00% (z +0.3, n 3961); vol-moved rows: +0.00% (z +0.3, n 3961); first four games: -0.02% (z -0.8, n 2285); top rows: -0.02% (z -1.0, n 2376); the Base member alone: -0.01% (z -0.4, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.38% -> 59.38% (27324 pairs); close 54.52% (14648) -> 54.50% (14615); close calls (rainx) 53.90% -> 53.86% (19057 pairs)
moves: mean |move| 0.0351, largest 0.54, rows moved 0.5+ 1
z by season: 2021 -0.09 2022 -1.72 2023 +0.02 2024 +0.34 2025 -0.63 2026 +0.92; season_check (blocks below z -2.0): none
the rule alone (registration aside): sound; registry: not the pre-registered primary variant (diagnostic variant)
protocol.verdict: no path: not the pre-registered primary variant (diagnostic variant); sound-path z (pooled, 2026, targeted): -0.55, +0.92, +0.27; all >= -1: True

### RB H_to_HRB_seed3: /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/Hs3 -> /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRBs3; rows 7967, targeted 3961, vol moved 0.05+ 3961
served MAE: 4.4470 -> 4.4471, -0.002% (z -0.14); won/tied 3/6; seasons +0.01 -0.03 -0.01 +0.00 -0.03 +0.07; 2026 +0.07% (z +2.2)
targeted rows: +0.00% (z +0.1, n 3961); vol-moved rows: +0.00% (z +0.1, n 3961); first four games: +0.01% (z +0.6, n 2285); top rows: -0.01% (z -0.6, n 2376); the Base member alone: -0.01% (z -0.4, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.23% -> 59.26% (27324 pairs); close 54.35% (14624) -> 54.41% (14598); close calls (rainx) 53.76% -> 53.78% (19065 pairs)
moves: mean |move| 0.0357, largest 0.44, rows moved 0.5+ 0
z by season: 2021 +0.25 2022 -1.04 2023 -0.46 2024 +0.12 2025 -1.15 2026 +2.18; season_check (blocks below z -2.0): none
the rule alone (registration aside): sound; registry: not the pre-registered primary variant (diagnostic variant)
protocol.verdict: no path: not the pre-registered primary variant (diagnostic variant); sound-path z (pooled, 2026, targeted): -0.14, +2.18, +0.09; all >= -1: True

### RB seed_noise_H_s1_s2: /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/H -> /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/Hs2; rows 7967, targeted 0, vol moved 0.05+ 0
served MAE: 4.4472 -> 4.4468, +0.009% (z +0.83); won/tied 3/6; seasons -0.01 -0.01 +0.02 -0.03 +0.04 +0.05; 2026 +0.05% (z +1.7)
targeted rows: n/a; vol-moved rows: n/a; first four games: -0.02% (z -1.0, n 2285); top rows: +0.01% (z +0.6, n 2376); the Base member alone: +0.00% (z +0.0, n 7717)
pick-right (pairwise.py, A's top 24 a week): 59.38% -> 59.47% (27324 pairs); close 54.37% (14690) -> 54.58% (14648); close calls (rainx) 53.78% -> 54.00% (19114 pairs)
moves: mean |move| 0.0283, largest 0.38, rows moved 0.5+ 0
z by season: 2021 -0.21 2022 -0.23 2023 +0.68 2024 -1.73 2025 +2.35 2026 +1.74; season_check (blocks below z -2.0): none
the rule alone (registration aside): sound; registry: not the pre-registered primary variant (diagnostic variant)
protocol.verdict: no path: not the pre-registered primary variant (diagnostic variant); sound-path z (pooled, 2026, targeted): +0.83, +1.74, +0.00; all >= -1: True

```

## Registry (`protocol.registry_table`, reports/registry/rb_split_on_20261225.jsonl)

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| rb_split_on | H_to_HRB_seed1 | primary | PRIMARY. RB served number (the Blend as served: rank recipe where it differs, walk-forward median shift, lean to Base; dev/rainx/rainx.frame), arm H+RB (FIELDS_VERSION 20, model.SHARE_SPLIT_POS = WR,TE,RB; RB targets 0.75 season from the 4th healthy game, carries 0.35 from the 6th: the values already in model.py, nothing tuned here) against arm H (today's live build, WR/TE split + R4 five values), both rebuilt from the same raw files by the training job's code, LightGBM tree seed 1. Rows: every graded RB row 2021 to 2026 Week 15, identical rows, rolling origin; miss size = MAE against actual fantasy points; paired SEs clustered by team-game (rainx.paired). Decided by protocol.verdict (which applies protocol.season_check; 2026 is one season among six) with subset = rows whose volume number (vol) moved 0.05+ and sound = 'a back's target share has a long memory and his carry share a short one; the share itself is predicted better (RB target share +2.79% of the share error, z 6.4; carries +0.80%, z 3.4; reports/research_share_games.md)'. Owner, 25 Dec 2026: the RB split goes on. SHIP RULE, fixed before any score: ship only if verdict returns a path AND no season 2021-26 is below z -2 on this primary; otherwise STOP, ship nothing, report. Expected from arm G (on F, not H): pooled about -0.009% (z -0.65), sound path. Reported with it: MAE before/after, pooled z, z by season, pick-right on all pairs and close pairs (scripts/pairwise.py on A's top 24 a week, close = within 3 points; rainx close calls). | 2026-12-25T08:52:11 | {"a":"/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/H","b":"/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRB","base":[-6.488051189281889e-05,-0.40845709403309527,7717],"close_calls":[53.77995186774092,53.952600188343624,19114],"early":[-0.00037546805742882076,-1.4261838843907637,2285],"mae":[4.44722786743751,4.447595045919671],"moved":[3.6106029803875394e-05,0.19111383370778517,3961],"pairwise":[0.5938003220611916,0.5945322793148881,27324,0.5437372362151123,0.5449142701004167,14690,14639],"path":"sound","path_rule_alone":"sound","pooled":[-8.256345145884665e-05,-0.595142420859233,7967],"pos":"RB","reasons":[],"registry":null,"season_check":[],"seasons":{"2021":[-0.00022293149594808953,-0.603944204241704,1370],"2022":[-0.0004248911464716515,-1.15804672272136,1443],"2023":[-0.00013301778810588587,-0.360439288163764,1366],"2024":[-0.00014119439464793695,-0.43029293740193386,1339],"2025":[-3.703623777739337e-05,-0.13550090592682554,1380],"2026":[0.0006236337209394373,2.08307405868689,1069]},"ship":true,"sound_z_ok":true,"targeted":[3.6106029803875394e-05,0.19111383370778517,3961],"top":[-0.00022731605100135896,-1.0509484717143822,2376],"variant":"H_to_HRB_seed1","watch":false,"won":1,"z_by_season":{"2021":-0.603944204241704,"2022":-1.15804672272136,"2023":-0.360439288163764,"2024":-0.43029293740193386,"2025":-0.13550090592682554,"2026":2.08307405868689}} |
| rb_split_on | H_to_HRB_seed2 | diagnostic | Diagnostic. The primary's comparison with the tree member refitted on seed 2 on each arm (arm.sh wf <arm> RB 2). Same tables. A season below z -2 here is reported prominently but the ship rule reads the primary. | 2026-12-25T08:52:11 | {"a":"/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/Hs2","b":"/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRBs2","base":[-6.488051189281889e-05,-0.40845709403309527,7717],"close_calls":[53.89882982631054,53.85685050112819,19057],"early":[-0.00019318242734585767,-0.8324947599562573,2285],"mae":[4.4468367929932375,4.447146013978365],"moved":[4.782503234696963e-05,0.2746709361505828,3961],"pairwise":[0.5937637241985068,0.5938003220611916,27324,0.545193883123976,0.5449538145740678,14648,14615],"path":null,"path_rule_alone":"sound","pooled":[-6.953729123014756e-05,-0.5484513299198789,7967],"pos":"RB","reasons":[],"registry":"not the pre-registered primary variant (diagnostic variant)","season_check":[],"seasons":{"2021":[-3.221937415610269e-05,-0.09004046397190885,1370],"2022":[-0.0005011244440773789,-1.7227583689571335,1443],"2023":[6.243364196051856e-06,0.020432522917067732,1366],"2024":[0.00011222741608777153,0.34362119063112023,1339],"2025":[-0.00016878762507208588,-0.629669832962106,1380],"2026":[0.00026537501398791704,0.9165843299057651,1069]},"ship":false,"sound_z_ok":true,"targeted":[4.782503234696963e-05,0.2746709361505828,3961],"top":[-0.00020955029139032625,-1.043341864505149,2376],"variant":"H_to_HRB_seed2","watch":false,"won":3,"z_by_season":{"2021":-0.09004046397190885,"2022":-1.7227583689571335,"2023":0.020432522917067732,"2024":0.34362119063112023,"2025":-0.629669832962106,"2026":0.9165843299057651}} |
| rb_split_on | H_to_HRB_seed3 | diagnostic | Diagnostic. As seed 2, seed 3. | 2026-12-25T08:52:11 | {"a":"/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/Hs3","b":"/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRBs3","base":[-6.488051189281889e-05,-0.40845709403309527,7717],"close_calls":[53.76081825334382,53.7765538945712,19065],"early":[0.00012694442413206504,0.5578877036281428,2285],"mae":[4.446984263819047,4.447064213234766],"moved":[1.6143678897640377e-05,0.09106493345889055,3961],"pairwise":[0.5922815107597716,0.5926474893866198,27324,0.5434901531728665,0.5440813810110974,14624,14598],"path":null,"path_rule_alone":"sound","pooled":[-1.7978344643192436e-05,-0.1422576616507886,7967],"pos":"RB","reasons":[],"registry":"not the pre-registered primary variant (diagnostic variant)","season_check":[],"seasons":{"2021":[7.962489340715973e-05,0.254712413413354,1370],"2022":[-0.0003277063071248453,-1.0400416299960478,1443],"2023":[-0.00014099064121154997,-0.4621602361639238,1366],"2024":[3.923399919840642e-05,0.11887859927656805,1339],"2025":[-0.00030440275009760074,-1.1460543397738348,1380],"2026":[0.0007117090552058367,2.179143167658525,1069]},"ship":false,"sound_z_ok":true,"targeted":[1.6143678897640377e-05,0.09106493345889055,3961],"top":[-0.00013124444104423933,-0.6325220993737134,2376],"variant":"H_to_HRB_seed3","watch":false,"won":3,"z_by_season":{"2021":0.254712413413354,"2022":-1.0400416299960478,"2023":-0.4621602361639238,"2024":0.11887859927656805,"2025":-1.1460543397738348,"2026":2.179143167658525}} |
| rb_split_on | seed_noise_H_s1_s2 | diagnostic | Diagnostic. H seed 1 against H seed 2 (no change at all): the size a reseed alone moves RB's served number, for scale. | 2026-12-25T08:52:11 | {"a":"/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/H","b":"/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/Hs2","base":[0.0,0.0,7717],"close_calls":[53.77995186774092,54.00491786125353,19114],"early":[-0.00021799010740923333,-0.9784961158268606,2285],"mae":[4.44722786743751,4.4468367929932375],"moved":null,"pairwise":[0.5938003220611916,0.5946786707656273,27324,0.5437372362151123,0.545808301474604,14690,14648],"path":null,"path_rule_alone":"sound","pooled":[8.793667784298098e-05,0.8280133755266096,7967],"pos":"RB","reasons":[],"registry":"not the pre-registered primary variant (diagnostic variant)","season_check":[],"seasons":{"2021":[-7.120036261321701e-05,-0.20696328966440364,1370],"2022":[-6.384726012290332e-05,-0.22998613504448068,1443],"2023":[0.00017514085449951084,0.6758569612757773,1366],"2024":[-0.00031372506613902904,-1.7310815515182316,1339],"2025":[0.0004064145046867291,2.3473756632185308,1380],"2026":[0.00046027723644650684,1.7367244693440984,1069]},"ship":false,"sound_z_ok":true,"targeted":null,"top":[9.86393590904554e-05,0.6366352799066705,2376],"variant":"seed_noise_H_s1_s2","watch":false,"won":3,"z_by_season":{"2021":-0.20696328966440364,"2022":-0.22998613504448068,"2023":0.6758569612757773,"2024":-1.7310815515182316,"2025":2.3473756632185308,"2026":1.7367244693440984}} |
| rb_split_on | wr_te_untouched | diagnostic | Check, not a score. WR and TE walk-forward files of H+RB against H's, row for row: largest absolute difference of every served/member number expected 0.00 (tags differ: 20 v 19). Any difference above 1e-6 is reported and explained before shipping. | 2026-12-25T08:52:11 | PASS. Arm HRB (code 438a9a21, FIELDS_VERSION 20, SHARE_SPLIT_POS WR,TE,RB, seed 1) against arm H: WR and TE walk-forward files equal row for row, every number (WR 79702 numbers, TE 48584), largest absolute difference 0.0 (tags and export hashes aside: inputs.fields 20 v 19). Served frame (rainx.frame): WR 13479 rows, TE 8084 rows, same keys, largest difference 0.0. Every tag reads 20: file and every week entry of RB, WR and TE. Packs: non-RB rows equal H's, RB rows equal G's, 2020-25; 2026 rows equal G's, non-RB equal H's. |
| rb_split_on | rb_close_to_G | diagnostic | Check, not a score. H+RB's RB served number against arm G's (split on, on the seven-value build F): mean absolute difference expected about 0.0005 points (largest about 0.03). Much more means a double move or a missed move of the packs: stop and find it. | 2026-12-25T08:52:11 | PASS. HRB's RB served number (rainx.frame) against arm G's: 7967 graded rows, same keys, mean absolute difference 0.00042 points, largest 0.0362 (expected about 0.0005 and 0.03; G sits on build F). No double or missed move. A closeness check only: no accuracy computed. |
| rb_split_on | top24_rows | diagnostic | Diagnostic. The primary on each week's top-24 RB rows (the frame's top flag). | 2026-12-25T08:52:11 | {"from":"H_to_HRB_seed1 run (/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/H -> /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRB)","mae":[6.61321730205651,6.614720592498029],"n":2376,"pct":-0.00022731605100135896,"seasons":{"2021":[-0.0008276125484654328,-1.5774838501986759,408],"2022":[-0.0004908746331454126,-0.810738100969035,408],"2023":[0.0003406145741202304,0.5911863848731675,408],"2024":[-0.0004891194518929031,-0.8983720953428321,408],"2025":[-0.0001336138519151875,-0.29751985643003065,408],"2026":[0.00033276845760674096,0.7798956809348556,336]},"z":-1.0509484717143822} |
| rb_split_on | first_four_games | diagnostic | Diagnostic. The primary on rows in the player's first four games of the season (om_g < 4), where the split acts. | 2026-12-25T08:52:11 | {"from":"H_to_HRB_seed1 run (/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/H -> /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRB)","mae":[3.905149248928422,3.906615507730887],"n":2285,"pct":-0.00037546805742882076,"seasons":{"2021":[-0.0006103778259742742,-0.8680143033447711,392],"2022":[-0.0011486795764185116,-1.3382953457607483,419],"2023":[-0.00043816351200770206,-0.6402384053695656,392],"2024":[-0.00021009060435287554,-0.5136404946702147,343],"2025":[0.0002940631838863156,0.5443307610182315,374],"2026":[-6.31143797690723e-05,-0.1326492670916378,365]},"z":-1.4261838843907637} |
| rb_split_on | base_member_alone | diagnostic | Diagnostic. The Base (own_model) member alone, H against H+RB, same rows. | 2026-12-25T08:52:11 | {"from":"H_to_HRB_seed1 run (/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/H -> /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRB)","mae":[4.485682988468517,4.485974021876998],"n":7717,"pct":-6.488051189281889e-05,"seasons":{"2021":[-4.6977790235995084e-05,-0.11078963846097215,1370],"2022":[-0.00032686864840083624,-0.8690153651236766,1443],"2023":[-0.0003372039270440719,-0.8964998345084563,1366],"2024":[0.00011451631061315161,0.2670305494661832,1339],"2025":[-0.00017928928875445276,-0.5482944605012942,1380],"2026":[0.0006551445812700913,1.910318532329356,819]},"z":-0.40845709403309527} |
| rb_split_on | replay_latest_week | diagnostic | Diagnostic. splitr4/replay.py on 2026 Week 15 (the last week both arms hold): each RB's number before and after, mean and largest move, top-24 order changes, MAE. | 2026-12-25T08:52:11 | RB moves are small (mean 0.034, largest 0.15, none 0.3+), Week 15 MAE 3.749 -> 3.738; WR/TE unchanged. |

## Review (project manager, 25 Dec 2026)

- **Primary re-scored** (`score.py pair RB res/H res/HRB H_to_HRB_seed1`, no `--record`): identical to the
  registry on every number (MAE 4.44723 -> 4.44760, pooled z -0.595, z by season -0.60 -1.16 -0.36 -0.43 -0.14
  +2.08, `protocol.verdict` sound, ship rule met). The registry's 10 variants all hold a result; the report's
  tables match them.
- **Tests, numpy hidden:** the nine suites this change touches or leans on (share_split, fs_champ, own_model,
  rain_switch, derived_r4, splitr4_rows, waiver_streams, challengers, blend_live): 426 tests OK, 10 skipped. The
  full gate and browser logs read 4,050 OK (89 skipped) and 119 OK (2 skipped), as reported; not re-run.
- **Live loader, numpy hidden:** RB, WR and TE load for Week 16 and Week 17 with no refusal (`registry_changed`
  true on all three: a log note until the next weekly fit).
- **Don't-touch list:** `index.html`, `BACKLOG.md`, `scripts/ci_gate.py`, `board.yml` and
  `data/blend_switch.json` are unchanged against main. docs_check 0.
- **The waiver test change** (`_every_drop_listed`) is accepted: it widens the list only inside two tests that
  price one player's drop row; the top-3 cut and the start-weeks filter keep their own tests.
- **For the owner to weigh:** the split ships for the share it predicts better, not for points. The rows where it
  acts most (a back's first four games) read -0.04% (z -1.4) on the primary, -0.8 and +0.6 on the other seeds;
  the registered targeted subset (volume moved 0.05+) is level (z +0.2). The 2-SE and small-win paths fail.
