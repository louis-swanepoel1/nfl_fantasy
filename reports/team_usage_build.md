# Team usage data (16 Dec 2026)

Owner: "another section on team usage where I can look at the flex position players and their usage ... compare Pat Bryant now to his wr team mates ... per position". This is the data side; the page comes later.

**Shape.** One shared file, `data/usage.json` (written once per build in `build_board.main` before the owner's board is built, so a failure lands in `inputs.warnings`; git-ignored; copied to the site by `board.yml` beside `teams.json`). 32 teams, 70 KB compact (5 RB/WR/TE at most 6 each); 12 copies inside the boards would be about 850 KB. Nothing is added to `board`, so `display.public_board` needs no change; team codes go through `display.page_board` so keys match the page. Replays don't write it.

`{"season","through_week","teams":{TEAM:{"WR"|"RB"|"TE":[{id,n,g4,sn4,rt4,tg4,ts4,rc4,ca4,cs4,rz4,pp4,sn,ts,pp,st}]}}}`, at most 6 a position, ordered by snap share, then targets, carries, id.

- Window: the team's last 4 played games (team rows with published stats); `g4` is his games among them (a missed game is not a game). A traded player counts only games for his current team.
- `sn4` mean snap share over his games; `ts4`/`cs4` his targets/carries over the team's totals across all 4 team games; `rz4` red-zone touches inside the 20 (play-by-play; a game whose play-by-play is out and has no touch counts 0, one not yet out is skipped, none out: null); `pp4` league-scoring points a game (`model.total_points`, returns included); `sn`, `ts`, `pp` season equivalents (`ts` over every team game); `st` Sleeper status Q/D/O/IR/NA when listed.
- `rt4` routes: always null today (nflverse 2026 participation unpublished; nothing is fetched). Fill it when `route_share.available` turns true.
- Players with no snaps in the window are left out. Sleeper id lets the page mark mine and free agents from the board's rosters.

**Tests:** `tests/test_team_usage.py` (7: window and shares, missed games, unpublished weeks, cap and id tie-break, red zone and status, failure warns, JSON), added to OFFLINE_TESTS. `scripts/dev/gate.py --no-numpy`: 3137 tests OK.

## Live check (Week 14 data, built from the current-season feeds)

DEN WR (Pat Bryant, id 12492, DEN):

| Player | g4 | snap4 | tgt4 | tgt share4 | rec4 | RZ4 | pts/g4 | season snap | season tgt share | pts/g |
|---|---|---|---|---|---|---|---|---|---|---|
| Courtland Sutton | 3 | .70 | 16 | .121 | 3 | 1 | 2.3 | .76 | .159 | 5.9 |
| Pat Bryant | 4 | .63 | 25 | .189 | 19 | 5 | 15.9 | .61 | .107 | 12.4 |
| Jaylen Waddle | 4 | .58 | 23 | .174 | 17 | 2 | 9.9 | .58 | .192 | 9.4 |
| Troy Franklin | 4 | .30 | 7 | .053 | 3 | 0 | 2.1 | .40 | .056 | 2.3 |
| Marvin Mims Jr. | 4 | .18 | 5 | .038 | 4 | 1 | 4.8 | .22 | .054 | 5.7 |

Bryant leads DEN WRs in targets, receptions, red-zone touches and points over the last 4, second in snaps.

LAC WR: McConkey .78 snap, 30 tgt (.291), 5 RZ, 15.4 pts; Johnston .74, 17 (.165), 8.7; Harris (O, 3 games) .64, 13; Davis .24, 1; Lambert-Smith .16, 4. LAC RB: Hampton .63, 68 carries (.613 share), 15 RZ, 12.0; Vidal (O) .38, 12 carries. LAC TE: Kolar .57, Njoku (Q) .46 with 14 targets.

Note: a full `matrix.Universe` build takes over 15 minutes cold, so the live check used the same current-season feeds directly through `team_usage.build`; the build path (`from_inputs`) reads the same fields from `inp.matrix`.
