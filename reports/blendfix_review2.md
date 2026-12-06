# Independent review: blendfix review fixes and the rank-drift round

6 Dec 2026, branch `claude/blend-lines` at 1a0417e. I did not write either build. Everything below was checked by
running it, not taken from the build reports.

## Verdict: fix first (one small should-fix), then merge

Nothing blocks. Both builds do what their reports say: the numbers reproduce, every new rule has a test that fails
when the rule is broken, the gate is green, and `blend-train` 77de5da is a clean fast-forward. One rule weakens
point-in-time honesty in a narrow case (S1). The fix is a few lines and a test, so it is worth doing before the merge.
The notes can wait.

## Findings

### Should-fix

**S1. `ecr_hist.live_seen` can date a scrape before the build ever had it, so a rank first fetched after a kickoff
can reach that game's rows.**
- **The rule.** `live_seen(d, fetched) = min(fetched, the day after d at 00:00 UTC)`. It never asks whether the file
  held scrape `d` at that moment.
  - Take a scrape dated Saturday that first appears in the live file after Sunday's 18:00 kickoff. DynastyProcess
    commits can lag the scrape: the history pack dates each version by the later of its scrape and its commit for
    exactly this reason. That scrape is dated Sunday 00:00. `blend_model.rank_at` caps a kicked-off row at its
    kickoff (18:00), which is after 00:00, so the scrape is used.
  - Before this round the sighting was the fetch time, which kept it out.
  - `ECR._seen` keeps the earliest sighting. On CI the backdated time therefore also overrides the ledger's honest
    `first_seen`, which is the build time.
- **Confirmed** with a scratch test on the round's own fixtures (`test_blend_rankdrift.Run`):
  - Setup: Friday's scrape seen Friday. Saturday's scrape (ranks reversed) first fetched Sunday 19:00, after AAA's
    17:00 kickoff. AAA locked; build at 19:30.
  - RB `5`'s `pv`, on the full and fast paths alike: pre-kickoff 7.47. With the new rule 6.93. With the scrape dated
    by its fetch, 7.47. TE `4` doesn't move because its single TE rank doesn't change.
- **Where it reaches:**
  - `pregame_values` for kicked-off players with no pre-kickoff ledger entry: every other team's players, and every
    player in a local build. These feed the matchup odds, the league odds and `Ctx.live_values`.
  - A build that starts before a kickoff and fetches after it: `rank_time` is the fetch, the row's cap is the
    kickoff, and the build's `generated_at` is before kickoff. The ledger then freezes that number as pre-kickoff.
  - The page's kicked-off rows are unaffected, because they show the ledger entry.
  - Training is unaffected: `feats.source` reads the history and `add_ledger` with `at=None`, at day level. The
    rule only makes the live side looser than what training assumes.
- **Suggested fix:**
  - Record the first fetch that contained each scrape date, and keep it across refetches. A small sidecar or the
    cache's `.meta.json` would do. Use that as the sighting.
  - Short of that, use `min(fetched, day after d)` only when an earlier fetch of the same scrape is on record (the
    ledger's `first_seen` or the sidecar); otherwise use `fetched`.
  - Never let the day-after rule undercut a recorded `first_seen`.
  - Add a test: a scrape dated D that is first fetched after a kickoff on D+1 must not change that game's rows.
  - The round's drift case still works under this fix. That build started at 21:19:27 and fetched at 21:19:35, so
    `rank_time` alone lets it see the 4 Dec scrape.

### Notes

**N1. A kicked-off player's frozen blend number is dropped whenever his position isn't on the blend this build.**
- Cases: the switch is off, the output guard trips, coverage is under `MIN_SHARE`, or there's no copy on the fast
  path.
- `_merge_kind` skips the player (`p not in models`) before reading `published`, so `pv` becomes own_model's re-run
  while the page shows the ledger's blend number. The sims and odds then price him differently from his card.
- This predates the round, which only narrowed it.
- Suggested fix: apply `frozen_entry` before the position test, or read the ledger for `pv` in `model.blend_values`.

**N2. The frozen number comes from rounded fields, and its chance of playing comes from the re-run.**
- `frozen_entry` reads `healthy_pts` and `mean_pts` from the ledger, which `build_board` rounds to 0.1.
- `merged` then takes `value` from `pv`'s own `p_play` (the re-run's), not the ledger's `p_play`.
- These are small differences against the page's numbers.

**N3. Main's old code doesn't refuse the retagged store; only the new code catches it afterwards.**
- I ran `origin/main`'s `train_blend.extend("WR", 2026, 12, force=True)` on a copy of 77de5da's `wf/WR.json.gz`.
  - It wrote an untagged `2026|12` entry with old-design series: L2 differs by up to 0.35 points per row (mean 0.07).
  - It raised no error.
- This branch's `wf_input_problem`, `train_weekly.check_wf_inputs` (the preflight) and the verify step then refuse
  the file: "1 week(s) were added without WR's extra inputs ... 2026|12".
- So "merge, then push `blend-train`" is still the required order. That matches the report.
- Recovery means a full rebuild (`rebuild_wf.py`). A small "drop week N" helper, or a line in the refusal about
  removing the entry and re-extending, would make it cheaper.

**N4. The `next_lean.py` control is trivial.**
- It is `e − e` computed outside the paired harness. `review._paired(rows, "base", "base")` itself divides by zero
  (SE 0), so the harness's own zero isn't exercised.
- The table reproduces byte for byte (`.cache/blend/next_lean.json` identical), and the decision is sound.

**N5. `grade_ledger.lean_vs_raw` compares numbers rounded differently.**
- The leaned side is `healthy_pts`, rounded to 0.1. The raw side is `median_raw`, rounded to 0.01.
- On rows with a small lean weight, the difference between the two is mostly rounding. The bias is negligible, but
  the comparison is noisier than it needs to be.
- Suggested fix: record the leaned median at the same precision, or round both alike.

**N6. The live replay never exercises ledger-first.**
- `rankdrift_check.py` doesn't pass `published`, so ledger-first freezing is checked only by the unit tests.
- Tonight's 18:00 entries were own_model's, so a live check would mostly exercise the own_model branch anyway.

## What I ran

**Gate and test suites**
- `python3 scripts/dev/gate.py --no-numpy`: 80 modules, 2,322 tests, OK (54 skipped).
- Numpy suites, run with `.cache/venv`, 277 tests, OK (1 skipped): `test_blend_rankdrift`, `test_blend_live`,
  `test_blend_lean`, `test_blend_extra_train`, `test_train_workflow`, `test_blend_model`, `test_ledger`,
  `test_fs_champ`, `test_rank_ledger`.
- `test_blend_rankdrift` with numpy hidden: 10 OK.
- All four new or changed suites are listed in `board.yml`.

**Breaking each new rule** (in a scratch worktree, each one restored after)

Every mutation failed at least one test:

| Rule broken | Test(s) that failed |
|---|---|
| per-week `wf_input_problem` | 3 |
| `extend`'s week tag | `test_extend_tags_each_week_with_its_inputs` |
| verify's `check_wf_inputs` | `test_verify_applies_the_live_loaders_checks` |
| the overlay's `check_export_inputs` | `test_overlay_refuses_...` |
| the matrices step's null-share check | `test_matrices_step_refuses_mostly_empty_extra_columns` |
| the ledger's `lean` | `test_ledger_records_blend_and_recipe_only` |
| the grader's `lean` | `test_lean_graded_apart_...` |
| `KEEP`'s lean fields | 3 |
| `rank_time` | 2 |
| `rank_at` | 2 |
| `live_seen` | 2 |
| `frozen_entry` | `test_the_ledgers_pre_kickoff_entry_stands` |
| the `published` pass in `model.blend_values` | `test_the_board_passes_the_ledger_to_the_blend` |

**Rank drift on Week 13's saved state** (`scripts/dev/rankdrift_check.py`)

| Code | Ledger | Rows differing, full vs fast (RB / WR / TE) | Kicked-off rows moved | RB recipes |
|---|---|---|---|---|
| Before (70cb477) | none | 101 / 0 / 45 (max 3.12) | not reported | full E3+s 108; fast R3+s 101, E3+s 7 |
| After | none | 0 / 0 / 0 | 0 | R3+s 101, E3+s 7 on both paths |
| After | `origin/ledger` | 0 / 0 / 0 | 0 | R3+s 101, E3+s 7 on both paths |

The "after" rows match the report.

**Perturbing the fast build** (same state, scratch script)
- Unperturbed fast vs full: `mv` 0, `pv` 0.
- BUF's implied total +3: the 14 BUF rows move, no other team's, and no `pv`.
- One back's report columns flipped: only that back moves.
- A new RB/TE scrape dated Sunday 6 Dec, seen at 21:30:
  - 12 rows move, all from the Monday game (DAL, SEA). The Sunday-night games stay put, since the scrape isn't
    strictly before their game date.
  - No `pv` moves.

**`blend-train`**
- 77de5da is a fast-forward of `origin/blend-train` (40c7f7d). Not pushed.
- Only `wf/WR.json.gz` and `wf/TE.json.gz` change. In each, all 96 weeks come from `extend` and are tagged.
- This branch's preflight on it: `{'RB': [13], 'WR': [13], 'TE': [13]}`, todo.
- The preflight on 40c7f7d refuses WR and TE (file tag).
- `check_export_inputs`, `check_export` (the overlay) and `load_models(2026, 13)` all accept 77de5da's exports.
- Its exports are byte-identical to this branch's `data/models`.
- Main's old code on it: see N3.

**`next_lean.py`**: rerun, and the table is identical to the report's.

**Ledger and the public board**
- `grade_ledger.py --git-ref origin/ledger` (to a scratch output) runs, and old entries grade.
- No lean table appears yet, because no entry has the fields.
- `display.public_board` strips the player-level `matrix` (`STRIP_PLAYER`), so `lean` and `median_raw` never reach
  a published board.
- The ledger keeps only `MATRIX_KEYS` from `matrix`, plus the explicit `lean` and `median_raw`.

**Branch hygiene**
- `git diff origin/main...HEAD`:
  - Only scripts, tests, reports, BACKLOG, CLAUDE.md, the workflow and the four WR/TE export files (largest 176 KB).
  - No caches or data dumps.
- The rank-drift commits touch no history or training data.
- No player-specific code. Standard library at runtime: the new imports are `ledger` and `datetime`.
- No model names in the files.
- `data/trade_values_history.json` is unchanged (no board build was run).

## What I couldn't check

- **When DynastyProcess actually publishes each scrape.** GitHub access to that repository isn't enabled here, so
  I couldn't put a size on S1's exposure. The ledger's ECR sightings only start on 29 Nov, which is too few to
  measure the lag.
- **A real CI build with the ledger and `published` end to end.** I covered it with the unit tests and the replay
  only.
- **A postponed or rescheduled kickoff on live data.** By reading the code:
  - `rank_at` uses the row's current kickoff.
  - `ledger.pregame` uses the kickoff stored in the entry.
  - `locked_teams` uses the current schedule.
  - So a game moved later stays unlocked, and its `pv` isn't read. A game moved earlier is the ledger's existing edge
    case, which this round didn't change.
