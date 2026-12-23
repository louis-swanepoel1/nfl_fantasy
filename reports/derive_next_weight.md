# Deriving `NEXT_WEIGHT` (later weeks for RB, WR and TE)

23 Dec 2026. Protocol: `reports/derivation_protocol.md`. Scripts: `scripts/dev/nextw/` (`register.py`, `derive.py`,
`derive2.py`). Numbers: `reports/derive_next_weight.json`, `reports/derive_next_weight_cells.json`. Registry:
`reports/registry/derive_next_weight.jsonl`.

A later week = `NEXT_WEIGHT` × next week's value + (1 − `NEXT_WEIGHT`) × a neutral game's value, held flat.
Today's 0.5 was the middle of three tried values.

## Verdict

- **One weight for all three positions: 0.50 is the data's own answer.** The pooled optimum on a 0.05 grid is
  exactly 0.50 (68% interval 0.40–0.55, 95% 0.30–0.65); the curve is flat from 0.30 to 0.60. The registered primary
  (walk-forward plateau centre) scored −0.01% (z −1.2) against 0.5 and is not adopted.
- **TE is different, and the protocol's cell rule gives it its own weight.** TE's optimum is 0.0 (plateau −0.20 to
  0.40, centre 0.10), over 4 SE from the pooled one (z −4.4 to −4.5 on two bootstrap runs). RB and WR then share 0.625. Walk-forward, this rule scores +0.00%
  (z 0.3), 2026 z +1.8, starters z +0.5: it passes the sound path. Expected realised gain: about 0.
- **Wired behind `later_weeks.DERIVED_NEXT`, OFF** (`DERIVED_WEIGHTS` RB 0.625, WR 0.625, TE 0.10). Two cautions
  before switching on: the frame is own_model's values, not the Blend's that the board serves, and the TE split was
  registered after round 1 showed it.

## The frame

- **Source:** `scripts/research_later_weeks.py` `build()`, re-run today from raw; rows in
  `.cache/research_later_weeks_rows.json.gz` (git-ignored; about 2 minutes to rebuild).
- **Point-in-time:** for every origin week, own_model is fitted on rows before it, as the walk-forward does.
  - Next week's value: that model on next week's game with its real lines (what `ctx.next_values` does). On his
    bye next week the level stands in (5,757 rows, 9.5%), as `later_value` does live.
  - Neutral value: the same model on `later_weeks.neutral_row` of the origin row.
  - Actual: league-scoring points in the weeks he played for the same team.
- **own_model, not the Blend.** Running the Blend for every origin needs the walk-forward stores another job is
  rebuilding, so the frame uses own_model's served value. The board serves the Blend's next and neutral numbers
  at RB, WR and TE.
- **Size:** 60,517 graded player-weeks (weeks w+2 to w+5), 21,752 player-origins, 2,343 player-seasons, 192
  team-seasons.

| Split | Rows |
|---|---|
| RB / WR / TE | 17,734 / 29,199 / 13,584 |
| w+2 / w+3 / w+4 / w+5 | 17,590 / 15,784 / 14,297 / 12,846 |
| Starters (top 24 RB/WR, top 12 TE by served value at the origin) / rest | 13,696 / 46,821 |
| 2021 / 22 / 23 / 24 / 25 / 26 | 11,037 / 10,841 / 10,991 / 10,655 / 10,894 / 6,099 |

- 2026 covers origins 2–10 (target weeks to 12): the cached 2026 stats end there.
- Starters are ranked among the players the frame has at that origin.
- Missed games are not in the frame; `delivery.py` prices them separately.

## Three readings of one weight

| Reading | Value |
|---|---|
| Nested walk-forward pick (2021–25 chooses for 2026) | 0.45 |
| Pooled optimum, weekly MAE | 0.50 (68% 0.40–0.55; 95% 0.30–0.65; 400 team-season draws) |
| Plateau (within 1 SE of the best) and its centre | 0.30–0.60, centre 0.45 |
| Today (control) | 0.50 |

Earlier seasons picked 0.625, 0.60, 0.525, 0.525, then 0.45.

**The pooled curve** (gain against 0.5 as % of MAE, + is better; z clustered by team-game). The grid ran from −0.20
to 1.20 so that both edges fall.

| Weight | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.45 | 0.5 | 0.55 | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Weekly MAE | −0.088 | −0.056 | −0.031 | −0.013 | −0.002 | −0.000 | 0 | −0.002 | −0.006 | −0.021 | −0.046 | −0.080 | −0.121 |
| z | −2.6 | −2.0 | −1.5 | −1.0 | −0.3 | −0.1 | | −0.6 | −0.9 | −1.6 | −2.3 | −3.0 | −3.7 |
| ROS-sum MAE | −0.330 | −0.232 | −0.150 | −0.083 | −0.034 | −0.014 | 0 | +0.010 | +0.016 | +0.009 | −0.019 | −0.068 | −0.140 |
| z | −3.0 | −2.7 | −2.3 | −2.0 | −1.6 | −1.3 | | +0.9 | +0.7 | +0.2 | −0.3 | −0.8 | −1.4 |
| Pick-right (points of hit rate) | −0.68 | −0.52 | −0.32 | −0.14 | −0.11 | −0.05 | 0 | +0.06 | +0.05 | +0.08 | +0.06 | −0.02 | −0.00 |
| z | −3.3 | −2.8 | −2.1 | −1.0 | −1.1 | −0.8 | | +1.0 | +0.6 | +0.6 | +0.4 | −0.1 | −0.0 |

- **ROS sum:** per player-origin, the sum of his graded weeks against the sum of the values (MAE 9.70 points at
  0.5; clustered by team-season). Best 0.60, plateau 0.45–0.80.
- **Pick-right:** 73,246 pairs at the same origin and position whose values at 0.5 are within 10%; a hit when the
  higher value had more points per graded week. 52.37% at 0.5; best 0.75 (+0.09 points, z 0.6).
- Both extremes lose clearly: all neutral (0.0) by z −2.6 and all next week (1.0) by z −3.7 on weekly MAE.

## Cells (weekly MAE)

| Cell | Rows | Optimum | Plateau | Centre | Gain at optimum vs 0.5 | Optimum − pooled (SE) | Interaction z |
|---|---|---|---|---|---|---|---|
| All | 60,517 | 0.50 | 0.30–0.60 | 0.45 | 0 | | |
| RB | 17,734 | 0.55 | 0.30–0.75 | 0.525 | +0.001% (z 0.2) | +0.05 (0.10) | 0.5 |
| WR | 29,199 | 0.70 | 0.50–0.85 | 0.675 | +0.012% (z 0.8) | +0.20 (0.10) | 1.9 |
| **TE** | 13,584 | **0.00** | −0.20–0.40 | **0.10** | +0.117% (z 1.3) | −0.50 (0.11) | **−4.5** |
| w+2 | 17,590 | 0.55 | 0.40–0.80 | 0.60 | +0.002% | +0.05 (0.07) | 0.7 |
| w+3 | 15,784 | 0.40 | 0.20–0.65 | 0.425 | +0.003% | −0.10 (0.08) | −1.3 |
| w+4, w+5 | 27,143 | 0.45 | 0.30–0.60 | 0.45 | +0.001% | −0.05 (0.05) | −0.9 |
| Starters | 13,696 | 0.55 | 0.20–0.75 | 0.475 | +0.001% | +0.05 (0.12) | 0.4 |
| Rest | 46,821 | 0.45 | 0.30–0.55 | 0.425 | +0.001% | −0.05 (0.09) | −0.6 |
| Weeks 1–6 / 7–12 / 13–17 | 7,737 / 29,904 / 22,876 | 0.70 / 0.40 / 0.50 | | 0.675 / 0.45 / 0.45 | ≤ +0.018% | | |

- **Only TE clears the 2-SE interaction bar.** Horizon, starter and week-band cells all sit on the pooled value:
  **a weight decaying by horizon is not supported** (0.55, 0.40, 0.45: no trend).
- **TE says the same on every objective:** ROS-sum centre 0.225 (RB 0.675, WR 0.725), pick-right best 0.30.
- **Starters lean higher on the sum and on pairs, not on weekly MAE:** ROS-sum best 0.80 (plateau 0.55–1.15);
  starter pairs (15,459) gain +0.5 points of hit rate at 0.70 (z 2.1). Weekly MAE for starters is flat (0.20–0.75).
  Mixed, so no starter weight; the RB/WR value of 0.625 moves the same way.
- **The 18 position × horizon × starter cells** (708 to 10,629 rows, none thin) are in the JSON. Every RB and WR
  cell's plateau contains 0.5; every TE cell's centre is 0.025–0.30.

## Variants (walk-forward, against 0.5)

Idea `next_weight` (registered before any score):

| Variant | Role | Weekly MAE | 2026 z | Starters z | ROS-sum MAE | Verdict |
|---|---|---|---|---|---|---|
| `one_weight_nested` | primary | −0.01% (z −1.2) | −0.6 | +0.5 | −0.01% (z −0.6) | Not adopted: pooled z under −1 |
| `decay_by_horizon` | diagnostic | −0.01% (z −1.4) | −0.8 | +0.7 | −0.00% (z −0.2) | Fails |
| `by_position` | diagnostic | +0.02% (z 1.5) | +1.8 | +1.4 | +0.03% (z 1.2) | Would pass sound; led to round 2 |
| `by_starter` | diagnostic | −0.01% (z −1.7) | −0.5 | −1.1 | +0.01% (z 0.4) | Fails |
| `stack_season_avg` | diagnostic | **+0.16% (z 2.3)**, 6 of 6 | −0.3 | −0.6 | **+0.91% (z 5.1)** | Not a weight: its own job (below) |
| `tri_direct` | diagnostic | +0.03% (z 1.5) | 0.0 | +0.9 | +0.13% (z 3.3) | Small; needs a third model run per player |
| `pooled_optimum_in_sample` | diagnostic | 0 | 0 | 0 | 0 | The optimum is the control |

Idea `next_weight_cells` (round 2, registered after round 1's cells were seen):

| Variant | Role | Weekly MAE | 2026 z | Starters z | TE rows | ROS-sum MAE | Verdict |
|---|---|---|---|---|---|---|---|
| `cell_rule_nested` | primary | +0.00% (z 0.3), 5 of 6 | +1.8 | +0.5 | +0.04% (z 1.1) | +0.01% (z 0.6) | **Adopt, sound path** |
| `split_only_rest_at_control` | diagnostic | +0.01% (z 1.6), 6 of 6 | +2.0 | +1.4 | +0.07% (z 2.0) | +0.03% (z 1.1) | Watch list |

- **The round-2 rule** is the protocol's section 2 applied walk-forward: on the seasons before, a position takes its
  own plateau centre only if its optimum is over 2 SE from the pooled one; the others share the centre of the rows
  left. What each season chose:

| Scored season | Split | RB | WR | TE |
|---|---|---|---|---|
| 2022 | none | 0.625 | 0.625 | 0.625 |
| 2023 | none | 0.60 | 0.60 | 0.60 |
| 2024 | WR, TE | 0.55 | 0.825 | 0.175 |
| 2025 | TE | 0.70 | 0.70 | 0.175 |
| 2026 | WR, TE | 0.475 | 0.65 | 0.125 |
| **Proposed (2021–26)** | **TE** (z −4.4; WR 1.9, RB 0.5) | **0.625** | **0.625** | **0.10** |

- **The proposed values in sample** (not a test): +0.03% (z 1.9), better or level in 6 of 6 seasons, 2026 +0.09%
  (z 2.0); TE rows +0.11% (z 1.5), WR +0.01%, RB −0.00%; ROS sum +0.04% (z 1.2); pick-right 52.43% against 52.37%.
- **Expected realised gain:** +0.00% × 0.16 (sound path) ≈ 0. This is a derivation, not an accuracy win.
- **The season-average stack is the real gain here.** Weights on (next week, neutral, his season average) chosen
  on earlier seasons settle at 0.3–0.5 / 0.3–0.5 / 0.2 (2021–26 in sample: 0.35 / 0.50 / 0.15). It is worth
  +0.16% a week and +0.91% on the ROS sum (RB +0.28%, TE +0.28%, non-starters +0.29%; starters −0.07%, z −0.6).
  It needs a new input on the live card and its own registered primary, so it is not wired here.

## What moves on a board (switch on)

Measured on the frame's later-week values, proposed weights against 0.5:

| Position | Weight | Mean move, a starter's later week | 95th percentile | Largest | 2026 origins where the top-3 order changes | Top-12 order |
|---|---|---|---|---|---|---|
| RB | 0.625 | 0.10 pts | 0.27 | 0.90 | 3 of 9 | 8 of 9 |
| WR | 0.625 | 0.06 pts | 0.16 | 0.38 | 0 of 9 | 5 of 9 |
| TE | 0.10 | 0.30 pts | 0.76 | 2.12 | 2 of 9 | 9 of 9 |

- A TE's later weeks almost stop following next week's game: a TE with a strong game next week loses up to about 2
  points in each later week, one with a poor game gains.
- Over three later weeks a starting TE's ROS moves 0.9 points on average, an RB's 0.3, a WR's 0.2. That is enough
  to reorder close drop, waiver and trade comparisons at TE and rarely elsewhere.
- This week and next week never move; QB, K and DEF never move.

## Wiring

- `scripts/later_weeks.py`: `DERIVED_NEXT = False`, `DERIVED_WEIGHTS`, `next_weight(pos)`; `later_value` and
  `weekly` take an optional `pos`. `scripts/model.py` `skill_ros_live` passes the player's position (two call
  sites). Off, every number is identical.
- `tests/test_derived_next.py` (in `OFFLINE_TESTS`; numpy hidden): off = today's value for every position, on = the
  derived value for his position, a missing position keeps 0.5, only weeks after next move. Flipping the switch
  fails 4 tests.
- No Blend input changes: no `FIELDS_VERSION` bump.

## Before switching on

1. **Repeat the TE cell on the Blend's next and neutral values** once the walk-forward stores are rebuilt. TE is on
   the Blend with the weekly rank, and a rank-informed next-week number may carry more into later weeks than
   own_model's does.
2. The split is data-suggested (round 2). The walk-forward protects the estimate, not the choice to look.
3. 2026 has nine origins in the frame; re-run at season end.

## Re-check on the Blend (23 Dec 2026)

Owner: "Re-check on Blend, then on". Done in `reports/later_weeks_blend_recheck.md`, on the Blend's point-in-time next-week and neutral
numbers (v19). **It does not hold:** the derived weights score −0.02% (z −1.1) with starters at z −1.3, and the TE cell is gone (TE optimum 0.40, 0.4 SE
from the pooled 0.45). The rule re-run there splits no position and returns 0.475: 0.5 is the Blend's answer. The switch stays OFF and its values are unchanged.

## Registry

| Idea | Variant | Role | Spec | Registered | Result |
|---|---|---|---|---|---|
| next_weight | one_weight_nested | primary | PRIMARY. One weight for every position and horizon. Grid -0.20..1.20 step 0.05 (0..1 is the legal range; outside only shows the curve falls). Selection rule: plateau centre = median of grid values whose pooled weekly MAE is within 1 SE (paired vs the best, clustered by target team-game) of the best, clipped to 0..1. Scored nested walk-forward: each season at the plateau centre of the seasons before it (2021 at the control). Verdict protocol.verdict, sound path, on weekly MAE h2-5 vs the control; targeted rows = starters (top 24 RB/WR, top 12 TE by served value at the origin). Proposed live value = plateau centre on 2021-26. Also reported: ROS-sum MAE (sum of graded weeks h2-5 per player-origin, clustered team-season) and pick-right on same-position, same-origin pairs whose control values are within 10%. | 2026-12-23T18:12:21 | weekly -0.010% z -1.15, 2026 z -0.6459000533230146, starters z 0.5360276222972755; ROS sum -0.010% z -0.6; adopt False (pooled worse beyond noise (z -1.15)) |
| next_weight | decay_by_horizon | diagnostic | A weight per horizon cell (w+2, w+3, w+4 and later), each the nested plateau centre of its cell. | 2026-12-23T18:12:21 | weekly -0.010% z -1.35, 2026 z -0.7550413449368237, starters z 0.7267884928834892; ROS sum -0.000% z -0.24; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | by_position | diagnostic | A weight per position (RB, WR, TE), each the nested plateau centre of its cell. | 2026-12-23T18:12:21 | weekly +0.020% z 1.49, 2026 z 1.7892760210211764, starters z 1.3798367308712778; ROS sum +0.030% z 1.19; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | by_starter | diagnostic | A weight for starters and one for the rest, each the nested plateau centre of its cell. | 2026-12-23T18:12:21 | weekly -0.010% z -1.71, 2026 z -0.4757394294784299, starters z -1.0988229947525099; ROS sum +0.010% z 0.44; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | stack_season_avg | diagnostic | Weights on (next week, neutral, his season average to the origin; the level when under 2 games) on a 0.05 simplex, one set for all cells, nested: each season at the lowest-MAE weights of the seasons before. | 2026-12-23T18:12:21 | weekly +0.160% z 2.28, 2026 z -0.31399911938039643, starters z -0.5976896992446402; ROS sum +0.910% z 5.11; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | tri_direct | diagnostic | (next week + own_model on week w's estimated lines + neutral) / 3, the earlier 'tri'; no fit. | 2026-12-23T18:12:21 | weekly +0.030% z 1.45, 2026 z 0.0017814773544493642, starters z 0.9151819624628826; ROS sum +0.130% z 3.26; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight | pooled_optimum_in_sample | diagnostic | The in-sample pooled optimum on 2021-26 with a team-season bootstrap interval; reported, never adoptable (in-sample). | 2026-12-23T18:12:21 | weekly +0.000% z 0.0, 2026 z 0.0, starters z 0.0; ROS sum +0.000% z 0.0; adopt False (not the pre-registered primary variant (diagnostic variant)) |
| next_weight_cells | cell_rule_nested | primary | ROUND 2, registered after round 1's cells were seen. PRIMARY. The protocol's cell rule applied walk-forward: for each season, on the seasons before it, a position (n >= 300) takes its own weight only if its MAE optimum on the 0..1 grid differs from the pooled optimum by more than 2 SE of the difference (400 team-season bootstrap draws, seed 20261223); its weight is then its cell's plateau centre and the other positions share the plateau centre of the rows left. No split: one pooled plateau centre. 2021 at the control. Verdict: protocol.verdict, sound path, weekly MAE h2-5 vs the control (0.5 everywhere), targeted rows = starters. Proposed live values: the rule applied to 2021-26. | 2026-12-23T18:15:50 | weekly +0.000% z 0.27, 2026 z 1.7892760210211764, starters z 0.5497466665970361; TE rows +0.038% z 1.0501681285070523; ROS sum +0.010% z 0.55; adopt True (sound) |
| next_weight_cells | split_only_rest_at_control | diagnostic | The same split decision; a split position takes its plateau centre, every other position stays 0.5. | 2026-12-23T18:15:50 | weekly +0.010% z 1.61, 2026 z 1.9687638372804102, starters z 1.3964894321652128; TE rows +0.067% z 2.018051415398214; ROS sum +0.030% z 1.12; adopt False (not the pre-registered primary variant (diagnostic variant)) |

Every spec starts with the same frame sentence (omitted above): origins 2021-26 weeks 2..15, RB/WR/TE, own_model fitted before the origin, graded weeks w0+2..w0+5 for the same team, control 0.5.
