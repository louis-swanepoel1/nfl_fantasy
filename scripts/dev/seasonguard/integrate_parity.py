#!/usr/bin/env python3
"""integrate_parity.py: the comparison side of reports/registry/season_guard_integrate_20261225.jsonl. Offline, numpy.

    integrate_parity.py primary PRIMARY_JSON CONTROL_JSON   # PASS (a)-(d), the control, off_arm_equals_H,
                                                             # remembered_AB_2025; one JSON line

PRIMARY_JSON / CONTROL_JSON: integrate_eval.py's output (run with numpy hidden). The independent side: arm H (off)
against arm HRB (on), each served number rebuilt by dev/rainx/rainx.frame from the arm's own matrix and walk-forward
file, z by dev/seasonguard/replay.py (replay, zstat) on the rows both frames grade; never guard_eval's pairs.
Env: SPLIT_RES (res/H, res/HRB), GUARD_OFF_WF / GUARD_OFF_MAT (the one-off file and its arm's matrix)."""
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
for p in (SCRIPTS, SCRIPTS / "dev", SCRIPTS / "dev" / "rainx", SCRIPTS / "dev" / "bakeoff", HERE):
    sys.path.insert(0, str(p))

import protocol as P  # noqa: E402
import rainx as R  # noqa: E402
import replay as RP  # noqa: E402
import season_guard as SG  # noqa: E402
import train_weekly as TW  # noqa: E402

RES = Path(os.environ.get("SPLIT_RES", "/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res"))
OFF_WF = Path(os.environ.get("GUARD_OFF_WF", "/tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/blend-train/"
                                             "guard/rb_share_split/wf/RB.json.gz"))
OFF_MAT = Path(os.environ.get("GUARD_OFF_MAT", "/tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/work/arms/"
                                               "Goff/.cache/blend/mat"))
FRAMES = Path(os.environ.get("SEASONGUARD_CACHE", "/tmp/claude-0/s/411218860976/scratchpad/seasonguard/rb_frames.npz"))
THROUGH = {2021: 18, 2022: 18, 2023: 18, 2024: 18, 2025: 18, 2026: 15}
PUBLISHED = {2021: -0.60, 2022: -1.16, 2023: -0.36, 2024: -0.43, 2025: -0.14, 2026: 2.08}
TOL = 1e-6


def independent():
    """{season: replay info} and per-week row counts, arm H (off) against arm HRB (on), rainx.frame rows."""
    A = R.frame("RB", RES / "H" / "mat", RES / "H" / "wf")
    B = R.frame("RB", RES / "HRB" / "mat", RES / "HRB" / "wf")
    assert list(A["key"]) == list(B["key"])
    ok = A["ok"] & B["ok"]
    season = np.asarray(A["season"]).astype(int)
    week = np.asarray(A["M"].week).astype(int) if hasattr(A["M"], "week") else np.asarray(A["sw"]) % 100
    keep = ok & np.isin(season, list(THROUGH)) & (week <= np.vectorize(lambda s: THROUGH.get(int(s), 0))(season))
    y, a, b, cl = A["y"][keep], A["served"][keep], B["served"][keep], np.asarray(A["cl"])[keep]
    s, w = season[keep], week[keep]
    info, _ = RP.replay(y, a, b, s, w, cl, N=SG.GUARD_MIN_WEEKS, Z=P.SEASON_BLOCK_Z)
    counts = {int(x): {int(k): int(((s == x) & (w <= k)).sum()) for k in info[int(x)]["weeks"]} for x in np.unique(s)}
    return info, counts


def primary(pj):
    info, counts = independent()
    per, ok = {}, True
    for s_txt, e in pj["seasons"].items():
        s = int(s_txt)
        rp = info[s]
        ze_weeks = [p["week"] for p in e["path"]]
        gaps, one_sided, rows_ok = [], [], True
        for p in e["path"]:
            w = p["week"]
            zr = rp["path"].get(w)
            ze = p["z"]
            if (ze is None) != (zr is None):
                one_sided.append(w)
                continue
            if ze is not None:
                gaps.append(abs(ze - zr))
            if counts[s].get(w) != p["rows"]:
                rows_ok = False
        weeks_ok = ze_weeks == rp["weeks"]
        g = max(gaps) if gaps else 0.0
        same_fire = e["flag_after_week"] == rp["fire"]
        z_end = e["path"][-1]["z"]
        end_ok = round(z_end, 2) == PUBLISHED[s]
        passed = bool(weeks_ok and rows_ok and not one_sided and g <= TOL and same_fire and end_ok)
        ok &= passed
        per[s] = {"weeks": len(ze_weeks), "weeks_match": weeks_ok, "rows_end": e["path"][-1]["rows"],
                  "rows_match": rows_ok, "one_sided": one_sided, "max_abs_z_gap": g,
                  "flag_eval": e["flag_after_week"], "fire_replay": rp["fire"], "same_flag": same_fire,
                  "z_end": z_end, "z_end_replay": rp["path"][rp["weeks"][-1]], "published": PUBLISHED[s],
                  "end_rounds": end_ok, "state": e["state"], "pass": passed}
    d_ok = not pj["warnings"] and not pj["forbidden_words"] and set(pj["state_words"]) <= set(SG.STATES)
    return {"pass": bool(ok and d_ok), "a_b_c": bool(ok), "d": {"pass": bool(d_ok), "warnings": pj["warnings"],
            "forbidden_words": pj["forbidden_words"], "state_words": pj["state_words"],
            "has_flag_after_week": pj["has_flag_after_week"]}, "seasons": per,
            "first_flag": next(((s, v["flag_eval"]) for s, v in per.items() if v["flag_eval"] is not None), None),
            "tolerance": TOL, "min_weeks": SG.GUARD_MIN_WEEKS, "z_cut": P.SEASON_BLOCK_Z}


def control(cj):
    pts = max(abs(p["points"]) for e in cj["seasons"].values() for p in e["path"])
    zs = max(abs(p["z"] or 0.0) for e in cj["seasons"].values() for p in e["path"])
    flags = [s for s, e in cj["seasons"].items() if e["flag_after_week"] is not None]
    return {"pass": pts == 0.0 and zs == 0.0 and not flags and not cj["warnings"], "points_max_abs": pts,
            "z_max_abs": zs, "flags": flags, "warnings": cj["warnings"]}


def off_equals_h():
    """The one-off file's served number (train_weekly.guard_served) against arm H's on every graded row 2021-26,
    and every series of the two files on shared keys; the kept entries of each week."""
    off = TW._guard_wf(OFF_WF)
    h = TW._guard_wf(RES / "H" / "wf")
    so = TW.guard_served(off, TW.guard_matrix(OFF_MAT))
    sh = TW.guard_served(h, TW.guard_matrix(RES / "H" / "mat"))
    keys_same = set(so) == set(sh)
    diff = max((abs(so[k][0] - sh[k][0]) for k in set(so) & set(sh)), default=None)
    ydiff = max((abs(so[k][1] - sh[k][1]) for k in set(so) & set(sh)), default=None)
    ser = {}
    for name in sorted(set(off["series"]) | set(h["series"])):
        a, b = off["series"].get(name, {}), h["series"].get(name, {})
        common = set(a) & set(b)
        d = [abs(a[k] - b[k]) for k in common if a[k] is not None and b[k] is not None and a[k] == a[k] and b[k] == b[k]]
        ser[name] = {"keys_same": set(a) == set(b), "n": len(common), "max_abs": max(d) if d else 0.0}
    kept_same = all(off["weeks"][k].get("kept") == h["weeks"].get(k, {}).get("kept") for k in off["weeks"])
    kept = sorted({tuple(v.get("kept") or []) for v in off["weeks"].values()})
    tag = {"off_top": {k: off.get(k) for k in ("guard_off",)}, "off_fields": off["inputs"].get("fields"),
           "h_fields": h["inputs"].get("fields"),
           "week_fields": sorted({v.get("inputs", {}).get("fields") for v in off["weeks"].values()})}
    # everything but the tags: the file with inputs.fields set to H's and guard_off dropped, against H's file
    o2 = json.loads(json.dumps(off))
    o2.pop("guard_off", None)
    o2["inputs"]["fields"] = h["inputs"]["fields"]
    for v in o2["weeks"].values():
        if isinstance(v.get("inputs"), dict):
            v["inputs"]["fields"] = h["inputs"]["fields"]
    same_but_tags = json.dumps(o2, sort_keys=True) == json.dumps(h, sort_keys=True)
    return {"pass": bool(keys_same and diff is not None and diff <= TOL), "rows": len(so), "keys_same": keys_same,
            "served_max_abs": diff, "actual_max_abs": ydiff, "series": ser, "kept_same_as_H": kept_same,
            "kept": kept, "tags": tag, "file_equal_but_tags": same_but_tags, "weeks": len(off["weeks"])}


def remembered():
    """season_guard.evaluate on the remembered pair A -> B (frames cache), every season; then the state side."""
    z = np.load(FRAMES, allow_pickle=False)
    C = {k: z[k] for k in z.files}
    cfg, _ = SG.load(SCRIPTS.parent / "data" / "season_guard.json")
    entry = next(e for e in cfg["changes"] if e["id"] == "rb_share_split")
    entry = {k: v for k, v in entry.items() if k != "seasons"}
    flags, ends = {}, {}
    rows_by = {}
    for s in sorted(int(x) for x in np.unique(C["season"])):
        m = C["season"] == s
        rows = [(int(w), str(c), float(a), float(b), float(y)) for w, c, a, b, y in
                zip(C["week"][m], C["cluster"][m], C["served_A"][m], C["served_B"][m], C["y"][m])]
        rows_by[s] = rows
        st = SG.evaluate(rows, entry["rule"])
        flags[s] = st["flag_after_week"]
        fz = next((p["z"] for p in st["path"] if p["week"] == st["flag_after_week"]), None)
        ends[s] = {"state": st["state"], "flag_after_week": st["flag_after_week"], "z_at_flag": fz,
                   "z_end": st["path"][-1]["z"]}
    r25 = rows_by[2025]
    e1 = SG.update(dict(entry, seasons={}), 2025, [r for r in r25 if r[0] <= 10])
    e2 = SG.update(e1, 2025, r25)                                  # the same season re-run, whole
    later = [(w, c, (on if w == 10 else a), on, y) for w, c, a, on, y in r25]   # week 10's fire no longer borne out
    e3 = SG.update(e1, 2025, later)
    s1, s2, s3 = (e["seasons"]["2025"] for e in (e1, e2, e3))
    fresh3 = SG.evaluate(later, entry["rule"])
    ok = (flags.get(2025) == 10 and all(v is None for s, v in flags.items() if s != 2025)
          and round(ends[2025]["z_at_flag"], 2) == -2.03 and s1["state"] == "flag" and s1["flag_after_week"] == 10
          and s2["state"] == "flag" and s2["flag_after_week"] == 10 and s3["state"] == "flag"
          and s3["flag_after_week"] == 10 and "flag_row" in s3)
    return {"pass": bool(ok), "seasons": ends, "rerun_whole": [s2["state"], s2["flag_after_week"]],
            "rerun_week10_not_borne_out": {"state": s3["state"], "flag_after_week": s3["flag_after_week"],
                                           "flag_row": s3.get("flag_row"), "fresh_flag": fresh3["flag_after_week"]}}


def main(a):
    if a[0] != "primary":
        raise SystemExit(__doc__)
    pj, cj = json.loads(Path(a[1]).read_text()), json.loads(Path(a[2]).read_text())
    out = {"primary": primary(pj), "control_off_equals_on": control(cj), "off_arm_equals_H": off_equals_h(),
           "remembered_AB_2025": remembered()}
    print(json.dumps(out, default=lambda x: x.item() if hasattr(x, "item") else str(x)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
