#!/usr/bin/env python3
"""Key role, round 2: the registered switch-on check of the two returns gates (research only; numpy).

    python3 scripts/dev/keyrole/r2_score.py [--record] [--candidate LAM.json]

Idea key_role.switch_on_returns (registered by register_r2.py before any score). Runs, in order:
  1. r1_joint_reproduced   round 1's joint_A returns block, unchanged; must give +4.01% (z 6.54) and pick-right
                           0.5769 -> 0.5927, else nothing below is scored.
  2. final_gates_walk_lam  THE PRIMARY: both gates at the final 2027 values in every season, lam from earlier
                           seasons only (a_returns.numbers), against today's gates scored the same way.
  3. final_gates_shipped_lam  diagnostic: one lam table for every season (in-sample), against today's gates with
                           origin/main's table. Scored only when data/returns_params.json "lam" differs from
                           origin/main's (the switch-on refit is written); until then it is recorded NOT RUN and a
                           preview is recorded under
                           final_gates_candidate_lam_preview (a diagnostic, never adoptable) with the table in
                           --candidate ({"lam": ..., "source": ...}: the unwritten refit), else the table fit_lam
                           gives on the pack's events gated at the final values.
The tree's switch state is read from derived_keyrole and written into the result: no name other than
returns.LEAD and returns.INFLATED may be served. 0 refit arms (lam is a closed-form ratio): deterministic, 1 run.
Edits nothing; writes scripts/dev/keyrole/r2_result.json (counts and scores only).
"""
from __future__ import annotations

import gzip
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import a_common as A  # noqa: E402
import a_returns as AR  # noqa: E402
import numpy as np  # noqa: E402
import derived_keyrole as DK  # noqa: E402
import returns as R  # noqa: E402
import returns_fit as RF  # noqa: E402

IDEA = "key_role.switch_on_returns"
GATES = ("returns.LEAD", "returns.INFLATED")
POS3 = AR.POS3
LT, IT = AR.G["returns.LEAD"]["today"], AR.G["returns.INFLATED"]["today"]
LF = {"RB": 0.10, "WR": 0.10, "TE": 0.04}             # the registered final values
IF = {"RB": 0.0125, "WR": 0.00625, "TE": 0.0125}
R1 = {"pct": 0.0401, "z": 6.54, "control": 0.5769, "path": 0.5927}
SOUND = "measured gates of a share change the card already prices"


def tree_state():
    """What derived_keyrole serves in this tree. Only the two gates may differ from today's."""
    miss = object()
    served = sorted(n for n in DK.DERIVED if DK.get(n, miss) is not miss)
    assert set(served) <= set(GATES), f"a name other than the two gates is served: {served}"
    assert DK.DERIVED["returns.LEAD"] == LF and DK.DERIVED["returns.INFLATED"] == IF
    assert LT == {"RB": 0.30, "WR": 0.15, "TE": 0.12} and IT == {"RB": 0.10, "WR": 0.05, "TE": 0.05}
    if served:
        assert served == sorted(GATES), served   # both gates on together (sorted: the order of DERIVED is not the point)
    return {"ON": bool(DK.ON), "HELD": list(DK.HELD), "served": served}


def numbers_fixed(rs, lead, infl, lam):
    """a_returns.numbers with one lam table for every season (the number as a page with that table serves it)."""
    num, flag = [], []
    for r in rs:
        ok, _, split = AR.gated(r, lead[r["pos"]], infl[r["pos"]], 4)
        d4 = r["during"][:AR.OUTCOME]
        base = sum(x[2] for x in d4) / len(d4)
        f = 1.0
        if ok:
            dim = R.opp(r["pos"])
            post, dur = R.post_share({"lam": lam}, r["pos"], dim, split), split[f"during_{dim}"]
            if post is not None and dur:
                f = min(1.0, post / dur)
        num.append(base * f)
        flag.append(ok)
    return np.array(num), np.array(flag)


def pack_lam(rs, lead, infl, current, before):
    ev = []
    for r in rs:
        ok, _, split = AR.gated(r, lead[r["pos"]], infl[r["pos"]], 4)
        if ok:
            ev.append({"season": r["s"], "pos": r["pos"], "split": split, "after_share": r["after_share"],
                       "after_carry_share": r["after_carry_share"], "last_after_week": r["last_after_week"]})
    return RF.fit_lam(ev, current, before)


def cells(rs, ctl, path, gc, gp):
    season = np.array([r["s"] for r in rs])
    pos = np.array([r["pos"] for r in rs])
    act = np.array([r["after_pts"] for r in rs])
    cl = np.array([f"{r['s']}{r['team']}{r['w']}" for r in rs])
    la, lb = np.abs(ctl - act), np.abs(path - act)
    assert A.paired(la, la, cl)["gain"] == 0.0                 # the control scores exactly 0 against itself
    out = {}
    for c in ("ALL",) + POS3:
        m = (season >= 2021) & ((pos == c) if c != "ALL" else True)
        per = {Y: A.paired(la[m & (season == Y)], lb[m & (season == Y)], cl[m & (season == Y)]) for Y in A.SEASONS}
        t = m & (np.abs(path - ctl) >= 0.05)
        sub = A.paired(la[t], lb[t], cl[t])
        v = A.P.verdict(per, subset=sub, sound=SOUND)
        pr = AR.pick_right(None, season[m], pos[m], ctl[m], path[m], act[m])
        pr_ok = pr.get("z") is None or pr["z"] >= -1.0
        out[c] = {"rows": int(m.sum()), "gated_control": int(gc[m].sum()), "gated_arm": int(gp[m].sum()),
                  "gated_by_season": {Y: [int(gc[m & (season == Y)].sum()), int(gp[m & (season == Y)].sum())] for Y in A.SEASONS},
                  "per_season": per, "pooled": v.get("pooled"), "pooled_rows": A.paired(la[m], lb[m], cl[m]),
                  "targeted": sub, "verdict": v.get("verdict"), "adopt": v.get("adopt"), "path": v.get("path"),
                  "guard": v.get("guard"), "season_block": v.get("season_block"), "reasons": v.get("reasons"),
                  "season_check": A.P.season_check(per), "pick_right": pr, "pick_right_ok": bool(pr_ok),
                  "passes": bool(v["adopt"] and pr_ok)}
    return out


def show(name, res):
    for c, x in res.items():
        pr, po = x["pick_right"], x["pooled"]
        print(f"{name} {c}: rows {x['rows']} gated {x['gated_control']}->{x['gated_arm']} | miss size pct {po.get('pct')} z {po.get('z')} "
              f"| targeted n {x['targeted'].get('n')} z {x['targeted'].get('z')} | pick-right {pr['control']}->{pr['path']} z {pr['z']} pairs {pr['pairs']} "
              f"| {x['verdict']} ({x['path']}) guard {x['guard']} passes {x['passes']}")
        print("   seasons (n, pct, z):", {Y: (d.get("n"), d.get("pct"), d.get("z")) for Y, d in x["per_season"].items()})
        print("   pick-right seasons:", {Y: (d["pairs"], d["control"], d["path"]) for Y, d in pr["seasons"].items()})


def main(record=False, candidate=None):
    state = tree_state()
    # the harness sets each arm's gates itself (a_returns.gated writes R.LEAD / R.INFLATED); with the tree's switch on,
    # derived_keyrole.get would hand every arm, the control included, the derived gates. Score with the switch off:
    # the arms are exactly the values named (control today's, path the final values), whatever the tree says.
    DK.ON = False
    rs = json.loads(gzip.decompress(AR.PACK.read_bytes()))
    n = {p: sum(1 for r in rs if r["s"] >= 2021 and r["pos"] == p) for p in POS3}
    assert n == {"RB": 494, "WR": 1729, "TE": 462}, n
    out = {"idea": IDEA, "tree_state": state, "rows_2021_26": n, "seeds": "0 refit arms (deterministic, 1 run)"}

    # 1. the harness check
    keep, A.save = A.save, lambda name, obj: None             # joint() would rewrite round 1's saved result
    try:
        j = AR.joint()["cells"]["ALL"]
    finally:
        A.save = keep
    got = {"pct": j["pooled"].get("pct"), "z": j["pooled"].get("z"), "control": j["pick_right"]["control"], "path": j["pick_right"]["path"]}
    ok = (round(got["pct"], 4) == R1["pct"] and got["z"] == R1["z"] and got["control"] == R1["control"] and got["path"] == R1["path"])
    out["r1_joint_reproduced"] = {"expected": R1, "got": got, "reproduced": bool(ok)}
    if record:
        A.record(IDEA, "r1_joint_reproduced", out["r1_joint_reproduced"])
    if not ok:
        print("HARNESS CHECK FAILED", got)
        return save(out, 1)

    # 2. the primary
    ctl, gc = AR.numbers(rs, LT, IT, 4)
    arm, gp = AR.numbers(rs, LF, IF, 4)
    out["final_gates_walk_lam"] = cells(rs, ctl, arm, gc, gp)
    self_ = cells(rs, ctl, ctl, gc, gc)["ALL"]
    assert self_["pooled_rows"]["gain"] == 0.0 and self_["targeted"]["n"] == 0
    out["control_vs_itself"] = self_["pooled_rows"]["gain"]
    show("PRIMARY", out["final_gates_walk_lam"])
    if record:
        A.record(IDEA, "final_gates_walk_lam", out["final_gates_walk_lam"])

    # 3. the shipped-lam diagnostic (or its preview while the refit is not written)
    here = json.loads((A.ROOT / "data" / "returns_params.json").read_text())
    main_ = json.loads(subprocess.run(["git", "show", "origin/main:data/returns_params.json"], cwd=A.ROOT,
                                      capture_output=True, text=True, check=True).stdout)
    cur, before = here["current"], here["before"]
    written = here["lam"] != main_["lam"]
    cand = json.loads(Path(candidate).read_text()) if candidate and not written else None
    lam_new = here["lam"] if written else cand["lam"] if cand else pack_lam(rs, LF, IF, cur, before)
    c0, g0 = numbers_fixed(rs, LT, IT, main_["lam"])
    c1, g1 = numbers_fixed(rs, LF, IF, lam_new)
    d = cells(rs, c0, c1, g0, g1)
    d["lam_old"], d["lam_new"], d["lam_new_source"] = main_["lam"], lam_new, (
        "data/returns_params.json" if written else cand["source"] if cand else f"fit_lam on the pack's events gated at the final values (current {cur}, before {before}); NOT the file")
    name = "final_gates_shipped_lam" if written else "final_gates_candidate_lam_preview"
    out[name] = d
    show(name, {k: v for k, v in d.items() if k in ("ALL",) + POS3})
    if not written:
        out["final_gates_shipped_lam"] = {"outcome": "NOT RUN", "reason": (
            "data/returns_params.json 'lam' equals origin/main's and derived_keyrole.ON is False in this tree (round 2 task 1 "
            "stopped at its proof gate): no refitted table is written, so there is no shipped table to score. The preview "
            "variant final_gates_candidate_lam_preview scores the table the refit would write.")}
    if record:
        A.record(IDEA, "final_gates_shipped_lam", out["final_gates_shipped_lam"] if not written else d)
        if not written:
            A.record(IDEA, name, d, "DIAGNOSTIC, never adoptable (registered after the primary was scored, because the "
                     "switch-on refit was not written): final_gates_shipped_lam's comparison with the lam table the "
                     "switch-on refit would write (returns_fit.fit_lam on events gated at the final values), in-sample.")
    return save(out, 0)


def save(out, rc):
    (HERE.parent / "r2_result.json").write_text(json.dumps(A.clean(out), indent=1, sort_keys=True) + "\n")
    return rc


if __name__ == "__main__":
    sys.exit(main("--record" in sys.argv, sys.argv[sys.argv.index("--candidate") + 1] if "--candidate" in sys.argv else None))
