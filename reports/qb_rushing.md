# QB rushing, availability and surroundings (agent B)

## Update: combined with agent A's change (e722726). Read this first.

Agent A's change is two parts:
- qb_proj's backup share now uses the median.
- `matrix.Models.predict` gives any QB who isn't the expected starter `qb_own` as is.

With that in place, the availability factors below add nothing measurable. These are the results on the rebuilt rows, rolling origin 2021–26, each row against the live design (A's hook on, moved QBs in):

| Variant | Pooled gain ± SE | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Live without A's hook | −0.063 ± 0.021 (−0.80%) | −0.120 | +0.011 | −0.046 | −0.033 | −0.088 | −0.138 |
| `qb_av` + `qb_ps` with A's hook | +0.003 ± 0.009 (+0.04%) | −0.011 | +0.026 | +0.002 | −0.011 | +0.011 | +0.002 |
| `qb_av` + `qb_ps`, no hook | −0.053 ± 0.027 | −0.157 | +0.031 | −0.015 | +0.023 | −0.098 | −0.145 |
| A's hook only when p(start \| on) < 0.5 | −0.008 ± 0.005 | +0.014 | −0.009 | −0.007 | −0.025 | −0.015 | −0.006 |
| The same, plus `qb_av` + `qb_ps` | +0.010 ± 0.013 (+0.13%) | +0.016 | +0.038 | −0.016 | +0.020 | +0.011 | −0.023 |
| A's hook if p < 0.5, else a full game as the starter | +0.002 ± 0.015 | +0.018 | +0.008 | −0.025 | +0.033 | −0.008 | −0.033 |
| `qb_av` in the hook when p < 0.5 | −0.086 ± 0.027 | −0.060 | +0.078 | −0.094 | −0.095 | −0.232 | −0.121 |

**What this means:**
- A's hook does the job `qb_av`/`qb_ps` did, more directly. It is the best combination.
- `qb_av` and `qb_ps` stay out of the champion. They are registered as the challenger group `qb_avail`.
- **Trade fix.** It is now in the rows: a QB listed first on another team's chart before kickoff gets that team's row. On the old rows it measured +0.007 ± 0.006 pooled (2026 +0.056); it touches only 3 rows, so it isn't statistically proven. It is kept as a data correction: a QB who starts for CIN is no longer projected as a CLE backup.
- **Chance of playing.** QB `p_play` is now `p_field`. This doesn't affect MAE, which is graded on played games only.

**Live own QB design against Sleeper** (rebuilt rows, this change in):

| Season | Rows | Sleeper MAE | Our own MAE | Ours vs Sleeper |
|---|---|---|---|---|
| 2021 | 564 | 8.767 | 8.261 | +5.8% |
| 2022 | 532 | 7.722 | 7.505 | +2.8% |
| 2023 | 569 | 7.492 | 7.832 | −4.5% |
| 2024 | 568 | 7.884 | 8.150 | −3.4% |
| 2025 | 564 | 7.945 | 7.891 | +0.7% |
| 2026 (Weeks 2–10) | 277 | 8.032 | 8.170 | −1.7% |
| **Pooled** | | | | **+0.20% ± 1.0%** (level) |

**What is integrated:**
- **`matrix.py`:**
  - `qb_avail_factors` adds `qb_ps`, `qb_av` and `qb_pfield` to QB rows.
  - `qb_moved` checks for team changes, and the QB branch of `week_rows` builds the row for the new team, with `moved_from` recorded.
  - QB `p_play` = `p_field`. It stays 0 when he's Out. It is capped by the status table for "IR (off report)", and for a live Sleeper status the nflverse report doesn't have yet.
  - The new keys are added to `PACK_KEYS`, plus the challenger group `qb_avail`.
- **`model.py`:** the QB chance-of-playing flag names its basis.
- **`qb_proj.py`:** `project(..., as_starter=True)` and `qb_value(..., as_starter=True)`.
- **`qb_avail.py`:** it now reads qb_proj's cached play-by-play aggregate, so there is no extra download at runtime.
- **Rows:** rebuilt for 2020–2026 and repacked for 2020–2025.

**Unchanged:** `FACTORS["QB"]` and A's hook.

**Question:** our own QB projection (design "own") trails Sleeper's. How much of that comes from rushing, from who starts, and from the players around him, and what closes it?

**Answer:**
- **Who starts is the gap.** Rushing and the surroundings are not.
- On full games by the expected starter, we are already *better* than Sleeper.
- The whole gap is backups and surprise starters:
  - backups who come off the bench;
  - backups who start when a questionable starter sits;
  - expected starters who don't start.
- One change passes the owner's rolling-origin bar. It weighs our full-game projection by the chance he started, given he took a snap. A traded QB is projected as his new team's starter.
- That change cuts the pooled 2021–26 gap to Sleeper from −1.00% to −0.17%. On 2026 Weeks 2–10, our error falls from 8.39 to 8.33; Sleeper's is 8.03.

Code:
- `scripts/qb_avail.py`: starter probability, chance he takes a snap, team changes.
- `scripts/qb_rush.py`: rushing from its parts, and a play-by-play aggregate of who took the snaps.
- `scripts/qb_rush_eval.py`: the evaluation (offline, numpy, ~3 minutes).
- `tests/test_qb_rush.py`: synthetic, no network.

Numbers: `reports/qb_rushing.json`. To rerun: `python scripts/qb_rush_eval.py`. It needs the play-by-play `.csv.gz` files in `.cache/pbp_raw/` or network access.

## Protocol (rolling origin, the owner's rule)

- **Walk-forward:** each season Y from 2021 to 2026 is predicted week by week. Every week uses `matrix.Models` fitted only on earlier rows. That is the exact live fit: ramp season weights, ridge, and the median calibration of "own".
- **No tuning:** the modules' settings were fixed in advance. Their learned tables (start rates, relief points, calibrations) use only earlier weeks.
- **Rows:** QB rows that played, with the actual known, where Sleeper or the last-4 average is 3+. These are `calibrate.py`'s rule and the same for every variant: 3,069 rows, of which 277 are in 2026.
- **Standard errors:** paired, clustered by team-game (`stats.paired_diff`).
- **Adopt only if all of these hold:**
  - pooled gain over 2 SE and at least 0.5% of MAE;
  - ahead, or within 1 SE, in at least 4 of 6 seasons;
  - not worse on 2026.

## 1. Where the gap to Sleeper is (live "own" design)

Gap is |own error| − |Sleeper error|; positive means we are worse. Each slice's contribution is its total gap divided by all rows. Pooled over 2021–26 the gap is **+0.080** (own 8.059 against Sleeper 7.979).

| Slice | Rows | Contribution | After the change |
|---|---|---|---|
| Expected starter, full game | 2,420 | **−0.215** (we're better) | −0.213 |
| Expected starter, partial game (under 80% of snaps) | 122 | −0.031 | −0.037 |
| Relief: backup off the bench, didn't start | 269 | **+0.180** | +0.167 |
| Surprise start: not the expected starter, but started | 170 | **+0.091** | +0.053 |
| Expected starter who didn't start | 85 | +0.047 | +0.044 |
| Traded or new team (on another team's chart) | 3 | +0.009 | +0.001 |

- **Rushing.** For expected starters, compare each projection's rushing points against the actual rushing points (MAE):

  | Season | qb_proj (now) | qb_rush (new) | Sleeper |
  |---|---|---|---|
  | 2021 | 2.41 | 2.44 | 2.31 |
  | 2022 | 2.38 | 2.41 | 2.37 |
  | 2023 | 2.65 | 2.54 | 2.20 |
  | 2024 | 2.66 | 2.61 | 2.39 |
  | 2025 | 2.39 | 2.40 | 2.49 |
  | 2026 | 2.05 | 2.16 | 2.44 |

  - Sleeper's rushing was better from 2021 to 2024, and ours has been better in 2025–26.
  - Swapping Sleeper's rushing into our total changed MAE by −0.01 on 2025 and +0.11 ± 0.07 on 2026.
  - Rushing is a small, season-dependent piece. It is not why we trail.
- **Partial games** (in-game exits, blowout pulls): we already do slightly better than Sleeper there.
- **Caveat on the benchmark:** every Sleeper QB projection file we checked has a `last_modified` stamp after the game date (2023 Week 8; 2025 Weeks 5 and 12; 2026 Weeks 9 and 10).
  - So we can't confirm that Sleeper's number was fixed before kickoff.
  - Its edge on surprise starts and on backups (it projects 0 for a QB who won't start) may include news up to inactives. Rule 7 keeps that news outside the app.

## 2. Availability: `qb_avail.start_prob(U, s, w, gsis, team)`

**Inputs.** For any QB on a team, it uses:
- qb_context's expected starter and the depth chart as it stood before kickoff;
- that week's report status and final practice;
- whether he started the team's last game.

**Outputs.**

| Output | Meaning |
|---|---|
| `role` | starter, backup or other |
| `team` | his team; a QB listed first on another team's chart before kickoff is that team's starter |
| `p_start` | chance he starts |
| `p_field` | chance he takes a snap |
| `p_start_if_on` | chance he started, given he took a snap |
| `p_full` | chance a starter plays the whole game |

**What the table learned** (3,530 team-weeks, 2020 to 2026 Week 10). These are the expected starter's chances of starting by report status and final practice:

| Status and final practice | Starts |
|---|---|
| No status | 92.5% |
| No status, but did not practise | 69% |
| Questionable, full practice | 71% |
| Questionable, limited | 55% |
| Questionable, limited, didn't start the last game | 34% |
| Questionable, did not practise | 41% |

- When the starter sits, his backup starts 77% of the time.
- When the starter starts, the backup gets on the field 16% of the time, or 24% when the spread is 10 or more.
- A starter plays the whole game 93% of the time, or 90% when the spread is 10 or more.

**Calibration (Brier score, lower is better):**

| Season | `p_field` against "took a snap" | Current QB `p_play` | `p_start_if_on` against "started" (graded rows) | Expected-starter flag |
|---|---|---|---|---|
| 2021 | 0.133 | 0.305 | 0.066 | 0.096 |
| 2022 | 0.104 | 0.257 | 0.056 | 0.087 |
| 2023 | 0.109 | 0.304 | 0.069 | 0.095 |
| 2024 | 0.114 | 0.292 | 0.069 | 0.108 |
| 2025 | 0.068 | 0.287 | 0.046 | 0.059 |
| 2026 | 0.040 | 0.230 | **0.032** | **0.025** |

- The current `p_play` is near 1 for every healthy backup, which is why its Brier is so high.
- `p_start_if_on` beats the flag in 2021–25 but not in 2026.

## 3. Results against the live "own" design (gain in points; + = better)

**The adopted change: trade fix + `qb_av` + `qb_ps`.** It replaces `qb_own` with `qb_av` = p × full + (1 − p) × relief. Here p is `p_start_if_on`, "full" is qb_proj's projection as the starter of his expected team, and "relief" is the mean that bench appearances scored over the three seasons before. It also replaces `qb_start` with `qb_ps` = `p_start_if_on`.

| Season | Rows | Sleeper MAE | Own (now) | **New** | Gain vs own ± SE | % | New vs Sleeper |
|---|---|---|---|---|---|---|---|
| 2021 | 564 | 8.767 | 8.475 | 8.482 | −0.007 ± 0.069 (tie) | −0.08% | +3.3% |
| 2022 | 530 | 7.750 | 7.453 | 7.387 | +0.066 ± 0.037 | +0.88% | +4.7% |
| 2023 | 569 | 7.492 | 7.907 | 7.845 | +0.062 ± 0.046 | +0.78% | −4.7% |
| 2024 | 565 | 7.905 | 8.180 | 8.067 | +0.113 ± 0.042 | +1.38% | −2.1% |
| 2025 | 564 | 7.945 | 8.082 | 7.984 | +0.098 ± 0.056 | +1.21% | −0.5% |
| 2026 (W2–10) | 277 | 8.032 | 8.390 | 8.325 | +0.065 ± 0.057 | +0.77% | −3.7% |
| **Pooled** | 3,069 | 7.979 | 8.059 | **7.993** | **+0.066 ± 0.022 (z 3.07)** | **+0.82%** | **−0.17%** (was −1.00%) |

It wins or ties in 6 of 6 seasons, and **passes**.

**Every variant, pooled 2021–26:**

| Variant | Pooled gain ± SE | % | Seasons won or tied (of 6) | 2026 | Verdict |
|---|---|---|---|---|---|
| `qb_own` → `qb_av` only | +0.055 ± 0.018 | +0.68% | 6 | +0.061 | passes |
| `qb_own` → `qb_av`, `qb_start` → `qb_ps` (no trade fix) | +0.068 ± 0.022 | +0.84% | 6 | +0.074 | passes |
| **Trade fix + `qb_av` + `qb_ps`** (recommended) | **+0.066 ± 0.022** | **+0.82%** | 6 | +0.065 | **passes** |
| The same, with recent/xfp × p replacing recent/xfp | +0.071 ± 0.023 | +0.88% | 6 | +0.050 | passes; not better by a margin worth the extra factors |
| `qb_av` with the median relief level | +0.063 ± 0.020 | +0.78% | 6 | +0.066 | passes; the mean is simpler and equal |
| Backups (p < 0.5) get their own model (`own_split`) | +0.064 ± 0.039 | +0.79% | 6 | **+0.203 ± 0.102** | fails (1.6 SE) |
| `qb_start` → `qb_ps` only | +0.012 ± 0.016 | +0.15% | 5 | +0.025 | fails |
| Add `qb_ps` | +0.020 ± 0.022 | +0.24% | 6 | −0.000 | fails |
| Add recent and xfp × p | +0.004 ± 0.014 | +0.05% | 6 | −0.013 | fails |
| Trade fix alone | +0.004 ± 0.005 | +0.05% | 2 | +0.038 | fails (it touches 3 rows) |
| Add exit risk (1 − `p_full`) | −0.014 ± 0.010 | −0.17% | 4 | −0.013 | fails |
| Add blowout (\|spread\| ≥ 10) | −0.021 ± 0.017 | −0.26% | 5 | −0.034 | fails |
| `qb_own` with qb_rush's rushing in place of qb_proj's | −0.002 ± 0.012 | −0.03% | 3 | −0.027 | fails |
| Add qb_rush rushing points | +0.006 ± 0.012 | +0.08% | 5 | −0.035 | fails |
| Add designed runs and goal-line share | −0.004 ± 0.017 | −0.05% | 6 | −0.007 | fails |
| `qb_av` + `qb_ps` built on qb_rush's rushing | +0.059 ± 0.022 | +0.73% | 6 | +0.000 | worse than with qb_proj's rushing |
| Add OL starters out (50%+ snaps, listed Out/Doubtful) | −0.020 ± 0.011 | −0.25% | 2 | −0.025 | fails |
| Add air-yards share of receivers out | −0.014 ± 0.008 | −0.17% | 4 | −0.045 | fails |
| `rec_out` → air-yards share out | −0.011 ± 0.007 | −0.13% | 4 | −0.033 | fails |
| Add top receiver (20%+ target share) out | −0.033 ± 0.018 | −0.41% | 3 | −0.008 | fails |
| Add cold (under 40°F, outdoors) | −0.009 ± 0.011 | −0.12% | 5 | −0.004 | fails |
| Add turf | +0.015 ± 0.012 | +0.18% | 6 | −0.026 | fails |
| Add away | −0.015 ± 0.016 | −0.18% | 5 | −0.030 | fails |

**Other notes on the results:**
- **Backup-model variant.** It is the largest single 2026 gain, at +2.4%. But it is unstable: −0.08 in 2024, +0.00 in 2022. Worth watching as a challenger.
- **Multiple comparisons.** Several availability forms were compared on the same seasons, so this is a mild multiple-comparison risk. The recommended form is the simplest one that passes. All the passing forms are within 0.015 points of each other.
- **Remaining gap.** After the change, it is relief appearances (+0.167) and surprise starts (+0.053): weeks where Sleeper knew from news who would start.
- **The surprise starts we now catch:**
  - Brissett for a questionable Murray (2025 Weeks 6–7): 1.0 → 10.9.
  - Rudolph for Rodgers (2025 Week 12): 1.1 → 10.9.
  - Flacco at CIN (2025 Week 6): 2.9 → 10.8.
  - Cousins traded (2026 Week 10): 2.9 → 10.4, against 16.4 actual.
  - Brissett traded (2026 Week 10): 0.5 → 8.2, against 9.8 actual.
- **Trade-fix rows.** A matrix row's team is the player's last team, so the trade fix also needs that team's implied points. In the evaluation, only `qb_own`, `qb_start` and implied points are switched to the new team. The other line factors stay those of the old team. The chief of staff's hook should rebuild the row for the new team.

## 4. Rushing: `qb_rush.rush_points(U, s, w, gsis, team, dropbacks=None)`

**How it works.** Each part is shrunk toward QBs with little history, then calibrated (a + b·raw, plus spread and total for yards) on earlier seasons' expected starters:
- designed runs a game, with kneel-downs separated;
- scrambles per dropback, × the caller's dropbacks;
- kneel-downs from the spread;
- yards per designed run and per scramble;
- touchdowns from goal-line opportunity: his share of the team's rushes inside the 5, × the team's goal-line rushes, × the QB goal-line TD rate;
- 40+ runs.

**Checks.**
- The play-by-play totals match qb_proj's exactly (2025: 15,116 QB rushing yards and 155 rushing TDs).
- QBs took 26% of goal-line rushes in 2025. 46% of those were TDs, and 92 of 155 QB rushing TDs came from inside the 5.

**Result: not adopted.** Against qb_proj's rushing:
- rushing-points MAE was mixed: better in 2023 (−0.11) and 2024 (−0.04), worse in 2021, 2022 and 2026 (−0.13 ± 0.03);
- it added nothing as a matrix factor (rows above).

**Settings sensitivity** (no tuning; pooled rushing MAE from 2.42 to 2.48 for every setting):
- TDs from his own TD rate: 2.423, against 2.430 for goal-line share;
- no script terms: 2.428;
- designed runs shrunk over 8 games: 2.437;
- 8 games of history: 2.477.

The module stays as research code with a tested hook.

**Research checks (2020–26, QBs with 8+ games in back-to-back seasons, 144 pairs):**
- **How stable each rate is from one season to the next:**

  | Rate | Correlation |
  |---|---|
  | Designed runs a game | 0.88 |
  | Rushing yards a game | 0.85 |
  | Scrambles per dropback | 0.77 |
  | Rushing TDs a game | 0.69 |
  | Goal-line rushes a game | 0.63 |

- **Goal-line opportunity** predicts next season's rushing TDs *less* well than his past TDs do (0.64 against 0.69). That is why the opportunity model didn't help.
- **Coach:** designed QB runs follow the QB, not the coach.
  - Same QB, new coach: r = 0.59 (45 pairs).
  - Same coach, new QB: r = 0.10 (43 pairs).
  - A coach-run factor isn't worth building. This is the same pattern as RB committees, which come from personnel.

## 5. Research notes (what public systems use; free data)

- **Public analyses.** Rushing is described as the most stable part of QB scoring and a floor rather than a ceiling. Goal-line work ("tush push") drives projected rushing TDs. See [FantasyPros 2026](https://www.fantasypros.com/2026/08/fantasy-football-why-rushing-quarterbacks-win-leagues-2026-konami-code-qbs/), [PFF](https://www.pff.com/news/fantasy-football-does-a-quarterbacks-rushing-ability-set-their-fantasy-floor-or-ceiling), [4for4 on predictable QB stats](https://www.4for4.com/2024/preseason/most-predictable-quarterback-stats) and [Footballguys](https://www.footballguys.com/article/tuccittotfp0qbrun). Our numbers agree on stability but not on goal-line opportunity.
- **Availability.** Questionable players overall play about 58–71% of the time ([TeamRankings](https://www.teamrankings.com/blog/nfl/nfl-injury-analysis-how-often-do-hurt-players-actually-play-1-of-4), [Footballguys 2025](https://www.footballguys.com/article/2025-chance-to-play-questionable-vs-doubtful), [Footballguys on practice participation](https://footballguys.com/article/2024-injury-index-chance-to-play-practice-participation)). Our QB-specific "starts" rate is lower: 55% when questionable with a limited practice, and 41% after missing practice.
- **Free point-in-time data.**
  - nflverse play-by-play: `qb_scramble`, `qb_kneel`, `qb_dropback`, `yardline_100`, `ydstogo`, `score_differential` and `game_seconds_remaining`. Designed runs are rushes without a dropback.
  - FTN charting via nflverse has `is_qb_sneak` from 2022 on ([dictionary](https://cloud.r-project.org/web/packages/nflreadr/vignettes/dictionary_ftn_charting.html)). It wasn't needed: a QB designed run with 2 or fewer yards to go is a good proxy.
  - Also used: depth charts (dated snapshots from 2025), injury reports with final practice, and snap counts (OL starters).
  - The schedule's `home_qb_id`/`away_qb_id` are post-game, so they are used only as outcomes.
- **Network.** 4for4 isn't reachable from this session; the link above comes from search results.

## Hooks for the chief of staff

1. **`matrix.qb_factors`.** Add:

   ```python
   a = qb_avail.start_prob(U, s, w, gsis, team)
   full = <qb_proj projection of gsis as the starter of a["team"]>["pts"]
   qb_av = qb_avail.expected_if_on(U, s, w, gsis, team, full)
   qb_ps = a["p_start_if_on"]
   ```

   - In `FACTORS["QB"]`, replace `qb_own` with `qb_av` and `qb_start` with `qb_ps`.
   - Add both to `PACK_KEYS` and repack `data/training`.
   - "As the starter" needs qb_proj to project a QB without the backup share. The evaluation does this by temporarily overriding `QBProjector.starter` (`qb_rush_eval.as_starter`). Agent A could add `project(..., as_starter=True)`.
2. **Trade fix in `matrix.week_rows`.** When `a["moved"]`, build the QB row for `a["team"]`: opponent, lines, implied points, `rec_out` and kickoff.
3. **Board chance of playing.** For QB rows, set `p_play = a["p_field"]`. Its Brier is 0.04–0.13, against 0.23–0.30 now. This is display and lineup only: it isn't graded by MAE, because MAE rows are played games.
4. **Not adopted:**
   - qb_rush's rushing, OL out, the receiver-absence variants, cold, turf, away, exit risk and blowout;
   - the backup-own-model design. Register it as a challenger: it's the largest 2026 gain but unstable.

## For agent A (passing)

- On full games by expected starters, our projection is already better than Sleeper's, pooled 2021–26.
- Passing changes can only show up there, which is 79% of rows.
- The backup share inside `qb_proj.project` (0.43 or 0.88 of a full game) is what `qb_av` replaces. If qb_proj adopts `p_start_if_on × full + (1 − p) × relief` itself, `qb_own` and `qb_av` become the same factor.
- Keep qb_proj's own rushing: it was as good as or better than the component model.
