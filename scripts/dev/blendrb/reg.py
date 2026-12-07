"""blendrb round: the registered RB candidates (reports/blendrb_round.md), added to round two's harness registries
(scripts/dev/blendfix2: common2.CANDS, refit2.VARIANTS) so the same refit and scoring code runs them. Offline."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "blendfix2"))

import numpy as np  # noqa: E402

import common2 as C  # noqa: E402
import refit2 as R2  # noqa: E402

FLOOR = 10.0          # starters only: om_xpts_cq >= 10 (the RB24 boundary; fixed before scoring)


def _st(M):
    lv = C.col(M, "om_xpts_cq")
    return np.where(np.isnan(lv), np.nan, lv * (lv >= FLOOR))


C.CANDS.update({
    "rqdc_x": lambda M, lv: C._flag_qd(M) * C.col(M, "om_xcar_cq"),
    "rqdt_x": lambda M, lv: C._flag_qd(M) * C.col(M, "om_xtgt_cq"),
    "rqds_x": lambda M, lv: C._flag_qd(M) * _st(M),
    "rw15c_x": lambda M, lv: C._wind15(M) * C.col(M, "om_xcar_cq"),
    "rw15t_x": lambda M, lv: C._wind15(M) * C.col(M, "om_xtgt_cq"),
    "rw15i_x": lambda M, lv: C._wind15(M) * C.col(M, "implied"),
    "rw15s_x": lambda M, lv: C._wind15(M) * _st(M),
    "rqbdc_x": lambda M, lv: C.col(M, "qb_good_delta") * C.col(M, "om_xcar_cq"),
    "rqbdt_x": lambda M, lv: C.col(M, "qb_good_delta") * C.col(M, "om_xtgt_cq"),
    "rqswt_x": lambda M, lv: C.col(M, "q_swap") * C.col(M, "om_xtgt_cq"),
})

RB_VARIANTS = {
    "q_cr": {"l2": ["rqdc_x", "rqdt_x"]},
    "q_crf": {"l2": ["rqdc_x", "rqdt_x"], "free": 0.01},
    "q_stf": {"l2": ["rqds_x"], "free": 0.01},
    "w_cr": {"l2": ["rw15c_x", "rw15t_x"]},
    "w_crf": {"l2": ["rw15c_x", "rw15t_x"], "free": 0.01},
    "w_impf": {"l2": ["rw15i_x"], "free": 0.01},
    "w_stf": {"l2": ["rw15s_x"], "free": 0.01},
    "c_cr": {"l2": ["rqbdc_x", "rqbdt_x", "rqswt_x"]},
    "c_crf": {"l2": ["rqbdc_x", "rqbdt_x", "rqswt_x"], "free": 0.01},
}
LEANS = ("w_lean_st", "c_lean")
R2.VARIANTS.update(RB_VARIANTS)

# the combined form (registered after the per-gap choices, before scoring): listed q_cr (λ), wind w_impf (λ/100),
# QB change c_crf (λ/100)
R2.VARIANTS["combo_RB"] = {"l2": ["rqdc_x", "rqdt_x", "rw15i_x", "rqbdc_x", "rqbdt_x", "rqswt_x"],
                           "free_cols": {"rw15i_x": 0.01, "rqbdc_x": 0.01, "rqbdt_x": 0.01, "rqswt_x": 0.01}}

# registered after combo_RB failed the sound check on 2026 (z -1.01, -0.014%), before scoring: the QB-change columns
# at the one penalty (c_cr, the other sound QB form) instead of λ/100 (c_crf)
R2.VARIANTS["combo_RB2"] = {"l2": ["rqdc_x", "rqdt_x", "rw15i_x", "rqbdc_x", "rqbdt_x", "rqswt_x"],
                            "free_cols": {"rw15i_x": 0.01}}
