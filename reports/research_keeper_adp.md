# Keepers against the experts' draft price (ADP) (29 Dec 2026)

**Result in one line: the registered ADP test could not be scored, so nothing adopts and ADP is
display only.** The experts' preseason rank, which we already hold, was scored as a diagnostic and
helped in every season. A diagnostic can never adopt.

Round 1 of this project is data and test only. Nothing live changed: no model, page, switch or
board. Every number below is from `reports/runs/keeper-adp/t2_results.json` or
`reports/runs/keeper-adp/t1_source_notes.json`. The whole of `t2_results.json` was re-run from the
saved rows on 29 Dec (`research_keeper_adp.py --rows`) and reproduced exactly; the only field that
differed was `recorded`.

Scripts: `scripts/adp.py` (reader, standard library), `scripts/research_keeper_adp.py` (scoring,
offline, numpy). Registration: `reports/registry/keeper_adp_20261229.jsonl`, committed (54e14199)
before any ADP data or score.

## 1. What the owner asked

- Owner, 29 Dec 2026: "For our keepers, I want them compared to the pro's adp projection. I.e.
  bryant adp according to experts is 56 so keeping him for a 7th could be worth it as an example"
- Option card, 29 Dec 2026: "Show it, and test it (Recommended)". Every keeper row will show the
  ADP round beside his cost (round 2). ADP joins the keeper verdict only if a pre-registered test
  passes the adoption rules.
- Option card, 29 Dec 2026: "Redraft PPR ADP (Recommended)". The source is FantasyPros' consensus
  PPR redraft ADP for next season, once published (about February). Until then the row says when
  it is coming.

These three narrow the 5 Dec 2026 keeper rule "no dynasty or expert rank". The WR prospect
model's dynasty rank, back by the owner's rule of 7 Dec 2026 ("Include it then. Everywhere it
helps"), stands as it is. The three are not yet lines in `reports/owner_decisions.jsonl` (its last
line is 28 Dec); section 7 (viii) has them written out.

Season rules used (`reports/owner_decisions.jsonl`): 24 Dec "Equal season, veto only if clearly
worse (Recommended)", 25 Dec "Adopt as written (Recommended)", 25 Dec "Keep seasons equal
(Recommended)". 2026 is one season among the others. A season blocks only below z −2; one such
season adopts with a guard, two block. No line in the file conflicted with the brief.

## 2. Source and terms

| What | Finding |
|---|---|
| Page | `https://www.fantasypros.com/nfl/adp/ppr-overall.php?year=YYYY` |
| robots.txt | `https://www.fantasypros.com/robots.txt`: disallows /ajax/, /nfl/ranker/, /mlb/ranker/, /nba/ranker/, /api/, /json/, /xml/; "Crawl-delay: 5". The ADP page is not disallowed. |
| Terms of Use | `https://www.fantasypros.com/about/legal/`. No sentence mentions scraping, robots, spiders, crawling or automated access. |
| Terms, copying | "Except for a single copy made for personal use only, you may not copy, reproduce, modify, republish, upload, post, transmit, or distribute any documents or information from this site in any form or by any means without prior written permission from us or the specific content provider" |
| Terms, commercial | "You agree not to sell, resell, reproduce, duplicate, copy or use for any commercial purposes any portion of this site, or use of or access to this site." |
| Our reading | Reading the public pages politely for personal research is within the terms. Committing the rows to this public repository would be republishing. A filled pack belongs in the private ledger repo; only counts and probes are committed here. |
| Other route | `https://www.fantasypros.com/llms.txt` names a FantasyPros Public API (`https://www.fantasypros.com/api-data/`, key on request) as the route for developers. |

Crawl rules we follow (`scripts/adp.py`): one request at least 5 seconds after the last, a generic
User-Agent, no personal details, every response cached and never fetched twice, and a refusal to
fetch any path robots.txt disallows. Task 1 made 9 requests to www.fantasypros.com.

**What the pages hold.** Each year page is point in time: its latest source date is 1–2 days
before that season's first kickoff.

| Season page | Snapshot (latest source date) | First kickoff | Sources | Rows in the page |
|---|---|---|---|---|
| 2021 | 2021-09-08 | 2021-09-09 | 7 | 5 |
| 2023 | 2023-09-05 | 2023-09-07 | 4 | 5 |
| 2026 | 2026-09-07 | 2026-09-09 | 5 | 5 |
| 2020, 2022, 2024, 2025 | not fetched (same template, same 5 rows) | | | |
| 2027 | "Consensus of 0 Sources", no rows, "Sorry, this report is not available at the moment" | | 0 | 0 |

**What was not reachable.**
- The page's HTML carries only the top 5 rows. The rest load in the browser from a script on
  cdn.fantasypros.com, which this machine's network refuses (2 refused attempts, then stopped).
  Where the rows come from could not be seen; most likely /api/ or /ajax/, which robots.txt
  disallows.
- web.archive.org is blocked on this machine and was not tried.
- No other site's ADP was substituted. Sleeper's own ADP (the Draft board's source) is a
  different source and was not substituted either.
- The team shown on old pages is the player's team today, not then (2021 page: Derrick Henry BAL),
  so only the ADP value is point in time.
- The check on players who only emerged in season could not be run with 5 rows.

## 3. Coverage by season

| Season | FantasyPros PPR ADP: rows readable | Top 200 mapped | Expert preseason rank: scrape date | First kickoff | Top 200 mapped | Keeper rows (all) | Rows inside rank 1–200 |
|---|---|---|---|---|---|---|---|
| 2022 | not fetched (same template) | not measurable | 2022-09-02 | 2022-09-08 | 100% of 200 | 344 | 153 |
| 2023 | 5 of 200 | not measurable | 2023-09-01 | 2023-09-07 | 100% of 200 | 323 | 158 |
| 2024 | not fetched (same template) | not measurable | 2024-08-30 | 2024-09-05 | 100% of 200 | 296 | 148 |
| 2025 | not fetched (same template) | not measurable | 2025-08-29 | 2025-09-04 | 100% of 200 | 312 | 150 |
| 2026 | 5 of 200 | not measurable | 2026-09-04 | 2026-09-09 | 100% of 200 | 317 | 161 |

- **ADP:** on the 5 rows each fetched page holds, 5 of 5 map to a Sleeper id (2021, 2023, 2026).
  No season has a top 200, so the registered 80% bar cannot be measured, and there are no unmapped
  top-200 names to list.
- **Expert preseason rank** (`data/training/ecr_hist.json.gz`, 'pre'): every season's top 200 maps.
  Each scrape is 5–6 days before the opener.
- Keeper rows: 1,592 in all (QB, RB, WR, TE; players with a prior NFL season, so no
  rookies). 770 sit inside rank 1–200: 153 fit-only (2022) and 617 scored (2023–2026).

## 4. The registered test

**The primary, `adp_round_linear`, in five lines.**
1. Question: does FantasyPros' consensus PPR redraft ADP, read before a season's first kickoff,
   improve our keeper projection of that season?
2. Rows as `research_keeper_option.build_rows`, targets 2022–2026, K and DEF out; outcome = Weeks
   1–14 points minus that season's replacement, not floored; scored rows inside ADP 1–200.
3. Arms, least squares per position on earlier targets only: A = ours; B = ours + ADP round
   (ADP ÷ 12, rounded up, capped at 17).
4. 2022 is fit-only; scored seasons 2023–2026, four, equal. Score = |miss of A| − |miss of B|.
5. `protocol.verdict`: 2-SE or small-win need 3 of 4 seasons; sound path pooled and targeted
   z ≥ −1; one season below z −2 adopts with a guard, two block. Not scorable without a pre-draft
   ADP for every season 2022–2026: then nothing adopts and no substitute primary.

### 4.1 Primary result

| | |
|---|---|
| Verdict | **Not scorable. Not adopted.** No path. |
| Why | No season 2022–2026 has a readable 200-row pre-draft FantasyPros PPR ADP (section 2). |
| Miss size (MAE), pooled and by season | none: no rows scored |
| Pick-right on close pairs | none |
| Guard season | none |
| Expected realised gain | none |
| Rows scored | 0 |
| Seed arms | 0 (deterministic, one run) |

### 4.2 Every registered variant

| Variant | Role | Result |
|---|---|---|
| `adp_round_linear` | primary | not scorable |
| `adp_log` | diagnostic | not scorable (no ADP) |
| `adp_pick_value` | diagnostic | not scorable (no ADP) |
| `adp_pos_rank` | diagnostic | not scorable (no ADP) |
| `adp_only` | diagnostic | not scorable (no ADP) |
| `adp_round_lad` | diagnostic | not scorable (no ADP) |
| `adp_round_pooled` | diagnostic | not scorable (no ADP) |
| `ecr_pre_round` | diagnostic | expert preseason **rank**, not ADP: MAE 50.65 → 49.08, gain 1.57 (3.11%), z 2.23; every season ahead |
| `ecr_pre_only` | diagnostic, registered 10:05 UTC (12:05 SAST) before any score | rank round alone against ours: MAE 50.65 → 49.74, gain 0.91, z 0.89; **2023 lost** (z -0.38) |

### 4.3 The one arm that could run: the experts' preseason rank (diagnostic, never adoptable)

Same test, with the experts' preseason consensus rank in place of ADP. It is a rank, not a draft
price. The no-change control scores exactly 0 in every season. 0 seed arms.

**Miss size (MAE, points over replacement, Weeks 1–14):**

| Season | Rows | MAE ours | MAE with rank | Gain | SE | z |
|---|---|---|---|---|---|---|
| 2023 | 158 | 49.95 | 49.00 | +0.95 | 1.39 | 0.68 |
| 2024 | 148 | 47.09 | 45.68 | +1.40 | 1.20 | 1.17 |
| 2025 | 150 | 51.87 | 49.07 | +2.81 | 1.48 | 1.89 |
| 2026 | 161 | 53.70 | 52.57 | +1.14 | 1.55 | 0.73 |
| **Pooled, seasons equal** | 617 | 50.65 | 49.08 | +1.57 (3.11%) | 0.71 | 2.23 |

- 4 of 4 seasons won or tied. No season below z −2, so no guard.
- Rows where the keep call differs (317): gain 2.07, z 1.86.
  By season z: 2023 -0.5, 2024 0.78, 2025 1.51, 2026 1.89.
- On the rule alone this would pass the 2-SE path, with an expected realised gain of
  3.11% × 0.69 = 2.1%. The registry refuses it: "not the pre-registered primary
  variant (diagnostic variant)". **It does not adopt.**

**Pick-right on close pairs** (a pair = a player at a round where the two arms' keep calls
differ; right = the call matched whether he beat the pick):

Every keepable round, 2–13 (7,404 priced, 892 differ):

| Season | Pairs | Ours right | With rank right |
|---|---|---|---|
| 2023 | 203 | 46% | 54% |
| 2024 | 130 | 53% | 47% |
| 2025 | 260 | 35% | 65% |
| 2026 | 299 | 43% | 57% |
| **All pairs** | 892 | 43% | 57% |
| **Seasons equal** | | 44% | 56% |

This league's real costs (round before drafted or kept, undrafted round 7; targets 2024–26; 389 priced, 52 differ):

| Season | Pairs | Ours right | With rank right |
|---|---|---|---|
| 2023 | 0 | – | – |
| 2024 | 15 | 27% | 73% |
| 2025 | 20 | 45% | 55% |
| 2026 | 17 | 18% | 82% |
| **All pairs** | 52 | 31% | 69% |
| **Seasons equal** | | 30% | 70% |

Drafted players only: 33 pairs, ours 36%, with rank 64%. These tables are thin. 2024 went the other
way on every keepable round.

**The rank alone (`ecr_pre_only`), the variant that lost a season:**

| Season | Rows | MAE ours | MAE rank alone | Gain | SE | z |
|---|---|---|---|---|---|---|
| 2023 | 158 | 49.95 | 50.66 | -0.72 | 1.88 | -0.38 |
| 2024 | 148 | 47.09 | 45.75 | +1.34 | 1.96 | 0.68 |
| 2025 | 150 | 51.87 | 49.28 | +2.60 | 2.28 | 1.14 |
| 2026 | 161 | 53.70 | 53.26 | +0.44 | 2.09 | 0.21 |
| **Pooled, seasons equal** | 617 | 50.65 | 49.74 | +0.91 (1.81%) | 1.03 | 0.89 |

The rank alone does not clearly beat our projection. The two together do. Rows where the keep
call differs (377): gain 1.22, z 0.83.

### 4.4 Views of `ecr_pre_round`

| View | Rows | MAE before | MAE with rank | Gain | z | Season z (2023 / 24 / 25 / 26) |
|---|---|---|---|---|---|---|
| Against raw ours (no refit) | 617 | 52.83 | 49.08 | +3.75 | 3.37 | 0.39 / 1.66 / 2.8 / 2.22 |
| Floored outcome, max(y, 0) | 617 | 22.74 | 22.11 | +0.63 | 1.66 | -0.64 / 1.06 / 1.47 / 1.41 |
| All rows, missing flag | 1248 | 43.42 | 39.68 | +3.73 | 5.7 | 2.9 / 2.89 / 3.0 / 2.61 |
| QB | 94 | 67.43 | 69.17 | -1.74 | -0.96 | -1.18 / 1.03 / 1.02 / -1.39 |
| RB | 182 | 55.91 | 52.39 | +3.52 | 2.5 | 0.01 / 2.34 / 2.04 / 0.97 |
| WR | 259 | 46.87 | 45.17 | +1.70 | 1.5 | 2.06 / -0.0 / 0.21 / 0.96 |
| TE | 82 | 31.77 | 31.38 | +0.39 | 0.33 | -0.15 / -0.03 / 0.43 / 0.22 |
| Carry-over rows | 511 | 53.19 | 51.02 | +2.17 | 2.77 | 0.56 / 1.97 / 2.03 / 1.11 |
| Prospect rows | 106 | 38.42 | 39.69 | -1.27 | -0.8 | 0.44 / -0.9 / -0.07 / -0.9 |

- The gain is at RB and WR. QB is worse (z -0.96) and TE is level.
- Prospect rows (young players, 106) are worse with the rank (z -0.8).
- The all-rows view has 631 rows outside the top 200. Its fit holds the missing flag as well,
  and the flag's share was not split from the rank's.

**Possible-keeper calibration** (7,404 keeps priced, base rate 35% worth it, cut 0.35):

| | Ours | With rank |
|---|---|---|
| Brier | 0.1947 | 0.1846 |
| Flagged possible | 44% | 49% |
| Worth it, above the cut | 52% | 53% |
| Worth it, below the cut | 22% | 18% |

| Chance said | Ours: rows | Ours: worth it | With rank: rows | With rank: worth it |
|---|---|---|---|---|
| 0.00-0.05 | 374 | 9% | 656 | 5% |
| 0.05-0.10 | 546 | 7% | 504 | 9% |
| 0.10-0.15 | 632 | 16% | 647 | 13% |
| 0.15-0.20 | 656 | 20% | 501 | 19% |
| 0.20-0.25 | 708 | 32% | 494 | 22% |
| 0.25-0.30 | 624 | 27% | 548 | 28% |
| 0.30-0.40 | 1141 | 35% | 952 | 35% |
| 0.40-0.50 | 959 | 42% | 892 | 41% |
| 0.50-0.60 | 572 | 47% | 733 | 51% |
| 0.60-0.80 | 812 | 67% | 1090 | 64% |
| 0.80-1.00 | 380 | 72% | 387 | 75% |

## 5. The owner's own reading

**"The experts price him earlier than he costs me: how often was that a good keep?"** No fit here.
Gap = keeper cost round − the experts' round. A good keep is one whose points over replacement
(floored at 0) beat the pick's value. This table uses the experts' preseason **rank** round,
because no ADP could be read; targets 2022–2026, every keepable round.

| Gap (cost round − rank round) | Keeps priced | Good keep | Mean surplus | We said keep: good | We said pass: good |
|---|---|---|---|---|---|
| 0 or less (no discount) | 4,922 | 19% | -9.3 | 30% (n 687) | 18% (n 4,235) |
| 1 | 638 | 41% | +11.4 | 47% (n 314) | 34% (n 324) |
| 2 | 594 | 44% | +16.2 | 50% (n 355) | 35% (n 239) |
| 3–4 | 1,041 | 49% | +21.8 | 53% (n 739) | 38% (n 302) |
| 5 or more | 2,045 | 61% | +37.7 | 65% (n 1,763) | 38% (n 282) |

Good-keep share by season (2026 one among them):

| Gap | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| 0 or less | 17% (n 979) | 17% (n 1,038) | 18% (n 914) | 21% (n 950) | 23% (n 1,041) |
| 1 | 41% (n 126) | 39% (n 127) | 36% (n 126) | 42% (n 125) | 46% (n 134) |
| 2 | 45% (n 118) | 42% (n 119) | 40% (n 117) | 44% (n 117) | 49% (n 123) |
| 3–4 | 50% (n 208) | 47% (n 208) | 44% (n 205) | 49% (n 206) | 52% (n 214) |
| 5 or more | 66% (n 405) | 61% (n 404) | 55% (n 414) | 62% (n 402) | 63% (n 420) |

At this league's real costs (389 rows, 241 drafted; targets 2024–26). Thin from gap 1 up:

| Gap (cost round − rank round) | Keeps priced | Good keep | Mean surplus | We said keep: good | We said pass: good |
|---|---|---|---|---|---|
| 0 or less (no discount) | 294 | 23% | -5.2 | 28% (n 61) | 22% (n 233) |
| 1 | 32 | 41% | +2.4 | 31% (n 16) | 50% (n 16) |
| 2 | 23 | 48% | +19.1 | 53% (n 17) | 33% (n 6) |
| 3–4 | 25 | 52% | +17.3 | 57% (n 21) | 25% (n 4) |
| 5 or more | 15 | 53% | +45.5 | 64% (n 11) | 25% (n 4) |

**Reading the table with the owner's example.** ADP 56 in a 12-team league is a 5th-round price
(56 ÷ 12, rounded up). He costs a 7th. Gap = 7 − 5 = 2. In the gap-2 row, such keeps were good
44% of the time, with a mean surplus of +16.2 points. So "could be worth it" is right: a little under
a coin flip, with the upside larger than the downside. This is an illustration of the table, not
a rule about any player.

What the table says:
- **A discount matters.** With no discount, 19% were good keeps. One round of discount doubles
  that to 41%. It rises slowly after: 49% at 3–4 rounds, 61% at 5 or more.
- **Our own call adds to it.** Inside each gap, the players we said keep were good more often
  than the ones we passed on. At gap 2: 50% against 35%.
- **The experts' price adds to ours.** Players we passed on, with a discount of 1 or more, were
  still good keeps 34%–38% of the time, against 18% with no discount.

## 6. What this means

ADP does not join the keeper verdict. The registered primary could not be scored, so by its own
registration nothing adopts, and the line on the keeper row (round 2) is display only. The
experts' preseason rank, tested the same way, cut the miss by 3.11% (z 2.23), won all four seasons
and got 57% of the close keep calls right against our 43%. That is good evidence that the experts'
price carries something our keeper projection lacks, mostly at RB and WR. It is not an adoption:
it is a rank and not ADP, it was a diagnostic, and choosing it as the primary now would be
choosing after seeing the result. Still unknown: whether ADP itself does as well as the rank;
whether the result holds for rookies (no rows) and young players (prospect rows were worse);
whether a price dated a week before the opener says anything about a price read in February, when
the keeper row will first show one; and whether a 200-row ADP history for 2022–2026 can be had at
all (section 7 ix).

Shortfalls of this round:
- No ADP result of any kind.
- The real-cost tables are thin and use the draft-round rule only (no transactions).
- The noise test covers the 2-SE and small-win paths only, not the sound path.

## 7. Round 2 plan (a brief to build from)

Goal: every keeper row shows the experts' draft price beside his cost. Display only. The keeper
verdict, `p_worth`, `option`, `keeper_loss`, drops, bids and trade values do not read it.

### (i) The line

Template: `ADP <n> · <ordinal>-round price · costs <a/an> <ordinal>`. ADP is rounded to a whole
number. Round = ADP ÷ the league's team count, rounded up, capped at 17 (`adp.adp_round`, teams
read live from Sleeper, never hard-coded). The ordinal and "a/an" come from `keepers.ordinal` and
its article helper. One sentence, no "slot", last line of the opened row.

| Case | Line | Chars | Sentences |
|---|---|---|---|
| Keepable, ADP earlier than cost (the owner's example) | `ADP 56 · 5th-round price · costs a 7th` | 38 | 1 |
| ADP later than cost (same line; the numbers say it) | `ADP 112 · 10th-round price · costs a 7th` | 40 | 1 |
| ADP round equals cost | `ADP 80 · 7th-round price · costs a 7th` | 38 | 1 |
| Undrafted (round 7 by rule) | `ADP 56 · 5th-round price · costs a 7th (undrafted)` | 50 | 1 |
| Needs his round's pick back | `ADP 56 · 5th-round price · costs a 7th you'd need back` | 54 | 1 |
| Can't be kept (first-rounder, two seasons kept) | `ADP 8 · 1st-round price · can't be kept` | 39 | 1 |
| Outside the top 200 | `ADP 200+ · late-round price · costs a 7th` | 41 | 1 |
| Published, but he isn't listed or has no id match | `No ADP · costs a 7th` | 20 | 1 |
| Next season's ADP not published yet | `ADP from February · costs a 7th` | 31 | 1 |
| Fetch failed, a cached list exists (date = that fetch) | `ADP 56 on 14 Feb · 5th-round price · costs a 7th` | 48 | 1 |
| Fetch failed, no cached list | `No ADP today · costs a 7th` | 26 | 1 |
| Free agent's keeper row, opened (the chip stays "Keeps rd 10 · +4.2") | `ADP 131 · 11th-round price · costs a 10th` | 41 | 1 |
| Keeper stash / Gamble on row for a free agent, undrafted | `ADP 148 · 13th-round price · costs a 7th (undrafted)` | 52 | 1 |
| Another team's board (same line, no team named) | `ADP 56 · 5th-round price · costs a 7th` | 38 | 1 |
| Longest case (two-digit rounds, needs a pick) | `ADP 200+ · late-round price · costs an 11th you'd need back` | 59 | 1 |

The ADP values, rounds and the date in these lines are made-up examples, apart from the owner's
56.

- No word such as "bargain" or "worth it" on the line: the verdict is ours, the line is a fact.
- K and DEF rows carry no ADP line (never kept).
- Where it shows: the opened row of my candidates on Keepers (More), Gamble on / Long shots rows,
  every team's keepers, and a free agent's opened row on Waivers. The Waivers chip stays as it is.
- Other teams' boards read the same fields and the same line. No text names the owner's team.

### (ii) Where ADP is read at build time

- `scripts/adp.py` gains `live(season, now)`: next season's list, fetched at most once a day, 5
  seconds between requests, cached under `.cache/adp/`, each record with its fetch date and URL.
- **Blocker, from task 1:** the public page holds only 5 rows, so the build cannot read a
  200-player list from it. Round 2's fetch needs the source question answered first (ix, Q1). The
  code path is the same either way: `live()` returns rows, a fetch date and a source name.
- Full builds only. Team-news (fast) builds read the cache.
- A failing fetch never fails the build: one line in `inp.warnings` ("ADP couldn't be read today;
  keeper rows show the last list"), and the line falls back (cached list with its date, else "No
  ADP today").
- The ledger records each fetch (`signals_week_*.json`: source, fetch date, source count, rows),
  so a later test can read ADP point in time. The rows stay out of this public repo
  (section 2); the ledger is moving to a private repo.

### (iii) While next season's ADP is not published

- Wording: `ADP from February · costs a 7th`.
- The list counts as published when all three hold: the page is for next season, its subtitle
  reads "Consensus of N Sources" with N of 1 or more, and it lists 200 or more players
  (`adp.MIN_ROWS`). Today's 2027 page fails all of that: "Consensus of 0 Sources", no rows.
- Until then the build asks at most once a day and raises no warning (not published is expected,
  not a failure).

### (iv) What reads it

- `keepers.player_row` adds one display field, also carried by `keepers.pickup` and
  `gamble_list` rows:
  `adp: {adp, round, cost_round, gap, as_of, source, state, line}`. `state` is one of `ok`,
  `late` (outside 200), `unlisted`, `not_published`, `stale`, `unavailable`. `line` holds the
  words above, built once in Python, so every view shows the same text.
- The page prints `line`. It computes nothing.
- The verdict reads ADP only if the registered primary adopts. Then it sits behind a switch
  (`keepers.DERIVED_ADP`, off) that changes on the owner's word only. Today the primary is not
  scorable, so no switch is built in round 2.

### (v) Tests

- Offline unit tests (`tests/test_adp.py`, `tests/test_keepers.py`): each line variant from fixed
  inputs; the round from the league's team count (10, 12, 14 teams); every state; the published
  rule on the saved 2027 page shape; once-a-day and 5-second rules with a fake clock; a failing
  fetch gives a warning and the fallback line, and the build goes on.
- Deliberately broken rules that must fail a test: `adp_round` off by one; the published rule
  accepting 0 sources; the verdict reading `adp` (assert `value`, `p_worth`, `option` and the hero
  are identical with ADP present and absent).
- `display.public_board`: the published board holds only the `adp` display fields; no
  coefficient, fitted number or factor entry leaves the build (extend the existing strip test).
- Smoke test (`tests/smoke.mjs`): a keeper row opens to a line that starts "ADP" or "No ADP"; at
  most 140 characters and 2 sentences; no "slot"; no sideways scroll at 360 px with the longest
  variant; another team's board shows it and names no owner team.
- Words: `tests/test_words.py` covers the new line through `say_cap`.

### (vi) Rules text to change

The brief's heading "Expert ranks: one use only" is the 5 Dec text. On this branch CLAUDE.md
already carries the 7 Dec rule ("Expert ranks are a Base input again"). The change is to its
"shown nowhere else" sentence.

CLAUDE.md, The objective and the model, "Expert ranks are a Base input again". Before:

> Ranks are shown nowhere else and never as a number outside the Draft board.

After:

> Ranks are shown nowhere else and never as a number outside the Draft board. **One more use,
> display only** (owner, 29 Dec 2026: "For our keepers, I want them compared to the pro's adp
> projection"; cards "Show it, and test it", "Redraft PPR ADP"): FantasyPros' consensus redraft
> PPR ADP for next season on every keeper row ("ADP 56 · 5th-round price · costs a 7th";
> `scripts/adp.py`, `reports/research_keeper_adp.md`). It joins the keeper verdict only when the
> registered test `keeper_adp` / `adp_round_linear` passes the adoption rules, then behind a
> switch that changes on the owner's word. 29 Dec: not scorable (no 200-row ADP history), so
> display only.

CLAUDE.md, League, Keepers (one new sub-bullet after "Keeper rules:"), and the same bullet in
`.claude/rules/keepers.md` after "A free agent has the same keeper row". Before: no such bullet.
After:

> - **The experts' price beside the cost** (owner, 29 Dec 2026; `adp.live`, `keepers.player_row`
>   `adp`): "ADP 56 · 5th-round price · costs a 7th" on every keeper row, a free agent's too;
>   round = ADP ÷ teams, rounded up. Display only: nothing decides on it. Before the list is
>   published (1+ sources, 200+ players): "ADP from February". A failed fetch is a page warning
>   and the last list with its date. (`reports/research_keeper_adp.md`)

`.claude/rules/keepers.md`, "Young WR/TE": no change (the dynasty rank stands).

CLAUDE.md, Page, "Keepers (More)" (and the same line in `.claude/rules/page.md`). Before:

> my candidates ranked one line each (round, `p_worth`, `option`; tap for why)

After:

> my candidates ranked one line each (round, `p_worth`, `option`; tap for why and the experts'
> price, `adp.line`)

CLAUDE.md, Data, "Others". Before:

> a daily feed waits on the owner's FantasyPros API key, a CI secret), Open-Meteo;

After:

> a daily feed waits on the owner's FantasyPros API key, a CI secret), FantasyPros consensus
> redraft PPR ADP (keeper rows, display only; `scripts/adp.py`, at most once a day), Open-Meteo;

### (vii) Files and order

1. Source decision (ix, Q1). Nothing useful ships before it.
2. `scripts/adp.py`: `live()`, the published rule, the daily cache. `tests/test_adp.py`.
3. `scripts/keepers.py`: the `adp` field on `player_row`, `pickup`, `gamble_list`. **Free only
   after job 6 (`claude/derive-keeper-bars`) merges**; until then round 2 stops at step 2.
   `tests/test_keepers.py`.
4. The build step that hands the list to keepers, the `inp.warnings` line, and the ledger record
   (`scripts/ledger.py` signals). `scripts/display.py` only if the strip test needs the field
   named.
5. `index.html`: print `adp.line` in the opened keeper rows and the free agent's opened row; one
   sentence behind ⓘ in How this works ("ADP is where drafters are taking him; the price is that
   pick's round"). `tests/smoke.mjs`, `tests/test_page.py`.
6. `CLAUDE.md`, `.claude/rules/keepers.md`, `.claude/rules/page.md` (vi); `reports/rules_detail.md`
   Part 2 note; `BACKLOG.md`.
7. Review: decision logic is untouched, so the chief of staff reviews it as a page change (whole
   diff, before/after text of all 12 boards, odd rosters).

One agent for steps 2–4, a second for step 5 after it. About 60 calls each.

### (viii) Lines for `reports/owner_decisions.jsonl` (for the chief of staff to append)

```
{"date": "2026-12-29", "quote": "For our keepers, I want them compared to the pro's adp projection. I.e. bryant adp according to experts is 56 so keeping him for a 7th could be worth it as an example", "decision": "Every keeper row is compared with the experts' ADP: the ADP round beside his keeper cost. Narrows the 5 Dec 2026 keeper rule 'no dynasty or expert rank' for this one use; the 7 Dec WR dynasty rank stands", "binds": "scripts/adp.py, keepers.player_row adp field, Keepers view, .claude/rules/keepers.md", "source": "chat"}
{"date": "2026-12-29", "quote": "Show it, and test it (Recommended)", "decision": "Show the ADP round beside the cost on every keeper row; ADP joins the keeper verdict only if the pre-registered test (reports/registry/keeper_adp_20261229.jsonl, primary adp_round_linear) passes the adoption rules, then behind a switch", "binds": "keepers verdict, protocol registry keeper_adp, reports/research_keeper_adp.md", "source": "option card 29 Dec 2026"}
{"date": "2026-12-29", "quote": "Redraft PPR ADP (Recommended)", "decision": "The ADP is FantasyPros' consensus redraft PPR ADP for next season once published (about February); until then the row says when it is coming", "binds": "scripts/adp.py source and published rule, keeper row fallback wording", "source": "option card 29 Dec 2026"}
```

### (ix) Open questions for the owner

1. **Where does the 200-player ADP come from?** The public page gives 5 players; the rest is
   behind paths robots.txt disallows. This is the same FantasyPros Public API key the daily
   expert ranks already wait on (backlog O2). **Recommended: request the key and use it for both**
   (stored as a CI secret; api.fantasypros.com allowed on the build's network; its terms read
   before the first call). Without it the row can only say "ADP from February".
2. **The past seasons' test.** If the API also serves 2022–2026, the registered ADP test runs as
   written and decides. If it does not, ADP can never be tested on the past. **Recommended: run
   the registered test if the history exists; if not, keep ADP display only and register the
   experts' preseason rank as a fresh primary judged on the 2027 season**, since judging it on
   2023–2026 now would be choosing after seeing the result (3.11%, z 2.23).
3. **Showing ADP on a public page.** The terms bar republishing "any documents or information"
   without permission, and the site is public. **Recommended: read the API's terms first; show
   only the rounded ADP and its round, credit the source behind ⓘ, and keep the full list in the
   private ledger repo.** If the API's terms bar display, ask before showing anything.
4. **Until February: show Sleeper's own ADP instead?** We already read it for the Draft board.
   It is drafters on Sleeper, not the experts' consensus. **Recommended: no; keep "ADP from
   February", as the card says.**
5. **Other leagues' copies (the template).** Half-PPR and standard leagues would read the ADP
   list for their own scoring. **Recommended: yes, match the league's scoring, with PPR as the
   fallback and the source named behind ⓘ** (those lists were not checked in round 1).
6. **A player priced later than he costs** ("ADP 112 · 10th-round price · costs a 7th").
   **Recommended: the same line with no extra word or colour**; the numbers say it.

### BACKLOG.md

One row added to "Next up" (O10): keeper-row ADP line, round 2, blocked on the FantasyPros key
and on job 6 merging.

## PM review (29 Dec 2026)

- **Verdict stands: inconclusive.** The pre-registered primary `adp_round_linear` is not scorable
  (`protocol.Registry` result: "not adopted"), so no miss size or pick-right exists for ADP. The
  rank diagnostics (`ecr_pre_round`, `ecr_pre_only`) can never adopt.
- **Independent re-run.** A fresh checker rebuilt the rows from raw season data (not the saved
  rows) and re-ran `scripts/research_keeper_adp.py`; every key of `t2_results.json` matched except
  `recorded`. It raised no gaps, so there was nothing to close or rebut.
- **Switches: none touched.** `data/blend_switch.json` and `data/own_switch.json` are identical to
  `origin/main`; `scripts/keepers.py`, `index.html`, `CLAUDE.md` and `.claude/rules/` are not in the
  diff; no keeper-ADP switch was built. `data/training/adp/adp_hist.json.gz` holds `scorable:
  false`, no seasons and no player rows.
- **Tests** (`pr_ready.py --only tests.test_adp tests.test_research_keeper_adp tests.test_protocol
  tests.test_keepers`): gate PASS (154 tests with numpy, 154 without, 14 skipped); docs PASS;
  merge PASS. The checker's full numpy-free gate: 4,576 tests OK.
- **Steps that ran on Opus because Fable was limited:** none.
- **Left for the coordinator:** the three 29 Dec owner answers are written out in section 1 but
  not appended to `reports/owner_decisions.jsonl`.

## Round 2: the display build (PM review, 2 Jan 2027)

**What round 2 did.** It built the experts' price on every keeper row (owner, 29 Dec 2026: "Show it,
and test it (Recommended)", "Redraft PPR ADP (Recommended)", "Experts' rank as a round, judge on 2027
(Recommended)"; asked again 1 Jan 2027: "For the suggested keepers, how do they compare to the expert
adp?"). `scripts/adp.py` reads FantasyPros' 2027 PPR ADP page at most once a SAST day, 5 s between
requests, never raising; `adp.attach` puts `adp: {round, cost_round, gap, as_of, state, line}` on every
keeper row except K/DEF; `public_board` strips FantasyPros' number; the ledger keeps each changed read
(`signals_week_*.json`, `adp` list). The page prints `adp.line` last in an opened keeper row, says
`keepers.adp_note` once in the hero, adds "experts rd N" to the Waivers chip and team table only when
a list is read, and one sentence behind ⓘ. Nothing in the verdict reads it.

**Answer to the owner's question today.** The comparison can't be made yet: FantasyPros' 2027 page
reads "Consensus of 0 Sources" (read 1 Jan 2027, 23:40 SAST), so every row reads "Experts' prices from
February." The hero is unchanged: "Keep Caleb Williams and Jacory Croskey-Merritt." (rd 6, rd 9).

**Primary and variants.** Round 2 is a display build and scores nothing. The primary registered for
the experts' price, `keeper_ecr_2027` / `ecr_pre_round_2027` (`reports/registry/keeper_ecr_2027_20270101.jsonl`,
committed 347016a2 before any score), is judged by `protocol.verdict` with `season_check` on the 2027
season alone, which has not been played: **verdict not yet scorable, nothing adopted.** Its diagnostic
`adp_round_2027` is likewise unscored. Round 1's primary `adp_round_linear` stays not scorable (no
200-row ADP history), and its variants are as in 4.2. **Miss size and pick-right: none** (no rows
scored); the build's own test is that value, p_worth, option, keeper_loss and the hero verdict are
identical with the experts' price present in every state (ok, not yet, failed, none).

**Fresh checker's gaps, answered.**
1. *The 0-sources rule had no test* (break B2 missed: the only 0-sources fixture also says "not
   available at the moment"). Closed: `tests.test_adp.Published.test_zero_sources_with_full_rows_is_not_yet`
   classifies a 210-row 2027 page with 0 sources as not yet, no warning, no rows. Re-run: passes on the
   code; with `out["sources"] < 1` changed to `< 0` it fails (1 failure of 33).
2. *`tests/test_adp.py` was not in CI's gate list.* Closed: added to `board.yml` `OFFLINE_TESTS` beside
   `tests.test_public_board` (a test list, not a ledger step). It passes with the network blocked and
   numpy hidden. Task 1's "no new test modules" was wrong. `tests/test_research_keeper_adp.py` (round 1,
   research only) stays out.

**Switches: none touched.** Every `data/*switch*.json` is identical to `origin/main`; no keeper-ADP
switch exists (a pass of the 2027 primary would add one, off, on the owner's word).

**Left open (non-blocking).** From February the public page's 5 rows read `failed` ("Experts' prices
couldn't be read today.") until a fuller permitted source exists (section 7 (ix) Q1, backlog O2/O10).
A fast build on a cold `.cache/adp` shows that line with no page warning. `signals.json` carries
`"adp": null` on a build that did not fetch. A failed read with an undated cached list reads "Experts:"
with no date (the page chip hides it). A live board with both the draft board and keeper rows shows
"ADP" in ⓘ's keeper sentence; the smoke guard exempts exactly that phrase.

**Steps that ran on Opus because Fable was limited:** the PM plan (keeper-adp r2), the task 3 check
(keeperadp-r2-t3-check) and this PM review; the owner allowed it (26 Dec 2026: "Carry on on Opus
(Recommended)").
