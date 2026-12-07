# Review: a claim valued from a later week (branch `claude/shaheed-why`)

**Verdict: ready after fixes.** The fix (cdb7866, 9f54edd) does what it says for a waiver claim; the
review found one regression for free adds and two wrong reasons for K/DEF switches, all fixed in
ae109cc with tests. One open item: the `DropCost` tie-break (finding 7), which predates the branch.

Scope: `git diff origin/main...HEAD`: `scripts/suggestions.py` (`waivers_plan`, `from_later_week`,
`from_week_text`) and `tests/test_suggestions.py`.

## Findings

1. **Free add from next week read "Add now" (regression).** High. Fixed in ae109cc.
   - Where: `scripts/suggestions.py` `waivers_plan`, the `if now:` text.
   - A `kind: "now"` step (a free agent) gets `from_week > week` when his game has already kicked off (`waivers.helps_this_week` is False once `ko <= now`, `scripts/waivers.py:252`).
   - Before the branch, the add's kickoff was the deadline, so a board built after it used the "Claim X at the next run" wording.
   - The branch removed the deadline and the after-kickoff wording, so the board read "Add Gainwell now, drop Warren", "Starts now, +2.9 a week from Week 13 (the claim lands after his Week 12 game)". That breaks rule 8 and the page rule that no "Add now" is shown after kickoff.
   - Fix: a later-week `now` step that isn't on bye says "Claim X at the next run, drop Y". On bye, "Add X now" stands. Test: `test_a_free_add_from_next_week_is_a_claim_at_the_next_run`.
2. **DEF/K bye looked up in RB/WR/TE targets only.** Low. Fixed in ae109cc.
   - Where: `from_week_text`.
   - The reason read `waivers.targets`, so a K/DEF switch on bye said "the claim lands after their Week M game".
   - Fix: `_add_row` also reads `defense`/`kicker` `pivot` and `stream` rows, which carry `bye` (`scripts/waivers.py:2342`).
3. **K/DEF valued from next week because my slot is locked.** Medium. Fixed in ae109cc.
   - Where: `from_week_text`.
   - For K/DEF, `first = wk + 1` also when my own K/DEF's game has kicked off (`scripts/waivers.py:2329`, `locked`). The text then claimed "the claim lands after their Week M game", which is false when his game is later.
   - Fix: the reason is now "your DEF's Week M game has kicked off" when my slot's kickoff (`_slot_kickoff`) is at or before `generated_at`. Test: `test_a_kdef_switch_from_next_week_gives_its_own_reason`.
4. **from_week semantics and keys.** Checked, no issue.
   - `from_week` is a scalar week, not a week-keyed dict, so `weekkeys.py` doesn't apply. `num()` takes int or str.
   - The RB/WR/TE step (`scripts/waivers.py:1734`, rows always carry `ros_from_week`, `:2448`) and the K/DEF switch step (`:1517`) set it.
   - Stream and fallback steps (`:1581`, `:1606`, `:1619`) don't. They read as `None`, so the rule is off for them, which is correct because they are this-week moves.
   - `later_only` also requires `not week_only(s)`, so a this-week-only step keeps its deadline.
5. **K/DEF switches: no duplication or contradiction.** Checked, no issue.
   - `waivers_kdef` skips any add already in the plan (`planned`, `scripts/suggestions.py` ~line 871), so a switch is said once.
   - The plan line ("from Week N …") agrees with the advice text from `scripts/waivers.py:2558` ("… rest of season from Week N").
   - The switch's `after_drop_plays` stakes branch runs before the new code and is unchanged.
6. **Rest of the checklist.** Checked, no issue.
   - A claim that lands before kickoff keeps its deadline and its after-kickoff words (the branch's test covers this).
   - The bye wording is right, and DEF reads "their"/"they are".
   - No text names the owner's team; "your DEF" is the board's own team.
   - The post-kickoff rule holds: a later-week claim has `kickoff_utc: None`, so the page's `renderSuggestions` (`index.html:912`) keeps it, which is correct because the claim still stands. The step's importance is simulated from `first` (`scripts/waivers.py:2463`), so its class is "Starts soon" and not "Starts now", and the plan lines don't contradict each other.
7. **`DropCost.key` starter tie-break never fires in `best_drop`.** Low. Open; not fixed, as briefed. Confirmed.
   - `DropCost.key` reads `bool(d.get("starter"))` (`scripts/waivers.py:1184`).
   - The initial sort passes `{**p, "starter": p["id"] in lineup_ids}` (`:2366`).
   - The target's drop calls `dcost.best_drop([...drops...])` (`:2383`) on `drops`, which are player cards from `as_drop`/`price_card` (`:2131`, `:888`). Those cards have `slot` but no `starter` key (built in `scripts/model.py`), so the term is always False there.
   - Impact is small: with `now=True` the starter's this-week loss is already in `loss()`, so only exact ties are affected.
   - Fix when wanted: pass the same `starter` flag in `best_drop`'s candidates, or derive it in `key` from `lineup_ids` held on `DropCost`.

## Checks

- Breaking the rule fails the tests. With `later_only = False`, 3 tests fail. With `fw >= bw` in `from_later_week`, the branch's test fails. The code was restored after each run.
- `python scripts/dev/gate.py --no-numpy`, run after clearing `__pycache__`: 84 modules, network blocked, numpy hidden. 2424 tests, OK (65 skipped).
