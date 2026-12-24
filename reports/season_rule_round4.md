# Season rule, round 4: a hurt QB reads one curve, the Out curve, both weeks (24 Dec 2026)

Registered before any code ran: `reports/registry/season_rule_r4_20261224.jsonl`, idea `season_rule_r4`, primary `qb_out_curve_both_weeks` (an implementation outcome, conditions (a) to (g)), three diagnostics. Nothing was scored and `protocol.verdict` was not called: this is the owner's decision applied to code, not an adoption verdict. Independent review: pass, no blocking finding.

**Miss size and pick-right.** Neither could be scored. QB hurt rows have no saved points rows: the points records (`ret_hurt_ros.json`) hold 860 rows, WR 414, RB 258, TE 188, QB 0. The games-until-back records (`ret_hurt_rows.json`) hold 483 QB rows, 39 of them concussions, but no points. No fit was run to get them.

## What the chief of staff asked

Round 3 passed review with one owner decision left (24 Dec option card: "Out curve both weeks (Recommended)"): a QB hurt in the game just played, concussion included, must not read the hurt-family chance for later weeks either, so his chance never jumps from 38% next week to 0% this week. RB, WR and TE keep the family exactly as before; kickers unchanged.

## What changed and why

- **Old (ae5f17c2):** the later-weeks rule (`HurtServed.later`) looked at the body part only. A QB concussed in the game just played got flags {week: no, later: yes}: this week he read the Out curve (0 for his next game), later weeks the whole family (38% for the next game while this week's games were still on). Once that game became "this week" it fell to 0 until the report ruled.
- **New:** one curve, the status-only Out curve, this week and every later week. One general rule, no position named in code: a position the fitted table judged for this week and did not serve (`hurt_served.week.pos[pos].served` false; today only QB) is not served later either. `HurtServed.later(body, pos)` returns false for it, `flags` gives None, `Returns.hurt_curve` gives None and the card reads the Out curve (`scripts/returns.py`, `week_pos_off`).
- **The rule follows the table:** if a refit ever serves QB this week again, QB returns to the family for this week and later weeks together (tested with the patched table).
- **What a concussed QB reads now** (test league, Week 12, played this week's game, Out now): Week 13 0%, Week 15 24%, Week 16 50%, Week 17 66% back, each at a starter's level (4.79 points at 24%), never falling. Card note: "Out, no timeline: 24% back by Week 15, 66% by Week 17." He is not "in doubt" and carries no hurt mark. This is what every other QB injury already read.

## What did not change

RB, WR and TE concussions still read the family whole; their other injuries still read the week-only curve. Kickers (no this-week row in the table) and a parameter file with no table read as before. `data/returns_params.json` is byte-equal to ae5f17c2; no fit, no build. No switch moved. The rule tag `protocol.RULE` is still `season-equal-r2-2026-12-24`. `scripts/waivers.py` and `BACKLOG.md` untouched.

## Before and after (first four games of the curve the card reads, committed table)

| Cell | ae5f17c2 | Now |
|---|---|---|
| QB concussion | flags {week no, later yes}; family 0.3757 / 0.5595 / 0.6939 / 0.8315 | flags None; Out curve 0.0001 / 0.2393 / 0.4954 / 0.6619 |
| QB ankle, other named injuries, unnamed, unknown body part | Out curve | same |
| RB / WR / TE concussion | family whole (RB 0.4960 / 0.6582 / 0.7749 / 0.8385; WR 0.4855 / 0.7036 / 0.8017 / 0.8793; TE 0.4959 / 0.6832 / 0.8017 / 0.8778) | same |
| RB / WR / TE other injuries | week-only curve (RB ankle 0.5223 / 0.5223 / 0.5223 / 0.5546) | same |
| K concussion | family 0.4739 / 0.6501 / 0.7584 / 0.8488 | same |
| K other injuries | Out curve | same |

The review recomputed this independently: 1 of 56 cells differs (QB concussion).

## Every registered variant

| Variant | Kind | Result |
|---|---|---|
| `qb_out_curve_both_weeks` | primary | **Pass**, all of (a) to (g); see below. |
| `reading_diff_before_after` | diagnostic | 20 cells (QB/RB/WR/TE/K x concussion, ankle, unnamed, unknown body part): only QB concussion changed, as expected. |
| `qb_later_points_and_pairs` | diagnostic | Not saved: 0 QB points rows (counts above). Miss size and pick-right not scored; no fit run. |
| `live_effect_count` | diagnostic | None reachable: no saved board (`data/board.json`, `data/ledger_board.json`, `data/boards/*.json`) in the worktree or the main checkout. |

Primary, condition by condition:

- (a) A concussed QB, listed Out, report pending: this week equals the Out curve's game 0, every later week equals `status_curve(model, 'Out')`, neither equals the family, never falling (`TestOutCurveBothWeeks.test_a_qb_reads_the_out_curve_this_week_and_later`).
- (b) RB, WR and TE concussed: flags, served curve and card weeks as at ae5f17c2; RB ankle still reads the week-only curve (`test_receivers_keep_the_family`).
- (c) Kicker flags and curve equal ae5f17c2's values, hard-asserted; `HurtServed(None)` unchanged for every position (`test_a_kicker_and_a_file_with_no_table_are_unchanged`).
- (d) With QB served in the patched table, QB follows the family again; making WR unserved gives None too (`test_the_rule_follows_the_table`). `tests/test_cards_absence.py` is untouched and its three QB-in-the-hurt-state tests pass unmodified.
- (e) Mutation: `later` set back to `return body in self.later_body` fails the new tests ("{'week': False, 'later': True} is not None"; build: 2 of the 4 new tests; review's run: 4 failures including the two updated earlier tests). Restored; all pass.
- (f) Gate and docs_check: below.
- (g) CLAUDE.md's hurt line corrected (one line); the replaced line is in `reports/rules_detail.md` word for word under "Replaced in CLAUDE.md, 24 Dec 2026"; `BACKLOG.md` untouched; earlier registry files byte-equal; nothing pushed.

Two earlier tests pinned the old QB reading and were updated: `test_qb_left_the_served_positions_under_the_season_rule` (QB concussion flags now None) and `test_a_qb_and_a_kicker_read_the_same_family`, renamed `test_a_receiver_and_a_kicker_read_the_family_a_qb_the_out_curve`.

## Review

Independent read-only review of ae5f17c2..bdef254e: **pass, no blocking finding**, so the fix round changed no code. Left open (non-blocking):

1. The "not played yet" half of the QB test does not tell old from new at card level (the fixture is not in the hurt spot there); the path is still covered by the `hurt_curve` assertion in the same test. Optional: also assert `hurt_curve(..., played_now=True)` is None.
2. In owner words: a QB concussed in a game already played this week now reads 0% next week (was 38%) and 24% the week after (was 56%) until the report rules. No code change.
3. A this-week table row with no "served" key counts as not served later too, consistent with how this week reads it; the fit always writes the key. No fix needed.

## Gate

`python3 scripts/dev/gate.py --no-numpy` on bdef254e (the head holding all code, tests and docs; the commit that adds this file and the primary's registry line changes reports only): 152 modules, 3,838 tests, 0 failures, 0 errors, 89 skipped, 529 s (started 19:52 SAST, finished 20:01 SAST). Round 3 had 3,834 tests; the 4 more are the new `TestOutCurveBothWeeks`. `python3 scripts/dev/docs_check.py` on bdef254e: missing lines and tokens 0. The eight touched suites with numpy hidden: 259 tests OK, 4 skipped.

## Files touched since ae5f17c2

`scripts/returns.py`, `tests/test_hurt_last_game.py`, `CLAUDE.md`, `reports/rules_detail.md`, `reports/registry/season_rule_r4_20261224.jsonl`, this file, and one pointer line in `reports/season_rule_rescore.md`.

Not pushed, not merged; `blend-train` untouched. The PR is the chief of staff's to open.

Final check: `python3 scripts/dev/docs_check.py` on 4f1e4d1a (the commit adding this report and the primary result, reports only): missing lines and tokens 0; the gate was not run a third time.

## Project manager's check (24 Dec 2026, on 70712f9d)

- **Gate re-run on the final head** (70712f9d, numpy hidden, network blocked): 152 modules, 3,838 tests, 0 failures, 0 errors, 89 skipped, 510 s. `docs_check.py`: missing lines and tokens 0.
- **Reading table recomputed** from `git show ae5f17c2:scripts/returns.py` against the head on the committed table (7 positions x 8 injuries): 1 of 56 flag cells differs, QB concussion ({week no, later yes} to None). A parameter file with no table: no difference.
- **Mutation repeated in place** (`later` back to the body-only rule): 4 failures in `tests.test_hurt_last_game` (2 new, 2 updated tests); restored, 56 pass.
- **Archive:** the one CLAUDE.md line that changed is in `reports/rules_detail.md` word for word. Registry: only the round 4 file changed, 8 lines added, 0 removed. `data/`, `tests/test_cards_absence.py` and `BACKLOG.md` are equal to ae5f17c2; no switch moved (this round has none). Nothing pushed.
- **Miss size and pick-right:** not scored, as registered: 0 QB points rows are saved, and the change is the owner's decision, not an adoption verdict (`protocol.verdict` not called).
