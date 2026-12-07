# Mid-week practice lines and catching news (5 Dec 2026)

Owner, 5 Dec: "Again, etienne is fine. You missed news again. How can we get better at catching
news and updating? That means etienne should be the sub."

## What happened

The Week 13 board built about 23:00 UTC on Thursday 4 Dec (Sunday games) gave Travis Etienne Jr.
no status and the practice line "Did Not Participate In Practice", so a 70% chance of playing
("status and practice, 2020+ reports"). His number fell from 7.8 to 5.5, and the auto-sub for
DeVonta Smith went to another player.

- **Where the practice line comes from.** The card says "source: Sleeper", but only the status
  comes from Sleeper. The practice line is nflverse's current-week injury file
  (`injuries_2026.csv`), which nflverse refreshes daily through the week. The copy used was
  last modified 07:00 UTC Friday 4 Dec, so it held **Thursday's** practice, the latest day
  posted. Etienne's row: no game status, DNP, reason "Not injury related - personal matter".
- **Sleeper's practice fields are empty.** `practice_participation` and `practice_description`
  are null in all 1,828 news records the ledger kept for Week 13 (`signals_week_13.json`), so
  Sleeper gives us no practice line at all.
- **What the chance was fitted on.** `features.PlayProbability` is fitted on nflverse's weekly
  rows for 2020–25, which keep one line per player a week: the **final** report (Friday for a
  Sunday game) with its game status. The cell "no status, DNP" (0.70) is a Friday DNP that the
  team still left without a status.
- **The mismatch.** On Wednesday and Thursday nobody has a game status, because statuses come
  only with the final report. So the live board read every mid-week DNP as if it were a
  Friday DNP with no status.

## Evidence

Final reports, 2020–25, QB/RB/WR/TE, no game status (played = stats or offensive snaps):

| Final practice | All | Injury reason | Non-injury reason (rest, personal) |
|---|---|---|---|
| DNP | 0.703 (539) | 0.287 (171) | 0.897 (368) |
| Limited | 0.921 (771) | 0.938 (626) | 0.848 (145) |
| Full | 0.922 (4,398) | 0.917 (3,872) | 0.960 (526) |

The 0.70 cell mixes two groups. A player who sits out Friday with an injury and still has no
status mostly doesn't play (29%). A player resting or away for personal reasons mostly does
(90%).

**Who has a mid-week line and no status on the live board?** This is the Week 13 nflverse file
as of Thursday, joined to Sleeper's status at the time (ledger). It is one week's sample, so it
shows how the populations look, not a measured rate.

| Mid-week line (no nflverse status) | Sleeper: Q / D / Out / IR | Sleeper: none |
|---|---|---|
| DNP, injury | 21 / 2 / 9 / 0 (all 32) | 0 |
| DNP, non-injury | 0 | 6 (all 6) |
| Limited, injury | 33 / 0 / 0 / 4 | 3 |
| Full, injury | 4 / 0 / 0 / 5 | 25 (+1 unmatched) |
| Limited or full, non-injury | 0 | 5 |

Mid-week, Sleeper already flags every injured player who misses practice, and that flag is
merged in first (`merge_live_report`). So a DNP that still has no status after the merge is a
rest, maintenance or personal day: 6 of 6 here. Even on the final report, that group plays
90% of the time.

Brier score on the final-report non-injury no-status DNPs (the closest dated population):
- 0.131 when read at today's 0.70;
- 0.103 at 1.0 (the no-listing chance);
- 0.092 at their own rate, 0.90.

Mid-week, the group can only be more likely to play: a Wednesday rest day is often followed by
full practice on Friday. Injured players with no Sleeper status mid-week (25 full, 3 limited)
move from the final cells, 0.92–0.94, to 1.0.

**Limits.** No free source keeps daily practice history:
- nflverse overwrites each week with its final line;
- ESPN, PFR and the others are blocked here (see CLAUDE.md, data);
- Sleeper's practice fields are empty.

So no rolling-origin test of the mid-week line is possible, and the rule is adopted on the
sound path: it models something real (an unfinished report is not a final one) and is measured
where measurable (the table above). Replays and training rows are untouched, because they read
final lines only, so the pooled and 2026 points tests are exactly 0.

## The fix (adopted; narrowed after review, 5 Dec)

`matrix.midweek_lines` runs on live boards after Sleeper's statuses are merged and before
rule 3's teammates-out set. It clears a **non-injury** practice line with no game status, before
his team's final report: rest or personal reasons, read from nflverse's `practice_primary_injury`
(now in `sources.INJURY_COLS`; illness counts as an injury). Clearing means the chance is the
no-listing one (1.0), and the news inputs (`nw_*`) and the QB starter-certainty inputs
(`qb_avail`, through `Universe.midweek_cleared`) read no practice line either.

- A limited or full line with no status is cleared too: its final cells are 0.92–0.94.
- An **injured DNP with no status keeps today's reading**, the final cell, 0.70. Sleeper usually
  lists such a player by Thursday (32 of 32 here), but when it hasn't, the line is not dismissed.

The final report has ruled for a team (`returns.report_pending`, the one test, shared with the
hurt-in-the-game state) once any of these holds:
- any player of his team has a game status that week on the nflverse report;
- any player of a team whose game is on the same date (ET) has one. Final reports for a day's
  games come out together, so a team that lists nobody is not left "mid-week" until kickoff − 24 h;
- it is 24 hours or less before his kickoff (`FINAL_REPORT_LEAD`). This covers Thursday games,
  whose final report is on Wednesday, and Saturday, Monday and Christmas games the same way.

From then on, and for any listed status (Questionable included), today's rule applies. The
player card still prints the raw practice text (`model._status`, another agent's file; BACKLOG).

**Live board (FAST_BUILD, 5 Dec):**
- Etienne: 100% to play, 7.7 (healthy 7.7), no chance flag.
- Smith (Questionable, back, limited): 63%.
- The auto-sub for Smith is still Caleb Douglas, at 7.8 against Etienne's 7.7. The chance no
  longer decides it. It is now a 0.1-point call on our model's healthy values, which this fix
  doesn't touch. If Etienne should cover Smith on a tie, that belongs to the sub rule
  (`model._auto_subs`), which another agent owns.

## How we catch news today

| Source | What it gives | When we read it |
|---|---|---|
| Sleeper projection files (player objects) | Injury status and body part, now | Every build (`actuals.live_statuses`) |
| Sleeper players file | Depth order, news time, injury notes | At most once a day |
| nflverse injury file | That week's practice line (latest day posted) and, from the final report, game status | Daily refresh by nflverse (~07:00 UTC); cache per build |
| nflverse weekly rosters | Reserve list, inactives (earlier weeks only) | Per build |
| Sleeper news feed (`news_text`) | Phrase signals (role, availability, practice) | Collected, not used until tested |
| Builds | 19 a week (04:10 daily, 16:10 Mon–Sat, 01:10 Thu/Sat/Sun, 22:10 Thu/Fri/Sat UTC), plus team-news builds before each kickoff window | |

**Where it failed here:** a mid-week line was read as a final one. Our sources were up to date;
the reading was wrong.

## Ranked improvements

1. **Mid-week non-injury lines aren't final.** Done, as above. Cost: small.
2. **Split non-injury reasons in the final-report table** (`practice_primary_injury` "Not injury
   related", already in the nflverse file). This is the Friday version of Etienne's case.
   - Rolling origin 2021–26 on final reports: Brier 0.1228 → 0.1204 (−2.0%), better in every
     season; log loss 0.394 → 0.389, better in 5 of 6.
   - It changes the training rows' `p_play`: the no-status injury DNP cell falls 0.70 → 0.29,
     below `OUT_NOW_P`, so teammates' roles move. It therefore needs a full check before
     adoption.
   - Cost: small to code, plus a full check.
3. **Record nflverse's in-week practice lines in the ledger**, with the time first seen and the
   day. This creates the daily history no free source keeps. After a few weeks, fit:
   - the mid-week chance by day and reason;
   - Sleeper's mid-week Questionable, which is not an official designation. Today it is read
     as a final Questionable (Q + DNP: 42%).

   Cost: small; the payoff comes after about 6 recorded weeks.
4. **Test the `news_text` signals** already collected (rest, personal, return, limited). Add a
   "rest day / personal / not injury related" phrase rule now, so the signals accumulate. Cost:
   small; it can be tested around the end of 2027 (CLAUDE.md).
5. **Say which day's line it is** on the card ("DNP Thursday, final report Friday"). Cost: small
   (display; `model.py`, which another agent owns).
6. **More Thu/Fri evening builds.** The final report reaches Sleeper on Friday afternoon ET,
   and the 22:10 Friday build already follows it. An extra build would only narrow the window.
   Cost: Actions minutes; low value now that item 1 is done.

Note (7 Dec 2026): since the reason split (`reports/research_noninjury_reasons.md` §5), an injured DNP with no status reads the split injury cell (0.32), not the pooled 0.70 quoted above.
