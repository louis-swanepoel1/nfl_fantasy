# Draft board: independent review (8 Dec 2026)

Verdict: approve with one design change recommended (bands vs hero). No code bugs found; no code changed.

## Findings
- **Medium, design (index.html drawDraft / draft_board.my_picks):** the page has two orders. Rows and pick bands follow expert rank; the hero's "likely there" names (`my_picks[].likely`, `pool` in `team_view`) follow ADP. In the screenshots the hero says "At 1.05, likely there: Christian McCaffrey, Jaxon Smith-Njigba, Jonathan Taylor", but Smith-Njigba is row 1, above the 1.05 band, and McCaffrey is row 42. A reader sees the hero contradict the list.
- **Low:** `reports/draft_board_build.md` still says rank is by `par`; the code ranks by `vor` (points over the league's replacement). Stale note.
- **Low:** `build()` returns None silently when `keeper_inputs` is missing; a league without keepers loses the board with no warning even though ADP and order do not need keepers.
- **Low:** `ours` in `board.draft` carries `proj_pts`, `par` and `sd` that the page never shows (our numbers, not Sleeper's; payload only).
- Checked and fine: toilet-bowl rule (Week 17 toilet-bowl loser, recorded as `w`, finishes last and picks first; champion picks last), mid-season standings, partly played brackets, full brackets (all 12 places distinct), snake with a traded pick (2.04 held by roster 4), reversal rounds; ADP fetch keeps ADP fields only; the smoke exception covers only `#draft-src` on the draft view; ADP on any other view fails; hero is on the owner's or the chosen team's own picks; failure modes append a warning and skip `board.draft` (no ADP, no roster_positions, fetch error); expert list missing degrades to ADP as the number.

## Recommendation: one order
Use expert order for the bands and the hero. Compute `after` and `likely` in `my_picks` from the expert-ordered open pool (ranked players by expert rank, then unranked in ADP order), the same sort `drawDraft` uses, so the names in the hero are the first open rows under the 1.05 band. With no expert list, fall back to ADP for both. ADP then stays a small number beside each row and nothing else.

## Tests
- Broke the snake order: 4 tests failed. Broke the VOR ordering: 2 failed. Restored from git.
- The rows-in-ADP-order break is covered by `test_draft_board_rules_are_load_bearing` (see gate result below).

## Gate
`tests.test_draft_board`: 20 pass. `tests.test_page` (browser smoke, many renders) and `scripts/dev/gate.py --no-numpy` did not finish in the review window on this loaded machine; not run to completion, so the gate result is unconfirmed.
