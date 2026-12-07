"""wrwhy full check: the control rebuild (offline; numpy). Main's WR design (L2 penalty qd_x only, the untagged
penalties) rebuilt from scratch with rebuild_wf.py on the same matrix, so the K3 rebuild is compared against a
rebuild that differs only in the penalty. reports/research_mcconkey_douglas.md, "Full check".

    .cache/venv/bin/python scripts/dev/wrwhy/rebuild_control.py OUT_DIR
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "blendfix")]

import blend_model as BM  # noqa: E402
import rebuild_wf as RW  # noqa: E402

if __name__ == "__main__":
    BM.L2_PENALTY["WR"] = dict(BM.L2_PENALTY_UNTAGGED["WR"])     # train_blend.L2_PENALTY is the same dict object
    assert RW.TB.L2_PENALTY["WR"] == {"qd_x": 0.01}
    RW.main("WR", ROOT / ".cache/blend/fix2/mat2_WR", sys.argv[1], ROOT / ".cache/blend/fix2/wf2/WR.json.gz",
            (2026, 12))
