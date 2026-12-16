# Triggered recency: the last 4 games count more after a change (16 Dec 2026)

Owner, 16 Dec 2026: "Last 4 weeks should count more if a change or trigger occurs. Pat bryant is a case with some of those triggers. Retrain now. Stop suggesting only doing a retrain in January". Earlier (14 Dec): "I want a heavier lean into recent form. What exactly that percentage should be investigated."

Code: `scripts/blend_model.py` (`TRIGGER_RECENT_POS`, `TRIGGER_RECENT_W`, `recent_triggers`, `recent_ratio`, `trigger_recent`, `apply_trigger`), `scripts/blend_live.py` (`TRIG_KINDS`, `TRIG_ROW_COLS`), tests `tests/test_trigger_recent.py`, research `scripts/dev/trigrec/` (`score.py`, `tables.py`, `mutations.json`). Registry: `reports/registry/triggered_recency_20261216.jsonl` (registered in commit db1a4ad, before any score). Result files: `.cache/trigrec/` (git-ignored).

## Verdict

**On at RB, WR and TE, at a weight of 0.10** (`blend_model.TRIGGER_RECENT_POS = ("RB", "WR", "TE")`, `TRIGGER_RECENT_W` 0.10 each). On this week's row of a triggered player, 10% of the served number is his last-4-games projection. It is served from the next build: no new column, no member refit, nothing to push to `blend-train`.

**The data chose the smallest weight on the grid at every position, and the effect on accuracy is level.** A heavy lean is clearly harmful even on triggered rows: 0.50 costs 0.2% to 0.4% (z −2.0 to −2.9), 0.75 costs 0.5% to 0.9% (z −3.1 to −4.4).

| Pos | w | Pooled | 2026 | Moved rows | protocol.verdict | Clearly harmful | Switch |
|---|---|---|---|---|---|---|---|
| RB | 0.1 | +0.02% (z +0.7) | +0.08% (z +1.3) | +0.09% (z +0.8) | sound | no | ON |
| WR | 0.1 | -0.01% (z -0.4) | +0.08% (z +2.1) | +0.01% (z +0.1) | sound | no | ON |
| TE | 0.1 | -0.01% (z -0.3) | -0.05% (z -1.1) | -0.03% (z -0.3) | no path: 2026 worse beyond noise (z -1.1) | no | ON |

- RB and WR pass "sound and not harmful". **TE does not** (2026 z −1.1; the bar is −1), and is on only by the owner's rule for this build (on unless clearly harmful: pooled or triggered-rows z under −2). At TE the trigger adds nothing over no trigger (the same lean on untriggered rows scores better, +0.04%, z 1.9). Turning TE off is one edit: `TRIGGER_RECENT_POS = ("RB", "WR")`.
- Pat Bryant (WR, DEN), Week 15 2026 (live rows of the 16 Dec full build): last-4 expected points 11.7 a game against 8.7 for the season, ratio 1.35, trigger "jump" (target share 19.5% against 14.7%; his return left the 4-game window this week). Served 8.6 → **8.9**. Week 14 (return + jump): 8.47 → 8.80, scored 17.9. Week 13: 6.58 → 6.68, scored 31.5. Week 12: 5.95 → 6.00, scored 8.2. Week 11 (first games back below his season level): 6.99 → 6.92, scored 6.2.
- So the rule moves Bryant the right way and by a third of a point. A weight that moved him by a point and a half (0.50) loses on every other triggered player taken together.

## The form (registered before scoring)

Served this week = served × (1 + w × (r − 1)), on a triggered row only; r = his expected points a game over his last 4 games ÷ over his season (`p_ep_total_fantasy_points_exp_l4` / `_s`, ffopportunity's usage-based expected points), clipped to 0.5–2.0. It needs 4+ games this season (else the window reaches into last season), 3+ games in the window and a season level of 1.0+. After the line, QB-change and return leans; the median and the mean alike; never next week's game or the neutral later-weeks game; the output guard still judges the number before every lean (`median_raw`). The ledger records the factor (`trig`). An untriggered row, or the switch off, is exactly today's number (tested).

Triggers, all from the row's own point-in-time columns (no names):

| Trigger | Rule | Against the owner's wording |
|---|---|---|
| return | back from 2+ missed games, 1–4 games since (`a_ret_missed`, `a_ret_since`) | exact |
| qb | the expected QB differs from the QBs behind his recent numbers by 0.08+ in quality, the last passer is ruled out, or a first start for the team (`blend_model.qb_change`) | close: it also fires on a change this week, before any game with the new QB |
| mate | a key teammate (20%+ targets / 40%+ carries) is out and that much usage already missed the team's last game | close: "long-term" is "already missed a game"; it stays on for as long as he is out, not only 4 games |
| team | 1–4 games with a new team (`om_b_new_ramp`) | exact at WR; **not available at RB and TE** (no games-with-team column on their rows) |
| caller | a play caller with 1–4 games for the team, 2+ fewer than the team has played this season (`t_opc_games`, week) | close (a bye is allowed for; a change after Week 1 with no bye yet is missed) |
| jump | last-4 share ≥ 1.25 × season share, 3+ games in the window (target share at WR/TE; carries + targets a game at RB) | exact |

About half of all rows fire a trigger (mostly "mate"); about 28% have a trigger and a ratio other than 1 and move.

| Pos | Rows | Triggered | Moved | return | qb | mate | team | caller | jump |
|---|---|---|---|---|---|---|---|---|---|
| RB | 7876 | 3687 | 2323 | 690 | 837 | 1781 | 0 | 185 | 1411 |
| WR | 13331 | 6609 | 3756 | 1120 | 1309 | 3092 | 975 | 325 | 2155 |
| TE | 7984 | 3880 | 2103 | 827 | 689 | 1955 | 0 | 186 | 1357 |

## Scores

Base: the served this-week number (origin/blend-train walk-forward `ship` series, d5ba8d2, through the leans as served). Rolling origin 2021–26, identical graded rows, paired, SE clustered by team-game, seasons pooled equally, control exactly 0. The pick uses 2021–25 only; 2026 is out of sample for it.

| Pos | w | Pooled 2021-26 | 2021-25 (the pick) | Seasons won/tied | 2021 .. 2026 % | Moved rows | Moved starters | Top 12 | Top 24 |
|---|---|---|---|---|---|---|---|---|---|
| RB | 0.1 **(picked)** | +0.02% (z +0.7) | +0.01% (z +0.2) | 5/6 | +0.13 -0.06 +0.07 -0.00 -0.10 +0.08 | +0.09% (z +0.8) (n 2323) | +0.15% (z +0.4) (n 299) | +0.02% (z +0.2) | -0.00% (z -0.1) |
| RB | 0.25 | -0.03% (z -0.5) | -0.05% (z -0.5) | 5/6 | +0.23 -0.20 +0.09 -0.05 -0.30 +0.02 | -0.10% (z -0.4) (n 2323) | +0.01% (z +0.0) (n 314) | -0.01% (z -0.1) | -0.12% (z -0.9) |
| RB | 0.5 | -0.37% (z -2.6) | -0.38% (z -2.3) | 2/6 | +0.05 -0.72 -0.10 -0.34 -0.77 -0.34 | -1.27% (z -2.6) (n 2323) | -2.39% (z -1.5) (n 346) | -0.51% (z -1.3) | -0.66% (z -2.4) |
| RB | 0.75 | -0.93% (z -4.4) | -0.94% (z -3.9) | 2/6 | -0.47 -1.50 -0.58 -0.76 -1.39 -0.86 | -3.19% (z -4.4) (n 2323) | -7.04% (z -3.1) (n 378) | -1.72% (z -2.9) | -1.67% (z -4.1) |
| WR | 0.1 **(picked)** | -0.01% (z -0.4) | -0.02% (z -1.2) | 3/6 | -0.00 -0.06 -0.10 +0.09 -0.05 +0.08 | +0.01% (z +0.1) (n 3756) | -0.11% (z -0.7) (n 640) | -0.04% (z -0.8) | -0.04% (z -1.0) |
| WR | 0.25 | -0.05% (z -1.0) | -0.09% (z -1.9) | 3/6 | -0.03 -0.18 -0.28 +0.17 -0.17 +0.18 | -0.09% (z -0.6) (n 3756) | -0.35% (z -0.9) (n 657) | -0.12% (z -0.8) | -0.12% (z -1.2) |
| WR | 0.5 | -0.25% (z -2.9) | -0.34% (z -3.5) | 3/6 | -0.18 -0.46 -0.69 +0.13 -0.52 +0.20 | -0.77% (z -2.5) (n 3756) | -1.20% (z -1.7) (n 704) | -0.66% (z -2.3) | -0.35% (z -1.8) |
| WR | 0.75 | -0.56% (z -4.4) | -0.70% (z -4.9) | 2/6 | -0.46 -0.86 -1.18 -0.08 -0.97 +0.13 | -1.85% (z -4.1) (n 3756) | -3.14% (z -3.0) (n 745) | -1.37% (z -3.1) | -0.90% (z -3.1) |
| TE | 0.1 **(picked)** | -0.01% (z -0.3) | +0.00% (z +0.1) | 5/6 | -0.03 -0.03 +0.08 -0.02 -0.00 -0.05 | -0.03% (z -0.3) (n 2103) | -0.21% (z -0.9) (n 349) | -0.06% (z -0.9) | +0.01% (z +0.2) |
| TE | 0.25 | -0.05% (z -0.9) | -0.03% (z -0.4) | 5/6 | -0.12 -0.07 +0.16 -0.09 -0.02 -0.17 | -0.19% (z -1.0) (n 2103) | -0.60% (z -1.1) (n 366) | -0.16% (z -0.9) | -0.06% (z -0.5) |
| TE | 0.5 | -0.23% (z -2.0) | -0.18% (z -1.4) | 4/6 | -0.34 -0.19 +0.03 -0.30 -0.10 -0.46 | -0.83% (z -2.1) (n 2103) | -2.12% (z -2.0) (n 395) | -0.56% (z -1.7) | -0.30% (z -1.4) |
| TE | 0.75 | -0.53% (z -3.1) | -0.48% (z -2.4) | 2/6 | -0.69 -0.42 -0.32 -0.68 -0.26 -0.79 | -1.87% (z -3.2) (n 2103) | -4.82% (z -3.1) (n 410) | -1.36% (z -2.8) | -0.76% (z -2.4) |

By trigger and event view, at the picked weight (rows the form moved):

| Rows (picked w) | RB | WR | TE |
|---|---|---|---|
| return | +0.17% (z +1.0) (n 431) | -0.04% (z -0.3) (n 696) | -0.09% (z -0.8) (n 469) |
| qb | -0.37% (z -2.0) (n 470) | +0.36% (z +2.6) (n 620) | +0.27% (z +1.5) (n 291) |
| mate | +0.32% (z +2.4) (n 1283) | -0.03% (z -0.4) (n 2192) | -0.01% (z -0.1) (n 1244) |
| team | none | +0.42% (z +1.3) (n 97) | none |
| caller | +0.21% (z +0.7) (n 145) | -0.08% (z -0.4) (n 262) | -0.45% (z -1.7) (n 129) |
| jump | +0.13% (z +0.4) (n 751) | +0.25% (z +1.3) (n 1052) | +0.01% (z +0.1) (n 596) |
| two or more | +0.37% (z +1.4) (n 654) | +0.31% (z +2.0) (n 984) | +0.05% (z +0.3) (n 540) |
| moved up | +0.15% (z +1.0) (n 1405) | +0.07% (z +0.7) (n 2141) | +0.01% (z +0.1) (n 1246) |
| moved down | -0.04% (z -0.4) (n 918) | -0.12% (z -1.6) (n 1615) | -0.11% (z -1.2) (n 857) |
| QB change | -0.22% (z -2.0) (n 837) | +0.19% (z +2.6) (n 1309) | +0.17% (z +1.6) (n 689) |
| a key teammate out | +0.17% (z +1.9) (n 2047) | -0.03% (z -0.5) (n 3584) | -0.02% (z -0.4) (n 2267) |
| returners (om_back) | +0.02% (z +0.3) (n 965) | +0.02% (z +0.6) (n 1777) | -0.03% (z -0.7) (n 1827) |
| a new team (first game) | +0.95% (z +0.0) (n 29) | +0.53% (z +1.4) (n 31) | +0.00% (z +0.0) (n 10) |
| flat reference: every row with a ratio, trigger or not | +0.02% (z +0.6) | -0.03% (z -1.3) | +0.03% (z +1.0) |
| flat reference: untriggered rows only | -0.00% (z -0.0) | -0.02% (z -1.5) | +0.04% (z +1.9) |

- Read across positions, no trigger works everywhere: "qb" helps WR (+0.36%, z 2.6) and TE, and hurts RB (−0.37%, z −2.0); "mate" helps RB (+0.32%, z 2.4) and is level at WR and TE; "jump" and "two or more" lean positive; "caller" is negative at TE. These are 18 looks at one result: hypotheses for a registered follow-up (a per-position trigger set), not findings.
- Leaning up does a little better than leaning down at every position.
- The flat reference agrees with `reports/research_recency_weight.md`: the same lean on every row is level.

The ten 2026 rows that move most, per position:

| Pos | Player | Team | Week | Before | After | Scored | Last-4 / season | Triggers |
|---|---|---|---|---|---|---|---|---|
| RB | Emmett Johnson | KC | 12 | 18.35 | 19.63 | 19.6 | 1.698 | mate, jump |
| RB | Emmett Johnson | KC | 13 | 14.2 | 15.36 | 10.6 | 1.819 | jump |
| RB | Emmett Johnson | KC | 14 | 10.77 | 11.78 | 12.93 | 1.938 | jump |
| RB | Emmett Johnson | KC | 11 | 21.62 | 22.57 | 24.3 | 1.44 | mate, jump |
| RB | Blake Corum | LA | 14 | 12.34 | 13.01 | 13.1 | 1.547 | mate, jump |
| RB | Blake Corum | LA | 13 | 12.31 | 12.85 | 14.0 | 1.443 | mate, jump |
| RB | Braelon Allen | NYJ | 9 | 10.2 | 10.62 | 5.4 | 1.408 | jump |
| RB | Justice Hill | BAL | 12 | 8.25 | 8.67 | 14.5 | 1.501 | jump |
| RB | David Montgomery | HOU | 11 | 10.76 | 10.36 | 15.4 | 0.624 | mate |
| RB | Ameer Abdullah | JAX | 14 | 7.94 | 8.33 | 4.33 | 1.497 | qb, mate, jump |
| WR | Chimere Dike | TEN | 10 | 11.97 | 13.16 | 14.5 | 2.0 | mate, jump |
| WR | Chimere Dike | TEN | 12 | 13.87 | 14.89 | 17.3 | 1.737 | jump |
| WR | Jakobi Meyers | JAX | 14 | 11.7 | 12.32 | 23.8 | 1.528 | mate, jump |
| WR | Ja'Marr Chase | CIN | 10 | 20.98 | 21.53 | 44.1 | 1.262 | jump |
| WR | KaVontae Turpin | DAL | 11 | 9.03 | 9.56 | 19.03 | 1.588 | return |
| WR | Jakobi Meyers | JAX | 13 | 10.95 | 11.39 | 17.3 | 1.405 | mate |
| WR | Josh Cameron | JAX | 14 | 8.71 | 9.15 | 9.9 | 1.505 | mate, jump |
| WR | Myles Price | MIN | 10 | 9.58 | 10.0 | 20.77 | 1.436 | qb, jump |
| WR | Malik Nabers | NYG | 9 | 14.45 | 14.86 | 9.3 | 1.285 | mate |
| WR | KaVontae Turpin | DAL | 12 | 10.22 | 10.62 | 19.03 | 1.387 | return, jump |
| TE | Kyle Pitts | ATL | 9 | 9.24 | 9.72 | 5.3 | 1.512 | jump |
| TE | Kyle Pitts | ATL | 8 | 8.86 | 9.24 | 2.6 | 1.428 | jump |
| TE | Colston Loveland | CHI | 8 | 10.48 | 10.84 | 11.5 | 1.339 | jump |
| TE | Colston Loveland | CHI | 11 | 11.49 | 11.8 | 11.9 | 1.277 | jump |
| TE | Trey McBride | ARI | 12 | 13.76 | 13.46 | 18.7 | 0.781 | mate |
| TE | Trey McBride | ARI | 13 | 13.51 | 13.23 | 13.4 | 0.798 | mate |
| TE | Kyle Pitts | ATL | 10 | 8.32 | 8.59 | 7.0 | 1.322 | jump |
| TE | Isaiah Likely | NYG | 13 | 10.04 | 9.78 | 18.7 | 0.741 | mate |
| TE | Juwan Johnson | NO | 13 | 5.22 | 4.97 | 1.3 | 0.519 | qb |
| TE | Colston Loveland | CHI | 9 | 11.54 | 11.79 | 9.4 | 1.215 | jump |


## Why not heavier, and what "retrain" means here

- The Blend's members already read every stat at the last game, last 4, half-lives 2 and 4, the season, last season and career, and fit the split; the served number already sits about 30% (WR, TE) to 45% (RB) of the way from the season to the last 4 on expected points (`reports/research_recency_weight.md` section 5). On triggered rows the data asks for about 10% more of the gap at most.
- This form needs no retrain: the weight is a constant chosen on the grid, the columns are already on every live row, `FIELDS_VERSION` and the walk-forward tag are unchanged, and the exports on `blend-train` serve as they are. It is live from the first full build after the merge (a fast build made from an older full build's copy has no trigger columns and serves the untriggered number until then).
- The in-model version (trigger × gap products in the median-regression member, `DERIVED_X`) is a real retrain: new tag, L2 walk-forward rebuilt (about 20 minutes WR, 10 TE, 16 RB on earlier rounds), exports refitted, files pushed to `blend-train` after the merge. Not run here; every earlier product of this kind came out level.

## Not done / follow-ups

- Exact event timing ("within his last 4 games") for qb, mate and caller, and the team trigger at RB and TE, need a new feature-store group (new columns, stores rebuilt and pushed).
- Per-position trigger sets (above): one registered primary each.
- Full check after 4 graded weeks (ledger `trig`): drop a position whose 2026 moved rows fall below z −2; TE first.
- Mutations: `scripts/dev/trigrec/mutations.json`, 18 of 18 caught.
