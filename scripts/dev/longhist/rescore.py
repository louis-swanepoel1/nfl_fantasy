"""Longer history, step 6: four live decisions re-scored on the six-season and the wide adoption window (research
only; numpy; nothing live reads this; no switch changes).

    python scripts/dev/longhist/rescore.py rboff          # wide rows 2018-2020 with the RB share split off (3 builds)
    python scripts/dev/longhist/rescore.py rb             # rescore_rb_split: Base alone, RB, split off -> on
    python scripts/dev/longhist/rescore.py qb             # rescore_qb_own: matrix designs -> own_model at QB
    python scripts/dev/longhist/rescore.py diag           # the window diagnostics from the saved tables (no walks)

Writes .cache/longhist/rescore_*.{npy,json} and reports/longer_history_rescore.json (one key per command).
Every comparison is "gain of B over A", + = B better, on rows both arms grade, paired, SE clustered by team-game,
seasons pooled with equal weights (own_model_eval.by_pos_season). Six-season figures are the 2021-26 seasons of
the wide walk, which equal the six-season harness to the bit (reports/longer_history.md section 2; re-checked
against .cache/longhist/default_new.npz in every command here).
"""
from __future__ import annotations

import copy
import gzip
import json
import math
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "seasonwt"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "longhist"))

OUT = ROOT / ".cache" / "longhist"
RB_OFF = OUT / "rb_off"
RES = ROOT / "reports" / "longer_history_rescore.json"
ARM_H = Path("/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/arms/H")   # the 25 Dec run's off arm (RB off)
OFF_POS = ("WR", "TE")          # model.SHARE_SPLIT_POS before RB joined (FIELDS_VERSION 19)
SIX = list(range(2021, 2027))


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def split_off():
    import model
    assert model.SHARE_SPLIT_TUNED and "RB" in model.SHARE_SPLIT_POS
    model.SHARE_SPLIT_POS = OFF_POS


def rboff_one(season: int):
    split_off()
    import rows as LR
    LR.build_one(season, LR.WIDE_FIRST, RB_OFF)


def rboff():
    for s in (2018, 2019, 2020):
        subprocess.run([sys.executable, __file__, "rboff-one", str(s)], check=True)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "rboff-one":
        rboff_one(int(sys.argv[2]))
    elif cmd == "rboff":
        rboff()
    else:
        import rescore_run
        rescore_run.main(cmd)
