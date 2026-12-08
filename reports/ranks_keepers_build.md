# Keeper WR prospect: dynasty rank restored (build, 8 Dec 2026)

Brief: `reports/research_ranks_back.md` §7 and §8 step 3 (owner, 7 Dec 2026: ranks back where they help).
Branch `claude/ranks-keepers`. Not pushed.

## Verdict

Restored. The keeper WR prospect model reads the FantasyPros dynasty rank within position again (log rank capped
at 140, a not-ranked flag), beside the off-season context (vacated targets, top-100 same-position rookies, team
change). Live: the latest DynastyProcess scrape at most 45 days old (`keepers.DYN_MAX_AGE`); older or missing reads
the training mean (`fill`). RB and TE are unchanged (no dynasty input). The refit reproduces the research number
exactly.

## Held out (WR, error in points above replacement; each season predicted from earlier ones)

| Target season | Rows | With dynasty rank | Without | Carryover |
|---|---:|---:|---:|---:|
| 2023 | 78 | 3.46 | 3.77 | 4.23 |
| 2024 | 80 | 4.12 | 4.14 | 5.20 |
| 2025 | 84 | 4.70 | 4.91 | 6.82 |
| **Pooled** | 242 | **4.11** | 4.29 | 5.45 |

Better in every held-out season. (Carryover 5.45 here vs 5.46 in the research; the cache gained a few rows. RB/TE
prospect fits are byte-identical to before.) Refit with `python scripts/keepers_fit.py prospect`; adopted for WR
and TE as before (RB stays on the carryover). New WR coefficients: `dyn_l` −12.57, `dyn_na` −4.97; fill `dyn_l`
4.3548, `dyn_na` 0.2777. Against the fill, a dynasty WR5 adds about +36 season points, WR20 +18.5, WR60 +4.7,
unranked −11.

Live check (main checkout's cache): `keepers.load_dynasty()` reads the 2026-12-04 scrape (WR 201, RB 179, TE 118
ranked players mapped to Sleeper ids). The build fetches the file in `features.live_signals` (build_board line 156)
before `keepers.set_prospect_usage` loads it (line 205).

## Files changed

- `scripts/keepers.py`: reverted d5d512b's hunks: `PROSPECT_EXTRA["WR"]` with `dyn_l`, `dyn_na`; `DYN_CAP`,
  `DYN_PAGES`, `DYN_MAX_AGE = 45`; `dynasty_features`, `dynasty_ranks`, `load_dynasty`; `set_prospect_usage`
  loads today's ranks; `prospect_extra` reads them; the keeper basis text "dynasty WR5" (WR only); the optional
  `dynasty=` display argument of `player_rows`/`keepers_block` (inert: `model.py` does not pass it).
- `scripts/keepers_fit.py`: reverted `DYN_PACKED`, `pack_dynasty`, `dynasty_history`, the `dynasty` command, the
  dynasty part of `prospect_extra_inputs` and the report text.
- `data/training/dyn_ranks.json.gz`: restored from `d5d512b^` (season-end scrapes 2019–2025, each ≤ 45 days before
  the season's last regular-season game).
- `data/keepers_params.json`, `reports/keepers_prospect.md`: refit.
- `tests/test_keepers.py`: `test_prospect_dynasty_rank` (restored and extended), `test_dynasty_inputs_wr_only`,
  `test_dynasty_training_pack`; the committed-params check asserts `dyn_l` < 0 again.
- `tests/test_own_model.py`: only `NoExpertRanks.test_keeper_prospect_reads_no_dynasty_rank` →
  `test_keeper_prospect_dynasty_rank_wr_only` (dyn inputs at WR only). `scripts/own_model.py` untouched; a merge
  with the own_model branch's `RankGate` rewrite of that class may need this one test carried over.

## Tests and break-the-rule

New rules covered: scrape ≤ 45 days used (45 used, 46 unknown), stale or missing file → fill, unknown → fill
(not the cap), a better rank projects more, WR only (RB/TE features, params and basis), training pack point-in-time.

| Deliberate break | Result |
|---|---|
| `DYN_MAX_AGE` 45 → 46 | FAIL `test_prospect_dynasty_rank` |
| age check removed | FAIL `test_prospect_dynasty_rank` |
| age check `>` → `>=` (45 days dropped) | ERROR `test_prospect_dynasty_rank` |
| unknown rank → the cap instead of the fill | FAIL `test_prospect_dynasty_rank` |
| live rank ignored (`prospect_extra` always unknown) | FAIL `test_prospect_dynasty_rank` |
| dynasty rank added at TE | FAIL 4 tests (incl. `test_dynasty_inputs_wr_only`, `test_committed_params`) |
| dynasty rank dropped at WR | FAIL 4 tests |
| fill ignored (unknown reads 0) | FAIL `test_prospect_dynasty_rank` |
| params: WR fill without `dyn_*` | FAIL `test_committed_params`, `test_dynasty_inputs_wr_only` |

All restored after each check.

## Gate

`python3 scripts/dev/gate.py --no-numpy`: 88 modules, network blocked, numpy hidden; 2558 tests OK (67 skipped).
`reports/challenger_log.json` was not rewritten (tree clean).

## Not done

- `features.live_signals` dynasty `experts` text and `model.build_board`'s `dynasty=` display argument (§8 step 3):
  not needed for the model (`keepers.load_dynasty` reads the cached live file itself) and a page-display call; left
  for the chief of staff. The only page text is the keeper basis ("dynasty WR5"), which §8's test list allows.
- CLAUDE.md line 17 ("no dynasty or expert rank") must change to the restored rule: not touched (off limits).
- Extend `dyn_ranks.json.gz` with the season-end 2026 scrape (`keepers_fit.py dynasty <archive> <versions>`) before
  the off-season refit: due after Week 18, not now.
