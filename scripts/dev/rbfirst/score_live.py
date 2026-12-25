#!/usr/bin/env python3
"""RB first game, round 2, step 2: score the registered live-rule primary (idea rb_first_game_live, primary
live_net_median_k20) and every registered diagnostic. Research only; nothing live reads this.
Definitions: reg_live.py's docstring (binding), then reg.py's. The arithmetic is round 1's: shift.py, score.py
score_variant (mategap/lean.py compare, pooled_subset, pair_tally), protocol.verdict.

    OPENBLAS_NUM_THREADS=1 python3 scripts/dev/rbfirst/score_live.py JOIN CUTS_DIR [--record]
        -> reports/research_rb_first_game_live.json (+ registry results with --record, once)

Rows: reports/research_rb_first_game_live_rows.json (live_rows.py, step 1). T_live = its T_live picks as RB frame
rows; B = round 1's baseline less any T_live row; d_Y from seasons before Y only (2021: 0).
numpy only reads the served frame (score.load_frame); the helpers below are standard library (tests).
"""
from __future__ import annotations

import importlib.util
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev" / "mategap", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def _own(name):
    key = f"rbfirst_{name}"
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


SC = _own("score")
SH, REG, M, LN, P = SC.SH, SC.REG, SC.M, SC.LN, SC.P
RL = _own("reg_live")

SEASONS = M.SEASONS
LIVE = RL.LIVE
PRIMARY = RL.PRIMARY[1]
ROWS_JSON = ROOT / "reports" / "research_rb_first_game_live_rows.json"
OUT_JSON = ROOT / "reports" / "research_rb_first_game_live.json"
PACK_D = {2021: 0.0, 2022: 0.984, 2023: 1.24, 2024: 1.0868, 2025: 1.4805, 2026: 1.52}    # registered (round 1's d_Y)
WIRED = 1.5888                                                                          # derived_rbfirst.SHIFT
EPS = SC.EPS
_r = SC._r


# ---------------------------------------------------------------------------
# Pure helpers (standard library; tests/test_rbfirst_live.py)
# ---------------------------------------------------------------------------
def pick_key(p):
    return (p["season"], p["week"], p["gsis"])


def live_T(picks, frame):
    """The T_live picks as frame rows ({season, week, gsis, team, actual, served}); the frame row's team must be
    the pick's team (reg_live `T_live`)."""
    by = {SH.key_of(r): r for r in frame}
    out = []
    for p in picks:
        if p["class"] != "T_live":
            continue
        f = by[pick_key(p)]
        assert f["team"] == p["team"], (p, f["team"])
        out.append({"season": f["season"], "week": f["week"], "gsis": f["pid"], "team": f["team"],
                    "actual": f["y"], "served": f["served"]})
    assert len({SH.key_of(r) for r in out}) == len(out)
    return out


def baseline(B0, T):
    """Round 1's baseline rows less any row in T_live."""
    keys = {SH.key_of(r) for r in T}
    return [r for r in B0 if SH.key_of(r) not in keys]


def live_d(T, B, seasons=SEASONS, k=SH.K):
    """{Y: d_Y} (and "next") from seasons before Y only: the registered recipe (shift.by_season, net median)."""
    return SH.by_season(T, B, seasons, k, "median", True)


def sat_loss(served, d):
    """What the shift costs on a pick who then sat (actual 0): |served'| - |served|. With no served number the
    loss is |d| exactly (registered)."""
    if served is None:
        return abs(d)
    return abs(SH.apply(served, d)) - abs(served)


def sat_rows(picks, frame, d):
    """The sat picks as rows: actual 0; served = the frame's number where one exists, else None."""
    by = {SH.key_of(r): r for r in frame}
    out = []
    for p in picks:
        if p["class"] != "sat":
            continue
        f = by.get(pick_key(p))
        sv = None if f is None else f["served"]
        dy = d[p["season"]]
        out.append({"season": p["season"], "week": p["week"], "team": p["team"], "gsis": p["gsis"],
                    "name": p.get("name"), "served": sv, "d": dy, "loss": sat_loss(sv, dy)})
    return out


def with_sat_frame(frame, sat):
    """The frame with the sat picks added as rows (actual 0). A sat pick with no served number enters at served 0:
    his before error is 0 and his after error max(d, 0); the registered loss |d| is used for the row itself, so a
    negative d is asserted against by the caller."""
    have = {SH.key_of(r) for r in frame}
    extra = [{"season": s["season"], "week": s["week"], "pid": s["gsis"], "team": s["team"], "y": 0.0,
              "served": 0.0 if s["served"] is None else s["served"]} for s in sat if
             (s["season"], s["week"], s["gsis"]) not in have]
    return frame + extra


# ---------------------------------------------------------------------------
def _score(frame, T, d, label, extra_keys=()):
    keys, mask = SC.tmask(frame, T)
    if extra_keys:
        keys = keys | set(extra_keys)
        mask = [SH.key_of(r) in keys for r in frame]
    res, c, sub = SC.score_variant(frame, keys, mask, lambda r: d[r["season"]], label)
    res["d"] = SC.season_d({y: d[y] for y in SEASONS})
    res["d_2027"] = _r(d.get("next"), 4)
    return res, c, sub


def _part(frame, T, d, sel):
    """The primary's d on a part of T_live (row-pooled, clustered by team-game)."""
    keys = {SH.key_of(r) for r in T}
    part = {SH.key_of(r) for r in T if sel(r)}
    y = [r["y"] for r in frame]
    a = [r["served"] for r in frame]
    b = SH.after(frame, keys, lambda r: d[r["season"]])
    clus = [f"{r['season']}|{r['week']}|{r['team']}" for r in frame]
    mask = [SH.key_of(r) in part for r in frame]
    if not any(mask):
        return {"n": 0}
    s = LN.pooled_subset(y, a, b, clus, mask)
    ix = [i for i, m in enumerate(mask) if m]
    return {"n": s["n"], "gain": _r(s["gain"]), "se": _r(s["se"]), "z": _r(s["z"], 3),
            "moved": sum(abs(a[i] - b[i]) > EPS for i in ix),
            "bias_before": _r(statistics.fmean(y[i] - a[i] for i in ix)),
            "median_before": _r(statistics.median(y[i] - a[i] for i in ix))}


def _desc(rows):
    if not rows:
        return {"n": 0}
    res = [r["actual"] - r["served"] for r in rows]
    return {"n": len(rows), "bias_before": _r(statistics.fmean(res)), "median_before": _r(statistics.median(res)),
            "mae_before": _r(statistics.fmean(abs(x) for x in res))}


def main(join_path, cuts, record=False):
    J = M.load(join_path)
    assert J["pack_sha256"].startswith(M.PACK_SHA)
    T0, B0 = M.targets(J["rows"])
    assert len(T0) == 97
    rb = SC.load_frame(cuts, "RB")
    assert len(rb) == M.RB_ROWS
    R = json.loads(ROWS_JSON.read_text())
    reg = P.Registry(RL.PATH)
    if record:
        assert reg.entry(LIVE, PRIMARY)["result"] is None, "the primary already has a result: record once"
    out, scored = {}, {}

    T = live_T(R["picks"], rb)
    B = baseline(B0, T)
    assert len(T) == R["counts"]["primary"]["by_class"]["T_live"] == 91
    d = live_d(T, B)
    assert d[2021] == 0.0

    keys, mask = SC.tmask(rb, T)
    res, c, sub = SC.score_variant(rb, keys, mask, lambda r: 0.0, "control")
    assert res["moved"] == 0 and abs(c["gain"]) < EPS and all(abs(x["gain"]) < EPS for x in c["per"].values()), \
        "control must score exactly 0"
    assert res["pick"]["pooled"]["diff_same"]["diff"] == 0.0
    res["d"], res["d_2027"] = {str(s): 0.0 for s in SEASONS}, 0.0
    out["control"], scored["control"] = res, (c, sub)

    out[PRIMARY], c, sub = _score(rb, T, d, PRIMARY)
    out[PRIMARY].update(base_n=len(B), base_n_round1=len(B0),
                        n_T_before={str(y): sum(r["season"] < y for r in T) for y in SEASONS + (max(SEASONS) + 1,)},
                        raw=M.describe(T, B))
    scored[PRIMARY] = (c, sub)

    # report_only: its own row set and d
    T_ro = live_T(R["report_only_picks"], rb)
    B_ro = baseline(B0, T_ro)
    d_ro = live_d(T_ro, B_ro)
    out["report_only"], c, sub = _score(rb, T_ro, d_ro, "report_only")
    out["report_only"].update(base_n=len(B_ro), raw=M.describe(T_ro, B_ro)["pooled"])
    scored["report_only"] = (c, sub)
    sat_ro = sat_rows(R["report_only_picks"], rb, d_ro)
    out["report_only"]["sat"] = {"n": len(sat_ro), "rows": sat_ro,
                                 "loss_sum": _r(sum(s["loss"] for s in sat_ro))}

    out["pack_d_on_live_rows"], c, sub = _score(rb, T, dict(PACK_D, next=WIRED), "pack_d_on_live_rows")
    scored["pack_d_on_live_rows"] = (c, sub)
    out["wired_shift_fixed"], c, sub = _score(rb, T, dict({s: WIRED for s in SEASONS}, next=WIRED),
                                              "wired_shift_fixed")
    scored["wired_shift_fixed"] = (c, sub)

    # split_overlap: the primary's d on T_live rows in the pack's T against those not; the pack rows missed
    packT = {SH.key_of(r) for r in T0}
    tl = {SH.key_of(r) for r in T}
    missed = [r for r in T0 if SH.key_of(r) not in tl]
    split = {"in_pack_T": _part(rb, T, d, lambda r: SH.key_of(r) in packT),
             "not_in_pack_T": _part(rb, T, d, lambda r: SH.key_of(r) not in packT),
             "pack_T_missed_by_live": dict(_desc(missed), by_season={
                 str(s): sum(r["season"] == s for r in missed) for s in SEASONS}),
             "pack_T_all": _desc(T0), "T_live_all": _desc(T)}
    out["split_overlap"] = split

    # with_sat
    sat = sat_rows(R["picks"], rb, d)
    assert all(s["d"] >= 0 for s in sat), "a negative d on a sat row: the served-0 stand-in would understate the loss"
    rb2 = with_sat_frame(rb, sat)
    sat_keys = {(s["season"], s["week"], s["gsis"]) for s in sat}
    res, c, sub = _score(rb2, T, d, "with_sat", extra_keys=sat_keys)
    res["sat"] = {"n": len(sat), "by_season": {str(s): sum(x["season"] == s for x in sat) for s in SEASONS},
                  "rows": [{k: (_r(v) if isinstance(v, float) else v) for k, v in s.items()} for s in sat],
                  "loss_sum": _r(sum(s["loss"] for s in sat)),
                  "loss_mean": _r(statistics.fmean(s["loss"] for s in sat)) if sat else None,
                  "added_rows": len(rb2) - len(rb)}
    out["with_sat"], scored["with_sat"] = res, (c, sub)

    def summ(name):
        c, sub = scored[name]
        res = out[name]
        pk = res["pick"]["pooled"]
        return (f"MAE gain {c['gain']:+.5f} a row on all RB rows (n {c['n']}, z {c['z']:+.2f}, "
                f"{100 * c['pct']:+.3f}%); targeted rows n {sub['n']} gain {sub['gain']:+.4f} (z {sub['z']:+.2f}); "
                f"close-pair pick-right after - before {pk['diff_same']['diff']} (z {pk['diff_same']['z']}) on "
                f"{pk['same']['close_pairs']} pairs, {pk['diff_same_l']['diff']} on the "
                f"{pk['same_l']['close_pairs']} holding a targeted row; d 2027 {res['d_2027']}")

    if record:
        for name in scored:
            c, sub = scored[name]
            body = {"summary": summ(name), "gain": out[name]["cmp"]["gain"], "z": out[name]["cmp"]["z"],
                    "d": out[name]["d"], "d_2027": out[name]["d_2027"], "subset_T": out[name]["subset_T"],
                    "per": {str(s): (x["gain"], x["z"]) for s, x in out[name]["cmp"]["per"].items()},
                    "pick_same": out[name]["pick"]["pooled"]["diff_same"],
                    "pick_same_T": out[name]["pick"]["pooled"]["diff_same_l"]}
            if name == "with_sat":
                body["sat"] = {k: out[name]["sat"][k] for k in ("n", "by_season", "loss_sum", "loss_mean")}
                body["summary"] = (f"{len(sat)} sat pick(s), loss {out[name]['sat']['loss_sum']} in all; with them "
                                   f"in: " + body["summary"])
            reg.record(LIVE, name, body)
        a, b_, ms = split["in_pack_T"], split["not_in_pack_T"], split["pack_T_missed_by_live"]
        reg.record(LIVE, "split_overlap", dict(split, summary=(
            f"T_live rows in the pack's T: n {a['n']} gain {a.get('gain')} (z {a.get('z')}); not in it: n {b_['n']} "
            f"gain {b_.get('gain')} (z {b_.get('z')}); pack T rows the live rule misses: n {ms['n']}, bias before "
            f"{ms.get('bias_before')}, median {ms.get('median_before')}")))
    verdicts = {}
    for name in scored:                               # after the results are recorded: the verdict reads the registry
        c, sub = scored[name]
        v = P.verdict(c["per"], subset={k: sub[k] for k in ("gain", "se", "z", "n")}, sound=REG.SOUND,
                      registry_entry=reg.entry(LIVE, name))
        verdicts[name] = {k: v.get(k) for k in SC.VERDICT_KEYS}
    pz = scored[PRIMARY][0]["z"]
    no_gain = (not verdicts[PRIMARY]["adopt"]) or pz < 1.0
    res = {"idea": LIVE, "primary": PRIMARY, "sound": REG.SOUND, "close": REG.CLOSE, "seed": REG.SEED, "K": SH.K,
           "pack_sha256": J["pack_sha256"], "frame_RB_sha256": J["frames"]["RB"]["sha256"], "frame_rows": len(rb),
           "rows_json": ROWS_JSON.name, "counts": R["counts"], "variants": out, "verdicts": verdicts,
           "reading": {"adopt": verdicts[PRIMARY]["adopt"], "pooled_all_rb_z": _r(pz, 3),
                       "no_measurable_gain": bool(no_gain),
                       "rule": "no measurable gain when the verdict does not adopt or pooled all-RB z < 1 "
                               "(reg_live.py `reading`); the switch stays OFF either way"},
           "recorded": bool(record) or reg.entry(LIVE, PRIMARY)["result"] is not None}
    OUT_JSON.write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(verdicts[PRIMARY], indent=1, default=str))
    print("d", out[PRIMARY]["d"], "2027", out[PRIMARY]["d_2027"], "| report_only d", out["report_only"]["d"])
    print("split", json.dumps(split))
    print("sat", json.dumps(out["with_sat"]["sat"]), "| report_only sat", json.dumps(out["report_only"]["sat"]))
    print("reading", res["reading"])


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 2:
        print(__doc__)
    else:
        main(a[0], a[1], record="--record" in sys.argv)
