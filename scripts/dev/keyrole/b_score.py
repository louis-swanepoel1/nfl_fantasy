"""Key role, group B: feature columns, Base walks and the registered score (research only; numpy).

    python3 scripts/dev/keyrole/b_score.py counts            # row counts into families_B.json (no score)
    python3 scripts/dev/keyrole/b_score.py cols TAG          # b_side_<TAG>_* -> per-variant feature columns
    python3 scripts/dev/keyrole/b_score.py walk TAG          # Base refitted each week under each variant, 3 at a time
    python3 scripts/dev/keyrole/b_score.py score [--record]  # nested pick, cells, verdicts (every TAG walked so far)
    python3 scripts/dev/keyrole/b_score.py joint TAG [--record]

A variant row = the stored training row with every field b_rows.py saw move shifted by (variant - reference); its
Base inputs are read by own_model.clean_row / own_model.value as always. week_rows writes the om_* fields too, so an
om_* input a value moves (the healthy-game cuts do, through own_model's healthy usage) is shifted the same way; the
few rows whose p_play moved are counted in the stats (`reads_om`). Base is then refitted each week
on earlier weeks (own_model_eval.walk, Stage 11's machinery) and scored against the control walk on identical rows.
"""
from __future__ import annotations

import gzip
import json
import multiprocessing as mp
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "stage11"))
import a_common as A  # noqa: E402

os.environ["STAGE11_OUT"] = str(A.OUT / "s11")
import numpy as np  # noqa: E402
import own_model as OM  # noqa: E402
import pairwise  # noqa: E402
import run as S  # noqa: E402

GRID = json.loads((HERE.parent / "grid_B.json").read_text())
FAMS = {"LEN": "model.SHARE_WEIGHTS.length", "SHAPE": "model.SHARE_WEIGHTS.shape", "FLOOR": "model.HEALTHY_FLOOR",
        "REL": "model.HEALTHY_REL", "PREV": "model.PREV_SEASON_FACTOR", "TEAMW": "model.TEAM_WINDOW",
        "ALLW": "matrix.ALLOWED_WINDOW", "ALLK": "matrix.ALLOWED_K", "CAP": "rule1.MATCHUP_CAP"}
POS3 = ("RB", "WR", "TE")
TOPN = {"RB": 24, "WR": 36, "TE": 12}
BANDS = {"weeks 1-6": (1, 6), "weeks 7-12": (7, 12), "weeks 13-18": (13, 18)}
DIR = A.OUT / "b"
BOUND = {"PREV": 0.0, "TEAMW": 1, "CAP": 0.0}     # natural bounds (nothing lies beyond): not a grid edge to extend
FEATS = sorted({n for p in POS3 for n in OM.FEATURES[p]})     # om_* too: the healthy-game cuts move them
OM_READS = ("status", "practice", "implied", "p_play", "p_play_roles", "opp_qb", "qb_own", "played", "pos", "team")
SOUND = "a measured setting of an input the Base model already reads"
_R = None


def vname(fam, v):
    return f"{fam}={v:g}"


def fn(name):
    return name.replace("=", "_").replace(".", "p")


def _index(rows):
    by = {}
    for i, r in enumerate(rows):
        if r["pos"] not in POS3:
            continue
        s, w = r["season"], r["week"]
        if r.get("gsis"):
            by[(s, w, r["gsis"])] = i
        if r.get("sleeper_id"):
            by.setdefault((s, w, "sid:" + str(r["sleeper_id"])), i)
        by.setdefault((s, w, r.get("name"), r.get("team")), i)
    return by


def cols_job(arg):
    tag, s = arg
    R = _R
    rows = R.D.rows
    got = json.loads(gzip.decompress((A.OUT / f"b_side_{tag}_{s}.json.gz").read_bytes()))
    stats = {}
    for name, side in got["variants"].items():
        idx, vals, st = [], [], {"entries": len(side), "joined": 0, "fields": {}, "reads_om": {}}
        for key, e in side.items():
            ss, w, g = key.split("|")
            sid, nm, team, _ = e["meta"]
            i = _IDX.get((int(ss), int(w), g))
            if i is None and sid:
                i = _IDX.get((int(ss), int(w), "sid:" + str(sid)))
            if i is None:
                i = _IDX.get((int(ss), int(w), nm, team))
            if i is None:
                continue
            st["joined"] += 1
            b = dict(rows[i])
            for f, d in e["d"].items():
                st["fields"][f] = st["fields"].get(f, 0) + 1
                if f in OM_READS:
                    st["reads_om"][f] = st["reads_om"].get(f, 0) + 1
                if isinstance(d, list):
                    b[f] = d[1]
                elif isinstance(b.get(f), (int, float)) and not isinstance(b.get(f), bool):
                    b[f] = b[f] + d
            cb = OM.clean_row(b)
            idx.append(i)
            vals.append([OM.value(cb, n) for n in FEATS])
        np.savez(DIR / f"cols_{fn(name)}_{s}.npz", idx=np.array(idx, int), vals=np.array(vals, float).reshape(len(idx), len(FEATS)))
        st["rows_gone"] = got["stats"][name]["rows_gone"]
        stats[name] = st
    print("cols", tag, s, flush=True)
    return s, stats


def load_ctx():
    global _R, _IDX
    _R = S._R = S.Ctx()
    _IDX = _index(_R.D.rows)
    DIR.mkdir(parents=True, exist_ok=True)
    return _R


def cols(tag):
    load_ctx()
    seasons = sorted(int(p.name.split("_")[-1].split(".")[0]) for p in A.OUT.glob(f"b_side_{tag}_2*.json.gz"))
    tot = {}
    with mp.get_context("fork").Pool(int(os.environ.get("PROCS", "3"))) as pool:
        for s, stats in pool.imap_unordered(cols_job, [(tag, s) for s in seasons]):
            for n, st in stats.items():
                t = tot.setdefault(n, {"entries": 0, "joined": 0, "rows_gone": 0, "fields": {}, "reads_om": {}})
                for k in ("entries", "joined", "rows_gone"):
                    t[k] += st[k]
                for k in ("fields", "reads_om"):
                    for f, c in st[k].items():
                        t[k][f] = t[k].get(f, 0) + c
    A.save(f"b_cols_{tag}.json", tot)
    for n, t in tot.items():
        print(n, t["entries"], t["joined"], "gone", t["rows_gone"], "reads_om", t["reads_om"],
              sorted(t["fields"].items(), key=lambda x: -x[1])[:6])


def overrides(R, name):
    ov = {n: R.cols.col(n).copy() for n in FEATS}
    for p in sorted(DIR.glob(f"cols_{fn(name)}_2*.npz")):
        z = np.load(p)
        if len(z["idx"]):
            for j, n in enumerate(FEATS):
                ov[n][z["idx"]] = z["vals"][:, j]
    return ov


def walk_one(name):
    R = _R
    ov = overrides(R, name)
    moved = {}
    for p in POS3:
        m = R.D.pos == p
        moved[p] = sorted(n for n in FEATS if n in OM.FEATURES[p] and not np.array_equal(
            np.nan_to_num(ov[n][m], nan=-9e9), np.nan_to_num(R.cols.col(n)[m], nan=-9e9)))
    c = S.E.Cols.__new__(S.E.Cols)
    c.D, c.clean, c.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
    c.cache.update(ov)
    pos = tuple(p for p in POS3 if moved[p])
    pred = np.load(S.OUT / "base.npy").copy()
    if pos:
        got = S.E.walk(R.D, c, lambda p: OM.FEATURES[p], positions=pos)
        k = np.isin(R.D.pos, pos) & ~np.isnan(got)
        pred[k] = got[k]
    np.save(DIR / f"pred_{fn(name)}.npy", pred)
    (DIR / f"moved_{fn(name)}.json").write_text(json.dumps(moved))
    print("walked", name, {p: len(v) for p, v in moved.items()}, flush=True)
    return name


def walk(tag):
    R = load_ctx()
    for n in FEATS:
        R.cols.col(n)
    for p in POS3:
        for n in OM.FEATURES[p]:
            R.cols.col(n)
    names = [n for n in json.loads((A.OUT / f"b_side_{tag}_variants.json").read_text()) if not (DIR / f"pred_{fn(n)}.npy").exists()]
    print("walks:", names, flush=True)
    with mp.get_context("fork").Pool(int(os.environ.get("PROCS", "3"))) as pool:
        for _ in pool.imap_unordered(walk_one, names):
            pass


def pick_right(D, base, pred, positions, rows_mask):
    """Close-pair pick-right change on the control's top N of each position each week (pairs with both control
    numbers within 3 points; an equal pair = half), paired per pair, clustered by week."""
    d, cl, per, bypos = [], [], {}, {}
    for pos in positions:
        m = D.graded & (D.pos == pos) & ~np.isnan(base) & ~np.isnan(pred) & rows_mask
        pc = pv = pn = 0
        for s in A.SEASONS:
            sc = sv = sn = 0
            for w in np.unique(D.week[m & (D.season == s)]):
                idx = np.where(m & (D.season == s) & (D.week == w))[0]
                idx = idx[np.argsort(-base[idx], kind="stable")][:TOPN[pos]]
                for a in range(len(idx)):
                    for b in range(a + 1, len(idx)):
                        i, j = idx[a], idx[b]
                        if abs(base[i] - base[j]) > pairwise.CLOSE or base[i] == base[j]:
                            continue
                        h0 = pairwise.hit(base[i], base[j], D.actual[i], D.actual[j])
                        h1 = pairwise.hit(pred[i], pred[j], D.actual[i], D.actual[j])
                        h1 = 0.5 if h1 is None else h1
                        d.append(h1 - h0)
                        cl.append(s * 100 + int(w))
                        sc, sv, sn = sc + h0, sv + h1, sn + 1
            e = per.setdefault(s, {"pairs": 0, "c": 0.0, "v": 0.0})
            e["pairs"], e["c"], e["v"] = e["pairs"] + sn, e["c"] + sc, e["v"] + sv
            pc, pv, pn = pc + sc, pv + sv, pn + sn
        bypos[pos] = {"pairs": pn, "control": round(pc / pn, 4) if pn else None, "path": round(pv / pn, 4) if pn else None}
    n = len(d)
    p = A.paired(np.zeros(n), -np.array(d), np.array(cl)) if n else {"n": 0}
    hc = sum(e["c"] for e in per.values())
    hv = sum(e["v"] for e in per.values())
    return {"pairs": n, "control": round(hc / n, 4) if n else None, "path": round(hv / n, 4) if n else None,
            "change": p.get("gain"), "se": p.get("se"), "z": p.get("z"), "by_pos": bypos,
            "seasons": {s: {"pairs": e["pairs"], "control": round(e["c"] / e["pairs"], 4) if e["pairs"] else None,
                            "path": round(e["v"] / e["pairs"], 4) if e["pairs"] else None} for s, e in per.items()}}


def topmask(D, base):
    top = np.zeros(D.n, bool)
    ok = D.graded & ~np.isnan(base)
    for pos in POS3:
        for s in A.SEASONS:
            ms = ok & (D.pos == pos) & (D.season == s)
            for w in np.unique(D.week[ms]):
                idx = np.where(ms & (D.week == w))[0]
                top[idx[np.argsort(-base[idx], kind="stable")][:TOPN[pos]]] = True
    return top


def slim(x):
    return {k: v for k, v in x.items() if k != "curve_seasons"}


def score(record=False):
    R = load_ctx()
    D, base = R.D, np.load(S.OUT / "base.npy")
    top = topmask(D, base)
    res = {}
    for fam, idea in FAMS.items():
        g = GRID[idea]
        today, grid = g["today"], [v for v in g["grid"] if (DIR / f"pred_{fn(vname(fam, v))}.npy").exists()]
        if today not in grid:
            continue
        preds = {v: np.load(DIR / f"pred_{fn(vname(fam, v))}.npy") for v in grid}
        moved = {v: json.loads((DIR / f"moved_{fn(vname(fam, v))}.json").read_text()) for v in grid}
        out = {"idea": "key_role." + idea, "grid_walked": grid,
               "control_max_abs_diff": float(np.nanmax(np.abs(preds[today] - base))),
               "moved_inputs": {str(v): moved[v] for v in grid},
               "largest_number_move": float(max(np.nanmax(np.abs(preds[v] - base)) for v in grid))}
        assert out["control_max_abs_diff"] == 0.0, (fam, out["control_max_abs_diff"])
        m_all = D.graded & np.isin(D.pos, POS3) & np.isin(D.season, A.SEASONS) & ~np.isnan(base)
        for v in grid:
            m_all &= ~np.isnan(preds[v])
        cells = {"ALL": m_all}
        cells.update({p: m_all & (D.pos == p) for p in POS3})
        cells.update({b: m_all & (D.week >= lo) & (D.week <= hi) for b, (lo, hi) in BANDS.items()})
        cells.update({"top 24/36/12": m_all & top, "the rest": m_all & ~top})
        for cell, m in cells.items():
            loss = {v: np.abs(preds[v][m] - D.actual[m]) for v in grid}
            mv = {v: np.abs(preds[v][m] - base[m]) >= 0.05 for v in grid}

            def extra(picks, path, cell=cell, m=m):
                pr = base.copy()
                for Y, v in picks.items():
                    k = D.season == Y
                    pr[k] = preds[v][k]
                pos = (cell,) if cell in POS3 else POS3
                return {"pick_right": pick_right(D, base, pr, pos, m)}
            r = A.nested(loss, D.season[m], D.cluster[m], today, grid=grid, moved=mv, sound=SOUND,
                         extra=extra if cell in ("ALL",) + POS3 else None)
            r["rows"] = int(m.sum())
            if "pick_right" in r:
                r["pick_right_ok"] = (r["pick_right"].get("z") is None) or r["pick_right"]["z"] >= -1.0
                r["passes"] = bool(r["adopt"] and r["pick_right_ok"])
            if cell != "ALL":      # does the cell want its own value? its optimum against the pooled pick, inside the cell
                va, vo = out["ALL"]["value_2027"], r["pooled_optimum"]
                t = A.paired(loss[va], loss[vo], D.cluster[m])
                r["interaction"] = {"pooled_pick": va, "cell_optimum": vo, "gain": t.get("gain"), "z": t.get("z"),
                                    "own_value": bool(vo != va and (t.get("z") or 0) > 2.0 and r["rows"] >= 300),
                                    "note": "the cell's optimum is chosen on the same rows, so this z is biased upward"}
            out[cell] = r if cell in ("ALL",) + POS3 else slim(r)
        a = out["ALL"]
        if out["largest_number_move"] < 1e-6:
            out["outcome"] = "MOOT: no Base number moves at any grid value"
        elif a["edge_pick"] and a["value_2027"] != BOUND.get(fam):
            out["outcome"] = "EDGE PICK: extend the grid before recording"
        elif a["value_2027"] == today:
            out["outcome"] = "MEASURED-STANDS: the nested pick for 2027 is today's value"
        elif a["passes"]:
            out["outcome"] = "PASSES its own primary (DERIVED after the joint)"
        else:
            out["outcome"] = "MEASURED-STANDS: the picked value fails the bar"
        out["natural_bound_pick"] = bool(a["value_2027"] == BOUND.get(fam))
        res[fam] = out
        if record:
            A.record("key_role." + idea, "nested_pick", {k: (slim(v) if isinstance(v, dict) and "picks" in v else v) for k, v in out.items()})
    A.save("b_result.json", res)
    for fam, r in res.items():
        print(f"== {fam} {r['idea']}: {r['outcome']} | control diff {r['control_max_abs_diff']} | largest move {r['largest_number_move']:.3f}")
        for cell in ["ALL"] + list(POS3) + list(BANDS) + ["top 24/36/12", "the rest"]:
            x = r[cell]
            pr = x.get("pick_right") or {}
            it = x.get("interaction") or {}
            print(f"  {cell} n {x['rows']}: picks {list(x['picks'].values())} 2027 {x['value_2027']} | pooled {x['pooled'].get('pct')} z {x['pooled'].get('z')}"
                  f" | tgt n {x['targeted'].get('n')} z {x['targeted'].get('z')} | PR {pr.get('control')}->{pr.get('path')} z {pr.get('z')}"
                  f" | {x['verdict']} ({x['path']}) guard {x.get('guard')} | opt {x['pooled_optimum']} {x['optimum_interval_90']} plat {x['plateau_centre']}"
                  f" | own {it.get('own_value')} z {it.get('z')}")
            if cell in ("ALL",) + POS3:
                print("     curve pct:", {v: c["pct"] for v, c in x["curve"].items()})
                print("     seasons:", {Y: (d.get("pct"), d.get("z")) for Y, d in x["per_season"].items()},
                      "PR", {Y: (d["control"], d["path"]) for Y, d in (pr.get("seasons") or {}).items()})


def joint(tag, record=False):
    R = load_ctx()
    D, base = R.D, np.load(S.OUT / "base.npy")
    cfg = json.loads((A.OUT / f"b_side_{tag}_variants.json").read_text())
    pred = base.copy()
    for name in cfg:
        Y = int(name.split("_")[1])
        k = D.season == Y
        pred[k] = np.load(DIR / f"pred_{fn(name)}.npy")[k]
    m = D.graded & np.isin(D.pos, POS3) & np.isin(D.season, A.SEASONS) & ~np.isnan(base) & ~np.isnan(pred)
    la, lb = np.abs(base - D.actual), np.abs(pred - D.actual)
    out = {"settings": cfg}
    for cell, mm in [("ALL", m)] + [(p, m & (D.pos == p)) for p in POS3]:
        per = {Y: A.paired(la[mm & (D.season == Y)], lb[mm & (D.season == Y)], D.cluster[mm & (D.season == Y)]) for Y in A.SEASONS}
        t = mm & (np.abs(pred - base) >= 0.05)
        sub = A.paired(la[t], lb[t], D.cluster[t])
        v = A.P.verdict(per, subset=sub, sound=SOUND)
        pr = pick_right(D, base, pred, (cell,) if cell in POS3 else POS3, mm)
        ok = bool(v["adopt"] and (pr.get("z") is None or pr["z"] >= -1.0))
        out[cell] = {"per_season": per, "pooled": v.get("pooled"), "targeted": sub, "verdict": v.get("verdict"), "path": v.get("path"),
                     "guard": v.get("guard"), "reasons": v.get("reasons"), "pick_right": pr, "passes": ok}
        print(cell, v.get("pooled"), "tgt", sub.get("n"), sub.get("z"), v.get("verdict"), v.get("path"), v.get("guard"),
              "PR", pr["control"], pr["path"], pr["z"], "passes", ok)
        print("   seasons", {Y: (d.get("pct"), d.get("z")) for Y, d in per.items()}, {Y: (d["control"], d["path"]) for Y, d in pr["seasons"].items()})
    out["passes"] = out["ALL"]["passes"]
    A.save(f"b_joint_{tag}.json", out)
    if record:
        A.record("key_role.joint_B", "joint_nested_served", out)


def counts():
    R = load_ctx()
    D = R.D
    fam = json.loads((HERE.parent / "families_B.json").read_text())
    m = D.graded & np.isin(D.season, A.SEASONS)
    fam["rows"] = {"graded Base rows 2021-26": {p: int((m & (D.pos == p)).sum()) for p in POS3},
                   "by season": {str(s): int((m & np.isin(D.pos, POS3) & (D.season == s)).sum()) for s in A.SEASONS},
                   "training rows from 2020": int((np.isin(D.pos, POS3)).sum())}
    (HERE.parent / "families_B.json").write_text(json.dumps(fam, indent=1))
    print(fam["rows"])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "counts":
        counts()
    elif cmd == "cols":
        cols(sys.argv[2])
    elif cmd == "walk":
        walk(sys.argv[2])
    elif cmd == "joint":
        joint(sys.argv[2], "--record" in sys.argv)
    else:
        score("--record" in sys.argv)
