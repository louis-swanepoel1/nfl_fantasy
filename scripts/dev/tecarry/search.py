"""TE carry-over share, stage 1 (follow-up to reports/wr_carryover_share.md): does keeping last season's games in a
TE's season target share from his 3rd healthy game predict his next game's share, and the Base TE number, better
than today's? reports/te_carryover_share.md, registry reports/registry/te_carryover_share.jsonl (registered and
committed before any TE points score).

    RECENCY_OUT=<scratch> PY scripts/dev/tecarry/search.py parity         # control vs served TE share, the row set
    RECENCY_OUT=<scratch> PY scripts/dev/tecarry/search.py modelcheck     # the vol move against model.role (W at TE)
    RECENCY_OUT=<scratch> PY scripts/dev/tecarry/search.py share [rec]    # next-game share error, 197 cells, nested, G
    RECENCY_OUT=<scratch> PY scripts/dev/tecarry/search.py points i n     # Base refits (TE), chunk i of n
    RECENCY_OUT=<scratch> PY scripts/dev/tecarry/search.py ptable [rec]   # Base MAE, pick-right, the gate, stage1.json
    RECENCY_OUT=<scratch> PY scripts/dev/tecarry/search.py named [rec]    # top-12 TEs of the latest 2026 week
    PY scripts/dev/tecarry/search.py extend '[["p", 0.1, 60, 17]]'        # register a further extension before scoring

Offline, numpy; nothing here is read by a build. It imports the WR driver (scripts/dev/wrcarry/search.py: the dump's
primitives, `cand`, `changes`, `readings`) and through it wrrecent's (`cmp`, the Base refit, the pick-right reading);
neither is edited. The roles dump is the WR job's (roles.json.gz with `prev`, rule 3's out_now as served).

Control (scores 0): under 3 healthy season games the 4-game window alone; from the 3rd 0.25 R4 + 0.75 S
(model.SEASON_SHARE_BY_GAMES TE (0.75, 3)). Candidates: the WR driver's 179 cells (w, p, q and WR's two extensions)
plus the TE extension(s) registered here. W = WR's wired form, model.WR_CARRY_FORM.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("wrcarry_search", HERE.parent / "wrcarry" / "search.py")
C = importlib.util.module_from_spec(_spec)
sys.modules["wrcarry_search"] = C
_spec.loader.exec_module(C)
W, RC, SG, P, T = C.W, C.RC, C.SG, C.P, C.T
CTL, STEP, key, BOOT = C.CTL, C.STEP, C.key, C.BOOT

POS = "TE"
REG = RC.ROOT / "reports" / "registry" / "te_carryover_share.jsonl"
IDEA = "te_carryover_share"
NOFADE = 10000
TE_EXT1 = [("p", c, k, L) for L in (12, 17) for k in (44, 60, NOFADE) for c in (0.15, 0.25, 0.40)]
EXT_FILE = HERE / "extensions.json"             # further TE extensions, written by `extend` (registered first)
TE_EXT_MORE = [tuple(c) for c in json.loads(EXT_FILE.read_text())] if EXT_FILE.exists() else []
WFORM = ("p", 0.4, 24, 17)                      # model.WR_CARRY_FORM, checked in parity()
BANDS = C.BANDS
TOP_PICK = 24
CLOSE_SEASON_MIN = 2


def cells(fam=None):
    out = C.cands(fam)
    return out + [c for c in TE_EXT1 + TE_EXT_MORE if fam in (None, c[0]) and c not in out]


def label(c):
    if c != CTL and c[0] == "p" and c[2] >= NOFADE:
        return f"(p) c {c[1]:g}, no fade, last {c[3]}"
    return C.label(c)


def tup(c):
    """A cell read back from JSON, in the grid's own types."""
    c = tuple(c)
    if c == CTL:
        return c
    return next((x for x in cells() if key(x) == key(c)), c)


def top_mask(M, k):
    """A week's top k TE by the control's (served Base) number."""
    top = np.zeros(len(M["base"]), bool)
    g = {}
    for i in np.where(M["graded"] & (M["pos"] == POS) & ~np.isnan(M["base"]))[0]:
        g.setdefault((int(M["season"][i]), int(M["week"][i])), []).append(i)
    for v in g.values():
        top[sorted(v, key=lambda j: (-M["base"][j], j))[:k]] = True
    return top


# ---------------------------------------------------------------- parity
def parity():
    import model
    assert model.SEASON_SHARE_BY_GAMES[POS] == (0.75, STEP) and model.SHARE_SPLIT_TUNED
    F = model.WR_CARRY_FORM
    assert ("p", F["c"], F["k"], F["last"]) == WFORM and F["from_game"] == STEP and not model.WR_CARRY_ON
    assert len(cells()) == 197 + len(TE_EXT_MORE) and len(set(map(key, cells()))) == len(cells())
    rows, roles = W.load_rows(), RC.load_roles()
    M = dict(np.load(RC.WORK / "sg_meta.npz"))
    assert len(rows) == len(M["base"])
    ids = [i for i in roles if rows[i]["pos"] == POS]
    d = max(abs(W.control_share(roles[i])[0] - roles[i]["share"]) for i in ids)
    A = load_share()
    self0 = W.cmp(SG.Frame(A["season"], A["cl"]), A["E"][CTL], A["E"][CTL], np.ones(len(A["y"]), bool))
    Pm = A["P"]
    nf = float(np.max(np.abs(C.cand(Pm, ("p", 0.4, NOFADE, 17)) - C.cand(Pm, ("p", 0.4, 10 ** 9, 17)))))
    out = {"rows_te_in_dump": len(ids), "control_vs_served_max_share_diff": d, "share_rows_n3plus": int(len(A["y"])),
           "share_rows_under_step": A["few"], "control_vs_itself": {"gain": self0["gain"], "z": self0["z"]},
           "cells": len(cells()), "k_10000_vs_no_fade_max_share_diff": nf,
           "top12_rows": int(A["top"].sum()), "top24_rows": int(A["top24"].sum())}
    assert d <= 1e-5 and self0["gain"] == 0.0
    print(json.dumps(out, indent=1))
    (RC.WORK / "parity.json").write_text(json.dumps(out, indent=1))


def modelcheck():
    """The vol move against the model itself: model.role with its carry form pointed at TE (patched in this process
    only; nothing is edited) on sample weeks, against this driver's W share and its vol formula."""
    rows, roles = W.load_rows(), RC.load_roles()
    import dump_roles as DR
    import model
    from unittest import mock
    weeks = {(s, w) for s in (2022, 2025, 2026) for w in (5, 9, 12)}
    DR.freeze()
    U = DR.universe()
    DR.Ctx = W.served_ctx()
    DR.Ctx.U = U
    base = {i: (prof["role"]["share"], x["exp_pts"]) for i, s, w, ctx, prof, x in DR.profiles(U, rows, weeks)}
    U2 = DR.universe()
    DR.Ctx.U = U2
    out = {"rows": 0, "rows_changed": 0, "max_share_diff": 0.0, "max_points_diff": 0.0, "rows_over_0.01": 0,
           "base_vs_dump_max_share_diff": 0.0, "non_te_rows": 0, "non_te_max_share_diff": 0.0}
    with mock.patch.object(model, "WR_CARRY_ON", True), mock.patch.object(model, "WR_CARRY_POS", (POS,)):
        for i, s, w, ctx, prof, x in DR.profiles(U2, rows, weeks):
            if i not in base or i not in roles:
                continue
            if not W.is_wr(rows, roles, i, POS):
                out["non_te_rows"] += 1
                out["non_te_max_share_diff"] = max(out["non_te_max_share_diff"], abs(prof["role"]["share"] - base[i][0]))
                continue
            e = roles[i]
            Pm = C.prims(roles, [i])
            ts, ctl = float(C.cand(Pm, WFORM)[0]), float(Pm["ctl"][0])
            pred = base[i][1] + (ts - ctl) * e["T"] * e["mf"] * e["ppt"]
            out["rows"] += 1
            out["rows_changed"] += abs(prof["role"]["share"] - base[i][0]) > 1e-9
            out["base_vs_dump_max_share_diff"] = max(out["base_vs_dump_max_share_diff"], abs(base[i][0] - e["share"]))
            out["max_share_diff"] = max(out["max_share_diff"], abs(ts - prof["role"]["share"]))
            out["max_points_diff"] = max(out["max_points_diff"], abs(pred - x["exp_pts"]))
            out["rows_over_0.01"] += abs(pred - x["exp_pts"]) > 0.01
    out = {k: (int(v) if isinstance(v, (bool, np.integer)) or k.startswith("rows") or k == "non_te_rows" else float(v)) for k, v in out.items()}
    print("model check (W at TE, 9 sample weeks):", json.dumps(out))
    (RC.WORK / "modelcheck.json").write_text(json.dumps(out, indent=1))


# ---------------------------------------------------------------- share level
def load_share():
    A = W.load_share(POS)
    roles = RC.load_roles()
    M = dict(np.load(RC.WORK / "sg_meta.npz"))
    A["P"] = Pm = C.prims(roles, A["i"])
    A["E"] = {c: np.abs(C.cand(Pm, c) - A["y"]) for c in [CTL] + cells()}
    A["top24"] = top_mask(M, 24)[A["i"]]
    return A


def slim(x):
    return x and {"pct": x["pct"], "z": x["z"], "n": x["n"], "seasons": x["seasons"]}


def share(rec=False):
    reg = P.Registry(REG) if rec else None
    A = load_share()
    F = SG.Frame(A["season"], A["cl"])
    E, Pm, m = A["E"], A["P"], np.ones(len(A["y"]), bool)
    cs = cells()
    r = {"rows": int(len(A["y"])), "under_step": A["few"], "cells": {}, "fam": {}, "mae_today": F.score(E[CTL], m, T),
         "rows_by_season": {int(s): int((A["season"] == s).sum()) for s in T}}
    print(f"\n## TE target share, next game: {r['rows']} rows with {STEP}+ healthy season games ({A['few']} more under "
          f"{STEP}: identical under every form); share MAE today {r['mae_today']:.5f}")
    print("| Cell | rows changed | 2021-26 | " + " | ".join(str(s) for s in T) + " |\n|---|---|---|" + "---|" * len(T))
    x = W.cmp(F, E[CTL], E[CTL], m)
    assert x["gain"] == 0.0
    r["cells"]["ctl"] = x
    print(f"| today (control) | 0 | {W.cz(x)} | {W.season_cells(x)} |")
    ext = set(TE_EXT1 + TE_EXT_MORE)
    for c in cs:
        x = W.cmp(F, E[CTL], E[c], m)
        x["changed"] = int((np.abs(E[c] - E[CTL]) > 0).sum())
        r["cells"][key(c)] = x
        print(f"| {label(c)}{' (TE ext)' if c in ext else ''}{' = W' if c == WFORM else ''} | {x['changed']} | "
              f"{W.cz(x)} | {W.season_cells(x)} |")
    for f in ("w", "p", "q"):
        q = r["fam"][f] = C.readings(F, E, cells(f), m)
        print(f"- {C.FAM[f]}: nested picks " + ", ".join(f"{s} {key(tuple(c))}" for s, c in q["picks"].items())
              + f" -> 2022-26 {W.cz(q['nested'], 3)}; pooled optimum {key(tuple(q['optimum']))} {W.cz(q['optimum_vs_control'])}; "
              + "; ".join(f"{nm} boot 5-95% {q[nm]['boot_5_95'][0]:g} to {q[nm]['boot_5_95'][1]:g}, plateau "
                          f"{q[nm]['plateau'][0]:g} to {q[nm]['plateau'][1]:g} (centre {q[nm]['plateau_centre']:g})"
                          for nm in ("x", "k", "c", "L", "kappa") if nm in q)
              + f"; plateau {q['plateau_cells']} of {q['cells']} cells; bootstrap argmins {q['boot_argmin_share']}")
    q = C.readings(F, E, cs, m)
    fte = tup(q["picks"][2026])
    r["nested_all"] = {**q, "score": q["nested"], "f_te": list(fte)}
    print(f"- nested over all {len(cs)} (+ control): picks " + ", ".join(f"{s} {key(tuple(c))}" for s, c in q["picks"].items())
          + f"; 2022-26 {W.cz(q['nested'], 3)}; by season " + W.season_cells(q["nested"], T[1:]) + f"; F_TE = {label(fte)}")
    print(f"- all cells: pooled optimum {key(tuple(q['optimum']))} {W.cz(q['optimum_vs_control'])}; bootstrap family share "
          f"{q['boot_family_share']}, argmins {q['boot_argmin_share']}; plateau {q['plateau_cells']} cells "
          f"{q['plateau_family_cells']}; k: {q['k']}")
    # the choice of G: F_TE only if it beats W by more than 2 SE of the paired difference
    d = W.cmp(F, E[WFORM], E[fte], m) if fte != CTL else None
    own = bool(d and d["gain"] > 0 and d["z"] > 2)
    G = fte if own else WFORM
    fw, ff = W.cmp(F, E[CTL], E[WFORM], m), W.cmp(F, E[CTL], E[fte], m)
    popt = tup(r["fam"]["p"]["optimum"])
    dopt = W.cmp(F, E[WFORM], E[popt], m)
    r["form_choice"] = {"W": list(WFORM), "F_TE": list(fte), "G": list(G), "G_is": "F_TE" if own else "W",
                        "F_TE_minus_W": d and {k: d[k] for k in ("gain", "se", "z", "pct", "seasons")},
                        "rule": "G = F_TE only if F_TE is better than W on TE share MAE by more than 2 SE (paired, 2021-26)",
                        "W_vs_control": slim(fw), "F_TE_vs_control": slim(ff),
                        "pooled_best_p_minus_W": {"cell": key(popt), **{k: dopt[k] for k in ("gain", "se", "z", "pct")}}}
    print(f"- form choice: W {label(WFORM)} vs control {W.cz(fw, 3)}; by season {W.season_cells(fw)}")
    print(f"  F_TE {label(fte)} vs control {W.cz(ff, 3)}; by season {W.season_cells(ff)}")
    if d:
        print(f"  F_TE minus W (+ = F_TE better): {W.cz(d, 3)}, gain {d['gain']:.6f} SE {d['se']:.6f}; by season {W.season_cells(d)}")
    print(f"  pooled-best (p) {key(popt)} minus W: {W.cz(dopt, 3)}")
    print(f"  => G = {'F_TE' if own else 'W'} = {label(G)}")
    gz = W.cmp(F, E[CTL], E[G], m)
    r["G_vs_control"] = gz
    show = [("G", G), ("F_TE", fte), ("W", WFORM)] + [(f"best {f}", tup(r["fam"][f]["optimum"])) for f in ("w", "p", "q")]
    has = Pm["m"] > 0
    segs = [(b[0], (A["n"] >= b[1]) & (A["n"] <= b[2])) for b in BANDS] + [
        ("has last season", has), ("no last season", ~has), ("same team", Pm["same"] == 1),
        ("changed team", Pm["same"] == 0), ("top 12", A["top"]), ("top 24", A["top24"])]
    r["segment_rows"] = {nm: {"rows": int(k.sum()), "rows_2026": int((k & (A["season"] == 2026)).sum()),
                              "thin": bool(k.sum() < 300)} for nm, k in segs}
    r["bands"] = {}
    print("| Segment | rows (2026) | " + " | ".join(f"{n} {key(c)}" for n, c in show) + " |\n|---|---|" + "---|" * len(show))
    for nm, k in segs:
        line = {n: (W.cmp(F, E[CTL], E[c], k) if k.sum() > 1 else None) for n, c in show}
        r["bands"][nm] = {n: (x and {"pct": x["pct"], "z": x["z"], "n": x["n"]}) for n, x in line.items()}
        thin = " THIN" if k.sum() < 300 else ""
        print(f"| {nm}{thin} | {int(k.sum())} ({r['segment_rows'][nm]['rows_2026']}) | " + " | ".join(W.cz(line[n]) for n, _ in show) + " |")
    r["band_cells"] = {n: key(c) for n, c in show}
    (RC.WORK / "share.json").write_text(json.dumps(r, indent=1, default=float))
    if reg:
        cz = lambda ks: {k: {"pct": v["pct"], "z": v["z"], "seasons": {s: {"pct": a["pct"], "z": a["z"]} for s, a in v["seasons"].items()}}  # noqa: E731
                         for k, v in r["cells"].items() if k in ks}
        reg.record(IDEA, "share_cells_all", {"rows": r["rows"], "rows_by_season": r["rows_by_season"], "mae_today": r["mae_today"],
                                             "cells": {k: {"pct": v["pct"], "z": v["z"]} for k, v in r["cells"].items()},
                                             "fam": r["fam"], "all_cells": {k: q[k] for k in ("optimum", "optimum_vs_control",
                                                                                              "boot_argmin_share", "boot_family_share",
                                                                                              "plateau_cells", "plateau_family_cells", "k")}})
        reg.record(IDEA, "extension_te_1", {"cells": cz({key(c) for c in TE_EXT1})})
        for j in range(len(TE_EXT_MORE) and 1):
            for e in map(json.loads, REG.read_text().splitlines()):
                if e["kind"] == "register" and e["variant"].startswith("extension_te_") and e["variant"] != "extension_te_1":
                    ks = {key(c) for c in TE_EXT_MORE if json.dumps(list(c)) in e["spec"]}
                    reg.record(IDEA, e["variant"], {"cells": cz(ks)})
        reg.record(IDEA, "share_nested_all", {"picks": q["picks"], "score": q["nested"], "f_te": list(fte), "f_te_label": label(fte),
                                              "note": "control is among the options (gate 1)"})
        reg.record(IDEA, "share_form_choice", r["form_choice"])
        reg.record(IDEA, "share_bands", {"rows": r["segment_rows"], "bands": r["bands"], "cells": r["band_cells"]})


# ---------------------------------------------------------------- Base points
def point_cells():
    s = json.loads((RC.WORK / "share.json").read_text())
    out = []
    for c in [CTL, s["form_choice"]["G"], s["form_choice"]["F_TE"], list(WFORM)] + [s["fam"][f]["optimum"] for f in ("w", "p", "q")]:
        c = tup(c)
        if c not in out:
            out.append(c)
    return out


def te_ids(L_rows, roles, vol=None):
    return [i for i, e in roles.items() if (vol is None or not np.isnan(vol[i])) and W.is_wr(L_rows, roles, i, POS)
            and len(e["sea"]) >= STEP]


def vol_for(L, c):
    ids = te_ids(L.rows, L.roles, L.vol)
    Pm = C.prims(L.roles, ids)
    mult = np.array([L.roles[i]["T"] * L.roles[i]["mf"] * L.roles[i]["ppt"] for i in ids])
    out = L.vol.copy()
    out[np.array(ids)] += (C.cand(Pm, c) - Pm["ctl"]) * mult
    return out


def points(i, n):
    import champ_grid as CG
    L = CG.Lab()
    f = RC.WORK / f"te_preds_p{i}of{n}.npz"
    preds = dict(np.load(f)) if f.exists() else {}
    for c in [c for j, c in enumerate(point_cells()) if j % n == i]:
        if key(c) in preds:
            continue
        v = vol_for(L, c)
        preds[key(c)] = L.run(key(c), override={"vol": v}, positions=(POS,)).astype(np.float32)
        preds["vol_" + key(c)] = v.astype(np.float32)
        np.savez_compressed(f, **preds)
        print("done", key(c), flush=True)


def load_preds():
    out = {}
    for f in sorted(RC.WORK.glob("te_preds_*.npz")):
        z = np.load(f)
        out.update({k: z[k].astype(float) for k in z.files})
    return out


def pick_by_season(M, base, p, idx):
    out = {}
    for s in T:
        k = idx[M["season"][idx] == s]
        if len(k) > 1:
            x = W.pick_delta(M, base, p, k, np.random.default_rng(20261226 + s))
            out[int(s)] = {"delta": x["close"]["delta"], "se": x["close"]["se"], "today": x["close"]["today"], "pairs": x["close"]["pairs"]}
    return out


def ptable(rec=False):
    reg = P.Registry(REG) if rec else None
    M = dict(np.load(RC.WORK / "sg_meta.npz"))
    preds = load_preds()
    rows, roles = W.load_rows(), RC.load_roles()
    S = json.loads((RC.WORK / "share.json").read_text())
    pcs = point_cells()
    fte, G = tup(S["form_choice"]["F_TE"]), tup(S["form_choice"]["G"])
    cl = np.array([f"{s}|{w}|{t}" for s, w, t in zip(M["season"], M["week"], M["team"])])
    F = SG.Frame(M["season"], cl)
    base, act = M["base"], M["actual"]
    m = M["graded"] & (M["pos"] == POS) & ~np.isnan(base) & np.isin(M["season"], T)
    eb = np.abs(base - act)
    top12, top24 = M["top"] & (M["pos"] == POS), top_mask(M, TOP_PICK)
    idx = np.where(m & top24)[0]
    rng = np.random.default_rng(20261226)
    ids = sorted(roles)
    Pm = C.prims(roles, ids)
    te = np.array([W.is_wr(rows, roles, i, POS) for i in ids])
    last = {int(s): int(M["week"][m & (M["season"] == s)].max()) for s in T}
    res = {"rows": int(m.sum()), "mae_today": F.score(eb, m, T), "cells": {}, "last_week_by_season": last,
           "rows_by_season": {int(s): int((m & (M["season"] == s)).sum()) for s in T}}
    print(f"\n## Base points (own_model refitted every week, TE): {int(m.sum())} graded rows; MAE today {res['mae_today']:.4f}; "
          f"last week by season {last}")
    v0 = preds["vol_" + key(CTL)]
    res["control_max_diff"] = float(np.nanmax(np.abs(preds[key(CTL)][m] - base[m])))
    print(f"control refit vs Base as served: max diff {res['control_max_diff']:.2e}")
    print("| Cell | close pairs, pick-right | all pairs | Base MAE 2021-26 | " + " | ".join(str(s) for s in T)
          + " | top 12 | top 24 | moved 0.05+ (rows) | rows it changes (rows) |\n|---|---|---|---|" + "---|" * (len(T) + 4))
    for c in pcs:
        if key(c) not in preds:
            continue
        p = base if c == CTL else preds[key(c)]
        e = np.abs(p - act)
        ch = np.zeros(len(base), bool)
        ch[np.array(ids)[C.changes(Pm, c) & te]] = True
        moved = m & (np.abs(preds["vol_" + key(c)] - v0) >= 0.05)
        x = W.cmp(F, eb, e, m)
        sub = {"top12": W.cmp(F, eb, e, m & top12), "top24": W.cmp(F, eb, e, m & top24),
               "moved": W.cmp(F, eb, e, moved) if moved.sum() > 1 else None,
               "changes": W.cmp(F, eb, e, m & ch) if (m & ch).sum() > 1 else None}
        pk = W.pick_delta(M, base, p, idx, rng)
        res["cells"][key(c)] = {"label": label(c), "all": x, **sub, "pick": pk, "pick_close_by_season": pick_by_season(M, base, p, idx),
                                "moved_rows": int(moved.sum()), "changes_rows": int((m & ch).sum()),
                                "mean_abs_move_pts": float(np.mean(np.abs(p[m] - base[m]))), "max_abs_move_pts": float(np.max(np.abs(p[m] - base[m]))),
                                "seasons_below_m2": [int(s) for s, v in x["seasons"].items() if v["z"] < -2]}
        tag = "".join(t for t, k in ((" = G", G), (" = F_TE", fte), (" = W", WFORM)) if c == k)
        print(f"| {label(c)}{tag} | {100 * pk['close']['delta']:+.2f} pts (SE {100 * pk['close']['se']:.2f}) | "
              f"{100 * pk['all']['delta']:+.2f} (SE {100 * pk['all']['se']:.2f}) | {W.cz(x, 3)} | {W.season_cells(x)} | "
              f"{W.cz(sub['top12'], 3)} | {W.cz(sub['top24'], 3)} | {W.cz(sub['moved'], 3)} ({int(moved.sum())}) | "
              f"{W.cz(sub['changes'], 3)} ({int((m & ch).sum())}) |")
        if c != CTL:
            for nm in ("top12", "top24", "moved", "changes"):
                print(f"  - {nm} by season: {W.season_cells(sub[nm])}")
            print("  - close-pair pick-right by season: " + " | ".join(
                f"{s} {100 * v['delta']:+.2f} (SE {100 * v['se']:.2f})" for s, v in res["cells"][key(c)]["pick_close_by_season"].items()))
    h0 = W.pick_delta(M, base, base, idx, rng)
    res["pick_today"] = h0
    print(f"pick-right today: close {100 * h0['close']['today']:.2f}% of {h0['close']['pairs']} pairs; all "
          f"{100 * h0['all']['today']:.2f}% of {h0['all']['pairs']}")
    # the gate, exactly as registered
    nz, gz = S["nested_all"]["score"], S["G_vs_control"]
    lown = [int(s) for s, v in nz["seasons"].items() if v["z"] < -2]
    lowg = [int(s) for s, v in gz["seasons"].items() if v["z"] < -2]
    g = {"G": list(G), "G_label": label(G), "G_is": S["form_choice"]["G_is"], "F_TE": list(fte), "F_TE_label": label(fte),
         "1_f_te_not_control": fte != CTL,
         "2_nested_gain_pct": nz["pct"], "2_nested_z": nz["z"], "2_G_fixed_gain_pct": gz["pct"], "2_G_fixed_z": gz["z"],
         "2_need": "both gains > 0 and z >= 2 (z 1-2: watch)",
         "3_nested_seasons_below_z_m2": lown, "3_G_seasons_below_z_m2": lowg, "3_need": "at most one on each"}
    ok2 = lambda z: nz["gain"] > 0 and gz["gain"] > 0 and nz["z"] >= z and gz["z"] >= z  # noqa: E731
    tests = {"1": "PASS" if fte != CTL else "FAIL", "2": "PASS" if ok2(2) else ("WATCH" if ok2(1) else "FAIL"),
             "3": "PASS" if len(lown) <= 1 and len(lowg) <= 1 else "FAIL"}
    c = res["cells"].get(key(G))
    if c:
        zs = {"pooled": c["all"]["z"], "moved": c["moved"]["z"] if c["moved"] else None, "top12": c["top12"]["z"]}
        g.update({"4_base_pooled_z": zs["pooled"], "4_base_pooled_pct": c["all"]["pct"], "4_base_moved_z": zs["moved"],
                  "4_base_top12_z": zs["top12"], "4_base_seasons_below_z_m2": c["seasons_below_m2"],
                  "4_need": "each z >= -1, at most one season below -2",
                  "5_close_pick_delta": c["pick"]["close"]["delta"], "5_close_pick_se": c["pick"]["close"]["se"],
                  "5_need": "delta >= -1 SE"})
        tests["4"] = "PASS" if all(z is not None and z >= -1 for z in zs.values()) and len(c["seasons_below_m2"]) <= 1 else "FAIL"
        tests["5"] = "PASS" if c["pick"]["close"]["delta"] >= -c["pick"]["close"]["se"] else "FAIL"
    else:
        tests["4"] = tests["5"] = "NOT RUN"
    g["tests"] = tests
    vals = list(tests.values())
    g["call"] = "FAIL" if "FAIL" in vals else ("INCOMPLETE" if "NOT RUN" in vals else ("WATCH" if "WATCH" in vals else "PASS"))
    g["season_guard"] = sorted(set(lown) | set(lowg) | set(c["seasons_below_m2"] if c else []))
    res["gate"] = g
    print("GATE:", json.dumps(g, default=float))
    (RC.WORK / "points.json").write_text(json.dumps(res, indent=1, default=float))
    bslim = {k: {"label": v["label"], "pct": v["all"]["pct"], "z": v["all"]["z"], "gain_pts": v["all"]["gain"], "seasons": v["all"]["seasons"],
                 "top12": slim(v["top12"]), "top24": slim(v["top24"]), "moved": slim(v["moved"]), "changes": slim(v["changes"]),
                 "moved_rows": v["moved_rows"], "changes_rows": v["changes_rows"], "pick": v["pick"],
                 "pick_close_by_season": v["pick_close_by_season"], "mean_abs_move_pts": v["mean_abs_move_pts"],
                 "max_abs_move_pts": v["max_abs_move_pts"]} for k, v in res["cells"].items()}
    stage1 = {"gate": g["call"], "gate_numbers": g, "G": {"cell": list(G), "key": key(G), "label": label(G), "is": S["form_choice"]["G_is"]},
              "F_TE": {"cell": list(fte), "key": key(fte), "label": label(fte)}, "W": list(WFORM),
              "form_choice": S["form_choice"], "nested_picks": S["nested_all"]["picks"],
              "nested_share_2022_26": {"pct": nz["pct"], "z": nz["z"]}, "nested_share_by_season": nz["seasons"],
              "G_share_2021_26": {"pct": gz["pct"], "z": gz["z"], "seasons": gz["seasons"]},
              "family_bests": {f: {"optimum": S["fam"][f]["optimum"], "nested_picks": S["fam"][f]["picks"],
                                   "optimum_share_gain": S["fam"][f]["optimum_vs_control"]["pct"],
                                   "optimum_share_z": S["fam"][f]["optimum_vs_control"]["z"],
                                   **{k: S["fam"][f][k] for k in ("x", "k", "c", "L", "kappa") if k in S["fam"][f]}}
                               for f in ("w", "p", "q")},
              "k_all_cells": S["nested_all"]["k"], "base": bslim, "base_control_max_diff": res["control_max_diff"],
              "base_mae_today": res["mae_today"], "pick_today": h0, "step": STEP,
              "cells": len(cells()), "te_extensions": [list(c) for c in TE_EXT1 + TE_EXT_MORE],
              "roles": str(RC.WORK / "roles.json.gz"), "rows_share": S["rows"], "rows_share_by_season": S["rows_by_season"],
              "rows_base": res["rows"], "rows_base_by_season": res["rows_by_season"], "base_last_week_by_season": last}
    (HERE / "stage1.json").write_text(json.dumps(stage1, indent=1, default=float))
    if reg:
        gk = key(G)
        reg.record(IDEA, "base_points_g", {"control_max_diff": res["control_max_diff"], "G": gk, "rows": res["rows"],
                                           "mae_today": res["mae_today"], "pick_today": h0, **bslim.get(gk, {})})
        reg.record(IDEA, "base_points_others", {"cells": {k: v for k, v in bslim.items() if k not in (gk, "ctl")}})
        reg.record(IDEA, "stage1_gate", g)
        if g["call"] in ("FAIL", "WATCH"):
            word = "no form passes stage 1" if g["call"] == "FAIL" else "watch list (stage 1); nothing built"
            reg.record(IDEA, "served_seedmean_g", {"result": word, **g})
            for v in ("served_seed1", "served_seed2", "served_noise_s1_s2", "served_changed_rows", "served_trigger_overlap",
                      "served_wr_rb_untouched"):
                reg.record(IDEA, v, {"result": f"not run (stage-1 gate {g['call']}; no Blend arm built)"})


def named(rec=False):
    M = dict(np.load(RC.WORK / "sg_meta.npz"))
    preds = load_preds()
    rows, roles = W.load_rows(), RC.load_roles()
    S = json.loads((RC.WORK / "share.json").read_text())
    G = tup(S["form_choice"]["G"])
    ok = [i for i in roles if rows[i]["season"] == 2026 and W.is_wr(rows, roles, i, POS) and M["graded"][i] and not np.isnan(M["base"][i])]
    wk = max(rows[i]["week"] for i in ok)
    ids = sorted([i for i in ok if rows[i]["week"] == wk], key=lambda j: (-M["base"][j], j))[:12]
    Pm = C.prims(roles, ids)
    Tt = np.array([roles[i]["T"] for i in ids])
    t0, t1 = Pm["ctl"] * Tt, C.cand(Pm, G) * Tt
    p1 = preds[key(G)]
    print(f"\n## 2026 Week {wk}: top 12 TE by the Base number; expected targets and the Base number, today -> {label(G)}")
    print("| TE | team | season games | targets today | with G | number today | with G |\n|---|---|---|---|---|---|---|")
    lst = []
    for j, i in enumerate(ids):
        lst.append({"name": rows[i]["name"], "team": rows[i]["team"], "n": int(Pm["n"][j]), "targets": [round(float(t0[j]), 2), round(float(t1[j]), 2)],
                    "number": [round(float(M["base"][i]), 2), round(float(p1[i]), 2)]})
        print(f"| {rows[i]['name']} | {rows[i]['team']} | {int(Pm['n'][j])} | {t0[j]:.2f} | {t1[j]:.2f} | {M['base'][i]:.2f} | {p1[i]:.2f} |")
    dt, dn = t1 - t0, np.array([p1[i] - M["base"][i] for i in ids])
    out = {"stage": "stage 1 (Base rows, expected targets and the Base number; no Blend replay)", "week": f"2026 Week {wk}", "G": key(G),
           "mean_abs_target_move": float(np.mean(np.abs(dt))), "max_abs_target_move": float(np.max(np.abs(dt))),
           "mean_abs_number_move": float(np.mean(np.abs(dn))), "max_abs_number_move": float(np.max(np.abs(dn))),
           "moved_0.3_targets": int((np.abs(dt) >= 0.3).sum()), "rows": lst}
    print(f"- mean move {out['mean_abs_target_move']:.2f} targets (largest {out['max_abs_target_move']:.2f}), "
          f"{out['mean_abs_number_move']:.3f} points (largest {out['max_abs_number_move']:.3f})")
    (RC.WORK / "named.json").write_text(json.dumps(out, indent=1))
    if rec:
        P.Registry(REG).record(IDEA, "named_latest_week", out)


def extend(spec):
    """Register further TE cells (before they are scored) and save them for the next runs."""
    add = [tuple(c) for c in json.loads(spec)]
    n = sum(1 for e in map(json.loads, REG.read_text().splitlines()) if e["kind"] == "register" and e["variant"].startswith("extension_te_"))
    P.Registry(REG).register(IDEA, f"extension_te_{n + 1}",
                             "Stage 1 grid extension (a best cell sat on an open grid edge; derivation_protocol 3), registered "
                             "before it is scored. Cells: " + "; ".join(json.dumps(list(c)) for c in add) + ". They join their "
                             "family's readings and the nested pick over all candidates, under the same rule as the 197.", primary=False)
    EXT_FILE.write_text(json.dumps([list(c) for c in TE_EXT_MORE + [c for c in add if c not in TE_EXT_MORE]]))
    print("registered", add)


if __name__ == "__main__":
    a = sys.argv[1]
    r = "rec" in sys.argv
    if a == "parity":
        parity()
    elif a == "modelcheck":
        modelcheck()
    elif a == "share":
        share(r)
    elif a == "points":
        points(int(sys.argv[2]), int(sys.argv[3]))
    elif a == "ptable":
        ptable(r)
    elif a == "named":
        named(r)
    elif a == "extend":
        extend(sys.argv[2])
