# What else does the blend miss? An audit of game and news effects (research, 6 Dec 2026)

**Trigger (owner, 6 Dec 2026):** "Our new model is better. But misses things like lines, qb quality and maybe others. This should be included in the new model." The lines and the expected starter's quality level are being wired by another job (`reports/research_blend_lines.md`). This audit covers "maybe others".

**Question.** For every game-specific or news-type effect the champion (`scripts/own_model.py`) responds to, at WR, RB and TE: does the blend (the shipped recipes: WR E4+s, RB E3+R3+s, TE E6+R3+s) respond as strongly as the data supports, and what does any shortfall cost?

**Method.** Same harness and rows as the lines research: walk-forward graded rows 2021–26, paired on identical rows, SE clustered by team-game, seasons weighted equally. The no-change control scores exactly 0 in every adoption table. Scripts: `scripts/dev/bakeoff/audit/`; outputs in `.cache/blend/audit/`. Nothing is wired.
- **Sensitivity** (`sens.py`, `sens_report.py`): L2, M1 and the champion are refitted point-in-time on each season's 4-week blocks, at their frozen settings (as `lines/pd.py`). Each block's graded rows are re-scored with the effect turned off and usage held.
  - The refits reproduce the stored series: MAE WR L2 4.532 vs 4.515, M1 identical, champion 4.620 vs 4.604; RB and TE within 0.01.
  - "Ship" sensitivity is the ship's members: WR (L2 + M1) / 2; TE (champion + L2 + M1) / 4, with the rank member held; RB (champion + L2 + M1) / 3, an approximation of the stack.
- **The data's response** = the champion's sensitivity + what the champion leaves: the slope of actual points on the event, given its number (number's coefficient free). The same with the ship gives a second estimate. Both are in the tables.
- **Error and bias** (`rows.py`): the ship against the champion on the affected rows, all rows and starters. Starters are each week's top 24 WR, 12 RB, 12 TE by the mean of the two numbers.
- **Cost** = the ship's MAE loss to the champion on the affected starters (points a row) × affected starter rows a week. It is the points of starter error a week the blend gives back. Ranking is pooled over positions (`rank.py`).

## Ranked table

Cost in points of starter MAE a week, pooled over positions (largest position in brackets). Response is all rows, points (opponent: per 0.1 of `opp_allowed`; spread and total: per point). "Data" is the champion's response + its leftover. A full per-position table is in Appendix A.

| # | Effect | Cost, pts a week | Ship vs champion, affected starters | Response all rows, ship / champion / data | Leftover in the ship, all rows | Cause | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | **Home game** | 1.03 (WR 0.87) | WR −1.01% (z −1.5); away +1.78% (z +2.9) | WR +0.01 / 0.00 / +0.11 | WR +0.21 (z 2.1) | Mostly the lines: home teams are 3.3 points better on the spread, and the blend's spread slope is a third of the champion's. With spread and total held, two thirds of the home gap goes. | Part of the lines gap (being fixed) |
| 2 | **Spread** (total held) | 0.39 (WR 0.21) | WR −0.46% (z −0.4) | WR +0.016 / +0.056 / +0.039 a point | WR 0.00 | Lines, as the lines job found. | Lines gap (being fixed) |
| 3 | **Listed Questionable or Doubtful (played)** | 0.39 (WR 0.35) | WR −3.56% (z −1.5) | WR −0.36 / 0.00 / −1.0 | WR −0.88 (z −3.5); TE −0.75 (z −2.2) | Both miss. The blend has the columns (`a_rep_*`); L2 moves −0.58, the trees −0.15. The data's response grows with the player (starters −2.7), and an additive column can't give that. Unpenalising the columns doesn't help. | **Gap, top three** |
| 4 | **QB change** (starter 0.08+ from recent QBs, last passer ruled out, new starter) | 0.30 (WR 0.23) | WR −4.42% (z −1.4); TE −2.63% | WR 0.00 / −0.13 / −0.35; starters 0.00 / −0.46 / −3.0 | WR −0.33 (z −1.9); TE −0.26 (z −1.8) | Neither member responds to `qb_good_delta` or `q_swap`, even unpenalised. The champion's QB layer is multiplicative (1 + b × delta on the number); the data's effect scales with the player. Missing a pre-multiplied form. | **Gap, top three** |
| 5 | **Limited/DNP practice, no game status** | 0.30 (RB 0.15, WR 0.15) | RB −4.80% (z −1.6); WR −1.00% | WR −0.21 / 0.00 / −0.08 | ≈ 0 everywhere (\|z\| ≤ 0.8) | No signal: neither model leaves anything. | Top three by cost, but noise: no fix gains |
| 6 | Key teammate out | 0.27 (WR) | WR −0.68% (z −0.7); RB +0.85%; TE +0.30% | WR +0.36 / +0.16 / +0.59 | WR +0.42 (z 3.3); RB +0.41 (z 2.5) | Both under-respond equally (the champion leaves +0.44). The blend responds more than the champion. | Handled better than the champion; both short |
| 7 | Wind 15+ mph | 0.19 (WR 0.15) | WR −1.92% (z −1.0); TE +2.64% | WR −0.15 / −0.53 / −0.96 | WR −0.74 (z −3.0); TE −0.64 (z −2.9) | The blend responds at a quarter of the champion's strength; both leave some. A raw legacy column, a rare event (6%), under the one penalty: the lines' cause. | Gap in slope, small in error |
| 8 | Opponent defence (`opp_allowed`) | 0.16 (WR) | WR −0.60%; RB +0.53%; TE +0.54% | WR +0.050 / −0.020 / +0.039 per 0.1 | ≈ 0 (TE +0.05, z 2.0) | The blend reads 209 opponent columns; the champion one ratio. | **Handled as well or better** |
| 9 | Game total (spread held) | 0.15 (TE) | TE −0.84%; WR +1.23% | WR +0.017 / +0.051 / +0.072 a point | +0.03 a point (WR z 2.1) | Lines. | Lines gap (being fixed) |
| 10 | Freezing | 0.14 (RB 0.10) | RB −3.39% (z −1.0) | WR −0.04 / +0.03 / −0.34 | RB +0.63 (z 2.1), WR −0.35 | Small and inconsistent in sign. | Noise |
| 11 | Short week | 0.10 (TE) | TE −1.51% (z −1.0); WR +3.01% | ≈ 0 / ≈ 0 / +0.2 to +0.4 | +0.2 to +0.3 (z ≤ 1.5) | Nobody responds; the data barely does. | Noise |
| 12 | New team | 0.09 (RB) | WR **+8.62% (z 3.5)**; RB −2.13%; TE +2.85% | WR −0.09 / −0.29 / −0.34 | TE −0.31 (z −2.5); WR −0.26 (z −1.9) | Weaker slope than the champion, better error. | **Handled better (error)** |
| 13 | Dome | 0.07 (TE) | WR +1.07%; RB +1.20%; TE −0.50% | WR +0.21 / +0.29 / +0.48 | ≈ 0 | Same response as the champion. | **Handled as well** |
| 14 | Role down (depth demotion, snap step −0.15) | 0.05 (TE) | WR +2.30%; RB +1.55%; TE −1.78% | WR −0.04 / −0.31 / −0.60 | ≈ 0 | A third of the champion's slope; error level or better. | Handled as well (error) |
| 15 | Off a bye | 0.03 (RB) | WR +1.98%; TE +2.50% | ≈ 0 / 0 / −0.2 to −0.4 | ≈ 0 (z ≥ −1.6) | Nobody responds. | Noise |
| 16 | Returner (back from an absence) | 0 | WR +0.17%; RB +7.91%; TE +4.12% (z 1.3) | WR −0.44 / −1.04 / −1.41 | WR −0.41 (z −2.8); TE −0.36 (z −3.8); RB 0.03 (champion −0.62, z −3.3) | Half the champion's slope, but better error. | **Handled better (error)**; slope short at WR/TE |
| 17 | Role up (depth promotion, snap step/jump +0.15) | 0 | WR +2.17%; RB +0.14%; TE +1.20% | WR +0.03 / +0.30 / +0.11 | ≈ 0 | The champion over-responds at WR (data +0.1; starters −0.4). | **Handled better** |
| 18 | Core teammate returning | 0 | WR +1.59%; RB +1.97%; TE +0.46% | WR −0.05 / 0 / −0.35 | WR −0.17 (champion −0.35) | The champion has no input; the blend's is small. | **Handled better** |
| — | **Weekly expert rank at WR** (no rank member) | no champion contrast | — | — | **WR −1.44 a log-rank (z −8.0)**, starters −1.88 (z −5.6); RB +0.34; TE −0.41 | A missing member: RB and TE have one, WR doesn't. The largest leftover of the audit. | **Gap; fix tested** |

**Rain** has no column in the store; it couldn't be tested (see "What could not be tested").

## Top gaps and their fixes

**The top three by cost, excluding the line effects** that are already being fixed (home, spread, total):
1. listed Questionable/Doubtful;
2. QB change;
3. limited practice with no game status.

The WR weekly rank is tested as well, because the brief names it.

**Fix forms**, registered before scoring (`fixes.py`, `fix_free.py`, `fix_rank.py`):
- **lean:** p = 0.5 ship + 0.5 champion on the event's rows. This is c_imp's weight at its extreme.
- **median correction:** a walk-forward exact median regression of the ship's residual on [flag, flag × ship], refitted per 4-week block.
- **unpenalised:** the event's own columns at λ/100 in L2, refitted on the 4-week blocks and compared with the base refit.
- **rank member:** WR (L2 + M1 + R3m) / 3 + shift, as RB and TE. R3m at 1/4 was registered after the first result and before it was scored.

**Paths** (CLAUDE.md "How a change is adopted"):
- 2-SE: pooled z > 2, gain ≥ 0.5%, 4 of 6 seasons won or tied, 2026 not worse.
- Sound: pooled, 2026 and targeted-rows z all ≥ −1.
- Targeted rows are the event's rows. "Targeted starters" are the event's rows among each week's top N, as the union of the base's and the candidate's top N.

### 1. Listed Questionable/Doubtful

| Candidate vs ship | Pooled | Seasons | 2026 | Targeted rows | Targeted starters | 2-SE / sound |
|---|---|---|---|---|---|---|
| WR lean | **+0.05% (z 1.4)** | 6/6 | +0.12% (z 1.4) | +0.89% (z 1.4) | **+2.71% (z 2.4)** | fail / **pass** |
| WR median correction | −0.04% (z −0.7) | 5/6 | −0.12% (z −1.3) | −0.76% | +0.25% | fail / fail |
| WR unpenalised (`rep_free`, carried onto the ship) | −0.01% (z −0.2) | 5/6 | −0.01% | −0.14% | +0.19% | fail / pass |
| TE lean | −0.02% (z −0.6) | 4/6 | −0.09% (z −1.1) | −0.66% | +0.49% | fail / fail |
| TE median correction | −0.02% (z −0.2) | 5/6 | +0.10% | −0.53% | +2.30% (z 0.5) | fail / pass |
| RB lean | +0.01% (z 0.1) | 5/6 | −0.09% (z −1.0) | +0.14% | −0.25% | fail / fail |

- **WR: the lean passes the sound path; nothing passes the 2-SE path.**
- **But it is not a correction of the measured direction.** On those WR starters both models sit too high: 41–43% of results are above them, and the leftover is −2.5 points. The champion is the higher of the two (bias +1.01 against +0.53).
  - So the lean's gain is the gain of averaging two different forecasts where the ship is weakest. It does not price the listing.
  - A blanket lean of the same kind lost pooled error in the lines job (c_third −0.12%).
- **The direct fixes don't work:**
  - Unpenalised, L2 moves listed rows by only 0.17 points more, with no gain.
  - The median correction comes out degenerate (b = 0), as the lines job found for its additive form.
- **The listing's effect grows with the player:** −1.0 on all rows, −2.7 on starters.

### 2. QB change

| Candidate vs ship | Pooled | Seasons | 2026 | Targeted rows | Targeted starters | 2-SE / sound |
|---|---|---|---|---|---|---|
| WR lean | +0.01% (z 0.2) | 6/6 | +0.13% (z 1.1) | +0.02% | **+2.44% (z 1.7)** | fail / **pass** |
| WR median correction | +0.01% (z 0.5) | 5/6 | +0.04% | +0.10% | +0.69% | fail / pass |
| WR unpenalised (`qb_free`, carried) | −0.02% (z −2.5) | 5/6 | −0.01% | −0.06% | −0.17% | fail / fail (against the base refit: −0.03%, z −3.3, mostly 2021) |
| TE lean | +0.00% (z 0.0) | 5/6 | +0.00% | +0.02% | +2.52% (z 1.3) | fail / **pass** |
| RB lean | −0.16% (z −2.7) | 3/6 | −0.17% | −1.62% (z −2.6) | +0.42% | fail / fail |

- **WR and TE: the lean passes the sound path; RB loses.** At RB the ship beats the champion on QB-change rows (+4.60% on all rows), and the RB members already read `om_qvol`, `om_newqb` and `qb_good`.
- **Unpenalising `qb_good_delta` and `q_swap` in L2 moves nothing** (+0.003 points on those rows). The penalty is not the cause.
- **What the data wants is proportional:**
  - QB-change WR starters score 3.0 points under the champion's number. All rows: 0.35 under.
  - The champion's layer (1 + b × delta, applied to the number) goes a seventh of the way on starters, the blend none of it.
  - A column like `qb_good_delta × om_xpts_cq` (or the champion's layer applied to the blend's number) is the form to test when the QB-level inputs are wired. That job adds `qb_good` and its interactions with target share, which may cover part of this.

### 3. Limited practice, no game status

| Candidate vs ship | Pooled | Seasons | 2026 | Targeted rows | Targeted starters | 2-SE / sound |
|---|---|---|---|---|---|---|
| WR lean | −0.00% (z −0.0) | 6/6 | −0.03% | −0.11% | +0.25% | fail / pass (no gain) |
| WR median correction | −0.03% (z −2.1) | 4/6 | −0.01% | −0.63% (z −2.2) | −0.29% | fail / fail |
| RB lean | −0.01% (z −0.3) | 5/6 | −0.05% | −0.04% | +0.43% | fail / pass (no gain) |
| RB median correction | −0.09% (z −3.3) | 3/6 | −0.00% | −2.77% (z −3.6) | −1.60% | fail / fail |
| WR unpenalised (`rep_free`) | see 1 | | | | | |

- **Nothing gains.** Neither model leaves a measurable leftover on these rows (\|z\| ≤ 0.8). The cost in the ranked table is the noise of small cells: RB 0.5 starter rows a week.
- **No change is suggested.**

### The weekly expert rank at WR

| Candidate vs ship | Pooled | Seasons | 2021..2026 | 2026 | Starters | Top 12 | 2-SE / sound |
|---|---|---|---|---|---|---|---|
| (L2 + M1 + R3m) / 3 + s (RB/TE's form) | +0.22% (z 1.8) | 4/6 | +0.59 +0.74 +0.70 +0.27 −0.42 −0.56 | −0.56% (z −1.3) | +0.26% (z 1.4) | +0.39% (z 1.7) | fail / fail (2026) |
| **R3m at 1/4** (3/8 L2 + 3/8 M1 + 1/4 R3m + s) | **+0.29% (z 3.1)** | **6/6** | +0.52 +0.69 +0.61 +0.30 −0.17 −0.22 | −0.22% (z −0.7) | +0.27% (z 1.8) | +0.30% (z 1.7) | fail (gain < 0.5%, 2026 < 0) / **pass** |
| 1/3, scrape at least 3 days old | −0.70% (z −4.3) | 2/6 | | −1.33% | −0.73% | | fail / fail |
| 1/4, scrape at least 3 days old | −0.35% (z −2.8) | 3/6 | | −0.79% | −0.35% | | fail / fail |

- **The rank carries the largest leftover in the audit,** and the WR blend has no rank member. Rows with a weekly scrape: 13,035 of 13,068.
- **With R3m at 1/4 the pooled gain is z 3.1, every season won or tied, and it passes the sound path.**
- **It fades:** +0.5% to +0.7% in 2021–23, below zero in 2025–26. The leftover on starters falls only from −1.88 to −1.61 (z −3.2), so a single-input member captures only part of it.
- **Freshness decides it.** With a scrape at least 3 days old it loses (−0.35% to −0.70%), as the ranks test found at RB and TE. Live, the weekly scrape lands on Friday, so Sunday games are fresh and Thursday games are not.
- **Not tested:** the R2 form (the rank columns inside L2 and M1), which was half of R3's gain at RB/TE.

### Summary of the fixes
- **Nothing passes the 2-SE path.**
- **Pass the sound path, but do not price the effect** (both average in the champion where the ship is weakest):
  - WR lean on listed rows (+0.05%, targeted starters +2.7%);
  - WR and TE lean on QB-change rows (+0.01% / 0.00%, targeted starters +2.4% / +2.5%).
- **Passes the sound path and is general:** WR R3m at 1/4 (+0.29%, z 3.1, 6/6). It needs a freshness rule live and is fading in recent seasons.
- **Fail:** the direct forms: unpenalised columns (listed, QB change) and median corrections.
  - These effects are proportional to the player's level.
  - The members have only flat columns for them.
  - That is the same structural reason as the lines (`om_xpts_imp_cq` is the pre-multiplied form that carried the champion's line slope).

## What the blend already handles as well as or better than the champion
- **Opponent defence.** WR slope +0.050 per 0.1 of `opp_allowed` against the champion's −0.020; the data says +0.04 to +0.07. RB level, at 0.15. TE 0.03 against 0.04, data 0.08. No leftover worth a fix.
- **Dome.** The same response as the champion at every position.
- **Returners.**
  - The ship beats the champion on returner rows (WR +2.06%, TE +4.17%, RB +2.87% on all rows).
  - At RB the champion leaves −0.62 (z −3.3) and the ship nothing.
  - The WR/TE slope is half the champion's, and the ship leaves −0.4 (z −2.8 / −3.8) on all rows.
- **New team.** WR starters +8.62% (z 3.5). The slope is weaker than the champion's (−0.09 vs −0.29), but the error is better.
- **Role up / role down.** At WR the champion over-responds for starters: the data's role-up response is about +0.1 on all rows and −0.4 on starters, against the champion's +0.30. The blend's error is better at all three positions except TE role down (−1.8%, 0.5 rows a week).
- **Key teammate out and a core teammate returning.**
  - The blend responds more than the champion (WR +0.36 vs +0.16; RB +0.35 vs +0.27).
  - Both still leave about +0.4 points on all rows (WR z 3.3, RB z 2.5) when a key mate is out.
  - The champion has no returning-mate input; the blend's is small and right in sign.
- **Rest, bye, home (apart from the lines), cold.** Nobody responds and the data barely does.

## 1. Key teammate out (and returning)
- **Rows:** a teammate with 20%+ of the targets or 40%+ of the carries expected out (`a_mate_key_out`): 27% of rows at every position.
- **Move off:**
  - every `a_mate_out_*` column, `a_mate_pos_out_sh`, the flag and `vacated` (the champion's direct input) set to 0;
  - his group's share added back to `a_room_act_sh`.
  - The conditional usage (`om_tsh_c`, `om_xtgt_cq`) is held, so this is the response on top of usage.
- **Sensitivity** (all rows / starters, points):

| | L2 | M1 | ship | champion | data (champion) | data (ship) |
|---|---|---|---|---|---|---|
| WR | +0.42 | +0.29 | +0.36 / +0.36 | +0.16 / +0.32 | +0.59 / +0.62 | +0.77 / +0.86 |
| RB | +0.44 | +0.35 | +0.35 / +0.42 | +0.27 / +0.46 | +0.64 / +0.63 | +0.76 / +0.67 |
| TE | +0.27 | +0.17 | +0.14 / +0.24 | +0.13 / +0.38 | +0.21 / +0.82 | +0.23 / +0.53 |

- **Error:**
  - WR starters −0.68% (z −0.7), all rows +2.92% (z 5.8).
  - RB starters +0.85%. TE starters +0.30%.
- **Bias, WR starters:** champion −1.67, ship −2.18. Above the number: 54% / 56%.
- **Cause:** the columns are there and both members use them. Both models stop short of the data by the same 0.4 points on all rows. That is not specific to the blend.
- **Returning core teammate** (`a_mate_ret_core`, 16% WR rows):
  - The blend responds −0.05 (WR) and −0.11 (RB); the champion not at all. The data says −0.35 and −0.77 on all rows.
  - The ship's leftover is about half the champion's. Error: ship better everywhere.

## 2. QB change / new or backup QB
- **Rows:** the expected starter is 0.08+ from the QBs behind the player's numbers, or the report rules out the last game's passer (`q_swap`), or (RB) a new starter (`om_newqb`).
  - WR 1,278 rows (98 starters); RB 831; TE 671.
- **Move off:** `qb_good_delta`, `q_swap`, `qb_up`, `om_qbdown`, `om_newqb` set to 0 in both models, and the champion's QB layer given delta 0.
  - Held: `om_xtgt_cq`/`om_xpts_cq`, which already include the expected starter's volume and catch-rate ratio.
- **Sensitivity** (all / starters):
  - WR: ship −0.00 / −0.00; champion −0.13 / −0.46; data −0.35 / −3.0.
  - RB: ship −0.13 / −0.17; champion −0.33 / −0.46; data +0.05 / +1.47. RB is the opposite sign: backs on QB-change teams beat both models.
  - TE: ship −0.05 / −0.19; champion −0.20 / −0.78; data −0.29 / −0.99.
- **Error:**
  - WR starters −4.42% (z −1.4); TE starters −2.63% (z −0.7).
  - RB starters +1.52%; RB all rows +4.60% (z 3.9).
- **Leftover, WR starters:** ship −2.92 (z −4.1), champion −2.57 (z −3.8).
- **Cause:**
  - **Not the penalty:** unpenalised, nothing moves.
  - **The members get no level effect from the delta.** In L2 a flat coefficient on a ±0.1 index is tiny, and the trees rarely split on a column that is 0 on 92% of rows.
  - The champion's multiplicative layer is the form that responds; it is still too small for starters.
  - The QB-level job (adding `qb_good` and `qb_good × om_tsh_c` to WR) is close to the needed form. This gap should be rechecked after it lands.

## 3. His own status: returner, Questionable, limited practice
- **Returner** (`om_back`: WR 1,734 rows, RB 938, TE 1,782).
  - Move off: `om_back`, `om_miss`, `nw_r_inj`, `nw_r_inj_shr`, every `a_nw_r_*` / `a_ret_*`.
  - Sensitivity, all rows: WR ship −0.44 vs champion −1.04 (data −1.41 / −0.85); RB −0.53 vs −0.75 (data −1.37 / −0.50); TE −0.08 vs −0.15 (data −0.66 / −0.44).
  - Error: ship better everywhere (above).
  - The champion's pre-multiplied input `nw_r_inj_shr` (= `nw_r_inj` × share) is the form that carries its stronger slope. The blend has it as `x_a_r_inj_shr`, under the one penalty.
  - Slope short, error fine: no fix suggested.
- **Questionable/Doubtful and played** (WR 684 rows, 165 starters).
  - Sensitivity, all / starters: WR ship −0.36 / −0.39, champion 0 / 0, data −1.0 / −2.7.
  - RB: ship −0.06, data −0.59 / −2.15. TE: ship −0.06, data −0.89 / −1.89.
  - Error: WR starters −3.56% (z −1.5); RB +4.28%; TE −0.83%.
  - Leftover on all rows: WR −0.88 (z −3.5), TE −0.75 (z −2.2), RB −0.19.
  - The champion prices nothing here: own_model's injury handling is the chance of playing (graded rows are games played).
  - **This is a real effect at WR and TE, which both models miss.**
- **Limited/DNP practice with no game status** (WR 473 rows): the blend responds −0.21 (WR), the champion 0; the data says −0.08 (champion) to −0.39 (ship). No leftover. Noise (section "Top gaps", 3).

## 4. Weather
- **Wind 15+ mph** (6% of rows): move off sets the champion's `wind` to 5 mph and the store's `g_wx_windy` to 0.
  - WR: ship −0.15, champion −0.53, data −0.96 (−0.90 from the ship's leftover).
  - TE: ship −0.04, champion −0.11, data −0.63.
  - RB: ship +0.03, champion +0.09, data −0.40; starters −3.3. The RB starter leftover is z −3.7 for both models (62 starter rows a season; heavy weather games).
  - **The blend responds at a quarter to a third of the champion's strength, and both leave some.**
  - Error: WR starters −1.92% (z −1.0), TE +2.64%, RB −0.91%.
  - Cause: a raw legacy column for a rare event under the shared penalty. The trees use it a little (M1 −0.13 WR).
  - Cost 0.19 points a week; no fix tested (it is outside the top three).
- **Freezing:** nothing consistent (WR −0.04 / +0.03 / −0.34; RB leftover +0.63, z 2.1, in the other direction). Noise.
- **Dome:** ship +0.21, champion +0.29, data +0.48 (WR); both similar at RB and TE. Handled.
- **Rain:** no rain column in the store (the live matrix has `rain_mm`, but history has no dated forecast). Not testable.

## 5. Opponent defence
- **Method:** every opponent column (the `team_def` and `scheme_def` groups, coverage interactions) is set to the fold's training means, and `opp_allowed` to 1. The response is the slope of the change on `opp_allowed` (points per 0.1).
- **Results:**
  - WR: ship +0.050, champion −0.020, data +0.04 to +0.07.
  - RB: 0.150 / 0.151, data 0.18 to 0.24.
  - TE: 0.028 / 0.041, data 0.08.
- **Error:** WR starters −0.60% (z −0.4); RB +0.53%; TE +0.54%.
- **Verdict:** the blend responds at least as well as the champion at WR and RB; at TE both are short (leftover +0.05 per 0.1, z 2.0).
- **Not split pass/rush:** `opp_allowed` is already the position's own points allowed. A pass-rush split would need a column-by-column move.

## 6. Home/away and rest
- **Home:** neither model reads home directly (members +0.01). Yet the ship sits lower than the champion at home than away: WR −0.21 vs −0.11 on all rows, −0.58 vs −0.22 on starters.
  - With spread and total held, that difference shrinks by about two thirds: WR starters −0.36 → −0.18 (z −2.7), TE −0.31 → −0.10, RB −0.31 → −0.09.
  - Home teams are 3.3 points better on the spread, and the blend's spread slope is a third of the champion's.
  - Given the ship's number, home adds nothing on starters (WR −0.01).
  - The home cost is the lines gap, which the other job is fixing. Re-check this after it lands.
- **Short week (Thursday):** nobody responds (TE champion +0.16). The leftover is +0.2 to +0.3 (z ≤ 1.5). Noise.
- **Off a bye:** nobody responds. The data says −0.2 to −0.4 (z −0.9 to −1.6). Not significant.

## 7. Team change and new role
- **New team** (under 8 games with his team, 3+ elsewhere; WR uses the champion's `om_b_new_ramp`):
  - WR: ship −0.09, champion −0.29, data −0.34.
  - Error: WR starters +8.62% (z 3.5), TE +2.85%, RB −2.13%.
- **Role up/down** (depth-chart move or a snap step or jump of 0.15):
  - The champion reads `om_b_snap_step` (and `om_b_snap_jump` at RB) directly and responds ±0.3 (WR) / ±0.8 (RB). The blend responds ±0.04 (WR) / ±0.3 (RB, champion-weighted).
  - Data at WR: role up +0.1 on all rows, −0.4 on starters, so the champion over-responds. Role down −0.6.
  - RB data: +0.97 / −0.77, close to the champion.
  - Error: ship level or better (RB role up +0.14%, WR +2.17%).
- **Verdict:** both handled as well or better in error; the RB slope is short.

## 8. Game script (spread and total separately)
- **Spread, total held, points a point:**
  - WR: ship 0.016, champion 0.056, data 0.039 (starters 0.025 / 0.138 / 0.127).
  - RB: 0.044 / 0.081 / 0.078.
  - TE: 0.019 / 0.053 / 0.044.
- **Total, spread held:**
  - WR: 0.017 / 0.051 / 0.072 (starters 0.031 / 0.136 / 0.233).
  - RB: 0.034 / 0.064 / 0.070.
  - TE: 0.022 / 0.059 / 0.037.
- **Reading:** the same quarter-to-third strength the lines job found, in both components. The total is where the starters' data slope is largest. Being fixed by the lines job.

## 9. Weekly expert rank (WR has no rank member)
- **Leftover:** the slope of actual on log weekly rank, given the number, points a log-rank.
  - WR ship −1.44 (z −8.0) on all rows, −1.88 (z −5.6) on starters.
  - RB ship +0.34 (it has R3m). TE ship −0.41 (z −1.6).
  - Every champion −1.7 to −2.1, since it lost its ranks on 5 Dec.
- **The fix test is above.**

## Wiring (not done)
- **WR rank member:**
  - add R3m to `train_blend` / `blend_model` for WR, as RB and TE (`add_ranks` already reads ranks at any position);
  - the recipe 3/8 L2 + 3/8 M1 + 1/4 R3m + shift, with a rank-free fallback;
  - re-freeze, re-export `data/models/blend_WR/`, parity check;
  - decide the freshness rule (live builds read the latest scrape; Thursday games read last week's).
  - Its gain is fading, so watch 2027.
- **Leans** (listed at WR; QB change at WR/TE): in `blend_live`, where the champion's number is already held per row.
  - Recommended only as a stopgap. They average rather than price the effect.
  - The proportional form (a pre-multiplied column such as `a_rep_qd × om_xpts_cq`, or `qb_good_delta × om_xpts_cq`) is the general fix to test next, in a refit.

## What could not be tested
- **Rain:** no dated history in the store.
- **A pass/rush split of the opponent.** The neutral-opponent move sets all opponent columns together.
- **Proportional (pre-multiplied) columns for the listing and the QB change, refitted in the members.** This is the indicated next test; not run within this job's limits. The median correction with a flag × ship term is its post-hoc version, and it came out degenerate.
- **RB ship sensitivity** uses (champion + L2 + M1) / 3, not the full context stack.
- **The rank members are held in the sensitivity runs.** In reality experts move ranks on news (a Questionable tag, a QB change), so the RB/TE ships respond partly through ranks. The error and leftover tables, on the stored ship, include that.
- **Unpenalised refits at RB/TE** (no base block refits exist for them), and the R2 form of the WR rank (ranks inside L2/M1).
- **Midweek builds and the live replay.** Status-driven inputs (`a_rep_*`, `q_swap`) differ midweek.
- **Usage columns recomputed under an event** (e.g. the conditional shares with a teammate back). Usage is held in every move; the leftover tests catch what is missing in total.

## Appendix A: generated tables

Verbatim output of `rank.py`, `rows.py`, `sens_report.py`, `fixes.py`, `fix_free.py` and `fix_rank.py`, kept in `.cache/blend/audit/` (`rank.md`, `rows_<pos>.md`, `sens_<pos>.md`, `fixes_<pos>.md`, `free_WR_*.log`, `fix_rank_WR*.md`). The per-position ranked table follows.

### A1. Every effect x position by cost (`rank.py`)

| # | Effect | Pos | Starter rows a week | Ship vs champion, affected starters | Cost (pts a week) | Response all rows: ship / champion / data | Leftover all rows, ship (champion) | Gap? |
|---|---|---|---|---|---|---|---|---|
| 1 | home | WR | 12.4 | -1.01% (z -1.5) (-0.070 pts) | 0.872 | +0.008 / +0.000 / +0.113 | +0.21 (z +2.1) [+0.11] | yes |
| 2 | listed_q | WR | 1.7 | -3.56% (z -1.5) (-0.206 pts) | 0.353 | -0.364 / +0.000 / -1.015 | -0.88 (z -3.5) [-1.02] | yes |
| 3 | mate_out | WR | 5.5 | -0.68% (z -0.7) (-0.048 pts) | 0.265 | +0.357 / +0.156 / +0.594 | +0.42 (z +3.3) [+0.44] |  |
| 4 | qb_change | WR | 1.0 | -4.42% (z -1.4) (-0.229 pts) | 0.234 | -0.001 / -0.131 / -0.346 | -0.33 (z -1.9) [-0.21] | yes |
| 5 | spread | WR | 6.4 | -0.46% (z -0.4) (-0.033 pts) | 0.213 | +0.016 / +0.056 / +0.039 | -0.00 (z -0.3) [-0.02] |  |
| 6 | home | TE | 6.1 | -0.46% (z -0.6) (-0.026 pts) | 0.160 | +0.003 / -0.000 / +0.015 | +0.11 (z +1.1) [+0.02] |  |
| 7 | opp_def | WR | 4.0 | -0.60% (z -0.4) (-0.039 pts) | 0.156 | +0.050 / -0.020 / +0.039 | +0.02 (z +0.4) [+0.06] |  |
| 8 | limited | RB | 0.5 | -4.80% (z -1.6) (-0.319 pts) | 0.153 | -0.022 / -0.000 / +0.052 | -0.38 (z -0.8) [+0.05] | yes |
| 9 | wind | WR | 1.1 | -1.92% (z -1.0) (-0.133 pts) | 0.151 | -0.150 / -0.534 / -0.955 | -0.74 (z -3.0) [-0.42] | yes |
| 10 | total | TE | 3.3 | -0.84% (z -0.7) (-0.045 pts) | 0.147 | +0.022 / +0.059 / +0.037 | +0.00 (z +0.2) [-0.02] |  |
| 11 | limited | WR | 2.1 | -1.00% (z -0.6) (-0.070 pts) | 0.147 | -0.212 / +0.000 / -0.083 | -0.17 (z -0.5) [-0.08] |  |
| 12 | short_rest | TE | 0.9 | -1.51% (z -1.0) (-0.103 pts) | 0.095 | +0.063 / +0.164 / +0.387 | +0.32 (z +1.5) [+0.22] | yes |
| 13 | cold | RB | 0.4 | -3.39% (z -1.0) (-0.227 pts) | 0.095 | +0.016 / +0.006 / +0.263 | +0.63 (z +2.1) [+0.26] | yes |
| 14 | spread | RB | 3.4 | -0.37% (z -0.3) (-0.028 pts) | 0.094 | +0.044 / +0.081 / +0.078 | +0.02 (z +2.0) [-0.00] | yes |
| 15 | new_team | RB | 0.7 | -2.13% (z -0.7) (-0.133 pts) | 0.087 | -0.004 / -0.000 / -0.034 | +0.10 (z +0.5) [-0.03] |  |
| 16 | spread | TE | 3.6 | -0.41% (z -0.4) (-0.022 pts) | 0.080 | +0.019 / +0.053 / +0.044 | +0.01 (z +1.5) [-0.01] |  |
| 17 | qb_change | TE | 0.5 | -2.63% (z -0.7) (-0.144 pts) | 0.068 | -0.047 / -0.202 / -0.292 | -0.26 (z -1.8) [-0.09] |  |
| 18 | dome | TE | 2.3 | -0.50% (z -0.4) (-0.028 pts) | 0.066 | +0.041 / +0.086 / +0.098 | +0.11 (z +0.8) [+0.01] |  |
| 19 | role_down | TE | 0.5 | -1.78% (z -0.5) (-0.091 pts) | 0.045 | -0.055 / -0.185 / -0.242 | +0.04 (z +0.3) [-0.06] |  |
| 20 | wind | RB | 0.6 | -0.91% (z -0.3) (-0.058 pts) | 0.038 | +0.030 / +0.088 / -0.400 | -0.41 (z -1.4) [-0.49] |  |
| 21 | listed_q | TE | 0.6 | -0.83% (z -0.4) (-0.053 pts) | 0.033 | -0.058 / -0.000 / -0.891 | -0.75 (z -2.2) [-0.89] |  |
| 22 | cold | WR | 0.6 | -0.74% (-0.051 pts) | 0.033 | -0.042 / +0.031 / -0.335 | -0.35 (z -1.2) [-0.37] |  |
| 23 | off_bye | RB | 0.8 | -0.45% (z -0.2) (-0.033 pts) | 0.025 | +0.060 / +0.000 / -0.183 | -0.18 (z -0.7) [-0.18] |  |
| 24 | cold | TE | 0.4 | -0.43% (z -0.1) (-0.020 pts) | 0.008 | -0.041 / -0.141 / -0.054 | +0.09 (z +0.3) [+0.09] |  |
| 25 | mate_ret | WR | 0.4 | +1.59% (z +0.4) (+0.101 pts) | 0.000 | -0.048 / -0.000 / -0.347 | -0.17 (z -1.3) [-0.35] |  |
| 26 | returner | WR | 0.8 | +0.17% (z +0.1) (+0.012 pts) | 0.000 | -0.437 / -1.035 / -1.410 | -0.41 (z -2.8) [-0.38] | yes |
| 27 | dome | WR | 5.1 | +1.07% (z +1.2) (+0.080 pts) | 0.000 | +0.206 / +0.291 / +0.483 | +0.14 (z +0.9) [+0.19] |  |
| 28 | short_rest | WR | 1.8 | +3.01% (z +1.9) (+0.235 pts) | 0.000 | -0.001 / -0.000 / +0.174 | +0.21 (z +0.8) [+0.17] |  |
| 29 | off_bye | WR | 1.7 | +1.98% (z +1.0) (+0.125 pts) | 0.000 | +0.010 / +0.000 / -0.229 | -0.20 (z -0.9) [-0.23] |  |
| 30 | new_team | WR | 1.2 | +8.62% (z +3.5) (+0.645 pts) | 0.000 | -0.091 / -0.292 / -0.342 | -0.26 (z -1.9) [-0.05] |  |
| 31 | role_up | WR | 1.3 | +2.17% (z +1.0) (+0.152 pts) | 0.000 | +0.034 / +0.296 / +0.105 | -0.04 (z -0.3) [-0.19] |  |
| 32 | role_down | WR | 1.0 | +2.30% (z +0.9) (+0.139 pts) | 0.000 | -0.037 / -0.305 / -0.599 | -0.20 (z -1.5) [-0.29] |  |
| 33 | total | WR | 6.1 | +1.23% (z +1.4) (+0.093 pts) | 0.000 | +0.017 / +0.051 / +0.072 | +0.03 (z +2.1) [+0.02] | yes |
| 34 | mate_out | RB | 2.7 | +0.85% (z +0.6) (+0.062 pts) | 0.000 | +0.350 / +0.267 / +0.638 | +0.41 (z +2.5) [+0.37] | yes |
| 35 | mate_ret | RB | 0.1 | +1.97% (+0.111 pts) | 0.000 | -0.108 / -0.000 / -0.770 | -0.30 (z -1.1) [-0.77] |  |
| 36 | qb_change | RB | 0.6 | +1.52% (z +0.4) (+0.103 pts) | 0.000 | -0.133 / -0.330 / +0.049 | +0.27 (z +1.3) [+0.38] |  |
| 37 | returner | RB | 0.2 | +7.91% (+0.438 pts) | 0.000 | -0.531 / -0.754 / -1.371 | +0.03 (z +0.2) [-0.62] |  |
| 38 | listed_q | RB | 0.6 | +4.28% (z +1.6) (+0.296 pts) | 0.000 | -0.060 / -0.000 / -0.585 | -0.19 (z -0.5) [-0.59] |  |
| 39 | dome | RB | 2.4 | +1.20% (z +0.9) (+0.092 pts) | 0.000 | -0.025 / -0.056 / +0.012 | -0.05 (z -0.3) [+0.07] |  |
| 40 | opp_def | RB | 2.9 | +0.53% (z +0.4) (+0.039 pts) | 0.000 | +0.150 / +0.151 / +0.178 | +0.09 (z +1.6) [+0.03] |  |
| 41 | home | RB | 6.4 | +0.63% (z +0.8) (+0.045 pts) | 0.000 | +0.005 / -0.000 / -0.031 | +0.11 (z +0.7) [-0.03] |  |
| 42 | short_rest | RB | 0.9 | +0.23% (z +0.1) (+0.015 pts) | 0.000 | -0.025 / +0.005 / +0.056 | +0.15 (z +0.6) [+0.05] |  |
| 43 | role_up | RB | 4.1 | +0.14% (z +0.1) (+0.010 pts) | 0.000 | +0.335 / +0.809 / +0.971 | +0.21 (z +1.1) [+0.16] |  |
| 44 | role_down | RB | 1.2 | +1.55% (z +0.7) (+0.105 pts) | 0.000 | -0.288 / -0.709 / -0.769 | -0.14 (z -0.8) [-0.06] |  |
| 45 | total | RB | 3.2 | +0.65% (z +0.5) (+0.046 pts) | 0.000 | +0.034 / +0.064 / +0.070 | +0.01 (z +0.9) [+0.01] |  |
| 46 | mate_out | TE | 3.1 | +0.30% (z +0.3) (+0.017 pts) | 0.000 | +0.144 / +0.134 / +0.214 | +0.09 (z +0.8) [+0.08] |  |
| 47 | mate_ret | TE | 0.7 | +0.46% (z +0.2) (+0.027 pts) | 0.000 | +0.006 / +0.000 / -0.055 | -0.00 (z -0.0) [-0.05] |  |
| 48 | returner | TE | 0.4 | +4.12% (z +1.3) (+0.230 pts) | 0.000 | -0.080 / -0.147 / -0.661 | -0.36 (z -3.8) [-0.51] |  |
| 49 | limited | TE | 0.6 | +0.12% (z +0.1) (+0.007 pts) | 0.000 | -0.003 / +0.000 / +0.049 | -0.02 (z -0.0) [+0.05] |  |
| 50 | wind | TE | 0.6 | +2.64% (z +0.7) (+0.140 pts) | 0.000 | -0.043 / -0.112 / -0.627 | -0.64 (z -2.9) [-0.51] | yes |
| 51 | opp_def | TE | 5.3 | +0.54% (z +0.7) (+0.029 pts) | 0.000 | +0.028 / +0.041 / +0.078 | +0.05 (z +2.0) [+0.04] | yes |
| 52 | off_bye | TE | 0.8 | +2.50% (z +1.5) (+0.139 pts) | 0.000 | -0.040 / +0.000 / -0.389 | -0.33 (z -1.6) [-0.39] |  |
| 53 | new_team | TE | 0.5 | +2.85% (+0.175 pts) | 0.000 | -0.005 / +0.000 / -0.292 | -0.31 (z -2.5) [-0.29] | yes |
| 54 | role_up | TE | 1.4 | +1.20% (z +0.9) (+0.072 pts) | 0.000 | +0.054 / +0.176 / +0.430 | +0.29 (z +1.7) [+0.25] |  |

Pooled over positions (pts a week): home 1.032, spread 0.388, listed_q 0.387, qb_change 0.302, limited 0.299, mate_out 0.265, wind 0.189, opp_def 0.156, total 0.147, cold 0.135, short_rest 0.095, new_team 0.087, dome 0.066, role_down 0.045, off_bye 0.025, mate_ret 0.000, returner 0.000, role_up 0.000

Rank leftover WR: starters ship -1.88 (z -5.6), all rows ship -1.44 (z -8.0); champion -2.11 (z -11.5)

Rank leftover RB: starters ship +0.32 (z +0.6), all rows ship +0.34 (z +1.1); champion -1.81 (z -8.0)

Rank leftover TE: starters ship -0.85 (z -1.6), all rows ship -0.41 (z -1.6); champion -1.69 (z -8.2)


### A2-WR. Ship vs champion on each effect's rows (`rows.py WR`)

Rows 13068, starters 2304 over 96 weeks; ship edge all +2.33% (z +9.3), starters +0.38% (z +0.8).

| Effect | n all | n starters (a week) | gain all | gain starters | bias st champ / ship | above st champ / ship | leftover st champ | leftover st ship | leftover all ship | cost (pts a week) |
|---|---|---|---|---|---|---|---|---|---|---|
| A key teammate out (20%+ targets / 40%+ carries) | 3526 | 530 (5.5) | +2.92% (z +5.8) | -0.68% (z -0.7) | -1.67 / -2.18 | 54% / 56% | +0.30 (z +0.7) | +0.50 (z +1.1) | +0.42 (z +3.3) | 0.265 |
| A core teammate returning | 2049 | 34 (0.4) | +5.72% (z +6.9) | +1.59% (z +0.4) | -2.66 / -2.76 | 56% / 56% | +0.98 (z +0.7) | +0.98 (z +0.7) | -0.17 (z -1.3) | 0.000 |
| QB change (starter 0.08+ from recent QBs, last passer ruled out, new starter) | 1278 | 98 (1.0) | +2.04% (z +2.0) | -4.42% (z -1.4) | +0.85 / +0.99 | 44% / 40% | -2.57 (z -3.8) | -2.92 (z -4.1) | -0.33 (z -1.9) | 0.234 |
| He is back from an absence (om_back) | 1734 | 72 (0.8) | +2.06% (z +2.3) | +0.17% (z +0.1) | -1.88 / -1.56 | 54% / 53% | +0.24 (z +0.2) | -0.25 (z -0.2) | -0.41 (z -2.8) | 0.000 |
| He is listed Questionable/Doubtful (and played) | 684 | 165 (1.7) | +0.11% (z +0.1) | -3.56% (z -1.5) | +1.01 / +0.53 | 41% / 43% | -2.65 (z -4.4) | -2.52 (z -4.1) | -0.88 (z -3.5) | 0.353 |
| Limited/DNP practice, no game status (played) | 473 | 201 (2.1) | +0.92% (z +0.7) | -1.00% (z -0.6) | -0.95 / -1.37 | 49% / 48% | -0.49 (z -0.7) | -0.47 (z -0.7) | -0.17 (z -0.5) | 0.147 |
| Wind 15+ mph | 748 | 109 (1.1) | +1.48% (z +1.3) | -1.92% (z -1.0) | -1.45 / -1.48 | 50% / 47% | +0.02 (z +0.0) | -0.33 (z -0.3) | -0.74 (z -3.0) | 0.151 |
| Freezing (under 32F) | 457 | 61 (0.6) | +2.86% (z +1.7) | -0.74% | +0.12 / -0.18 | 43% / 44% | -1.56 (z -1.7) | -1.66 (z -1.8) | -0.35 (z -1.2) | 0.033 |
| Dome | 2346 | 491 (5.1) | +2.08% (z +3.6) | +1.07% (z +1.2) | -1.93 / -2.23 | 55% / 56% | +0.81 (z +1.6) | +0.57 (z +1.1) | +0.14 (z +0.9) | 0.000 |
| Opponent defence vs the position (opp_allowed, 15%+ from average) | 2241 | 383 (4.0) | +2.00% (z +2.9) | -0.60% (z -0.4) | -0.72 / -1.18 | 47% / 50% | -0.03 (z -0.2) | -0.03 (z -0.2) | +0.02 (z +0.4) | 0.156 |
| Home game | 6530 | 1189 (12.4) | +1.85% (z +5.2) | -1.01% (z -1.5) | -1.30 / -1.88 | 52% / 53% | -0.13 (z -0.3) | +0.17 (z +0.4) | +0.21 (z +2.1) | 0.872 |
| Short week (rest under 6 days) | 968 | 175 (1.8) | +4.08% (z +5.1) | +3.01% (z +1.9) | -2.16 / -2.64 | 55% / 54% | +0.88 (z +1.1) | +0.92 (z +1.1) | +0.21 (z +0.8) | 0.000 |
| Coming off a bye | 848 | 162 (1.7) | +3.08% (z +3.3) | +1.98% (z +1.0) | -0.58 / -0.96 | 52% / 52% | -0.94 (z -1.4) | -0.90 (z -1.4) | -0.20 (z -0.9) | 0.000 |
| New team (under 8 games with it, 3+ elsewhere) | 2065 | 115 (1.2) | +3.53% (z +4.6) | +8.62% (z +3.5) | -1.70 / -1.60 | 48% / 47% | +0.07 (z +0.1) | -0.21 (z -0.2) | -0.26 (z -1.9) | 0.000 |
| Role up (depth promotion or snap step/jump +0.15) | 2318 | 124 (1.3) | +3.77% (z +5.6) | +2.17% (z +1.0) | -0.93 / -1.30 | 50% / 51% | -0.71 (z -0.9) | -0.54 (z -0.7) | -0.04 (z -0.3) | 0.000 |
| Role down (depth demotion or snap step/jump -0.15) | 1912 | 100 (1.0) | +3.99% (z +5.1) | +2.30% (z +0.9) | -1.35 / -1.75 | 51% / 53% | -0.16 (z -0.2) | -0.06 (z -0.1) | -0.20 (z -1.5) | 0.000 |
| Spread, total held (|spread| 7+) | 3735 | 614 (6.4) | +1.62% (z +3.5) | -0.46% (z -0.4) | -1.01 / -1.65 | 49% / 51% | -0.01 (z -0.3) | +0.03 (z +0.7) | -0.00 (z -0.3) | 0.213 |
| Game total, spread held (total <= 40 or 50+) | 3507 | 586 (6.1) | +2.46% (z +4.7) | +1.23% (z +1.4) | -1.21 / -1.67 | 48% / 48% | +0.10 (z +2.0) | +0.10 (z +2.1) | +0.03 (z +2.1) | 0.000 |
| Weekly expert rank (log rank; ranked rows) | 13035 | 2296 (23.9) | | | | | -2.14 (z -7.2) | -1.88 (z -5.6) | -1.44 (z -8.0) | |


### A3-WR. Sensitivity (`sens_report.py WR`)


Refit control (MAE, block refit vs stored series): L2 4.532 vs 4.515, M1 4.533 vs 4.533, champ 4.620 vs 4.604

| Effect | unit | rows | L2 | M1 | ship proxy | champion | data (champ + its leftover) | data (ship + its leftover) | starters: ship proxy | champion | data (champ) | data (ship) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A key teammate out (20%+ targets / 40%+ carries) | pts | 3526 / 530 | +0.421 | +0.293 | +0.357 | +0.156 | +0.594 | +0.772 | +0.357 | +0.315 | +0.618 | +0.858 |
| A core teammate returning | pts | 2049 / 34 | -0.085 | -0.011 | -0.048 | -0.000 | -0.347 | -0.222 | -0.063 | +0.000 | +0.981 | +0.917 |
| QB change (starter 0.08+ from recent QBs, last passer ruled out, new starter) | pts | 1278 / 98 | +0.003 | -0.004 | -0.001 | -0.131 | -0.346 | -0.326 | -0.003 | -0.460 | -3.026 | -2.922 |
| He is back from an absence (om_back) | pts | 1734 / 72 | -0.430 | -0.443 | -0.437 | -1.035 | -1.410 | -0.846 | -0.314 | -1.550 | -1.311 | -0.559 |
| He is listed Questionable/Doubtful (and played) | pts | 684 / 165 | -0.583 | -0.146 | -0.364 | +0.000 | -1.015 | -1.245 | -0.387 | +0.000 | -2.655 | -2.904 |
| Limited/DNP practice, no game status (played) | pts | 473 / 201 | -0.331 | -0.092 | -0.212 | +0.000 | -0.083 | -0.385 | -0.206 | +0.000 | -0.488 | -0.674 |
| Wind 15+ mph | pts | 748 / 109 | -0.175 | -0.126 | -0.150 | -0.534 | -0.955 | -0.895 | -0.177 | -0.522 | -0.500 | -0.509 |
| Freezing (under 32F) | pts | 457 / 61 | -0.084 | +0.000 | -0.042 | +0.031 | -0.335 | -0.396 | -0.036 | +0.061 | -1.499 | -1.694 |
| Dome | pts | 2346 / 491 | +0.291 | +0.122 | +0.206 | +0.291 | +0.483 | +0.349 | +0.262 | +0.304 | +1.115 | +0.831 |
| Opponent defence vs the position (opp_allowed, 15%+ from average) | pts / 0.1 opp_allowed | 2241 / 383 | +0.043 | +0.056 | +0.050 | -0.020 | +0.039 | +0.069 | +0.065 | -0.021 | -0.055 | +0.035 |
| Home game | pts | 6530 / 1189 | +0.016 | -0.001 | +0.008 | +0.000 | +0.113 | +0.221 | +0.003 | +0.000 | -0.130 | +0.169 |
| Short week (rest under 6 days) | pts | 968 / 175 | -0.003 | +0.001 | -0.001 | -0.000 | +0.174 | +0.208 | +0.004 | +0.010 | +0.887 | +0.920 |
| Coming off a bye | pts | 848 / 162 | +0.021 | -0.001 | +0.010 | +0.000 | -0.229 | -0.187 | +0.009 | +0.000 | -0.941 | -0.890 |
| New team (under 8 games with it, 3+ elsewhere) | pts | 2065 / 115 | -0.149 | -0.034 | -0.091 | -0.292 | -0.342 | -0.354 | -0.102 | -0.277 | -0.206 | -0.312 |
| Role up (depth promotion or snap step/jump +0.15) | pts | 2318 / 124 | +0.070 | -0.002 | +0.034 | +0.296 | +0.105 | -0.009 | +0.030 | +0.272 | -0.439 | -0.509 |
| Role down (depth demotion or snap step/jump -0.15) | pts | 1912 / 100 | -0.068 | -0.006 | -0.037 | -0.305 | -0.599 | -0.236 | -0.036 | -0.342 | -0.504 | -0.091 |
| Spread, total held (|spread| 7+) | pts / point | 3735 / 614 | +0.012 | +0.021 | +0.016 | +0.056 | +0.039 | +0.014 | +0.025 | +0.138 | +0.127 | +0.050 |
| Game total, spread held (total <= 40 or 50+) | pts / point | 3507 / 586 | +0.014 | +0.021 | +0.017 | +0.051 | +0.072 | +0.045 | +0.031 | +0.136 | +0.233 | +0.132 |


### A2-RB. Ship vs champion on each effect's rows (`rows.py RB`)

Rows 7717, starters 1152 over 96 weeks; ship edge all +2.10% (z +6.8), starters +0.32% (z +0.5).

| Effect | n all | n starters (a week) | gain all | gain starters | bias st champ / ship | above st champ / ship | leftover st champ | leftover st ship | leftover all ship | cost (pts a week) |
|---|---|---|---|---|---|---|---|---|---|---|
| A key teammate out (20%+ targets / 40%+ carries) | 2007 | 263 (2.7) | +1.58% (z +2.4) | +0.85% (z +0.6) | -1.46 / -1.69 | 48% / 48% | +0.17 (z +0.2) | +0.25 (z +0.4) | +0.41 (z +2.5) | 0.000 |
| A core teammate returning | 443 | 5 (0.1) | +3.03% (z +2.0) | +1.97% | -1.94 / -2.90 | 60% / 60% | +0.53 (z +0.2) | +1.54 (z +0.6) | -0.30 (z -1.1) | 0.000 |
| QB change (starter 0.08+ from recent QBs, last passer ruled out, new starter) | 831 | 58 (0.6) | +4.60% (z +3.9) | +1.52% (z +0.4) | -3.17 / -2.94 | 59% / 60% | +1.92 (z +1.6) | +1.50 (z +1.3) | +0.27 (z +1.3) | 0.000 |
| He is back from an absence (om_back) | 938 | 17 (0.2) | +2.87% (z +1.9) | +7.91% | +1.57 / +0.38 | 41% / 47% | -2.94 (z -1.6) | -1.85 (z -1.0) | +0.03 (z +0.2) | 0.000 |
| He is listed Questionable/Doubtful (and played) | 363 | 57 (0.6) | +2.24% (z +1.4) | +4.28% (z +1.6) | +0.71 / +0.08 | 37% / 42% | -2.15 (z -1.6) | -1.64 (z -1.2) | -0.19 (z -0.5) | 0.000 |
| Limited/DNP practice, no game status (played) | 205 | 46 (0.5) | +1.77% (z +1.0) | -4.80% (z -1.6) | -2.21 / -2.00 | 57% / 52% | +0.86 (z +0.7) | +0.53 (z +0.4) | -0.38 (z -0.8) | 0.153 |
| Wind 15+ mph | 453 | 62 (0.6) | +3.22% (z +2.6) | -0.91% (z -0.3) | +1.90 / +1.72 | 34% / 35% | -3.40 (z -3.8) | -3.42 (z -3.7) | -0.41 (z -1.4) | 0.038 |
| Freezing (under 32F) | 292 | 40 (0.4) | -0.26% (z -0.1) | -3.39% (z -1.0) | -0.49 / -0.70 | 55% / 57% | -0.90 (z -0.8) | -0.81 (z -0.7) | +0.63 (z +2.1) | 0.095 |
| Dome | 1370 | 227 (2.4) | +1.77% (z +2.2) | +1.20% (z +0.9) | -1.90 / -1.87 | 49% / 49% | +0.74 (z +1.1) | +0.41 (z +0.6) | -0.05 (z -0.3) | 0.000 |
| Opponent defence vs the position (opp_allowed, 15%+ from average) | 1825 | 279 (2.9) | +2.12% (z +3.3) | +0.53% (z +0.4) | -0.81 / -1.09 | 47% / 47% | +0.02 (z +0.1) | +0.05 (z +0.2) | +0.09 (z +1.6) | 0.000 |
| Home game | 3847 | 618 (6.4) | +2.11% (z +4.7) | +0.63% (z +0.8) | -1.47 / -1.81 | 52% / 53% | +0.36 (z +0.6) | +0.63 (z +1.1) | +0.11 (z +0.7) | 0.000 |
| Short week (rest under 6 days) | 570 | 86 (0.9) | -1.64% (z -1.0) | +0.23% (z +0.1) | -2.35 / -2.79 | 60% / 62% | +1.14 (z +1.2) | +1.37 (z +1.4) | +0.15 (z +0.6) | 0.000 |
| Coming off a bye | 502 | 74 (0.8) | +2.10% (z +1.8) | -0.45% (z -0.2) | -1.03 / -1.16 | 58% / 55% | -0.27 (z -0.2) | -0.43 (z -0.4) | -0.18 (z -0.7) | 0.025 |
| New team (under 8 games with it, 3+ elsewhere) | 1038 | 63 (0.7) | +3.09% (z +3.6) | -2.13% (z -0.7) | -3.00 / -3.37 | 54% / 63% | +1.80 (z +1.6) | +1.95 (z +1.8) | +0.10 (z +0.5) | 0.087 |
| Role up (depth promotion or snap step/jump +0.15) | 1933 | 392 (4.1) | +1.90% (z +3.3) | +0.14% (z +0.1) | -1.02 / -1.51 | 51% / 53% | -0.45 (z -0.8) | +0.03 (z +0.1) | +0.21 (z +1.1) | 0.000 |
| Role down (depth demotion or snap step/jump -0.15) | 1603 | 114 (1.2) | +3.98% (z +5.8) | +1.55% (z +0.7) | -1.62 / -1.64 | 54% / 53% | +0.31 (z +0.3) | +0.16 (z +0.2) | -0.14 (z -0.8) | 0.000 |
| Spread, total held (|spread| 7+) | 2242 | 328 (3.4) | +2.16% (z +3.8) | -0.37% (z -0.3) | -1.37 / -1.89 | 51% / 53% | +0.04 (z +0.7) | +0.09 (z +1.7) | +0.02 (z +2.0) | 0.094 |
| Game total, spread held (total <= 40 or 50+) | 2065 | 306 (3.2) | +2.09% (z +3.4) | +0.65% (z +0.5) | -0.50 / -0.87 | 49% / 50% | +0.17 (z +2.8) | +0.19 (z +3.1) | +0.01 (z +0.9) | 0.000 |
| Weekly expert rank (log rank; ranked rows) | 7697 | 1150 (12.0) | | | | | -1.17 (z -3.4) | +0.32 (z +0.6) | +0.34 (z +1.1) | |


### A3-RB. Sensitivity (`sens_report.py RB`)


Refit control (MAE, block refit vs stored series): L2 4.608 vs 4.597, M1 4.599 vs 4.599, champ 4.613 vs 4.604

| Effect | unit | rows | L2 | M1 | ship proxy | champion | data (champ + its leftover) | data (ship + its leftover) | starters: ship proxy | champion | data (champ) | data (ship) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A key teammate out (20%+ targets / 40%+ carries) | pts | 2007 / 263 | +0.436 | +0.347 | +0.350 | +0.267 | +0.638 | +0.756 | +0.415 | +0.458 | +0.625 | +0.668 |
| A core teammate returning | pts | 443 / 5 | -0.313 | -0.011 | -0.108 | -0.000 | -0.770 | -0.404 | -0.136 | +0.000 | +0.534 | +1.405 |
| QB change (starter 0.08+ from recent QBs, last passer ruled out, new starter) | pts | 831 / 58 | -0.059 | -0.011 | -0.133 | -0.330 | +0.049 | +0.137 | -0.172 | -0.455 | +1.467 | +1.324 |
| He is back from an absence (om_back) | pts | 938 / 17 | -0.487 | -0.352 | -0.531 | -0.754 | -1.371 | -0.500 | -0.080 | +0.174 | -2.764 | -1.930 |
| He is listed Questionable/Doubtful (and played) | pts | 363 / 57 | -0.179 | -0.001 | -0.060 | -0.000 | -0.585 | -0.252 | -0.056 | +0.000 | -2.150 | -1.699 |
| Limited/DNP practice, no game status (played) | pts | 205 / 46 | -0.064 | -0.001 | -0.022 | -0.000 | +0.052 | -0.397 | -0.005 | +0.000 | +0.864 | +0.526 |
| Wind 15+ mph | pts | 453 / 62 | +0.002 | -0.001 | +0.030 | +0.088 | -0.400 | -0.378 | +0.022 | +0.069 | -3.328 | -3.402 |
| Freezing (under 32F) | pts | 292 / 40 | +0.042 | +0.000 | +0.016 | +0.006 | +0.263 | +0.650 | -0.046 | -0.168 | -1.067 | -0.852 |
| Dome | pts | 1370 / 227 | -0.014 | -0.006 | -0.025 | -0.056 | +0.012 | -0.074 | -0.024 | -0.065 | +0.672 | +0.388 |
| Opponent defence vs the position (opp_allowed, 15%+ from average) | pts / 0.1 opp_allowed | 1825 / 279 | +0.146 | +0.152 | +0.150 | +0.151 | +0.178 | +0.241 | +0.181 | +0.161 | +0.179 | +0.228 |
| Home game | pts | 3847 / 618 | +0.010 | +0.004 | +0.005 | -0.000 | -0.031 | +0.114 | +0.012 | -0.000 | +0.364 | +0.642 |
| Short week (rest under 6 days) | pts | 570 / 86 | -0.081 | -0.001 | -0.025 | +0.005 | +0.056 | +0.127 | -0.023 | +0.024 | +1.167 | +1.350 |
| Coming off a bye | pts | 502 / 74 | +0.179 | +0.001 | +0.060 | +0.000 | -0.183 | -0.121 | +0.060 | -0.000 | -0.270 | -0.366 |
| New team (under 8 games with it, 3+ elsewhere) | pts | 1038 / 63 | -0.008 | -0.004 | -0.004 | -0.000 | -0.034 | +0.097 | -0.001 | +0.000 | +1.799 | +1.952 |
| Role up (depth promotion or snap step/jump +0.15) | pts | 1933 / 392 | +0.128 | +0.067 | +0.335 | +0.809 | +0.971 | +0.541 | +0.378 | +0.936 | +0.490 | +0.408 |
| Role down (depth demotion or snap step/jump -0.15) | pts | 1603 / 114 | -0.107 | -0.048 | -0.288 | -0.709 | -0.769 | -0.433 | -0.235 | -0.545 | -0.239 | -0.078 |
| Spread, total held (|spread| 7+) | pts / point | 2242 / 328 | +0.029 | +0.021 | +0.044 | +0.081 | +0.078 | +0.067 | +0.087 | +0.196 | +0.235 | +0.174 |
| Game total, spread held (total <= 40 or 50+) | pts / point | 2065 / 306 | +0.016 | +0.022 | +0.034 | +0.064 | +0.070 | +0.049 | +0.082 | +0.180 | +0.353 | +0.273 |


### A2-TE. Ship vs champion on each effect's rows (`rows.py TE`)

Rows 7801, starters 1152 over 96 weeks; ship edge all +1.85% (z +7.0), starters +0.12% (z +0.2).

| Effect | n all | n starters (a week) | gain all | gain starters | bias st champ / ship | above st champ / ship | leftover st champ | leftover st ship | leftover all ship | cost (pts a week) |
|---|---|---|---|---|---|---|---|---|---|---|
| A key teammate out (20%+ targets / 40%+ carries) | 2223 | 302 (3.1) | +1.91% (z +3.6) | +0.30% (z +0.3) | -1.60 / -1.62 | 54% / 54% | +0.44 (z +0.8) | +0.29 (z +0.6) | +0.09 (z +0.8) | 0.000 |
| A core teammate returning | 1724 | 65 (0.7) | +1.84% (z +2.9) | +0.46% (z +0.2) | -1.36 / -1.56 | 49% / 51% | -0.05 (z -0.0) | +0.11 (z +0.1) | -0.00 (z -0.0) | 0.000 |
| QB change (starter 0.08+ from recent QBs, last passer ruled out, new starter) | 671 | 45 (0.5) | +1.19% (z +0.9) | -2.63% (z -0.7) | -1.35 / -0.83 | 49% / 51% | -0.22 (z -0.2) | -0.65 (z -0.6) | -0.26 (z -1.8) | 0.068 |
| He is back from an absence (om_back) | 1782 | 40 (0.4) | +4.17% (z +5.2) | +4.12% (z +1.3) | -1.45 / -2.02 | 52% / 60% | -0.04 (z -0.0) | +0.54 (z +0.5) | -0.36 (z -3.8) | 0.000 |
| He is listed Questionable/Doubtful (and played) | 267 | 60 (0.6) | +2.31% (z +1.5) | -0.83% (z -0.4) | +0.40 / +0.21 | 42% / 40% | -1.89 (z -1.7) | -1.76 (z -1.6) | -0.75 (z -2.2) | 0.033 |
| Limited/DNP practice, no game status (played) | 202 | 56 (0.6) | +2.68% (z +1.8) | +0.12% (z +0.1) | -1.57 / -1.72 | 59% / 57% | +0.12 (z +0.1) | +0.27 (z +0.3) | -0.02 (z -0.0) | 0.000 |
| Wind 15+ mph | 433 | 59 (0.6) | +1.74% (z +1.1) | +2.64% (z +0.7) | -1.22 / -1.26 | 49% / 49% | -0.19 (z -0.2) | -0.20 (z -0.2) | -0.64 (z -2.9) | 0.000 |
| Freezing (under 32F) | 281 | 37 (0.4) | +2.97% (z +1.5) | -0.43% (z -0.1) | -1.28 / -1.48 | 54% / 59% | -0.08 (z -0.1) | +0.04 (z +0.0) | +0.09 (z +0.3) | 0.008 |
| Dome | 1401 | 224 (2.3) | +2.25% (z +3.5) | -0.50% (z -0.4) | -0.61 / -0.87 | 46% / 48% | -0.85 (z -1.6) | -0.69 (z -1.3) | +0.11 (z +0.8) | 0.066 |
| Opponent defence vs the position (opp_allowed, 15%+ from average) | 3467 | 511 (5.3) | +1.66% (z +4.4) | +0.54% (z +0.7) | -1.22 / -1.30 | 54% / 53% | +0.03 (z +0.3) | +0.06 (z +0.7) | +0.05 (z +2.0) | 0.000 |
| Home game | 3888 | 585 (6.1) | +1.56% (z +4.2) | -0.46% (z -0.6) | -1.39 / -1.61 | 53% / 55% | +0.13 (z +0.3) | +0.36 (z +0.8) | +0.11 (z +1.1) | 0.160 |
| Short week (rest under 6 days) | 576 | 89 (0.9) | +1.24% (z +1.3) | -1.51% (z -1.0) | -2.95 / -3.08 | 57% / 56% | +1.69 (z +1.8) | +1.77 (z +1.8) | +0.32 (z +1.5) | 0.095 |
| Coming off a bye | 516 | 75 (0.8) | +3.10% (z +3.2) | +2.50% (z +1.5) | -0.32 / -0.50 | 40% / 41% | -1.04 (z -1.1) | -0.99 (z -1.1) | -0.33 (z -1.6) | 0.000 |
| New team (under 8 games with it, 3+ elsewhere) | 1112 | 51 (0.5) | +3.70% (z +4.7) | +2.85% | -1.52 / -1.74 | 49% / 51% | -0.08 (z -0.1) | +0.24 (z +0.2) | -0.31 (z -2.5) | 0.000 |
| Role up (depth promotion or snap step/jump +0.15) | 1042 | 138 (1.4) | +2.22% (z +3.5) | +1.20% (z +0.9) | -1.15 / -1.30 | 52% / 50% | -0.28 (z -0.4) | -0.17 (z -0.2) | +0.29 (z +1.7) | 0.000 |
| Role down (depth demotion or snap step/jump -0.15) | 916 | 48 (0.5) | +3.29% (z +3.6) | -1.78% (z -0.5) | -1.50 / -2.01 | 58% / 56% | -0.07 (z -0.1) | +0.52 (z +0.6) | +0.04 (z +0.3) | 0.045 |
| Spread, total held (|spread| 7+) | 2222 | 346 (3.6) | +1.78% (z +3.3) | -0.41% (z -0.4) | -1.21 / -1.50 | 54% / 55% | -0.01 (z -0.4) | +0.04 (z +1.2) | +0.01 (z +1.5) | 0.080 |
| Game total, spread held (total <= 40 or 50+) | 2035 | 317 (3.3) | +1.01% (z +1.8) | -0.84% (z -0.7) | -1.11 / -1.22 | 53% / 53% | +0.02 (z +0.5) | +0.07 (z +1.5) | +0.00 (z +0.2) | 0.147 |
| Weekly expert rank (log rank; ranked rows) | 7781 | 1146 (11.9) | | | | | -1.49 (z -4.2) | -0.85 (z -1.6) | -0.41 (z -1.6) | |


### A3-TE. Sensitivity (`sens_report.py TE`)


Refit control (MAE, block refit vs stored series): L2 3.030 vs 3.021, M1 3.013 vs 3.013, champ 3.015 vs 3.011

| Effect | unit | rows | L2 | M1 | ship proxy | champion | data (champ + its leftover) | data (ship + its leftover) | starters: ship proxy | champion | data (champ) | data (ship) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A key teammate out (20%+ targets / 40%+ carries) | pts | 2223 / 302 | +0.270 | +0.172 | +0.144 | +0.134 | +0.214 | +0.232 | +0.240 | +0.381 | +0.819 | +0.532 |
| A core teammate returning | pts | 1724 / 65 | +0.022 | +0.001 | +0.006 | +0.000 | -0.055 | +0.004 | +0.007 | +0.000 | -0.051 | +0.119 |
| QB change (starter 0.08+ from recent QBs, last passer ruled out, new starter) | pts | 671 / 45 | +0.018 | -0.002 | -0.047 | -0.202 | -0.292 | -0.307 | -0.189 | -0.775 | -0.994 | -0.842 |
| He is back from an absence (om_back) | pts | 1782 / 40 | -0.094 | -0.078 | -0.080 | -0.147 | -0.661 | -0.444 | -0.086 | -0.197 | -0.238 | +0.457 |
| He is listed Questionable/Doubtful (and played) | pts | 267 / 60 | -0.227 | -0.004 | -0.058 | -0.000 | -0.891 | -0.804 | -0.060 | -0.000 | -1.887 | -1.817 |
| Limited/DNP practice, no game status (played) | pts | 202 / 56 | -0.012 | -0.001 | -0.003 | +0.000 | +0.049 | -0.020 | -0.002 | +0.000 | +0.120 | +0.268 |
| Wind 15+ mph | pts | 433 / 59 | -0.029 | -0.032 | -0.043 | -0.112 | -0.627 | -0.687 | -0.055 | -0.146 | -0.333 | -0.252 |
| Freezing (under 32F) | pts | 281 / 37 | -0.023 | +0.000 | -0.041 | -0.141 | -0.054 | +0.052 | -0.048 | -0.166 | -0.247 | -0.008 |
| Dome | pts | 1401 / 224 | +0.079 | -0.001 | +0.041 | +0.086 | +0.098 | +0.155 | +0.047 | +0.096 | -0.751 | -0.647 |
| Opponent defence vs the position (opp_allowed, 15%+ from average) | pts / 0.1 opp_allowed | 3467 / 511 | +0.034 | +0.037 | +0.028 | +0.041 | +0.078 | +0.081 | +0.034 | +0.046 | +0.076 | +0.099 |
| Home game | pts | 3888 / 585 | +0.014 | -0.002 | +0.003 | -0.000 | +0.015 | +0.115 | +0.003 | -0.000 | +0.132 | +0.363 |
| Short week (rest under 6 days) | pts | 576 / 89 | +0.088 | +0.001 | +0.063 | +0.164 | +0.387 | +0.382 | +0.072 | +0.185 | +1.877 | +1.847 |
| Coming off a bye | pts | 516 / 75 | -0.143 | -0.017 | -0.040 | +0.000 | -0.389 | -0.370 | -0.049 | +0.000 | -1.039 | -1.037 |
| New team (under 8 games with it, 3+ elsewhere) | pts | 1112 / 51 | -0.012 | -0.006 | -0.005 | +0.000 | -0.292 | -0.310 | -0.011 | +0.000 | -0.082 | +0.227 |
| Role up (depth promotion or snap step/jump +0.15) | pts | 1042 / 138 | +0.035 | +0.004 | +0.054 | +0.176 | +0.430 | +0.347 | +0.063 | +0.206 | -0.077 | -0.105 |
| Role down (depth demotion or snap step/jump -0.15) | pts | 916 / 48 | -0.035 | +0.000 | -0.055 | -0.185 | -0.242 | -0.015 | -0.073 | -0.248 | -0.314 | +0.447 |
| Spread, total held (|spread| 7+) | pts / point | 2222 / 346 | +0.012 | +0.011 | +0.019 | +0.053 | +0.044 | +0.031 | +0.046 | +0.147 | +0.134 | +0.087 |
| Game total, spread held (total <= 40 or 50+) | pts / point | 2035 / 317 | +0.014 | +0.016 | +0.022 | +0.059 | +0.037 | +0.025 | +0.052 | +0.152 | +0.176 | +0.124 |


### A4. Fix tables (`fixes.py`, `fix_rank.py`)

### WR: fixes on the stored series

| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | Top 12 a week | Top 24 a week | Targeted starters | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| home: lean 0.5 to champion | -0.09% (z -0.9) | 5/6 | -0.03 +0.03 -0.06 -0.12 -0.27 -0.09 | -0.09% (z -0.4) | -0.18% (z -0.9) | +0.55% (z +2.4) | +0.38% (z +2.2) | +0.75% (z +2.2) | fail | pass |
| home: median correction | +0.01% (z +0.3) | 5/6 | -0.12 -0.05 +0.08 +0.26 -0.08 -0.02 | -0.02% (z -0.1) | +0.02% (z +0.3) | +0.00% (z +0.0) | +0.03% (z +0.3) | +0.07% (z +0.3) | fail | pass |
| listed_q: lean 0.5 to champion | +0.05% (z +1.4) | 6/6 | -0.09 +0.03 +0.17 +0.07 -0.02 +0.12 | +0.12% (z +1.4) | +0.89% (z +1.4) | +0.21% (z +2.0) | +0.19% (z +2.4) | +2.71% (z +2.4) | fail | pass |
| listed_q: median correction | -0.04% (z -0.7) | 5/6 | +0.02 -0.09 -0.05 +0.01 -0.02 -0.12 | -0.12% (z -1.3) | -0.76% (z -0.7) | +0.20% (z +0.8) | +0.01% (z +0.1) | +0.25% (z +0.1) | fail | fail |
| qb_change: lean 0.5 to champion | +0.01% (z +0.2) | 6/6 | +0.00 +0.03 -0.04 +0.02 -0.11 +0.13 | +0.13% (z +1.1) | +0.02% (z +0.0) | +0.10% (z +1.4) | +0.10% (z +1.7) | +2.44% (z +1.7) | fail | pass |
| qb_change: median correction | +0.01% (z +0.5) | 5/6 | -0.07 -0.00 -0.04 +0.04 +0.09 +0.04 | +0.04% (z +0.6) | +0.10% (z +0.4) | +0.08% (z +1.1) | +0.04% (z +0.8) | +0.69% (z +0.5) | fail | pass |
| mate_out: lean 0.5 to champion | -0.14% (z -2.0) | 5/6 | -0.12 -0.05 -0.14 -0.08 -0.32 -0.12 | -0.12% (z -0.8) | -0.55% (z -2.0) | +0.04% (z +0.2) | +0.18% (z +1.5) | +0.66% (z +1.2) | fail | fail |
| mate_out: median correction | +0.06% (z +0.7) | 6/6 | +0.19 -0.04 +0.04 +0.31 -0.06 -0.11 | -0.11% (z -0.8) | +0.16% (z +0.6) | +0.18% (z +0.7) | +0.10% (z +0.5) | +0.27% (z +0.4) | fail | pass |

### WR: fixes on the stored series

| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | Top 12 a week | Top 24 a week | Targeted starters | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| limited: lean 0.5 to champion | -0.00% (z -0.0) | 6/6 | -0.02 -0.06 +0.04 +0.09 -0.04 -0.03 | -0.03% (z -0.4) | -0.11% (z -0.2) | +0.09% (z +1.0) | +0.02% (z +0.3) | +0.25% (z +0.3) | fail | pass |
| limited: median correction | -0.03% (z -2.1) | 4/6 | -0.12 -0.05 -0.01 -0.02 -0.00 -0.01 | -0.01% (z -0.6) | -0.63% (z -2.2) | -0.00% (z -0.1) | -0.04% (z -1.1) | -0.29% (z -0.8) | fail | fail |

### RB: fixes on the stored series

| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | Top 12 a week | Top 24 a week | Targeted starters | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| home: lean 0.5 to champion | -0.20% (z -1.7) | 5/6 | +0.11 -0.27 +0.02 -0.23 -0.73 -0.09 | -0.09% (z -0.3) | -0.40% (z -1.7) | +0.01% (z +0.0) | +0.05% (z +0.3) | +0.11% (z +0.3) | fail | fail |
| home: median correction | +0.05% (z +1.2) | 5/6 | -0.07 +0.06 +0.14 +0.07 +0.07 +0.07 | +0.07% (z +0.5) | +0.11% (z +1.2) | +0.07% (z +0.5) | +0.08% (z +0.9) | +0.16% (z +0.9) | fail | pass |
| listed_q: lean 0.5 to champion | +0.01% (z +0.1) | 5/6 | -0.00 +0.16 -0.05 +0.06 -0.04 -0.09 | -0.09% (z -1.0) | +0.14% (z +0.2) | -0.09% (z -1.1) | +0.06% (z +0.7) | -0.25% (z -0.2) | fail | fail |
| listed_q: median correction | -0.04% (z -1.8) | 3/6 | -0.02 -0.08 -0.01 -0.05 -0.06 -0.02 | -0.02% (z -1.4) | -0.90% (z -2.1) | -0.03% (z -0.5) | -0.00% (z -0.0) | -0.18% (z -0.3) | fail | fail |
| qb_change: lean 0.5 to champion | -0.16% (z -2.7) | 3/6 | +0.04 -0.12 -0.26 -0.16 -0.31 -0.17 | -0.17% (z -1.0) | -1.62% (z -2.6) | -0.03% (z -0.3) | +0.01% (z +0.2) | +0.42% (z +0.3) | fail | fail |
| qb_change: median correction | -0.04% (z -1.0) | 4/6 | +0.14 -0.37 -0.04 -0.03 -0.07 +0.10 | +0.10% (z +1.4) | -0.42% (z -0.9) | -0.11% (z -0.9) | +0.01% (z +0.1) | -0.01% (z -0.0) | fail | pass |

### RB: fixes on the stored series

| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | Top 12 a week | Top 24 a week | Targeted starters | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| limited: lean 0.5 to champion | -0.01% (z -0.3) | 5/6 | -0.08 +0.10 -0.09 +0.08 -0.00 -0.05 | -0.05% (z -0.7) | -0.04% (z -0.0) | +0.14% (z +2.0) | +0.02% (z +0.5) | +0.43% (z +0.4) | fail | pass |
| limited: median correction | -0.09% (z -3.3) | 3/6 | -0.35 -0.04 -0.09 -0.04 -0.01 -0.00 | -0.00% (z -0.3) | -2.77% (z -3.6) | -0.06% (z -1.2) | -0.09% (z -1.8) | -1.60% (z -1.8) | fail | fail |

### TE: fixes on the stored series

| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | Top 6 a week | Top 12 a week | Targeted starters | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| home: lean 0.5 to champion | -0.20% (z -2.0) | 4/6 | -0.43 +0.06 -0.08 -0.15 -0.18 -0.37 | -0.37% (z -1.5) | -0.39% (z -2.0) | +0.41% (z +1.5) | +0.32% (z +1.6) | +0.60% (z +1.6) | fail | fail |
| home: median correction | -0.04% (z -0.7) | 3/6 | -0.24 -0.13 +0.09 +0.15 -0.18 +0.07 | +0.07% (z +0.4) | -0.08% (z -0.7) | -0.05% (z -0.2) | +0.05% (z +0.3) | +0.08% (z +0.3) | fail | pass |
| listed_q: lean 0.5 to champion | -0.02% (z -0.6) | 4/6 | -0.05 -0.00 -0.07 -0.09 +0.18 -0.09 | -0.09% (z -1.1) | -0.66% (z -0.8) | +0.02% (z +0.3) | +0.04% (z +0.7) | +0.49% (z +0.4) | fail | fail |
| listed_q: median correction | -0.02% (z -0.2) | 5/6 | +0.00 +0.58 -0.52 -0.18 -0.08 +0.10 | +0.10% (z +0.7) | -0.53% (z -0.2) | +0.09% (z +0.3) | +0.16% (z +0.6) | +2.30% (z +0.5) | fail | pass |
| qb_change: lean 0.5 to champion | +0.00% (z +0.0) | 5/6 | -0.09 +0.11 -0.03 -0.08 +0.10 +0.00 | +0.00% (z +0.0) | +0.02% (z +0.0) | +0.07% (z +0.5) | +0.11% (z +1.3) | +2.52% (z +1.3) | fail | pass |
| qb_change: median correction | -0.01% (z -1.2) | 5/6 | -0.01 -0.00 -0.02 -0.01 -0.02 -0.01 | -0.01% (z -0.7) | -0.20% (z -1.1) | +0.01% (z +0.3) | -0.01% (z -0.5) | -0.25% (z -0.3) | fail | fail |

### WR: rank-only member (R3m)

| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | Top 12 a week | Top 24 a week | Targeted starters | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| (L2 + M1 + R3m) / 3 + s | +0.22% (z +1.8) | 4/6 | +0.59 +0.74 +0.70 +0.27 -0.42 -0.56 | -0.56% (z -1.3) | +0.26% (z +1.4) | +0.39% (z +1.7) | +0.30% (z +1.6) | +0.26% (z +1.4) | fail | fail |
| R3m at 1/4: 3/8 L2 + 3/8 M1 + 1/4 R3m + s | +0.29% (z +3.1) | 6/6 | +0.52 +0.69 +0.61 +0.30 -0.17 -0.22 | -0.22% (z -0.7) | +0.27% (z +1.8) | +0.30% (z +1.7) | +0.32% (z +2.2) | +0.27% (z +1.8) | fail | pass |
| R3m alone (reference) | -2.93% (z -8.7) | 1/6 | -1.89 -1.96 -0.21 -1.65 -5.59 -6.26 | -6.26% (z -5.9) | -0.76% (z -1.4) | +0.45% (z +0.7) | -0.42% (z -0.8) | -0.76% (z -1.4) | fail | fail |

vs champion: ship +2.33% (z +9.3), candidate +2.54% (z +10.9); rows with a weekly scrape 13035 of 13068
leftover rank signal on starters after the fix: -1.61 (z -3.2)

### WR: rank-only member (R3m, scrape at least 3 days old)

| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | Top 12 a week | Top 24 a week | Targeted starters | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (ship vs ship) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| (L2 + M1 + R3m) / 3 + s | -0.70% (z -4.3) | 2/6 | -0.02 -0.09 -0.45 -0.75 -1.62 -1.33 | -1.33% (z -2.3) | -0.73% (z -2.1) | -0.66% (z -1.5) | -0.58% (z -1.8) | -0.73% (z -2.1) | fail | fail |
| R3m at 1/4: 3/8 L2 + 3/8 M1 + 1/4 R3m + s | -0.35% (z -2.8) | 3/6 | +0.19 +0.15 -0.23 -0.40 -1.04 -0.79 | -0.79% (z -1.8) | -0.35% (z -1.3) | -0.32% (z -0.9) | -0.27% (z -1.1) | -0.35% (z -1.3) | fail | fail |
| R3m alone (reference) | -6.88% (z -15.0) | 0/6 | -5.43 -5.60 -4.96 -5.61 -10.25 -9.51 | -9.51% (z -6.3) | -5.92% (z -6.4) | -3.77% (z -3.2) | -5.02% (z -6.0) | -5.92% (z -6.4) | fail | fail |

vs champion: ship +2.33% (z +9.3), candidate +1.64% (z +6.4); rows with a weekly scrape 12626 of 13068
leftover rank signal on starters after the fix: +0.46 (z +1.1)

### A5. `fix_free.py WR rep_free`


| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | Top 12 a week | Top 24 a week | Targeted starters | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (base refit vs itself) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| rep_free vs base refit | -0.01% (z -0.3) | 5/6 | +0.02 -0.07 +0.07 +0.02 -0.11 -0.00 | -0.00% (z -0.1) | -0.20% (z -1.0) | +0.06% (z +0.8) | -0.02% (z -0.3) | +0.05% (z +0.2) | fail | pass |
| ship + (rep_free - base) vs ship | -0.01% (z -0.2) | 5/6 | +0.01 -0.08 +0.09 +0.04 -0.09 -0.01 | -0.01% (z -0.2) | -0.14% (z -0.7) | +0.07% (z +0.9) | +0.00% (z +0.1) | +0.19% (z +0.7) | fail | pass |
- listed_q: mean move of E4 on its rows -0.172 points
- limited: mean move of E4 on its rows -0.054 points


### A5. `fix_free.py WR qb_free`


| Candidate vs base | Pooled | Seasons | 2021..2026 % | 2026 | Targeted rows | Top 12 a week | Top 24 a week | Targeted starters | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (base refit vs itself) | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| qb_free vs base refit | -0.03% (z -3.3) | 5/6 | -0.15 -0.01 -0.00 -0.00 +0.01 -0.01 | -0.01% (z -0.8) | -0.09% (z -1.4) | -0.01% (z -0.9) | -0.01% (z -1.1) | -0.21% (z -1.8) | fail | fail |
| ship + (qb_free - base) vs ship | -0.02% (z -2.5) | 5/6 | -0.11 -0.01 +0.00 +0.00 +0.00 -0.01 | -0.01% (z -0.9) | -0.06% (z -0.9) | -0.02% (z -1.4) | -0.01% (z -1.3) | -0.17% (z -1.5) | fail | fail |
- qb_change: mean move of E4 on its rows +0.003 points

