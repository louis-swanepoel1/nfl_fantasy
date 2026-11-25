# Rolling-origin protocol (2021–2026)

The owner asked why success was judged on last season only. It no longer is. The rules are in
`scripts/protocol.py` and the numbers in `reports/protocol.json`.

These are the final numbers. They were run on rows rebuilt and repacked with today's code (rank rule, noise
weights, the WR/TE season blend, QB availability, the new QB projection). The role factors recomputed from
nflverse match the stored rows on every skill row: 0% differ by more than 0.05.

## Protocol
- **Rolling origin.** Every season Y from 2021 to 2026 is predicted walk-forward: each week comes from a model
  fitted only on earlier weeks. Factors and designs for Y are chosen only on seasons before Y. 2020 is a warm-up
  season: walked forward it has no earlier season to learn from, so it is used only to choose for 2021.
  2026 (Weeks 2–11) is never used to choose its own design.
- **Selection** (`protocol.choose`). For each position, the design is the one with the lowest MAE pooled over the
  selection seasons (equal weights per season). It must also not be beaten in a majority of them, where beaten
  means another candidate is more accurate by more than 1 SE (paired, clustered by team-game).
  - Factors (`protocol.keep_factor`): a factor is kept when leaving it out costs at least 0.002 pooled and leaving
    it out does not help in a majority of seasons.
  - Sleeper-only designs (`raw_sleeper`, `sleeper`) are scored as the benchmark but never chosen.
- **Adoption** (`protocol.adopt`) applies to any change: a design switch, a factor, a role rule or a challenger.
  The change must win pooled over 2021–2026 by more than 2 SE and by at least 0.5% of MAE. It must win or tie
  (within 1 SE) in at least 4 of the 6 seasons. It must not be worse on 2026.
- **Pooling.** Equal season weights were scored rolling-origin against the data-policy weights (each past season
  0.7 of the next). They chose differently only at RB, where the policy weights were worse. Equal weights are kept.
- **Engine.** This uses `calibrate.py`'s vectorised harness. It reproduces `matrix.Models.predict` exactly for
  every design, including the own designs' median calibration and the QB backup hook (`qb_proj.own_value`).
  A parity test checks it.

## Design per position (live, chosen on 2021–2025)
QB **all** (was `own`; the switch was adopted in the first run: +1.9%, 6/6 seasons), RB helped, WR all, TE split,
K all, DEF own. After the repack `own` at QB is close behind `all`: pooled MAE 7.896 vs 7.872.

Live helped set: skill sleeper, vacated, xfp; QB sleeper, qb_own; K sleeper, cold; DEF sleeper, wind.

## Our projection vs Sleeper's, rolling origin
Gain over Sleeper's projection as is, as % of MAE (+ = we're better). Each season uses the design the protocol
chose for it before it started.

| Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled (z) |
|---|---|---|---|---|---|---|---|
| QB | +2.5 | +2.3 | −2.2 | −2.2 | −0.5 | −0.8 | −0.11 (−0.2) |
| RB | −0.3 | −2.0 | −1.5 | −0.9 | +0.8 | +1.4 | −0.37 (−1.6) |
| WR | +4.0 | −1.9 | +0.1 | −0.4 | +2.2 | +2.6 | +1.16 (3.8) |
| TE | +4.1 | +1.8 | −4.6 | −0.9 | +0.5 | +0.6 | +0.35 (0.7) |
| K | +0.6 | +0.8 | −0.8 | +1.9 | +2.1 | −1.1 | +0.58 (1.3) |
| DEF | +2.7 | +4.3 | +1.5 | +0.5 | +2.7 | +2.6 | +2.39 (4.1) |
| All | +2.6 | −0.1 | −1.1 | −0.6 | +1.3 | +1.3 | +0.61 (3.3) |

- Over six seasons, only WR and DEF are reliably better than Sleeper. The other positions are level within noise.
- Our own projection, with no Sleeper input, is −1.1% pooled (z −3.5). It is worst at RB (−6.9%) and best at
  DEF (+2.5%). At QB it is +0.9%.
- Rolling origin against choosing on last season alone: +0.20% pooled (z 2.8). It is better at RB (+0.48%),
  WR and K, and level elsewhere. The choices are also stable: identical for 2024–26 except QB in 2026, while
  last-season-only changed two to four positions every year.

## Challengers (multi-season gate)
- All challengers of the live champions were scored rolling-origin over 2021–2026. None clears the adoption rule.
- Closest: DEF `own+elim_late` (+0.31%, z 1.6, 6/6), RB `helped+form` (+0.04%) and TE `split+form` (+0.05%).
- `challengers.py` promotes only a challenger whose verdict in `protocol.json` passes. The weekly loop stays
  season-so-far, because that is what can see a change in this season's game, and the verdict acts as a gate.

## Role tests (rolling origin, every skill row 2021–2026)
Each variant recomputes the role-window factors the way `matrix.week_rows` does: vol, xfp, recent, opp_x_imp,
snap4 and snap_x_imp. The control (the champion refitted from scratch) scores exactly 0 ± 0. Gains are % of MAE
against the live settings (NOISE_WEIGHT 0.5, RANK_RATIO 0.9, SEASON_SHARE_BLEND 0.75 for WR/TE).

| Change | Live designs (skill) | `own` design |
|---|---|---|
| NOISE_WEIGHT 0 / 0.25 / 1 | −0.01 / +0.00 / −0.00 (all \|z\| < 1.2) | RB 0: **+0.55 (z 2.5, 6/6, adopt)**; WR 0: −0.47 (z −3.0) |
| RANK_RATIO 0 | +0.00 (z 0.4) | +0.01 |
| WR/TE season blend 0 / 0.5 / 1 (live 0.75) | +0.00 / +0.00 / −0.00 | WR 0: −0.19 (z −2.1); 0.5 and 1 level |
| RB season blend 0.25–1 (carries and targets) | −0.00 at RB (\|z\| < 0.2) | RB +0.03 to +0.09 (z < 0.8) |
| Season-to-date role, blends, half-lives 2/4/8 | −0.04 to +0.01; RB +std −0.70 (z −4.2) | best +0.11 (2-game half-life, z 1.7) |
| Returner: back + games missed | +0.03 (z 2.2) | +0.38 (z 6.9, 6/6), under the 0.5% floor |
| Returner: back × Sleeper | +0.02 | +0.49; puts Sleeper into our own design, so not admissible |

- **Keep** NOISE_WEIGHT 0.5, RANK_RATIO 0.9 and SEASON_SHARE_BLEND 0.75 (WR/TE only). Under the live designs
  nothing is measurable.
- The one adoptable change is position-specific and only for the own designs: RB NOISE_WEIGHT 0.
- **Split backfields.** A season-to-date carry share doesn't help an RB projection that already has Sleeper's
  number, and under the own design it helps less than 0.1%. RB blend: no change.
- **Returners.** There are 1,696 graded returner rows. The under-rating found earlier (−1.35) is gone: our bias
  on returners is −0.26 (slightly too high) and Sleeper's is +0.26.
- **Croskey-Merritt, 2026 Week 11** (scored 15.7): board 7.94, Sleeper 7.77, season-to-date 8.02, returner
  factors 7.42–7.81. His pre-injury role didn't show a 50% carry share; none of these inputs could see it.

## Not adopted, listed so they aren't re-tried blindly
- Season-to-date and blended role shares, recency half-lives of 2, 4 and 8 games, and the RB season blend.
- Returner flags and games missed, alone or crossed with volume, under the champion.
- Data-policy pooling.
- Every listed challenger.
