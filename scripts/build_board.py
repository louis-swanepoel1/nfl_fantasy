"""Build data/board.json.

    python scripts/build_board.py              # live: the current/next week
    python scripts/build_board.py --week 12    # live data for a given week
    python scripts/build_board.py --replay 11  # pre-kickoff replay of a past week
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from model import Inputs, build_board  # noqa: E402
from sources import ROOT, Fetcher, kickoff_utc  # noqa: E402


def pick_week(schedule: list[dict], now: datetime) -> int:
    """The earliest week that still has a game starting within the last 4 hours
    or later. So the board flips to next week once Monday night is over."""
    future = [int(g["week"]) for g in schedule if kickoff_utc(g) > now - timedelta(hours=4)]
    return min(future) if future else max(int(g["week"]) for g in schedule)


def gather(week: int | None = None, replay: int | None = None, config_path: Path | None = None,
           fetcher: Fetcher | None = None) -> Inputs:
    cfg = json.loads((config_path or ROOT / "config.json").read_text())
    f = fetcher or Fetcher()
    league_id, roster_id = cfg["league_id"], int(cfg["roster_id"])

    f.sleeper("/state/nfl")  # records Sleeper refresh time; week comes from the schedule
    league = f.sleeper(f"/league/{league_id}")
    season = int(league["season"])
    users = {u["user_id"]: u for u in f.sleeper(f"/league/{league_id}/users")}
    rosters = f.sleeper(f"/league/{league_id}/rosters")
    roster = next(r for r in rosters if r["roster_id"] == roster_id)
    owner = users.get(roster.get("owner_id"), {})
    roster_name = (owner.get("metadata") or {}).get("team_name") or owner.get("display_name") or f"Roster {roster_id}"

    schedule = f.schedule(season)
    if not schedule:
        raise SystemExit(f"nflverse has no {season} schedule yet")
    now = datetime.now(timezone.utc)

    if replay:
        wk = replay
        m = next(x for x in f.sleeper(f"/league/{league_id}/matchups/{wk}") if x["roster_id"] == roster_id)
        players, starters, reserve = m["players"], m["starters"], []
        injury_source = "nflverse"
        # Pretend it's just before that week's first kickoff.
        now = min(kickoff_utc(g) for g in schedule if int(g["week"]) == wk) - timedelta(hours=1)
    else:
        wk = week or pick_week(schedule, now)
        players, starters = roster["players"] or [], roster["starters"] or []
        reserve = roster.get("reserve") or []
        injury_source = "sleeper"

    pw = f.player_weeks(season)
    if not pw:
        raise SystemExit(f"nflverse has no {season} player stats yet")
    inputs = Inputs(
        season=season, week=wk, league=league, roster_name=roster_name, roster_id=roster_id,
        roster_players=list(dict.fromkeys(players + reserve)), starters=starters, reserve=reserve,
        sleeper_players=f.sleeper_players(), player_weeks=pw, team_weeks=f.team_weeks(season),
        snaps=f.snaps(season), injuries=f.injuries(season), schedule=schedule,
        injury_source=injury_source, now=now,
    )
    inputs.refreshed = f.refreshed
    return inputs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", type=int)
    ap.add_argument("--replay", type=int, help="replay a past week with pre-kickoff data")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    board = build_board(gather(week=args.week, replay=args.replay))
    out = args.out or ROOT / "data" / ("board.json" if not args.replay else f"replay_week{args.replay}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(board, indent=1))
    print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}: "
          f"Week {board['week']}, {len(board['players'])} players")


if __name__ == "__main__":
    main()
