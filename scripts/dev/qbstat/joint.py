"""QB stat-line task 3: the registered joint primary (idea qb_statline, variant joint_nested_served).

    python scripts/dev/qbstat/joint.py register        # joint_minus_<constant> and joint_fixed diagnostics, BEFORE any score
    python scripts/dev/qbstat/joint.py remake six|wide # qb_own re-made for every season's combination (both windows)
    python scripts/dev/qbstat/joint.py score           # serve, score, verdict, Registry.record; QBSTAT_OUT/res_joint.json

Arm 'derived': every constant with outcome DERIVED-OFF that reaches the served QB number (task 1: qb_proj's
K_GAMES, CAL_SEASONS, K_DEF, SEASON_WEIGHT; task 2 has none), each at its own nested walk-forward pick for season Y
(res_<CONST>.json 'picks'), all together. Season Y's prediction comes from the served walk on rows re-made under
season Y's combination (the per-constant method, applied to the combination). Today's constants are the control.
No seeded fit: ridge and mean shift are deterministic, one run."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import walk as W  # noqa: E402
import grid as G  # noqa: E402

PARTS = ("qb_proj.K_GAMES", "qb_proj.CAL_SEASONS", "qb_proj.K_DEF", "qb_proj.SEASON_WEIGHT")
IDEA = "qb_statline"
SOUND = G.SOUND


def picks() -> dict:
    out = {}
    for c in PARTS:
        r = json.loads((W.OUT / f"res_{c}.json").read_text())
        assert r["outcome"] == "DERIVED-OFF", (c, r["outcome"])
        out[c] = {"picks": {int(s): v for s, v in r["picks"].items()}, "pick_2027": r["pick_2027"]}
    return out


def arms() -> dict:
    """{arm: {season: override}}; 'joint' is the primary; joint_minus_<c> drop one part; joint_fixed is
    every part at its 2027 pick in every season (the registered pooled_opt diagnostic)."""
    P = picks()
    seasons = sorted(P[PARTS[0]]["picks"])
    out = {"joint": {s: {c: P[c]["picks"][s] for c in PARTS} for s in seasons}}
    for d in PARTS:
        out[f"joint_minus_{d.split('.')[1]}"] = {s: {c: P[c]["picks"][s] for c in PARTS if c != d} for s in seasons}
    out["joint_fixed"] = {s: {c: P[c]["pick_2027"] for c in PARTS} for s in seasons}
    return out


def register():
    import protocol as P
    reg = P.Registry(W.REG)
    for d in PARTS:
        v = f"joint_minus_{d.split('.')[1]}"
        if reg.entry(IDEA, v) is None:
            reg.register(IDEA, v, f"Diagnostic, never adoptable: the joint arm without {d} (that constant at today's, "
                         "the other parts at their nested picks season by season); scored as the primary. Run for "
                         "every part, before the primary is read, so the weakest part is named on evidence if the "
                         "joint fails while parts pass.", primary=False)
    if reg.entry(IDEA, "joint_fixed") is None:
        reg.register(IDEA, "joint_fixed", "Diagnostic, never adoptable: every part at its 2027 nested pick in every "
                     "season (K_GAMES 3, CAL_SEASONS 8, K_DEF 12800, SEASON_WEIGHT d 3), the values the switch "
                     "would ship; also serves the registered pooled_opt, raw_qb_own and predict_only readings.",
                     primary=False)


def combos() -> list[dict]:
    seen = {}
    for a in arms().values():
        for o in a.values():
            seen[W.tag(o)] = o
    return list(seen.values())


def served_arm(F, arm: dict, cache: dict):
    import numpy as np
    D = F.D0
    pred = np.full(D.n, np.nan)
    for s, o in arm.items():
        t = W.tag(o)
        if t not in cache:
            cache[t] = F.served(F.arm_rows(W.load_own(o))) if t != "today" else F.served()
        m = D.season == s
        pred[m] = cache[t][m]
    return pred


def score():
    import numpy as np
    import protocol as P
    F = W.Frame()
    base = F.served()
    reg = P.Registry(W.REG)
    cache = {"today": base}
    A = arms()
    res = {"parts": list(PARTS), "picks": {c: v for c, v in picks().items()}, "arms": {}}
    for name, arm in A.items():
        pred = served_arm(F, arm, cache)
        sc = W.score(F, base, pred, cells=True, close1=True)
        ent = reg.entry(IDEA, "joint_nested_served") if name == "joint" else None
        vd = W.verdict(sc, SOUND, ent)
        moved = np.abs(pred - base)
        res["arms"][name] = G.clean({**{k: sc[k] for k in ("seasons", "pooled", "targeted", "pick_right",
                                                           "pick_right_seasons", "six_season_only",
                                                           "pick_right_close1", "cells", "n")},
                                     "verdict": vd, "max_move": float(np.nanmax(moved)),
                                     "rows_moved_005": int(np.nansum(moved >= W.MOVE))})
        W.log(name, "gain", sc["pooled"].get("gain"), "z", sc["pooled"].get("z"), "pick z", sc["pick_right"]["z"],
              "adopt", vd["adopt"], vd.get("verdict"))
    fx = {c: picks()[c]["pick_2027"] for c in PARTS}
    own = W.load_own(fx)
    res["raw_qb_own"] = G.clean({"value": fx, **{k: W.raw_own(F, own)["pooled"].get(k) for k in ("gain", "se", "z", "pct")}})
    po = W.score(F, base, F.predict_only(F.arm_rows(own)), cells=False)
    res["predict_only"] = G.clean({"value": fx, **G.brief(po)})
    j = res["arms"]["joint"]
    reg.record(IDEA, "joint_nested_served", {"pooled": j["pooled"], "pick_right": j["pick_right"],
                                             "seasons_z": {s: d.get("z") for s, d in j["seasons"].items()},
                                             "targeted": j["targeted"]["pooled"], "verdict": j["verdict"],
                                             "adopt": j["verdict"]["adopt"], "n": j["n"]})
    reg.record(IDEA, "cells", j["cells"])
    reg.record(IDEA, "six_season_only", j["six_season_only"])
    reg.record(IDEA, "pick_right_close1", j["pick_right_close1"])
    f = res["arms"]["joint_fixed"]
    reg.record(IDEA, "pooled_opt", {"value": fx, "pooled": f["pooled"], "pick_right": f["pick_right"],
                                    "seasons_z": {s: d.get("z") for s, d in f["seasons"].items()}})
    reg.record(IDEA, "raw_qb_own", res["raw_qb_own"])
    reg.record(IDEA, "predict_only", res["predict_only"])
    for name, a in res["arms"].items():
        if name.startswith("joint_") :
            reg.record(IDEA, name, {"pooled": a["pooled"], "pick_right": a["pick_right"],
                                    "seasons_z": {s: d.get("z") for s, d in a["seasons"].items()},
                                    "adopt_if_primary": a["verdict"]["adopt"], "verdict": a["verdict"]["verdict"]})
    (W.OUT / "res_joint.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    elif cmd == "remake":
        W.remake(combos(), sys.argv[2])
    elif cmd == "score":
        score()
