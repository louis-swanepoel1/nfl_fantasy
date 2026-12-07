# Review of b9e2309 (PR 66, `claude/blend-fix2`): late sources read only published games

## Verdict: fix first

History really is unchanged. I confirmed that myself, so fits, caches, `FIELDS_VERSION` and the benchmark matrix are safe, and the gate passes.

The live behaviour is the problem. The new rule clears the RB column guard by putting in a stale value that has the right spread. That value is not closer to the truth:

- In three replays, own_model's numbers end up **further** from the fully published numbers at every position.
- Rows whose return game isn't published yet get a jump read from before their absence. In training those rows get no jump.
- One of the report's own example movers (Jacobs 8.73 → 7.27) is that bug.

## Findings

### Blocker 1: a returner whose return game isn't published gets a jump from before his absence

Take a player who missed games and came back in the game whose snaps aren't out yet:

- Rule 3 counts the return game as played, so `om_back = 0`.
- `spast` drops the return game, so `b_snap_jump` is his **last game before the absence** minus the 3 before it. That is often the game he got hurt in.
- `trend_fields` zeroes the jump only when `om_back == 1`, so the value is served.
- Training never serves a jump read from before an absence. It zeroes it (`trend_fields`: "a returner's last game is before his absence").

**How I confirmed it:**
- **Synthetic case** (`scratchpad/rv_sj/returner.py`): played W1–4 at 0.6, left hurt in W5 at 0.15, missed W6, returned in W7 with stats but no snaps. The W8 row serves −0.45; the previous commit served 0.
- **Live, in the builder's CI-state snapshot:** Josh Jacobs (GB) has snaps in W8 (0.71) and W9 (0.15), then no games in W10–12, then 18 carries in W13 (stats out, snaps not).
  - The W14 row has `om_back` 0 and `om_b_snap_jump` −0.353, which is W9's injury game against W6–8.
  - His own_model number goes from 8.73 to 7.27. This is one of the three movers the report lists.

**Suggested fix:** give no jump (0, as before) when his last game with published snaps isn't his last played game, or at least when he missed a team game after it.

### Blocker 2 (or should-fix if the owner prefers the blend at any input cost): the shifted windows are further from the published values, not closer

**Replay setup** (`scratchpad/rv_sj/replay.py`, `cmp.py`):
- 2026 Weeks 8, 10 and 12.
- Stats complete through W−1. Snaps, xfp and PFR for W−1 cut to the Thursday game only; weeks W and later cut.
- Compared with the same build with the late sources complete.
- With complete sources, old and new code give identical numbers (W12: 0 of 578 differ).

own_model numbers on the rows that moved. Distance is the mean |cut − complete|; MAE is against actual points.

| Week | Pos | Moved | Distance, old → new | MAE, old → new (complete) |
|---|---|---|---|---|
| 12 | RB | 58 | 0.496 → 0.581 | 5.835 → 5.757 (5.719) |
| 12 | WR | 96 | 0.377 → 0.447 | 4.887 → 4.869 (4.891) |
| 12 | TE | 53 | 0.079 → 0.125 | 3.457 → 3.496 (3.478) |
| 10 | RB | 58 | 0.538 → 0.718 | 6.205 → 6.235 (6.212) |
| 10 | WR | 97 | 0.324 → 0.421 | 5.253 → 5.156 (5.241) |
| 10 | TE | 50 | 0.079 → 0.121 | 2.720 → 2.722 |
| 8 | RB | 50 | 0.685 → 0.938 | 6.932 → 7.017 (6.847) |
| 8 | WR | 76 | 0.373 → 0.451 | 5.089 → 5.129 |
| 8 | TE | 46 | 0.080 → 0.112 | 4.167 → 4.162 |

- **Distance:** further in 3 of 3 weeks at RB, WR, TE and QB.
- **QB:** xfp only. Distance 0.036 → 0.052 in W8, 0.006 → 0.008 in W10, about 0 in W12.
- **Error against actual points:** mixed, about neutral pooled. Across the 3 weeks, RB 5.315 → 5.325, WR 4.458 → 4.444, TE 2.626 → 2.632.

Inputs on the changed rows, every week:
- **`om_b_snap_jump`:** further at every position (W12: RB 0.117 → 0.130, WR 0.118 → 0.173, TE 0.096 → 0.151).
  - Pooled over the 3 weeks, the stale jump correlates **0.18** with the true one at RB and WR, and **−0.12** at TE.
  - Its error against the true jump is 0.165, against 0.120 for the old 0.
  - Jumps revert to the mean, so last game's jump is a poor stand-in for this game's.
- **`om_b_snap_step`:** further everywhere, roughly double (for example RB 0.033 → 0.061).
  - The old 2-of-3 average kept the same earlier games as the truth. The shifted split changes both halves.
- **`xfp`:** further in 11 of 12 position-weeks (WR in W12 was the exception).
- **What the guard sees:** RB mean |jump| is 0.0735 complete, 0.0176 old and 0.0781 new. The column now looks normal row by row while being less accurate.

**Explaining two of the report's movers (CI snapshot, PHI, W14 rows):**
- In W12 Barkley played 17% of snaps (5 carries) and Shipley 83%.
- In W13 (stats out, snaps not) the roles flipped back: Barkley 13 carries and 23.8 points, Shipley 6 carries.
- The new code serves W12's jump: Shipley +0.48 (4.56 → 6.44), Barkley −0.35 (8.68 → 7.18). It also cuts Shipley's `snap4` 0.557 → 0.483 and lifts Barkley's 0.517 → 0.568.
- With W13's snaps the true jumps would point the other way. The old 0 was the better guess for both.

**Suggested fix:**
- Keep the old skip-the-missing-game behaviour for `snap4`, `snap_slope`, `xfp`, PFR and `b_snap_step`. It was closer to the truth and never tripped a guard.
- For the jump, keep the missing-value treatment (0), mark the row as having its last game unpublished by that source, and have the next-week and this-week column guards leave marked rows out of that column's statistic.
- If the matrix rule stays, at least don't apply it to the jump.

### Should-fix: the tests don't pin the wiring

Three of my 12 mutations survive (`scratchpad/rv_sj/mut.json`, via `scripts/dev/mutate.py`):
- **R6:** `_pfr_window` back on `win`.
- **R7:** `week_rows` xfp back on `win`.
- **R8:** `snap_slope` back on `chron`. The test expects 0.1, which W10–12 also gives.

The tests call `source_window` directly and never go through `week_rows`. The other 9 are caught: frontier `<=` in both modules, any team's record publishing the week in both, every game published, the later-week clause removed, no top-up, and the snap-step split on `past`.

### Notes
- **Thursday N+1 before Monday N.** Records from week N+1 make every game of week N count as published, so an unpublished Monday game would be treated as a true gap and the old hole comes back. That is no worse than before. In the cache, snaps had W12 complete before W13's Thursday game. It is more plausible for PFR, which is scraped.
- **Weeks here, kickoffs in the store.** `SourceWeeks` and `snap_published` work at week granularity; `features_store.AsOf.published` works by kickoff. Within the frontier week, a real gap after a later-published game is "unpublished" here and "published" in the store. Minor.
- **"No records at all counts as published."** Fine as a stand-in for missing data. Two edge cases:
  - An empty or header-only current-season snap file (season start), or the Week 2 rows before Week 1's snaps are out: own_model reads a jump from last season's final games. Same class as Blocker 2.
  - A failed xfp or PFR fetch (`{}` for the season): matrix values are unchanged, since none were readable before either.
- **Traded player whose only game with the new team is unpublished.** `scur` falls back to all of this season's games, old team included, so a snap step is computed where training (fewer than 3 games with the new team) had none. Minor.
- **Top-up and rule 3.** The top-up feeds only unweighted means (`snap4`, xfp, PFR). Shares, noise weights, `om_back` and `om_miss` are untouched. It can reach a game before an absence, but so can the role window itself.
- **Spikes** (`spikes.triggers`) still reads the hole: there is no snap trigger when the last game's snaps are unpublished. It never misfires. Leave it; moving it to the shifted rule would re-fire last week's step-up.
- **Other readers:**
  - `delivery.starter(snap4)` reads the topped-up `snap4`. Negligible.
  - The wrap's expected snaps (`row.snap4` for the reviewed week) read games before that week. Unaffected.
  - The ledger freezes whatever is served.
  - Fast builds reuse the full build's next-week values and fits. Consistent.
- **Code rules:** standard library only, no player-specific code (the tests use synthetic names), no model names in the code.

## What I ran
- **History, independently** (`scratchpad/rv_sj/hdiff.py`): own_model `add_fields` over all 54,946 packed graded rows (2020 to 2026 W12), previous commit against b9e2309. **0 differing values.** `om_b_snap_jump` is nonzero on 28,889 rows.
  - Structural check: every played team game in `History` counts as published, except the frontier (14 teams in 2026 W13).
- **Matrix** (`scratchpad/rv_sj/chk_struct.py`, in a scratch copy of the cache): `source_weeks` for snaps, xfp and PFR. All 3,760 team games with stats count as published except the same 14 frontier games.
  - `week_rows` inputs old against new for 2021 W3, 2023 W9 and 2026 W2, W3 (both fall back on last season), W6 and W13: **0 differences**. That covers byes and trades implicitly: with no unpublished game, `source_window` returns the role window itself.
  - So there is no fit, calibration, cache or `FIELDS_VERSION` consequence, and the benchmark matrix's history is unchanged.
- **Live replays** for Weeks 8, 10 and 12: old and new code, sources cut and complete (above).
- **Gate:** `python3 scripts/dev/gate.py --no-numpy` ran 2,380 tests, OK (61 skipped). `tests.test_matrix` and `tests.test_own_model` with numpy: 153 OK.
- **Mutations:** 12, of which 9 were caught.
- **Nothing shared was written:** all runs used `scratchpad/rv_sj/cache`, a copy of the shared cache without the venv. Nothing was committed or pushed.

## What I couldn't check
- **The blend's own output under each behaviour.** The trade-off behind Blocker 2 is blend served at RB with worse inputs against own_model as the fallback. Settling it needs a full replay of the blend with sources cut, which is a full build per week.
- **Real nflverse publication order** for Monday N against Thursday N+1, especially for PFR.
- **The Tuesday-to-Friday state for this week's rows.** It is the same mechanism, but I didn't replay it separately.
