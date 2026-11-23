# Fantasy Coach

A phone-first helper for my Sleeper fantasy football league. It reads league and NFL data, ranks my players and flags the risks behind start/sit and waiver calls. It never changes my lineup: Sleeper's API is read-only.

## League (orientation only: read live settings from Sleeper)
- Full PPR. Lineup: QB, RB, WR, WR, TE, FLEX (W/R/T), FLEX (W/R/T), K, DEF, four bench spots and one IR slot.
- Kicker scoring is distance-weighted: 3 points up to 39 yards, 4 for 40–49, 5 for 50+; a miss is −1.
- FAAB waivers with a $250 budget.
- Fantasy playoffs are Weeks 15–17. The top six teams go to the upper bracket.
- Keeper league: two keepers a season.
- Pull `roster_positions` and `scoring_settings` from the league endpoint instead of hard-coding them.

## Decision rules
These come from Week 11 of 2026. A matchup-first call started Dallas's third receiver (1 target) over the Chargers' top option (8 targets, 2 TDs).

1. **Volume before matchup.** Rank pass catchers by expected targets: recent target share (last four healthy games, weighted to recent) × projected team pass attempts. Matchup only nudges the estimate. Use the last five games for it, never season-long numbers.
2. **Game script.** Project pass attempts from the spread and total. Big favourites throw less once they're ahead. Flag a team's third receiver or second tight end as a volume risk when the team is favoured by 7 or more, however soft the matchup.
3. **One game is noise.** Flag games where the team threw 45+ passes, or where a teammate's absence inflated a player's role. Don't let those games drive the averages.
4. **Injuries.** Before inactives, show the risk. Once a player is confirmed active, rank him on his healthy role and ignore ranks that were discounted for the injury. Keep a re-aggravation note for back and soft-tissue injuries, because an active player can still sit after warmups.
5. **Late swap.** For each questionable starter, show his kickoff relative to the first lock and which player in a later game (e.g. Monday night) could replace him. Put a questionable late-game player in a flex spot whose backup plays later.
6. **Byes and playoffs.** Flag weeks where two or more starters share a bye, and show each player's Weeks 15–17 opponents. Check both before any waiver bid.
7. **News is outside the app.** Sleeper's injury status misses things like a coach announcing surgery. Show when each data source was last refreshed and link each player's news. I check news with Claude before each lock.

## Data
- **Sleeper API** (free, read-only, no key): `https://api.sleeper.app/v1`. Endpoints: `/state/nfl`, `/league/{id}`, `/league/{id}/rosters`, `/league/{id}/users`, `/league/{id}/matchups/{week}`, `/league/{id}/transactions/{week}`. Fetch `/players/nfl` at most once a day because it's large. Stay well under 1,000 calls a minute.
- **nflverse** (free, on GitHub): weekly player stats (`stats_player/stats_player_week_{season}.csv`), team stats (`stats_team/stats_team_week_{season}.csv`), snap counts, injury reports, and schedules with kickoff times and spread/total lines (`nfldata/data/games.csv`, kickoffs in ET). Confirm the current season is published before relying on it.
- Store kickoffs in UTC and show them in SAST (Africa/Johannesburg). ET kickoffs shift by an hour in SAST when US clocks change.

## v1 (ship before Week 12's Thursday games)
- One static page on GitHub Pages, readable on a phone, with two views:
  - **This week:** every rostered player with slot, opponent, kickoff (SAST), injury status, target share (last 4), team spread and total, expected targets and flags. Then a suggested lineup and late-swap notes.
  - **Byes and playoffs:** a Weeks 12–17 grid showing bye clashes and playoff opponents.
- A Python script builds `data/board.json`. A scheduled GitHub Action runs it every few hours from Thursday to Monday. The page only reads that file.
- `config.json` holds the league ID and my roster ID (11, "Questionable at Best"). No secrets are needed.
- Some weeks start before Thursday (Week 12 of 2026 opens on Wednesday). The Action also runs once a day on Tuesday and Wednesday.

## Acceptance test
Replay Week 11 of 2026 using data from before kickoff. The board must surface what we missed:
- McConkey's target rate compared with Flournoy's
- Flournoy as the third receiver on a big favourite
- McConkey's later kickoff, with a Monday-night fallback
- Pickens and Flournoy sharing the Week 14 bye

## How v1 applies the rules
- **Healthy game:** at least 20% of snaps and at least 60% of the player's usual snap share. A low-snap game followed by a missed game or an injury-report listing counts as a game he left hurt, and is left out.
- **Inflated role:** a core teammate (15%+ target share) was out and the player's share was over 1.5× his usual, and at least 6 points higher.
- **Pass attempts:** fitted on this season's earlier games, from the team's last five games (45+ pass games left out), the spread and the total.
- **Matchup:** targets the opponent allowed to the position over its last five games, capped at ±10%.
- **Lineup:** RB/WR/TE ranked by expected points (expected targets and carries × the player's points per touch, shrunk toward the position average). QB, K and DEF are kept as set in Sleeper unless unavailable.
- **Late swap:** covers questionable starters, and questionable bench players within 15% of the weakest starter. The suggested lineup adopts a rearrangement only when it costs 1 projected point or less.

## Running it
- `python scripts/build_board.py` builds `data/board.json` for the current week. Use `--week N` to choose a week, or `--replay N` for a pre-kickoff replay.
- `python -m unittest discover tests` runs the Week 11 acceptance replay against live data.
- `.github/workflows/board.yml` builds and deploys to GitHub Pages (Source: GitHub Actions).

## Working agreement
- Build in small slices. Run each slice against live data before calling it done.
- Propose a plan before any large change.
- When a rule changes, update this file, not just the chat.
