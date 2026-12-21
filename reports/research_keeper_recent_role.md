# Keeper prospect model: should a young receiver's recent role count more? (21 Dec 2026)

Owner (21 Dec 2026), on Pat Bryant (DEN WR, second season): "It shows 3% worth it for Bryant. That's a
mistake." Card choice: "Test recent role (Fable)". After the two games-played fixes
(`reports/keeper_prospect_games_fix.md`) he reads about 8.5%: dynasty rank WR50–57, 5 missed games and a low
early share outweigh his role since Week 11 (targets 4, 7, 8, 6, 9).

Script: `python scripts/research_keeper_recent_role.py` (offline, numpy). Registry:
`reports/registry/keeper_recent_role.jsonl`.

## Registered before scoring

**Question.** Does a young WR/TE's late-season role predict next season's Weeks 1–14 points beyond what the
prospect model already reads (points a game, games, draft capital, rookie, team scoring, last-4 points trend,
opportunity share for the season and the last 4 games; WR: dynasty rank and the off-season context)?

**Rows.** `keepers_fit.prospect_rows` exactly as the live fit builds them (first- or second-year players,
season s → Weeks 1–14 of s+1), WR and TE (the positions where the prospect model serves). Held out by target
season 2022–2026, each fitted only on earlier target seasons (`fit_prospect`'s ridge and weights). 2026's
target is now complete (Weeks 1–14 played), so it is scored in full.

**Trigger (point-in-time, his own season's games only).** Last 6 = his last six games of season s; before =
his games before those. The trigger fires when he has 9+ games (3+ before), his opportunity share
(`keepers.opportunity_share`'s definition: targets + carries over the team's) over the last 6 is at least
1.25× his share before, and the last-6 share is at least 0.10.

**Primary (the only adoptable form), `rise6`:** one added input at WR and TE: last-6 share − share before
when the trigger fires, else 0. Everything else unchanged.

**Judged on** the error in expected points above replacement (`keepers.expected_par`, the quantity the
prospect model was adopted on), paired row by row against today's model on identical rows, SE over rows
within a season, WR + TE pooled, through `protocol.verdict` (seasons 2022–26, latest 2026; targeted rows =
the rows where the trigger fires). Also reported, not deciding: raw-points MAE, the Brier score and said v
happened of `p_worth` at keeper rounds 7–10 (12 teams), each position alone.

**Diagnostics (registered, never adoptable):**
- `osh_l6`: add the plain last-6 share.
- `l6_for_l4`: last-6 share in place of the last-4 share.
- `ppg_l6`: add points a game over the last 6.
- `rise6_all`: last-6 share − share before for every 9+ game row (no 1.25× gate).
- `rise6_ppg`: the primary plus the points-a-game rise (last 6 − before) on triggered rows.
- `rise4`: the primary's form on the last 4 games (7+ games).
- `since_return`: share since his return from 2+ straight missed team games (3+ games since, 2+ before) −
  share before, when 1.25×+ and 0.10+.
- `rise6_mate`: the primary only where a teammate who held 15%+ of the team's opportunities in his "before"
  weeks played at most one of his last-6 weeks for the team (a departure or absence).
- `cut14`: the primary with every input cut at Week 14 (a December build's view; games scaled by
  `keepers.season_games`), against today's model on the same cut.

## Results (scored after the registration above, commit 5b6cb17)

613 held-out WR/TE rows (744 rows built; target seasons 2022–26). The trigger fires on 42 (9, 9, 7, 11, 6 by
season). Gain = today's error − the variant's, in points above replacement; + = the variant is better.

### What today's model leaves on triggered rows
- Mean of scored − projected: **+13.6 points (SE 8.0, z 1.7)** on the 42 triggered rows, −3.3 (SE 1.4) on the
  rest. So risers do tend to beat today's number, but not beyond noise on 42 rows.
- `p_worth` at rounds 7–10 on triggered rows: said 20%, happened 26% (42 players × 4 rounds; SE about 7
  points). Under 10% said: 3% said, 16% happened (77 row-rounds, about 19 players). 50%+ said: 69% said, 50%
  happened (24). The under-call sits at the low end (where Bryant is); the high end is over-called.
- All rows (said → happened): 0–10% 0.6 → 1.9 (2,164), 10–25% 16.4 → 15.5 (110), 25–50% 34.4 → 59.4 (96),
  50%+ 71.1 → 70.7 (82).

### Primary, `rise6`: **not adopted** (fails every path)

| Target season | Rows | Gain | z |
|---|---:|---:|---:|
| 2022 | 129 | +0.115 | 1.27 |
| 2023 | 118 | −0.172 | −1.46 |
| 2024 | 124 | −0.232 | −1.21 |
| 2025 | 126 | −0.229 | −1.10 |
| 2026 | 116 | −0.045 | −0.29 |
| **Pooled** (`protocol.verdict`) | 613 | **−0.113 (−3.7%)** | **−1.59** |
| Triggered rows | 42 | −1.339 (−8.9%) | −1.44 |

WR −0.095 (z −1.1), TE −0.145 (z −1.1); raw points MAE −0.09 (z −0.6); Brier of `p_worth` rounds 7–10 worse
(z −1.7; triggered rows z −1.1). Wins or ties in 2 of 5 seasons; worse on 2026. Sound path closed: pooled
z −1.59 and targeted z −1.44 are both under −1. Why it fails while the mean residual is positive: the fitted
weight is unstable on ~40 rows (WR 130 to 238 a unit of share, TE 251 to 404 between two fits), and it adds
most to rows already rated high: with it on, 50%+ said reads 72% said, 40% happened on triggered rows.

### Every variant run (diagnostics; none adoptable)

| Variant | Pooled gain | z | 2026 z | Triggered z | Seasons won/tied | Brier z | Reading |
|---|---:|---:|---:|---:|---:|---:|---|
| `rise6` (primary) | −0.113 | −1.59 | −0.29 | −1.44 | 2/5 | −1.71 | fails |
| `osh_l6` (add last-6 share) | +0.034 | 1.42 | 1.37 | 0.52 | 4/5 | 0.97 | level to slightly better |
| `l6_for_l4` (last 6 in place of last 4) | +0.024 | 1.25 | 0.56 | 1.32 | 5/5 | 1.89 | level to slightly better |
| `ppg_l6` | +0.015 | 0.45 | 1.05 | −0.62 | 3/5 | 0.15 | level |
| `rise6_all` (no gate) | +0.031 | 0.51 | 0.26 | −0.22 | 5/5 | −0.73 | level |
| `rise6_ppg` | −0.140 | −1.52 | −0.21 | −1.35 | 2/5 | −1.96 | fails |
| `rise4` | −0.062 | −1.24 | −0.60 | −1.60 | 4/5 | −1.25 | fails |
| `since_return` | −0.019 | −1.16 | −0.81 | −1.22 | 4/5 | −0.40 | fails (few rows fire; WR only) |
| `rise6_mate` | −0.004 | −0.85 | 0.92 | −1.00 | 4/5 | −0.94 | level; almost never fires |
| `cut14` (primary at a Week-14 cut, 575 rows) | −0.054 | −0.52 | 1.28 | 0.00 (32 rows) | 3/5 | 0.45 | level; WR −0.14 (z −1.3) |

Every triggered form (a jump in share, after a return, after a teammate left, with the points jump) is level
or worse. The plain longer window is the only direction with a positive sign (`osh_l6` z 1.4, `l6_for_l4`
z 1.3, Brier z 1.9), short of 2 SE and a diagnostic here, so it can't be adopted from this run. `cut14`
notes: team scoring and the dynasty rank are still the season-end values.

### Bryant and the 2026 class with the primary on (not wired; for the record)
Inputs as the live build's through Week 15 (points from nflverse on league scoring: the shared Sleeper cache
held no Week 15 lines); `p_worth` at round 7 for everyone, for comparison. Today's column reproduces
`keeper_prospect_games_fix.md` (Bryant 103.1, 8.5%).

| Player | Games | Trigger | Proj today → on | p_worth rd 7 today → on |
|---|---:|---|---|---|
| Tetairoa McMillan (WR) | 14 | – | 154.2 → 151.2 | 47.4% → 44.4% |
| Matthew Golden (WR) | 14 | – | 147.5 → 145.9 | 40.8% → 39.1% |
| Carnell Tate (WR) | 12 | – | 136.7 → 133.2 | 30.4% → 27.4% |
| Luther Burden (WR) | 14 | – | 133.8 → 132.3 | 27.9% → 26.6% |
| KC Concepcion (WR) | 14 | – | 114.3 → 112.1 | 13.9% → 12.7% |
| Emeka Egbuka (WR) | 12 | – | 114.0 → 112.4 | 13.7% → 12.8% |
| Tyler Warren (TE) | 12 | – | 111.5 → 109.2 | 23.4% → 20.5% |
| Harold Fannin (TE) | 14 | – | 111.5 → 108.2 | 23.3% → 19.4% |
| **Pat Bryant (WR)** | 10 | fires (share 6.6% before → 11.6% last 6) | **103.1 → 106.1** | **8.5% → 9.8%** |
| Antonio Williams (WR) | 12 | fires | 93.0 → 95.0 | 5.2% → 5.7% |
| Colston Loveland (TE) | 11 | fires | 86.8 → 99.0 | 4.2% → 10.8% |
| Malachi Fields (WR) | 14 | fires | 84.6 → 86.2 | 3.3% → 3.6% |

Refitted with the 2026 target season in (not the live recipe): Bryant 104.1 → 109.8, 9.1% → 11.6%. With
`l6_for_l4` instead: 103.1 → 100.8 (8.5% → 7.7%): his last 4 are a bigger share than his last 6.

**So even switched on, Bryant would read about 10–12%, not a possible keeper (25%).** His number is low
because of what the model reads everywhere, not a missing recency input: season opportunity share 9.8% and
11.6% over his last 6 (the class's top rows are at 13–17%), dynasty rank WR50–57, 10 of 14 games. The WR
model already weighs the last-4 share (168.7 a unit) above the season share (148.4).

## Verdict
- **`rise6`: not adopted; nothing wired, no parameter or page change.** Pooled z −1.59, 2026 z −0.29,
  triggered rows z −1.44, 2 of 5 seasons.
- The measured fact worth keeping: young WR/TE whose role rose late and whom the model rates under 10% were
  worth their round 16% of the time against 3% said (about 19 players). Too few to act on; it is a hypothesis
  for a calibration form (a floor or a wider spread on triggered low rows), not for a mean input.
- **Next to register (one each):** (1) `l6_for_l4` as the primary of a new run once the 2026 season is
  complete (it adds one season of rows; today z 1.25, Brier z 1.9, 5/5 won or tied); (2) a `p_worth`
  calibration form for triggered rows, judged on Brier.
- Limits: 42 triggered rows in five seasons; training reads each full season while a December build reads
  Weeks 1–15 (`cut14` is the check); the trigger reads his own games only (a teammate's departure in the
  off-season is already the WR model's `vac` input).
