# Rule 1's share split, re-derived (23 Dec 2026)

> **Continued, 23 Dec 2026:** `reports/research_share_games.md` derives the split by games played. The one weight measured here (60/40) averaged "no season weight in games 1-2" with "0.75 later"; the switch now holds the step form, and `SEASON_SHARE_DERIVED` is gone.

Owner, 22 Dec 2026, on rule 1's 75/25 target-share split: "Re-derive it" (earlier: it "was sucked from the thumb"). Stage 13 of `reports/constants_inventory.md`.

Code: `scripts/dev/recency/split_grid.py` (offline, numpy; with `dump_roles.py`, `rec_common.py`, `champ_grid.py` brought over from the 14 Dec recency study). Registry: `reports/registry/share_split_20261223.jsonl` (the grid was committed before any score, 3445fb2). Switch: `model.SHARE_SPLIT_TUNED` (off). Test: `tests/test_share_split.py` (in the gate).

## Verdict

| Position | Served today | On points (the objective) | On the next game's share | Call |
|---|---|---|---|---|
| WR targets | 75% season / 25% last 4 | Level: every cell within +0.03% / -0.00% of the Base error. Nested pick +0.02% (z 1.6): no path passes | Nested pick 60/40: +0.21% of the share error (z 2.3), 2026 +0.43%; all of it in games 1-3 | **Confirmed on points.** A measured value for the share itself (60/40), wired OFF |
| TE targets | 75 / 25 | Level: within +0.01% / -0.04%. Nested pick -0.04% (z -1.5) | Nested pick 60/40: +0.26% (z 2.6), 2026 +0.66%; games 1-3 again | **Confirmed on points.** Same 60/40, wired OFF |
| RB targets and carries | last 4 alone | Level: every cell -0.02% to +0.00%; the nested pick is today's value in every season | Targets want the season in (60/40: +1.38%, z 3.5; but games 1-3 -3.1%); carries a little (25/75 season/recent: +0.62%, z 3.1) | **Confirmed on points.** Not in the switch (see section 5) |

In plain words: **the 75/25 split is now derived, not chosen, for what we are graded on.** No recent weight from 0 to 1 and no window of 3, 4 or 6 games moves the Base model's points error by more than 0.04%, at any position, and pick-right in a week's top 24 RB / 36 WR / 12 TE moves by 0.3 points of a per cent at most (inside its noise). The model's other inputs carry the same information, as Stage 11 found for the Base priors.

For the share itself (the expected targets rule 1 names, which the cards and the wrap show), the data picks **60% season / 40% recent** at WR and TE, a gain of about 0.2% of the share error. That gain is an early-season effect: in a player's first three games "the season" is one to three games and more weight on the window (which still holds last season's games) is better; from his fourth game on 75/25 is as good or better (WR games 8+: -0.55%; TE games 8+: -0.91%, z -2.4). So 75/25 is the right split for most of the season and slightly too season-heavy in September.

**Nothing live changes.** The 60/40 value is wired off (`model.SHARE_SPLIT_TUNED = False`, `SEASON_SHARE_DERIVED`). Turning it on is the owner's decision and is not free: it changes `vol`, `share` and `exp_targets` on every WR/TE row, which the Base model and the Blend's stores read, so it needs a `FIELDS_VERSION` bump (18 -> 19), the training rows and the Blend's stores rebuilt, and a push to `blend-train` after the merge. Expected effect on served points: none measurable (below). My recommendation: leave it off; if September share accuracy matters, the 14 Dec study's gated form (window alone until 4 healthy games, then 75/25: WR +1.03%, TE +0.75% of the share error, never merged, on `origin/claude/recency-weight`) is the better fix for the same effect and should be the one registered.

## 1. Where the split lives and what it feeds

One place computes it: `model.role` (`scripts/model.py`), constants `SEASON_SHARE_BLEND` 0.75, `SHARE_WINDOW` 4, `SHARE_WEIGHTS` 4-3-2-1 (a noisy game x 0.5, last season's games fill a thin window x 0.5). WR and TE **target** share = 0.25 x window + 0.75 x this season's healthy games. An RB's target and carry share, and a WR/TE carry share, are the window alone: rule 1's text says "target share (75% season, 25% last 4)" without saying it is WR/TE only.

| Reader | What it reads | Reaches a served number? |
|---|---|---|
| `model.Ctx.skill_week` | expected targets = share x projected team targets x matchup; `exp_pts` (the volume model's points) | Only through `vol` below |
| `matrix.py` rows | `vol`, `share`, `exp_targets`; the vacated-volume boost (`vacated`), `cov_edge`, `qb_quality.factors` (challenger group), the display-only `vac_out` | `vol` and `vacated` are Base inputs (`own_model._SKILL_BASE`) at RB, WR, TE |
| Base model (`own_model.py`) | `vol`, `vacated` among its inputs; its own shares (`om_shr`, `om_tsh`, `om_xtgt`: season games with `USAGE_HL`, `PART_POS`) do **not** use the split | Fallback, and a Blend member |
| Blend stores (`features_store.py`) | `vol` and the matrix columns, about 1,740 columns; the Blend reads every stat at seven windows and fits its own split | Yes, faintly: served RB, WR, TE |
| `returns.py` (teammate back: the role's share), `waivers.py:363` (a quick role value for replacement checks) | `share`, `carry_share` | Small: return-curve role splits, pool cuts |
| Page: Start/Sit and Team usage shares, wrap review (expected v actual targets), trades and waivers rows (`weighted_share`, `share_l4`) | the share and expected targets | Display |
| Triggered recency (`blend_model.TRIGGER_RECENT_POS`) | last-4 / season **expected points**, not this share | Separate: a serve-time multiplier, untouched here |

QB, K and DEF read none of it. No sim or bid reads the share directly; they read the served number.

## 2. Method

- Rolling origin 2021-26, each week predicted from data before it, identical rows, paired SEs clustered by team-game, seasons pooled equally. The served cell reproduces the Base as served (max difference 0.000000 points at RB and TE; 0.0065 at WR from one row whose dumped share rounds differently).
- **Grid, registered before scoring:** recent weight w in 0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 1 (1 added to the brief's grid because it is RB's served value) x window N in 3, 4, 6 (weights N..1, `model.role`'s own window under that length, with its noise weights and last-season fill). Share = w x window + (1 - w) x season; no season game yet: the window. RB cells move targets and carries together; WR/TE targets only. An N cell changes the share's window only; `SHARE_WINDOW` also sets the window of points a target, expected points, red zone and snaps, which stayed at 4.
- **Primary per position:** w at N 4 picked walk-forward (season s takes the w that was best on the seasons before it), scored 2022-26, 2026 must not be worse. Every fixed cell and the nested (w, N) pick are diagnostics.
- **Points:** the volume model's points recomputed exactly under each cell (`rec_common.vol_column`), the Base model refitted each week (`own_model_exp.Runner`), league points. This is Base MAE, on today's Base (`FIELDS_VERSION` 18: the share-denominator fix and the red-zone zero-fill are in). **Served** RB/WR/TE numbers come from the Blend, which needs its stores rebuilt and members refitted under each cell; not run here (budget, and no push to `blend-train`). Estimate from the 14 Dec refit of the Blend on changed shares (`research_recency_weight.md` on `origin/claude/recency-weight`): -0.05% to +0.02%, the size of a tree-seed swap; all-recent at WR was -0.04% (z -1.2). The Blend's response is smaller than the Base's because `vol` is one of about 1,740 columns.
- **Share:** each cell's share against the player's actual share in that week's game when he was healthy (20,248 rows).
- **Pick-right** (`scripts/pairwise.py`): pairs inside a week's top 24 RB / 36 WR / 12 TE by the served Base number; "close" = numbers within 3 points. Shown as points of a per cent against served.

## 3. Does the split predict the next game's share? (rule 1's own quantity)

% of the share's MAE gained against served (positive is better); "n/6" seasons won or tied; "26" is 2026.

### WR target share: 9430 rows, served w 0.25 N 4 MAE 0.0629
| w (recent) | N 3 | N 4 | N 6 |
|---|---|---|---|
| 0 | -0.89% (z -7.7) 0/6, 26 -0.91% | -0.89% (z -7.7) 0/6, 26 -0.91% | -0.89% (z -7.7) 0/6, 26 -0.91% |
| 0.1 | -0.53% (z -7.7) 0/6, 26 -0.73% | -0.46% (z -6.6) 1/6, 26 -0.53% | -0.34% (z -4.0) 2/6, 26 -0.26% |
| 0.25 | -0.19% (z -4.4) 2/6, 26 -0.43% | **served** | +0.28% (z +5.4) 6/6, 26 +0.57% |
| 0.4 | -0.16% (z -1.5) 3/6, 26 -0.33% | +0.24% (z +3.5) 6/6, 26 +0.43% | +0.75% (z +10.1) 6/6, 26 +1.30% |
| 0.5 | -0.34% (z -2.1) 2/6, 26 -0.45% | +0.26% (z +2.3) 6/6, 26 +0.63% | +0.97% (z +9.2) 6/6, 26 +1.73% |
| 0.6 | -0.68% (z -3.2) 2/6, 26 -0.69% | +0.17% (z +1.1) 5/6, 26 +0.70% | +1.11% (z +7.9) 6/6, 26 +2.09% |
| 0.75 | -1.49% (z -5.3) 1/6, 26 -1.17% | -0.16% (z -0.7) 4/6, 26 +0.60% | +1.20% (z +6.2) 6/6, 26 +2.48% |
| 1 | -3.56% (z -9.0) 0/6, 26 -2.48% | -1.28% (z -3.9) 2/6, 26 +0.02% | +0.92% (z +3.3) 6/6, 26 +2.62% |
- nested w at N 4: picks 2022 w 0.5 N 4, 2023 w 0.4 N 4, 2024 w 0.4 N 4, 2025 w 0.4 N 4, 2026 w 0.4 N 4 -> 2022-26 +0.21% (z +2.3), 5/5 seasons, 2026 +0.43% (z +2.5); best on all seasons w 0.5 N 4
- nested (w, N): picks 2022 w 0.6 N 6, 2023 w 0.6 N 6, 2024 w 0.6 N 6, 2025 w 0.75 N 6, 2026 w 0.75 N 6 -> 2022-26 +1.28% (z +6.9), 5/5 seasons, 2026 +2.48% (z +4.5); best on all seasons w 0.75 N 6
  - games 1-3 (3274 rows), w 0.5 N 4 v served: +1.29% (z +8.4)
  - games 4-7 (3227 rows), w 0.5 N 4 v served: -0.29% (z -1.8)
  - games 8+ (2929 rows), w 0.5 N 4 v served: -0.55% (z -1.8)
  - window far from season (4+ games) (1231 rows), w 0.5 N 4 v served: -0.85% (z -1.2)
  - games 1-3 (3274 rows), w 0.75 N 6 v served: +3.91% (z +9.5)
  - games 4-7 (3227 rows), w 0.75 N 6 v served: +0.05% (z +0.4)
  - games 8+ (2929 rows), w 0.75 N 6 v served: -1.14% (z -3.0)
  - window far from season (4+ games) (1231 rows), w 0.75 N 6 v served: -1.08% (z -1.5)

### TE target share: 5896 rows, served w 0.25 N 4 MAE 0.0468
| w (recent) | N 3 | N 4 | N 6 |
|---|---|---|---|
| 0 | -0.90% (z -5.9) 1/6, 26 -1.59% | -0.90% (z -5.9) 1/6, 26 -1.59% | -0.90% (z -5.9) 1/6, 26 -1.59% |
| 0.1 | -0.49% (z -5.5) 2/6, 26 -0.91% | -0.46% (z -5.0) 1/6, 26 -0.90% | -0.37% (z -3.4) 2/6, 26 -0.80% |
| 0.25 | -0.12% (z -2.1) 3/6, 26 -0.07% | **served** | +0.22% (z +3.1) 6/6, 26 +0.29% |
| 0.4 | -0.06% (z -0.4) 4/6, 26 +0.43% | +0.23% (z +2.6) 6/6, 26 +0.66% | +0.61% (z +6.5) 6/6, 26 +1.10% |
| 0.5 | -0.27% (z -1.3) 3/6, 26 +0.51% | +0.25% (z +1.7) 6/6, 26 +0.93% | +0.79% (z +5.9) 6/6, 26 +1.54% |
| 0.6 | -0.68% (z -2.5) 3/6, 26 +0.38% | +0.13% (z +0.6) 5/6, 26 +1.05% | +0.90% (z +5.0) 6/6, 26 +1.93% |
| 0.75 | -1.63% (z -4.4) 2/6, 26 -0.26% | -0.33% (z -1.1) 4/6, 26 +0.98% | +0.88% (z +3.5) 6/6, 26 +2.16% |
| 1 | -4.03% (z -7.7) 0/6, 26 -2.09% | -1.78% (z -4.1) 1/6, 26 +0.14% | +0.43% (z +1.2) 6/6, 26 +2.24% |
- nested w at N 4: picks 2022 w 0.4 N 4, 2023 w 0.4 N 4, 2024 w 0.4 N 4, 2025 w 0.4 N 4, 2026 w 0.4 N 4 -> 2022-26 +0.26% (z +2.6), 5/5 seasons, 2026 +0.66% (z +2.7); best on all seasons w 0.5 N 4
- nested (w, N): picks 2022 w 0.5 N 6, 2023 w 0.6 N 6, 2024 w 0.6 N 6, 2025 w 0.6 N 6, 2026 w 0.6 N 6 -> 2022-26 +0.92% (z +4.8), 5/5 seasons, 2026 +1.93% (z +3.6); best on all seasons w 0.6 N 6
  - games 1-3 (1815 rows), w 0.5 N 4 v served: +1.18% (z +5.7)
  - games 4-7 (2047 rows), w 0.5 N 4 v served: +0.33% (z +1.5)
  - games 8+ (2034 rows), w 0.5 N 4 v served: -0.91% (z -2.4)
  - window far from season (4+ games) (816 rows), w 0.5 N 4 v served: -0.13% (z -0.2)
  - games 1-3 (1815 rows), w 0.6 N 6 v served: +3.01% (z +6.9)
  - games 4-7 (2047 rows), w 0.6 N 6 v served: +0.28% (z +2.2)
  - games 8+ (2034 rows), w 0.6 N 6 v served: -0.72% (z -2.1)
  - window far from season (4+ games) (816 rows), w 0.6 N 6 v served: -0.36% (z -0.7)

### RB target share: 4922 rows, served w 1 N 4 MAE 0.0487
| w (recent) | N 3 | N 4 | N 6 |
|---|---|---|---|
| 0 | +0.37% (z +0.6) 6/6, 26 -0.37% | +0.37% (z +0.6) 6/6, 26 -0.37% | +0.37% (z +0.6) 6/6, 26 -0.37% |
| 0.1 | +0.65% (z +1.2) 6/6, 26 +0.00% | +0.78% (z +1.5) 6/6, 26 +0.12% | +0.99% (z +1.8) 6/6, 26 +0.42% |
| 0.25 | +0.91% (z +2.1) 6/6, 26 +0.37% | +1.21% (z +2.7) 6/6, 26 +0.63% | +1.63% (z +3.4) 6/6, 26 +1.25% |
| 0.4 | +0.84% (z +2.4) 6/6, 26 +0.37% | +1.39% (z +3.8) 6/6, 26 +0.87% | +2.12% (z +5.0) 6/6, 26 +1.91% |
| 0.5 | +0.62% (z +2.1) 6/6, 26 +0.15% | +1.37% (z +4.5) 6/6, 26 +0.88% | +2.38% (z +6.2) 6/6, 26 +2.29% |
| 0.6 | +0.26% (z +1.1) 6/6, 26 -0.23% | +1.29% (z +5.3) 6/6, 26 +0.81% | +2.55% (z +7.4) 6/6, 26 +2.59% |
| 0.75 | -0.53% (z -2.9) 3/6, 26 -0.85% | +1.01% (z +6.5) 6/6, 26 +0.57% | +2.71% (z +9.1) 6/6, 26 +2.93% |
| 1 | -2.51% (z -11.7) 0/6, 26 -2.17% | **served** | +2.61% (z +10.4) 6/6, 26 +3.13% |
- nested w at N 4: picks 2022 w 0.4 N 4, 2023 w 0.5 N 4, 2024 w 0.4 N 4, 2025 w 0.4 N 4, 2026 w 0.4 N 4 -> 2022-26 +1.38% (z +3.5), 5/5 seasons, 2026 +0.87% (z +0.8); best on all seasons w 0.4 N 4
- nested (w, N): picks 2022 w 0.75 N 6, 2023 w 0.75 N 6, 2024 w 0.75 N 6, 2025 w 0.75 N 6, 2026 w 0.75 N 6 -> 2022-26 +2.76% (z +8.4), 5/5 seasons, 2026 +2.93% (z +3.6); best on all seasons w 0.75 N 6
  - games 1-3 (1800 rows), w 0.4 N 4 v served: -3.07% (z -6.6)
  - games 4-7 (1655 rows), w 0.4 N 4 v served: +3.06% (z +5.6)
  - games 8+ (1467 rows), w 0.4 N 4 v served: +5.53% (z +5.1)
  - window far from season (4+ games) (625 rows), w 0.4 N 4 v served: +11.74% (z +7.0)
  - games 1-3 (1800 rows), w 0.75 N 6 v served: +1.09% (z +4.2)
  - games 4-7 (1655 rows), w 0.75 N 6 v served: +3.25% (z +5.9)
  - games 8+ (1467 rows), w 0.75 N 6 v served: +4.22% (z +4.7)
  - window far from season (4+ games) (625 rows), w 0.75 N 6 v served: +10.53% (z +7.2)

### RB carry share: 4922 rows, served w 1 N 4 MAE 0.1125
| w (recent) | N 3 | N 4 | N 6 |
|---|---|---|---|
| 0 | -3.48% (z -5.2) 1/6, 26 -2.21% | -3.48% (z -5.2) 1/6, 26 -2.21% | -3.48% (z -5.2) 1/6, 26 -2.21% |
| 0.1 | -2.55% (z -4.2) 2/6, 26 -1.50% | -2.51% (z -4.1) 2/6, 26 -1.43% | -2.48% (z -4.0) 2/6, 26 -1.36% |
| 0.25 | -1.20% (z -2.4) 3/6, 26 -0.29% | -1.25% (z -2.4) 3/6, 26 -0.36% | -1.42% (z -2.6) 3/6, 26 -0.54% |
| 0.4 | -0.24% (z -0.6) 4/6, 26 +0.46% | -0.32% (z -0.8) 5/6, 26 +0.30% | -0.60% (z -1.2) 5/6, 26 -0.07% |
| 0.5 | +0.16% (z +0.5) 6/6, 26 +0.76% | +0.15% (z +0.4) 6/6, 26 +0.60% | -0.18% (z -0.4) 5/6, 26 +0.13% |
| 0.6 | +0.35% (z +1.3) 6/6, 26 +0.86% | +0.45% (z +1.6) 6/6, 26 +0.76% | +0.12% (z +0.3) 5/6, 26 +0.17% |
| 0.75 | +0.23% (z +1.1) 6/6, 26 +0.74% | +0.59% (z +3.2) 6/6, 26 +0.65% | +0.35% (z +1.0) 6/6, 26 -0.00% |
| 1 | -0.97% (z -4.1) 2/6, 26 -0.20% | **served** | +0.08% (z +0.3) 6/6, 26 -0.79% |
- nested w at N 4: picks 2022 w 0.75 N 4, 2023 w 0.75 N 4, 2024 w 0.75 N 4, 2025 w 0.75 N 4, 2026 w 0.75 N 4 -> 2022-26 +0.62% (z +3.1), 5/5 seasons, 2026 +0.65% (z +1.4); best on all seasons w 0.75 N 4
- nested (w, N): picks 2022 w 1 N 6, 2023 w 0.75 N 6, 2024 w 0.75 N 6, 2025 w 0.75 N 6, 2026 w 0.75 N 4 -> 2022-26 +0.41% (z +1.2), 5/5 seasons, 2026 +0.65% (z +1.4); best on all seasons w 0.75 N 4
  - games 1-3 (1800 rows), w 0.75 N 4 v served: +0.01% (z +0.1)
  - games 4-7 (1655 rows), w 0.75 N 4 v served: -0.14% (z -0.5)
  - games 8+ (1467 rows), w 0.75 N 4 v served: +2.57% (z +4.2)
  - window far from season (4+ games) (625 rows), w 0.75 N 4 v served: +1.60% (z +2.5)

Reading:
- **WR, TE at the 4-game window:** the curve is flat from w 0.25 to 0.6 (within 0.26%); the walk-forward pick is 0.4 in every season but one. By season the nested pick against 75/25: WR 2022 -0.12%, 2023 -0.03%, 2024 +0.52%, 2025 +0.21%, 2026 +0.43%; TE -0.09%, +0.42%, +0.16%, +0.16%, +0.66%.
- **The whole gain is games 1-3** (WR +1.29%, z 8.4; TE +1.18%): later it turns against the more recent split. The 6-game window "wins" bigger for the same reason (it holds more of last season in September: WR games 1-3 +3.9%) and is worse from game 8 (WR -1.14%, z -3.0; TE -0.72%, z -2.1). That is not a case for a 6-game window; it is the 14 Dec study's finding again (early in a season the season share is too thin).
- **All season (w 0) and all recent (w 1) both lose clearly** (WR -0.89% and -1.28%), so a blend is right and its neighbourhood is 25-50% recent.
- **RB:** a back's target share has a long memory (season in: +1.2% to +1.4% at N 4, +2.7% at N 6), his carry share a short one (w 0.75: +0.59%, z 3.2; all season -3.5%). Same as 14 Dec.

## 4. Points and pick-right: the Base model under each cell

% of points MAE gained against the Base as served.

control check RB: max |served cell - Base as served| = 0.000000 points

### RB Base MAE (points): 6887 rows, served w 1 N 4 MAE 4.6798
| w (recent) | N 3 | N 4 | N 6 |
|---|---|---|---|
| 0 | -0.02% (z -0.8) 6/6, 26 +0.01% | -0.02% (z -0.8) 6/6, 26 +0.01% | -0.02% (z -0.8) 6/6, 26 +0.01% |
| 0.1 | -0.02% (z -0.7) 5/6, 26 +0.00% | -0.02% (z -0.7) 6/6, 26 +0.01% | -0.02% (z -0.6) 6/6, 26 +0.01% |
| 0.25 | -0.01% (z -0.6) 5/6, 26 -0.00% | -0.02% (z -0.7) 6/6, 26 +0.00% | -0.01% (z -0.6) 6/6, 26 +0.01% |
| 0.4 | -0.01% (z -0.5) 6/6, 26 -0.01% | -0.01% (z -0.7) 6/6, 26 +0.00% | -0.01% (z -0.6) 6/6, 26 +0.02% |
| 0.5 | -0.01% (z -0.5) 6/6, 26 -0.00% | -0.01% (z -0.7) 6/6, 26 +0.00% | -0.01% (z -0.5) 6/6, 26 +0.02% |
| 0.6 | -0.01% (z -0.4) 6/6, 26 -0.00% | -0.01% (z -0.6) 6/6, 26 +0.00% | -0.01% (z -0.3) 6/6, 26 +0.03% |
| 0.75 | -0.00% (z -0.2) 6/6, 26 +0.00% | -0.00% (z -0.5) 6/6, 26 +0.01% | -0.00% (z -0.1) 6/6, 26 +0.02% |
| 1 | +0.00% (z +0.2) 6/6, 26 +0.01% | **served** | +0.00% (z +0.2) 5/6, 26 +0.02% |
- nested w at N 4: picks 2022 w 1 N 4, 2023 w 1 N 4, 2024 w 1 N 4, 2025 w 1 N 4, 2026 w 1 N 4 -> 2022-26 +0.00% (z +0.0), 5/5 seasons, 2026 +0.00% (z +0.0); best on all seasons w 1 N 4
- nested (w, N): picks 2022 w 0.75 N 6, 2023 w 0.75 N 6, 2024 w 1 N 6, 2025 w 1 N 6, 2026 w 1 N 3 -> 2022-26 -0.00% (z -0.2), 4/5 seasons, 2026 +0.01% (z +0.2); best on all seasons w 1 N 6
pick-right, top 24 RB a week (pairs 25116, close 13075): served 59.40% / close 53.95%
| w | N 3 all / close | N 4 all / close | N 6 all / close |
|---|---|---|---|
| 0 | +0.12 / +0.25 | +0.12 / +0.25 | +0.12 / +0.25 |
| 0.1 | +0.12 / +0.23 | +0.12 / +0.25 | +0.07 / +0.15 |
| 0.25 | +0.13 / +0.24 | +0.12 / +0.27 | +0.08 / +0.17 |
| 0.4 | +0.12 / +0.18 | +0.13 / +0.23 | +0.08 / +0.19 |
| 0.5 | +0.08 / +0.10 | +0.10 / +0.20 | +0.06 / +0.15 |
| 0.6 | +0.07 / +0.11 | +0.02 / +0.06 | +0.05 / +0.12 |
| 0.75 | +0.03 / +0.03 | -0.04 / -0.03 | +0.04 / +0.15 |
| 1 | +0.05 / +0.10 | +0.00 / +0.00 | +0.02 / +0.19 |

control check WR: max |served cell - Base as served| = 0.006538 points

### WR Base MAE (points): 11238 rows, served w 0.25 N 4 MAE 4.7107
| w (recent) | N 3 | N 4 | N 6 |
|---|---|---|---|
| 0 | +0.00% (z +0.1) 5/6, 26 -0.01% | +0.00% (z +0.1) 5/6, 26 -0.01% | +0.00% (z +0.1) 5/6, 26 -0.01% |
| 0.1 | -0.00% (z -0.2) 6/6, 26 -0.01% | -0.00% (z -0.2) 5/6, 26 -0.01% | +0.00% (z +0.2) 6/6, 26 -0.00% |
| 0.25 | -0.00% (z -0.1) 5/6, 26 +0.00% | **served** | +0.00% (z +0.4) 6/6, 26 -0.00% |
| 0.4 | +0.00% (z +0.7) 6/6, 26 +0.01% | +0.00% (z +0.8) 4/6, 26 +0.01% | +0.00% (z +0.9) 5/6, 26 +0.01% |
| 0.5 | +0.01% (z +1.0) 6/6, 26 +0.02% | +0.01% (z +1.0) 4/6, 26 +0.02% | +0.00% (z +1.1) 5/6, 26 +0.01% |
| 0.6 | +0.01% (z +1.3) 6/6, 26 +0.03% | +0.01% (z +1.3) 4/6, 26 +0.02% | +0.01% (z +1.2) 5/6, 26 +0.02% |
| 0.75 | +0.02% (z +1.6) 6/6, 26 +0.04% | +0.02% (z +1.6) 5/6, 26 +0.04% | +0.01% (z +1.4) 5/6, 26 +0.02% |
| 1 | +0.03% (z +2.1) 6/6, 26 +0.05% | +0.03% (z +2.1) 6/6, 26 +0.05% | +0.02% (z +1.7) 5/6, 26 +0.04% |
- nested w at N 4: picks 2022 w 1 N 4, 2023 w 1 N 4, 2024 w 1 N 4, 2025 w 1 N 4, 2026 w 1 N 4 -> 2022-26 +0.02% (z +1.6), 5/5 seasons, 2026 +0.05% (z +1.8); best on all seasons w 1 N 4
- nested (w, N): picks 2022 w 1 N 6, 2023 w 1 N 3, 2024 w 1 N 3, 2025 w 1 N 3, 2026 w 1 N 3 -> 2022-26 +0.02% (z +1.3), 5/5 seasons, 2026 +0.05% (z +1.6); best on all seasons w 1 N 3
  - games 1-3 (3758 rows), w 1 N 4 v served: +0.09% (z +3.2)
  - games 4-7 (3638 rows), w 1 N 4 v served: +0.00% (z +0.2)
  - games 8+ (3221 rows), w 1 N 4 v served: +0.01% (z +0.3)
  - big gap (1422 rows), w 1 N 4 v served: +0.04% (z +0.7)
  - teammate out (3268 rows), w 1 N 4 v served: +0.02% (z +1.0)
  - QB change (1050 rows), w 1 N 4 v served: -0.03% (z -0.7)
  - returner (1202 rows), w 1 N 4 v served: +0.01% (z +0.2)
  - new team (638 rows), w 1 N 4 v served: +0.15% (z +1.5)
pick-right, top 36 WR a week (pairs 57330, close 33147): served 58.89% / close 54.05%
| w | N 3 all / close | N 4 all / close | N 6 all / close |
|---|---|---|---|
| 0 | -0.00 / -0.02 | -0.00 / -0.02 | -0.00 / -0.02 |
| 0.1 | +0.04 / +0.07 | +0.02 / -0.00 | -0.01 / -0.03 |
| 0.25 | +0.00 / +0.01 | +0.00 / +0.00 | +0.01 / +0.00 |
| 0.4 | +0.00 / +0.05 | +0.03 / +0.07 | +0.03 / +0.06 |
| 0.5 | +0.02 / +0.07 | +0.04 / +0.09 | +0.04 / +0.08 |
| 0.6 | +0.04 / +0.11 | +0.03 / +0.10 | +0.03 / +0.06 |
| 0.75 | +0.06 / +0.15 | +0.05 / +0.11 | +0.06 / +0.10 |
| 1 | +0.08 / +0.18 | +0.08 / +0.16 | +0.07 / +0.11 |

control check TE: max |served cell - Base as served| = 0.000000 points

### TE Base MAE (points): 5114 rows, served w 0.25 N 4 MAE 3.6984
| w (recent) | N 3 | N 4 | N 6 |
|---|---|---|---|
| 0 | +0.00% (z +0.1) 6/6, 26 +0.00% | +0.00% (z +0.1) 6/6, 26 +0.00% | +0.00% (z +0.1) 6/6, 26 +0.00% |
| 0.1 | +0.01% (z +1.0) 5/6, 26 +0.01% | +0.00% (z +0.2) 6/6, 26 +0.00% | +0.00% (z +0.0) 6/6, 26 +0.00% |
| 0.25 | +0.00% (z +0.4) 4/6, 26 -0.00% | **served** | -0.00% (z -0.0) 6/6, 26 +0.00% |
| 0.4 | -0.00% (z -0.2) 5/6, 26 -0.01% | -0.00% (z -0.3) 4/6, 26 -0.00% | -0.00% (z -0.2) 6/6, 26 +0.00% |
| 0.5 | -0.01% (z -0.4) 5/6, 26 -0.02% | -0.00% (z -0.4) 4/6, 26 -0.01% | -0.00% (z -0.2) 6/6, 26 +0.00% |
| 0.6 | -0.01% (z -0.5) 5/6, 26 -0.03% | -0.01% (z -0.5) 4/6, 26 -0.01% | -0.01% (z -0.3) 6/6, 26 -0.00% |
| 0.75 | -0.02% (z -0.6) 4/6, 26 -0.04% | -0.02% (z -0.7) 4/6, 26 -0.02% | -0.01% (z -0.5) 6/6, 26 -0.00% |
| 1 | -0.04% (z -0.9) 4/6, 26 -0.06% | -0.03% (z -0.9) 5/6, 26 -0.04% | -0.02% (z -0.7) 6/6, 26 -0.01% |
- nested w at N 4: picks 2022 w 1 N 4, 2023 w 1 N 4, 2024 w 0.5 N 4, 2025 w 0 N 4, 2026 w 0 N 4 -> 2022-26 -0.04% (z -1.5), 3/5 seasons, 2026 +0.00% (z +0.4); best on all seasons w 0 N 4
- nested (w, N): picks 2022 w 0.75 N 3, 2023 w 0.75 N 3, 2024 w 0.25 N 3, 2025 w 0.1 N 3, 2026 w 0.1 N 3 -> 2022-26 -0.03% (z -1.5), 3/5 seasons, 2026 +0.01% (z +0.9); best on all seasons w 0.1 N 3
  - games 1-3 (1531 rows), w 0 N 4 v served: +0.01% (z +0.4)
  - games 4-7 (1674 rows), w 0 N 4 v served: +0.02% (z +1.2)
  - games 8+ (1805 rows), w 0 N 4 v served: -0.00% (z -0.2)
  - big gap (894 rows), w 0 N 4 v served: +0.01% (z +0.2)
  - teammate out (1511 rows), w 0 N 4 v served: +0.01% (z +0.3)
  - QB change (390 rows), w 0 N 4 v served: -0.10% (z -1.5)
  - returner (736 rows), w 0 N 4 v served: -0.03% (z -0.8)
  - new team (238 rows), w 0 N 4 v served: -0.06% (z -0.6)
pick-right, top 12 TE a week (pairs 6006, close 4147): served 58.98% / close 55.78%
| w | N 3 all / close | N 4 all / close | N 6 all / close |
|---|---|---|---|
| 0 | -0.22 / -0.08 | -0.22 / -0.08 | -0.22 / -0.08 |
| 0.1 | -0.10 / -0.10 | -0.12 / -0.06 | -0.18 / -0.14 |
| 0.25 | +0.00 / +0.04 | +0.00 / +0.00 | -0.17 / -0.15 |
| 0.4 | +0.03 / -0.10 | +0.00 / -0.00 | -0.03 / +0.05 |
| 0.5 | +0.05 / -0.08 | +0.05 / -0.01 | +0.03 / +0.08 |
| 0.6 | +0.03 / -0.08 | +0.00 / -0.14 | +0.03 / +0.02 |
| 0.75 | +0.10 / -0.07 | +0.03 / -0.05 | -0.12 / -0.14 |
| 1 | +0.03 / -0.02 | +0.03 / +0.08 | -0.02 / +0.06 |

Reading:
- **Level everywhere.** The largest move in 63 cells is 0.04% of the error. No nested pick passes the 2-SE or small-win path (WR z 1.6, TE z -1.5, RB the served value itself).
- **WR leans the other way from the share result:** on points the pick is all recent (+0.03%, z 2.1 as a fixed cell, a diagnostic; nested +0.02%, z 1.6), again all in games 1-3 (+0.09%, z 3.2). The share grid says 60/40 predicts the share best; the points grid says it does not matter. The 60/40 cell on points: WR +0.00% (z 0.8), TE -0.00% (z -0.3), 2026 z +1.6 / -0.6: "sound and not harmful" level, no gain.
- **Pick-right:** nothing beyond noise (RB close calls move up to +0.27 points on 13,075 pairs, WR +0.18, TE ±0.2 on 6,006 pairs: each under 1 SE).
- **Since the 14 Dec study:** triggered recency, the share-denominator fix (`PART_POS`) and the red-zone zero-fill have landed; the result is the same on today's Base. Triggered recency does the "recent counts more after a change" job at serve time, on expected points, and is not touched by this split.

## 5. The switch, and what adopting needs

- `model.SHARE_SPLIT_TUNED = False`; `model.SEASON_SHARE_DERIVED = {"WR": 0.6, "TE": 0.6}`; `model.season_share_blend(pos)` is the one reader. Off, `model.role` is byte-for-byte today's arithmetic (`tests/test_offline.py` rule-1 tests unchanged).
- `tests/test_share_split.py` (in `OFFLINE_TESTS`, passes with numpy hidden): off serves 75/25; on serves 60/40 at WR and TE and leaves a back alone; **on at `FIELDS_VERSION` 18 fails**, so the switch cannot be flipped without the bump. Flipping the switch, or hard-coding 0.75 in `role`, fails a test.
- **RB is not in the switch.** Its served cell is the nested pick on points; the share gain for targets comes with a 3% loss in games 1-3; and the 14 Dec Blend refit of a season weight in a back's target share failed the sound path (RB -0.05%, 2026 z -2.1).
- **To adopt (owner's decision):** bump `FIELDS_VERSION` to 19, rebuild training rows and the Blend's stores, merge, then push the stores to `blend-train`; a full check of served RB/WR/TE after the rebuild. Expected realised gain on points: about zero. What would change is the expected targets and shares on the page for WR and TE (about 0.2% closer to the next game, more in September).

## 6. Not done

- No Blend refit under any cell (served MAE is an estimate from the 14 Dec refit).
- `SHARE_WEIGHTS` 4-3-2-1's shape, `PREV_SEASON_FACTOR` 0.5 and the healthy-game cuts (inventory row 13) were held; only the weight and the window length were gridded.
- The gated form (window alone until 4 games) was not re-walked on today's Base; it is the natural follow-up and already has code and tests on `origin/claude/recency-weight`.
