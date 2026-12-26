# CLAUDE.md split into topic rules files (26 Dec 2026)

Owner, 26 Dec 2026: "Split it, rules unchanged (Recommended)" (reports/owner_decisions.jsonl): CLAUDE.md is split so each agent loads only the parts its job needs; the rules stay word for word, moved into topic files loaded by path; the chief of staff checks nothing is lost.

Pre-registered primary: `reports/registry/rules_split_20261226.jsonl`, idea `rules_split`, primary `verbatim_move_6_files` (commit 42d772ba). Docs-only: no MAE or pick-right exists, so none is claimed. The measure is pass/fail. **Verdict: PASS, (a) to (i).**

## What moved (BASE = origin/main CLAUDE.md at a4632db9)

| File | BASE lines | Section |
|---|---|---|
| `.claude/rules/keepers.md` | 20-25 | League › Keepers (the sub-bullets under the Keepers lead, line 19 stays) |
| `.claude/rules/blend.md` | 37-56 | The objective and the model › The blend (the sub-bullets; lead line 36 stays) |
| `.claude/rules/injuries.md` | 69-81 | The objective and the model › Value (the chance-of-playing sub-bullets; lead line 68 stays) |
| `.claude/rules/auto-subs.md` | 94-98 | Decision rules › 5. Auto-subs and late swap (lead line 93 stays) |
| `.claude/rules/waivers.md` | 102-113 | Decision rules › 8. Waivers (lead line 101 stays) |
| `.claude/rules/page.md` | 142-144, 147-181 | Page (Phone first 141, Decision first 145, KISS 146 stay) |

Each rules file repeats its `## ` section heading, the only line allowed in two files. Every other line stays in CLAUDE.md.

## Sizes (from `rules_split_check.py`; tokens = bytes / 4.1)

```
file                                  bytes  lines  tokens  paths
CLAUDE.md (base)                    120,039    225  29,278       
CLAUDE.md (new)                      52,184    138  12,728       
.claude/rules/auto-subs.md            4,325     20   1,055     10
.claude/rules/blend.md               14,114     48   3,442     23
.claude/rules/injuries.md             8,398     38   2,048     20
.claude/rules/keepers.md              5,564     20   1,357      9
.claude/rules/page.md                26,810     85   6,539     42
.claude/rules/waivers.md             14,748     42   3,597     25
total new                           126,143    391  30,767       
```

CLAUDE.md goes from 120,039 to 52,184 bytes (-57%), 225 to 138 lines. An agent whose files match no rules file loads about 12.7k tokens instead of 29.3k.

## Paths per rules file

- **page** (42): `index.html`, `scripts/display.py`, `scripts/suggestions.py`, `scripts/future.py`, `scripts/coming.py`, `scripts/sched_view.py`, `scripts/start_sit.py`, `scripts/with_without.py`, `scripts/draft_board.py`, `scripts/wrap.py`, `scripts/wrap_live.py`, `scripts/gameclock.py`, `scripts/team_usage.py`, `scripts/fa_check.py`, `scripts/later_weeks.py`, `scripts/league_boards.py`, `scripts/trades.py`, `scripts/trade_tools.py`, `scripts/spikes.py`, `tests/test_page.py`, `tests/smoke*.mjs`, `tests/test_display.py`, `tests/test_public_board.py`, `tests/test_words.py`, `tests/test_suggestions.py`, `tests/test_future.py`, `tests/test_sched_view.py`, `tests/test_start_sit.py`, `tests/test_with_without.py`, `tests/test_draft_board.py`, `tests/test_wrap*.py`, `tests/test_gameclock.py`, `tests/test_week_timing_*.py`, `tests/test_timing_model.py`, `tests/timing_fixture.py`, `tests/test_team_usage.py`, `tests/test_fa_check.py`, `tests/test_league_boards.py`, `tests/test_league_now_card.py`, `tests/test_trade*.py`, `tests/test_sell_line.py`, `tests/test_later_weeks.py`
- **keepers** (9): `scripts/keepers.py`, `scripts/keepers_fit.py`, `scripts/season_state.py`, `scripts/trades.py`, `scripts/prospect_*.py`, `scripts/research_keeper_*.py`, `tests/test_keeper*.py`, `tests/test_carry_games.py`, `tests/test_season_rollover.py`
- **blend** (23): `scripts/blend_model.py`, `scripts/blend_live.py`, `scripts/train_blend.py`, `scripts/dev/train_weekly.py`, `scripts/features_store.py`, `scripts/fs_*.py`, `scripts/fsg/**`, `scripts/line_estimate.py`, `data/models/blend_*/**`, `data/blend_switch.json`, `.github/workflows/train_blend.yml`, `tests/test_blend*.py`, `tests/test_fs_*.py`, `tests/test_features_store.py`, `tests/test_bakeoff*.py`, `tests/test_hi_line.py`, `tests/test_lean_params.py`, `tests/test_ret_lean.py`, `tests/test_rain_*.py`, `tests/test_trigger_recent.py`, `tests/test_wr_*.py`, `tests/test_line_*.py`, `tests/test_train_workflow.py`
- **injuries** (20): `scripts/returns.py`, `scripts/returns_fit.py`, `scripts/status.py`, `scripts/matrix.py`, `scripts/play_calib.py`, `scripts/plays_hurt.py`, `scripts/delivery.py`, `scripts/ret_note.py`, `scripts/with_without.py`, `tests/test_returns.py`, `tests/test_status.py`, `tests/test_hurt_*.py`, `tests/test_ruled_long_term.py`, `tests/test_play_calib*.py`, `tests/test_plays_hurt.py`, `tests/test_delivery.py`, `tests/test_cards_absence.py`, `tests/test_practice_note.py`, `tests/test_ret_note.py`, `tests/test_matrix*.py`
- **auto-subs** (10): `scripts/model.py`, `scripts/lineup.py`, `scripts/sim.py`, `scripts/status.py`, `scripts/suggestions.py`, `tests/test_auto_sub.py`, `tests/test_sub_slot_value.py`, `tests/test_lineup.py`, `tests/test_words.py`, `tests/test_status.py`
- **waivers** (25): `scripts/waivers.py`, `scripts/bid_value.py`, `scripts/bid_value_eval.py`, `scripts/bid_eval.py`, `scripts/stakes.py`, `scripts/go_for_it.py`, `scripts/good_stash.py`, `scripts/block_value.py`, `scripts/week_value.py`, `scripts/team_weight.py`, `scripts/playoff_weight.py`, `scripts/kdef.py`, `tests/test_waiver*.py`, `tests/test_bid_*.py`, `tests/test_stakes.py`, `tests/test_go_for_it.py`, `tests/test_block_value.py`, `tests/test_stash_next.py`, `tests/test_add_bar.py`, `tests/test_drop_rank.py`, `tests/test_playoff_week_first.py`, `tests/test_playoff_weight.py`, `tests/test_team_weight.py`, `tests/test_keeper_stash.py`, `tests/test_decision_bars.py`

## Checker output (final lines)

```
$ python3 scripts/dev/docs_check.py --base origin/main
base origin/mai
check                                                                     items  missing
CLAUDE.md lines                                                             212        0
BACKLOG.md lines                                                           1210        0
CLAUDE.md rule tokens                                                      1506        0
  backticked names not in new CLAUDE.md (in rules_detail; info)             877      470
  of which found in a .claude/rules file (info)                             877      470
BACKLOG '[ ]' lines                                                         281        0
  of which ticked in the archive with a citation (info)                       0        0
uncited '[ ]' lines in the archive                                            5        0
missing lines and tokens: 0

$ python3 scripts/dev/rules_split_check.py --base origin/main
rules split: 0 missing, 0 errors
```

## Exceptions: lines in CLAUDE.md not in BASE (7, verbatim)

1. ``   - **Keeper rules:** `.claude/rules/keepers.md`, loaded with `scripts/keepers.py`, `scripts/keepers_fit.py`, `scripts/season_state.py`, `scripts/trades.py`, `scripts/prospect_*.py`, `scripts/research_keeper_*.py`, ... (its `paths:`); read it before changing keepers. ``
2. ``   - **Blend rules:** `.claude/rules/blend.md`, loaded with `scripts/blend_model.py`, `scripts/blend_live.py`, `scripts/train_blend.py`, `scripts/dev/train_weekly.py`, `scripts/features_store.py`, `scripts/fs_*.py`, ... (its `paths:`); read it before changing the blend or its training. ``
3. ``   - **Injury and return rules:** `.claude/rules/injuries.md`, loaded with `scripts/returns.py`, `scripts/returns_fit.py`, `scripts/status.py`, `scripts/matrix.py`, `scripts/play_calib.py`, `scripts/plays_hurt.py`, ... (its `paths:`); read it before changing chances of playing, absences or returns. ``
4. ``    - **Auto-sub and late-swap rules:** `.claude/rules/auto-subs.md`, loaded with `scripts/model.py`, `scripts/lineup.py`, `scripts/sim.py`, `scripts/status.py`, `scripts/suggestions.py`, `tests/test_auto_sub.py`, ... (its `paths:`); read it before changing auto-subs or late swaps. ``
5. ``    - **Waiver, bid and stakes rules:** `.claude/rules/waivers.md`, loaded with `scripts/waivers.py`, `scripts/bid_value.py`, `scripts/bid_value_eval.py`, `scripts/bid_eval.py`, `scripts/stakes.py`, `scripts/go_for_it.py`, ... (its `paths:`); read it before changing waivers, drops, bids or stakes. ``
6. `` - **Page rules:** `.claude/rules/page.md`, loaded with `index.html`, `scripts/display.py`, `scripts/suggestions.py`, `scripts/future.py`, `scripts/coming.py`, `scripts/sched_view.py`, ... (its `paths:`); read it before changing any page text or anything a view shows. ``
7. `` - **Rules files are part of the rules** (owner, 26 Dec 2026: "Split it, rules unchanged (Recommended)"): topic rules live in `.claude/rules/<topic>.md`, loaded by path; they follow every rule here: a change updates the rules file briefly, and every brief names the rules files the job needs. ``

The rules files add only their YAML frontmatter (`---`, `paths:`, the globs, `---`).

## Mutation proof (real tree; each change reverted with `git checkout`, nothing committed)

| Change to `.claude/rules/waivers.md` | docs_check | rules_split_check |
|---|---|---|
| delete line 32 ("- Pair every add with a drop...") | exit 1, `missing lines and tokens: 1` | exit 1, `rules split: 1 missing, 0 errors` |
| same line, " the " changed to " a " | exit 1, `missing lines and tokens: 1` | exit 1, `rules split: 1 missing, 1 errors` (MISSING (a) + (d)) |
| same line, indent of 3 spaces changed to 4 | exit 0 (whitespace-normalised by design) | exit 1, `rules split: 1 missing, 1 errors` |
| delete line 30 (the repeated `## Decision rules` heading) | exit 0 | exit 0 (a repeated heading may be dropped; CLAUDE.md keeps it) |

Offline tests (`tests/test_dev_tools.py`, classes `RulesSplit`): a clean split passes; a dropped line, a one-character change, an indent change, a line in two rules files, two lines swapped, an extra non-pointer line (and one pointer too many), a rules file without `paths:`, and a glob matching no file each fail. `test_docs_check_reads_rules_files_from_the_root` shows docs_check's target list picks up rules files from a temp root.

## Gate

- `python3 scripts/dev/gate.py --no-numpy --only tests.test_dev_tools`: Ran 26 tests ... OK.
- `python3 scripts/dev/gate.py --no-numpy --timeout 3000` (full): 177 modules, network blocked, numpy hidden; Ran 4397 tests in 431.7s ... OK (skipped=103).

## Readers of CLAUDE.md

`grep -rnE "CLAUDE\.md" --include=*.py --include=*.js --include=*.mjs --include=*.yml scripts tests .claude/workflows .github`, comments dropped: only `scripts/dev/docs_check.py` (and the new `scripts/dev/rules_split_check.py`) open the file. Other hits are docstrings, strings in report writers or comments. No test asserts on CLAUDE.md's text.

- `scripts/dev/docs_check.py`: TARGETS now includes every `.claude/rules/*.md` found at run time, in both the line pool and the rule tokens. A new info row counts backticked names found in a rules file (470 of the 470 not in the new CLAUDE.md). The docstring is updated.
- `.claude/workflows/pm-round.js`: the COMMON prompt gains one line after "Read only the rules_detail.md sections named." (rules files are part of the rules, load by path, read the ones the brief names and the ones matching your files). No PM-prompt line says what a brief must name about rules_detail (`rules_detail` appears only in COMMON), so nothing else was added. `node --check` passes (node v22.24.0).
- `reports/rules_detail.md`: one line added after the Part 2 intro paragraph (line 329): "CLAUDE.md" there means CLAUDE.md together with `.claude/rules/*.md`.

## Pass/fail per registered criterion

| | Criterion | Result | Shown by |
|---|---|---|---|
| a | every non-blank BASE line in exactly one file, 0 missing | PASS | `rules split: 0 missing, 0 errors` |
| b | BASE order kept in every file | PASS | no (c) error from rules_split_check |
| c | only frontmatter, 6 pointers, 1 Working agreement line new | PASS | 7 exceptions in CLAUDE.md (above); no (d) error |
| d | docs_check with rules targets: 0 missing | PASS | `missing lines and tokens: 0` |
| e | every glob matches a tracked file; rules files tracked, not ignored | PASS | no (e)/(f) error; `git ls-files .claude/rules` lists 6 |
| f | CLAUDE.md < 200 lines and < 60,000 bytes | PASS | 138 lines, 52,184 bytes |
| g | deleting or rewording a moved line fails the checker and its test | PASS | mutation table; `RulesSplit` tests |
| h | full offline gate passes with numpy hidden | PASS | 4397 tests OK |
| i | diff touches only the allowed files | PASS | `git diff --name-only origin/main...HEAD`: CLAUDE.md, 6 rules files, pm-round.js, docs_check.py, rules_split_check.py, test_dev_tools.py, rules_detail.md (+1 line), reports/ |

## Open questions for the chief of staff

1. `.github/workflows/board.yml` line 187: `paths-ignore: ["BACKLOG.md", "CLAUDE.md", "reports/**"]`. A merge that touches only `.claude/rules/` will now start a build. Not edited here (outside this job). Adding `.claude/rules/**` is a one-line follow-up if wanted.
2. Modules a rules file cites (as `module.name`) whose script is not in its `paths:`. Such a file does not load when only that script is opened:
   - page: bid_value, go_for_it, good_stash, keepers, league_sim, line_estimate, mate_out_rates, matrix, model, own_model, sim, stakes, waivers (plus research_stash_if_sits, season_guard)
   - keepers: none by module.function (Task 1 also listed research_ranks_back, a report script)
   - blend: game_wx, model, own_model, research_starters_over
   - injuries: bid_value, coming, future, model, qb_context, spikes, waivers, week_value (plus research_noninjury_reasons, research_teammate_doubt, season_guard)
   - auto-subs: none
   - waivers: model, suggestions (plus research_rival_demand)
   Hub files such as `scripts/model.py` are left out of page.md on purpose (registration).
3. A path-scoped file loads only when a matching file is opened, so a worker that never opens one (research, a new script) never sees those rules. Every brief must still name the rules files the job needs, as the new Working agreement line and the pm-round.js COMMON line say.
4. docs_check stays whitespace-normalised, so it misses an indentation change. rules_split_check is the byte-exact proof and should run on any later edit of the rules files.

## Project manager's review (26 Dec 2026)

**Verdict: PASS on the pre-registered primary `verbatim_move_6_files`, criteria (a) to (i).** This is a docs-only move, so `protocol.verdict` has nothing to score: there is no miss size (MAE) and no pick-right, and none is claimed. The registered measure is pass/fail, and that is the verdict reported. One variant was registered and one was run (the primary); there are no others.

- **Re-run by me at the last commit:** `rules_split_check.py --base origin/main` prints "rules split: 0 missing, 0 errors"; `docs_check.py --base origin/main` prints "missing lines and tokens: 0"; `gate.py --no-numpy --only tests.test_dev_tools` runs 26 tests OK; `node --check .claude/workflows/pm-round.js` passes. Sizes match the table above (CLAUDE.md 138 lines, 52,184 bytes). The six rules files are tracked and not ignored.
- **Fresh checker:** no gaps. Its own byte-exact script placed 212 of 212 BASE lines, its mutation test failed both checkers, and its full gate with numpy hidden ran 4397 tests OK (skipped=103).
- **Owner decision followed:** {"date": "2026-12-26", "quote": "Split it, rules unchanged (Recommended)"}. No conflict with the brief.
- **Switches:** none touched. `data/own_switch.json`, `data/blend_switch.json` and every model constant are as on main; the diff has no file under `data/` and no script outside `scripts/dev/`.
- **Steps that ran on Opus because Fable was limited:** none.
- **One small fix by me (review finding N4):** `rules_split_check.py` defaulted to `--base origin/main`, which stops being the pre-split text once this merges (95 errors against `--base HEAD`). The default is now the registered BASE commit a4632db9, so the check keeps working after the merge.

**Still open, not blocking (for the chief of staff):**
1. Load gaps: a rules file loads only when a file in its `paths:` is opened. `scripts/model.py` loads auto-subs only, `scripts/waivers.py` waivers only and `scripts/own_model.py` nothing, though injuries, page and blend rules cite them. Until the paths are widened, every brief must name the rules files the job needs (the new Working agreement line says so).
2. `.github/workflows/board.yml` `paths-ignore` lacks `.claude/rules/**`, so a rules-only merge starts a build. Not edited here (outside the brief).
3. The checker counts 7 pointer-shaped lines but does not pin their wording, so a reworded pointer would pass.
4. Four cross-references keep their words but now point into another file ("(below)", "(League, above)", "(Page)", "rule 8's start test").
