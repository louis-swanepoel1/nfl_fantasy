"""Pick-right re-check, task 3: re-score the class A entries of inventory.json on identical pairs (research only).

Each entry's committed inputs are loaded through its ORIGINAL module (imported, never edited); the control and arm
numbers go to protocol.pick_right (this branch) with the original scorer's pair group:
  primary   identical_pairs_control_close  close pairs from the CONTROL's numbers within the band (3.0), both arms
            on that one set, team-game clustered bootstrap, seasons 2021-26 at equal weight (wide seasons before 2021
            are reported pooled only, beside, never in the primary z; owner 25 Dec "Widen; old seasons pooled only")
  diag      per_arm_close_sets (the original scorer's own reading, reproduced with its own function)
  diag      all_pairs (identical pairs, no band: close=None)

    python scripts/dev/pickright/rescore.py <entry id>    # one entry -> scripts/dev/pickright/results/<id>.json
    python scripts/dev/pickright/rescore.py record        # one registry result per variant, every entry in it

Standard library plus numpy (offline). Seeds: none of the five re-scored arms refits trees or boosted models (ridge
walks and a fitted table), so there is one prediction per arm and no seed merge.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RES = HERE / "results"
JOB7 = Path(os.environ.get("JOB7_WORKTREE", "/home/user/nfl_fantasy/.claude/worktrees/job7"))   # branch
# origin/claude/derive-later-clocks (d1a4327f): research_derived_later.py and reports/derived_later_t1.json
JOB7_FROZEN = HERE / "inputs_job7_rows.json.gz"   # committed: the F.T rows' control/arm/actual (job7_frozen)
JOB7_CACHE = Path(os.environ.get("DERIVED_LATER_CACHE", "/tmp/claude-0/s/411218860976/scratchpad/job7chk"))
SIX = tuple(range(2021, 2027))
CLOSE = 3.0
REGISTRY = ROOT / "reports" / "registry" / "pick_right_recheck_20261229.jsonl"
IDEA = "shared_pick_right_recheck"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def branch_protocol():
    """This branch's protocol.py (pick_right), loaded by path under its own name so an original module's own
    `import protocol` (another worktree's copy) is left alone."""
    spec = importlib.util.spec_from_file_location("protocol_pickright", ROOT / "scripts" / "protocol.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ----------------------------------------------------------------------------- row building (tested offline)
def build_rows(season, week, pos, group, cluster, pts, control, arm, keep=None) -> list[dict]:
    """Rows for protocol.pick_right from parallel sequences. A row whose control, arm or pts is missing (None or
    NaN) is left out for both numbers alike; keep (optional booleans) restricts the rows."""
    out = []
    for i in range(len(season)):
        if keep is not None and not keep[i]:
            continue
        c, a, y = control[i], arm[i], pts[i]
        if c is None or a is None or y is None or c != c or a != a or y != y:
            continue
        out.append({"season": int(season[i]), "week": int(week[i]), "pos": str(pos[i]), "g": group[i],
                    "cl": cluster[i], "pts": float(y), "c": float(c), "a": float(a)})
    return out


def _g(r):
    return r["g"]


def _cl(r):
    return (r["season"], r["cl"])


def shared(P, rows, close=CLOSE, boot=200) -> dict:
    """The primary (2021-26 rows) and the all-pairs diagnostic, plus the wide pooled-only reading where the rows
    carry seasons before 2021."""
    six = [r for r in rows if r["season"] in SIX]
    out = {}
    for name, cl in (("primary", close), ("all_pairs", None)):
        res = P.pick_right(six, "c", ["a"], close=cl, by="season", boot=boot, group=_g, cluster=_cl)
        out[name] = summarise(res)
    if any(r["season"] < SIX[0] for r in rows):
        res = P.pick_right(rows, "c", ["a"], close=close, by="season", boot=boot, group=_g, cluster=_cl)
        out["primary_wide_pooled_only"] = summarise(res)
    return out


def summarise(res: dict) -> dict:
    a = res["arms"]["a"]
    seas = a["seasons"]
    n = sum(d["n"] for d in seas.values())
    hit_c = sum(d["hit_a"] * d["n"] for d in seas.values()) / n if n else None
    hit_a = sum(d["hit_b"] * d["n"] for d in seas.values()) / n if n else None
    return {"close": res["close"], "pairs": res["pairs"], "control_hit": hit_c, "arm_hit": hit_a,
            "pooled": a["pooled"],
            "seasons": {str(s): {k: d[k] for k in ("gain", "se", "z", "n", "hit_a", "hit_b")} for s, d in seas.items()}}


def save(eid: str, out: dict) -> None:
    RES.mkdir(exist_ok=True)
    (RES / f"{eid}.json").write_text(json.dumps(_clean(out), indent=1, sort_keys=True) + "\n")
    log("saved", eid)


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        try:
            return o.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(o, float) and o != o:
        return None
    return o


# ----------------------------------------------------------------------------- 1. job 7 delivery table
def delivery_table_job7():
    import numpy as np
    import gzip
    P = branch_protocol()
    sys.path.insert(0, str(JOB7 / "scripts"))
    import research_derived_later as DL
    rs = json.loads(gzip.decompress((JOB7_CACHE / "research_delivery_rows.json.gz").read_bytes()))
    F = DL.Frame(rs)
    T = F.T
    rec = json.loads((JOB7 / "reports" / "derived_later_t1.json").read_text())["later_delivery"]["primary"]
    joint = {int(y): v for y, v in rec["joint_settings_by_season"].items()}
    f0 = F.factors({y: dict(DL.TODAY_DL) for y in DL.SEASONS}, "cell")
    fb = F.factors({y: joint[y] for y in DL.SEASONS}, "cell")
    a, b, act = (F.pub * f0)[T], (F.pub * fb)[T], F.act[T]
    s, w0, pos, w = F.s[T], F.w0[T], F.pos[T], F.w[T]
    grp = ((s * 100 + w0) * 10 + pos) * 100 + w
    old = DL.pick_right(grp, s * 100 + w0, a, b, act, s)      # the original reading, its own function
    ea, cl, ss = DL.dl_errors(F, f0, "weekly")
    weekly = DL.per_season(ea, DL.dl_errors(F, fb, "weekly")[0], cl, ss)     # the original's weekly miss size
    rows = build_rows(s, w, pos.astype(str), grp.tolist(), F.cl[T].tolist(), act.tolist(), a.tolist(), b.tolist())
    log("job7 rows", len(rows))
    out = {"id": "delivery_table_job7", "group": "(season, origin week, position, target week), as the original",
           "cluster": "team-game (F.cl, the weekly MAE's cluster); the original's pick-right SE was over origin weeks",
           "per_arm_close_sets": {k: v for k, v in old.items() if k != "seasons"},
           "recorded_per_arm": {k: v for k, v in rec["joint"]["pick_right"].items() if k != "seasons"},
           "miss_size_recomputed": weekly,
           **shared(P, rows)}
    save("delivery_table_job7", out)


# ----------------------------------------------------------------------------- 2. RIDGE (base_calib)
def derived_calib_ridge():
    import numpy as np
    P = branch_protocol()
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "calibseason"))
    import base_calib as B
    K = B.Ctx()
    D = K.D
    F = B.Frame(D, K.seasons, K.scored, B.base_loader, K.fired)
    ck = ("control", "today", B.POSITIONS)
    out = {"id": "derived_calib_ridge", "rows": int(D.n), "group": "(season, week, position), as pr_groups",
           "cluster": "team-game (Data.cluster)", "values": {}}
    for p, v in (("QB", 1000), ("DEF", 100), ("WR", 3)):
        key = json.dumps({"RIDGE": v})
        f = B.pfile("COMBINED", key, p)
        got = np.load(f)
        if len(got) != D.n:
            out["values"][p] = {"unverified": f"saved array has {len(got)} rows, the frame {D.n}"}
            continue
        arm = np.where(np.isnan(got), F.control, got)
        ak = ("COMBINED", key, (p,))
        F._pred[ak] = arm
        seasons = K.seasons(p)
        old = F.pick_right(ck, ak, (p,), seasons)
        m = F.mask((p,))
        ctl = F.control
        rows = build_rows(D.season, D.week, D.pos, (D.season * 100 + D.week).tolist(), D.cluster.tolist(),
                          D.actual.tolist(), ctl.tolist(), arm.tolist(), keep=m)
        miss = F.per_season(ck, ak, ((p,), None), seasons)
        out["values"][p] = {"value": v, "per_arm_close_sets": old, "seasons_scored": seasons,
                            "miss_size_per_season": {str(s): {k: d.get(k) for k in ("gain", "se", "z", "n", "pct",
                                                                                   "mae_a", "mae_b")}
                                                     for s, d in miss.items()},
                            **shared(P, rows)}
        log("ridge", p, v, out["values"][p]["primary"]["pooled"])
    save("derived_calib_ridge", out)


# ----------------------------------------------------------------------------- 3. K/DEF priors (minus two)
def kdef_priors_job3():
    P = branch_protocol()
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "kdefpriors"))
    import kd_walk as KD
    import joint as J
    lab = KD.Lab()
    D = lab.D
    kp = J.KP.k_passers()
    srv = J.res()["def"]["served"]["NQ_VET_STARTS"]
    nq = {int(y): int(v) for y, v in srv["picks_by_season"].items()}
    arm = {"K": J.k_arm(lab, kp),
           "DEF": J.splice(lab, "DEF", {s: nq.get(s, J.DP.TODAY) for s in KD.P.seasons_for("DEF", wide=True)},
                           lambda v: J.nq_def(lab, v))}
    out = {"id": "kdef_priors_job3", "arm": "joint_nested_served_minus_two (the switched-on set)",
           "group": "(season, week) within the position, as group_hits", "cluster": "team-game (Data.cluster)",
           "positions": {}}
    for p in ("K", "DEF"):
        base = lab.control(p)
        m = lab.mask(p)
        old = KD.pick_right(D, base, arm[p], m)
        rows = build_rows(D.season, D.week, D.pos, (D.season * 100 + D.week).tolist(), D.cluster.tolist(),
                          D.actual.tolist(), base.tolist(), arm[p].tolist(), keep=m)
        out["positions"][p] = {"per_arm_close_sets": old, **shared(P, rows)}
        log("kdef", p, out["positions"][p]["primary"]["pooled"])
    save("kdef_priors_job3", out)


# ----------------------------------------------------------------------------- 4. QB stat line (joint)
def qb_statline_job4():
    P = branch_protocol()
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "qbstat"))
    import walk as W
    import joint as J
    F = W.Frame()
    D = F.D0
    base = F.served()
    cache = {"today": base}
    arm = J.served_arm(F, J.arms()["joint"], cache)
    import numpy as np
    use = F.scored & ~np.isnan(base) & ~np.isnan(arm)
    old = W.pick_right(F, base, arm, use)
    rows = build_rows(D.season, D.week, D.pos, (D.season * 100 + D.week).tolist(), D.cluster.tolist(),
                      D.actual.tolist(), base.tolist(), arm.tolist(), keep=use)
    per = W.by_season(F, base, arm, use)
    out = {"id": "qb_statline_job4", "arm": "joint (qbstat/joint.py arms()['joint']: the five qb_proj constants at "
           "their nested picks); qb_rush K_SCR_DB is a separate component not in this arm",
           "group": "(season, week), QB only, as walk.pick_right", "cluster": "team-game (Data.cluster)",
           "per_arm_close_sets": old,
           "miss_size_per_season": {str(s): {k: d.get(k) for k in ("gain", "se", "z", "n", "pct")} for s, d in per.items()},
           **shared(P, rows)}
    save("qb_statline_job4", out)


# ----------------------------------------------------------------------------- 5. longer history window
def longer_history_window():
    import numpy as np
    P = branch_protocol()
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "longhist"))
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "seasonwt"))
    import rescore_run as RR
    E, W, OUT = RR.E, RR.W, RR.OUT
    D, _, _ = E.window_data(W, log=lambda *a: None)
    out = {"id": "longer_history_window", "rows": int(D.n),
           "group": "(season, week): the B arm's top 24 rows of the week, as rescore_run.pick_right (the same rows "
                    "for both arms); close pairs now from the A arm's numbers", "cluster": "team-game (Data.cluster)",
           "comparisons": {}}
    sets = {"QB own model (matrix 'own' A -> own_model B)": ("QB", "rescore_qb_matrix_own.npy", "pred_wide_control.npy"),
            "RB split, Base alone (off A -> on B)": ("RB", "rescore_rb_off.npy", "rescore_rb_on.npy")}
    for name, (pos, fa, fb) in sets.items():
        a, b = np.load(OUT / fa), np.load(OUT / fb)
        if len(a) != D.n or len(b) != D.n:
            out["comparisons"][name] = {"unverified": f"saved arrays {len(a)}/{len(b)} rows, frame {D.n}"}
            continue
        m = D.graded & E.scored_rows(D, W) & (D.pos == pos) & ~np.isnan(a) & ~np.isnan(b)
        seas = list(W.seasons_for(pos))
        old = {win: {arm: RR.pick_right(D, p, b, m, ss) for arm, p in (("A", a), ("B", b))}
               for win, ss in (("six", list(SIX)), ("wide", seas))}
        keep = np.zeros(D.n, bool)        # the B arm's top 24 a week (the original's rows)
        idx = np.where(m & np.isin(D.season, seas))[0]
        groups = {}
        for i in idx:
            groups.setdefault((int(D.season[i]), int(D.week[i])), []).append(i)
        for ii in groups.values():
            keep[sorted(ii, key=lambda i: (-b[i], i))[:24]] = True
        rows = build_rows(D.season, D.week, D.pos, (D.season * 100 + D.week).tolist(), D.cluster.tolist(),
                          D.actual.tolist(), a.tolist(), b.tolist(), keep=keep)
        out["comparisons"][name] = {"pos": pos, "per_arm_close_sets": old, **shared(P, rows)}
        log("longhist", name, out["comparisons"][name]["primary"]["pooled"])
    save("longer_history_window", out)


# ----------------------------------------------------------------------------- 1b. job 7 from committed inputs
def job7_frozen():
    """Re-run job 7's primary and all-pairs readings from the committed frozen rows (inputs_job7_rows.json.gz,
    written once from the scratchpad rows file through the job 7 Frame; full float precision) and check them
    against the committed results/delivery_table_job7.json. Needs neither the scratchpad nor the job 7 worktree.
    Exits 1 on any mismatch."""
    import gzip
    sys.path.insert(0, str(ROOT / "scripts"))     # protocol.pick_right imports pairwise (this branch's copy)
    P = branch_protocol()
    c = json.loads(gzip.decompress(JOB7_FROZEN.read_bytes()))["cols"]
    s, w0, pos, w = c["season"], c["w0"], c["pos"], c["w"]
    grp = [((s[i] * 100 + w0[i]) * 10 + pos[i]) * 100 + w[i] for i in range(len(s))]
    rows = build_rows(s, w, [str(x) for x in pos], grp, c["cl"], c["act"], c["control"], c["arm"])
    got = shared(P, rows)
    want = json.loads((RES / "delivery_table_job7.json").read_text())
    bad = [k for k in ("primary", "all_pairs") if json.dumps(_clean(got[k]), sort_keys=True)
           != json.dumps(_clean(want[k]), sort_keys=True)]
    log("job7_frozen rows", len(rows), "primary", got["primary"]["pairs"], got["primary"]["pooled"],
        "all_pairs", got["all_pairs"]["pooled"], "MISMATCH " + ",".join(bad) if bad else "identical to committed")
    if bad:
        sys.exit(1)


# ----------------------------------------------------------------------------- 3b. K priors held off on pick-right
def kdef_held_off():  # noqa: C901
    """PM addition (checker gap 1): the kicker priors that job 3 held at today's value because per-arm close-pair
    pick-right was 'clearly worse' (K_SEASONS, K_LONG_PRIOR; K_BUCKET_D had other blockers too). The arm is the
    constant's nested-walk prediction (k_priors.score's primary, nest["pred"]), the control lab.control("K");
    pairs from the control within the band, (season, week) groups, as group_hits. Diagnostic for the owner:
    outside the registered primary (which covers adoptions), never adoptable from here."""
    import numpy as np
    P = branch_protocol()
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "kdefpriors"))
    import kd_walk as KD
    import k_priors as KP
    lab = KD.Lab()
    D = lab.D
    base = lab.control("K")
    out = {"id": "kdef_held_off", "arm": "nested walk over the registered grid (k_priors.score primary)",
           "group": "(season, week) within K, as group_hits", "cluster": "team-game (Data.cluster)", "values": {}}
    for c in ("K_SEASONS", "K_LONG_PRIOR", "K_BUCKET_D"):
        today = KP.CONSTS[c]["today"]
        order = {v: KP.order_of(c, v) for v in KP.grid(c)}
        nest = KD.nested(lab, "K", KP.preds(lab, c), today, order=order)
        arm = nest["pred"]
        m = lab.mask("K") & ~np.isnan(arm) & ~np.isnan(base)
        old = KD.pick_right(D, base, arm, m)
        miss = KD.score(lab, "K", base, arm)
        rows = build_rows(D.season, D.week, D.pos, (D.season * 100 + D.week).tolist(), D.cluster.tolist(),
                          D.actual.tolist(), base.tolist(), arm.tolist(), keep=m)
        out["values"][c] = {"today": today, "picks": {str(k): v for k, v in nest["picks"].items()},
                            "per_arm_close_sets": old, "miss_size": KP.brief(miss), **shared(P, rows)}
        log("held_off", c, out["values"][c]["primary"]["pooled"])
    save("kdef_held_off", out)


RUNS = {f.__name__: f for f in (delivery_table_job7, job7_frozen, kdef_held_off, derived_calib_ridge, kdef_priors_job3, qb_statline_job4,
                                longer_history_window)}


def record():
    """One registry result per variant (the registry keys on idea/variant), every re-scored change inside it."""
    P = branch_protocol()
    reg = P.Registry(str(REGISTRY))
    got = {p.stem: json.loads(p.read_text()) for p in sorted(RES.glob("*.json"))
           if p.stem != "kdef_held_off"}     # PM diagnostic outside the registered primary (adoptions only)

    def units(d):
        if "values" in d:
            return {f"{d['id']}:{k}": v for k, v in d["values"].items()}
        if "positions" in d:
            return {f"{d['id']}:{k}": v for k, v in d["positions"].items()}
        if "comparisons" in d:
            return {f"{d['id']}:{k}": v for k, v in d["comparisons"].items()}
        return {d["id"]: d}
    U = {k: v for d in got.values() for k, v in units(d).items()}
    keep = ("close", "pairs", "control_hit", "arm_hit", "pooled", "seasons")
    reg.record(IDEA, "identical_pairs_control_close", {"changes": {
        k: ({"unverified": v["unverified"]} if "unverified" in v else
            {**{x: v["primary"][x] for x in keep}, "wide_pooled_only": (v.get("primary_wide_pooled_only") or {}).get("pooled")})
        for k, v in U.items()}})
    reg.record(IDEA, "per_arm_close_sets", {"changes": {k: v.get("per_arm_close_sets", v.get("unverified"))
                                                        for k, v in U.items()}})
    reg.record(IDEA, "all_pairs", {"changes": {k: ({x: v["all_pairs"][x] for x in keep} if "all_pairs" in v else
                                                   {"unverified": v.get("unverified")}) for k, v in U.items()}})
    log("recorded", sorted(U))


if __name__ == "__main__":
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    cmd = sys.argv[1]
    if cmd == "record":
        record()
    else:
        RUNS[cmd]()
