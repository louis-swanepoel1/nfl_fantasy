"""WR carry-over share, stage 1 (owner, 25 Dec 2026: "I believe recent targets matter"; the lead left by
reports/wr_recent_weight.md): at a WR's games 3..k of a season, does keeping last season's games in his target share
longer predict his next game's share, and the Base WR number, better than today's? reports/wr_carryover_share.md,
registry reports/registry/wr_carryover_share.jsonl (registered and committed before any score).

    RECENCY_OUT=<scratch> PY scripts/dev/wrcarry/search.py dump          # roles.json.gz with `prev` (served out_now)
    RECENCY_OUT=<scratch> PY scripts/dev/wrcarry/search.py parity        # prev vs win6, control vs served, the row set
    RECENCY_OUT=<scratch> PY scripts/dev/wrcarry/search.py share [rec]   # next-game share error, all 99 cells, nested
    RECENCY_OUT=<scratch> PY scripts/dev/wrcarry/search.py points i n    # Base refits, chunk i of n
    RECENCY_OUT=<scratch> PY scripts/dev/wrcarry/search.py ptable [rec]  # Base MAE, pick-right, the gate, stage1.json
    RECENCY_OUT=<scratch> PY scripts/dev/wrcarry/search.py named [rec]   # top-36 WRs of the latest 2026 week
    PY scripts/dev/wrcarry/search.py extend '[["q", 8]]'                 # register a grid extension before scoring it

Offline, numpy; nothing here is read by a build. It reuses scripts/dev/wrrecent/search.py (the dump with rule 3's
out_now as served, control_share, cmp, the Base refit and the pick-right reading).

Control (scores 0): under 3 healthy season games the 4-game window alone; from the 3rd 0.25 R4 + 0.75 S. Candidates
(rows under 3 games identical; a WR with no game last season identical in p and q):
  ("w", x, k)     3<=n<=k: x R6 + (1-x) S          R6 = model.role's window at 6 games, last season's fill x0.5
  ("p", c, k, L)  3<=n<=k: 0.25 R4 + 0.75 S', S' = (sum q s + f c sum_{j<=L} q_j P_j) / (sum q + f c sum_{j<=L} q_j),
                  f = (k+1-n)/(k-2)
  ("q", kappa)    n>=3:    0.25 R4 + 0.75 S', S' = (sum q s + kappa Pbar) / (sum q + kappa); Pbar needs 4+ games
"""
from __future__ import annotations

import gzip
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("wrrecent_search", HERE.parent / "wrrecent" / "search.py")
W = importlib.util.module_from_spec(_spec)
sys.modules["wrrecent_search"] = W
_spec.loader.exec_module(W)
RC, SG, P, T = W.RC, W.SG, W.P, W.T

REG = RC.ROOT / "reports" / "registry" / "wr_carryover_share.jsonl"
IDEA = "wr_carryover_share"
STEP = 3
CTL = ("ctl",)
LEAD = ("w", 1.0, 5)
WX, WK = (0.25, 0.40, 0.50, 0.60, 0.75, 0.85, 1.0), (3, 4, 5, 6, 8)
PC, PK, PL = (0.15, 0.25, 0.40, 0.50, 0.75, 1.0, 1.5), (4, 5, 6, 8), (4, 8)
QK = (0.25, 0.5, 1, 1.5, 2, 3, 4, 6)
EXT_FILE = HERE / "extensions.json"          # written by `extend`, so the registered extension is the scored one
EXT = [tuple(c) for c in json.loads(EXT_FILE.read_text())] if EXT_FILE.exists() else []
FAM = {"w": "(w) 6-game window to game k", "p": "(p) last season fading", "q": "(q) last season pseudo-games"}
BANDS = (("game 3", 3, 3), ("game 4", 4, 4), ("game 5", 5, 5), ("games 6-8", 6, 8), ("games 9+", 9, 99))
BOOT = 300
PREV_MAX = 17


def grid(fam=None):
    out = []
    if fam in (None, "w"):
        out += [("w", x, k) for k in WK for x in WX]
    if fam in (None, "p"):
        out += [("p", c, k, L) for L in PL for k in PK for c in PC]
    if fam in (None, "q"):
        out += [("q", k) for k in QK]
    return out


def cands(fam=None, ext=True):
    out = grid(fam)
    return out + [c for c in EXT if ext and fam in (None, c[0]) and c not in out]


def key(c):
    return "|".join([c[0]] + [f"{x:g}" for x in c[1:]])


def label(c):
    if c == CTL:
        return "today"
    if c[0] == "w":
        return f"(w) {c[1]:g} R6 to game {c[2]}"
    if c[0] == "p":
        return f"(p) c {c[1]:g}, to game {c[2]}, last {c[3]}"
    return f"(q) kappa {c[1]:g}"


# ---------------------------------------------------------------- the dump: wrrecent's, plus last season's games
def dump():
    rows = W.load_rows()
    import dump_roles as DR
    import model
    DR.freeze()
    U = DR.universe()
    DR.Ctx = W.served_ctx()
    DR.Ctx.U = U
    last, orig = {}, model.role

    def rec(d, gsis, name, team, before=None, prev=None, out_now=None):
        last.update(g=gsis, name=name, team=team, prev=prev)
        return orig(d, gsis, name, team, before, prev=prev, out_now=out_now)

    model.role = rec
    out = {}
    for i, s, w, ctx, prof, x in DR.profiles(U, rows):
        r = prof["role"]
        proj = ctx.tm.project(prof["team"], w)
        sea = [g for g in r["games"] if g["healthy"] and g["season"] == s]
        rpos = next((g["row"].get("position") for g in r["games"] if g.get("row")), None)
        prev, same = [], None
        pd, g = last.get("prev"), last.get("g")
        if pd is not None and g:                 # exactly as model.role's fill takes them
            pteam = pd.last_team.get(g, last["team"])
            pg = model.player_games(pd, g, last["name"], pteam)
            model._mark_noise(pd, pg, g, pteam, pd.week, set())
            fill = [a for a in pg if a["healthy"] and (model.NOISE_WEIGHT > 0 or not a["noise"])][:PREV_MAX]
            prev = [[round(a["share"], 5), model.noise_weight(a, rpos), a["week"]] for a in fill]
            same = pteam == last["team"] if fill else None
        out[i] = {"T": round(proj.get("tgt") or 0.0, 4), "C": round(proj.get("car") or 0.0, 4),
                  "mf": round(x.get("matchup", 1.0), 5), "ppt": round(prof["ppt"], 5), "ppc": round(prof["ppc"], 5),
                  "rpos": rpos, "share": round(r["share"], 6), "cshare": round(r["carry_share"], 6),
                  "exp": round(x["exp_pts"], 4),
                  "win": [[round(g["share"], 5), round(g["carry_share"], 5), round(k, 4), g["season"] == s]
                          for g, k in zip(r["window"], r["weights"])],
                  **{f"win{n}": v for n, v in prof.get("_alt_windows", {}).items()},
                  "sea": [[round(g["share"], 5), round(g["carry_share"], 5), model.noise_weight(g, prof["pos"]),
                           g["week"]] for g in sea],
                  "prev": prev, "same": same}
        if w == 2 and len(out) % 50 == 0:
            print(s, len(out), flush=True)
    (RC.WORK / "roles.json.gz").write_bytes(gzip.compress(json.dumps(out).encode(), 6))
    print(len(out), "rows")


# ---------------------------------------------------------------- primitives and candidates, vectorised
def prims(roles, ids):
    Ls = sorted(set(PL) | {x[3] for x in EXT if x[0] == "p"})
    k = ["R4", "S", "R6", "n", "Q", "QS", "pbar", "m", "ctl", "same"] + [f"pq{L}" for L in Ls] + [f"pqs{L}" for L in Ls]
    c = {a: [] for a in k}
    nan = float("nan")
    for i in ids:
        e = roles[i]
        R, Rc, S, Sc, n = RC.parts(e)
        R6 = W.win_share(e.get("win6") or [])
        q = [g[2] for g in e["sea"]]
        pv = e.get("prev") or []
        c["R4"].append(nan if R is None else R), c["S"].append(nan if S is None else S)
        c["R6"].append(nan if R6 is None else R6), c["n"].append(n)
        c["Q"].append(sum(q)), c["QS"].append(sum(a * g[0] for a, g in zip(q, e["sea"])))
        for L in Ls:
            c[f"pq{L}"].append(sum(g[1] for g in pv[:L])), c[f"pqs{L}"].append(sum(g[1] * g[0] for g in pv[:L]))
        pb = RC.wmean([g[0] for g in pv], [g[1] for g in pv]) if pv else None
        c["pbar"].append(nan if pb is None else pb), c["m"].append(len(pv))
        c["ctl"].append(W.control_share(e)[0])
        c["same"].append(-1 if e.get("same") is None else int(e["same"]))
    return {a: np.array(v, float) for a, v in c.items()}


def cand(Pm, c):
    """A candidate's target share for every row of Pm; exactly the control wherever it does not apply."""
    out, n = Pm["ctl"].copy(), Pm["n"]
    if c == CTL:
        return out
    with np.errstate(invalid="ignore", divide="ignore"):
        if c[0] == "w":
            x, k = c[1], c[2]
            m = (n >= STEP) & (n <= k) & ~np.isnan(Pm["R6"])
            new = x * Pm["R6"] + (1 - x) * Pm["S"]
        elif c[0] == "p":
            cc, k, L = c[1], c[2], c[3]
            pq, pqs = Pm[f"pq{L}"], Pm[f"pqs{L}"]
            m = (n >= STEP) & (n <= k) & (pq > 0)
            f = (k + 1 - n) / (k - 2)
            new = 0.25 * Pm["R4"] + 0.75 * (Pm["QS"] + f * cc * pqs) / (Pm["Q"] + f * cc * pq)
        else:
            kap = c[1]
            m = (n >= STEP) & (Pm["m"] >= 4)
            new = 0.25 * Pm["R4"] + 0.75 * (Pm["QS"] + kap * Pm["pbar"]) / (Pm["Q"] + kap)
    m &= ~np.isnan(new)
    out[m] = new[m]
    return out


def changes(Pm, c):
    """The rows a candidate can change."""
    n = Pm["n"]
    if c[0] == "w":
        return (n >= STEP) & (n <= c[2])
    if c[0] == "p":
        return (n >= STEP) & (n <= c[2]) & (Pm[f"pq{c[3]}"] > 0)
    if c[0] == "q":
        return (n >= STEP) & (Pm["m"] >= 4)
    return np.zeros(len(n), bool)


# ---------------------------------------------------------------- parity
def parity():
    import model
    assert model.SEASON_SHARE_BY_GAMES["WR"] == (0.75, STEP) and model.SHARE_SPLIT_TUNED
    rows, roles = W.load_rows(), RC.load_roles()
    out = {}
    for pos in ("WR", "TE"):
        ids = [i for i in roles if rows[i]["pos"] == pos]
        d = max(abs(W.control_share(roles[i])[0] - roles[i]["share"]) for i in ids)
        worst, nrow, nent, short = 0.0, 0, 0, 0
        for i in ids:
            e = roles[i]
            n = len(e["sea"])
            if not (3 <= n <= 5) or not W.is_wr(rows, roles, i, pos):
                continue
            nrow += 1
            fill = e["win6"][n:]
            if len(fill) > len(e["prev"]):
                short += 1
            for j, (g, p) in enumerate(zip(fill, e["prev"])):
                wt = (6 - n - j) * 0.5 * p[1]
                worst = max(worst, abs(g[0] - p[0]), abs(g[2] - wt))
                nent += 1
            # the fill never holds more than prev offers, and prev's first (6 - n) are all there
            if len(fill) < min(6 - n, len(e["prev"])):
                short += 1
        out[pos] = {"rows": len(ids), "control_vs_served_max_share_diff": d, "rows_n3to5": nrow,
                    "prev_vs_win6_entries": nent, "prev_vs_win6_max_diff": worst, "length_mismatch_rows": short}
        print(pos, json.dumps(out[pos]))
    old = Path(str(RC.WORK).replace("wrcarry", "wrrecent")) / "roles.json.gz"
    if old.exists():
        o = {int(k): v for k, v in json.loads(gzip.decompress(old.read_bytes())).items()}
        same = set(o) == set(roles)
        f = ("T", "mf", "ppt", "share", "cshare", "exp", "win", "win6", "sea", "rpos")
        diff = sum(1 for i in roles if i in o and any(o[i].get(k) != roles[i].get(k) for k in f))
        out["vs_wrrecent_dump"] = {"same_row_keys": same, "rows": len(roles), "rows_differing_in_shared_fields": diff}
        print("vs wrrecent's dump:", json.dumps(out["vs_wrrecent_dump"]))
    (RC.WORK / "parity.json").write_text(json.dumps(out, indent=1))


# ---------------------------------------------------------------- share level
def load_share(pos):
    A = W.load_share(pos)
    roles = RC.load_roles()
    A["P"] = Pm = prims(roles, A["i"])
    A["E"] = {c: np.abs(cand(Pm, c) - A["y"]) for c in [CTL] + cands()}
    A["week"] = np.array([int(x.split("|")[1]) for x in A["cl"]])
    return A


def par(cs, j):
    return [c[j] for c in cs if len(c) > j]


def readings(F, E, cs, mask):
    """Nested pick, pooled optimum + bootstrap interval, plateau (cells within 1 SE of the best) for a set of cells."""
    err, picks = F.nested(E, [CTL] + cs, mask)
    nest = W.cmp(F, E[CTL], np.where(np.isnan(err), E[CTL], err), mask, T[1:])
    opt = F.optimum(E, cs, mask)
    bt = F.boot(E, cs, mask, BOOT)
    best, keep = F.plateau(E, cs, mask)
    names = {"w": ("x", "k"), "p": ("c", "k", "L"), "q": ("kappa",)}
    out = {"picks": {int(s): list(c) for s, c in picks.items()}, "nested": nest, "optimum": list(opt),
           "optimum_vs_control": W.cmp(F, E[CTL], E[opt], mask), "plateau_cells": len(keep), "cells": len(cs),
           "boot_argmin_share": {key(c): bt.count(c) / len(bt) for c in sorted(set(bt), key=lambda c: -bt.count(c))[:6]}}
    fams = {c[0] for c in cs}
    if len(fams) == 1:
        for j, nm in enumerate(names[cs[0][0]], 1):
            out[nm] = {"optimum": opt[j], "boot_5_95": list(SG.ci(par(bt, j))),
                       "plateau": [min(par(keep, j)), max(par(keep, j))], "plateau_centre": float(np.median(par(keep, j)))}
    else:
        out["boot_family_share"] = {f: sum(1 for c in bt if c[0] == f) / len(bt) for f in sorted(fams)}
        out["plateau_family_cells"] = {f: sum(1 for c in keep if c[0] == f) for f in sorted(fams)}
        kb, kp = [c[2] for c in bt if c[0] in "wp"], [c[2] for c in keep if c[0] in "wp"]
        out["k"] = {"boot_5_95": list(SG.ci(kb)) if kb else None, "boot_median": float(np.median(kb)) if kb else None,
                    "plateau": [min(kp), max(kp)] if kp else None, "plateau_centre": float(np.median(kp)) if kp else None}
    return out


def share(rec=False):
    reg = P.Registry(REG) if rec else None
    res = {}
    for pos in ("WR", "TE"):
        A = load_share(pos)
        F = SG.Frame(A["season"], A["cl"])
        E, Pm, m = A["E"], A["P"], np.ones(len(A["y"]), bool)
        cs = cands()
        print(f"\n## {pos} target share, next game: {len(A['y'])} rows with {STEP}+ healthy season games "
              f"({A['few']} more under {STEP}: identical under every form); share MAE today {F.score(E[CTL], m, T):.5f}; "
              f"control vs wrrecent's cell a 0.25: {float(np.max(np.abs(E[CTL] - A['E'].get(W.CTL, E[CTL])))):.1e}")
        print("| Cell | rows changed | 2021-26 | " + " | ".join(str(s) for s in T) + " |\n|---|---|---|" + "---|" * len(T))
        r = {"rows": int(len(A["y"])), "under_step": A["few"], "cells": {}, "fam": {},
             "rows_by_season": {int(s): int((A["season"] == s).sum()) for s in T}}
        x = W.cmp(F, E[CTL], E[CTL], m)
        r["cells"]["ctl"] = x
        print(f"| today (control) | 0 | {W.cz(x)} | {W.season_cells(x)} |")
        for c in cs:
            x = W.cmp(F, E[CTL], E[c], m)
            x["changed"] = int((np.abs(E[c] - E[CTL]) > 0).sum())
            r["cells"][key(c)] = x
            print(f"| {label(c)}{' (ext)' if c in EXT and c not in grid() else ''}{' = lead' if c == LEAD else ''} | "
                  f"{x['changed']} | {W.cz(x)} | {W.season_cells(x)} |")
        for f in ("w", "p", "q"):
            q = r["fam"][f] = readings(F, E, cands(f), m)
            print(f"- {FAM[f]}: nested picks " + ", ".join(f"{s} {key(tuple(c))}" for s, c in q["picks"].items())
                  + f" -> 2022-26 {W.cz(q['nested'], 3)}; pooled optimum {key(tuple(q['optimum']))} {W.cz(q['optimum_vs_control'])}; "
                  + "; ".join(f"{nm} boot 5-95% {q[nm]['boot_5_95'][0]:g} to {q[nm]['boot_5_95'][1]:g}, plateau "
                              f"{q[nm]['plateau'][0]:g} to {q[nm]['plateau'][1]:g} (centre {q[nm]['plateau_centre']:g})"
                              for nm in ("x", "k", "c", "L", "kappa") if nm in q)
                  + f"; plateau {q['plateau_cells']} of {q['cells']} cells; bootstrap argmins {q['boot_argmin_share']}")
        q = readings(F, E, cs, m)
        fstar = tuple(q["picks"][2026])
        r["nested_all"] = {**q, "score": q["nested"], "fstar": list(fstar)}
        print(f"- nested over all {len(cs)} (+ control): picks " + ", ".join(f"{s} {key(tuple(c))}" for s, c in q["picks"].items())
              + f"; 2022-26 {W.cz(q['nested'], 3)}; by season " + W.season_cells(q["nested"], T[1:]) + f"; F* = {label(fstar)}")
        print(f"- all cells: pooled optimum {key(tuple(q['optimum']))} {W.cz(q['optimum_vs_control'])}; bootstrap family share "
              f"{q['boot_family_share']}, argmins {q['boot_argmin_share']}; plateau {q['plateau_cells']} cells "
              f"{q['plateau_family_cells']}; k: {q['k']}")
        lead = W.cmp(F, E[CTL], E[LEAD], m)
        r["lead"] = {"all": lead, "rows_3_to_5": W.cmp(F, E[CTL], E[LEAD], (A["n"] >= 3) & (A["n"] <= 5))}
        print(f"- the lead {label(LEAD)}: all rows {W.cz(lead, 3)}; by season {W.season_cells(lead)}; its rows (games 3-5) "
              f"{W.cz(r['lead']['rows_3_to_5'])}; by season {W.season_cells(r['lead']['rows_3_to_5'])}")
        show = [("F*", fstar)] + [(f"best {f}", tuple(r["fam"][f]["optimum"])) for f in ("w", "p", "q")] + [("lead", LEAD)]
        has = Pm["m"] > 0
        segs = [(b[0], (A["n"] >= b[1]) & (A["n"] <= b[2])) for b in BANDS] + [
            ("has last season", has), ("no last season", ~has), ("same team", Pm["same"] == 1),
            ("changed team", Pm["same"] == 0), ("top 36", A["top"]),
            ("changed team, games 3-5", (Pm["same"] == 0) & (A["n"] <= 5)), ("same team, games 3-5", (Pm["same"] == 1) & (A["n"] <= 5))]
        r["segment_rows"] = {nm: {"rows": int(k.sum()), "rows_2026": int((k & (A["season"] == 2026)).sum())} for nm, k in segs}
        r["bands"] = {}
        print("| Segment | rows (2026) | " + " | ".join(f"{n} {key(c)}" for n, c in show) + " |\n|---|---|" + "---|" * len(show))
        for nm, k in segs:
            line = {n: W.cmp(F, E[CTL], E[c], k) for n, c in show}
            l25 = {n: W.cmp(F, E[CTL], E[c], k, T[:-1]) for n, c in show}
            r["bands"][nm] = {"cells": {n: key(c) for n, c in show}, "2021-26": line, "2021-25": l25}
            thin = " THIN" if k.sum() < 300 else ""
            print(f"| {nm}{thin} | {int(k.sum())} ({r['segment_rows'][nm]['rows_2026']}) | " + " | ".join(W.cz(line[n]) for n, _ in show) + " |")
            if nm.startswith("games"):
                print(f"| {nm}, 2021-25 only | {int((k & (A['season'] < 2026)).sum())} | " + " | ".join(W.cz(l25[n]) for n, _ in show) + " |")
        res[pos] = r
        slim = lambda f: {"cells": {k: {"pct": v["pct"], "z": v["z"], "seasons": v["seasons"]} for k, v in r["cells"].items()  # noqa: E731
                                    if k.startswith(f + "|")}, **r["fam"][f]}
        if reg and pos == "WR":
            reg.record(IDEA, "share_family_w_l6_to_k", slim("w"))
            reg.record(IDEA, "share_family_p_prev_fade", slim("p"))
            reg.record(IDEA, "share_family_q_pseudo", slim("q"))
            reg.record(IDEA, "share_nested_all", {**r["nested_all"], "note": "control is among the options (gate 1)"})
            reg.record(IDEA, "share_lead_w1_k5", r["lead"])
            reg.record(IDEA, "share_bands", {"rows": r["segment_rows"], "bands": {
                nm: {a: {n: (x and {"pct": x["pct"], "z": x["z"], "n": x["n"]}) for n, x in v[a].items()} for a in ("2021-26", "2021-25")}
                for nm, v in r["bands"].items()}, "cells": {n: key(c) for n, c in show}})
            for c in EXT:
                v = next((e["variant"] for e in map(json.loads, REG.read_text().splitlines())
                          if e["kind"] == "register" and e["variant"].startswith("extension_") and json.dumps(list(c)) in e["spec"]), None)
                if v:
                    reg.record(IDEA, v, {"cell": key(c), **{k: r["cells"][key(c)][k] for k in ("pct", "z", "seasons")}})
        if reg and pos == "TE":
            reg.record(IDEA, "share_te_diag", {"cells": {k: {"pct": v["pct"], "z": v["z"]} for k, v in r["cells"].items()},
                                               "fam": r["fam"], "nested_all": r["nested_all"], "lead": r["lead"]})
    (RC.WORK / "share.json").write_text(json.dumps(res, indent=1, default=float))


# ---------------------------------------------------------------- Base points
def point_cells():
    s = json.loads((RC.WORK / "share.json").read_text())["WR"]
    out = []
    for c in [CTL, tuple(s["nested_all"]["fstar"])] + [tuple(s["fam"][f]["optimum"]) for f in ("w", "p", "q")] + [LEAD]:
        c = tuple(int(x) if j >= 2 else x for j, x in enumerate(c)) if c != CTL else c
        if c not in out:
            out.append(c)
    return out


def vol_for(L, c):
    ids = [i for i, e in L.roles.items() if not np.isnan(L.vol[i]) and W.is_wr(L.rows, L.roles, i) and len(e["sea"]) >= STEP]
    Pm = prims(L.roles, ids)
    mult = np.array([L.roles[i]["T"] * L.roles[i]["mf"] * L.roles[i]["ppt"] for i in ids])
    out = L.vol.copy()
    out[np.array(ids)] += (cand(Pm, c) - Pm["ctl"]) * mult
    return out


def points(i, n):
    import champ_grid as CG
    L = CG.Lab()
    f = RC.WORK / f"wr_preds_p{i}of{n}.npz"
    preds = dict(np.load(f)) if f.exists() else {}
    for c in [c for j, c in enumerate(point_cells()) if j % n == i]:
        if key(c) in preds:
            continue
        v = vol_for(L, c)
        preds[key(c)] = L.run(key(c), override={"vol": v}, positions=("WR",)).astype(np.float32)
        preds["vol_" + key(c)] = v.astype(np.float32)
        np.savez_compressed(f, **preds)


def ptable(rec=False):
    reg = P.Registry(REG) if rec else None
    M = dict(np.load(RC.WORK / "sg_meta.npz"))
    preds = W.load_preds()
    rows, roles = W.load_rows(), RC.load_roles()
    S = json.loads((RC.WORK / "share.json").read_text())["WR"]
    cells = point_cells()
    fstar = cells[1] if len(cells) > 1 else CTL
    fstar = tuple(S["nested_all"]["fstar"])
    fstar = next((c for c in cells if key(c) == key(fstar)), fstar)
    cl = np.array([f"{s}|{w}|{t}" for s, w, t in zip(M["season"], M["week"], M["team"])])
    F = SG.Frame(M["season"], cl)
    base, act = M["base"], M["actual"]
    m = M["graded"] & (M["pos"] == "WR") & ~np.isnan(base) & np.isin(M["season"], T)
    eb = np.abs(base - act)
    idx = np.where(m & M["top"])[0]
    rng = np.random.default_rng(20261225)
    ids = sorted(roles)
    Pm = prims(roles, ids)
    wr = np.array([W.is_wr(rows, roles, i) for i in ids])
    res = {"rows": int(m.sum()), "mae_today": F.score(eb, m, T), "cells": {}}
    print(f"\n## Base points (own_model refitted every week, WR): {int(m.sum())} graded rows; MAE today {res['mae_today']:.4f}")
    v0 = preds["vol_" + key(CTL)]
    res["control_max_diff"] = float(np.nanmax(np.abs(preds[key(CTL)][m] - base[m])))
    print(f"control refit vs Base as served: max diff {res['control_max_diff']:.2e}")
    print("| Cell | close pairs, pick-right | all pairs | Base MAE 2021-26 | " + " | ".join(str(s) for s in T)
          + " | top 36 | moved 0.05+ (rows) | rows it changes (rows) |\n|---|---|---|---|" + "---|" * (len(T) + 3))
    for c in cells:
        if key(c) not in preds:
            continue
        p = base if c == CTL else preds[key(c)]
        e = np.abs(p - act)
        ch = np.zeros(len(base), bool)
        ch[np.array(ids)[changes(Pm, c) & wr]] = True
        moved = m & (np.abs(preds["vol_" + key(c)] - v0) >= 0.05)
        x = W.cmp(F, eb, e, m)
        sub = {"top": W.cmp(F, eb, e, m & M["top"]), "moved": W.cmp(F, eb, e, moved) if moved.sum() > 1 else None,
               "changes": W.cmp(F, eb, e, m & ch) if (m & ch).sum() > 1 else None}
        pk = W.pick_delta(M, base, p, idx, rng)
        res["cells"][key(c)] = {"label": label(c), "all": x, **sub, "pick": pk, "moved_rows": int(moved.sum()),
                                "changes_rows": int((m & ch).sum()),
                                "seasons_below_m2": [int(s) for s, v in x["seasons"].items() if v["z"] < -2]}
        tag = " = F*" if c == fstar else ""
        tag += " = lead" if c == LEAD else ""
        print(f"| {label(c)}{tag} | {100 * pk['close']['delta']:+.2f} pts (SE {100 * pk['close']['se']:.2f}) | "
              f"{100 * pk['all']['delta']:+.2f} (SE {100 * pk['all']['se']:.2f}) | {W.cz(x, 3)} | {W.season_cells(x)} | "
              f"{W.cz(sub['top'], 3)} | {W.cz(sub['moved'], 3)} ({int(moved.sum())}) | {W.cz(sub['changes'], 3)} ({int((m & ch).sum())}) |")
    h0 = W.pick_delta(M, base, base, idx, rng)
    res["pick_today"] = h0
    print(f"pick-right today: close {100 * h0['close']['today']:.2f}% of {h0['close']['pairs']} pairs; all "
          f"{100 * h0['all']['today']:.2f}% of {h0['all']['pairs']}")
    # the gate, exactly as registered
    nz = S["nested_all"]["score"]
    low = [int(s) for s, v in nz["seasons"].items() if v["z"] < -2]
    g = {"fstar": list(fstar), "fstar_label": label(fstar),
         "1_fstar_not_control": fstar != CTL,
         "2_nested_gain_pct": nz["pct"], "2_nested_z": nz["z"], "2_need": "gain > 0 and z >= 2 (z 1-2: watch)",
         "3_nested_seasons_below_z_m2": low, "3_need": "at most one"}
    t2 = "PASS" if nz["gain"] > 0 and nz["z"] >= 2 else ("WATCH" if nz["gain"] > 0 and nz["z"] >= 1 else "FAIL")
    tests = {"1": "PASS" if fstar != CTL else "FAIL", "2": t2, "3": "PASS" if len(low) <= 1 else "FAIL"}
    c = res["cells"].get(key(fstar)) if fstar != CTL else None
    if c:
        zs = {"pooled": c["all"]["z"], "moved": c["moved"]["z"] if c["moved"] else None, "top36": c["top"]["z"]}
        g.update({"4_base_pooled_z": zs["pooled"], "4_base_moved_z": zs["moved"], "4_base_top36_z": zs["top36"],
                  "4_base_seasons_below_z_m2": c["seasons_below_m2"], "4_need": "each z >= -1, at most one season below -2",
                  "5_close_pick_delta": c["pick"]["close"]["delta"], "5_close_pick_se": c["pick"]["close"]["se"],
                  "5_need": "delta >= -1 SE"})
        tests["4"] = "PASS" if all(z is not None and z >= -1 for z in zs.values()) and len(c["seasons_below_m2"]) <= 1 else "FAIL"
        tests["5"] = "PASS" if c["pick"]["close"]["delta"] >= -c["pick"]["close"]["se"] else "FAIL"
    else:
        tests["4"] = tests["5"] = "n/a (F* is the control)" if fstar == CTL else "NOT RUN"
    g["tests"] = tests
    vals = list(tests.values())
    g["call"] = "FAIL" if "FAIL" in vals else ("INCOMPLETE" if "NOT RUN" in vals else ("WATCH" if "WATCH" in vals else "PASS"))
    guard = sorted(set(low) | set(c["seasons_below_m2"] if c else []))
    g["season_guard"] = guard
    res["gate"] = g
    print("GATE:", json.dumps(g, default=float))
    (RC.WORK / "points.json").write_text(json.dumps(res, indent=1, default=float))
    stage1 = {"gate": g["call"], "gate_numbers": g,
              "fstar": {"cell": list(fstar), "key": key(fstar), "label": label(fstar)},
              "nested_picks": S["nested_all"]["picks"], "nested_share_2022_26": {"pct": nz["pct"], "z": nz["z"]},
              "nested_share_by_season": nz["seasons"],
              "family_bests": {f: {"optimum": S["fam"][f]["optimum"], "nested_picks": S["fam"][f]["picks"],
                                   "optimum_share_gain": S["fam"][f]["optimum_vs_control"]["pct"],
                                   "optimum_share_z": S["fam"][f]["optimum_vs_control"]["z"],
                                   "optimum_by_season": S["fam"][f]["optimum_vs_control"]["seasons"],
                                   **{k: S["fam"][f][k] for k in ("x", "k", "c", "L", "kappa") if k in S["fam"][f]}}
                               for f in ("w", "p", "q")},
              "k_all_cells": S["nested_all"]["k"], "lead": S["lead"],
              "base": {k: {"label": v["label"], "pct": v["all"]["pct"], "z": v["all"]["z"], "seasons": v["all"]["seasons"],
                           "top36_z": v["top"]["z"], "moved_z": v["moved"] and v["moved"]["z"],
                           "changes_z": v["changes"] and v["changes"]["z"], "close_pick_delta": v["pick"]["close"]["delta"],
                           "close_pick_se": v["pick"]["close"]["se"]} for k, v in res["cells"].items()},
              "base_control_max_diff": res["control_max_diff"], "base_mae_today": res["mae_today"],
              "step": STEP, "extensions": [list(c) for c in EXT], "roles": str(RC.WORK / "roles.json.gz"),
              "rows_share": S["rows"], "rows_base": res["rows"]}
    (HERE / "stage1.json").write_text(json.dumps(stage1, indent=1, default=float))
    if reg:
        slim = {k: {"pct": v["all"]["pct"], "z": v["all"]["z"], "seasons": v["all"]["seasons"], "top36_z": v["top"]["z"],
                    "moved_z": v["moved"] and v["moved"]["z"], "changes_z": v["changes"] and v["changes"]["z"],
                    "pick": v["pick"]} for k, v in res["cells"].items()}
        fk = key(fstar)
        reg.record(IDEA, "base_points_fstar", {"control_max_diff": res["control_max_diff"], "fstar": fk, **slim.get(fk, {})})
        reg.record(IDEA, "base_points_family_bests", {"cells": {k: v for k, v in slim.items() if k != fk}})
        reg.record(IDEA, "stage1_gate", g)
        if g["call"] in ("FAIL", "WATCH"):
            word = "no form passes stage 1" if g["call"] == "FAIL" else "watch list (stage 1); nothing built"
            reg.record(IDEA, "served_seedmean_nested_fstar", {"result": word, **g})
            for v in ("served_seed1", "served_seed2", "served_noise_s1_s2", "served_changed_rows", "served_te_rb_untouched"):
                reg.record(IDEA, v, {"result": f"not run (stage-1 gate {g['call']}; no Blend arm built)"})


def named(rec=False):
    M = dict(np.load(RC.WORK / "sg_meta.npz"))
    rows, roles = W.load_rows(), RC.load_roles()
    S = json.loads((RC.WORK / "share.json").read_text())["WR"]
    show = [("F*", tuple(S["nested_all"]["fstar"])), ("lead", LEAD)] + [(f"best {f}", tuple(S["fam"][f]["optimum"])) for f in ("w", "p", "q")]
    out = {}
    for wk_s in (2026,):
        wks = sorted({rows[i]["week"] for i in roles if rows[i]["season"] == wk_s and W.is_wr(rows, roles, i)})
        for wk in (wks[-1], 5):                 # the latest week; and Week 5, where the forms act (games 3-5)
            ids = [i for i in roles if rows[i]["season"] == wk_s and rows[i]["week"] == wk and W.is_wr(rows, roles, i)
                   and not np.isnan(M["base"][i])]
            ids = sorted(ids, key=lambda j: (-M["base"][j], j))[:36]
            Pm = prims(roles, ids)
            Tt = np.array([roles[i]["T"] for i in ids])
            t0 = Pm["ctl"] * Tt
            print(f"\n## 2026 Week {wk}: top 36 WR by Base, expected targets (share x projected team targets)")
            print("| WR | team | season games | today | " + " | ".join(f"{n} {key(c)}" for n, c in show) + " |\n|---|---|---|---|" + "---|" * len(show))
            D = {n: cand(Pm, c) * Tt - t0 for n, c in show}
            for j, i in enumerate(ids):
                print(f"| {rows[i]['name']} | {rows[i]['team']} | {int(Pm['n'][j])} | {t0[j]:.1f} | " + " | ".join(f"{D[n][j]:+.2f}" for n, _ in show) + " |")
            summ = {}
            for n, c in show:
                d = D[n]
                big = sorted(range(len(ids)), key=lambda j: -abs(d[j]))[:5]
                summ[n] = {"cand": key(c), "mean_abs_move": float(np.mean(np.abs(d))), "moved_0.3": int((np.abs(d) >= 0.3).sum()),
                           "moved_0.5": int((np.abs(d) >= 0.5).sum()), "largest": [[rows[ids[j]]["name"], round(float(d[j]), 2)] for j in big]}
                print(f"- {n} {key(c)}: mean move {summ[n]['mean_abs_move']:.2f} targets; {summ[n]['moved_0.3']} of {len(ids)} move 0.3+, "
                      f"{summ[n]['moved_0.5']} move 0.5+; largest " + ", ".join(f"{a} {b:+.2f}" for a, b in summ[n]["largest"]))
            out[f"2026 Week {wk}"] = summ
    (RC.WORK / "named.json").write_text(json.dumps(out, indent=1))
    if rec:
        P.Registry(REG).record(IDEA, "named_latest_week", {"stage": "stage 1 (Base rows, expected targets; no Blend replay)", **out})


def extend(spec):
    """extend '[["q", 8], ["q", 12]]': register the cells (before they are scored) and save them for the next runs."""
    add = [tuple(c) for c in json.loads(spec)]
    reg = P.Registry(REG)
    n = sum(1 for e in map(json.loads, REG.read_text().splitlines()) if e["kind"] == "register" and e["variant"].startswith("extension_"))
    reg.register(IDEA, f"extension_{n + 1}",
                 "Stage 1 grid extension (a family's best sat on an open grid edge; derivation_protocol 3), registered "
                 "before it is scored. Cells: " + "; ".join(json.dumps(list(c)) for c in add) + ". They join their family's "
                 "readings and the nested pick over all candidates, under the same rule as the 99.", primary=False)
    EXT_FILE.write_text(json.dumps([list(c) for c in EXT + [c for c in add if c not in EXT]]))
    print("registered", add)


if __name__ == "__main__":
    a = sys.argv[1]
    r = "rec" in sys.argv
    if a == "dump":
        dump()
    elif a == "parity":
        parity()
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
