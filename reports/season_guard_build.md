# Season guard build (watch and tell), 25 Dec 2026

Owner, 25 Dec 2026: "Watch and tell (Recommended)", and "one season clearly worse must be added as a sort of trigger
when throughout a season we can see that this season eg: 2027 is the same as 2025 for the rb split". Design:
`reports/season_guard.md` section 3 (the smaller form at the end of 3.9). Each week after grading, an adopted change
whose season so far is clearly worse (z below -2 after 6 graded weeks) is flagged to the owner. He says the word
and the change is switched off. **Nothing switches off automatically: a fire never changes a number, it only
tells.** This report covers job 1 of 3.9: the module, its data file and its tests. Wiring the "tell" path is the
next worker's job.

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
