# Fantasy Coach: full rules and evidence (archived from CLAUDE.md, 27 Nov 2026)

The short rules live in CLAUDE.md. This file keeps every detail and number as of 27 Nov 2026; later evidence goes in the relevant report in reports/.


A phone-first helper for my Sleeper fantasy football league. It reads league and NFL data, ranks my players and flags the risks behind start/sit and waiver calls. It never changes my lineup: Sleeper's API is read-only.

## League (orientation only: read live settings from Sleeper)
- Full PPR. Lineup: QB, RB, WR, WR, TE, FLEX (W/R/T), FLEX (W/R/T), K, DEF, four bench spots and one IR slot.
- Kicker scoring is distance-weighted: 3 points up to 39 yards, 4 for 40–49, 5 for 50+; a miss is −1.
- FAAB waivers with a $250 budget.
- Fantasy playoffs are Weeks 15–17. The top six teams go to the upper bracket.
- Keeper league: two keepers a season.
- Pull `roster_positions` and `scoring_settings` from the league endpoint instead of hard-coding them.

## Decision rules
These come from Week 11 of 2026. A matchup-first call started Dallas's third receiver (1 target) over the Chargers' top option (8 targets, 2 TDs).

1. **Volume before matchup.** Rank pass catchers by expected targets: target share × projected team pass attempts. A receiver's target share is mostly his own and survives a QB change, so it's 75% his share over this season's healthy games and 25% his last four healthy games, weighted to recent (`model.SEASON_SHARE_BLEND`; `reports/qb_change.md`: +2.8% on targets and +2.0% on points, better in all six seasons 2021–26). Running backs' carries still use the last four games while the blend is tested for them. Matchup only nudges the estimate, using the opponent's last five games, never season-long numbers.
2. **Game script.** Project pass attempts from the spread and total. Big favourites throw less once they're ahead. Flag a team's third receiver or second tight end as a volume risk when the team is favoured by 7 or more, however soft the matchup.
3. **One game is noise.** Flag games where the team threw 45+ passes, or where a teammate's absence inflated a player's role. Don't let those games drive the averages.
4. **Injuries.** Before inactives, rank on value × chance of playing, learned from 2020+ injury reports by status and final practice (e.g. questionable after a missed practice played 45% of the time), and show both numbers. Once a player is confirmed active, rank him on his healthy value and ignore the discount. Keep a re-aggravation note for back and soft-tissue injuries, because an active player can still sit after warmups.
5. **Late swap.** For each questionable starter, show his kickoff relative to the first lock and which player in a later game (e.g. Monday night) could replace him. Put a questionable late-game player in a flex spot whose backup plays later.
6. **Byes and playoffs.** Flag weeks where two or more starters share a bye, and show each player's Weeks 15–17 opponents. Check both before any waiver bid.
7. **News is outside the app.** Sleeper's injury status misses things like a coach announcing surgery. Show when each data source was last refreshed and link each player's news. I check news with Claude before each lock.
8. **Waivers.** Rank free agents by rest-of-season points a week (playoff Weeks 15–17 count 1.5×) over the player I'd drop, and run rules 1–6 on them too. Pair every target with a drop and show the gain. Stream a kicker or defense when one beats mine this week, and suggest a permanent switch when one is better for the rest of the season. Suggest a FAAB bid for every target, with the likely winning bid from this league's past winning claims, never above what I have left. Show when the next waiver run is, in SAST.

9. **Weekly wrap.** Once a week's last game is over, review it from a fantasy point of view: what the board projected before kickoff against what each player scored, my matchup result, and the lineup I started against the board's and the best possible. Explain each miss from the box score (inactive, touchdowns, role change, game script, efficiency) with what to watch next week. List scenarios (bench swaps, matchup-flipping lineups, free agents who'd have helped). Suggest model changes only with a measured, predicted improvement: on identical rows, re-run walk-forward, and recommend a change only when it is more accurate by more than 2 standard errors (paired, clustered by team-game) over the season so far, by at least 0.5% of the error, and not worse over the last four weeks. The no-change control must score exactly 0 ± 0 or nothing is recommended. The Wrap's Scorecard shows bias ± SE per position and the chance-of-playing Brier against "everyone plays", and warns on gaps of 2+ SE after 3+ graded weeks. Ideas the data can't test are listed with their share of the error, labelled as a ceiling, not a prediction.

## Data policy
- Use every season from 2020 to now for anything fitted or learned: team pass volume, points per touch, kicker and defense models, and bids (the league's Sleeper history starts in 2023).
- **Decision matrix:** the current season's share grows with its weeks: 0.6 × n/(n+10) of the weight after n weeks (10% after 2 weeks, 30% after 10, 37% after 16). Past seasons share the rest, each 0.7 of the one after it. Last season outweighs this one until about Week 10; after that this season counts most. Tested on every week of 2021–26 (`reports/calibration.md`), it was more accurate in every season, by a small margin: 0.3% of the error, z 5.3.
- **Every other fitted model** (team pass volume, points per touch, kicker and defense, script layer, returns, bids, keepers) still splits its weight current 50%, last season 20%, then 12%, 8%, 5%, 3% and 2% for 2020, however few games the current season has. Each moves to the ramp only once it's tested the same way.
- A player's role still comes from his last four healthy games (rule 1). Last season's games fill the window only when this season has fewer than four, at half weight, and the board says so.

## Decision matrix
**Our own model is the one we develop (owner, 26 Nov 2026).** `scripts/own_model.py` (no Sleeper input) gets every improvement, one tested step at a time. The matrix with Sleeper's input is a benchmark, like Sleeper's projection itself, and each position moves to our own model as soon as it's at least as good. Recent games matter most: players have good and bad spells, and the model should follow a hot or cold patch as far as the data shows it lasts.

**The objective is the fantasy points actually scored.** Every fit, weight, adjustment and test minimises error against actual points (league scoring on Sleeper's stat lines). Sleeper's projection is only a benchmark to beat and one input among many; nothing is tuned to agree with it.

Every free signal goes into one matrix per position; its weights come from what has actually worked, not from judgement.
- **Factors** (all known before kickoff): our volume model, Sleeper's own projection, last-4 average, expected fantasy points from usage (ffopportunity), red-zone and goal-line touches, team implied points, coach pass lean (pass rate over expected in neutral situations, following the head coach across teams), depth-chart rank, short week, wind, freezing, RB committee, yards after contact, broken tackles, drops (PFR), and game situation: team implied vs that week's average (log), spread, total, the opponent's fantasy points allowed to the position (last five games, shrunk), and vacated targets/carries from teammates listed Out or Doubtful (live boards use Sleeper's statuses until the nflverse report is out). QBs add the share of team targets out injured. K: our model, Sleeper's, implied points, dome, wind, freezing. DEF: our model, Sleeper's, opponent implied points, wind.
- **Situational adjustments as percentages:** the board shows game script, matchup, injuries around him and weather as % of the projection without them (e.g. "Game script +5%: shootout, total 55.5").
- **Our own projection vs Sleeper:** designs "own" and "own_split" leave Sleeper's projection out and predict the median (an offset per position and projection bin from training rows, because fantasy points are skewed). They add snap share, snap share × implied points and opportunity share × implied points, and for QBs the component projection (`qb_proj.py`) and expected-starter flag. DEF's live design is our own projection. **Every position runs on our prediction** (owner's rule): a design that is only Sleeper's number, as is or recalibrated, is scored as the benchmark but never chosen (`select_design.CANDIDATES`). Sleeper's projection can still be one factor among many. QB, DEF and TE now run on `own_model.py`, with no Sleeper input (see below). Before that, QB ran on "all" (every factor, Sleeper's projection one of them), level with own_model over 2021–26 (+0.05%).
- **Fit:** ridge regression on standardised factors, rows weighted by the data policy, only games the player played. Value = chance of playing × (intercept + Σ weight × factor). The board shows each factor's points.
- **Median, not mean, at QB/RB/WR/TE** (`matrix.CALIBRATE_POS`, `reports/architecture.md`): we're scored on mean absolute error, which the median minimises. So the live designs add a median offset per position and projection bin, from training rows of this season and last.
  - +1.43% of MAE pooled 2021–26 (z 11.2), better in all six seasons; our edge over Sleeper goes from about 1% to 2.5%.
  - By design the projection now sits about 1 point a player below the average outcome. Half of those who play score under it.
  - Sums keep the mean (`mean_pts` on the board, `matrix` value "mean"): team totals and win %, floor and ceiling ranges (fitted on the mean), league odds, and rest-of-season scaling.
  - The Wrap's scorecard checks these positions by the share who scored under the projection (about 50%), not by mean bias.
  - K and DEF are unchanged.
- **Faster learning** (`scripts/online.py`, `reports/architecture.md`): soft challenger weights that grow with evidence instead of all-or-nothing promotion are safe but, after the median change, add almost nothing (+0.04%). They're computed and shown, not applied. Reacting faster within a season (split prior strengths, forgetting) made things worse (−0.12%), and boosted residual trees are a WR/TE challenger (+0.2–0.3%, under the floor, worse at QB).
- **Design per position**, chosen by `scripts/select_design.py`: every factor in one RB/WR/TE model, a model per position, Sleeper's projection recalibrated, only factors that helped, Sleeper's projection as is, or our own model as is. Choices live in `reports/design_selection.json`.
- **Selection protocol (rolling origin, Nov 2026; `scripts/protocol.py`, `reports/protocol.md`):** every season from 2021 is predicted week by week, with factors and designs for each season chosen only on the seasons before it (seasons weighted equally; the data-policy weights were worse at RB).
  - A change is adopted only when it wins pooled by more than 2 SE and ≥0.5% of the error, wins or ties (within 1 SE) in at least 4 of 6 seasons, and isn't worse this season.
  - The weekly challenger loop stays season-so-far, but a promotion also needs a passing multi-season verdict in `reports/protocol.json`.
  - Over 2021–26, on rows rebuilt with today's rules, the chosen designs beat Sleeper's projection by 0.6% pooled (z 3.3), and by 1.3% on 2026 (z 3.5):

    | | QB | RB | WR | TE | K | DEF |
    |---|---|---|---|---|---|---|
    | Pooled vs Sleeper | −0.1% | −0.4% | +1.2% | +0.4% | +0.6% | +2.4% |
    | 2026 | −0.8% | +1.4% | +2.6% | +0.6% | −1.1% | +2.6% |

  - Reliably ahead only at WR and DEF. 2023 was bad everywhere but DEF.
  - Our own projection without Sleeper's input is 1.1% behind pooled, worst at RB, so the live designs keep Sleeper's projection as one factor among many. Own QB is now +0.9% vs Sleeper and only narrowly behind "all".
  - Tested and not adopted:
    - season-to-date shares for split backfields;
    - a returner adjustment (the earlier under-rating of players back from injury isn't in today's rows);
    - other rule-3 weights (0.5 / 0.9 kept; dropping noisy games is worse for WR).
- **Our own projection, no Sleeper input (`scripts/own_model.py`, `reports/own_model.md`):** the path to dropping Sleeper's projection entirely. It's kept beside the matrix, not replacing it.
  - Sleeper fields are stripped from every row before it fits, and no fallback reads one.
  - One ridge per position (data-policy weights) with median offsets. RB/WR/TE add history (points a game this season and last, last 2, TDs, games missed, returners, rookie and draft pick) and availability-adjusted components (his carry and target share among teammates expected to play × team volume × his points per touch).
  - Rolling origin 2021–26: +1.0% vs Sleeper pooled (z 3.6; RB −2.0%, WR +1.9%, TE +2.8%, DEF +2.5%), but −0.86% behind the live designs, nearly all at RB.
  - The board shows it as `own_pts`, and the Model card shows it against Sleeper's projection.
  - **Switch** (`data/own_switch.json`; QB, DEF and TE on): a position moves to it only when the owner turns it on. It must pass the rule or carry a written owner override; a test enforces both. The rule `own_model.switch_verdict` mirrors adoption: a pooled loss vs live under 0.5% and not significant (z ≥ −2), a win or tie in 4 of 6 seasons, and 2026 within 1 SE. QB and DEF qualify and are switched on (owner, 26 Nov 2026): their board values are our own projection with no Sleeper input. TE is on too, as an owner override (`owner_overrides` in the switch file): after the 28 Nov additions it fails the rule only on 2026 (z −1.04 against a −1 bar). WR now passes pooled and 2026 but wins or ties in only 3 of 6 seasons (needs 4): the next candidate. A switched position skips the TE script and QB-downgrade layers, because it was scored without them.
- **Two adoption paths for own_model** (owner, 27 Nov 2026; `own_model.adopt_verdict`). "If our data makes sense but doesn't approve our rating, it should still be included. It just means we are still missing things."
  - **2-SE path:** pooled gain over 2 SE and ≥ 0.5% of the error, a win or tie in 4 of 6 seasons, not worse on 2026.
  - **Sound and not harmful:** a change that models something real and measured is adopted when, rolling origin 2021–26 on identical rows, it isn't worse beyond noise: pooled z ≥ −1, 2026 z ≥ −1, and z ≥ −1 on the rows it targets.
  - Changes are combined per position, one form per idea. Each is kept only if the set still passes and the step isn't worse beyond noise.
- **Every evaluation, besides week by week and row by row, also reports** (`scripts/own_views.py`):
  - **Event subsets:** a QB change (first start for the team, a new starter, or a QB-index shift of 0.08+); a WR1/WR2/TE1/RB1 teammate out; a returner; a new team.
  - **Player-season view:** the top and bottom 10% of season-long residuals, with bias by game number, games until the residual halves, and the late-season residual.
  - Case studies (Kenneth Walker, JSN) only suggest hypotheses. Every hypothesis becomes a point-in-time trigger tested on all eligible player-weeks.
- **Adopted 28 Nov 2026 on the sound path** (`reports/own_model.md`):
  - conditional shares (RB, WR); QB-quality inputs (RB); usage weighted to recent games, half-life 6 (RB, TE);
  - the QB-downgrade layer inside own_model, TE included;
  - QB-specific team volume and catch rate, from each QB's career starts on any team, shrunk by draft group;
  - rule 3 conditional on the absent teammate's status (RB, WR; `model.NOISE_IF_BACK_ONLY_POS`);
  - a snap-share step-up trigger (all);
  - RB usage step-up, efficiency vs his prior, and slow-moving (Kalman) levels of points and opportunities;
  - WR Kalman opportunities, a new-team acclimation ramp, a team pass-rate shift and hot form.
  - own_model vs Sleeper is now +1.27% pooled (z 4.6), up from +1.0%.
  - Tested and not adopted: bell cow emerging, broken tackles and yards after contact, air-yards share, WOPR, cold form, faster adaptive levels, and game script × role.
  - QB-specific volume is real in the mean (the model misses most of it), but it doesn't lower MAE.
  - **Open problem:** over-performers stay under-projected by about 5–6 points all season (top 10% of player-seasons). Sleeper is 1.3 points closer on them; we're better on under-performers. Next idea to test: shrink less at the top for players high in both usage and efficiency.
- **Own-model ideas tested Nov 2026 and not adopted** (rolling origin 2021–26; every variant within ±0.25% of own_model; `reports/own_model.md`, `scripts/own_model_study.py`, `scripts/own_model_exp.py`):
  - **Teammate absences.** A WR1 out moves targets to his teammates, and the bump holds as long as he's out:
    - WR2: +1.56 targets a game (+28%);
    - TE1: +0.79 (+15%, +1.6 PPR).
    - Shares from the games played without him (conditional shares) added nothing over own_model's pro-rata reallocation (RB +0.09%, TE −0.07%).
  - **Rule 3 conditional on the absent teammate's status** (`model.NOISE_IF_BACK_ONLY`, off): logically right but accuracy-neutral.
  - **Form ("purple patch")** barely persists in points (residual lag-1 autocorrelation 0.03–0.10), but usage does (RB half-life about 2 games).
    - Exponentially weighted points, targets and carries, last-two deviation and streak counts were all within ±0.1%.
    - Replacing the season-long level with recent form made WR (−0.23%, z −2.5) and TE worse.
  - **QB quality inputs and the QB-downgrade layer on switched positions.** They help QB-change rows (+0.9% RB, +0.4% WR, +2.2% TE) but only +0.04% pooled, because those rows are rare.
- **Live-only signals** (no history to validate, so no weight): FantasyPros consensus ranks (weekly, rest of season, dynasty) and Sleeper trending adds. Shown beside our numbers.
- **Coach and scheme findings (2020–2026):** a head coach's pass lean carries from season to season (r = 0.45) and follows him to a new team (r = 0.42). An RB committee doesn't follow the coach (r = 0.17); it comes from personnel. Once Sleeper's projection is a factor, coach lean, depth chart, red-zone share and committee add little measurable accuracy, so their weights stay small. That's expected: Sleeper's projections already price them in.

## Data
- **Sleeper API** (free, read-only, no key): `https://api.sleeper.app/v1`. Endpoints: `/state/nfl`, `/league/{id}`, `/league/{id}/rosters`, `/league/{id}/users`, `/league/{id}/matchups/{week}`, `/league/{id}/transactions/{week}`. Fetch `/players/nfl` at most once a day because it's large. Stay well under 1,000 calls a minute.
- **nflverse** (free, on GitHub): weekly player stats (`stats_player/stats_player_week_{season}.csv`), team stats (`stats_team/stats_team_week_{season}.csv`), snap counts, injury reports, and schedules with kickoff times and spread/total lines (`nfldata/data/games.csv`, kickoffs in ET). Confirm the current season is published before relying on it.
- **Sleeper (unofficial, outside /v1):** weekly projections `https://api.sleeper.app/projections/nfl/{season}/{week}?season_type=regular&position[]=WR` (dated before kickoff, so usable point-in-time) and weekly stat lines `https://api.sleeper.app/stats/nfl/{season}/{week}?season_type=regular`. League scoring applied to Sleeper's stat lines matches Sleeper's own points exactly, so they are the "actual points" for every backtest. `/v1/players/nfl/trending/add` for trending adds.
- **More free data:** nflverse play-by-play (`pbp/play_by_play_{season}.csv`, aggregated and cached), depth charts, PFR advanced stats (`pfr_advstats/advstats_week_{rec,rush}_{season}.csv`); ffopportunity expected points (`github.com/ffverse/ffopportunity/releases/download/latest-data/ep_weekly_{season}.csv`); DynastyProcess FantasyPros ranks (`db_fpecr_latest.csv`); Open-Meteo forecasts for outdoor games (`api.open-meteo.com`, free, no key; past games use the schedule's recorded wind and temperature). No paid sources.
- **League scoring bonuses:** +1 per 40+ yard completion, reception or run, +1/+1 for 40+/50+ yard TDs, −1 per sack, −4 extra per pick-six, 200/400-yard bonuses. Weekly stats cover all but the TD-length and pick-six bonuses.
- **Player IDs:** DynastyProcess's public ID map (`db_playerids.csv`) links Sleeper ids to nflverse gsis ids. If the mapped id has no stats but a name match does, use the name match. A player we can't identify at all is flagged "unmatched" and never benched for it.
- Store kickoffs in UTC and show them in SAST (Africa/Johannesburg). ET kickoffs shift by an hour in SAST when US clocks change.

## Page layout (`reports/ui_review.md`)
- Each tab leads with the decision; details open in place. On phones the tab bar sits at the bottom, touch targets are at least 44px, and there's a light and a dark theme.
- **This week:** matchup odds, then **Lineup vs bench**: starters, bench and IR in one list with floor–ceiling bars on a shared scale. Close calls are flagged: a bench player within 10% of the weakest starter he could replace. Tapping a row opens the player card.
- **Waivers:** **Your moves** first, then compact target rows; returns, K, DEF, drops, league FAAB and the schedule are collapsed with one-line summaries.
- **What I'd do** (`scripts/suggestions.py`): the first card on every tab, at most three calls, each a short action with its reason one tap away, marked do now, worth doing or good to know. It reads the finished board (lineup close calls, matchup stakes, bye cover, Your moves, trade offers and the deadline, keepers, the wrap's misses) and is hidden when a tab has nothing to say.
- The page smoke test fails if the lineup comparison or Your moves isn't on the first screen.

## v1 (ship before Week 12's Thursday games)
- One static page on GitHub Pages, readable on a phone, with two views:
  - **This week:** every rostered player with slot, opponent, kickoff (SAST), injury status, target share (last 4), team spread and total, expected targets and flags. Then a suggested lineup and late-swap notes.
  - **Byes and playoffs:** a Weeks 12–17 grid showing bye clashes and playoff opponents.
- A Python script builds `data/board.json`. A scheduled GitHub Action runs it every 3 hours from Thursday to Monday at :10 past 01, 04, … 22 UTC. That puts a build about an hour after each waiver run (16:10 UTC) and one every morning (04:10 UTC = 06:10 SAST). Tuesday and Wednesday get a morning build plus one an hour after the run: 44 builds a week, within the free Actions minutes. The page only reads that file.
- `config.json` holds the league ID and my roster ID (11, "Questionable at Best"). No secrets are needed.
- Some weeks start before Thursday (Week 12 of 2026 opens on Wednesday), which the Tuesday/Wednesday builds cover.

## Acceptance test
Replay Week 11 of 2026 using data from before kickoff. The board must surface what we missed:
- McConkey's target rate compared with Flournoy's
- Flournoy as the third receiver on a big favourite
- McConkey's later kickoff, with a Monday-night fallback
- Pickens and Flournoy sharing the Week 14 bye

## How v1 applies the rules
- **Healthy game:** at least 20% of snaps and at least 60% of the player's usual snap share. A low-snap game followed by a missed game or an injury-report listing counts as a game he left hurt, and is left out.
- **Inflated role:** for receivers, a core teammate (15%+ target share over 3+ games) was out and the player's target share was over 1.5× his usual and at least 6 points higher. For running backs, a back with a 30%+ carry share was out and the player's carry share was over 1.5× his usual and at least 10 points higher. Only a teammate used at least about as much as the player counts (90% of his usual share): a WR1 out inflates the WR2 (Lamb out, Pickens soars), but a WR2 or WR3 out barely moves the WR1. A receiver being out never marks a back's game as noise.
- **Noisy games are down-weighted, not dropped:** a 45+ pass game or an inflated-role game stays in the four-game window at half weight (`model.NOISE_WEIGHT`). It happened, but it shouldn't drive the average. The weight (0, 0.25, 0.5 or 1) is being tested rolling-origin.
- **Held, not dropped:** a player whose team starts a QB making his first start for them (none in the last six games) is never a drop suggestion; wait a game to see. A QB with a start already (Milton, PHI) isn't new: judge the receiver on the games with him.
- **Second look (Waivers tab):** free agents our usage model rates over the drop while the blended model doesn't, with both numbers (e.g. a back returning from injury as the lead back).
- **Streams:** a one-week K/DEF stream may only drop a bench player worth no more than the best target still on waivers.
- **Pass attempts:** fitted on this season's earlier games, from the team's last five games (45+ pass games left out), the spread and the total.
- **Matchup:** targets the opponent allowed to the position over its last five games, capped at ±10%.
- **Lineup:** RB/WR/TE and QB ranked by the decision matrix's value (chance of playing × value if he plays). With two rostered at K or DEF, the one we project higher starts; Sleeper's starter stays when they're within 0.5 points. Adding one is a waiver move (rule 8). Without the matrix, RB/WR/TE fall back to the volume model.
- **Rest of season:** the volume model's later weeks, scaled by how the matrix rates the player this week (bounded to 0.5–1.5×).
- **Late swap:** covers questionable starters, and questionable bench players within 15% of the weakest starter. The suggested lineup adopts a rearrangement only when it costs 1 projected point or less.
- **Scoring:** the league's own `scoring_settings`, including return yards (1 point per 15) and 2-point conversions. Return points are shrunk toward zero (two empty games added) because they swing.
- **Future weeks:** books only post lines a week ahead, so later weeks use each side's points scored and allowed this season.
- **Kicker:** points = implied team points + dome, plus the kicker's own shrunk residual (accuracy and long-FG leg). Chance of playing comes from whether he kicked his team's latest game (0.96 if so, 0.17 if someone else did; learned from 2020+). That removed a −1.1 point/game bias that came from cut or replaced kickers.
- **Defense:** points = opponent implied points + the defense's recent sacks and takeaways, scored with the league's points-allowed and yards-allowed tiers.
- **Defense components (display only, `scripts/def_components.py`, `reports/def_components.md`):** each DEF card shows expected sacks, interceptions, fumbles, TDs and the points-allowed tier, the opposing QB's shrunk sack and INT rates, and his line starters out.
  - Findings 2020–26:
    - Sacks and INTs are half of an average DEF score, but of what's predictable before kickoff about 70% is the points-allowed tier, 23% sacks and 7% INTs.
    - Sacks follow the QB, not his line: movers keep their sack rate (r 0.43) and their new line adds nothing. Pressure-to-sack is a QB trait.
    - INT rate barely repeats (r 0.03).
    - Each opposing line starter out adds +0.16 ± 0.23 DEF points: too small to measure.
  - Rolling origin 2021–26: the component sum is no better than our DEF model (−0.47%). Using it as the model input gains +0.22% (z 1.4, 6 of 6 seasons), under the bar, so it's a challenger candidate, not a weight.
- **Waivers:** a target must have two healthy games and one in his team's last three. Drops keep at least 1 RB, 2 WR, 1 TE and 5 RB/WR/TE. A second K or DEF is a spare and a drop candidate (`waivers.spare_kdef`): it's worth only what it adds over the one with the better rest of season, week by week (max(0, spare − kept), playoff weeks 1.5×), so two defenses free a bench spot for a player. A pickup must add 0.5 points a week. K/DEF: stream at +1.5 this week, switch at +0.75 a week for the rest of the season.
- **Bid accuracy (2026, 193 winning claims, walk-forward):** the likely-winning-bid estimate is off by about $7.50 on average. It badly underestimates the few injury-driven bidding wars ($20+ claims miss by ~$24). Valuing claims by Sleeper's projection, or pricing injury replacements only against each other, didn't help (`scripts/bid_eval.py`, `reports/bid_eval.json`), so the page flags injury replacements in words instead.
- **Claim plan ("Your moves", top of the Waivers tab):** every suggested move as Sleeper claims, in the order Sleeper runs them (highest bid first; once a drop player is gone, the remaining claims with that drop fail).
  - The best RB/WR/TE target with its own drop.
  - A rest-of-season K/DEF switch that drops the current one. Its bid aims to beat this season's contested claims at that position (two or more teams claiming the same player in the same run), but is capped at what the switch is worth to my lineup and at 40% of my FAAB.
  - The RB/WR/TE step must be a non-bench target. A K/DEF switch or stream worth under $1 isn't claimed.
  - This week's K/DEF stream: up to three claims stacked on one bench drop, with strictly descending bids so they're tried in order. A free agent within 0.5 points of the best claim is taken now instead (no bid, no bidding war), and the stack is listed as the alternative.
  - The plan shows which defense starts in each outcome, and its total spend counts one claim per stack.
  - In 2026, uncontested DEF claims won for a median of $1, contested ones for $8–18.
- **Our number first:** every projection on the page is ours. Sleeper's projection (`sleeper_pts`) and our own without Sleeper's input (`own_pts`) are shown small beside it. A per-position note gives our error against Sleeper's on the same games, on this season's untouched weeks (`board.accuracy`, from `reports/design_selection.json`), and says so plainly where we're behind.
- **Decision table for each move (`scripts/stakes.py`):** a point this week isn't worth a point in Week 16, so each claim in Your moves is scored on the owner's goals, week by week.
  - **Goals** (`config.json` `goals`, default playoffs 1, title 1, avoid last 0.5): goal value = playoffs × Δ playoff odds + title × Δ title odds + avoid_last × Δ odds of not finishing last in the regular season. If the playoffs slip away, not finishing last is the next goal.
  - **Last place comes from the toilet bowl** (Sleeper `losers_bracket`, checked against 2023–25):
    - Seeds 7–12 play a mirror of the championship bracket where the loser advances.
    - Week 15 is 7 v 10 and 8 v 9. Seeds 11 and 12 (the worst records) get byes and play the round-1 losers in Week 16.
    - The two Week 16 losers meet in Week 17, and that game's loser finishes last.
    - Sleeper records the game's loser as the bracket's "w".
    - `league_sim` simulates it: `last_prob`, `last_if_win` / `last_if_lose` for each regular week, and `playoff_swing` for Weeks 15–17 in either bracket.
    - So playoff-week points count toward avoiding last too.
  - **Regular-season week:** points gained × the win-probability slope at that week's margin (normal, σ from the simulated score spread) × the goal gaps between winning and losing that week.
  - **Playoff week:** title chance × slope at an even game ÷ ½.
  - **Options:**
    - Claim now.
    - Wait for the first run after the dropped player's game. That keeps this week's points but loses him if another team claims him first. It's offered when the move costs this week and he wouldn't start this week.
    - Skip.
  - **Chance he's taken first:**
    - Start from this league's adds a daily run at his position this season (`waivers.claim_rates`: claims off the main day plus game-day free adds).
    - Multiply by his share of the position's waiver interest (Sleeper trending adds among the targets).
    - Apply that over the runs before the wait run.
  - **Advice:** the best option by goal value.
  - Week 12 of 2026: Strange for the Browns now costs 1.0 pt this week. About 15% he's claimed before Wednesday, against a much higher break-even, so wait for Wednesday 2 Dec.
- **Market price:** each past winning bid is turned into a share of the league's average FAAB left at that moment. The 12 nearest claims at the same position by role value (current season weighted most) give the likely winning bid and its 25–75% range in today's money.
- **Bids follow what he's worth to my lineup (`scripts/bid_value.py`, `reports/bid_value.md`):**
  - For each remaining week, my best lineup is filled with and without him. Points count over the player he'd push out of the LINEUP, not over the bench drop.
  - Later weeks are simulated with measured week-to-week drift and a 6–14% chance of a zero (injury, benching). From next week, depth is counted only over the 4th-best free agent at the position.
  - Playoff weeks count 1.5 × my playoff chance.
  - Classes: starter now, starter soon, future (rookie, rising, or keeper value) and bench. A bench player is capped at $1, whatever similar players went for.
  - **Need:** a player who fills a slot I can't fill is worth the whole slot.
  - **Price per starter-week:** FAAB left ÷ weighted weeks left. That's $14.7 at Week 1, the owner's $250 ÷ waiver weeks ≈ $15, confirmed by the league: a paid start cost $10.7–17.4 in 2023–25.
  - **Bid:** skip under $1; $1 when worth less than the market ("not worth chasing"); up to the 90th percentile of similar winning bids when he fills a need; up to the 75th percentile when he starts now; about 10% over the likely winner when he starts later. Always capped at his value to me and my FAAB.
  - **Backtest** (570 winning claims 2023–26, walk-forward): about 60% of paid claims in this league never started, two thirds of all FAAB. The rule moves spend toward starters (93% started that week), cuts spend on never-starters by 58%, and wins useful pickups 94% vs 90%. It's no better in bidding wars.
  - The page shows each target's class, the weeks he'd start, points over my lineup, his worth to me, the market price and the suggested bid. Targets sort by worth to my lineup.
- **Returning first choices:** waivers rank on rest-of-season value adjusted for an absent first choice coming back (`scripts/returns.py`). The return curve (chance he's back by each coming game) is learned from 2020+ absences by status, games missed, position and body part; the fill-in keeps a learned share of the role afterwards. On untouched 2026 weeks this was 23% more accurate for fill-ins and 42% for the absent players. Targets it pushes down are listed with the reason (Knight behind Love's return).
- **Defense streams:** the Defense card shows how streaming at the 1.5-point margin has gone in the backtest (`reports/kdef_qb.json`) and flags a season under 50% or not gaining points (2026: 42% of 26 streams, −0.02 a team-week; 2025: 76%).
- **Floor and ceiling:** each player's 10th, 50th and 90th percentile come from the actual ÷ projection distribution by position and projection level (2020+, point-in-time); not playing is a separate zero from the chance of playing. Matchup win % simulates 20,000 weeks with same-game correlations (QB–WR +0.27, DEF vs the QB it faces −0.55) in `scripts/sim.py`.
- **League odds (League tab):** playoff, bye, title and last-place (toilet bowl) odds from simulating the rest of the season with every roster's best lineup, the schedule and the median game (`scripts/league_sim.py`). Backtested on 2023–25: Brier skill +27% for playoffs, +21% byes, +5% title.
- **Keepers (rules from 2027, owner and commissioner's 2026 survey; `scripts/keepers.py`):**
  - Two keepers a team; two may play the same position.
  - A player can be kept at most two seasons in a row, and the limit follows the player across teams: kept in 2025 and 2026 means back in the pool for 2027.
  - A keeper costs the round before the one he was drafted (or kept) in. That round survives drops and pickups by anyone; the drop-and-re-sign loophole is closed, so Caleb Douglas, drafted in round 11, is a 10th-round keeper whoever holds him.
  - An undrafted pickup costs round 7; trades carry the cost; first-rounders can't be kept.
  - A team without its pick in that round (traded away) can't keep him. Two keepers on one round need two picks there.
  - **Trading a pick back** (`keepers.reacquire`): a player who needs a pick I've traded away is suggested only when keeping him beats the pick: his value over the pick, less what the pick costs (the pick chart × what this league has paid in pick-only trades, 1.00× in 3 trades since 2023). Caleb Williams needs a 6th: +2.2 next-season points, just worth it. Warren is not (−2.9). Pick-for-pick offers give the other side at least 95% of the chart value they give up.
  - Draft rounds are read from the draft (13); the league's `draft_rounds` setting is stale.
  - The old rule (drops reset the cost) is kept for history: it fits 47 of 51 past keepers.
  - Value = projected next-season points over replacement minus the value of the pick given up.
- **Trades tab (`scripts/trades.py`, `reports/trades.md`):**
  - **Deadline:** Week 12 is the last trade week. Sleeper locks trades when Week 12's last game ends; with the league's 1-day review, get a trade accepted by about Monday 06:45 SAST.
  - **Value:** for every rostered player, points over a waiver pickup for the rest of the season (playoff weeks 1.5×, the matrix's mean). It's measured through each team's best legal lineup each remaining week and weighted by how much a point a week moves that team's title odds (league_sim, bounded 0.3–3). Keeper value is added at 0.30 a point; the exchange rate comes from the league's 30 past trades, a weak fit.
  - **Picks and FAAB:** draft picks are valued on the pick curve × 0.30; FAAB is valued by what it can buy on waivers this week.
  - **Chart:** recomputed every build. History is kept in `trade_values_history.json` (ledger dir), and past weeks are graded against the points scored since.
  - **Offers:** for targets (`config.json` `trade_targets`, default Caleb Douglas) and as ideas: 1–3 players a side plus picks or FAAB, with both rosters legal and K/DEF never offered. An offer must gain me points and cost the other team no more than max(3, 5%) by its own values, so it's realistic.
  - **Trade tools (`scripts/trade_tools.py`, `reports/trade_tools.md`):**
    - **Suggested trades:** every realistic offer from the search, ranked by my gain and tagged: fills a weak spot, playoff weeks (+3 over Weeks 15–17), buy low / sell high (our ROS positional rank vs FantasyPros', 6+ places; display only), keeper upside, frees a bench spot. The best simple swap and the best of each tag show first; at most 2 per team, 10 in all. "What I'd do" on Trades leads with the top one.
    - **Search:** every QB/RB/WR/TE on another roster, with his worth to me and to his owner, and the top 3 realistic offers (him alone or with one teammate, for 1–3 of mine, plus a pick or FAAB when it balances), or why there's none. 25-second budget; about 11 s live.
    - **Analyser (client-side):** for an offer someone sends me. The page runs the same lineup, lock, drop, keeper and contention model in JS on `board.trades.engine` (a rounded universe that the Python also uses). Accept at +1 point or more; decline below −max(8, 25% of what I give); in between, counter with the one change they'd like best that gets me +1 within their tolerance. `tests/test_trade_tools.py` runs the JS under Node against `trade_tools.analyse`.
  - Past trades (30 since 2023) are valued point-in-time and graded afterwards. The side our chart favoured outscored the other in 8 of 13 clear calls, a small sample.
- **QB context and team state (display only):** each receiver's starting QB, whether he's new, his quality against what the receiver played with; each team's playoff odds, elimination, tank signal and form. None earned a weight: 232 paired team-state tests and the QB-context tests found nothing above the bar, because Sleeper's projection and the lines already price them in. Shown as chips.
- **QB against the defense (display only, `scripts/def_absences.py`):** each QB card shows the component projection's dropbacks, sacks and rushing, the opposing defense's allowed rates, and its key pass rushers or defensive backs who are out (e.g. Hutchinson, Week 12 of 2026). Tested on 2025 and confirmed on 2026 (`reports/qb_defense.md`); none of these earned a weight:
  - defensive absences in the opponent rates (+0.05% on 2025);
  - a sack-tendency × pressure interaction;
  - script-dependent QB rushing (worse on 2026);
  - an extra drop-off for big favourites.
  Defenses missing 30% of their pressure have allowed sacks ×0.95, pressure ×0.89 and touchdowns ×1.05.
- **QB quality for receivers (`scripts/qb_quality.py`, `reports/qb_quality.md`):** "how good" a QB is = a rolling ridge of EPA per dropback and his receivers' points per target with him. It's shrunk (100 dropbacks) toward a backup-level prior by draft round, and it beat 12 other measures in all six seasons.
  - The effect is real and large: a top-5 vs a bottom-5 QB is worth about +2.7 PPR a game to a 25%-share WR (+1.6 from points per target, +1.1 from volume).
  - Case studies: JSN 14.7 → 21.2 PPR a game from Geno Smith to Darnold, of which the QB explains about +1; Smith 1.80 → 0.76 points per target with Milton.
  - It doesn't make projections more accurate across 2021–26: recent numbers and Sleeper's projection already carry it. So it's shown on every receiver's card (the QB's percentile among starters and his points effect) and runs as challenger groups `qb_quality` and `qb_up`, with no weight.
  - Sleeper under-reacts to QB upgrades (WRs 1.18×, RBs 1.38× its projection after one); our board doesn't (0.99× WR, 1.10× RB), so upgrades get no adjustment. Applying Sleeper's gap to our board would over-project by ~14%.
  - **QB downgrade layer** (`qb_quality.qb_upgrade_adj`, `data/qb_upgrade_params.json`, `reports/qb_upgrade.md`): our board over-projects after a downgrade (RB 0.90×, WR 0.94×). So RB and WR projections get mult = 1 + b × QB drop, when the drop is 0.08+ on the QB index.
    - b is shrunk by its evidence (an estimate at 2 SE keeps 80%) and fitted rolling-origin on actual points; mult is capped at 0.85–1.30.
    - It cuts the bias on those rows (RB −0.60 → −0.33 pts) without hurting all-rows error. Small and rare (about 1 row in 8).
    - It shows as "QB downgrade −8%: Milton in for Hurts" among the board's situational adjustments.
  - QBs who take over mid-season don't measurably improve over their first starts (`reports/qb_change.md`).
- **QBs who aren't the expected starter (Nov 2026, `reports/qb_passing.md`, `reports/qb_rushing.md`):** most of our QB gap to Sleeper is backups and surprise starts, not passing or rushing. Our expected starters on full games were already better than Sleeper's pooled over 2021–26.
  - A non-starter now gets his backup share of a full game: the weighted median of actual ÷ projection, 0.09 with no starter news and 0.68 when the starter is Questionable. That's +1.4% pooled 2021–26, every season.
  - Our own QB projection is now level with Sleeper's over 2021–26 and 2.5% behind on 2026.
  - A QB listed first on another team's depth chart before kickoff is projected as that team's starter (Flacco 2025, Cousins and Brissett 2026).
  - A QB's chance of playing comes from the depth chart, status and practice (`qb_avail.py`). Brier score 0.04–0.13, against 0.23–0.30 for the old status table, which treated healthy backups as near-certain to play. An expected starter with no status is about 0.95.
  - The chance he starts given he plays (`qb_av`/`qb_ps`) adds nothing on top of the backup share (+0.003 ± 0.009), so it's a challenger group (`qb_avail`), not a factor.
  - Our own QB projection, rolling origin: level with Sleeper's over 2021–26 (7.95 vs 7.97), 1.7% behind on 2026 (8.17 vs 8.03).
  - Sleeper's QB files carry timestamps after kickoff, so its edge on surprise starts may include late news.
- **Own QB projection:** `scripts/qb_proj.py` builds QBs from attempts, efficiency and rushing. It is 4.5–6.8% more accurate than our previous own QB model and still ~4.8% behind Sleeper, so it runs as a challenger.
- **Known biases (2021–26, `reports/calibration.md`):** Sleeper over-projects the top of the QB range (25+: −2.9 ± 0.9) and TE range (15–20: −2.3 ± 0.7); players projected under 3 average more than projected because the distribution is skewed. Draft capital adds nothing except perhaps a small TE effect (a challenger).
- **Who can be added now (daily waivers, Sleeper `daily_waivers` on):**
  - Nobody is a free agent: every add is a claim processed at the next daily run (07:00 Pacific, 17:06 SAST), until the week's last game.
  - A claim only helps this week at a run before his game kicks off; the board lists those runs per player.
  - Exception: on a player's game day, once that day's run has gone through, he's a free add until his kickoff (a Sunday 20:00 SAST player is free after Sunday's 17:06 run).
  - "Your moves" plans the later runs too. For each next run it lists the claims to repeat if today's fail, the ones that are now too late, and the next-best non-bench players still claimable (`waivers.later_runs`).
  - Without daily waivers, the old rule applies: nobody is free from the kickoff of the week's last game until the next run; otherwise a player locks once his game kicks off.
- **Waiver timing:** learned from when past claims processed. The main run is Wednesday, with daily runs Thursday to Sunday, at 07:00 Pacific (17:06 SAST after US clocks change, 16:06 before). A player locks to waivers once his game kicks off; a dropped player waits a day.

## Weekly wrap (`scripts/wrap.py`)
- Built by the scheduled run once the week's last game is 4+ hours old, cached for a day (the experiments take ~2 minutes). Shown on the Wrap tab.
- Projections come from the matrix fitted only on earlier weeks, so they are what the board would have shown.
- Experiments: switching the design for each position, and training changes (recent weeks weighted more, more or less weight on this season). Results are comparable only on the same rows; the control experiment guards that.

## Running it
- `python scripts/build_board.py` builds `data/board.json` for the current week. Use `--week N` to choose a week, or `--replay N` for a pre-kickoff replay.
- Tests (`python -m unittest discover tests` runs them all):
  - `tests/test_offline.py`: every rule against a synthetic league (`tests/fixtures.py`). No network; gates every deploy.
  - `tests/test_page.py`: renders the page in headless Chromium (`tests/smoke.mjs`) with a full, a degraded and a stale board, and with the live board. Fails on any JS error, missing section or sideways scroll. Needs Node + Playwright; gates every deploy.
  - `tests/test_matrix.py`: the decision matrix and its point-in-time features on synthetic data (no network; gates deploys).
  - `tests/test_week11.py` and `tests/test_waivers.py`: the acceptance replay and waiver checks on live data. They warn in CI without blocking, because real data shifts week to week, and run on pull requests and manual runs only (~10 minutes; private repos get 2,000 free Actions minutes a month, and a scheduled build takes ~8).
- The deploy gate also runs `tests/test_wrap.py`, `test_stats.py`, `test_kdef.py`, `test_script_adj.py`, `test_sim.py`, `test_qb_context.py`, `test_ledger.py`, `test_team_state.py`, `test_league_sim.py`, `test_qb_proj.py`, `test_returns.py`, `test_keepers.py`, `test_calibrate.py`, `test_challengers.py`, `test_def_absences.py`, `test_qb_rush.py`, `test_protocol.py`, `test_qb_quality.py`, `test_online.py` and `test_trades.py` (all offline).
- `.github/workflows/board.yml` runs the offline tests, builds the board, runs the browser test, then deploys to GitHub Pages (Source: GitHub Actions) from `main` only. Pull requests run the same build and tests without deploying. If anything gating fails, nothing deploys and the last good board stays up; the page warns once a board is over 8 hours old.
- A failing section (kicker/defense models, waivers, an old season's data, snap counts, injury reports, the ID map) doesn't stop the build: the board leaves it out and says so at the top of the page.
- Live site: https://louis-swanepoel1.github.io/nfl_fantasy/
- Backtest and model selection (run locally; not in CI because they take ~30 minutes):
  - `python scripts/matrix.py build 2020-2026` caches factor rows; `python scripts/matrix.py pack 2020-2025` writes finished seasons to `data/training/` (committed, so CI never rebuilds them).
  - `python scripts/select_factors.py`, then `python scripts/select_design.py`: choose on last season, confirm on this one.
  - `python scripts/backtest.py --weeks 2-10`, then `python scripts/report.py`: week-by-week "what the board would have said" against actuals, in `reports/backtest_<season>.md`.

## Engineering practices
- **Point-in-time or nothing.** Every input carries the moment it was known: stats only from earlier weeks, depth charts dated before kickoff, that week's pre-game injury report, Sleeper projections dated before the games. A feature that can't be dated doesn't get fitted (expert ranks and trending adds are display-only).
- **Walk-forward validation.** Each week is predicted by a model fitted only on what came before it. No random splits.
- **Separate selection from reporting.** Factors and designs are chosen on last season and confirmed on this season. Results on the weeks used for choosing are never quoted as accuracy.
- **Beat the baselines.** Every change is measured against Sleeper's free projections, the last-4 average and the previous model, on mean absolute error, rank correlation, and decisions (lineup points, waiver picks, streams). Report what got worse as plainly as what got better.
- **Evidence before weight.** A factor earns weight only by lowering out-of-sample error; tried-and-dropped ideas are recorded in `reports/`.
- **Tests gate deploys.** Offline tests on synthetic data (`tests/test_offline.py`, `tests/test_matrix.py`) and the browser smoke test must pass; live-data tests warn. New rules or sources get an offline test; deliberately breaking a rule must fail a test.
- **Small, explainable models.** Standard library only at runtime, ridge regression over factors anyone can read, and the page shows every factor's contribution.

## Learning loop (week over week)
- **Prediction ledger** (`scripts/ledger.py`): every scheduled build on `main` records the week's projections, ranges, chance of playing, lineup, late swaps, waiver targets and bids, K/DEF advice and matchup odds on the `ledger` branch. A player's entry freezes when his game kicks off and the decisions freeze at the first lock, so grading uses what was published, never a recomputation.
- **Champion and challengers** (`scripts/challengers.py`): the live design per position is the champion. Each challenger adds one variable group (`matrix.CHALLENGER_GROUPS`) or is one of our own designs. Groups include form against the coming matchup (last 2 vs last 6, × opponent allowed), usage trends, man/zone coverage, a QB on a contender, a kicker in the cold late in the season, a DEF facing an eliminated team, and rookie WRs late in the season.
  - Every week the wrap scores them on identical rows, grading the ledger's published numbers where they exist.
  - **Watch** at 1 SE: shown on the Wrap tab, no weight.
  - **Promotion:** more than 2 SE and ≥0.5% over the season so far, ahead over the last four weeks, still ahead with its best week left out, at least four graded weeks, and at most one per position per week. A 1 SE promotion bar was tested on 2022–26 and gained nothing (+0.03%); 40% of what it promoted didn't help the next season.
  - Decisions are logged to `challenger_log.json` on the `ledger` branch (`reports/challenger_log.json` for local runs). A qualifying promotion is applied with `python scripts/challengers.py --apply`, which rewrites `reports/design_selection.json`.
- New ideas enter as challengers, never straight into the champion.

## Team of agents
Larger work is split across specialist agents working in parallel in their own git worktrees, managed by a chief-of-staff session that sets scope, owns integration (`matrix.py`, `model.py`, `CLAUDE.md`) and merges. Each agent owns specific files, gets a written brief (task, data, deliverables, tests, what not to touch, report format), commits in its worktree branch and never pushes. Agent worktrees live in `.claude/worktrees/` (git-ignored).

## Working agreement
- Build in small slices. Run each slice against live data before calling it done.
- Propose a plan before any large change.
- When a rule changes, update this file, not just the chat.
- Every new rule or data source gets an offline test in `tests/test_offline.py` (extend `tests/fixtures.py` as needed), and the page smoke test must pass.
