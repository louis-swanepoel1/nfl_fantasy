"""League points history: live replay of a past week (pre-kickoff data), the built code against the code before
(reports/league_points_build.md). Standard library.

    python scripts/dev/lpts/replay.py WEEK OUT.json [--before]

--before runs the same build with the history on nflverse PPR and WR without om_ret (own_model.LEAGUE_PTS off,
om_ret out of FEATURES, FIELDS_VERSION 13): the code before the build, as the full check's control proved (identical rows)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import own_model as OM  # noqa: E402

if "--before" in sys.argv:
    sys.argv.remove("--before")
    for p in OM.LEAGUE_PTS:
        OM.LEAGUE_PTS[p] = False
    OM.FEATURES["WR"] = [n for n in OM.FEATURES["WR"] if n not in OM._WR_IN]
    OM.FIELDS_VERSION = 13      # rows cached by the built code (stamped 14) are refilled with the PPR history
week, out = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], "--replay", week, "--out", out]
import build_board  # noqa: E402
build_board.main()
