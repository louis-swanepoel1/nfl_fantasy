# Independent review: expert ranks back in the Base (branch `claude/ranks-back`, 8489863..7d799e9), 8 Dec 2026

**Verdict: approve.** I found no clear bug and made no code fixes. The point-in-time reading is sound. The wired walk
reproduces the research row for row, and serving matches the test. The 3-day gate was added after the first results
came in, but only one threshold was scored, and that threshold was already in use from an independently adopted rule.
The findings below are notes and a reproducibility trap in a dev script, not blockers.

## Findings (by severity)

**Medium: reproducibility trap in the verify script.**
- `scripts/research_ranks_back.py:484` (`served`, RB) reads the stack weights from the checked-out
  `data/models/blend_RB/export.json`. On this branch that file is the refit export (d00aa69).
- As a result, `verify_wired.py score` on the branch gives a served RB of **+0.14% (z 0.7)**, not the note's +0.24%.
  That figure applies the refit weights as a perturbation of the old series, so it means little.
- With main's export (012623d) swapped in, the score gives exactly the note's **+0.24% (z 1.8)**.
- The build note should say the "today's weights" row needs main's export. No code change is needed; it's a dev script.

**Low: post-registration choices (gate and TE).**
- The 3-day gate is in the registry's `second_wave`, added "after the first results; reported as post-registration"
  (commit e8818d5, 51 minutes after the registry d2f6234). See the gate-selection answer below.
- TE ungated (+0.36%) was chosen over TE gated (+0.30%) after both were seen. Both pass. The midweek TE state is
  +0.23% (z 1.8) served, but 2025 is −0.52% (z −1.8). That is acceptable on the sound path (pooled and 2026 z ≥ −1);
  2025 is worth watching.

**Low: later weeks switch with the day of the week.**
- `later_weeks.neutral_row` copies this week's row with its rank fields and `ecr_wk_age`.
- On a Friday-to-Monday build, the neutral half of RB/WR weeks +2..+5 runs on the ranked model with this week's fresh
  rank. A midweek build runs it rank-free.
- This is not a leak: the rank is known at build time. It also matches what `research_later_weeks.md` tested on
  30 Nov, when ranks were ungated inputs. Still, later weeks will step a little between Thursday and Friday builds.
- Next week (`next_week_values` → `matrix.live(wk+1)` → `add_ecr` on next week's game date) reads this week's scrape
  at age 6–9. So RB/WR fall back to rank-free, as intended.
- TE reuses this week's weekly rank for next week. That is the tested midweek state (above).

**Low: the rank value is in the board data.**
- `players[].matrix.factors` carries each rank input's `value` (for example `ecr_wk_inv` = 1/rank), so the rank can be
  read back from `data/board.json`.
- The labels are "Expert rank this week (log)" and similar (`own_model.LABELS`).
- `index.html` renders neither `matrix.factors` nor any ECR factor: they are not in `model.ADJ_GROUPS`, so no chip.
  The smoke test's bans (`Experts:`, dynasty, buy low/sell high) therefore still hold.
- This is what the factor table and the ledger need, and the brief allows it. If the owner wants no rank number in
  the data at all, the factor rows would have to drop their `value`.

**Note: fit notes are keyed by position only.**
- `OwnModels._fit_notes` is keyed by `pos` (own_model.py ~2036–2041), while two median fits per position now exist
  (cached separately by input hash, so the fits themselves don't collide).
- A fallback note from one of the two fits can overwrite the other's. This affects display only.

**Note: the fast-build fit.**
- On a fast team-news build, the ranked RB/WR median fit exists only if a full build ran after the Friday scrape on
  the same training weeks (Friday 16:10/22:10 and Saturday 04:10 normally do).
- Without one, the fast build takes the earlier week's fit, or falls back to the mean fit plus shift with a warning.

## 1. Point-in-time

- **Walk and live use one reader.** `add_ecr` → `ECR.features`/`ECR.scrape` (`bisect_left` takes the latest date
  strictly before the game's date, within `MAX_AGE`, 10 days for weekly). The age is `_scrape_age` → the same
  `src.scrape`, so it is measured the same way in both paths. Nothing reads the "latest" file for a past game.
- **The 2025–26 history** (`version_rows`) dates each version's rows by max(scrape date, commit UTC date).
  - The concern was re-dating: a stale scrape re-committed later and made to look fresh.
  - I checked: in the packed history no two consecutive weekly dates hold identical ranks at RB/WR/TE (0 of 44 each).
  - Every weekly date for 2023 and 2025–26 is a Friday.
  - A commit late on Friday US time, already Saturday in UTC, only makes the date later. That is conservative: the
    gate can only shorten, never lengthen.
- **The ledger** dates by max(scrape, first sighting).
- **The live file** is dated by its own scrape date. That is never later than the commit date, so a live age is never
  shorter than the walk's age for the same scrape.
- `at` (build time) isn't passed, but everything in the live provider is already in hand at build time.
- A played game's re-run keeps the ledger's pregame entry (`ledger.pregame`). A same-day (game-day) scrape is never
  read.

## 2. Was the gate chosen honestly?

**Plainly: the gate was chosen after seeing results, but with almost no freedom.**
- The registry (d2f6234) has no age gate for the Base. Its one registered freshness rule was `B d_fresh` for the WR
  member, and that one failed.
- `gate3` was added in the second wave (e8818d5) after the midweek-state losses were seen (RB −2.27%, WR −1.87%), and
  it is labelled post-registration.
- Only one threshold was scored: 3 days, copied from `foundation_rankgate.md` (6 Dec, before this work). That
  report's RB member rule is `max_age_days = 3`, already live.
- No 2-, 4- or 5-day variants were run (`research_ranks_back.py:569` is the only gate).
- Weekly scrapes are all Friday-dated, so any threshold from 3 to 5 picks nearly the same rows: Sat/Sun/Mon games
  in, Thursday/Friday games out.
- The selection effect is therefore negligible. The result (RB +1.58% z 5.8, WR +1.44% z 7.1, all six seasons) holds
  against one look.
- The ungated forms (RB +1.37%, WR +1.43%, both 2-SE) also pass on the walk. The gate exists to protect the midweek
  state, not to raise the pooled number.

## 3. Reproduced (my runs: `verify_wired.py walk`, `score`, `rbstack`; SE by team-game)

| Pos | View | Pooled | Seasons won/tied | 2025 | 2026 |
|---|---|---|---|---|---|
| RB | control | +0.00% (z 0.0) | 6/6 | 0 | 0 |
| RB | Base alone | **+1.58% (z 5.8)** | 6/6 | +0.72% | +1.60% (z 2.7) |
| RB | served, main's stack weights (main's export) | **+0.24% (z 1.8)** | 6/6 | −0.02% | +0.23% |
| RB | served, same but with the branch's export file (see finding) | +0.14% (z 0.7) | 6/6 | −0.14% | +0.16% |
| RB | **served, stack refitted (new wf vs FV14 wf)** | **+0.48% (z 4.3)** | 6/6 | +0.19% | +0.76% (z 2.4) |
| WR | control | +0.00% | 6/6 | | |
| WR | Base alone | **+1.44% (z 7.1)** | 6/6 | +1.60% | +1.02% |
| WR | served | **+0.08% (z 3.7)** | 6/6 | +0.12% | +0.01% |
| TE | control | +0.00% | 6/6 | | |
| TE | Base alone | **+1.66% (z 6.1)** | 6/6 | +0.96% | +2.69% |
| TE | served | **+0.36% (z 3.9)** | 6/6 | +0.03% | +0.70% |

**Event subsets.**
- Base alone: every subset is ≥ 0 except RB starters at −0.18% (z −0.3).
- Served (RB at main's weights):
  - RB: backups +0.40% (2.6), returners +0.13%, new team +0.68%, weeks 2–4 +0.75% (2.1), starters −0.43% (z −1.2),
    teammate out +0.30%.
  - WR: all ≥ −0.01%.
  - TE: all ≥ +0.04% (new team +2.88%, z 4.4).
- With the refitted RB stack, which is the export on this branch, every RB subset is ≥ 0: backups +0.54%, returners
  +1.79%, new team +1.25%, weeks 2–4 +0.77%, starters +0.01%, teammate out +0.51%. So the −1.2 on starters belongs to
  the old weights only.

**Midweek view.**
- On the 2,791 RB/WR rows not given the rank model (age 4+ or no scrape), the wired value equals the rank-free walk to
  4e-15. So a midweek build serves today's number exactly and cannot lose.
- The ranked rows' ages are 1–3 at RB/WR. The ranked rows at age 5–9 are TE (ungated).

## 4. Serve matches test

- `OwnModels.model_for` → `uses_ranks` → `rank_fresh` is the same rule as `own_model_eval.fit_gated`/`predict_gated`,
  the champion walk and `challengers.Variant`.
- This week's live rows are rebuilt each build (`matrix.week_rows(live=True)` → `add_fields` → `add_ecr`), so the
  6-hour row cache cannot hold a stale age.
- Fast and full builds run the same row path. Fast builds read the cached median fits, and next week's values come
  from the last full build's copy.
- Next week and later weeks: see the findings above. RB/WR next week are rank-free, as required.
- `features.live_signals` only records scrapes for the ledger. It is not a model input.

## 5. The page

See the low finding above. No rank reaches the rendered page. The smoke bans hold: the gate's browser smoke test passes.

## 6. Double counting with the blend

- The RB stack was refitted weekly on the ranked Base in the rebuilt walk-forward file.
- The branch's `data/models/blend_{RB,WR,TE}/export.json` are byte-identical to `bt_ranksback/models/blend_*/export.json`
  (champion version RB 57318e40…).
- The refit is what turns RB's served gain from +0.24% into +0.48%. In other words, the stack's weight now shares
  credit between the Base's ranks and the R3m rank member, instead of counting them twice.

**What Tuesday's job will do:**
- I ran `dev/train_weekly.check_champ_fields` with this branch's code.
- On `origin/blend-train`'s champion (FIELDS_VERSION 14) it refuses with a SystemExit that names the fix.
- On the unpushed `bt_ranksback` champion (FIELDS_VERSION 15) it passes.
- So with the code merged and the stores unpushed, the job refuses cleanly. If neither is merged, main's code
  (FIELDS_VERSION 14) trains on the old stores as before. If the stores are pushed without the code, the job refuses
  as well.

## 7. Tests are real

I broke two rules by hand, then restored the files from git.

| Break | Result |
|---|---|
| `rank_fresh` without the age check (any age ≥ 0 counts as fresh) | 4 failures (stale RB/WR ignored, numpy walk, add_ecr dating, median-fit test) |
| `ECR.scrape` reads a game-day scrape (`bisect_right`) | 2 failures (`ExpertRanks.test_latest_scrape_strictly_before_the_game`, `RankGate.test_add_ecr_dates_the_scrape`) |

`tests.test_own_model` passes again after the restore (113 tests). I deleted the stale `__pycache__` directories, and
the tree is clean.

## Fixes made

None.

## Gate

`python3 scripts/dev/gate.py --no-numpy`: 2,563 tests, OK (68 skipped). `reports/challenger_log.json` is unchanged.
