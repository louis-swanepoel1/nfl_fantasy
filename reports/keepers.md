# Keepers: cost rule, carryover and pick values

Built by `python scripts/keepers_fit.py` (2026-11-24); runtime `scripts/keepers.py`, parameters `data/keepers_params.json`. Points are Sleeper stat lines scored with today's league settings.

## The league's keeper cost rule (from its drafts)

Rule: a kept player costs **the round before the one he was drafted in last season** (a kept player's "drafted" round is the round he was kept in). A player picked up from waivers or free agency during the season (including a drafted player dropped and picked up again) costs a **round-7** pick. Trades are assumed to carry the original round (no clean example in the data). A first-round player can't be kept (no earlier round).

Evidence: the rule predicts the round of **47 of 51** keepers in 2024–2026 exactly. The misses:

| Season | Player | Roster | Kept in round | Rule says | Why the rule says that |
|---|---|---:|---:|---:|---|
| 2024 | De'Von Achane | 2 | 6 | 7 | waiver pickup (Week 3): round 7 |
| 2024 | James Cook | 4 | 8 | 7 | drafted in round 8: round 7 |
| 2025 | Chase Brown | 11 | 6 | 7 | waiver pickup (Week 5): round 7 |
| 2025 | Xavier Worthy | 7 | 6 | 7 | waiver pickup (Week 10): round 7 |

Every miss is one round off. 3 of the 4 are a team whose two keepers would have cost the same round, where one of them moved a round (earlier or later); Xavier Worthy (2025) is not explained by the rule (a waiver pickup kept in his original draft round). So a cost can be a round off when a team's two keepers collide; the page says so.

## Carryover: next season from this season

Target: next season's Weeks 1–14 points (zero if he didn't play), for players with 4+ games and a fantasy-relevant points a game this season. Model per position: α + β × points a game + γ × (age − 27) + δ × share of games played (ridge on γ, δ), weighted toward the latest seasons.

| Position | α | β (per point a game) | γ (per year of age) | δ (all games played) | Residual SD | Pairs |
|---|---:|---:|---:|---:|---:|---:|
| QB | -44.7 | 11.30 | -2.88 | +10.4 | 93 | 191 |
| RB | -21.4 | 10.90 | -5.88 | +2.5 | 67 | 306 |
| WR | -11.4 | 9.81 | -5.60 | +4.3 | 55 | 492 |
| TE | -1.8 | 9.87 | -2.80 | +2.3 | 45 | 176 |
| K | 33.1 | 4.40 | +0.00 | +8.3 | 43 | 175 |
| DEF | 65.6 | 4.45 | +0.00 | -0.0 | 28 | 152 |

Held-out seasons (each fitted only on earlier target seasons): mean absolute error in Weeks 1–14 points, against persistence (this season's points a game × the average games-to-points ratio) and the position average.

| Target season | Players | Model | Persistence | Position average |
|---|---:|---:|---:|---:|
| 2023 | 302 | 44.0 | 49.6 | 59.4 |
| 2024 | 272 | 45.7 | 47.3 | 56.3 |
| 2025 | 295 | 47.7 | 49.5 | 56.2 |

By position, latest held-out season:

| Position | n | Model | Persistence | Position average |
|---|---:|---:|---:|---:|
| QB | 38 | 87.7 | 86.5 | 92.7 |
| RB | 55 | 53.3 | 55.0 | 69.5 |
| WR | 97 | 44.4 | 45.9 | 56.6 |
| TE | 35 | 38.3 | 39.0 | 42.4 |
| K | 39 | 38.6 | 40.0 | 39.4 |
| DEF | 31 | 21.4 | 29.0 | 23.4 |

## Pick-value curve

Points above replacement (Weeks 1–14) of the player taken at each overall pick, non-keeper picks in this league's 2023–2025 drafts (410 picks). Replacement = the best player left once a 12-team league fills its starting lineups. A bust counts as zero, not negative: his team plays a waiver pickup instead.

v(p) = 77.7 · e^(−0.0400 · p) + 9.4; residual SD 32 points (single picks vary hugely; the band is for the curve, 1,000 bootstrap resamples).

| Pick | Round (12 teams) | Value | 95% band |
|---:|---:|---:|---:|
| 1 | 1 | 84 | 54 to 138 |
| 6 | 1 | 71 | 50 to 91 |
| 12 | 1 | 57 | 42 to 68 |
| 24 | 2 | 39 | 23 to 47 |
| 36 | 3 | 28 | 17 to 35 |
| 48 | 4 | 21 | 14 to 27 |
| 60 | 5 | 16 | 12 to 22 |
| 72 | 6 | 14 | 11 to 18 |
| 84 | 7 | 12 | 10 to 16 |
| 96 | 8 | 11 | 9 to 15 |
| 120 | 10 | 10 | 7 to 15 |
| 144 | 12 | 10 | 5 to 15 |

Replacement level used for 2027 (Weeks 1–14 points; 2025 50%, 2024 30%, 2023 20%): QB 232, RB 144, WR 144, TE 117, K 106, DEF 104.

## Keeper value

Value = expected points above replacement next season − value of the pick he costs (middle of that round), ± √(carryover residual SD² + curve band SD²). Expected points above replacement is E[max(X − replacement, 0)] with X ~ Normal(carryover projection, residual SD), the same zero floor the pick curve uses, so a high-variance player (a young QB, a returning starter) carries some upside value. The two best values are the suggested keepers; a negative value means the pick is worth more than the player.

## Caveats

- Three drafts and ~400 non-keeper picks: the curve is reasonably pinned down in rounds 1–6 and flat noise after that.
- Carryover can't see off-season moves (new team, new coach, injuries in camp); the residual SD is large on purpose. DynastyProcess ranks are shown beside it for that reason and get no weight.
- This season's points a game come from games so far; late-season changes in role are not in it.
