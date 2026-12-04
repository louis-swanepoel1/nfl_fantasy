# Coverage audit, model and data side (4 Dec 2026)

**Question (owner):** "We have many rules in the ui and model and in the past we saw we missed some positions or data points for certain things or not taking it into account mistakenly. Check if we did that anywhere else."

**Scope:** `scripts/` on the model and data side: own_model, matrix, model, features, returns, status, lineup, qb_context, qb_proj, news, waivers (valuation), trades (valuation), keepers, league_sim, later_weeks, delivery, kdef, ledger and grade_ledger. Another audit covers the page, suggestions, future, coming, stakes and wrap.

**Method:**
- grep for position tuples, `pos ==`/`in (...)`, status literals, `.get(str(` and hard-coded seasons and weeks;
- read each hit's code path end to end;
- check every restriction against CLAUDE.md, `BACKLOG.md` and `reports/`;
- confirm on the saved 4 Dec board (`board_dec4.json`) and the read-only `.cache` (schedules, league settings, nflverse weekly stats).

This was a read-only audit: no code was changed, and nothing was built live or fitted.

**Count:**
- 14 findings: 4 give a wrong number on the page, 2 a wrong decision, 6 are latent and 2 are doc mismatches.
- 7 need a model test under the adoption rules; 7 are plain bug or doc fixes.
- Items already open in `BACKLOG.md` are listed at the end, not as findings.

| Id | Where | What is skipped | Severity | Kind |
|---|---|---|---|---|
| M1 | `features.game_weather` / `STADIUMS` | Weather at NE and TEN home games (stadium ids changed), international games and unknown-roof games; 40–60% of training rows carry a made-up 8 mph | wrong number | bug fix (live) + model test (training fill) |
| M2 | `own_model._game` | League scoring in every own_model points-history input: return yards, 40+ and 200-yard bonuses, sacks taken | wrong number | model test |
| M3 | `matrix.rows_out_now`, `matrix.vacated` | A traded or released teammate counts as "out" on the card only, not in the rows our published number is fitted and served on | wrong number | model test |
| M4 | `waivers.build` | QB free agents: never a waiver target | wrong decision | bug fix |
| M5 | `league_sim.league_block` | Players in the IR slot: left out of league odds for every week | wrong number | bug fix |
| M6 | `model.role` | RB share is never blended with his season share (WR/TE only); RB "not tested" | wrong number (small) | model test |
| M7 | `own_model.FEATURES["QB"]` | The injury-returner inputs were never tested at QB | latent | model test |
| M8 | `returns.HurtServed`, `matrix.hurt_this_week` | The hurt-this-week family at K | latent | model test |
| M9 | `model.out_now_from_statuses` (live), `trades.collect` free-agent pool | The nflverse report is not merged with Sleeper here (Sleeper only) | latent | bug fix |
| M10 | `ledger.update`, `board.yml` | The other 11 teams' boards and the opponents' players are never frozen | latent | bug fix |
| M11 | `model`, `trades`, `bid_value`, `returns` | Playoff weeks and the last week are hard-coded, not read from the league | latent | bug fix |
| M12 | `returns.absent_leaders` | Return re-pricing is same-position only, while rule 3 counts any core receiver | latent | model test |
| M13 | `model.bonus_points` | Long-TD bonuses and the pick-six −4 are left out "as small", never measured | latent | model test |
| M14 | CLAUDE.md rule 4 | Still asks for a re-aggravation note; the owner removed it on 4 Dec | doc mismatch | doc |

M1 also carries a doc mismatch: the training rows' default fill is not stated anywhere.

---

## Findings

### M1. Weather is missing for two home stadiums, international games and unknown roofs, and is a made-up constant in many training rows
**Where:** `features.py:315` `STADIUMS`, `features.py:337` `_forecast`, `features.py:369` `game_weather`; `model.py:139` (`dome`); `matrix.py:618–629` (`wind`, `cold`, `dome` inputs).

**What is skipped:**
1. **NE and TEN home games.** The coordinates table keys NE as `NWE00` and TEN as `TEN00`. nflverse has used `BOS00` (Gillette) and `NAS00` (Nissan) since at least 2025, so neither team's home game ever gets a forecast. 2026 international venues (`LON00`, `LON02`, `MEX00`, `RIO00`, `MEL00`, `MAD01`) are not in the table either.
2. **Unknown roofs.** Unplayed games at the retractable-roof stadiums (ATL97, DAL00, HOU00, IND00, PHO00) have `roof = ""`. That is read as outdoors, with no forecast (no coordinates), so they get `dome = 0`, wind 8 mph and 55°F. In 2026's played games those stadiums were mostly `closed`.
3. **Training rows.** Whenever nflverse leaves `wind` empty, history rows get the same default: 8 mph and 55°F, labelled `source: "default"`. Nothing in the inputs marks the value as missing. Played outdoor games with no wind:

| Season | No wind | Of |
|---|---|---|
| 2022 | 91 | 187 |
| 2023 | 41 | 191 |
| 2026 | 79 | 123 |

All but one `open`-roof game in 2021–23 and 2026 is also missing. The fit learns `wind` and `cold` on a mix of measured values and a constant, while live rows get a real forecast.

**What CLAUDE.md says:** Open-Meteo weather is a data source, and `wind`, `cold` and `dome` are inputs at QB, RB/WR/TE, K and DEF (`own_model.FEATURES`). Nothing says some stadiums are left out.

**Evidence (4 Dec board):**
- Jake Bates (K, DET at ATL, `2026_13_DET_ATL`, roof `""`) has `dome 0.0 → −0.09`, `wind 8.0 → −0.08` and `cold 0`. Atlanta's roof was closed or open-with-no-wind for all of 2026.
- Jayden Daniels (`2026_13_WAS_TEN`, stadium `NAS00`, outdoors, no recorded wind) has `wind 8.0 → −0.18`. That is the default, not a Nashville forecast.
- The `.cache/games.csv` 2026 rows: 63 unplayed outdoor games and 13 with an unknown roof.

**Fix:**
- **(a) Plain fix, live only:**
  - Key the coordinates by every stadium id nflverse uses, including the 2025+ ids and international venues; log an unknown outdoor id to `inp.warnings`.
  - Resolve `roof = ""` to the stadium's most common roof among that season's played games (else last season's), as a dome.
  - Test: a synthetic BOS00 game gets a forecast, an ATL97 game with `roof ""` gets `dome 1`, and an unknown stadium id fails loudly.
- **(b) Model test, training fill:**
  - Add a `wx_missing` flag, or impute from Open-Meteo's archive by stadium and kickoff hour (point-in-time: observed weather is a stand-in for the forecast, so say so).
  - Rerun K and DEF first, where wind and dome carry the most weight.

### M2. own_model's points history is standard PPR, not this league's scoring
**Where:** `own_model.py:257–267` `_game`: `pts = fantasy_points_ppr` (nflverse); `ntd` subtracts `4 × passing_tds`. Everything built on `g["pts"]` uses it:
- the `_HIST` inputs: `om_ppg`, `om_ppg_prev`, `om_l2`, `om_shr`, `om_ntd`, `om_td`;
- `trend()`: `b_l3_ppr`, `b_form`, `b_eff`, the Kalman levels;
- the residual history.

**What is skipped:**
- **Return yards.** This league pays `kr_yd` and `pr_yd` at 1 point per 15 yards. In 2025, return points were 11.0% of all RB/WR/TE PPR points. 68 players with 6+ games averaged 1.5+ return points a game, for example:

| Player | Return points a game | nflverse PPR a game |
|---|---|---|
| Turpin | 8.3 | 5.6 |
| Dike | 7.8 | 7.5 |
| L. McCaffrey | 5.7 | 5.7 |

- **Other league scoring:** 40+ yard play bonuses (`rec_40p`, `rush_40p`), 200-yard bonuses and the long-TD bonuses.

The target is Sleeper's stat line in league scoring, so for these players the history inputs measure a different quantity from the one predicted. Only the matrix's `recent` input uses league scoring (`model.total_points`, which includes `return_points`).

**What CLAUDE.md and the reports say:**
- CLAUDE.md: "Read live settings from Sleeper (`roster_positions`, `scoring_settings`); never hard-code them". The objective is league scoring.
- `reports/rules_detail.md:152`: "Scoring: the league's own `scoring_settings`, including return yards (1 point per 15)".

**Fix (model test):**
- Score `_game` with `model.total_points(r, league_scoring, pos)`. `stats_player_week` already has `kickoff_return_yards`, `punt_return_yards` and `special_teams_tds`.
- Or keep PPR and add an `om_ret` input: return points a game, shrunk as `rules_detail` describes.
- Run it on the sound path at RB, WR and TE, with a "returners (1.5+ return points a game)" subset in `own_views`.
- Test: a synthetic row with 150 kick-return yards changes `om_ppg` by 10 points / games.

### M3. A teammate traded or released counts as out on the card only, not in the rows behind the published number
**Where:**
- `matrix.py:547` `rows_out_now`, called at `matrix.py:653`, calls `AV.out_now(...)` with no `gone`.
- `matrix.py:291` `vacated` counts only teammates whose `last_team` is this team and who are listed out. A player now on another team has `last_team` = his new team, so his targets are never "vacated" from the old one.
- The rule lives only in `model.py:286` `out_now_from_statuses`, the board card's role.

**What is skipped:** rule 3 for a gone-for-good teammate.
- The games his absence inflated stay at half weight in the matrix and own_model rows, which produce the published number.
- The `rec_out` and `vacated` inputs treat his share as still on the roster.

The card's role (`model.role` with `out_now_from_statuses`) counts those games fully. The card's expected targets and the number beside them can therefore come from two different role windows.

**What CLAUDE.md says:** rule 3: "A teammate traded or released this season is gone for good and counts as out, so games his absence inflated count fully (`model.out_now_from_statuses`)". It is stated as a rule, not as a card-only display. `reports/lineup_status_inventory.md` §4: "The traded-or-released part exists only on the board and was never tested" (open question 2). No BACKLOG item carries it.

**Fix (model test):**
- Pass `gone` into `rows_out_now`. History can find it point-in-time from nflverse weekly rosters: a player on another team's roster, or on none, before week W.
- Use the same set in `vacated`.
- Test rolling origin at RB and WR, with the "teammate out" event subset.
- Unit test: a synthetic teammate who moves team in week 6 is in the matrix's `out_now` for week 8, and his targets show up in `vacated`.

### M4. Free-agent QBs are never waiver targets
**Where:** `waivers.py:1984` (in `build`): the target loop is `if pos not in SKILL ...: continue`. K and DEF have their own section (`waivers.py:2263`); QB has none. `fa_pool` and `repl_levels` are SKILL-only too.

**What is skipped:** every QB add, including:
- streaming a QB onto a bye week;
- covering an injured starter;
- a QB promoted to starter (a new-QB event: `qb_changes` names him, but Waivers can't rank or bid on him).

**What CLAUDE.md says:** rule 8: "Rank by rest-of-season points over the player I'd drop … Pair every add with a drop". It names no position limit. `Ctx.ros_live` already values a free-agent QB (`model.qb_ros`), as trades do.

**Evidence:**
- The 4 Dec board's `waivers.targets` hold one row (an RB).
- BACKLOG line 163 logs only the symptom on the page ("Team 6 has no QB advice on Waivers while its card says 'Auto-sub a free agent for Watson'"), not the model-side cause.

**Fix (plain):**
- Add QB to the target loop through `ros_priced`, like every other card, with the drop paired at QB. The lineup has 1 QB slot and no SUPER_FLEX, so the gain is over my starting QB in each week.
- Check that `bid_value` and `importance_for` accept QB: `kdef_market` and `pos_market` are built for SKILL + K/DEF only.
- Test: a roster whose QB is on bye in week W+1, with a free-agent QB at 15/week, gets a QB row with a drop.

### M5. League odds leave out every player in the IR slot, for every week
**Where:** `league_sim.py:562` (`league_block`): `if pid in (r.get("reserve") or []): continue`.

**What is skipped:** a player in the IR slot who is due back, for example by Week 15, counts 0 in every week of the season and playoff odds. A player with an IR status who is still on the active roster counts half (`week_play_prob`).

**What CLAUDE.md says:** "League odds pick each team's best lineup on the raw chance of playing (an Out, Doubtful or reserve-list player counts half in later weeks there …)". In this module the IR slot itself gets 0, not half.

BACKLOG 40, 49 and 50 move league odds to the return curve and `Ctx.ros_live`. None of them names this exclusion, and moving the weights alone would keep it.

**Fix (plain, with BACKLOG 50):**
- Include reserve-slot players for weeks after this one, priced by the same absence rule.
- Keep them out of this week's lineup: they can't start from IR.
- Test: a synthetic roster whose RB1 is in the IR slot with p_back 0.8 by Week 15 has higher playoff-week team means than the same roster without him.

### M6. RB share isn't blended with his season share
**Where:** `model.py:470` (`role`): `if pos in ("WR", "TE") and season_games and SEASON_SHARE_BLEND > 0`.

**What is skipped:**
- an RB's target share, which feeds expected targets, the volume model's `vol` and own_model's `vol` input;
- an RB's carry share. `role` doesn't blend `carry_share` at any position.

**What CLAUDE.md and the report say:**
- Rule 1: "The share blends 75% season (healthy games) and 25% last 4 games." It is not limited to receivers.
- `reports/qb_change.md:55`: "It applies to WR/TE target share; RB carries were not tested."

So the restriction is untested, not measured.

**Fix (model test):**
- Add a `SEASON_SHARE_BLEND_POS` and test RB targets and RB carries separately, rolling origin, with the QB-change and teammate-out subsets.
- Keep RB off unless it passes. RB usage half-life is about 2 games, so a 75% season weight may well lose.
- Then make CLAUDE.md rule 1 say which positions it covers.

### M7. The injury-returner inputs were never tested at QB
**Where:** `own_model.py:95` (`_NEWS_IN` at RB and WR only) and `own_model.py:1353` (`add_news` for SKILL rows only).

**What is skipped:** a starting QB back from an injury absence (report or reserve list). CLAUDE.md: "Returners are two groups that one flag mixed. Those back from an injury … beat our projection". `reports/research_2026_12_01.md` tested RB, WR and TE ("all three positions"). TE was level and is justified. QB was never run. QB history inputs were worse (`own_model.py:103`), but that was the points history, not the news flag.

**Fix (model test):**
- Build `nw_r_inj` for QB rows (`news.features` is position-free) and run `own_model_exp` at QB on the sound path.
- The subset to watch is QB returners, with a starter's level from `qb_proj`.

### M8. The hurt-this-week family never covers kickers
**Where:**
- `returns.py:133` `HurtServed.week`: "a position it has no row for (a kicker: the family is not fitted on kickers) is not served".
- `data/returns_params.json` `hurt_served.week.pos` has QB, RB, WR and TE only.
- `matrix.py:491` `hurt_this_week` candidates: `SKILL + ("QB",)`.

**What is skipped:** a kicker who was hurt in the game just played and shows Out or Doubtful before the report rules. He keeps the Out curve: 0 this week, and later weeks on the Out curve.

**What the owner says (4 Dec):** "no rule may apply only to concussions … Every injury is different and should be handled as such". The F2 job in BACKLOG §5 lists QB/RB/WR/TE only. The fallback design (type → group → all injuries) would cover K too.

Severity is latent: kicker injuries are rare, and teams usually sign a replacement (`kdef.p_active`).

**Fix (model test):**
- Fit the family with K in the pooled "all positions" level, and serve K from the pooled verdict (calibration for this week, points for later weeks).
- Or record in `returns.md` that K was measured and lost.

### M9. Two "out this week" sets read Sleeper alone, not the more serious of Sleeper and the report
**Where:**
- `model.py:303–310`: live `out_now_from_statuses` builds its entries from `sp.get("injury_status")` only.
- `trades.py:700`: the free-agent replacement pool filters on `AV.expected_out(sp.get("injury_status"))`.

Neither reads `inp.injuries` or the merged report.

**What is skipped:** a player the Friday nflverse report lists Out or Doubtful while Sleeper still says Questionable or nothing. Sleeper's lag is rare, but it happens on Friday evenings. The matrix row counts him out; the card's rule-3 window and the trade replacement pool don't.

**What CLAUDE.md says:** "For every player, the more serious of the nflverse report and Sleeper's status counts (`matrix.merge_live_report` …)".

`trades.py` is on the "second wave" list for status copies (`reports/lineup_status_inventory.md` §5). The rule-3 board set is not; it already calls `status.out_now`, but with only one source.

**Fix (plain):**
- Build the live entries from the merged report (`merge_live_report` output, kept on `inp`) plus Sleeper, taking `AV.merge`.
- Test: the report says Out and Sleeper says Questionable, and the player is in `out_now_from_statuses`.

### M10. The ledger freezes only the owner's 14 players
**Where:** `.github/workflows/board.yml:220–224` runs `ledger.py update data/board.json` only, and `ledger.update` reads `board["players"]`.

**What is skipped:**
- the 11 other boards (`data/boards/{id}.json`);
- the owner's opponents' players.

For them, a game under way always falls back to `matrix.live_pregame`, never to "the ledger's entry published before his kickoff". `grade_ledger` grades about 14 player-weeks a week instead of about 200, so a bias call ("needs 3+ weeks") takes far longer than it needs to.

**What CLAUDE.md says:**
- The ledger "freezes what was published before each kickoff, for grading".
- "Games under way or over": first `ledger.pregame`, else the matrix re-run.
- Every league member now has a board (30 Nov), and the ledger was not extended.

**Fix (plain):**
- Have `ledger.update` take the union of players over `data/board.json` and `data/boards/*.json`, plus the opponents' starters. The entries are per player, so one player on two boards has one entry.
- Keep `decisions` for the owner's board only.
- Test: two boards with different players give both sets of entries in the record.

### M11. Playoff weeks and the last week are hard-coded in four modules
**Where:**
- `model.py:32–34`: `LAST_REG_WEEK = 17`, `PLAYOFF_WEEKS = (15, 16, 17)`;
- `trades.py:59–60` and `bid_value.py:40–41`: their own copies;
- `returns.py:830, 880`: `range(self.week, 18)`.

`league_sim.py:345, 550` reads `settings.playoff_week_start` (15 today).

**What is skipped:** live league settings. Today they agree, but a change to `playoff_week_start`, or to the fantasy season's last week, would move league odds and leave waiver, trade and return valuations where they are.

**What CLAUDE.md says:**
- "Read live settings from Sleeper … never hard-code them".
- "One method per quantity".

**Fix (plain):**
- One helper, `lineup.py` or `weekkeys.py`, `playoff_weeks(settings)` and `last_week(settings)`, read by every caller.
- Test: settings with `playoff_week_start = 14` move the 1.5× weight in `Ctx.ros`, `trades.week_weight` and `bid_value` together.

### M12. Return re-pricing is same-position only, while rule 3 counts any core receiver
**Where:**
- `returns.py:838–866`: `teammates(team, pos)` and `absent_leaders` read same-position teammates only.
- `model.py:315` `core_receivers` (rule 3's inflated role) reads every teammate with a 15%+ target share, any position.

**What is skipped:** a WR whose targets rose while the TE1 (or RB1) was out. Rule 3 calls those games inflated. When that teammate's return is priced, the WR's share is never shrunk back (`after = with + λ(during − with)`), so the two rules treat the same absence differently.

**What the report says:** `reports/returns.md` §3 defines "first choice" at the same position, by design. No test of cross-position returns is recorded.

**Fix (model test):** fit λ for cross-position pairs (WR ← TE1 back, TE ← WR1 back, RB targets ← WR1 back) on the 2020–26 returns, and keep only pairs that pass. Otherwise record the result in `returns.md`.

### M13. Long-TD bonuses and the pick-six penalty are left out without being measured
**Where:** `model.py:628` `bonus_points`: "Long-TD and pick-six bonuses need play-by-play; they're small and left out of projections". This feeds the matrix `recent` input, `opp_allowed` and the volume model.

**What is skipped:**
- `rush_td_40p` and `rush_td_50p`, `rec_td_40p` and `rec_td_50p`, `pass_td_40p` and `pass_td_50p` (+1 each);
- `pass_int_td` (−4 per pick-six). This is the QB's largest unmodelled item.

Play-by-play is already loaded for other inputs (`def_rates`, `qb_proj`).

**Fix (model test):** measure the share of points first. If it is over 0.5% at any position, add the bonuses from play-by-play to `total_points` for history rows and rerun. If not, record "measured: X%" beside the docstring.

### M14. CLAUDE.md rule 4 still asks for a re-aggravation note
**Where:**
- `model.py:1529`: "No re-aggravation flag (owner, 4 Dec 2026: 'remove re-aggravation note from player lineup')".
- CLAUDE.md, Decision rules 4: "Add a re-aggravation note for back and soft-tissue injuries."

**Fix (doc):** drop the sentence from rule 4 and cite the owner's 4 Dec words. No test is needed: the code already reflects the owner's choice. A test that the card has no `reaggravation` flag would guard it.

---

## Justified restrictions (not findings)

| Restriction | Where | Backed by |
|---|---|---|
| QB inputs leave out the points-history block | `own_model.FEATURES["QB"]` | own_model.py:103 note: history −0.6% to −0.8% pooled 2021–26; qb_proj carries it |
| No median offset at K | `own_model.CALIB_POS`, `matrix` `med_pos` | `reports/research_rb_2026_12.md` (K offsets −0.03%, z −0.1); `reports/architecture.md` (K/DEF calibration loses) |
| Usage half-life at RB and TE only | `own_model.USAGE_HL` | `own_model_exp2.json` (WR 2026 worse) |
| QB catch rate by position at RB only | `own_model.QB_K_POS` | `own_model_exp2.json` (TE's own rate worse) |
| QB-downgrade layer at RB/WR/TE | `own_model.QB_LAYER_POS` | `own_model_exp2.json`; QB not applicable |
| Rule 3 "counts fully when out again" at RB and WR only | `model.NOISE_IF_BACK_ONLY_POS` | `own_model_exp2.json` (TE z −2.4) |
| Season share blend at WR and TE target share | `model.role` | `reports/qb_change.md` (+2.8% targets). RB untested: see M6 |
| Expert ranks: RB/WR all three, TE weekly, none at QB/K/DEF | `own_model._ECR*`, `NEEDS` | `reports/research_2026_11_29.md` (QB +0.04%, preseason −0.7%; K and DEF nothing) |
| Injury-returner inputs at RB and WR, not TE | `own_model._NEWS_IN` | `reports/research_2026_12_01.md` (TE level). QB untested: see M7 |
| `om_rb_esh` and `om_b_snap_jump` at RB only | `own_model._RB_IN` | `reports/research_rb_2026_12.md` |
| K inputs `om_k_ppa` and `om_k_imp2` | `own_model.add_k` | `reports/research_k_2026_12.md` |
| `def_nq_late` at DEF only | `own_model.FEATURES["DEF"]` | CLAUDE.md (ex post +1.9, INT z 3.1); `def_newqb_eval.py` |
| Opponent inputs at QB/skill only; K/DEF read the lines | `matrix.py:255, 626` | `reports/research_2026_11_30.md` (opponent inputs on top of the lines gain 0.00%) |
| Later weeks (next + neutral)/2 at RB/WR/TE; QB by `qb_ros` | `later_weeks.POSITIONS`, `model.qb_ros` | `reports/research_later_weeks.md`; `reports/research_2026_11_30.md` (QB +0.94%) |
| Delivery factor on QB/RB/WR/TE/K, not DEF | `delivery.SERVED` | by construction: a defense plays every week (factor 1.0) |
| Hurt family's later weeks for concussions only | `returns_params.json` `hurt_served.later` | `reports/returns.md`: every other body part fails on points (ankle z −2.9, foot −2.2, hamstring −1.9, illness −0.8). The owner is reopening it (4 Dec, BACKLOG §5 F2): measured, but under revision |
| Questionable is not an absence | `returns.RULED_OUT` | `reports/returns.md` (69% play that week) |
| Reserve list with no game missed: later weeks 0 | `returns.served_curve` | `reports/returns.md` (curve loses, z −1.5) |
| A coach's decision or non-injury listing is not an absence | `returns.is_injury` | CLAUDE.md; `reports/returns.md` |
| Prospect model at WR and TE only (RB data-driven off) | `keepers.prospect_project` via `keepers_params.json` | `reports/keepers_prospect.md`; `reports/research_prospects_2026_12.md` (RB level, TE worse with the dynasty rank) |
| K and DEF never keepers | `keepers.NO_KEEP` | league rule (owner, Nov 2026) |
| Recorded news at QB/RB/WR/TE/K, not DEF | `features.NEWS_POSITIONS` | by construction (no player news for a team defense) |
| Depth charts at QB/RB/WR/TE only | `features.DepthCharts` | K activity is learned separately (`kdef.p_active`, "kickers get cut or replaced"); DEF not applicable |
| Range marginals | `data/sim_params.json` | all six positions are present: no gap |

## Already open in BACKLOG (not repeated as findings)
- League odds price later weeks at half and hold this week's mean flat: BACKLOG 40, 49, 50, 208. M5 adds the IR-slot exclusion.
- Status lists copied in `waivers`, `trades`, `returns` and the page: `reports/lineup_status_inventory.md` §5 (second wave).
- IR slot or IR status shows 0 in Future lineups and Coming weeks: BACKLOG 45.
- QB or K on a reserve list counts 0 all season: BACKLOG 42.
- Each injury type on its own measured curve: BACKLOG 312, 343 (F2).
