"""Idea qkd_window (owner, 26 Dec 2026: "QB, K, DEF only"): score the pre-registered primary
qkd_2013_rest_2021_pooled_only and every diagnostic (research only; numpy; nothing live reads this; no switch).

    python scripts/dev/longhist/qkd_score.py            # score and print (no registry write)
    python scripts/dev/longhist/qkd_score.py --record   # the same, then Registry.record for every variant

Reuses the saved predictions of the longer-history re-score (.cache/longhist/pred_wide_control.npy, pred_wide_alt.npy,
rescore_qb_matrix_own.npy); no walk. Writes reports/qkd_window_score.json.

Conditions (the registered spec, reports/registry/longer_history.jsonl):
 1. the no-change control is exactly 0 in every scored season (QB/K/DEF 2013-26, RB/WR/TE 2021-26);
 2. at RB/WR/TE seasons_for(pos, wide=True) == ADOPT_SEASONS with no pooled-only season, and every recorded RB/WR/TE
    verdict re-run with pooled_only=pooled_only_seasons(seasons_for(pos, wide=True)) equals the verdict without it;
 3. a call without pooled_only returns today's verdict (protocol.py with the stored patch reversed) at every position;
 4. and 5. task 1's tests (run here, names recorded).
Reported with no bar: every QB/K/DEF comparison saved on both windows, miss size then pick-right, the verdicts.
"""
from __future__ import annotations

import copy
import io
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
for d in ("scripts", "scripts/dev/longhist", "scripts/dev/seasonwt", "tests"):
    sys.path.insert(0, str(ROOT / d))

import protocol as P  # noqa: E402

IDEA = "qkd_window"
PRIMARY = "qkd_2013_rest_2021_pooled_only"
OUT_JSON = ROOT / "reports" / "qkd_window_score.json"
QKD, RWT = ("QB", "K", "DEF"), ("RB", "WR", "TE")
SIX = list(P.ADOPT_SEASONS)


def canon(v) -> str:
    return json.dumps(v, sort_keys=True, default=str)


def strip(v: dict) -> dict:
    v = dict(v)
    v.pop("pooled_only", None)
    return v


def call(fn, a, kw):
    try:
        return ("ok", fn(*copy.deepcopy(a), **copy.deepcopy(kw)))
    except Exception as e:          # a fixture that expects a refusal: compare the refusal
        return ("raise", f"{type(e).__name__}: {e}")


# ----------------------------------------------------------------------------- captured fixtures
def capture_fixtures() -> list[tuple[str, tuple, dict]]:
    """Every protocol.verdict call made by the saved fixtures of tests/test_protocol.py, test_season_rescore.py and
    test_longhist_rescore.py (the suites are run in-process with verdict wrapped)."""
    got, real = [], P.verdict

    def rec(*a, **kw):
        got.append((CUR[0], copy.deepcopy(a), copy.deepcopy(kw)))
        return real(*a, **kw)
    CUR = [""]
    P.verdict = rec
    try:
        for mod in ("test_protocol", "test_season_rescore", "test_longhist_rescore"):
            CUR[0] = mod
            suite = unittest.defaultTestLoader.loadTestsFromName(mod)
            unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    finally:
        P.verdict = real
    return got


def saved_tables() -> list[dict]:
    """Recorded per-season comparisons with a position: the longer-history re-score and the season-rule re-score's
    rows with per-season z saved. Each: {name, pos, per, sound, subset}."""
    out = []
    res = json.loads((ROOT / "reports" / "longer_history_rescore.json").read_text())
    rb = res["rescore_rb_split"]["seasons"]
    import rescore_run as RR
    per = {int(s): dict(d, mae_a=d["gain"] / d["pct"], mae_b=d["gain"] / d["pct"] - d["gain"]) for s, d in rb.items()}
    out.append({"name": "rescore_rb_split (Base alone, 2021-26)", "pos": "RB",
                "per": {s: per[s] for s in SIX}, "sound": RR.RB_SOUND, "subset": None})
    qb = res["rescore_qb_own"]["seasons"]
    per = {int(s): dict(d, mae_a=d["gain"] / d["pct"], mae_b=d["gain"] / d["pct"] - d["gain"]) for s, d in qb.items()}
    out.append({"name": "rescore_qb_own (2021-26)", "pos": "QB", "per": {s: per[s] for s in SIX}, "sound": None,
                "subset": None})
    sr = json.loads((ROOT / "reports" / "season_rule_rescore.json").read_text())
    for r in sr["rows"]:
        z = (r.get("numbers") or {}).get("seasons")
        pos = r.get("cell") or ""
        if not isinstance(z, dict) or pos not in QKD + RWT:
            continue
        z = {s: (v.get("z") if isinstance(v, dict) else v) for s, v in z.items()}
        per = {int(s): {"gain": zz * 0.01, "se": 0.01, "z": zz, "mae_a": 5.0, "mae_b": 5.0 - zz * 0.01, "n": 500,
                        "pct": zz * 0.01 / 5.0} for s, zz in z.items() if zz is not None}
        tz = r["numbers"].get("targeted_z")
        sound = "recorded sound path" if any("sound" in str(p.get("path")) for p in r["new"].get("paths") or []) else None
        out.append({"name": f"season_rule_rescore: {r['idea']} / {r['variant']}", "pos": pos, "per": per,
                    "sound": sound, "subset": None if tz is None else {"z": tz, "pct": None}})
    return out


# ----------------------------------------------------------------------------- conditions 1-3
def condition_1(D, E, W, base) -> dict:
    ctl = E.by_pos_season(D, base, base, window=W)
    out = {}
    for p in E.POSITIONS:
        want = list(P.seasons_for(p, wide=True))
        seas = sorted(ctl[p]["seasons"])
        out[p] = {"seasons": seas, "expected": want, "seasons_ok": seas == want,
                  "zero": all(v["gain"] == 0 and v["se"] == 0 for v in ctl[p]["seasons"].values())
                  and ctl[p]["pooled"]["gain"] == 0 and ctl[p]["pooled"]["se"] == 0}
    return {"by_pos": out, "passes": all(v["zero"] and v["seasons_ok"] for v in out.values())}


def condition_2(fixtures, tables, ridge_rwt) -> dict:
    win = {p: {"wide": list(P.seasons_for(p, wide=True)),
               "pooled_only": list(P.pooled_only_seasons(P.seasons_for(p, wide=True)))} for p in RWT}
    win_ok = all(v["wide"] == SIX and not v["pooled_only"] for v in win.values())
    compared, differ = 0, []
    for p in RWT:
        po = P.pooled_only_seasons(P.seasons_for(p, wide=True))
        for i, (mod, a, kw) in enumerate(fixtures):
            if "pooled_only" in kw:
                continue
            compared += 1
            x, y = call(P.verdict, a, dict(kw, pooled_only=po)), call(P.verdict, a, kw)
            if canon(x) != canon(y):
                differ.append(f"{p} {mod} call {i}")
    for t in tables + ridge_rwt:
        if t["pos"] not in RWT:
            continue
        po = P.pooled_only_seasons(P.seasons_for(t["pos"], wide=True))
        kw = {"sound": t["sound"], "subset": t["subset"]}
        compared += 1
        x = call(P.verdict, (t["per"],), dict(kw, pooled_only=po))
        y = call(P.verdict, (t["per"],), kw)
        if canon(x) != canon(y) or (x[0] == "ok" and x[1]["pooled_only"] != []):
            differ.append(t["name"])
    return {"windows": win, "windows_ok": win_ok, "compared": compared, "differ": len(differ), "differing": differ,
            "passes": win_ok and not differ and compared > 0}


def condition_3(fixtures, tables, OLD) -> dict:
    compared, differ = 0, []
    for i, (mod, a, kw) in enumerate(fixtures):
        if "pooled_only" in kw:
            continue
        compared += 1
        x, y = call(P.verdict, a, kw), call(OLD.verdict, a, kw)
        if x[0] == "ok":
            x = (x[0], strip(x[1]))
        if canon(x) != canon(y):
            differ.append(f"{mod} call {i}")
    for t in tables:
        for seas in (P.ADOPT_SEASONS,):
            kw = {"sound": t["sound"], "subset": t["subset"], "seasons": seas}
            compared += 1
            x, y = call(P.verdict, (t["per"],), kw), call(OLD.verdict, (t["per"],), kw)
            if x[0] == "ok":
                x = (x[0], strip(x[1]))
            if canon(x) != canon(y):
                differ.append(f"{t['pos']} {t['name']}")
    return {"compared": compared, "differ": len(differ), "differing": differ,
            "note": "verdict takes no position: a default call is the same call at every position; the saved tables "
                    "cover QB, K, DEF, RB, WR and TE",
            "passes": not differ and compared > 0}


def run_tests(names: list[str]) -> dict:
    out = {}
    for n in names:
        r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(unittest.defaultTestLoader.loadTestsFromName(n))
        out[n] = {"run": r.testsRun, "failures": len(r.failures), "errors": len(r.errors), "skipped": len(r.skipped),
                  "ok": r.wasSuccessful() and r.testsRun > 0 and not r.skipped}
    return out


C4 = ["test_longer_history_protocol.PooledOnly.test_pre2021_bad_season_never_blocks",
      "test_longer_history_protocol.PooledOnly.test_one_pre2021_and_one_2021_on_is_the_guard_alone",
      "test_longer_history_protocol.PooledOnly.test_same_season_at_2021_on_behaves_as_today",
      "test_longer_history_protocol.PooledOnly.test_pooled_only_season_is_never_a_guard_trigger",
      "test_longer_history_protocol.PooledOnly.test_pooled_only_never_moves_seasons_needed",
      "test_longer_history_protocol.PooledOnly.test_watch_list_ignores_pooled_only"]
C5 = ["test_wide_window.WideWindow.test_walk_window_lifts_the_cut_for_pre2021_fits_whatever_the_file_says"]


# ----------------------------------------------------------------------------- QB/K/DEF, both windows
def brief(v: dict) -> dict:
    return {"adopt": v["adopt"], "path": v["path"], "verdict": v.get("verdict"), "guard": v.get("guard"),
            "watch": v.get("watch"), "wins_or_ties": v["wins_or_ties"], "seasons_needed": v["seasons_needed"],
            "season_block": [b["season"] for b in v["season_block"]], "pooled": v["pooled"],
            "pooled_only": v.get("pooled_only")}


def variant_in_check(v: dict, per: dict) -> dict:
    """Rejected alternative: pre-2021 seasons also in the season check (guard or block); count as the primary."""
    blocks = P.season_check(per)
    g = P.season_guard(blocks, P.CURRENT)
    out = {"blocks": [b["season"] for b in blocks], "state": g["state"], "adopt": v["adopt"], "path": v["path"],
           "guard": v.get("guard")}
    if v["adopt"] and g["state"] == "blocked":
        out.update(adopt=False, path=None, guard=None)
    elif v["adopt"] and g["state"] == "guard":
        out.update(guard=g["guard"])
    return out


def variant_in_count(v: dict, per: dict, sound=None) -> dict:
    """Rejected alternative: pre-2021 seasons also in the wins-or-ties count (two thirds of 14); check as primary."""
    k = sum(1 for s in per if P.wins_or_ties(per[s]))
    need = P.seasons_needed(len(per))
    ok = k >= need
    count = lambda r: str(r).startswith("wins or ties")       # noqa: E731
    path = v["path"]
    if path in (P.PATH_STRICT, P.PATH_SMALL) and not ok:
        z = v["pooled"]["z"]
        path = P.PATH_SOUND if sound and z is not None and z >= P.SOUND_Z else None
    elif path not in (P.PATH_STRICT, P.PATH_SMALL) and ok:
        if v["two_se"] and all(count(r) for r in v["two_se"]):
            path = P.PATH_STRICT
        elif v["small_win"] and all(count(r) for r in v["small_win"]):
            path = P.PATH_SMALL
    return {"wins_or_ties": k, "of": len(per), "needed": need, "count_ok": ok, "path": path,
            "adopt": path is not None}


def decision(D, RR, name, pos, a, b, control, m, sound=None) -> dict:
    wide = list(P.seasons_for(pos, wide=True))
    pre = list(P.pooled_only_seasons(wide))
    per = RR.per_season(D, a, b, m, wide)
    six = {s: per[s] for s in SIX if s in per}
    v6 = P.verdict(six, sound=sound)
    vw = P.verdict(per, sound=sound, seasons=tuple(wide), pooled_only=pre)
    p6, pw = RR.pool(six), RR.pool(per)
    pr = {arm: {win: RR.pick_right(D, p, control, m, ss) for win, ss in (("six", SIX), ("wide", wide))}
          for arm, p in (("A", a), ("B", b))}
    diff = [k for k in ("adopt", "path", "guard", "watch") if canon(v6.get(k)) != canon(vw.get(k))]
    return {"name": name, "pos": pos, "six": {"pooled": p6, "verdict": brief(v6)},
            "wide": {"pooled": pw, "verdict": brief(vw)},
            "seasons": {s: {"pct": d["pct"], "z": d["z"], "n": d["n"], "pooled_only": s in pre} for s, d in per.items()},
            "pick_right": pr, "differs": diff,
            "pre2021_in_check": variant_in_check(vw, per), "pre2021_in_count": variant_in_count(vw, per, sound),
            "se_ratio": pw["se"] / p6["se"] if p6["se"] else None}


def main(record: bool):
    import history_window as HW
    import own_model_eval as E
    import rescore_run as RR
    W = HW.Window("wide")
    D, cols, rows = E.window_data(W)
    OUT = ROOT / ".cache" / "longhist"
    base, alt = np.load(OUT / "pred_wide_control.npy"), np.load(OUT / "pred_wide_alt.npy")
    qown = np.load(OUT / "rescore_qb_matrix_own.npy")
    assert len(base) == D.n == len(qown), (len(base), D.n)
    scored = D.graded & E.scored_rows(D, W)

    c1 = condition_1(D, E, W, base)
    decisions, ridge_rwt = [], []
    m = scored & (D.pos == "QB")
    decisions.append(decision(D, RR, "QB own model (matrix 'own' design to own_model)", "QB", qown, base, base, m))
    for p in QKD:
        decisions.append(decision(D, RR, f"{p} ridge x2 arm (harness check, no decision)", p, base, alt, base,
                                  scored & (D.pos == p)))
    for p in RWT:
        per = RR.per_season(D, base, alt, scored & (D.pos == p), SIX)
        ridge_rwt.append({"name": f"{p} ridge x2 arm (2021-26)", "pos": p, "per": per, "sound": None, "subset": None})
    saved_qb = json.loads((ROOT / "reports" / "longer_history_rescore.json").read_text())["rescore_qb_own"]
    qb_matches_saved = {
        "pooled_wide": abs(decisions[0]["wide"]["pooled"]["z"] - saved_qb["wide"]["pooled"]["z"]) < 1e-9,
        "pick_right": canon(decisions[0]["pick_right"]["B"]) == canon(saved_qb["pick_right"]["own_model"])}

    fixtures = capture_fixtures()
    tables = saved_tables()
    from test_longer_history_protocol import load_old
    OLD = load_old()
    c2 = condition_2(fixtures, tables, ridge_rwt)
    c3 = condition_3(fixtures, tables + ridge_rwt, OLD)
    c4 = run_tests(C4)
    c5 = run_tests(C5)
    c4_ok, c5_ok = all(v["ok"] for v in c4.values()), all(v["ok"] for v in c5.values())
    changed = [{"name": d["name"], "differs": d["differs"],
                "six": {k: d["six"]["verdict"][k] for k in ("adopt", "path", "guard", "watch")},
                "wide": {k: d["wide"]["verdict"][k] for k in ("adopt", "path", "guard", "watch")}}
               for d in decisions if d["differs"]]
    prim = {"passes": bool(c1["passes"] and c2["passes"] and c3["passes"] and c4_ok and c5_ok),
            "condition_1_control_zero": c1, "condition_2_rb_wr_te_unchanged": c2,
            "condition_3_default_unchanged": c3, "condition_4_tests": c4, "condition_4": c4_ok,
            "condition_5_tests": c5, "condition_5": c5_ok, "fixture_calls_captured": len(fixtures),
            "qkd_changed_verdicts": changed,
            "se_ratio_known": "0.77 QB, 0.45 K, 0.49 DEF (idea longer_history, se_ratio_ridge_x2 and rescore_qb_own; "
                              "stated, not re-tested)"}
    res = {"primary": prim, "decisions": decisions, "qb_matches_saved": qb_matches_saved}
    RR.save  # noqa: B018 (rescore_run's writer is for its own file; this one writes its own)
    OUT_JSON.write_text(json.dumps(RR._clean(res), indent=1, sort_keys=True) + "\n")
    show(res)
    if record:
        reg = P.Registry(P.REGISTRY_DIR / "longer_history.jsonl")
        R = lambda v, x: reg.record(IDEA, v, RR._clean(x))      # noqa: E731
        R(PRIMARY, {k: prim[k] for k in ("passes", "condition_4", "condition_5", "qkd_changed_verdicts",
                                          "se_ratio_known", "fixture_calls_captured")}
          | {"condition_1": c1, "condition_2": {k: c2[k] for k in ("windows_ok", "compared", "differ", "differing")},
             "condition_3": {k: c3[k] for k in ("compared", "differ", "differing")}, "detail": str(OUT_JSON.name)})
        R("six_season_control", {"default_call_equals_unpatched": {k: c3[k] for k in ("compared", "differ")},
                                 "control_zero": c1["passes"]})
        R("rb_wr_te_verdicts_unchanged", {k: c2[k] for k in ("windows", "compared", "differ", "differing")})
        R("qkd_verdicts_both_windows", {"decisions": [{k: d[k] for k in ("name", "pos", "six", "wide", "seasons",
                                                                         "pick_right", "differs")} for d in decisions],
                                        "changed": changed})
        R("pre2021_in_check", {d["name"]: d["pre2021_in_check"] for d in decisions})
        R("pre2021_in_count", {d["name"]: d["pre2021_in_count"] for d in decisions})
        print("recorded 6 variants")


def show(res):
    pr = res["primary"]
    print("PRIMARY passes", pr["passes"], "| c1", pr["condition_1_control_zero"]["passes"],
          "| c2", {k: pr["condition_2_rb_wr_te_unchanged"][k] for k in ("windows_ok", "compared", "differ")},
          "| c3", {k: pr["condition_3_default_unchanged"][k] for k in ("compared", "differ")},
          "| c4", pr["condition_4"], "| c5", pr["condition_5"], "| fixtures", pr["fixture_calls_captured"])
    print("qb matches saved", res["qb_matches_saved"])
    print("changed", pr["qkd_changed_verdicts"])
    for d in res["decisions"]:
        print("\n##", d["name"])
        for w in ("six", "wide"):
            p, v = d[w]["pooled"], d[w]["verdict"]
            pa, pb = d["pick_right"]["A"][w], d["pick_right"]["B"][w]
            print(f" {w}: {100 * p['pct']:+.3f}% SE {100 * p['pct_se']:.3f} z {p['z']:+.2f} n {p['n']} | "
                  f"pick all {100 * pa['hit']:.2f}->{100 * pb['hit']:.2f} ({pa['pairs']}) close "
                  f"{100 * pa['close_hit']:.2f}->{100 * pb['close_hit']:.2f} ({pa['close_pairs']}) | path {v['path']} "
                  f"verdict {v['verdict']} guard {v['guard']} watch {v['watch']} wins {v['wins_or_ties']}/"
                  f"{v['seasons_needed']} block {v['season_block']}")
        print(" seasons", {s: (round(100 * x["pct"], 2), round(x["z"], 2)) for s, x in d["seasons"].items()})
        print(" in_check", d["pre2021_in_check"], "| in_count", d["pre2021_in_count"], "| se ratio",
              round(d["se_ratio"], 3), "| differs", d["differs"])


if __name__ == "__main__":
    main("--record" in sys.argv)
