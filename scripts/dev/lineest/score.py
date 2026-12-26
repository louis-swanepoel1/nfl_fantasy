"""Scores task 1's values frame against the pre-registration (idea line_estimate_live, primary
nested_pick_into_live_readers; the contract is scripts/dev/lineest/register.py). Offline; numpy. Changes nothing live.

    python scripts/dev/lineest/score.py            # score, print, write .cache/lineest/score.json
    python scripts/dev/lineest/score.py --record   # the same, and append one result line per registered variant

Stated BEFORE any score was read (nothing below is tuned on the scored rows):
  * K and DEF are scored WITH the matrix scale k (point-in-time in the frame): served = round(round(val, 1) * k, 1),
    k = 1 where the frame has none. Startable = top 12 on the served control (rank_k). kdef_unscaled is therefore the
    model's own number, round(val, 1), startable on `rank`.
  * K rows are graded when that kicker kicked for the same team in the target week; DEF rows when the week has an
    actual. `actual` is the frame's (league scoring on Sleeper's stat line where the row store has it, else nflverse).
  * SKILL = RB/WR/TE rows whose served later-week number reads the estimated line (frame group C): served =
    round(vol, 1). THIN COUNT: the registration says "fewer than 300 player-weeks change"; the count applied is the
    rows whose served number (the 0.1 the board shows) differs between control and candidate. At 300 or more SKILL gets
    a verdict; the startable subset (top 24 on the control) is the rule's subset as registered, and is named thin as a
    cell if it holds under 300 rows.
  * Loss 1: paired |control - actual| - |candidate - actual| (+ = candidate closer), SE clustered by team-game
    (`game`). Loss 2: close pairs = two rows of one origin, position and target week whose control numbers are within
    10% of the higher; a hit when the higher number scored more (half for a tie either way); clustered by target week.
    SKILL pairs are the pairs with at least one line-reading row (the other may be any served RB/WR/TE row of the
    frame; a pair of two rows that read no line cannot change).
  * Pooling: six seasons, equal weight (protocol.pooled), in every cell.
  * Rule per reader: protocol.verdict(per-season loss 1, subset = startable, the registered sound statement) adopts
    by some path AND close pairs pooled z >= -1. Run on this branch's protocol.py (the registered reading) and on
    origin/main's (owner, 25 Dec 2026, "Adopt as written (Recommended)": one season clearly worse is remembered with a
    guard, not a veto); both are reported, and where they differ the report quotes both.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE.parent))
import protocol as P  # noqa: E402
import register as RG  # noqa: E402  (the contract: SPEC, DIAG, IDEA, PRIMARY)

OUT = ROOT / ".cache" / "lineest"
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
TOP = {"K": 12, "DEF": 12, "RB": 24, "WR": 24, "TE": 24}
CLOSE = 0.10
THIN = 300
SOUND = RG.SPEC.split("SOUND: ")[1]
DIAG_VARIANT = {"closing_line_ceiling": "cl", "neutral_line": "neutral", "r_pts_only": "pts", "r_mkt_only": "mkt",
                "r_mix_only": "mix"}
READERS = ("K", "DEF", "SKILL")


def hband(h):
    return "h2-3" if h <= 3 else "h4-5"


def wband(w0):
    return "w3-6" if w0 <= 6 else ("w7-12" if w0 <= 12 else "w13-15")


def main_protocol():
    """origin/main's protocol.py, read only, as a second module (the 25 Dec season-guard rule)."""
    try:
        src = subprocess.run(["git", "show", "origin/main:scripts/protocol.py"], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout
    except Exception:
        return None
    tmp = OUT / "_protocol_main.py"
    tmp.write_text(src)
    spec = importlib.util.spec_from_file_location("protocol_main", tmp)
    m = importlib.util.module_from_spec(spec)
    sys.modules["protocol_main"] = m
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------------------------------------------- frames
def r1(x):
    return None if x is None else round(float(x), 1)


def load(reader):
    """One reader's graded rows as arrays. V[variant] = the served number; U[variant] = the unscaled / own number."""
    rows = []
    for s in SEASONS:
        rows += json.loads((OUT / f"frame_{reader}_{s}.json").read_text())["rows"]
    keep, extra = [], []
    for r in rows:
        if r.get("actual") is None:
            continue
        if reader == "K" and not r["kicked"]:
            continue
        if reader == "SKILL":
            if r["group"] == "C" and r["reads_line"]:
                keep.append(r)
            elif r["group"] == "A":
                extra.append(r)
            continue
        keep.append(r)
    variants = ("e0", "pick", "cl", "neutral", "pts", "mkt", "mix")
    F = {"s": np.array([r["s"] for r in keep]), "w0": np.array([r["w0"] for r in keep]),
         "h": np.array([r["h"] for r in keep]), "w": np.array([r["w"] for r in keep]),
         "pos": np.array([r["pos"] for r in keep]), "y": np.array([float(r["actual"]) for r in keep]),
         "game": np.array([r["game"] for r in keep]), "id": [r["id"] for r in keep],
         "name": [r.get("name") or r["id"] for r in keep], "team": [r["team"] for r in keep]}
    F["hb"] = np.array([hband(h) for h in F["h"]])
    F["wb"] = np.array([wband(w) for w in F["w0"]])
    V, U = {}, {}
    src = "vol" if reader == "SKILL" else "val"
    for v in variants:
        raw = [r[src].get(v) for r in keep]
        U[v] = np.array([np.nan if x is None else round(float(x), 1) for x in raw])
        if reader == "SKILL":
            V[v] = U[v]
        else:
            V[v] = np.array([np.nan if x is None else round(round(float(x), 1) * (r["k"] or 1.0), 1)
                             for x, r in zip(raw, keep)])
    if reader == "SKILL":
        F["start"] = np.array([r["rank"] <= TOP[r["pos"]] for r in keep])
        F["start_u"] = F["start"]
    else:
        F["start"] = np.array([r["rank_k"] <= TOP[reader] for r in keep])
        F["start_u"] = np.array([r["rank"] <= TOP[reader] for r in keep])
    return F, V, U, keep, extra


# ------------------------------------------------------------------------------------------------- loss 1: MAE
def cmp(y, a, b, cl, mask=None):
    """Paired |a - y| - |b - y| (+ = b closer), cluster-robust SE (clusters = team-games)."""
    ok = ~(np.isnan(a) | np.isnan(b))
    if mask is not None:
        ok &= mask
    y, a, b, cl = y[ok], a[ok], b[ok], cl[ok]
    n = len(y)
    if n == 0:
        return None
    la, lb = np.abs(a - y), np.abs(b - y)
    d = la - lb
    mean = float(d.mean())
    g = np.unique(cl, return_inverse=True)[1]
    G = int(g.max()) + 1
    if not d.any():
        se, z = 0.0, 0.0
    elif G < 2:
        se = z = None
    else:
        sums = np.bincount(g, weights=d - mean, minlength=G)
        se = float(np.sqrt(G / (G - 1) * (sums ** 2).sum()) / n)
        z = None if se == 0 else round(mean / se, 2)
    ma = float(la.mean())
    return {"gain": mean, "se": se, "z": z, "n": n, "mae_a": ma, "mae_b": float(lb.mean()),
            "pct": mean / ma if ma else None, "changed": int((a != b).sum())}


def seasoned(y, a, b, cl, F, mask=None):
    """{season: cmp} on the mask, and the equal-season pool of them."""
    m0 = np.ones(len(y), bool) if mask is None else mask
    per = {int(s): cmp(y, a, b, cl, m0 & (F["s"] == s)) for s in SEASONS}
    per = {s: c for s, c in per.items() if c}
    pool = P.pooled(per) if per else None
    if pool:
        pool["changed"] = sum(c["changed"] for c in per.values())
    return per, pool


def short(c):
    if not c or not c.get("n"):
        return None
    return {"pct": None if c.get("pct") is None else round(100 * c["pct"], 3), "z": c.get("z"), "n": c["n"],
            "gain": round(c["gain"], 4), "mae": round(c["mae_a"], 4), "mae_new": round(c["mae_b"], 4),
            "changed": c.get("changed")}


def mae_cells(F, a, b, start):
    y, cl = F["y"], F["game"]
    per, pool = seasoned(y, a, b, cl, F)
    out = {"per_season_raw": per, "pooled_raw": pool, "pooled": short(pool),
           "seasons": {s: short(per.get(s)) for s in SEASONS},
           "raw_all_rows": short(cmp(y, a, b, cl))}
    sper, spool = seasoned(y, a, b, cl, F, start)
    out["startable_raw"], out["startable"] = spool, short(spool)
    out["startable_seasons"] = {s: short(sper.get(s)) for s in SEASONS}
    out["rest"] = short(seasoned(y, a, b, cl, F, ~start)[1])
    out["pos"] = {p: short(seasoned(y, a, b, cl, F, F["pos"] == p)[1]) for p in sorted(set(F["pos"]))}
    out["horizon"] = {k: short(seasoned(y, a, b, cl, F, F["hb"] == k)[1]) for k in ("h2-3", "h4-5")}
    out["band"] = {k: short(seasoned(y, a, b, cl, F, F["wb"] == k)[1]) for k in ("w3-6", "w7-12", "w13-15")}
    return out


# ----------------------------------------------------------------------------------------- loss 2: close pairs
def pairs(F, base, n_main=None):
    """Close pairs on the control. n_main: rows [0, n_main) are the reader's own; a pair needs one of them."""
    grp = defaultdict(list)
    for i in range(len(F["y"])):
        if not np.isnan(base[i]):
            grp[(int(F["s"][i]), int(F["w0"][i]), str(F["pos"][i]), int(F["h"][i]))].append(i)
    pa, pb = [], []
    for key in sorted(grp):
        ii = np.array(grp[key])
        cv = base[ii]
        a, b = np.triu_indices(len(ii), 1)
        hi = np.maximum(cv[a], cv[b])
        ok = (hi > 0) & (np.abs(cv[a] - cv[b]) <= CLOSE * hi)
        if n_main is not None:
            ok &= (ii[a] < n_main) | (ii[b] < n_main)
        pa.append(ii[a[ok]]); pb.append(ii[b[ok]])
    pa, pb = np.concatenate(pa), np.concatenate(pb)
    return {"a": pa, "b": pb, "sy": np.sign(F["y"][pa] - F["y"][pb]), "cl": F["s"][pa] * 100 + F["w"][pa],
            "s": F["s"][pa], "pos": F["pos"][pa], "hb": F["hb"][pa], "wb": F["wb"][pa],
            "start": F["start"][pa] & F["start"][pb]}


def pick(Pr, v, base):
    def hits(x):
        sv = np.sign(x[Pr["a"]] - x[Pr["b"]])
        return np.where((sv == 0) | (Pr["sy"] == 0), 0.5, (sv == Pr["sy"]).astype(float))
    ok = ~(np.isnan(v[Pr["a"]]) | np.isnan(v[Pr["b"]]))
    hv, hb = hits(np.nan_to_num(v)), hits(base)
    flip = np.sign(np.nan_to_num(v)[Pr["a"]] - np.nan_to_num(v)[Pr["b"]]) != np.sign(base[Pr["a"]] - base[Pr["b"]])

    def one(m):
        m = m & ok
        if not m.any():
            return None
        d = (hv - hb)[m]
        mean = float(d.mean())
        g = np.unique(Pr["cl"][m], return_inverse=True)[1]
        G = int(g.max()) + 1
        if not d.any():
            se, z = 0.0, 0.0
        elif G < 2:
            se = z = None
        else:
            sums = np.bincount(g, weights=d - mean, minlength=G)
            se = float(np.sqrt(G / (G - 1) * (sums ** 2).sum()) / len(d))
            z = None if se == 0 else round(mean / se, 2)
        return {"n": int(m.sum()), "mae_a": float(hb[m].mean()), "mae_b": float(hv[m].mean()), "gain": mean, "se": se,
                "z": z, "flipped": float(flip[m].mean())}

    def pool(m):
        per = {int(s): one(m & (Pr["s"] == s)) for s in SEASONS}
        per = {s: c for s, c in per.items() if c}
        if not per:
            return None, per
        p = P.pooled(per)
        w = 1.0 / len(per)
        return ({"pairs": p["n"], "rate_control": round(100 * p["mae_a"], 2), "rate": round(100 * p["mae_b"], 2),
                 "gain_pts": round(100 * p["gain"], 3), "z": p["z"],
                 "flipped_pct": round(100 * sum(w * c["flipped"] for c in per.values()), 1)}, per)

    al = np.ones(len(hv), bool)
    pooled, per = pool(al)
    out = {"pooled": pooled,
           "seasons": {s: (None if s not in per else {"pairs": per[s]["n"], "rate_control": round(100 * per[s]["mae_a"], 2),
                                                      "rate": round(100 * per[s]["mae_b"], 2),
                                                      "gain_pts": round(100 * per[s]["gain"], 3), "z": per[s]["z"]})
                       for s in SEASONS},
           "startable": pool(Pr["start"])[0],
           "pos": {p: pool(Pr["pos"] == p)[0] for p in sorted(set(Pr["pos"]))},
           "horizon": {k: pool(Pr["hb"] == k)[0] for k in ("h2-3", "h4-5")},
           "band": {k: pool(Pr["wb"] == k)[0] for k in ("w3-6", "w7-12", "w13-15")}}
    return out


# ---------------------------------------------------------------------------------------------------- the rule
def zf(x):
    return -99.0 if x is None else x


def rule(mc, pk, entry, PM, changed=None):
    """The registered rule for one reader. mc: mae_cells output; pk: pick output."""
    def run(mod):
        v = mod.verdict(mc["per_season_raw"], mc["startable_raw"], SOUND, registry_entry=entry)
        return {"adopt": bool(v["adopt"]), "path": v["path"], "rule": v.get("rule"),
                "pooled_pct": None if v["pooled"].get("pct") is None else round(100 * v["pooled"]["pct"], 3),
                "pooled_z": v["pooled"].get("z"), "startable_z": (mc["startable_raw"] or {}).get("z"),
                "wins_or_ties": v["wins_or_ties"], "seasons_needed": v.get("seasons_needed"),
                "season_block": v.get("season_block"), "season_guard": v.get("season_guard"), "guard": v.get("guard"),
                "two_se": v["two_se"], "small_win": v["small_win"], "sound_fails": v["reasons"], "watch": v["watch"],
                "registry": v.get("registry"), "realised_factor": v.get("realised_factor"),
                "expected_realised_pct": None if v["expected_realised"] is None else round(100 * v["expected_realised"], 4)}
    branch = run(P)
    main = run(PM) if PM is not None else None
    cz = (pk["pooled"] or {}).get("z")
    res = {"verdict": branch, "verdict_main_protocol": main, "close_pairs_z": cz, "close_ok": zf(cz) >= -1,
           "seasons_below_minus2": [s for s, c in mc["seasons"].items() if c and c["z"] is not None and c["z"] < -2],
           "changed_rows": changed}
    if changed is not None and changed < THIN:
        res["result"] = res["result_registered_reading"] = "THIN"
        return res
    # The registered reading (this branch's protocol.py) and the owner's rule in force (origin/main's protocol.py:
    # 25 Dec 2026, "Adopt as written (Recommended)", one season clearly worse is a guard, not a veto). The job's
    # rules put the owner's decision over the brief, so `result` is the owner's rule; both are kept.
    res["result_registered_reading"] = "PASS" if (branch["adopt"] and res["close_ok"]) else "FAIL"
    if main is not None:
        res["result_owner_rule"] = "PASS" if (main["adopt"] and res["close_ok"]) else "FAIL"
        res["guard"] = main.get("guard")
    res["result"] = res.get("result_owner_rule", res["result_registered_reading"])
    res["readings_differ"] = res["result"] != res["result_registered_reading"]
    return res


def line(mc, pk):
    p, k, st = mc["pooled"] or {}, pk["pooled"] or {}, mc["startable"] or {}
    return {"n": p.get("n"), "changed": p.get("changed"), "mae": p.get("mae"), "mae_pct": p.get("pct"), "mae_z": p.get("z"),
            "season_z": {s: (c or {}).get("z") for s, c in mc["seasons"].items()},
            "startable_pct": st.get("pct"), "startable_z": st.get("z"), "startable_n": st.get("n"),
            "close_pairs": k.get("pairs"), "close_gain_pts": k.get("gain_pts"), "close_z": k.get("z")}


def strip(mc):
    return {k: v for k, v in mc.items() if not k.endswith("_raw")}


# ------------------------------------------------------------------------------------------------------- moves
def moves(reader, keep_all_rows):
    """Largest later-week changes at the frame's latest 2026 origin (graded or not): control -> candidate."""
    rows = [r for r in keep_all_rows if r["s"] == 2026]
    if reader == "SKILL":
        rows = [r for r in rows if r["group"] == "C"]
    if not rows:
        return None
    w0 = max(r["w0"] for r in rows)
    names = {}
    if reader == "K":                          # names for the report only (the frame keeps the kicker's id)
        try:
            import csv
            with open(ROOT / ".cache" / "roster_weekly_2026.csv", newline="") as fh:
                for p in csv.DictReader(fh):
                    if p.get("gsis_id"):
                        names[p["gsis_id"]] = p.get("full_name") or p.get("player_name")
        except Exception:
            pass
    every = reader == "SKILL"                  # RB/WR/TE: so few rows read the line that one origin shows nothing
    out = []
    for r in rows:
        if r["w0"] != w0 and not every:
            continue
        if reader == "SKILL":
            a, b = r1(r["vol"]["e0"]), r1(r["vol"]["pick"])
        else:
            k = r["k"] or 1.0
            a, b = round(round(r["val"]["e0"], 1) * k, 1), round(round(r["val"]["pick"], 1) * k, 1)
        out.append({"w0": r["w0"], "who": r.get("name") or names.get(r["id"]) or r["id"], "team": r["team"], "opp": r["opp"], "week": r["w"], "pos": r["pos"],
                    "before": a, "after": b, "move": round(b - a, 1), "rank": r.get("rank_k") or r.get("rank")})
    out.sort(key=lambda m: (-abs(m["move"]), m["who"], m["week"]))
    return {"origin": "every 2026 origin (3..%d)" % w0 if every else w0, "rows": len(out), "moved": sum(1 for m in out if m["move"]),
            "mean_abs_move": round(float(np.mean([abs(m["move"]) for m in out])), 2), "top": out[:6]}


# --------------------------------------------------------------------------------------------------------- run
def run(record=False):
    t0 = time.time()
    reg = P.Registry(RG.REG)
    assert reg.primary(RG.IDEA) == RG.PRIMARY, "not registered"
    PM = main_protocol()
    entry = reg.entry(RG.IDEA, RG.PRIMARY)
    res = {"readers": {}, "diagnostics": {}, "moves": {}, "meta": {
        "protocol_rule_branch": P.RULE, "protocol_rule_main": getattr(PM, "RULE", None), "thin": THIN, "close": CLOSE}}
    allparts = []
    D = {}
    for rd in READERS:
        F, V, U, keep, extra = load(rd)
        raw_rows = []
        for s in SEASONS:
            raw_rows += json.loads((OUT / f"frame_{rd}_{s}.json").read_text())["rows"]
        res["moves"][rd] = moves(rd, raw_rows)
        if rd == "SKILL":                      # pairs: the line-reading rows against every served RB/WR/TE row
            n = len(keep)
            FP = {k: np.concatenate([F[k], np.array([r[kk] for r in extra])]) for k, kk in
                  (("s", "s"), ("w0", "w0"), ("h", "h"), ("w", "w"), ("pos", "pos"))}
            FP["y"] = np.concatenate([F["y"], np.array([float(r["actual"]) for r in extra])])
            FP["hb"] = np.array([hband(h) for h in FP["h"]]); FP["wb"] = np.array([wband(w) for w in FP["w0"]])
            FP["start"] = np.concatenate([F["start"], np.array([r["rank"] <= TOP[r["pos"]] for r in extra])])
            ex = np.array([float(r["served"]) for r in extra])
            VP = {v: np.concatenate([V[v], ex]) for v in V}
            Pr = pairs(FP, VP["e0"], n_main=n)
        else:
            VP, Pr = V, pairs(F, V["e0"])
        # control scores exactly 0 against itself
        c0 = cmp(F["y"], V["e0"], V["e0"], F["game"])
        p0 = pick(Pr, VP["e0"], VP["e0"])["pooled"]
        assert c0["gain"] == 0 and c0["z"] == 0 and p0["gain_pts"] == 0 and p0["z"] == 0, "control is not 0"
        mc = mae_cells(F, V["e0"], V["pick"], F["start"])
        pk = pick(Pr, VP["pick"], VP["e0"])
        changed = int((V["e0"] != V["pick"]).sum())
        rl = rule(mc, pk, entry, PM, changed if rd == "SKILL" else None)
        if rd == "SKILL" and rl["result"] != "THIN" and (mc["startable"] or {}).get("n", 0) < THIN:
            rl["startable_cell_thin"] = True
        res["readers"][rd] = {"rows": len(F["y"]), "changed_served": changed, "control_zero": True,
                              "line": line(mc, pk), "mae": strip(mc), "pick_right": pk, "rule": rl}
        D[rd] = (F, V, U, VP, Pr)
        allparts.append((F, V))
        for name, var in DIAG_VARIANT.items():
            m2 = mae_cells(F, V["e0"], V[var], F["start"])
            p2 = pick(Pr, VP[var], VP["e0"])
            res["diagnostics"].setdefault(name, {})[rd] = {"line": line(m2, p2), "mae": strip(m2), "pick_right": {
                "pooled": p2["pooled"], "startable": p2["startable"]}}
        if rd in ("K", "DEF"):                 # kdef_unscaled: the model's own number, no k
            FU = dict(F, start=F["start_u"])
            PrU = pairs(FU, U["e0"])
            m2, p2 = mae_cells(FU, U["e0"], U["pick"], FU["start"]), pick(PrU, U["pick"], U["e0"])
            v2 = P.verdict(m2["per_season_raw"], m2["startable_raw"], SOUND)
            res["diagnostics"].setdefault("kdef_unscaled", {})[rd] = {
                "line": line(m2, p2), "mae": strip(m2), "pick_right": {"pooled": p2["pooled"], "startable": p2["startable"]},
                "would_be_path_if_it_were_the_primary": v2["path"],
                "scale_itself": short(seasoned(F["y"], U["e0"], V["e0"], F["game"], F)[1])}
        else:                                  # skill_volume_number: vol x k on every row (groups A and C)
            rows = keep + extra
            y = np.array([float(r["actual"]) for r in rows])
            kk = np.array([float(r["k"] or 1.0) for r in rows])
            FA = {"s": np.array([r["s"] for r in rows]), "pos": np.array([r["pos"] for r in rows]),
                  "y": y, "game": np.array([r["game"] for r in rows]),
                  "hb": np.array([hband(r["h"]) for r in rows]), "wb": np.array([wband(r["w0"]) for r in rows]),
                  "w0": np.array([r["w0"] for r in rows]), "h": np.array([r["h"] for r in rows]),
                  "w": np.array([r["w"] for r in rows]),
                  "start": np.array([r["rank"] <= TOP[r["pos"]] for r in rows])}
            vv = {v: np.round(np.array([float(r["vol"][v]) if r["vol"].get(v) is not None else np.nan for r in rows]) * kk, 1)
                  for v in ("e0", "pick", "cl", "neutral")}
            PrA = pairs(FA, vv["e0"])
            d = {}
            for v in ("pick", "cl", "neutral"):
                m2, p2 = mae_cells(FA, vv["e0"], vv[v], FA["start"]), pick(PrA, vv[v], vv["e0"])
                d[v] = {"line": line(m2, p2), "mae": strip(m2), "pick_right": {"pooled": p2["pooled"], "startable": p2["startable"]}}
            served = np.array([float(r["served"]) if r["group"] == "A" else np.nan for r in rows])
            d["served_vs_volume_number_group_A"] = short(seasoned(y, vv["e0"], served, FA["game"], FA)[1])
            res["diagnostics"]["skill_volume_number"] = {"SKILL_all_rows": d}
    # all readers together (reported, decides nothing)
    y = np.concatenate([F["y"] for F, _ in allparts]); g = np.concatenate([F["game"] for F, _ in allparts])
    FS = {"s": np.concatenate([F["s"] for F, _ in allparts])}
    a = np.concatenate([V["e0"] for _, V in allparts]); b = np.concatenate([V["pick"] for _, V in allparts])
    per, pool = seasoned(y, a, b, g, FS)
    res["all_readers_together"] = {"pooled": short(pool), "seasons": {s: short(per.get(s)) for s in SEASONS}}
    res["diagnostics"]["qb_later_weeks"] = {"not_run": "model.qb_ros reads qb_proj's own schedule line (qb_proj.py:243, "
                                            ":409: the posted line, else 0 / 44), never model.Data.lines, so the estimate "
                                            "cannot reach it by a swap; making QB read an estimate would be a new reader, "
                                            "not this test (reader map, task 1)"}
    res["meta"]["seconds"] = round(time.time() - t0, 1)
    (OUT / "score.json").write_text(json.dumps(res, indent=1, default=str))
    show(res)
    if record:
        do_record(reg, res)
    return res


def do_record(reg, res):
    if reg.entry(RG.IDEA, RG.PRIMARY)["result"] is not None:
        sys.exit("results already recorded; the registry is append-only")
    rd = res["readers"]

    def one(k):
        r, ln = rd[k]["rule"], rd[k]["line"]
        vm = r["verdict_main_protocol"] or r["verdict"]
        return {"result": r["result"], "path": vm["path"], "guard": r.get("guard"),
                "result_registered_reading": r["result_registered_reading"], "readings_differ": r.get("readings_differ"),
                "rows": ln["n"], "changed": rd[k]["changed_served"],
                "mae_gain_pct": ln["mae_pct"], "mae_z": ln["mae_z"], "season_z": ln["season_z"],
                "startable_pct": ln["startable_pct"], "startable_z": ln["startable_z"], "startable_n": ln["startable_n"],
                "close_pairs": ln["close_pairs"], "close_gain_pts": ln["close_gain_pts"], "close_z": ln["close_z"],
                "wins_or_ties": r["verdict"]["wins_or_ties"], "seasons_below_minus2": r["seasons_below_minus2"],
                "expected_realised_pct": vm["expected_realised_pct"], "why_not_registered_reading": {
                    "two_se": r["verdict"]["two_se"], "small_win": r["verdict"]["small_win"], "sound": r["verdict"]["sound_fails"]},
                "protocol_rule": r["verdict"]["rule"],
                "owner_rule": None if not r["verdict_main_protocol"] else r["verdict_main_protocol"]["rule"]}
    def tag(k):
        r = rd[k]["rule"]
        pth = (r["verdict_main_protocol"] or r["verdict"])["path"]
        g = f", guard {r['guard']['season']} z {r['guard']['z']}" if r.get("guard") else ""
        d = f" [registered reading on this branch's protocol.py: {r['result_registered_reading']}]" if r.get("readings_differ") else ""
        return f"{k} {r['result']}" + (f" ({pth}{g})" if pth else "") + d
    summ = "; ".join(tag(k)
                     + f" MAE {rd[k]['line']['mae_pct']:+.2f}% z {rd[k]['line']['mae_z']}, startable z {rd[k]['line']['startable_z']}, "
                       f"close pairs {rd[k]['line']['close_gain_pts']:+.2f} pts z {rd[k]['line']['close_z']}" for k in READERS)
    reg.record(RG.IDEA, RG.PRIMARY, {"summary": summ, "readers": {k: one(k) for k in READERS},
                                     "all_readers_together": res["all_readers_together"]["pooled"],
                                     "scored_with_k": True, "script": "scripts/dev/lineest/score.py"})
    for name in RG.DIAG:
        d = res["diagnostics"][name]
        if "not_run" in d:
            reg.record(RG.IDEA, name, {"summary": "not run: " + d["not_run"]})
            continue
        if name == "skill_volume_number":
            x = d["SKILL_all_rows"]
            ln = x["pick"]["line"]
            reg.record(RG.IDEA, name, {"summary": f"volume number x k on all {ln['n']} RB/WR/TE rows: nested pick MAE "
                                                  f"{ln['mae_pct']:+.3f}% z {ln['mae_z']}, close pairs {ln['close_gain_pts']:+.2f} pts z {ln['close_z']}; "
                                                  f"closing line {x['cl']['line']['mae_pct']:+.3f}% z {x['cl']['line']['mae_z']}",
                                       "pick": ln, "closing_line": x["cl"]["line"], "neutral": x["neutral"]["line"],
                                       "served_vs_volume_number_group_A": x["served_vs_volume_number_group_A"]})
            continue
        summ = "; ".join(f"{k} MAE {v['line']['mae_pct']:+.2f}% z {v['line']['mae_z']}, startable z {v['line']['startable_z']}, "
                         f"close pairs {v['line']['close_gain_pts']:+.2f} pts z {v['line']['close_z']}" for k, v in d.items())
        reg.record(RG.IDEA, name, {"summary": summ, "readers": {k: v["line"] for k, v in d.items()}})
    print("recorded", RG.REG)


def show(res):
    def f(x, nd=2, sign=True):
        return "  n/a" if x is None else (f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}")
    print(f"protocol rule (branch) {res['meta']['protocol_rule_branch']}; (main) {res['meta']['protocol_rule_main']}")
    for k, r in res["readers"].items():
        ln, rl = r["line"], r["rule"]
        print(f"\n== {k}: {rl['result']} registered reading {rl['result_registered_reading']} path {rl['verdict']['path']} | owner rule "
              f"{rl.get('result_owner_rule')} {(rl['verdict_main_protocol'] or {}).get('path')} guard {rl.get('guard')} | rows {ln['n']} changed {r['changed_served']} "
              f"MAE {ln['mae']} gain {f(ln['mae_pct'])}% z {ln['mae_z']} | startable n {ln['startable_n']} {f(ln['startable_pct'])}% "
              f"z {ln['startable_z']} | close pairs {ln['close_pairs']} {f(ln['close_gain_pts'])} pts z {ln['close_z']} "
              f"| expected realised {rl['verdict']['expected_realised_pct']}%")
        print("   seasons:", {s: (c and (c["pct"], c["z"], c["n"])) for s, c in r["mae"]["seasons"].items()})
        print("   startable seasons:", {s: (c and (c["pct"], c["z"], c["n"])) for s, c in r["mae"]["startable_seasons"].items()})
        for cell in ("pos", "horizon", "band"):
            print(f"   {cell}:", {a: (c and (c["pct"], c["z"], c["n"])) for a, c in r["mae"][cell].items()})
        print("   pairs seasons:", {s: (c and (c["gain_pts"], c["z"], c["pairs"])) for s, c in r["pick_right"]["seasons"].items()})
        print("   pairs startable:", r["pick_right"]["startable"], "| pos", {a: (c and (c["gain_pts"], c["z"])) for a, c in r["pick_right"]["pos"].items()})
        print("   why not: 2-SE", rl["verdict"]["two_se"], "| small", rl["verdict"]["small_win"], "| sound", rl["verdict"]["sound_fails"])
    print("\nall together:", res["all_readers_together"]["pooled"])
    for name, d in res["diagnostics"].items():
        if "not_run" in d:
            print(f"\n{name}: not run"); continue
        for k, v in d.items():
            if "line" in v:
                ln = v["line"]
                print(f"{name:22s} {k:5s} MAE {f(ln['mae_pct'], 3)}% z {ln['mae_z']} startable {f(ln['startable_pct'], 3)}% z {ln['startable_z']} "
                      f"close {f(ln['close_gain_pts'])} z {ln['close_z']} n {ln['n']}")
            else:
                for kk, vv in v.items():
                    if isinstance(vv, dict) and "line" in vv:
                        ln = vv["line"]
                        print(f"{name:22s} {kk:8s} MAE {f(ln['mae_pct'], 3)}% z {ln['mae_z']} startable {f(ln['startable_pct'], 3)}% "
                              f"z {ln['startable_z']} close {f(ln['close_gain_pts'])} z {ln['close_z']} n {ln['n']}")
                    else:
                        print(f"{name:22s} {kk}: {vv}")
    print("\nseconds", res["meta"]["seconds"])


def tables():
    """Markdown tables for reports/line_estimate_live.md from the saved score.json."""
    res = json.loads((OUT / "score.json").read_text())
    R = res["readers"]

    def c(x, key="pct", nd=2):
        if not x or x.get(key) is None:
            return "n/a"
        return f"{x[key]:+.{nd}f}% (z {x['z']}, n {x['n']:,})"

    def k(x):
        return "n/a" if not x else f"{x['rate_control']:.1f}% -> {x['rate']:.1f}% ({x['gain_pts']:+.2f}, z {x['z']}, {x['pairs']:,} pairs)"
    print("| Miss size (MAE gain; + = closer) | " + " | ".join(READERS) + " |\n|---|---|---|---|")
    print("| Rows (served number changed) | " + " | ".join(f"{R[r]['rows']:,} ({R[r]['changed_served']:,})" for r in READERS) + " |")
    print("| Control MAE -> candidate | " + " | ".join(f"{R[r]['mae']['pooled']['mae']:.3f} -> {R[r]['mae']['pooled']['mae_new']:.3f}" for r in READERS) + " |")
    print("| **Pooled, six seasons equal** | " + " | ".join("**" + c(R[r]["mae"]["pooled"]) + "**" for r in READERS) + " |")
    for s in SEASONS:
        print(f"| {s} | " + " | ".join(c(R[r]["mae"]["seasons"][str(s)]) for r in READERS) + " |")
    print("| **Startable** | " + " | ".join("**" + c(R[r]["mae"]["startable"]) + "**" for r in READERS) + " |")
    for s in SEASONS:
        print(f"| startable {s} | " + " | ".join(c(R[r]["mae"]["startable_seasons"][str(s)]) for r in READERS) + " |")
    print("| Not startable | " + " | ".join(c(R[r]["mae"]["rest"]) for r in READERS) + " |")
    for cell, keys in (("horizon", ("h2-3", "h4-5")), ("band", ("w3-6", "w7-12", "w13-15"))):
        for kk in keys:
            print(f"| {kk} | " + " | ".join(c(R[r]["mae"][cell][kk]) for r in READERS) + " |")
    for p in ("RB", "WR", "TE"):
        print(f"| SKILL: {p} | | | {c(R['SKILL']['mae']['pos'][p])} |")
    print()
    print("| Pick-right on close pairs (control -> candidate) | " + " | ".join(READERS) + " |\n|---|---|---|---|")
    print("| **Pooled** | " + " | ".join("**" + k(R[r]["pick_right"]["pooled"]) + "**" for r in READERS) + " |")
    for s in SEASONS:
        print(f"| {s} | " + " | ".join(k(R[r]["pick_right"]["seasons"][str(s)]) for r in READERS) + " |")
    print("| Both startable | " + " | ".join(k(R[r]["pick_right"]["startable"]) for r in READERS) + " |")
    for cell, keys in (("horizon", ("h2-3", "h4-5")), ("band", ("w3-6", "w7-12", "w13-15"))):
        for kk in keys:
            print(f"| {kk} | " + " | ".join(k(R[r]["pick_right"][cell][kk]) for r in READERS) + " |")
    for p in ("RB", "WR", "TE"):
        print(f"| SKILL: {p} | | | {k(R['SKILL']['pick_right']['pos'][p])} |")
    print()
    print("| Diagnostic (vs today's estimate) | Reader | MAE gain | Startable | Close pairs |\n|---|---|---|---|---|")
    for name, d in res["diagnostics"].items():
        if "not_run" in d:
            print(f"| {name} | | not run | | |")
            continue
        items = d.items() if name != "skill_volume_number" else [("all RB/WR/TE rows, " + kk, vv) for kk, vv in d["SKILL_all_rows"].items() if "line" in vv]
        for rd, v in items:
            ln = v["line"]
            print(f"| {name} | {rd} | {ln['mae_pct']:+.2f}% (z {ln['mae_z']}) | {ln['startable_pct']:+.2f}% (z {ln['startable_z']}) | {ln['close_gain_pts']:+.2f} (z {ln['close_z']}) |")
    print()
    for rd, m in res["moves"].items():
        print(rd, "origin", m["origin"], "rows", m["rows"], "moved", m["moved"], "mean abs", m["mean_abs_move"])
        for t in m["top"]:
            print(f"| {t['who']} ({t['pos']}, {t['team']}) | built Week {t['w0']}: Week {t['week']} v {t['opp']} | {t['before']} | {t['after']} | {t['move']:+.1f} |")
    print(json.dumps({r: R[r]["rule"] for r in READERS}, indent=1)[:200])


if __name__ == "__main__":
    if "tables" in sys.argv:
        tables()
    else:
        run(record="--record" in sys.argv)
