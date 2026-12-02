# Return timelines and roles after a return

**Question (from the user):** Zonovan Knight topped the waiver list (rest of season 12.1 a week) because his recent role was inflated: Jeremiyah Love (IR, ankle) is out. "Work in the return of the first choice in that position if the player on waivers is not."

**Answer:** `scripts/returns.py` now estimates when each absent first choice comes back and what share the fill-in keeps afterwards. Waivers rank on that adjusted rest-of-season value. On untouched 2026 weeks the adjusted value is 23% more accurate for fill-ins (z = 4.2) and 42% more accurate for absent players (z = 8.9). Knight's rest-of-season value drops from 9.9 to 6.4 a week, which takes him off the target list. The list now names the reason.

Fitted by `scripts/returns_fit.py`. Parameters are in `data/returns_params.json`, the numbers behind this report in `reports/returns.json`, and tests in `tests/test_returns.py`.

**Update, 1 Dec 2026:** a player ruled out before he has missed a game now has a curve too (Out or Doubtful; a reserve list counts 0). See "No game missed yet" below.

**Update, 1 Dec 2026 (later):** a status left over from the game he was hurt in, before the week's report rules, is its own state. Served for concussions only; fitted on every player listed on the next report, practice-only listings included. See "Hurt in the game just played" below.

## Method

**1. Absence state (point-in-time).** Going into week W, a player is *absent* when he missed his team's latest game(s), played for the team earlier in the season, and there is a sign of injury:
- an injury listing (not "coach's decision" or "personal") in a missed week or in his last game's week, or
- his last game was a low-snap game he left hurt (rule 4), or
- live only: Sleeper lists him IR, Out, Doubtful or Questionable with an injury body part.

The state is made of:
- **status:** the latest report's status, or **IR** when he is missing games while off the weekly report. The report lists only the active roster, so reserve-list players drop off it.
- **games missed** so far, or games served off the report for IR.
- **position** and **body part** (knee, ankle, foot, hamstring, soft tissue, concussion, upper body, trunk, illness).

Only reports for weeks before W and games before W are read. A test checks that later reports and later games don't change the state.

**2. Return curve.** The curve is P(back by the team's j-th next game), for j = 0 to 8. It is learned from 4,832 absence states (2020 to 2026 Week 11; 2026 outcomes count only once they are known). Cells nest: status, then status × games missed, then + position, then + body part. Each level is shrunk toward the level above with 80 pseudo-rows, and the curve is kept monotone.

Seasons are weighted per the data policy (current 50%, last 20%, and so on). An equal-weights variant was 0.6% better on 2025 but 1.7% worse on 2026, so the policy weights stay.

A confirmed IR (Sleeper's live status) gets the 4-game minimum stay. Missing games while off the report is not proof of IR: 10% of those players are back the next game, so no floor applies there. Byes are skipped when the curve is mapped to calendar weeks.

**3. First choice.** An absent teammate at the same position is the first choice when both hold:
- his pre-injury role (last four healthy games before the absence) is a lead role: carry share ≥ 30% for RBs, target share ≥ 15% for WRs and ≥ 12% for TEs;
- that role is at least the fill-in's share in the games they played together.

The fill-in's role counts as inflated when his share during the absence is up by 10 points (RB carries) or 5 points (WR/TE targets).

**4. Share after the return.** `after = with + λ × (during − with)`. Here *with* is his share in games he played next to the first choice, and *during* is his share while the first choice was out. λ is fitted on 604 returns from 2020 to 2026:

| Position | λ | Events |
|---|---|---|
| RB carries | 0.15 | 153 |
| RB targets | 0.06 | 153 |
| WR targets | 0.19 | 312 |
| TE targets | 0.14 | 41 |

So a fill-in keeps only 6–19% of his gain. With no shared games, `after = during × ratio`, using the fitted ratio per position. Returning first choices played at 87–95% of their pre-injury share in their first four games back (measured, not modelled).

**5. Rest of season.**
- **Fill-in:** each later week's share = share now × (1 − P(back by that week) × (1 − after/during)). Then the usual volume model and matrix scaling apply, and playoff weeks count 1.5×.
- **Absent player:** each week's value × P(back by that week).

On 2025 the multiplicative form beat `(1 − P) × now + P × after`: fill-in gain 17.6% against 14.2%.

## Return-timeline calibration (walk-forward, Brier score; lower is better)

| Model | 2025 (select) | 2026 Weeks 2–11 (confirm) |
|---|---|---|
| Never back (what the board assumed) | 0.688 | 0.765 |
| Status only | 0.151 | 0.112 |
| **Model** | **0.150** | **0.108** |

Paired against status only:
- 2025: +0.0013 ± 0.0010 (z = 1.3)
- 2026: **+0.0043 ± 0.0017 (z = 2.5)**

Log loss on 2026 is 0.345 against 0.355. Shrinkage and depth were chosen on 2025.

Reliability on 2025 (predicted against observed, 5,242 labels):

| Predicted | Observed |
|---|---|
| 0.08 | 0.05 |
| 0.26 | 0.26 |
| 0.45 | 0.43 |
| 0.65 | 0.61 |
| 0.85 | 0.82 |
| 0.95 | 0.92 |

On 2026 the observed rates run slightly above the predictions (0.45 → 0.55), so returns have been a bit faster this season.

## Rest-of-season accuracy

**How it was measured:**
- **Target:** mean points over the next 3–6 team games. Sleeper-scored points are used where available. A missed game counts as zero.
- **Pool:** waiver-relevant RB/WR/TE: two or more healthy games, a healthy game in the last three (or absent), and at least 4 projected points.
- **Method:** each week is walk-forward. Errors are paired and clustered by team-game; the team-season SE is shown as a robustness check.

| Season | Rows | MAE before → after | Gain ± SE (team-game) | SE (team-season) | % of error |
|---|---|---|---|---|---|
| **2025 (select), fill-ins** | 170 | 4.41 → 3.63 | 0.77 ± 0.20 | 0.23 | 17.6% |
| 2025, absent players | 441 | 5.08 → 3.20 | 1.88 ± 0.14 | 0.27 | 37.0% |
| 2025, all pool rows | 3,192 | 4.18 → 3.88 | 0.30 ± 0.03 | 0.05 | 7.2% |
| **2026 Weeks 2–9 (confirm), fill-ins** | 63 | 5.01 → 3.88 | **1.14 ± 0.27 (z = 4.2)** | 0.25 | **22.7%** |
| 2026, absent players | 175 | 5.14 → 2.99 | **2.14 ± 0.24 (z = 8.9)** | 0.39 | **41.8%** |
| 2026, all pool rows | 1,719 | 4.29 → 4.03 | 0.26 ± 0.03 | 0.06 | 6.1% |

Both clear the bar (more than 2 SE and at least 0.5% of error) in both seasons, on either clustering.

**This week's projection** isn't hurt: fill-ins gain +0.30 ± 0.20 on 2026 and +0.34 ± 0.10 on 2025.

**Bias** for 2026 fill-ins goes from +4.0 to +1.6, so the adjusted value still over-projects a little. On 2025 it slightly under-projects (−0.65).

**Caveats:**
- The large "absent player, this week" gain (+4.2) is against the bare volume model. The live board already applies the matrix's chance of playing to this week for listed players, so on the board the gain is in later weeks.
- Weeks 10–11 of 2026 lack three weeks of results and are excluded.
- No waiver-decision backtest (points gained by picks) was run. Accuracy only.

## Case studies

**Knight, Love and Allgeier (ARI 2026, live board for Week 12, built 2026-11-24)**
- **History:** Love (first choice, pre-injury carry share 63%) missed Weeks 6–7 (ankle). Knight's carry share went from 9% to 36%. Love returned in Week 8 and Knight fell to 11%, then Love went on IR after Week 8.
- **Return curve:** Love is confirmed IR with 3 games served. He is 0% back for Week 12 (minimum stay), then 45% by Week 13, 57% by Week 15 and 76% by Week 17.
- **Knight:** carry share 39% now, ~14% after Love returns. Rest of season **9.92 → 6.4** a week, below the drop (Flournoy 8.21), so he is off the target list. The board shows him under `waivers.returns_demoted` with the note: "Role inflated: Jeremiyah Love (IR, ankle) ~45% back by Week 14, 57% by Week 15, 76% by Week 17; Knight's carry share falls from 39% to ~14% when he returns".
- **Allgeier:** carry share 58% → ~29%; volume rest of season 5.5 → 4.5.
- Conner and Benson haven't played in 2026, so they are not counted as first choices. Last season's role isn't used for players absent all season.
- In 2025 the same logic flagged Knight behind Trey Benson. In Weeks 13–15 the old value said 11.0–11.7, the adjusted value 5.7–6.3, and he scored −0.1 to 4.6.

**Rico Dowdle and Chuba Hubbard (CAR 2025, Week 7).** Hubbard (Out, soft tissue, 2 games missed) was 83% likely back by Week 9; he returned in Week 7.
- Dowdle's next six weeks: old projection 22.3 a week, adjusted 12.9, actual 14.6.
- The adjustment was right on direction and most of the size. Dowdle kept more of the job than the average fill-in (the λ tail).

**Rachaad White and Bucky Irving (TB 2025, Week 8).** Irving (Out, foot, 3 missed) was 63% likely back by Week 10; he returned in Week 13.
- White: old projection 15.2, adjusted 9.2, actual 7.4.
- Irving came back later than expected, but White lost volume anyway, so the adjusted value was still much closer.

**Kimani Vidal and Omarion Hampton (LAC 2025, Week 8): a miss.** Hampton (off the report, 2 missed) was 47% likely back by Week 10; he returned in Week 14.
- Vidal: old projection 12.2, adjusted 7.8, actual 14.5.
- This is the error the model makes when a long IR stint isn't yet visible in the data. Live boards see Sleeper's IR status, which helps here.

## No game missed yet (1 Dec 2026)

**The problem (code review, 30 Nov).** The return curve only covered a player who had already missed a game.
A player ruled out before missing one (hurt in his last game, hurt in practice, or put on a reserve list right after playing) had no curve.
On main, his card and his value as a drop counted his later weeks in full; trades (other rosters and free agents) and bids counted them at half when Out, Doubtful, IR, NA, DNR or COV (`trades._p_later`, `waivers.lineup_entry`). Phase 2 then counted them on two constants nobody had measured: half when Out or Doubtful, nothing on a reserve list.
Free agents were valued apart, with no absence rule at all.

**The answer, in three verdicts.** Each is decided on the points the board publishes (absolute error, out of sample), as the project's rule says.

| Question | Verdict | The number that decides it |
|---|---|---|
| Out or Doubtful, no game missed: use the return curve? | **Adopted** (2-SE path) | Against counting every later week (main): error 3.13 against 4.49 points a game, 30% lower, z = 11.5, better in all six seasons |
| On a reserve list, no game missed: use its return curve? | **Not adopted.** His later weeks count 0, as before this job | Against 0: error 1.48 against 1.30, 14% higher, z = −1.5 (z = −2.4 on the players not on that week's report) |
| Fit a player who is listed Out and put on a reserve list the same week as a reserve-list player? | **Not adopted.** The fit is unchanged | Better on the chance of being back (z = 2.0), worse on points: 5% higher error, z = −6.8, all six seasons |

- **Where the curve stands against half** (Phase 2's constant, and main's rule in trades and bids): level. Error 3.13 against 3.13 (z = +0.1). Three seasons better, three worse; 2026 +7%. Against half the curve passes only the sound-and-not-harmful path: pooled z +0.1, 2026 z +0.9, the report reading z −0.99 (it clears the −1 bar by 0.01). The 2-SE verdict above is against the card and the drop's rule on main (in full).
- **The reserve-list verdict compares with 0, the rule Phase 2 put in place.** On main that rule was in full (card, drop) or half (trades, bids), so serving 0 is itself a change. Against main it passes clearly (error 1.30 against 6.78 in full and 3.33 half; independent review, Dec 2026); that comparison was not in the first version of this report.
- An Out player is back for the next game 28% of the time, and 78% by the fourth. "Half of every week" is right on average and wrong week by week: too high early, too low later.
- A target and his drop now go through one rule.
- `data/returns_params.json` is byte for byte what the first round of this job committed. The 431 cells for 1+ games missed are what they were before the job.
- **Strange** (TE, concussion in Week 12's game, Out). On the Week 13 board (the review's rerun on a cached copy, network blocked): his weeks are 0.0, 3.1, 5.8, 6.9 and 7.6 (back 0/33/62/74/82%), 9.28 in full. As a drop he is worth 5.16, or 6.10 against a target who can only play from Week 14. The call is "Claim Allgeier for $1, drop Strange", +3.1 a week; in full Strange (9.28) would beat Allgeier (8.27) and there would be no claim, so the call comes from the curve. (The first version led with the Week 12 view: 9.46 in full, 5.52 on the constant, 5.93 on the curve, "Claim Lemon for $1, drop Strange"; those include Week 12's game he had already played, 11.9.)

Code: `scripts/returns.py`, `scripts/returns_fit.py` (`zero` command), `scripts/waivers.py`, `scripts/trades.py`. Numbers: `reports/returns.json` → `no_game_missed`.

### What the history says

The state: he played his team's last game before week W, and he is ruled out for week W.
In history that is week W's own report (final status, published before the game) listing him Out or Doubtful with an injury.
On a live board it is also Sleeper's status now (Out, Doubtful or a reserve list).

Share back by his team's game (W itself, then the games after it), 2020 to 2026 Week 11:

| State going into week W | Rows | W itself | Next game | 2nd | 3rd | 4th | 6th | 8th |
|---|---|---|---|---|---|---|---|---|
| Out on the Week W report | 970 | 0% | 28% | 50% | 67% | 78% | 88% | 94% |
| Doubtful on the Week W report | 163 | 1% | 47% | 72% | 85% | 89% | 94% | 97% |
| Put on injured reserve before Week W, not ruled out on the report | 309 | 0% | 0% | 0% | 2% | 18% | 37% | 53% |
| Questionable (for reference only) | 1,630 | 69% | 88% | 94% | 96% | 97% | 98% | 99% |

One in six of the Out and Doubtful rows (165 of 1,133) was also put on injured reserve that same week. Split that way:

| The same rows, split | Rows | W itself | Next game | 2nd | 3rd | 4th | 6th | 8th |
|---|---|---|---|---|---|---|---|---|
| Out, not put on injured reserve that week | 810 | 0% | 34% | 60% | 78% | 86% | 93% | 97% |
| Doubtful, not put on injured reserve that week | 158 | 1% | 49% | 73% | 85% | 89% | 94% | 97% |
| Out or Doubtful and put on injured reserve that week | 165 | 0% | 0% | 0% | 9% | 34% | 59% | 73% |
| Everyone put on injured reserve before Week W | 474 | 0% | 0% | 0% | 5% | 24% | 45% | 61% |

### Decisions, each from the data

- **Out and Doubtful are the state.** 0 of 970 Out players and 1 of 163 Doubtful players played that week.
- **Questionable is not an absence.** 69% play that week and 88% by the next. This week's chance of playing already prices him. His later weeks stay in full.
- **A coach's decision, rest or a personal matter is not an absence**, on the report or on Sleeper, in a state (`returns.ruled_out_state`) and in the fallback alike (`waivers.status_class` reads the reason with the status: Sleeper's `injury_body_part`, the report's primary injury). The review found the fallback put any "Out" on the injury curve: on the cached Week 13 data four players (an RB, a TE, a QB and a kicker, all Out on a coach's decision) lost most of their later weeks in every path (drop, bid, trade, free agent; the kicker 8.2 → 1.96 in Week 14). None was on the owner's board. Fixed; Out or Doubtful with no reason given still reads the curve, and a reserve list or a suspension counts 0 whatever the reason.
- **A reserve list with no game missed** (Sleeper says IR, PUP, NFI, suspended or not with the team right after he played): his later weeks count 0.
  - The curve exists. History can't see "IR" on the injury report (it lists only the active roster), so its rows come from nflverse weekly rosters: on injured reserve for week W after playing the game before. Nobody is back for three games; 18% are back by the fourth game after it and 53% by the eighth.
  - It is right about who comes back, and it still loses to 0 on points (Test 2). So it is fitted and kept in the file, but not used for his own weeks (`returns.served_curve`).
  - The older "IR" cells are "missing games while off the report". Only about 60% of those are a real reserve list, and they come back far sooner. They are not used for a new placement either.
- **Who counts as "Out" in the fit: the week's report decides.** A live board reads a player who is listed Out and on Sleeper's reserve list as a reserve-list player. Fitting him that way too was tested (Test 3). It makes the Out curve truer and the points worse, so the fit keeps him as an Out row. The cost is stated there.
- **Sleeper early in the week against Friday's report: the data can't separate them.** History only has each week's final report.
  - A status left over from the game he was hurt in (Strange on Monday) is read as "ruled out for the next game".
  - The one proxy history offers: he left his last game early and the next report lists him with an injury (340 cases). Of those, 21% played the next game and 51% the one after. After a Friday Out it is 0% and 28%.
  - So for a player hurt in the game, the reading may be up to a game late. It corrects itself on the first build after the week's report upgrades him.
  - The ledger now records Sleeper's statuses with their time, so this becomes testable next season.

### How it is fitted

- Same method as before: each level is shrunk toward the one above with 80 pseudo-rows, and the curve is kept monotone.
- Three families of cells, fitted apart, so the new ones cannot move the old:
  - 1+ games missed (every state before this change);
  - no game missed, Out or Doubtful: status → + position → + body part;
  - a reserve list with no game served: → + position → + body part.
- **The cells for 1+ games missed are unchanged: all 431 are byte for byte what they were before this job, and so is λ.** 67 cells sit in the two new families (`returns_fit.family_identity`).
- The second round of this job (the three verdicts above) changed no cell: `returns_fit.py rows` then `params --add-families` writes the same file, byte for byte.
- With the new code, the rows and return events for 1+ games missed are identical to the old code's on the same data (4,833 rows, 604 events).
- A full refit on today's download was **not** done. Week 12 is half published, which would move 263 of the 431 old cells (median 0.0001; three by more than 0.02) and λ (RB carries 0.148 → 0.186). That belongs to the routine refit once Week 12 is complete.

### How the tests are run

- Rolling origin by season: fitted on the seasons before S, tested on S, 2021–26.
- Paired differences on identical rows, standard errors clustered by player-spell. The curve against itself scores exactly 0.
- Rules compared with the **curve**: **in full** (every later week counts: the rule on main); **half** (Phase 2's constant); **never back** (0: Phase 2's rule for a reserve list); the **status alone** (no position or body part).
- **Two readings of who is tested as what.**
  - **At game time** (the main tables): each player as a board reads him once the week's roster moves are known. One listed Out and put on injured reserve that week is a reserve-list player, because Sleeper's reserve status wins over the report.
  - **On the week's report** (headline numbers beside them): each player as the report lists him, which is what a board knows early in the week.

### Test 1: is he back?

One label per player and later game (games 1 to 8 after week W). Brier score; lower is better.

**Out or Doubtful, not on a reserve list, no game missed: 774 spells, 5,654 labels.**

| Game after W | Rows | Back | Curve says | Brier: curve | Status alone | In full | Half |
|---|---|---|---|---|---|---|---|
| 1 | 774 | 36% | 32% | 0.228 | 0.230 | 0.642 | 0.250 |
| 2 | 746 | 62% | 54% | 0.237 | 0.241 | 0.383 | 0.250 |
| 3 | 719 | 80% | 70% | 0.169 | 0.171 | 0.202 | 0.250 |
| 4 | 705 | 87% | 80% | 0.119 | 0.121 | 0.132 | 0.250 |
| 5 | 692 | 91% | 86% | 0.083 | 0.084 | 0.090 | 0.250 |
| 6 | 680 | 94% | 90% | 0.062 | 0.063 | 0.065 | 0.250 |
| 7 | 672 | 95% | 92% | 0.045 | 0.046 | 0.046 | 0.250 |
| 8 | 666 | 97% | 94% | 0.029 | 0.029 | 0.029 | 0.250 |
| **All** | 5,654 | 79% | 74% | **0.125** | 0.127 | 0.208 | 0.250 |

| Curve against | Brier gain | SE | z | Log-loss gain | z |
|---|---|---|---|---|---|
| itself (control) | 0.0000 | 0.0000 | 0.0 | 0.0000 | 0.0 |
| Status alone | +0.0016 | 0.0005 | +3.4 | +0.0045 | +3.3 |
| **In full** | **+0.0829** | 0.0066 | **+12.6** | +1.0371 | +18.0 |
| Half | +0.1247 | 0.0043 | +28.7 | +0.2915 | +25.1 |

| Season | Labels | Back | Curve says | Brier: curve | z vs in full | z vs half |
|---|---|---|---|---|---|---|
| 2021 | 1,032 | 82% | 76% | 0.122 | +4.3 | +12.3 |
| 2022 | 1,133 | 76% | 74% | 0.138 | +6.8 | +9.6 |
| 2023 | 903 | 81% | 73% | 0.112 | +4.7 | +18.6 |
| 2024 | 931 | 80% | 74% | 0.126 | +4.8 | +10.3 |
| 2025 | 1,143 | 78% | 72% | 0.132 | +5.4 | +12.4 |
| 2026 | 512 | 79% | 72% | 0.108 | +4.8 | +13.7 |

Reliability (labels sorted by the curve's chance, in tenths):

| Tenth | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Curve says | 30% | 45% | 60% | 72% | 80% | 85% | 88% | 91% | 93% | 96% |
| Happened | 33% | 50% | 72% | 80% | 87% | 90% | 93% | 94% | 97% | 96% |

**The curve is 3 to 10 points slow for these players** (79% back against 74% said).
That is the price of the fit keeping same-week reserve placements among the Out rows (Test 3).
On the week's report, where those players are still among the "Out", it is level: 73% back, 73% said (909 spells; Brier 0.150 against 0.272 in full and 0.250 for half, z = 18.1 and 19.8, every season).

By status, position and body part (spells; body parts with 30+ spells):

| Split | Spells | Back | Curve says | Brier: curve | In full | Half | z vs in full | z vs half |
|---|---|---|---|---|---|---|---|---|
| Out | 653 | 78% | 73% | 0.128 | 0.218 | 0.250 | +12.1 | +26.5 |
| Doubtful | 121 | 84% | 80% | 0.113 | 0.156 | 0.250 | +3.5 | +11.3 |
| QB | 83 | 69% | 70% | 0.165 | 0.310 | 0.250 | +5.3 | +5.0 |
| RB | 174 | 77% | 74% | 0.125 | 0.227 | 0.250 | +7.4 | +13.4 |
| WR | 343 | 81% | 74% | 0.123 | 0.193 | 0.250 | +7.6 | +19.6 |
| TE | 174 | 82% | 74% | 0.114 | 0.176 | 0.250 | +4.8 | +18.0 |
| Concussion | 134 | 84% | 74% | 0.123 | 0.165 | 0.250 | +2.7 | +12.7 |
| Upper body | 84 | 84% | 73% | 0.113 | 0.160 | 0.250 | +2.5 | +13.7 |
| Hamstring | 108 | 81% | 75% | 0.109 | 0.189 | 0.250 | +5.1 | +14.4 |
| Ankle | 115 | 79% | 73% | 0.114 | 0.213 | 0.250 | +5.8 | +15.3 |
| Soft tissue | 113 | 78% | 75% | 0.128 | 0.220 | 0.250 | +5.6 | +9.7 |
| Knee | 98 | 74% | 73% | 0.136 | 0.262 | 0.250 | +6.4 | +8.6 |
| Foot | 49 | 74% | 71% | 0.146 | 0.262 | 0.250 | +3.8 | +4.8 |
| Trunk | 58 | 72% | 74% | 0.167 | 0.275 | 0.250 | +3.9 | +3.7 |

**A reserve list, no game served: 399 spells, 2,441 labels.**
The "old cells" column is the pooled off-report IR cell after the four-game floor.

| Game after W | Rows | Back | Curve says | Brier: curve | Never back | Half | In full | Old cells |
|---|---|---|---|---|---|---|---|---|
| 1–2 | 770 | 0% | 0% | 0.000 | 0.000 | 0.250 | 1.000 | 0.000 |
| 3 | 337 | 4% | 0% | 0.042 | 0.042 | 0.250 | 0.959 | 0.042 |
| 4 | 306 | 22% | 21% | 0.175 | 0.226 | 0.250 | 0.774 | 0.321 |
| 5 | 280 | 36% | 30% | 0.234 | 0.361 | 0.250 | 0.639 | 0.340 |
| 6 | 268 | 44% | 38% | 0.251 | 0.440 | 0.250 | 0.560 | 0.350 |
| 7 | 248 | 52% | 50% | 0.253 | 0.524 | 0.250 | 0.476 | 0.338 |
| 8 | 232 | 59% | 59% | 0.250 | 0.591 | 0.250 | 0.409 | 0.322 |
| **All** | 2,441 | 23% | 21% | **0.131** | 0.233 | 0.250 | 0.767 | 0.188 |

| Curve against | Brier gain | SE | z |
|---|---|---|---|
| Never back | +0.1017 | 0.0119 | +8.6 |
| Half | +0.1186 | 0.0047 | +25.2 |
| In full | +0.6355 | 0.0196 | +32.4 |
| Old cells | +0.0569 | 0.0102 | +5.6 |
| Status alone | 0.0000 | 0.0005 | 0.0 |

As a forecast of who comes back, the curve beats "never back" in every season (z +2.4 to +5.1). Position and body part add nothing here.
On the week's report (264 spells, the placements not listed Out or Doubtful): Brier 0.118 against 0.187 for never back (z = 4.9).

### Test 2: his rest-of-season points (the unit a rule is adopted on)

RB, WR and TE in the state at week W, same rolling origin. Target: his mean points a game over weeks W+1 to 17 (0 in a game he missed).
Each rule's number: the volume model's level for each of those weeks × the rule's share. That is what the board publishes for him (`returns.adjust`).

**Out or Doubtful, not on a reserve list (601 player-weeks; level 8.3 a game, scored 4.9).**

| Rule | Error (MAE) | Bias | Curve's gain over it | SE | z |
|---|---|---|---|---|---|
| **Curve** | **3.13** | +0.72 | | | |
| In full (main) | 4.49 | +3.42 | **+1.36 (30.3%)** | 0.118 | **+11.5** |
| Half (Phase 2) | 3.13 | −0.72 | +0.005 (0.1%) | 0.087 | +0.1 |
| Never back | 4.86 | −4.86 | +1.73 (35.6%) | 0.220 | +7.8 |

| Season | n | Curve vs in full | z | Curve vs half | z |
|---|---|---|---|---|---|
| 2021 | 111 | +1.44 (+28.2%) | +5.5 | −0.29 (−8.5%) | −1.2 |
| 2022 | 116 | +1.41 (+31.1%) | +5.8 | −0.19 (−6.4%) | −1.1 |
| 2023 | 98 | +1.41 (+35.9%) | +5.3 | +0.13 (+5.0%) | +0.7 |
| 2024 | 104 | +0.95 (+22.4%) | +3.0 | +0.38 (+10.4%) | +1.6 |
| 2025 | 115 | +1.23 (+27.1%) | +4.2 | −0.06 (−2.0%) | −0.3 |
| 2026 | 57 | +2.05 (+45.6%) | +5.1 | +0.18 (+7.0%) | +0.9 |

| Split | n | Error: curve | Curve vs in full | z | Curve vs half | z |
|---|---|---|---|---|---|---|
| Level 6+ points | 372 | 4.02 | +1.81 (31.0%) | +10.0 | +0.03 (0.8%) | +0.3 |
| Out | 505 | 3.10 | +1.42 (31.4%) | +10.8 | −0.02 (−0.5%) | −0.2 |
| Doubtful | 96 | 3.26 | +1.04 (24.2%) | +4.2 | +0.12 (3.4%) | +0.4 |
| RB | 147 | 3.41 | +1.86 (35.4%) | +6.8 | +0.12 (3.5%) | +0.6 |
| WR | 303 | 3.51 | +1.38 (28.2%) | +7.8 | −0.04 (−1.3%) | −0.3 |
| TE | 151 | 2.08 | +0.84 (28.7%) | +5.5 | −0.01 (−0.6%) | −0.1 |
| 1–3 games left | 129 | 3.38 | +2.58 (43.4%) | +7.0 | +0.22 (6.1%) | +2.2 |
| 4–6 games left | 147 | 3.19 | +1.25 (28.2%) | +5.2 | −0.04 (−1.1%) | −0.3 |
| 7+ games left | 325 | 3.00 | +0.93 (23.6%) | +9.0 | −0.06 (−2.1%) | −0.4 |

On the week's report (708 player-weeks, the reserve placements listed Out still among them): curve 3.19, in full 4.71 (**+32.3%, z = 14.4**, every season), half 3.11 (−2.5%, z = −1.0; 2026 +2.0%).

**Plainly.**
- Against the rule on main, the curve wins by a wide margin, in every season and every split.
- Against half, it is level. Half sits near the average outcome (these players score 59% of their level over those weeks), so on average it is hard to beat.
- Week by week half is wrong, and that matters late in the season. With one to three games left the curve is 6% better than half (z = 2.2): half still counts half of next week for a player who is back for it one time in three.

**A reserve list, no game missed (310 player-weeks; level 8.0, scored 1.3).**

| Rule | Error (MAE) | Bias | Curve's gain over it | SE | z | Squared error, z |
|---|---|---|---|---|---|---|
| Curve | 1.48 | +0.17 | | | | |
| **Never back (0)** | **1.30** | −1.30 | **−0.18 (−13.9%)** | 0.119 | **−1.5** | +2.9 |
| Half | 3.33 | +2.67 | +1.85 (55.5%) | 0.142 | +13.0 | +9.2 |
| In full | 6.78 | +6.65 | +5.30 (78.1%) | 0.281 | +18.9 | +12.6 |

| Season | n | Curve vs never back | z |
|---|---|---|---|
| 2021 | 64 | −0.01 (−0.6%) | 0.0 |
| 2022 | 52 | −0.35 (−32.6%) | −1.2 |
| 2023 | 48 | +0.17 (+9.1%) | +0.5 |
| 2024 | 49 | −0.40 (−34.7%) | −1.5 |
| 2025 | 48 | −0.45 (−39.0%) | −1.6 |
| 2026 | 49 | −0.08 (−11.6%) | −0.7 |

On the week's report (203 player-weeks, the placements not listed Out or Doubtful): curve 1.42, never back 1.05 (−34.7%, z = −2.4; worse in all six seasons).

**Plainly.** The curve has the higher error in five seasons of six and overall. Most of these players score nothing more that season, and absolute error rewards saying so.
The curve is the better forecast in other ways: it is nearly unbiased (+0.17 against −1.30) and has the lower squared error (z = +2.9).
The project grades on absolute error, so those do not decide it.

**The second unit, for reference only.** The board counts every player's later weeks in full, though a healthy player delivers less than his level:
97% this week, 91% next game, then 87%, 84%, 82%, 81%, 80%, 79% and 78% by the eighth (14,996 healthy player-weeks, 2020–25).
So raw points favour any rule that is too low. Multiplying every rule by that healthy-delivery factor removes the tilt.
**The board does not apply this factor to anyone**, so this unit decides nothing here; it shows what would change if it did (open issues).

| Scaled by the healthy-delivery factor | Curve | In full | Half | Never back | Curve vs half | z | Curve vs never back | z |
|---|---|---|---|---|---|---|---|---|
| Out or Doubtful, at game time (601) | 2.98 | 3.70 | 3.26 | 4.86 | +0.29 (8.9%) | +4.0 | | |
| Out or Doubtful, on the report (708) | 2.96 | 3.87 | 3.18 | 4.39 | +0.21 (6.7%) | +3.3 | | |
| Reserve list, at game time (310) | 1.40 | 5.58 | 2.90 | 1.30 | | | −0.10 (−7.4%) | −1.0 |
| Reserve list, on the report (203) | 1.29 | 5.97 | 3.02 | 1.05 | | | −0.24 (−23.0%) | −2.0 |

### Test 3: should the fit read a same-week reserve placement as the live board does?

The review's point: on a live board Sleeper's reserve status wins over the report. In the fit the report won, so 165 players who were put on injured reserve that same week sat among the Out and Doubtful rows.
None of them was back within two games. They make the Out curve slower than it is for a player who is only Out.
The alternative fit ("placement fit") moves them to the reserve family. Both fits are tested on the same players, each read as a board reads him at game time.

| Players | Measure | Fit as it is | Placement fit | Fit as it is, gain | z |
|---|---|---|---|---|---|
| Out or Doubtful, not placed (774 spells) | Chance of being back (Brier) | 0.1253 | 0.1227 | −0.0025 | −2.0 |
| | Share back by games 1–4: 36%, 62%, 80%, 87% | says 32, 54, 70, 80% | says 38, 63, 79, 86% | | |
| Out or Doubtful, not placed (601 player-weeks) | **Points (MAE)** | **3.13** | 3.29 | **+0.157 (4.8%)** | **+6.8** |
| On a reserve list (399 spells) | Chance of being back (Brier) | 0.1314 | 0.1324 | +0.0010 | +0.4 |
| On a reserve list (310 player-weeks) | Points (MAE) | 1.48 | 1.58 | +0.101 (6.3%) | +4.5 |

- The placement fit is the truer forecast of who is back. It is worse on points in every season (z +1.4 to +4.0 for the fit as it is; 2026 z = +1.4), and also worse when every rule is scaled by the healthy-delivery factor (1.7%, z = 2.5).
- The reason is the same tilt as above: the level is too high for a player coming back, so the slower curve lands nearer his points.
- **Not adopted**: it fails both paths on points (pooled z = −6.8, 2026 z = −1.4). The training rows keep the report's reading and mark these players (`placed`), so the test can be rerun (`returns_fit.placement_rows`).
- What it costs: for a player who is Out and not on a reserve list by game day, the curve is 3 to 10 points slow (Higgins, P. Washington, Boston and Tuten on today's board).

### Adoption

The rule (CLAUDE.md, "How a change is adopted"): the 2-SE path (pooled gain over 2 SE and at least 0.5% of the error, a win or tie in four of six seasons, not worse on 2026), or the sound-and-not-harmful path (pooled, 2026 and targeted-rows z all at least −1). The unit is points, absolute error, as the board publishes them.

| Change | Against | Pooled | 2026 | Seasons better | Verdict |
|---|---|---|---|---|---|
| Curve for Out or Doubtful, no game missed | In full (main) | +30.3%, z = +11.5 (on the report: +32.3%, z = +14.4) | +45.6%, z = +5.1 | 6 of 6 | **Adopted, 2-SE path** |
| | Half (Phase 2) | +0.1%, z = +0.1 (on the report: −2.5%, z = −1.0) | +7.0%, z = +0.9 | 3 of 6 | Level |
| | Never back | +35.6%, z = +7.8 | +51.2%, z = +4.0 | 6 of 6 | |
| Curve for a reserve list, no game missed | Never back (0) | −13.9%, z = −1.5 (on the report: −34.7%, z = −2.4) | −11.6%, z = −0.7 | 1 of 6 | **Not adopted**: pooled z under −1. He counts 0 |
| Placement fit | The fit as it is | −5.0%, z = −6.8 | z = −1.4 | 0 of 6 | **Not adopted** |

### The fallback (`waivers.absent_share`)

It stays only for a player no state can be built for: no model file, no id match, or a position `returns.adjust` doesn't serve (QB, K).
For Out and Doubtful, its constant is replaced by the same measurement by status alone, game by game, read from the fitted model. A reserve list counts 0.

| Status | This week | Next game | 2nd | 3rd | 4th | 5th | 6th | 7th | 8th |
|---|---|---|---|---|---|---|---|---|---|
| Out | 0% | 24% | 50% | 66% | 79% | 87% | 90% | 93% | 96% |
| Doubtful | 0% | 39% | 62% | 76% | 84% | 90% | 92% | 94% | 96% |
| A reserve list (measured, **not used**) | 0% | 0% | 0% | 0% | 19% | 30% | 40% | 51% | 59% |
| A reserve list (used) | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% | 0% |

This week stays our mean × his chance of playing. Rounded copies of the used curves stand in when there is no model file; a test holds them to the file.

**What each Sleeper status counts in later weeks, now and before.**

| Sleeper status | Now: RB, WR, TE (a state) | Now: QB, K, no id match (the fallback) | Phase 2, before this job | On main |
|---|---|---|---|---|
| Out, Doubtful; no game missed | His curve (status, position, body part) | The curve by status | Half | In full |
| Out, Doubtful; 1+ games missed | His curve, unchanged | The curve by status | His curve; half on the fallback | His curve; in full on the fallback |
| IR, PUP, NFI, suspended; no game missed | 0 | 0 | 0 | In full |
| NA, DNR, COV; no game missed | 0 | 0 | **Half** | In full |
| IR, PUP, NFI, suspended; 1+ games missed | The IR curve after the four-game floor, unchanged | 0 | The same | The IR curve; in full on the fallback |
| NA, DNR, COV; 1+ games missed | The IR curve after the four-game floor, unchanged | 0 | The IR curve; **half** on the fallback | The IR curve; in full on the fallback |

- NA, DNR and COV are the one group that changed without a measurement of its own: there is no history of Sleeper's statuses to test them on. They are read as "not with the team", like a reserve list, which is how a state built from Sleeper's status already read them (`returns.LIVE_IR`).
- On today's board that is one player: a practice-squad receiver listed NA. Nobody is listed DNR or COV.

What the fallback costs a player who could have had his own state (rolling origin, chance of being back, Brier):

| Rows | Spells | Status curve | Half | His own state | Status curve vs half (z) | Status curve vs his own state (z) |
|---|---|---|---|---|---|---|
| QB, no game missed | 92 | 0.179 | 0.250 | 0.178 | +0.071 (+3.9) | −0.001 (−0.5) |
| QB, 1+ games missed | 157 | 0.147 | 0.250 | 0.144 | +0.103 (+9.3) | −0.004 (−0.6) |
| Everyone, 1+ games missed | 1,601 | 0.139 | 0.250 | 0.120 | +0.111 (+36.4) | −0.020 (−11.3) |

So a QB on the fallback loses nothing measurable against a state of his own. For RB, WR and TE the state matters (last row), and they have it.
A points test for QBs has not been run: the points harness covers RB, WR and TE (open issues).

### What changed in the code

- **`returns.absence`** returns the no-game-missed state (`ruled_out_state`); `returns_fit.season_rows` builds its training rows.
- **His own later weeks** are scaled by the curve exactly as an absent player's are (`Returns.adjust` → `waivers.returns_adjust` → the card, the drop, bids and trades). This week stays our mean × his chance of playing.
- **`returns.served_curve`** is the one place that says which curve the board uses: the measured one, except 0 for a reserve list with no game missed. `ReturnModel.curve` is always the measurement.
- **One rule for a target and his drop.** Free agents go through the same two steps as my players: the curve where a state exists, else the fallback. A Doubtful free agent no longer counts in full against my discounted drop.
- **Teammates.** A player who has missed no game has no "during" games, so a fill-in's share is not marked inflated on no evidence (tested).
- **A live board after his game** (the week is still on). Two fixes that came with this state:
  - Hurt in this week's game and ruled out: the state is the one going into next week, and this week (already played) counts as played.
  - Back from an absence in this week's game: he is no longer counted as absent. Before, he kept a "chance of being back" all week. His fill-ins' share now falls for certain (`Returns.returned`), not by a chance.
- **A confirmed reserve list with 0 served after a missed game** (he was still on last week's report) reads the placement cells.
  History for exactly that state (334 spells): 37% back by the fifth game, 56% by the seventh. The placement cells say 21% and 38%, the old cell said 61% and 77%.
  Brier 0.147 against 0.157 (gain +0.010, z = +0.9). No points test has been run on this state; see open issues.
- **`returns_fit.py`**: `write_params` holds the guard that refuses a row cache from before this state, and `--add-families`; `zero` reports every rule in both readings, per season.

### Live check (cached data, network blocked)

Each board is built twice from one cache copy: from the first round's code and from this round's. Two views:
- **Week 12, every game played** (the view the first round reported).
- **Week 13**, the week the build picks today (Tuesday 1 Dec). A fast build from the cache; the live before/after is the chief of staff's.

**Week 12 view: who is in the new state.** 24 RB, WR and TE league-wide: 13 ruled out for Week 12 after playing Week 11, and 11 hurt in Week 12's game. Four of the 24 are on a reserve list.
Nine players came back in Week 12 and no longer count as absent (Kincaid, Woody Marks, Harrison Jr. and Pittman among them).
(The first round's report said 27 and 11. The review counted 24 and 9, and this rebuild agrees; the 27 appears to have added QBs on the fallback, who have no state.)

**The owner's roster ("Questionable at Best"): one case.**

| Brenton Strange (TE, JAX) | Wk 13 | Wk 14 | Wk 15 | Wk 16 | Wk 17 | Rest of season | As a drop (from Wk 13) |
|---|---|---|---|---|---|---|---|
| Chance of being back | 0% | 33% | 62% | 74% | 82% | | |
| In full (main) | 9.1 | 9.1 | 9.1 | 9.1 | 9.1 | 9.46 | 9.1 |
| Half (Phase 2 constant) | 4.55 | 4.55 | 4.55 | 4.55 | 4.55 | 5.52 | 4.55 |
| **Curve (now)** | 0.0 | 3.0 | 5.6 | 6.7 | 7.5 | **5.93** | **5.03** |

**The owner's Waivers call.**

| | Phase 2 (constant) | First round | Now |
|---|---|---|---|
| Week 12 view: the call | Claim Lemon for $1, drop Strange | The same | The same |
| Strange as a drop | 5.52 | 5.93 | 5.93 |
| Lemon | 9.24, +4.7 a week | 9.65, +4.6 a week | 9.65, +4.6 a week |
| Week 13 view: the call | not built | Claim Hill for $7, drop Strange | The same |
| Strange, Weeks 13–17 | | 0.0, 3.0, 5.6, 6.6, 7.4 (4.98) | The same |

- The measured curve agrees with what the constant said for this case: over five games it averages about half.
- If the proxy for "hurt in the game" is nearer the truth (19% back next game, 59% the one after), Strange would be worth about 6.7 from Week 13. Lemon (9.65) still beats him by 2.9, so the call holds either way.
- Lemon's own value moved 9.24 → 9.65 in the first round: Dontayvion Wicks, whose return would cut Lemon's targets, is on IR with 0 served after missed games, and his chance of being back by Week 16 fell from 69% to 22% (the measured figure for that state is in between; open issues).

**What this round changed on the board (against the first round).** Only players on a reserve list with no game missed, who count 0 again:

| Player | State | First round | Now |
|---|---|---|---|
| A.J. Brown, WR NE (rostered by another team) | IR, no game missed | 1.2 and 1.8 in Weeks 16–17 | 0 every week |
| Lamar Jackson, QB BAL | IR, the fallback | 0.3 in Week 17 | 0 |
| Davis Allen, Ben Skowronek, Ben VanSumeren (deep free agents) | IR, no game missed | 17–30% back by Weeks 16–17 | 0 |

Every other number is identical in both views: my cards, drops, targets, bids, the lineup, matchup odds, league odds, coming weeks, future lineups, the trade search and the suggested trades. No warnings in the Week 12 view; the Week 13 fast build carries the same "no full build to reuse" note from both codes.

**Against the Phase 2 constant (trade weeks, Weeks 12–17).** 15 of the 165 players in the trade universe changed:

| Player | Status | State | Weeks before (constant) | Weeks now |
|---|---|---|---|---|
| Tee Higgins, WR CIN | Out, hamstring | ruled out for Wk 12 | 7.4, 8.9, 8.4, 8.4, 8.4, 8.4 | 7.4, 4.7, 9.4, 12.4, 14.0, 14.8 |
| Parker Washington, WR JAX | Out, shoulder | ruled out for Wk 12 | 0, 8.8, 8.4, 8.4, 8.4, 8.4 | 0, 4.5, 8.7, 11.2, 13.2, 14.2 |
| Denzel Boston, WR CLE | Out, quadriceps | ruled out for Wk 12 | 5.3, 5.9, 5.9, 5.9, 5.9, 5.9 | 5.3, 2.8, 5.8, 7.8, 9.3, 10.0 |
| Bhayshul Tuten, RB JAX | Out, ankle | ruled out for Wk 12 | 0, 6.5, 5.8, 5.8, 5.8, 5.8 | 0, 2.3, 4.6, 6.4, 8.5, 10.0 |
| Colston Loveland, TE CHI | Out, knee | hurt in Wk 12's game | 13.9, 5.9, 6.1, 6.1, 6.1, 6.1 | 13.9, 0, 2.9, 6.7, 8.3, 9.5 |
| Dallas Goedert, TE PHI | Out, shoulder | hurt in Wk 12's game | 8.9, 4.4, 4.8, 4.8, 4.8, 4.8 | 8.9, 0, 2.6, 5.6, 6.8, 7.7 |
| Christian Watson, WR GB | Out, concussion | hurt in Wk 12's game | 8.2, 8.0, 6.1, 6.1, 6.1, 6.1 | 8.2, 0, 3.9, 7.4, 9.1, 10.2 |
| Malik Washington, WR MIA | Out, knee | hurt in Wk 12's game | 9.3, 4.4, 4.7, 4.7, 4.7, 4.7 | 9.3, 0, 2.2, 5.1, 6.5, 7.5 |
| Brenton Strange, TE JAX | Out, concussion | hurt in Wk 12's game | 11.9, 4.6, 4.6, 4.6, 4.6, 4.6 | 11.9, 0, 3.0, 5.6, 6.7, 7.5 |
| Brock Purdy, QB SF | Out, ankle | fallback (QB) | 0, 10.5, 9.7, 10.1, 9.4, 10.1 | 0, 5.0, 9.6, 13.4, 14.8, 17.4 |
| Deshaun Watson, QB CLE | Out, knee | fallback (QB) | 15.2, 7.1, 7.4, 7.4, 7.6, 7.5 | 15.2, 3.4, 7.3, 9.8, 11.9, 13.0 |
| Woody Marks, RB HOU | none | back in Wk 12 | 9.0, 3.8, 5.6, 7.1, 8.0, 8.4 | 9.0, 8.3, 9.2, 9.2, 9.2, 9.2 |
| Dalton Kincaid, TE BUF | none | back in Wk 12 | 6.3, 6.3, 7.7, 8.2, 8.6, 8.7 | 6.3, 8.9, 9.3, 9.3, 9.3, 9.3 |
| David Montgomery, RB HOU | none | fill-in; Marks is back | 10.4, 8.3, 7.4, 6.4, 6.1, 5.7 | 10.4, 5.1, 5.1, 5.1, 5.3, 5.2 |
| Konata Mumpfield, WR LA | none | fill-in for Nacua (IR, 0 served) | …, 6.4, 6.1 in Wks 16–17 | …, 8.3, 8.0 in Wks 16–17 |

- The free-agent WR replacement level moved 9.53 → 9.83 (returned free agents count in full again); the other positions did not move.
- None of the 24 players in the new state ranks as a target or a stash on the owner's Waivers list.
- Future lineups reads the card: Strange shows 0.0 for Week 13 there (9.1 before). The lineup it would set is the same in all five coming weeks.
- Week 13 view: 11 RB, WR and TE are in the state (the players hurt in Week 12's games; those ruled out for Week 12 have now missed a game and are on the older curves). One is on a reserve list.

**Time added:** none that can be measured. This round: `waivers.build` 5.81 s → 5.86 s, the trades block 12.71 s → 12.64 s (one run each). Against the Phase 2 code the review measured 7.93 s → 7.80 s and 14.82 s → 14.78 s.

### Tried, and what happened

- **The return curve for a reserve list with no game missed:** fitted, better on the chance of being back (z = 8.6), worse on points than 0 (z = −1.5; −2.4 on the report reading). Not used (Test 2).
- **The placement fit** (same-week reserve placements fitted as reserve rows): better on the chance of being back (z = 2.0), worse on points (z = −6.8). Not adopted (Test 3).
- **A body-part level across positions** (status → + position → + body part for all positions → + both), no-game-missed family only: Brier +0.0011 (0.7%, z = 2.5), better in five of six seasons and on 2026 (z = +1.3); concussions move from 74% to 77% said against 83% back. **Not adopted in this job**: the brief fixed the ladder, and its points test has not been run. For the research queue (it is the owner's case: a concussion).
- **Weaker shrinkage for the new family** (40 or 20 pseudo-rows instead of 80): +0.0003 (z = 1.3) and +0.0001 (z = 0.1). Dropped.
- **"Chance he plays game j" instead of "back by game j"** (it prices a second injury after the return): raw MAE 3.02 against 3.19 for the curve and 3.11 for half on the report reading (z = +2.3 against half; with a points-when-back factor, 2.99, z = +4.1). Better on raw points, but it would put absent players on a different scale from the healthy players they are compared with, whose later weeks count in full. Not adopted here; the general fix (every player's later weeks × what a healthy player delivers) belongs in `model.py`.
- **Questionable as an absence:** no (table above).
- **The old IR cells for a new placement:** Brier 0.188 against 0.131 for the placement cells (z = 5.6). Dropped.
- **A full refit on today's download:** not done (Week 12 half published; see "How it is fitted").

### Tests and mutation check

New and changed tests are in `tests/test_returns.py`, `tests/test_waiver_streams.py` and `tests/test_trades.py`.
- First round: 26 rules broken one at a time in a scratch copy; each made at least one test fail.
- Second round (after the review): 28 rules, among them the two the review found unprotected (a reserve-list training row only right after he played; the guard that refuses an old row cache), the first family kept by `--add-families`, the report winning in the training rows, and 0 for a reserve list in a state, in the fallback and in the default curves. 28 of 28 made a test fail; the unbroken copy passes.
- The `tests/test_offline.py` patch handed over with the second round is merged. The offline gate is green: 1,029 tests (2 skipped), and 256 in `test_returns`, `test_waiver_streams`, `test_trades` and `test_offline` with numpy hidden.
- Third round (independent review): the two rules the review found unprotected now have tests that fail when broken: `--add-families` keeps λ (the test's return events move λ on a refit), and the body part from the previous week's report when nothing else names it. Also the coach's-decision rule in the fallback (all four paths) and the stash minimum (30% back by Week 15), which predates this job.

Tests replaced because the rule they held was replaced:
- `test_returns`: "not absent when he played last" (Week 6 of the fixture is now the no-game-missed state).
- `test_waiver_streams`: the tests that held "Out counts half" now hold the measured curves; a reserve list is held at 0 again; the drop test for player "9" (Out, no game missed) expects his own return curve.
- `test_trades`: the same in three tests.

### Open issues

- **A status left over from the game he was hurt in** is read as "out for the next game" (see Decisions). A state of its own was not built: history has only a proxy (340 cases: 21% play the next game, 51% the one after; a Friday Out 0% and 28%). An RB, WR or TE in that case gets 0% for next week; a QB on the fallback gets 24%. Testable once the ledger has a season of Sleeper statuses.
- **The same status is read two ways within a week.** Until the game's stats are published, a Sleeper Out is about this week (next week 24–33%); once they are in, it is about next week (0%). A leftover Out over a bye is read as out for the first game after it.
- **The Out curve is 3 to 10 points slow** for a player still not on a reserve list by game day (Test 3). The truer fit loses on points.
- **Every player's later weeks are counted in full**, though a healthy player delivers 91% falling to 78% of his level. That is why raw points favour any low rule, and why half is level with the curve. With that factor on every rule the curve beats half by 8.9% (z = 4.0). The factor belongs in `model.py`; it was not built here.
- **A reserve-list player counts 0 with no game missed and is on a curve a week later** (1+ games missed: the IR cells after the four-game floor, or the placement cells with 0 served). Those 1+ states have not had the points test that decided the no-game-missed state.
- **A confirmed reserve list counts its four-game floor from games served off the report**, not from the placement. A player on IR for weeks who is back on the report (0 "served") gets four more games of nothing, before and after this change.
- **A confirmed reserve list with 1+ served still reads the off-report cells**, which are too fast for real placements (61% by the fifth game against about 14–24%).
- **QBs and kickers are on the fallback.** For QBs it costs nothing measurable on the chance of being back (table above); a QB already out for weeks restarts the count from this week. Their points test has not been run.
- **QBs and kickers on a reserve list count 0 for the whole season** on the fallback, even after games served (the 0 verdict was measured only for RB, WR and TE with no game missed). A suspension counts 0 through Week 17 whatever its length. Neither has a points test.
- **The chance of being back the page shows is low** for Out players not on a reserve list at game time: the curve says 32/54/70/80% by games 1–4 where 36/62/80/87% happened (Test 3, review reproduced), and the reliability table is low by up to 11 points. A note like "~50% back by Week 15" is likely low. On points the fit as it is still wins.
- **A status left over from the game he was hurt in** (Sleeper Out on Tuesday) was not in the adoption test, which used the Friday report. The proxy says 19–21% play the next game against 0% served. Strange is one; his Waivers call holds either way (about 5.8 on the proxy against Allgeier's 8.27).
- **A reserve-list player who has missed games but served 0 off the report** reads the placement cells (Brier z +0.9 only). It needs the points test before the next round.
- **Standard errors** in the points tests are clustered by player-season, not team-game; the team-season SE is close (0.1166 against 0.1183) and changes no verdict.
- **This week's number** still differs between bids (expected points, 0 when Doubtful) and trades (mean × chance of playing). It predates this job.
- **League odds, Future lineups and Coming weeks** still use their own absence rules (`league_sim.py`: half when Out or Doubtful; `future.py` and `coming.py`: a reserve list out for every week shown). Future lineups reads the card, so Strange shows 0.0 in Week 13 there with no "out" label; the other two don't follow the curve.

## Hurt in the game just played (1 Dec 2026; reworked after review the same day)

**The problem (owner, 1 Dec):** "Strange suffered a concussion. If he can get through the protocol, he can play this week."
The board said the opposite. Strange left Week 12's game with a concussion and Sleeper has listed him Out since.
On the Week 13 board, before any Week 13 report, that left-over "Out" was read as "ruled out of Week 13": 0% for Week 13, then the Out curve (33%, 62%, 74%, 82%).

**What the review changed.** The first version fitted and tested only players whose final report gave a game status (Out, Doubtful, Questionable). nflverse leaves the injury blank when there is no game status, so every player cleared by Friday (on the report for practice only) was dropped: about 2 in 5 of the population, and exactly the case the owner asked about. They are in now (`returns_fit.listings`). Every number below is from the corrected population. The earlier population is kept as a sensitivity row only.

**The answer, in short:**

| Question | Verdict | The number that decides it |
|---|---|---|
| A family of its own for "hurt in the game just played", every injury | **Not served** (fitted, in the file) | Far truer on who plays (Brier z +15.0), worse on rest-of-season points: −10.4%, z −5.0; worse in all six seasons |
| The same, for concussions only | **Adopted, sound-and-not-harmful path** (with a caveat, below) | Later weeks: pooled −0.1% (z −0.13), concussions −0.7% (z −0.13), 2026 −4.2% (z −0.21); chance of being back z +4.9 |
| Who is served, and where that is written | **Superseded the same day**: the fit's table in the parameter file, this week's chance for every injury and position (see "This week's chance", below) | |
| This week's chance from the family (lineup, matchup odds) | **Not adopted** here on points; **superseded the same day**: adopted on calibration (see "This week's chance", below) | Points this week, concussions: −41.7%, z −2.6 |
| This week's chance and words on the card | **Fixed**: they now follow this week's number | Before: 0 points next to "about 1 in 4 play Week 13" and p_back 0.23 |

Code: `scripts/returns.py` (`HURT`, `HURT_SERVED`, `report_pending`, `Returns.pending`, `Returns.hurt_spot`, `Returns.hurt_curve`, `hurt_text`, `about`), `scripts/returns_fit.py` (`listings`, `injury_listings`, `hurt_rows`, `hurt` command, `hurt_slim`, `params --add-families --only-hurt`), `scripts/waivers.py` (`this_week_chance`, `hurt_fallback`, `priced_ros`), `scripts/coming.py` (`hurt_reason`). Numbers: `reports/returns.json` → `hurt_last_game` (headline blocks; the full result is the script's cache, `ret_hurt.json`). Tests: `tests/test_hurt_last_game.py`.

### The state, point-in-time

- **Live board.** He played his team's latest game; Sleeper now says Out or Doubtful for an injury (not a reserve list, not a coach's decision); and the coming game's report has not ruled on his team.
- **"The report has not ruled" is one tested function, `returns.report_pending`.** It has ruled once either:
  - the nflverse report gives any player on his team a game status (Out, Doubtful, Questionable) for that week. Game statuses come only with the final report; a practice-only row does not count; or
  - it is the day before his team's game or later (kickoff − 24 hours). The final report is out by then even if the nflverse file lags, and Sleeper's status carries it.
- **When the report rules, today's rules apply unchanged**: listed Out or Doubtful is the Out or Doubtful curve; Questionable is not an absence; cleared with Sleeper still lagging is read as before.
- Only on live boards (Sleeper's status). Replays and history read the week's final report, as before.
- Both views of the week: the Week 13 board after Week 12 is in (Strange: his next game is this week's), and the Week 12 board after his game (`Returns.played_now`: his next game is next week's). A QB or kicker who played on Thursday reads next week's report (`hurt_spot(played_now=True)`, tested).

### Who it is fitted on (history can't see Sleeper's Monday status)

Every row is a player on week W's injury report with an injury: a game status **or a practice listing only** (body part from `practice_primary_injury`). Stand-ins, 2020–26 (QB, RB, WR, TE):

| Stand-in | Rows | Final report later said: Out / Doubtful / Questionable / practice only | Played the next game | Back by the one after | 2nd | 3rd |
|---|---|---|---|---|---|---|
| **Left his last game early (under 3/4 of his usual snaps)** (chosen) | 1,259 | 33% / 4% / 24% / 39% | 46% | 67% | 78% | 86% |
| A new injury on the report (any snaps) | 4,438 | 19% / 3% / 29% / 48% | 64% | 79% | 86% | 91% |
| Either | 4,731 | 19% / 3% / 29% / 49% | 65% | 79% | 86% | 91% |
| Sensitivity only: left early with a game status (the population before the review) | 769 | 54% / 6% / 40% / 0% | 22% | 53% | 70% | 81% |
| For reference: Out on the Friday report | 970 | | 0% | 28% | 50% | 67% |

- **Chosen: left early.** Sleeper marks a player Out straight after a game when he was ruled out during it.
- **How the answer moves:** for every injury, the next-game chance is 46% (left early) or 64% (new listing), and the chosen fit tested on the new-listing rows says 46% where 64% happened. For **concussions it does not move**: 33% / 68% left early (143 rows), 32% / 68% new listing (284 rows). That matches the chief of staff's count (237 cases, 32% / 67%). A concussion means the protocol, and the protocol is what Sleeper's Out after the game means, so for concussions the stand-in and the live state are the same thing. For other injuries a Sleeper Out on Monday is a selection history cannot see.
- **The week's final status is never an input** to the fit or the board; being on the report at all is the one input from after Monday. The sensitivity row selects on the final status and is never fitted for the board.

By body part and position (the chosen stand-in, raw):

| Group | Rows | Played the next game | Back by the one after | 2nd | 3rd |
|---|---|---|---|---|---|
| Concussion | 143 | 33% | 68% | 84% | 91% |
| Hamstring | 126 | 29% | 54% | 72% | 88% |
| Knee | 177 | 44% | 60% | 70% | 77% |
| Ankle | 197 | 45% | 66% | 74% | 82% |
| Soft tissue | 166 | 47% | 68% | 81% | 88% |
| Trunk | 120 | 49% | 72% | 79% | 88% |
| Foot | 85 | 55% | 69% | 76% | 79% |
| Upper body | 178 | 57% | 74% | 85% | 90% |
| Illness | 52 | 71% | 89% | 96% | 98% |
| QB | 102 | 26% | 46% | 62% | 74% |
| RB | 351 | 49% | 68% | 80% | 85% |
| WR | 551 | 48% | 70% | 80% | 88% |
| TE | 255 | 46% | 69% | 80% | 87% |

Concussions by position: QB 18 rows (33% next game), RB 23 (39%), WR 67 (33%), TE 35 (29%).

### How it is fitted

- Its own family, `*H` (`returns.ROOT_HURT`): Hurt|0 → + position → + body part, 80 pseudo-rows a level, as every family. 42 cells.
- **Every older cell is byte for byte what it was**: all 498 cells and λ (`returns_fit.py params --add-families --only-hurt`; checked: 498 of 498 identical, λ identical).
- **The current season weighs heavily in a small family.** The data policy gives 2026 half the weight; 2026 has 7 left-early concussions, 6 of whom played the next game. So the served concussion curve says about 1 in 2 for the next game (TE: 50%, 68%, 80%, 88%) where 2020–26 together say 1 in 3 (33%, 68%, 84%, 91%). From the game after on the two agree. Tested as fitted (rolling origin uses the same policy).
- Tried and dropped: body part before position in this family's ladder. It did not pull the concussion cell toward 1 in 3 (the season weight does that, not the ladder), and it made the QB curve worse (QB said 81% back over all games, 70% happened). Brier the same either way (0.1154 vs 0.1152).

### Test 1: is he back? (rolling origin by season, 2021–26; SE clustered by team-game)

1,068 spells, 8,726 labels (games 0–8; game 0 is the game the left-over status is about).

| Game | Rows | Back | Family says | Brier: family | Today (0%, then the Out curve) | Back for every game | z vs today |
|---|---|---|---|---|---|---|---|
| 0 (next game) | 1,068 | 46% | 46% | **0.246** | 0.463 | 0.538 | +15.4 |
| 1 | 1,026 | 68% | 68% | **0.217** | 0.359 | 0.325 | +12.9 |
| 2 | 997 | 78% | 78% | **0.169** | 0.242 | 0.217 | +10.0 |
| 3 | 970 | 86% | 86% | **0.117** | 0.150 | 0.136 | +8.3 |
| 4 | 954 | 91% | 91% | **0.084** | 0.099 | 0.092 | +6.6 |
| 5–8 | 3,711 | 94–98% | 94–97% | **0.025–0.059** | 0.027–0.066 | 0.025–0.063 | +3.7 to +4.8 |
| **All** | 8,726 | 83% | 83% | **0.115** | 0.174 | 0.173 | **+15.0** (log loss z +22.0) |

- Against itself (control): 0.0000. Against the pooled cell alone (what a QB or kicker with no position cell gets): +0.0008, z +2.3.
- Seasons, z against today: 2021 +5.3, 2022 +6.2, 2023 +7.2, 2024 +7.3, 2025 +7.0, 2026 +3.5.
- Position, z: QB +0.8, RB +8.4, WR +11.0, TE +7.1. Body part, z: illness +15.0, upper body +9.5, soft tissue +5.3, ankle +5.2, trunk +5.1, **concussion +4.9**, knee +3.2, foot +3.1, hamstring +2.7.
- Reliability, tenths (said / happened): 44/45, 62/62, 74/75, 82/82, 88/89, 91/92, 94/94, 96/96, 97/96, 98/97.
- QB is the weak spot: said 81% back over all games, 70% happened.

### Test 2: rest-of-season points (the unit a rule is adopted on)

RB, WR and TE in the stand-in state at week W (859 player-weeks; 782 with a later game). Each rule's number is the volume model's level for each game × the rule's share (the harness of the no-game-missed job; see open issues).

| Unit | Rows | Level | Scored | Family | Today | Every game in full | Family vs today | z |
|---|---|---|---|---|---|---|---|---|
| **Later weeks (W+1 to 17)** | 782 | 8.69 | 5.48 | 3.81 (bias +1.74) | **3.45** (−0.08) | 4.55 (+3.20) | **−10.4%** | **−5.0** |
| This week (W) | 859 | 8.71 | 3.40 | 4.14 | **3.40** (0) | 6.74 | −21.8% | −4.8 |
| As the card publishes (W at the matrix's 0, later weeks by the rule) | 859 | 8.71 | 4.96 | 3.28 | **3.22** | 3.60 | −2.1% | −1.3 |

Later weeks, family against today, by season (z): 2021 −4.5, 2022 −0.4, 2023 −1.1, 2024 −3.4, 2025 −1.6, 2026 −1.7. By position: RB −3.2, WR −2.3, TE −3.9.

By body part (later weeks):

| Body part | Rows | Family | Today | Gain | z |
|---|---|---|---|---|---|
| **Concussion** | 87 | 3.52 | 3.49 | −0.7% | **−0.13** |
| Trunk | 81 | 3.35 | 3.67 | +8.9% | +1.2 |
| Illness | 24 | 2.36 | 2.07 | −13.9% | −0.8 |
| Soft tissue | 108 | 3.47 | 3.15 | −10.1% | −1.7 |
| Upper body | 96 | 3.59 | 3.24 | −10.6% | −1.7 |
| Hamstring | 86 | 4.80 | 4.36 | −10.1% | −1.9 |
| Foot | 44 | 4.41 | 3.73 | −18.2% | −2.2 |
| Ankle | 130 | 3.86 | 3.29 | −17.3% | −2.9 |
| Knee | 115 | 4.10 | 3.32 | −23.8% | −4.1 |

Under the other stand-ins (later weeks, every injury): new listing −6.3% (z −4.6), either −7.3% (z −5.5), the sensitivity row −10.4% (z −5.6). As the card publishes: new listing **+4.9% (z +5.0)**, either +4.3% (z +4.6), left early −2.1% (z −1.3).

**Plainly.**
- The family is right about who plays, by a wide margin. On points it loses for most injuries, because these players score well under the volume model's level when they are back (scored 5.5 against a level of 8.7). Today's slower curve undercounts their availability, and that happens to offset the level being too high. The same tilt decided the reserve-list verdict above.
- A concussion is the exception: the protocol is pass or fail, and a cleared player has no lingering deficit. For concussions the family is level on points and better on the chance.
- This week: absolute error rewards 0 for anyone whose chance of playing is about one half or less, and the level is too high on top.

### The change as served: concussions only

Against today's reading, the family for concussions and today's reading for every other injury (the no-change control scores exactly 0):

| Unit | Rows | Today | Served | Gain | z |
|---|---|---|---|---|---|
| Later weeks, every row in the state (pooled) | 782 | 3.449 | 3.451 | −0.1% | −0.13 |
| Later weeks, concussions (targeted) | 87 | 3.494 | 3.517 | −0.7% | −0.13 |
| As the card publishes, pooled | 859 | 3.215 | 3.203 | +0.4% | +0.79 |
| As the card publishes, concussions | 94 | 3.028 | 2.922 | +3.5% | +0.79 |
| This week from the family, concussions | 94 | 2.459 | 3.485 | −41.7% | −2.55 |

| Season (concussions) | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Later weeks: rows | 14 | 22 | 17 | 16 | 12 | 6 |
| Later weeks: gain (z) | −1.7% (−0.1) | −10.9% (−0.9) | −8.0% (−0.8) | +6.0% (+0.6) | +19.9% (+1.9) | −4.2% (−0.2) |
| As the card publishes: gain (z) | +2.2% (+0.2) | −6.8% (−0.6) | −5.9% (−0.6) | +4.0% (+0.4) | +18.6% (+2.1) | +13.8% (+1.4) |

By position (concussions, later weeks): RB 13 rows −27.7% (z −1.5), WR 49 +4.8% (z +0.8), TE 25 −1.4% (z −0.1).

Under the other stand-ins (concussions, later weeks): new listing −9.9% on 168 rows (z −2.1), 2026 z −0.1; as the card publishes −1.8% (z −0.5), 2026 z +1.2. The sensitivity row: +0.2% (z +0.05).

### Adoption

| Change | Pooled | 2026 | Targeted rows | Seasons level or better | Verdict |
|---|---|---|---|---|---|
| Family for every injury | −10.4%, z −5.0 | z −1.7 | (all) | 0 of 6 | **Not adopted** (fails both paths) |
| **Family for concussions only** | −0.1%, z −0.13 | −4.2%, z −0.21 (6 rows) | −0.7%, z −0.13 | 2 of 6 (card unit: 3 of 6) | **Adopted, sound-and-not-harmful path**: pooled, 2026 and targeted z all ≥ −1; chance of being back z +4.9 |
| This week's chance from the family | −3.3%, z −2.5 | | concussions −41.7%, z −2.6 | 2 of 6 | **Not adopted** |

**Caveats, stated plainly.**
- The concussion split was first seen in the body-part table, so it is a split chosen after looking. Two things support it that are not points: the protocol is pass or fail, and concussions are the one injury where the two stand-ins agree (33% vs 32% next game; every injury together moves 46% → 64%), so the fit is about the live state there and not about a proxy.
- On points it is "level", not a win, and on the broader stand-in it fails the later-weeks test (z −2.1) while passing as the card publishes (z −0.5).
- It is one entry to undo: the later-weeks set in the parameter file (`hurt_served.later.body`, read by `returns.HurtServed`; `returns.HURT_SERVED` is the set of a file without the table).

### Where it is served (once, everywhere the absence rule is read)

- **RB, WR, TE:** `Returns.state` builds the HURT state; `waivers.priced_ros` (the one place a card is priced) counts each week from his next game by the family's curve. His card, his value as a drop, bids, free-agent targets and trade weeks all read that priced card.
- **QB, K, no id match:** the fallback by status reads the same family (`waivers.hurt_fallback` → `Returns.hurt_curve`). A QB, a kicker and a receiver in the same spot are read the same way.
- **This week** stays our mean × his chance of playing from the matrix (`matrix.merge_live_report`): 0 for a left-over Out. Nothing in `features.py` or `matrix.py` changed, so no training row moves. *(Superseded later on 1 Dec: this week's chance is now the family's game 0, from one live-only hook, `matrix.hurt_this_week`; see "This week's chance for a player hurt in the game just played".)*
- **This week's chance and words follow this week's number (review fix).** When his next game is this week's, `p_back` for this week is the matrix's chance (`waivers.this_week_chance`), not the curve's, and the reason text gives no other chance for it: "Hurt in Week 12's game (concussion), not yet on the week's injury report: Week 13 counts him as Out until that report rules on him; about 2 in 3 are back by Week 14". Coming weeks' first column: "Hurt in Week 12's game (concussion): counts as Out until the week's injury report rules". When his next game is next week's (he has played this week's), the text keeps "about 1 in 2 play Week 14, 2 in 3 are back by Week 15". The owner's premise is met by the hand-over: once the report clears him, today's rules apply and the matrix prices him.
- Future lineups and Coming weeks say nothing for a week at even odds or better (`coming.P_BACK_AVAILABLE`, unchanged).

### Live check (cached data of 1 Dec, network blocked, clock frozen at 1 Dec 18:00 UTC, owner's board, Week 13)

The earlier cache snapshot was gone, so all three builds ran on one fresh copy of today's cache: main (before), the first version (8f6a109) and this one.

Players in the state today (played Week 12, Out on Sleeper, no Week 13 report yet): nine. Three are concussions and get the family: **Brenton Strange** (TE, mine), Christian Watson (WR, team 10), Derius Davis (WR, free agent, on no list). The six others (Loveland knee, Malik Washington knee, Goedert shoulder, Luke McCaffrey neck, Royals ankle, Deshaun Watson knee) keep today's reading.

Strange in numbers:

| | Before (main) | First version | Now |
|---|---|---|---|
| This week (Week 13) | 0.0 (chance 0%) | 0.0, but "about 1 in 4 play Week 13" and p_back 0.23 | 0.0, chance 0%, "Week 13 counts him as Out until that report rules on him" |
| Weeks 13–17 | 0.0, 3.1, 5.8, 6.9, 7.6 | 0.0, 4.8, 6.6, 7.6, 8.2 | 0.0, 6.5, 7.5, 8.2, 8.4 |
| Chance back by Weeks 13–17 | 0, 33, 62, 74, 82% | 23, 51, 71, 82, 88% | 0, 68, 80, 88, 91% |
| Rest of season, a week (card and drop) | 5.16 | 5.91 | 6.56 |
| In full | 9.1 | 9.1 | 9.1 |
| Future lineups, Week 14 | 3.1, "Out: back about 33% by Week 14" | | 6.5, no out label |

Christian Watson's trade-chart value: 6.6 → 11.5 (7.4 → 9.7 points a week). No other chart value moved by more than 0.2.

**The owner's Waivers call is unchanged: "Claim Allgeier for $1, drop Strange".** The gain over Strange falls from +3.2 to +1.8 a week (+2.4 in the first version); the stakes verdict stays "worth it now" (it is carried by this week, +0.7 points, where Strange counts 0). Every top target still pairs with Strange (Gainwell +5.0 → +3.6, Hill +4.0 → +2.3). The lineup, the matchup odds (49.2%), Future lineups' lineups and Coming weeks' verdicts are the same.

**Build time:** 115.6 s (main), 117.2 s (first version), 116.0 s (now): owner's board, fast build, one run each.

### Tried, and what happened

- **The family for every injury:** truer on the chance (z +15.0), worse on points (z −5.0). Fitted and kept in the file; served for concussions only.
- **This week's chance from the family:** worse on points (concussions z −2.6). The matrix's number stays, and the card's chance and words for this week now follow it.
- **The "new listing" and "either" stand-ins:** worse on later-weeks points (z −4.6, −5.5) but better as the card publishes (z +5.0, +4.6). Not chosen: their population is mostly players never ruled out (48% practice only).
- **Body part before position in the ladder:** no better (above).

### Tests and mutation check

- `tests/test_hurt_last_game.py` (38 tests). New since the review: a practice-only listing is a row (and a "rest" listing is not); the 3/4 snap cut at its boundary (0.375 of 0.5 is not leaving early, 0.37 is); neither left early nor a new listing is no row; a player who missed the previous game is no row; a QB or kicker who played this week's game reads next week's report (`hurt_spot(played_now=True)`); this week's chance and words follow this week's number (the matrix's chance when known, 0 for a 0, the status word), on the fixture board too; without a this-week number the curve's game 0 counts and the words say so; Coming weeks' this-week column; `about`.
- Mutation check: 29 rules broken one at a time in a scratch copy (the 17 the reviewer ran plus 12 for the new rules). 26 made a test fail. The 3 that survive are the ones the review called harmless: the `bool(live)` guard on pending (a replay has no live statuses), the status guard in `absent_ros` (`hurt_fallback` checks it first), and `share(0)` against `absent_share(status, 0)` for a QB or kicker's game 0, whose value and chance this week are overwritten by the matrix's.
- Offline gate plus `tests.test_hurt_last_game`: 1,101 tests pass (2 skipped). With numpy hidden, `test_returns`, `test_hurt_last_game`, `test_cards_absence`, `test_waiver_streams` and `test_future`: 168 pass.

### Open issues

- **The stand-in, not the state.** History has no Sleeper status from the Monday after a game. The ledger now records Sleeper's statuses with their time; after a season, refit on "Sleeper Out after his game" itself, and retest every injury, not only concussions.
- **The level is too high for every returning player** (bias +1.7 with the true curve). The general fix is the healthy-delivery factor in `model.py` (open since the first round); with it, the family would likely win for every injury.
- **The points test prices each week with the volume model** (`ctx.skill_week`), not the own-model weeks the board publishes (`skill_ros_live`). Same harness as the no-game-missed job.
- **Small family, current-season weight:** 7 concussions in 2026 move the next-game number from 1 in 3 to 1 in 2. A minimum effective count before a season's share applies would fix it; it is the data policy for every family, so it is not changed here.
- **This week's number for a hurt player is 0, and the matchup odds count him as out.** On points that is right; for sums (matchup odds, league odds) the mean (about 1 in 2 × his level) would be the consistent number. That belongs to `matrix.merge_live_report` / `features.PlayProbability` and the sums in `sim.py` / `league_sim.py`.
- **A clock flip with no news.** From kickoff − 24 h the state ends. If the nflverse file lags and Sleeper's left-over Out still stands then, the card drops from the hurt curve to the Out curve with nothing new reported. For a Thursday game, a real Friday-style Out can read as hurt for about 4 hours with a lagging file.
- **A team whose final report lists nobody with a game status** counts as never ruled until kickoff − 24 h. Rare.
- **Bye week next.** The pending check reads his team's next game's report, so a player whose team is on bye stays in the state through the bye week; the curve counts games, not weeks.
- **QB calibration** in this family is weak (z +0.8 against today). QBs are served only for concussions.

## This week's chance for a player hurt in the game just played: every injury, every position (1 Dec 2026)

**The problem, stated generally.** A status left over from the game a player was hurt in is not a ruling. He played his team's latest game, Sleeper has said Out or Doubtful since, and the coming game's report has not ruled (`returns.report_pending`). The board read that as "0% this week" for everyone. In 1,068 past cases 46% of them played that next game.

**What was wrong with the first fix.** The owner's example was a tight end with a concussion, and the fix was drawn around concussions: one constant in code (`returns.HURT_SERVED`), this week's chance for concussions only. The owner, 1 Dec: "the examples I give should be used to fix underlying issues and not zone in on a singular player". The error is the same for a knee, a shoulder or a hamstring, and for a back, a receiver or a quarterback.

**What it is now.**

| Question | Answer | The number that decides it |
|---|---|---|
| This week's chance from the family, every injury | **Adopted, on calibration (2-SE path)** | Brier 0.463 → 0.246, z +15.4; better in all six seasons; 2026 z +4.8 |
| Each injury group and each position | **All served**: ten injury groups, QB, RB, WR, TE | Every group beats today's 0 on its own rows (table below); the weakest is QB, z +1.4 |
| Kickers | **Not served** | The family is not fitted on kickers: no rows, no verdict |
| Later weeks for the injuries beyond concussions | **Unchanged: today's Out curve**, joined so the chance of being back never falls | The join costs −0.5% on later-weeks points (z −0.9); tight ends −4.0% (z −3.6) |
| Who decides who is served | **The fit's table in `data/returns_params.json`**, not a list in code | `returns_fit.py hurt-served` writes each verdict with its numbers; a test holds every verdict to its rule |

Code: `scripts/returns.py` (`HurtServed`, `hurt_served_curve`, `week_only_curve`, `Returns.this_week_hurt`, `Returns.hurt_curve`, `hurt_text`, `body_words`), `scripts/returns_fit.py` (`hurt_now`, `week_verdict`, `later_verdict`, `hurt_served_table`, `write_hurt_served`, `hurt_by_week`), `scripts/matrix.py` (`hurt_this_week`, the one live hook), `scripts/waivers.py` (`hurt_fallback`, `unhooked_week`, `priced_ros`), `scripts/coming.py` (`hurt_reason`, `odds_words`, `is_chance`), `scripts/future.py` (the missing-player reason). Numbers: `reports/returns.json` → `hurt_this_week`. Tests: `tests/test_hurt_this_week.py`, `tests/test_hurt_last_game.py`, `tests/test_cards_absence.py`.

### Why the chance is graded as a probability

The first verdict scored this week's chance as a points forecast under absolute error. Under absolute error the best number for anyone whose chance is under a half is 0, whatever the chance: that is how a median works. But the project treats the chance of playing as a probability: learned from 2020+ reports, shown on the card, and multiplied by the value if he plays (CLAUDE.md, "Value"). A Questionable player at 60% is not shown as 0. So the chance is adopted if it is better calibrated than today's 0. His later weeks are a rest-of-season points value, so they stay on the points rule.

### The test (game 0 only; rolling origin by season, 2021–26; SE clustered by team-game)

The stand-in is the one the family is fitted on: he left his last game early and is on the next report, practice-only listings included. "Today" is 0. The no-change control scores exactly 0 in every row of the table. Command: `returns_fit.py hurt-now` (no refit).

| Group | Rows | Played | Family says | Brier: today | Brier: family | z | Seasons better | 2026 z | Served |
|---|---|---|---|---|---|---|---|---|---|
| **Every injury** | 1,068 | 46% | 46% | 0.463 | **0.246** | +15.4 | 6 of 6 | +4.8 | yes |
| Ankle | 166 | 46% | 46% | 0.458 | 0.251 | +5.8 | 6 of 6 | +1.6 | yes |
| Concussion | 125 | 33% | 42% | 0.328 | 0.231 | +2.7 | 5 of 6 | +4.5 | yes |
| Foot | 59 | 54% | 47% | 0.542 | 0.258 | +4.5 | 6 of 6 | +0.8 | yes |
| Hamstring | 101 | 33% | 43% | 0.327 | 0.234 | +2.3 | 6 of 6 | +0.2 | yes |
| Illness | 40 | 72% | 48% | 0.725 | 0.261 | +6.8 | 5 of 5 | none in 2026 | yes |
| Knee | 159 | 43% | 46% | 0.434 | 0.248 | +5.1 | 6 of 6 | +1.4 | yes |
| Soft tissue | 138 | 45% | 47% | 0.449 | 0.247 | +5.1 | 6 of 6 | +1.5 | yes |
| Trunk (back, neck, ribs, chest) | 108 | 48% | 47% | 0.481 | 0.244 | +5.3 | 6 of 6 | +4.5 | yes |
| Upper body | 157 | 57% | 47% | 0.567 | 0.247 | +8.3 | 6 of 6 | +2.0 | yes |
| Other (15 rows: too few) | 15 | 73% | 46% | 0.733 | 0.268 | +4.2 | | | yes, by every injury's verdict |
| QB | 90 | 27% | 40% | 0.267 | 0.216 | +1.4 | 4 of 6 | −0.2 | yes |
| RB | 293 | 50% | 46% | 0.498 | 0.248 | +9.2 | 6 of 6 | +2.9 | yes |
| WR | 472 | 48% | 46% | 0.477 | 0.249 | +10.5 | 6 of 6 | +2.7 | yes |
| TE | 213 | 46% | 46% | 0.465 | 0.249 | +6.8 | 6 of 6 | +3.0 | yes |

Log loss agrees everywhere (z +4.0 for QB up to +24.4 for every injury). Position × injury cells with 30+ rows (15 of them): all better, z +1.7 (WR concussion) to +5.7 (WR upper body).

**The rule (`returns_fit.week_verdict`).** A group is served when the family's Brier score is lower than today's on the group's own rows and it is not worse on the season under way (z ≥ −1). A group under 30 rows takes every injury's verdict. A player reads the family when his injury group and his position both pass. An injury Sleeper doesn't name takes every injury's verdict. A position with no rows (a kicker) is not served.

Reliability by tenths of the chance said (every injury): said 38% → 35% played (97 rows); said 46% → 47% (836); said 52% → 50% (135).

**What the table also says, plainly.**
- **The family barely tells injuries apart.** It says 42% to 48% for every group, where 33% (concussion, hamstring) to 57% (upper body) and 72% (illness) played. Each level is pulled toward the one above by 80 pseudo-rows, and one injury group at one position has 30 to 60 rows. So a knee and a concussion get nearly the same number: about 1 in 2. It is far better than 0 for all of them, and it is not yet a number by injury.
- **Quarterbacks run high:** 40% said, 27% played; in the 40–50% tenth, 42% said and 19% played (42 rows). Still better than 0 (0.216 against 0.267), worse in 2025 (z −2.6) and level in 2026 (z −0.2). A quarterback's chance is also capped by his starter certainty.
- **Concussions run high by about 9 points** (42% said, 33% played).

**The served cells are fitted in season; the test above leaves the season's own rows out.** Checked: refitted before every week with the season under way at its data-policy weight (`hurt_by_week`), Brier 0.2475 against 0.2459 for the by-season fit (z −0.9: level) and 0.463 for today (z +15.7). Reliability of that fit: said 15% → 13% (8 rows), 27% → 39% (26), 38% → 41% (181), 45% → 47% (697), 52% → 54% (155).

**If the stand-in is wrong.** History has no Sleeper status from the Monday after a game, so the fit uses "left his last game early and is on the next report".

| Tested on | Rows | Played | Brier: today | Brier: family | z | Log-loss z |
|---|---|---|---|---|---|---|
| The chosen stand-in | 1,068 | 46% | 0.463 | 0.246 | +15.4 | +24.4 |
| Any new injury on the report (the broadest) | 3,797 | 64% | 0.643 | 0.261 | +55.0 | +73.2 |
| Left early AND the final report then gave a game status (the hardest case) | 656 | 23% | 0.227 | 0.226 | +0.1 | +8.6 |

The last row keeps only players the final report went on to list, so it selects on the outcome: no board can see that population on a Monday. It is the floor. There the family is level with 0 on Brier and better on log loss; by group it is behind for hamstrings (z −1.5), QBs (−1.2), ankles (−1.1) and tight ends (−1.0), and ahead for illness (+2.8). The live state lies between the first row and the last. Refit on the ledger's recorded Sleeper statuses after a season (open issue).

**The points view, for the record** (this week alone, absolute error): every injury −21.8% (z −4.8); concussion −41.7%, hamstring −72.8%, knee −39.8%, ankle −32.7%; illness +38.8% (72% play), trunk +3.9%, upper body −0.8%. This is the median rule again, not a calibration result: it favours 0 wherever fewer than half play.

### Later weeks: unchanged for now, and kept coherent

On main the later weeks of every injury but concussions keep the Out curve, because the family loses on rest-of-season points (−10.4%, z −5.0: returners score under their level). Another job is fitting that delivery factor. Until it lands, later weeks stay as they are.

**The later-weeks rule (`returns_fit.later_verdict`), for when the points test is rerun.** A group passes when the family is not worse than today's curve on later-weeks points (z ≥ −1), nor on the season under way (z ≥ −1), with 30+ rows. Today:

| Injury | Rows | Today | Family | Gain | z | 2026 z | Passes | Served later |
|---|---|---|---|---|---|---|---|---|
| Concussion | 87 | 3.49 | 3.52 | −0.7% | −0.13 | −0.2 | yes | **yes** |
| Trunk | 81 | 3.67 | 3.35 | +8.9% | +1.22 | −0.1 | yes | no (held, see below) |
| Illness | 24 | 2.07 | 2.36 | −13.9% | −0.83 | | too few rows | no |
| Soft tissue | 108 | 3.15 | 3.47 | −10.1% | −1.69 | −0.7 | no | no |
| Upper body | 96 | 3.24 | 3.59 | −10.6% | −1.71 | −0.5 | no | no |
| Hamstring | 86 | 4.36 | 4.80 | −10.1% | −1.87 | +0.5 | no | no |
| Foot | 44 | 3.73 | 4.41 | −18.2% | −2.18 | −1.1 | no | no |
| Ankle | 130 | 3.29 | 3.86 | −17.3% | −2.92 | −2.0 | no | no |
| Knee | 115 | 3.32 | 4.10 | −23.8% | −4.13 | −1.2 | no | no |

- **Trunk passes the rule today and is not served.** The brief for this job keeps later weeks as they are until the delivery factor lands and the test is rerun. It is one of nine groups, picked out after looking, with no mechanism of its own. The table says it; serving it is one command (`returns_fit.py hurt-served --later-by-rule`) and no code change. Left to the chief of staff.
- **Widening is a data change.** `returns.HurtServed` reads `hurt_served.later.body` from the parameter file. `returns.HURT_SERVED` is only the set a file without the table serves (a file written before 1 Dec: concussions for later weeks, nobody this week, exactly as main).

**The join (`returns.week_only_curve`).** A player served for this week only has this week's chance from the family and later weeks from today's curve. Unjoined, a knee would read 46% to play this week and 24% to be back by next week: a chance of being back that falls. So every later game counts the higher of this week's chance and today's curve. Only the games where today's curve is still under this week's chance move (the next game, as a rule). From there on it is today's curve, unchanged. A quarterback whose chance the matrix capped is joined at the capped chance, so his later weeks move no more than they must.

What the join costs on later-weeks points (the rows it touches: every injury but concussions):

| | Rows | Before | After | Gain | z | 2026 z |
|---|---|---|---|---|---|---|
| Every row in the state (pooled) | 782 | 3.451 | 3.470 | −0.5% | −0.87 | +0.43 |
| The rows it touches | 695 | 3.443 | 3.464 | −0.6% | −0.87 | +0.43 |
| RB | 219 | 3.875 | 3.871 | +0.1% | +0.06 | +0.86 |
| WR | 334 | 3.709 | 3.718 | −0.2% | −0.28 | +0.17 |
| **TE** | 142 | 2.150 | 2.236 | **−4.0%** | **−3.62** | −1.86 |

By season (z): 2021 −3.1, 2022 +0.9, 2023 +0.8, 2024 −2.2, 2025 +0.8, 2026 +0.4. By injury: trunk +6.2% (z +2.4), illness +4.3%, upper body −0.2%, hamstring −0.6%, ankle −1.7%, soft tissue −2.0%, foot −2.6%, knee −3.7% (z −1.8).

- It is within the not-harmful bar pooled, on 2026 and on the rows it touches (z ≥ −1 each). It is not a modelling claim: it is the least that keeps one card from contradicting itself.
- **Tight ends pay for it** (−0.09 points a week, z −3.6). Their level is the most over-stated when they return. The delivery factor should remove this; it is an open issue until then.
- Tried and dropped: joining the two by total probability (he plays this week, or he is ruled out and follows the Out curve). That is the family in all but name and loses as it does: −8.5%, z −4.5.

### Where it is served (one hook, live only)

- **`matrix.hurt_this_week`**, called once at the end of `matrix.week_rows`, only when `live` and Sleeper's statuses are given. A row whose status is Out or Doubtful gets `p_play` = `returns.Returns.this_week_hurt` and `p_basis` = "hurt". That function reads the state his later weeks read: an RB, WR or TE by `Returns.state`, anyone else by the fallback (`hurt_curve`). It applies only when his team's first game after his last one is this week's.
- **His status stays Out.** `model._available` keeps any Out or Doubtful player out of the suggested lineup, the auto-subs and the late swaps, whatever his chance (see open issues: what that does to a slot nobody else can fill).
- **A quarterback keeps his starter certainty as a cap.**
- **It runs after `own_model.add_fields`**, so teammates' inputs do not move.
- **Everything else follows the one number:** his card's chance and projection, the range, `ros.p_back` and this week's value, his value as a drop and in trades, the matchup and league odds, Coming weeks' first column.
- **One place only.** A card our model has no number for this week (no matrix row) was never hooked. Its week is today's reading (`waivers.unhooked_week`: 0 for an Out) and the words say "counts him as Out until that report rules", as the lineup and bids count him.
- **The words.** Served this week and later (a concussion): "Hurt in Week 12's game (concussion), not yet on the week's injury report: about 1 in 2 play Week 13, 2 in 3 are back by Week 14". Served this week only: "Hurt in Week 12's game (knee), not yet on the week's injury report: about 1 in 2 play Week 13. Later weeks are counted cautiously until that report rules (1 in 2 back by Week 14)". The injury is named as the source names it ("chest", "shoulder", "knee - MCL").
- **Coming weeks and Future lineups count him missing while his chance is under a half** (the line as it stands, `coming.P_BACK_AVAILABLE`), and say which side of it he is on: a chance under a half that rounds to "1 in 2" reads "just under 1 in 2" (`coming.odds_words`). Future lineups says "can't play" only of a certainty (a bye, IR, ruled out); a reason that states a chance reads "is likelier out than in" (`coming.is_chance`). That holds for any Out player on a return curve, not only this state.
- **The hand-over is unchanged.** Once the week's report lists or clears him, or it is the day before his game, the state ends and the report's chance stands.

### No training row moves; a replay is unchanged

Cached data, network blocked, clock frozen at 1 Dec 18:00 UTC, main and this branch on the same cache copy.

| Check | Result |
|---|---|
| `matrix.week_rows` for 12 finished weeks (2026 Weeks 12, 11, 10, 6, 2; 2025 Weeks 17, 14, 5; 2024 Week 9; 2023 Week 12; 2022 Week 7; 2021 Week 3: 5,850 rows) | **Byte-identical** (SHA-256 of every week) |
| Week 13's rows with `live` off (what a replay reads) | Byte-identical (516 rows) |
| Week 13's live rows | 11 of 516 differ, in `p_play` and `p_basis` only |
| `matrix.live` for Week 13 | Importance, design choice and row counts identical. Of 509 values the same 11 differ, in `p_play`, `value` and `p_basis` only; every other player's value, intercept and factor table is the same, so the fitted weights are |
| `data/returns_params.json` | The old file, then the table: all 498 + 42 cells, λ and the fitted block are byte for byte what they were |
| Owner's board, `--replay 12` | Identical (5,270 values) |
| Two builds of main, cold and warm cache, all 12 boards | Identical |

Both row runs used `PYTHONHASHSEED=0`. Without it, main's own rows differ from run to run in two QB inputs (`qb_ps`, `qb_av`): `qb_avail` breaks ties by set order. That is on main and is not this change (open issue).

### Live check (cached data of 1 Dec, network blocked, clock frozen at 1 Dec 18:00 UTC, Week 13, all 12 boards)

Eleven players are in the state today (played Week 12, Out on Sleeper, no Week 13 report yet). Before = main.

| Player | Team (roster) | Injury | Chance this week | This week on the card | Chance back, Weeks 13–17 (after) | A week, rest of season |
|---|---|---|---|---|---|---|
| **Brenton Strange** (TE) | 11, bench (owner) | concussion | 0% → **50%** | 0 → 3.8 (7.6 if he plays) | 50, 68, 80, 88, 91% | 6.56 → 7.26 |
| Christian Watson (WR) | 5, set at WR | concussion | 0% → **48%** | 0 → 6.8 (13.9) | 48, 70, 80, 88, 92% | 10.47 → 11.65 |
| Colston Loveland (TE) | 1, set at TE | knee | 0% → **46%** | 0 → 4.7 (10.1) | 46, 46, 55, 68, 79% (was 0, 24, 55, 68, 79) | 5.33 → 6.51 |
| Malik Washington (WR) | 8, set at WR | knee | 0% → **46%** | 0 → 3.2 (6.9) | 46, 46, 54, 69, 80% (was 0, 23, …) | 4.45 → 5.30 |
| Dallas Goedert (TE) | 9, bench | shoulder | 0% → **49%** | 0 → 3.5 (7.0) | 49, 49, 59, 72, 81% (was 0, 28, …) | 4.77 → 5.74 |
| Deshaun Watson (QB) | 6, set at QB | knee | 0% → **22%** (capped: starter certainty) | 0 → 0.3 (1.3) | 22, 24, 50, 66, 79% (was 0, 24, …) | 7.24 → 7.29 |
| Tyler Higbee (TE) | free agent | chest | 0% → 48% | 0 → 2.8 | | 4.07 → 4.92 |
| Zonovan Knight (RB) | free agent | back | 0% → 54% | 0 → 3.1 | | → 3.51 |
| Luke McCaffrey (WR) | free agent | neck | 0% → 51% | 0 → 2.0 | | |
| Derius Davis (WR) | free agent | concussion | 0% → 48% | 0 → 0.8 | | |
| Jalen Royals (WR) | free agent | ankle | 0% → 44% | 0 → 0.8 | | |

Out players who are not in the state stay at 0 (80 of the 91 Out rows today): they missed their team's last game, are on a reserve list (Davis Allen, IR, though he played Week 12), or are out for a reason that is not an injury.

**The owner's board (roster 11), in full.**
- **Strange:** as the table. Range 0–0–0 → 0–0–12.9. Weeks 13–17: 0.0, 6.5, 7.5, 8.2, 8.4 → 4.5, 6.5, 7.5, 8.2, 8.4. Words: "…Week 13 counts him as Out until that report rules on him; about 2 in 3 are back by Week 14" → "Hurt in Week 12's game (concussion), not yet on the week's injury report: about 1 in 2 play Week 13, 2 in 3 are back by Week 14". Suggested: bench, as before.
- **Lineup:** the same nine starters. **Auto-sub card:** the same ("Set an auto-sub for Smith: Etienne").
- **Matchup:** 49.2% → 48.8% to win; my 116.5 unchanged; the opponent's 117.3 → 117.7, because his set lineup has Malik Washington, who now counts 46% of his points and not 0. Beating the median 64.9% → 64.7%.
- **Waivers:** the call is the same, "Claim Allgeier for $1, drop Strange". The gain over Strange falls with his value: Allgeier +1.8 → +1.1 a week, Gainwell +3.6 → +2.9, Vele +3.2 → +2.5, Sampson +3.3 → +2.6, Harris +2.8 → +2.1, Hill +2.3 → +2.3. The second-look list reshuffles (Shaheed, Zavion Thomas, Meyers and Keenan Allen in; Singletary, Roman Wilson, Shipley and Jeudy out). Higbee, a free agent, shows "Hurt in Week 12's game (chest)…" at 4.92 a week (was "Ruled out: Out (trunk)", 4.07).
- **Coming weeks and Future lineups:** the same lineups and verdicts ("Covered, no spare at TE").
- **League odds:** playoffs 38.6% → 38.2%, last place 10.2% → 10.3%: other teams' Out starters now count their chance.
- **Suggestions:** the same texts; the waiver "why" reads +1.1 a week.

**The other boards.**

| Roster | What changed |
|---|---|
| 1 | Loveland's card. Coming weeks: "Need 1 TE: Colston Loveland (out)" → "(Hurt in Week 12's game (knee): just under 1 in 2 play Week 13)"; Week 14 "(Out: back about 24% by Week 14)" → "(…just under 1 in 2 are back by Week 14)". Future Week 14: still out of the lineup, 2.4 → 4.7, and "Loveland (Out: back about 24% by Week 14) can't play" → "Loveland (Hurt in Week 12's game (knee): just under 1 in 2 are back by Week 14) is likelier out than in". Lineup and suggestions the same; win 76.8% → 76.8%. |
| 5 | C. Watson's card. Coming weeks' reason: "counts as Out until the week's injury report rules" → "just under 1 in 2 play Week 13" (48%). He leaves the top three drops (10.47 → 11.65 a week). |
| 6 | D. Watson's card (capped at 22%). Coming weeks: "(out)" → "(Hurt in Week 12's game (knee): about 1 in 5 play Week 13)". Future Week 14: "Watson (Out: back about 24% by Week 14) and Jackson (IR) can't play" → "Jackson (IR) can't play; Watson (Hurt in Week 12's game (knee): about 1 in 4 are back by Week 14) is likelier out than in". Win 28.7% → 28.4% (the opponent's Loveland). |
| 8 | M. Washington's card; Coming weeks and Future Week 14 reasons; as a drop 4.45 → 5.30. |
| 9 | Goedert's card ("shoulder"); Future Week 14 reason; as a drop 4.77 → 5.74, so every target's gain over him falls by about 1.0. |
| 10 | No player. Win 79.4% → 78.9% (the opponent's C. Watson). |
| 2, 3, 4, 7, 12 | No player. Median and league odds move in the third decimal; free agents' values in the waiver lists. |

On every board: the lineups are the same, the auto-sub and late-swap cards are the same, and no suggestion text changed except a rounded win chance (roster 6: "29% to win" → "28% to win").

**Build time:** all 12 boards, fast build: 182.6 s (main) and 179.8 s (this branch).

### What the lineup and the auto-sub planner do with him (checked, not changed)

- **The suggested lineup never starts him**, at any chance: `model._available` drops anyone whose status is Out or Doubtful. Knight, a free agent at 54%, would not start either.
- **The auto-sub planner ignores him.** It plans for starters in the suggested lineup who are Questionable, and its pool is bench players who are available. A hurt player is neither.
- **So a slot nobody else can fill is left empty.** Roster 1 has no other tight end: the page says "Start Tyson at FLEX; bench Stevenson and Loveland", with "Projected: … Loveland 4.7; Loveland is out", and the TE slot empty. Rosters 6 (QB) and 8 (WR) read the same way. Before this change that line showed 0.0 for him and cost nothing. Now it benches 4.7 expected points for an empty slot, and "is out" sits beside "about 1 in 2 play" on his card. `model.py` and `suggestions.py` are outside this job; the exact changes are in the open issues.

### Tests and mutation check

- `tests/test_hurt_this_week.py` (22 tests), `tests/test_hurt_last_game.py` (48), `tests/test_cards_absence.py` (22). Synthetic tables with every kind of verdict (served this week and later, this week only, not served, a position with no row, no table at all), on a back, a receiver, a tight end and a quarterback, Out and Doubtful; the fixture board with a concussion and a knee; the real table held to its own numbers.
- Mutation check, in a scratch copy, one rule broken at a time. First pass: 56 rules (4 of them by editing the data file by hand), 47 caught. Of the 9 survivors, 8 got tests (an unlisted injury's verdict, no table, the Doubtful curve in the join on both paths, the status and the hooked chance reaching the fallback, no number from our model, the row's own status) and 1 was a dead guard in `write_hurt_served`, removed. Final pass: the 58 rules of this change (3 more for the wording in Coming weeks and Future lineups) and one in `model._available` (not edited; the lineup test guards it): all 59 caught.
- `tests/test_waiver_streams.py` (not this job's file): four tests pinned "a Sleeper Out after his game is a ruling" on the fixture's knee. Their premise is now stated (`_report_rules`: the week's report lists him); no assertion changed.
- The offline gate plus `tests.test_hurt_this_week`: 1,179 tests pass (2 skipped). With numpy hidden, the nine touched or dependent modules (`test_hurt_this_week`, `test_hurt_last_game`, `test_cards_absence`, `test_matrix`, `test_returns`, `test_switch_inputs`, `test_waiver_streams`, `test_future`, `test_trades`): 308 pass.

### Open issues

- **The lineup line contradicts the card** for a hurt player nobody else can replace (above). Needs `model.py` and `suggestions.py`.
- **The card's flag names the wrong basis:** "46% chance he plays (status and practice, 2020+ reports)". Needs `model.py`.
- **The family barely tells injuries apart** (42–48% said, 33–72% played). The cells may not be refitted in this job. A lighter pull toward the parent for game 0, tested the same way, is the next step.
- **Quarterbacks run high** (40% said, 27% played).
- **Tight ends lose 4% on later-weeks points from the join.** Expected to go with the delivery factor.
- **Trunk passes the later-weeks rule today** and is held (above).
- **The stand-in, not the state.** Refit on the ledger's Sleeper statuses after a season; on the hardest stand-in the family only ties 0.
- **Kickers:** `KickerModel.p_active` never reads a status, so a kicker listed Out is near 1 this week in the matrix. On main; not this change.
- **`qb_avail` is not reproducible run to run** (ties broken by set order): on main.
- **Teammates' inputs** still read him as out (rule 3) while his card says about 1 in 2. Chosen so nobody else moves; a research item.
- **League odds** pick each team's best lineup on the raw chance, so an Out player at 46% can fill a slot there, unlike the suggested lineup.
- Carried over: a clock flip with no news at kickoff − 24 hours; a bye week next keeps the state through the bye.

## Wiring (`scripts/waivers.py`)
- **Inputs:** `returns_context` loads the parameters and Sleeper's live statuses. It returns None without parameters, and the waivers view is then unchanged (tested).
- **Free agents:** each target's rest of season goes through `returns_adjust`. The note is added to the target, and `ros_before_returns` keeps the old value. The drop pairing, gain and bid all use the adjusted value.
- **My players:** rostered RB/WR/TE get the same adjustment. That covers fill-ins on my roster and my own absent players (each week × P(back)). It adds a `returns` flag and shows in drop reasons.
- **Stashes:** an injured free agent (IR/Out) can appear as a target when he is absent with a usable pre-injury role and at least 30% likely back by Week 15, with a "Stash" note. None qualified this week.
- **`returns_demoted`:** players who would have been targets without the adjustment, with the reason, so a missing name is explained.

## Not done / hooks for `model.py`
- `model.build_board` sets each player's `ros` before waivers runs. Waivers now overwrites `p["ros"]` for adjusted players, so the main board shows the adjusted value too.
- A cleaner hook would call `returns.Returns(ctx, params, live).adjust(prof, k)` inside `Ctx.skill_ros`, or right after the matrix scaling in `build_board`, so the roster board does this without relying on waivers.
- The matrix's `p_play` for players off the nflverse report is 1.0 in history rows (no listing = "healthy"). `returns.absence` could supply 0 for those weeks. That's left for the matrix owner.

### Review fixes, 2 Dec 2026 (independent review of the combined tree)

Three places where the page disagreed with itself. Each fix is general and has a test that fails without it (9 of 9 mutations caught; gate 1,376 tests OK).

| Finding | Before | After | Code | Test |
|---|---|---|---|---|
| Players to gamble on said a teammate "is out" while his card gave him a chance | "Christian Watson (22% of the targets) is out" on all 12 boards; team 5 starts him at 49% | "... is listed Out, not ruled on yet" | `waivers.mates_out`, `waivers.hurt_pending_ids` (the cards' rule, `model.hurt_pending`, on `matrix_values`) | `test_hurt_this_week.TestBoardTeammateWords` |
| A bench close call was measured against a covered starter's bare number | Team 11: "Close call: Strange 7.6 if active vs 8.7 for your weakest starter ... holding Okonkwo out costs 5.8" beside a slot worth 11.0 | No close call: the weakest slot is 9.6 and 7.6 < 0.85 × 9.6 | `model._swap_plan(worth=)`, from `_auto_subs` (`slot_value`); under auto-subs no "holding X out" words | `test_sub_slot_value.BenchCloseCallOnSlotWorth` |
| A late swap the plan did not adopt was named as the swap | Team 8: "Late-swap Henry for Malik Washington at FLEX" (a 6.3-point rearrangement, cost dropped by the cap); team 1: Coker for Loveland, 10.4 | "Auto-sub a free agent for ...; no bench sub fits"; suggestion "in doubt: no later backup on your bench" | `model._swap_plan` (`no_fit`): a starter's backup is named only at `SWAP_MAX_COST` or less; an adopted swap's cost is said before the odds; `suggestions.week_late_swap` reads `apply` | `test_sub_slot_value.SwapNotAdoptedIsNotNamed`, `test_auto_sub` |

The third fix also applies in a league without auto-subs: a Questionable starter whose only later cover needs a rearrangement over 1 point now reads "Start or sit him by <lock>: no bench player fits his slot" instead of naming that cover. That differs from main on purpose (rule 5 adopts a rearrangement only at 1 point or less).

Boards (cache of 1 Dec, 12 teams, against the reviewed tree): the Watson words on all 12; the late-swap card and suggestion on teams 1 and 8; the close call gone from team 11. Nothing else moved.
