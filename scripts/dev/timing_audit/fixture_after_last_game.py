"""Week-timing audit: the "after the week's last game, before the roll" moment as a fixture.

    python3 scripts/dev/timing_audit/fixture_after_last_game.py IN_BOARD.json OUT_BOARD.json ISO_CLOCK

Takes a saved live board, marks every player whose kickoff is at or before the clock as played
(locked, game_state final when 3.5 h have passed, actual_pts 0.0 where the board has none: a stand-in
score), sets generated_at to the clock and re-runs the build's suggestions (scripts/suggestions.py,
a pure function of the board). Everything else stays as the saved build made it, so sections the
build computes from live data (waivers, coming weeks, matchup odds) are as of the saved build: the
report says which findings rest on code reading for this moment.
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import suggestions  # noqa: E402


def ts(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def main(src, dst, clock):
    b = json.load(open(src))
    now = ts(clock)
    for p in b.get("players") or []:
        ko = p.get("kickoff_utc")
        if ko and ts(ko) <= now:
            p["locked"] = True
            p["game_state"] = "final" if now - ts(ko) >= timedelta(hours=3, minutes=30) else "live"
            if p.get("actual_pts") is None:
                p["actual_pts"] = 0.0
    b["generated_at"] = clock
    b["suggestions"] = suggestions.suggestions(b)
    json.dump(b, open(dst, "w"))
    print(dst, clock, {k: len(v) for k, v in b["suggestions"].items()})


if __name__ == "__main__":
    main(*sys.argv[1:4])
