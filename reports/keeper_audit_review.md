# Keeper audit: independent review

Review of 13 Dec 2026 of `claude/keeper-audit` (a476883, 752f24c, e7814cc, 01cb59b), checked against Sleeper's own data (the league chain 2023–26 through `previous_league_id`, every draft's picks with `is_keeper`, each season's final rosters), not the audit's report.

**Verdict: approve with fixes.** The three fixes are correct, general and tested. Two defects fixed here: the real board store written by tests (57bbd80) and "a" for two picks in the new verdict line (72a6453).

## 1. Two seasons in a row: the evidence

Sleeper's drafts show keepers in 2024 (14), 2025 (20) and 2026 (17); 2023 had none. Sleeper doesn't enforce the limit (no setting for it), so the league's own choices are the evidence.

**Kept in 2024 and 2025, then in 2026:**

| Player | Held at the end of 2025 by | His 2026 keeper cost | What happened in 2026 |
|---|---|---|---|
| De'Von Achane | roster 2 | round 4 | Not kept (roster 2 kept nobody); drafted 1.12 by roster 12 |
| James Cook | roster 4 | round 6 | Not kept (roster 4 kept Rice r5, Warren r7); drafted 1.08 |
| Kyren Williams | roster 5 | round 5 | Not kept (roster 5 kept Kraft r7, Prescott r9); drafted 2.10 |
| Sam LaPorta | roster 6 (kept by roster 4 in 2024: the limit followed him) | round 5 | Not kept (roster 6 kept nobody); drafted 4.11 |
| James Conner | nobody | — | Not drafted |

- None of the 4 rostered players was kept, though 3 were obvious keeps at their cost. Of the 2025 keepers kept only once, 7 of 15 were kept again in 2026.
- No player has been kept three seasons running.
- **Kept in 2025 and 2026:** Chase Brown, Ladd McConkey (kept by roster 11), Jayden Daniels (kept by roster 1, on the owner's roster now; all three are the owner's today, as the audit says), Brock Bowers, Christian McCaffrey, Bucky Irving and JSN. The code bars all 7 for 2027, which matches what the league did in 2026.

**Strength: strong.** The limit was applied in 2026 to players kept in 2024 and 2025, across teams. The only way the 2027 count could start fresh is a rule change for 2027. CLAUDE.md's "Keepers: two a team, from 2027" doesn't fit Sleeper either: keepers ran in 2024–26. Worth one question to the commissioner; the code needs no change.

Also seen, outside this review: 7 of 51 historical keepers didn't cost the round before (e.g. McCaffrey, a 2024 first-rounder, kept in round 7 in 2025; Burden, a 2025 11th, kept in round 7 in 2026). That fits the old rule where a drop reset the cost to round 7, or a commissioner's edit. The 2027 rule (a drop doesn't reset) is CLAUDE.md's.

## 2. The three fixes

| Commit | Correct | General, every board | Test fails if reverted |
|---|---|---|---|
| a476883 "Not checked this build" | Yes. `checked.consecutive` needs this season and the one before; a fallback to this season's draft alone shows the note | Yes: `keepers_block` per team, same history | Yes (old `len(kept) > 1` formula fails) |
| 752f24c names the keeper a trade back allows | Yes; reads `best_with` from `reacquire` | Yes | Yes |
| e7814cc renewal warning | Yes: only on a `complete` league, one cached call a day, matched on `previous_league_id` | Yes: a gather warning, copied to every board's `base_warnings` | Yes for `successor_league`; the `build_board` wiring has no test |

- The 2026 league already has a clone on Sleeper (`latest_cloned_to`: "Choppy TD's", season 2026, `previous_league_id` null). `successor_league` correctly ignores it.
- **Fixed (72a6453):** the verdict said "with a 2027 6th traded back" when two keepers need two picks there. It now says "two 2027 6ths", like the trade text.
- Left as is:
  - With both a blocked round and a worth-it round, the blocked line still wins and can say "no one else beats his pick". Rare.
  - The renewal warning is about 50 words at the top of every board. It could be half that.

## 3. The board store

**Confirmed, and the audit's own test runs did it.** `league_boards.build_others` and `teams_index` took `store=STORE` as a default argument, bound at import. `tests/test_ledger_wide.BuildOrder` (three tests) runs `build_board.main` with `LB.STORE` patched, but `main` calls `build_others` without a store. So the fixture's roster-2 board ("Rivals", Week 5, `generated_at` 2026-10-09) went into the real `.cache/boards/2.json`. The worktree's `.cache` is a symlink to the main checkout's, so the audit's gate runs at 19:32 and 19:41 wrote it. Reproduced: one run of `BuildOrder` moved the file's mtime.

**CI:** the offline tests run before the data cache is restored. The restore normally overwrites `2.json` from the archive. On a cache miss, or an archive without that team's board, the fake survives. A build that doesn't rebuild roster 2 (team-news builds, budget 0; most regular builds) would then publish it as that team's last good board, and the save step would carry it on.

**Fixed (57bbd80):** the default store is read at call time (`_store`), so patching `STORE` covers every call. Test: `test_league_boards.OwnerFirst.test_a_test_build_never_writes_the_real_board_store` runs `build_board.main` with `STORE` patched and checks that the real store is unchanged. It fails with the old defaults. The full offline gate now leaves `.cache/boards` unchanged.

**Local cache:** `/home/user/nfl_fantasy/.cache/boards/2.json` is still the fixture. The next local build that rebuilds roster 2 replaces it. Until then, a local build with `--others-budget 0` would copy it into `data/boards/2.json`.

## Findings, ranked
1. **High (fixed 57bbd80):** tests wrote the real last-good board store; a CI cache miss could publish a fake board.
2. **Low (fixed 72a6453):** "a" for two picks in the trade-back verdict.
3. **Low:** the audit says the overwrite "didn't come from this audit". It did, through its test runs.
4. **Low:** the renewal warning's `build_board` wiring has no test, and the text is long.
5. **Info:** CLAUDE.md's "from 2027" for keepers conflicts with keepers in 2024–26 (owner or commissioner to confirm).

## Tests run (numpy hidden)
- `test_keepers`, `test_keeper_stash`, `test_draft_board`, `test_league_boards`, `test_ledger_wide`, `test_public_board`: 160 OK.
- Each of the audit's three tests fails when its fix is mutated (4 mutations).
- The full offline gate (`OFFLINE_TESTS`): 2,817 OK (77 skipped), 211 s, with `.cache/boards` unchanged before and after.
