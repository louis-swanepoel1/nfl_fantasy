# How much should recent form count? (14 Dec 2026)

Owner, 14 Dec 2026: "I want a heavier lean into recent form. What exactly that percentage should be investigated. Maybe a fable job, or do we have history on jobs that ran? I don't think we've made a decision based on data about the percentage split. I think the 25-75 was sucked from the thumb."

Code: `scripts/dev/recency/` (offline; numpy, LightGBM for the Blend refit). Result files: `.cache/recency/` (git-ignored; each script rebuilds its own).

## Verdict

**A heavier lean into recent form is not supported at any position.** No weight, half-life or adaptive rule tested improves the points error of the numbers we serve by more than 0.1%, and most leans toward recent form are slightly worse.

| Position | What serves it | Best recency setting found | Gain on points | Call |
|---|---|---|---|---|
| WR | Blend (L2 + M1, rank member) | none: the Blend's learned split is already right (recent share of expected points 0.31 in the data, 0.30 served) | best lean −0.00% (z −0.1); all-recent target share, Blend refitted, −0.04% (z −1.2), 2026 −0.24% | no change |
| TE | Blend (champion + L2 + M1) | none (0.30 in the data, 0.29 served) | best lean −0.03% (z −1.1) | no change |
| RB | Blend (champion + L2 + M1, stacks) | none (0.49 in the data, 0.43 served: the only place the data sits a little more recent than we do) | lean to recent expected points −0.02% (z −0.5) | no change |
| QB | own_model | none | faster form inputs −0.25% to +0.03% (z under 0.5 when positive) | no change |

Three findings behind that:

1. **The 25/75 split was chosen on data, and it was a move away from recent form.** Until November 2026 a WR/TE target share was the last-4 window alone. `reports/qb_change.md` tested the window, the season, a 25/75 blend and three others rolling origin; every season from 2021 chose the 25/75 blend for targets (+2.8%, z 12, all six seasons). What was never done is a fine grid of the percentage. This report is that grid.
2. **On the grid, 25/75 is the best fixed split once a player has 4 healthy games this season.** More recent is worse from game 4 on (50/50: −0.3% to −0.6% on next-game target share; all recent: −2.5% to −5.5%; −11% when the recent window and the season disagree most). The one place 25/75 loses is games 1–3, where "the season" is one to three games and the window (which then still holds last season's games) is better. For backs it is the other way round: their target share uses the window alone and would be 2.7% more accurate with the season in it. So where the data asks for a change, it asks for more history, not less.
3. **None of this reaches points.** The share weight moves one input (`vol`) among about 1,740 that the Blend reads. The Blend reads every stat at seven windows (last game, last 4, half-lives 2 and 4, season, last season, career) and fits the split itself. Refitting it on changed shares moves the served error by −0.05% to +0.02%, about what swapping the tree seed alone does.

**One candidate, wired OFF:** WR and TE target shares use the window alone until 4 healthy games this season, then 25/75 (`model.SEASON_SHARE_MIN_GAMES = 4`; today's value 1 kept). It makes the expected targets on the cards more accurate in a player's first three games (WR +2.7%, TE +2.2% on those weeks; +1.0% and +0.8% over all weeks, all six seasons) and leaves points level with the Blend refitted (WR −0.01%, z −0.3; TE +0.02%, z 0.6; both pass "sound and not harmful"). It is a usage-accuracy fix, not a projection gain, and not the lean the owner asked for. Turning it on changes `vol` on training rows, so it needs the training rows and the Blend's stores rebuilt first (owner's OK).

**RB is not in the candidate.** Putting the season into a back's target share from game 4 (`model.SEASON_SHARE_POS` + "RB") is 2.7% more accurate on his target share, but RB points with the Blend refitted were −0.05% (z −1.6; 2026 −0.17%, z −2.1), which fails the sound path. The loss is not on the rows the change moved (+0.02% there) and is the size of a tree-seed swap, so it reads as noise, but it is not a pass.

## 1. Where a season-vs-recent weight lives, and whether it reaches a served number

| Place | Weight today | Reaches served points? |
|---|---|---|
| `model.role`: recent window | last 4 healthy games weighted 4-3-2-1 (a noisy game ×0.5; games from last season fill a short window at ×0.5) | Yes, faintly: through `vol` (below). Directly: expected targets and shares on the cards and the wrap |
| `model.role`: WR/TE target share (`SEASON_SHARE_BLEND = 0.75`) | 25% window, 75% season to date | Same |
| `model.role`: RB target and carry share, WR/TE carry share | window alone | Same |
| `vol` (volume model's points) | built from those shares | One input of own_model (the champion) and one of about 1,740 Blend columns |
| own_model (champion): `recent` (last-4 mean), `om_l2`, `om_ppg`, `om_shr`, `USAGE_HL` (RB, TE: 6 games) | ridge weights, refitted | QB, K, DEF directly. A Blend member at TE (1 of 3) and RB; not in the WR recipe |
| own_model: EW form fields (`om_ewp`, `om_ewt`, `om_ewc` at half-lives 1–4) | built, not used | Dead |
| Blend members L2 and M1 | every stat at windows l1, l4, h2, h4, season, last season, career; EW form and a Kalman level | Yes: this is where the RB/WR/TE split is set, and it is fitted, not fixed |
| `matrix.RECENCY_HALF_LIFE` | None | No: the matrix is a benchmark; the wrap's challengers score half-lives 4 and 2 weekly |
| `qb_proj.HALF_LIFE`, `SEASON_WEIGHT` (1, 0.5, 0.25) | None; seasons | QB later weeks only (`model.qb_ros` ratios). Half-lives 8 and 16 tested in `reports/qb_passing.md`: 0.00% and −0.08% |
| Earlier tests | `reports/protocol.md` (blend 0 / 0.5 / 1 level; WR all recent −0.19%, z −2.1), `reports/own_model.md` section 4 (EW usage, best +0.06%, z 1.4), `reports/architecture.md` | Predate the Blend; redone here |

## 2. Method

- Rolling origin 2021–26; each week predicted from data before it; identical rows; paired SEs clustered by team-game; the no-change control scores exactly 0 (shown in each table).
- **Usage level** (`usage_grid.py`): each rule's share against the player's actual share in his next healthy game, as MAE. 9,430 WR, 5,896 TE and 4,922 RB rows. Shares are recomputed from a dump of `model.role`'s own primitives (`dump_roles.py`; the served share is reproduced to 5e-6).
- **Champion** (`champ_grid.py`): `vol` recomputed under each rule, own_model walked weekly (`own_model_exp.Runner`), league points.
- **Blend, quick** (`blend_lean.py`, `blend_level.py`): the served walk-forward number plus a lean fitted walk-forward on (recent − season) of points, expected points, usage and snaps at three recent windows. If the Blend under-weights recent form, this lean has a positive weight and gains. Also the ex-post curve of error against a fixed lean.
- **Blend, honest** (`refit_vol.py`): L2 and M1 refitted on the changed matrix at 4-week blocks, the champion member walked weekly on the same change, the rank-free recipe with its walk-forward shift, base against variant. Limits: block refits, not the weekly job; one tree seed; the rank member, RB's context stacks and the leans sit on top and are not refitted (they do not read `vol`).
- Event subsets and the player-season view as `scripts/own_views.py`.

## 3. Usage level: which split predicts the next game's share

% of share MAE gained against what is served (positive is better). Full tables with every subset: `.cache/recency/usage_grid.log`.

**WR target share** (served 25% window / 75% season)

| Season weight | All | Games 1–3 | Games 4–7 | Games 8+ | Window far from season (4+ games) | Seasons | 2026 |
|---|---|---|---|---|---|---|---|
| 0 (all recent) | −1.28% (z −3.9) | +2.72% | −2.47% | −5.49% | −11.17% | 2/6 | +0.02% |
| 0.25 | −0.17% (z −0.7) | +2.18% | −1.11% | −2.44% | −4.63% | 4/6 | +0.60% |
| 0.4 | +0.17% (z 1.1) | +1.69% | −0.55% | −1.17% | −2.04% | 5/6 | +0.70% |
| 0.5 | +0.26% (z 2.3) | +1.29% | −0.29% | −0.55% | −0.85% | 6/6 | +0.63% |
| 0.6 | +0.24% (z 3.5) | +0.83% | −0.12% | −0.18% | −0.12% | 6/6 | +0.43% |
| **0.75 (served)** | 0 | 0 | 0 | 0 | 0 | 6/6 | 0 |
| 1 (all season) | −0.89% (z −7.7) | −1.66% | −0.15% | −0.55% | −1.61% | 0/6 | −0.91% |
| window alone until 4 games, then 0.75 | **+1.03% (z 6.3)** | +2.72% | 0 | 0 | 0 | 6/6 | +1.93% |

**TE target share** (served 25 / 75)

| Season weight | All | Games 1–3 | Games 4–7 | Games 8+ | Window far from season | Seasons | 2026 |
|---|---|---|---|---|---|---|---|
| 0 | −1.78% (z −4.1) | +2.23% | −1.26% | −6.76% | −10.17% | 1/6 | +0.14% |
| 0.25 | −0.33% (z −1.1) | +1.97% | −0.08% | −3.16% | −3.52% | 4/6 | +0.98% |
| 0.5 | +0.25% (z 1.7) | +1.18% | +0.33% | −0.91% | −0.13% | 6/6 | +0.93% |
| 0.6 | +0.23% (z 2.6) | +0.76% | +0.28% | −0.42% | +0.19% | 6/6 | +0.66% |
| **0.75 (served)** | 0 | 0 | 0 | 0 | 0 | 6/6 | 0 |
| 1 | −0.90% (z −5.9) | −1.62% | −0.78% | −0.19% | −1.93% | 1/6 | −1.59% |
| window alone until 4 games, then 0.75 | **+0.75% (z 3.8)** | +2.23% | 0 | 0 | 0 | 6/6 | +1.53% |

**RB target share** (served: window alone)

| Season weight | All | Games 1–3 | Games 4–7 | Games 8+ | Window far from season | Seasons | 2026 |
|---|---|---|---|---|---|---|---|
| **0 (served)** | 0 | 0 | 0 | 0 | 0 | 6/6 | 0 |
| 0.25 | +1.01% (z 6.5) | −1.05% | +1.66% | +2.98% | +6.38% | 6/6 | +0.57% |
| 0.5 | +1.37% (z 4.5) | −2.45% | +2.76% | +4.94% | +10.51% | 6/6 | +0.88% |
| 0.75 | +1.21% (z 2.7) | −4.08% | +3.34% | +5.96% | +12.80% | 6/6 | +0.63% |
| 1 | +0.37% (z 0.6) | −6.01% | +3.34% | +5.61% | +12.80% | 6/6 | −0.37% |
| window alone until 4 games, then 0.75 | **+2.75% (z 7.2)** | 0 | +3.34% | +5.96% | +12.80% | 6/6 | +2.74% |

**RB carry share** (served: window alone): 0.25 season +0.59% (z 3.2); 0.5 +0.15%; 0.75 −1.25% (z −2.4); all season −3.48%. The window is about right for carries; the gate above applied to carries is −0.63%.

**Half-lives and shorter windows** (season games, exponential weights, replacing the blend; all rows):

| Rule | WR targets | TE targets | RB targets | RB carries |
|---|---|---|---|---|
| half-life 1 game | −2.84% (z −8.6) | −3.17% (z −7.3) | −0.75% (z −4.0) | +0.15% (z 0.8) |
| half-life 2 | −0.65% (z −4.1) | −0.52% (z −2.4) | +1.78% (z 8.9) | +0.57% (z 2.4) |
| half-life 3 | −0.23% (z −2.7) | −0.10% (z −0.8) | +2.35% (z 8.0) | +0.13% (z 0.4) |
| half-life 4 | −0.12% (z −2.5) | −0.04% (z −0.5) | +2.56% (z 7.4) | −0.27% (z −0.7) |
| half-life 6 | −0.09% (z −2.8) | −0.05% (z −1.0) | +2.67% (z 6.8) | −0.79% (z −1.7) |
| half-life 8 | −0.11% (z −2.5) | −0.08% (z −1.4) | +2.69% (z 6.4) | −1.10% (z −2.2) |
| last game only | −15.85% | −16.72% | −14.15% | −9.31% |
| last 2 games | −5.96% | −6.55% | −4.18% | −2.23% |
| last 3 games | −3.53% | −3.40% | −1.10% | −1.21% |

Reading: one game is noise (rule 3 holds); a receiver's share has a long memory (no half-life beats 25/75); a back's carry share has a short one (half-life about 2, as CLAUDE.md says) and his target share a long one.

## 4. Points: the champion (own_model) under each weight

% of points MAE gained against the champion as served. All variants: `python3 scripts/dev/recency/tables.py champ`.

| Variant | Pos | Pooled (z) | Seasons won/tied | 2026 (z) |
|---|---|---|---|---|
| control (no change) | RB, WR, TE | +0.00% (z 0.0) | 6/6 | +0.00% (z 0.0) |
| WR/TE season weight 0 | WR | +0.03% (z 1.85) | 6/6 | +0.05% (z 1.42) |
| | TE | −0.03% (z −0.81) | 4/6 | −0.04% (z −1.23) |
| 0.25 | WR | +0.02% (z 1.58) | 6/6 | +0.03% (z 1.4) |
| | TE | −0.01% (z −0.57) | 4/6 | −0.03% (z −1.14) |
| 0.4 | WR | +0.01% (z 1.42) | 6/6 | +0.02% (z 1.35) |
| | TE | −0.01% (z −0.57) | 4/6 | −0.02% (z −1.06) |
| 0.5 | WR | +0.01% (z 1.3) | 5/6 | +0.01% (z 1.32) |
| | TE | −0.01% (z −0.61) | 4/6 | −0.01% (z −1.01) |
| 0.6 | WR | +0.00% (z 1.04) | 5/6 | +0.01% (z 1.27) |
| | TE | −0.00% (z −0.63) | 4/6 | −0.01% (z −0.97) |
| 1 | WR | −0.00% (z −0.51) | 6/6 | −0.01% (z −0.93) |
| | TE | +0.01% (z 0.53) | 6/6 | +0.01% (z 0.7) |
| WR/TE half-life 1 | WR | +0.02% (z 1.52) | 6/6 | +0.03% (z 1.35) |
| | TE | −0.05% (z −1.54) | 4/6 | −0.12% (z −2.52) |
| half-life 2 | WR | +0.00% (z 0.76) | 5/6 | +0.01% (z 0.85) |
| | TE | −0.02% (z −1.3) | 4/6 | −0.05% (z −2.11) |
| half-life 4 | WR | −0.00% (z −0.23) | 6/6 | −0.01% (z −0.73) |
| | TE | −0.01% (z −0.81) | 5/6 | −0.00% (z −0.42) |
| half-life 8 | WR | −0.00% (z −0.47) | 5/6 | −0.01% (z −1.37) |
| | TE | +0.00% (z 0.44) | 6/6 | +0.01% (z 2.06) |
| last game only / last 2 | WR | +0.03% (z 1.41) / +0.03% (z 1.92) | 6/6 | +0.03% / +0.07% |
| | TE | −0.05% (z −1.01) / −0.05% (z −1.16) | 4/6 | −0.13% / −0.10% (z −1.99) |
| RB targets + carries, season weight 0.25 / 0.5 / 0.75 / 1 | RB | −0.01 / −0.02 / −0.04 / −0.05% (z −1.4 to −1.8) | 4/6 | +0.00 to +0.01% |
| RB targets only, 0.25 / 0.5 / 0.75 / 1 | RB | −0.00 / −0.01 / −0.02 / −0.03% (z −0.7 to −1.1) | 4–5/6 | +0.00 to +0.02% |
| RB half-life 1 / 2 / 4 / 8 (targets + carries) | RB | +0.01 / −0.01 / −0.02 / −0.02% (z 0.4 to −1.1) | 5–6/6 | −0.00 to +0.03% |
| **Candidate: window until 4 games, then 0.75 (targets; RB + WR + TE)** | RB | −0.00% (z −0.33) | 6/6 | +0.00% (z 0.07) |
| | WR | +0.01% (z 0.8) | 6/6 | −0.00% (z −0.12) |
| | TE | +0.01% (z 0.8) | 6/6 | +0.03% (z 1.02) |

- Everything is inside ±0.05%. The ridge reads `vol` next to `recent`, `om_shr`, `om_l2` and expected points, and re-weights around whatever the share rule does.
- WR shows a faint sign for a more recent share (+0.03%, z 1.9). It is 1/20 of the 0.5% bar, and at the Blend, where WR is actually served, the same change is −0.04% (section 6). The WR recipe has no champion member.
- Candidate, event subsets: WR games 1–3 +0.05% (z 2.6), games 8+ −0.02% (z −2.1, 0.001 points); TE returners +0.11% (z 1.4), new team +0.15%; RB teammate out −0.03% (z −1.2), new team −0.06% (z −1.0); QB change +0.00 to +0.06%. From 3 games, or with 0.5 or 0.9 after the gate: the same within 0.01%.

**Form inputs in the champion** (the built-but-unused EW fields, half-lives 1–4 games):

| Variant | RB | WR | TE |
|---|---|---|---|
| + EW points, half-life 1 / 2 / 3 / 4 | −0.04 / −0.01 / +0.01 / +0.01% | +0.00 / +0.01 / +0.01 / +0.00% | −0.09 / −0.10 / −0.08 / −0.06% (z −2.1 to −3.3) |
| + EW targets, 1 / 2 / 3 / 4 | −0.02 / +0.00 / +0.01 / +0.01% | +0.03 (z 1.4) / +0.03 / +0.00 / −0.02% | −0.11 / −0.05 / −0.01 / +0.01% |
| + EW carries, 1 / 2 / 3 / 4 | −0.04 / +0.00 / −0.01 / −0.02% | +0.03 / +0.01 / +0.01 / +0.00% | +0.02 / +0.02 / −0.00 / +0.00% |
| + all of them | −0.12% (z −1.7) | +0.00% | −0.20% (z −1.2) |
| season share input replaced by EW points, 1–4 | −0.04 to +0.01% | −0.01 to +0.00% | −0.16 to −0.21% (z −2.2 to −2.7) |
| EW usage inside the shares, half-life 1 / 2 / 3 / 4 / 6 | −0.07 / −0.03 / −0.01 / +0.01 / +0.01% | −0.06 / −0.04 / −0.03 / −0.03 / −0.04% | −0.10 / −0.06 / −0.05 / −0.04 / +0.00% |

**QB** (served by own_model; 2021–26):

| Variant | Pooled (z) | Seasons | 2026 (z) |
|---|---|---|---|
| + EW points, half-life 1 / 2 / 3 / 4 | −0.25% (z −1.4) / −0.09% / −0.05% / −0.05% | 4–6/6 | +0.57% (z 1.2) / +0.31% / +0.02% / −0.04% |
| last-4 mean replaced by EW points, 1 / 2 / 3 / 4 | +0.01% / −0.03% / +0.03% (z 0.1) / −0.12% | 5–6/6 | +0.67% (z 1.4) / +0.34% / +0.28% / +0.10% |
| + last-2 mean | −0.29% (z −1.8) | 3/6 | +0.21% |
| + season points a game | −0.37% (z −1.7) | 4/6 | −0.16% |
| + season share input | −0.56% (z −2.4) | 2/6 | −0.09% |
| drop the last-4 mean | +0.05% (z 0.4) | 5/6 | +0.20% (z 1.1) |

A QB's last one or two games helped in 2026 (+0.6%, z 1.2 to 1.4) and nowhere else; pooled it is level or worse. Not adoptable. Dropping the last-4 mean costs nothing, which says how little recent points carry at QB.

## 5. Points: does the served Blend under-weight recent form?

Served walk-forward number: RB 7,717 graded rows (MAE 4.474), WR 13,068 (4.453), TE 7,801 (2.951). A lean of weight b on (recent − season), b fitted walk-forward (LAD). All 20 candidates a position: `.cache/recency/blend_lean.log`.

| Lean on | RB | WR | TE |
|---|---|---|---|
| control | +0.00% | +0.00% | +0.00% |
| expected points, half-life 2 (registered primary) | −0.02% (z −0.7), 6/6 | −0.01% (z −0.6), 5/6 | −0.05% (z −1.2), 3/6 |
| expected points, last 4 | −0.02% (z −0.5) | −0.00% (z −0.1) | −0.03% (z −1.1) |
| points, last 4 | −0.07% (z −2.0) | −0.02% (z −1.4) | −0.03% (z −1.9) |
| adaptive: own weight in games 1–3 | −0.13% (z −2.4) | −0.09% (z −2.4) | −0.08% (z −1.2) |
| adaptive: own weight with a key teammate out | −0.03% (z −0.8) | −0.03% (z −1.1) | −0.06% (z −1.5) |
| adaptive: own weight after a QB change | −0.02% (z −0.4) | −0.03% (z −1.0) | −0.07% (z −1.3) |
| adaptive: own weight for returners | −0.04% (z −0.9) | −0.03% (z −1.2) | −0.03% (z −0.6) |
| adaptive: own weight when the gap is in the top fifth | −0.05% (z −1.4) | −0.03% (z −0.9) | −0.06% (z −1.2) |
| adaptive: games × gap (4 cells) | −0.26% (z −4.1) | −0.11% (z −2.2) | −0.13% (z −1.9) |
| three windows together | −0.07% (z −1.4) | −0.11% (z −2.1) | −0.12% (z −1.8) |

- No lean has a positive, stable weight. On points and expected points the fitted weights are small (latest fit: −0.04 to +0.06 of the gap) and their sign differs by position; the adaptive ones lose more because they fit more weights to nothing.
- **The ex-post curve** (the best fixed lean chosen with hindsight) has its minimum at 0 for every position, early and late season, and on the rows where recent and season differ most: served + 0.05 × gap is +0.04% at best, served + 0.2 × gap is −0.1% to −0.3% (−0.3% to −1.0% on the big-gap rows).
- **The split the data wants against the split we serve.** Write a number as season + k × (recent − season), on expected points over the last 4 games, players with 4+ games: actual points give k = 0.49 at RB, 0.31 at WR, 0.30 at TE. The served number gives 0.43, 0.30, 0.29. So in effect we already serve about 45/55 recent/season at RB and 30/70 at WR and TE on expected points, which is what the outcomes ask for. The leftover slope is +0.06 ± 0.06 at RB (not different from 0) and under 0.02 at WR and TE.
- **Toward this season's level instead** (`blend_level.py`: lean to his season or last-4 points average minus the served number): fitted weight −0.04 to −0.06; gains at most +0.06% (TE to season, z 2.0, a ninth of the 0.5% bar). On the tenth of rows where the season average is furthest above the served number (by 4.0 to 5.3 points), the mean result is 1.0 to 1.7 above served but the median is −0.27 to +0.15: the served median is right; those players' means are pulled up by big games.

## 6. Points: the Blend refitted on changed shares

| Variant | Pos | `vol` moved on | Recipe + shift, pooled (z) | Seasons | 2026 (z) | Most-moved fifth | L2 alone | M1 alone | Champion alone |
|---|---|---|---|---|---|---|---|---|---|
| control | all | 0 | +0.00% (z 0.0) | 6/6 | +0.00% | +0.00% | | | |
| Candidate (window until 4 games, then 0.75) | WR | 3,844 of 13,068 rows, 0.18 points | −0.01% (z −0.3) | 5/6 | +0.00% (z 0.0) | +0.04% (z 0.3) | −0.00% | +0.01% (z 0.2) | +0.01% (z 0.9) |
| All recent (season weight 0) | WR | 11,632 rows, 0.73 points | −0.04% (z −1.2) | 4/6 | −0.24% (z −1.6) | −0.11% (z −1.2) | +0.00% | −0.10% (z −1.4) | +0.02% (z 1.9) |
| All recent (season weight 0) | TE | 7,053 of 7,801 rows, 0.59 points | +0.01% (z 0.3) | 4/6 | +0.08% (z 1.1) | −0.02% (z −0.3) | +0.00% | +0.02% (z 0.2) | −0.02% (z −0.8) |
| Candidate | TE | 2,030 of 7,801 rows, 0.13 points | +0.02% (z 0.6) | 6/6 | +0.08% (z 1.0) | +0.04% (z 0.3) | +0.00% | +0.11% (z 1.4) | +0.01% (z 0.9) |
| Candidate with RB target share added | RB | 4,004 of 7,717 rows, 0.33 points | −0.05% (z −1.6) | 4/6 | −0.17% (z −2.1) | +0.02% (z 0.3) | +0.00% | −0.17% (z −2.1) | −0.00% (z −0.3) |
| Seed yardstick: nothing changed, M1 on seed 2 | RB | 0 | −0.02% (z −0.6) | 5/6 | +0.05% (z 0.4) | | 0 | −0.10% (z −0.9) | 0 |

Seasons, recipe + shift: WR candidate +0.04 −0.04 +0.01 −0.14 +0.05 +0.00; WR all recent +0.06 +0.01 −0.03 −0.15 +0.09 −0.24; TE candidate +0.03 +0.07 +0.01 −0.03 −0.05 +0.08; TE all recent +0.18 +0.11 −0.03 −0.13 −0.15 +0.08; RB −0.07 −0.03 +0.02 +0.08 −0.09 −0.17; seed yardstick −0.08 −0.09 −0.08 +0.09 −0.02 +0.05.

- L2 does not move at all: with about 1,740 columns, `vol` carries almost no weight of its own. M1 moves by tree noise (one seed).
- **The seed yardstick** is the same RB matrix with nothing changed and M1 on another tree seed: the recipe moves −0.02% pooled and up to 0.09% in a season, M1 alone −0.10% and up to 0.45% in a season. Every Blend result in this table is inside or next to that band, so none shows a real effect on points in either direction.
- All recent at WR fails the sound path (2026 z −1.6, pooled z −1.2). The champion's faint WR gain does not survive at the level that serves WR. All recent at TE is level (+0.01%), with the champion member worse (−0.02%, most-moved rows −0.10%).
- The candidate at WR and TE passes "sound and not harmful" (pooled z −0.3 and +0.6; 2026 z 0.0 and +1.0; most-moved rows z +0.3 and +0.3) and adds no points.
- With RB added, RB fails it (2026 z −2.1). The loss comes from M1 and not from the moved rows, the pattern of seed noise, but one seed cannot tell, so RB stays as served.

## 7. Does the best weight change early or late, or when usage has just changed?

- **Early against late: yes for usage, no for points.** Fitting k (the window's weight) walk-forward by games played gives about 1.2–1.5 in games 1–3 (all window, and a little more), 0.03–0.4 in games 4–7 and 0.2–0.3 from game 8. That is the candidate. On points the same rule is +0.01% (WR, TE) and −0.00% (RB).
- **When the window is far from the season: no.** A separate k for the top fifth of gaps came out the same as for the rest (0.47 to 0.49 against 0.46 to 0.52) and gained nothing; on those rows a more recent share is the worst choice (−11% at WR and TE with all recent). A big gap is mostly one or two noisy games, not a new role.
- **Teammate out, QB change, returner: no.** A separate k by event: WR +0.07% (z 0.5), TE −0.14%, RB no better than one k. On points, letting the ridge fit its own lean (`vol` under the window minus `vol` under the season, alone or × early, × big gap, × teammate out, × QB change) is −0.05% to −0.17% at RB and TE and 0 at WR. On the Blend, section 5's adaptive rows.
- **Shrinkage with a fitted strength against a fixed weight:** the fitted one-k rule (k about 0.48 at all three positions, pulled up by the early games) is +0.14% at WR, −0.13% at TE and +1.71% at RB on usage, each worse than the games gate. A fixed split behind a games gate beats every data-driven strength tried.

## 8. Player-season view (the Blend)

The tenth of player-seasons we under-rate most: WR bias +5.0, +4.7, +5.6, +6.6 points a game over games 1–4, 5–8, 9–12, 13+; RB +5.1, +4.7, +6.6, +4.0. It does not shrink as the season goes on, so it is not slowness to react. A walk-forward lean changes their late residual by 0.02 points (RB 6.02 → 6.00); a forced heavy lean (+0.5 × gap) by 0.26 to 0.34 points of about 6; games to halve the gap stay at 5. The breakout gap is level (role and news we lack: `reports/research_2026_11_29.md`), not recency weight.

## 9. What turning the switch on would change

- `model.SEASON_SHARE_MIN_GAMES = 4` (WR and TE; `SEASON_SHARE_POS` unchanged).
- Expected targets and target share on cards and in the wrap: a WR or TE in his first three healthy games of the season follows the window (last season's games at half weight plus this season's) instead of 75% on those one to three games. From game 4 nothing changes. Backs and carry shares do not change.
- Points: level (sections 4 and 6).
- `vol` changes on about 29% of WR rows and 26% of TE rows, live and in training. Before it goes on: rebuild `data/training` rows and the Blend's stores (owner's OK, then a `blend-train` push), and run a full check. Nothing was rebuilt or pushed here.
- The same switch can add RB (`SEASON_SHARE_POS`); section 6 says not to on today's evidence. A three-seed weekly refit would settle it.
- Tests: `tests/test_offline.py` `test_rule1_season_share_switch_is_off` (today's values, today's shares) and `test_rule1_season_share_switch_on` (the gate at 3 and 4 games, a back's target share blended when RB is added, carries never). `scripts/dev/mutate.py`: five deliberate breaks, five caught.

## 10. Tried and dropped

- Any fixed WR/TE split from all recent to all season on points: within ±0.03% at the champion; all recent −0.04% at the Blend (2026 −0.24%).
- RB season weight in target share, carry share or both, 0.25 to 1, and half-lives 1 to 8, on points: +0.01% to −0.05%.
- Exponential half-lives 1, 2, 3, 4, 6, 8 games in WR/TE shares: worse than 25/75 on usage at every half-life (−0.09% to −2.8%), level on points.
- Last 1, 2, 3 or 6 games as the window: −1% to −17% on usage.
- EW points, targets and carries (half-lives 1–4) as champion inputs, alone and together; EW points in place of the season share or the last-4 mean; EW usage inside the shares: all inside ±0.1%, TE mostly negative.
- QB: EW points, last-2 mean, season points a game, season share: −0.56% to +0.03%.
- Blend leans on recent minus season for points, expected points, usage and snaps at last game, half-life 2 and last 4; all three windows together; adaptive by games, teammate out, QB change, returner, gap size, games × gap: −0.26% to +0.01%.
- Leans toward this season's or the last 4 games' points level: at most +0.06%.
- Adaptive shrinkage (k fitted by games, gap size, games × gap, event) on usage: none beats the games gate; by gap size and by event add nothing.
- Gating carries as well as targets: −0.63% on RB carry share.
- The season in a back's target share (0.25 to 1, half-lives 2 to 8, the games gate): +1.0% to +2.8% on his target share, −0.00% to −0.03% on champion points, −0.05% (2026 z −2.1) at the Blend. Not adopted.
- Gate at 3 or 5 games, or 0.5 / 0.9 / 1 after the gate: within 0.2% of the candidate on usage, the same on points.

## 11. Limits

- The Blend refit is at 4-week blocks with one tree seed; the weekly job and the three-seed average would be a little tighter. The rank member, RB's stacks and the leans above the recipe were not refitted (none reads `vol`).
- The usage grid needs a later healthy game to score against, so a player's last game of a season is not a row.
- The Blend's stat windows hold PPR points; league scoring is applied to the target only.
- Later weeks (`later_weeks.py`, `qb_ros`) were not gridded: they hold next week's value flat, so they inherit whatever serves next week.
- The 0.5% bar is far above anything here; the largest positive effect on served points in this report is +0.06%.
