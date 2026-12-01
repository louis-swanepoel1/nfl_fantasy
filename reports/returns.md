# Return timelines and roles after a return

**Question (from the user):** Zonovan Knight topped the waiver list (rest of season 12.1 a week) because his recent role was inflated: Jeremiyah Love (IR, ankle) is out. "Work in the return of the first choice in that position if the player on waivers is not."

**Answer:** `scripts/returns.py` now estimates when each absent first choice comes back and what share the fill-in keeps afterwards. Waivers rank on that adjusted rest-of-season value. On untouched 2026 weeks the adjusted value is 23% more accurate for fill-ins (z = 4.2) and 42% more accurate for absent players (z = 8.9). Knight's rest-of-season value drops from 9.9 to 6.4 a week, which takes him off the target list. The list now names the reason.

Fitted by `scripts/returns_fit.py`. Parameters are in `data/returns_params.json`, the numbers behind this report in `reports/returns.json`, and tests in `tests/test_returns.py`.

**Update, 1 Dec 2026:** a player ruled out before he has missed a game now has a curve too. See "No game missed yet" below.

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
His later weeks then counted on two constants nobody had measured: half when Out or Doubtful, nothing on a reserve list.
Free agents were valued apart, with no absence rule at all.

**The answer.**
- The curve now covers him. It is learned from 1,442 such player-weeks, 2020 to 2026 Week 11.
- An Out player is back for the next game 28% of the time, and 78% by the fourth. "Half of every week" was wrong in both directions.
- Out of sample, the curve's chance of being back is far better than the constant (Brier 0.150 against 0.250, z = 19.8, every season).
- In points, it is 6.7% better than the constant on the board's own scale (z = 3.3, five seasons of six) and level with it on raw points (−2.5%, z = −1.0). Both units are shown below, with why they differ.
- Adopted. A target and his drop now go through one rule.
- **Strange** (TE, concussion in Week 12's game, Out): rest of season 9.46 in full, 5.52 on the old constant, **5.93 on the curve**. The Waivers call is the same before and after: "Claim Lemon for $1, drop Strange".

Code: `scripts/returns.py`, `scripts/returns_fit.py` (`zero` command), `scripts/waivers.py`, `scripts/trades.py`. Numbers: `reports/returns.json` → `no_game_missed`.

### What the history says

The state: he played his team's last game before week W, and he is ruled out for week W.
In history that is week W's own report (final status, published before the game) listing him Out or Doubtful with an injury.
On a live board it is also Sleeper's status now (Out, Doubtful or a reserve list).

Share back by his team's game (W itself, then the games after it):

| State going into week W | Rows | W itself | Next game | 2nd | 3rd | 4th | 6th | 8th |
|---|---|---|---|---|---|---|---|---|
| Out on the Week W report | 970 | 0% | 28% | 50% | 67% | 78% | 88% | 94% |
| Doubtful on the Week W report | 163 | 1% | 47% | 72% | 85% | 89% | 94% | 97% |
| Put on injured reserve before Week W | 309 | 0% | 0% | 0% | 2% | 18% | 37% | 53% |
| Questionable (for reference only) | 1,630 | 69% | 88% | 94% | 96% | 97% | 98% | 99% |

### Decisions, each from the data

- **Out and Doubtful are the state.** 0 of 970 Out players and 1 of 163 Doubtful players played that week.
- **Questionable is not an absence.** 69% play that week and 88% by the next. This week's chance of playing already prices him. His later weeks stay in full.
- **A coach's decision, rest or a personal matter is not an absence**, on the report or on Sleeper.
- **A reserve list with no game served** (Sleeper says IR, PUP, NFI or suspended right after he played): nothing for four games (the minimum stay), then the curve learned from real placements.
  - History can't see "IR" on the injury report (it lists only the active roster), so these rows come from nflverse weekly rosters: on injured reserve for week W after playing the game before.
  - The older "IR" cells are "missing games while off the report". Only about 60% of those are a real reserve list, and they come back far sooner (61% by the fifth game against 18%). They are not used for a new placement.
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
- **The cells for 1+ games missed are unchanged: all 431 are byte for byte what they were, and so is λ.** 67 cells were added, all in the two new families (`returns_fit.family_identity`).
- With the new code, the rows and return events for 1+ games missed are identical to the old code's on the same data (4,833 rows, 604 events).
- A full refit on today's download was **not** done. Week 12 is half published, which would move 263 of the 431 old cells (median 0.0001; three by more than 0.02) and λ (RB carries 0.148 → 0.186). That belongs to the routine refit once Week 12 is complete.

### Test 1: is he back? (out of sample)

Rolling origin by season: fitted on the seasons before S, tested on S, 2021–26. One label per player and later game (games 1 to 8 after week W).
Rules compared: the **curve**; the **status alone** (no position or body part); **half** (the constant in use: 0.5); **back next game** (the rule before Phase 2).
Lower is better. Paired differences, standard errors clustered by player-spell. The curve against itself scores exactly 0.

**Out or Doubtful, no game missed: 909 spells, 6,530 labels.**

| Game after W | Rows | Back | Curve says | Brier: curve | Status alone | Half | Back next game |
|---|---|---|---|---|---|---|---|
| 1 | 909 | 30% | 32% | 0.208 | 0.210 | 0.250 | 0.695 |
| 2 | 873 | 53% | 54% | 0.241 | 0.246 | 0.250 | 0.473 |
| 3 | 838 | 70% | 70% | 0.207 | 0.210 | 0.250 | 0.304 |
| 4 | 814 | 80% | 80% | 0.161 | 0.162 | 0.250 | 0.205 |
| 5 | 794 | 86% | 86% | 0.121 | 0.121 | 0.250 | 0.141 |
| 6 | 780 | 89% | 90% | 0.100 | 0.100 | 0.250 | 0.112 |
| 7 | 766 | 92% | 92% | 0.078 | 0.078 | 0.250 | 0.085 |
| 8 | 756 | 94% | 94% | 0.057 | 0.057 | 0.250 | 0.059 |
| **All** | 6,530 | 73% | 73% | **0.150** | 0.152 | 0.250 | 0.272 |

Log loss, all games: curve 0.467, status alone 0.470, half 0.693, back next game 1.879.

| Curve against | Brier gain | SE | z | Log-loss gain | z |
|---|---|---|---|---|---|
| itself (control) | 0.0000 | 0.0000 | 0.0 | 0.0000 | 0.0 |
| Status alone | +0.0015 | 0.0005 | +3.2 | +0.0033 | +2.4 |
| **Half** | **+0.0999** | 0.0050 | **+19.8** | +0.2262 | +16.6 |
| Back next game | +0.1219 | 0.0067 | +18.1 | +1.4125 | +22.8 |

| Season | Labels | Back | Curve says | Brier: curve | Half | Back next game | z vs half | z vs next game |
|---|---|---|---|---|---|---|---|---|
| 2021 | 1,236 | 75% | 76% | 0.152 | 0.250 | 0.254 | +7.8 | +7.2 |
| 2022 | 1,283 | 70% | 74% | 0.165 | 0.250 | 0.300 | +6.7 | +9.0 |
| 2023 | 1,068 | 75% | 72% | 0.132 | 0.250 | 0.251 | +13.1 | +7.1 |
| 2024 | 1,095 | 71% | 74% | 0.160 | 0.250 | 0.286 | +6.4 | +7.5 |
| 2025 | 1,221 | 74% | 72% | 0.149 | 0.250 | 0.257 | +9.3 | +6.6 |
| 2026 | 627 | 71% | 72% | 0.132 | 0.250 | 0.290 | +9.4 | +7.1 |

Reliability (labels sorted by the curve's chance, in tenths):

| Tenth | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Curve says | 29% | 45% | 60% | 71% | 79% | 84% | 88% | 90% | 93% | 96% |
| Happened | 26% | 42% | 60% | 71% | 78% | 86% | 88% | 91% | 93% | 92% |

By status, position and body part (spells; body parts with 30+ spells):

| Split | Spells | Back | Curve says | Brier: curve | Status alone | Half | z vs half | z vs status alone |
|---|---|---|---|---|---|---|---|---|
| Out | 785 | 71% | 72% | 0.157 | 0.158 | 0.250 | +17.0 | +3.2 |
| Doubtful | 124 | 84% | 80% | 0.113 | 0.113 | 0.250 | +11.4 | +0.5 |
| QB | 92 | 65% | 70% | 0.178 | 0.179 | 0.250 | +4.1 | +0.5 |
| RB | 214 | 71% | 73% | 0.147 | 0.149 | 0.250 | +9.9 | +2.2 |
| WR | 397 | 74% | 74% | 0.150 | 0.152 | 0.250 | +12.9 | +2.4 |
| TE | 206 | 76% | 74% | 0.141 | 0.142 | 0.250 | +10.9 | +1.1 |
| Concussion | 137 | 83% | 74% | 0.127 | 0.133 | 0.250 | +11.9 | +3.4 |
| Hamstring | 121 | 78% | 75% | 0.116 | 0.118 | 0.250 | +13.8 | +2.3 |
| Ankle | 141 | 72% | 73% | 0.137 | 0.137 | 0.250 | +10.5 | +0.2 |
| Soft tissue | 131 | 72% | 74% | 0.156 | 0.156 | 0.250 | +6.3 | −0.3 |
| Upper body | 108 | 72% | 72% | 0.159 | 0.159 | 0.250 | +6.0 | +0.1 |
| Knee | 123 | 65% | 73% | 0.176 | 0.177 | 0.250 | +4.8 | +0.9 |
| Trunk | 72 | 66% | 73% | 0.189 | 0.189 | 0.250 | +2.7 | +0.1 |
| Foot | 61 | 64% | 72% | 0.195 | 0.196 | 0.250 | +2.2 | +0.8 |

The curve is still too slow for concussions (83% back against 74% said) and too fast for knees and feet (65% against 73%). See "Tried" below.

**A reserve list, no game served: 264 spells, 1,565 labels.** Here "today's rule" is 0 (never back).
The "old cells" column is what a confirmed IR with 0 served got before: the pooled off-report IR cell after the four-game floor.

| Game after W | Rows | Back | Curve says | Brier: curve | Never back | Back next game | Old cells |
|---|---|---|---|---|---|---|---|
| 1–2 | 508 | 0% | 0% | 0.000 | 0.000 | 1.000 | 0.000 |
| 3 | 218 | 2% | 0% | 0.023 | 0.023 | 0.977 | 0.023 |
| 4 | 197 | 17% | 20% | 0.147 | 0.173 | 0.827 | 0.333 |
| 5 | 178 | 28% | 29% | 0.200 | 0.275 | 0.725 | 0.370 |
| 6 | 168 | 36% | 37% | 0.234 | 0.363 | 0.637 | 0.388 |
| 7 | 154 | 46% | 50% | 0.253 | 0.455 | 0.545 | 0.380 |
| 8 | 142 | 51% | 58% | 0.261 | 0.514 | 0.486 | 0.377 |
| **All** | 1,565 | 19% | 20% | **0.118** | 0.187 | 0.813 | 0.201 |

| Curve against | Brier gain | SE | z | Log-loss gain | z |
|---|---|---|---|---|---|
| Never back | +0.0685 | 0.0140 | +4.9 | +0.9356 | +8.3 |
| Back next game | +0.6953 | 0.0229 | +30.3 | +5.2650 | +38.0 |
| Old cells | +0.0824 | 0.0123 | +6.7 | +0.1918 | +6.7 |
| Status alone | −0.0003 | 0.0007 | −0.5 | −0.0009 | −0.5 |

Better than "never back" in every season (z +1.4 to +3.0). Position and body part add nothing here (body part is unknown for 236 of 264: he isn't on the report).
Reliability: 0%, 0%, 0%, 0%, 5%, 22%, 30%, 37%, 46%, 61% said; 3%, 0%, 0%, 0%, 7%, 20%, 25%, 34%, 46%, 50% happened.

### Test 2: his rest-of-season points

RB, WR and TE in the state at week W, same rolling origin. Target: his mean points a game over weeks W+1 to 17 (0 in a game he missed).
Each rule's number: the volume model's level for each of those weeks × the rule's share. That is the scale `returns.adjust` works on.

**Two units, and why.** The board counts every healthy player's later weeks in full, yet a healthy player delivers less than his level:
97% this week, 91% next game, then 87%, 84%, 82%, 81%, 80%, 79% and 78% by the eighth (14,996 healthy player-weeks, 2020–25; he also misses 8–20% of those games).
- **Raw points:** level × share against what he scored. This unit rewards any rule that is too low, because the level itself is too high for everyone.
- **Like for like:** level × share × what a healthy player delivers in that game (from earlier seasons). This is the comparison the board makes: my absent player against a healthy free agent, both on the same scale.

**Out or Doubtful, no game missed (708 player-weeks; level 8.2 a game, scored 4.4).**

| Unit | MAE: curve | Half | Back next game | Bias: curve | Half | Back next game | Curve vs half | SE | z | Curve vs back next game |
|---|---|---|---|---|---|---|---|---|---|---|
| **Like for like** | **2.96** | 3.18 | 3.87 | +0.07 | −1.00 | +2.39 | **+0.213 (6.7%)** | 0.065 | **+3.3** | +0.91 (23.5%), z = 9.2 |
| Raw | 3.19 | 3.11 | 4.71 | +1.08 | −0.31 | +3.77 | −0.078 (−2.5%) | 0.079 | −1.0 | +1.52 (32.3%), z = 14.4 |

| Season | n | Like for like: curve vs half | z | Raw: curve vs half | z |
|---|---|---|---|---|---|
| 2021 | 133 | −0.04 (−1.1%) | −0.2 | −0.29 (−8.7%) | −1.3 |
| 2022 | 136 | +0.18 (+6.2%) | +1.3 | −0.28 (−9.7%) | −1.7 |
| 2023 | 114 | +0.37 (+12.8%) | +2.9 | +0.04 (+1.4%) | +0.2 |
| 2024 | 125 | +0.46 (+12.0%) | +2.5 | +0.24 (+6.4%) | +1.1 |
| 2025 | 126 | +0.13 (+4.1%) | +0.9 | −0.14 (−4.2%) | −0.8 |
| 2026 | 74 | +0.21 (+7.7%) | +1.3 | +0.05 (+2.0%) | +0.3 |

| Split (like for like) | n | MAE: curve | Half | Curve vs half | z |
|---|---|---|---|---|---|
| Level 6+ points | 433 | 3.84 | 4.17 | +0.33 (8.0%) | +3.2 |
| Out | 611 | 2.93 | 3.10 | +0.17 (5.5%) | +2.5 |
| Doubtful | 97 | 3.17 | 3.65 | +0.48 (13.1%) | +2.3 |
| RB | 180 | 3.20 | 3.58 | +0.38 (10.6%) | +2.6 |
| WR | 348 | 3.32 | 3.47 | +0.16 (4.5%) | +1.5 |
| TE | 180 | 2.04 | 2.20 | +0.16 (7.0%) | +1.9 |
| 1–3 games left | 155 | 3.14 | 3.39 | +0.25 (7.3%) | +3.2 |
| 4–6 games left | 176 | 3.10 | 3.11 | +0.01 (0.3%) | +0.1 |
| 7+ games left | 377 | 2.83 | 3.12 | +0.29 (9.4%) | +2.7 |

**Plainly:** against "back next game" the curve wins by a wide margin in both units and every season.
Against "half" it wins on the board's scale and is level on raw points.
Half happens to sit near the average outcome (he scores 54% of his level over those weeks), so it is hard to beat on average.
But it is wrong week by week: too high for the next game or two, too low after that, and blind to the difference between a Doubtful hamstring and a knee.

**A reserve list, no game served (203 player-weeks; level 8.2, scored 1.05).**

| Unit | MAE: curve | Never back | Bias: curve | Never back | Curve vs never back (MAE) | z | Squared error, z |
|---|---|---|---|---|---|---|---|
| Like for like | 1.29 | 1.05 | +0.15 | −1.05 | −0.24 | −2.0 | +2.4 |
| Raw | 1.42 | 1.05 | +0.48 | −1.05 | −0.37 | −2.4 | +1.4 |

"Never back" has the lower absolute error, because most of these players do score nothing: zero is the typical outcome.
But it is 1.05 points a game too low on average, and it throws away the 19% of weeks they do play.
A rest-of-season value is an expected value (sums use the mean), and there the curve is better: unbiased (+0.15) and lower squared error (z = +2.4).
It also keeps one rule on both sides of the first missed game: with one game served he was already on a curve.
**Chosen: the curve, with the gap stated.** In practice it gives nothing for four games and 19% to 59% after, so it only matters with five or more games left.

### Adoption

- **Chance of being back** (what the curve is): passes the 2-SE path against both rules it replaces. Pooled z = 19.8 and 18.1, 40% and 45% of the error, a win in all six seasons, better on 2026.
- **Points, like for like:** passes the 2-SE path against half (+6.7%, z = 3.3, wins in five of six seasons, 2026 +7.7%).
- **Points, raw:** level with half (−2.5%, z = −1.0; 2026 +2.0%, z = +0.3). That meets the sound-and-not-harmful path (pooled and 2026 z ≥ −1) for a change that models something real and measured.
- **Reserve list:** adopted on calibration (z = 4.9), squared error and bias; absolute error is worse (z = −2.0). This one is a judgement, stated above.

### The fallback (`waivers.absent_share`)

It stays only for a player no state can be built for: no model file, no id match, or a position `returns.adjust` doesn't serve (QB, K).
Its two constants are replaced by the same measurement by status alone, game by game, read from the fitted model:

| Status | This week | Next game | 2nd | 3rd | 4th | 5th | 6th | 7th | 8th |
|---|---|---|---|---|---|---|---|---|---|
| Out | 0% | 24% | 50% | 66% | 79% | 87% | 90% | 93% | 96% |
| Doubtful | 0% | 39% | 62% | 76% | 84% | 90% | 92% | 94% | 96% |
| A reserve list | 0% | 0% | 0% | 0% | 19% | 30% | 40% | 51% | 59% |

(Before: 50% of every later week when Out or Doubtful; 0% on a reserve list. The gap on a reserve list: 0% against a measured 19% by the fifth game and 53–59% by the ninth.)
This week stays our mean × his chance of playing. Rounded copies of these curves stand in when there is no model file; a test holds them to the file.

What the fallback costs a player who could have had his own state (rolling origin, Brier):

| Rows | Spells | Status curve | Half | His own state | Status curve vs half (z) | Status curve vs his own state (z) |
|---|---|---|---|---|---|---|
| QB, no game missed | 92 | 0.179 | 0.250 | 0.178 | +0.071 (+3.9) | −0.001 (−0.5) |
| QB, 1+ games missed | 157 | 0.147 | 0.250 | 0.144 | +0.103 (+9.3) | −0.004 (−0.6) |
| Everyone, 1+ games missed | 1,601 | 0.139 | 0.250 | 0.120 | +0.111 (+36.4) | −0.020 (−11.3) |

So a QB on the fallback loses nothing measurable against a state of his own, and gains a lot over half. For RB, WR and TE the state matters (last row), and they have it.

### What changed in the code

- **`returns.absence`** returns the no-game-missed state (`ruled_out_state`); `returns_fit.season_rows` builds its training rows.
- **His own later weeks** are scaled by the curve exactly as an absent player's are (`Returns.adjust` → `waivers.returns_adjust` → the card, the drop, bids and trades). This week stays our mean × his chance of playing.
- **One rule for a target and his drop.** Free agents go through the same two steps as my players: the curve where a state exists, else the fallback. A Doubtful free agent no longer counts in full against my discounted drop. A ruled-out free agent with no game missed can now be a stash.
- **Teammates.** A player who has missed no game has no "during" games, so a fill-in's share is not marked inflated on no evidence (tested).
- **A live board after his game** (the week is still on). Two fixes that came with this state:
  - Hurt in this week's game and ruled out: the state is the one going into next week, and this week (already played) counts as played.
  - Back from an absence in this week's game: he is no longer counted as absent. Before, he kept a "chance of being back" all week (11 players on today's board, Kincaid and Woody Marks among them). His fill-ins' share now falls for certain (`Returns.returned`), not by a chance.
- **A confirmed reserve list with 0 served after a missed game** (he was still on last week's report) now reads the placement cells too.
  History for exactly that state (334 spells): 37% back by the fifth game, 56% by the seventh. The placement cells say 21% and 38%, the old cell said 61% and 77%.
  Brier 0.147 against 0.157 (gain +0.010, z = +0.9): better for a new placement (z = +2.3), a little worse for one already a week old (z = −1.5). The truth is in between; see open issues.

### Live check (cached data of Mon 30 Nov, Week 12 still on; network blocked)

27 players league-wide are in the new state: 16 ruled out for Week 12 after playing Week 11, 11 hurt in Week 12's game, 4 of the 27 on a reserve list.

**The owner's roster ("Questionable at Best"): one case.**

| Brenton Strange (TE, JAX) | Wk 13 | Wk 14 | Wk 15 | Wk 16 | Wk 17 | Rest of season | As a drop (from Wk 13) |
|---|---|---|---|---|---|---|---|
| Chance of being back | 0% | 33% | 62% | 74% | 82% | | |
| In full (before Phase 2) | 9.1 | 9.1 | 9.1 | 9.1 | 9.1 | 9.46 | 9.1 |
| Half (Phase 2 constant) | 4.55 | 4.55 | 4.55 | 4.55 | 4.55 | 5.52 | 4.55 |
| **Curve (now)** | 0.0 | 3.0 | 5.6 | 6.7 | 7.5 | **5.93** | **5.03** |

- **Waivers call, before and after: "Claim Lemon for $1, drop Strange"** (+4.7 a week before, +4.6 now). The measured curve agrees with what the constant said for this case: over five games it averages about half.
- If the proxy for "hurt in the game" is nearer the truth (19% back next game, 59% the one after), Strange would be worth about 6.7 from Week 13. Lemon (9.65) still beats him by 2.9, so the call holds either way.
- Lemon's own value moved 9.24 → 9.65: Dontayvion Wicks, whose return would cut Lemon's targets, is on IR with 0 served, and his chance of being back by Week 16 fell from 69% to 22% (the measured figure for that state is in between).
- Lineup, matchup odds and trade suggestions: unchanged. No warnings.

**Other rosters and free agents (trade weeks, Weeks 12–17).**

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
| A.J. Brown, WR NE | IR, hamstring | reserve list, 0 served | 0 every week | 0, 0, 0, 0, 1.2, 1.8 |
| Brock Purdy, QB SF | Out, ankle | fallback (QB) | 0, 10.5, 9.7, 10.1, 9.4, 10.1 | 0, 5.0, 9.6, 13.4, 14.8, 17.4 |
| Deshaun Watson, QB CLE | Out, knee | fallback (QB) | 15.2, 7.1, 7.4, 7.4, 7.6, 7.5 | 15.2, 3.4, 7.3, 9.8, 11.9, 13.0 |
| Lamar Jackson, QB BAL | IR, thumb | fallback (QB) | 0 every week | 0.3 in Wk 17 only |
| Woody Marks, RB HOU | none | back in Wk 12 | 9.0, 3.8, 5.6, 7.1, 8.0, 8.4 | 9.0, 8.3, 9.2, 9.2, 9.2, 9.2 |
| Dalton Kincaid, TE BUF | none | back in Wk 12 | 6.3, 6.3, 7.7, 8.2, 8.6, 8.7 | 6.3, 8.9, 9.3, 9.3, 9.3, 9.3 |
| David Montgomery, RB HOU | none | fill-in; Marks is back | 10.4, 8.3, 7.4, 6.4, 6.1, 5.7 | 10.4, 5.1, 5.1, 5.1, 5.3, 5.2 |
| Konata Mumpfield, WR LA | none | fill-in for Nacua (IR, 0 served) | …, 6.4, 6.1 in Wks 16–17 | …, 8.3, 8.0 in Wks 16–17 |

- 17 of the 165 players in the trade universe changed. The free-agent WR replacement level moved 9.53 → 9.83 (returned free agents count in full again); the other positions did not move.
- Of the 27 players in the new state, 11 are in the trade universe (rostered in this league or a top free agent) and are in the table. The other 16 are deeper free agents (Jahan Dotson, Kayshon Boutte, Juwan Johnson, Tyler Higbee, Jalen Royals, Luke McCaffrey, Zonovan Knight; Justin Herbert and Drake Maye, QBs on the fallback; and others).
- None of them ranks as a target or a stash on the owner's Waivers list this week.
- Future lineups reads the card: Strange shows 0.0 for Week 13 there (9.1 before). The lineup it would set is the same in all five coming weeks.

**Time added:** none that can be measured. `waivers.build` 7.4 s → 7.7 s and the trades block 13.3 s → 14.0 s in one run each, with another job on the machine; the owner's board 84 s → 87 s.

### Tried, and what happened

- **A body-part level across positions** (status → + position → + body part for all positions → + both), no-game-missed family only: Brier +0.0011 (0.7%, z = 2.5), better in five of six seasons and on 2026 (z = +1.3); concussions move from 74% to 77% said against 83% back. It passes the bar on calibration. **Not adopted in this job**: the brief fixed the ladder, and its points test has not been run. Recommended as the next step (it is the owner's case: a concussion).
- **Weaker shrinkage for the new family** (40 or 20 pseudo-rows instead of 80): +0.0003 (z = 1.3) and +0.0001 (z = 0.1). Dropped.
- **"Chance he plays game j" instead of "back by game j"** (it prices a second injury after the return): raw MAE 3.02 against 3.19 for the curve and 3.11 for half (z = +2.3 against half; with a points-when-back factor, 2.99, z = +4.1). Better on raw points, but it would put absent players on a different scale from the healthy players they are compared with, whose later weeks count in full. Not adopted here; the general fix (every player's later weeks × what a healthy player delivers) belongs in `model.py`. The 1+ games missed family shows the same pattern (raw: curve 3.19, half 3.09, "plays" 3.07).
- **Questionable as an absence:** no (table above).
- **The old IR cells for a new placement:** Brier 0.201 against 0.118 for the placement cells (z = 6.7). Dropped.
- **A full refit on today's download:** not done (Week 12 half published; see "How it is fitted").

### Tests and mutation check

New and changed tests are in `tests/test_returns.py`, `tests/test_waiver_streams.py` and `tests/test_trades.py`.
26 rules were broken one at a time in a scratch copy (the state, Questionable, a coach's decision, point-in-time, the four-game floor, the families, censoring, the teammate side, the live rules, the training rows, the fallback, no double scaling, targets and drops); each made at least one test fail, and the unbroken copy passes.
The offline gate runs 900 tests. Two of them, in `tests/test_offline.py`, hold the rule this job replaced (a QB counted half when Out; every card equal to the unadjusted value). That file was outside this job, so the change it needs is in the hand-over, not made here.
Tests replaced because the rule they held was replaced:
- `test_returns`: "not absent when he played last" (Week 6 of the fixture is now the no-game-missed state).
- `test_waiver_streams`: the tests that held "Out counts half, a reserve list nothing" now hold the measured curves; the drop test for player "9" (Out, no game missed) now expects his own return curve.
- `test_trades`: the same two constants in three tests.

### Open issues

- **A status left over from the game he was hurt in** is read as "out for the next game" (see Decisions). Testable once the ledger has a season of Sleeper statuses.
- **A confirmed reserve list counts its four-game floor from games served off the report**, not from the placement. A player on IR for weeks who is back on the report (0 "served") gets four more games of nothing, before and after this change. The fix: count games since the placement (weekly rosters in history; on a live board, games missed in the spell).
- **A confirmed reserve list with 1+ served still reads the off-report cells**, which are too fast for real placements (61% by the fifth game against about 14–24%).
- **QBs and kickers are on the fallback.** For QBs it costs nothing measurable (table above), but a QB already out for weeks restarts the count from this week.
- **Every player's later weeks are counted in full**, though a healthy player delivers 91% falling to 78% of his level. That is why raw points favour any low rule. It belongs in `model.py`.
- **League odds, Future lineups and Coming weeks** still use their own absence rules (`league_sim.py`: half when Out or Doubtful; `future.py` and `coming.py`: a reserve list out for every week shown). Future lineups reads the card, so Strange now shows 0 in Week 13 there; the other two don't follow the curve.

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
