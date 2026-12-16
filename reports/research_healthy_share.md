# Fully healthy games: a healthy player reads only the games he played off the injury report (16 Dec 2026)

**Owner, 16 Dec 2026:** "Yes, start and implement the mcckonkey case. All players should be based on healthy numbers. If
they're playing hurt, when they also did that can be taken into account. But fully healthy people should only use those
values."

Code: `scripts/healthy_share.py` (the label, the switch, the shrinkage), `model.role`, `own_model.History.features`,
`matrix.week_rows`, tests `tests/test_healthy_share.py`. Evaluation: `scripts/dev/healthy2/` (`hshare.py side | walk |
walk2 | case`, `live.py`), results `reports/research_healthy_share.json`, registry
`reports/registry/healthy_share_20261216.json`. Earlier rounds: `reports/research_healthy_segments.md` (7 Dec, segment
inputs added to the Blend model: inert, dropped), `reports/research_mcconkey_douglas.md`.

## Verdict

**Built behind a switch, left off at RB, WR and TE.** The registered primary fails the sound-and-not-harmful path at
every position on the Base model, so nothing is adopted, no `FIELDS_VERSION` bump was made and no Blend store was
rebuilt. **No `blend-train` push is needed.**

| Position | Pooled (2021-26) | Seasons won or tied | 2026 | Targeted rows: healthy now, 2+ played-hurt games | Decision |
|---|---|---|---|---|---|
| RB | -0.03% (z -0.7) | 2 of 6 | +0.00% (z +0.0) | -0.42% (z -1.4, n 391) | off: worse on the rows it targets |
| WR | -0.11% (z -2.8) | 0 of 6 | -0.06% (z -1.0) | -0.09% (z -0.4, n 843) | off: pooled worse beyond noise |
| TE | -0.07% (z -1.5) | 1 of 6 | -0.16% (z -2.0) | -0.07% (z -0.2, n 254) | off: pooled and 2026 worse beyond noise |

The sound path needs pooled, 2026 and targeted-rows z all at -1 or better. The control (the same rows written through
the same path with no change) scores exactly 0 at every position.

- **Why it fails.** A listing is not a limitation. 6-7% of RB/WR/TE games are played while listed (RB 627 of 10,415, WR
  1,156 of 16,492, TE 429 of 8,317 since 2020), and most of them are full games: the average dip is 5-7% of usage
  (`research_healthy_segments.md`), and the large dips are games he left early, which no report before kickoff
  shows. Dropping listed games costs sample and removes real games; the share that is left predicts his next healthy
  game worse, as the 7 Dec check found for the raw share (WR -1.1%, z -2.6).
- **McConkey is the example, the wrong way round.** His played-hurt games are Weeks 2 (12% of targets), 4 (7%) and 11
  (38%, 20.7 points, his best game, listed Questionable with a back injury). His bad low-snap games (Week 1, 49% of
  snaps; Week 6, 12%) were unlisted. With healthy games only, his share for Week 15 loses Week 11 and falls.
- **What would be needed to switch a position on:** `own_model.FIELDS_VERSION` 17, `data/training/rows_*.json.gz`
  repacked (the matrix fields move), the Blend's stores rebuilt and retrained (about 20 legacy columns a position
  change, below), merged to main first, then the stores pushed to `blend-train`. None of it was done.

## 1. The definition (one, point-in-time; `healthy_share.py`)

- **Played hurt:** a game he played while that week's injury report listed him with a game status (Questionable,
  Doubtful; a "Note" is none), or with a limited or did-not-practise line whose reason is an injury. A rest or personal
  line is healthy (`status.non_injury`); so is a full-practice line with no status. nflverse's file is each week's final
  report, published before the kickoff. A listing after the game (next week's report) never labels the game.
- **Listed now:** the same reading of this week's line; live, with Sleeper's status merged, as the row has it
  (`matrix.week_rows`, `build_board`).
- **Healthy now:** his usage reads his fully healthy games; played-hurt games leave the base.
  - `model.role`: target share and carry share are computed again over the fully healthy games and shrunk toward the
    every-game value, (n x healthy + 2 x all) / (n + 2), n his fully healthy games (`SHRINK_K` 2). The role window
    (expected points `xfp`, red zone `rz`/`gl`, snap share `snap4`, recent points, and the efficiency windows) moves to
    the healthy games with 2 or more of them (`MIN_WINDOW`); last season's fill skips last season's played-hurt games.
  - `own_model.History.features`: the usage behind `om_tsh`, `om_csh` and the expected targets, carries and points built
    on them is read over the fully healthy games of the same window (WR the last 6, RB and TE the last 16 weighted),
    with the same shrinkage.
- **Listed now:** every game, as today, his healthy and played-hurt games together.
- **Switch:** `data/healthy_switch.json`, per position, all off. Off is byte-for-byte today's rows. Checked: `matrix.week_rows`
  for 2025 Week 9 and 2026 Week 13 (992 rows) is identical under main's `model.py`, `own_model.py` and `matrix.py` and
  under this branch's with the switch off. Gate: 109 offline modules, 3,130 tests, numpy hidden, pass; five
  deliberate breaks (a later listing read, no shrinkage, a rest line counted, listed-now ignored, the switch ignored)
  each fail `tests/test_healthy_share.py`.

## 2. Registry (written before scoring)

Idea `healthy_share`. Rolling origin 2021-26 on the Base model (`own_model_eval.walk`), identical rows, paired, SE
clustered by team-game, seasons equally weighted. Rows: every week 2020-26 rebuilt from raw twice by
`matrix.week_rows`, switch off and on; each changed field is moved on the graded row by (on - off).

| Variant | Role | What it is |
|---|---|---|
| `healthy_k2` | **primary** | the definition above, `model.role` and `own_model` usage together |
| `usage_only` | diagnostic | only own_model's usage (the `om_*` fields) |
| `window_only` | diagnostic | only `model.role` (the matrix fields) |
| `control` | diagnostic | no change through the same path: must score 0 |
| `healthy_k2_matched` | diagnostic, registered after the primary's result | the primary with a field moved only where the packed row matches the rebuilt off value (a check on the join) |
| `hurt_now` | diagnostic, registered after the primary's result | the owner's second clause: a player listed hurt now reads own_model's usage over his played-hurt games (shrunk by 2 games); everyone else every game |

Targeted rows (registered): not listed now with 2+ played-hurt games this season. McConkey-like: not listed now, 1+
played-hurt game and a share (targets WR/TE, carries RB) 2+ points higher with the healthy reading.

## 3. Results (Base model)

42,164 RB/WR/TE rows; 30,572 have a changed field (a teammate's change moves every share on the team); the packed
row matches the rebuilt off value on 96.7% of them for `vol` and 99.5% for `om_tsh`.

### By season (% of MAE, + = better)

| Variant | Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled |
|---|---|---|---|---|---|---|---|---|
| `healthy_k2` | RB | +0.12 | -0.13 | -0.03 | -0.11 | -0.04 | +0.00 | -0.03% (z -0.7) |
| | WR | -0.13 | -0.23 | -0.23 | -0.02 | -0.02 | -0.06 | -0.11% (z -2.8) |
| | TE | -0.15 | -0.05 | -0.06 | +0.14 | -0.12 | -0.16 | -0.07% (z -1.5) |
| `usage_only` | RB | +0.10 | -0.06 | -0.05 | +0.03 | -0.13 | -0.01 | -0.02% (z -0.6) |
| | WR | -0.08 | -0.16 | -0.22 | +0.01 | +0.08 | -0.09 | -0.08% (z -2.3) |
| | TE | -0.02 | -0.01 | -0.03 | +0.01 | -0.13 | -0.09 | -0.05% (z -1.8) |
| `window_only` | RB | -0.02 | -0.10 | -0.02 | -0.05 | -0.04 | -0.03 | -0.04% (z -1.1) |
| | WR | -0.04 | -0.05 | -0.01 | -0.02 | -0.11 | +0.03 | -0.03% (z -1.3) |
| | TE | -0.13 | -0.03 | -0.04 | +0.13 | +0.01 | -0.07 | -0.02% (z -0.5) |
| `healthy_k2_matched` | RB | +0.12 | -0.13 | -0.03 | -0.11 | -0.05 | +0.00 | -0.03% (z -0.7) |
| | WR | -0.13 | -0.15 | -0.06 | -0.02 | -0.02 | -0.05 | -0.07% (z -2.2) |
| | TE | -0.15 | -0.05 | -0.06 | +0.14 | -0.12 | -0.16 | -0.07% (z -1.4) |
| `hurt_now` | RB | -0.07 | +0.04 | -0.14 | +0.02 | +0.05 | +0.02 | -0.01% (z -0.5) |
| | WR | +0.02 | -0.03 | +0.03 | +0.06 | -0.00 | -0.02 | +0.01% (z +0.7) |
| | TE | +0.03 | +0.00 | +0.03 | +0.01 | -0.01 | +0.00 | +0.01% (z +1.3) |

Both halves of the primary lose on their own; neither is the cause alone.

### The primary on its subsets

| Rows | RB | WR | TE |
|---|---|---|---|
| **targeted: healthy now, 2+ played-hurt games** | -0.42% (z -1.4, n 391) | -0.09% (z -0.4, n 843) | -0.07% (z -0.2, n 254) |
| healthy now, 1+ played-hurt game | -0.24% (z -1.6, n 1,314) | -0.25% (z -1.8, n 2,445) | -0.22% (z -1.3, n 930) |
| McConkey-like: share up 2+ points | +0.21% (z +0.4, n 110) | -0.88% (z -1.0, n 77) | -1.95% (z -0.5, n 9) |
| share down 2+ points | +0.68% (z +0.8, n 75) | -0.78% (z -1.1, n 62) | -2.32% (z -1.3, n 11) |
| listed now, 1+ played-hurt game | -0.05% (z -0.4, n 254) | -0.14% (z -1.0, n 457) | -0.24% (z -1.0, n 119) |
| any input changed | -0.06% (z -1.2, n 4,826) | -0.14% (z -2.5, n 7,975) | -0.09% (z -1.4, n 3,685) |
| starters (level 10+) | -0.01% (z -0.2, n 3,670) | -0.18% (z -2.6, n 4,787) | -0.06% (z -0.6, n 1,222) |
| targeted starters | -0.38% (z -1.1, n 281) | -0.23% (z -0.9, n 478) | -0.15% (z -0.3, n 100) |
| event: QB change | -0.06% (z -0.3) | +0.19% (z +1.4) | -0.43% (z -1.8) |
| event: a key teammate out | -0.06% (z -0.7) | -0.18% (z -2.6) | -0.13% (z -1.3) |
| event: returners | -0.22% (z -1.4) | -0.11% (z -0.8) | -0.09% (z -0.6) |
| event: a new team | -0.06% (z -0.3) | -0.01% (z -0.1) | +0.06% (z +0.2) |

The player-season view (top and bottom 10% of residuals) is unchanged to the second decimal at every position
(for example WR top 10% late residual 5.87 old, 5.89 new).

Size of the moves (Base model, points): RB mean 0.10 (99th percentile 0.65; 130 rows over 0.5), WR 0.11 (0.72; 259),
TE 0.07 (0.58; 78). The largest single move is one WR row at 10.1 points; the matched-rows check (`healthy_k2_matched`), which moves a
field only where the packed row matches the rebuilt one, gives the same verdict.

### The owner's second clause (`hurt_now`, a diagnostic)

A player listed now reading his played-hurt games' usage is level overall and fails where it acts or in 2026:

| Rows | RB | WR | TE |
|---|---|---|---|
| pooled | -0.01% (z -0.5) | +0.01% (z +0.7) | +0.01% (z +1.3) |
| 2026 | +0.02% (z +0.6) | -0.02% (z -1.4) | +0.00% (z +0.1) |
| listed now, 1+ played-hurt game | -0.82% (z -2.9, n 254) | +0.20% (z +1.0, n 457) | -0.06% (z -0.2, n 119) |

RB is clearly worse on its own rows; WR gains on its rows but loses 2026 (z -1.4); TE is level. Not a candidate as it
stands. Today's reading (a listed player reads every game) stays.

## 4. The Blend model (RB, WR, TE served)

The Blend reads the same columns from the champion-parity ("legacy") group of the feature store, so the switch changes
its inputs too. Columns that change with the switch and are read by a member:

| Pos | Members | Changed columns read |
|---|---|---|
| RB | L2, L3 (23), M1 (19), H5 (15), champion (22) | `vol`, `xfp`, `recent`, `rz`, `gl`, `snap4`, `snap_x_imp`, `opp_x_imp`, `vacated`, `yac`, `broken`, `drops`, `om_csh_c`, `om_tsh_c`, `om_xcar_cq`, `om_xtgt_cq`, `om_xpts_cq`, `om_xpts_imp_cq`, `om_opp_x_imp`, `om_lead`, `qb_good_delta`, `qb_up`, `om_qbdown` |
| WR | L2 (19), M1 (16), champion (19) | the same matrix fields, `om_tsh_c`, `om_xtgt_cq`, `om_xpts_cq`, `om_xpts_imp_cq`, `om_opp_x_imp`, `om_lead`, `qb_good_delta` |
| TE | L2 (19), M1 (10), champion (19) | the same matrix fields, `om_tsh`, `om_xtgt_q`, `om_xpts_q`, `om_xpts_imp_q`, `om_opp_x_imp`, `om_lead`, `qb_good_delta` |

No new column is needed: the existing ones change meaning, which is why a flip needs the version bump and a rebuild
(training refuses stores of another `FIELDS_VERSION`).

**The served number was not evaluated rolling-origin.** That needs the full store rebuild (feature store, labels,
champion walk, matrices, walk-forward files, about the size of the red-zone rebuild of 15 Dec), and the brief allows
it only for a candidate: the Base model, which is the Blend's champion member, its fallback, the line lean's other
half and the source of every changed column, fails at all three positions. The 7 Dec round already measured the
Blend's response to healthy-segment inputs as inert to negative. No store was built, locally or otherwise.

## 5. McConkey, Week 15 (live, 16 Dec 2026)

His 2026 games (targets, team targets, snap share, the report line before the game):

| Week | Targets | Share | Points | Snaps | Report | Label |
|---|---|---|---|---|---|---|
| 1 | 7 of 27 | 26% | 19.2 | 49% | not listed | healthy |
| 2 | 3 of 26 | 12% | 6.5 | 46% | Questionable, limited (rib) | played hurt |
| 3 | 5 of 29 | 17% | 10.6 | 88% | full practice (rib) | healthy |
| 4 | 2 of 30 | 7% | 0.0 | 34% | Questionable, limited (foot) | played hurt |
| 6 | 1 of 36 | 3% | 2.7 | 12% | full practice (foot) | healthy |
| 8 | 6 of 30 | 20% | 13.6 | 90% | full practice (concussion) | healthy |
| 11 | 8 of 21 | 38% | 20.7 | 78% | Questionable, limited (back) | played hurt |
| 12 | 6 of 30 | 20% | 5.8 | 77% | not listed | healthy |
| 13 | 9 of 27 | 33% | 17.2 | 78% | not listed | healthy |
| 14 | 7 of 25 | 28% | 18.0 | 78% | not listed | healthy |

Two full owner-board builds for Week 15 minutes apart (16 Dec 2026, 02:36 and 03:00 SAST; `scripts/dev/healthy2/live.py`),
the switch forced off, then on at all three positions. The "on" build scores the Blend's current exports on the changed
columns, so it shows what a flip without a retrain would serve: an indication, not the adopted number. No guard fell
back in either build.

| Ladd McConkey, Week 15 v SF | Off (served today) | On |
|---|---|---|
| Our number (median) | **11.4** | **11.4** |
| Mean | 12.4 | 12.3 |
| Volume model: weighted target share | 26.6% | 24.9% |
| Last-4 window share | 29.9% | 25.3% |
| Expected targets | 8.9 | 8.4 |
| Sleeper (benchmark) | 14.2 | 14.2 |

(The brief quoted 11.1 / 12.2 / 13.8 from an earlier build; today's off build reads 11.4 / 12.4 / 14.2.)

The healthy reading does not raise him: his window loses Week 11 (38%, played hurt) and reaches back to Week 8
(20%), so his share falls 1.7 points; the Blend's number is unchanged to the decimal. What keeps him under Sleeper is
not the played-hurt games.

Other movers that week (455 RB/WR/TE rows; 36 move 0.1+, one moves 0.5+):

| Player | Off | On |
|---|---|---|
| Marquez Valdes-Scantling (WR, DAL) | 9.6 | 10.6 |
| Savion Williams (WR, GB) | 6.5 | 6.9 |
| Rico Dowdle (RB, PIT) | 6.1 | 6.5 |
| Dalton Kincaid (TE, BUF) | 8.9 | 9.2 |
| Chris Brooks (RB, GB) | 4.1 | 4.4 |
| Brock Bowers (TE, LV) | 13.1 | 13.3 |
| RJ Harvey (RB, DEN) | 11.6 | 11.2 |
| Will Shipley (RB, PHI) | 3.9 | 3.6 |

## 6. Tried and dropped

- `healthy_k2` (primary), `usage_only`, `window_only`: fail the sound path (section 3).
- `hurt_now`: RB worse on its rows (z -2.9), WR 2026 z -1.4.
- Not repeated from 7 Dec: healthy-segment gap inputs in the Blend's median-regression member (H1-H6), the snap-load
  segment (H7), dropping or half-weighting played-hurt games in the share (`research_blend_lines.md` §8).
- Not tested here: other shrinkage strengths (one variant per idea), a body-part split (RB knee/ankle/foot is where
  the dip is), a "listed and low snaps" label. They are the backlog's next candidates (`BACKLOG.md` §3).

## 7. What switching on needs (not done)

1. A registered variant that passes on the Base model, then a full check (rows rebuilt from raw, every view, a live
   replay).
2. `own_model.FIELDS_VERSION` 17; `data/training/rows_2020..2025.json.gz` repacked from rows rebuilt with the switch on.
3. The Blend's stores rebuilt on a local branch on top of `origin/blend-train` (feature store, labels, champion walk,
   matrices, walk-forward files, exports), the served number evaluated rolling-origin against main's.
4. Merge to main first, then push the stores to `blend-train` (main's code would otherwise extend a newer file).
5. `data/healthy_switch.json` on for the positions that pass; `CLAUDE.md` updated.
