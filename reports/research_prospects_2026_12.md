# Research, Dec 2026: late-round breakouts in the keeper prospect model

The owner, 27 Nov: the prospect model (`keepers_fit.py prospect`) leans on draft capital and misses players like Puka Nacua, a 5th-round pick in 2023 who became a WR1. The 28 Nov run adopted opportunity share at WR and TE (`reports/research_2026_11_28.md`). This run tests what was left: usage growth, healthy-game target share, efficiency, dynasty and rookie rank moves, QB context and next season's vacated targets.

**Protocol** (as 28 Nov):
- **Rows:** RB/WR/TE in their first or second season s (any games), predicting Weeks 1–14 points in s+1 (league scoring on Sleeper's stat lines). 1,084 rows, 2020–25 → 2021–26.
- **Validation:** held out by target season. Each of 2022–25 is fitted only on earlier targets. 2026 is partial (Weeks 1–11 scaled to 14) and reported apart.
- **Grading:** error in expected points above replacement (the keeper unit), paired per player, SE over players. "Late" means pick 101+ or undrafted.
- **Verdicts:** `prospect_eval.verdict`. The 2-SE path needs a pooled gain over 2 SE and ≥0.5% of the error, a win or tie in 3 of 4 held-out seasons, and the 2026 target not worse. The sound path needs pooled, 2026 and late-round z all ≥ −1.
- **Keeper check:** the existing keeper evaluation (`keepers_fit.py prospect`) on 2023–25, against the carryover.
- **Scripts:** `scripts/prospect_breakout.py` and `scripts/prospect_rb_check.py`. Numbers are in `reports/research_prospects_2026_12.json`.

## Data (all free, all dated before the season predicted)
- **FantasyPros dynasty and rookie ranks:**
  - DynastyProcess's archive (`db_fpecr.csv.gz`) has dynasty RB/WR/TE and rookie pages about monthly from Dec 2019 to Aug 2025.
  - The git history of its live file adds Sep 2025 to now.
  - A season's rank is the latest scrape on or before its last regular-season game, at most 45 days old. Coverage is 100% of rows; 56–78% of players are ranked.
  - The season-end scrapes are packed in `data/training/dyn_ranks.json.gz` (11 KB; `keepers_fit.py dynasty`).
  - Live builds read the dynasty pages of `db_fpecr_latest.csv`, which the build already fetches (scrape of 2026-11-27).
- **nflverse:** weekly stats (targets, carries, receiving yards, air-yards share, WOPR), snap counts, and weekly rosters (Week 1 of s+1, plus rookie draft numbers).
- **Not used:**
  - No player-level college source is reachable (28 Nov).
  - Route share isn't published for 2026, so yards per team dropback (YPTPA) stands in for yards per route run.

## Results (vs the prospect model before this run; % of above-replacement error, z)

| Group added | RB | WR | TE | WR by held-out season, z (2022–25) | WR late | WR 2026 | Verdict |
|---|---|---|---|---|---|---|---|
| **dynasty rank level** (log rank within position, capped; not ranked) | +1.9 (0.5) | **+5.9 (1.4)** | −7.0 (−1.0) | +1.0 +0.9 +0.1 +0.6 | +8.5 (1.2) | +1.7 | WR, RB sound |
| dynasty rank + its move since the preseason | −5.3 (−0.7) | +2.7 (0.5) | −3.1 | +0.5 +0.7 −1.0 +0.7 | +5.4 | +2.5 | the move adds nothing |
| dynasty rank as of 1 Dec (as live in late November) | +3.0 (1.4) | +3.2 (1.2) | −6.2 | +0.9 +0.6 +0.5 +0.3 | +5.3 | +0.1 | sound |
| dynasty rank, shaped (+ 1/rank) | −30.9 | +8.9 (1.3) | −59.5 | +0.9 +0.8 +0.3 +0.7 | +9.8 | +3.3 | unstable at RB/TE |
| **off-season context** (vacated targets, drafted rookies at his position, team change) | −0.6 (−1.9) | **+3.2 (2.6)** | −0.2 | +0.8 +1.3 +0.5 +2.4 | +1.0 (0.5) | +0.1 | **WR 2-SE** |
| **dynasty level + off-season** | +1.1 (0.3) | **+9.3 (2.2)** | −7.4 (−1.0) | +1.2 +1.0 +0.3 +1.8 | +9.5 (1.1) | +1.8 | **WR 2-SE: adopted** |
| usage trend (opp. share last 6 − first 6, snap trend, target share last 6) | +1.1 (0.7) | +2.2 (0.8) | +0.7 | +1.4 0.0 −0.9 +0.1 | **+10.4 (2.0)** | −1.8 | sound, not chosen |
| healthy-game target share, air-yards share and WOPR (last 6) | +1.9 (1.0) | −0.1 | −1.7 (−2.1) | | 0.0 | −1.3 | no |
| efficiency (YPTPA, yards per target) | +1.2 | −0.3 | −2.2 | | −0.3 | +0.2 | no |
| rookie-page rank before his first game | −0.9 (−2.3) | −0.1 | −0.2 | | +0.3 | 0.0 | no: draft capital already has it |
| QB context (team catch rate, last 6) | 0.0 | +0.2 (1.1) | +0.2 | | +0.2 | 0.0 | no |

**On top of the adopted WR set** (`stage2_wr`):

| Added | WR % (z) | Late z | 2026 z | Verdict |
|---|---|---|---|---|
| usage trend | +3.4 (1.0) | 2.0 | −0.5 | not chosen |
| healthy share | −0.3 | 0.1 | −0.3 | no |
| efficiency | −1.2 | −0.4 | −0.1 | no |
| QB context | +0.1 | 1.1 | −0.6 | no |

The usage trend isn't chosen. The role trend is already in the model (opportunity share over the last 4 against the season, and the points trend). Its extra gain sits in 2 of 4 seasons and is worse on 2026.

## Adopted (WR, 2-SE path)
WR adds five inputs (`keepers.PROSPECT_EXTRA`):
- `dyn_l` and `dyn_na`: dynasty rank within position, log rank capped at 140, plus a not-ranked flag;
- `vac`: the share of his next team's season-s targets held by players not on its Week-1 roster;
- `comp`: rookies at his position his team drafts in the top 100, weighted exp(−pick/64);
- `moved`: a change of team.

**Evidence:**
- Pooled +9.3% (z 2.2), better in all 4 held-out seasons, 2026 +1.8%, late-round +9.5%.
- Players with a lower error: 81%, against 19% worse.
- Late-round AUC 0.952 → 0.964.

**Keeper evaluation (2023–25, above-replacement error):**
- WR prospect model: 4.45 → **4.11**, against 5.46 for the carryover.
- Better in each season: 3.88 → 3.46, 4.17 → 4.12 and 5.24 → 4.70.
- Raw MAE 29.1 → 28.1, RMSE 39.5 → 37.9.

**Fitted weights:**
- dynasty log rank −12.6 per log unit (WR5 vs WR40 ≈ +26 points next season);
- not ranked −5.0;
- vacated targets +37.7 per share;
- drafted competition −17.8;
- moved −16.7.
- Draft capital's weight falls again, from −6.3 to −2.7. The model leans on the market's current read and the role, not on where he was picked.

**Live, in season:**
- The dynasty rank comes from the latest scrape (at most 45 days old).
- The off-season inputs aren't known until rosters settle, so they read the training mean (`fill` in `data/keepers_params.json`). That's the dynasty-only model in effect: +6.1% (z 1.9) vs before, every season level or better.
- With no usable dynasty file, the rank reads its mean too.

**Off-season:** `keepers.set_prospect_offseason(hist, id_map, season, next_team, drafted)` switches the context on. It needs next season's rosters (gsis → team) and the rookie class (`keepers.rookie_competition` over nflverse weekly roster rows). Nothing calls it yet, because the build (`build_board.py`) belongs to another agent. It's a follow-up in BACKLOG §3.

**Not adopted:**
- **RB:** with the dynasty rank, the RB prospect model is level with the carryover (+0.08 points, z 0.1; −0.49 without it), so RB stays on the carryover.
- **TE:** the dynasty rank is worse (−7.0%), and the off-season context is level. TE is unchanged.

## Case studies (rank in his position's class, before → adopted; next season's Weeks 1–14 points)
These illustrate; the adoption rests on all players.

| Player | Pick | Season → next | Next | Before | Adopted | Dynasty rank |
|---|---|---|---|---|---|---|
| Puka Nacua | 177 | 2023 → 24 | 152 | 1st of 80 | 1st | WR11 |
| Puka Nacua | 177 | 2024 → 25 | 261 | 4th of 84 | **2nd** | WR5 |
| Amon-Ra St. Brown | 112 | 2021 → 22 | 219 | 12th of 86 | **17th** | WR50 (Detroit drafted J. Williams, 12th) |
| Amon-Ra St. Brown | 112 | 2022 → 23 | 230 | 5th | 5th | WR7 |
| George Pickens | 52 | 2022 → 23 | 152 | 12th | 9th | WR24 |
| Malik Washington | 184 | 2024 → 25 | 156 | 31st | 25th | WR87 |
| Khalil Shakir | 148 | 2023 → 24 | 161 | 27th | 29th | WR78 (Diggs gone; Keon Coleman, pick 33, drafted) |
| Chimere Dike | 103 | 2025 → 26 | 160 | 8th | **16th** | WR68 |
| KaVontae Turpin | UDFA | 2023 → 24 | 150 | 44th | 40th | not ranked |

- **Puka:** once he has played a season, the model already ranked him near the top before this change. After his rookie year he was 1st of his class (28 Nov's opportunity share did that), and now he's 2nd after 2024.
- **What it can't catch:** his pre-NFL value, a 5th-round pick at the rookie draft. That's the off-season draft item, which the owner has put off until the off-season.
- **Misses that remain:** players whose role opened up from something no dated input shows before the season. Dike and Turpin are examples; so are Kyren Williams and Chase Brown at RB, where the carryover stays.

**Live, my roster and the league's young WRs** (2026 Weeks 1–12, dynasty scrape 2026-11-27; projection for 2027 Weeks 1–14, before → after):

| Player | Projection | Dynasty rank |
|---|---|---|
| De'Zhaun Stribling (pick 33, 1 game, IR) | 17.2 → 28.8 | WR47 |
| Matthew Golden | 135 → 135 | WR17 |
| Tetairoa McMillan | 125 → 130 | WR11 |
| Luther Burden | 108 → 118 | WR14 |
| Emeka Egbuka | 106 → 112 | WR16 |
| Caleb Douglas | 92 → 84 | WR52 |
| Max Hurleman (UDFA, 2 games) | 63 → 51 | not ranked |

- **Stribling:** the market's WR47 lifts him, but he's still far under replacement (144), so his keeper verdict is unchanged: not worth his round-8 cost. Nothing in the data yet supports the owner's WR1/WR2 view; the market rates him a mid-range prospect.

## Files
- **Changed:**
  - `scripts/keepers.py`: `PROSPECT_EXTRA`, `prospect_feature_list`, `dynasty_features`, `dynasty_ranks`, `load_dynasty`, `team_opportunities`, `offseason_inputs`, `rookie_competition`, `set_prospect_offseason` and `prospect_extra`. Unknown inputs read `fill`. `set_prospect_usage` also loads today's dynasty ranks. The basis line shows "dynasty WRn".
  - `scripts/keepers_fit.py`: per-position features with fills, `pack_dynasty` (`keepers_fit.py dynasty`), `dynasty_history`, `next_rosters` and `prospect_extra_inputs`.
- **Refitted:** `data/keepers_params.json` (prospect only) and `reports/keepers_prospect.md`.
- **New:** `data/training/dyn_ranks.json.gz`, `scripts/prospect_breakout.py`, `scripts/prospect_rb_check.py`, and this report with its JSON.
- **Tests:** `tests/test_keepers.py` adds dynasty ranks (ordinal mapping, cap, stale file, fill, effect), off-season context (vacated share, drafted competition, moved) and the committed params' fills and dynasty sign.
- `scripts/prospect_eval.py`'s "current" is the base feature list, without the WR extras.
