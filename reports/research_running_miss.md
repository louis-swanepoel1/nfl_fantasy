# Research, 3 Dec 2026: does a player's running miss tell us about his next game?

Owner's Chase Brown report (2 Dec 2026): we projected one back a median of 16.6 against 13.3 scored over nine weeks, under in 7 of 9. League-wide, backs whose share fell are not over-projected, and 19 share inputs added nothing (`reports/research_backfield_split.md`). The model does not learn from its own running miss on a player within a season. Should it?

Script: `scripts/research_miss.py` (numbers in `reports/research_running_miss.json`; tests in `tests/test_research_miss.py`). Nothing names a player; the Bengals' backs only check the result.

## Verdict

- **No. Nothing is adopted and the model is unchanged.** After the model as it is today, 2–4% of a running miss carries into the next game at RB and WR, and none at QB, TE, K or DEF. An offset or an input built on it gains between −0.08% and +0.05% at every position, none above z 1.2.
- **Backs like Brown bounce back.** Backs in the top third of projections, 5+ games in, with a running miss 1 SD or more below us (n 53): 45% score under our number the next game and the median miss is **+0.8**. A run of misses on a highly projected back is not a sign the next one is coming.
- **The existing inputs already take most of what there was.** Without the recent-points inputs the slope is about 0.04 at RB and 0.06 at WR; with them 0.02 and 0.04. Expert ranks take a further third at RB and a fifth at WR.
- **The player-season view improves and it means nothing here.** The top 10% of over-performers' late miss falls 5.33 → 4.97 at RB and 6.14 → 5.86 at WR. Those seasons are picked after the fact on the very quantity the offset chases; for each of them there is a player in the middle of the pack whom the offset pushes the wrong way, and the pooled error does not move.

"Miss" is actual minus our walk-forward median on a week he played (+ = he beat us). The running miss at week W is the mean of his last N misses this season from weeks before W. Each earlier miss comes from that week's rolling-origin projection, never an in-sample fit.

## 1. The measurement

Rolling origin 2021–26, graded rows. Slope of this week's miss on the mean of his last 6 (SE clustered by team-game), and the same for 3+ games behind the mean.

| Position | n | Model as is: slope (SE) | z | 3+ games behind it | Without the form inputs | Without expert ranks | Without the median offsets |
|---|---|---|---|---|---|---|---|
| QB | 2,538 | −0.059 (0.035) | −1.7 | −0.062 | −0.032 | −0.059 | −0.065 |
| RB | 6,092 | +0.023 (0.025) | 0.9 | +0.022 | +0.041 | +0.035 | +0.031 |
| WR | 9,922 | +0.041 (0.020) | 2.0 | +0.069 | +0.057 | +0.050 | +0.037 |
| TE | 4,479 | −0.046 (0.032) | −1.4 | −0.012 | −0.046 | −0.015 | −0.040 |
| K | 2,332 | −0.040 (0.040) | −1.0 | | | | |
| DEF | 2,493 | −0.003 (0.038) | −0.1 | | | | |

"Form inputs" are the recent-points inputs in own_model: `recent`, `om_ppg`, `om_shr`, `om_l2`, `om_b_kal`, `om_b_eff`, `om_t_form_hot(_x)`. The model as-is column is all that is left to gain.

By window, model as is (slope, z):

| Position | Last 3 | Last 4 | Last 6 | Last 8 | Season to date |
|---|---|---|---|---|---|
| QB | −0.007 (−0.2) | −0.034 (−1.0) | −0.059 (−1.7) | −0.055 (−1.5) | −0.056 (−1.5) |
| RB | +0.007 (0.3) | +0.025 (1.0) | +0.023 (0.9) | +0.031 (1.2) | +0.031 (1.2) |
| WR | +0.044 (2.6) | +0.042 (2.2) | +0.041 (2.0) | +0.041 (2.0) | +0.046 (2.2) |
| TE | −0.030 (−1.1) | −0.026 (−0.9) | −0.046 (−1.5) | −0.052 (−1.6) | −0.056 (−1.6) |

Correlations are all between −0.033 and +0.030. The largest, WR, explains under 0.1% of the variance of the next miss.

**By sign, size and level** (last 6; a median is graded on the share under our number and the median miss):

| Rows | RB n | RB under us | RB median miss | WR n | WR under us | WR median miss | TE n | TE under us | TE median miss |
|---|---|---|---|---|---|---|---|---|---|
| He has been beating us (running miss > 0) | 3,860 | 48.2% | +0.20 | 6,105 | 49.3% | +0.07 | 2,865 | 49.8% | 0.00 |
| He has been under us (< 0) | 2,219 | 53.0% | −0.27 | 3,816 | 52.6% | −0.27 | 1,587 | 51.2% | −0.11 |
| 3+ games, 1 SD or more over | 1,278 | 48.1% | +0.28 | 1,911 | 47.3% | +0.49 | 922 | 50.1% | −0.02 |
| 3+ games, 1 SD or more under | 197 | 50.3% | −0.08 | 354 | 54.0% | −0.54 | 171 | 52.6% | −0.23 |
| 5+ games, 1 SD under, top third of projections | 53 | 45.3% | +0.81 | 137 | 56.2% | −2.16 | 77 | 55.8% | −1.20 |
| 5+ games, 1 SD over, top third of projections | 516 | 52.1% | −0.34 | 723 | 50.3% | −0.14 | 395 | 52.7% | −0.44 |

1 SD of the running miss is 3.1 points at RB and WR, 2.4 at TE, 4.4 at QB. So a player we have missed in one direction is 2–3 percentage points more likely to miss that way again, worth about a quarter of a point. The one cell with size is the highly projected WR or TE who keeps coming in under (median −2.2 and −1.2), on 137 and 77 rows; within the cell the slope is flat (z −0.1 and 0.1) and no variant gains on the targeted rows there.

By games behind the mean, the slope is level at RB (0.03, 0.02, 0.02 for 1–2, 3–5 and 6 games) and rises at WR (0.01, 0.03, 0.10 at 6 games, z 2.7). By projection, it is in the low third: RB under 4.3 points +0.13 (z 3.3), WR under 4.2 +0.21 (z 6.1), WR 4.2–9.2 +0.12 (z 4.1), and nothing in the top third (RB +0.02, WR −0.04, TE −0.08). The persistence that exists is in depth players, where a quarter of a running miss is a few tenths of a point, not in starters.

A note for anyone repeating this: points are right-skewed, so the mean miss against a median is about +1.2 in every cell. A slope through the origin reads that as persistence (0.21, z 7.7 for "beat us" at RB); with the cell's own intercept it is −0.04. The first run of this script made that mistake and was corrected before any reading.

## 2. Variants

The primary was named before any run; so were the four secondaries. Every variant run is below. % of MAE, + = better; seasons 2021–26 in brackets; target = rows with 3+ games behind a last-6 running miss at least 1 SD from zero.

**Primary:** offset = b × n/(n+c) × mean of his last 6 misses, added to the median. (b, c) per position by absolute error on earlier seasons' walk-forward rows only (2021 has none: offset 0). Fitted b: RB 0.25 then 0.10; WR 0.05–0.20; TE 0–0.10; QB, K 0; DEF 0 except 2025.

| Variant | QB | RB | WR | TE | K | DEF |
|---|---|---|---|---|---|---|
| **Primary: offset, last 6** | 0.00% | +0.01% (z 0.1) [0, −.14, +.07, +.05, +.03, +.03]; target −0.21% (z −1.1) | +0.01% (z 0.2) [0, −.11, −.04, +.06, +.16, −.02]; target +0.11% (z 0.8) | −0.04% (z −1.3); 2026 −0.28% (z −2.7) | 0.00% | −0.06% (z −2.4) |
| S1: an input inside the fit (n/(n+2) × last-6 mean) | −0.25% (z −1.4) | +0.05% (z 0.7); target +0.09% | +0.05% (z 1.1); target +0.15% (z 1.2) | −0.08% (z −0.8) | −0.10% (z −1.1) | +0.03% (z 0.2) |
| S2: offset, season to date | 0.00% | +0.03% (z 0.7) | +0.02% (z 0.4) | −0.04% (z −1.6); 2026 z −2.7 | −0.01% | −0.05% (z −2.4) |
| S3: offset, own (b, c) for over- and under-performers | +0.01% (z 0.4) | 0.00% (z 0.1); target −0.34% (z −2.0) | +0.03% (z 0.5) | −0.04% (z −0.9); 2026 z −2.0 | +0.01% | −0.07% (z −2.3) |
| S4: offset only where the earlier seasons' slope is over 2 SE | 0 (never on) | 0 (never on) | −0.02% (z −0.5); on in 2022 and 2026 only | 0 (never on) | 0 | 0 |
| L1 (leakage check): primary without flagged misses | +0.01% | +0.04% (z 0.7) | +0.03% (z 0.7) | −0.02% (z −1.7) | 0.00% | −0.06% |
| L2 (double counting): primary on the model without expert ranks, against that model | 0.00% | +0.11% (z 1.0) | +0.04% (z 0.5) | −0.06% (z −0.9) | 0.00% | −0.06% |

The no-change control scores exactly 0 at every position.

- **2-SE path:** nothing passes (no pooled z above 1.2, no gain near 0.5%).
- **Sound path:** the z rule (pooled, 2026 and targeted rows all ≥ −1) is met by several cells: WR in the primary, S1, S2, S3; RB in S1 and S2. I do not read that as a pass. The path exists for a change that models something real and measured; here the measurement is that the thing is nearly absent (slope 0.02–0.04) and the gains are +0.01% to +0.05% at z 0.1–1.1. The primary fails it outright at RB (targeted rows z −1.05), TE (2026 z −2.7) and DEF (z −2.4). The chief of staff or the owner may read the WR cells differently; that is the one judgement call in this report.
- **Small-wins reading** (`reports/research_small_wins.md`): a gain at z about 2 is booked at a fifth of its size; tests at z 0 to 1 realised 0.000% the next season. The best cell here (S1 at WR, +0.05%, z 1.1) is below the watch list (z 1.5–2). Expected realised gain: **about 0**, at most +0.01%.
- **Cost if adopted:** every live build would need each earlier week's rolling-origin projection for every player (a weekly refit replay in the standard library, or a ledger that only starts at Week 12 of 2026).

## 3. The player-season view

Top and bottom 10% of season-long misses (8+ graded games), mean late-season miss (second half of his games), control → primary:

| Position | Player-seasons | Over-performers (n): late miss | Under-performers (n): late miss |
|---|---|---|---|
| RB | 464 | (46) 5.33 → 4.97 | (46) −1.92 → −1.79 |
| WR | 769 | (77) 6.14 → 5.86 | (77) −1.99 → −1.88 |
| TE | 348 | (35) 4.03 → 3.91 | (35) −2.09 → −2.07 |
| QB | 187 | (19) 5.82 → 5.82 (b = 0) | (19) −4.60 → −4.60 |

With S1 (the input): RB 5.27 → 5.06, WR 6.02 → 5.89, TE level, QB worse (5.85 → 6.31).

The paired z-scores are large (5 to 9) and that is selection, not evidence: the deciles are chosen on the full season's miss, so any offset with a positive b moves them the right way. It recovers 0.3 of a 5–6 point late miss. The big-season gap in CLAUDE.md (5.8 → 5.5 with expert ranks) is the same size of step, and here it buys no error overall. That gap is still unexplained.

## 4. Leakage and double counting

- **Point-in-time:** the running miss at week W uses only his weeks before W in the same season; (b, c) for season S use only seasons before S. Both are tests that fail when broken (`tests/test_research_miss.py`: later results never reach an earlier week; the predicted season never moves its own parameters).
- **Hurt or doubtful games:** a miss is flagged when the model had him Questionable or Doubtful that week, or his next row is a missed game or an Out/Doubtful/reserve listing (a stand-in for "left hurt": rows carry no in-game snaps). 13% of RB and WR misses, 10% TE, 16% QB. Without them the slope is RB 0.014 (from 0.023), WR 0.046 (from 0.041): no change in the reading, and L1 above is level with the primary.
- **Expert ranks:** they do carry some of it. Without them the slope rises at RB (0.023 → 0.035) and WR (0.041 → 0.050), and the offset is worth more against that model (RB +0.11%, z 1.0). So on today's model part of an offset would count the experts' opinion twice.
- **Median offsets (`CALIB_MODE` interp):** no overlap. Without them the slopes are RB 0.031, WR 0.037.
- **Not recursive:** the running miss is always the base model's, not the offset model's.

## 5. The example (a check only)

Walk-forward, Weeks 2–11 of 2026 (same projections as `research_backfield_split.md`):

| Wk | Brown: scored | Our median | Running miss (n) | With the primary | Perine: scored | Our median | Running miss (n) | With the primary |
|---|---|---|---|---|---|---|---|---|
| 5 | 7.0 | 18.1 | −2.1 (3) | 18.0 | 15.8 | 4.8 | −2.1 (3) | 4.7 |
| 7 | 9.8 | 13.5 | −4.4 (4) | 13.2 | 7.6 | 5.5 | +1.2 (4) | 5.6 |
| 8 | 16.1 | 17.5 | −4.2 (5) | 17.2 | 4.4 | 5.4 | +1.4 (5) | 5.5 |
| 9 | 10.5 | 18.2 | −3.7 (6) | 17.9 | 4.3 | 5.7 | +1.0 (6) | 5.7 |
| 10 | 28.3 | 16.6 | −4.4 (6) | 16.3 | 13.9 | 5.5 | +1.0 (6) | 5.6 |
| 11 | 8.6 | 19.4 | −1.4 (6) | 19.3 | 14.7 | 5.9 | +2.5 (6) | 6.1 |

Nothing is adopted, so this week's numbers do not change. Had the primary been on, it would take about 0.3 off Brown and add about 0.2 to Perine: the data supports no more than that. Seven or more misses in nine happens to a correctly projected player about one time in eleven (a fair coin: 46 in 512), and the group he belongs to scores over our number slightly more often than under.

## 6. Doubts

- **The primary skips 2021** (no earlier walk-forward seasons to fit on), so it has five scored seasons, not six. S1 has all six and reads the same.
- **A mean of misses is the wrong statistic for a median.** One 30-point game makes a "+4 running miss". A count (share of weeks under our number) or a median of misses is the natural form. It was not one of the named variants, so it was not run. The under-share rows above (48% against 53%) bound what it could find: 2–3 percentage points.
- **"Left hurt" is a stand-in** (next row missed or listed), not in-game snaps.
- **Rows under 3 projected points are not graded**, so a deep backup's misses are not in his running mean. That is where the measured persistence is strongest.
- **Researcher's view of all six seasons**, as in every test here; it cuts toward finding something, and nothing was found.
- **The shared cache:** this branch's `own_model_rows.json.gz` signature differed from the cache's (it belongs to the delivery worktree), so the first run rebuilt and overwrote that file. It rebuilds itself on a signature mismatch (about 30 s); nothing else in the cache was written.

## 7. Proposed wording (not applied)

CLAUDE.md, under "Recent games matter most":

> - **Our own running miss on a player is not an input** (3 Dec 2026, `reports/research_running_miss.md`). After the model, 2–4% of a player's running miss this season carries into his next game at RB and WR and none elsewhere; an offset or an input on it gains −0.08% to +0.05% (no z above 1.2). Highly projected backs we have kept missing low score over our number the next game slightly more often than under.

BACKLOG.md §3:

> - **Running miss as a count** (from `reports/research_running_miss.md`, doubts): the share of his played weeks this season under our median, as an offset on the median for WR and TE in the top third of projections who are 1 SD under (n 137 and 77: median miss −2.2 and −1.2). Low priority; the bound is 2–3 percentage points of under-share. Name the variant before running.
> - Owner, 2 Dec 2026, on Chase Brown ("our prediction is making a mistake somewhere"): the model does not learn from its own miss on one player. Tested 3 Dec: it should not (this report). His number stays the model's; read him 13–14.5 as `research_backfield_split.md` says.
