"""Longer history, build steps 2-3: the wide window's acceptance checks and two diagnostics (research only; numpy).

    python scripts/dev/longhist/wide_check.py dump OUT.npz [--old DIR]   # control + ridge x2 walk, today's harness
    python scripts/dev/longhist/wide_check.py default                     # HEAD's harness vs this one: identical
    python scripts/dev/longhist/wide_check.py control                     # wide control: 0 everywhere; 2021-26 parity
    python scripts/dev/longhist/wide_check.py stale                       # rows_rebuilt_2020_25 (packs vs rebuilt)
    python scripts/dev/longhist/wide_check.py graded                      # graded_rule_no_sleeper (counts)

Writes .cache/longhist/*.npy|json and reports/longer_history_checks.json (one key per command). The "alt" arm is
the control with every ridge penalty doubled: a comparison that moves every position, used only to prove that the
harness's tables are identical; it is no decision and nothing reads its score.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / ".cache" / "longhist"
CHECKS = ROOT / "reports" / "longer_history_checks.json"
HEAD_REF = "0d6f97f9"     # the harness before the wide window (this branch, before step 3)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def _scripts(old: str | None = None):
    if old:
        sys.path.insert(0, old)
    sys.path.insert(1 if old else 0, str(ROOT / "scripts"))


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def record(key: str, res: dict) -> None:
    got = json.loads(CHECKS.read_text()) if CHECKS.exists() else {}
    got[key] = _clean(res)
    CHECKS.write_text(json.dumps(got, indent=1) + "\n")


def same(a, b) -> bool:
    return bool(np.array_equal(a, b, equal_nan=True))


def alt_ridge(OM):
    return {p: 2.0 * v for p, v in OM.RIDGE.items()}


def dump(path: str, old: str | None) -> None:
    _scripts(old)
    if old:     # the old harness by path (calibrate puts scripts/ first on sys.path, so a plain import is today's)
        import importlib.util
        for name in ("own_model_eval", "own_model_exp"):
            spec = importlib.util.spec_from_file_location(name, Path(old) / f"{name}.py")
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    import own_model_exp as X
    t = time.time()
    D = C.Data(E.augmented_rows(), C.opponents())
    cols = E.Cols(D)
    base = E.walk(D, cols, lambda p: OM.FEATURES[p])
    alt = E.walk(D, cols, lambda p: OM.FEATURES[p], ridge=alt_ridge(OM))
    tab = E.by_pos_season(D, base, alt)
    ver = X.verdicts(D, base, alt, E.POSITIONS)
    np.savez(path, base=base, alt=alt, tab=json.dumps(_clean(tab), sort_keys=True),
             ver=json.dumps(_clean(ver), sort_keys=True), seconds=time.time() - t, module=E.__file__)
    log(f"dumped {path} from {E.__file__} ({time.time() - t:.0f}s)")


def default() -> dict:
    """The six-season default before (HEAD_REF's own_model_eval.py / own_model_exp.py) and after: same bits."""
    old = Path("/tmp/claude-0/s/411218860976/scratchpad/old_harness")
    old.mkdir(parents=True, exist_ok=True)
    for f in ("own_model_eval.py", "own_model_exp.py", "own_model.py", "news.py", "status.py"):   # the last three:
        (old / f).write_text(subprocess.run(["git", "show", f"{HEAD_REF}:scripts/{f}"], cwd=ROOT, check=True,
                                            capture_output=True, text=True).stdout)
    paths = {k: OUT / f"default_{k}.npz" for k in ("old", "new")}
    for k, p in paths.items():
        if "--reuse" in sys.argv and p.exists():
            continue
        cmd = [sys.executable, __file__, "dump", str(p)] + (["--old", str(old)] if k == "old" else [])
        subprocess.run(cmd, check=True)
    a, b = (np.load(paths[k], allow_pickle=False) for k in ("old", "new"))
    res = {"ref": HEAD_REF, "old_module": str(a["module"]), "new_module": str(b["module"]),
           "control_identical": same(a["base"], b["base"]), "alt_identical": same(a["alt"], b["alt"]),
           "by_pos_season_identical": str(a["tab"]) == str(b["tab"]),
           "verdicts_identical": str(a["ver"]) == str(b["ver"]),
           "walk_seconds": round(float(b["seconds"]) / 2, 1),
           "control_equals_seasonwt_pred_exp": (same(b["base"], np.load(ROOT / ".cache/seasonwt/pred_exp.npy"))
                                                if (ROOT / ".cache/seasonwt/pred_exp.npy").exists() else None)}
    record("default_unchanged", res)
    log(res)
    return res


def control() -> dict:
    _scripts()
    import history_window as HW
    import own_model as OM
    import own_model_eval as E
    import own_model_exp as X
    W = HW.Window("wide")
    D, cols, rows = E.window_data(W)
    n_today = int((~D.is_wide).sum())
    t = time.time()
    base = E.walk_window(D, cols, lambda p: OM.FEATURES[p], W)
    secs = time.time() - t
    np.save(OUT / "pred_wide_control.npy", base)
    alt = E.walk_window(D, cols, lambda p: OM.FEATURES[p], W, ridge=alt_ridge(OM))
    np.save(OUT / "pred_wide_alt.npy", alt)
    ctl = E.by_pos_season(D, base, base, window=W)
    zero = {}
    for p, d in ctl.items():
        zero[p] = {"seasons": sorted(d["seasons"]), "all_zero": all(v["gain"] == 0 and v["se"] == 0
                                                                     for v in d["seasons"].values()),
                   "pooled_gain": d["pooled"]["gain"], "pooled_se": d["pooled"]["se"],
                   "n": {Y: v["n"] for Y, v in d["seasons"].items()}}
    six = np.load(OUT / "default_new.npz", allow_pickle=False)
    k26 = np.isin(D.season[:n_today], list(range(2021, 2027)))
    pred_parity = {"control": same(base[:n_today][k26], six["base"][k26]),
                   "alt": same(alt[:n_today][k26], six["alt"][k26]),
                   "control_today_2020_untouched": bool(np.isnan(base[:n_today][D.season[:n_today] == 2020]).all())}
    wtab = E.by_pos_season(D, base, alt, window=W)
    stab = json.loads(str(six["tab"]))
    tab_parity = {}
    for p in E.POSITIONS:
        got = json.loads(json.dumps(_clean({Y: v for Y, v in wtab[p]["seasons"].items() if Y >= 2021}),
                                    sort_keys=True))
        tab_parity[p] = got == stab[p]["seasons"]
    wv = X.wide_verdicts(D, base, alt, E.POSITIONS, W, tab=wtab)
    res = {"rows_today": n_today, "rows_wide": int(D.is_wide.sum()), "wide_control_walk_seconds": round(secs, 1),
           "control_zero": zero, "control_zero_everywhere": all(z["all_zero"] and z["pooled_gain"] == 0 and z["pooled_se"] == 0
                                                               for z in zero.values()),
           "parity_2021_26_predictions": pred_parity, "parity_2021_26_tables": tab_parity,
           "graded_rows_by_pos_season": {p: zero[p]["n"] for p in zero},
           "alt_wide_paths": {p: {"path": v["path"], "pooled_only": v["pooled_only"]} for p, v in wv.items()}}
    record("wide_control", res)
    log(json.dumps({k: v for k, v in res.items() if k not in ("control_zero", "graded_rows_by_pos_season")}))
    return res


def stale() -> dict:
    """rows_rebuilt_2020_25: fields that differ between the committed packs and today's row code, and the control
    walked on each (MAE by position, pooled and by season, on the rows both grade)."""
    _scripts()
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "seasonwt"))
    import build_rows as BR
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    fields = {}
    for y in E.REBUILT_SEASONS:
        pack = BR.load(ROOT / "data" / "training" / f"rows_{y}.json.gz")
        reb = BR.load(OUT / "rebuilt" / f"rows_{y}.json.gz")
        c = BR.compare(reb, pack, skip=set(OM.NEW_FIELDS) | {"om_fv", OM.FIELDS_VERSION_ROW})
        fields[y] = {k: c[k] for k in ("rows_mine", "rows_ref", "rows_shared", "share_equal")}
        fields[y]["differs"] = {f: {"rows": d["rows"], "of": d["of"], "share": round(d["rows"] / d["of"], 3),
                                    "by_pos": d["by_pos"]} for f, d in list(c["differs"].items())[:25]}
        log(y, fields[y]["share_equal"], list(fields[y]["differs"])[:10])
    six = np.load(OUT / "default_new.npz", allow_pickle=False)
    Dp = C.Data(E.augmented_rows(), C.opponents())
    Dr, cr, _ = E.window_data(None, "rebuilt")
    t = time.time()
    pr = E.walk(Dr, cr, lambda p: OM.FEATURES[p])
    secs = time.time() - t
    np.save(OUT / "pred_rebuilt_control.npy", pr)

    def key(D, i):
        r = D.rows[i]
        return (r["season"], r["week"], r["pos"], r.get("sleeper_id") or r.get("gsis"))
    a_by = {key(Dp, i): six["base"][i] for i in np.where(~np.isnan(six["base"]))[0]}
    mae = {}
    for pos in E.POSITIONS + ("ALL",):
        mae[pos] = {}
        for Y in list(E.TARGETS) + ["pooled"]:
            ea, eb = [], []
            for i in np.where(~np.isnan(pr))[0]:
                r = Dr.rows[i]
                if (pos != "ALL" and r["pos"] != pos) or (Y != "pooled" and r["season"] != Y):
                    continue
                k = key(Dr, i)
                if k in a_by:
                    ea.append(abs(a_by[k] - Dr.actual[i]))
                    eb.append(abs(pr[i] - Dr.actual[i]))
            if ea:
                ma, mb = float(np.mean(ea)), float(np.mean(eb))
                mae[pos][Y] = {"n": len(ea), "mae_packs": round(ma, 4), "mae_rebuilt": round(mb, 4),
                               "gain_pct": round(100 * (ma - mb) / ma, 3)}
        log(pos, mae[pos].get("pooled"))
    res = {"fields": fields, "control_mae_common_rows": mae, "rebuilt_walk_seconds": round(secs, 1),
           "note": "gain_pct + = rebuilt rows better; actual from the rebuilt row (the same stat line); pooled = "
                   "row-weighted over 2021-26 (a size statement, not an adoption test)"}
    record("rows_rebuilt_2020_25", res)
    return res


def graded() -> dict:
    """graded_rule_no_sleeper: 2021-26 under the graded rule with the Sleeper term absent, against today's."""
    _scripts()
    import calibrate as C
    import own_model_eval as E
    D = C.Data(E.augmented_rows(), C.opponents())
    six = np.load(OUT / "default_new.npz", allow_pickle=False)
    base = six["base"]
    lvl = np.fmax(np.nan_to_num(D.base), np.nan_to_num(D.recent))
    nos = D.trainable & (lvl >= 3)
    res = {}
    for pos in E.POSITIONS:
        m = np.isin(D.season, E.TARGETS) & (D.pos == pos)
        lost, gained = m & D.graded & ~nos, m & ~D.graded & nos
        res[pos] = {"graded_today": int((m & D.graded).sum()), "graded_no_sleeper": int((m & nos).sum()),
                    "lost": int(lost.sum()), "gained": int(gained.sum()),
                    "lost_by_season": {Y: int((lost & (D.season == Y)).sum()) for Y in E.TARGETS},
                    "lost_mean_actual": round(float(np.nanmean(D.actual[lost])), 2) if lost.any() else None,
                    "control_mae_today": round(float(np.nanmean(np.abs(base - D.actual)[m & D.graded])), 4),
                    "control_mae_no_sleeper": round(float(np.nanmean(np.abs(base - D.actual)[m & nos & D.graded])), 4)}
        log(pos, res[pos])
    record("graded_rule_no_sleeper", {"by_position": res, "rule": "trainable & max(base, recent) >= 3 (today: "
                                      "max(sleeper, base, recent) >= 3); rows outside today's graded set have no "
                                      "walked prediction, so 'gained' would need a new walk (0 here by construction)"})
    return res


def main():
    cmd = sys.argv[1]
    if cmd == "dump":
        old = sys.argv[sys.argv.index("--old") + 1] if "--old" in sys.argv else None
        dump(sys.argv[2], old)
    else:
        {"default": default, "control": control, "stale": stale, "graded": graded}[cmd]()


if __name__ == "__main__":
    main()
