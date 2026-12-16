#!/usr/bin/env python3
"""live.py MODE OUT [WEEK]: one owner-board build with the fully-healthy switch forced off or on (never the file), the
board written to OUT. A check for reports/research_healthy_share.md; the Blend's exports are fitted on the old
columns, so the "on" number is what a flip without a store rebuild would serve, an indication only.

    python scripts/dev/healthy2/live.py off /scratch/off.json 15
    python scripts/dev/healthy2/live.py on  /scratch/on.json 15"""
import runpy
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))
import healthy_share as HS  # noqa: E402

mode, out = sys.argv[1], sys.argv[2]
week = sys.argv[3:4]
HS.FORCE = {p: mode == "on" for p in HS.POS}
sys.argv = ["build_board.py", "--out", out, "--others-budget", "0"] + (["--week", week[0]] if week else [])
runpy.run_path(str(SCRIPTS / "build_board.py"), run_name="__main__")
