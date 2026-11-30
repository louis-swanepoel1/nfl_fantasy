# Research, 1 Dec 2026: written player news

The owner unlocked the written-news hosts on 30 Nov. The aim was to give our own model the expected workload that news carries: RB backups (not listed RB1, −2.8% against the matrix), returners, and role changes announced during the week.

**Bottom line.**
- **No host gives usable dated history.** ESPN's player feed comes closest, with timestamped RotoWire blurbs, but it holds only the latest 25–48 items a player (about one season at most). Every other host keeps only the latest items. The Wayback Machine can't be reached from here.
- **The terms rule out bulk collection anyway.** RotoWire, NBC Sports (Rotoworld), NFL.com and ESPN (Disney) all bar robots, scrapers or systematic retrieval in their terms. Reddit's robots.txt disallows everything. So nothing was collected from these hosts beyond the handful of survey requests (generic user agent, a few seconds apart).
- **Nothing was tested and nothing was adopted.** The own-model harness needs the inputs on 2021–26 rows, and no allowed source has them.
- **A live collector is built, offline-tested and waiting to be wired.** It polls Sleeper's own player news feed, the endpoint the Sleeper app uses: the 10 latest RotoWire, RotoBaller and FantasyPros items for each player, with publish times. It polls only players whose Sleeper news timestamp moved since the last build. Readable phrase rules turn each item into signals, and the ledger records the signals (never the text) with the time we first saw them.
- **How long before a test means something.** About 24 recorded weeks, which is the end of the 2027 regular season if collection starts in Week 13 of 2026. That's what it takes to see the whole RB-backup gap (2.8%) at 2 SE. Half the gap would take about 95 weeks.

## 1. Hosts

| Host | What's there | Dated | History | Terms and robots.txt | Verdict |
|---|---|---|---|---|---|
| **site.web.api.espn.com** | Fantasy player news feed (`/apis/fantasy/v2/games/ffl/news/players?playerId=<ESPN id>`): RotoWire blurbs and ESPN stories with publish times. The athlete overview carries the latest blurb. | yes, to the second | Latest ~25–48 items a player: Lamb back to Jul 2026, backups to Oct–Nov 2025. Offset, page and date parameters are ignored or come back empty. No league-wide feed (500). | Disney Terms of Use (2020 text): no robot, spider, scraper or other automated means to access, monitor or copy without permission. The terms host and robots.txt aren't reachable here (403). | not used: one season at most, and the terms bar it |
| site.api.espn.com | Every path is refused (ESPN's CDN, 403) | | | | unreachable |
| **www.rotowire.com** | Player pages, the news page (latest 50, dated by day), RSS (latest 10, timed) | yes | latest only | Terms Art. VI: no automated access, scraping, crawling or archiving; personal, non-commercial use only. robots.txt allows most paths. | not used (terms) |
| **www.nbcsports.com** (Rotoworld) | Player news, 10 items a page (about 1–2 hours of news), plus an Atom feed | yes (ISO time) | paged; a season would take thousands of pages | Terms: "You may not use any software robot, spider, crawler, or other data gathering or extraction tool … to access, acquire, copy, monitor, scrape or aggregate Content". robots.txt: Crawl-delay 10, `/api/` disallowed. | not used (terms) |
| **www.cbssports.com** | Fantasy player news (RotoWire's text, "6H ago") and an injury page | relative times only | latest only | Terms host (cbsinteractive) not reachable; robots.txt allows the news paths | not used: the same RotoWire text, undated |
| **www.nfl.com** | `/injuries/league/<season>/reg<week>`: the official report with practice and game status, every week back to 2009 | by week | many seasons | Terms 1.3: "Systematic retrieval of data or other content from the Services, whether to create or compile … a collection, compilation, database, or directory, is prohibited absent our express prior written consent". robots.txt allows `/injuries/`. | not used (terms). nflverse's injury reports, already used, carry the same report. |
| www.reddit.com | | | | robots.txt: `Disallow: /` for every agent; returns 403 to scripts | not used |
| web.archive.org | | | | | unreachable: the tunnel closed mid-exchange on 5 tries over 3 minutes. RotoWire's terms bar archiving anyway. |
| **api.sleeper.app** `/players/nfl/<id>/news` | The Sleeper app's player news: RotoWire, RotoBaller and FantasyPros items with title, text, source, publish time (ms), source key and URL | yes | the latest 10 a player; limit, offset and before are ignored | Outside the documented /v1 API, like the projections and stats endpoints the board already uses. api.sleeper.app's robots.txt disallows nothing. | **the live collector's source** |

The ESPN, RotoWire, NBC and CBS blurbs are largely the same RotoWire text, and Sleeper carries it too. Sleeper's news timestamp on `/players/nfl` (`news_updated`, already recorded in the ledger) matches the newest item's publish time to the millisecond (Corum: 15:30:17.988 vs 15:30:17.987). That makes it a free signal for when to poll.

## 2. Live snapshot (Sleeper, 30 Nov 2026, Monday after Week 12)
- **Run.** 566 players polled: QB/RB/WR/TE on a team, listed in the top 4 of the depth chart or carrying an injury status. That took 235 seconds at one call per 0.25 s, with no errors.
- **Items.** 2,810 items: RotoWire 1,506, FantasyPros 742, RotoBaller 562. Ten items span 9 days for the median player (10th percentile 1 day, 90th percentile 104 days). So a poll every 3 hours, made only when the timestamp moves, misses almost nothing.
- **Signals by item:**
  - recap 846, out 471, return 158;
  - promoted 112, start 71, demoted 68;
  - full practice 58, missed practice 56, hurt in game 53, limited practice 43;
  - questionable 42, limited snaps 20, lead 19, split 12.
- **Players with news in the last 7 days** (this Monday's snapshot is mostly game recaps; practice news comes Wednesday to Friday):

| Group | Players | News in 7 days | A signal other than recap | A role signal |
|---|---|---|---|---|
| RB listed 1st | 32 | 32 | 23 | 19 |
| **RB listed 2nd+ or with a status** | 106 | 57 | 30 | **19 (18%)** |
| WR listed 1st | 32 | 32 | 17 | 12 |
| WR 2nd+ | 153 | 108 | 52 | 19 |
| TE listed 1st | 32 | 32 | 16 | 6 |
| TE 2nd+ | 116 | 69 | 27 | 9 |

- **Hand check of 49 sampled items:**
  - Availability and transactions (out, return, waived, healthy scratch) were right in 20 of 21.
  - Role phrases (start, lead, split, promoted) were right in about 16 of 28. The misses: the surname "Likely" read as a word, "TE1" in rankings talk, "carries the load" said of a WR.
  - That's acceptable for a first rule set, and it's why the rules record evidence and earn no weight until a test says so.

## 3. Phrase rules (`scripts/news_text.py`, `RULES_VERSION` 1)
- **Rules run per clause.** A clause counts only if it names the player, starts with he/his, or continues his sentence. So "Allgeier is slated to work as Arizona's No. 1 running back … after Jeremiyah Love (ankle) was placed on injured reserve" reads as `start` for Allgeier and `out` for Love.
- **Practice and in-game phrases are matched first and masked**, so "limited participant" isn't also "limited role", and "questionable to return" is `hurt`, not a game status.
- **Negation turns `start`/`lead` into `no_start` and `return` into `no_return`.** "Isn't in line to play" reads as `out`.
- **Signals:**
  - role: lead, start, split, limited, promoted, demoted, no_start;
  - availability: out, doubtful, questionable, return, no_return;
  - practice: prac_full, prac_limited, prac_dnp;
  - other: hurt (in game), recap (a post-game stat line).
- **Point-in-time features** (`news_text.features`, per player-game) use items published after his previous kickoff, and both published and first seen by a build before kickoff:
  - `nt_n`: items in the window;
  - `nt_<signal>`: whether any item says it;
  - `nt_role`: the latest role direction, +1 or −1;
  - `nt_avail`: the latest availability direction, from −1 to +1.

## 4. Tests
None. No allowed source has dated news for 2021–25, and the own-model harness (`own_model_exp.py run|full`, `own_model.adopt_verdict`) compares variants on 2021–26 rows rolling origin. An input that exists only from Week 13 of 2026 is zero on every training row before it, so it can't be fitted or graded yet.

**When a test becomes meaningful** (`research_news_text.json` → `power`):
- **Target and its noise.** The target is RB not listed RB1: −2.79% against the matrix, z −4.0, n 4,180 over 2021–26, about 44 rows a week. The SE on that subset is about 6.8% / √weeks.
- **Weeks needed for 2 SE:**
  - the whole gap (2.8%): ~24 weeks;
  - half the gap: ~95 weeks;
  - a quarter: ~380 weeks.
- **What that means:**
  - Collection from Week 13 of 2026 reaches 24 weeks at the end of the 2027 regular season (6 + 18). That's the first useful test: rolling origin over 2026 W13 to 2027, on the sound path (`adopt_verdict`: not worse beyond 1 SE pooled, on the current season and on the rows it targets, with a sound reason). The sound reason is that Sleeper's projection, which the matrix uses, reads the same news.
  - The 2-SE protocol path also needs wins in 4 of 6 seasons, which is years away.
  - The signal touches about 18% of backup rows a week, so the gain has to come from those rows.

## 5. Recorded live (once wired)
- **What's recorded:**
  - `news_text.collect` polls the players whose `news_updated` moved since our last poll, newest first, up to 200 a build at one call per 0.25 s;
  - the first build of a season polls about 570 players over three builds; after that it's a few dozen a build;
  - each item becomes `{key, published, source, signals, url}`, and the text is dropped.
- **Ledger** (`scripts/ledger.py`):
  - `update_signals` records `news_text`: {player id: [[first_seen, published, key, [signals], url]]};
  - an item is recorded once, and a later poll never re-dates it;
  - `news_text_polled` keeps each player's timestamp at our last poll;
  - `news_text_polled_state` and `news_text_entries` read this week's and last week's files.
- **Not stored:** the item text. RotoWire's terms bar archiving, and the signals are what a test needs. If the owner wants rules refined on old items later, storing titles privately on the ledger branch is a one-line change; that's his call.
- **Build hook, to wire** (I didn't touch `build_board.py`; see the hand-off):
  1. In `features.live_signals`, after `out["news"]`:
     ```python
     import news_text
     out["news_text"] = news_text.live(out["news"], players, os.environ.get("LEDGER_DIR"), season, week)
     ```
     Put it in its own try/except, like the other signals.
  2. In `build_board.write_signals`, add `"news_text"` to `keep` and to the emptiness check.
  3. `ledger.update_signals` already records it.

## 6. Page proposal (not built; another agent owns `index.html`)
- **On the player card, the latest dated news line,** from `news_text.latest_line(entries, now)`:
  - our tag (e.g. "lead back", "split / committee", "limited snaps", "ruled out", "full practice");
  - the source name and its age in SAST ("RotoWire · Sat 18:40");
  - a link to the item: RotoBaller and FantasyPros items carry a URL, and RotoWire items link to the player's Sleeper page.
  - No text: the site is public and the blurbs are RotoWire's, RotoBaller's and FantasyPros' content.
- **A small chip on the lineup row** when the latest role tag disagrees with his slot: a starter tagged split, limited or demoted, or a bench player tagged lead or start. It's display only, with no weight, like the expert ranks before they were tested.
- **Board fields:** `news_tag`, `news_at`, `news_src`, `news_url` per player. That would also give rule 7 ("link each player's news") a real link.

## Files
- **New:**
  - `scripts/news_text.py`: rules, collector, features;
  - `tests/test_news_text.py`;
  - this report and `research_news_text.json`.
- **Changed:** `scripts/ledger.py` (the `news_text` record and readers).
- **Not changed:** own_model (no input without evidence), `build_board.py`, `features.py` and the workflow.
