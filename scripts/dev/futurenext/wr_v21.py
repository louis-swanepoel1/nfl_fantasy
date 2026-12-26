"""WR week +1 values on own_model FIELDS_VERSION 21 for the confirmation next_week_only_wr_v21
(reports/registry/next_week_wr_on_20261226.jsonl; report reports/next_week_wr_on.md). Offline; numpy, LightGBM.
Scores NOTHING against actual points: it only makes the values the scorer reads.

The stored frame values (.cache/futuremodel/fm_WR_*.json) were made on a version-19 tree (= version 20 at WR).
Version 21 (rule 1's carry-over inside a WR's season target share, reports/wr_carry_on.md) changed two WR matrix
columns, `vol` and `vacated`, and the champion's own number; every other column of the WR matrix store is identical
(`check`: version 20 arm and the version-19 tree against the version-21 arm, column by column). Both are champion
("legacy") columns, and review.regame takes every champion column of a next-week row from week w0's MATRIX row, so
the week +1 frame needs no new row build:

    code + matrices   V21_TREE: the scratch arm WRC21 of reports/wr_carry_on.md (own_model FIELDS_VERSION 21, its own
                      .cache/blend/mat), whose stores are byte-identical to blend-train 79b266bf (`check`)
    next-week rows    the version-19 tree's .cache/champcheck/later/next_<s>_<w>.json.gz: store columns and week +1's
                      game, shown version-free at WR; their champion columns are overwritten by regame
    kept columns      `gap0` (week w0's store value of the champion columns blend_live.ROW_KEEP reads that the matrix
                      row lacks) is RE-MADE here from the version-21 arm's store (fs_live.stored_week), never read
                      from the version-19 file; the week +2..+5 rows of those files are emptied (test A never reads
                      them), so only h = 1, the neutral game and his own row are made
    own_model's own   re-made on version 21 (`own`): research_later_weeks.build and the mean fit of
                      scripts/dev/rosstack/mean_frame.py, both run unchanged in the arm, written to
                      .cache/futurenext/v21/own/ (the control's 0.30 share in weeks +2..+5 reads them)

It runs scripts/dev/futuremodel/frame.py's `score` unchanged, with its paths pointed as above.
Output: .cache/futurenext/v21/fm_WR_<season>.json (same keys as the frame's; `old` is the VERSION-19/20 number, kept
only to show how far version 21 moved it; the scorer reads N / neu / L_* for the version-21 control).

    python scripts/dev/futurenext/wr_v21.py check             # arm proof + column checks (no model run)
    python scripts/dev/futurenext/wr_v21.py own               # own_model's own later-week numbers, version 21
    python scripts/dev/futurenext/wr_v21.py score 2021,2022,2023
    python scripts/dev/futurenext/wr_v21.py moves             # how far version 21 moved the stored values
    WR_SELFTEST=1 V21_TREE=<version-20 arm> python scripts/dev/futurenext/wr_v21.py score 2021   # the path's self-test:
                      the same code in the version-20 arm must reproduce the stored values (then `moves`)
"""
import gzip
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
V19 = Path(os.environ.get("V19_TREE", "/home/user/nfl_fantasy/.claude/worktrees/basecheap"))
ARMS = Path(os.environ.get("WR_ARMS", "/tmp/claude-0/s/411218860976/scratchpad/wrcarry_on/arms"))
V21 = Path(os.environ.get("V21_TREE", str(ARMS / "WRC21")))
V20 = Path(os.environ.get("V20_TREE", str(ARMS / "OFF20")))
os.environ["BLEND_TREE"] = str(V21)
sys.path.insert(0, str(HERE.parents[1] / "futuremodel"))
import frame as FR  # noqa: E402
import numpy as np  # noqa: E402

SELFTEST = os.environ.get("WR_SELFTEST") == "1"     # the same path in the version-20 arm: must reproduce the stored values
VERSION = 20 if SELFTEST else 21
OUT = ROOT / ".cache" / "futurenext" / ("v21/selftest_v20" if SELFTEST else "v21")
OWN = OUT / "own"
STORED = ROOT / ".cache" / "futuremodel"
ROWS_NAME, MEAN_NAME = "research_later_weeks_rows.json.gz", "research_ros_stack_mean.json.gz"
BLEND_TRAIN = "origin/blend-train"
POS = "WR"


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _put(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    FR._put(path, obj)


# ------------------------------------------------------------------------------------------------ check
def mat_diff(a_path, b_path):
    """Every column of two WR matrix stores that differs on the rows both hold (keyed season, week, player)."""
    a, b = np.load(a_path, allow_pickle=True), np.load(b_path, allow_pickle=True)
    ka = {k: i for i, k in enumerate(zip(a["season"].tolist(), a["week"].tolist(), a["pid"].tolist()))}
    kb = {k: i for i, k in enumerate(zip(b["season"].tolist(), b["week"].tolist(), b["pid"].tolist()))}
    both = sorted(set(ka) & set(kb))
    ia, ib = np.array([ka[k] for k in both]), np.array([kb[k] for k in both])
    out = {"rows": [len(ka), len(kb), len(both)], "same_cols": list(a["cols"]) == list(b["cols"]),
           "same_legacy": list(a["legacy"]) == list(b["legacy"]), "store_cols": int(a["X"].shape[1]),
           "legacy_cols": int(a["L"].shape[1]), "differs": [], "numbers_differ": {}}
    for key, names, grp in (("X", a["cols"], a["groups"]), ("L", a["legacy"], None)):
        x, y = a[key][ia], b[key][ib]
        d = ~((x == y) | (np.isnan(x) & np.isnan(y)))
        for j in np.where(d.any(0))[0]:
            dd = d[:, j]
            out["differs"].append({"array": key, "col": str(names[j]), "group": str(grp[j]) if grp is not None else "legacy",
                                   "champion_col": str(names[j]) in set(map(str, a["legacy"])), "rows": int(dd.sum()),
                                   "max_abs": float(np.abs(np.nan_to_num(x[dd, j]) - np.nan_to_num(y[dd, j])).max())})
    for key in ("parts", "flags", "champ", "champ_4w", "bm_champ", "matrix", "sleeper", "y", "played"):
        x, y = a[key][ia], b[key][ib]
        d = ~((x == y) | (np.isnan(x) & np.isnan(y)))
        out["numbers_differ"][key] = int(d.any(1).sum() if d.ndim > 1 else d.sum())
    return out


def check():
    """The arm is the shipped version 21; which columns version 21 changed at WR; what a next-week row carries."""
    import own_model
    import blend_live as BL
    import fs_live as L
    import train_blend as TB
    assert own_model.FIELDS_VERSION == 21, own_model.FIELDS_VERSION
    res = {"fields_version": own_model.FIELDS_VERSION, "arm": str(V21),
           "blend_train": subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", BLEND_TRAIN]).decode().strip()}
    pairs = [("wf/WR.json.gz", V21 / ".cache/blend/wf/WR.json.gz"), ("bakeoff/champ.json.gz", V21 / ".cache/bakeoff/champ.json.gz")]
    pairs += [(f"fstore/bm_{y}.jsonl.gz", V21 / f".cache/fstore/bm_{y}.jsonl.gz") for y in range(2020, 2027)]
    pairs += [(f"models/blend_WR/{n}.json", V21 / f"data/models/blend_WR/{n}.json") for n in ("export", "champ", "L2", "M1", "R3m")]
    proof = {}
    for ref, loc in pairs:
        a = _sha(subprocess.check_output(["git", "-C", str(ROOT), "show", f"{BLEND_TRAIN}:{ref}"]))
        b = _sha(loc.read_bytes())
        proof[ref] = {"blend_train": a[:16], "arm": b[:16], "same": a == b}
    res["proof"], res["proof_ok"] = proof, all(v["same"] for v in proof.values())
    # code the frame runs: the arm's against this worktree's
    code = {}
    for f in ("own_model.py", "blend_live.py", "blend_model.py", "train_blend.py", "fs_live.py", "fs_build.py",
              "features.py", "matrix.py", "model.py", "later_weeks.py", "research_later_weeks.py", "own_model_eval.py",
              "dev/bakeoff/review.py", "dev/rosstack/mean_frame.py"):
        a, b = V21 / "scripts" / f, ROOT / "scripts" / f
        code[f] = a.exists() and b.exists() and a.read_bytes() == b.read_bytes()
    res["code_same_as_worktree"] = code
    m = "mat_WR.npz"
    res["mat_v20_vs_v21"] = mat_diff(V20 / ".cache/blend/mat" / m, V21 / ".cache/blend/mat" / m)
    res["mat_v19_vs_v21"] = mat_diff(V19 / ".cache/blend/mat" / m, V21 / ".cache/blend/mat" / m)
    # the feature store's files, by group: version 19 tree and version 20 arm against the version 21 arm
    fs = {}
    for name, tree in (("v19", V19), ("v20", V20)):
        d = {}
        for f in sorted((V21 / ".cache/fstore").iterdir()):
            g = f.name.split(".")[0]
            g = "_".join(x for x in g.split("_") if not x.isdigit())
            o = tree / ".cache/fstore" / f.name
            same = o.exists() and _sha(o.read_bytes()) == _sha(f.read_bytes())
            d.setdefault(g, [0, 0])[0 if same else 1] += 1
        fs[name] = {g: {"same": v[0], "differ": v[1]} for g, v in d.items()}
    res["fstore_files_vs_v21"] = fs
    # what a next-week row carries
    reg = L.registry()
    champ = sorted({n for f in reg.by(table="pw") if "champ" in (f.sources or ()) for n in f.names})
    M = TB.Inputs(POS, FR.MAT).M
    legacy = set(map(str, M.legacy))
    gap_cols = [c for c in BL.ROW_KEEP if c in champ and c not in legacy]
    nx = FR._gz(V19 / ".cache/champcheck/later/next_2026_8.json.gz")["rows"][POS]
    keys = set().union(*(set(r) for r in nx))
    exp = json.loads((V21 / "data/models/blend_WR/export.json").read_text())
    want = set(exp.get("columns") or [])
    left = sorted((set(champ) & keys) - legacy)
    res["next_row"] = {"keys": len(keys), "champion_cols_registry": len(champ), "matrix_legacy": len(legacy),
                       "row_keep_gap_cols": gap_cols,
                       "champion_keys_not_overwritten_by_regame": left,
                       "of_those_read_by_the_export": sorted(set(left) & want),
                       "of_those_in_ROW_KEEP": sorted(set(left) & set(BL.ROW_KEEP)),
                       "legacy_keys_in_next_row": len(legacy & keys),
                       "export_columns": len(want), "export_cols_not_in_row_or_legacy": sorted(want - keys - legacy)[:40]}
    _put(OUT / "check.json", res)
    print(json.dumps({k: v for k, v in res.items() if k not in ("proof", "mat_v19_vs_v21", "mat_v20_vs_v21")}, indent=1))
    for k in ("mat_v20_vs_v21", "mat_v19_vs_v21"):
        print(k, json.dumps(res[k]))


# ------------------------------------------------------------------------------------------------ own
def own():
    """own_model's own [level, next week, neutral], median and mean, on version 21: research_later_weeks.build run
    unchanged in the arm with scripts/dev/rosstack/mean_frame.py's wrappers (the ridge mean beside each median fit).
    One build serves both files. All three positions are built (the frame's average outdoor week reads them all)."""
    import own_model
    assert own_model.FIELDS_VERSION == 21, own_model.FIELDS_VERSION
    import research_later_weeks as RL
    assert Path(RL.__file__).resolve().parent == (V21 / "scripts").resolve(), RL.__file__
    calls, mean_model = {}, {}
    orig, orig_fit = RL.predict_rows, RL.fit_models

    def fit_both(D, cols, s, w0, pos):
        fm = orig_fit(D, cols, s, w0, pos)
        train = (D.season < s) | ((D.season == s) & (D.week < w0))
        mean_model.clear()
        for kind in ("full", "rest"):
            m = fm[kind]
            if m is None:
                continue
            tr = train & fm["have"] if kind == "full" and fm["have"] is not None else train
            mean_model[id(m)] = RL.E.fit_np(D, cols, tr, pos, s, m["names"], RL.OM.RIDGE.get(pos, 1.0), False)
        return fm

    def both(D, m, X, rows_i, pos):
        served = orig(D, m, X, rows_i, pos)
        mean = orig(D, mean_model[id(m)], X, rows_i, pos)
        calls[int(rows_i[0])] = (served.tolist(), mean.tolist())
        return served
    RL.fit_models, RL.predict_rows = fit_both, both
    rs = RL.build()
    out = {}
    for r in rs:
        if str(r["i0"]) in out:
            continue
        served, mean = calls[r["i0"]]
        assert abs(served[0] - r["L"]) < 1e-9 and abs(served[-1] - r["neutral"]) < 1e-9
        n_mean = None
        if r["N"] is not None:
            assert abs(served[1] - r["N"]) < 1e-9
            n_mean = mean[1]
        out[str(r["i0"])] = [mean[0], n_mean, mean[-1], r["L"]]
    OWN.mkdir(parents=True, exist_ok=True)
    _put(OWN / ROWS_NAME, [dict(r, own=[r["L"], r["N"], r["neutral"]]) for r in rs])
    _put(OWN / MEAN_NAME, out)
    print(len(rs), "rows;", len(out), "origins; written to", OWN, flush=True)


def own_values_v21():
    """frame.own_values on the version-21 files: {"s|w0|pid": {"med": [L, N, neutral], "mean": [...]}}."""
    rs, om = FR._gz(OWN / ROWS_NAME), FR._gz(OWN / MEAN_NAME)
    out = {}
    for r in rs:
        k = f"{r['s']}|{r['w0']}|{r['key']}"
        if k not in out and str(r["i0"]) in om:
            o = om[str(r["i0"])]
            out[k] = {"med": list(r["own"][:3]), "mean": [o[0], o[1], o[2]]}
    return out


# ------------------------------------------------------------------------------------------------ score
def score(seasons):
    import own_model
    import blend_live as BL
    import fs_live as L
    import train_blend as TB
    assert own_model.FIELDS_VERSION == VERSION, own_model.FIELDS_VERSION
    FR.OLD = V19 / ".cache" / "blend_recheck"
    FR.NEXT = V19 / ".cache" / "champcheck" / "later"
    FR.ROWS = ROOT / ".cache" / "futuremodel" / "rows"
    FR.OUT = OUT
    reg = L.registry()
    champ = {n for f in reg.by(table="pw") if "champ" in (f.sources or ()) for n in f.names}
    legacy = set(map(str, TB.Inputs(POS, FR.MAT).M.legacy))
    gap_cols = [c for c in BL.ROW_KEEP if c in champ and c not in legacy]
    read = L.FS.read_table
    memo = {}

    def read_once(tb, season, *a, **k):         # one season's table is read once, not once a week
        key = (tb, season, a, tuple(sorted(k.items())))
        if key not in memo:
            memo.clear()
            memo[key] = read(tb, season, *a, **k)
        return memo[key]
    L.FS.read_table = read_once
    gz = FR._gz
    log = {}

    def gz_v21(path):
        d = gz(path)
        if isinstance(d, dict) and "gap0" in d and "h" in d:
            d["h"] = {}                         # the week +2..+5 rows are version 19: never scored here
            s, w0 = d["meta"]["season"], d["meta"]["w0"]
            sw = L.stored_week(s, w0, tables=("pw",))["pw"]         # the version-21 arm's store
            new = {}
            for j, r in enumerate(sw["rows"]):
                if r.get("pos") == POS and gap_cols:
                    new[r["pid"]] = {c: sw["cols"][c][j] for c in gap_cols if c in sw["cols"]}
            old = d["gap0"].get(POS) or {}
            dif = sum(1 for p in set(old) | set(new) for c in gap_cols
                      if not L._num_eq((old.get(p) or {}).get(c), (new.get(p) or {}).get(c)))
            log[f"{s}|{w0}"] = {"players_v19": len(old), "players_v21": len(new), "values_differ": dif}
            d["gap0"] = {POS: new}
        return d
    FR._gz = gz_v21
    if SELFTEST:                                # version 20 = version 19 at WR: the stored own numbers
        tree, FR.TREE = FR.TREE, V19
        own_v = FR.own_values()
        FR.TREE = tree
    else:
        own_v = own_values_v21()
    FR.own_values = lambda: own_v
    FR.score(POS, seasons)
    _put(OUT / f"gap0_{seasons[0]}.json", {"cols": gap_cols, "origins": log})


# ------------------------------------------------------------------------------------------------ moves
def _stat(d):
    d = np.abs(np.array(d, float))
    return None if not len(d) else {"n": int(len(d)), "mean_abs": round(float(d.mean()), 4), "p90_abs": round(float(np.quantile(d, 0.9)), 4),
                                    "max_abs": round(float(d.max()), 4), "share_0.05+": round(float((d >= 0.05).mean()), 4),
                                    "share_0.5+": round(float((d >= 0.5).mean()), 4)}


def moves():
    """Version 21 against the stored (version 19/20) values, value against value; no actual points are read."""
    res = {"seasons": {}, "missing": [], "extra": []}
    allm = {k: [] for k in ("N_med", "N_mean", "neu_med", "P1_med", "P1_mean", "L_this_med", "own_L_med", "own_N_med",
                            "own_neu_med", "own_N_mean", "switch_P1_minus_N_v21", "switch_P1_minus_N_stored")}
    for s in FR.SEASONS:
        a = json.loads((STORED / f"fm_{POS}_{s}.json").read_text())["vals"]
        f = OUT / f"fm_{POS}_{s}.json"
        if not f.exists():
            res["seasons"][s] = "MISSING FILE"
            continue
        fb = json.loads(f.read_text())
        b = fb["vals"]
        m = {k: [] for k in allm}
        res["missing"] += sorted(set(a) - set(b))
        res["extra"] += sorted(set(b) - set(a))
        pres = {k: [0, 0, 0] for k in ("N", "neu", "P1", "own", "L_this", "L_later", "this0", "NT")}   # stored, v21, lost
        for k in sorted(set(a) & set(b)):
            x, y = a[k], b[k]
            for nm, gx, gy in (("N", x["N"], y["N"]), ("neu", x["neu"], y["neu"]), ("P1", x["P"].get("1"), y["P"].get("1")),
                               ("own", x["own"], y["own"]), ("L_this", x["L_this"], y["L_this"]),
                               ("L_later", x["L_later"], y["L_later"]), ("this0", x["this0"], y["this0"]), ("NT", x["NT"], y["NT"])):
                pres[nm][0] += gx is not None
                pres[nm][1] += gy is not None
                pres[nm][2] += gx is not None and gy is None
            if x["N"] and y["N"]:
                m["N_med"].append(y["N"][0] - x["N"][0])
                m["N_mean"].append(y["N"][1] - x["N"][1])
            m["neu_med"].append(y["neu"][0] - x["neu"][0])
            p, q = x["P"].get("1"), y["P"].get("1")
            if p and q:
                m["P1_med"].append(q[0] - p[0])
                m["P1_mean"].append(q[1] - p[1])
            if x["L_this"] and y["L_this"] and x["L_this"][0] is not None and y["L_this"][0] is not None:
                m["L_this_med"].append(y["L_this"][0] - x["L_this"][0])
            if x["own"] and y["own"]:
                for nm, i in (("own_L_med", 0), ("own_N_med", 1), ("own_neu_med", 2)):
                    if x["own"]["med"][i] is not None and y["own"]["med"][i] is not None:
                        m[nm].append(y["own"]["med"][i] - x["own"]["med"][i])
                if x["own"]["mean"][1] is not None and y["own"]["mean"][1] is not None:
                    m["own_N_mean"].append(y["own"]["mean"][1] - x["own"]["mean"][1])
            if q and y["N"]:
                m["switch_P1_minus_N_v21"].append(q[0] - y["N"][0])
            if p and x["N"]:
                m["switch_P1_minus_N_stored"].append(p[0] - x["N"][0])
        ws = [v for k, v in fb["info"].items() if k.isdigit()]
        res["seasons"][s] = {"entries_stored": len(a), "entries_v21": len(b), "present_stored_v21_lost": pres,
                             "origins": len(ws), "warnings": sorted({w for i in ws for w in i["warnings"]})[:5],
                             "recipes_P1": sorted({r for i in ws for r in i["x"]["1"].get("recipe", [])}),
                             "moves": {k: _stat(v) for k, v in m.items()}}
        for k in m:
            allm[k] += m[k]
    res["pooled"] = {k: _stat(v) for k, v in allm.items()}
    res["missing_n"], res["extra_n"] = len(res["missing"]), len(res["extra"])
    _put(OUT / "moves.json", res)
    print(json.dumps(res["pooled"], indent=1))
    for s, v in res["seasons"].items():
        print(s, json.dumps(v if isinstance(v, str) else {k: v[k] for k in ("entries_stored", "entries_v21", "present_stored_v21_lost", "warnings", "recipes_P1")}))
    print("missing", res["missing_n"], res["missing"][:20], "extra", res["extra_n"], res["extra"][:20])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "check":
        check()
    elif cmd == "own":
        own()
    elif cmd == "score":
        score(tuple(int(x) for x in sys.argv[2].split(",")))
    else:
        moves()
