#!/usr/bin/env python3
"""This week's chance for a player hurt in the game just played, graded on calibration AND on the
expected points the sums use (Dec 2026, reports/research_hurt_this_week.md; pre-registered in
reports/registry/hurt_this_week.jsonl before any run).

Today a left-over Out (returns.report_pending) was read as chance 0 this week; the variant reads the
hurt family's game 0 (returns.Returns.this_week_hurt). Rows, fits and outcomes are returns_fit's
(hurt_predictions for the chance, hurt_ros for the points: rolling origin 2021-26, the family
fitted on the seasons before; value if he plays = the volume model's point-in-time exp_pts).

Measures (paired, SE clustered by team-game; the control scores exactly 0):
  brier / logloss   the chance of playing (QB, RB, WR, TE)
  ev_sq             squared error of the expected points: chance x value if he plays (RB, WR, TE)
  ev_abs            absolute error of the same (for honesty: under absolute error 0 wins below a half)
  median_abs        absolute error of the shown median: value if he plays when chance >= 0.5, else 0

Variants (each its own primary): "concussion" (returns.HURT_SERVED) and "table" (every group and
position data/returns_params.json serves this week: what is live). A row the variant doesn't serve
keeps 0, so pooled rows differ from targeted rows only by zeros.

    python scripts/research_hurt_this_week.py        # needs .cache's nflverse files (CacheOnly)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import returns as R  # noqa: E402
import returns_fit as RF  # noqa: E402
from protocol import REGISTRY_DIR, Registry  # noqa: E402
from stats import paired_diff  # noqa: E402

SEASONS = RF.ZERO_SEASONS
CURRENT = RF.CURRENT
OUT_JSON = RF.OUT / "research_hurt_this_week.json"


def served_fn(variant: str):
    if variant == "concussion":
        return lambda pos, body: body in R.HURT_SERVED
    table = R.HurtServed((R.load_params() or {}).get("hurt_served"))
    return lambda pos, body: table.week(pos, body)


def _cmp(errs_a: list[float], errs_b: list[float], cl: list, squared: bool) -> dict:
    if len(errs_a) < 2:
        return {"n": len(errs_a)}
    pd, ctl = paired_diff(errs_a, errs_b, cl, squared), paired_diff(errs_a, errs_a, cl, squared)
    return {"n": len(errs_a), "base": round(pd["loss_a"], 4), "new": round(pd["loss_b"], 4),
            "gain_pct": round(100 * pd["mean"] / pd["loss_a"], 1) if pd["loss_a"] else None,
            "z": pd["z"] and round(pd["z"], 2), "control": ctl["mean"]}


def _ll(p: float, y: int) -> float:
    p = min(max(p, 1e-3), 1 - 1e-3)
    return -math.log(p if y else 1 - p)


def prob_block(recs: list[dict]) -> dict:
    cl = [x["cluster"] for x in recs]
    out = {"brier": _cmp([x["today"] - x["y"] for x in recs], [x["new"] - x["y"] for x in recs], cl, True),
           "logloss": _cmp([_ll(x["today"], x["y"]) for x in recs], [_ll(x["new"], x["y"]) for x in recs], cl, False)}
    if recs:
        out["played"] = round(sum(x["y"] for x in recs) / len(recs), 3)
        out["said"] = round(sum(x["new"] for x in recs) / len(recs), 3)
    return out


def pts_block(recs: list[dict]) -> dict:
    cl = [x["cluster"] for x in recs]
    a = [-x["actual_week"] for x in recs]                       # today: chance 0, expected points 0
    ev = [x["ev"] - x["actual_week"] for x in recs]
    med = [x["med"] - x["actual_week"] for x in recs]
    return {"ev_sq": _cmp(a, ev, cl, True), "ev_abs": _cmp(a, ev, cl, False), "median_abs": _cmp(a, med, cl, False)}


def views(recs: list[dict], block) -> dict:
    tgt = [x for x in recs if x["served"]]
    return {"pooled": block(recs), "targeted": block(tgt),
            "by_season": {s: block([x for x in tgt if x["season"] == s]) for s in SEASONS},
            "now": block([x for x in recs if x["season"] == CURRENT]),
            "by_pos": {p: block([x for x in tgt if x["pos"] == p]) for p in sorted({x["pos"] for x in tgt})}}


def run() -> dict:
    rows, _events = RF.all_rows()
    hrows = RF.hurt_all_rows()
    preds = [x for x in RF.hurt_predictions(hrows, rows) if x["j"] == 0]
    cache_p = RF.OWN / "ret_hurt_ros.json"
    if cache_p.exists():
        ros = json.loads(cache_p.read_text())
    else:
        ros = RF.hurt_ros(RF.Loader(), hrows, rows, RF.HURT_DEF, {})
        cache_p.write_text(json.dumps(ros))
    res = {}
    for variant in ("concussion", "table"):
        srv = served_fn(variant)
        pr = [{**x, "served": bool(srv(x["pos"], x["body"])), "today": 0.0} for x in preds]
        for x in pr:
            x["new"] = x["hurt"] if x["served"] else 0.0
        pts = []
        for x in ros:
            s = bool(srv(x["pos"], x["body"]))
            p = (x["hurt_week"] / x["level_w"]) if s and x["level_w"] else 0.0
            pts.append({**x, "served": s, "p": p, "ev": x["hurt_week"] if s else 0.0,
                        "med": x["level_w"] if s and p >= 0.5 else 0.0})
        res[variant] = {"chance": views(pr, prob_block), "points": views(pts, pts_block)}
        res[variant]["verdict"] = verdict(res[variant])
    return res


def verdict(r: dict) -> dict:
    ev = r["points"]
    zs = {"pooled": ev["pooled"]["ev_sq"].get("z"), "now": ev["now"]["ev_sq"].get("z"),
          "targeted": ev["targeted"]["ev_sq"].get("z")}
    brier_gain = (r["chance"]["targeted"]["brier"].get("base") or 0) - (r["chance"]["targeted"]["brier"].get("new") or 0)
    ok = brier_gain > 0 and all(z is not None and z >= -1 for z in zs.values())
    return {"ev_sq_z": zs, "brier_better": brier_gain > 0, "adopt": ok}


def main():
    reg = Registry(REGISTRY_DIR / "hurt_this_week.jsonl")
    res = run()
    OUT_JSON.write_text(json.dumps(res, indent=1) + "\n")
    reg.record("hurt_this_week_concussion", "family_game0_served_concussion", res["concussion"]["verdict"])
    reg.record("hurt_this_week_table", "family_game0_as_served_table", res["table"]["verdict"])
    for v, r in res.items():
        print(v, json.dumps(r["verdict"]))
        print("  chance targeted", json.dumps(r["chance"]["targeted"]))
        for k in ("pooled", "targeted", "now"):
            print("  points", k, json.dumps(r["points"][k]))


if __name__ == "__main__":
    main()
