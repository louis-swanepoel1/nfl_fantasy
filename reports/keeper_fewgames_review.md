# Review: few-game carryover (`keepers.carry_ppg`), Dec 2026

## Verdict

**Ready.** The numbers reproduce exactly from `scripts/research_keeper_fewgames.py`. The control
scores exactly 0. No fold sees its target. The rule passes the 2-SE path in keeper units. Nothing
needed fixing. The open items are a research-queue candidate (finding 5) and some notes.

Branch `claude/keeper-fewgames` (ff6b213, 5cb7881, 37e6191, 543dd10), against `claude/keeper-stash`.

## Findings

1. **Point in time: pass** (info). `research_keeper_fewgames.py:27`: each cut table is
   `season_table(s, c)`, which reads Weeks 1..c only (`keepers_fit.py:65`). Each target t gets its
   own `fit_carryover(pairs, t)`, which keeps pairs with target < t (`keepers_fit.py:185`). Checked:
   the 2022 fold fits on {2021}, and the 2026 fold on {2021..2025}. Age is taken at the target
   season. The 2026 target is partial (Weeks 1–13), which the report says.
2. **Replacement level isn't refitted per fold** (low, open). `research_keeper_fewgames.py:16`
   uses today's `params["replacement"]` in every fold. Both arms share it, so it doesn't favour the
   rule, but the points-above-replacement clip uses a level that later seasons helped set. This is
   unlikely to change the sign.
3. **Five folds, not six** (low, open). The rolling origin runs over 2022–26 because the first pairs
   target 2021. The fold check is "a win in 5 of 5" rather than "4 of 6". The 2022 fold is fitted on
   one season. The rule clears the bar either way.
4. **Control and SEs: pass** (info). Base vs base scores 0.00 with no z, n 4,510. On the 4,227 rows
   with 4+ games, the rule vs base also scores exactly 0. SEs are cluster-robust by player
   (Σ over clusters of (Σ dᵢ − kᵢ·d̄)²). That is the right unit here, because one player recurs
   across cuts and seasons; team-game clustering is for weekly rows. Every season is better in keeper
   units: 2022 z 3.2, 2023 3.1, 2024 1.1, 2025 3.6, 2026 2.7. In raw points 2024 is level (+0.04%,
   z 0.03).
5. **Over-shrink at early cuts** (medium, open; research queue). Raw-points bias on 1–3-game rows,
   rolling origin, today → with the rule:

   | Cut | n | Bias in points above replacement | Bias in raw points | Error gain (points above replacement) |
   |---|---:|---:|---:|---:|
   | Week 6 | 122 | −0.8 → −8.9 | +14.2 → −38.3 | +26.8% (z 3.7) |
   | Week 9 | 70 | −0.9 → −6.5 | +28.0 → −21.8 | +27.7% |
   | **Week 13** | 42 | **+4.5 → −1.8** | **+52.0 → −7.5** | +57.0% (z 4.5) |
   | Full season | 49 | +6.4 → +0.4 | +62.6 → −8.0 | +79.7% |

   At Week 13 the 1–3-game rows split by games played: 1 game −21.8, 2 games −14.4 and 3 games
   +8.8 in raw points (n 14/11/17). For keeper units at Week 13 the rule is close to unbiased. That
   is the live use now (Weeks 13–14, and the keeper verdict in August reads the full season). **No
   reason to hold it.**

   Early in a season, Weeks 1–9 next year, it under-rates players who were hurt early and come back.
   The rule still wins on error there, but by less. A candidate for the research queue: let the
   floor depend on the cut, e.g. max(games, min(4, team games × k)), or refit the carryover on cut
   rows. Test it rolling origin on the same rows.
6. **K/DEF go through the rule untested** (low, open). `keepers.py:490` shrinks every position. The
   research covers QB/RB/WR/TE only. K and DEF are never keepers, so only their chart `par` could
   move, and with 1–3 games that is rare. Harmless, but untested.
7. **The games term still reads the real games** (low, note). `keepers.py:492` (`delta_games ×
   games/17`) keeps the true count, so the "zero-point games" reading is only partial. It was tested
   as built, so there's nothing to change.
8. **One method per quantity: pass** (info). The runtime has one caller, `keepers.player_value`
   (`keepers.py:871`). League keepers, `waivers.keeper_context`/`keeper_loss` (through
   `league_context` rows), stashes and `trades.py:703` all read its row. The other `K.project`
   callers are offline:
   - `keepers_fit.py:220`, on 4+-game pairs, so unaffected;
   - `keepers_fit.py:533`, the `evaluate_prospect` baseline. Now shrunk; the report re-checked that
     the adoption holds;
   - `research_keeper_option.py:98` and `prospect_rb_check.py:55`, research only.

   The prospect path reads raw `ppg` (`keepers.py:877`). The displayed `ppg` is the real one
   (`keepers.py:888`; `index.html:1755`, `2102`, `2117` and `2148`), as `FewGames.test_every_view_reads_it`
   asserts.
9. **The stash gate is now belt-and-braces** (low, open). `waivers.py:1399-1403` still requires 4+
   games for a carryover stash suggestion. Its comment ("outside the fit") is still true. Whether to
   lift the gate is the chief of staff's call, as the report says.
10. **Tests: pass** (info). Each of these mutations of `keepers.py` makes `tests.test_keepers` fail:
    - removing the `carry_ppg` call in `project` (2 failures);
    - a floor of 3 instead of `CARRY_MIN_GAMES` (1 failure);
    - `CARRY_MIN_GAMES = 6` (2 failures).

    Hard-coding 4 for the constant is an equivalent mutant. Gate:
    `python scripts/dev/gate.py --no-numpy` after clearing `__pycache__` ran 2,457 tests, OK
    (67 skipped).

## Reproduction

Run the committed script's `evaluate`/`summ` on the cached tables, with extra filters for the
control, the cut × games bias table and the fold membership. Results: pooled +1.69% (z 5.5);
1–3 games +35.8% (z 6.3). Both match the research report.
