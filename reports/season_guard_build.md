# Season guard build (watch and tell), 25 Dec 2026

Owner, 25 Dec 2026: "Watch and tell (Recommended)", and "one season clearly worse must be added as a sort of trigger
when throughout a season we can see that this season eg: 2027 is the same as 2025 for the rb split". Design:
`reports/season_guard.md` section 3 (the smaller form at the end of 3.9). Each week after grading, an adopted change
whose season so far is clearly worse (z below -2 after 6 graded weeks) is flagged to the owner. He says the word
and the change is switched off. **Nothing switches off automatically: a fire never changes a number, it only
tells.** This report covers round 1 of the build: job 1 of 3.9 (the module, its data file and its tests, section
1) and job 4 (the "tell" path, sections 2 and 3). Round 2 (the weekly arm, section 4) is not built, so the guard
is not live yet: no state is written and today's builds show no guard line. The project manager's check is at
the end.

## 1. The module

### The registered primary: `parity_FG_seed1`, PASS

Pre-registered before any score in commit efc30d7b (`reports/registry/season_guard_build_20261225.jsonl`, idea
`season_guard_build`). Scored by `scripts/dev/seasonguard/parity.py record` and recorded at 13:33 SAST.

This round changes no number on any board, so served MAE and close-pair pick-right are unchanged by construction.
The scored question is whether the standard-library `season_guard.evaluate` is the same monitor that was
back-tested (`replay.replay`, primary `monitor_z-2_N6_FG_seed1`). Rows are `frames.py load()`: the RB served rows,
2021-26, read from the cache `rb_frames.npz`. The cache already existed and was not rebuilt. Off arm F, on arm G,
tree seed 1.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Weeks compared (of graded) | 17 of 17 | 17 of 17 | 17 of 17 | 17 of 17 | 17 of 17 | 14 of 14 | 99 of 99 |
| Max abs z difference vs replay | 6.7e-16 | 4.4e-16 | 1.5e-16 | 2.2e-16 | 2.2e-16 | 4.4e-16 | 6.7e-16 |
| Weeks with a z on one side only | none | none | none | none | none | none | 0 (0 from the 6th graded week) |
| Fire week (guard / replay) | none / none | none / none | none / none | none / none | none / none | none / none | 0 of 6 seasons |
| Season-end z (points, + = less miss with the change) | -0.60 (-1.5) | -1.16 (-2.7) | -0.36 (-0.7) | -0.43 (-0.8) | -0.14 (-0.2) | +1.95 (+2.7) | |
| Published season-end z | -0.60 | -1.16 | -0.36 | -0.43 | -0.14 | +1.95 | |

- (a) No fire in any of 2021-26: **yes**.
- (b) Every weekly z is within 1e-6 of replay's path, with no week where only one side has a z: **yes**. The
  largest difference is 6.7e-16, which is floating-point noise.
- (c) Season-end z rounds to the published values: **yes**.
- **Pass.** 2026 is one season of six here. It shows the largest season (+1.95) but plays no special part in the
  pass.

### Diagnostics (registered, never the pass criterion)

**`parity_AB_seed1`** (off A, on B: the remembered bad season). Every weekly z matches replay to within 4.4e-16 in
all 99 weeks, and both fire in the same week. It fires in **2025 after Week 10** (z -2.03) and in no other season,
as expected. Season-end z: -0.16, -0.64, -0.93, +0.37, -2.10, +0.90.

**`control_off_equals_on`** (on = off = F). z is **exactly 0** in all 99 weeks, the points are exactly 0 and it
never fires.

**`tell_changes_no_number`** is left for the next worker, as the brief says.

### What exists

`scripts/season_guard.py` uses the standard library only. It imports `protocol` and `stats`, and `model` lazily for
`model.say_fit`, so there is one SAY_MAX and one way to shrink text. It has no numpy import, not even an optional
one.

- `GUARD_MIN_WEEKS = 6`: the only new constant. The cut is `protocol.SEASON_BLOCK_Z`, read only through
  `protocol.clearly_worse`. A z exactly at -2.0 does not fire, and a z of None never fires.
- `evaluate(pairs, rule) -> state`, for one season:
  - `pairs` are rows of (week, cluster, off, on, actual), as tuples or as dicts with those keys.
  - For each graded week w, the z is `stats.paired_diff(off - actual, on - actual, clusters)` on the rows with
    week <= w. A negative z means the change misses by more.
  - The fire is the first week that is at least the `min_weeks`-th **graded** week with `clearly_worse(z)`.
  - It returns `{state: "watch"|"flag", flag_after_week, weeks_graded, path, told, owner}`.
  - `path` has one row per graded week, `{week, rows, points, z}`, and it continues after a fire. `points` is the
    season-to-date sum of |off err| - |on err|.
  - A rule with an unknown kind, a cut other than `protocol.SEASON_BLOCK_Z`, rows other than "all", or a bad
    `min_weeks` raises ValueError.
- `update(entry, season, pairs) -> entry`: pure. It re-evaluates one season and keeps what was told and the owner's
  answer.
- `season_state(entry, season)`, `fired(entry, season) -> bool`, `latest(entry, season) -> last path row | None`.
- `mark_told(entry, season, channel, value) -> entry`: pure. `channel` is one of page, wrap or scorecard. It raises
  ValueError for an unknown channel or a season with no state.
- `load(path=DEFAULT) -> (doc, warnings)`:
  - It never raises.
  - A missing, unreadable or listless file returns `{"version": None, "changes": [], "state": "not evaluated"}`
    and one warning.
  - Some entries are marked `"state": "not evaluated"` with one warning: an entry with no id, pos or rule, an
    unknown rule kind, a malformed season, or a flag whose week is not in its path. Such an entry never reads as
    a fire.
- `page_line(entry, season)`: the owner's page warning on a fire, else None. Example: "RB share rule has missed
  by more this season (z -2.03 after Week 10): see the Wrap."
- `wrap_line(entry, season)`: one line a week once there is a path. The forms:
  - "RB share rule: season so far z -0.6 after Week 9; watching."
  - "RB share rule: season so far z -2.1 after Week 18, worse than without it. Switch it off?"
  - After a fire that has since eased: "RB share rule: flagged after Week 8 (z -2.3), now z -1.4 after Week 12.
    Switch it off?"
  - With too few team-games for a z: "...: too few games for a read after Week 2; watching."
  - For an entry that is not evaluated: "RB share rule: not evaluated this week."
  - z has one decimal. Where one decimal would cross the cut it gets more, so -2.03 never reads as -2.0.
  - Both lines fit model.say_fit's limits: 140 characters and 2 sentences.
- There is **no `is_on()` and no `switch` field**. The owner's answer goes in the season state's `owner` field,
  `None | {"word", "at"}`. No code writes it this round.
- CLI: `python3 scripts/season_guard.py show [path]` prints each change's Wrap line for its latest season.

`data/season_guard.json`:

```json
{"version": 1, "changes": [{"id": "rb_share_split", "label": "RB share rule", "pos": "RB", "adopted": "2026-12-25",
  "owner": ["Watch and tell (Recommended) (option chosen, 25 Dec 2026)", "one season clearly worse must be added as a sort of trigger when throughout a season we can see that this season eg: 2027 is the same as 2025 for the rb split"],
  "remembers": {"season": 2025, "pair": "A->B", "z": -2.10},
  "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"},
  "seasons": {}}]}
```

The file has no season state yet: the weekly job writes it in round 2. **Where the file ends up:**
- It is tracked on `main`, and `.gitignore` does not match it (`git check-ignore` finds nothing).
- It is **not deployed**. The "Assemble site" step in board.yml copies only `index.html`, `data/board.json`,
  `data/boards/`, `data/teams.json` and `data/usage.json` into `_site`.
- It is read by the build and the job only.

Here is one season state, from the A -> B rows of 2025, with `update()` applied to the shipped entry. The path is
trimmed to 3 of its 17 rows:

```json
"2025": {"state": "flag", "flag_after_week": 10, "weeks_graded": 17,
         "path": [{"week": 2, "rows": 72, "points": 0.47, "z": 1.3}, "...",
                  {"week": 10, "rows": 692, "points": -2.38, "z": -2.03}, "...",
                  {"week": 18, "rows": 1380, "points": -3.58, "z": -2.1}],
         "told": {"page": null, "wrap": null, "scorecard": null}, "owner": null}
```

### Tests: `tests/test_season_guard.py`

There are 30 tests, all on synthetic rows: 8 team-games a week, 3 rows each, with a fixed seed. They run with numpy
hidden.

- **Evaluate:**
  - fires on the first week from the 6th graded week with z < -2, and the fire week's z equals
    `stats.paired_diff` recomputed;
  - with a harm from Week 1, 5 graded weeks do not fire even with every z below -5, and the 6th week does;
  - graded weeks are counted, not week numbers (weeks 2-7 fire at 7; weeks 1, 3, ..., 11 fire at 11);
  - a z exactly at the cut does not fire (`SEASON_BLOCK_Z` patched to the computed z), and the cut plus 1e-9
    fires;
  - the cut is protocol's: patching it to -4 moves the fire from Week 7 to Week 10, and patching it to -1000
    stops it;
  - a level change scores exactly 0 every week and never fires;
  - a noisy but level change (mirrored team-games) never fires;
  - the path has one row per graded week and continues after a fire;
  - a better change never fires;
  - dict rows and tuple rows give the same state;
  - the rule checks: unknown kind, a second cut, the `min_weeks` default and override;
  - there is no `is_on` and no `switch`, `told` and `owner` are empty, and `GUARD_MIN_WEEKS` is 6.
- **Helpers:**
  - fired, latest and mark_told are pure, with bad channel and season handling;
  - fired needs both the flag state and its week;
  - update keeps told and owner.
- **Load:**
  - a missing file, invalid JSON, a list and a doc with no changes each give the whole doc "not evaluated";
  - an entry without a rule, without an id, with an unknown rule kind, with a malformed path, or with a flag
    week not in its path reads "not evaluated" with one warning. Each of these was built from a fired entry, and
    none reads as a fire;
  - a good state round-trips;
  - the shipped file loads clean (`rb_share_split`, `min_weeks` 6, remembers 2025, no seasons, no switch).
- **Words:**
  - the three styles, exactly;
  - every form is within 140 characters and 2 sentences, with no "slot", "if he plays", "if active", "paired",
    "cluster" or "SE". This is checked for a 72- and an 88-character label, z -12.3 after Week 18, and a fire
    that has eased;
  - a z just past the cut reads -2.03;
  - after a fire that has eased, the line still asks;
  - there is no page line without a fire.
- **StandardLibrary:**
  - the source has no numpy;
  - a subprocess with a `numpy.py` that raises ImportError runs `update`, `wrap_line` and `load`, and has no
    numpy in `sys.modules`.

Run: `PYTHONPATH=<nonp> python3 -m unittest tests.test_season_guard tests.test_protocol tests.test_stats -v` gives
87 tests, OK (4 skipped for want of numpy, none in test_season_guard).

### Mutations (`scripts/dev/mutate.py --no-numpy`): 11 of 11 caught

| Id | Rule broken | First test that failed |
|---|---|---|
| M1 | fire one graded week early (`>= min_weeks - 1`) | `Evaluate.test_graded_weeks_are_counted_not_week_numbers` |
| M2 | a z at the cut fires (`<` to `<=`) | `Evaluate.test_z_exactly_at_the_cut_does_not_fire` |
| M3 | `GUARD_MIN_WEEKS = 5` | `Evaluate.test_no_switch_in_this_module` (`test_rule_checks` too: the default `min_weeks` fires at 5) |
| M4 | a second, hard-coded cut (-2.0) in place of `protocol.clearly_worse` | `Evaluate.test_the_cut_is_protocols` |
| M5 | week numbers in place of graded weeks | `Evaluate.test_graded_weeks_are_counted_not_week_numbers` |
| M6 | the sign of z flipped (arms swapped) | `Evaluate.test_fires_first_week_from_the_sixth_graded_week_below_the_cut` |
| M7 | an unknown rule kind passes load | `Load.test_unknown_rule_kind` |
| M8 | `fired()` ignores the state | `Helpers.test_fired_needs_the_flag_state_and_its_week` (added after the first run missed it) |
| M9 | the path stops at the fire | `Evaluate.test_path_has_every_graded_week_and_continues_after_a_fire` |
| M10 | a page line without a fire | `Helpers.test_fired_needs_the_flag_state_and_its_week` |
| M11 | the rule's `min_weeks` ignored | `Evaluate.test_rule_checks` |

### For the deploy gate

Add `tests.test_season_guard` to `OFFLINE_TESTS` in `.github/workflows/board.yml`, for example at the end of the
line that holds `tests.test_protocol`:

```
    tests.test_challengers tests.test_def_absences tests.test_qb_rush tests.test_protocol tests.test_season_rescore tests.test_wr_fit_switches tests.test_pairwise tests.test_season_guard
```

This worker did not edit board.yml.

## 2. The tell path (job 4)

Built on 25 Dec 2026 (afternoon, SAST). Three pieces, one mechanism each, each soft: a failure adds one plain
line and changes nothing else. **No number changes in any state** (the registered diagnostic below shows it on
saved boards). No index.html change: the Wrap's existing Scorecard fold shows the notes.

### What exists

- **`scripts/season_guard.py`** (added; `evaluate` unchanged):
  - `state_path()`: `$SEASON_GUARD_STATE`, else `.cache/season_guard.json` when present, else
    `data/season_guard.json` (entries only today, so no line). Full, fast and team-news builds read the same file.
  - `load_merged(state, entries=data/season_guard.json)`: the guarded changes from the entries file, each with
    its seasons from the state file (same format, matched by id). A missing or malformed state file makes the
    whole doc "not evaluated" with one warning; a bad season in it marks that change only. Never raises, never a
    fire. `load()`'s checks moved into `_check()` so the merged doc is checked the same way; a "not evaluated" doc
    or entry now carries `why`.
  - `as_of(entry, season, week)`: the entry as it stood after a week (path cut there, a later fire not yet seen).
    Exact, because each path row is season to date.
  - `owner_warnings(season, path=None)`: one `page_line` per fired change and at most one soft "not evaluated"
    line.
- **`scripts/grade_ledger.py`**: `--guard PATH` (default `state_path()`), `season_guard_block(path, season)` (soft)
  and the pure `season_guard_lines(doc, season)`. `markdown()` gets a `### Season guard` block after the lean
  table, only when `res["season_guard"]` exists; `res["season_guard"] = {source, lines, warnings}`. No existing
  number or table moves (tested: the scorecard text with the block cut out equals the text without it).
- **`scripts/wrap.py`**: `build()` is now a thin wrapper: `_build()` (the old body, cache logic unchanged, its two
  inner calls point at `_build`) and then `with_guard(out, season, week)`. `guard_notes(doc, season, week)` is
  pure and returns `[{message, revisit, guard}]`. `with_guard` drops any earlier guard notes and appends fresh
  ones to a new `scorecard["warnings"]` list (created if absent; no scorecard, no change). So the notes are added
  after the cache is read and never written into it: a fire that came after the cache shows, and a note is never
  doubled. `for_roster` drops every note with a `guard` key for any roster but the owner's.
- **`scripts/build_board.py`**: right after `base_warnings = list(inputs.warnings)`, which is the snapshot handed to
  every other team, the owner's `inputs.warnings` gets `season_guard.owner_warnings(inputs.season)` inside its own
  try/except. Other teams never see the line. Build warnings show in How this works ("Parts of this build with a
  problem", owner, 14 Dec), so that is where the page line sits.
- **Choice on the weekly line:** a Wrap note is shown only where the change has a weekly path this season, or its
  entry or file could not be read. With no path (today) there is no note, so the fold's "N warnings" count is not
  raised for nothing. Once the weekly job writes a path, the watching line shows each week (it counts as one
  warning). This is the brief's preferred form.

### The exact text, four states (season 2027 in the test fixtures; characters in brackets)

| State | Page warning (owner's board only) | Wrap Scorecard: message / revisit | Scorecard block (reports/scorecard_*.md) |
|---|---|---|---|
| No state | none | none | "RB share rule: no graded week of 2027 yet; watching." (52) |
| Path, no fire (z -0.6 after Week 9) | none | "RB share rule: season so far z -0.6 after Week 9; watching." (59) / "Flag at z below -2 after 6 graded weeks." (40) | the Wrap message (59) |
| Fire (Week 8, z -2.3) | "RB share rule has missed by more this season (z -2.3 after Week 8): see the Wrap." (81) | "RB share rule: season so far z -2.3 after Week 8, worse than without it. Switch it off?" (87) / "On an older build, 2025 was clearly worse the same way (z -2.1). Your word switches it off at the next weekly fit." (114) | the Wrap message (87), then "RB share rule: flagged after Week 8: z -2.3, 240 rows, -3.2 points season to date (negative = more miss with it)." (113) |
| Malformed state file | "Season guard not evaluated (state_malformed.json is unreadable: JSONDecodeError)." (81) | "Season guard: not evaluated this week." (38) / "The guard file could not be read; no number changes." (52) | "Not evaluated (state_malformed.json is unreadable: JSONDecodeError): no guarded change was read." (96) |

- A fire that has since eased still asks: "RB share rule: flagged after Week 8 (z -2.3), now z -0.9 after Week 15.
  Switch it off?"
- A malformed entry in a good file reads "RB share rule: not evaluated this week." with the revisit "Its entry
  could not be read; no number changes."
- The Wrap reads the guard as of the wrap's own week (`as_of`), so the Week 7 wrap never shows a Week 8 fire.
- Every Wrap and page line is checked in tests: at most 140 characters and 2 sentences, and no "slot", "if he
  plays", "if active" or "Sleeper". The scorecard is a report, not the page; its lines are not capped.
- The owner's answer, once recorded (`owner: {word, at}`), adds a scorecard line: `owner's word "..." (time)`.

### Registered diagnostic `tell_changes_no_number`: as expected

Script: `scripts/dev/seasonguard/tell_diag.py`. Recorded twice in `reports/registry/season_guard_build_20261225.jsonl`.
The second record supersedes the first: the first had an auxiliary count inflated by a key the script itself added.
The scored counts were the same in both.

- **Boards:** the saved full boards from 24 Dec 2026, the owner's (roster 11) and roster 3's, at
  `/tmp/claude-0/s/411218860976/scratchpad/pagetrim_smoke/new/{11,3}/data/board.json`. They are Week 16, with the
  Week 15 wrap. No local build was run.
- **Method:** on deep copies, the same tell path was run twice: once with a state that has a path and no fire, and
  once with a forced fire (Week 8, z -2.3). Then every leaf of the two results was compared.

| Board | Differing leaves | Differing numbers | Where |
|---|---|---|---|
| Owner's (11) | 3 | 0 | `warnings[1]` (the page line), and `wrap.scorecard.warnings[4]`: its `message` and `revisit` |
| Another team's (3) | 0 | 0 | none. The guard note is dropped by `for_roster`, and no warnings line is added |

Expected: one warnings line and the Wrap note on the owner's board, and nothing on another team's board. **That is
what happened.** No board number differs.

### Tests

`tests/test_season_guard_tell.py` has 25 tests, offline, standard library only, on synthetic states.

- **Merge:**
  - which state path is read;
  - entries take their seasons from the state file;
  - an entries file alone has no season;
  - a malformed, missing or listless state reads "not evaluated" and never a fire;
  - a bad season marks that entry only;
  - `as_of` hides a later fire.
- **PageWarning:**
  - exactly one line on a fire, none with no state or with a path, none in another season;
  - a malformed state gives one soft line and never a fire;
  - in build_board.py, the snapshot comes before the guard call and the guard call before `build_others`
    (source order), there is one call, and league_boards.py never reads the guard;
  - other teams' warnings are `list(base_warnings)` only.
- **WrapNotes:**
  - shape `{message, revisit, guard}`, lengths and sentence counts in every state;
  - no note with no state;
  - the watching text and the fire text exactly, including "Switch it off?";
  - the wrap's week bounds the line;
  - a malformed file or entry;
  - `with_guard` keeps the real warnings, creates the list, never doubles and does not touch its input;
  - no scorecard, no change; a failure is soft;
  - **a cached wrap** (a real `wrap.build` on a fresh cache file, `any_age`) shows the watching line, then a later
    fire once across two builds, and the cache file's bytes are unchanged;
  - `for_roster`: the owner keeps the notes; roster 3 and an unknown roster drop them and keep the real warnings.
- **Scorecard:**
  - the lines in all four states, exactly;
  - the owner's word;
  - the block is present in all four states, and the rest of the markdown is unchanged;
  - the block is soft.

**Rules broken by hand (each restored after):** every one failed a test.

| Rule broken | Test that caught it |
|---|---|
| owner-only filter removed from `for_roster` | `WrapNotes.test_for_roster_owner_keeps_others_drop` |
| page line emitted without a fire (any path) | `PageWarning.test_exactly_one_line_on_a_fire_and_none_without` |
| guard call moved before the `base_warnings` snapshot | `PageWarning.test_the_line_goes_after_the_other_teams_snapshot` |
| `with_guard` keeps earlier guard notes (doubles) | `WrapNotes.test_with_guard_appends_keeps_and_never_doubles` |
| notes written into the wrap cache | `WrapNotes.test_cached_wrap_shows_a_later_fire_once_and_the_cache_stays_clean` |
| malformed state read as entries only (silent) | `Merge.test_malformed_or_missing_state_is_not_evaluated_never_a_fire`, `PageWarning.test_malformed_state_one_soft_line_never_a_fire`, `WrapNotes.test_malformed`, `Scorecard.test_lines_in_every_state` |

**Touched suites, numpy hidden:** `tests.test_season_guard tests.test_season_guard_tell tests.test_wrap
tests.test_ledger tests.test_blend_live` (test_blend_live holds the existing grade_ledger markdown tests): 198
tests, OK. tests.test_page does not read scorecard warnings, so it was not needed for the caps.

**The full offline gate, run once** (`scripts/dev/gate.py --no-numpy --extra tests.test_season_guard
tests.test_season_guard_tell`, network blocked, numpy hidden):

| Modules | Tests | Failures | Skipped | Time |
|---|---|---|---|---|
| 166 | 4,105 | 1 | 89 | 533 s |

- **The one failure was mine.** `tests.test_switch_views.WrapBestLineup.test_wrap_reads_the_starting_slots_from_lineup_py`
  pins the `LU.starting_slots` call by reading the source of `wrap.build`, and that body is now `wrap._build`.
- **Fix:** the test reads `W._build`. The pin still covers the code that builds the slot list, and no rule
  changed.
- **Re-run** of `tests.test_switch_views`, `tests.test_wrap` and `tests.test_season_guard_tell` through the gate:
  90 tests, OK.
- The full gate was not re-run, as the brief allows one run.

## 3. How the owner will be told

- **The page warning:** on a fire, one line on the owner's board only: "RB share rule has missed by more this
  season (z -2.3 after Week 8): see the Wrap." It is in `board.warnings`, which the page shows under How this
  works ("Parts of this build with a problem"). It stays for every build that season while the state reads a
  fire. Other teams' boards never carry it.
- **The Wrap's Scorecard fold** (owner's wrap only): each week with a path, the watching line. On a fire: "RB share
  rule: season so far z -2.3 after Week 8, worse than without it. Switch it off?", with the second line "2025 was
  clearly worse the same way (z -2.1). Your word switches it off at the next weekly fit."
- **The scorecard report** (`reports/scorecard_2026.md`, `python scripts/grade_ledger.py --git-ref origin/ledger
  [--guard PATH]`): the `### Season guard` block, with the Wrap line plus the fire's week, z, rows and points, the
  owner's word once recorded, and the reason when not evaluated.
- **The Tuesday memo** can read the state file directly: `guard/season_guard.json` on blend-train, or
  `.cache/season_guard.json` in CI once copied. Per change, `seasons["<season>"]` holds:
  - `state` ("watch" or "flag");
  - `flag_after_week`;
  - the last row of `path` (`week`, `rows`, `points`, `z`);
  - `told` (`page`, `wrap`, `scorecard`);
  - `owner` (`None` or `{word, at}`).

  `python3 scripts/season_guard.py show PATH` prints each change's line.

## 4. What round 2 needs

- **The second RB arm in `scripts/dev/train_weekly.py`** (from season_guard.md 3.3 and 3.4): new steps `guard_arm`
  (the off arm, extended one week) and `guard_eval` (`season_guard.update` on the two arms' graded rows), after
  `verify`. They write `guard/season_guard.json` (the full doc, the format of data/season_guard.json with
  `seasons` filled) and `guard/<id>/pairs_<season>.json.gz` (the paired rows, so CI can re-check the state without
  numpy). Committed to blend-train only, only from main, only after every step passes.
  - Cost: about 10 minutes a run, about 45 Actions minutes a month. The plan goes from about 1,650 to 1,700 of
    2,000.
- **board.yml:** the blend-train fetch also archives `guard` (`git archive FETCH_HEAD models guard`). Copy
  `guard/season_guard.json` to `.cache/season_guard.json` so builds (full, fast, team-news) read it by default.
  Pass `--guard .cache/season_guard.json` wherever `grade_ledger.py` runs (or rely on its default). The wrap reads
  the same file through `state_path()`.
- **The `told` record:** builds are read-only on the state. The weekly job, which owns the file, should write
  `told` back with `season_guard.mark_told(entry, season, channel, value)`:
  - `page`: the first build time after a fire;
  - `wrap` and `scorecard`: the graded week that was shown.

  The job can do this when it re-evaluates, since a build that showed the line read the same state. The simplest
  sound rule: the job sets `told.page`/`wrap` to the fire week when it writes a fire. That is when every later
  build shows it.
- **The owner's word:** said in chat. The chief of staff records it in the state's `owner` field (`{"word", "at"}`,
  SAST time stated in chat, stored UTC) on blend-train, through a small CLI (not built), and flips that position's
  switch. For the RB share rule, that is the switch that serves the off arm. The switch changes only on his
  word. The change takes effect at the next weekly fit, with the off arm's export already there. Nothing in this
  round writes `owner` or reads it to change a number.

## 5. For the chief of staff

- **board.yml `OFFLINE_TESTS`** (I did not edit it): append both modules to the line that ends with
  `tests.test_pairwise`:

```
    tests.test_challengers tests.test_def_absences tests.test_qb_rush tests.test_protocol tests.test_season_rescore tests.test_wr_fit_switches tests.test_pairwise tests.test_season_guard tests.test_season_guard_tell
```

- **Proposed CLAUDE.md rule (not applied),** under "How a change is adopted":
  - "**Season guard: watch and tell** (owner, 25 Dec 2026; `scripts/season_guard.py`, `data/season_guard.json`,
    `reports/season_guard_build.md`): an adopted change whose season so far is clearly worse (z below -2 after 6
    graded weeks) is flagged to the owner on his board's warnings, the Wrap's Scorecard ('Switch it off?') and the
    scorecard. A fire changes no number; the switch changes only on his word, at the next weekly fit."
- **Limits** (season_guard.md 3.6):
  - A truly level change flags in about 1 season in 13 by chance (7.5%; 38% at least once in six seasons). Seed
    noise alone has reached z -2.38.
  - Nothing is seen before the 6th graded week.
  - It reads miss size only.
  - It sees harms of about 0.05% of the error and up.
  - The remembered bad season (2025) is on A -> B, not on the pair that would be served (F -> G, where no season is
    below -2).

## Review (independent)

**Verdict: ready to integrate after the one fix made in this review (commit 72821f70).** Reviewed 25 Dec 2026,
about 14:30 SAST, on `claude/season-guard-build` from efc30d7b to a072a75f. Everything below was re-run, not read
from sections 1-5.

### The primary, reproduced: `parity_FG_seed1` passes

`python3 scripts/dev/seasonguard/parity.py run` (existing frames cache, not rebuilt), before and after the fix:

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Weeks compared | 17 of 17 | 17 of 17 | 17 of 17 | 17 of 17 | 17 of 17 | 14 of 14 | 99 of 99 |
| Max z difference vs replay | 6.7e-16 | 4.4e-16 | 1.5e-16 | 2.2e-16 | 2.2e-16 | 4.4e-16 | 6.7e-16 |
| Weeks with z on one side only | none | none | none | none | none | none | 0 |
| Fire week | none | none | none | none | none | none | 0 of 6 |
| Season-end z | -0.60 | -1.16 | -0.36 | -0.43 | -0.14 | +1.95 | |

(a), (b) and (c) all hold; 2026 is one season of six. Served MAE and close-pair pick-right are unchanged by
construction (a fire only tells; check 4 below).

**Checked without parity.py's comparison code.** From the frames arrays I computed the season-to-date z by hand,
twice: with `stats.paired_diff` on the rows with week <= w, and with my own cluster-robust formula in numpy
(mean / (sqrt(G/(G-1) x sum of squared cluster sums of d - mean) / n)). Both agree with `replay.replay`'s path to
1e-15:

| Pair, season, after week | rows | team-games | points | z |
|---|---|---|---|---|
| F->G 2021, week 6 | 391 | 78 | -1.5 | -1.22 |
| F->G 2021, week 9 | 615 | 120 | -2.7 | -1.75 (season_guard.md's figure) |
| F->G 2021, week 18 | 1,370 | 256 | -1.5 | -0.60 |
| F->G 2023, week 12 | 850 | 164 | +0.2 | +0.11 |
| F->G 2026, week 15 | 1,069 | 208 | +2.7 | +1.95 |
| A->B 2025, week 9 | 610 | 119 | -1.8 | -1.67 |
| A->B 2025, week 10 | 692 | 133 | -2.4 | -2.03 (the fire) |
| A->B 2025, week 11 | 774 | 148 | -2.7 | -2.19 |

- Sign: d = |off error| - |on error|, so a negative z is the change missing by more. Confirmed on the rows.
- Graded weeks are counted, not week numbers (the frames start at Week 2; the 6th graded week is Week 7).
- Only rows with week <= w are read (mutations R11 and R12 below).
- The cut is `protocol.clearly_worse` only: -2.0 exactly does not fire, -2.0000001 does, None does not.

### Diagnostics

- `parity_AB_seed1`: as expected. Fires 2025 after Week 10 and in no other season; path within 4.4e-16 of replay.
- `control_off_equals_on`: z exactly 0 in all 99 weeks, never fires.
- `tell_changes_no_number`: re-run with `tell_diag.py` on the saved 24 Dec boards (no build). Owner's board: 3
  leaves differ, 0 numbers (one warnings line, the Wrap note's message and revisit). Roster 3's board: 0 leaves
  differ.

### Registry

The four registrations are byte-identical to efc30d7b (the diff is five appended result lines only), all dated
13:28 SAST, before the first result at 13:33 SAST. One primary. Every registered variant has a result;
`tell_changes_no_number` has two, the second marked as superseding the first, with the same scored counts. No
unregistered variant was scored. Section 1 leads with the primary.

### No number changes

- `git diff efc30d7b..HEAD --stat` is empty for model.py, own_model.py, blend_*.py, train_weekly.py, index.html,
  .github/workflows, CLAUDE.md, BACKLOG.md, data/blend_switch.json, protocol.py and stats.py.
- No `is_on`, no switch field, and nothing reads `owner` to change a number.
- `data/season_guard.json` today (`"seasons": {}`): no page line, no Wrap note, `with_guard` returns the wrap
  equal to what it was given, the scorecard block says "RB share rule: no graded week of 2026 yet; watching."
- The fast-build and cached-wrap paths both go through `wrap.build` -> `with_guard` and `state_path()`; each call
  site has its own try/except, and `load`/`load_merged` did not raise on any of the 13 malformed files below.

### Tests and mutations (numpy hidden)

`tests.test_season_guard tests.test_season_guard_tell tests.test_wrap tests.test_ledger`: 101 tests, OK, before
the fix; with `tests.test_switch_views` after it: 142 tests, OK. The full gate was not re-run (section 2's one
failure was the builder's own and is fixed; `test_switch_views` passes).

My own 18 mutations through `scripts/dev/mutate.py --no-numpy`: 17 caught, 1 missed (not of the cut).

| Mutation | Caught by |
|---|---|
| R1 fire a graded week late; R2 a week early | `test_graded_weeks_are_counted_not_week_numbers` |
| R3 `<` to `<=` at the cut | `test_z_exactly_at_the_cut_does_not_fire` |
| R4 `GUARD_MIN_WEEKS` 5 | `test_no_switch_in_this_module` |
| R5 fire on positive z | `test_a_better_change_never_fires` |
| R6 owner-only filter removed from `for_roster` | `test_for_roster_owner_keeps_others_drop` |
| R7 an unreadable state read silently as the entries | `test_malformed_or_missing_state_is_not_evaluated_never_a_fire` |
| R8 flag and path mismatch accepted | `test_flag_without_its_week_in_the_path` |
| R9 unknown season state accepted | **missed** (non-blocking, N1) |
| R10 Wrap note doubled; R17 `with_guard` writes into the wrap it was given | `test_with_guard_appends_keeps_and_never_doubles` |
| R11 only this week's rows | `test_a_better_change_never_fires` |
| R12 all rows, later weeks included; R16 off and on swapped | `test_fires_first_week_from_the_sixth_graded_week_below_the_cut` |
| R13 `as_of` shows a later fire early | `test_the_wraps_week_bounds_what_it_shows` |
| R14 `fired` ignores the flag week | `test_fired_needs_the_flag_state_and_its_week` |
| R15 sign of the points flipped | `test_path_has_every_graded_week_and_continues_after_a_fire` |
| R18 unreadable JSON raises | `test_missing_invalid_and_a_list` |

### Words

Worst case run (z -12.3, Week 18, a 93-character label, a recovered season, no z, not evaluated): every page
line, Wrap message and Wrap second line is within 140 characters and 2 sentences, by the page's own sentence
count too. No "slot", no "if he plays". A fire's Wrap line asks "Switch it off?" and nothing says anything was
switched.

### Odd inputs

No rows (watch, empty path); 5 graded weeks far below the cut (no fire); 6 (fires after the 6th); one team-game
a week (z None until 5 team-games, then a number); gappy week numbers (the 6th graded week counts); a state for
another season (no line); a state holding a change the entries do not have (ignored); 13 malformed state files
(garbage, empty, a list, no changes, a flag with an empty path, a text z, NaN, seasons as a list, non-record
entries, a null-z row, z -1e300, a non-text label, a flag at a z of +1.5). None raised; another team's wrap
carried no guard note in any case.

### Blocking finding (fixed)

- **B1. A forged or stale 'flag' read as a fire** (`scripts/season_guard.py`, `_season_problem`). A state with
  `"state": "flag"`, `flag_after_week: 8` and a Week 8 z of +1.5 passed `load` and put "RB share rule has missed
  by more this season (z +1.5 after Week 8): see the Wrap." on the owner's page, with "Switch it off?" on the
  Wrap. The same held for a flag before the rule's graded week. A fire could be told that the rule never made.
  **Fix (72821f70):** a flag is accepted only when its week is at least the rule's `min_weeks`-th row of the path
  and that row's z passes `protocol.clearly_worse`; otherwise the entry reads "not evaluated" ("the season's flag
  is not a fire by its path"). New test `test_a_flag_the_path_does_not_bear_out_is_never_a_fire` (z +1.5, 0, -1.9,
  exactly -2, None; a flag at the 5th graded week; the entry's own `min_weeks` 7). It fails without the fix. The
  registered parity and all three diagnostics are unchanged after it.

### Non-blocking findings (written up, not fixed)

- **N1.** `season_guard.py` `_season_problem`: dropping the "unknown season state" check fails no test (R9). An
  unknown state can never read as a fire (`fired` needs "flag"), so it is a missing test, not a wrong result.
- **N2.** The reverse of B1 is not checked: a state saying "watch" whose path holds a firing row reads as
  watching. Only a hand-edited file can do this (`evaluate` and `as_of` never produce it). Round 2's CI re-check
  of the state from the saved pairs would close it.
- **N3. The remembered season's words.** `wrap.guard_notes` says "2025 was clearly worse the same way (z -2.1)".
  That z is the A->B pair's; on the pair that would be served (F->G) 2025 ends at -0.14 (section 5 says so). The
  owner's own words name 2025, so the line stays, but the chief of staff should decide whether it should say
  "an earlier version of this rule".
- **N4.** `season_guard._fz`: a z within 0.0005 of the cut prints "-2.000" on a fire, and -1.96 prints "-2.0" on
  a watching line. Cosmetic.
- **N5.** `grade_ledger.season_guard_lines`: the scorecard's "flagged after Week ..." line is not capped (195
  characters with a 93-character label). It is in `reports/scorecard_*.md`, not on the page.
- **N6.** On the Wrap a note's message and second line render in one block (`index.html` line 2988, unchanged,
  as every Scorecard warning does): up to 182 characters and 4 sentences together on a fire. Each line is within
  the cap on its own.
- **N7.** The opening paragraph of this report still says the tell path is "the next worker's job"; sections 2-5
  cover it.

### The report (check 7)

Section 4 names the weekly arm in `train_weekly.py` (`guard_arm`, `guard_eval`), its cost (about 45 Actions
minutes a month, about 1,650 to 1,700 of 2,000), the three ways the owner is told plus the Tuesday memo reading
the state file, and the exact `OFFLINE_TESTS` line. Nothing claims the guard is live: no state is written until
round 2, and today's builds show no guard line.

### Not checked

- The full offline gate and the browser smoke test (`tests.test_page`) after the changes; index.html is untouched.
- A live board build with a forced fire (the diagnostic runs the tell functions on saved boards).
- `build_board.py`'s placement of the owner's warning beyond reading the diff and the builder's test.
- The scratch arms themselves (the frames cache was taken as given, not rebuilt).

## Project manager's check (25 Dec 2026)

**Result first.** Miss size (MAE against actual points) and pick-right on close pairs are unchanged, 2021-26 and
in every season: this round changes no number on any board. A fire only tells.

**The pre-registered primary, `parity_FG_seed1`: passes.** It is a pass/fail parity check, not an adoption test,
so `protocol.verdict` has nothing to rule on this round: nothing is adopted, no switch exists in the guard and
`data/blend_switch.json` is untouched. The cut the guard uses is `protocol.clearly_worse` (the same -2 that
`protocol.season_check` blocks on); `GUARD_MIN_WEEKS = 6` is the only new constant.

Re-run by me (`parity.py run`, no registry write), same figures as sections 1 and the review:

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2021-26 |
|---|---|---|---|---|---|---|---|
| Weeks matched to the back-test | 17 of 17 | 17 of 17 | 17 of 17 | 17 of 17 | 17 of 17 | 14 of 14 | 99 of 99 |
| Largest z difference | 6.7e-16 | 4.4e-16 | 1.5e-16 | 2.2e-16 | 2.2e-16 | 4.4e-16 | 6.7e-16 |
| Fire week | none | none | none | none | none | none | 0 of 6 |
| Season-end z | -0.60 | -1.16 | -0.36 | -0.43 | -0.14 | +1.95 | |

**Every registered variant:** `parity_AB_seed1` as expected (fires 2025 after Week 10, z -2.03, no other season;
season ends -0.16, -0.64, -0.93, +0.37, -2.10, +0.90); `control_off_equals_on` z exactly 0 in 99 of 99 weeks,
never fires; `tell_changes_no_number` as expected (owner's board 3 text leaves differ, 0 numbers; another team's
board 0 leaves), recorded twice, the second record standing. The four registrations (13:28 SAST) predate every
result (13:33 SAST on).

**Checked against the files:** the diff since the pre-registration touches 12 files and none on the don't-touch
list; no `is_on`, no switch field; today's `data/season_guard.json` has no season state, so no page line and no
Wrap note.

**One change made here (review finding N3).** The Wrap's second line on a fire said "2025 was clearly worse the
same way (z -2.1)". That z is from the split measured alone on an older build (A->B); on the build that would be
served (F->G) 2025 ends at -0.14. The line now reads "On an older build, 2025 was clearly worse the same way
(z -2.1). Your word switches it off at the next weekly fit." (114 characters, 2 sentences). The opening
paragraph (N7) is corrected. N1, N2, N4, N5 and N6 stay open for round 2; none can produce a false fire.

**Tests after these edits, numpy hidden:** `tests.test_season_guard`, `tests.test_season_guard_tell`,
`tests.test_wrap` and `tests.test_switch_views`: 121 tests, OK. The full offline gate (`scripts/dev/gate.py
--no-numpy`, network blocked): 164 modules, 4,050 tests, OK, 89 skipped, 510 s. The gate reads board.yml's list,
so the two new modules are not in it until the chief of staff adds the line in section 5; they ran in the 121.

**Not done:** a live board build with a forced fire; the browser smoke test; the scratch arms were not rebuilt.
The guard is not live until round 2 writes the weekly state.
