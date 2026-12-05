# Foundation rebuild: design (Phase 1, 5 Dec 2026)

Brief: `reports/foundation_brief.md`. Status and resume: `reports/foundation_status.md`. Probes: `scripts/dev/foundation_probes/` (run on 5 Dec 2026; every "verified" below is from them or from the cached files).

This document is for two readers: the Phase 2 builder (feature store) and the Phase 3 researcher (bake-off). Each should be able to work from it without asking questions. Where a choice is the owner's, it is in section 6 with a recommendation, and the default to build on until he answers.

## The design in ten lines
1. **Two layers.** *Facts* are what each source published, one record per game (or per report, snapshot, scrape), each with the time it became known. *Features* are pure functions of the facts known before a row's kickoff. A feature function is handed a view that cannot return a later fact, so a leak has to be written on purpose, and the tests catch it.
2. **Nothing is dropped by hand.** Every dated metric becomes a feature, in several windows (last game, last 4, season, last season, career, recency-weighted). Inputs that earlier research tested and dropped are in the store. The model's fit decides the weights.
3. **Three banned things, checked at import and in tests:** expert ranks of any kind; Sleeper's projection (benchmark only); anything from the row's own game.
4. **Coverage and scheme data exist for 2018–2025 only.** nflverse has not published 2026 participation (404 on 5 Dec 2026; the 2025 file was published in February 2026). Live 2026 scheme inputs are therefore *carried and estimated*: last season's rates, moved with the defensive play caller, and updated in season from the charting that is live (FTN blitz and box counts, PFR, play-by-play).
5. **A free, dated-enough play-caller list exists** (offensive and defensive play caller and head coach for every team-game since 1999, 2026 included).
6. **The store is standard library**, columnar gzip JSON, about 6 MB a season; the live build computes the coming week's rows with the same functions.
7. **The bake-off is pre-registered.** 27 named candidates in five families (plus 3 ablations and 3 controls) on identical rows, rolling origin 2021–26, the champion (`own_model.py` on this branch, no ranks) at exactly 0, Sleeper as the outside benchmark. Tuning uses inner splits of training rows only. Every result is written to disk as it finishes.
8. **What is already known is not repeated**: on the champion's ~65 hand-picked inputs, heavier model types lose and a blend gains about +0.4%. Phase 3 asks whether that holds on the full store, where trees and nets have something to find.
9. **Runtime stays standard library.** Winners are exported as JSON (weights, trees, small net) and evaluated by a ~150-line evaluator. Training moves to an offline weekly job.
10. **Phase 2 is ten small jobs**, each one agent, listed in section 7 with files, tests and don't-touch lists.

---

## 1. Metric inventory

**How to read the tables.** *Seasons* are verified by probe (cached file or a live fetch on 5 Dec 2026), not taken from docs. *Known when* is the rule that makes the metric point-in-time for a row (season s, week w, kickoff k). *Leak risk* is what goes wrong if the rule is broken, or a train/serve difference. *Today*: **M** = an input of the champion (`own_model.FEATURES`), **m** = in the rows but not a champion input, **R** = computed by a research or side module, tested and not used, **–** = not computed anywhere.

The standard rule **"earlier weeks"** means: only games of weeks before w (and earlier seasons) whose stats are published (`History.played`); it is today's rule everywhere and stays.

### 1.1 Sources (the facts layer)

| # | Source (fetch) | What it holds | Seasons verified | Grain | Known when | Leak risk |
|---|---|---|---|---|---|---|
| S1 | nflverse `stats_player_week` (`Fetcher.player_weeks`) | 150 columns: passing, rushing, receiving, EPA, CPOE, air yards, YAC, first downs, 10/20/40-yard plays, target and air-yard share, WOPR, fumbles, returns, kicking by distance, defensive stats | Cached 2020–2026 (to Week 13). 2019 is on the release (1999+) | player-game | Earlier weeks. Published overnight after each game day | Low. Stat corrections change old values slightly |
| S2 | nflverse `stats_team_week` (`Fetcher.team_weeks`) | The same, by team (138 columns) | Cached 2020–2026 | team-game | Earlier weeks | Low |
| S3 | nflverse `snap_counts` (`Fetcher.snaps`) | Offense, defense and special-teams snaps and shares | Cached 2020–2026 (Week 13). 2019 on the release (2012+) | player-game | Earlier weeks | Low. Names join through PFR ids |
| S4 | nflverse play-by-play (`.cache/pbp_raw`) | 372 columns a play: down, distance, field position, score, win probability, EPA, air yards, YAC, pass location and depth, run gap, personnel ids, penalties, drives, kicks, series result | Cached 2020–2026 (2026 cache is stale at Week 11; refetch). 1999+ on the release | play | Earlier weeks | Low. `home_coach`/`away_coach` are fine; never read the row's own game |
| S5 | Aggregates of S4 already in `.cache` | `pbp_agg` (pass rate over expected, red zone, goal line), `team_pbp`, `defrates_pbp` (what each defense allows), `qbproj_pbp`, `qbq_pbp`, `qbrush_pbp`, `qbctx_pbp`, `kpbp` (kicks by distance, stalled drives), `rb_down`, `rb_zone_2026`, `noise_trail` (pass attempts while trailing) | 2020–2026, 7 files each (`rb_zone`: 2026 only) | team-game or player-game | Earlier weeks | Low |
| S6 | nflverse `injuries` (`Fetcher.injuries`) | Report status, practice status, primary and secondary injury | Cached 2020–2026 (2023 ends Week 19). 2019 on the release (2009+) | player-week | The week's final report (Friday for a Sunday game). The file keeps only the final line | **Medium (train/serve):** live builds before Friday see a mid-week practice line, which history doesn't hold. Mid-week lines must not be read as final (`reports/research_midweek_practice.md`) |
| S7 | nflverse `roster_weekly` (`Fetcher.weekly_rosters`) | Roster status by week (active, inactive, reserve lists, designated to return, practice squad), position, years of experience, draft club and number, birth date, height, weight | Cached 2020–2026 (2002+) | player-week | **Earlier weeks only** for his own status: the current week's status is game-day | **High** if week w's status is read (it encodes the inactive list) |
| S8 | nflverse `depth_charts` | Depth rank by position | Cached 2020–2026. **Format changed:** 2020–24 are weekly (`week`, `depth_team`), 2025–26 are dated snapshots (`dt`, `pos_rank`; 554k and 872k rows) | player-week, or player-snapshot | 2020–24: the week's chart, taken as known before kickoff. 2025+: the last snapshot with `dt` before kickoff | **Medium:** the weekly files carry no publish time; a chart re-issued after the game would leak. 2025+ is cleanly dated |
| S9 | nflverse `games.csv` (`Fetcher.schedule_all`) | Kickoff, home/away, rest days, roof, surface, spread, total, moneylines, temperature, wind, coaches, referee, stadium, each side's starting QB, result | 1999–2026 | game | Schedule, roof, surface, rest: preseason. Lines: before kickoff. Referee: mid-week | **Medium:** `spread_line`/`total_line` are closing lines; live builds see the line at build time. **High:** `away_qb_id`/`home_qb_id` are the actual starters, and `temp`/`wind` are the weather as played. Never use those three as features; use `qb_context` and the forecast rule |
| S10 | ffopportunity `ep_weekly` (`features.py`) | Expected fantasy points from usage: expected catches, yards, TDs and first downs per pass, catch and rush, with team totals (159 columns) | Cached 2020–2026 (Week 13). 2019 on the release | player-game | Earlier weeks | Low. Its expected values come from a model refitted by its authors over time (small hindsight) |
| S11 | PFR advanced stats via nflverse (`advstats_week_{pass,rush,rec,def}`) | Drops, bad throws, pressures, blitzes faced, yards before and after contact, broken tackles; per defender: targets, completions and yards allowed, passer rating allowed, depth of target, blitzes, hurries, pressures, missed tackles | Cached 2020–2026 (Week 12). **2018+** on the release (2017 is 404) | player-game | Earlier weeks. Arrives about a week later than S1 in season | Low. Lag: treat week w−1 as possibly missing live |
| S12 | nflverse Next Gen Stats (`scripts/ngs.py`) | Receiving: separation, cushion, intended air yards and share, YAC over expected. Rushing: efficiency, stacked-box share, time to line, rush yards over expected. Passing: time to throw, aggressiveness, air-yard differential, CPOE | 2016–2026 (files updated 5 Dec 2026) | player-game, only above a volume minimum | Earlier weeks | Low. Selection: only players with enough volume that week appear |
| S13 | nflverse `pbp_participation` (`route_share.py`, `coverage.py`) | Players on the field each play, formation, personnel, defenders in the box, pass rushers, time to throw, pressure, targeted route, **man/zone, coverage shell** | **2016–2025. Coverage columns filled 2018–2025 only** (38–39% of plays 2018–22, 49–50% 2023–25; none 2016–17). **2026: 404** (5 Dec 2026). The 2025 file is dated 10 Feb 2026 | play | **Earlier seasons only** until a season's file is published | **High** if a season is used in its own weeks: it wasn't available then. The labels changed supplier in 2023 (see section 2) |
| S14 | FTN charting via nflverse (`scripts/blitz.py`) | Blitzers, pass rushers, box count, play action, motion, screen, RPO, no huddle, out of pocket, read thrown, catchable, contested, created reception, drop, interception-worthy, QB-fault sack. **No coverage type** | **2022–2026** (2026 file updated 4 Dec 2026; 2021 is 404) | play | Week w is usable for games in week w+1; w+2 for a Thursday game or one within 3 days (`blitz.week_usable`). Live: check `date_pulled` | **Medium:** past seasons' `date_pulled` was overwritten by re-pulls, so the backtest must assume the lag |
| S15 | Play callers (`samhoppen/NFL_public`, `all_playcallers.csv`; new) | Offensive play caller, defensive play caller, head coach | **1999–2026, every team-game.** 2020–26: no blanks. 2026 is filled to Week 18 (the current caller carried forward) | team-game | Before kickoff (a change of caller is announced days ahead). Live: the file's value for the coming week; if it can't be fetched, the last game's caller | **Low–medium:** hand-kept, with no per-row date; an interim caller may be entered with hindsight. Cross-check the head coach against S9 |
| S16 | nflverse `draft_picks` (`.cache/calib_draft_picks.csv`), `players.csv`, `combine.csv` | Draft round and pick; birth date, height, weight, college, position detail; 40 time, bench, jumps, cone, shuttle | Draft 2010–2026; combine 2000–2026; players current | player | Static once drafted | Low. `players.csv` `latest_team`/`status` are today's values: never features |
| S17 | DynastyProcess id map (`db_playerids.csv`) | Ids across sites, age, draft | Current | player | Static | Low. Ids only |
| S18 | Sleeper API | League settings and scoring; rosters; player file (status, injury, depth chart order, news time); **stat lines (the target)**; trending adds; player news feed | Stat lines and projections cached 2020–2026; statuses live only | player-week | Live at build. No history for statuses or news before the ledger began (Nov 2026) | Statuses, depth order, trending adds and news signals can't be dated before the ledger, so they aren't fitted (facts recorded from now on) |
| S19 | The ledger (`ledger` branch, `signals_week_*.json`) | What was published before each kickoff; Sleeper news fields, written-news signals, trending adds, each with first-seen time | 2026 Weeks ~9–13 | player-week | First-seen time | Too short to fit (about 24 weeks needed, end of 2027) |
| S20 | Open-Meteo forecast (`features.py`) | Wind, rain, temperature forecast | Live only (the archive endpoint answered 429) | game | Build time | **Train/serve:** history uses S9's weather as played. Keep weather coarse (dome, wind bands) |
| S21 | nflverse `trades.csv`, `officials.csv`, ESPN QBR weekly, `draft_values`, `standings` | Player trades (dated; file last changed 19 May 2026, so in-season 2026 trades may be missing); officials per game 2015–2026; QBR by game 2006–2026 | As stated | game or event | Trade date; officials mid-week; QBR earlier weeks | Low. Team changes are read from S7 instead of trades |
| S22 | `data/training/` | `rows_2020..2025.json.gz` (the matrix's rows, 68 fields, Weeks 2–18, 7.4k–8.5k rows a season), `player_effect.json.gz` (walk-forward residuals), `repack.json`, `ecr_hist.json.gz` (**banned**) | 2020–2025 | player-week | Built point-in-time by `matrix.week_rows` | Rows hold `sleeper` (benchmark only) |
| S23 | `.cache` derived | `matrix_rows_{s}_{w}` (2020–26; 17 weeks a season, 12 for 2026), `own_model_rows.json.gz` (54,360 rows, 174 fields; **built with FIELDS_VERSION 12, rank fields inside: rebuild before use**), `team_state_*`, `ret_*` (return curves), `stats_coverage_2023–26` | 2020–2026 | player-week, team-week | As their modules | The stale champion rows must not be used as the champion |

**Blocked here (recorded, not fought):** Wikipedia, Pro-Football-Reference, the GitHub API (so the play-caller file can't be dated by commit), ESPN, RotoWire, RotoBaller, CBS, NFL.com, Reddit, the web archive; Open-Meteo's archive is rate-limited. nflverse contracts: the two paths tried are 404.

**Row counts** (graded rows: played, with a score; from the cached champion rows): per season about QB 570, RB 1,370, WR 2,300, TE 1,380, K 490, DEF 512. 2021–26 test rows: QB ~3,170, RB ~7,630, WR ~12,920, TE ~7,700. Rows start at Week 2 in every season.

### 1.2 Metrics computed today (the features layer as it stands)

| Group | Metrics (field names) | Built by | From | Positions | Known when | Today |
|---|---|---|---|---|---|---|
| Volume model | `vol` (expected targets and carries × points each; 75% season, 25% last 4), `share`, `exp_targets`, `recent` (last 4 points), `form_ratio`, `form_x_opp` | `matrix.week_rows`, `model.py` | S1, S2 | RB WR TE QB | Earlier weeks | M (`vol`, `recent`); m (others) |
| Usage expected points | `xfp` | `features.py` | S10 | all skill, QB | Earlier weeks | M |
| Red zone, goal line | `rz`, `gl`, `rz_slope` | `features.py` | S4 | RB WR TE | Earlier weeks | M; `rz_slope` m |
| Snaps | `snap4`, `snap_slope`, `snap_x_imp`, `committee` | `matrix.py` | S3 | RB WR TE | Earlier weeks | M; `snap_slope` m |
| Slopes | `tgt_slope` | `matrix.py` | S1 | RB WR TE | Earlier weeks | m |
| Game lines | `implied`, `opp_implied`, `spread`, `total`, `li` (log implied vs week average) | `matrix.py` | S9 | all | Before kickoff (closing line in history) | M |
| Opponent | `opp_allowed` (points allowed to the position, last 5, ±10%), `opp_x_imp` | `matrix.py` | S1 | all | Earlier weeks | M |
| Coach lean | `coach` (pass rate over expected, neutral situations) | `features.py` | S4 | all | Earlier weeks | M |
| Depth chart | `depth1`, `depth3p`, `depth_rank` | `features.py` | S8 | RB WR TE | The week's chart | M; `depth_rank` m |
| Schedule and weather | `short_rest`, `dome`, `wind`, `cold`, `wind_dir_deg`, `kickoff` | `features.py` | S9, S20 | all | Schedule; forecast live, as played in history | M (`short_rest`, `wind`, `cold`, K `dome`) |
| PFR efficiency | `yac`, `broken`, `drops` | `features.py` | S11 | RB WR TE | Earlier weeks | M |
| Teammates | `vacated`, `rec_out` (receivers out, for QBs), `om_mate_out`, conditional shares `om_tsh_c`, `om_csh_c`, `om_xtgt_c`, `om_xcar_c`, `om_xpts_c`, `om_xpts_imp_c`, `om_cond_n`, `om_cond_dx` | `matrix.py`, `own_model.add_fields` | S1, S6, S18 | RB WR TE QB | Earlier weeks + the week's report | M (`vacated`, `rec_out`, the `_cq`/`_c` set); `om_mate_out` is an event flag |
| Availability | `p_play`, `status`, `practice`, `played` | `features.py`, `status.py` | S6, S8, S18 | all | The week's report | Value = chance × value if he plays (outside the fit) |
| History | `om_ppg`, `om_g`, `om_ppg_prev`, `om_shr`, `om_l2`, `om_ntd`, `om_td`, `om_miss`, `om_back`, `om_rookie`, `om_pick`, `om_yrs` | `History.features` | S1, S16 | RB WR TE | Earlier weeks | M |
| Team context | `om_csh`, `om_tsh`, `om_xcar`, `om_xtgt`, `om_xpts`, `om_xpts_imp`, `om_lead` | `own_model.add_fields` | S1, S2, S6 | RB WR TE | Earlier weeks + report | M (plain at TE; `_cq`/`_q` forms at RB, WR, TE) |
| Form | `om_ewp1–4`, `om_ewt1–4`, `om_ewc1–4` (points, targets, carries at half-lives 1–4), `om_dev2`, `om_odev2`, `om_hot` | `add_fields` | S1 | RB WR TE | Earlier weeks | m (tested: points barely persist) |
| QB as the receivers' context | `qb_good`, `qb_good_delta`, `qb_up`, `qb_good_pts`, `qb_up_pts`, `qb_vol_pts`, `om_newqb`, `om_qbdown`, `om_qvol`, `om_qcar`, `om_qcr`, `om_xtgt_q`, `om_xcar_q`, `om_xpts_q`, `om_xpts_imp_q`, `om_qchg`, `om_qstarts`, `qb_name`, `qb_behind_name` | `qb_context.py`, `qb_quality.py`, `add_fields` | S1, S4, S6, S8 | RB WR TE | Earlier weeks + expected starter | M (RB: `qb_good`, `qb_good_delta`, `qb_up`, `om_qbdown`, `om_newqb`, `om_qvol`, `om_qcr`; `_q` forms at all three) |
| QB quality candidates | EPA and success per dropback, CPOE, ANY/A, first downs, sack and turnover rates, air yards, deep completion rate, receivers' points per target, points per dropback, points per drive | `qb_quality.py` (`METRICS`) | S1, S4 | QB, receivers | Earlier weeks | R (one index chosen; the rest unused) |
| QB components | Dropbacks, sacks, scrambles, attempts, completions, yards, TDs, INTs, 40+ plays, rushing (designed runs, scrambles, kneel-downs, goal-line share); `qb_own`, `qb_start`, `qb_av`, `qb_ps`, `qb_pfield` | `qb_proj.py`, `qb_rush.py` | S1, S4, S9 | QB | Earlier weeks + lines | M (`qb_own`, `qb_start`); parts are inside `qb_own` |
| Trend | `om_b_snap_step`, `om_b_snap_jump`, `om_b_step`, `om_b_eff`, `om_b_kal`, `om_b_kalo`, `om_b_kalo_ad` (Kalman levels of points and opportunities), `om_b_form`, `om_b_pr_shift`, `om_b_new_ramp`, `om_b_rook_ramp`, `om_t_pass_rate(_x)`, `om_t_form_hot(_x)` | `own_model.trend` | S1, S2, S3 | RB WR TE | Earlier weeks | M (per position: `_TR_RB`, `_TR_WR`, `_TR_TE`, `om_b_snap_jump` at RB); rest m |
| Proven level | `om_pl`, `om_car`, `om_o16`, `om_ppo`, `om_rel`, `om_pl_rel`, `om_top`, `om_hiue` | `level_fields` | S1 | RB WR TE | Earlier weeks | m (13 level variants dropped, 28 Nov) |
| Events | `om_newteam`, `moved_from`, `om_back`, `om_miss` | `add_fields` | S1, S7 | RB WR TE | Earlier weeks | Event subsets; `om_back`, `om_miss` M |
| Injury news | `nw_r_inj`, `nw_r_inj_shr`; dropped: practice path, reserve list, designated to return, return-week status, injury type, 4+ games missed, the game he left hurt, a teammate returning | `news.py`, `add_news` | S6, S7 | RB WR (TE level) | Earlier weeks' rosters + the week's report | M at RB, WR; rest R |
| Kicker | `model` (K model), `om_k_ppa`, `om_k_imp2`; dropped: stalled-drive and 4th-down models, weather × distance, opponent red zone, XP volume | `kdef.py`, `k_pbp.py`, `add_k` | S1, S4, S9 | K | Earlier weeks + lines | M; rest R |
| Team defense (DEF) | `model` (DEF model), sack / INT / fumble / TD / points-allowed components, `def_nq`, `def_nq_late`, `def_nq_r1`, `def_opp_starts` | `kdef.py`, `def_components.py`, `def_fields` | S1, S4, S9 | DEF | Earlier weeks + expected opposing QB | M (`model`, `opp_implied`, `wind`, `def_nq_late`); rest R |
| Coverage | `cov_edge` (his points per target against man vs zone × the defense's man rate) | `coverage.py` | S13, 2023+ only | WR TE | Earlier seasons; in season only if published | m. The module starts at 2023; the columns go back to 2018 |
| Team situation | `playoff_prob`, `elim_late`, `late_cold`, `rookie_late`, power rating, draft race | `team_state.py` | S2, S9 | all | Earlier weeks + lines | m |
| Player effect | `player_effect` (his own residuals against our number, shrunk by 30 games) | `own_model`, `data/training/player_effect.json.gz` | Walk-forward residuals | RB WR TE | Earlier weeks | Off. WR +0.46% (z 4.3), RB +0.38%, TE +0.24% on the no-ranks champion. **Weighed in the bake-off (owner)** |

### 1.3 Tested and dropped: kept in the store, the fit decides (owner's rule)

| Input family | Built by | Seasons | Earlier result | In the store as |
|---|---|---|---|---|
| Defensive rates from play-by-play: EPA, success, yards per attempt, explosives, TD and INT rates, sack and hit rates, QB rushing, rushing allowed, targets and points by position, red zone (207 tests) | `def_rates.py` | 2020–26 | Best +0.16% (z 1.4) on top of the lines | `o_*` opponent-defense columns, last 5 / season / last season |
| Defensive absences: share of pressures, sacks and DB snaps missing; traded or released defenders (`GONE_IN_MODEL`) | `def_absences.py` | 2020–26 | Level | `o_abs_*` |
| Next Gen Stats | `ngs.py` | 2016–26 | Nothing on top (29 Nov) | `p_ngs_*` |
| Route share (share of team dropbacks on the field) | `route_share.py` | 2016–25 | Nothing on top; dormant for 2026 | `p_rs_*`, null with a source code in 2026 |
| Blitz rate of the opponent, × target share | `blitz.py` | 2022–26 | Level (4 Dec) | `o_blitz_*`, `x_blitz_share` |
| Pass-down role (targets per touch, third-down and two-minute share), carry-share volatility, head-coach RB1 share | `research_rb.py`, `rb_down` cache | 2020–26 | Dropped | `p_role_*`, `t_rb1_share_*` |
| Return ramp (share and snap gaps since return) | `research_return_ramp.py` | 2020–26 | −0.06% to −0.13% at RB | `p_ret_*` |
| Trailing-pass share of a past game (rule 3 by reason) | `noise_reason.py` | 2020–26 | Dropped | `p_trail_*` weights on past games |
| Game-script layer (blowout and shootout flags) | `script_adj.py` | 2020–26 | A bounded multiplier, by position | `g_fav7`, `g_dog7`, `g_shootout` |
| Level variants, tiered offsets, weaker shrinkage | `own_model.level_fields` | 2020–26 | 13 variants dropped | `p_lvl_*` |
| Kicker extras, DEF extras (above) | `k_pbp.py`, `def_components.py` | 2020–26 | Level | `k_*`, `d_*` (K and DEF are a later phase; facts are kept now) |
| Weather detail (wind direction, rain, weather × distance) | `features.py` | live | Level | `g_wx_*` |
| Team state (playoff odds, eliminated late) | `team_state.py` | 2020–26 | Not champion inputs | `t_state_*` |
| Written-news signals, Sleeper news fields, trending adds | `news_text.py`, the ledger | 2026 Weeks 9+ | Untestable until about 24 recorded weeks | Facts recorded; **not features** until they can be dated across seasons |

### 1.4 Excluded for good
- **Expert ranks:** FantasyPros weekly, rest-of-season, preseason and dynasty ranks, `om_rb_esh`, anything derived from them, `data/training/ecr_hist.json.gz`, `db_fpecr_latest.csv`, `scripts/ecr_hist.py` (owner, 5 Dec 2026; `reports/remove_expert_ranks.md`). Never an input, never a target, never a tuning signal, never a member of an ensemble. `own_model.RANK_FIELDS` is the name list the store's tests reuse.
- **Sleeper's projection** and anything derived from it (`sleeper`, `own_model.SLEEPER_FIELDS`, the matrix's `sleeper`-fed designs): the outside benchmark only.
- **The matrix's own number** (`scripts/matrix.py` designs that include `sleeper`): a benchmark, as today.
- **Betting player props:** none are free and dated; not pursued.

### 1.5 New metrics the store adds (free, dated, not computed anywhere today)

| Group | Metrics | From | Seasons | Why |
|---|---|---|---|---|
| Scheme (section 2) | Man rate, shell mix, single-high rate of each defense; receiver splits by coverage; the estimate for the live season | S13, S14, S11, S4 | 2018–25 measured; 2026 estimated | Owner, 5 Dec |
| Play callers | Defensive and offensive play caller, tenure with the team, his rates at his previous team | S15 | 1999–2026 | Owner, 5 Dec; also the offence's early-season prior (pass rate, pace, position target mix follow the offensive caller) |
| Raw windows of every S1 stat | Targets, air yards, air-yard share, WOPR, receptions, yards, YAC, first downs, EPA, carries, 10+/20+ runs and catches, each at last 1, last 4, season, last season, career, half-lives 2 and 4 | S1 | 2019 warm-up, 2020–26 | Today only blends reach the model; the fit should choose the window |
| Play-by-play role detail | Target depth mix (behind the line, short, deep), pass location mix, end-zone targets, third-down and two-minute share, snaps-weighted routes proxy, run gap mix, inside-5 and inside-10 carries and targets, neutral-situation shares | S4 | 2019–26 | Role detail that trees and interactions can use |
| Offensive line and pass protection | Pressure rate allowed, sack rate allowed, yards before contact for the team's backs, offensive-line snaps continuity (starters' snap share vs the last 4) | S3, S4, S11 | 2020–26 | Nothing today describes the line |
| FTN offence | Play-action, motion, screen, RPO and no-huddle rates of the offence; a receiver's catchable, contested and created-reception rates; a QB's interception-worthy and out-of-pocket rates | S14 | 2022–26 (lag 1–2 weeks) | Live in 2026, unlike participation |
| Personnel and formation | Offence's 11/12/21 personnel rates, defence's base/nickel/dime rates, light and heavy box rates | S13 (to 2025), FTN box counts (2022–26) | 2016–25, estimate after | Slot and TE usage follow personnel |
| Player profile | Age at kickoff, height, weight, 40 time and the other combine marks, draft round and pick, years of experience, position detail | S7, S16 | all | Priors for players with little history (where the ranks helped most: under 4 games −2.5% to −3.8%) |
| Referee crew | Crew's penalty and pass-interference rates | S21 | 2015–26 | Free and dated; small |
| Opposing QBR and own QBR | QBR, EPA split by pass, run and sack | S21 | 2006–26 | A second QB-quality measure |
| Rest and travel | Days of rest for both sides, a bye last week, the time-zone change, an early kickoff for a western team, a third road game in a row | S9 | 1999–26 | Only `short_rest` exists today |
| Team change detail | Games with the team, games with this QB, targets from this QB | S1, S7 | 2020–26 | New-team rows lost most without ranks (−4.6% to −10.3%) |
| Backfield and receiver-room structure | Number of backs and receivers expected active, the best competitor's share, his status, the depth-chart rank change since last week | S1, S6, S8 | 2020–26 | The RB gap was the ordering of backups |

---

## 2. The owner's defensive scheme inputs

Owner, 5 Dec 2026: defenses "have a main coverage ... zone or man. Some wr/te are better at one of them and should be projected higher when playing a defense that suits them. Defenses I believe also adapt over the season, so the last couple games should carry more weight ... a scheme comes from the defensive coordinator so when they switch teams we should cater for it".

### 2.1 What exists (probed 5 Dec 2026)

| Data | Source | Seasons | 2026 live? |
|---|---|---|---|
| Man or zone on each pass play (`defense_man_zone_type`) | nflverse participation (S13) | **2018–2025** (2016–17 empty) | **No.** `pbp_participation_2026.csv` is a 404. The 2025 file is dated 10 Feb 2026, so a season arrives after it ends |
| Coverage shell (`defense_coverage_type`: Cover 0, 1, 2, 3, 4, 6, 2-man; from 2023 also Cover 9, combo, blown) | The same | 2018–2025 | No |
| Targeted route (`route`), time to throw, pass rushers, box count, personnel, who was on the field | The same | 2016–2025 | No |
| Blitzers, pass rushers, box count, play action, screens, motion | FTN charting (S14) | 2022–2026 | **Yes**, weekly, a lag of 1–2 weeks. **It has no coverage type** |
| Per-defender targets and completions allowed, blitzes, pressures | PFR via nflverse (S11) | 2018–2026 | Yes, about a week late |
| What each defense allows by depth, location, position | Play-by-play (S4, `def_rates.py`) | 2020–2026 (1999+ available) | Yes |
| Defensive play caller, offensive play caller, head coach, by team-game | `all_playcallers.csv` (S15) | 1999–2026, no blanks 2020–26 | **Yes** (2026 filled to Week 18) |
| Titled coordinators (as opposed to play callers) | Wikipedia, PFR | — | Blocked here. Not needed: the play caller is the better scheme key (a head coach who calls the defense is named as the caller) |

`scripts/coverage.py` already builds a first version (`cov_edge`: man/zone only, from 2023, no shells, no coordinator, no in-season estimate). It reads 2023+ because that is where it believed the columns start; they start in 2018.

### 2.2 Three facts from the probe (`probe_scheme_persistence.py`; descriptive, all seasons at once)
1. **The labels are not stable across seasons.** The league's man rate reads 35%, 37%, 34%, 30%, 29% for 2018–22, then **42%, 49%** for 2023–24 and **32%** for 2025. The supplier or its definition changed. So every rate is used **relative to the league in the same season** (a z-score or a log ratio to the season's league rate), never raw, and a receiver's split is measured against the league's man/zone gap of the same season.
2. **A defense's scheme is a real, lasting trait under one play caller.** Season to season with the same defensive play caller, the standardised man rate correlates 0.66 (138 team-seasons), the single-high rate 0.74. Within a season, Weeks 1–9 against Weeks 10–18 correlate 0.80 (raw rates, so part of that is the season's level).
3. **It follows the play caller, as the owner said.** With a new caller the team's own last season is worth much less (0.29, 86 cases). For the 21 callers who moved between teams, the new team's man rate correlates **0.25 with his old team's rate and −0.13 with the new team's own last season**. Small sample, right direction: the prior for a new caller should be his history, not the team's.

### 2.3 Features

All in the team-week table as the **defense's** columns (joined to a player's row as his opponent's, prefix `o_`), each as a deviation from the season's league rate.

| Feature | Definition | Windows |
|---|---|---|
| `o_man` | Man share of labelled pass plays | last 3 games, last 6, season to date, half-life 4 games, last season, caller's career |
| `o_sh1` | Single-high share (Cover 0, 1, 3) of labelled plays | the same |
| `o_cov_c0` … `o_cov_c6`, `o_cov_2man` | Share of each shell | season to date, last season, caller's career |
| `o_man_n` | Labelled plays behind the in-season rate (credibility; 0 when none) | — |
| `o_man_src` | Where the number comes from: 0 measured this season, 1 estimated this season (2.4), 2 carried from last season under the same caller, 3 carried from the caller's last team, 4 league | — |
| `o_dpc_id`, `o_dpc_games`, `o_dpc_new`, `o_dpc_moved` | The defensive play caller (a category for partial pooling), his games calling this defense, first season with the team, came from another team's play-calling job | — |
| `o_dpc_man`, `o_dpc_sh1`, `o_dpc_blitz`, `o_dpc_pass_allowed_*` | His career rates before this game, across teams, recency-weighted (half-life 16 games), shrunk to the league | — |
| `o_blitz`, `o_rush4`, `o_box_light`, `o_box_heavy` | Blitz rate, four-man rush rate, light and heavy box rates | FTN 2022+, participation to 2025; last 4, season, last season |
| `o_def_by_depth_*`, `o_def_by_loc_*`, `o_def_slot_*` | Points and targets allowed by target depth (behind the line, short, intermediate, deep) and location (left, middle, right), per target, vs the league | last 5, season (play-by-play, live) |

Player columns (WR, TE, RB as a receiver, and QB):

| Feature | Definition |
|---|---|
| `p_ppt_man_d`, `p_ppt_zone_d` | His PPR points per target against man, and against zone, each minus his overall points per target, shrunk by 30 targets toward 0 (his overall); from every labelled season before this one, plus this season once published |
| `p_tps_man_d`, `p_tps_zone_d` | The same for targets per route-snap (targets per team dropback he was on the field for): coverage changes who is thrown to, not only what a target is worth |
| `p_ppt_sh1_d`, `p_ppt_sh2_d` | The same against single-high and two-high shells |
| `p_cov_n_man`, `p_cov_n_zone` | Targets behind each split (credibility) |
| `p_route_deep`, `p_route_short`, `p_route_in`, `p_route_out` | His targeted-route mix (from `route`), to 2025 |
| `q_ypa_man_d`, `q_ypa_zone_d`, `q_sack_blitz_d` | The QB's yards per attempt against man and zone, and his sack rate against the blitz, vs his overall |

Interactions, prefix `x_` (linear models need them written out; trees find them):

| Feature | Definition |
|---|---|
| `x_cov_edge` | (`p_ppt_man_d` − `p_ppt_zone_d`) × `o_man` deviation: positive when the defense plays the coverage he is better against |
| `x_cov_edge_tps` | The same with targets per route-snap |
| `x_sh_edge` | (`p_ppt_sh1_d` − `p_ppt_sh2_d`) × `o_sh1` deviation |
| `x_cov_edge_share` | `x_cov_edge` × his target share (the edge is worth more to a high-volume receiver) |
| `x_qb_cov` | The QB's man/zone gap × `o_man` deviation, on the QB's row and on his receivers' rows |

**Recency (the owner's "last couple games"):** the in-season rate is kept at several windows (3, 6, season, half-life 4). The fit chooses. No window is fixed by hand.

**The coordinator rule (the owner's "when they switch teams"):** the prior for a defense's rate at week w is a credibility blend the *model* learns from the separate columns: this season under this caller (`o_man`, with `o_man_n`), his career (`o_dpc_man`), the team's last season (`o_man` last season), the league (0). The store also provides one ready-made blend, `o_man_prior`, with weights from a walk-forward regression of the realised rate on those four (Phase 2, job 7), because a linear model can't weigh by `o_man_n` on its own.

### 2.4 The live season (2026) without participation

Nothing free labels 2026 coverage. Three layers, from most to least certain, with `o_man_src` telling the model which one a row has:
1. **Carried:** last season's standardised rates for a defense whose play caller is the same (r 0.66–0.74); the caller's career rates for a new one; the league for a first-time caller.
2. **Estimated in season:** `o_man_est` and `o_sh1_est`, a walk-forward regression of a defense's season-to-date standardised man rate (and single-high rate) on things that *are* live: its blitz and four-man-rush rates and box counts (FTN, 2022+), blitzes per dropback (PFR, 2018+), and what it allows from play-by-play (target depth and location mix, completion rate over expected, YAC per catch, scramble and sack rates, deep-attempt rate), plus the carried prior. Fitted on 2018–25 defense-weeks, each season predicted from earlier seasons. Phase 2 reports its out-of-sample R² and the estimate's correlation with the truth in 2023–25; **if the estimate adds under 0.05 of R² over the carried prior, it is still stored (the owner's rule), with that number in the manifest so Phase 3 knows what it is.**
3. **Receiver splits** need no 2026 labels: they come from 2018–25. A 2026 rookie has none; his split is 0 (his overall) with `p_cov_n_* = 0`.

**The backtest must be served the same way as the live site.** For a test row in season s, the "measured this season" columns are filled only if the season's participation was published by then. It never was in season, so the backtest sets them to null with `o_man_src` 1–4 for *every* season, exactly as 2026 will be, and a second, clearly named column set (`oo_man`, "oracle": measured this season, earlier weeks only) is kept for one diagnostic: what in-season labels would be worth if a supplier published them weekly. The oracle columns are not model inputs (`manifest.usable = false`); a test checks no candidate uses them.

**When nflverse publishes 2026 participation** (expected February 2027): rebuild the scheme facts, refit the estimate, re-run the scheme variants of the bake-off on 2026.

### 2.5 What to expect, plainly
The defense-on-QB effect has a true SD of 2.1 points before game information and 0.6 after our inputs (`reports/research_2026_11_30.md`); 207 defensive-rate tests added at most +0.16%. Scheme is a narrower effect than "how good is this defense": it moves points *between* receivers on the same offence. The first version (`cov_edge`, 2023+ only) was not a champion input. A fair prior is a small gain concentrated on receivers with a large measured split (a few dozen a week) and near zero elsewhere. That is a reason to build it carefully and let the fit weigh it, not a reason to skip it.

---

## 3. Feature store schema

### 3.1 Layout

```
scripts/features_store.py        the public API: registry, AsOf view, build, read, write, matrix
scripts/fs_facts.py              facts layer: one loader per source -> dated records, cached per season
scripts/fs_facts_pbp.py          play-by-play role facts (one pass a season)
scripts/fs_facts_scheme.py       participation, FTN and play-caller facts
scripts/fs_live.py               the coming week's rows, the fast path, neutral-game rows
scripts/fsg/<group>.py           one module per feature group (a job owns its files; parallel-safe)
.cache/fstore/facts/{source}_{season}.json.gz      facts, per source and season
.cache/fstore/{table}_{season}.jsonl.gz            feature tables: pw, tw, gm
.cache/fstore/lb_{season}.jsonl.gz                 labels (the target and its parts)
.cache/fstore/manifest.json                        the registry as data, with coverage and build stamps
tests/test_features_store.py, tests/test_fs_<group>.py
```
Everything is standard library. numpy may be used by offline readers (Phase 3), never by the store itself: the live build computes the coming week's rows with the same code.

### 3.2 Tables and keys

| Table | One row per | Key | Other id columns | Holds |
|---|---|---|---|---|
| `pw` player-week | Player and scheduled game | `season`, `week`, `pid` | `pos`, `team`, `opp`, `game_id`, `home`, `sleeper_id`, `in_champ` | `p_*` (the player), `q_*` (his team's expected QB, as his context), `a_*` (availability and news) |
| `tw` team-week | Team and scheduled game | `season`, `week`, `team` | `opp`, `game_id` | `t_*` (as an offence), `d_*` (as a defense), coaching (`t_opc_*`, `d_dpc_*`), `t_state_*` |
| `gm` game | Game | `game_id` | `season`, `week`, `home_team`, `away_team`, `kickoff_utc` | `g_*`: lines, rest, roof, surface, weather bands, referee crew rates |
| `lb` labels | Player and game played or missed | `season`, `week`, `pid` | — | `y_pts` (league scoring on Sleeper's stat line, as `actuals.py`), `y_played`, and the parts: targets, receptions, yards, TDs by type, carries, pass attempts, completions, INTs, fumbles, snaps, snap share |
| `bm` benchmarks | As `lb` | `season`, `week`, `pid` | — | The champion's walk-forward number, Sleeper's projection, the matrix's number. **Never joined into a feature matrix** (the reader refuses) |

- `pid` is the gsis id (`00-00xxxxx`); a team defense is `DEF_<team>`. `sleeper_id` is carried for the join to labels and the live board.
- **Row universe:** exactly the champion's rows (`matrix.week_rows`, Weeks 2–18, 2020–26: acceptance is an equal key set), plus Week 1 rows built by the same roster rule from last season's finishers and the depth chart, flagged `in_champ = 0`. The bake-off scores `in_champ = 1` rows only; Week 1 is reported separately (the champion has no Week 1 number).
- **Joins** (done by `features_store.matrix`): `pw.team → tw` gives `t_*`; `pw.opp → tw` gives the opponent's `d_*`, renamed `o_*`; `pw.game_id → gm`. Interactions `x_*` are computed after the join from registry formulas (so they are never stored twice).
- **History seasons:** facts are loaded from **2018** (coverage, PFR) and **2019** (stats, snaps, injuries, depth charts, usage expected points), so 2020 rows and every early-season row have a real last-season window. Feature rows are written for 2020–2026.

### 3.3 Names

`<entity>_<metric>_<window>`, lower case, ASCII.

| Part | Values |
|---|---|
| Entity | `p` player, `q` his team's expected QB, `a` availability and news, `t` his team's offence, `o` the opposing defense (stored as `d` on the team table), `g` game, `x` interaction, `k` kicker, `y` label |
| Window | `l1`, `l2`, `l4`, `l8` last n games he played; `s` season to date; `ps` last season; `c` career (from 2018/19); `h2`, `h4` exponentially weighted, half-life in games; `kf` Kalman level; `d` suffix = a deviation from the league or from his own overall |
| Companions | `<name>_n` the count behind a rate (games, targets, plays); `<group>_src` where the value came from (0 measured, 1 estimated, 2–3 carried, 4 league prior; per group, listed in the manifest) |

A rate is stored **raw** (with its `_n`) and, where the champion uses a shrunk form, also shrunk with the champion's constant (`_shr`), so the champion's inputs can be rebuilt exactly from the store and the fit can prefer either.

### 3.4 Missing, not yet published, not applicable

| Case | Stored as | Example |
|---|---|---|
| Unknown: no history | `null`, `_n = 0` | A rookie's last-season windows |
| Not yet published at that time | `null`, `_src` ≥ 1 | This season's coverage labels; FTN for last week on a Thursday row |
| Not applicable to the position | Column absent from that position's matrix (manifest `positions`) | Carries windows for a kicker |
| A real zero | `0` | No carries last game, he played |
| Did not play that game | The game is skipped by `l*` windows (games he played); `a_miss`, `a_back`, `a_gp_s` say so | — |

The store never imputes. `features_store.matrix(pos, seasons, cols, impute=...)` fills inside the model's own training fold: `"none"` (trees take the gap), `"fold_mean"` (the mean of the training rows of that fold, never the test rows) with an added `<name>__na` indicator when the manifest says `na_flag`. The fill and the standardising constants are part of the fitted model and are exported with it (section 5).

### 3.5 Point-in-time: how it is enforced

1. **Every fact carries `known`**, a (season, week) from its source's rule, and for dated sources a UTC time:

| Class | Rule | Sources |
|---|---|---|
| `game` | Known from the week after the game (and only when `History.played` says its stats are published) | S1–S5, S10, S12, S21 QBR |
| `lag1` | As `game`, but live it may be a week late: the newest week is treated as missing unless its file's modified time is before the build | S11 PFR |
| `ftn` | Week w usable from w+1, or w+2 for a Thursday game or one within 3 days; live, `date_pulled` before kickoff | S14 |
| `season_after` | Known from Week 1 of the next season | S13 participation |
| `report` | The row's own week, final report; live, the more serious of the report and Sleeper's status (`status.py`) | S6, S18 statuses |
| `roster_prev` | Earlier weeks only | S7 |
| `snapshot` | The latest snapshot dated before kickoff (2025+); the week's chart (2020–24) | S8 |
| `pregame` | Known before kickoff: schedule, roof, surface, rest, lines, play caller, referee | S9, S15, S21 officials |
| `static` | Known once it exists: draft, combine, birth date | S16 |

2. **Feature functions never see the facts.** Each is `f(view, row) -> {name: value}` where `view = AsOf(facts, season, week, kickoff_utc)`. Every accessor of the view (`player_games`, `team_games`, `plays`, `report`, `depth`, `caller`, ...) filters on `known`. A function that wants a later fact has no way to ask for one.
3. **The registry** (`@feature(group, names, positions, sources, classes, status_dependent)`) is the single list of what exists. `manifest.json` is the registry written out with, per feature: first season with data, share of non-null rows by season and position, the fill, `na_flag`, `usable` (false for oracle columns and labels), and a hash of the function's source.
4. **Three fields from the facts are blocked by name** in `fs_facts.py`: `games.csv` `away_qb_id`/`home_qb_id`/`*_qb_name`, `temp`/`wind` (as played) for any row's own game, and a roster status of the row's own week.

### 3.6 Tests (offline, standard library, in the deploy gate's list once Phase 5 wires in)

| # | Test | Fails when |
|---|---|---|
| T1 | **Truncation invariance.** Build week w's rows from all facts, and again from facts with every record of week ≥ w removed (pre-game classes of week w kept). Compare every column | Any feature reads its own game or a later one |
| T2 | **Poison.** Replace every stat of week ≥ w with a sentinel (10⁶), flip every later status. Rows must not change | A feature reaches facts by index or through a cache built without the view |
| T3 | **A planted leak must fail.** The test registers a group that returns this week's targets (through a back door the test opens) and asserts T1 reports it by name. A second case changes the view's `<` to `<=` (as `scripts/dev/mutate.py` does) and asserts T1 fails | The leak tests stop biting |
| T4 | **Publish lag.** A Thursday row is unchanged when FTN week w−1 is removed. "Measured this season" coverage columns are null on every in-season row. PFR's newest week is ignored when its file is older than the game | A lagged source is read as if it were on time |
| T5 | **Banned inputs.** No registry name is in `own_model.RANK_FIELDS` or `SLEEPER_FIELDS`, or matches `ecr`, `rank`, `dyn`, `adp`, `sleeper`, `proj`; no group lists a banned source; no `fsg` module imports `ecr_hist`, the labels reader or the benchmark reader; `matrix()` refuses `usable = false` columns | A rank, Sleeper's projection, a label or an oracle column can reach a model |
| T6 | **Champion parity.** The store's copies of the champion's inputs equal `own_model` rows (FIELDS_VERSION 13) to 1e-9 on a fixture week, and `y_pts` equals the rows' `actual` | The store drifts from the model it must beat |
| T7 | **Live parity.** For a finished week, rows built through the live entry point with facts as they stood (truncated, nflverse report) equal the stored rows, except groups marked `status_dependent`, which are listed | The live path and the history path differ |
| T8 | **Schema.** Every stored column is in the manifest and the reverse; no NaN or infinity; nulls only where the manifest allows; the registry hash in each file matches | Silent schema drift |
| T9 | **Too good to be true** (on real cached data: warn-only in CI, mandatory in the Phase 2 report). For each feature: its rank correlation with `y_pts`, and the same after rebuilding it one week staler. Flag any feature whose correlation beats the best champion input's by 0.05+, or falls by 0.10+ when one week staler | A leak the structural tests can't see (a source that is itself hindsighted) |

Tests run on a **synthetic league** (4 teams, 6 weeks, 2 seasons, generated in the test) so they need no network, and T1/T2/T9 also run on one real cached season in the live-data suite.

### 3.7 Storage format and size

- **Columnar JSON lines, gzip.** Line 1 is a header (`{"v", "table", "season", "registry_hash", "built", "n", "facts_through"}`); line 2 the key columns; then one line a column: `["p_tgt_l4", [3.25, null, ...]]`. A reader that wants 40 columns parses 40 lines, not the file. Numbers are rounded to 5 significant digits.
- **Size (estimate):** `pw` about 8,000 rows × 550 columns a season = 4.4 M values; `tw` 544 × 270; `gm` 272 × 30. At about 5.5 bytes a value that is 25 MB raw, **about 6 MB gzipped a season, 42 MB for 2020–26**; facts about 60 MB more (they replace nothing in `.cache`, they are derived). For comparison the cached champion rows (174 fields, row dictionaries) are 32 MB.
- **Memory:** a pure-Python list of 4.4 M floats is about 140 MB a season, so readers load a season and a column list at a time. Offline readers convert each column to a float32 array.
- **Where it lives:** `.cache/fstore/` (rebuildable from free sources). Whether finished seasons are also committed is the owner's call (section 6, Q3).

### 3.8 Build time budget

| Step | Budget | How |
|---|---|---|
| Facts, cold, per season | ≤ 3 minutes (play-by-play and participation dominate) | One pass a source; cached per season keyed on the source's modified time; a finished season is never re-read |
| Features, per season | ≤ 4 minutes | Per-player and per-team prefix arrays, so a window is a subtraction, not a rescan |
| Whole history 2018–26, cold | ≤ 45 minutes, resumable per (season, group) | `python scripts/features_store.py build 2020-2026 [--groups ...]` skips files whose header hash matches |
| A new week of the current season | ≤ 90 seconds | Only the current season's facts refresh |
| Live: the coming week's rows | ≤ 30 seconds in a full build; ≤ 10 seconds in a team-news build | The fast path reuses the facts and recomputes only `status_dependent` groups |

### 3.9 How the live build reads the same features

- `fs_live.live_rows(U, season, week, statuses) -> rows` calls the same registry on the same facts loaders, with the view's cutoff at "now" and the status overlay the board already uses (`matrix.merge_live_report`). There is no second implementation.
- The exported model names its features and the registry hash it was trained on. At load the runtime checks every feature exists; a missing one takes the export's fill and adds a line to `inp.warnings`. A hash mismatch is a warning on the page, not a crash.
- **Next week's rows** (Future lineups) use the same call with `week + 1`: this week's games are simply not in the facts yet, as today. The store adds `a_unplayed_before` (team games scheduled but not yet published before the row's week), so a model can know its inputs are a week stale.
- **Statuses in history vs live:** history has the final report only. Live rows before the final report carry `a_report_final = 0`; the chance of playing stays outside the points model, as today (value = chance × value if he plays).

---

## 4. Bake-off protocol (Phase 3)

### 4.1 Fixed rules
- **Target:** fantasy points actually scored (`y_pts`: league scoring on Sleeper's stat line). **Loss: mean absolute error.** Positions QB, RB, WR, TE, each on its own.
- **Rows:** the champion's graded rows (played, with a score, `in_champ = 1`), Weeks 2–18, test seasons 2021–2026; 2020 is the warm-up, as `scripts/protocol.py`. Every variant is scored on the **identical** row set: a variant that can't produce a number for a row takes the champion's number there and the count is reported.
- **Rolling origin:** week w of season s is predicted from rows before it only (earlier seasons and earlier weeks). Cheap fits (linear, GLM, credibility, filters) refit **weekly**. Heavy fits (trees, nets, mixed models) refit **every 4 weeks** (Weeks 2, 6, 10, 14); the control `champ_4w` measures what that costs (0.10% last time). **The two best heavy variants per position are re-run weekly before anything is called a winner.**
- **Season weights in the fit:** each family is run with the data policy's ramp (current season 0.6·n/(n+10), past seasons 0.7 each), as the champion. Other weightings are tuning choices (4.3).
- **Comparison:** per row d = |champion's miss| − |variant's miss|. Pooled gain = mean of d over seasons weighted equally, as % of the champion's MAE. **SEs are paired and clustered by team-game** (season, week, team). Reported for every variant and position: pooled % and z, each season's %, seasons won or tied, 2026 % and z (`research_structure.Lab.score` and `own_model_eval.by_pos_season` already do this; reuse them).
- **Controls that must hold before any result counts:** `champ` against itself is exactly 0; `champ_fs` (the champion's fit run through the bake-off harness on the store's copies of its inputs) reproduces the champion to 1e-9.
- **Tuning uses inner splits of training rows only.** For target season Y, hyperparameters are chosen once, before Y's first week, by forward chaining inside the rows before Y (the last two seasons before Y each predicted from what precedes them). Never on a test row, never re-chosen after seeing Y.
- **Named before running.** The variant list below, with every grid, is written to `reports/registry/foundation_bakeoff_20261205.json` and committed before the first fit. A variant added later is marked "added after results" and can't be a winner without Phase 4's fresh check.
- **Every result is reported**, losers included, in `reports/foundation_bakeoff.md`.
- **Banned:** expert ranks, Sleeper's projection, the matrix's number and the oracle columns, as inputs, targets, stacking members or tuning signals. The harness reads features only through `features_store.matrix`, which refuses them.
- **Both numbers are required from a winner:** the median (shown, graded) and the mean (`mean_pts`, used by sums, odds and ranges). A variant that models only the median gets its mean from the champion's rule in reverse (a fitted shift by projection level); its mean's bias and MAE are reported.

### 4.2 Feature sets

| Set | What | Purpose |
|---|---|---|
| `F0` | The champion's inputs for the position (`own_model.FEATURES`), from the store | Separates model type from inputs. Mostly known already (4.6) |
| `F1` | Every usable store column for the position | The owner's rule: all the data, weights learned |
| `F1−scheme` | `F1` without the scheme and play-caller groups | What section 2 is worth |
| `F0+scheme` | `F0` plus the scheme and play-caller groups | The same, on the small model |

### 4.3 Candidates (27), ablations (3), controls (3)

**Controls**

| Name | What |
|---|---|
| `champ` | `own_model.py` as on this branch (no ranks): ridge + median shift at QB, direct median fit at RB/WR/TE, walked weekly on rows rebuilt at FIELDS_VERSION 13. Must be 0 against itself |
| `champ_fs` | The same fit, through the harness, on the store's `F0` | 
| `champ_4w` | The champion refitted every 4 weeks: the handicap heavy variants carry |

**Outside benchmark:** Sleeper's projection on the rows that have one, and the matrix's number (`switch_verdict`), reported beside every winner. Never a candidate.

**L. Regularised linear (today's skeleton on the new inputs)**

| Name | Model | Tuned on inner splits |
|---|---|---|
| `L1 ridge_full` | Ridge on `F1`, squared error, then the champion's median shift | λ ∈ {1, 3, 10, 30, 100, 300} per position |
| `L2 lad_full` | The champion's direct median fit (least absolute deviation with a ridge penalty) on `F1` | λ, the same grid |
| `L3 enet_full` | Elastic net on `F1` + median shift | λ grid × L1 share ∈ {0.1, 0.5, 0.9} |
| `L4 lad_group` | `L2` with one penalty per feature group (history, volume, role detail, QB context, opponent, scheme, lines, availability, profile), found by coordinate search | 3 passes over groups, each ∈ {×0.1, ×1, ×10} |
| `L5 lad_full_x` | `L2` plus the registered interaction block: `x_*`, and each of the 12 main volume inputs × (lead / not lead) and × (under 4 games this season) | λ |
| `L6 pcr_lad` | Within each group, principal components keeping 90% of the variance, then `L2` on the components | λ; share ∈ {0.8, 0.9, 0.95} |

**A. Actuarial**

| Name | Model | Tuned |
|---|---|---|
| `A1 fs_parts` | Frequency × severity. Opportunities (targets; carries; pass attempts and rushes for QB): Poisson GLM, log link, offset log(projected team volume). Severity: points per opportunity without TDs, Gamma GLM, log link. TDs: Poisson GLM on red-zone and goal-line exposure. Sum of parts = the mean; median by the fitted shift | Ridge penalty per part |
| `A2 tweedie_full` | One Tweedie GLM, log link, ridge penalty, on `F1`; median by the shift | Power ∈ {1.2, 1.5, 1.8}; λ |
| `A3 pe30` | `L2` + the player effect as built (`own_model.PE_K = 30`): his own residuals against our number, shrunk by 30 games. **This is where the owner's pe30 is weighed** | none (as tested) |
| `A4 buhlmann` | `L2` + Bühlmann–Straub credibility on the same residuals: Z = n/(n+k), with k = within-player variance ÷ between-player variance, estimated walk-forward per position and experience band (rookie, 2–3 years, 4+), last season's games at the estimated carry-over | none: k is estimated, not tuned |
| `A5 qreg_log` | Median regression of log(1 + points) on `F1`, ridge penalty, back-transformed (a median survives a monotone transform, so this is a multiplicative median model) | λ |
| `A6 hurdle_full` | P(a real role: 3+ opportunities) by logistic regression × a median fit given a role, for rows projected under 6 by `L2`; `L2` elsewhere | λ of each part |

**H. Hierarchical / Bayesian**

| Name | Model | Tuned |
|---|---|---|
| `H1 mix_player` | `L2`'s inputs with a random intercept and a random slope on expected opportunities per player, fitted jointly (empirical Bayes, refit every 4 weeks) | none (variances estimated) |
| `H2 mix_nested` | Random effects for player, team-season, offensive play caller, opposing defensive play caller and opposing team-season, jointly with the fixed effects on `F1` | none |
| `H3 kalman_form` | A local-level state-space model per player on (points − `L2`'s number): process and observation variance estimated by likelihood walk-forward per position, extra process variance over the off-season and at a team or QB change. The filtered level is added to `L2`. Hot and cold spells last exactly as long as the estimated variances say | none (variances estimated); compared with the champion's fixed ratios |
| `H4 fs_kalman` | `A1` with its frequency part replaced by filtered target, carry and snap shares (variances estimated as in `H3`, renormalised over teammates expected to play) | Ridge penalty per part |
| `H5 pool_pos` | One model for RB, WR and TE with shared coefficients plus position deviations shrunk toward 0 (partial pooling by position) | The shrinkage of the deviations ∈ {1, 10, 100} |

**M. Machine learning**

| Name | Model | Tuned |
|---|---|---|
| `M1 gbm_l1_full` | Gradient-boosted trees, median loss, on `F1` (gaps left as gaps) | Trees ∈ {100, 200, 400, 800} × leaves ∈ {7, 15} × leaf size ∈ {50, 150}; rate 0.03; column share 0.5 |
| `M2 gbm_l1_res` | The same trees fitted to what `L2` leaves (boosting starts from the linear number) | The same grid, trees ∈ {50, 100, 200, 400} |
| `M3 gbm_mono` | `M1` with the volume inputs constrained to push the number up (the list is fixed in the registry: expected targets and carries, shares, snap share, implied points) | As `M1` |
| `M4 et_med` | Extra trees, median over the trees, 300 trees, on `F1` with fold-mean fill | Leaf size ∈ {10, 20, 50}; inputs a split ∈ {1/3, 1/10} |
| `M5 mlp_l1_full` | A 64–32 network, median loss, dropout 0.2, weight decay 1e-3, 40 epochs, average of 3 seeds, standardised inputs with gap flags | Width ∈ {32–16, 64–32}; dropout ∈ {0, 0.2} |
| `M6 mlp_embed` | `M5` with learned 4-number embeddings for player, team-season and both play callers (the network's version of partial pooling) | As `M5` |

**E. Ensembles**

| Name | Model |
|---|---|
| `E1 avg_all` | The plain average of the champion and the best-on-inner-folds variant of each of L, A, H, M (five members, equal weights). Named in advance: no weight is learned |
| `E2 stack_lad` | The same five, with non-negative weights that sum to 1, fitted by least absolute deviation on the members' earlier out-of-sample predictions (walk-forward: a week's weights come only from weeks before it) |
| `E3 stack_ctx` | `E2` with separate weights in three registered contexts: lead / not lead; under 4 games this season or not; projected under 6 or not |
| `E4 avg_lin_tree` | The plain average of `L2` and `M1` only (the simplest export that could carry most of an ensemble's gain) |

"Best on inner folds" is decided per target season from the seasons before it (`protocol.selection_seasons`), so an ensemble's members can change between seasons and no test row chooses them.

**Ablations** (run on `L2` and on the leading variant per position): `−scheme` (`F1−scheme`), `F0+scheme`, and `−new` (`F1` without every group of section 1.5): what the new data is worth as a whole.

### 4.4 What every result reports
1. The main table (4.1) per position, and all four pooled.
2. **Event subsets** (`own_views.events`): QB change, a teammate out, returners, a new team.
3. **Where the ranks used to help** (the rows the new inputs most need to fix; `reports/remove_expert_ranks.md`): not the lead, under 4 games this season, Weeks 2–4, rookies, projected under 6; and starters (projected 10+), where a loss matters most to the owner's lineup.
4. **The player-season view** (`own_views.player_season_view`): the top and bottom 10% of season residuals and how fast each model catches up.
5. **Calibration:** the share of results under the number (target 50% at every position and in each projection band), and the mean's bias.
6. **Ordering** (reported, not a criterion): rank correlation within position-week, and the share of pairs within 3 projected points ordered correctly.
7. Against Sleeper and the matrix.
8. Fit time, model size as exported, and prediction time for 600 rows in pure Python (section 5).

### 4.5 Picking winners, honestly
- 27 candidates × 4 positions will throw up a z of 2 by luck. So: **(a)** a single variant's pooled result is evidence only at z ≥ 3, or z ≥ 2 with a win or tie in 5 of 6 seasons; **(b)** the headline number for "what the bake-off buys" is the **nested procedure**: for each test season, take the variant that was best on the seasons before it, and score that sequence. It is the honest estimate of picking a winner this way; **(c)** Phase 4 rebuilds the chosen winner end to end and applies CLAUDE.md's adoption paths. Phase 3 names a winner per position and a runner-up; it adopts nothing.
- A tie (within 1 SE) goes to the simpler export: linear before trees before a blend.
- "Keep the champion" is a valid result for a position.

### 4.6 What is already known (don't repeat; re-test only on `F1`)

| Finding (on the champion's inputs, with ranks at the time) | Report | Consequence here |
|---|---|---|
| As the main model every heavier type lost: boosted trees −0.4% to −0.9%, forests −0.4% to −2.3%, a 32–16 net −0.9%, neighbours −1.3% to −1.8%, a Gaussian process −1.3% | `research_model_types.md` | No `F0` runs of trees, nets, forests. Neighbours and Gaussian processes are not candidates |
| Trees wanted to be small (100–200 trees of 7 leaves); raw fields (−0.68%) and game logs (−0.94%) made them worse | the same | The grids start small. `M1` on `F1` is the real re-test of "raw fields hurt": the store is far wider and cleaner than the 50–70 raw fields tried |
| A plain average of ours, trees, a net and a player-effects model: +0.44% (z 5.6, 6 of 6 seasons); learned weights +0.47% | the same | `E1`, `E2` are the bar for ensembles. Part of that gain was the median fit, now in the champion |
| Fitting the median directly: RB +0.39%, WR +0.24%, TE +0.67% (selected); QB −0.24% | `research_median_fit.md`, `research_model_structure.md` | Already in the champion at RB/WR/TE. `L2` at QB re-tests on `F1` |
| Frequency × severity, Tweedie, hurdle, splines: −0.1% to −1.8% | `research_model_structure.md` | `A1`, `A2`, `A6` re-test with the new role detail; expect little |
| TDs as a separate Poisson part: −0.15%; as an input: level | `research_model_types.md` | Inside `A1` only |
| A random intercept per player: WR +0.13% (z 3.3), others level; player effect on the no-ranks champion: WR +0.46% (z 4.3), RB +0.38% (z 2.8), TE +0.24% (z 1.5) | `research_model_types.md`, `research_player_effect.md`, `remove_expert_ranks.md` | `A3` vs `A4` vs `H1`: the same idea three ways; one should carry it |
| Kalman share tracking level with the 75/25 blend (fixed variance ratios) | `research_model_types.md` | `H3`, `H4` estimate the variances instead |
| Knowing the real workload in advance would cut error 28–32%; model type is worth ~0.5% | the same | The store's role detail is the main bet, not the model family |
| Removing the ranks cost RB −1.95%, WR −1.87%, TE −1.52%; most on backups, new teams, returners, early weeks | `remove_expert_ranks.md` | Those subsets are reported for every variant (4.4, item 3) |
| The champion without ranks: MAE RB 4.797, WR 4.870, TE 3.757; vs Sleeper RB −0.98%, WR +2.16%, TE +3.53% | the same | The numbers to beat |

### 4.7 Compute, tools and restarts
- **Tools:** an offline private virtual environment (numpy, scikit-learn, LightGBM; pinned in `scripts/dev/foundation_requirements.txt`; pip works here, checked 5 Dec). 4 cores, 15 GB. Nothing from it is imported by any runtime module.
- **Budget:** 12 CPU-hours for the whole bake-off, at most 45 minutes of wall time a variant (four positions in parallel). A variant over budget is cut by rule and the cut is reported: first refit at season start only, then a row subsample for tuning. Expected: linear and GLM variants 2–10 minutes each; trees about 25 minutes plus about 40 for the inner grid; nets about 60; mixed models about 30.
- **Restart-safe by construction.** One unit of work is (variant, position, test season). Its predictions and fit record go to `.cache/foundation/bakeoff/<variant>/<pos>_<season>.json`, written to a temporary name and renamed. The runner skips a unit whose file exists with the same `spec_hash` (the variant's registered spec + the store's registry hash + the row-key hash). Scores are appended to `reports/registry/foundation_bakeoff_results.jsonl` as each (variant, position) completes; the report is rebuilt from that file by `python scripts/foundation_bakeoff.py report`.
- **Order of work** (a checkpoint commit after each): controls → `L1`–`L6` → `A3`, `A4` → the rest of A → H → M → weekly re-run of the leaders → E → ablations → report. If the usage limit ends the run, what is on disk stands and `reports/foundation_status.md` names the next unit.

---

## 5. Runtime plan

The live site and its build run on the standard library. Training does not have to. So: **fit offline, export data, evaluate with a small standard-library evaluator.**

### 5.1 One export format, one evaluator
`data/model/<pos>.json` holds a list of members and how they combine. `scripts/model_eval.py` (new in Phase 5, about 200 lines, standard library) evaluates it: `predict(export, row) -> {"median", "mean", "members", "groups"}`.

| Family's winner | Exported as | Size a position (gzip in brackets) | 600 rows in pure Python |
|---|---|---|---|
| Linear (ridge, LAD, elastic net, group penalties, interactions) | Feature names, fill and scale per input, coefficients, intercept, the median-shift knots | 40–60 KB for ~800 inputs (15 KB) | ~0.1 s |
| Principal components | The same after multiplying the loadings into the coefficients (it is linear again) | as linear | ~0.1 s |
| GLM parts, Tweedie, log-median | Coefficients per part and the link (`exp`), offsets named as features | 60–150 KB (40 KB) | ~0.2 s |
| Credibility, player effect, mixed models | The fixed part as linear + a table `{player: [effect, slope, n]}` + the variance ratio, so a new game updates a player's effect in closed form without a refit | +30 KB for ~600 players | ~0.1 s |
| State-space form | As above with `{player: [level, variance]}`; one Kalman step a game, in the build | +30 KB | ~0.1 s |
| Boosted trees | Arrays per tree: split feature, threshold, left, right, where a gap goes, leaf values (from LightGBM's own JSON dump). 400 trees × 15 leaves | ~300 KB (90 KB); 800 × 15: 600 KB | ~1 s (about 1.5 M node steps) |
| Extra trees / forest | The same arrays. **300 unpruned trees are about 18 MB: over the cap.** Exportable only at ≤ 64 leaves a tree | cap | ~2 s |
| Small network (64–32, 3 seeds) | Layer matrices, rounded to 5 digits | ~1.3 MB (600 KB) | 8–12 s (about 90 M multiply-adds). The fast build re-predicts only rows whose inputs changed |
| Ensemble | The members above + weights (per context for `E3`) | sum of members | sum of members |

**Caps a winner must meet to be wired in (Phase 4 checks them):** export ≤ 2 MB gzipped a position; the coming week's rows predicted in ≤ 5 seconds a position in pure Python; the evaluator's number equals the training library's to 1e-6 on a 500-row fixture (`tests/test_model_eval.py`; thresholds exported as full doubles, the `<=` rule and the gap direction copied from the dump). A variant over a cap can be an ensemble member only if the ensemble meets the caps without it being cut.

### 5.2 Where the fit happens
- **Linear winners** can keep refitting inside the build on the standard library, as today (ridge and LAD on ~800 inputs × ~15,000 rows is about a minute a position; cached by input hash like `own_median_*`). No new moving part. This is why ties go to linear.
- **Anything else** is trained by a weekly offline job (Tuesday, after the stats publish): rebuild the store's newest week, fit, export, run the parity test, commit `data/model/*.json`. The build reads the newest export. An export older than 14 days puts a line in `inp.warnings`; refitting every 4 weeks cost 0.10% in the last study, so a missed week is cheap. **Where that job runs is the owner's call (section 6, Q1).**
- State that changes with each game (player effects, filtered levels) is updated by the build itself from the new game's residual, in closed form, so it is never a week stale.

### 5.3 What the rest of the board needs from a new model
| Consumer | Needs | Plan |
|---|---|---|
| Sums, odds, ranges (`mean_pts`) | A mean beside the median | Every export carries both (4.1). `data/range_params.json` is rebuilt against the new number in Phase 5 |
| Later weeks (`later_weeks.py`: next week + a neutral game) | The model on a game that isn't scheduled | The registry marks each feature `game_specific`; `fs_live.neutral(row)` sets those to their league value (opponent deviations 0, lines at the season's average, home 0.5). Built in Phase 2 job 9 |
| Next week (`ctx.next_values`) | Rows for week + 1 | `live_rows(week + 1)` (3.9) |
| With / without a teammate (`with_without.py`), auto-subs | Re-prediction with one status changed | `status_dependent` groups recompute; the evaluator re-runs on those rows |
| The ledger | What was published and why | The export's `spec_hash`, each member's number, and points by feature **group** (linear: coefficient × input summed by group; trees: the change in value along each row's path, summed by group). Kept privately; `display.public_board` already strips it |
| The page | Nothing new | No weights or factor tables are shown (owner, 5 Dec) |
| K and DEF | Unchanged | Their models are a later phase; the champion's K and DEF stay |

---

## 6. Risks and open questions

### 6.1 Questions for the owner (each with a recommendation; the default is what Phases 2–3 build on until he answers)

| # | Question | Recommendation |
|---|---|---|
| Q1 | A non-linear winner must be trained with libraries the site doesn't use. May a **separate weekly training job** (its own GitHub workflow with pinned numpy and LightGBM, about 15 Actions minutes a week) fit and commit `data/model/*.json`, while the build and the site stay standard library? | **Yes.** The alternative is to allow only models the build can fit itself (linear, credibility, filters), which decides part of the bake-off in advance. Not needed until Phase 5, and not at all if a linear model wins |
| Q2 | Coverage labels for 2026 don't exist yet (published after the season). Live scheme inputs will be **carried from last season, moved with the play caller, and estimated** from blitz, box and what the defense allows. Go on that basis? | **Yes**, and re-test in February 2027 when 2026 is published. Receiver splits (who is better against man or zone) are unaffected: they come from 2018–25 |
| Q3 | The store is about 42 MB for 2020–26. Commit it? | **No.** Keep it in `.cache` and rebuild from the free sources (≤ 45 minutes cold). If rebuilds prove slow or a source disappears, pack finished seasons to a separate `fstore` branch, as the ledger has its own |
| Q4 | The play-caller list is kept by hand by one person outside nflverse. | **Use it**, and protect against it: save a dated copy (2018+, about 60 KB) in the ledger each week so changes are dated from now on; if it can't be fetched, use the last game's caller; cross-check the head coach against the schedule file |
| Q5 | The champion has no Week 1 number (rows start at Week 2). Build Week 1 rows? | **Yes**, flagged and scored separately. Whether the page shows a Week 1 number from the new model is a Phase 4 decision |
| Q6 | With trees or a blend, the private explanation in the ledger becomes points by input *group*, not by single input. | **Accept.** The page shows no weights now; grading needs groups, not coefficients |
| Q7 | Ties (within 1 SE) go to the simpler model. | **Yes**: linear before trees before a blend. A simpler model refits in the build, has no weekly job to fail, and is easier to debug when a number looks wrong |

### 6.2 Risks (and the guard)

| Risk | Guard |
|---|---|
| **The best of 27 looks good by luck.** | The nested procedure is the headline (4.5); a single variant needs z ≥ 3; Phase 4 rebuilds the winner from raw data |
| **A wide store on few rows** (RB: ~1,400 graded rows a season, ~800 inputs) overfits. | Penalties tuned on inner splits; group penalties (`L4`); components (`L6`); the `−new` ablation says what the new columns are worth as a whole |
| **Coverage labels changed definition in 2023** (league man rate 29% → 42% → 49% → 32%). | Rates only relative to the same season's league (2.2); T9 screens |
| **History differs from live.** Closing lines vs the line at build time; final injury report vs a mid-week practice line; weather as played vs forecast; PFR a week late. | Each is named in 1.1. Weather is coarse. `a_report_final` marks pre-report rows. PFR's newest week is dropped in training too (`lag1`). Phase 4's live replay measures what remains |
| **Depth charts changed format in 2025** (weekly → dated snapshots). | One loader, two readers, the same output; a fixture for each |
| **FTN's `date_pulled` was overwritten for past seasons.** | The backtest assumes the lag (1 week; 2 for Thursday); `blitz.week_usable` is the one rule; live checks the real pull time |
| **The cached champion rows are stale** (`.cache/own_model_rows.json.gz`: FIELDS_VERSION 12, rank fields inside). | Phase 3 rebuilds the champion at version 13 and checks `champ` = 0 and `champ_fs` to 1e-9 before anything else |
| **Old values move** (stat corrections, re-modelled expected points). | Facts are stamped with the source's modified time; the registry hash and facts stamp are in every file and every result |
| **Pure-Python build time.** | Budgets in 3.8, measured in job 10; prefix arrays; per-season caches |
| **The store's legacy group wraps today's code** (`matrix.week_rows`, `own_model.ensure_fields`) rather than the view. | T6 parity; T1 on a real season for that group; rewriting it on the view is a later clean-up, not Phase 2 |
| **Scheme adds little.** The defensive tests of 30 Nov added +0.16% at most. | Built anyway (owner's rule), measured by the `−scheme` ablation, and the oracle columns say what weekly labels would be worth |
| **Usage limits cut a run.** | Units of (variant, position, season) on disk; status file; a commit after every step |
| **A banned input returns by accident** (a research script still imports `ecr_hist`). | T5; `matrix()` refuses unusable columns; the harness has no other door to features |

---

## 7. Phase 2 work list

Ten jobs, one fresh agent each, each followed by an independent review that never runs alongside its build. Branch `claude/foundation-p2`, a commit and a push after every step, `reports/foundation_status.md` kept current.

**For every job.** Standard library only. No expert ranks, no Sleeper projection. **Don't touch:** `CLAUDE.md`, `BACKLOG.md`, `index.html`, `.github/`, `data/`, every existing file under `scripts/` and `tests/` (import them read-only), and every file another job owns. Feature groups are discovered from `scripts/fsg/*.py`, so no job edits a shared list. Each job's tests run offline on the synthetic league; run them with numpy hidden. Report: files, tests and their result, columns added (count by table and position), build time, anything not done.

**Order:** 1 → 2 → then in waves of two or three in parallel (separate files): {3, 4, 5}, {6, 7, 8} → 9 → 10.

| # | Job | Files it owns | What it builds | Acceptance tests |
|---|---|---|---|---|
| 1 | **Core** | `scripts/features_store.py`, `tests/test_features_store.py`, `tests/fs_synth.py` (the synthetic league) | The registry and `@feature`; the `AsOf` view; table writer and reader (columnar JSON lines, gzip, column selection); `manifest.json`; `matrix(pos, seasons, cols, impute)` with the join, `x_*` formulas, fold fill and the refusal of unusable columns; the CLI (`build 2020-2026 --groups ...`, resumable by header hash); group discovery | T1, T2, T3 (a planted leak fails by name; `<` → `<=` fails), T5, T8 on the synthetic league with two toy groups. A build interrupted and restarted writes identical files |
| 2 | **Facts** | `scripts/fs_facts.py`, `tests/test_fs_facts.py` | Loaders with `known` for stats (player, team), snaps, injuries, weekly rosters, depth charts (both formats → one shape), schedule and lines, usage expected points, PFR, Next Gen Stats, draft and combine; **2019 for all, 2018 for PFR**; the blocked fields (3.5, item 4); the labels table `lb` (`actuals.py` scoring) and the benchmark table `bm` | Each loader on a small fixture file; a fact of week w is invisible to a week-w view; the blocked fields raise; `y_pts` equals the champion rows' `actual` on a fixture week; a depth-chart fixture in each format gives the same rows |
| 3 | **Champion parity and row universe** | `scripts/fsg/champ.py`, `tests/test_fs_champ.py` | The row universe (the champion's keys exactly, plus Week 1 rows flagged `in_champ = 0`); the champion's inputs as store columns under their own names (group `legacy`, by calling `matrix.week_rows` and `own_model.ensure_fields`, FIELDS_VERSION 13); `a_unplayed_before` | T6 (inputs equal to 1e-9, key sets equal for every season 2020–26: run on the cache, reported); the offline version on a fixture week; no rank or Sleeper field among the columns |
| 4 | **Player windows and profile** | `scripts/fsg/player.py`, `tests/test_fs_player.py` | Every S1 stat, snaps, usage expected points, PFR and Next Gen Stats metric at the windows of 3.3, raw with `_n` and shrunk; games with the team and with this QB; age, size, combine, draft, experience; the dropped level and form variants (1.3) | T1/T2 for the group; a hand-computed fixture for each window type (last 4 skips games missed; last season at its own window; half-life weights); a rookie's history is null with `_n = 0` |
| 5 | **Play-by-play role detail** | `scripts/fs_facts_pbp.py`, `scripts/fsg/role.py`, `tests/test_fs_role.py` | One pass a season over play-by-play → player-game and team-game role facts (target depth and location, end zone, downs, two-minute, neutral situations, run gaps, inside-5 and inside-10, trailing share); the role features; pass-down role, carry-share volatility and the other dropped RB inputs (1.3) | A fixture of ~200 plays with hand-counted answers; T1/T2; one season's pass ≤ 3 minutes |
| 6 | **Team, opponent and game** | `scripts/fsg/team.py`, `scripts/fsg/game.py`, `tests/test_fs_team.py` | `t_*`: volume, pace, pass rate over expected, protection (pressure and sack rates allowed, yards before contact, line continuity), position target mix, team state; `d_*`: `def_rates` and `def_absences` outputs at the windows, points allowed by position, depth and location; `g_*`: lines, implied points, script flags, rest, travel, roof, surface, weather bands, referee crew rates, QBR | T1/T2; lines and rest equal the champion's `implied`, `spread`, `total`, `short_rest` on a fixture; as-played weather can't reach a row's own game |
| 7 | **Scheme and play callers** | `scripts/fs_facts_scheme.py`, `scripts/fsg/scheme.py`, `tests/test_fs_scheme.py` | Participation 2018–25, FTN 2022–26 and play-caller facts; everything in section 2.3; `o_man_prior` (walk-forward blend), `o_man_est`/`o_sh1_est` (walk-forward estimate), `o_man_src`; the oracle columns (`usable = false`); route share; FTN offence and receiver rates; personnel rates | T4 (lags; in-season measured columns null in every season); rates are relative to the same season's league; a caller who changes team carries his rates (fixture); the estimate's out-of-sample R² and its correlation with the truth for 2023–25 in the report; no candidate matrix can include an oracle column |
| 8 | **Availability, news and room structure** | `scripts/fsg/avail.py`, `tests/test_fs_avail.py` | Status, practice and body part of the week's report; `a_report_final`; the injury-news inputs of `news.py`, adopted and dropped alike; return state (`returns.py`: games missed, the ramp inputs); depth rank and its change; teammates expected out and their shares; competitors in the room (count, best competitor's share and status) | T1/T2; the row's own week's roster status is unreachable; a mid-week practice line is never read as final; the status table is `status.py`'s (no second copy) |
| 9 | **Live rows and neutral games** | `scripts/fs_live.py`, `tests/test_fs_live.py` | `live_rows(U, season, week, statuses)` on the same registry; the fast path (`status_dependent` groups only); `neutral(row)`; rows for week + 1; the export-side check of feature names and registry hash | T7 (a finished week through the live path equals the stored rows, exceptions listed); timings: ≤ 30 s full, ≤ 10 s fast, on the cached current week; nothing is wired into the board (Phase 5 does that) |
| 10 | **Full build and store report** | `reports/foundation_store.md`, fixes inside the files above only through their owners' conventions | Build 2020–26 from cold; per group and season: columns, non-null share, first season; T9 on the real data; sizes and timings against 3.7–3.8; the scheme estimate's quality; a list of every source week missing or late | Budgets met or the overrun explained; T1 on one real cached season for every group including `legacy`; the manifest committed to the report; a short list of features T9 flags, each explained or removed |

**After Phase 2:** Phase 3 starts by writing the registry file of 4.1 (variants and grids, frozen), rebuilding the champion at FIELDS_VERSION 13, and passing both controls. Nothing else runs before that.
