# Review: key teammate in doubt (branch `claude/q-backup`, 13 Dec 2026)

This is an independent review of the five commits on `origin/main` (bfbbb80..7a6f9fb). I read the code against `origin/main`, not the author's report.

**Verdict: approve with fixes.** Three small fixes are committed on the branch, listed below. No served projection changes.

## What I checked

- **Statuses.**
  - Every status read goes through `status.py`: `category`, `expected_out`, `more_serious` and `norm`. An unknown string is questionable through `category`.
  - On a live build, `spikes._status_now` takes `more_serious(report, Sleeper)`, with the report winning a tie. That matches `status.merge` and `matrix.merge_live_report`, but it keeps the raw string so the "on IR" words survive.
  - A replay reads the week's report alone.
  - `waivers.mates_out` builds the report index from the shared `_report_index`, read only.
- **No double listing.**
  - Each teammate gets exactly one row from `mates_out`, in this order: gone, then pending ("hurt"), then expected out (out row), then the rest (doubt "questionable").
  - `triggers`/`key_mates` skip doubt rows, and `key_doubts` takes only doubt rows.
  - Doubtful is expected out, so it stays on the Out sign.
- **Hurt-pending moved off the Out sign.**
  - `waivers.mates_out` → `spikes.mates_out` has one consumer, the Players-to-gamble-on candidates in `waivers.build`. I grepped `mates_out`, `key_mate_out`, `mate_out` and `hurt_pending_ids`.
  - Stakes, bids, suggestions, returns, the matrix's teammate-out rows (`model._teammates_out`, `own_model om_mate_out`) and the with/without mix don't read it.
  - The page and `suggestions._kickoffs` read only row ids and kickoffs.
  - So the move changes only the gamble rows: words, sign, rate, and stopping at kickoff instead of at the final whistle.
- **Projections.**
  - None served change. `this_week` and `ros` are copied from the candidate. The new code touches only `spikes`, `fa_check.listed_ids` and the `questionable_add` refactor, which keeps the selection identical. `test_projection_is_ours_untouched` covers it.
- **`questionable_add` refactor.** It has the same ordering, filter and tie-break as the old inline loop. The `nm` it builds by default equals `questionable_line`'s.
- **Every league member's board.** The code runs in `waivers.build` per team, with no player-specific code.
- **Research (`scripts/research_q_backup.py`).**
  - Re-run against the 107 cached week files in the main checkout, it reproduces `reports/q_backup.json` exactly, and `DOUBT_RATE` and `DOUBT_BASE` match it.
  - It's point-in-time:
    - the event uses the final-report status, which is known before the game;
    - free-agent look and backup order come from `recent`, the pre-game form;
    - base rows include players who didn't play (114 of 485 in a sample week), so picking backups doesn't condition on playing;
    - only "usable" and "missed" use outcomes.
  - Small samples are reported honestly, with SEs and per-season counts. 2026 has n = 31 with 2 usable (6%), which is noisy, and the report says the sign is an option, not a gain.
- **Old tests edited.** All three changed for the right reason. A Questionable back is now a doubt row (and still not a key teammate out), and hurt-pending words now come from the doubt sign with ", so his backups could start".

## Findings, ranked

1. **Fixed (e332211): more than three backups were listed, and the sign inflated `score()`.**
   - A Questionable key teammate fired `mate_doubt` on *every* free agent in his group. A fourth, fifth or sixth backup therefore became a row (score 0.17), and could take the six top rows when few stronger signs fired.
   - Repro: six backs and one Questionable lead gave six rows, three of them without `key_mate_doubt`.
   - Its usable-start rate, which is level with no sign (17% vs 18%), was also multiplied into `score()` as a beat-his-level chance, so it lifted stacked rows.
   - Now a row whose only sign is `mate_doubt` is kept only when surfaced, and `score()` skips the sign (`spikes.UNSCORED`).
   - Tests: `test_no_fourth_backup` and `test_doubt_sign_adds_nothing_to_the_score`. Each fails when its fix is reverted.
2. **Fixed (15abb95): the page label and a repeated number.**
   - The signs line showed "hit 17%" under the label that means "beat their level", and the history line repeated "usable start 17%".
   - Rows now carry `rate_label` ("usable start" for this sign, otherwise `None`), and `spikeRow` shows `usable start 17%`.
   - The history line keeps two other numbers: the starter missed N%, and N% usable when the starter sat. It replaces the 18% base number with words: "no more often than a free agent with no sign". That holds for both kinds (Questionable 17%, hurt 14%, both ≤ 18%).
   - Test: `test_rate_is_labelled_usable_start_and_not_repeated`.
3. **Fixed (d993a09):** the `research_q_backup.py` docstring named `spikes.RATE["mate_doubt"]`, but the constants are `DOUBT_RATE`/`DOUBT_BASE`.
4. **Open, low: the hurt kind's rate covers every injury.** The hurt rate (missed 44%, usable 14%) is measured on everyone who left early and is on the report. The live hurt-pending state is concussions only (`returns.HURT_SERVED`); other injuries keep the Out curve and so stay on the Out sign. The concussion subset may differ, but the n is too small to split. Worth a line in `reports/q_backup.md` at the next research pass.
5. **Open, low: the "starters first" rule overrides a stronger sign's reason.** A surfaced in-doubt row that also has a stronger sign (for example a snap jump) leads with the in-doubt reason and its 17%. This is the owner's "possible new starters lead" rule applied to "may start". It's defensible, but not obviously what he meant for a Questionable starter. Owner's call.
6. **Open, note: the clock is needed.** With `now=None`, `game_started` is False and the sign never stops. `waivers.build` always passes `now`, so this has no live effect.
7. **Open, note: replays changed slightly too.** With the week's report present, a replay's out rows now read the report instead of today's Sleeper file. That is more correct point-in-time.

## Tests run

- With numpy hidden (a `numpy.py` raising ImportError on `PYTHONPATH`): `tests.test_q_backup`, `test_offline`, `test_hurt_this_week`, `test_switch_views`, `test_fa_check`, `test_team_news`, `test_waivers_plays` and `test_week_timing_j467` ran 328 tests, all OK.
- `python3 -m unittest tests.test_page` (browser smoke, after the label fix): 78 tests OK (2 skipped), 678 s.
- Mutation checks on the fixes: reverting either fix in 1 fails a test, and so does reverting the label in the page.
