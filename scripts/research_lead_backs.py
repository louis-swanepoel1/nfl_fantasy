"""Lead backs by condition (offline; numpy). Backlog O7 and "Lead backs by week". reports/research_lead_backs.md.

    PY scripts/research_lead_backs.py register   # the gate, the one primary and every diagnostic, before any score
    PY scripts/research_lead_backs.py measure    # task T1: the gap by cell on today's served RB number, the gate
    PY scripts/research_lead_backs.py score      # task T2: the registered variants (protocol.Registry, protocol.verdict)

`register` is the project manager's pre-registration (26 Dec 2026), committed before anything was measured on the
version 21 served numbers. `measure` and `score` are written by the workers against the constants below; the
constants and SPECS are frozen: a change to them after the registration commit is a new idea with a new name.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402

REG = Path(__file__).resolve().parents[1] / "reports" / "registry" / "lead_backs.jsonl"
IDEA = "lead backs by condition (RB served number, this week)"
TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)
LEAD_COL, LEAD_MIN = "om_lead", 0.5          # the RB stack's own lead split (train_blend.SPLITS "lead")
WIND_MPH = 15.0                               # outdoor, as played in history (features.game_weather(game, live=False))
CELLS = ("wind15", "indoor", "wk5_12", "wk13")   # wind15/indoor against outdoor known wind under 15; a week band against the other bands
GATE_Z = 2.0
THIN_ROWS = 300                               # reports/derivation_protocol.md: a cell under this is named thin
K_GRID = (0, 100, 300, 600, 1200, 2400)       # shrink n / (n + k)
K_FIXED = 300
MIN_CELL, MIN_REF = 30, 100                   # earlier rows before any offset
CLIP = 3.0                                    # points
SOUND = ("a lead back's served number is the RB stack's lead split (about 0.63 own model, 0.17 pooled trees, 0.20 rank "
         "member; reports/blendrb_round.md), and the members that read wind and roof carry about 4% of it, so strong "
         "wind outdoors (less scoring, known from the forecast), a dome (no weather) and the week of the season (known) "
         "do not reach him; the offset is his group's own measured median leftover in that condition, walk-forward")

GATE = ("GATE (task T1; not adoptable). On the served RB number as it ships today (own_model FIELDS_VERSION 21 matrix, the "
        "shipped walk-forward series: rank recipe R3 where it differs else E3, each plus its walk-forward median shift, "
        "leaned to the Base as blend_model.lean_weight_for; scripts/dev/rainx/rainx.py frame), graded rows 2021-26, lead "
        "rows = om_lead >= 0.5. Four cells: wind15 (outdoor, as-played wind 15+ mph) and indoor (dome or closed roof), each "
        "against outdoor rows with known wind under 15 mph (an open retractable roof on the default and a game with no "
        "wind from the schedule or the archive fill are unknown: in no wind cell and not in the reference); wk5_12 and "
        "wk13 (Weeks 13+), each against lead rows in the other week bands. Statistic: the above-rate, share of rows "
        "scoring over the number, in the cell minus the reference (a regression of the over flag on the cell flags, SEs "
        "clustered by team-game), pooled over 2021-26. A cell is OPEN when |z| >= 2.0. Reported beside it and not read by "
        "the gate: median leftover in points, mean leftover given the number, MAE, rows, each season 2021-26 with 2026 as "
        "one season, the same for the week's top 24 and top 12 by the served number, the above-rate of all lead rows, and "
        "wind bands 0-10, 10-15, 15-20, 20+. A cell under 300 rows is named thin. No cell open: the project stops there "
        "and nothing below is scored. A gap only in the mean is reported as a mean_pts question, not a reason to score.")
PRIMARY = ("PRIMARY: lead-back cell offset, k nested. For each RB row with om_lead >= 0.5 in an OPEN cell, this week only: "
           "served' = max(served + sum of its open cells' offsets, 0), one offset per dimension (wind/roof, week band). "
           "Offset of cell c for week t = clip(n/(n+k) x [median(y - served) over earlier graded lead rows in c  minus  "
           "median(y - served) over earlier graded lead rows in c's reference], -3, +3); earlier = graded frame rows of "
           "weeks before t (2021 on); residuals always on the control served number; n = earlier rows in c; 0 until "
           "30 earlier rows in c and 100 in the reference. k for target season S = the grid value (0, 100, 300, 600, 1200, "
           "2400) with the lowest served MAE on lead rows in the open cells over target seasons before S (ties: the larger "
           "k); 2021 uses 300. History reads the as-played wind, live would read the forecast. Scored against the control "
           "on identical rows (every graded RB row 2021-26, the control scores exactly 0), paired, SEs clustered by "
           "team-game, per season, protocol.verdict with the season check (2026 one season among six; a season blocks "
           "only below z -2; one such season is a guard entry, two block), sound reason as SOUND. Targeted rows: lead rows "
           "in the open cells. Led by: served MAE and pick-right on close pairs (scripts/pairwise.py, the week's top 24 "
           "by the control number; all pairs, close pairs, pairs holding a moved row); then starters (top 24, top 12), "
           "the above-rate in each open cell before -> after (it should move toward the reference's, not past it), "
           "pooled and each season. Wire rule, fixed now: wired OFF behind a new switch only if protocol.verdict adopts "
           "the primary (any path, guard included); a switch-on is recommended only if, further, the targeted rows' gain "
           "is above 0 and close-pair pick-right is not lower.")
DIAG = {
    "k300": "the primary with k fixed at 300 (no nesting)",
    "k0": "the primary unshrunk (k = 0): the raw difference of medians",
    "all_rb": "k300 on every RB row in the open cells, offsets measured on all RB rows: does the lead restriction matter",
    "top24": "k300 with the lead group = the week's top 24 RB by the control served number, in place of om_lead",
    "prop": "k300 in proportional form: served x (1 + g), g = the shrunk difference of medians of y / served - 1 "
            "(rows with served >= 1), clipped +-0.3",
    "only_wind15": "k300 with the wind15 cell alone (run only if wind15 is open and another cell is too)",
    "only_indoor": "k300 with the indoor cell alone (run only if indoor is open and another cell is too)",
    "only_wk5_12": "k300 with the wk5_12 cell alone (run only if it is open and another cell is too)",
    "only_wk13": "k300 with the wk13 cell alone (run only if it is open and another cell is too)",
    "control": "the served number unchanged; must score exactly 0",
}


def register() -> None:
    reg = P.Registry(REG)
    reg.register(IDEA, "lead_cell_offset", PRIMARY, primary=True)
    reg.register(IDEA, "gap_gate", GATE, primary=False)
    for name, spec in DIAG.items():
        reg.register(IDEA, name, "Diagnostic, never adoptable: " + spec, primary=False)
    print(P.registry_table(REG))



# ---------------------------------------------------------------------------
# Task T1: measure (the gate). Reads only; writes the gate file and the gap_gate record.
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "reports" / "runs" / "lead-backs"
GATE_FILE = RUNS / "t1-gate.json"
WIND_EXTRA = RUNS / "wind_fill_extra.json"     # builds' later archive fills (.cache/game_wx.json) not in the committed fill
SCRATCH = Path("/tmp/claude-0/s/411218860976/scratchpad")
MAT_DIR = SCRATCH / "wrcarry_on" / "arms" / "WRC21" / ".cache" / "blend" / "mat"     # own_model FIELDS_VERSION 21
WF_REF = "ca55a27d"                            # origin/blend-train, "Blend exports as of 2026 week 16": the shipped series
WF_DIR = SCRATCH / "leadbacks" / "wf_ship"
MAE_BAND = (4.40, 4.50)                        # the frame's sanity band (reports/rb_split_on.md: 4.447)
WIND_BANDS = ("0-10", "10-15", "15-20", "20+")
WEEK_CELLS = {"wk1_4": (1, 4), "wk5_12": (5, 12), "wk13": (13, 99)}


def wind_extra() -> None:
    """Copy the builds' later fills (machine-local .cache/game_wx.json) that the committed fill lacks into the run
    folder, so `measure` reads only committed files. Raw kickoff-hour values; data/weather/game_wx.json is not touched."""
    import json
    import game_wx as WX
    have = WX.load((WX.FILL_PATH,))["games"]
    extra = {k: v for k, v in WX.load((WX.CACHE_FILL,))["games"].items() if k not in have}
    RUNS.mkdir(parents=True, exist_ok=True)
    WIND_EXTRA.write_text(json.dumps({"games": extra, "source": ".cache/game_wx.json (builds' archive fills)"},
                                     sort_keys=True, indent=0) + "\n")
    print(len(extra), "games ->", WIND_EXTRA)


def _ols_cl(X, y, cl):
    """research_strong_wind.ols_cl: OLS with cluster-robust SEs."""
    import numpy as np
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    _, inv = np.unique(cl, return_inverse=True)
    G = inv.max() + 1
    sc = np.zeros((G, X.shape[1]))
    np.add.at(sc, inv, X * e[:, None])
    B = np.linalg.pinv(X.T @ X)
    V = B @ (sc.T @ sc) @ B * G / max(G - 1, 1)
    return b, np.sqrt(np.maximum(np.diag(V), 0))


def _top_n(served, key, sw, ok, n):
    """research_strong_wind.top_n: each week's top n by the served number, ties on the stable key."""
    import numpy as np
    out = np.zeros(len(served), bool)
    for o in np.unique(sw[ok]):
        r = np.where(ok & (sw == o))[0]
        r = r[np.lexsort((key[r], -served[r]))]
        out[r[:n]] = True
    return out


def _frame():
    """The served frame (rainx.frame) on the version 21 matrix and the shipped walk-forward series, with each row's
    wind class from features.game_weather(game, live=False) on committed files only."""
    import csv
    import subprocess
    import numpy as np
    sys.path[:0] = [str(Path(__file__).resolve().parent / "dev" / "bakeoff"), str(Path(__file__).resolve().parent / "dev" / "rainx")]
    import features as F
    import game_wx as WX
    import rainx as R
    WF_DIR.mkdir(parents=True, exist_ok=True)
    blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{WF_REF}:wf/RB.json.gz"], check=True, capture_output=True).stdout
    (WF_DIR / "RB.json.gz").write_bytes(blob)
    fr = R.frame("RB", MAT_DIR, WF_DIR)
    M = fr["M"]
    inputs = R.wf_of(WF_DIR, "RB").get("inputs") or {}
    WX._STORE = WX.load((WX.FILL_PATH, WIND_EXTRA))          # committed fill + the run folder's copy; never .cache
    games = {}
    with (WX.CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] == "REG":
                games[g["game_id"]] = g
    wx = {}
    cov = {}
    for gid, g in games.items():
        s = int(g["season"])
        if s not in TARGETS or g.get("home_score") in ("", None, "NA"):
            continue
        w = F.game_weather(g, False)
        c = cov.setdefault(s, {"played": 0, "indoor": 0, "outdoor": 0, "schedule": 0, "fill": 0, "neither": 0,
                               "neither_weeks": {}})
        c["played"] += 1
        if w["source"] == "dome":
            wx[gid] = ("indoor", 0.0)
            c["indoor"] += 1
            continue
        c["outdoor"] += 1          # every roof that is not a dome or closed: outdoors and open retractable roofs
        if w.get("wind_missing"):
            wx[gid] = ("unknown", float("nan"))
            c["neither"] += 1
            c["neither_weeks"][g["week"]] = c["neither_weeks"].get(g["week"], 0) + 1
        else:
            wx[gid] = ("outdoor", float(w["wind"]))
            c["schedule" if w["source"] == "schedule" else "fill"] += 1
    cls = np.array([wx.get(str(g), ("unknown", float("nan")))[0] for g in M.game], dtype=object)
    wind = np.array([wx.get(str(g), ("unknown", float("nan")))[1] for g in M.game], float)
    fr.update(cls=cls, wind=wind, lead=R.x_of(M, LEAD_COL) >= LEAD_MIN, week=M.week, cov=cov, fields=inputs.get("fields"))
    return fr


def measure() -> dict:
    import json
    import numpy as np
    fr = _frame()
    ok, y, p, cl, season, week = fr["ok"], fr["y"], fr["served"], fr["cl"], fr["season"], fr["week"]
    res = y - p
    over = (y > p).astype(float)
    mae = float(np.abs(res[ok]).mean())
    thru = int(week[ok & (season == 2026)].max())
    frame = {"mat": str(MAT_DIR), "wf": f"origin/blend-train {WF_REF} wf/RB.json.gz", "fields_version": fr["fields"],
             "rows": int(ok.sum()), "mae": round(mae, 4), "through_week": thru, "lead_rows": int((ok & fr["lead"]).sum())}
    print("frame", frame)
    if not (MAE_BAND[0] <= mae <= MAE_BAND[1]):
        raise SystemExit(f"served MAE {mae:.4f} outside {MAE_BAND}: stop")
    cls, wind = fr["cls"], fr["wind"]
    known = cls == "outdoor"
    wflag = {"wind15": known & (wind >= WIND_MPH), "indoor": cls == "indoor"}
    wref = known & (wind < WIND_MPH)
    band = {"0-10": known & (wind <= 10), "10-15": known & (wind > 10) & (wind < 15),
            "15-20": known & (wind >= 15) & (wind < 20), "20+": known & (wind >= 20)}
    wk = {n: (week >= a) & (week <= b) for n, (a, b) in WEEK_CELLS.items()}

    def stat(m):
        if not m.any():
            return {"rows": 0}
        return {"rows": int(m.sum()), "above_rate": float(over[m].mean()), "median_leftover": float(np.median(res[m])),
                "mean_leftover": float(res[m].mean()), "mae": float(np.abs(res[m]).mean())}

    def contrast(g, cell, ref, others=()):
        """cell against ref within group g: the above-rate difference (the gate's statistic) and the mean leftover
        given the number; both regressions carry `others` (the dimension's other cells) as flags, clustered SEs."""
        k = g & (cell | ref | np.any(others, axis=0) if len(others) else g & (cell | ref))
        c, r = stat(g & cell), stat(g & ref)
        out = {**c, "ref_rows": r["rows"]}
        if c["rows"] < 5 or r["rows"] < 5:
            return {**out, "diff": None, "z": None}
        fl = [cell[k].astype(float)] + [o[k].astype(float) for o in others]
        b, se = _ols_cl(np.column_stack([np.ones(k.sum())] + fl), over[k], cl[k])
        b2, se2 = _ols_cl(np.column_stack([np.ones(k.sum()), p[k]] + fl), y[k], cl[k])
        out.update(ref_rate=r["above_rate"], diff=float(b[1]), se=float(se[1]), z=float(b[1] / se[1]) if se[1] > 0 else None,
                   ref_median_leftover=r["median_leftover"], median_diff=c["median_leftover"] - r["median_leftover"],
                   ref_mae=r["mae"], mean_given_number=float(b2[2]),
                   mean_given_number_z=float(b2[2] / se2[2]) if se2[2] > 0 else None)
        return out

    def cells_of(g):
        d = {"wind15": (wflag["wind15"], wref, [wflag["indoor"]]), "indoor": (wflag["indoor"], wref, [wflag["wind15"]]),
             "wk5_12": (wk["wk5_12"], ~wk["wk5_12"], []), "wk13": (wk["wk13"], ~wk["wk13"], [])}
        out = {}
        for name in CELLS:
            cell, ref, oth = d[name]
            c = contrast(g, cell, ref, oth)
            c["thin"] = c["rows"] < THIN_ROWS
            c["by_season"] = {}
            for s in TARGETS:
                cs = contrast(g & (season == s), cell, ref, oth)
                c["by_season"][str(s)] = {q: cs.get(q) for q in ("rows", "ref_rows", "above_rate", "ref_rate", "diff", "z",
                                                                 "median_leftover", "median_diff", "mae", "mean_given_number",
                                                                 "mean_given_number_z")}
            out[name] = c
        return out

    def beside(g):
        b0 = band["0-10"]
        out = {"all": stat(g), "wind_ref": stat(g & wref), "unknown_wind": stat(g & (cls == "unknown")),
               "bands": {}, "wk1_4": contrast(g, wk["wk1_4"], ~wk["wk1_4"]),
               "by_season_all": {str(s): stat(g & (season == s)) for s in TARGETS}}
        oth = [band[x] for x in WIND_BANDS[1:]] + [wflag["indoor"]]
        for i, x in enumerate(WIND_BANDS):
            if i == 0:
                out["bands"][x] = stat(g & b0)
            else:
                out["bands"][x] = contrast(g, band[x], b0, [o for o in oth if o is not band[x]])
            out["bands"][x]["thin"] = out["bands"][x]["rows"] < THIN_ROWS
        return out

    groups = {"lead": ok & fr["lead"], "top24": ok & _top_n(p, fr["key"], fr["sw"], ok, 24),
              "top12": ok & _top_n(p, fr["key"], fr["sw"], ok, 12), "all_rb": ok}
    cells = cells_of(groups["lead"])
    open_cells = [c for c in CELLS if cells[c]["z"] is not None and abs(cells[c]["z"]) >= GATE_Z]
    mean_only = [c for c in CELLS if c not in open_cells and cells[c].get("mean_given_number_z") is not None
                 and abs(cells[c]["mean_given_number_z"]) >= GATE_Z]
    cov = fr["cov"]
    wind_cov = {str(s): cov[s] for s in sorted(cov)}
    out = {"open_cells": open_cells, "mean_only_cells": mean_only, "gate_z": GATE_Z, "frame": frame, "cells": cells,
           "lead": beside(groups["lead"]),
           "other_groups": {g: {"cells": cells_of(groups[g]), **beside(groups[g])} for g in ("top24", "top12", "all_rb")},
           "wind_2026": {**wind_cov["2026"], "frame_rows_unknown_wind": int((ok & (season == 2026) & (cls == "unknown")).sum()),
                         "frame_lead_rows_unknown_wind": int((groups["lead"] & (season == 2026) & (cls == "unknown")).sum()),
                         "archive_fill_attempt": "26 Dec 2026: Open-Meteo archive answered 429 (daily request limit); nothing new filled"},
           "wind_coverage": wind_cov, "thin_rows": THIN_ROWS}
    out = json.loads(json.dumps(out, default=float))

    def rnd(o):
        if isinstance(o, float):
            return round(o, 4)
        if isinstance(o, dict):
            return {k: rnd(v) for k, v in o.items()}
        return [rnd(v) for v in o] if isinstance(o, list) else o
    out = rnd(out)
    RUNS.mkdir(parents=True, exist_ok=True)
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    same = GATE_FILE.exists() and GATE_FILE.read_text() == text
    GATE_FILE.write_text(text)
    for c in CELLS:
        v = out["cells"][c]
        print(f"{c:8s} rows {v['rows']:5d} above {v['above_rate']:.3f} ref {v['ref_rate']:.3f} diff {v['diff']:+.4f} z {v['z']:+.2f}"
              f" median {v['median_leftover']:+.2f} (ref {v['ref_median_leftover']:+.2f}) mean|number {v['mean_given_number']:+.2f}"
              f" (z {v['mean_given_number_z']:+.2f}){' THIN' if v['thin'] else ''}")
    print("open cells:", open_cells or "none", "| mean-only:", mean_only or "none", "| gate file", "unchanged" if same else "written")
    if "--record" in sys.argv:
        summary = {"summary": ("open: " + ", ".join(open_cells)) if open_cells else "no cell open (|z| < 2): stop",
                   "open_cells": open_cells, "mean_only_cells": mean_only, "frame": out["frame"],
                   "cells": {c: {q: out["cells"][c][q] for q in ("rows", "ref_rows", "above_rate", "ref_rate", "diff", "z",
                                                                  "median_leftover", "ref_median_leftover",
                                                                  "mean_given_number", "mean_given_number_z", "thin")}
                             for c in CELLS},
                   "gate_file": "reports/runs/lead-backs/t1-gate.json"}
        P.Registry(REG).record(IDEA, "gap_gate", summary)
        print("recorded gap_gate")
    return out


if __name__ == "__main__":
    {"register": register, "measure": measure, "wind_extra": wind_extra}[sys.argv[1]]()
