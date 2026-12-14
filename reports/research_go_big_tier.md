# A "Go big" tier above "Go for it": can anything dated pick the massive-bid player? (14 Dec 2026)

**Owner (14 Dec 2026):** "This should be a 'go for it' type player. The go big is where you put in a
lot of faab. Like really a lot. The go for it type is ollie gordon and jcm. Last year there was a
player who went for over 100 fab in our league. That's go big."

Research only. Nothing is wired. Script: `scripts/dev/faab_breakouts/gobig.py` (numbers in
`scripts/dev/faab_breakouts/out/gobig.json`); it builds on `reports/research_faab_breakouts.md`.

## Answer in short

- **Go big outcomes are real and rare.** Of the free agents who earn a Go for it flag, 14% go on to
  score like a top-12 RB / top-24 WR / top-8 TE for the rest of the season: **4.5 a season
  league-wide** (27 in 2021–26), and **under one RB a season** (4 in six seasons).
- **Nothing dated separates them from an ordinary Go for it player.** 43 fixed-threshold signals and
  17 combinations were defined; the 50 that fired often enough were tested on 191 flags. None
  passes: the best is z 2.7 pooled, where 50 tests need about 3.3. A 14-input model, each season predicted from earlier ones, ranks them barely better
  than chance (AUC 0.62; its top fifth hit 22% against a 16% base).
- **The signals the league pays for don't work.** A starter on a reserve list, a big vacated share,
  a single heir, a heavy first game, red-zone work, a good offence, a high rank inside the starter
  cut: all level with the base rate or below it. Even knowing after the fact that the starter missed
  3 of the next 4 games doesn't help (10% Go big against 20%).
- **Best dated proxy: a rookie.** A Go for it flag on a rookie was a Go big outcome **33%** of the
  time (7 of 21; other flags 12%; z 2.7; better in 4 of the 5 seasons it fired; 3.5 a season; two in
  three are false alarms). It is a receiver effect: rookie WR/TE 6 of 11, rookie RB 1 of 10. On this
  league's real free agents: 8 of 22 (36%) against 15%. Suggestive, not proven.
- **This league's $100+ claims are not this.** Of the five claims over $63, our model flagged two
  the week they were claimed (Guerendo, Marks). One of the five was a Go big outcome (Nacua, never
  flagged: a Week 2 claim on one game). The two biggest RB bids were reserve-list heirs (Guerendo
  $201, Benson $150); that class has **0 Go big outcomes in 15 on this league's free agents** and
  1 in 25 league-wide.
- **A $100+ bid is not supported by the data.** A Go big outcome is worth about 46 points over the
  startable cut. At what this league pays for an ordinary claim ($0.75 a point) that is $34; at the
  price of every paid claim ($1.03) $47. And you can't pick him: the best proxy is right one time in
  three, so its expected worth is $20–29. $100 on every rookie flag would cost $3.60 a point.
- **$100 isn't needed to win these either.** On Go for it flags $50 won 96% and $100 won 99%. In the
  three true frenzies (Nacua $250, Guerendo $201, Benson $150 with a second $150 bid) $100 and $150
  both lost.
- **What I'd build:** no automatic Go big tier. A "higher ceiling" mark on rookie Go for it rows,
  with the bid lifted to the 90th percentile of similar claims instead of the 75th (about $50 for an
  RB, $27 for a receiver), and the honest rate beside it. A truly massive bid stays the owner's
  call; the page should show what it has cost and returned here.
- **Side finding that changes the Go for it card:** the earlier report's free-agent proxy counted
  rostered stars as free agents in Weeks 2–3 (Kelce, Ekeler, A.J. Brown, Jefferson). Corrected, a
  Go for it flag is a season-long starter **18%** of the time, not 21% (RB 17%, not 23%); "held the
  job in 3 of his next 4" is unchanged at 57%. `go_big.RATE` on `claude/go-big` quotes the old
  numbers.

## 1. The target

**Go for it flag** (as built on `claude/go-big`): the first week of a season a player's value on our
model ranks as a 12-team starter (RB top 24, WR top 36, TE top 12) on any row, kept when he is a
free agent that week. Our value is the own model fitted only on earlier weeks.

**Free agent, league-wide:** the dated proxy of the earlier report (FantasyPros rest-of-season rank
on his row the week before outside RB 45 / WR 60 / TE 16, or no rank), with one fix. When last
week's row has no rest-of-season rank (no scrape yet in Weeks 2–3), the preseason rank now stands
in; before, those players all counted as free agents. Against this league's rosters, 82% of the
fixed proxy's flags were really free (66% before).

**Go big outcome:** from the flag week to Week 17 he played at least half of his team's games (3+),
and his points a game in the games he played rank RB top 12 / WR top 24 / TE top 8 among players at
his position who also played half of those weeks. It needs 3+ team games left, so Week 16–17 flags
(17 of 208) are left out. A second outcome, 40+ points over the startable cut for the rest of the
season, is reported beside it.

| Flags, 2021–26 | Flags | A season | Go big | A season | Rate | Held 3 of next 4 | Season-long starter | Points over the cut: Go big / the rest |
|---|---|---|---|---|---|---|---|---|
| All | 191 | 32 | 27 | 4.5 | 14% | 57% | 18% | 45.6 / 12.6 |
| RB | 59 | 10 | 4 | 0.7 | 7% | 58% | 17% | 46.0 / 15.4 |
| WR | 71 | 12 | 13 | 2.2 | 18% | 47% | 20% | 45.5 / 11.1 |
| TE | 61 | 10 | 10 | 1.7 | 16% | 69% | 16% | 45.6 / 11.3 |

- By season (flags, Go big): 2021 42, 5; 2022 33, 3; 2023 21, 3; 2024 33, 3; 2025 33, 10;
  2026 (to Week 14) 29, 3.
- The four RBs: Michel 2021 (Week 14), Walker 2022, Elliott 2023 (Week 14), Dowdle 2025. Each had
  the team's lead back out; so did 31 RB flags that were not Go big.
- Receivers: St. Brown, Rice, LaPorta, Dike, Fannin, Loveland, Wilson, Washington, Jonnu Smith,
  Engram and others. Most took a job with nobody out (14 of 23).
- On this league's real free agents (2023–26): 161 flags, 41 a season; 28 of 151 Go big (19%).

**This league's undrafted $50+ claims against the two tiers:**

| Season, week | Player | Bid | Teams (2nd bid) | Go for it flag | Our rank that week | Go big outcome | Points over the cut |
|---|---|---|---|---|---|---|---|
| 2023 W2 | Puka Nacua WR | $250 | 1 | never | 64 | **yes** (11th, 17.7 a game) | 115.8 |
| 2024 W14 | Isaac Guerendo RB | $201 | 4 ($48) | that week | 16 | no (13th, 3 of 4 games) | 20.5 |
| 2025 W4 | Trey Benson RB | $150 | 5 ($150) | never | 30 | no (1 game) | 0.0 |
| 2023 W16 | Rashid Shaheed WR | $100 | 2 ($25) | Week 2 | 30 | too late to grade (2 games) | 7.3 |
| 2025 W5 | Woody Marks RB | $87 | 3 ($77) | that week | 23 | no (36th) | 16.1 |
| 2026 W4 | Kenyon Sadiq TE | $57 | 2 ($25) | never | 23 | no | 0.0 |
| 2024 W16 | Brenton Strange TE | $52 | 1 | never | 16 | too late to grade | 0.0 |
| 2026 W8 | Jonah Coleman RB | $52 | 6 ($20) | never | 26 | **yes** (6th, 19.6 a game) | 49.9 |
| 2024 W2 | Isaiah Likely TE | $51 | 3 ($26) | never (by then) | 13 | no | 7.7 |
| 2026 W5 | Emanuel Wilson RB | $51 | 7 ($27) | that week | 21 | no (4 of 9 games) | 5.2 |
| 2023 W3 | Nico Collins WR | $50 | 4 ($25) | Week 2 | 24 | **yes** (17th) | 78.9 |

- 3 of 11 were Go big outcomes; 1 of the 5 over $63.
- The market's massive bids are three different things: one game from an unknown rookie (Nacua), a
  starter gone for the season with one heir (Guerendo, Benson), and a playoff-week all-in (Shaheed).
  Only the first paid.
- Benson and Nacua were never Go for it flags on our history rows. Benson's row didn't know Conner
  was on a reserve list (the earlier report's side finding; live builds read Sleeper's status).
  Nacua had one game.

## 2. Signals tested

All on the flag week's row: fixed thresholds, set before looking at outcomes, nothing fitted. Each
rule is compared with the flags it doesn't fire on (two proportions). "Seasons" is seasons where the
rule's rate was at or above that season's base rate, of the seasons it fired in.

**All flags (191; base 14%). 50 rules tested (8+ flags on each side); the top of the table and
the ones the brief named:**

| Signal | Flags | A season | Go big | Rate | Rest | z | Seasons | Points over the cut (rule / rest) |
|---|---|---|---|---|---|---|---|---|
| Rookie | 21 | 3.5 | 7 | 33% | 12% | 2.7 | 4/5 | 26.4 / 16.2 |
| Rookie or second year, top-100 pick | 17 | 2.8 | 6 | 35% | 12% | 2.6 | 4/6 | 24.8 / 16.5 |
| Drafted in the top 100 | 80 | 13.3 | 17 | 21% | 9% | 2.4 | 4/6 | 19.7 / 15.5 |
| Poor offence (implied under 20) | 38 | 6.3 | 9 | 24% | 12% | 1.9 | 6/6 | 20.0 / 16.6 |
| Age 24 or under | 55 | 9.2 | 11 | 20% | 12% | 1.5 | 5/6 | 19.0 / 16.6 |
| Weeks 2–5 | 73 | 12.2 | 13 | 18% | 12% | 1.1 | 3/6 | 21.8 / 14.5 |
| Starter out (a key teammate) | 54 | 9.0 | 8 | 15% | 14% | 0.2 | 4/6 | 18.4 / 16.9 |
| Starter out, short (not on a reserve list) | 38 | 6.3 | 6 | 16% | 14% | 0.3 | 4/6 | 17.4 / 17.3 |
| Starter out, on a reserve list | 16 | 2.7 | 2 | 12% | 14% | −0.2 | 2/6 | 20.7 / 17.0 |
| Big vacated share (55%+ carries / 30%+ targets) | 40 | 6.7 | 5 | 12% | 15% | −0.3 | 3/6 | 17.8 / 17.1 |
| Full-time snaps last game | 54 | 9.0 | 8 | 15% | 14% | 0.2 | 4/6 | 16.6 / 17.6 |
| Lead share last game | 59 | 9.8 | 9 | 15% | 14% | 0.3 | 3/6 | 17.0 / 17.4 |
| Big game (10+ over the cut) | 28 | 4.7 | 4 | 14% | 14% | 0.0 | 2/6 | 18.2 / 17.1 |
| Expected points last game 15+ | 39 | 6.5 | 5 | 13% | 14% | −0.3 | 3/6 | 16.0 / 17.6 |
| High in the cut (RB top 12 / WR top 24 / TE top 8) | 34 | 5.7 | 4 | 12% | 15% | −0.4 | 2/6 | 17.8 / 17.2 |
| A gamble sign on the page | 119 | 19.8 | 16 | 13% | 15% | −0.4 | 2/6 | 16.7 / 18.3 |
| Heavy last game (18+ touches / 9+ targets) | 56 | 9.3 | 6 | 11% | 16% | −0.9 | 1/6 | 16.2 / 17.7 |
| Experts rank him a starter this week | 69 | 11.5 | 8 | 12% | 16% | −0.8 | 1/6 | 17.7 / 17.1 |
| Depth chart: listed first | 102 | 17.0 | 12 | 12% | 17% | −1.0 | 3/6 | 15.6 / 19.2 |
| Red-zone touches last game 3+ | 31 | 5.2 | 2 | 7% | 16% | −1.3 | 0/6 | 14.3 / 17.9 |
| Experts' backfield share 50%+ (RB) | 34 | 5.7 | 2 | 6% | 16% | −1.5 | 1/6 | 17.2 / 17.3 |
| Single heir (our top back / receiver there) | 77 | 12.8 | 7 | 9% | 17% | −1.6 | 1/6 | 18.1 / 16.7 |
| Our value 3+ over the starter cut | 16 | 2.7 | 0 | 0% | 15% | −1.7 | 0/3 | 13.4 / 17.6 |
| Good offence (implied 24+) | 84 | 14.0 | 7 | 8% | 19% | −2.0 | 2/6 | 15.0 / 19.1 |
| RB | 59 | 9.8 | 4 | 7% | 17% | −2.0 | 2/6 | 17.5 / 17.2 |

- **Nothing passes.** The 2-SE bar with 50 tests needs z near 3.3; the best is 2.7. "4 of 6 seasons"
  is met by the top three, but on 2–8 flags a season.
- **The only family with lift is youth and draft capital.** It is the same thing the prospect model
  found for keepers. On this league's real free agents (overlapping sample, 2023–26): rookie 8 of 22
  (36% against 15%, z 2.3); first or second year 14 of 44 (32% against 13%, z 2.7); rookie or second
  year from the top 100, 8 of 20 (40% against 15%, z 2.7).
- **It is receivers.** Rookie WR/TE flags: 6 of 11 Go big (z 3.4 of 40 tests; 4 of 11 scored 40+
  over the cut against 7%). Rookie RB flags: 1 of 10.
- **RB (59 flags, 4 Go big):** all four had the lead back out (4 of 35 against 0 of 24, z 1.7).
  Starter on a reserve list: 2 of 13 (15% against 4%, z 1.4); 3 of 13 scored 40+ over the cut.
  Top-100 pick: 3 of 20 (z 1.8). With four outcomes no RB rule can pass.
- **Higher inside the cut is not better.** RB top 12 this week: 0 of 9. Our value 3+ over the cut:
  0 of 16. Those are one-week spikes (a starter out for a game), not new jobs.
- **Week of season:** early flags earn more points simply because more weeks are left (Weeks 2–5:
  21.8 over the cut against 14.5, z 2.6; Weeks 10+: 11.7 against 19.4, z −3.0). The rate of Go big
  outcomes is the same early and late.
- **Hindsight ceiling.** Of 54 flags with the starter out, he really missed 3 of the team's next 4
  games on 29. Their Go big rate: 10%, against 20% when he came back sooner. A reserve list does
  predict the absence (88% missed 3 of 4 against 39%), but a long absence does not make a Go big
  player. Better absence news would not fix this.
- **Model ceiling.** Ridge logistic on 14 inputs (value over the cut, position, expert ranks, snaps,
  starter out, reserve list, draft capital, age, week, implied total, last game), 2023–26 each
  predicted from earlier seasons: AUC 0.62; top 10% 3 of 11, top 20% 5 of 23, top third 10 of 38,
  against a base of 16%.

**The market's own class, flag or not: an RB whose lead back (40%+ of the carries) is on a reserve
list, and who is our top back on the team.**

- League-wide: 25 gradable cases in six seasons (4.2 a season); 11 were Go for it flags that week.
  **1 Go big outcome (Walker 2022)**, 3 with 40+ points over the cut, 12% season-long starters, 15.6
  points over the cut on average (RB flags: 17.5). The starter missed 3 of the next 4 every time.
- This league, real free agents: 22 cases, half claimed. Winning bids: median $25, 75th percentile
  $50, 90th $150, top $201. **0 Go big outcomes in 15 gradable**; 11.6 points over the cut on
  average. Gordon ($25, 18.7 over the cut) is in this class.

## 3. Bids

**What this league paid on Go for it flags (real free agents, 2023–26).** A blind bid wins when it
beats the winning bid or nobody claimed him.

| Class | Flags | A season | Claimed | Median / 75th / 90th / top bid | $50 wins | $100 wins | $150 wins | Go big | Points over the cut (mean) | $ a point at $50 / $100 |
|---|---|---|---|---|---|---|---|---|---|---|
| Every Go for it flag | 161 | 41 | 57% | $9 / $21 / $37 / $201 | 96% | 99% | 99% | 19% | 20.1 | 2.49 / 4.99 |
| RB flags | 58 | 15 | 66% | $16 / $35 / $50 / $201 | 93% | 98% | 98% | 15% | 22.7 | 2.20 / 4.41 |
| Rookie flags | 22 | 5.7 | 59% | $20 / $36 / $87 / $201 | 86% | 95% | 95% | 36% | 27.8 | 1.80 / 3.60 |
| First or second year | 48 | 12 | 58% | $16 / $36 / $76 / $201 | 90% | 98% | 98% | 32% | 25.6 | 1.95 / 3.90 |
| Rookie or second year, top-100 pick | 22 | 5.7 | 55% | $20 / $37 / $50 / $76 | 91% | 100% | 100% | 40% | 23.2 | 2.15 / 4.30 |
| Starter on a reserve list | 7 | 1.8 | 86% | $35 / $50 / $201 / $201 | 71% | 86% | 86% | 0 of 6 | 22.3 | 2.25 / 4.49 |

- **$100 and $150 win almost everything, because almost nothing needs them.** One flag in 161 went
  for more than $100. The frenzies they would have lost: Nacua ($250), Guerendo ($201), Benson (two
  teams at $150).
- **What a point costs here:** $0.75 on ordinary paid claims (under $30), $1.03 over every paid
  claim, $2.24 on the $30+ claims, $3.67 on the $50+ ones (earlier report).
- **What a Go big outcome is worth:** 45.6 points over the startable cut on average (top: Nacua 116,
  Dowdle 88, Dike 85, LaPorta 82). That is $34 at the ordinary price and $47 at the all-claims
  price. A sure thing at $100 would cost $2.19 a point.
- **And he is not a sure thing.** The best proxy's expected points are 26–28 over the cut: $20–29 of
  ordinary claims. That is inside the Go for it band (75th percentile $36).
- **Unspent FAAB doesn't rescue the case.** At season end the median team here had $25 left; 31% had
  $50+ and 14% had $100+. For most teams $100 on one player is $100 not spent on four or five
  ordinary starters.
- **When a big bid is defensible:** as a share of what's left and what's coming. FAAB is worthless
  after Week 17, so late in the season the right bid is most of what's left on anyone who starts for
  me in the playoffs (Shaheed's $100 was this). That is a "use it or lose it" rule, not a Go big
  player, and `stakes.py` already prices weeks by what they decide.

## 4. Recommendation (for the owner to decide; nothing is wired)

1. **No "Go big" row that tells me to bid $100+.** The data can't find the player, and the price is
   three to five times an ordinary claim per point even when it does.
2. **A "higher ceiling" mark on a Go for it row** when he is a **rookie** (optionally: or a
   second-year top-100 pick). Shown above the other Go for it rows.
   - Words: "Rookie taking a starter's job. 1 in 3 like him scored like a top starter for the rest
     of the season (other Go for it players: 1 in 8). 2 in 3 did not."
   - Bid: the 90th percentile of similar claims instead of the 75th, capped at my FAAB left. Today
     that is about $50 for an RB and $27 for a receiver. On rookie flags here $50 won 86% and $75
     won 91%.
   - About 3–6 a season in this league. It is display with a measured rate (as `spikes.RATE`), not
     a model input; it does not pass the 2-SE bar and the card should not claim it does.
3. **A line on a reserve-list heir's Go for it card:** "The league has paid $25 at the median and up
   to $201 for backs like this; 1 in 25 became a top-12 back." It is the one place the frenzy is
   predictable, and the one place it has not paid.
4. **Correct the Go for it card's rates** (`go_big.RATE` on `claude/go-big`): season-long starter
   RB 17%, WR/TE 18% (not 23% / 20%); held the job RB 58%, WR/TE 57% (not 60% / 58%).
5. **If the owner still wants a true Go big button,** make it his call with the facts beside it: a
   manual "all in" on any Go for it row that sets the bid to beat the league's record for the class
   and shows "5 claims over $63 here since 2023: 1 season-long starter".

**Limits.** 27 Go big outcomes, 4 at RB: a rule would need to be very strong to show. The proxy
drops free agents the experts rank highly (it catches 68% of this league's real free-agent flags).
The flag row carries that week's final injury report and an expert-rank scrape dated before the
game, both up to four days after the waiver run. History rows don't see the reserve list (earlier
report), so some heirs never flag; the heir class above is tested without the flag for that reason.
One league's prices, four seasons.

**Backlog note (not added here; `BACKLOG.md` is off limits for this job):** the owner's 14 Dec words
belong in §3 with this report as the evidence, plus two tests: the rookie mark again after 2027 (two
more seasons of flags), and the Week 2 one-game class (Nacua, Likely, Dobbins), where no flag can
fire today.

## Scripts

`scripts/dev/faab_breakouts/` (numpy offline; reads the shared `.cache`):
- `panel.py` now also writes every absent teammate and the row's game and depth inputs (fields
  added; no existing field changed).
- `gobig.py` (after `own_walk.py`, `panel.py`, `league_tx.py`, `league_recon.py`): flags, the Go big
  outcome, every signal table, the heir class, the model ceiling, this league's bids →
  `out/gobig.json`. About 15 seconds.
