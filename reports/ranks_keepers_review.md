# Review: keeper WR dynasty rank restored (8 Dec 2026)

Commits reviewed: 0c859dd, 467eca0, 92ccea6, ce47d82 (against 012623d). Branch `claude/ranks-keepers`, not pushed.

## Verdict

**Approve with fixes.** One fix made (f11b7d0). Two design points below are for the chief of staff to decide.

## Findings

**Medium, fixed (f11b7d0).** `scripts/keepers.py` `load_dynasty`/`prospect_extra`: the age check used the newest date
across all dynasty pages, and a file with no WR page still counted as "known". So a live file missing the WR page
(or with a stale WR page beside fresh RB/TE pages) read **every WR as not ranked** (log cap, `dyn_na` 1), about
−11 season points each against the fill. Now each position page is dated on its own: a missing, undated or
over-45-day page is unknown at that position (the fill). `keepers_fit.prospect_extra_inputs` mirrors the rule.
The training pack has every page in every season, so the refit is byte-identical. Test:
`test_dynasty_page_missing_or_stale_is_unknown` (fails on the old code, passes now).

**Medium, report: the rank reaches trade values.** `scripts/trades.py:703` prices each player's next season with
`KP.player_value`, so a young WR's `par`/`proj_next` in the trade engine now carries the dynasty rank. This follows
"one method per quantity" (the prospect model already fed trades before this change). But the brief said nothing
should reach trade values. Decide whether that is intended. If not, trades need a flag that leaves out `dyn_*`
(they would then read the fill).

**Medium, report: the timing of off-season serving.** The training ranks are season-end scrapes: 2019–2025 dated
27 Dec – 7 Jan, 2 days before each season's last regular-season game. Live, the code reads the latest scrape up to
45 days old at any time. Today (4 Dec scrape, Week 14) that matches. Between February and August, when keepers are
chosen, the live rank will be a scrape taken after the draft and free agency. That rank already prices in what
`vac`/`comp`/`moved` add, so those effects may be counted twice, and its spread differs from training. Before the
2027 keeper deadline, either pin the serve to the season-end scrape or refit on scrapes from the off-season.

**Low: the cap isn't tied to the fit.** Changing `DYN_CAP["WR"]` from 140 to 100 passes every test. With that
change, the live inputs no longer match the committed coefficients and fill. Store the cap in
`keepers_params.json`, or add a test that pins it.

**Low: inert code.** The `dynasty=` display argument of `player_rows`/`keepers_block` is inert (`model.py` doesn't
pass it), as the builder notes.

## What I checked

- **Point-in-time:** passes. `data/training/dyn_ranks.json.gz`: each season's scrape is dated on or before that
  season's last regular-season game, at most 45 days earlier, and predicts season s+1. In `pack_dynasty`, a
  committed version counts from the later of its scrape date and its commit date. Live: `DYN_MAX_AGE` = 45. A
  stale or missing file reads `fill` (`prospect_project` reads `fill` for None).
- **The held-out table reproduces exactly.** I ran `keepers_fit.py prospect`; the params were identical apart from
  the build time. WR above replacement: 4.11 with the rank and 4.29 without (I removed `dyn_*` and refit). By
  season: 3.46/3.77, 4.12/4.14, 4.70/4.91, so the rank is better in 2023, 2024 and 2025. Carryover 5.45. RB
  (7.64) and TE (1.39) are the same with and without the rank.
- **Serve matches fit.** Both use the same `dynasty_ranks` (an ordinal per page, with unmapped FantasyPros ids
  still taking a rank) and the same `dynasty_features` (log rank capped, not-ranked flag). Both use Sleeper ids
  and the position from the page. Live `load_dynasty` on the cache: the 2026-12-04 scrape, WR 201 / RB 179 /
  TE 118. Fast and full builds take the same path (`build_board.py:205` isn't gated by `FAST_BUILD`; it reads
  the same `.cache/db_fpecr_latest.csv`, which `features.live_signals` fetches whole every 12 h). I didn't run a
  live build.
- **Scope:** `PROSPECT_EXTRA` is WR only, and the RB/TE params have no `dyn_*`. The basis text "dynasty WR5"
  shows for WR only. The page shows nothing else. Trades: see above.
- **Break-the-rule tests:** age check `> 45` → `> 75`: FAIL `test_prospect_dynasty_rank`. The WR check removed
  from the basis text: FAIL `test_prospect_dynasty_rank`. Cap 140 → 100: no failure (see Low). Each was restored
  from git and the tree was clean.

## Gate

`python3 scripts/dev/gate.py --no-numpy`: 88 modules, network blocked, numpy hidden, 2559 tests OK (67 skipped).
`reports/challenger_log.json` was not rewritten.
