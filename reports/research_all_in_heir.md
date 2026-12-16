# All in: a stud lead lost early with one clear heir. Does it pick the season changers? (16 Dec 2026)

**Owner (16 Dec 2026):** "All in is like when jamyr gibs gets an injury in week 2 next season and the clear option 2 is pacheco with vaki also out. It happens more on rb's. But like jamar chase missing would do the same with tee Higgins. But he would be drafted. All in happens I feel once maybe twice a season."

Research only; nothing on the live board changed. Script `scripts/dev/allin/all_in_heir.py` (`register`, `run`), numbers in `scripts/dev/allin/out/all_in_heir.json`, registry `reports/registry/all_in_heir_20261216.jsonl` (the primary and eight diagnostics committed in e9b15be before any event was scored; `hindsight_ceiling` added after the first results, marked post-hoc).

## Verdict
**No. The trigger fires as often as the owner feels (1.2 a season), but its heirs are not season changers: 0 of 13 scored like a top-12 back to Week 17 (95% interval 0–23%), 1 of 13 held a starting job.** The registered bar was a rate of 25%+ with the interval above 4%; it is not met, and no variant comes close. The heirs of stud leads do no better than heirs in general (10%, and 2 of 54 among likely free agents, the Go big report's 1 in 25).

## 1. Results (2016–26, league-wide, full-PPR points)

| Variant | Cases | A season | Likely free agent | Go big | Rate (95% interval) | Season-long starter | Points a game to Week 17 (mean / median) | Over the lead's absence (mean / median) | First game (mean / median) | Weeks top 12 / top 24 | Games / team games left |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **`primary`** (RB, top-12 lead, Weeks 1–10, only healthy heir) | 13 | 1.18 | 9 (0 Go big) | **0** | **0% (0–23%)** | 1 | 6.0 / 6.7 | 8.7 / 6.7 | 10.2 / 8.4 | 0.6 / 1.3 | 9.2 / 10.9 |
| `free_agent` (primary, heir likely unrostered) | 9 | 0.82 | 9 | 0 | 0% (0–30%) | 0 | 5.0 / 3.8 | 7.5 / 4.0 | 9.8 / 6.5 | 0.6 / 1.0 | 9.2 / 11.6 |
| `no_single` (any most-used backup) | 19 | 1.73 | 12 (0) | 0 | 0% (0–17%) | 2 | 6.7 / 6.8 | 8.6 / 8.1 | 9.3 / 7.7 | 0.9 / 1.8 | 9.2 / 10.9 |
| `top24` (lead in the top 24) | 23 | 2.09 | 14 (0) | 1 | 4% (1–21%) | 4 | 7.4 / 6.8 | 9.6 / 9.5 | 11.2 / 11.2 | 1.0 / 2.6 | 9.3 / 11.0 |
| `any_week` | 16 | 1.45 | 9 (0) | 1 | 6% (1–28%) | 2 | 6.9 / 6.8 | 9.2 / 7.4 | 11.1 / 10.1 | 0.7 / 1.4 | 8.2 / 9.8 |
| `reserve_only` (no third-straight-Out route) | 9 | 0.82 | 7 (0) | 0 | 0% (0–30%) | 0 | 6.0 / 6.7 | 8.5 / 6.7 | 11.4 / 10.1 | 0.7 / 1.4 | 10.1 / 11.4 |
| `wr` | 4 | 0.36 | 3 (0) | 0 | 0% (0–49%) | 0 | 10.5 / 11.2 | 12.1 / 12.6 | 10.7 / 10.3 | 1.5 / 2.2 | 5.8 / 10.2 |
| `te` | 7 | 0.64 | 7 (1) | 1 | 14% (3–51%) | 0 | 5.7 / 4.9 | 5.7 / 5.0 | 6.3 / 7.1 | 0.7 / 1.3 | 7.6 / 11.1 |
| `any_lead` (control: any 40% lead back, any week) | 114 | 10.36 | 54 (2) | 11 | 10% (6–16%) | 19 | 8.5 / 8.2 | 9.9 / 9.6 | 11.0 / 8.6 | 1.0 / 2.2 | 7.0 / 8.7 |

- **Go big** = the Go big report's outcome: from the event week to Week 17 he plays max(3, half) of his team's games and his points a game rank RB top 12 (WR 24, TE 8) among players who played half of those weeks. **Season-long starter** = an RB24 / WR36 / TE12 week in max(3, half) of the games left (`go_for_it.season_outcome`'s form).
- **Cases a season, primary:** 2016 0, 2017 1, 2018 0, 2019 1, 2020 1, 2021 4, 2022 2, 2023 0, 2024 2, 2025 1, 2026 1. Likely free agent: 0, 1, 0, 1, 1, 3, 1, 0, 2, 0, 0 (0.8 a season).
- **Against the comparisons:**

| | Go big | Season-long starter | First game (mean / median) | Points a game |
|---|---|---|---|---|
| This trigger (primary) | 0 of 13 | 1 of 13 (8%) | 10.2 / 8.4 | 6.0 to Week 17; 8.7 over the absence |
| Heirs in general (`any_lead`) | 11 of 114 (10%); likely free agents 2 of 54 (4%) | 19 of 114 (17%) | 11.0 / 8.6 | 8.5; 9.9 |
| Go big report: reserve-list heir, our top back, 2021–26 | 1 of 25 (4%) | 12% | – | – |
| Go for it RB flag (`go_for_it.RATE`) | 7% | 17% | – | – |
| Stash "if he sits": RB backup's first game, 2021–26 (`research_stash_if_sits.md`) | – | – | 13.9 / 10.8 (n 111) | lead's healthy number 10.9 |

- **A stud's heir does worse, not better.** Inside the control: lead in the top 12, 1 of 24 Go big (4%); other leads 10 of 90 (11%). Only one healthy backup: 8 of 78 (10%) against 3 of 36 (8%). Weeks 1–10: 4 of 77 (5%); later 7 of 37 (19%, a shorter window to hold). None of the three conditions lifts the rate.
- **Why (the 19 `no_single` cases below).** A back with 75–97% of the carries leaves a backup with almost none, so "most used" names a fullback or a third-stringer (Armah not Mike Davis, Haskins not Vidal, McNichols). The team then signs or trades for the job (Hunt 2024, McCaffrey 2022, Hilliard 2021) or splits it. The eventual best back was the trigger's heir in 7 of 18.
- **Hindsight ceiling (post-hoc):** even choosing the team's best back from the event to Week 17 after the fact, 3 of 18 were Go big (17%, 6–39%), and only one of those was a healthy back on the roster that week (McKinnon 2017, the less-used of two); the others were Chubb returning and McCaffrey arriving by trade. Season-long starters with hindsight: 4 of 18 (Mike Davis 2020, McCaffrey 2022, Hunt 2024, Allen 2026).

**Every case (stud lead, Weeks 1–10; "only one" = in the primary):**

| When | Lead (team, rank on prior 4, share of backs' carries) | Ruled out by | Heir (share) | Next healthy back | Only one | Likely free agent | Weeks the lead missed | First game | Over the absence (games) | To Week 17 (games / left) | Rank | Weeks top 12 / 24 | Team's best back after the fact |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2017 W2 | David Johnson (ARI, RB4, 67%) | reserve list | Kerwynn Williams (31%) | Elijhaa Penny 0% | yes | yes | 15 | 2.2 | 4.0 (15) | 4.0 (15/15) | 75 | 0 / 0 | Kerwynn Williams 4.0 (RB75) |
| 2017 W5 | Dalvin Cook (MIN, RB10, 76%) | reserve list | Latavius Murray (14%) | Jerick McKinnon 10% | no | no (RB13 last season) | 12 | 6.3 | 12.6 (12) | 12.6 (12/12) | 18 | 5 / 6 | Jerick McKinnon 13.8 (RB12) |
| 2017 W10 | Ezekiel Elliott (DAL, RB1, 88%) | reserve list (suspended) | Rod Smith (6%) | Alfred Morris 6% | no | yes | 6 | 6.9 | 12.5 (6) | 11.6 (7/8) | 25 | 1 / 3 | Rod Smith 11.6 (RB25) |
| 2018 W4 | Devonta Freeman (ATL, RB9, 60%) | Out, 3rd game | Tevin Coleman (70%) | Ito Smith 19% | no | no (RB18 to date) | 1 | 10.7 | 10.7 (1) | 11.8 (13/13) | 24 | 2 / 6 | Tevin Coleman 11.8 (RB24) |
| 2019 W6 | Saquon Barkley (NYG, RB8, 81%) | Out, 3rd game | Jon Hilliman (27%) | Elijhaa Penny 0%; out: Wayne Gallman | yes | yes | 1 | 3.5 | 3.5 (1) | 3.5 (1/11) | – | 0 / 0 | – |
| 2020 W3 | Christian McCaffrey (CAR, RB2, 88%) | reserve list | Alex Armah (5%) | Mike Davis 2% | no | yes | 6 | – | 0.1 (4) | 0.5 (10/14) | 93 | 0 / 0 | Mike Davis 14.7 (RB16) |
| 2020 W3 | Saquon Barkley (NYG, RB6, 83%) | reserve list | Dion Lewis (37%) | Wayne Gallman 0% | yes | yes | 14 | 2.0 | 3.1 (14) | 3.1 (14/14) | 80 | 0 / 0 | Wayne Gallman 10.3 (RB34) |
| 2021 W6 | Christian McCaffrey (CAR, RB3, 74%) | reserve list | Chuba Hubbard (57%) | Royce Freeman 11% | yes | no (RB42 to date) | 3 | 13.5 | 12.4 (3) | 8.2 (10/11) | 48 | 0 / 3 | Chuba Hubbard 8.2 (RB48) |
| 2021 W7 | Kareem Hunt (CLE, RB9, 43%) | reserve list | D'Ernest Johnson (3%) | Johnny Stanton 0%; out: Nick Chubb | yes | yes | 5 | 24.8 | 12.3 (5) | 9.0 (9/10) | 45 | 2 / 2 | Nick Chubb 15.7 (RB11) |
| 2021 W9 | Derrick Henry (TEN, RB5, 97%) | reserve list | Jeremy McNichols (1%) | D'Onta Foreman 0% | yes | yes | 8 | 6.5 | 3.8 (6) | 3.8 (6/8) | 76 | 0 / 0 | Dontrell Hilliard 11.0 (RB31) |
| 2021 W10 | Nick Chubb (CLE, RB11, 65%) | reserve list | D'Ernest Johnson (41%) | Johnny Stanton 2%; out: Kareem Hunt | yes | yes | 1 | 22.7 | 22.7 (1) | 7.4 (6/7) | 48 | 1 / 1 | D'Ernest Johnson 7.4 (RB48) |
| 2022 W2 | Elijah Mitchell (SF, RB6, 87%) | reserve list | Jeff Wilson (60%) | Tyrion Davis-Price 0% | yes | yes | 7 | 12.3 | 9.8 (7) | 9.8 (13/15) | 34 | 2 / 6 | Christian McCaffrey 21.6 (RB2) |
| 2022 W8 | Breece Hall (NYJ, RB8, 60%) | reserve list | Michael Carter (39%) | Ty Johnson 1% | yes | no (RB29 to date) | 9 | 10.1 | 6.7 (8) | 6.7 (8/9) | 46 | 1 / 1 | Bam Knight 9.5 (RB40) |
| 2024 W3 | Isiah Pacheco (KC, RB9, 83%) | reserve list | Carson Steele (21%) | Samaje Perine 0% | yes | yes | 9 | 8.4 | 2.1 (9) | 1.9 (10/14) | 79 | 0 / 0 | Kareem Hunt 12.0 (RB24) |
| 2024 W7 | Jonathan Taylor (IND, RB8, 89%) | Out, 3rd game | Trey Sermon (38%) | Tyler Goodson 14% | yes | yes | 1 | 5.9 | 5.9 (1) | 2.3 (9/10) | 74 | 0 / 0 | Tyler Goodson 2.5 (RB71) |
| 2025 W6 | Omarion Hampton (LAC, RB11, 69%) | reserve list | Hassan Haskins (7%) | Kimani Vidal 5%; out: Najee Harris | no | yes | 7 | 3.3 | 2.9 (2) | 1.4 (5/11) | – | 0 / 0 | Kimani Vidal 11.3 (RB24) |
| 2025 W7 | Bucky Irving (TB, RB10, 75%) | Out, 3rd game | Rachaad White (46%) | Sean Tucker 10% | yes | no (RB23 to date) | 5 | 8.4 | 8.1 (5) | 6.8 (10/10) | 48 | 0 / 0 | Sean Tucker 8.0 (RB39) |
| 2025 W9 | Cam Skattebo (NYG, RB9, 60%) | reserve list | Tyrone Tracy Jr. (26%) | Devin Singletary 15% | no | no (RB28 last season) | 8 | 6.7 | 11.8 (8) | 11.8 (8/8) | 24 | 2 / 3 | Tyrone Tracy Jr. 11.8 (RB24) |
| 2026 W6 | Breece Hall (NYJ, RB12, 68%) | Out, 3rd game | Braelon Allen (60%) | Isaiah Davis 3% | yes | no (RB29 to date) | 3 | 12.4 | 18.4 (3) | 11.5 (8/8) | 23 | 2 / 4 | Braelon Allen 11.5 (RB23) |

- **WR (4 cases in 11 seasons):** Beckham 2017 → Roger Lewis (6.5 a game), Adams 2021 → Cobb (10.3), Marquise Brown 2022 → Rondale Moore (12.0, 5 games), Collins 2024 → Diggs (13.2, 3 games; drafted in round 2 here). The owner's reading holds: it almost never fires, and the real heir (a Higgins) is rostered. **TE (7):** one Go big (Ian Thomas 2018), 0 season-long starters.

## 2. This league's claims (2023–26)
RB events with the lead in the top 24, Weeks 1–10 (the wider net, so the known cases show). Bids are the claims in the event week ±1.

| When | Lead (rank) | Heir | In the primary | Rostered here | Winning bid (other bids) | Heir to Week 17 | Go big |
|---|---|---|---|---|---|---|---|
| 2023 W3 | Chubb (22) | Jerome Ford | no (lead not top 12) | free | $15 | 12.9 a game, 14 of 14, season-long starter, RB20 | no |
| 2023 W6 | Conner (23) | Emari Demercado | no | free | $17 | 7.5 | no |
| 2023 W7 | Kyren Williams (13) | Zach Evans | no | free | $10 | 0.3 | no |
| 2024 W3 | Pacheco (9) | Carson Steele | **yes** | free | $26 ($0) | 1.9 (Hunt signed) | no |
| 2024 W5 | Mixon (18) | Cam Akers | no | free | unclaimed | 5.7 | no |
| 2024 W7 | Taylor (8) | Trey Sermon | **yes** | free ($7 two weeks earlier) | unclaimed | 2.3 | no |
| 2025 W6 | Hampton (11) | Hassan Haskins | no (two backups) | free | $15 | 1.4 (Vidal 11.3) | no |
| 2025 W7 | Irving (10) | Rachaad White | **yes** | rostered ($42 in Week 5) | – | 6.8 | no |
| 2025 W9 | Skattebo (9) | Tyrone Tracy Jr. | no (two backups) | drafted rd 7, dropped | $50 ($41, $40, $28, $27, $20, $9) | 11.8, RB24 | no |
| 2026 W6 | Hall (12) | Braelon Allen | **yes** | free ($32 in Week 4) | $15 ($9, $3) | 11.5, season-long starter, RB23 | no |
| 2026 W7 | Monangai (15) | D'Andre Swift | no | drafted rd 3 | – | 15.8 | no |

- **Primary heirs here: 4 in four seasons; the league paid $26, $15, nothing and (already rostered) $42 two weeks before.** One season-long starter (Allen), none a top-12 back.
- **The league's record bids are not this trigger.** Guerendo $201 (2024): Week 14, and McCaffrey ranked RB22 on his prior four. Benson $150 (2025): Conner ranked RB33. Marks $87, Coleman $52, Wilson $51: no lead ruled out long-term. Nacua $250: one game, no lead out.
- The best return in the class was Ford at $15, with one bidder.

## 3. Recommendation
1. **No All in rule from this trigger, and no bid above the Go for it price for it.** The rate is 0 of 13 with a ceiling of 23%; after the fact the team's best back was a Go big player 3 times in 18. The Go for it price already covers the class (the league's heir claims: median $25, 75th percentile $50).
2. **All in stays the owner's button** (`go_for_it.all_in_record`): we never set the amount. If the owner wants his situation named on the row, a display-only line is honest: "Stud down, one heir. 13 like this since 2016: none scored like a top-12 back, 1 held a starting job."
3. **A hint that would have helped more than a bigger bid:** when the lead had 75%+ of the carries, say "his backup barely played; the job often goes to a signing" (Hunt, McCaffrey, Hilliard). Display only; needs its own count first.
4. **Open for the owner:** `go_for_it.tier` still calls a row all in when its price passes a quarter of the budget. That is a price label, not his situation; this research gives no reason to tie the tier to the situation. Ask him which he wants shown.

**If it is tested again (off-season, one registered idea each):**
- The heir picked by with / without's "sits" number instead of prior carries (the only form that beat the 0.7 rule at RB, z 2.1).
- The stud judged on our healthy number or preseason rank, so the game he was hurt in doesn't count against him (Chubb 2023 ranked RB22, Conner 2025 RB33 on prior-4 points).
- A lead lost between the draft and Week 1 (McCaffrey 2024 → Mason): outside this trigger, which needs a game played.

## 4. Registry (`reports/registry/all_in_heir_20261216.jsonl`)
**Primary (the only adoptable form):** RB. Lead: top 12 RB on points a game over his last 4 played games before week w (this season, then last season's; 3+ games); 40%+ of his team's backs' carries in those games (`spikes.KEY_SHARE`); ruled out long-term at week w, the first of: on a reserve list on week w's weekly roster (RES, PUP, SUS, NWT) having played one of the team's last 3 games, or listed Out for a third straight missed game; w ≤ 10. Heir: the back on the week-w roster, not on a reserve list and not Out or Doubtful, with the most carries in the team's last 4 games; every other healthy back under 15% of the backs' carries and under half the heir's share. Bar: rate ≥ 25% and the Wilson 95% interval above 4%.

| Variant | Kind | Result |
|---|---|---|
| `primary` | primary | 0 of 13: fails |
| `any_week`, `top24`, `no_single`, `reserve_only`, `free_agent` | diagnostic | 1/16, 1/23, 0/19, 0/9, 0/9: dropped |
| `wr`, `te` | diagnostic | 0/4, 1/7: dropped (too rare to test) |
| `any_lead` | diagnostic, the control | 11/114 (10%); likely free agents 2/54 |
| `hindsight_ceiling` | diagnostic, registered after the first results | 3/18 |

## 5. Limits
- 13 cases: the interval is wide (0–23%), but the bar was 25% and even hindsight reaches 17%.
- Points are nflverse full PPR (no return yards or bonuses). "Likely free agent" is a proxy (not top 45 RB on season points to date, or last season's before Week 4; not top 36 last season; not a top-100 rookie); only 2023–26 is checked on this league's rosters.
- The weekly roster is dated by game week, so a reserve-list move late in the week is read up to four days after the waiver run. The third-straight-Out route often fires as the lead is about to return (Barkley 2019, Taylor 2024); `reserve_only` drops it (0 of 9).
- Prior-4 points count the game he was hurt in, which pushes some studs out of the top 12 (`top24` catches them: 1 of 23).
- A back signed after the event is invisible to a trigger that reads last week's usage; that is the mechanism, not a data gap.
- Our own point-in-time number was not used (no rows before 2021); the Go big report tested that form on 2021–26 (1 of 25).
