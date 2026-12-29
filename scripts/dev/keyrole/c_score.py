"""Key role, group C: columns, Base walks, the registered score, the group joint and the whole-switch check
(research only; numpy).

    python3 scripts/dev/keyrole/c_score.py cols TAG | walk TAG          # rule 3 variants built by c_rows.py
    python3 scripts/dev/keyrole/c_score.py score [--record]             # rule 3 constants + USAGE_HL (F1), the F4 three
    python3 scripts/dev/keyrole/c_score.py settings joint_C|joint_all|fixed|loo_A|loo_B|loo_C     # prints the c_rows joint argument
    python3 scripts/dev/keyrole/c_score.py joint TAG IDEA VARIANT WHICH [--record]

b_score.py's machinery (columns = stored + (variant - reference), Base refitted weekly, the same pick-right recipe)
with group C's grids. A joint walks Base once per test season with that season's settings on every row: the matrix
side from a c_rows.py joint build, the own_model side re-fielded in memory (own_model.py is not edited); a field both
sides move takes the own_model value plus the matrix-side shift.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import a_common as A  # noqa: E402
import b_score as BS  # noqa: E402
import numpy as np  # noqa: E402

S, OM = BS.S, BS.OM
GRID = json.loads((HERE.parent / "grid_C.json").read_text())
CDIR = A.OUT / "c"
BS.DIR = CDIR
POS3 = BS.POS3
# family -> (idea, the rows it is judged on)
FAMS = {"NOISE": ("model.NOISE_WEIGHT", POS3), "BIGPASS": ("model.BIG_PASS_GAME", POS3), "CORESH": ("model.RB_CORE_SHARE", ("RB",)),
        "RANK": ("model.RANK_RATIO", POS3), "JUMP": ("model.RB_INFLATED_JUMP", ("RB",)), "COREG": ("model.CORE_MIN_GAMES", POS3)}
SOUND = BS.SOUND
fn, vname = BS.fn, BS.vname
ONLY = os.environ.get("ONLY", "")      # re-record one family only (a corrected outcome line), not the others again


def events(R):
    D = R.D
    vac = np.array([(r.get("vacated") or 0.0) > 0 for r in D.rows], bool)
    big = np.zeros(D.n, bool)
    for p in sorted(CDIR.glob("cols_BIGPASS_999_2*.npz")):
        z = np.load(p)
        if len(z["idx"]):
            big[z["idx"]] = True
    return {"a teammate out (vacated > 0)": vac, "a 45+ pass game in his window or his team's": big}


def f1(R, idea, today, grid, preds, universe, base, top, ev, bound=()):
    """The registered primary for one F1 constant on the rows it is judged on, with its cells."""
    D = R.D
    out = {"idea": "key_role." + idea, "grid_walked": grid, "judged_on": list(universe),
           "control_max_abs_diff": float(np.nanmax(np.abs(preds[today] - base))),
           "largest_number_move": float(max(np.nanmax(np.abs(preds[v] - base)) for v in grid))}
    assert out["control_max_abs_diff"] == 0.0, (idea, out["control_max_abs_diff"])
    m_all = D.graded & np.isin(D.pos, universe) & np.isin(D.season, A.SEASONS) & ~np.isnan(base)
    for v in grid:
        m_all &= ~np.isnan(preds[v])
    cells = {"ALL": m_all}
    if len(universe) > 1:
        cells.update({p: m_all & (D.pos == p) for p in universe})
    cells.update({b: m_all & (D.week >= lo) & (D.week <= hi) for b, (lo, hi) in BS.BANDS.items()})
    cells.update({"top 24/36/12": m_all & top, "the rest": m_all & ~top})
    cells.update({k: m_all & e for k, e in ev.items()})
    for cell, m in cells.items():
        if not m.any():
            continue
        loss = {v: np.abs(preds[v][m] - D.actual[m]) for v in grid}
        mv = {v: np.abs(preds[v][m] - base[m]) >= 0.05 for v in grid}
        pr_cell = cell == "ALL" or cell in POS3

        def extra(picks, path, cell=cell, m=m):
            pr = base.copy()
            for Y, v in picks.items():
                k = D.season == Y
                pr[k] = preds[v][k]
            return {"pick_right": BS.pick_right(D, base, pr, (cell,) if cell in POS3 else universe, m)}
        r = A.nested(loss, D.season[m], D.cluster[m], today, grid=grid, moved=mv, sound=SOUND, extra=extra if pr_cell else None)
        r["rows"] = int(m.sum())
        if "pick_right" in r:
            r["pick_right_ok"] = (r["pick_right"].get("z") is None) or r["pick_right"]["z"] >= -1.0
            r["passes"] = bool(r["adopt"] and r["pick_right_ok"])
        if cell != "ALL":
            va, vo = out["ALL"]["value_2027"], r["pooled_optimum"]
            t = A.paired(loss[va], loss[vo], D.cluster[m])
            r["interaction"] = {"pooled_pick": va, "cell_optimum": vo, "gain": t.get("gain"), "z": t.get("z"),
                                "own_value": bool(vo != va and (t.get("z") or 0) > 2.0 and r["rows"] >= 300),
                                "note": "the cell's optimum is chosen on the same rows, so this z is biased upward"}
        out[cell] = r if pr_cell else BS.slim(r)
    a = out["ALL"]
    if len(universe) < 3:      # what the judged position's picks do to the other positions' numbers (teammates' roles)
        oth = D.graded & ~np.isin(D.pos, universe) & np.isin(D.pos, POS3) & np.isin(D.season, A.SEASONS) & ~np.isnan(base)
        pr = base.copy()
        for Y, v in a["picks"].items():
            pr[D.season == Y] = preds[v][D.season == Y]
        oth &= ~np.isnan(pr)
        out["other positions"] = A.paired(np.abs(base[oth] - D.actual[oth]), np.abs(pr[oth] - D.actual[oth]), D.cluster[oth])
    if out["largest_number_move"] < 1e-6:
        out["outcome"] = "MOOT: no Base number moves at any grid value"
    elif a["edge_pick"] and a["value_2027"] not in bound:
        out["outcome"] = "EDGE PICK: extend the grid before recording"
    elif a["value_2027"] == today:
        out["outcome"] = "MEASURED-STANDS: the nested pick for 2027 is today's value"
    elif a["passes"]:
        out["outcome"] = "PASSES its own primary (DERIVED after the joint)"
    else:
        out["outcome"] = "MEASURED-STANDS: the picked value fails the bar"
    out["natural_bound_pick"] = bool(a["value_2027"] in bound and a["value_2027"] != today)
    return out


def show(tag, r):
    print(f"== {tag} {r['idea']}: {r['outcome']} | control diff {r['control_max_abs_diff']} | largest move {r['largest_number_move']:.3f} | others {r.get('other positions', {}).get('pct')} z {r.get('other positions', {}).get('z')}")
    for cell, x in r.items():
        if not (isinstance(x, dict) and "picks" in x):
            continue
        pr = x.get("pick_right") or {}
        it = x.get("interaction") or {}
        print(f"  {cell} n {x['rows']}: picks {list(x['picks'].values())} 2027 {x['value_2027']} | pooled {x['pooled'].get('pct')} z {x['pooled'].get('z')}"
              f" | tgt n {x['targeted'].get('n')} z {x['targeted'].get('z')} | PR {pr.get('control')}->{pr.get('path')} ch {pr.get('change')} z {pr.get('z')}"
              f" | {x['verdict']} ({x['path']}) guard {x.get('guard')} | opt {x['pooled_optimum']} {x['optimum_interval_90']} plat {x['plateau_centre']}"
              f" | own {it.get('own_value')} z {it.get('z')}")
        if "pick_right" in x:
            print("     curve pct:", {v: c["pct"] for v, c in x["curve"].items()})
            print("     seasons:", {Y: (d.get("pct"), d.get("z")) for Y, d in x["per_season"].items()},
                  "PR", {Y: (d["control"], d["path"]) for Y, d in (pr.get("seasons") or {}).items()})


def rec(o):
    return {k: (BS.slim(v) if isinstance(v, dict) and "picks" in v else v) for k, v in o.items()}


def score(record=False):
    import c_om
    R = BS.load_ctx()
    D, base = R.D, np.load(S.OUT / "base.npy")
    top, ev = BS.topmask(D, base), events(R)
    res = {}
    for fam, (idea, universe) in FAMS.items():
        g = GRID[idea]
        today, grid = g["today"], [v for v in g["grid"] if (CDIR / f"pred_{fn(vname(fam, v))}.npy").exists()]
        if today not in grid:
            continue
        preds = {v: np.load(CDIR / f"pred_{fn(vname(fam, v))}.npy") for v in grid}
        out = f1(R, idea, today, grid, preds, universe, base, top, ev, bound=tuple(g.get("bound", ())))
        out["moved_inputs"] = {str(v): json.loads((CDIR / f"moved_{fn(vname(fam, v))}.json").read_text()) for v in grid}
        res[fam] = out
        show(fam, out)
        if record and ONLY in ("", fam):
            A.record("key_role." + idea, "nested_pick", rec(out))
    # USAGE_HL, per position
    uh = [v for v in c_om.UHL if (S.OUT / f"pred_{S.fname(f'UHL={v:g}')}.npy").exists()]
    if 6 in uh:
        preds = {v: np.load(S.OUT / f"pred_{S.fname(f'UHL={v:g}')}.npy") for v in uh}
        res["UHL"] = {"idea": "key_role.own_model.USAGE_HL", "moved_inputs": {str(v): {p: json.loads((S.OUT / f"moved_{S.fname(f'UHL={v:g}')}.json").read_text())[p]["inputs"] for p in ("RB", "TE")} for v in uh}}
        for pos in ("RB", "TE"):
            o = f1(R, "own_model.USAGE_HL", 6, uh, preds, (pos,), base, top, ev, bound=tuple(GRID["own_model.USAGE_HL"].get("bound", ())))
            del o["other positions"]
            res["UHL"][pos] = o
            show("UHL " + pos, o)
        if record and ONLY in ("", "UHL"):
            A.record("key_role.own_model.USAGE_HL", "nested_pick", {"moved_inputs": res["UHL"]["moved_inputs"], **{p: rec(res["UHL"][p]) for p in ("RB", "TE")}})
    # the F4 three: the field as an added Base input
    for kind, (idea, attr, fields, positions) in c_om.F4.items():
        g = c_om.f4_grid(kind)
        if not all((S.OUT / f"pred_{kind}_{i}.npy").exists() for i in range(len(g))):
            continue
        today = 1.0 if kind != "BRK" else GRID[idea]["today"]
        preds = {v: np.load(S.OUT / f"pred_{kind}_{i}.npy") for i, v in enumerate(g)}
        info = {str(v): json.loads((S.OUT / f"info_{kind}_{i}.json").read_text()) for i, v in enumerate(g)}
        o = {"idea": "key_role." + idea, "family": "F4: " + " + ".join(fields) + " added to the Base inputs", "columns": info,
             "grid": g, "today": today}
        earns = False
        for pos in positions:
            m = D.graded & (D.pos == pos) & np.isin(D.season, A.SEASONS) & ~np.isnan(base)
            for v in g:
                m &= ~np.isnan(preds[v])
            loss = {v: np.abs(preds[v][m] - D.actual[m]) for v in g}
            mv = {v: np.abs(preds[v][m] - preds[today][m]) >= 0.05 for v in g}
            r = A.nested(loss, D.season[m], D.cluster[m], today, grid=g, moved=mv, sound="an added input, research only")
            r["rows"] = int(m.sum())
            r["added_input_at_today_vs_base"] = A.paired(np.abs(base[m] - D.actual[m]), loss[today], D.cluster[m])
            r["largest_move_between_values"] = float(max(np.max(np.abs(preds[v][m] - preds[today][m])) for v in g))
            earns |= (r["added_input_at_today_vs_base"].get("z") or 0) >= 2.0
            o[pos] = BS.slim(r)
            print(f"== {kind} {pos} n {r['rows']}: picks {list(r['picks'].values())} 2027 {r['value_2027']} | pooled {r['pooled'].get('pct')} z {r['pooled'].get('z')}"
                  f" | added input at today's vs Base {r['added_input_at_today_vs_base'].get('pct')} z {r['added_input_at_today_vs_base'].get('z')}"
                  f" | largest move {r['largest_move_between_values']:.3f} | opt {r['pooled_optimum']} {r['optimum_interval_90']} plat {r['plateau_centre']}")
            print("     curve pct:", {v: c["pct"] for v, c in r["curve"].items()}, "cols", {k: x.get("sd") for k, x in list(info.items())[:2]})
        o["outcome"] = ("MEASURED-STANDS: nothing served reads the field; added as an input it helps at today's value (a candidate input, not a switch value)"
                        if earns else "MOOT: nothing served reads the field, and added to the Base inputs it earns no place at any grid value")
        res[kind] = o
        print("  ", o["outcome"])
        if record and ONLY in ("", kind):
            A.record("key_role." + idea, "nested_pick", o)
    if record and not ONLY:
        why = ("NOT RUN. The verdict seasons are 2021-26 at RB, WR and TE (owner, 26 Dec 2026: 'QB, K, DEF only (Recommended)'); this pooled-only "
               "diagnostic would need matrix.week_rows re-run on the 2013-20 universe under every grid value (rule 3 reads each player's game-by-game "
               "role window, which .cache/longhist rows do not hold) and, for the own_model constants, om_* fields re-made on rows the Stage 11 store "
               "does not have before 2020. No verdict reads it.")
        for idea in [i for i, _ in FAMS.values()] + ["model.BIG_FAVOURITE", "own_model.USAGE_HL", "own_model.LEVEL_PPO_PRIOR", "own_model.LEVEL_TOP", "own_model.BRK_K"]:
            A.record("key_role." + idea, "pooled_with_2013_20", {"outcome": "NOT RUN", "reason": why})
    A.save("c_result.json", res)


# ---------------------------------------------------------------------------------------------------------------
# joints
def passers():
    """Per group: the F1 constants whose own primary passed with a new value -> ({season: value}, the 2027 value)."""
    out = {"A": {}, "B": {}, "C": {}}
    a = json.loads((A.OUT / "a_walk_result.json").read_text())
    for fam, pos, name in (("KALR", "RB", "own_model.KAL_RATIOS"), ("TFORM", "WR", "own_model.TREND.form")):
        x = a[fam][pos]
        if x.get("passes") and x["value_2027"] != x["today"]:
            out["A"][name] = ({int(Y): v for Y, v in x["picks"].items()}, x["value_2027"])
    b = json.loads((A.OUT / "b_result.json").read_text())
    for fam, idea in BS.FAMS.items():
        if fam in b and b[fam]["outcome"].startswith("PASSES"):
            x = b[fam]["ALL"]
            out["B"][idea] = ({int(Y): v for Y, v in x["picks"].items()}, x["value_2027"])
    c = json.loads((A.OUT / "c_result.json").read_text())
    for fam, (idea, _u) in FAMS.items():
        if fam in c and c[fam]["outcome"].startswith("PASSES"):
            x = c[fam]["ALL"]
            out["C"][idea] = ({int(Y): v for Y, v in x["picks"].items()}, x["value_2027"])
    for pos in ("RB", "TE"):
        x = c.get("UHL", {}).get(pos)
        if x and x["outcome"].startswith("PASSES"):
            out["C"]["own_model.USAGE_HL." + pos] = ({int(Y): v for Y, v in x["ALL"]["picks"].items()}, x["ALL"]["value_2027"])
    return out


WHICH = {"joint_C": ("C",), "joint_all": ("A", "B", "C"), "fixed": ("A", "B", "C"), "loo_A": ("B", "C"), "loo_B": ("A", "C"), "loo_C": ("A", "B")}


def settings(which):
    """{season: {constant: value}} for the groups in play (nested picks; 'fixed' = the 2027 values every season)."""
    ps = passers()
    return {Y: {n: (v27 if which == "fixed" else picks[Y]) for g in WHICH[which] for n, (picks, v27) in ps[g].items()} for Y in A.SEASONS}


def om_settings(st):
    import a_walk
    out = {}
    if "own_model.KAL_RATIOS" in st:
        out["kalman"] = a_walk._kal(st["own_model.KAL_RATIOS"])
    if "own_model.TREND.form" in st:
        out["TREND"] = {**OM.TREND, "form": st["own_model.TREND.form"]}
    hl = {p: st["own_model.USAGE_HL." + p] for p in ("RB", "TE") if "own_model.USAGE_HL." + p in st}
    if hl:
        out["USAGE_HL"] = {**OM.USAGE_HL, **hl}
    return out


_J = {}


def joint_one(Y):
    R, st = BS._R, _J["settings"][Y]
    ov = BS.overrides(R, f"JOINT_{Y}") if _J["matrix"] else {}
    oms = om_settings(st)
    if oms:
        for n, col in S.refields(R, oms).items():
            ov[n] = col + (ov[n] - R.cols.col(n)) if n in ov else col
    c = S.E.Cols.__new__(S.E.Cols)
    c.D, c.clean, c.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
    c.cache.update(ov)
    got = S.E.walk(R.D, c, lambda p: OM.FEATURES[p], positions=POS3)
    np.save(BS.DIR / f"pred_JOINT_{Y}.npy", got)
    print("joint walked", Y, st, flush=True)
    return Y


def joint(tag, idea, variant, which, record=False):
    BS.DIR = CDIR / tag
    BS.DIR.mkdir(parents=True, exist_ok=True)
    st = settings(which)
    matrix = any(not n.startswith("own_model.") for s in st.values() for n in s)
    if matrix and not list(BS.DIR.glob("cols_JOINT_*.npz")):
        BS.cols(tag)
    R = BS.load_ctx() if BS._R is None else BS._R
    for n in BS.FEATS:
        R.cols.col(n)
    D, base = R.D, np.load(S.OUT / "base.npy")
    _J.update(settings=st, matrix=matrix)
    todo = [Y for Y in A.SEASONS if not (BS.DIR / f"pred_JOINT_{Y}.npy").exists()]
    if which == "fixed":           # one setting for every season: one walk
        if todo:
            joint_one(A.SEASONS[0])
        files = {Y: BS.DIR / f"pred_JOINT_{A.SEASONS[0]}.npy" for Y in A.SEASONS}
    else:
        with mp.get_context("fork").Pool(int(os.environ.get("PROCS", "3"))) as pool:
            for _ in pool.imap_unordered(joint_one, todo):
                pass
        files = {Y: BS.DIR / f"pred_JOINT_{Y}.npy" for Y in A.SEASONS}
    pred = base.copy()
    for Y, f in files.items():
        k = D.season == Y
        pred[k] = np.load(f)[k]
    m = D.graded & np.isin(D.pos, POS3) & np.isin(D.season, A.SEASONS) & ~np.isnan(base) & ~np.isnan(pred)
    la, lb = np.abs(base - D.actual), np.abs(pred - D.actual)
    out = {"which": which, "groups": list(WHICH[which]), "settings": {str(Y): {n: v for n, v in s.items()} for Y, s in st.items()},
           "composition": "one Base walk per test season with that season's values on every row; a field both sides move = own_model's re-made value + the matrix-side shift"}
    for cell, mm in [("ALL", m)] + [(p, m & (D.pos == p)) for p in POS3]:
        per = {Y: A.paired(la[mm & (D.season == Y)], lb[mm & (D.season == Y)], D.cluster[mm & (D.season == Y)]) for Y in A.SEASONS}
        t = mm & (np.abs(pred - base) >= 0.05)
        sub = A.paired(la[t], lb[t], D.cluster[t])
        v = A.P.verdict(per, subset=sub if sub.get("n") else None, sound=SOUND)
        pr = BS.pick_right(D, base, pred, (cell,) if cell in POS3 else POS3, mm)
        ok = bool(v["adopt"] and (pr.get("z") is None or pr["z"] >= -1.0))
        out[cell] = {"per_season": per, "pooled": v.get("pooled"), "targeted": sub, "verdict": v.get("verdict"), "path": v.get("path"),
                     "guard": v.get("guard"), "reasons": v.get("reasons"), "pick_right": pr, "passes": ok}
        print(cell, v.get("pooled"), "tgt", sub.get("n"), sub.get("z"), v.get("verdict"), v.get("path"), v.get("guard"),
              "PR", pr["control"], pr["path"], pr["change"], pr["z"], "passes", ok)
        print("   seasons", {Y: (d.get("pct"), d.get("z")) for Y, d in per.items()}, {Y: (d["control"], d["path"]) for Y, d in pr["seasons"].items()})
    out["passes"] = out["ALL"]["passes"]
    A.save(f"c_joint_{tag}.json", out)
    if record:
        A.record(idea, variant, out)


def counts():
    R = BS.load_ctx()
    D = R.D
    fam = json.loads((HERE.parent / "families_C.json").read_text())
    m = D.graded & np.isin(D.season, A.SEASONS)
    ev = events(R)
    fam["rows"] = {"graded Base rows 2021-26": {p: int((m & (D.pos == p)).sum()) for p in POS3},
                   "by season": {str(s): int((m & np.isin(D.pos, POS3) & (D.season == s)).sum()) for s in A.SEASONS},
                   "event rows": {k: int((m & np.isin(D.pos, POS3) & e).sum()) for k, e in ev.items()}}
    (HERE.parent / "families_C.json").write_text(json.dumps(fam, indent=1))
    print(fam["rows"])


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "counts":
        counts()
    elif cmd == "cols":
        BS.cols(sys.argv[2])
    elif cmd == "walk":
        BS.walk(sys.argv[2])
    elif cmd == "settings":
        print(json.dumps({str(Y): {n: v for n, v in s.items() if not n.startswith("own_model.")} for Y, s in settings(sys.argv[2]).items()}))
    elif cmd == "joint":
        joint(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], "--record" in sys.argv)
    else:
        score("--record" in sys.argv)
