"""WR recent weight, stage 1 (owner, 25 Dec 2026: "I believe recent targets matter"): does a WR target share that
weights recent games more predict his next game's share better than today's? reports/wr_recent_weight.md,
registry reports/registry/wr_recent_weight.jsonl (registered before any score), reports/derivation_protocol.md.

    RECENCY_OUT=<scratch> PY scripts/dev/recency/dump_roles.py          # roles.json.gz (about a minute)
    RECENCY_OUT=<scratch> PY scripts/dev/wrrecent/search.py parity      # control = today's share, step on
    RECENCY_OUT=<scratch> PY scripts/dev/wrrecent/search.py meta        # Base as served, a week's top 36, masks
    RECENCY_OUT=<scratch> PY scripts/dev/wrrecent/search.py share [rec] # next-game share error, all cells
    RECENCY_OUT=<scratch> PY scripts/dev/wrrecent/search.py points i n  # Base refits, chunk i of n
    RECENCY_OUT=<scratch> PY scripts/dev/wrrecent/search.py ptable [rec]# Base MAE, pick-right, the gate, stage1.json
    RECENCY_OUT=<scratch> PY scripts/dev/wrrecent/search.py named       # top-36 WRs of the latest 2026 week

Offline, numpy; nothing here is read by a build. Today (control, scores 0): under 3 healthy season games the
4-game window alone; from the 3rd game 0.25 window + 0.75 season. Every candidate keeps the step and changes only
the share from the 3rd game:
  ("a", w)  w x 4-game window (4-3-2-1) + (1 - w) x season            ("a", 0.25) is today's
  ("b", h)  this season's healthy games alone, weight noise x 0.5 ** (games back / h)
  ("c", w)  w x 6-game window (6..1) + (1 - w) x season
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "recency"))

import rec_common as RC  # noqa: E402
import split_games as SG  # noqa: E402

sys.path.insert(0, str(RC.ROOT / "scripts"))
import protocol as P  # noqa: E402

T = SG.T
REG = RC.ROOT / "reports" / "registry" / "wr_recent_weight.jsonl"
IDEA = "wr_recent_weight"
STEP = 3                                    # model.SEASON_SHARE_BY_GAMES["WR"][1], checked in parity()
CTL = ("a", 0.25)
GRID = {"a": (0.10, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.70, 0.85, 1.0),
        "b": (1, 1.5, 2, 3, 4, 6, 8, 12, 20),
        "c": (0.10, 0.25, 0.40, 0.50, 0.60, 0.75, 0.85, 1.0)}
# Extensions past a grid edge, each registered (and committed) before it was scored: see EXT_NOTE in the report.
EXT = {"a": (), "b": (), "c": ()}
EXT_FILE = HERE / "extensions.json"         # written by `extend`, so the registered extension is the scored one
if EXT_FILE.exists():
    EXT = {k: tuple(v) for k, v in json.loads(EXT_FILE.read_text()).items()}
FAM = {"a": "(a) last-4 weight", "b": "(b) half-life, games", "c": "(c) last-6 weight"}
BANDS = (("games 3-5", 3, 5), ("games 6-9", 6, 9), ("games 10+", 10, 99))
BOOT = 300


def cands(ext=True, fam=None):
    out = []
    for f in ("a", "b", "c"):
        if fam in (None, f):
            out += [(f, x) for x in sorted(set(GRID[f]) | (set(EXT[f]) if ext else set()))]
    return out


def key(c):
    return f"{c[0]}|{c[1]:g}"


def control_share(e):
    """Today's (target share, carry share) from the dump's primitives, with model's step as served."""
    import model
    R, Rc, S, Sc, n = RC.parts(e)
    pos = e.get("rpos")
    ts, cs = R, Rc
    if model.SHARE_SPLIT_TUNED and pos in model.SHARE_SPLIT_POS:
        w, m = model.SEASON_SHARE_BY_GAMES.get(pos, (0.0, 0))
        if n and w > 0 and n >= m:
            ts = (1 - w) * R + w * S
        w, m = model.SEASON_CARRY_BY_GAMES.get(pos, (0.0, 0))
        if n and w > 0 and n >= m:
            cs = (1 - w) * Rc + w * Sc
    elif pos in ("WR", "TE") and n:
        ts = (1 - model.SEASON_SHARE_BLEND) * R + model.SEASON_SHARE_BLEND * S
    return ts, cs


def win_share(win):
    return RC.wmean([g[0] for g in win], [g[2] for g in win])


def cand_share(e, c):
    """A candidate's target share; rows under STEP season games keep today's."""
    R, Rc, S, Sc, n = RC.parts(e)
    if n < STEP:
        return control_share(e)[0]
    f, x = c
    if f == "a":
        return x * R + (1 - x) * S
    if f == "b":
        return RC.ew(e, x, 0)
    R6 = win_share(e["win6"])
    return x * (R6 if R6 is not None else R) + (1 - x) * S


def is_wr(rows, roles, i, pos="WR"):
    return rows[i]["pos"] == pos and roles[i].get("rpos") == pos


def load_rows():
    import own_model_eval as OE
    return OE.augmented_rows(lambda *a: None)


# ---------------------------------------------------------------- the dump, with rule 3's out_now as served
class _Stop(Exception):
    pass


def served_ctx():
    """dump_roles.Ctx replacement. matrix.week_rows sets d.out_now (rule 3, conditional: an inflated-role game counts
    fully while that teammate is out again) before any role; dump_roles builds its Ctx without it, so 4.6% of WR rows
    read other noise weights than the served row. This runs week_rows up to its own rows_out_now call and gives the
    dump's Ctx the same set, so the dumped role is the served one."""
    import dump_roles as DR
    import matrix as M
    from unittest import mock
    orig_ctx, orig_out = DR.Ctx, M.rows_out_now

    def make(inp, cache=None):
        ctx = orig_ctx(inp, cache=cache)
        box = {}

        def cap(*a, **k):
            box["v"] = orig_out(*a, **k)
            raise _Stop

        with mock.patch.object(M, "rows_out_now", cap):
            try:
                M.week_rows(make.U, inp.season, inp.week)
            except _Stop:
                pass
        ctx.cur.out_now = box.get("v")
        return ctx
    return make


def dump():
    """dump_roles.main's loop with the served out_now (same fields)."""
    rows = load_rows()          # before dump_roles: its import freezes the clock of every module loaded so far
    import dump_roles as DR
    import gzip
    import model
    DR.freeze()
    U = DR.universe()
    DR.Ctx = served_ctx()
    DR.Ctx.U = U
    out = {}
    for i, s, w, ctx, prof, x in DR.profiles(U, rows):
        r = prof["role"]
        proj = ctx.tm.project(prof["team"], w)
        sea = [g for g in r["games"] if g["healthy"] and g["season"] == s]
        out[i] = {"T": round(proj.get("tgt") or 0.0, 4), "C": round(proj.get("car") or 0.0, 4),
                  "mf": round(x.get("matchup", 1.0), 5), "ppt": round(prof["ppt"], 5), "ppc": round(prof["ppc"], 5),
                  "rpos": next((g["row"].get("position") for g in r["games"] if g.get("row")), None),
                  "share": round(r["share"], 6), "cshare": round(r["carry_share"], 6), "exp": round(x["exp_pts"], 4),
                  "win": [[round(g["share"], 5), round(g["carry_share"], 5), round(k, 4), g["season"] == s]
                          for g, k in zip(r["window"], r["weights"])],
                  **{f"win{n}": v for n, v in prof.get("_alt_windows", {}).items()},
                  "sea": [[round(g["share"], 5), round(g["carry_share"], 5), model.noise_weight(g, prof["pos"]),
                           g["week"]] for g in sea]}
        if w == 2 and len(out) % 50 == 0:
            print(s, len(out), flush=True)
    (RC.WORK / "roles.json.gz").write_bytes(gzip.compress(json.dumps(out).encode(), 6))
    print(len(out), "rows")


# ---------------------------------------------------------------- parity
def parity():
    import model
    assert model.SEASON_SHARE_BY_GAMES["WR"] == (0.75, STEP) and model.SHARE_SPLIT_TUNED
    rows, roles = load_rows(), RC.load_roles()
    out = {}
    for pos in RC.SKILL:
        ds, dc, dv, old, nlive, n, nv = 0.0, 0.0, 0.0, 0.0, 0, 0, 0
        for i, e in roles.items():
            if rows[i]["pos"] != pos:
                continue
            n += 1
            ts, cs = control_share(e)
            ds, dc = max(ds, abs(ts - e["share"])), max(dc, abs(cs - e["cshare"]))
            old = max(old, abs(RC.served(e, pos)[0] - e["share"]))
            v = rows[i].get("vol")
            if v is not None:
                dv = max(dv, abs(float(v) - e["exp"]))
                nv += abs(float(v) - e["exp"]) > 0.01
            nlive += e.get("rpos") == pos
        out[pos] = {"rows": n, "rpos_is_pos": nlive, "max_share_diff": ds, "max_carry_share_diff": dc,
                    "max_vol_diff_points": dv, "vol_rows_over_0.01": int(nv), "old_75_25_from_game1_max_share_diff": old}
        print(pos, json.dumps(out[pos]))
    # the formula against the model itself: WR at 0.50 window from the 3rd game, sample weeks
    import dump_roles as DR
    from unittest import mock
    weeks = {(s, w) for s in (2022, 2025, 2026) for w in (5, 11, 15)}
    DR.freeze()
    U = DR.universe()
    DR.Ctx = served_ctx()
    DR.Ctx.U = U
    base = {i: (prof["role"]["share"], x["exp_pts"]) for i, s, w, ctx, prof, x in DR.profiles(U, rows, weeks)}
    worst, worst_s, n, off = 0.0, 0.0, 0, 0
    tab = dict(model.SEASON_SHARE_BY_GAMES, WR=(0.50, STEP))
    U2 = DR.universe()
    DR.Ctx.U = U2
    ctl = {i: control_share(roles[i])[0] for i in base if i in roles}      # today's, read before the table is patched
    with mock.patch.object(model, "SEASON_SHARE_BY_GAMES", tab):
        for i, s, w, ctx, prof, x in DR.profiles(U2, rows, weeks):
            if i not in base or i not in roles or not is_wr(rows, roles, i):
                continue
            e = roles[i]
            ts = cand_share(e, ("a", 0.50))
            pred = base[i][1] + (ts - ctl[i]) * e["T"] * e["mf"] * e["ppt"]
            worst, worst_s = max(worst, abs(pred - x["exp_pts"])), max(worst_s, abs(ts - prof["role"]["share"]))
            n += 1
            off += abs(pred - x["exp_pts"]) > 0.01
            if abs(pred - x["exp_pts"]) > 0.3:
                print("  off:", s, w, rows[i]["name"], round(pred, 3), round(x["exp_pts"], 3), round(base[i][1], 3),
                      {k: v for k, v in x.items() if isinstance(v, (int, float))})
    out["model_check"] = {"rows": n, "form": "a 0.50", "max_share_diff": worst_s, "max_points_diff": worst,
                          "rows_over_0.01": int(off)}
    print("model check:", json.dumps(out["model_check"]))
    (RC.WORK / "parity.json").write_text(json.dumps(out, indent=1))


# ---------------------------------------------------------------- meta (one Lab: Base as served)
def meta():
    import champ_grid as CG
    L = CG.Lab()
    SG.lab_meta(L)
    print("meta written")


def role_change(rows, roles):
    """Role-change kinds per row index. blend_model.recent_triggers reads Blend-store columns the Base rows do not
    hold, so: qb and team are the trigger's own tests on the row's fields (q_swap is not on a Base row); return,
    mate and jump are share-level proxies; caller (a new play caller) is not computable here."""
    import blend_model as BM
    import math
    out = {k: np.zeros(len(rows), bool) for k in ("return", "qb", "mate", "team", "jump")}
    num = lambda v: None if v is None else float(v)  # noqa: E731
    for i, e in roles.items():
        r = rows[i]
        d = num(r.get("qb_good_delta"))
        out["qb"][i] = (d is not None and abs(d) >= BM.QB_LEAN_DELTA) or num(r.get("om_newqb")) == 1.0
        ramp = num(r.get("om_b_new_ramp"))
        out["team"][i] = ramp is not None and BM.TRIG_NEW_TEAM_RAMP - 1e-9 <= ramp <= math.log1p(8.0) - math.log1p(1.0) + 1e-9
        wk = [g[3] for g in e["sea"]][:5]
        out["return"][i] = any(a - b >= 3 for a, b in zip(wk, wk[1:]))     # 2+ week slots missed inside his last 4 games
        out["mate"][i] = (num(r.get("om_mate_out")) or 0.0) > 0
        R, Rc, S, Sc, n = RC.parts(e)
        out["jump"][i] = bool(n and S and R is not None and R >= BM.TRIG_JUMP * S)
    out["any"] = np.any(list(out.values()), axis=0)
    return out


# ---------------------------------------------------------------- share level
def cmp(F, e0, e1, mask, seasons=T):
    """Gain of e1 over e0 (+ = e1 better): pooled with seasons equal, and season by season; paired, team-game SEs."""
    per = {}
    for s in seasons:
        k = mask & (F.season == s)
        if k.sum() > 1:
            g, se = F._cm(e0[k] - e1[k], F.cl[k])
            per[s] = (g, se, float(e0[k].mean()), int(k.sum()))
    if not per:
        return None
    n = len(per)
    gain = sum(v[0] for v in per.values()) / n
    se = float(np.sqrt(sum(v[1] ** 2 for v in per.values())) / n)
    mae = sum(v[2] for v in per.values()) / n
    z = lambda g, s: (g / s if s else 0.0)  # noqa: E731
    return {"n": sum(v[3] for v in per.values()), "pct": gain / mae if mae else 0.0, "z": z(gain, se), "mae": mae,
            "gain": gain, "se": se,
            "seasons": {int(s): {"pct": v[0] / v[2] if v[2] else 0.0, "z": z(v[0], v[1]), "n": v[3]} for s, v in per.items()}}


def cz(c, d=2):
    return "n/a" if c is None else f"{100 * c['pct']:+.{d}f}% ({c['z']:+.1f})"


def season_cells(c, seasons=T):
    return " | ".join(cz(c["seasons"].get(s) and dict(c["seasons"][s])) if c and s in c["seasons"] else "n/a" for s in seasons)


def load_share(pos):
    rows, roles = load_rows(), RC.load_roles()
    import own_model_eval as OE
    ids = OE.sleeper_to_gsis()
    gid = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "") or f"{r.get('name')}|{r['team']}"  # noqa: E731
    actual = {}
    for i, e in roles.items():
        for g in e["sea"]:
            actual[(rows[i]["season"], g[3], gid(rows[i]))] = g[0]
    rc = role_change(rows, roles)
    M = dict(np.load(RC.WORK / "sg_meta.npz")) if (RC.WORK / "sg_meta.npz").exists() else None
    idx, y, few = [], [], 0
    for i, e in sorted(roles.items()):
        r = rows[i]
        if r["season"] not in T or not is_wr(rows, roles, i, pos):
            continue
        a = actual.get((r["season"], r["week"], gid(r)))
        if a is None or not e["win"]:
            continue
        if len(e["sea"]) < STEP:
            few += 1
            continue
        idx.append(i), y.append(a)
    idx = np.array(idx)
    y = np.array(y)
    A = {"i": idx, "y": y, "few": few, "season": np.array([rows[i]["season"] for i in idx]),
         "cl": np.array([f"{rows[i]['season']}|{rows[i]['week']}|{rows[i]['team']}" for i in idx]),
         "n": np.array([len(roles[i]["sea"]) for i in idx]),
         "top": M["top"][idx] if M is not None else np.zeros(len(idx), bool),
         "rc": {k: v[idx] for k, v in rc.items()}}
    A["E"] = {c: np.abs(np.array([cand_share(roles[i], c) for i in idx]) - y) for c in cands()}
    ctl = np.array([control_share(roles[i])[0] for i in idx])
    A["ctl_diff"] = float(np.max(np.abs(np.abs(ctl - y) - A["E"][CTL])))
    return A


def readings(F, E, cs, mask):
    """Nested pick, pooled optimum + bootstrap interval, plateau centre for one family's cells."""
    err, picks = F.nested(E, cs, mask)
    nest = cmp(F, E[CTL], np.where(np.isnan(err), E[CTL], err), mask, T[1:])
    opt = F.optimum(E, cs, mask)
    bt = [c[1] for c in F.boot(E, cs, mask, BOOT)]
    best, keep = F.plateau(E, cs, mask)
    return {"picks": {int(s): list(c) for s, c in picks.items()}, "nested": nest, "optimum": list(opt),
            "optimum_vs_control": cmp(F, E[CTL], E[opt], mask), "boot_5_95": list(SG.ci(bt)),
            "plateau": [c[1] for c in keep], "plateau_centre": float(np.median([c[1] for c in keep]))}


def share(rec=False):
    reg = P.Registry(REG) if rec else None
    res = {}
    for pos in ("WR", "TE"):
        A = load_share(pos)
        F = SG.Frame(A["season"], A["cl"])
        E, m = A["E"], np.ones(len(A["y"]), bool)
        print(f"\n## {pos} target share, next game: {len(A['y'])} rows with {STEP}+ healthy season games "
              f"({A['few']} more under {STEP}: identical under every form); control recomputed vs cell a 0.25: "
              f"{A['ctl_diff']:.2e}; share MAE today {F.score(E[CTL], m, T):.5f}")
        print("| Form | 2021-26 | " + " | ".join(str(s) for s in T) + " |\n|---|---|" + "---|" * len(T))
        r = {"rows": int(len(A["y"])), "under_step": A["few"], "cells": {}, "fam": {}}
        for c in cands():
            x = cmp(F, E[CTL], E[c], m)
            r["cells"][key(c)] = x
            ext = " (ext)" if c[1] in EXT[c[0]] and c[1] not in GRID[c[0]] else ""
            print(f"| {FAM[c[0]]} {c[1]:g}{ext}{' = today' if c == CTL else ''} | {cz(x)} | {season_cells(x)} |")
        for f in ("a", "b", "c"):
            r["fam"][f] = readings(F, E, cands(fam=f), m)
            q = r["fam"][f]
            print(f"- {FAM[f]}: nested picks {[q['picks'][s][1] for s in T[1:]]} -> 2022-26 {cz(q['nested'])}; pooled optimum "
                  f"{q['optimum'][1]:g} {cz(q['optimum_vs_control'])}, bootstrap 5-95% {q['boot_5_95'][0]:g} to {q['boot_5_95'][1]:g}; "
                  f"plateau {min(q['plateau']):g} to {max(q['plateau']):g}, centre {q['plateau_centre']:g}")
        # the selection: nested over every registered candidate at once (extensions join only once registered)
        err, picks = F.nested(E, cands(), m)
        nest = cmp(F, E[CTL], np.where(np.isnan(err), E[CTL], err), m, T[1:])
        fstar = picks[2026]
        r["nested_all"] = {"picks": {int(s): list(c) for s, c in picks.items()}, "score": nest, "fstar": list(fstar),
                           "optimum_all": list(F.optimum(E, cands(), m))}
        print(f"- nested over all {len(cands())}: picks " + ", ".join(f"{s} {FAM[c[0]][:3]} {c[1]:g}" for s, c in picks.items())
              + f"; 2022-26 {cz(nest, 3)}; by season " + season_cells(nest, T[1:]) + f"; F* = {FAM[fstar[0]]} {fstar[1]:g}")
        show = [("F*", fstar)] + [(f"best {f}", tuple(r["fam"][f]["optimum"])) for f in ("a", "b", "c")]
        r["bands"], r["segments"] = {}, {}
        print("| Cell | " + " | ".join(b[0] for b in BANDS) + " | top 36 | role change (any) | "
              + " | ".join(k for k in A["rc"] if k != "any") + " |")
        for name, c in show:
            bs = [cmp(F, E[CTL], E[c], (A["n"] >= lo) & (A["n"] <= hi)) for _, lo, hi in BANDS]
            sg = {"top": cmp(F, E[CTL], E[c], A["top"]), **{k: cmp(F, E[CTL], E[c], v) for k, v in A["rc"].items()}}
            r["bands"][name] = {"cand": list(c), **{b[0]: x for b, x in zip(BANDS, bs)}}
            r["segments"][name] = {"cand": list(c), **sg}
            print(f"| {name} {key(c)} | " + " | ".join(cz(x) for x in bs) + f" | {cz(sg['top'])} | {cz(sg['any'])} | "
                  + " | ".join(cz(sg[k]) for k in A["rc"] if k != "any") + " |")
        r["band_optimum"] = {}
        for bn, lo, hi in BANDS:
            bm = (A["n"] >= lo) & (A["n"] <= hi)
            r["band_optimum"][bn] = {"rows": int(bm.sum()), **{f: {"opt": F.optimum(E, cands(fam=f), bm)[1],
                                     "boot": list(SG.ci([c[1] for c in F.boot(E, cands(fam=f), bm, BOOT)]))} for f in ("a", "b", "c")}}
            print(f"- {bn} ({int(bm.sum())} rows): own optimum " + "; ".join(
                f"{f} {v['opt']:g} [{v['boot'][0]:g}, {v['boot'][1]:g}]" for f, v in r["band_optimum"][bn].items() if f in FAM))
        r["segment_rows"] = {"top": int(A["top"].sum()), **{k: int(v.sum()) for k, v in A["rc"].items()}}
        print("- segment rows:", r["segment_rows"])
        res[pos] = r
        if reg and pos == "WR":
            slim = lambda f: {"cells": {k: {"pct": v["pct"], "z": v["z"], "seasons": v["seasons"]} for k, v in r["cells"].items()  # noqa: E731
                                        if k.startswith(f)}, **r["fam"][f]}
            reg.record(IDEA, "share_family_a_l4", slim("a"))
            reg.record(IDEA, "share_family_b_decay", slim("b"))
            reg.record(IDEA, "share_family_c_l6", slim("c"))
            reg.record(IDEA, "share_nested_all", r["nested_all"])
            reg.record(IDEA, "share_games_bands", {"cells": r["bands"], "own_optimum": r["band_optimum"]})
            reg.record(IDEA, "share_top36_and_role_change", {"cells": r["segments"], "rows": r["segment_rows"],
                       "note": "qb/team = the trigger's own row tests; return/mate/jump share-level proxies; caller not computable"})
        if reg and pos == "TE":
            reg.record(IDEA, "share_te_diag", {"cells": {k: {"pct": v["pct"], "z": v["z"]} for k, v in r["cells"].items()},
                                               "fam": r["fam"], "nested_all": r["nested_all"]})
    (RC.WORK / "share.json").write_text(json.dumps(res, indent=1, default=float))


# ---------------------------------------------------------------- Base points
def point_cells():
    """Control, F*, each family's best first; then the rest of the grid, family by family."""
    s = json.loads((RC.WORK / "share.json").read_text())["WR"]
    first = [CTL, tuple(s["nested_all"]["fstar"])] + [tuple(s["fam"][f]["optimum"]) for f in ("a", "b", "c")]
    first += [(f, s["fam"][f]["plateau_centre"]) for f in ("a", "b", "c") if (f, s["fam"][f]["plateau_centre"]) in cands()]
    rest = [("a", 0.5), ("b", 2), ("b", 4), ("c", 0.5), ("a", 0.4), ("b", 8), ("a", 0.1), ("a", 0.7), ("c", 0.25), ("b", 3),
            ("a", 1.0), ("b", 1), ("c", 1.0), ("b", 20)]
    out = []
    for c in first + rest + cands():
        if c not in out:
            out.append(c)
    return out


def vol_for(L, c):
    out = L.vol.copy()
    for i, e in L.roles.items():
        if np.isnan(out[i]) or not is_wr(L.rows, L.roles, i) or len(e["sea"]) < STEP:
            continue
        out[i] += (cand_share(e, c) - control_share(e)[0]) * e["T"] * e["mf"] * e["ppt"]
    return out


def points(i, n, limit=None):
    import champ_grid as CG
    L = CG.Lab()
    f = RC.WORK / f"wr_preds_p{i}of{n}.npz"
    preds = dict(np.load(f)) if f.exists() else {}
    todo = [c for j, c in enumerate(point_cells()[:limit]) if j % n == i]
    for c in todo:
        if key(c) in preds:
            continue
        preds[key(c)] = L.run(key(c), override={"vol": vol_for(L, c)}, positions=("WR",)).astype(np.float32)
        preds["vol_" + key(c)] = vol_for(L, c).astype(np.float32)
        np.savez_compressed(f, **preds)


def load_preds():
    out = {}
    for f in sorted(RC.WORK.glob("wr_preds_*.npz")):
        z = np.load(f)
        out.update({k: z[k].astype(float) for k in z.files})
    return out


def pick_weeks(M, pred, idx):
    """Per week: (pairs, hits, close pairs, close hits) in the control's top 36 WR."""
    import pairwise
    by = {}
    for i in idx:
        by.setdefault((int(M["season"][i]), int(M["week"][i])), []).append(((0,), float(pred[i]), float(M["actual"][i])))
    out = {}
    for g, rs in by.items():
        h = pairwise.hit_rate(rs)
        out[g] = (h["pairs"], (h["hit"] or 0) * h["pairs"], h["close_pairs"], (h["close_hit"] or 0) * h["close_pairs"])
    return out


def pick_delta(M, base, pred, idx, rng):
    a, b = pick_weeks(M, base, idx), pick_weeks(M, pred, idx)
    wk = sorted(a)
    A, B = np.array([a[g] for g in wk], float), np.array([b[g] for g in wk], float)
    rate = lambda X, k: X[:, k + 1].sum() / X[:, k].sum()  # noqa: E731
    out = {}
    draws = rng.integers(0, len(wk), size=(500, len(wk)))
    for name, k in (("all", 0), ("close", 2)):
        d = rate(B, k) - rate(A, k)
        bs = [rate(B[r], k) - rate(A[r], k) for r in draws]
        out[name] = {"today": float(rate(A, k)), "delta": float(d), "se": float(np.std(bs)), "pairs": int(A[:, k].sum())}
    return out


def ptable(rec=False):
    reg = P.Registry(REG) if rec else None
    M = dict(np.load(RC.WORK / "sg_meta.npz"))
    preds = load_preds()
    rows, roles = load_rows(), RC.load_roles()
    rc = role_change(rows, roles)
    S = json.loads((RC.WORK / "share.json").read_text())["WR"]
    fstar = tuple(S["nested_all"]["fstar"])
    cl = np.array([f"{s}|{w}|{t}" for s, w, t in zip(M["season"], M["week"], M["team"])])
    F = SG.Frame(M["season"], cl)
    base, act = M["base"], M["actual"]
    m = M["graded"] & (M["pos"] == "WR") & ~np.isnan(base) & np.isin(M["season"], T)
    eb = np.abs(base - act)
    idx = np.where(m & M["top"])[0]
    rng = np.random.default_rng(20261225)
    res = {"rows": int(m.sum()), "cells": {}}
    done = [c for c in point_cells() if key(c) in preds]
    print(f"\n## Base points (own_model refitted every week, WR): {int(m.sum())} graded rows; MAE today "
          f"{F.score(eb, m, T):.4f}; {len(done)} cells refitted")
    print("| Cell | close pairs, pick-right | all pairs | Base MAE 2021-26 | " + " | ".join(str(s) for s in T)
          + " | top 36 | role change | moved 0.05+ |\n|---|---|---|---|" + "---|" * (len(T) + 3))
    E = {}
    for c in done:
        p = preds[key(c)]
        if c == CTL:
            res["control_max_diff"] = float(np.nanmax(np.abs(p[m] - base[m])))
            p = base
        E[c] = np.abs(p - act)
        x = cmp(F, eb, E[c], m)
        moved = m & (np.abs(preds["vol_" + key(c)] - preds.get("vol_" + key(CTL), preds["vol_" + key(c)])) >= 0.05)
        sub = {"top": cmp(F, eb, E[c], m & M["top"]), "role": cmp(F, eb, E[c], m & rc["any"]),
               "moved": cmp(F, eb, E[c], moved) if moved.any() else None}
        pk = pick_delta(M, base, p, idx, rng)
        res["cells"][key(c)] = {"all": x, **sub, "pick": pk}
        tag = " = today" if c == CTL else (" = F*" if c == fstar else "")
        print(f"| {FAM[c[0]]} {c[1]:g}{tag} | {100 * pk['close']['delta']:+.2f} pts (SE {100 * pk['close']['se']:.2f}) | "
              f"{100 * pk['all']['delta']:+.2f} (SE {100 * pk['all']['se']:.2f}) | {cz(x, 3)} | {season_cells(x)} | "
              f"{cz(sub['top'], 3)} | {cz(sub['role'], 3)} | {cz(sub['moved'], 3)} |")
    print(f"control refit vs Base as served: max diff {res.get('control_max_diff')}")
    h0 = pick_delta(M, base, base, idx, rng)
    res["pick_today"] = h0
    print(f"pick-right today: close {100 * h0['close']['today']:.2f}% of {h0['close']['pairs']} pairs; all "
          f"{100 * h0['all']['today']:.2f}% of {h0['all']['pairs']}")
    if len(E) > 1:
        err, picks = F.nested(E, list(E), m)
        nest = cmp(F, eb, np.where(np.isnan(err), eb, err), m, T[1:])
        res["nested"] = {"picks": {int(s): list(c) for s, c in picks.items()}, "score": nest}
        print("Base-nested pick (never selects): " + ", ".join(f"{s} {key(c)}" for s, c in picks.items()) + f"; 2022-26 {cz(nest)}")
    # the gate, exactly as registered
    nz = S["nested_all"]["score"]
    g = {"fstar": list(fstar), "fstar_is_today": fstar == CTL, "nested_gain_pct": nz["pct"], "nested_z": nz["z"]}
    if fstar in E and fstar != CTL:
        c = res["cells"][key(fstar)]
        g.update(base_pooled_z=c["all"]["z"], base_top36_z=c["top"]["z"], base_role_change_z=c["role"]["z"])
    base_ok = all(g.get(k) is not None and g[k] >= -1 for k in ("base_pooled_z", "base_top36_z", "base_role_change_z"))
    if g["fstar_is_today"] or nz["gain"] <= 0 or nz["z"] < 1 or (fstar in E and not base_ok):
        g["call"] = "FAIL"
    elif nz["z"] < 2:
        g["call"] = "WATCH"
    else:
        g["call"] = "PASS" if base_ok else "INCOMPLETE (F* not refitted)"
    res["gate"] = g
    print("GATE:", json.dumps(g))
    (RC.WORK / "points.json").write_text(json.dumps(res, indent=1, default=float))
    stage1 = {"gate": g["call"], "fstar": {"family": fstar[0], "param": fstar[1], "label": f"{FAM[fstar[0]]} {fstar[1]:g}"},
              "nested_picks": S["nested_all"]["picks"], "gate_numbers": g, "nested_share_by_season": nz["seasons"],
              "family_bests": {f: {"optimum": S["fam"][f]["optimum"][1], "boot_5_95": S["fam"][f]["boot_5_95"],
                                   "plateau_centre": S["fam"][f]["plateau_centre"], "nested_picks": S["fam"][f]["picks"],
                                   "optimum_share_gain": S["fam"][f]["optimum_vs_control"]["pct"],
                                   "optimum_share_z": S["fam"][f]["optimum_vs_control"]["z"]} for f in ("a", "b", "c")},
              "base": {k: {"pct": v["all"]["pct"], "z": v["all"]["z"], "close_pick_delta": v["pick"]["close"]["delta"],
                           "close_pick_se": v["pick"]["close"]["se"]} for k, v in res["cells"].items()},
              "step": STEP, "control": list(CTL), "extensions": {k: list(v) for k, v in EXT.items()}}
    (RC.WORK / "stage1.json").write_text(json.dumps(stage1, indent=1, default=float))
    if reg:
        slim = {k: {"pct": v["all"]["pct"], "z": v["all"]["z"], "seasons": v["all"]["seasons"],
                    "top36_z": v["top"]["z"], "role_z": v["role"]["z"], "pick": v["pick"]} for k, v in res["cells"].items()}
        reg.record(IDEA, "base_points_cells", {"control_max_diff": res.get("control_max_diff"), "cells": slim})
        reg.record(IDEA, "base_points_nested", res.get("nested"))
        reg.record(IDEA, "stage1_gate", g)
        if g["call"] == "FAIL":
            reg.record(IDEA, "served_nested_pick", {"result": "no form passes stage 1", **g})


def named():
    M = dict(np.load(RC.WORK / "sg_meta.npz"))
    rows, roles = load_rows(), RC.load_roles()
    S = json.loads((RC.WORK / "share.json").read_text())["WR"]
    show = [("F*", tuple(S["nested_all"]["fstar"]))] + [(f"best {f}", tuple(S["fam"][f]["optimum"])) for f in ("a", "b", "c")]
    wk = max(rows[i]["week"] for i in roles if rows[i]["season"] == 2026 and is_wr(rows, roles, i))
    ids = [i for i in roles if rows[i]["season"] == 2026 and rows[i]["week"] == wk and is_wr(rows, roles, i)
           and not np.isnan(M["base"][i])]
    ids = sorted(ids, key=lambda j: (-M["base"][j], j))[:36]
    print(f"\n## 2026 Week {wk}: top 36 WR by Base, expected targets (share x projected team targets)")
    print("| WR | team | season games | today | " + " | ".join(f"{n} {key(c)}" for n, c in show) + " |\n|---|---|---|---|" + "---|" * len(show))
    mv = {n: [] for n, _ in show}
    out = []
    for i in ids:
        e = roles[i]
        t0 = control_share(e)[0] * e["T"]
        line = [rows[i]["name"], rows[i]["team"], len(e["sea"]), round(t0, 2)]
        for n, c in show:
            d = cand_share(e, c) * e["T"] - t0
            mv[n].append((abs(d), d, rows[i]["name"]))
            line.append(round(d, 2))
        out.append(line)
        print(f"| {line[0]} | {line[1]} | {line[2]} | {line[3]:.1f} | " + " | ".join(f"{x:+.2f}" for x in line[4:]) + " |")
    summ = {}
    for n, c in show:
        big = sorted(mv[n], reverse=True)[:3]
        summ[n] = {"cand": key(c), "moved_0.3": sum(1 for a, _, _ in mv[n] if a >= 0.3),
                   "largest": [[nm, round(d, 2)] for _, d, nm in big]}
        print(f"- {n} {key(c)}: {summ[n]['moved_0.3']} of {len(ids)} move 0.3+ targets; largest " +
              ", ".join(f"{nm} {d:+.2f}" for _, d, nm in big))
    (RC.WORK / "named.json").write_text(json.dumps({"week": wk, "rows": out, "summary": summ}, indent=1))


def extend(spec):
    """extend '{"a": [0.0, 0.05]}': register the extension (before it is scored) and save it for the next runs."""
    add = json.loads(spec)
    reg = P.Registry(REG)
    cur = {k: list(v) for k, v in EXT.items()}
    for f, xs in add.items():
        cur[f] = sorted(set(cur[f]) | set(xs))
    reg.register(IDEA, "share_extension_" + "_".join(f"{f}{'-'.join(f'{x:g}' for x in xs)}" for f, xs in add.items()),
                 f"Stage 1 grid extension (a family's best sat on its grid edge; derivation_protocol 3), registered before "
                 f"it is scored: {json.dumps(add)}. The cells join that family's three readings and the nested pick over "
                 f"all candidates, under the same rule as the 29.", primary=False)
    EXT_FILE.write_text(json.dumps(cur))
    print("registered", add)


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "parity":
        parity()
    elif a == "dump":
        dump()
    elif a == "meta":
        meta()
    elif a == "share":
        share("rec" in sys.argv)
    elif a == "points":
        points(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else None)
    elif a == "ptable":
        ptable("rec" in sys.argv)
    elif a == "named":
        named()
    elif a == "extend":
        extend(sys.argv[2])
