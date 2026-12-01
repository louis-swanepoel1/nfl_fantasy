# Return timelines and roles after a return

**Question (from the user):** Zonovan Knight topped the waiver list (rest of season 12.1 a week) because his recent role was inflated: Jeremiyah Love (IR, ankle) is out. "Work in the return of the first choice in that position if the player on waivers is not."

**Answer:** `scripts/returns.py` now estimates when each absent first choice comes back and what share the fill-in keeps afterwards. Waivers rank on that adjusted rest-of-season value. On untouched 2026 weeks the adjusted value is 23% more accurate for fill-ins (z = 4.2) and 42% more accurate for absent players (z = 8.9). Knight's rest-of-season value drops from 9.9 to 6.4 a week, which takes him off the target list. The list now names the reason.

Fitted by `scripts/returns_fit.py`. Parameters are in `data/returns_params.json`, the numbers behind this report in `reports/returns.json`, and tests in `tests/test_returns.py`.

**Update, 1 Dec 2026:** a player ruled out before he has missed a game now has a curve too (Out or Doubtful; a reserve list counts 0). See "No game missed yet" below.

**Update, 1 Dec 2026 (later):** a status left over from the game he was hurt in, before the week's report rules, is its own state. Served for concussions only. See "Hurt in the game just played" below.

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

## Hurt in the game just played (1 Dec 2026)

**The problem (owner, 1 Dec):** "Strange suffered a concussion. If he can get through the protocol, he can play this week."
The board said the opposite. Strange left Week 12's game with a concussion and Sleeper has listed him Out since.
On the Week 13 board, before any Week 13 report, that left-over "Out" was read as "ruled out of Week 13": 0% for Week 13, then the Out curve (33%, 62%, 74%, 82%).

**The answer, in short:**

| Question | Verdict | The number that decides it |
|---|---|---|
| A family of its own for "hurt in the game just played", every injury | **Not served** (fitted, in the file) | Truer on who plays (Brier z +6.6), worse on rest-of-season points: −10.4%, z −5.6, worse in all six seasons |
| The same, for concussions only | **Adopted, sound-and-not-harmful path** | Points level (+0.2%, z +0.05; pooled z +0.05); chance of being back better (z +4.5) |
| This week's chance from the family (lineup, matchup odds) | **Not adopted.** The matrix's number stays (0 when Sleeper says Out) | Points this week: 0 wins by 63% (z −12.2); for concussions by 72% (z −4.9) |

Code: `scripts/returns.py` (`HURT`, `HURT_SERVED`, `report_pending`, `Returns.pending`, `Returns.hurt_curve`, `hurt_text`), `scripts/returns_fit.py` (`hurt_rows`, `hurt` command, `params --add-families --only-hurt`), `scripts/waivers.py` (`hurt_fallback`), `scripts/coming.py` (`hurt_reason`). Numbers: `reports/returns.json` → `hurt_last_game`. Tests: `tests/test_hurt_last_game.py`.

### The state, point-in-time

- **Live board.** He played his team's latest game; Sleeper now says Out or Doubtful for an injury (not a reserve list, not a coach's decision); and the coming game's report has not ruled on his team.
- **"The report has not ruled" is one tested function, `returns.report_pending`.** It has ruled once either:
  - the nflverse report gives any player on his team a game status (Out, Doubtful, Questionable) for that week. Game statuses come only with the final report, so from then on a player it leaves off is cleared; or
  - it is the day before his team's game or later (kickoff − 24 hours). The final report is out by then even if the nflverse file lags, and Sleeper's status carries it.
- **When the report rules, today's rules apply unchanged**: listed Out or Doubtful is the Out or Doubtful curve; Questionable is not an absence; cleared with Sleeper still lagging is read as before.
- Only on live boards (Sleeper's status). Replays and history read the week's final report, as before.
- Both views of the week: the Week 13 board after Week 12 is in (Strange), and the Week 12 board after his game (`Returns.played_now`). Both have game 0 = Week 13.

### Who it is fitted on (history can't see Sleeper's Monday status)

Every input is dated by week W's final report at the latest. Three stand-ins, 2020–26 (QB, RB, WR, TE):

| Stand-in | Rows | Final report later said: Out / Doubtful / Questionable | Played the next game | Back by the one after | 2nd | 3rd |
|---|---|---|---|---|---|---|
| **Left his last game early (under 3/4 of his usual snaps) and on the next report** (chosen) | 769 | 54% / 6% / 40% | 22% | 53% | 70% | 81% |
| A new injury on the next report (any snaps) | 2,491 | 37% / 6% / 57% | 38% | 63% | 77% | 85% |
| Either | 2,558 | 37% / 6% / 57% | 38% | 63% | 77% | 85% |
| For reference: Out on the Friday report | 970 | | 0% | 28% | 50% | 67% |

- **Chosen: left early.** Sleeper marks a player Out straight after a game when he was ruled out during it. This group's report mix (54% Out) is the nearest to such a player. The "new listing" group is mostly players who were never ruled out (57% Questionable).
- **How the answer moves:** fitted on the new-listing rows, the next-game chance is 40% (38% happened). The chosen fit tested on those rows says 22% where 38% happened. So the stand-in matters by about 16 points at the next game. A Sleeper Out on Monday is probably more serious than either group, so the truth for the live state is likely at or below 22%.
- **The week's final status is never an input** (it is the outcome's twin). Being on the next report at all is the one input from after Monday; a player Sleeper calls Out on Monday is nearly always on it.

By body part and position (the chosen stand-in, raw):

| Group | Rows | Played the next game | Back by the one after | 2nd | 3rd |
|---|---|---|---|---|---|
| Concussion | 113 | 19% | 61% | 81% | 90% |
| Hamstring | 99 | 14% | 44% | 67% | 86% |
| Ankle | 120 | 17% | 50% | 63% | 75% |
| Knee | 106 | 23% | 44% | 57% | 69% |
| Soft tissue | 103 | 24% | 55% | 74% | 84% |
| Trunk | 76 | 26% | 60% | 69% | 82% |
| Upper body | 78 | 24% | 54% | 81% | 90% |
| Foot | 44 | 27% | 48% | 62% | 68% |
| QB | 71 | 14% | 37% | 56% | 73% |
| RB | 200 | 22% | 51% | 70% | 78% |
| WR | 343 | 25% | 58% | 72% | 84% |
| TE | 155 | 20% | 53% | 71% | 82% |

(The chief of staff's count of 237 concussions said 32% play the next game; it used a "new listing" definition and RB/WR/TE only. On this code's new-listing definition concussions are 17% and 62%, 225 rows.)

### How it is fitted

- Its own family, `*H` (`returns.ROOT_HURT`): Hurt|0 → + position → + body part, 80 pseudo-rows a level, as every family. 36 cells.
- **Every older cell is byte for byte what it was**: all 498 cells and λ (`returns_fit.py params --add-families --only-hurt` keeps every cell in the file and adds only this family; checked: 498 of 498 identical, λ identical).
- The row cache was rebuilt into a scratch folder. With it, a plain `params --add-families` writes the committed file byte for byte, so the data has not moved.
- **The fitted concussion curve is shrunk hard toward the position cell**: for a TE it says 23%, 51%, 71%, 82% where concussions did 19%, 61%, 81%, 90%. The body-part level has too few rows per position. A body level across positions would fix it; that changes the ladder, so it is left open (open issues).

### Test 1: is he back? (rolling origin by season, 2021–26; SE clustered by team-game)

656 spells, 5,188 labels (games 0–8; game 0 is the game the left-over status is about).

| Game | Rows | Back | Family says | Brier: family | Today (0%, then the Out curve) | Back for every game | z vs today |
|---|---|---|---|---|---|---|---|
| 0 (next game) | 656 | 23% | 22% | **0.176** | 0.227 | 0.773 | +7.2 |
| 1 | 623 | 54% | 53% | **0.250** | 0.300 | 0.464 | +5.5 |
| 2 | 599 | 70% | 70% | **0.211** | 0.243 | 0.302 | +4.3 |
| 3 | 576 | 82% | 81% | **0.149** | 0.166 | 0.182 | +4.1 |
| 4 | 562 | 88% | 89% | **0.102** | 0.112 | 0.116 | +3.3 |
| 5–8 | 2,172 | 95% | 95% | **0.049** | 0.052 | 0.052 | +2.1 to +3.5 |
| **All** | 5,188 | 76% | 76% | **0.125** | 0.145 | 0.243 | **+6.6** (log loss z +10.6) |

- Against itself (control): 0.0000. Against the pooled cell alone (what a QB or kicker gets): +0.0003, z +0.8.
- Seasons, z against today: 2021 +2.7, 2022 +4.3, 2023 +3.9, 2024 +2.1, 2025 +3.3, **2026 −0.4** (67% back, 75% said; 418 labels).
- Position, z: QB +0.4, RB +3.1, WR +5.6, TE +2.8. Body part, z: concussion **+4.5**, upper body +4.4, soft tissue +2.8, trunk +2.2, ankle +1.6, hamstring +1.4, knee +0.5, foot +0.5.
- Reliability, tenths (said / happened): 21/23, 44/46, 63/63, 75/72, 84/84, 89/91, 93/92, 94/95, 96/95, 97/97. Well calibrated.

### Test 2: rest-of-season points (the unit a rule is adopted on)

RB, WR and TE in the stand-in state at week W (533 player-weeks; 492 with a later game). Each rule's number is the volume model's level for each game × the rule's share, as the board publishes it.

| Unit | Rows | Level | Scored | Family | Today | Every game in full | Family vs today | z |
|---|---|---|---|---|---|---|---|---|
| **Later weeks (W+1 to 17)** | 492 | 8.92 | 5.12 | 3.86 (bias +1.75) | **3.50** (+0.51) | 5.01 (+3.80) | **−10.4%** | **−5.6** |
| This week (W) | 533 | 8.98 | 1.68 | 2.75 | **1.69** (0) | 7.90 | −63.4% | −12.2 |
| As the card publishes (W at the matrix's 0, later weeks by the rule) | 533 | 8.98 | 4.26 | 3.03 | **2.83** | 3.68 | −7.1% | −4.3 |

Later weeks, family against today, by season: 2021 −3.9, 2022 −1.2, 2023 −0.8, 2024 −3.5, 2025 −2.1, 2026 −3.4 (z). By position: RB −4.6, WR −2.4, TE −3.5.

By body part (later weeks):

| Body part | Rows | Family | Today | z |
|---|---|---|---|---|
| **Concussion** | 71 | 3.42 | 3.43 | **+0.05** |
| Trunk | 50 | 3.45 | 3.43 | −0.1 |
| Soft tissue | 69 | 3.47 | 3.40 | −0.4 |
| Upper body | 41 | 3.72 | 3.39 | −1.6 |
| Hamstring | 67 | 4.74 | 4.38 | −2.1 |
| Ankle | 82 | 3.91 | 3.29 | −3.5 |
| Knee | 75 | 4.09 | 3.23 | −5.2 |

Under the other stand-ins the verdict is the same: new listing −6.1 (z), either −6.7 (later weeks).

**Plainly.**
- The family is right about who plays. On points it loses, because a player back from a knee, ankle or hamstring scores well under his level for weeks (these players scored 5.1 against a level of 8.9). Today's slower curve undercounts his availability, and that happens to offset the level being too high. The same tilt decided the reserve-list verdict above.
- A concussion is different: the protocol is pass or fail, and a cleared player has no lingering deficit. For concussions the family is level on points and better on the chance.
- This week: with about 1 in 4 playing, the likelier outcome is 0, and absolute error rewards saying so.

### The change as served: concussions only

Against today's reading, the family for concussions and today's reading for every other injury (the no-change control scores exactly 0):

| Unit | Rows | Today | Served | Gain | z |
|---|---|---|---|---|---|
| Later weeks, every row in the state (pooled) | 492 | 3.497 | 3.496 | +0.0% | +0.05 |
| Later weeks, concussions (targeted) | 71 | 3.431 | 3.423 | +0.2% | +0.05 |
| As the card publishes, concussions | 75 | 2.648 | 2.650 | −0.1% | −0.03 |

| Season (concussions, later weeks) | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Rows | 12 | 20 | 15 | 12 | 9 | 3 |
| Gain | −9.7% | −2.8% | −4.3% | +2.4% | +20.7% | +2.4% |
| z | −1.1 | −0.3 | −0.5 | +0.3 | +2.4 | (no SE) |

By position (concussions): RB 11 rows −27% (z −2.0), WR 39 +5.5% (z +1.2), TE 21 +0.1% (z 0.0).

### Adoption

| Change | Pooled | 2026 | Targeted rows | Seasons better | Verdict |
|---|---|---|---|---|---|
| Family for every injury | −10.4%, z −5.6 | z −3.4 | (all) | 0 of 6 | **Not adopted** (fails both paths) |
| **Family for concussions only** | +0.0%, z +0.05 | +2.4% on 3 rows (no SE) | +0.2%, z +0.05 | 3 of 6 | **Adopted, sound-and-not-harmful path** (pooled, 2026 and targeted z all ≥ −1; chance of being back z +4.5) |
| This week's chance from the family | −63%, z −12.2 | | concussions −72%, z −4.9 | 0 of 6 | **Not adopted** |

**Caveats, stated plainly.** The concussion split was chosen after seeing the body-part table. It rests on a real mechanism (a pass-or-fail protocol, no lingering deficit), but on 71 player-weeks it is a "level", not a win, and 2026 has 3 rows. It is one constant (`returns.HURT_SERVED`) to undo.

### Where it is served (once, everywhere the absence rule is read)

- **RB, WR, TE:** `Returns.state` builds the HURT state; `waivers.priced_ros` (the one place a card is priced) counts each week from his next game by the family's curve. His card, his value as a drop, bids, free-agent targets and trade weeks all read that priced card.
- **QB, K, no id match:** the fallback by status reads the same family (`waivers.hurt_fallback` → `Returns.hurt_curve`, by his position where there are cells; a kicker reads the pooled cell). A QB, a kicker and a receiver in the same spot are read the same way.
- **This week** stays our mean × his chance of playing from the matrix (`matrix.merge_live_report`): 0 for a left-over Out. Nothing in `features.py` or `matrix.py` changed, so no training row moves.
- **Reason text** (card, drop rows, Future lineups, Coming weeks): "Hurt in Week 12's game (concussion), not yet on the week's injury report: about 1 in 4 play Week 13, 1 in 2 are back by Week 14". Future lineups and Coming weeks say "Hurt in Week 12's game (concussion): about 1 in 4 play Week 13" for a week under even odds, and nothing for a week at even odds or better (`coming.P_BACK_AVAILABLE`, unchanged).

### Live check (cached data, network blocked, clock frozen at 30 Nov 22:55 UTC, Week 13 owner's board)

Players in the state today (played Week 12, Out on Sleeper, no Week 13 report yet): nine RB/WR/TE, three of them concussions. The six others (Loveland, Malik Washington, Higbee, Luke McCaffrey, Goedert, Royals) keep today's reading.

| Player | Team | Weeks 13–17 before | Weeks 13–17 now | Chance back by each week, now |
|---|---|---|---|---|
| **Brenton Strange** (TE, mine) | JAX | 0.0, 3.0, 5.6, 6.6, 7.4 | 0.0, 4.6, 6.4, 7.4, 8.0 | 23%, 51%, 71%, 82%, 88% (was 0, 33, 62, 74, 82%) |
| Christian Watson (WR, team 5) | GB | 0.0, 5.1, 9.6, 11.7, 13.2 | 0.0, 8.3, 10.8, 12.9, 13.9 | |
| Derius Davis (WR, free agent) | LAC | not on any list | not on any list | |

Strange in numbers:

| | Before | Now |
|---|---|---|
| This week (Week 13) | 0.0 (chance of playing 0%) | 0.0 (unchanged: the matrix) |
| Rest of season, a week | 4.98 | 5.74 |
| As a drop (against Hill, from Week 14) | 5.89 | 6.78 |
| In full | 9.1 | 9.1 |
| Card text | "Ruled out: Out (concussion), no game missed yet; ~50% back by Week 15, 82% by Week 17" | "Hurt in Week 12's game (concussion), not yet on the week's injury report: about 1 in 4 play Week 13, 1 in 2 are back by Week 14" |
| Future lineups, Week 14 | 3.0, "Out: back about 33% by Week 14" | 4.6, no out label |
| Coming weeks, Week 14 | TE: 2 available | TE: 3 available |

**The owner's Waivers call is unchanged: "Claim Hill for $7, drop Strange".** The gain falls from +7.3 to +6.4 a week; Hill (13.2) is far above Strange either way. Every target still pairs with Strange; Mitchell and Dowdle swap places (gains 3.0/4.1 → 2.1/3.3). The lineup, the matchup odds (50.2%), Future lineups' lineups and Coming weeks' verdicts are the same. In the trade universe (165 players) only Strange and Watson moved; the chart's values moved by 0.1 through replacement level.

**Build time:** 118.9 s → 117.8 s (owner's board, fast build, one run each).

### Tried, and what happened

- **The family for every injury:** truer on the chance (z +6.6), worse on points (z −5.6). Fitted and kept in the file; served for concussions only.
- **This week's chance from the family:** worse on points in every season (z −12.2). The matrix's number stays.
- **The "new listing" and "either" stand-ins:** same verdict on points (z −6.1 and −6.7). Not chosen (see above).

### Tests and mutation check

- `tests/test_hurt_last_game.py` (30 tests): `report_pending` (no report, a practice-only listing, another team's report, any game status, the day before, no game left); the state (only after he played the latest game, with an Out or Doubtful status, before the report; ends when the report lists or clears him, or the day before; concussions only; not Questionable, IR or a coach's decision; a player who missed a game stays in the older family; no live status or an older file reads as before); the family's cells and every other cell untouched (`fit`, `write_params --only-hurt`, the real file); training rows; this week's number from the matrix; a healthy player and a Friday Out unchanged; the reason text and `in_words`; on the fixture league card == drop == bid == trade weeks, a QB and a kicker read the same family, a knee is read as before, and the JSON round trip.
- Replaced because the rule they held was replaced: `tests/test_cards_absence.py`, two tests that held "a concussion right after his game is out next week (0)" now hold the family's curve and wording (a knee is still held at 0).
- Mutation check: 22 rules broken one at a time in a scratch copy (the report and clock tests, the 24-hour lead, the pending, listing, body-part and status conditions, the family's root, the family switch, the hurt spot for a QB or kicker (his last game, a kicker's box-score row), the fallback and its position cells, this week from the matrix, the reason texts, `--only-hurt`, the training rows' early-exit rule). 22 of 22 made a test fail; the unbroken copy passes.
- Offline gate: 1,093 tests pass (2 skipped); the touched modules pass with numpy hidden.

### Open issues

- **The stand-in, not the state.** History has no Sleeper status from the Monday after a game. The ledger now records Sleeper's statuses with their time; after a season, refit on "Sleeper Out after his game" itself.
- **The concussion curve is shrunk toward the position cell** (TE: 23/51/71/82% said, 19/61/81/90% happened). A body-part level across positions in this family would fix it (a ladder change; needs its own test).
- **The level is too high for every returning player** (bias +1.75 with the true curve). The general fix is the healthy-delivery factor in `model.py` (open since the first round); with it, the family would likely win for every injury.
- **This week's number for a hurt player is 0, and the matchup odds count him as out.** On points that is right; for sums (matchup odds, league odds) the mean (about 1 in 4 × his level) would be the consistent number. That belongs to `matrix.merge_live_report` / `features.PlayProbability` and the sums in `sim.py` / `league_sim.py`.
- **nflverse lag.** If the nflverse file lags past the final report, the state lasts until the day before his game; between Friday's report and Saturday a Friday Out could read as hurt-in-the-game.
- **Bye week next.** The pending check reads his team's next game's report, so a player whose team is on bye stays in the state through the bye week; the curve counts games, not weeks.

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
