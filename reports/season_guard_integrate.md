# Season guard: integration (25 Dec 2026)

Branch `claude/season-guard-integrate`. Owner, 25 Dec 2026: season guard "Watch and tell (Recommended)", and "If we
found something that could improve or could be helpful, it should be implemented regardless of when it's
necessary". This job joins the two earlier pieces (`reports/season_guard_build.md`, the module and the tell path;
`reports/season_guard_arm.md`, the weekly arm) into one working whole.

**Nothing adopts. No switch changed. No served number changed. Nothing was pushed.** Times are SAST.

## Miss size and pick-right (unchanged by construction)

These are the RB share split's figures on the guard's rows: off is the one-off off arm built in this job (split off
for RB, FIELDS_VERSION 20), on is arm HRB (split on for RB). They are what the guard watches. Nothing served changes
here, so they are a reading, not a result of this job.

**Miss size, MAE against actual fantasy points, 7,967 graded RB rows, 2021 to 2026 Week 15.** z is clustered by
team-game; + means the on arm misses by less.

| Season | Rows | MAE off | MAE on | z |
|---|---|---|---|---|
| 2021 | 1,370 | 4.76206 | 4.76312 | -0.60 |
| 2022 | 1,443 | 4.32447 | 4.32631 | -1.16 |
| 2023 | 1,366 | 4.11425 | 4.11480 | -0.36 |
| 2024 | 1,339 | 4.34716 | 4.34778 | -0.43 |
| 2025 | 1,380 | 4.66249 | 4.66267 | -0.14 |
| 2026 (to Week 15) | 1,069 | 4.48239 | 4.47959 | +2.08 |
| **Pooled** | **7,967** | **4.44723** | **4.44760** | **-0.60** |

2026 is one season of six. The pooled difference is -0.008% of the error.

**Pick-right on close pairs** (same-week RBs close on the on number): 53.78% off, 53.95% on, of 19,114 pairs. On
the pairwise top 24: 59.38% off, 59.45% on.

**`protocol.verdict` with `protocol.season_check`, as a reading only:** sound path (pooled z -0.60, 2026 +2.08,
targeted +0.19, all at least -1). No season is below z -2. Nothing adopts on this.

## The registered primary: `integrated_parity_Hoff20_HRB`, PASS

Registered in 22c25d64 at 16:50 SAST, before any score. Scored at 17:54 SAST (fbfa5657). The integrated
`train_weekly.guard_eval` ran with numpy hidden and wrote the state. `season_guard.load_merged` read it back. The
independent side is arm H against arm HRB through `scripts/dev/seasonguard/replay.py`.

| Season | Weeks compared | Largest z gap | Flag week | Season-end z | Published |
|---|---|---|---|---|---|
| 2021 | 17 | 6.7e-16 | none | -0.6039 | -0.60 |
| 2022 | 17 | 4.4e-16 | none | -1.1580 | -1.16 |
| 2023 | 17 | 1.5e-16 | none | -0.3604 | -0.36 |
| 2024 | 17 | 2.2e-16 | none | -0.4303 | -0.43 |
| 2025 | 17 | 2.2e-16 | none | -0.1355 | -0.14 |
| 2026 | 14 | 8.9e-16 | none | +2.0831 | +2.08 |

- (a) Every z read back is within 1e-6 (largest gap 8.9e-16). Row counts match every week. No week has a z on one
  side only.
- (b) The same first flag in both: none in 2021 to 2026.
- (c) Every season-end z rounds to the published value.
- (d) The state holds only `watch` and the `flag_after_week` key. It has no `on`, `off` or `off_after_week`.
  `load_merged` gives no warning.

## Every registered variant

Print the full table with
`python3 -c "import sys;sys.path.insert(0,'scripts');import protocol as P;print(P.registry_table('reports/registry/season_guard_integrate_20261225.jsonl'))"`.
Every variant has a result. In short:

| Variant | Role | Result |
|---|---|---|
| `integrated_parity_Hoff20_HRB` | primary | **PASS** (above) |
| `off_arm_equals_H` | diagnostic | Pass. The off file's served number equals arm H's on all 7,967 rows (largest difference 0.0); every series too; the kept champion series matches H's in all 99 weeks. Only the tags differ (fields 20 against 19, `guard_off`). |
| `control_off_equals_on` | diagnostic | Pass. Off against itself: points 0.0 and z 0.0 every week, no flag, no warning. |
| `remembered_AB_2025` | diagnostic | Pass. The old A -> B pair flags 2025 after Week 10 (z -2.03) and no other season. A re-run keeps the flag at Week 10, also when Week 10 no longer bears it out (a fresh run would flag only at Week 13). |
| `one_off_file_list` | diagnostic | Recorded. 23 files with sha256 and sizes (below). `guard_ready` is True on a scratch copy of blend-train. |
| `state_round_trip` | diagnostic | Pass (below). |
| `tell_changes_no_number` | diagnostic | Pass (below). |
| `owner_answer_command` | diagnostic | Pass (below). |
| `actions_minutes` | diagnostic | Recorded (below). |

### `state_round_trip`

Script: `/tmp/claude-0/s/411218860976/scratchpad/g3/round_trip.py`. It takes the board.yml step's run block from the
file itself and runs it with `bash -e` in a scratch checkout (scripts and `data/season_guard.json`, an empty `.cache`).
The scratch `origin` has a `blend-train` that holds the state file. Numpy hidden.

- **Taken, the file guard_eval wrote** (the primary's 2026 state): copied to `.cache/season_guard.json`, JSON equal
  (the bytes differ only by `take`'s own layout). The wrap line, page line and scorecard lines from the copy equal
  those from the file read directly. The build's own read (`season_guard.state_path()`, no env) finds the copy.
  The lines: wrap "RB share rule: season so far z +2.1 after Week 15; watching."; no page line.
- **Taken, a flagged state** (the same file, 2026 re-evaluated by `season_guard.update` on synthetic rows): the same
  equalities. Page line "RB share rule has missed by more this season (z -3.2 after Week 7): see the Wrap."; two
  scorecard lines.
- **Not taken, no line, exit 0:** no blend-train branch; no state file on it; a truncated file; a list; the old
  dict shape; a season key that is not a year. Each logs one note from `take`. When the branch or path is missing,
  the step's own echo adds a second line. The build then reads `data/season_guard.json` (entries only, no line).
- **Another season only:** a valid state for 2025 alone is taken. It gives no 2026 line.
- **A flag stays:** after a flagged state is taken, the branch file is truncated, then removed, then replaced by
  the same season without the flag. Each time the copy keeps flag after Week 7, and the page line stays.

### `tell_changes_no_number`

`scripts/dev/seasonguard/tell_diag.py` on the saved 24 Dec public boards (owner 11, roster 3; Week 16 with the
Week 15 wrap). No build, no network, numpy hidden. A calm state against a forced fire (Week 8, z -2.3):

- **Owner's board:** 3 leaves differ, 0 numbers. One added warnings line, and the Wrap guard note's message and
  revisit (the Wrap is one of the told channels by design).
- **Roster 3's board:** 0 leaves differ.

### `owner_answer_command`

`python3 scripts/season_guard.py answer rb_share_split 2026 keep` on `data/season_guard.json`, then
`git checkout -- data/season_guard.json`:

- It printed "rb_share_split 2026: keep at 2026-12-25T15:57:18Z (no switch changed)". Only `data/season_guard.json`
  changed. `data/blend_switch.json`, `data/own_switch.json` and `scripts/model.py` kept their sha256.
- Refused, file unchanged: unknown id (exit 1), season `20x6` (exit 1), word `maybe` (exit 1), a missing word
  (exit 2).
- The answer survives the merge with a weekly state: `load_merged` gives the season `owner: keep`; the wrap line
  becomes "RB share rule: flagged after Week 7, kept on the owner's word; now z -3.1 after Week 15."; the page line
  goes; the scorecard adds the owner's word. The next weekly `season_guard.update` keeps the word and the flag.
- `answer` rewrites the whole file in `season_guard`'s own layout (28 diff lines; content equal plus the answer).
- `data/season_guard.json` is back as it was, with no owner answer.

### `actions_minutes`

- **Guard step in the Tuesday training job:** 18-24 minutes a run, 77-102 a month, September to December; 0 the
  rest of the year (`reports/season_guard_arm.md`, Minutes). Measured locally: 398 of 864 seconds (tree, extend,
  current, tag, verify). The rest and the runner ratio (1.25-1.65) are estimates. No GitHub runner has timed it.
- **Board fetch step:** `take` took 0.06 s locally (measured). The depth-1 fetch of blend-train is estimated at 2-5
  s a build: 44 files, 8.4 MB at 119ce02f, about 12.8 MB once the 23 one-off files (4.4 MB) are added. At 120-200
  builds a month that is about 4-17 minutes a month (estimated).
- **Total:** the earlier plan figure of about 1,650 of 2,000 becomes about 1,730-1,770, leaving about 230-270. At
  the warm runner ratio of 2.0 it would be about 1,790. Note that CLAUDE.md now says Actions minutes are free, since
  the repo is public (owner, 7 Dec 2026), so the 2,000 is a reference, not a limit. This branch's CLAUDE.md no
  longer carries the 1,650 figure.

## What is live after merge

- **The tell path reads `.cache/season_guard.json`.** `build_board`, `wrap.with_guard` and `grade_ledger` read
  `season_guard.state_path()`: `$SEASON_GUARD_STATE`, else `.cache/season_guard.json`, else
  `data/season_guard.json` (entries only, no line).
- **board.yml step "Season guard state from the training branch"** (`continue-on-error`, every build, after the data
  cache is restored and before the build): fetches blend-train, extracts `guard/season_guard_state.json` when it is
  there, and runs `season_guard.py take`. A missing or broken file is a build-log note and no page line. A flag
  already in `.cache` stays.
- **Three suites in the gate:** `tests.test_season_guard`, `tests.test_season_guard_tell`, `tests.test_guard_arm` in
  board.yml's OFFLINE_TESTS.
- **The answer command:** `python3 scripts/season_guard.py answer <id> <season> off|keep`.
- **The Tuesday guard step is a no-op** until the one-off files are on blend-train (`train_weekly.guard_ready` is
  False). So no state file exists yet and **no line shows** on any board.

## What waits for the one-off push (needs the owner's OK)

No agent pushes. The files sit in the scratchpad, which a reboot or cleanup can clear. **The push, or a durable copy,
should not wait long.** If they are lost, `/tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/MANIFEST.txt` and
`scripts/dev/seasonguard/oneoff_arm.sh` / `oneoff_post.sh` rebuild them (about 50 minutes on 4 shared cores).

Source folder: `/tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/` (4.1 MB). Each file below is that
folder plus the blend-train path. sha256, bytes, full path:

```
77fdea4b173e4422c251174a8b12a0ecb9ec4afe32ffbe74019b25280cfcae3f   747779 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/bakeoff/champ.json.gz
cede6f7b14fbf459269bf79f9fe7d35d7d278cafcfd55b2b2e8327a186e3c76e    75402 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/fstore/bm_2020.jsonl.gz
821d531797258a0a769faaa2a96e14073f8172eba2a0a8380e1d323f368ef0f2   139195 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/fstore/bm_2021.jsonl.gz
98dd0e383a918e5710f9aa3dbae4864cf473499ef729a38558eaa415fe906a4f   139265 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/fstore/bm_2022.jsonl.gz
133834f158cff9795fd5aef1bd4532bd9719faf10541947dc23914cfa51124a2   137773 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/fstore/bm_2023.jsonl.gz
f8bd05d24750ae59bbb1595dbd6fb9cfd98db9291eb810a2d83d3f248a46cb33   136868 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/fstore/bm_2024.jsonl.gz
c25a294443b9860fd1fca8d48f847849afa92726e46baf396a446f8eaa972ee6   140188 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/fstore/bm_2025.jsonl.gz
626739f67b2447690379d9e6eefd5e1baafaa075dad80fa3abcb3ab0b02e613e    98467 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/fstore/bm_2026.jsonl.gz
1ae5dc08a90100a5a543dd4358e888136ee70187e3b7416fa05771ff9c45694f     7844 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/models/blend_RB/A4.json
19b92baa52457947218bc71f7ae4adc186270d08e09435ff6c23e9e5bf13a35f   165357 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/models/blend_RB/H5.json
85516413837cda9314fa51fa83795f2f300c448aa5fb2b18684418650beb2d1a   184459 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/models/blend_RB/L2.json
a7a56e178cd4fa8d1bac30def93750c3c24b6f227ca73a0c60a16a7be1d166ab   154716 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/models/blend_RB/L3.json
fc52539a8fcf32c5d7d86b3e8b7dba8093e5eb392efba9c51a2d82a4f0d34936   389323 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/models/blend_RB/M1.json
cee6b00bc98243d72ba2a7523ae2433540c42e4349af742f6ab2ebe121b07c45     1049 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/models/blend_RB/R3m.json
3189a8701543f2038ebfa0cbd2d34a5f09a4a44c9ff0029795290a5653e6622a     5390 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/models/blend_RB/champ.json
92a004b67dbb7a04a04ae4ad5460b7fef476a3084ec7723ccd05f0f2c7c99622   220660 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/models/blend_RB/export.json
b5d6dbbaced87fe39a237268522b9386a1d3bfb1bf1fb2d7031c4f1c76a17a6c    12329 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/rows_delta_2020.json.gz
cf6a054ff7b658f045894330f9194d37d82a482f462344f2e762563d752ff8a0    13519 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/rows_delta_2021.json.gz
dd1cb16b1189ebeeefd5c80c53cc3658a1a691a72f1195dcf1e78328be485706    13919 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/rows_delta_2022.json.gz
77d2b9d939b54ba04b6ed388cbf7a08ac2dd4f606f5b28431773ad115559a8c4    13796 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/rows_delta_2023.json.gz
b3a297916892f5469b4a734323a93d5ec88c093f087fa650ececa2556667480d    14316 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/rows_delta_2024.json.gz
9fafb8b7a1383eaf3726d1557fe39a0df2866d75cd93c1bba3f7f15cc34e067a    13795 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/rows_delta_2025.json.gz
5e5994c8fca70d8dd7803fcfa8806b9eacb0cbcd7f9e57b1754edd73b8522a88  1374151 /tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/guard/rb_share_split/wf/RB.json.gz
```

The walk-forward file and `export.json` carry the `guard_off: ["rb_share_split"]` tag. The state file and the pairs
files are left out on purpose: the first weekly `guard_eval` writes them.

**Commands for the chief of staff, after the owner's OK** (run from the main checkout, after this branch is merged;
`BT` is a scratch folder outside the repo):

```
BT=/tmp/claude-0/s/411218860976/scratchpad/bt-push
SRC=/tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train
git fetch origin blend-train
git worktree add --detach "$BT" origin/blend-train
cp -r "$SRC/guard" "$BT/"
(cd "$SRC" && find guard -type f | sort | xargs sha256sum) | diff - <(cd "$BT" && find guard -type f | sort | xargs sha256sum)
python3 -c "import sys; sys.path[:0]=['scripts','scripts/dev']; import train_weekly as T; print(T.guard_ready(T.Path('$BT')))"   # must print True
git -C "$BT" add guard/rb_share_split
git -C "$BT" commit -m "Season guard one-off files: RB share split off arm at FIELDS_VERSION 20 (owner's OK, <date>)"
git -C "$BT" push origin HEAD:blend-train
git worktree remove "$BT"
```

The next Tuesday training run (13:17 UTC, 15:17 SAST) then does the rest: it restores the guard files, runs the
off arm for the latest graded week, writes `guard/season_guard_state.json` and the pairs file, and commits them to
blend-train with the exports. The next board build takes the state into `.cache/season_guard.json`.

## How the owner answers a flag, and what happens then

1. A guarded change whose season so far is below z -2 after 6 graded weeks is flagged. The owner sees one line on
   his own board ("RB share rule has missed by more this season (z .. after Week ..): see the Wrap."), a Wrap note
   asking "Switch it off?", and scorecard lines with the week, z, rows and points. Other teams' boards show nothing.
2. **Nothing switches off by itself.** The flag stays for the season, even if later weeks recover.
3. The owner gives his word. The chief of staff records it:
   `python3 scripts/season_guard.py answer rb_share_split <season> off` (or `keep`). It writes only
   `data/season_guard.json`'s `answers` and changes no switch.
4. **off:** the lines say "off on the owner's word, switch PR pending". The chief of staff then opens a normal switch
   PR (here: RB out of `model.SHARE_SPLIT_POS`), with the usual tests and review. Numbers change only when that PR
   merges.
5. **keep:** the page line goes. The Wrap and scorecard say "kept on the owner's word" and the guard keeps watching.

## Tests

All with numpy hidden (`PYTHONPATH=/tmp/claude-0/s/411218860976/scratchpad/nonp`).

- **Touched suites** (`tests.test_season_guard`, `tests.test_season_guard_tell`, `tests.test_guard_arm`,
  `tests.test_train_workflow`, `tests.test_wrap`, `tests.test_ledger`): 208 run, OK, 2 skipped.
- **Full offline gate, once** (`scripts/dev/gate.py --no-numpy`): 167 modules, 4,164 tests, OK, 89 skipped, 481 s, network blocked.
- **Browser page suite, once** (`python3 -m unittest tests.test_page`, drives `tests/smoke.mjs`): 115 run, OK, 2 skipped, 2,726 s on the shared machine. A first attempt was stopped by my own 25-minute timeout at test 62 (slow, not failing); the full re-run passed.
- `scripts/dev/docs_check.py`: 0 missing lines and tokens.

## Open items and limits

- **Six sub-steps of the Tuesday guard step** (`packs`, `fstore_seed`, `rows`, `store`, `champ`, `matrix`) have run
  only on fixtures. Their first real run is the first Tuesday after the push. A failure there is recorded and
  harmless: the exports still commit and the guard files are kept.
- **The export** under `models/blend_RB` was not put through `blend_live.load_models`. Its member files equal arm H's
  verified export; the guard's own verify step checks it on the first run.
- **Time limit:** the guard step may run 30 minutes inside the job's 90 (40 before the fix round). A cold Train
  (30-40 minutes) plus a guard that hangs to its limit leaves about 20 minutes for the commit. Read the first real
  runs for this.
- **The first six graded weeks of a season are unprotected.** No flag is possible before the 6th graded week, and
  no z under `stats.MIN_CLUSTERS` team-games.
- **False alarms:** a harmless change still trips in about 1 season in 13 (`season_guard.md` 3.6).
- **Season rollover** needs the finished season's rows delta (`guard_rows.py delta --first S --last S`) before the
  next season's first run. Without it the guard step records the failure and keeps last season's files.
- **Wording, fixed in the project manager's check:** a flag's Wrap revisit said "Your word switches it off at the
  next weekly fit.", which read as automatic and was wrong under watch and tell (no weekly fit switches anything).
  It now says "Nothing switches by itself: your word, then a normal switch PR, turns it off." (`wrap.guard_notes`,
  `tests/test_season_guard_tell.py`).
- `blend_model.input_tag` does not know `guard_off`. That matters only if a build ever served the off arm, which
  nothing does (watch and tell). Not changed here (don't-touch file).
- One guarded change only. Each further change costs the same minutes again.

## Don't-touch list confirmed clean

`git diff --stat origin/main...HEAD -- scripts/model.py scripts/own_model.py scripts/blend_model.py
scripts/blend_live.py index.html data/blend_switch.json BACKLOG.md` prints nothing: this project changed none of
them. (The local `main` ref is behind `origin/main`, so `origin/main` is the base used.)
`data/trade_values_history.json`, `reports/challenger_log.json` and `data/season_guard.json` are unchanged after
this job's runs (sha256 checked before and after; no local board build was run).

## Review

**Project manager's check (25 Dec 2026), not the independent review.** The independent review (40 calls) that the
brief asks for has not been run yet; it must follow this and precede the PR.

- **Primary re-run from scratch:** `integrate_eval.py primary` and `control` (numpy hidden) into a fresh folder,
  then `integrate_parity.py`. Same result: PASS on (a) to (d); largest z gap 8.9e-16 (2026); rows and weeks match
  in all six seasons; no flag on either side; season-end z -0.6039, -1.1580, -0.3604, -0.4303, -0.1355, +2.0831;
  state words `watch` and `flag_after_week` only; no warning. Control 0.0 / 0.0. `off_arm_equals_H` 0.0 on 7,967
  rows and every series, 99 weeks, tags only. `remembered_AB_2025` flags 2025 after Week 10 (z -2.027), kept.
- **Miss size and pick-right** read from the scored log (`score_Goff_HRB.log`): MAE 4.44723 -> 4.44760 on 7,967
  rows, pooled z -0.60; close pairs 53.78% -> 53.95% of 19,114; `protocol.verdict` sound, `season_check` empty.
- **One-off files:** 23 files present under the scratch folder, matching the list above.
- **Registry:** 9 registered lines (one primary), 9 results, registration committed (22c25d64) before any score.
- **Switches:** `data/blend_switch.json` and every other don't-touch file unchanged against `origin/main`; the
  guard switches nothing; no owner answer is recorded in `data/season_guard.json`.
- **Tests, numpy hidden:** the three guard suites with `test_train_workflow`, `test_ci_gate`, `test_wrap`,
  `test_words` re-run after the wording fix: OK. `docs_check`: 0 missing. The full gate and the browser suite were
  not re-run after the one-line wording fix (the Wrap note text is not in the saved page fixtures' checks beyond
  the 140-character cap, which the new line meets at 77 characters).

## Fix round (25 Dec 2026, after the independent review's "ship")

Three non-blocking findings closed (owner rule: page text 100% accurate; KISS).

1. **No stale "switch PR pending".** `season_guard.applied(entry)` reads the live code through `APPLIED`, one small
   check per switch kind (`share_split_pos`: applied once none of `switch.remove` is in `model.SHARE_SPLIT_POS`; an
   unknown kind or an unreadable check is never applied). After an "off" answer: page line "switch PR pending" only
   while not applied, then no page line; Wrap line "switched off on the owner's word" once applied, with the revisit
   "The switch PR has landed; it no longer changes a number." Today RB is still in `SHARE_SPLIT_POS`, so an "off"
   would read pending, which is true.
2. **A calm watch is not a Wrap warning.** `wrap.guard_notes` adds a note only on a flag, a recorded answer (off or
   keep) or an entry that could not be read; a watch with no flag adds nothing, so the page's "N warnings" and its
   "projections look calibrated" line are untouched. The private scorecard markdown (`grade_ledger`) still lists
   the watch line. Data side only; `index.html` unchanged.
3. **Guard step limit 30 minutes** (was 40) in `.github/workflows/train_blend.yml`; job limit 90.

Tests: `test_season_guard.Helpers.test_applied_reads_the_live_constant`; in `test_season_guard_tell`,
`test_watching_is_no_warning`, the week-bound and cached-wrap tests now expect no note for a watch, and
`test_the_answer_survives_the_merge_and_stops_the_question` checks pending before the switch lands and "switched
off", no "pending", once `SHARE_SPLIT_POS` drops RB. Restoring the old guard_notes or the unconditional "pending"
fails them.
