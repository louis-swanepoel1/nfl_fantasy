# Season-changer pickups: would the Waivers page have caught them? (13 Dec 2026)

**Owner's question (13 Dec 2026):** "Every season, sometimes multiple times a season, a player not
drafted becomes the guy to get. Massive faab is normally dumped on him. [...] would our model be able
to identify that player in future seasons? Whether or not he was successful is not the point [...]
This app should have suggested I go aggressively for them." Named: Ollie Gordon, Jacory
Croskey-Merritt.

Research only. Nothing is wired; no existing file is changed. Scripts: `scripts/dev/faab_breakouts/`
(run order at the end). Numbers: `scripts/dev/faab_breakouts/out/results.json`.

## Answer in short

- **How many:** this league pays $30+ (12% of the $250 budget) for an undrafted RB/WR/TE about
  **10 times a season** (39 in 2023–26), and $50+ about **3 times a season** (11). Only 5 such claims
  in four seasons went over $63.
- **Did our model see them?** Mostly yes on rank, no on the bid.
  - At the run they were claimed in, our value had the player in the **top 3 free agents at his
    position for 22 of 39** (8 of the 11 at $50+), top 5 for 26. Sleeper's projection: 27 of 39.
  - One of the page's gamble signs (snap, usage, teammate out) fired on 25 of 39.
  - **The bid is the gap.** Where the lineup-impact bid was backtested for the team that won
    (`reports/bid_value.json`, 15 of the 39), its median bid was **$7 against the $42 paid**; it
    would have beaten the winner once in 15.
- **Our number isn't slow on these players.** On trigger rows our median is under the score 50–55%
  of the time, and its error is level with or better than Sleeper's (section 5).
- **No trigger fires earlier than the league pays.** The league claims on the first run after the
  game that showed the role. The edge available is the bid and the label, not the timing.
- **Best trigger: "a free agent we would start".** His value this week on our model ranks as a
  12-team starter at his position (RB top 24, WR top 36, TE top 12 among all players).
  - League-wide 2021–26, first time it fires for a player: he held a starter's workload in 3 of his
    next 4 games **58%** of the time (all free agents: 8%), scored 2+ startable games in them
    **46%** (7%), and was a season-long starter **21%** (2%). z 27 / 22 / 18; better in all six
    seasons.
  - **RB is the one the league fights over:** 60% / 56% / 23%. In this league it fires on 1.5 free
    agents a week; 65% were claimed that week, median winning bid $20, a quarter over $37.
  - **False alarms:** 4 in 10 lose the role within a month; about 4 in 5 are not season-long
    starters.
- **Bid rule from this league's history (RB flags):** $25 wins 72%, **$38 wins 85%**, $50 wins 92%.
  WR/TE flags are cheap: $15 wins 87%.
- **The league overpays for its big claims.** Its $30+ pickups cost $2.24 a point over the startable
  cut; $50+ cost $3.67; every other paid claim $0.75. They held the role no more often (49% against
  46%). "Go big" should mean "bid what wins", not "match the frenzy".
- **Gordon and Croskey-Merritt** drew $25 and $6 here, not massive bids. The owner bid $19 on Gordon
  and lost to $25 (section 3).

## 1. The target, from league history

Sleeper transactions for config.json's league and its three predecessors (2023–26; 2026 to Week 14).
Claims on a player processed within two hours are one run. No other league is cached, so the
definition is checked on this league only.

| Season | Paid RB/WR/TE claims | $30+ | $50+ | Undrafted, $30+ | Undrafted, $50+ | 3+ teams bidding |
|---|---|---|---|---|---|---|
| 2023 | 103 | 10 | 4 | 6 | 3 (Nacua $250, Shaheed $100, Collins $50) | 8 |
| 2024 | 116 | 15 | 4 | 11 | 3 (Guerendo $201, Strange $52, Likely $51) | 13 |
| 2025 | 108 | 15 | 4 | 13 | 2 (Benson $150, Marks $87) | 14 |
| 2026 (to Week 14) | 113 | 13 | 4 | 9 | 3 (Sadiq $57, Coleman $52, E. Wilson $51) | 24 |

- **Distribution of paid winning bids (440):** median $10, 75th percentile $20, 90th $31, 95th $41,
  99th $87. $30+ is the top 12%; $50+ the top 4%.
- **Season changer (market definition):** an RB/WR/TE not drafted in the league that season, won for
  $30+. 39 claims: 17 RB, 17 WR, 5 TE; 18 of them in Weeks 2–5; a mean of 2.8 teams bidding.
- 14 more $30+ claims were drafted players dropped and claimed again (Stevenson, Swift, Golden,
  Odunze...). They are left out of the target.
- **What "success" was** (kept separate, as asked): of the 39, 49% held a starter's workload in 3 of
  their next 4 games, 44% scored 2+ startable games in them, 21% were startable in half the rest of
  the season.

**League-wide target for testing (2021–26).** Bids exist only for this league, so the wider test
uses outcomes on a dated free-agent proxy:
- **Free agent proxy:** FantasyPros rest-of-season rank within position on his row the week before
  (preseason rank in Week 2) outside RB 45 / WR 60 / TE 16, or no rank. Dated a week back so the
  news can't move it. Against this league's real rosters 2023–26: 95–97% of proxy free agents were
  free; 93–95% of real free agents are caught.
- **Outcomes**, over his team's next 4 games: a starter's workload in 3+ ("held": RB 12+ carries and
  targets or 50%+ snaps; WR 6+ targets or 75%+ snaps; TE 5+ targets or 70%+ snaps); 2+ startable
  games ("start2": that week's RB24 / WR36 / TE12 score); and startable in half the rest of the
  season, 3+ games ("changer").

## 2. What we knew before each claim

Point in time: the row for the first week whose game (his team's) kicks off after the run. Our value
is the own model fitted only on earlier weeks, for every row (`own_walk.py`;
`own_model_eval.walk` predicts graded rows only). Free agents are the league's real pool, replayed
from the draft through every transaction. "Rank" is on our value × chance of playing among free
agents at his position.

Undrafted, $30+ (39). "Held" and "Start" are of his next 4 games; "Season" is startable games of
those left.

| Season | Wk | Player | Pos | Bid | Teams | Ours | Sleeper | Rank | Signs today | New signs | Lineup bid | Held | Start | Season |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2023 | 2 | Puka Nacua | WR | $250 | 1 | 5.7 | 11.0 | 20 | – | big, role |  | 4/4 | 3/4 | 10/15 |
| 2023 | 3 | Nico Collins | WR | $50 | 4 | 11.9 | 11.9 | 1 | – | big |  | 3/4 | 2/4 | 8/14 |
| 2023 | 3 | Kyren Williams | RB | $35 | 4 | 12.5 | 15.1 | 3 | snap | big |  | 4/4 | 2/4 | 8/14 |
| 2023 | 5 | Jake Ferguson | TE | $45 | 3 | 6.4 | 10.0 | 6 | – | – | 11 | 3/4 | 2/4 | 6/12 |
| 2023 | 7 | Rashee Rice | WR | $36 | 2 | 8.9 | 8.7 | 1 | – | – |  | 1/4 | 1/4 | 6/10 |
| 2023 | 16 | Rashid Shaheed | WR | $100 | 2 | 9.9 | 9.3 | 1 | – | – | 1 | 1/4 | 1/4 | 1/2 |
| 2024 | 2 | Isaiah Likely | TE | $51 | 3 | 6.7 | 8.7 | 3 | – | big, role | 1 | 1/4 | 1/4 | 4/15 |
| 2024 | 2 | J.K. Dobbins | RB | $38 | 4 | 12.1 | 11.2 | 2 | – | big, role |  | 4/4 | 2/4 | 6/15 |
| 2024 | 3 | Jerry Jeudy | WR | $31 | 1 | 8.2 | 10.7 | 8 | – | – |  | 4/4 | 1/4 | 8/14 |
| 2024 | 6 | Tank Bigsby | RB | $37 | 3 | 11.1 | 7.3 | 2 | snap, usage | big, role |  | 3/4 | 1/4 | 2/11 |
| 2024 | 8 | Jauan Jennings | WR | $31 | 2 | 0.0 | 0.0 | 117 | mate out | – |  | 3/4 | 2/4 | 3/9 |
| 2024 | 8 | Rashod Bateman | WR | $31 | 1 | 6.3 | 8.4 | 13 | – | big |  | 3/4 | 1/4 | 3/9 |
| 2024 | 10 | Jauan Jennings | WR | $31 | 4 | 8.3 | 10.4 | 5 | mate out | – | 1 | 4/4 | 2/4 | 3/8 |
| 2024 | 14 | Isaac Guerendo | RB | $201 | 4 | 11.3 | 14.4 | 1 | mate out, snap | heir |  | 3/4 | 2/4 | 2/4 |
| 2024 | 14 | Tucker Kraft | TE | $31 | 3 | 9.2 | 9.4 | 1 | – | – |  | 3/4 | 1/4 | 1/4 |
| 2024 | 16 | Brenton Strange | TE | $52 | 1 | 7.1 | 10.3 | 4 | mate out, snap | role | 11 | 1/4 | 0/4 | 0/2 |
| 2024 | 16 | Jerome Ford | RB | $45 | 2 | 12.9 | 12.5 | 2 | mate out, usage | big, heir | 0 | 1/4 | 1/4 | 1/2 |
| 2025 | 4 | Trey Benson | RB | $150 | 5 | 8.9 | 14.3 | 1 | mate out, snap | heir, role |  | 1/4 | 0/4 | 0/13 |
| 2025 | 4 | Tre Tucker | WR | $38 | 2 | 9.0 | 10.8 | 7 | usage | big |  | 4/4 | 1/4 | 2/13 |
| 2025 | 5 | Woody Marks | RB | $87 | 3 | 10.5 | 10.9 | 3 | snap, usage | big, role |  | 3/4 | 2/4 | 4/12 |
| 2025 | 5 | Darius Slayton | WR | $41 | 1 | 8.1 | 9.4 | 7 | mate out, usage | heir | 1 | 1/4 | 0/4 | 2/12 |
| 2025 | 5 | Kendre Miller | RB | $32 | 2 | 7.5 | 5.4 | 5 | – | – |  | 0/4 | 0/4 | 0/12 |
| 2025 | 5 | Rachaad White | RB | $42 | 1 | 12.6 | 16.7 | 1 | mate out | heir | 31 | 4/4 | 2/4 | 2/12 |
| 2025 | 5 | Michael Carter | RB | $38 | 1 | 5.0 | 9.6 | 11 | mate out | – | 57 | 2/4 | 1/4 | 2/12 |
| 2025 | 7 | Kimani Vidal | RB | $35 | 2 | 10.9 | 12.7 | 2 | mate out, snap, usage | big, heir, role | 7 | 4/4 | 2/4 | 4/10 |
| 2025 | 10 | Romeo Doubs | WR | $30 | 2 | 10.9 | 13.0 | 1 | mate out | – |  | 2/4 | 1/4 | 2/8 |
| 2025 | 10 | Romeo Doubs | WR | $37 | 4 | 10.9 | 13.0 | 1 | mate out | – | 6 | 2/4 | 1/4 | 2/8 |
| 2025 | 11 | Emari Demercado | RB | $30 | 1 | 7.1 | 9.4 | 4 | snap, usage | – |  | 0/4 | 0/4 | 0/7 |
| 2025 | 12 | Kenny Gainwell | RB | $30 | 2 | 8.6 | 11.8 | 2 | – | big, role |  | 2/4 | 3/4 | 4/6 |
| 2025 | 13 | Greg Dortch | WR | $36 | 2 | 9.9 | 9.3 | 1 | snap, usage | big |  | 0/4 | 0/4 | 0/5 |
| 2026 | 4 | Kenyon Sadiq | TE | $57 | 2 | 5.7 | 11.4 | 6 | mate out, snap | big, role |  | 0/4 | 0/4 | 0/13 |
| 2026 | 4 | Braelon Allen | RB | $32 | 2 | 12.6 | 13.1 | 1 | mate out, snap | heir, role | 7 | 4/4 | 3/4 | 4/13 |
| 2026 | 5 | Emanuel Wilson | RB | $51 | 7 | 10.1 | 12.9 | 2 | snap, usage | big |  | 3/4 | 2/4 | 3/12 |
| 2026 | 5 | Roman Wilson | WR | $40 | 3 | 1.7 | 9.3 | 77 | – | – |  | 0/4 | 0/4 | 0/12 |
| 2026 | 6 | MarShawn Lloyd | RB | $46 | 7 | 9.3 | 12.3 | 2 | – | – | 28 | 0/4 | 0/4 | 0/11 |
| 2026 | 7 | Omar Cooper Jr. | WR | $41 | 6 | 8.0 | 9.8 | 8 | snap | big, role |  | 1/4 | 2/4 | 2/10 |
| 2026 | 7 | DeMario Douglas | WR | $41 | 2 | 6.5 | 8.9 | 18 | usage | role |  | 1/4 | 2/4 | 4/10 |
| 2026 | 8 | Jonah Coleman | RB | $52 | 6 | 8.9 | 12.2 | 2 | snap, usage | – | 19 | 4/4 | 4/4 | 5/9 |
| 2026 | 10 | Tank Dell | WR | $30 | 3 | 7.8 | 8.0 | 8 | snap | role | 0 | 1/4 | 0/4 | 0/8 |

- **Signs today** are `spikes.triggers` (new QB left out). **New signs** are the candidates tested
  below. **Lineup bid** is `bid_value.py`'s bid for the team that won, from the Nov backtest
  (Sleeper's projection held flat, that team's roster); blank where the backtest had no lineup
  record.
- **Summary:** top 3 at his position 22 of 39; top 5, 26; a sign today 25; ranked top 10 of all
  free-agent RB/WR/TE over the position's 4th-best free agent, 24.
- **Why "Best adds" can't be replayed exactly:** `build_board.py --replay` builds no Waivers section,
  and the ledger starts in Week 12 of 2026. Rank on this week's value stands in for the page's order
  (rest-of-season points over the drop). The drop pairing and my own roster are not in it.
- **Look-ahead to note:** the row carries that week's final injury report and an expert-rank scrape
  dated before the game, both up to four days after a Wednesday run. Live, Sleeper's status is known
  at the run; the fresh expert ranks may not be.

## 3. The two named players (2026)

**Ollie Gordon II.** Undrafted here. Claimed at the run of Wed 30 Sep (before Week 4) for **$25**
by another team; **the owner's $19 bid lost**. No other team bid.
- Before Week 3 nothing pointed to him: 19% of the snaps in Week 2, our value 0.9, no sign.
- Week 3: Achane left hurt (5% of the snaps); Gordon had 84% of the snaps, 85% of the backs'
  carries and 15.8 points.
- At the run: our Week 4 value **6.2** (6th of the free-agent RBs; Sleeper 8.6, 4th). The snap sign
  fired, so he would have been under Players to gamble on. He was not a top add on our number.
- **Why our number was low:** the history row for Achane in Week 4 has no status and a chance of
  playing of 1.0 (he was on a reserve list, off the injury report). Our rows didn't know the starter
  was out. Live, Sleeper's status would have ruled him out and moved his carries to Gordon; the
  rebuilt history can't show by how much. See the side finding in section 7.
- With the reserve list read: "heir" fires (Achane had 60% of the carries, and Gordon is our top
  Dolphins back). Afterwards: a starter's workload in 4 of 4, startable in 3 of 4.
- **A $26 bid won him.** The RB price list below says $25–38.

**Jacory Croskey-Merritt.** Drafted here in round 10 **by the owner**, and dropped by the owner on
30 Aug. Claimed after Week 1 for **$6** (one bidder).
- At that run he was **our #1 free-agent RB** (value 8.5 after 12.6 points on 59% of the carries),
  2nd of all free agents over replacement. No gamble sign can fire after one game (they need 2–3).
- He did not become a season changer: 1 startable game in his next 4, 4 of 15 on the season.
  Dropped again 11 Oct; the owner's $3 bid in Week 12 lost to another $3.

Neither drew massive FAAB in this league. Both were visible on our number or a sign at the run; the
app had no way to say "this one, and this much".

## 4. Triggers, tested on every eligible player-week

Fixed thresholds, set before looking at outcomes by season (round numbers and constants the page
already uses); nothing is fitted, so each season is out of sample. An episode is the first week a
trigger fires for a player in a season.

**League-wide, 2021–26** (free-agent proxy; 20,606 rows with 3+ team games left; base: held 8%,
start2 7%, changer 2%):

| Trigger | New players a season | Held | Start2 | Changer | z (held / start2) | Seasons better |
|---|---|---|---|---|---|---|
| Any sign on the page today (snap, usage, teammate out) | 304 | 12% | 11% | 3% | 5.1 / 5.5 | 6/6 |
| First starter's workload of his season ("role") | 161 | 24% | 19% | 5% | 16 / 14 | 6/6 |
| Big game: 10+ over the startable cut | 32 | 46% | 30% | 14% | 18 / 12 | 6/6 |
| Heir: key teammate out and he is our top back / free-agent receiver there | 36 | 42% | 27% | 7% | 17 / 11 | 6/6 |
| Heir, teammate on a reserve list | 11 | 47% | 33% | 11% | 11 / 8 | 6/6 |
| Our top 3 free agent at his position | 64 | 47% | 37% | 17% | 26 / 21 | 6/6 |
| Top 3 + role / heir / big / snap / usage | 46 | 50% | 38% | 17% | 24 / 19 | 6/6 |
| **Starter: we'd start him in a 12-team league** | **41** | **58%** | **46%** | **21%** | **27 / 22** | **6/6** |
| **Starter, RB** | **12** | **60%** | **56%** | **23%** | **20 / 15** | **6/6** |
| Starter, WR/TE | 29 | 58% | 41% | 20% | 23 / 17 | 6/6 |
| Starter + a reason | 30 | 60% | 48% | 21% | 24 / 20 | 6/6 |

- **Starter RB by season** (held; RB base 4–7%): 2021 29% (17), 2022 83% (12), 2023 75% (8),
  2024 71% (14), 2025 78% (9), 2026 46% (13). 2021 and 2026 are the weak years.
- **The page's signs alone are weak for this job:** 300 new names a season, 12% hold a role.
- **The reasons add little to our own rank.** Top-3 rows with a reason held 48% against 39% without
  (z 2.3); start2 38% against 39% (z −0.3). The value of a reason is the explanation on the card,
  not the hit rate.
- **A reserve-list heir is not better than our value says:** 11% season-long starters. The market's
  two biggest heir bids (Benson $150, Guerendo $201) returned 0 and 2 startable games.

**This league, 2023–26** (real free agents; 62 weeks):

| Trigger | Fires a week | New players a season | Claimed that week | Median winning bid | Drew $30+ | Season changers it fired on (39) | $50+ (11) |
|---|---|---|---|---|---|---|---|
| Any sign today | 76 | 342 | 5% | $7 | 0.6% | 25 at the run | 7 |
| Big game | 3.2 | 42 | 43% | $15 | 9% | 22 | 7 |
| Our top 3 free agent | 9.2 | 70 | 38% | $9 | 4% | 22 | 8 |
| Top 3 + a reason | 5.0 | 53 | 44% | $7 | 6% | 19 | 8 |
| Starter (any) | 5.6 | 52 | 48% | $10 | 7% | 18 | 5 |
| **Starter, RB** | **1.5** | **17** | **65%** | **$16** | **15%** | **11** | **3** |
| Heir, teammate on a reserve list | 0.9 | 13 | 34% | $17 | 10% | 5 | 2 |

- The last two columns count a trigger firing at the claim's run or in an earlier week (the first
  row: at the run only).
- **Nothing tight catches most of the market's big bids.** The $30+ claims are spread over
  one-game receivers, heirs, returning players and playoff-week all-ins. The trigger that best
  matches the fight is the RB one: two in three are claimed the week it fires.
- **Lead time: none.** Starter RB and the reserve-list heir never fired on a season changer before
  the week he was claimed. "Top 3 + a reason" had fired earlier on about half of those it caught
  (2.5 weeks earlier on average), but as a different event, not an early warning. Getting in earlier
  means stashing the backup before the injury, which is a different question (section 7).

## 5. Is our number slow on these players?

League-wide free-agent proxy rows where he played; our value if he plays against his score.

| Rows | n | Ours | Median score | Under our number | Mean score | Sleeper | MAE ours / Sleeper |
|---|---|---|---|---|---|---|---|
| Top 3 + a reason | 457 | 9.6 | 9.4 | 52% | 10.7 | 9.7 | 5.41 / 5.48 |
| Big game | 253 | 8.0 | 7.8 | 55% | 9.7 | 9.1 | 5.38 / 5.61 |
| Heir | 349 | 7.6 | 7.5 | 49% | 9.2 | 8.7 | 4.94 / 5.09 |
| First starter's workload | 1,380 | 5.0 | 4.4 | 52% | 6.2 | 6.3 | 4.14 / 4.29 |

- Our median is where it should be (49–55% under). The means run 1.1–1.6 above it: these players
  have a long upside tail, which a median hides by design.
- Our number is below Sleeper's on 31 of the 39 season changers (median 8.9 against 10.7). That is
  median against mean, not a miss; but it costs rank against other free agents with flatter ranges.
- **So the page under-sells them in two ways that are not model error:** it ranks on the median, and
  it sizes the bid on lineup worth. A flag and a price fix both without touching the projection.

## 6. Bid rule

Winning bids in this league on the first week a trigger fired (real free agents, 2023–26). A blind
bid of $B wins when it beats the winning bid or nobody claimed him. "$ a point" is the bid over the
points he then scored above the startable cut, rest of season.

| Trigger | New a season | Claimed | Median / 75th / 90th winning bid | 3+ teams bid | $15 wins | $25 wins | $38 wins | $50 wins | $ a point at $25 / $38 |
|---|---|---|---|---|---|---|---|---|---|
| **Starter, RB** | 17 | 68% | $20 / $37 / $50 | 23% | 57% | 72% | 85% | 92% | 1.29 / 1.72 |
| Starter, WR/TE | 32 | 54% | $7 / $14 / $25 | 7% | 87% | 94% | 98% | 98% | 1.61 / 2.46 |
| Top 3 + a reason | 51 | 49% | $6 / $20 / $35 | 9% | 83% | 89% | 96% | 97% | 1.47 / 2.11 |
| Heir, teammate on a reserve list | 12 | 43% | $17 / $41 / $150 | 6% | 74% | 85% | 89% | 94% | 3.03 / 4.18 |

- **What the league paid, for scale:** undrafted $30+ claims cost $2.24 a point (mean bid $54);
  $50+ cost $3.67 (mean $100); every other paid claim $0.75. The big claims held the role 49% of the
  time, the others 46%.
- **Rule the data supports:**
  - **RB we'd start:** $25–38 (10–15% of the budget). Go to $50 only when several teams will chase;
    when 3+ teams bid on a top-3 free agent with a reason (25 claims) the winning bid was $35 median, $50 at the 75th percentile,
    $87 at the 90th.
  - **WR/TE we'd start:** $15, or $25 to be near certain.
  - **Never the frenzy price.** The five undrafted claims over $63: Nacua $250 (startable in 10 of
    15 games left), Guerendo $201 (2 of 4), Benson $150 (0 of 13), Shaheed $100 (1 of 2), Marks $87
    (4 of 12). One became a season-long starter; two were playoff-week all-ins.
  - A reserve-list heir is the worst buy per dollar; the starter's job is not the starter's points.
- **It can't be automatic.** 17 RB flags a season at $38 is $650 of a $250 budget. The page should
  show the flag and the price; the owner picks the two or three that fit a need. The existing
  lineup-worth cap is the right brake for the rest.
- **Limits:** one league, four seasons; 65 RB episodes. Bids are what the league paid with the
  FAAB it had left; late-season prices fall (Weeks 10–17: 90th percentile $30 against $37 earlier)
  except for playoff all-ins. No history of Sleeper trending adds before Week 12 of 2026, so "several
  teams will chase" can't be predicted from data yet.

## 7. Recommendation (for the owner to decide; nothing is wired)

1. **A "Go big" row on Waivers,** above Best adds: a free agent our model would start in a 12-team
   league this week, the first time he qualifies. RB always; WR/TE the same rule (they are cheaper).
   - Words: the reason that fired (first starter's workload, big game, heir with the teammate out
     and for how long, snap or usage step-up), then the measured rate: "RBs like this held the job
     in 3 of their next 4 games 60% of the time; 23% became season-long starters."
   - About 1–2 RBs and 4 WR/TE a week in this league.
2. **A "price to win" line** from this league's history for that class, beside the lineup-worth bid:
   "RBs like this went for $20; $38 has won 85%." Recomputed each build from `transactions`, as
   `bid_value.market_before` does, so it follows the league.
3. **Let the bid reach the price to win** when he would start for me now: today it is capped at my
   lineup worth and the 75th percentile of "similar" claims, which under-shot the winner 14 times in
   15 on these players. This changes `waivers.py`/`bid_value.py`; it needs the owner's yes and a
   build round.
4. **Not recommended:** a "massive FAAB" call. The $50+ claims are 3 a season, are not predictable
   from anything dated (8 of 11 were simply top-3 free agents on our number), and cost five times an
   ordinary claim per point.

**Adoption bars.** These are display triggers with measured hit rates, as `spikes.RATE` is; no model
input is proposed, so the error bars don't apply. The starter trigger is sound and measured (z 15–27
against the base, every season). The reasons do not pass as an addition to our rank (z 2.3 on one
outcome, −0.3 on the other). Nothing was wired, on or off.

**Side findings for the backlog (not added here; `BACKLOG.md` is off limits for this job):**
- **History rows don't see the reserve list.** 1,751 RB/WR/TE rows in 2021–26 are players on a
  reserve list that week (nflverse weekly rosters) with no status and a chance of playing of 0.9+;
  603 of them have a level of 8+ points. They never played, so they aren't fitted on, but their
  teammates' rows are built as if they were playing (the availability-adjusted shares, teammate
  out). Live builds are right (Sleeper's status). Test: read the week's reserve list into
  `matrix.week_rows`' status and run a full check; expect the gain on teammate-out rows.
- **No gamble sign can fire after Week 1** (`spikes.triggers` needs 2–3 healthy games): Nacua,
  Likely and Dobbins were Week 2 claims. A one-game "first starter's workload" sign held 24%.
- **Stashing the heir before the injury** is the only way to be early. Test: the value of a backup
  = chance the starter misses × our heir value, on `research_q_backup.py`'s rows.
- The owner's note itself belongs in `BACKLOG.md` §3 with this report as the evidence.

## Scripts

`scripts/dev/faab_breakouts/` (numpy offline; reads the shared `.cache`, writes `out/`):
1. `league_tx.py`: the league's claims 2023–26 with every competing bid → `out/claims.json`.
2. `own_walk.py`: our own model, rolling origin, on every RB/WR/TE row (~75 s) → `out/own_walk.json.gz`.
3. `panel.py`: the point-in-time panel (36,464 rows: our value, signs, last-game role, free-agent
   proxy, outcomes) → `out/panel.json.gz`.
4. `league_recon.py`: rosters replayed, each claim joined to its row, real free-agent pools, the
   proxy check → `out/recon.json`, `out/real_fa.json`, `out/fa_proxy.json`.
5. `triggers.py` (`common.py` holds the trigger definitions): every table above → `out/results.json`.
