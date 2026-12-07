# Non-injury reasons in the chance-of-playing table (7 Dec 2026)

BACKLOG §3, "Catching news mid-week", first open item. The chance of playing (`features.PlayProbability`,
fitted on 2020+ final injury reports) is keyed on status and final practice only. nflverse's
`practice_primary_injury` also says *why*: "Not injury related - resting player / personal matter",
"Rest", "Resting Veteran". The mid-week rule (`matrix.midweek_lines`, `reports/research_midweek_practice.md`)
already uses the reason before the final report; this is the final-report version.

**Decision (updated, section 5): adopted for the player's own chance only.** Fed to teammates' roles the
split failed the sound path at RB and TE on 2026 (z −1.26 each, section 2), so it is not used there. Served
as the player's own `p_play` (teammates' roles keep the pooled cell, `p_play_roles`), our model's inputs and
points are exactly unchanged (0 rows differ) and the chance is better in all six seasons (Brier z 6.6, log
loss z 7.0). `PlayProbability.SPLIT = True`; live and training read the same rule.

Script: `scripts/research_noninjury_reasons.py` (`repro`, `rows`, `check`, `own`, `repack_own`) and
`scripts/research_noninjury_check.py`. Numbers: `reports/research_noninjury_reasons.json`.

## Registered forms (written before any result)

- **base**: today's table, cell `status|practice`.
- **split**: each cell also split by the line's reason class (`status.reason_class`): `ni` when the reason
  (practice line's, else the game-status line's; `features.reason_of`) is not an injury (`status.non_injury`,
  the mid-week rule's reader: illness counts as an injury), `inj` for any other reason. A reason cell is
  shrunk to its pooled cell with K = 20 pseudo-rows (raw counts). No known reason reads the pooled cell.
  Applies to every cell, any status.
- **raw**: the split with no shrinkage (the earlier measurement). K = 5, 10, 40, 80 are reported as
  sensitivity only; K = 20 was named first and is kept.
- Rolling origin: season Y predicted from a table fitted on 2020..Y−1 (live season weights); 2026 on the
  weeks with published stats. Rows: every final-report line the table is fitted on (one per player-week).
  Paired SEs clustered by team-game.
- Full check: matrix rows rebuilt from raw data on every week 2020–26 twice (base and split), own_model's
  inputs re-added on each, the champion walked rolling origin 2021–26 on each, compared on identical graded
  rows. Targeted rows: every row of a team-week where a player had a non-injury DNP on the final report
  (the players and their teammates). Adoption: 2-SE path, or sound path (pooled, 2026 and targeted z ≥ −1),
  per position.

## 1. The chance of playing: reproduced

The fitted table as the live board would read it (2020–25), no-status cells:

| Cell | Pooled | Injury reason | Non-injury reason |
|---|---|---|---|
| no status, DNP | 0.699 (552) | 0.322 (176) | 0.911 (375) |
| no status, limited | 0.941 (793) | 0.939 (647) | 0.946 (146) |
| no status, full | 0.921 (4,557) | 0.916 (4,022) | 0.963 (535) |
| Questionable, DNP | 0.450 (448) | 0.447 (432) | 0.469 (15) |
| Questionable, full | 0.711 (539) | 0.707 (533) | 0.768 (6) |

Rolling origin 2021–26, 10,547 final-report lines:

| Form | Brier | z | Log loss | z | Seasons better (Brier / LL) |
|---|---|---|---|---|---|
| base | 0.09954 | | 0.31996 | | |
| raw | 0.09699 | 3.9 | 0.31524 | 2.6 | 6 / 5 |
| **split, K = 20** | **0.09630** | **6.6** | **0.31236** | **6.1** | **6 / 6** |
| split, K = 10 | 0.09644 | 5.8 | 0.31285 | 5.1 | 6 / 6 |
| split, K = 40 | 0.09630 | 7.6 | 0.31222 | 7.3 | 6 / 6 |

On the earlier population (QB/RB/WR/TE, not ruled out): Brier 0.1230 → 0.1199 raw (earlier 0.1228 →
0.1204), better every season, log loss 5 of 6: **the earlier measurement reproduces.**

Split (K = 20) by season:

| Season | Lines | Brier base → split | z | Log loss base → split | z | No-status DNPs: Brier base → split |
|---|---|---|---|---|---|---|
| 2021 | 1,860 | 0.1057 → 0.1015 | 3.4 | 0.3449 → 0.3377 | 1.9 | 0.220 → 0.137 (142) |
| 2022 | 1,775 | 0.1008 → 0.0983 | 2.3 | 0.3222 → 0.3164 | 2.1 | 0.196 → 0.121 (94) |
| 2023 | 1,801 | 0.1119 → 0.1080 | 3.3 | 0.3535 → 0.3435 | 3.6 | 0.174 → 0.105 (100) |
| 2024 | 1,883 | 0.0974 → 0.0960 | 1.4 | 0.3121 → 0.3086 | 1.5 | 0.198 → 0.140 (48) |
| 2025 | 1,911 | 0.0919 → 0.0869 | 3.7 | 0.2946 → 0.2820 | 4.2 | 0.243 → 0.114 (71) |
| 2026 | 1,317 | 0.0866 → 0.0843 | 1.7 | 0.2839 → 0.2780 | 1.7 | 0.245 → 0.168 (36) |

## 2. Full check: our model's points

55,495 rows rebuilt per side, all matched. Control exactly 0; a second walk of the champion identical.
The split moves `p_play` on 5,357 rows. Through rule 3 (`out_now`: the injured no-status DNP cell falls
0.70 → 0.32, under `OUT_NOW_P`) and own_model's availability-weighted shares it moves `om_xtgt`/`om_xpts`
(27,500 rows, mostly slightly), `om_xcar` (3,000), the conditional shares (`*_c`, `*_cq`), `om_mate_out`
(374), `qb_av`/`qb_ps` (51), `vol` (12), `vacated` (3).

| Pos | Pooled | z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (z) | Targeted (z, n) | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| QB | 0.000% | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (324) | unchanged |
| RB | +0.040% | 2.24 | +0.06 | +0.10 | +0.04 | +0.04 | +0.06 | **−0.05 (−1.26)** | +0.01% (0.15, 790) | **fails**: 2026 z < −1; under 0.5% |
| WR | +0.010% | 0.80 | +0.03 | +0.00 | +0.02 | +0.02 | −0.01 | +0.01 (0.40) | +0.09% (1.68, 1,217) | sound path passes |
| TE | −0.010% | −0.41 | −0.01 | +0.00 | +0.02 | −0.01 | +0.00 | **−0.04 (−1.26)** | +0.02% (0.39, 536) | **fails**: 2026 z < −1 |
| K, DEF | 0 | 0 | | | | | | | | unchanged |
| QB+RB+WR+TE | +0.014% | 1.93 | | | | | | −0.01% (−0.94) | +0.04% (1.48, 2,867) | |

Event subsets (pct, z): RB teammate out +0.11% (2.65), returner −0.05% (−0.43); WR QB change −0.08%
(−1.75); TE new team −0.12% (−2.32), teammate out −0.02% (−0.62). Player-season view (late residual
gain, z): RB under-performers −1.35, WR over-performers −1.46, TE over-performers −1.42; the rest within ±0.6.

Every effect is a few hundredths of a percent: the chance changes who counts as out for teammates' roles,
and graded rows are games he played. The rule is a per-position z ≥ −1 on 2026; RB and TE miss it.

## 3. The blend

Not affected, since nothing is adopted. Had it been: the blend's champion columns `om_xtgt_cq`,
`om_xcar_cq`, `om_xpts_cq`, `om_xpts_imp_cq`, `om_tsh_c`, `om_csh_c` (and `vacated` on 3 rows) read
teammates' `p_play` through rule 3 and own_model's shares, so their values would move on rows with a listed
teammate while the exports were trained on the old values (same meaning, "expected out", different reading
of who is). The feature store's own availability columns (`a_mate_*`, `a_rep_noninj`) read statuses and the
reason directly (`fsg/avail.py`) and would not change. The player's own `p_play` is not a blend input; it
only multiplies the blend's healthy value (`blend_live`).

## 4. What would close it

- The calibration gain is in the player's **own** chance (his value = healthy × chance), which our points
  test can't see (graded rows are games played). The harm, if real, comes through **teammates' roles**.
  A variant that serves the split chance for the player himself and keeps rule 3's and own_model's
  teammate reading on the pooled cell would leave own_model's points unchanged (by construction) and keep
  the Brier gain. It needs a second availability field (or the role readers taking the pooled cell) in
  `matrix.week_rows`, `own_model.add_fields` and `model.py`'s value, and its own full check. Named here
  after seeing these results, so it is a new idea, not a rescue of this one.
- Re-run this check at season end (2026 has 12 graded weeks; RB and TE 2026 are −1.26, a few rows from −1).

## Code

- `status.non_injury`, `status.reason_class` (the one reader; `matrix.non_injury` is an alias).
- `features.reason_of(row)`; `PlayProbability` fits `status|practice|ni` and `|inj` cells (shrunk, K = 20),
  `p(status, practice, reason=None)`; `SPLIT = False` at the time (on since section 5, own chance only).
- `matrix.week_rows` collects each line's reason and passes it to `rows_out_now` and the row's `p_play`
  (a no-op while `SPLIT` is off).
- `research_noninjury_reasons.py repack` would carry an adopted change into `data/training` (each packed
  field moved by its rebuild delta, so no unrelated drift); not run.
- Tests: `tests/test_matrix.py` `ReasonSplit` (rest vs injured DNP, pooled fallback, thin-cell shrinkage,
  rule 3 reads the reason, wiring, the live default). Mutations: 6 of 6 caught.

## 5. Own chance only (7 Dec 2026)

### Registered (written before any result)

- **Form**: the split (K = 20) serves the player's **own** chance only: his `p_play` (value = chance ×
  value if he plays, lineups, auto-subs and in-doubt, waivers, trades, league odds, the card). Every reader
  that turns a listing into "out for roles" reads the pooled cell: rule 3's `out_now`
  (`matrix.rows_out_now` → `PlayProbability.p_roles`) and own_model's availability-weighted shares, its
  conditional shares, its mate-out flag and its QB starter choice (`own_model._p_roles` → the row's
  `p_play_roles`, the pooled cell; rows without the field read `p_play`, which equalled it). `vacated`
  reads report statuses only and is unchanged by construction.
- **Pass (by construction, checked)**: matrix rows rebuilt from raw data 2020–26 on both sides (base: split
  off; own: as served), same process conditions. Every field except `p_play`, `p_play_roles` and `qb_pfield`
  (the QB's own `p_play`) identical on every row; own's `p_play_roles` equal to base's; the blend's
  champion columns (`fsg.champ.LEGACY`) identical; own_model's walk (rolling origin 2021–26) exactly 0 at
  every position. If anything else moves, the change is not adopted.
- **Gain**: Brier and log loss of the served `p_play` against whether he played, QB/RB/WR/TE rows with a
  known outcome, rolling origin 2021–26 (season Y's table fitted on 2020..Y−1), paired, SEs clustered by
  team-game; per season and on the rows whose chance moved. Adopted on the sound path when the chance is
  no worse pooled and on 2026 (z ≥ −1) and the points test is exactly 0.

### Results

**Same conditions on both sides.** A first rebuild showed `qb_ps`, `qb_av` and a few QB `qb_pfield` values
moving on 3,000–5,000 QB rows from 2021 Week 6 on. That is not this change: a rebuild of the same week with
the split off moves them too, and they follow the process's hash seed (`PYTHONHASHSEED` 2, 4, 5, 6, 7 give
13–41 QB rows of 2021 Week 6 different; 0, 1 and 3 match). `qb_avail`/`qb_context` break a tie in set
order somewhere (pre-existing; the earlier full check's "qb_av/qb_ps (51)" is the same noise). Both sides
were therefore rebuilt with `PYTHONHASHSEED=0` (2020–26, 55,495 rows each, every row matched).

**Zero-diff (rows as `matrix.week_rows` made them, and again after own_model's inputs were re-added):**

| Check | Result |
|---|---|
| Rows compared | 55,495 (all keys matched) |
| Fields differing | `p_play` only, on 5,353 rows (RB 1,447, WR 2,616, TE 1,290; QB, K, DEF 0) |
| `p_play_roles` own vs base | 0 differ |
| om_*, `vacated`, `rec_out`, `qb_av`, `qb_ps`, `vol`, every other field | 0 differ |
| Blend's champion columns (`fsg.champ.LEGACY`, 81 of 83 on the rows; the other 2 are products of them) | 0 differ |

**Points (own_model's walk, rolling origin 2021–26):** control exactly 0, second walk identical; own vs
base **0.000% at every position and season** (QB 3,167, RB 7,397, WR 12,027, TE 5,467, K 2,771, DEF 2,910
graded rows), targeted rows 0 (n 2,867), rows of a team whose chance moved 0 (n 21,421). The blend's inputs
being identical, its healthy value is unchanged; the served `p_play` multiplies it (`blend_live`), as it does
own_model's.

**The served chance** (QB/RB/WR/TE rows with a known outcome; + = own better):

| Season | Rows | Moved | Brier base → own | z | Log loss base → own | z | Moved rows: Brier |
|---|---|---|---|---|---|---|---|
| 2021 | 7,540 | 1,027 | 0.15712 → 0.15624 | 3.4 | 0.94981 → 0.94787 | 2.6 | 0.1118 → 0.1053 |
| 2022 | 7,536 | 977 | 0.14511 → 0.14452 | 2.8 | 0.89920 → 0.89766 | 3.0 | 0.1055 → 0.1009 |
| 2023 | 7,311 | 839 | 0.13064 → 0.12985 | 3.4 | 0.78525 → 0.78305 | 4.1 | 0.0797 → 0.0728 |
| 2024 | 7,232 | 773 | 0.12877 → 0.12857 | 0.9 | 0.78965 → 0.78909 | 1.1 | 0.0486 → 0.0466 |
| 2025 | 7,472 | 995 | 0.13375 → 0.13268 | 3.7 | 0.84426 → 0.84156 | 4.2 | 0.0910 → 0.0830 |
| 2026 | 4,955 | 742 | 0.12503 → 0.12459 | 1.6 | 0.80369 → 0.80239 | 2.0 | 0.0797 → 0.0767 |
| **All** | **42,046** | **5,353** | **0.13755 → 0.13687** | **6.6** | **0.84860 → 0.84686** | **7.0** | 0.0881 → 0.0828 (z 6.7) |

(The rows' outcome is "had a stat line", so unlisted players who were cut or inactive count too; the levels
are higher than section 1's report-line population, the gain is the same size.)

### Decision

**Adopted** on the sound path: a real, measured fact (a rest day is not an injury), better in every season,
with our model's points exactly unchanged by construction and by check. `PlayProbability.SPLIT = True`.

- **Own chance (`p_play`, the split):** the row's value (healthy × chance), lineup choice, auto-subs and
  in-doubt, waivers, trades, league odds, ranges, the card, and with_without's teammate chance (a
  probability that he plays, not a role input).
- **Teammates' roles (the pooled cell):** `matrix.rows_out_now` (rule 3, `PlayProbability.p_roles`), the
  row's `p_play_roles`, read by own_model's shares, conditional shares, mate-out flag and QB starter choice
  (`own_model._p_roles`). `vacated` reads report statuses only. The hurt-this-week hook moves `p_play` alone,
  after own_model's inputs (as before).
- **Training:** `data/training/rows_2021..2025` repacked (`repack_own`): 4,607 rows take the served chance,
  `p_play_roles` keeps the pooled one; nothing else moved (checked field by field; 2020 has no earlier
  table and is unchanged). The current season's rows are rebuilt by the build. Fits in `data/models` that
  read `p_play` (the range model's chance of sitting, `sim_fit`) were not refitted here; they read the new
  chance at their next refit.
- **Open:** the QB tie-break that depends on the hash seed (`qb_avail`/`qb_context`), above.
- **Mid-week, an injured DNP with no status** (not cleared by `matrix.midweek_lines`, which keeps an injured
  line) now reads the split's injured cell, 0.32, not the pooled 0.70, though that cell is fitted on final
  (Friday) lines. It is rare: Sleeper had listed 32 of 32 such players by Thursday in the week sampled
  (`reports/research_midweek_practice.md`), and a Sleeper status replaces the line's reason with the pooled
  cell (`merge_live_report` drops it). Teammates' roles read the pooled 0.70 either way.
- **A status Sleeper raises** over the nflverse line (`matrix.merge_live_report`) drops that line's reason:
  the reason is older than Sleeper's news, so his chance reads the pooled cell (review fix, 7 Dec).

### Code (own chance only)

- `features.PlayProbability`: `SPLIT = True`; `p(status, practice, reason)` is the own chance,
  `p_roles(status, practice)` the pooled cell for teammates' roles.
- `matrix.week_rows`: `p_play` (own) and `p_play_roles` (roles) on every skill/QB row; an off-report absence
  and the QB's `qb_avail` chance set both. `rows_out_now` reads `p_roles`; `p_play_roles` is in `PACK_KEYS`.
- `own_model._p_roles(row)`: `p_play_roles`, else `p_play` (rows built before the field, where they are equal).
- Tests: `tests/test_matrix.py` `ReasonSplit` (served live; rule 3 reads the pooled cell; own_model reads
  the roles field; the week_rows wiring); `tests/test_switch_inputs.py` stubs give `p_roles`. Mutations
  caught (5 of 5): own_model reading `p_play`; rule 3 reading the split; SPLIT off; `p_play_roles` reading
  the split; `p_play` reading the pooled cell.
  Review fixes (`reports/noninjury_review.md`): `ReasonSplit.test_every_role_read_takes_the_roles_field`
  (RB pair, two `qb_start` QBs, every row's `om_*`) catches each role read broken alone; the capped QB
  branch, the offline readers and the stale-reason drop have their own tests.
