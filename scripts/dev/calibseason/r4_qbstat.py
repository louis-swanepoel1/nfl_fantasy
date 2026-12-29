"""Calib-season round 4, task 1: the registered primary served_qb_joint_nested_on_branch (idea calib_r4_v22_on).

    $P scripts/dev/calibseason/r4_qbstat.py primary     # control, joint (primary), joint_fixed, cells; Registry.record
    $P scripts/dev/calibseason/r4_qbstat.py parity      # qb_base_refit_parity (after the switch and the repack)

Both sides go through THIS branch's Base QB at HEAD (own_model.RIDGE QB 1000 via derived_calib, derived_kdef on,
FIELDS_VERSION 22): walk.Frame imports the branch's own_model / own_model_eval. Per-season picks are the frozen
ones of reports/registry/qb_statline_20261228.jsonl (joint.picks() reads the res_<CONST>.json files they were
recorded from; checked equal here). Deterministic (ridge and mean shift): one run, no seeds.
Writes only QBSTAT_OUT/res_r4_*.json and, through protocol.Registry, reports/registry/calib_season_r4_20261228.jsonl.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "qbstat"))
import walk as W  # noqa: E402
import joint as J  # noqa: E402
import grid as G  # noqa: E402

REG4 = ROOT / "reports" / "registry" / "calib_season_r4_20261228.jsonl"
IDEA = "calib_r4_v22_on"


def frozen_picks_match() -> bool:
    """The res_<CONST>.json picks equal the DERIVED-OFF nested_wf results recorded in the qb_statline registry."""
    want = {c: J.picks()[c] for c in J.PARTS}
    rec = [json.loads(x) for x in W.REG.read_text().splitlines() if x.strip()]
    found = {c: False for c in J.PARTS}
    for d in rec:
        r = d.get("result")
        if d.get("kind") != "result" or not isinstance(r, dict) or r.get("outcome") != "DERIVED-OFF" or "picks" not in r:
            continue
        p = {int(s): v for s, v in r["picks"].items()}
        for c in J.PARTS:
            if p == want[c]["picks"] and r.get("pick_2027") == want[c]["pick_2027"]:
                found[c] = True
    return all(found.values())


def brief(sc: dict) -> dict:
    return {"n": sc["n"], "pooled": sc["pooled"], "seasons": sc["seasons"], "targeted": sc["targeted"],
            "pick_right": sc["pick_right"], "pick_right_seasons": sc["pick_right_seasons"],
            "six_season_only": sc["six_season_only"]}


def primary():
    import numpy as np
    import protocol as P
    import derived_qbstat as DQ
    import own_model as OM
    # Re-run it from a checkout of the scoring commit e80cc9f4: from the switch-on commit the packs hold the
    # switched-on qb_own (derived_qbstat.PACKS_ON), so today's arm no longer exists at HEAD.
    assert not DQ.ON, "the primary is scored before the switch flips"
    reg = P.Registry(REG4)
    F = W.Frame()
    base = F.served()
    ctrl_pred = F.served(F.arm_rows(W.load_own({})))
    ctrl = W.score(F, base, ctrl_pred, cells=False)
    control = {"gain": ctrl["pooled"].get("gain"), "max_pred_diff": float(np.nanmax(np.abs(base - ctrl_pred))),
               "n": ctrl["n"]}
    W.log("control", control)
    assert control["max_pred_diff"] == 0.0, control
    cache = {"today": base}
    A = J.arms()
    out = {"head": {"ridge_qb": OM.ridge("QB"), "fields_version": OM.FIELDS_VERSION,
                    "frozen_picks_match_registry": frozen_picks_match(),
                    "picks": {c: J.picks()[c] for c in J.PARTS}},
           "control": control, "arms": {}}
    for name in ("joint", "joint_fixed"):
        pred = J.served_arm(F, A[name], cache)
        sc = W.score(F, base, pred, cells=True, close1=True)
        ent = reg.entry(IDEA, "served_qb_joint_nested_on_branch") if name == "joint" else None
        vd = W.verdict(sc, J.SOUND, ent)
        moved = np.abs(pred - base)
        out["arms"][name] = G.clean({**brief(sc), "cells": sc["cells"], "pick_right_close1": sc["pick_right_close1"],
                                     "verdict": vd, "max_move": float(np.nanmax(moved)),
                                     "rows_moved_005": int(np.nansum(moved >= W.MOVE))})
        W.log(name, "gain", sc["pooled"].get("gain"), "z", sc["pooled"].get("z"), "pick z", sc["pick_right"]["z"],
              "adopt", vd["adopt"])
    (W.OUT / "res_r4_primary.json").write_text(json.dumps(out, indent=1))
    j, f = out["arms"]["joint"], out["arms"]["joint_fixed"]

    def rec(a):
        return {"n": a["n"], "pooled": a["pooled"], "pick_right": a["pick_right"],
                "seasons": {s: {k: d.get(k) for k in ("n", "mae_a", "mae_b", "gain", "se", "z", "pct")}
                            for s, d in a["seasons"].items()},
                "pick_right_seasons": {s: {k: d.get(k) for k in ("close_pairs_today", "today", "arm", "diff", "se", "z")}
                                       for s, d in a["pick_right_seasons"].items()},
                "targeted": a["targeted"]["pooled"], "targeted_n": a["targeted"]["n"],
                "six_season_only": a["six_season_only"], "max_move": a["max_move"], "rows_moved_005": a["rows_moved_005"]}
    reg.record(IDEA, "served_qb_joint_nested_on_branch",
               {**rec(j), "control": control, "verdict": j["verdict"], "adopt": j["verdict"]["adopt"],
                "frozen_picks_match_registry": out["head"]["frozen_picks_match_registry"],
                "base": {"ridge_qb": out["head"]["ridge_qb"], "fields_version": out["head"]["fields_version"]},
                "seeds": "none (ridge and mean shift are deterministic; one run)"})
    reg.record(IDEA, "served_qb_fixed2027_as_shipped", {**rec(f), "verdict_if_primary": f["verdict"]["verdict"],
                                                         "note": "in sample, never adoptable"})
    reg.record(IDEA, "qb_cells_on_branch", {"cells": j["cells"], "pick_right_close1": j["pick_right_close1"],
                                            "thin_under": W.THIN})
    print(json.dumps({"control": control, "joint": rec(j), "verdict": j["verdict"], "fixed": rec(f)}, default=str)[:20000])


if __name__ == "__main__":
    {"primary": primary}[sys.argv[1]]()
