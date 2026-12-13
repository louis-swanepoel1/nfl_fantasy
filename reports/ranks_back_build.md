# Expert ranks back in the Base: build (step 1 of `research_ranks_back.md` §8), 8 Dec 2026

**Verdict: wired and reproduced.** own_model's RB and WR models read the weekly, rest-of-season and preseason
FantasyPros ranks again, TE the weekly ranks, and RB `om_rb_esh`. At RB and WR the ranks count only when the weekly
scrape is 3 days or less before the game's date; TE has no age limit. Rolling origin 2021–26 on identical rows, the
wired code gives the research's numbers: Base RB +1.58% (research +1.55%), WR +1.44%, TE +1.66%. Served: TE +0.36%,
RB +0.24%, WR +0.08%. The no-change control scores exactly 0.

## What changed (branch `claude/ranks-back`)

- `scripts/own_model.py`: d5d512b's own_model hunks reverted (`FEATURES`, `add_ecr`, `ecr_source`/`set_ecr_source`,
  `add_backfield` with `om_rb_esh`, `NEEDS`, `model(without_needs)`, `model_for`, `_train`'s NEEDS filter, the
  ensure_fields refill), with these changes:
  - **Freshness gate:** `RANK_FRESH_DAYS = 3` and `RANK_GATED_POS = {RB, WR}`. `add_ecr` writes `ecr_wk_age`, the
    days from the weekly scrape it read (the latest dated strictly before the game's date) to that date.
  - `rank_fresh(r)` and `uses_ranks(r, names)` are the one rule. `OwnModels.model_for`, `own_model_eval`'s walk, the
    champion walk and the challengers' `Variant` all call it. Training is not gated: any row with ranks trains the
    rank model, as in the research's `base_walk`.
  - **Both models are median fits:** `uses_median` is `FIT_MODE` alone; the old NEEDS clause is not restored.
  - **Rank names only through NEEDS:** the `RANK_FIELDS` assert now checks that every rank input is in `NEEDS`.
  - `rank_free(pos)` gives the inputs without the ranks.
  - `FIELDS_VERSION` 14 → 15.
- `scripts/own_model_eval.py`: `walk` serves through the new `fit_gated` and `predict_gated`, and `Cols.ranked`
  marks the rows that get the rank model.
- `scripts/dev/bakeoff/setup_champ.py`: the champion walk is gated the same way.
- **The feature store and the blend's export champion stay rank-free.** The store's audit bans rank names, and the
  live champion member is today's own_model. This touched:
  - `scripts/fsg/champ.py` (`_needs` reads `rank_free`);
  - `scripts/train_blend.py` (`fit_champ` and the `legacy()` columns);
  - `scripts/dev/bakeoff/engines.py` (`champ_fs_fit`).
  - `blend_model.py` was not touched.
- `scripts/challengers.py`:
  - the expert drop groups are back;
  - `Variant.model_for` uses `uses_ranks`.

## Reproduced table (`scripts/dev/ranksback/verify_wired.py`; the research harness's frame, SE by team-game)

| Pos | View | Pooled | Won/tied | 2021 .. 2026 (%) | 2025 | 2026 |
|---|---|---|---|---|---|---|
| RB | control (no change) | +0.00% (z 0.0) | 6/6 | 0 0 0 0 0 0 | +0.00% | +0.00% |
| RB | Base alone (vs rank-free walk) | **+1.58% (z 5.8)** | 6/6 | +2.26 +2.46 +1.36 +1.03 +0.72 +1.60 | +0.72% (z 1.6) | +1.60% (z 2.7) |
| RB | served (today's stack weights) | **+0.24% (z 1.8)** | 6/6 | +0.58 +0.58 −0.03 +0.09 −0.02 +0.23 | −0.02% (z −0.1) | +0.23% (z 0.8) |
| RB | **served, stack refitted with the ranked Base** | **+0.48% (z 4.3)** | 6/6 | +0.46 +1.03 +0.18 +0.27 +0.19 +0.76 | +0.19% (z 1.0) | +0.76% (z 2.4) |
| WR | control | +0.00% (z 0.0) | 6/6 | 0 0 0 0 0 0 | +0.00% | +0.00% |
| WR | Base alone | **+1.44% (z 7.1)** | 6/6 | +0.97 +1.35 +1.88 +1.84 +1.60 +1.02 | +1.60% (z 3.5) | +1.02% (z 1.8) |
| WR | served | **+0.08% (z 3.7)** | 6/6 | +0.11 +0.02 +0.13 +0.09 +0.12 +0.01 | +0.12% (z 2.5) | +0.01% (z 0.2) |
| TE | control | +0.00% (z 0.0) | 6/6 | 0 0 0 0 0 0 | +0.00% | +0.00% |
| TE | Base alone | **+1.66% (z 6.1)** | 6/6 | +1.98 +0.51 +2.00 +1.76 +0.96 +2.69 | +0.96% (z 1.5) | +2.69% (z 3.5) |
| TE | served | **+0.36% (z 3.9)** | 6/6 | +0.64 −0.03 +0.32 +0.46 +0.03 +0.70 | +0.03% (z 0.2) | +0.70% (z 2.5) |

How these compare with the research:
- **Row for row the same.** The wired walk's predictions equal the research's gated walk (A_all gate3 at RB/WR,
  A_wk at TE) on every row. Rows given the rank model: RB 86.7%, WR 86.7%, TE 99.7%, the same rows as the research's
  `age <= 3`.
- **RB is +1.58% here against the report's +1.55%** (2026 +1.60 against +1.45), from the baseline alone. On the 87
  RB rows the walk-forward store keeps, the research compared with the stored champion; here the comparison is with
  our own rank-free walk.
- **The RB served number after the stack refit is +0.48%.** It comes from the rebuilt walk-forward file, whose E3/R3
  stack is refitted weekly on the ranked Base, against the FIELDS_VERSION 14 file on the same rows. It is double the
  +0.24% at today's weights, and wins in all six seasons; 2026 is +0.76% (z 2.4).
- **To reproduce both RB served rows** (added 13 Dec 2026, `reports/ranks_followups.md`): the "today's stack
  weights" row (+0.24%) needs main's pre-refit export, not the checked-out refit one (d00aa69), which gives +0.14%:
  `git show 012623d:data/models/blend_RB/export.json > .cache/ranksback/rb_export_pre.json`, then
  `python3 scripts/dev/ranksback/verify_wired.py score --rb-export .cache/ranksback/rb_export_pre.json`. The refit
  row (+0.48%) is `verify_wired.py rbstack OLD_WF_DIR NEW_WF_DIR` (FIELDS_VERSION 14 and rebuilt walk-forward files).
- **The rebuilt matrix carries the gated walk.** Its champion column equals the gated walk to 4e-12 at RB.
- **The champion walk-forward MAE (setup_champ), weeks 2+ 2020–26:** RB 4.4885, WR 4.4616, TE 2.9632.

## What was rebuilt

Rebuilt with `scripts/dev/lpts/rebuild_blend.sh <blend-train archive> 2026 12`, using the training venv's Python and
`LEDGER_DIR` set to the ledger copy.
- **Done in order:**
  - `setup_champ`;
  - the `store`, `labels` and `matrices` steps;
  - the walk-forward files from scratch;
  - `current` and `verify`.
- **The container restart:** it stopped the RB and WR walk-forward rebuilds partway. Both tools restart cleanly (they
  write atomically and skip weeks already done), so they were finished in timed foreground chunks. TE had already
  finished.
- **Also refreshed:**
  - the player-effect pack (`data/training/player_effect.json.gz`);
  - its priors (`reports/research_player_effect*.json`; the shadow challengers' evidence is keyed on the champion);
  - `reports/own_model.json`.

**Site-side, committed on `claude/ranks-back`:**
- `data/models/blend_{RB,WR,TE}/` exports as of 2026 W13. The new champion versions are RB 57318e40…, WR 95aee7bf…,
  TE 151e5728…, and the live loader's verify passes. The `champ.json` files are unchanged: the export champion is
  rank-free.

**The training stores, local only and NOT pushed:**
- **Where:** branch `blend-train-ranksback`, commit `298a8f7aff9c77ca4cc432f42e014e683c436bcd` on top of
  `origin/blend-train` 4dc562e. The worktree is `/home/user/nfl_fantasy/.claude/worktrees/bt_ranksback`, and the
  upstream is unset.
- **What changed (25 files):**
  - `bakeoff/champ.json.gz` (FIELDS_VERSION 15);
  - `fstore/bm_2020..2026.jsonl.gz` and `fstore/lb_2026.jsonl.gz`;
  - `wf/{RB,WR,TE}.json.gz`;
  - `models/blend_*` (the same exports as above).
- **To publish, after the code merges and with the owner's approval:**
  `git -C .claude/worktrees/bt_ranksback push origin blend-train-ranksback:blend-train`.
  Until then, Tuesday's job refuses the old champion (`check_champ_fields`), and live builds keep main's W13 exports.
- **The first board build after the merge must be a full one:** cached rows refill under FIELDS_VERSION 15.

## Tests

In `tests/test_own_model.py`, the `RankGate` class replaces the model half of `NoExpertRanks`:
- **Rank inputs:** RB/WR all three rank kinds, TE weekly only, `om_rb_esh` at RB, ranks only through NEEDS, none at
  QB/K/DEF, the age never an input, FIELDS_VERSION 15.
- **Fresh scrapes (age 1–3):** they move the number.
- **Stale scrapes:** RB/WR with an age of 4, 5, 7, 10 or none run on the rank-free model. That number equals the same
  row with no ranks, and poisoned ranks change nothing.
- **TE:** ungated (age 9 or none still uses the rank model).
- **No usable scrape:** the row runs on the rank-free model.
- **Training:** stale rows still train the rank model.
- **Both models are median fits.**
- **`add_ecr` dates the scrape:** a game-day scrape is never read, and the gate opens only within 3 days.
- **The numpy walk follows the same gate as OwnModels,** on mixed fresh, stale and missing rows.
- **Other tests:**
  - `Backfield` tests the refill and the `om_rb_esh` shares;
  - the synthetic rows carry a fresh age;
  - the walk test now ignores only stale ranks.

Adjusted in other files:
- `test_fs_champ` (FIELDS_VERSION 15; the store's legacy columns are the rank-free inputs and carry no rank);
- `test_challengers` (no challenger adds a rank its champion lacks).

**Breaking each rule, on a scratch copy, failed the tests:**

| Break | Tests that failed |
|---|---|
| No age check | 4 |
| 4-day gate | 3 |
| TE gated | 3 |
| Game-day scrape read | 1 |
| Missing ranks not checked | 1 |
| `om_rb_esh` dropped | 1 |
| Training gated | 2 |
| `model_for` ignores the gate | 4 |

With the code restored, every test passes.

## Gate

`python3 scripts/dev/gate.py --no-numpy`: 2,563 tests, OK (68 skipped). The numpy suites for own_model, the
challengers and fs_champ also pass. `reports/challenger_log.json` was not modified.

## Not done here / notes

- **Not in this step (wiring plan steps 2–5):**
  - the WR rank member (needs `blend_model.py`);
  - keepers;
  - trade tags;
  - documentation (CLAUDE.md lines listed in §8).
- **`blend_model.py` was not touched.** No revert hunk needed it.
- **The champion's live member now differs by scrape age.** At RB/WR it is the rank model only on a build with a
  fresh scrape (normally Friday on). Next week's rows read a scrape a week old, so they run rank-free in practice.
