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

## Results

(not scored yet)
