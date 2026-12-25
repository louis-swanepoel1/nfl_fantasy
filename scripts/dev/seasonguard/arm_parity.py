#!/usr/bin/env python3
"""arm_parity.py: the registered primary of reports/registry/season_guard_arm_20261225.jsonl and two diagnostics.
Offline, numpy (the comparison side only: train_weekly.guard_eval itself is standard library).

    arm_parity.py score     # every season 2021-26: guard_eval on F (off) -> G (on), replay.py's z on the same pairs,
                            # miss size, pick-right on close pairs, the report-table comparison and the controls
    arm_parity.py record    # the same, appended to the registry (run once)

Inputs (read only): the registered replay's arms under SPLIT_RES (default
/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res): F (off), G (on), Gs2 (placebo, G's tree seed 2), each
with `wf/RB.json.gz` and `mat/mat_RB.npz`; section 2's frame cache (frames.CACHE) for the report-table comparison.
Writes only under SCRATCH (default <worktree>/scratch_guard/arm_parity): a copy of F's walk-forward file tagged as
the off arm ("guard_off": ["rb_share_split"]: the registered files predate the tag), guard_eval's pairs and state.
"""
import gzip
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
for p in (SCRIPTS, SCRIPTS / "dev", HERE):
    sys.path.insert(0, str(p))

import protocol as P  # noqa: E402
import replay as RP  # noqa: E402
import season_guard as SG  # noqa: E402
import train_weekly as TW  # noqa: E402

RES = Path(os.environ.get("SPLIT_RES", "/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res"))
SCRATCH = Path(os.environ.get("GUARD_SCRATCH", ROOT / "scratch_guard" / "arm_parity"))
FRAMES = Path(os.environ.get("SEASONGUARD_CACHE",
                             "/tmp/claude-0/s/411218860976/scratchpad/seasonguard/rb_frames.npz"))
REG = ROOT / "reports" / "registry" / "season_guard_arm_20261225.jsonl"
IDEA = "season_guard_arm"
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
LAST = 18
TOL = 1e-6
CLOSE = 0.10       # registered: same-week RBs within 10% of each other's on number


def tagged(arm, change=TW.GUARD_ID):
    """A scratch copy of an arm's walk-forward file with the off arm's tag (the registered files predate it)."""
    dst = SCRATCH / "wf" / arm / "RB.json.gz"
    if not dst.exists():
        st = json.loads(gzip.decompress((RES / arm / "wf" / "RB.json.gz").read_bytes()))
        st["guard_off"] = [change]
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(gzip.compress(json.dumps(st).encode(), 6, mtime=0))
    return dst


def run_eval(off, on, tag, seasons=SEASONS):
    """guard_eval per season (the whole season, through week LAST); returns {season: (entry, pairs)}."""
    out = SCRATCH / tag
    got = {}
    for s in seasons:
        e = TW.guard_eval(s, LAST, on_wf=RES / on / "wf" / "RB.json.gz", off_wf=tagged(off),
                          on_mat=RES / on / "mat", off_mat=RES / off / "mat", out=out)
        pairs = json.loads(gzip.decompress((out / TW.GUARD_ID / f"pairs_{s}.json.gz").read_bytes()))
        got[s] = (e, pairs)
    return got


def arrays(pairs):
    r = pairs["rows"]
    wk = np.array([x[0] for x in r], int)
    cl = np.array([x[1] for x in r])
    off = np.array([x[2] for x in r], float)
    on = np.array([x[3] for x in r], float)
    y = np.array([x[4] for x in r], float)
    return wk, cl, off, on, y


def parity(got):
    """The primary's comparison, season by season: guard_eval's path against replay.py's zstat/replay on the same
    pairs."""
    per, ok = {}, True
    for s, (e, pairs) in got.items():
        wk, cl, off, on, y = arrays(pairs)
        info, _ = RP.replay(y, off, on, np.full(len(y), s), wk, cl, N=SG.GUARD_MIN_WEEKS, Z=P.SEASON_BLOCK_Z)
        rp = info[s]
        weeks = sorted(set(wk.tolist()))
        gaps, rows_ok = [], True
        for i, step in enumerate(e["path"]):
            w = step["week"]
            if i + 1 < SG.GUARD_MIN_WEEKS:
                continue
            m = wk <= w
            if int(m.sum()) != step["rows"]:
                rows_ok = False
            zr = rp["path"][w]
            ze = step["z"]
            gaps.append(abs(ze - zr) if (ze is not None and zr is not None) else (0.0 if ze == zr else math.inf))
        fire_e = e["flag_after_week"]
        same_fire = fire_e == rp["fire"]
        passed = rows_ok and same_fire and (max(gaps) if gaps else 0.0) <= TOL and weeks == [p["week"] for p in e["path"]]
        ok &= passed
        zs = [p["z"] for i, p in enumerate(e["path"]) if i + 1 >= SG.GUARD_MIN_WEEKS and p["z"] is not None]
        per[s] = {"rows": len(y), "weeks": len(weeks), "max_abs_z_gap": max(gaps) if gaps else None,
                  "rows_match": rows_ok, "fire_eval": fire_e, "fire_replay": rp["fire"], "same_fire": same_fire,
                  "z_end": e["path"][-1]["z"], "z_min_from_6th": min(zs) if zs else None,
                  "points_end": e["path"][-1]["points"], "evaluator": "season_guard.evaluate", "pass": passed}
    return ok, per


def close_pick(wk, on, y, arm):
    """Pick-right on close pairs: same-week RB pairs within CLOSE of each other's on number (|a - b| <= CLOSE x the
    larger, both above 0) whose actual points differ; an arm picks right when it orders the pair as the actual
    points do (a tie in the arm's numbers counts half)."""
    right = n = 0.0
    for w in np.unique(wk):
        idx = np.where(wk == w)[0]
        o, a, yy = on[idx], arm[idx], y[idx]
        i, j = np.triu_indices(len(idx), 1)
        hi = np.maximum(o[i], o[j])
        m = (hi > 0) & (np.abs(o[i] - o[j]) <= CLOSE * hi) & (yy[i] != yy[j])
        s_arm = np.sign(a[i][m] - a[j][m])
        s_y = np.sign(yy[i][m] - yy[j][m])
        right += float((s_arm == s_y).sum()) + 0.5 * float((s_arm == 0).sum())
        n += float(m.sum())
    return right, n


def miss_and_pick(got):
    """Miss size (MAE off, on, difference off - on, clustered z: + = the on arm missed by less) and pick-right on
    close pairs, by season and pooled (pooled z clustered over every row)."""
    out, pool = {}, {k: [] for k in ("wk", "cl", "off", "on", "y")}
    agg = {"off": [0.0, 0.0], "on": [0.0, 0.0]}
    for s, (_, pairs) in got.items():
        wk, cl, off, on, y = arrays(pairs)
        d = np.abs(off - y) - np.abs(on - y)
        mu, se, z, n = RP.zstat(d, cl)
        po = close_pick(wk, on, y, off)
        pn = close_pick(wk, on, y, on)
        for k, v in (("off", po), ("on", pn)):
            agg[k][0] += v[0]
            agg[k][1] += v[1]
        out[s] = {"rows": n, "mae_off": float(np.abs(off - y).mean()), "mae_on": float(np.abs(on - y).mean()),
                  "diff": mu, "z": z, "points": float(d.sum()), "pct": mu / float(np.abs(off - y).mean()),
                  "close_pairs": int(po[1]), "pick_off": 100 * po[0] / po[1], "pick_on": 100 * pn[0] / pn[1]}
        for k, v in zip(("wk", "cl", "off", "on", "y"), (wk + 100 * s, cl, off, on, y)):
            pool[k].append(v)
    wk, cl, off, on, y = (np.concatenate(pool[k]) for k in ("wk", "cl", "off", "on", "y"))
    d = np.abs(off - y) - np.abs(on - y)
    mu, se, z, n = RP.zstat(d, cl)
    out["pooled"] = {"rows": n, "mae_off": float(np.abs(off - y).mean()), "mae_on": float(np.abs(on - y).mean()),
                     "diff": mu, "z": z, "points": float(d.sum()), "pct": mu / float(np.abs(off - y).mean()),
                     "close_pairs": int(agg["off"][1]), "pick_off": 100 * agg["off"][0] / agg["off"][1],
                     "pick_on": 100 * agg["on"][0] / agg["on"][1]}
    return out


def vs_report(got):
    """eval_vs_report_table: guard_eval's rows and numbers against section 2's frame cache (rainx.frame, both arms'
    ok mask) on F -> G: rows, z at the last week, the largest number gap on shared rows, fire decisions."""
    z = np.load(FRAMES, allow_pickle=False)
    C = {k: z[k] for k in z.files}
    per, big = {}, 0.0
    for s, (e, pairs) in got.items():
        m = C["season"] == s
        key = {f"{int(w)}|{p}": i for i, (w, p) in enumerate(zip(C["week"][m], C["pid"][m]))}
        offF, onG, yC, wkC, clC = (C["served_F"][m], C["served_G"][m], C["y"][m], C["week"][m], C["cluster"][m])
        info, _ = RP.replay(yC, offF, onG, np.full(m.sum(), s), wkC, clC, N=SG.GUARD_MIN_WEEKS, Z=P.SEASON_BLOCK_Z)
        rows = pairs["rows"]
        gap = 0.0
        shared = 0
        for r, pid in zip(rows, pairs["keys"]):
            i = key.get(f"{r[0]}|{pid}")
            if i is None:
                continue
            shared += 1
            gap = max(gap, abs(r[2] - offF[i]), abs(r[3] - onG[i]), abs(r[4] - yC[i]))
        big = max(big, gap)
        zr = info[s]["path"][max(info[s]["path"])]
        ze = e["path"][-1]["z"]
        per[s] = {"rows_eval": len(rows), "rows_report": int(m.sum()), "shared": shared, "max_number_gap": gap,
                  "z_end_eval": ze, "z_end_report": zr, "z_gap": abs(ze - zr), "fire_eval": e["flag_after_week"],
                  "fire_report": info[s]["fire"], "fire_differs": e["flag_after_week"] != info[s]["fire"]}
    return {"seasons": per, "max_number_gap": big, "max_z_gap": max(v["z_gap"] for v in per.values()),
            "any_fire_differs": any(v["fire_differs"] for v in per.values())}


def controls():
    """pairing_control: (a) off vs itself scores exactly 0 and never fires; (b) G (off) vs Gs2 (on), the seed
    placebo, reported; (c) broken pairings refused (a week dropped from one arm, a week's key shifted, an actual
    changed), nothing written."""
    out = {}
    same = SCRATCH / "self"
    a = {}
    for s in SEASONS:
        e = TW.guard_eval(s, LAST, on_wf=RES / "F" / "wf" / "RB.json.gz", off_wf=tagged("F"),
                          on_mat=RES / "F" / "mat", off_mat=RES / "F" / "mat", out=same)
        a[s] = {"points_max_abs": max(abs(p["points"]) for p in e["path"]),
                "z_max_abs": max(abs(p["z"] or 0.0) for p in e["path"]), "fire": e["flag_after_week"]}
    out["self"] = {"seasons": a, "exactly_zero": all(v["points_max_abs"] == 0.0 and v["z_max_abs"] == 0.0
                                                    for v in a.values()),
                   "never_fires": all(v["fire"] is None for v in a.values())}
    plc = run_eval("G", "Gs2", "placebo")
    out["placebo_G_Gs2"] = {s: {"z_end": e["path"][-1]["z"],
                                "z_min_from_6th": min((p["z"] for i, p in enumerate(e["path"])
                                                       if i + 1 >= SG.GUARD_MIN_WEEKS and p["z"] is not None),
                                                      default=None),
                                "fire": e["flag_after_week"]} for s, (e, _) in plc.items()}
    # (c) refusals, in memory
    on_st = TW._guard_wf(RES / "G" / "wf")
    off_st = TW._guard_wf(tagged("F"))
    Mon, Moff = TW.guard_matrix(RES / "G" / "mat"), TW.guard_matrix(RES / "F" / "mat")
    ref = {}
    st = json.loads(json.dumps(off_st))
    st["weeks"].pop("2025|9")
    ref["week_missing"] = _refused(lambda: TW.guard_pairs(on_st, st, Mon, Moff, 2025, LAST))
    st = json.loads(json.dumps(off_st))
    for name, ser in st["series"].items():      # one arm's week-9 rows moved to week 10's keys
        st["series"][name] = {(k.replace("2025|9|", "2025|10|") if k.startswith("2025|9|") else k): v
                              for k, v in ser.items() if not k.startswith("2025|10|")}
    ref["rows_shifted"] = _refused(lambda: TW.guard_pairs(on_st, st, Mon, Moff, 2025, LAST))
    M2 = dict(Moff)
    M2["y"] = list(Moff["y"])
    i = next(i for i in range(M2["n"]) if M2["season"][i] == 2025 and M2["week"][i] == 9 and M2["graded"][i])
    M2["y"][i] += 1.0
    ref["actual_changed"] = _refused(lambda: TW.guard_pairs(on_st, off_st, Mon, M2, 2025, LAST))
    ref["untagged_off"] = _refused(lambda: TW.guard_pairs(on_st, on_st, Mon, Mon, 2025, LAST))
    out["refused"] = ref
    out["all_refused"] = all(v["refused"] for v in ref.values())
    return out


def _refused(fn):
    try:
        fn()
    except SystemExit as e:
        return {"refused": True, "why": str(e)[:160]}
    return {"refused": False, "why": None}


def score():
    got = run_eval("F", "G", "FG")
    ok, per = parity(got)
    res = {"primary": {"pass": ok, "seasons": per, "tolerance": TOL, "min_weeks": SG.GUARD_MIN_WEEKS,
                       "z_cut": P.SEASON_BLOCK_Z, "fires_eval": {s: v["fire_eval"] for s, v in per.items()}},
           "miss": miss_and_pick(got), "vs_report": vs_report(got), "controls": controls()}
    return res


def main(argv):
    res = json.loads(json.dumps(score(), default=str))    # season keys as text (the registry sorts keys)
    print(json.dumps(res, indent=1, default=str))
    if argv[:1] == ["record"]:
        R = P.Registry(REG)
        p = res["primary"]
        R.record(IDEA, "eval_parity_FG", {
            "summary": ("PASS" if p["pass"] else "FAIL") + ": guard_eval's path equals replay.py's z on the same "
                       f"pairs within {TOL} at every season and week from the 6th graded week; fires "
                       f"{p['fires_eval']}", "pass": p["pass"], "seasons": p["seasons"], "miss": res["miss"]})
        v = res["vs_report"]
        R.record(IDEA, "eval_vs_report_table", {
            "summary": f"largest number gap {v['max_number_gap']:.3g}, largest end-of-season z gap "
                       f"{v['max_z_gap']:.3g}, a fire decision differs: {v['any_fire_differs']}", **v})
        c = res["controls"]
        R.record(IDEA, "pairing_control", {
            "summary": f"self exactly 0: {c['self']['exactly_zero']}, never fires: {c['self']['never_fires']}; "
                       f"broken pairings refused: {c['all_refused']}; placebo G->Gs2 fires "
                       f"{ {s: v['fire'] for s, v in c['placebo_G_Gs2'].items()} }", **c})
        print("recorded in", REG)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
