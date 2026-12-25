#!/usr/bin/env python3
"""RB first game, Step 1: the registered diagnostic rb_first_game_measure / reproduce. No fitting, no shift.
Definitions: scripts/dev/rbfirst/reg.py's docstring (binding). Standard library.

    measure.py JOIN OUT [--record]     # JOIN = mategap/measure.py join's file; OUT = the step's json

Rebuilds T (RB, seat top-1, event, games since 1, served) and B (RB, seat top-1, no sign, served), asserts
n(T) == 97 and mategap's net +2.52 / z 2.98 (lib.net_stats, its seed), then counts what a live build would know.
"""
from __future__ import annotations

import gzip
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev" / "mategap", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import lib as L  # noqa: E402  (mategap/lib.py)
import protocol as P  # noqa: E402

SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
REG_PATH = P.REGISTRY_DIR / "rb_first_game.jsonl"
MEASURE = "rb_first_game_measure"
EVENT_NEW = 0.40                    # spikes.KEY_SHARE["RB"] / blend_model.TRIG_KEY_CSH
PACK_SHA = "8463f19072e4"
RB_ROWS = 7967
LEAD = {"n": 97, "net": 2.52, "z": 2.98}


def load(join_path):
    return json.loads(gzip.decompress(Path(join_path).read_bytes()))


def seat_rows(rows, group, seat, cls, since=None, pos=None):
    """Pack seat rows with a served number. since: None (any), an int, or "2+"."""
    out = []
    for r in rows:
        if r["group"] != group or r["seat"] != seat or r["cls"] != cls or r.get("served") is None:
            continue
        if pos is not None and r["pos"] != pos:
            continue
        if since == "2+":
            if not (r["since"] is not None and r["since"] >= 2):
                continue
        elif since is not None and r["since"] != since:
            continue
        out.append(r)
    return out


def targets(rows):
    """(T, B) of the registration."""
    return seat_rows(rows, "RB", "top1", "event", 1), seat_rows(rows, "RB", "top1", "nosign")


def _desc(rs):
    if not rs:
        return {"n": 0}
    res = [r["actual"] - r["served"] for r in rs]
    return {"n": len(rs), "mean": round(statistics.fmean(res), 4), "median": round(statistics.median(res), 4),
            "mae": round(statistics.fmean(abs(x) for x in res), 4),
            "mean_served": round(statistics.fmean(r["served"] for r in rs), 4),
            "mean_actual": round(statistics.fmean(r["actual"] for r in rs), 4)}


def describe(T, B):
    out = {}
    for key, sel in [("pooled", lambda r: True)] + [(str(s), (lambda r, s=s: r["season"] == s)) for s in SEASONS]:
        t, b = _desc([r for r in T if sel(r)]), _desc([r for r in B if sel(r)])
        d = {"T": t, "B": b}
        if t["n"] and b["n"]:
            d["net_mean_raw"] = round(t["mean"] - b["mean"], 4)
            d["net_median"] = round(t["median"] - b["median"], 4)
        out[key] = d
    return out


def live_counts(T, allrows):
    first_week = {}
    for r in allrows:
        if r["group"] == "RB":
            k = (r["season"], r["team"])
            first_week[k] = min(first_week.get(k, 99), r["week"])
    new = [r for r in T if r.get("out_new") is not None and r["out_new"] >= EVENT_NEW - 1e-9]
    key = [r for r in T if r.get("key_out") == 1.0]
    sh = [r for r in T if r.get("out_sh") is not None and r["out_sh"] >= EVENT_NEW - 1e-9]
    # the Blend's mate trigger: key_out and (csh - new csh) >= 0.40 (the back already missed a game)
    trig = [r for r in T if r.get("key_out") == 1.0 and r.get("out_sh") is not None
            and r["out_sh"] - (r.get("out_new") or 0.0) >= EVENT_NEW]
    return {"n": len(T),
            "matrix_out_new_csh_ge_0.40": len(new), "matrix_key_out_1": len(key),
            "matrix_out_csh_ge_0.40": len(sh), "both_new_and_key": len([r for r in new if r.get("key_out") == 1.0]),
            "blend_mate_trigger_would_fire": len(trig),
            "matrix_out_new_missing": sum(r.get("out_new") is None for r in T),
            "team_first_game_of_season_in_pack": sum(first_week[(r["season"], r["team"])] == r["week"] for r in T),
            "week_1": sum(r["week"] == 1 for r in T), "week_2": sum(r["week"] == 2 for r in T),
            "team_games": len({(r["season"], r["week"], r["team"]) for r in T}),
            "by_week_band": {b: sum(lo <= r["week"] <= hi for r in T) for b, (lo, hi) in
                             {"1-6": (1, 6), "7-12": (7, 12), "13-18": (13, 18)}.items()},
            "mean_s": round(statistics.fmean(r["s"] for r in T), 4)}


def main(join_path, out_path, record=False):
    J = load(join_path)
    rows = J["rows"]
    assert J["pack_sha256"].startswith(PACK_SHA), J["pack_sha256"]
    assert J["frames"]["RB"]["rows"] == RB_ROWS, J["frames"]["RB"]["rows"]
    T, B = targets(rows)
    bk = lambda rs: [dict(r, bk=r["pos"]) for r in rs]      # noqa: E731
    net = L.net_stats(bk(T), bk(B), vals=("served", "our"), seasons=SEASONS)
    got = {"n": net["n"], "net": net["served"]["net"], "z": net["served"]["z"], "se": net["served"]["se"],
           "bias": net["served"]["bias"], "base_bias": net["served"]["base_bias"], "base_n": net["base_n"]}
    ok = got["n"] == LEAD["n"] and round(got["net"], 2) == LEAD["net"] and round(got["z"], 2) == LEAD["z"]
    print("lead:", got, "reproduced" if ok else "NOT REPRODUCED")
    if not ok:
        raise SystemExit("the lead does not reproduce; stop")
    res = {"pack_sha256": J["pack_sha256"], "frame_RB_sha256": J["frames"]["RB"]["sha256"],
           "frame_RB_rows": J["frames"]["RB"]["rows"], "store": J.get("store"),
           "lead": got, "lead_published": LEAD, "reproduced": ok,
           "net_by_season": {str(s): {"n": d["n"], "base_n": d["base_n"], "net": d["served"]["net"],
                                      "z": d["served"]["z"], "bias": d["served"]["bias"],
                                      "own_net": d["our"]["net"]} for s, d in net["seasons"].items()},
           "own_model": {"net": net["our"]["net"], "z": net["our"]["z"], "mae": net["our"]["mae"]},
           "describe": describe(T, B), "live": live_counts(T, rows)}
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("describe", "live", "net_by_season")}, indent=1))
    if record:
        lv = res["live"]
        P.Registry(REG_PATH).record(MEASURE, "reproduce", {
            "summary": f"T n {got['n']}, Blend net {got['net']:+.2f} (z {got['z']:+.2f}) reproduced; T median "
                       f"actual-served {res['describe']['pooled']['T']['median']:+.2f} against B "
                       f"{res['describe']['pooled']['B']['median']:+.2f}; matrix a_mate_out_new_csh >= 0.40 on "
                       f"{lv['matrix_out_new_csh_ge_0.40']} of {lv['n']} T rows; team's first game of the season "
                       f"{lv['team_first_game_of_season_in_pack']}; {lv['team_games']} team-games",
            "lead": got, "pooled": res["describe"]["pooled"], "live": lv,
            "n_by_season": {s: res["describe"][str(s)]["T"]["n"] for s in SEASONS}})


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 2:
        print(__doc__)
    else:
        main(a[0], a[1], record="--record" in sys.argv)
