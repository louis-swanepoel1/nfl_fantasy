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

---

# Part 2: CLAUDE.md in full (moved 4 Dec 2026)

CLAUDE.md was cut to the rules on 4 Dec 2026 (owner: "You can, as long as you point agents at it for the relevant jobs/tasks"). Below is its full text as it stood, section by section, with every evidence number, tested-and-dropped list, owner quote and example. A pointer in CLAUDE.md such as "(d: Model › Injury news)" names a section here by the first word of its `##` heading (League, Model, Rules, Adoption, Data, Page, Build, Tests, Working agreement) and the bold lead of the bullet. Where the two differ, CLAUDE.md is the current rule.

## Intro (CLAUDE.md)

A phone-first helper for my Sleeper fantasy league. It reads league and NFL data, ranks my players, and flags the risks behind start/sit, waiver and trade calls. It never changes my lineup (Sleeper's API is read-only).

- **Full rules and evidence:** `reports/rules_detail.md`, archived 27 Nov 2026. Read a section there only when the task needs it.
- **Open requests in priority order:** `BACKLOG.md`.

## League (CLAUDE.md)
Read live settings from Sleeper (`roster_positions`, `scoring_settings`); never hard-code them.
- **Format:** 12 teams, full PPR.
- **Lineup:** QB, RB, WR, WR, TE, FLEX, FLEX, K, DEF, with 4 bench spots and 1 IR slot.
- **Kickers:** distance-weighted.
- **Waivers:** FAAB with a $250 budget, and **daily waivers**:
  - Every add is a claim at the 07:00 Pacific run (17:06 SAST), until the week's last game.
  - On a player's game day, after that day's run, he's a free add until his kickoff.
  - A pickup who can't be added before his game this week kicks off is compared with his drop from next week, and doesn't "start this week" (`waivers.helps_this_week`).
- **Median game:** on (`league_average_match`).
- **Playoffs:** Weeks 15–17, top 6, reseeded.
- **Toilet bowl:** seeds 7–12 play a bracket where the loser advances.
  - Week 15: 7 v 10 and 8 v 9. The two worst records (11 and 12) get byes.
  - The loser of the Week 17 toilet-bowl final finishes last.
  - Sleeper records that game's loser as `w`.
- **Keepers:** two a team, from 2027. A player can be kept at most two seasons in a row, and the limit follows him across teams.
  - His cost is the round before the one he was drafted (or kept) in. That round survives drops and pickups.
  - Undrafted players cost round 7. First-rounders can't be kept.
  - Without his round's pick (traded away), he can't be kept, unless I trade back for that pick.
  - K and DEF are never keepers. "Keep nobody" is a valid verdict when nobody beats his pick cost.
  - **A free agent has the same keeper row** (owner, 2 Dec 2026; `keepers.player_row`, `keepers.pickup`): every listed waiver target, second look and gamble carries `keeper: {round, value, keepable, needs_pick, why}`, shown as "Keeps rd 10 · +4.2" (the chip only above 0). His draft round stands whoever adds him.
  - Young WR and TE are valued on a prospect model (`keepers_fit.py prospect`, `reports/keepers_prospect.md`): draft capital, team scoring, role trend and opportunity share (targets + carries of the team's, season and last 4; added 28 Nov 2026, `reports/research_2026_11_28.md`). It's adopted on error in points above replacement, the unit keeper value uses.
  - **WR also uses its FantasyPros dynasty rank and the off-season context** (Dec 2026, `reports/research_prospects_2026_12.md`, 2-SE path).
    - **Superseded 5 Dec 2026:** expert rankings left the model (owner; `reports/remove_expert_ranks.md`). Kept below as the record.
    - Inputs: dynasty rank within position, from the latest scrape at most 45 days old (history in `data/training/dyn_ranks.json.gz`); vacated team targets; same-position rookies drafted in the top 100; a team change.
    - Held out 2022–25: +9.3% (z 2.2), every season. The keeper error falls 4.45 → 4.11 (carryover 5.46), and draft capital's weight falls again.
    - Unknown inputs read their training mean (`fill`), so in season the off-season inputs sit at the mean until `keepers.set_prospect_offseason` runs.
    - RB with the dynasty rank is only level with the carryover, and TE is worse; both are unchanged. The usage trend, healthy-game share, efficiency, rookie-page rank and QB context added nothing.
  - **Keeper count** (owner, 2 Dec 2026: "Other teams have keepers ... Add a count of keeper values"; `keepers.team_keepers`, one function, once a build): per team in `keepers.league[]`, the players worth more than their pick who can be kept, the best two with the round each uses, the picks they need, hold and can spare. A team with three or more is a seller: `keepers.surplus[]` lists its third and later, with the cheapest fair pick offer for me on next-season terms only (`trades.keeper_market`, `KEEPER_BASIS`: keeper value over the pick, picks at chart value, FAAB 0, rest of season 0).
    - **A pick a team needs is not for sale:** under Get a pick, a holder that needs its only pick in the round for one of its own best two keepers is marked "needs it for <player>" and ranks last; the rest are "spare". A pick-back suggestion names only holders who can spare it; when none can, there is no suggestion and the verdict says "No team can spare a 6th for X: keep ...".
- **Config:** `config.json` holds the league id, my roster id (11, "Questionable at Best") and my `goals` weights.

## Model (CLAUDE.md: The objective and the model)
- **The objective is the fantasy points actually scored** (league scoring on Sleeper's stat lines). Every fit and test minimises error against them.
- **Everything uses our own model, always (owner's standing rule, 30 Nov 2026).** Every position, every view, every number on the page comes from `scripts/own_model.py` (no Sleeper input). The goal is the best model possible: where ours trails, the fix is to improve ours, never to fall back to Sleeper's.
  - The decision matrix that uses Sleeper's projection (`scripts/matrix.py`) and Sleeper's projection itself are benchmarks only.
  - `data/own_switch.json` has every position on. QB, WR, TE, K and DEF pass `own_model.switch_verdict` (K since 1 Dec: +0.10% vs the matrix after the kicker inputs); RB (−0.63% vs the matrix pooled, +2.2% on 2026; it fails only the 0.5% pooled-loss limit) is on by the owner's rule while research closes the gap.
  - Where Sleeper's projection is 3+ points above ours, only ~36–41% score under our median at TE, WR and RB alike (`reports/te_totals.md`): an input gap at every position, not a TE one. TE-only component changes tested worse.
  - It isn't shrinkage (28 Nov 2026, `reports/research_2026_11_28.md`): our median is calibrated at the top of the range, high-usage players included. Weaker shrinkage, tiered or top-range offsets and level inputs (13 variants) were dropped. The gap is information we lack (news, roles, preseason expectations).
  - **Expert ranks are an input** (29 Nov 2026, `reports/research_2026_11_29.md`, `scripts/ecr_hist.py`): FantasyPros weekly, rest-of-season and preseason rank within position, from the latest scrape dated before his game's date. Weekly is the one that counts; the week's-first-kickoff version is much weaker, so freshness matters.
    - **Superseded 5 Dec 2026:** expert rankings left the model (owner; `reports/remove_expert_ranks.md`). Kept below as the record.
    - RB and WR use all three, TE weekly (chosen rolling-origin). Gain over 2021–26: RB +1.5%, WR +1.3%, TE +0.9% (z 3.6–5.7, 2-SE path, every season level or better). Our model vs Sleeper went from +1.3% to +2.2%.
    - QB, K and DEF gained nothing; no ranks there. A row with no usable scrape runs on the model without them (`own_model.NEEDS`).
    - Big seasons: the over-performers' late residual falls only 5.8 → 5.5. JSN and Puka don't move up. Most of that gap is still unexplained.
    - Next Gen Stats (separation, air-yard share, YAC over expected, rush yards over expected) and route share (participation, 2021–25) added nothing on top. Route share is dormant until nflverse publishes 2026 participation (`route_share.py available`).
  - **Matchups are priced by the lines** (30 Nov 2026, `reports/research_2026_11_30.md`).
    - Before game information, a defense's effect on a QB has a true SD of 2.1 points. The implied total and spread take it to 1.1, and our inputs to 0.6 (QB residual SD 10.2). On top of the lines, the opponent inputs gain 0.00%.
    - Play-by-play defensive rates (`scripts/def_rates.py`: EPA, success, YPA, explosives, TD/INT, pressure, rushing, targets by position, red zone), allowed-over-projection, multiplicative forms, defensive absences and weaker shrinkage in `qb_proj`: 207 tests, best +0.16% (z 1.4). None adopted.
    - The RB gap to the matrix sits in returners, backups and teammate-out rows: role news. Depth-chart moves and shares with a returning back didn't close it.
  - **Kicker: points a try and implied squared** (Dec 2026, `reports/research_k_2026_12.md`, `own_model.add_k`). K inputs add `om_k_ppa`, expected points a field-goal try: the team's distance mix (its 50+ share half the kicker's own) × his make chance by distance (league logistic curve + his shrunk skill) × the league's 3/4/5 and −1, from nflverse's distance lists. They also add `om_k_imp2`, implied points squared: kicker points flatten at high totals as TDs replace field goals.
    - Sound path: +0.44% (z 2.5), wins or ties every season. K vs the matrix: −0.35% → +0.10% (z 0.35), so it now passes `switch_verdict`.
    - Level or worse, on its own and on top: drive and stall-rate models (play-by-play), 4th-down choices, weather or dome × distance, opponent red zone, XP volume, new kickers.
  - **Injury news is an input** (1 Dec 2026, `reports/research_2026_12_01.md`, `scripts/news.py`). The free, dated sources are nflverse injury reports (final practice and status, by week) and nflverse weekly rosters (reserve list, designated to return, inactive). ESPN, RotoWire, RotoBaller, CBS, NFL.com, PFR, Reddit and the archive are blocked here, and Sleeper's news fields keep no history.
    - Returners are two groups that one flag mixed. Those back from an injury (on a report or a reserve list during the absence) beat our projection: RB listed starters 11.3 vs 8.8. Those absent with no injury listing (healthy scratches, depth players) fall short.
    - `nw_r_inj` and `nw_r_inj × om_shr` are RB and WR inputs, adopted on the sound path: RB +0.08%, WR +0.15% (z 2.8); on returners RB +2.5%, WR +1.6%. TE gains nothing, so it doesn't use them. The RB gap to the matrix goes from −1.21% to −1.13%, and on returners from −8.7% to −6.0%.
    - Point-in-time: only earlier weeks' rosters are read; this week's status comes from the row (nflverse report, or Sleeper's live status before it). Without news for a season the inputs are 0.
    - Tested and dropped (all within ±0.15%): practice path, reserve list, designated to return, return-week status, injury type, 4+ games missed, this week's report for everyone, the game he left hurt, a teammate returning or listed Questionable, pre-absence shares and expert ranks. Knowing game-day inactives would gain nothing either (+0.0%). A return ramp (owner, 1 Dec, on Etienne) is in the data only in game 1 (a back's carry share is 83% of his old level, then back to it); in games 2–5 we don't under-rate returners, and ramp inputs (share and snap gaps, ÷ games since return, points gap) are worse at RB (−0.06% to −0.13%), none adopted (`reports/research_return_ramp.md`).
    - The ledger now records Sleeper's news fields on every change (`news` in `signals_week_*.json`, `ledger.news_before`), so they become testable.
  - **RB backups are ranked by the experts' view of the backfield** (Dec 2026, `reports/research_rb_2026_12.md`, `scripts/research_rb.py`). The RB gap was backups, and it was ranking, not level: our backups are calibrated in every role (an ex-post role offset closes 0% of it), but ordered worse than the matrix (rank correlation 0.552 vs 0.576).
    - **Superseded 5 Dec 2026:** expert rankings left the model (owner; `reports/remove_expert_ranks.md`). Kept below as the record.
    - Two RB inputs, adopted on the sound path: `om_rb_esh` (his share of his team's backs' 1/weekly expert rank; `NEEDS`, as the ranks) and `om_b_snap_jump` (last game's snap share minus the 3 before, 0 for a returner). RB +0.48% (z 3.2, every season), backups +0.68%; full check with rows rebuilt. RB vs the matrix −1.13% → −0.63%.
    - **A back sliding into a split** (owner, 2 Dec 2026, on Chase Brown; `reports/research_backfield_split.md`): backs whose recent carry share fell 0.10+ below their season share are not over-projected (n 384, median miss +0.5; about 60% of a step lasts). A half-life-2 share, last-2/3/4 minus season, red-zone and inside-10 carry shares, the teammate's rise, and falls and rises apart: all 19 between −0.02% and −0.10%, none adopted. Lead backs don't lose share in wind. Snap counts listed as "HB" are kept (`sources.snap_label_kept`, one rule for the board and the offline harness): adopted as a data correction for every team and player (owner, 3 Dec 2026: "Adopt snap count correction for all teams/players"), though RB reads −0.03% (z −1.02; the 89 affected rows z −1.43): real data replaces a 0.60 default. Re-check after 4 graded weeks.
    - Tested and dropped: role offsets and tiers, RB1 Questionable/limited or chance of missing × shares, team and head-coach RB1 share (2020+), carry-share volatility, pass-down role (targets per touch, third-down and two-minute share from play by play), separate RB1/backup fits (−1.2%), a two-stage role × points model (−2.5%). K: median offsets and ridge strength, nothing.
  - **Written news is collected, not used** (1 Dec 2026, `reports/research_news_text.md`, `scripts/news_text.py`).
    - The unlocked news hosts have no usable history: ESPN's player feed keeps the latest 25–48 items, and the others keep only the latest. Their terms (RotoWire, NBC/Rotoworld, NFL.com, ESPN/Disney) bar automated collection, so they aren't scraped.
    - The collector polls Sleeper's player news feed (`api.sleeper.app/players/nfl/{id}/news`, the latest 10) only for players whose `news_updated` moved, at most 200 a build at 4 calls a second.
    - Readable phrase rules, applied per clause about the player, turn each item into signals: role (lead, start, split, limited, promoted, demoted, no_start), availability (out, doubtful, questionable, return), practice, hurt and recap.
    - The ledger keeps the signals with the time we first saw them (`news_text`; never the text), and `news_text.features` reads them point-in-time.
    - No weight until tested. The first useful test is about 24 recorded weeks out, at the end of 2027: the RB-backup gap (2.8%) at 2 SE.
    - Wired: `news_text.live` runs in `features.live_signals` (its own try/except) and `write_signals` keeps `news_text`.
  - **DEF vs a new starter:** a career backup or late pick (under 16 starts, pick 101+ or undrafted) making his first start for the opponent adds about +1.8 DEF points (`def_nq_late`, own_model DEF input; ex post +1.9, INTs z 3.1). High picks and veterans add nothing.
- **Our own indicators (owner, 2 Dec 2026: "we've been making use of all the general stats/derivations, but need to add our own or even replace general ones with those we create").** General stats (target share, snap share, published advanced stats) are a starting point. We build indicators from raw data (play by play, snaps, depth charts, lines) and test each as an addition and as a replacement for the general stat it refines. The list, ranked, is `BACKLOG.md` §3 "Own-built indicators"; adoption follows the usual rules.
- **Recent games matter most.** Players have good and bad spells; follow a hot or cold patch only as far as the data shows it lasts.
  - Usage persists (RB half-life about 2 games). Points barely do.
- **Median, not mean,** at QB/RB/WR/TE, because we're graded on MAE.
  - **RB, WR and TE fit the median directly** (owner, 3 Dec 2026, sound path: "we are graded on absolute error, so fit absolute error"; `own_model.FIT_MODE`, `fit_median`, `reports/research_median_fit.md`). The shown number is a least-absolute-error ridge fit, with no median shift on top; `mean_pts` stays the mean fit.
    - As one change: +0.37% (z 3.46, all six seasons); expect about +0.3%. TE alone +0.69% (z 2.55) was selected on the probe's rows (2024–26 +0.35%, z 1.04; the gain is on tight ends projected under 6). RB vs the matrix −0.57% → −0.15%, so every position passes `switch_verdict`.
    - QB (−0.24%, z −1.08), K and DEF stay on the mean fit + interp shift. So does a switched position's no-ranks model (`without_needs`; next week's numbers), where the median fit gains nothing or loses.
    - A full build fits once per training set and caches it (about 80 s more on the first); a fast build only reads the cache, else the latest earlier fit (`median_earlier_fit`), else the mean fit + shift, each labelled with a page warning. The ledger records `own_fit`.
    - The challengers loop cannot fit a median: at RB, WR and TE it is research only (never promotes) until its engine can.
    - Watch: rows where the median number is 3+ under the mean; re-check each position after 4 graded weeks and at season end.
  - **The median shift never reverses** (owner, 2 Dec 2026: "Do the interp"; `own_model.CALIB_MODE = "interp"`, `reports/research_offsets.md`). The shift from mean to median is fitted by projection level and joined by straight lines between band centres, not flat steps, so a higher projection is never published lower. Reversals 2021–26: 7,464 → 85. Sound path: all positions +0.07% (z 1.93), TE +0.23% (z 2.0); no position, 2026 or targeted row worse than z −1. "Isotonic" is worse at QB, RB and WR.
  - Sums use the mean (`mean_pts`): team totals, win %, ranges, league odds.
  - **The range on a card has its own spread** (3 Dec 2026, `reports/research_ranges.md`, `sim.published_range`, `data/range_params.json`). Floor and ceiling (p10, p25, p75, p90) come from results around our own model's projection; the chance of playing stays the simulator's.
    - **The bar's median is the row's number:** for a player expected to play (chance 0.9+), p50 = `exp_pts`, clipped into [p25, p75] (pinball at 0.5 on played startable rows +1.04%, z 7.6). A player in doubt keeps the mixed keys (the ledger grader reads p10/p90) and adds `range.plays` (the five quantiles if he plays, p50 = `healthy_pts`) and `range.p_zero`; the page doesn't read them yet.
    - Measured rolling origin 2021–26 on 36,116 published rows: 81.6% inside p10–p90 before (not the ledger's 67% of 14 rows), but TE 67%, and 75% where the floor is above 0. Adopted on pinball loss at 0.1 + 0.9 (2-SE path): +1.01% (z 8.6) on all rows. On rows where he played: +0.72% (z 5.9), from QB +2.6%, DEF +2.4% and TE +1.0%; RB, WR and K are level (RB floor −0.45%, z −2.1), and the gain decays (2024–26: +0.31%, z 2.0).
    - Matchup odds, league odds, trades and the auto-sub slot range still read `data/sim_params.json`; they did not move. Refresh `range_params.json` with `research_ranges.py prep` and `params` whenever `sim_fit.py params` runs.
    - Dropped: width factors a position, width by level, by role stability (I4: −0.06%) and by state, direct quantile regression (all under 2 SE on top). Open: the chance a healthy-looking fringe player sits (the rows that "sat" are mostly returner-flagged rows a board wouldn't publish).
  - League odds pick each team's best lineup on the raw chance of playing (an Out, Doubtful or reserve-list player counts half in later weeks there, unlike the return curve used everywhere else: `BACKLOG.md`, round B second wave). The learned share of ruled-out starters that managers still start (`lineup_dnp_factor`) applies only to lineups set in Sleeper before kickoff. A starter whose game has kicked off is locked: points so far plus the unplayed share of his range by the clock, nothing more if he's ruled out; points already scored count whether or not he has a projection.
- **Value** = chance of playing × value if he plays.
  - The chance of playing is learned from 2020+ injury reports, depth charts and practice.
  - Once a player is confirmed active, use his healthy value.
  - **Ruled out before missing a game** (1 Dec 2026, `reports/returns.md`, `returns.absence`, `returns_fit.py zero`). A player who played his team's last game and is Out or Doubtful (the week's report, or Sleeper) has a return curve: the chance he is back by his team's j-th game, by status, position and body part. Out: about a quarter back by the next game, four in five by the fourth (fitted curve; raw 28% and 78%). A coach's decision or other non-injury listing is not an absence.
    - **One absence rule on every card, any position** (`waivers.priced_ros`, called from `model.build_board`): the curve where a state exists, else the same curve by status alone (QB, K, no id match), counted from his team's next game if he has already played this week's. This week stays our mean × his chance of playing. His card, drops, bids, free-agent targets and trades read the same priced weeks (`ros.p_back`, `ros.before_returns`, `ros.absence_rule`) and never scale them again.
    - **Later weeks read the card's priced number** (2 Dec 2026, `future.week_lineup`, `coming.classify`): `ros.weekly`, chance × value, never priced twice and never zeroed while the chance is above 0; each week's lineup is chosen on it with `lineup.py`, like This week. Coming weeks counts a need only for a certain absence (bye, IR or reserve, a chance of about 0). This week follows This week's lineup: only a player hurt in his last game and not ruled on (`model.hurt_pending`) is in doubt; a plain Out or Doubtful is missing. A starter in doubt is its own sentence with his position and chance ("In doubt: Watson (WR, 49% to play Week 13)") and shows his chance in Future lineups; he is never a need (`coming.P_BACK_AVAILABLE` sets only whether the chance is named). A hole suggestion names only certainties ("can't play").
    - Adopted on rest-of-season points, rolling origin 2021–26: error 3.13 against 4.49 for counting every week (z 11.5, all six seasons). Level with "half" (z 0.1). Questionable is not an absence (69% play that week).
    - On a reserve list, suspended or not with the team, with no game missed: later weeks count 0. The measured curve (18% back by the fourth game, 53% by the eighth) loses to 0 on points (z −1.5), so it is fitted and not used.
    - The cells for 1+ games missed are unchanged. Tested and dropped: fitting a player listed Out and put on a reserve list the same week as a reserve-list player (truer on the chance of being back, 5% worse on points, z −6.8).
  - **Hurt in the game just played** (owner, 1 Dec 2026: "Strange suffered a concussion. If he can get through the protocol, he can play this week"; `reports/returns.md`, `returns.report_pending`). He played his team's latest game, Sleeper now says Out or Doubtful, and the coming game's report hasn't ruled (no game status for his team on that week's nflverse report, and more than 24 hours before kickoff). That status is left over from the game, not a ruling.
    - Fitted on players who left their last game early and are on the next report, practice-only listings included (1,259 cases): 46% play the next game, 67% are back by the one after. Concussions: 33% and 68%.
    - **This week's chance is the family's, for every injury and position the fit's table serves** (2 Dec 2026, `reports/returns.md` "This week's chance"; `matrix.hurt_this_week`, live only, the row carries `p_basis: "hurt"`). The table sits in `data/returns_params.json` (`returns_fit.py hurt-served`), not in code: ten injury groups, QB, RB, WR and TE; kickers aren't served. Expected points (chance × value if he plays) are better too, every season: +31.7% squared error, z 6.2 (4 Dec, `reports/research_hurt_this_week.md`).
      - **Adopted on calibration, not on points**, a stated exception to "How a change is adopted". Brier 0.463 → 0.246 (z +15.4, all six seasons, 2026 z +4.8). On this week's absolute error it is worse (−21.8%, z −4.8): under absolute error the best number for a chance under a half is 0. The chance of playing is a probability everywhere else (Value = chance × value if he plays), so it is graded as one.
      - The family barely tells injuries apart (42–48% said, 33–72% played) and runs high for QBs (40% said, 27% played).
      - **Later weeks:** concussions follow the family (chosen after seeing the body-part table; pooled z −0.13, 2026 z −0.21). Every other injury keeps the Out curve (the family loses there on points, −10.4%, z −5.0), joined so the chance of being back never falls (−0.5%, z −0.9; TE −4.0%, z −3.6: watch it).
      - **He is in doubt, not out** (`model.hurt_pending`: `p_basis` "hurt", chance above 0; one rule for any chance and position). The lineup ranks him on expected points, rule 5 plans for him as for a Questionable starter, and he is nobody's sound sub or manual backup. The page says his chance and "listed Out, not ruled on yet", never "is out": cards, lineup rows ("Listed Out" in the in-doubt colour) and Players to gamble on (`waivers.hurt_pending_ids`, `spikes.mates_out`).
      - **A starting QB in this state** is priced as his team's starter at the family's chance, uncapped (`qb_context.out_starter`, the anchor `model.qb_ros` uses); a backup keeps a backup's value and cap. His receivers still read the fill-in. Evidence is thin and in sample: 40 starters, 38% played the next game (the family says 40%), 13.7 points against a 14.7 level.
    - Once the report lists or clears him, the rules above apply.
    - **Words that rule it long-term** (owner, 3 Dec 2026: Antonio Williams, Out with "Knee - Meniscus" and the note "Surgery"): `status.ruled_long_term` reads Sleeper's status, body part and `injury_notes` (and the report's text). Surgery, "weeks" → a ruling: Out this week (chance 0), later weeks on the Out curve. IR, injured reserve, designated to return, season-ending → a reserve list (later weeks 0). A body part alone stays a knock; a negated clause ("avoided surgery") doesn't count. Never hurt-pending (`returns.ruled_out_state`, `Returns.hurt_curve`, so `matrix.hurt_this_week` and `model.hurt_pending`).
  - **Later weeks are counted at what players deliver** (2 Dec 2026, `reports/research_delivery.md`, `scripts/delivery.py`). Players score a falling share of a later-week number because they miss games; when they play they score at the published level. One pooled factor by weeks ahead: 0.919, 0.896, 0.875, 0.854, then 0.847 five weeks out and beyond, for QB, RB, WR, TE and K; a DEF counts in full; this week is never scaled. Adopted on both paths: squared error +3.0% (z about 6 with team-season clusters), all six seasons. Position, state and returner cells rank players worse and are not served.
    - **One place, beside the absence rule** (`waivers.priced_ros` = `absence_ros`, then `waivers.delivered`): every card's `ros.weekly` is delivered, with `ros.weekly_if_plays` and `ros.delivery` beside it; `value` and `playoff_avg` are delivered, `value_if_plays` and `playoff_avg_if_plays` are not. Waiver gains, drop costs, stakes' later weeks and trades read the delivered weeks; the K/DEF block and Second look go through the same function.
    - **Never on the return curve:** a card priced for an absence keeps that pricing and gets no factor (the two together were measured worse). A healthy fill-in re-priced for a teammate's return is delivered. The factor is never stored under `p_back`.
    - **The lineup-importance simulation draws missed games from the same table** (`bid_value._hazard` = 1 − `delivery()`) and is fed if-plays weeks (`waivers.sim_weeks`), so bids count a missed game once.
    - **The page shows "if he plays" per week:** Future lineups, bye cover, the playoff-schedule suggestion and a card's tiles read the if-plays numbers, with "counting missed games: 15.6" beside the tile; a waiver gain says "+1.9 points a week, counting missed games". League and matchup odds, keeper and prospect values and the ledger are unchanged.
    - It is a level shift: start/sit and order within a position don't move. It changes comparisons between a healthy player and one priced for an absence (a healthy pickup's gain over a drop on a return curve shrinks), a K/DEF against a skill player, and players against picks and FAAB in trades.
- **Data policy:** fit on every season from 2020. Current-season weight in the matrix ramps up: 0.6·n/(n+10) after n weeks, with past seasons at 0.7 each.
- **The page shows our number.** Sleeper's projection appears only in the accuracy benchmark; the owner has the Sleeper app.

## Rules (CLAUDE.md: Decision rules, from Week 11 of 2026)
1. **Volume before matchup.** Expected targets = target share × projected team pass attempts.
   - The share blends 75% season (healthy games) and 25% last 4 games.
   - Matchup only nudges, using the opponent's last 5 games, capped at ±10%.
   - Team volume and catch rate follow the expected starting QB's own career starts.
   - **QB news moves his receivers on the next build.** The expected starter (`qb_context`) skips a QB ruled out by the nflverse report or by Sleeper's current status, whichever is more serious (Sleeper is first with news and inactives). Everything built on it follows: own_model's QB volume and catch rate, the QB-downgrade layer, the QB's chance of playing, "held, don't drop" and the new-QB sign.
   - **QB-change alert, only what touches the board's team** (owner, 3 Dec 2026; `board.qb_changes`, `qb_changes.rows`, `touches`): a team whose expected starter isn't its last game's starter shows only when one of the board's rostered players is on it or its DEF plays against it (`my_def`), with old → new and the source. No such team, no section. A Sleeper depth chart whose QB1 differs from ours says "check news". `league_rows` keeps the unfiltered list.
     - A **change** (the expected starter isn't the last game's starter) reads old → new, then why and the new man's starts in the last six, with my affected players and that team's free agents. A QB is named as out only when he is listed Out or Doubtful (the report or Sleeper; `qb_context`'s `skipped` and listed view); otherwise the reason is "depth chart". When Sleeper's first healthy QB is someone else, the row adds "Sleeper lists X next".
     - A **check** (same starter, but Sleeper's depth chart lists another QB first who isn't ruled out) reads "Sleeper lists X first; we expect Y (2 starts in last 6)", with no arrow.
     - A Sleeper QB1 who is ruled out raises no row.
2. **Game script.** Pass attempts come from the spread and total. Flag a third WR or second TE on a team favoured by 7+.
3. **One game is noise.** A 45+ pass game, or a game whose role was inflated by a teammate's absence, counts at half weight. Weighting a 45+ game by why it happened (thrown while trailing by 9+) is level at RB, WR and TE (4 Dec, `reports/research_noise_reason.md`).
   - It counts fully when that teammate is out again this week (RB, WR).
   - A teammate traded or released this season is gone for good and counts as out, so games his absence inflated count fully (`model.out_now_from_statuses`).
   - **Missed games:** only team games with published stats count as missed. A scheduled game that is unplayed or not yet published neither makes a player a returner nor feeds his injury-news inputs (`own_model.History.played`/`news_week`). Next week's rows are built while this week is unplayed, so before this rule everyone looked like a returner (code review, 30 Nov 2026).
4. **Injuries.** Rank on value × chance of playing, and show both. No re-aggravation note (owner, 4 Dec); a repeat injury is a research input (`BACKLOG.md`).
5. **Auto-subs and late swap** (owner, 1 Dec 2026: "When a player is questionable, there can be a suggestion to set an auto-sub, like moving Smith to flex and setting his auto sub to whoever is projected best").
   - **Where the league has Sleeper's AutoSubs** (`settings.max_subs` > 0, read live; this league 2 a week), each starter in doubt whose game is still to come gets an auto-sub, not a manual swap (`model._auto_subs`). "In doubt" is one rule (`status.in_doubt`, written on the board as `players[].in_doubt`; coverage audit P2, 4 Dec 2026, `reports/audit_coverage_page_2026_12_04.md`): a chance of playing under 95% whether listed or not, any listing (a listing we don't know too), or a player hurt in the game just played whose report hasn't ruled (`model.hurt_pending`). Ruled out (chance 0, or a status that rules him out) is out, not in doubt. The page's asterisk, auto-subs, the manual late swap and the "check news" suggestion (`suggestions.week_risks`, until then under 85%) all read it. The 95% is the page's bar (owner's asterisk, 2 Dec): the planner had used a listing only and so missed Okonkwo (92%, unlisted, starred).
   - A sub is a bench player expected to play who fits the starter's slot. The starter may trade slots with another starter to reach a better sub (a receiver to FLEX, so a back can cover him); the lineup's players and total stay the same, and Your lineup shows the move.
   - Subs are chosen together: most starters covered, then the most valuable starters (their value if they play), then sound subs, then sub points, then fewest moves. One sub covers one starter. A sub in doubt is used only when no sound one fits, and the text says so.
   - A sub may play before the starter in this league (owner, 1 Dec: "We do let a sub who plays earlier cover a later starter if set as auto sub prior to their kickoff"; `sub_start_time_eligibility`, read in `model.sub_must_not_play_first`). The pair locks at the earlier kickoff, which is the deadline on the card (the slot-trade partner's kickoff counts too).
   - Once the sub has kicked off and the starter hasn't, the pair is locked in: the card says so and never offers a manual swap. A starter nobody on the bench can cover is told so plainly, in the same words in the suggestion's title and its why (`late_swap[].no_cover`: "no bench player fits his slot"). The close call for a starter and his own auto-sub is dropped.
   - **The words** (owner, 1 Dec: "Concise with maybe some data to back it up, not a article"): the action, then the numbers, e.g. "Auto-sub Etienne (7.8) for Smith by Sun 20:00. Smith 72% to play, 12.1 healthy; slot 10.3." No built text says "if active" or "if he plays": the number if he plays is "12.1 healthy" (`model.healthy_words`, the one helper; `tests/test_words.py` reads every writer's strings and a built board, `smoke.mjs` every text on the board). The suggestion's title is the card's decision sentence and its why only the numbers. At most 2 sentences and 140 characters on every variant and its suggestion (`model.SAY_MAX`, `model._say`); with long names the last numbers give way, never the action. Names are last names, with the first name when two players on the roster share one (`suggestions.short_names`, the one place). Nothing explains Sleeper.
   - **Slot worth** (2 Dec 2026, `model.slot_value`, `lineup_worth`): a starter with an auto-sub is worth chance × his value if he plays + (1 − chance) × the sub's number. The lineup choice, the lineup rows and Starters total, close calls, waiver importance and this week's odds read it. The card says it inside its numbers ("slot worth 11.4 (8.6 alone)") when it fits the cap.
     - **With auto-subs the lineup is chosen by search** (`model._plan_week`): after the plain lineup and its plan, every bench player is tried against every starter (any position), each candidate planned by rule 5 itself. The best switch is kept when the lineup gains 0.5+ (`SLOT_SWITCH_MIN`), at most once per slot. So a bench player in doubt can start with the starter he displaces as his sub, and a sound starter can sit to be a sub. Locked players never change sides. No auto-subs, or nobody in doubt: the plain lineup, unchanged.
     - Against brute force on 1,500 random rosters: 270 lineups were 0.5+ short of a one-switch lineup before, 0 after. Two-for-two switches aren't searched (1 of 600 short).
   - **Leagues without auto-subs, and starters beyond the allowance,** keep the manual plan: his kickoff against the first lock and a later-game replacement, planned within locks (a locked player never moves), latest kickoff first. Each adopted swap fixes its player and reserves its backup; no backup is named twice and a questionable player is never a backup. A rearrangement is adopted only when it costs 1 projected point or less (each swap), and a backup is named only when his swap is adopted; otherwise the card and the suggestion say no bench player fits his slot (`no_fit`). This also holds without auto-subs. A player who already starts is never named as the backup unless that swap is adopted (`model._swap_plan`, `starter_hold`).
6. **Byes and playoffs.** Coming weeks shows what each position needs by week (byes, IR, Out) and the Weeks 15–17 opponents. Check both before any waiver bid.
7. **News is outside the app.** Show when each source was refreshed and link each player's news.
8. **Waivers.**
   - Rank by rest-of-season points over the player I'd drop, with Weeks 15–17 counting 1.5×.
   - **A free agent is a target when adding him raises my lineup's expected points** (owner, 1 Dec 2026: "When a player is projected higher than a starter of mine, he should be a waiver target, right? Otherwise, if he would replace the auto-sub, still a waiver target. We want the most points"). Count both ways he can help this week, with the auto-subs planned again as if he were on my bench: he beats a starter's slot outright, or he is a better auto-sub than the one set (gain = the chance the starter sits × his points over the current sub's). Later weeks count as before.
   - Pair every add with a drop. Drop candidates are ranked on what the drop costs over the weeks a claim covers (`cost_gross`, `waivers.drop_candidates_by_cost`), so a player on bye this week isn't cheaper for it (owner, 4 Dec: Warren).
   - A second K or DEF is a spare. It's worth only what it adds over the kept one each week, so it can be dropped for a player.
   - **K/DEF streams** only when the claim lands before his game kicks off (`waivers.helps_this_week`) and my slot isn't locked. A K/DEF who can't play for me this week is a switch valued from the first week he can, against mine over the same weeks, and claimed at the first run after my K/DEF's game. My K/DEF and free agents are valued the same way (`waivers.kdef_ros_live`).
   - A one-week stream may only drop a **bench** player who costs less than the stream gains (2 Dec 2026, `waivers.drop_cost`, `stream_drop_costs`, `keeper_loss`). His cost is what the team loses: his priced rest of season after this week (`Ctx.ros_live`, Weeks 15–17 at 1.5x) over the free agent likely still there next week (the 4th best at his position), floored at 0 each week, plus the keeper value he takes with him, plus, when the plan's bench-depth claim wants the same drop, that claim's gain over the same weeks. A spare K/DEF is priced over the kept one. He must also be worth no more than the best free agent still on waivers at his position. Otherwise the next cheapest drop is used, or there is no stream and the plan says why (`plan.stream_off`). A stream with no drop is never suggested.
   - Each K/DEF step is measured on the roster after the steps above it: a stream gains only what it adds over a switch claimed above it, and must clear the card's 1.5-point bar. The K and DEF cards say what the plan does (`waivers.kdef_advice_from_plan`, then `stakes.prune_plan`): a stream or switch the plan doesn't make, or drops as not needed, is a hold with the plan's reason.
   - Bids follow the player's worth to my lineup (starter now / soon / future / bench) and are capped at my FAAB.
     - **Keeper value counts in the bid** only as what he adds to my best keepers (`keepers.pickup` gain: he beats my second keeper or fills an empty spot, on a pick I hold; a traded-away round counts 0). Dollars = those points × this season's dollars a lineup point × 0.5, at most 25% of my FAAB (`bid_value.FUTURE_DISCOUNT`, `FUTURE_CAP`); the why says "keeps at a 10th (+4.2)".
     - **This week is the lineup card's own number** (owner, 1 Dec 2026: "When a player is projected higher than a starter of mine, he should be a waiver target, right? Otherwise, if he would replace the auto-sub, still a waiver target. We want the most points."). With auto-subs, a pickup's this-week gain is the planner's lineup worth after the move less today's (`waivers.WeekMoves`, `model.week_planner`). He counts when he beats a starter's slot or is a better auto-sub than mine (class "auto-sub": "Better auto-sub for Smith than Etienne: 9.4 v 8.0, +0.4 this week"). A pickup I needn't use never costs points. Without auto-subs it is the plain best lineup.
     - **The plan's RB/WR/TE step is the row worth most to my lineup** (`waivers.plan_top`), whatever its class. A bench-depth step bids $1 and says so, comes after the K and DEF moves and never costs one its drop. A row left unclaimed is explained by worth, never by "he'd sit on your bench".
     - **"Future" needs a sign** (`bid_value.future_sign`): a rising projection or keeper value above $0. A rookie alone is bench.
     - **The drop list's "starter" is the board's suggested lineup** (`waivers.board_lineup`), not Sleeper's.
     - **Suggestions never contradict the plan:** no "Nothing worth claiming" beside a K/DEF move (then "No RB, WR or TE worth claiming"), and a switch the plan refused or pruned is not suggested.
     - Lineup importance is simulated in full for at most 20 RB/WR/TE rows, plus any row that ranks in the ten shown or is the plan's claim; a longer list is ranked first on a 50-draw simulation (`waivers.IMPORTANCE_ROWS`, `QUICK_SIMS`; rows left on it carry `quick: True`).
   - **Each move is a decision** (`scripts/stakes.py`): claim now, wait for the run after the dropped player's game, or skip.
     - Options are scored on my goals: playoffs × Δ playoff odds + title × Δ title odds + avoid_last × Δ odds of not finishing last.
     - Points are converted week by week through the matchup's win-probability slope and `league_sim` swings, playoff and toilet-bowl weeks included.
     - Waiting counts the chance another team claims him first (this league's claims per run at his position).
   - **This week's moves must move this week's result** (`stakes.prune_plan`). A move that only helps this week (a K/DEF stream and its fallbacks) is left out unless it adds 0.5+ points of chance to win the matchup or beat the median. When no 3-point swing can do that, the week is decided, won or lost: the page says "No moves needed this week" or "No pickup can save this week", and only moves for later weeks stay.
   - **No flip-flopping:** a player I dropped this week (and haven't re-added) is never suggested as an add (`waivers.recent_drops`).
9. **Weekly wrap.** Once a week's games are done, compare what the board projected with what each player scored, explain each miss, and list scenarios.
   - Suggest a model change only with a measured improvement (see below).

## Adoption (CLAUDE.md: How a change is adopted)
Tests are rolling origin, 2021–26: each week is predicted only from data before it. Rows are compared row by row on identical rows, with paired SEs clustered by team-game. The no-change control must score exactly 0.
- **2-SE path:** pooled gain over 2 SE and ≥ 0.5% of the error, a win or tie in 4 of 6 seasons, and not worse on 2026.
- **Sound-and-not-harmful path** (owner, 27 Nov): a change that models something real and measured is adopted when pooled, 2026 and targeted-rows z are all ≥ −1. "If our data makes sense but doesn't approve our rating, it should still be included."
- **Small-win path** (owner, 2–3 Dec 2026: "0.23% is something and getting something like that every other day accumulates over time to the best model possible"; rule agreed 3 Dec; `reports/research_small_wins.md`, 873 tests in 167 ideas replayed season by season). A change is adopted with no size floor when its pooled gain is over 2 SE, it wins or ties 4 of 6 seasons and the latest season is not worse.
  - **Book it honestly:** a small win realises about a fifth of its measured size (+0.05% a season against +0.33% measured; 43% end at zero or worse). Reports state the expected realised gain, not the measured one.
  - **Keep or remove:** a change stays while its pooled z with the new data is 1 or more; one bad season does not remove it (that rule removed good changes on noise).
  - **z 1.5–2 is a watch list:** not adopted, re-run at season end.
  - **In code:** one implementation, `protocol.verdict` (`own_model.adopt_verdict` and the challengers loop call it; `protocol.adopt` reports the strict 2-SE result). Verdicts carry `path` ("2-SE", "small win", "sound"), `watch` and `expected_realised` (measured × `protocol.REALISED`: 0.69 strict, 0.15 small win); `protocol.still_holds` is the keep-or-remove check. A removal challenger is promoted only when it clears the rule and the change it removes no longer holds.
  - **One variant per idea, named before the run;** every variant run is reported. Picking the best of several versions is where most false wins come from.
- **Every evaluation also reports** (`scripts/own_views.py`):
  - **event subsets:** QB change, a teammate out, returners, a new team;
  - **a player-season view:** top and bottom 10% of residuals, and how fast we catch up.
- **Case studies** (e.g. Walker, JSN) only suggest hypotheses. Each becomes a point-in-time trigger tested on all eligible player-weeks.
- **Quick checks and full checks.** `scripts/own_model_exp.py` variants give a short table. A full check rebuilds rows from raw data and covers every view and a live replay. Run a full check:
  - before adopting anything that changes inputs or rows;
  - when a quick result is within 1 SE of a bar;
  - for each adopted change after 4 graded weeks and at season end;
  - for everything monthly in season and once in the off-season.
- **Pre-registered variants** (3 Dec 2026, `protocol.Registry`): each idea's one primary variant is registered (spec, time, commit) before any result; other variants are diagnostics and never adopt; a result for an unregistered variant raises; `verdict(..., registry_entry=...)` refuses anything but the pre-registered primary; `registry_table` reports every variant, run or not. `own_model_exp.py` registers what it runs (`--primary FAMILY="variant"`).
- **Record everything:** tried-and-dropped ideas go in `reports/`, and the evidence goes in the report each change points to.

## Data (CLAUDE.md: Data, all free)
- **Sleeper API** (`/v1`, read-only, no key): league, rosters, users, matchups, transactions, brackets, players (at most once a day), trending adds. Also its unofficial projections and stat lines.
  - Every live build refetches the coming week's projection files (news moves them) and takes Sleeper's current injury statuses from the player objects inside (`actuals.live_statuses`, `Fetcher.status_overlay`), so news and inactives don't wait for the daily player file. For every player, the more serious of the nflverse report and Sleeper's status counts (`matrix.merge_live_report`: Questionable on Friday, inactive on Sunday).
- **nflverse:** weekly player and team stats, snap counts, injury reports, depth charts, schedules and lines, play-by-play.
- **Others:** PFR advanced stats, ffopportunity expected points, DynastyProcess ID map and FantasyPros ranks, Open-Meteo weather, nflverse Next Gen Stats and participation (tested, not inputs).
  - **FantasyPros rank history:** DynastyProcess's archive (`db_fpecr.csv.gz`, to Aug 2025) plus the git history of its `db_fpecr_latest.csv` (each weekly version dated by the later of its scrape and its commit) cover 2020–26. Packed in `data/training/ecr_hist.json.gz`; refresh it each season with `ecr_hist.py pack`. Live builds add the scrapes the ledger recorded and the current file.
    - **Superseded 5 Dec 2026:** expert rankings left the model (owner; `reports/remove_expert_ranks.md`). Kept below as the record.
- **Point-in-time or nothing.** A feature that can't be dated isn't fitted. Expert ranks are dated by scrape (strictly before the game's date); trending adds are display only and recorded in the ledger until they can be tested.
  - **Games under way or over** (owner, 1 Dec 2026: Strange, hurt in Week 12's game and ruled out, showed 0 projected): a player whose game has kicked off keeps the projection, chance of playing and range known before kickoff, on This week's played rows, in the matchup odds and in the Wrap. First the ledger's entry published before his kickoff (`ledger.pregame`); else a re-run of the matrix with Sleeper's statuses left out for games that have kicked off, so the week's nflverse report stands (`matrix.live_pregame`, run before the live pass). Sleeper's projection is the line it served before his kickoff (`actuals.pregame_records`, `.cache/sleeper_proj_pregame_*`): Sleeper strips a player's line once he's ruled out, even for a game already played. His points stand as scored. Later weeks (rest of season, waivers, league odds) use what we know now.
- **Times:** store kickoffs in UTC, show them in SAST (Africa/Johannesburg).

## Page (CLAUDE.md: one static `index.html` reading `data/board.json` on GitHub Pages)
- **Phone first:**
  - 44px touch targets and no sideways scroll.
  - Light and dark themes follow the phone, with Auto/Light/Dark in the menu.
- **Navigation:**
  - A bottom bar: This week, Waivers, Trades (when `board.trades` exists) and Wrap.
  - More opens a sheet with Switch team ("Now: <team>"), League, Coming weeks and the theme; How this works is only behind the ⓘ button (owner, 4 Dec).
  - The ⓘ button opens How this works, and the current view sits in the URL hash.
- **Every league member's board (multi-user page, owner-reviewed mockups, 30 Nov):**
  - Which board: `?pick` shows "Which team is yours?" (team, manager, record); `?team=<roster id>` opens `data/boards/{id}.json`; otherwise the team this device remembers (localStorage, works without it); otherwise the owner's `data/board.json`. So the owner's link never shows the picker; share `?pick` with the league. Picking the owner's team clears the choice.
  - `data/teams.json` is fetched only for another team, `?pick` or Switch team, never on the owner's default load. Records come from any board's league odds.
  - Header, matchup, lineup and suggestions all read from the chosen board; no text names the owner's team on another team's page.
  - Another team's board over 30 hours old (they're rebuilt once a day) shows "This board is N days old", the reason from `teams.json` in words, and "Check Sleeper before you lock"; the owner's 8-hour warning doesn't apply to them.
  - A team with no board (or one that fails to load) gets a clear message and the team list, never the owner's board in its place.
- **Decision first:**
  - Each view leads with its decision; details open in place.
  - **Suggestions** (`board.suggestions`) sit under each view's hero: at most 3 a view, the why one tap away. All show, unless the view's decision would then start below the first screen; only then the first shows and the rest open from "N more" (`fitSuggestions` in `index.html`).
  - **Words are capped by rule** (2 Dec 2026): every card, flag, suggestion line and why is at most 2 sentences and 140 characters (`model.SAY_MAX`). One helper family in `model.py`: `_say` composes a card, `say_cap` caps words written elsewhere (the last clauses give way), `say_fit` takes the fullest wording that fits; `suggestions.item`, `future.suggestions` and `model.cap_flags` apply it. A why never explains Sleeper or the league.
  - **No "slot" in page text** (owner, 3 Dec: "The word slot makes me think about a slot receiver"): a covered starter shows "with Etienne 11.0" and the opened line "With T. Etienne as auto-sub this spot is worth 11.0." Board keys keep their names; the smoke test fails on the word in any view.
  - **One wording for a chance:** "46% to play" and "67% back by Week 15" (`model.to_play`, `model.back_by`), wherever a card, flag, note, Coming weeks or Future lineups states it. Absence notes say each number once: "Hurt in Week 12 (knee), not ruled on yet: 46% to play Week 13. 46% back by Week 14."; "Role inflated: Washington out, 67% back by Week 15. Target share 20% falls to ~11% when he returns."
  - **Written for seasoned fantasy managers (owner, 1 Dec 2026: "Concise with maybe some data to back it up, not a article").** Each card and suggestion is the decision in one line, then the numbers behind it. Never explain how Sleeper or fantasy football works.
  - Advice is direct and never contradicts itself. Lineup changes are one line, "Start Strange at TE and Etienne at FLEX; bench Warren and McConkey", never pairs across positions. A close swap folds into that line instead of a separate close call.
- **How this works:**
  - It holds every explanation, the model card and the data refresh times.
  - It also holds the only Sleeper numbers on the page (the accuracy benchmark). No other view shows Sleeper values.
- **Header:**
  - The team's name as the title, "Week N" small above it and "Updated <build time>" in the viewer's local time.
  - A warning once the owner's board is over 8 hours old.
- **Type scale:** 12/13/16/18/20px; line-height 1.5, 1.4 for secondary text.
- **This week:** matchup odds, then **Your lineup**: Starters, Bench and IR as labelled bands.
  - Each row has a slot badge (a FLEX shows his position), the name and the big projection, with a floor–ceiling bar. Matchup, kickoff and injury are one tap away.
  - **One number per row; the Starters total is expected points** (`rowPts`, `shownPts` in `index.html`). The total adds what each starter counts: what he scored once his game has kicked off; his slot's worth for a starter with an auto-sub still to play; our projection × his chance for everyone else. A row shows that same number, except a player in doubt.
    - **A player in doubt shows his healthy number with the asterisk (owner, 3 Dec 2026: "Show healthy number with asterisk").** Value × chance ("3.7*" at 50%) is a score he almost never posts; his row shows `healthy_pts` ("7.4*"), and his bar, closed and opened, is his range in a game he plays (`range.plays`, median on that number; `rangeOf`). His chance stays in the opened row's one line. Same on Future lineups rows (`healthy`, `future.healthy_number`) and a waiver row's This week tile (`this_week_healthy`). Older boards without those fields keep the priced number and bar.
    - **The total says so with one mark:** "105.8 pts*" when a starter is in doubt (`AST_SUM`: it counts each player in doubt at his chance to play, so it is less than the rows added up); Future lineups' "projected*" likewise. The lineup is still chosen on expected points and slot worth; no board number changed.
    - A starter in doubt with an auto-sub: his healthy number, "slot 11.0" small under it (what the total counts) and a chip naming his sub; opened, "Slot counts 11.0 with auto-sub …". The sub's bench row says "Auto-sub for <starter>".
  - **The range bar is shaded by likelihood** (owner, 2 Dec 2026: "Colour on the bar indicating likelihood?"): darkest at the median, fading to the 1-in-10 floor and ceiling, each side at its own rate (a two-piece normal read from p10, p50, p90; `shadeMask` in `index.html`). The numbers stay one tap away.
  - **One fact, one place, in the fewest marks** (owner, 2 Dec 2026: "Conciseness. Better design. ... find all the places in the app it happens and fix it"). Nothing Sleeper already shows; symbols before sentences.
    - Weather: the chip shows an arrow turned to where the wind blows toward, then the speed ("↗ 8 mph", aria-label "wind 8 mph from the south-west"), when the adjustment carries `wind_dir_deg` (Open-Meteo `wind_direction_10m`, where it comes from; display only, never an input; nflverse's recorded wind has no direction).
    - K/DEF waiver rows carry `home`, so an away game reads "@TEN".
    - One importance label (3 Dec 2026): the waiver chip and the why's lead read `bid_value.LABELS` (Starts now, Starts soon, Auto-sub, Future, Bench). Keepers, K/DEF advice, return notes ("Target share 20% → ~11%") and the second-look note are marks; no Sleeper number anywhere in the board JSON outside How this works (smoke rule).
    - The opponent sits beside the name in small text ("@TEN", "vs TEN"). No position · matchup · kickoff line, no "Ours" line, no "Pts if he plays" tile; kickoff shows only where a decision needs it.
    - "If he plays" is never written on a row: a player in doubt (a listing, or a chance under 95%) carries an asterisk on his number, and his opened row has one line ("72% to play · Questionable (Back)").
    - The game shows once, in one tile: his team's implied points over the total, "Team 26.5" over "O/U 47.5"; no spread, signs or arrows (owner, 4 Dec: "Plus and minus for over/under is confusing"). Adjustment chips are a title and a number, plus a short mark only for a fact not shown elsewhere ("Matchup +3.0% · 1.52× allowed").
    - A QB's quality never shows on his own row; on his receivers it is one line ("QB Milton 0.78× · 16th pct · −1.8 pts"). "Playoff odds", not "NFL playoff odds".
    - The sweep beyond This week (3 Dec 2026): a waiver move's stakes are marks with zero items left out ("Now 0 · Later +2.6 pts, playoffs +0.6%, title +0.4%"; `stakes.marks`), the verdict is the pill; a bid's reason is "Bench depth. Worth $2 · market $6 · bid $1." (`bid_value.suggest_bid`), and an opened add says worth, market and the winning-bid range once. Coming weeks' lines don't repeat the chip; the wrap's lessons say only what the review table and row don't (an empty lesson shows nothing), scenarios read "Etienne instead of Brown (RB): +7.9"; a trade chart row's why only what its columns don't. An opened covered starter's line is "Slot counts 11.0 with auto-sub X (10.0)." with no chance-weighted "alone" number.
  - **With / without** (owner, 3 Dec 2026, Rodriguez and Tuten; display only): when a key teammate (`spikes.KEY_SHARE`) is in doubt, the opened row adds "If Tuten sits 14.2 · plays 9.1 (Tuten 60% to play)" (`scripts/with_without.py`, `players[].with_without`); the row's number, lineup and bids don't use it.
  - **Close calls:** a bench player within 10% of the weakest starter he could replace is flagged. The weakest starter is measured on slot worth, and with auto-subs the card never talks of holding a starter out. A close call compares expected points; on a bench player in doubt the dashed "starter to beat" mark sits at the score he would need if he plays (the starter's expected points ÷ his chance), and the chip reads "−0.8 exp vs <starter>".
  - **After kickoff:** the row shows only what he scored. No injury chip, close call, start/sit, late swap or "check news" mentions him (`suggestions.played`).
- **Waivers:**
  - **Best adds** comes first, ranked, one line each. Tapping one shows the drop(s) and the decision: claim now, wait or skip (`stakes`).
  - Then Your moves and **Players to gamble on** (`waivers.spikes`, `scripts/spikes.py`): free agents with a snap or usage step-up, a core teammate out, a new QB, or heavy trending adds. Each comes with its reasons and the trigger's hit rate.
    - A key teammate out (20%+ of the targets, 40%+ of the carries) always surfaces the up-to-3 free agents in his group our projection rates best this week, beyond the six rows (`key_mate_out`). A teammate hurt in his last game and not ruled on reads "listed Out, not ruled on yet".
  - K, DEF and the rest are folded.
- **Future lineups** (`scripts/future.py`, `board.future`): while this week's games are still on, a tab per coming week (to Week 17) with the lineup I'd set, the bench and up to 3 suggestions (an unfillable slot, changes from this week's lineup, close calls one per slot), and a Must-win label. Projections are each player's rest-of-season weekly value with that week's opponent and game, 0 on a bye or a long absence; they update once the week's games are in. **Next week runs our own model on that week's game** (`ctx.next_values`, its lines are out a week ahead; fast team-news builds reuse the last full build's copy, `.cache/next_values_*`, and warn when there is none or it's over 30 hours old), for every position. **RB/WR/TE weeks after next** are (next week's value + our own model on a neutral game) / 2, held flat; byes stay empty (`scripts/later_weeks.py`, `reports/research_later_weeks.md`: +0.91% vs the volume model's weeks × `matrix.scale`, z 6.3, all six seasons; RB 2026 −0.85%, watch it). One function values every player's rest of season, whatever his position, roster or view (`model.Ctx.ros_live`: RB/WR/TE `skill_ros_live`, QB `model.qb_ros`, K/DEF `waivers.kdef_ros_live`; trades read it through `trades.ros_weekly`), so a waiver target and his drop, or the two sides of a trade, are compared like for like (owner, 1 Dec 2026: Sampson over Etienne came from a free agent valued on the volume model's weeks × k, 12.0 a week for a back we had at 9.8, against a rostered back valued on our model). QBs' later weeks (`model.qb_ros`) scale from that next-week value by how the QB component model (`qb_proj`) rates each week against it, clipped 0.75–1.30. Owner, 30 Nov: scaling from this week carried Williams's 56.5-total shootout boost into Week 13 (21.9 vs Daniels 20.8); run on Week 13 itself, Daniels 21.6, Williams 19.5. Close calls that repeat a change line are dropped. Tested rolling origin 2021–26 (`scripts/research_qbros.py`, `QBProjector.as_of`): +0.94% vs holding the level (z 2.6, 5 of 6 seasons), +2.0% a week ahead (every season). Damped ratios, the component model alone and an opponent factor are no better. It leads Coming weeks; This week ends with a "Week N lineup" teaser.
  - **Schedule tags: the schedule is shown, not priced** (owner, 1 Dec 2026: "upcoming schedule makes me think Okonkwo can be dropped next week instead of Strange"; `scripts/sched_view.py`, `board.sched`). Wherever a later week's number shows, its opponent and rank against his position show with it ("@DAL 22nd"): Future lineups under each number, playoff opponents per week, and on Waivers a strip of the next four weeks and Weeks 15–17 on each Best-adds row and each drop row.
    - The rank is the model's own opponent-allowed measure (`matrix.allowed_recent`: points allowed to the position over the last 5 published games; 1 = toughest, `sched_view.TOUGHEST`; no rank under 3 games). K and DEF use the same definition; a DEF is ranked against the opposing offence. Red and green mark the toughest and softest thirds; the rank number is always there.
    - One table a build on the shared Ctx; cards (`players[].ros_sched`) and waiver rows (`sched_sum`) get it in a last add-only pass, so `players[].ros` stays exactly `Ctx.ros_live`. Display only: no projection, ranking, lineup, plan, bid or suggestion reads it.
  - **An absent starting QB keeps a starter's level in later weeks** (`model.qb_out_starter`, `qb_ros`): a QB who is ruled out but is his team's starter when healthy is anchored on the component model's projection of him as the starter, then priced by his chance of being back. A backup who is out stays at a backup's level.
  - **A team on bye or already playing still has later weeks:** a QB or K/DEF on bye scales from next week's value; a player whose game has kicked off uses his pre-kickoff value (`Ctx.live_values`).
  - **A QB we can't value never outranks one we can** (`model._keep_qbs`); his card says "No projection". The one exception: Sleeper's own starter keeps his slot when my only valued QB is on the bench.
- **Trades:**
  - **Find a trade player** comes first. The search says when an offer needs one of my draft picks.
  - A player the trade engine can't value is named in the board's warnings and the tab's notes (`trades.unvalued_note`); he counts 0 in the chart, offers and Future lineups. So is a rostered player who can't reach the chart (an id missing from the player file, a position we don't value).
  - **Get a pick** (`trades.pick_hunt`) sits under the search: choose any round of next season's draft (it opens on the round one of my keepers needs). Each team holding it shows the cheapest fair way to get it, per currency: the smallest FAAB amount (FAAB is worthless after the season), a pick swap at chart value, or a player. Cheapest for me first, then the likelier yes.
  - Then 3 suggested trades (fair only, `trade_tools.fair`), the analyser, the value chart and past trades.
  - There's no default target. A watch list appears only when `config.json` `trade_targets` names players.
- **Wrap:**
  - Result hero, then **Week N player review** (`wrap.review`; N is the reviewed week, since the header shows the current one): per player, expected vs actual for snaps, targets, receptions, catch rate, carries, yards per touch or target, TDs and points, with the reason for the miss.
  - Then lineup calls, scenarios and the model-check folds.
- **League (More):** playoff, title and last-place odds; **Your path to the playoffs**; keepers, verdict first.
  - **Path, not must-wins (owner, 30 Nov):** per-week "58% with a win, 14% with a loss" made every close week look like a must-win. The page leads with how many of my remaining win points (head-to-head and median each count one) get me in, from the season simulation (`league_sim.win_path`, `path_text`), e.g. "2 win points in hand this week; 3 of the 4 left gets you in about 77% of the time". Per-week odds stay folded under "Each week on its own".
  - **A week under way is drawn from what's scored** (`league_sim.live_dist`): starters whose game is final count their points, the rest are projected, with no form blend or team-strength offset. Week 12 had been a 46% coin flip in the season odds while the live matchup was 99.9%.
- **Coming weeks (More)** (`board.coming`, `scripts/coming.py`):
  - Replaces the Byes tab.
  - For each week to Week 17: have vs need at each position from byes, IR and Out/Doubtful, flex included.
  - Weeks 15–17 opponents.
- **Smoke test** (`tests/test_page.py`, `tests/smoke.mjs`) fails on:
  - any JS error;
  - a missing key section;
  - a sideways scroll;
  - a control under 44px;
  - Sleeper numbers outside How this works;
  - a suggestion line or why over 140 characters, a waiver importance class without a label, QB-changes rows out of line with their header;
  - a later-week row with an opponent on the board and no tag, or a tag without its rank number;
  - a row that says "if he plays", repeats the spread or total in a chip, shows an "Ours" line or a QB's quality on his own row, or a player in doubt without his asterisk;
  - suggestions folded where everything fits, or not folded where the lineup would leave the first screen (360x640 and 390x664);
  - a QB-changes line with the same man on both sides of the arrow, or one that is neither a change nor a check;
  - an Auto-subs / Late swap item over 2 sentences or 140 characters, or one that explains Sleeper;
  - the lineup comparison, the ranked adds or the trade search starting below the first screen;
  - starters' expected points (the board's numbers) that don't add to the Starters total, a total with or without its in-doubt mark wrongly, or a covered starter's row without his slot's worth and his sub;
  - a player in doubt whose row isn't his healthy number, or whose bar's median isn't on it (lineup, Future lineups, the waiver This week tile);
  - the team picker flow (`teams.json` and two boards): the owner's board by default with no picker, `?team=`, Switch team, the remembered choice, the stale notice, a missing board's message and `?pick`.

## Build (CLAUDE.md: Build and deploy)
- **Build:** `python scripts/build_board.py` (`--week N`, `--replay N`).
- **CI** (`.github/workflows/board.yml`): offline tests → build → browser smoke test → deploy from `main`.
  - Live-data tests warn only.
  - A failing section is left out and named at the top of the page.
- **Schedule** (UTC; times in `board.yml`): 19 regular builds a week at :10 (04:10 daily, 16:10 Mon–Sat after the waiver run, 01:10 Thu/Sat/Sun, 22:10 Thu/Fri/Sat).
  - **Team-news builds** start after inactives (kickoff − 90 min) and finish before kickoff. GitHub starts scheduled runs 5–160 minutes late and skips many, so each window (Sun 18:00, 21:05/21:25, SNF, MNF, TNF, and 2026's Saturday and Christmas games) has a cron every 15 minutes; a gate job (`scripts/ci_gate.py`) lets the first in time build and stops the rest.
  - Those builds take the fast path (`FAST_BUILD=1`: the weekly wrap and next week's projections from the cache): a 4–7.5-minute job. The wrap is rebuilt at most daily until 3 days after the week's last game, then kept.
  - About 250 Actions minutes a week if every cron runs (~1,080 a month of the 2,000), plus up to ~345 a month for the other teams' boards (8 builds a week, capped at 10 minutes each).
- **Every league member's board** (`scripts/league_boards.py`): `data/boards/{roster_id}.json` per team and `data/teams.json` (the picker's index); `data/board.json` stays the owner's. League-wide work (data, fits, matrix values, next week, league odds, trade contention, K/DEF models) runs once on a shared `Ctx` (`model.shared`); each team adds only its own lineup, matchup, waivers, trades, keepers, future, wrap part and suggestions (~20 s a team locally).
  - **Owner first (owner, 30 Nov: "I am the one paying and the main user"):** the owner's board is built and written, complete, before any other team's work; other teams are best effort within `OTHER_TEAMS_BUDGET` seconds (0 on team-news builds), a failure or timeout never fails the build, and a team not rebuilt keeps its last good board (`.cache/boards`), marked stale in `teams.json`. Minutes go to the owner: others are rebuilt only on the 04:10 build, Wednesday's 16:10 and every merge to main (owner, 3 Dec 2026, so a fix shows on every team's page at once; ~2 minutes a merge).
- **Prediction ledger** (`ledger` branch): freezes what was published before each kickoff, for grading. A player's entry also freezes the factor table (intercept and each factor's points) and the mean behind the projection; an older entry without them shows no factor table rather than a later model's. Each build also records the live expert ranks (with scrape date and when first seen) and Sleeper trending adds (with fetch time) in `signals_week_WW.json`.
  - Each player entry also records `sleeper_pts`, `own_pts`, `mean_pts` and `own_model` (which model published it). `python scripts/grade_ledger.py --git-ref origin/ledger` grades what was published (`reports/scorecard_2026.md`); it needs 3+ weeks before any bias call.
- **Champions and challengers** (`scripts/challengers.py`): each week the wrap scores the current design against alternatives; promotion follows the adoption rules.
  - **Shadow challengers** (owner, 4 Dec: "Test first"): the WR player effect, full (`pe30`) and under 8 only (`pe30_lt8`), graded each week against the model as served, overall, last 4, under 8 and 8+; never promoted, nothing on the page but the wrap's Challengers fold. Residuals this season come from the shadow walk's graded weeks; at most 2 new median fits per full build, none on team-news builds; fits kept in `.cache/shadow_median`.
- **Live site:** https://louis-swanepoel1.github.io/nfl_fantasy/

## Tests (CLAUDE.md)
- `python -m unittest discover tests`.
- The deploy gate runs every offline suite listed in `board.yml`, with no network, plus the browser smoke test.
- CI has no numpy: test with numpy hidden (a `numpy.py` that raises `ImportError` on `PYTHONPATH`).
- Every new rule or data source gets an offline test. Deliberately breaking a rule must fail a test.

## Working agreement (CLAUDE.md)
- **Standard library only** at runtime; numpy offline only. Small, explainable models: the page shows every factor's contribution.
- **Build in small slices** and run each against live data before calling it done. Propose a plan before any large change.
- **Examples expose bugs; fixes are general** (owner, 28 Nov 2026). When a specific player shows a problem (Herbert → McConkey, the Steelers QB change, BTJ with Parker Washington out, Warren vs Okonkwo), fix the general mechanism for every team and player. Test it on synthetic cases, and use the named players only to check the live result. Never add player-specific code or special cases.
- **When a rule changes,** update this file briefly and put the evidence in `reports/`.
- **Something the owner mentions that we don't take into account becomes a backlog note (owner, 1 Dec 2026; always, unasked).** Add it to `BACKLOG.md` §3 with his words, what the model or page does today, anything already tested, and the test or display change that would incorporate it. Say so in the reply.
- **One method per quantity** (code review, 30 Nov 2026, `reports/code_review_2026_11_30.md`). Before writing a helper, use the shared one:
  - rest of season: `Ctx.ros_live`;
  - a week-keyed dict (int in process, str after JSON): `scripts/weekkeys.py` (`wk_get`, `wk_items`), never `d.get(str(w))`;
  - best lineup and slot rules: `scripts/lineup.py` (slots from the league's `roster_positions`); bye cover respects slot eligibility (`suggestions.slots_filled`);
  - this week's lineup worth after a roster move: `model.week_planner` (never a second lineup fill);
  - an absent starting QB: `qb_context.out_starter`;
  - a player's short name: `suggestions.last_name` (multi-word surnames, suffixes dropped) and `suggestions.short_names` for a roster. Still on their own copies: `future.short` and the page's `qbLast`;
  - injury statuses: `scripts/status.py` (one table: healthy, questionable, doubtful, out this week, long term, not with the team).
  - Every Python caller uses them (second wave, 3 Dec 2026: `waivers.py`, `trades.py`, `returns.py`; the `model.UNAVAILABLE`/`SLOT_ELIGIBLE` aliases are gone). Still on its own copy: the page's JavaScript (`reports/lineup_status_inventory.md`, section 5). A live status is injury evidence for a return curve only when the table files it as Questionable, Doubtful, Out or long-term (DNR, NA, Inactive and unknown strings are not); nobody "can go on IR" in a league with no reserve slot.
  - **One status rule:** ruled out (chance of playing 0): Out, IR, PUP, NFI, suspended, COV, NA, DNR. Expected out (not started; out for teammates' roles): those and Doubtful. An unknown string counts as questionable.
  - A section that fails softly appends to `inp.warnings`; `build_board` shows that list at the top of the page.
- **Agents.** Larger work goes to specialist agents in their own worktrees (`.claude/worktrees/`, git-ignored). Each gets a written brief: task, data, deliverables, tests, what not to touch, report format.
  - **Small jobs, fresh agents (owner, 30 Nov 2026; always, unasked):** one well-scoped job per agent; split big work into phases (e.g. build side, then page) and start a new agent for each phase instead of extending one. Follow what's known to give Claude its best coding results: a clear goal and acceptance tests up front, the relevant files named, explicit don't-touch lists so parallel agents never edit the same file, tests run before reporting, and the chief of staff reviewing and integrating every result.
  - Agents commit but never push. The chief of staff integrates and opens one PR per round.
  - **Keep working, few agents at a time (owner, 1 Dec 2026: "let's do less parallel work and keep on working instead of limiting... when a task is fully done, continue with the next even if I haven't merged. We can rebase if needed").** **One agent at a time** (owner, 2 Dec: "We are still hitting the limit. Do one agent at a time. Stay as chief of staff agent. You keep the plan on track"): build, then its review, then its fix, in turn. The chief of staff builds nothing itself: it briefs, checks each result, integrates, keeps `BACKLOG.md`'s ranked plan current and reports. When a task is reviewed, tested and its pull request is up, start the next one on top of it without waiting for the merge; rebase or merge main in when needed. Tell the owner what each pull request holds as it grows.
  - **Two agents for smaller tasks, one for big (owner, 2 Dec 2026, evening).** Two small jobs may run side by side when they edit different files; a big job (a model change, a wiring job, anything over about 60 calls) runs alone. This replaces "one agent at a time" of earlier that day.
  - **Reviews stay; watch the usage (owner, 30 Nov 2026).** Every build job that touches decision logic or the model gets an independent reviewer. **A page-only change (words, layout, display) is reviewed by the chief of staff** (owner, 2 Dec 2026: "Review page-only changes yourself, keep reviewers for the rest"): he reads the whole diff and the before/after text of all 12 boards, and checks the cases a roster can produce that the owner's doesn't (two players with one surname, long names, an unknown listing, no bench cover). Jobs run in turn, one agent at a time (owner, 2 Dec), and a review never runs alongside its build. Each agent commits a checkpoint after every step, and pauses come between rounds rather than inside one. The owner says "pause" to stop a run; finished work is kept.
- **Backlog order (owner, 2 Dec 2026: "ranked according to time dependency, like development time and model improvement likelihood. If UI changes are requested and can be implemented quite simply, they top the backlog").** `BACKLOG.md` opens with one ranked execution plan, and work is taken from the top:
  1. simple page changes the owner asked for;
  2. work already built that only needs its review or fix;
  3. everything else by chance of improving the model (or the decision) against development time: short and likely first. A dated need (this week's games, the playoff weeks) moves an item up.
  - Each row carries its development time (S hours, M a day, L several days) and its chance of helping, with the evidence. Re-rank when an item lands, a result changes a chance, or the owner adds a request.
- **Save tokens:**
  - New ideas go into `BACKLOG.md` §3, the research queue, which one agent runs weekly (Tuesday, after the games).
  - Agents run on the model the owner selected for the session, with no per-agent override (owner, 1 Dec 2026; this replaces "cheaper models for wiring, tests and PR chores").
  - Read result tables, not logs.
  - Use a saved board instead of a fresh live build when a check allows it.
  - **Where the tokens go (owner, 2 Dec 2026: "can we do this more efficiently? What is costing us the most?"; measured on 23 agents, `BACKLOG.md` §2).** Every tool call re-reads the agent's whole conversation, so cost grows with calls × conversation length: a 240-call agent cost 91M re-read tokens, a 22-call one 2.5M.
    - **A call budget in every brief:** about 60 tool calls for a build, 40 for a review, 30 for a fix. An agent that runs out commits and reports what is left; the next agent is fresh.
    - **Smaller jobs:** one mechanism per agent. A job that needs more than its budget is two jobs.
    - **The fix round closes blocking findings only.** Minor findings go to `BACKLOG.md`.
    - **Shared check tools, not a new harness per agent** (`scripts/dev/`, to be built once: 12 boards from the cache before and after with a text diff, the mutation run, the gate with the network blocked). Commands print a table or the last lines, never a log.
    - **Checks sized to the change:** a words-only or page-only change needs the gate, the page test and the before/after text of the boards; fuzzing and mutation runs are for decision logic and model changes.



## Superseded CLAUDE.md wording

(7 Dec 2026, repo made public)
- **Schedule** (UTC, `board.yml`): 19 regular builds a week at :10 (04:10 daily, 16:10 Mon–Sat, 01:10 Thu/Sat/Sun, 22:10 Thu/Fri/Sat). **Team-news builds** after inactives (kickoff − 90 min), a cron every 15 minutes per window, gated by `scripts/ci_gate.py`; fast path (`FAST_BUILD=1`). The wrap is rebuilt at most daily until 3 days after the week's last game. Budget ~1,080 of 2,000 Actions minutes a month, + ~345 for other teams. (d: Build › Schedule)
- **Weekly blend training** (`.github/workflows/train_blend.yml`, `scripts/dev/train_weekly.py`, `reports/foundation_training_job.md`): Tuesday 13:17 UTC (15:17 SAST) with a Wednesday catch-up, September to December, graded weeks 2–16. A standard-library preflight stops in about a minute when there is nothing to fit, the stores are missing or the season isn't set up. Steps: refresh, feature store, labels, matrices, `extend`, `current`, verify with the live loader; always `--root .cache/blend/mat`. It commits only after every step passes, only from `main`, only to the `blend-train` branch (exports plus the stores that must not be lost: walk-forward files, labels, tuning choices); never to `main`. Training rows read the ledger's rank scrapes, as live scoring does. While a switch is on, a build takes a position's export from `blend-train` when it is newer, not after the build's week and passes the live loader; else main's. About 175 Actions minutes a month if every run is cold; total about 1,650 of 2,000. The slow feature-store suites run in the numpy job (`TRAIN_TESTS`), not the build gate.

Replaced 7 Dec 2026 (owner: Base and Blend names):
- **Everything uses our own model, always (owner's standing rule, 30 Nov 2026).** Every number on the page comes from `scripts/own_model.py`, or from the blend built on it where its switch is on (below); no Sleeper input; where ours trails, improve ours, never fall back. `scripts/matrix.py` and Sleeper's projection are benchmarks only. `data/own_switch.json`: every position on (`own_model.switch_verdict`). The gap to Sleeper is information we lack, not shrinkage. (d: Model › Everything uses our own model)
Old lines kept word for word when a rule was reworded, newest last.

### 4 Dec 2026 (asterisk explainer, Future lineups bands; owner)
  - **A player in doubt shows his healthy number with the asterisk** (owner, 3 Dec 2026): `healthy_pts` ("7.4*"), his if-plays range (`range.plays`), chance in the opened line (`rangeOf`); same in Future lineups (`future.healthy_number`) and the waiver This week tile (`this_week_healthy`); the total reads "105.8 pts*" (`AST_SUM`). A covered starter shows "slot 11.0" and a chip naming his sub; the sub reads "Auto-sub for <starter>".
- **Future lineups** (`scripts/future.py`, `board.future`; d: Page › Future lineups): while games are on, a tab per week to Week 17 with the lineup, bench, ≤ 3 suggestions and a Must-win label; 0 on a bye or long absence. Next week runs our model on that game (`ctx.next_values`; fast builds reuse `.cache/next_values_*`, warn if missing or over 30 hours old). RB/WR/TE weeks after next = (next week + neutral game) / 2, flat (`scripts/later_weeks.py`). QBs: `model.qb_ros`, clipped 0.75–1.30. **One function values every rest of season:** `model.Ctx.ros_live` (RB/WR/TE `skill_ros_live`, QB `model.qb_ros`, K/DEF `waivers.kdef_ros_live`; trades via `trades.ros_weekly`). An absent starting QB keeps a starter's level (`model.qb_out_starter`). Bye or kicked off: `Ctx.live_values`. An unvalued QB never outranks a valued one (`model._keep_qbs`), except Sleeper's starter when my only valued QB is benched.

### 4 Dec 2026 (drop cost is the lineup's loss; owner)
   - Pair every add with a drop; drops ranked on cost over the weeks the claim covers (`cost_gross`, `waivers.drop_candidates_by_cost`). A second K or DEF is a spare worth only its weekly gain over the kept one.

### 4 Dec 2026 (Keepers view under More; owner)
- **League (More):** playoff, title and last-place odds; **Your path to the playoffs** (owner, 30 Nov: win points that get me in, `league_sim.win_path`, `path_text`; per-week odds folded under "Each week on its own"); keepers, verdict first. A week under way is drawn from what's scored (`league_sim.live_dist`).

### 4 Dec 2026 (stakes count the median game; coverage audit P4)
   - **Each move is a decision** (`scripts/stakes.py`): claim now, wait for the run after the drop's game, or skip, scored as playoffs × Δ playoff odds + title × Δ title odds + avoid_last × Δ not-last odds, through the matchup's win slope and `league_sim` swings; waiting counts rivals' claims per run at his position.
### 5 Dec 2026 (expert rankings removed; owner)
  - Young WR/TE: prospect model (`keepers_fit.py prospect`, `reports/keepers_prospect.md`). WR adds dynasty rank (scrape ≤ 45 days old, `data/training/dyn_ranks.json.gz`) and off-season context; unknowns read the training mean (`fill`) until `keepers.set_prospect_offseason` runs. (d: League › WR also uses)
- **Adopted inputs** (d: Model › the bullet named): **expert ranks** (`scripts/ecr_hist.py`; FantasyPros weekly, ROS, preseason rank within position, latest scrape dated before the game; RB/WR all three, TE weekly, none at QB/K/DEF; no scrape → model without them, `own_model.NEEDS`); **matchups are priced by the lines** (opponent inputs add nothing on top); **kicker** (`own_model.add_k`: `om_k_ppa`, `om_k_imp2`); **injury news** (`scripts/news.py`: `nw_r_inj`, `nw_r_inj × om_shr` at RB/WR; earlier weeks' rosters only, this week's status from the row, 0 without news; ledger keeps Sleeper's news fields, `ledger.news_before`); **RB backups** (`om_rb_esh`, `om_b_snap_jump`; "HB" snap labels kept, `sources.snap_label_kept`, owner 3 Dec); **DEF vs a new starter** (`def_nq_late`: a career backup or late pick, under 16 starts, pick 101+ or undrafted, first start ≈ +1.8). Route share is dormant until nflverse publishes 2026 participation (`route_share.py available`).
- **nflverse:** stats, snaps, injury reports, depth charts, schedules and lines, play-by-play. **Others:** PFR, ffopportunity, DynastyProcess IDs and FantasyPros ranks (history packed in `data/training/ecr_hist.json.gz`; `ecr_hist.py pack` each season), Open-Meteo; NGS and participation tested, not inputs.
  - **RB, WR and TE fit the median directly** (owner, 3 Dec 2026: "we are graded on absolute error, so fit absolute error"; `own_model.FIT_MODE`, `fit_median`); QB, K, DEF and `without_needs` keep mean + shift. Fast builds read the cached fit, else `median_earlier_fit`, else mean + shift, with a page warning; ledger records `own_fit`; challengers can't fit a median (research only). Watch rows 3+ under the mean; re-check after 4 graded weeks. (d: Model › RB, WR and TE fit the median)
- **Point-in-time or nothing.** Undatable features aren't fitted; ranks dated by scrape, strictly before the game's date; trending adds display only, recorded in the ledger.
### 4 Dec 2026 (one in-doubt rule; coverage audit P2)
   - With Sleeper's AutoSubs (`settings.max_subs` > 0, read live; 2 a week here), each starter in doubt still to play gets an auto-sub, not a manual swap (`model._auto_subs`); unknown listings and `model.hurt_pending` count as in doubt. A sub fits the slot and is expected to play; the starter may trade slots to reach a better one. Order: most starters covered, most valuable starters, sound subs, sub points, fewest moves; one sub per starter; a sub in doubt only when no sound one fits (said).

### 5 Dec 2026 (auto-sub cards and rows without numbers; owner)
   - **The words** (owner: "Concise with maybe some data to back it up, not a article"): action, then numbers ("Auto-sub Etienne for Smith by Sun 20:00. Smith 72% to play, 12.1 healthy"); never "if active"/"if he plays" (`model.healthy_words`; `tests/test_words.py`); ≤ 2 sentences and 140 characters (`model.SAY_MAX`, `model._say`), numbers give way first; last names (`suggestions.short_names`); nothing explains Sleeper.
   - **Slot worth** (`model.slot_value`, `lineup_worth`): chance × his value + (1 − chance) × the sub's; used by lineup choice, rows, totals, close calls, importance, odds. With auto-subs the lineup is searched (`model._plan_week`): a bench-for-starter switch kept at 0.5+ gain (`SLOT_SWITCH_MIN`), once per slot; locked players never move.

### 5 Dec 2026 (rule 5 order by expected gain, sound subs, slight doubts; review)
   - With Sleeper's AutoSubs (`settings.max_subs` > 0, read live; 2 a week here), each starter in doubt still to play gets an auto-sub, not a manual swap (`model._auto_subs`). **One "in doubt" rule** (`status.in_doubt`, board `players[].in_doubt`; audit P2, 4 Dec): under 95% to play listed or not, any listing (unknown ones too), or `model.hurt_pending`; ruled out is out, not in doubt. The page's asterisk, auto-subs, late swaps and the "check news" suggestion all read it. A sub fits the slot and is expected to play; the starter may trade slots to reach a better one. Order: most starters covered, most valuable starters, sound subs, sub points, fewest moves; one sub per starter; a sub in doubt only when no sound one fits (said).
   - **Slot worth** (`model.slot_value`, `lineup_worth`; never shown on a row or card, 5 Dec): chance × his value + (1 − chance) × the sub's; used by lineup choice, totals, close calls, importance, odds. With auto-subs the lineup is searched (`model._plan_week`): a bench-for-starter switch kept at 0.5+ gain (`SLOT_SWITCH_MIN`), once per slot; locked players never move.

### 5 Dec 2026 (no weights on the page or in published boards; owner)
- **Prediction ledger** (`ledger` branch): freezes each pre-kickoff publication with its factor table and mean (`sleeper_pts`, `own_pts`, `mean_pts`, `own_model`), plus live ranks and trending adds (`signals_week_WW.json`). Grade with `python scripts/grade_ledger.py --git-ref origin/ledger` (`reports/scorecard_2026.md`); 3+ weeks before any bias call.
- **Standard library only** at runtime; numpy offline only. Small, explainable models: the page shows every factor's contribution.

### 5 Dec 2026 (model type: best accuracy wins; owner)
- **Standard library only** at runtime; numpy offline only. Small, explainable models, but the page never shows weights or factor contributions (owner, 5 Dec 2026: "remove the "why 13.5 pts" etc from all locations. It basically gives our entire weighting system away"); the private ledger keeps them for grading.

### 6 Dec 2026 (effect indicators allowed on the page; owner)
Replaced in the working agreement by "The page never shows the model: no weights, per-factor points or factor table ... Effect indicators are allowed":
- The page never shows weights or factor contributions (owner, 5 Dec 2026: "remove the "why 13.5 pts" etc from all locations. It basically gives our entire weighting system away"); the private ledger keeps them for grading.
- **Standard library only** at runtime. Offline fitting may use numpy, scikit-learn and LightGBM (private venv). The live model is whatever wins on accuracy, any type (owner, 5 Dec 2026: "Best accuracy wins"); trees or blends are exported as data and run on the standard library. The page never shows weights or factor contributions (owner, 5 Dec 2026: "remove the "why 13.5 pts" etc from all locations. It basically gives our entire weighting system away"); the private ledger keeps them for grading.

### 6 Dec 2026 (weekly rank as a blend member at RB and TE; the blend behind a switch; owner)
Replaced by "Expert ranks: one use only" and "The blend" in CLAUDE.md. The old lines, in full:

- **Everything uses our own model, always (owner's standing rule, 30 Nov 2026).** Every number on the page comes from `scripts/own_model.py`, no Sleeper input; where ours trails, improve ours, never fall back. `scripts/matrix.py` and Sleeper's projection are benchmarks only. `data/own_switch.json`: every position on (`own_model.switch_verdict`). The gap to Sleeper is information we lack, not shrinkage. (d: Model › Everything uses our own model)
- **No expert rankings, anywhere** (owner, 5 Dec 2026: "We need to remove expert rankings from our model. This would mean a rework, but I am serious about it."; `reports/remove_expert_ranks.md`). No FantasyPros rank (weekly, ROS, preseason, dynasty) or anything built from one is an input, a value, a keeper verdict, a bid, a trade tag or a page number; `own_model.RANK_FIELDS` is checked against every model's inputs. One model per position (`own_model.NEEDS` is empty). Cost, rolling origin 2021–26: RB −1.95%, WR −1.87%, TE −1.52% (all z ≤ −4.8); RB and WR now trail the matrix and stay on by the owner's rule. The ledger still records the scrapes (`signals_week_*.json`), display-free. Phase 2 replaces the lost information with our own point-in-time inputs.
- **nflverse:** stats, snaps, injury reports, depth charts, schedules and lines, play-by-play. **Others:** PFR, ffopportunity, DynastyProcess IDs; FantasyPros ranks are recorded in the ledger only, never used (the old history pack `data/training/ecr_hist.json.gz` and `ecr_hist.py` are research only), Open-Meteo; NGS and participation tested, not inputs.
- **Point-in-time or nothing.** Undatable features aren't fitted; no expert ranks (ledger record only); trending adds display only, recorded in the ledger.

### 6 Dec 2026 (blend switches on for RB, WR and TE; owner)
The old line, in full:

- **The blend: new RB, WR and TE models behind a switch** (owner, 5 Dec 2026; `reports/foundation_bakeoff.md`, `foundation_champion_check.md`, `foundation_wirein.md`). `data/blend_switch.json`, per position, all off; turning one on is the owner's call. QB, K and DEF keep their models (no challenger beat QB).

### 7 Dec 2026 (RB event inputs in the blend; owner)
The old line, in full:

  - **Events scale with the player** (`reports/blendfix2_round.md`, `blendfix2_review.md`; `blend_model.DERIVED_X`): the median-regression member at WR and TE reads an event × the player's level: listed Questionable or Doubtful (WR, TE), the expected QB's quality change and a swapped QB (WR), wind 15+ mph (WR, TE). A TE whose team's QB changed this week takes the line lean's full weight, 0.5 (`QB_LEAN_POS`). This week's events never reach the neutral later-weeks game (`blend_model.NEUTRAL_GAME`). Sound path, within selection noise: WR +0.04%, TE +0.05%, every season; listed starters WR +1.5%, TE +1.2%. RB unchanged. RB's pooled member is pinned to its own column list (`train_blend.H5_COLS_SHA`): a change to the shared columns is refused, never fitted silently.
- **CI** (`.github/workflows/board.yml`): offline tests → build → browser smoke test → deploy from `main`. Live-data tests warn only. A failing section is left out and named at the top of the page.
  - Agents commit but never push. The chief of staff integrates and opens one PR per round; it builds nothing itself, keeps `BACKLOG.md`'s plan current and reports.
# Fantasy Coach

  - **Events scale with the player** (`reports/blendfix2_round.md`, `blendfix2_review.md`; `blend_model.DERIVED_X`): the median-regression member at WR and TE reads an event × the player's level: listed Questionable or Doubtful (WR, TE), the expected QB's quality change and a swapped QB (WR), wind 15+ mph (WR, TE). A TE whose team's QB changed this week takes the line lean's full weight, 0.5 (`QB_LEAN_POS`). This week's events never reach the neutral later-weeks game (`blend_model.NEUTRAL_GAME`). Sound path, within selection noise: WR +0.04%, TE +0.05%, every season; listed starters WR +1.5%, TE +1.2%. **RB** (owner, 7 Dec: "Should be included"; `reports/blendrb_round.md`) has its own forms: the listing and the QB change × expected carries and × expected targets, a swapped QB × targets, wind 15+ × the implied total, in L2 and L3. They are level (−0.003%, z −0.7; every gap sound, every |effect| ≤ 0.07%): RB's stack puts about 4% on those members and almost none on lead backs, so the RB gaps stay open (wind 15+ starters −3.1 points). Listing and QB change are kept under the facts rule; wind passed the sound path at a level effect. RB's names are RB-only, so its pooled member never reads them. RB's pooled member is pinned to its own column list (`train_blend.H5_COLS_SHA`): a change to the shared columns is refused, never fitted silently.

  - Young WR/TE: prospect model (`keepers_fit.py prospect`, `reports/keepers_prospect.md`). WR adds the off-season context (vacated targets, drafted rookies, team change); no dynasty or expert rank (owner, 5 Dec 2026). Unknowns read the training mean (`fill`) until `keepers.set_prospect_offseason` runs. (d: League › WR also uses)

- **Expert ranks: one use only** (owner, 5 Dec 2026, late: "Ranks at TE and RB", after `reports/foundation_ranks.md`; it narrows the same day's "No expert rankings, anywhere", `reports/remove_expert_ranks.md`). The FantasyPros **weekly** rank is one member of the blend at RB and TE, inside the model only. TE uses it on every build. RB uses it only when the latest weekly scrape is at most 3 days before the game's date, else the rank-free blend (owner: "Fresh only, 3 days"; `reports/foundation_rankgate.md`: always-on loses 2.38% midweek, z −7.4). Nowhere else: not WR, QB, K, DEF, keepers, bids, trade tags or any page number; no ROS, preseason or dynasty rank. `own_model.py` itself stays rank-free (`own_model.RANK_FIELDS` is checked against its inputs; `own_model.NEEDS` is empty), so the fallback never needs a scrape. The ledger still records the scrapes (`signals_week_*.json`).

- **Expert ranks: coming back wherever they help** (owner, 7 Dec 2026: "Include it then. Everywhere it helps"; `reports/research_ranks_back.md`). Restored so far: the keeper WR dynasty rank (League, above). Until each further use is built, reviewed and written here, the 5 Dec rule that follows still describes the code (owner, 5 Dec 2026, late: "Ranks at TE and RB", after `reports/foundation_ranks.md`; it narrows the same day's "No expert rankings, anywhere", `reports/remove_expert_ranks.md`). The FantasyPros **weekly** rank is one member of the blend at RB and TE, inside the model only. TE uses it on every build. RB uses it only when the latest weekly scrape is at most 3 days before the game's date, else the rank-free blend (owner: "Fresh only, 3 days"; `reports/foundation_rankgate.md`: always-on loses 2.38% midweek, z −7.4). Not yet anywhere else: not WR, QB, K, DEF, bids, trade tags or any page number; no ROS or preseason rank. `own_model.py` itself stays rank-free (`own_model.RANK_FIELDS` is checked against its inputs; `own_model.NEEDS` is empty), so the fallback never needs a scrape. The ledger still records the scrapes (`signals_week_*.json`).

- **nflverse:** stats, snaps, injury reports, depth charts, schedules and lines, play-by-play. **Others:** PFR, ffopportunity, DynastyProcess IDs; FantasyPros weekly ranks feed only the blend's RB and TE rank member (history pack `data/training/ecr_hist.json.gz`, `ecr_hist.py`; live scrapes are recorded in the ledger), Open-Meteo; NGS and participation tested, not inputs.

- **Point-in-time or nothing.** Undatable features aren't fitted; expert ranks only as the blend's RB/TE member, dated by scrape; trending adds display only, recorded in the ledger.

- **Wrap:** result hero, then **Week N player review** (`wrap.review`, N = the reviewed week: expected vs actual by stat group with the reason for the miss), lineup calls, scenarios, model-check folds.

  - **WR:** the average of a median regression and boosted trees, with a walk-forward median shift, for every WR number; no ranks (+2.37% vs own_model, z 9.5).

- **Keepers** (from 2027): two a team, at most two seasons in a row (follows him across teams). Cost: the round before the one he was drafted or kept in (survives drops and pickups); undrafted round 7; first-rounders can't be kept; without his round's pick he can't be kept unless I trade it back. Never K or DEF. "Keep nobody" is valid. (d: League › Keepers)

     - **Go big** (owner, 13 Dec 2026: "a price to win, and bids allowed to reach that price"; `scripts/go_big.py`, `bid_value.go_big_bid`, `reports/research_faab_breakouts.md`, `reports/go_big_build.md`): a free agent our value ranks as a starter at his position this week (cut from the live `roster_positions` and team count: RB 24, WR 36, TE 12 here), the first week this season (our model's rows for earlier weeks); RB/WR/TE only. Price to win from this league's claims in that class (RB, WR/TE), recomputed each build: 75th percentile the bid, 90th "if others chase", capped at my FAAB. Only when he starts for me now and is worth $1+ to my goals does his bid rise to it; every other bid is unchanged.
  - **Go big band** (owner, 13 Dec 2026; `waivers.go_big`, `goBigBand`): at the top of Best adds, only when there is a row: name, position, one line why, the bid ("Bid $37; $50 if others chase"); tap for the measured rate and that about 4 in 10 lose the role within a month. His Best adds box says "Go big" instead of repeating the bid; his plan claim leads "Go big on X: bid $37". Every league member's board, own FAAB.

- **Navigation:** bottom bar This week, Waivers, Trades (when `board.trades` exists), Wrap. More: Switch team ("Now: <team>"), League, Coming weeks, theme. How this works only behind ⓘ (owner, 4 Dec). The view sits in the URL hash.
- **Start/Sit** (owner, 14 Dec 2026: "any two players can be selected and one is lit green"; `board.start_sit`, `scripts/start_sit.py`, `reports/start_sit_page.md`): two halves, "Player 1" / "Player 2", "+ Tap to Choose"; **nothing preselected or remembered**, ever. A full-screen search over every row (name without accents, team, position chips, 50 shown) fills a half with the number (`v`, the one Your lineup uses), floor–ceiling bar, kickoff, chance to play when in doubt, points so far when kicked off. The higher number is lit green with "Start" (the other "Sit"); equal numbers "Too close to call"; no number, bye or ruled out says why with no green, except a ruled-out player loses to one with a number, and one the lineup won't start (`x`: Doubtful, IR spot) loses to one it would; no shared slot adds "They can't fill the same lineup spot in this league". Same week and clock as This week; a board without the section says "Start/Sit isn't available on this board yet".


- (Superseded 14 Dec 2026 by the page paragraph in CLAUDE.md) Line as it stood: `caller_note` on lineup and Players to gamble on rows (never a trigger).
- (Superseded 14 Dec 2026 by the Start/Sit next-game rule in CLAUDE.md, `reports/start_sit_next_game.md`) Line as it stood:
- **Start/Sit** (owner, 14 Dec 2026: "any two players can be selected and one is lit green"; `board.start_sit`, `scripts/start_sit.py`, `reports/start_sit_page.md`): two halves, "Player 1" / "Player 2", "+ Tap to Choose"; **nothing preselected or remembered**, ever. A full-screen search over every row (name without accents, team, position chips, 50 shown) fills a half with the number (`v`, the one Your lineup uses), floor–ceiling bar, chance to play when in doubt, points so far when kicked off, and no kickoff date or time (owner, 14 Dec: "more player relevant stats, not game relevant stats"). Under it, lines aligned across both halves: game script ("Favoured by 6.5"), over/under and his team's implied points, weather (temperature, wind, rain, Dome, Roof closed; none when unread), target and carry share (weighted, last 4), snap share, last 3 games' points, a QB's passes and runs a game; only what exists (`g[team]` spr/tot/imp/wx once per team, row sh/s4/cs/sn/l3/at/ca; same formulas as Your lineup, `reports/start_sit_page.md`). The higher number is lit green with "Start" (the other "Sit"); equal numbers "Too close to call"; no number, bye or ruled out says why with no green, except a ruled-out player loses to one with a number, and one the lineup won't start (`x`: Doubtful, IR spot) loses to one it would; no shared slot adds "They can't fill the same lineup spot in this league". Same week and clock as This week; a board without the section says "Start/Sit isn't available on this board yet".

- (Superseded 14 Dec 2026 by Future weeks on This week's basis and the rename, `reports/future_weeks_basis.md`) Lines as they stood:
- **Median, not mean,** at QB/RB/WR/TE (graded on MAE). Sums use the mean (`mean_pts`): team totals, win %, ranges, league odds.
    - **Later weeks read the card's priced number** (`ros.weekly`; `future.week_lineup`, `coming.classify`), never priced twice, never zeroed while the chance is above 0. Coming weeks counts a need only for a certain absence. This week only `model.hurt_pending` is "in doubt" ("In doubt: Watson (WR, 49% to play Week 13)"), never a need (`coming.P_BACK_AVAILABLE`). A hole suggestion names only certainties ("can't play").
6. **Byes and playoffs.** Coming weeks shows needs by week (byes, IR, Out) and Weeks 15–17 opponents; check both before any bid.
- **Navigation:** bottom bar This week, Waivers, Start/Sit, Wrap. More: Switch team ("Now: <team>"), Trades (when `board.trades` exists; `#trades` still opens it; owner, 14 Dec), League, Coming weeks, theme. How this works only behind ⓘ (owner, 4 Dec). The view sits in the URL hash.
- **Coming weeks (More)** (`board.coming`, `scripts/coming.py`): replaces Byes; per week to 17, have vs need by position (byes, IR, Out/Doubtful, flex included); Weeks 15–17 opponents.

- **CI** (`.github/workflows/board.yml`): offline tests → build → browser smoke test → deploy from `main`. Live-data tests warn only. A failing section is left out and named at the top of the page. A merge that changes only `BACKLOG.md`, `CLAUDE.md` or `reports/` doesn't build (`paths-ignore`; owner, 7 Dec).
  - A section that fails softly appends to `inp.warnings`, shown at the top of the page.

- (Superseded 15 Dec 2026 by the newly signed kicker rule in CLAUDE.md, `reports/new_kicker_fix.md`) Line as it stood:
- **K/DEF streams** only when the claim lands before his kickoff and my slot isn't locked (`waivers.helps_this_week`); otherwise a switch valued from his first playable week, claimed at the first run after my K/DEF's game (`waivers.kdef_ros_live`). A stream drops only a **bench** player whose cost (`waivers.drop_cost`, `stream_drop_costs`, `keeper_loss`: priced ROS over the 4th-best free agent, floored weekly, + keeper value + a competing claim's gain) is below its gain and who is worth no more than the best free agent at his position; else no stream (`plan.stream_off`). Never a stream without a drop. Each K/DEF step counts only over the steps above it and must clear 1.5 points; the K/DEF cards say what the plan does (`waivers.kdef_advice_from_plan`).

- (Superseded 16 Dec 2026 by Go for it only when he plays for me, tiers and weeks_in_lineup in CLAUDE.md) Lines as they stood:
- **Go for it** (owner, 13 Dec 2026: "a price to win, and bids allowed to reach that price"; `scripts/go_for_it.py`, `bid_value.go_for_it_bid`, `reports/research_faab_breakouts.md`, `reports/go_for_it_build.md`): a free agent our value ranks as a starter at his position this week (cut from the live `roster_positions` and team count: RB 24, WR 36, TE 12 here), the first week this season (our model's rows for earlier weeks); RB/WR/TE only. Price to win from this league's claims in that class (RB, WR/TE), recomputed each build: 75th percentile the bid, 90th "if others chase", capped at my FAAB. Only when he starts for me now and is worth $1+ to my goals does his bid rise to it; every other bid is unchanged.
- **Go for it band** (owner, 13 Dec 2026; `waivers.go_for_it`, `goForItBand`): at the top of Best adds, only when there is a row: name, position, one line why, the bid ("Bid $37; $50 if others chase"); tap for the measured rate and that about 4 in 10 lose the role within a month. His Best adds box says "Go for it" instead of repeating the bid; his plan claim leads "Go for it on X: bid $37". Every league member's board, own FAAB.
