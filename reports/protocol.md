# Rolling-origin protocol (2021–2026)

The owner asked why success was judged on last season only. It no longer is. The rules are all in
`scripts/protocol.py`; the numbers below are in `reports/protocol.json`.

## Protocol
- **Rolling origin.** Every season Y from 2021 to 2026 is predicted walk-forward: each week comes from a model
  fitted only on earlier weeks. Factors and designs for Y are chosen only on seasons before Y. 2020 is a warm-up
  season: walked forward, it has no earlier season to learn from, so it is used only to choose for 2021.
  2026 (Weeks 2–11) is scored the same way and is never used to choose its own design.
- **Selection** (`protocol.choose`). For each position, the design is the one with the lowest MAE pooled over the
  selection seasons (each season weighted equally). It must also not be beaten in a majority of those seasons,
  where beaten means another candidate is more accurate by more than 1 SE (paired, clustered by team-game).
  Factors (`protocol.keep_factor`): a factor is kept when leaving it out costs at least 0.002 pooled and leaving
  it out does not help in a majority of seasons. Sleeper-only designs (`raw_sleeper`, `sleeper`) are scored as
  the benchmark but never chosen.
- **Adoption** (`protocol.adopt`) applies to any change: a design switch, a factor, a role rule or a challenger.
  The change must win pooled over 2021–2026 by more than 2 SE and by at least 0.5% of MAE. It must win or tie
  (within 1 SE) in at least 4 of the 6 seasons. It must not be worse on 2026.
- **Pooling.** Equal season weights against the data-policy weights (each past season 0.7 of the next), both
  scored rolling-origin. They chose differently only at RB, where the policy weights were worse: −0.11% at RB,
  z −2.1, 2023–25. Equal weights are kept.
- **Engine.** This uses `calibrate.py`'s vectorised harness. It now reproduces `matrix.Models.predict` exactly
  for every design, including the own designs' median calibration and the QB backup hook (`qb_proj.own_value`),
  and a parity test checks it (`tests/test_calibrate.py`).

## Design per position (live, chosen on 2021–2025)
| Pos | Was | Now | Note |
|---|---|---|---|
| QB | own | **all** | Adopted: +1.9% pooled (z 4.5), wins or ties 6/6, 2026 +2.9%. `own` (with the backup hook, on the packed `qb_own`) is beaten in 4 of 5 selection seasons. |
| RB | helped | helped | The new helped set is sleeper, vacated, xfp. |
| WR | all | all | |
| TE | split | split | |
| K | all | all | |
| DEF | own | own | |

Live helped set: skill sleeper, vacated, xfp; QB sleeper, qb_start; K sleeper, cold; DEF sleeper, wind.

## Our projection vs Sleeper's, rolling origin
Gain over Sleeper's projection as is, as % of MAE (+ = we're better). Each season uses the design the protocol
chose for it before it started.

| Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled (z) |
|---|---|---|---|---|---|---|---|
| QB | +2.3 | +3.9 | −2.4 | −2.2 | −1.0 | −1.3 | −0.05 (−0.1) |
| RB | +0.5 | −1.7 | −1.9 | −0.9 | +0.8 | +1.1 | −0.27 (−1.2) |
| WR | +4.0 | −2.9 | +0.1 | −0.6 | +2.2 | +2.4 | +0.91 (3.0) |
| TE | +4.4 | +0.9 | −6.1 | −0.2 | +0.4 | +1.3 | +0.25 (0.5) |
| K | +0.6 | +0.8 | −0.8 | +1.9 | +2.1 | −1.1 | +0.58 (1.3) |
| DEF | +2.7 | +4.3 | +1.5 | +0.5 | +2.7 | +2.6 | +2.39 (4.1) |
| All | +2.8 | −0.3 | −1.4 | −0.6 | +1.2 | +1.3 | +0.55 (2.9) |

- Over six seasons, only DEF and WR are reliably better than Sleeper. QB, RB, TE and K are level within noise.
  2023 was a bad season at every position except DEF.
- Our own projection, with no Sleeper input, is behind Sleeper pooled (−1.6%, z −5.0). The gap is largest at RB
  (−7.1%) and smallest at TE (+0.8%) and DEF (+2.5%).
- Rolling origin against choosing on last season alone: +0.13% pooled (z 1.8), which is not significant. It is
  better at RB, WR and K and worse at TE (2023: last-season-only picked `split`, the protocol picked `own_split`).
  The gain is stability, not accuracy: the protocol's choices hardly change from 2024 to 2026, while
  last-season-only changed two to four positions every year from 2022 to 2025.

## Challengers (multi-season gate)
- All 34 challengers of the live champions were scored rolling-origin over 2021–2026. None clears the adoption
  rule.
- Closest: DEF `own+elim_late` (+0.3%, 6/6 seasons, z 1.6) and RB `helped+form` (+0.03%).
- `challengers.py` now promotes only a challenger whose verdict in `protocol.json` passes. The weekly loop stays
  season-so-far, because that is what can see a change in this season's game, and the verdict acts as a gate.

## Role tests (rolling origin, every skill row 2021–2026)
Each variant recomputes the role-window factors the way `matrix.week_rows` builds them: vol, xfp, recent,
opp_x_imp, snap4 and snap_x_imp. The control (the champion refitted) scores exactly 0 ± 0 in every season.
Gains below are % of MAE against the live rule (NOISE_WEIGHT 0.5, RANK_RATIO 0.9).

**Rule 3 settings.**
- Under the live designs, no setting moves accuracy by more than 0.1%. WR with NOISE_WEIGHT 0 is −0.09%
  (z −2.3); RB with NOISE_WEIGHT 0 is +0.03%.
- RANK_RATIO 0 vs 0.9 is indistinguishable everywhere (|Δ| < 0.05%).
- Under the `own` design, RB with NOISE_WEIGHT 0 clears the adoption rule: +1.2%, z 4.8, 6/6 seasons. WR goes
  the other way: −0.36% with NOISE_WEIGHT 0, and 0.5 and 1.0 are tied.
- Against the old rule (0, 0), the live rule is +0.02% for skill players (z 0.6). That is no measurable change.

**Split backfields: season-to-date shares.**
- Nothing clears the bar.
- Under the live designs everything is within ±0.1%, and RB is slightly worse with season shares. Season-to-date
  alone is −0.05% (z −1.9). Adding the season-to-date factors beside the last-4 ones is −0.9% (z −5.1).
- Under `own`, a 2-game half-life over the whole season is +0.27% for skill players (z 4.1, 6/6) and +0.43% at
  RB (z 3.5). Both are consistent but under the 0.5% floor.
- Sleeper's projection already carries a back's season-long role.

**Players back from an absence.**
- There are 1,673 graded returner rows in 2021–26.
- The under-rating found earlier (−1.35) is gone in today's rows. The champion's bias on returners is −0.22
  (we rate them slightly too high) and Sleeper's is +0.24.
- Returner factors gain at most +0.02% under the live designs.
- Under `own`, "back + games missed" is +0.41% for skill players (z 7.3, 6/6), still under 0.5%. "Back ×
  Sleeper" clears the rule (+0.53%, z 9.1), but it puts Sleeper's number into our own design, so it isn't
  admissible there. "All four" is +1.4% at RB but worse on 2026.
- Croskey-Merritt, 2026 Week 11 (scored 15.7): board 7.94, Sleeper 7.77, season-to-date 8.01, with returner
  factors 7.42–7.80.
  - His healthy pre-injury role (about 7.5 points of volume) was not a 50% carry share. None of these inputs
    could see it: it was a role change on his return.

## Not adopted, listed so they aren't re-tried blindly
- Season-to-date and blended role shares, and recency half-lives of 2, 4 and 8 games.
- Returner flags and games missed, alone or crossed with volume, under the champion.
- Data-policy pooling.
- Every listed challenger.
