"""Recency research, the usage itself: which season-vs-recent weight best predicts a player's next share of his
team's targets (WR, TE, RB) and carries (RB)? (offline; numpy). reports/research_recency_weight.md.

    python3 scripts/dev/recency/usage_grid.py           # .cache/recency/usage_grid.json and the tables

Rows: every skill row of the champion's training rows 2021-26 whose role was dumped (dump_roles.py) and whose
player has a healthy game that week (his actual share: read from a later row's season list, so a season's last
week has no actual and is left out). The prediction is made from games before the week only (the dump is the
model's own point-in-time window). Error: mean absolute error of the share, paired against the served share on
identical rows, SEs clustered by team-game, seasons pooled equally.

Grids (registered before scoring, 14 Dec 2026):
  blend b     (1-b) recent + b season; b in 0, 0.25, 0.4, 0.5, 0.6, 0.75, 1   (served: WR/TE targets 0.75, RB 0)
  hl h        this season's games, weight 0.5^(games back / h); h in 1, 2, 3, 4, 6, 8   (4+ season games)
  last n      the last n season games, equal weights; n in 1, 2, 3, 6
  gate b from m   the recent window alone until m healthy season games, then (1-b) recent + b season; m in 3, 4, 5
              and b in 0.5, 0.75, 0.9, 1. Registered after the first tables (the adaptive "k by games" result),
              before these were scored: PRIMARY "gate 0.75 from 4" (today's WR/TE weight, gated; new at RB).
  adaptive    season + k x (recent - season), k fitted walk-forward (least squares on earlier rows) by state:
              one k; k by games played (1-3, 4-7, 8+); k by gap size (|recent - season| top fifth of earlier rows
              or not); k by games x gap; and k by event (teammate out, QB change, returner)
Each is also read on early (1-3 season games), mid (4-7), late (8+) and big-gap rows.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict

import numpy as np

import rec_common as RC

sys.path.insert(0, str(RC.ROOT / "scripts"))
import own_model_eval as OE  # noqa: E402
import own_views as OV  # noqa: E402

T = list(range(2021, 2027))
GATES = [(b, m) for m in (3, 4, 5) for b in (0.5, 0.75, 0.9, 1.0)]
MIN_FIT = 500


def cluster_mean(d, cl):
    _, inv = np.unique(cl, return_inverse=True)
    G = inv.max() + 1
    s = np.zeros(G)
    np.add.at(s, inv, d - d.mean())
    return float(d.mean()), float(np.sqrt(G / max(G - 1, 1) * np.sum(s ** 2)) / len(d))


def compare(A, ea, eb, mask):
    """Gain of b over a (+ = b better), seasons pooled equally."""
    per = {}
    for s in T:
        k = mask & (A["season"] == s)
        if not k.any():
            continue
        g, se = cluster_mean(ea[k] - eb[k], A["cl"][k])
        per[s] = (g, se, float(ea[k].mean()), int(k.sum()))
    if not per:
        return {"n": 0}
    n = len(per)
    gain = sum(v[0] for v in per.values()) / n
    se = float(np.sqrt(sum(v[1] ** 2 for v in per.values())) / n)
    mae = sum(v[2] for v in per.values()) / n
    return {"n": sum(v[3] for v in per.values()), "pct": gain / mae, "z": gain / se if se else 0.0, "mae": mae,
            "won": sum(1 for v in per.values() if v[0] >= 0 or (v[1] and v[0] / v[1] >= -1)),
            "s26": per.get(2026, (0, 0, 1, 0))[0] / per.get(2026, (0, 0, 1, 0))[2],
            "z26": (per[2026][0] / per[2026][1]) if 2026 in per and per[2026][1] else 0.0,
            "seasons": {s: v[0] / v[2] for s, v in per.items()}}


def build():
    rows = OE.augmented_rows(lambda *a: None)
    roles = RC.load_roles()
    ids = OE.sleeper_to_gsis()
    gid = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "") or f"{r.get('name')}|{r['team']}"  # noqa: E731
    actual = {}
    for i, e in roles.items():
        r = rows[i]
        for g in e["sea"]:
            actual[(r["season"], g[3], gid(r))] = (g[0], g[1])
    out = defaultdict(list)
    for i, e in sorted(roles.items()):
        r = rows[i]
        a = actual.get((r["season"], r["week"], gid(r)))
        if a is None or r["season"] not in T:
            continue
        R, Rc, S, Sc, n = RC.parts(e)
        ev = OV.events(r)
        out["i"].append(i), out["pos"].append(r["pos"]), out["season"].append(r["season"]), out["week"].append(r["week"])
        out["cl"].append(f"{r['season']}|{r['week']}|{r['team']}"), out["n"].append(n)
        out["yt"].append(a[0]), out["yc"].append(a[1])
        out["R"].append(R), out["Rc"].append(Rc), out["S"].append(R if S is None else S), out["Sc"].append(Rc if Sc is None else Sc)
        st, sc = RC.served(e, r["pos"])
        out["st"].append(st), out["sc"].append(sc)
        for k in ("teammate_out", "qb_change", "returner"):
            out[k].append(ev[k])
        for b in RC.BLENDS:
            t, c = RC.shares(e, r["pos"], ("blend_tc", b))
            out[f"blend {b:g}|t"].append(t), out[f"blend {b:g}|c"].append(c)
        for h in RC.HLS:
            t, c = RC.shares(e, r["pos"], ("hl_tc", h))
            out[f"hl {h}|t"].append(t), out[f"hl {h}|c"].append(c)
        for m in (1, 2, 3, 6):
            t, c = RC.shares(e, r["pos"], ("last_tc", m))
            out[f"last {m}|t"].append(t), out[f"last {m}|c"].append(c)
        for b, m in GATES:
            t, c = RC.shares(e, r["pos"], ("gate_tc", b, m))
            out[f"gate {b:g} from {m}|t"].append(t), out[f"gate {b:g} from {m}|c"].append(c)
    return {k: np.array(v) for k, v in out.items()}


def adaptive(A, m, y, R, S, cells_fn):
    """season + k_cell x (recent - season), k by least squares on earlier weeks' rows of the cell."""
    out = np.where(m, S, np.nan)
    order = sorted({(int(s), int(w)) for s, w in zip(A["season"][m], A["week"][m])})
    ks = {}
    for s, w in order:
        tr = m & ((A["season"] < s) | ((A["season"] == s) & (A["week"] < w)))
        te = m & (A["season"] == s) & (A["week"] == w)
        if tr.sum() < MIN_FIT:
            out[te] = np.nan
            continue
        cells = cells_fn(tr)
        for c in np.unique(cells[te]):
            a = tr & (cells == c)
            g = R[a] - S[a]
            k = float(np.sum(g * (y[a] - S[a])) / np.sum(g * g)) if a.sum() >= 200 and np.sum(g * g) > 0 else None
            if k is None:
                a = tr
                g = R[a] - S[a]
                k = float(np.sum(g * (y[a] - S[a])) / np.sum(g * g))
            k = min(max(k, 0.0), 1.5)
            ks[str(c)] = k
            b = te & (cells == c)
            out[b] = S[b] + k * (R[b] - S[b])
    return out, ks


def main():
    A = build()
    res = {}
    for pos, kinds in (("WR", "t"), ("TE", "t"), ("RB", "tc")):
        for kind in kinds:
            m0 = A["pos"] == pos
            y = A["yt"] if kind == "t" else A["yc"]
            R, S = (A["R"], A["S"]) if kind == "t" else (A["Rc"], A["Sc"])
            base = A["st"] if kind == "t" else A["sc"]
            n = A["n"]
            gap = np.abs(R - S)
            thr = np.quantile(gap[m0 & (n >= 4)], 0.8)
            subsets = {"all": m0, "games 1-3": m0 & (n <= 3), "games 4-7": m0 & (n >= 4) & (n <= 7),
                       "games 8+": m0 & (n >= 8), "big gap (4+ games)": m0 & (n >= 4) & (gap > thr),
                       "teammate out": m0 & A["teammate_out"], "QB change": m0 & A["qb_change"],
                       "returner": m0 & A["returner"]}
            label = f"{pos} {'target' if kind == 't' else 'carry'} share"
            eb = np.abs(base - y)
            cands = {}
            for nm in [f"blend {b:g}" for b in RC.BLENDS] + [f"hl {h}" for h in RC.HLS] + [f"last {k}" for k in (1, 2, 3, 6)] + [
                    f"gate {b:g} from {m}" for b, m in GATES]:
                cands[nm] = A[f"{nm}|{kind}"]

            def gcell(tr):
                t = np.quantile(gap[tr & (n >= 4)], 0.8)
                return (gap > t).astype(int)
            nb = np.where(n <= 3, 0, np.where(n <= 7, 1, 2))
            ev = np.where(A["teammate_out"], 1, np.where(A["qb_change"], 2, np.where(A["returner"], 3, 0)))
            ad = {}
            ad["adaptive: one k"] = adaptive(A, m0, y, R, S, lambda tr: np.zeros(len(n), int))
            ad["adaptive: k by games"] = adaptive(A, m0, y, R, S, lambda tr: nb)
            ad["adaptive: k by gap size"] = adaptive(A, m0, y, R, S, gcell)
            ad["adaptive: k by games x gap"] = adaptive(A, m0, y, R, S, lambda tr: nb * 2 + gcell(tr))
            ad["adaptive: k by event"] = adaptive(A, m0, y, R, S, lambda tr: ev)
            ks = {}
            for nm, (p, k) in ad.items():
                cands[nm] = p
                ks[nm] = {c: round(v, 3) for c, v in k.items()}
            print(f"\n### {label}: {int(m0.sum())} rows; served MAE {eb[m0].mean():.4f} "
                  f"(served = {'0.25 recent + 0.75 season' if (pos != 'RB' and kind == 't') else 'recent window alone'})")
            print("| Variant | " + " | ".join(subsets) + " | seasons won/tied | 2026 |\n|---|" + "---|" * (len(subsets) + 2))
            res[label] = {"n": int(m0.sum()), "mae": float(eb[m0].mean()), "variants": {}, "k_last": ks}
            for nm, p in cands.items():
                ok = ~np.isnan(p)
                e = np.abs(np.where(ok, p, base) - y)
                cells, rec = [], {}
                for sn, sm in subsets.items():
                    c = compare(A, eb, e, sm & (ok if nm.startswith("adaptive") else True))
                    rec[sn] = {x: c.get(x) for x in ("n", "pct", "z", "won", "s26", "z26", "seasons")}
                    cells.append(f"{100 * c['pct']:+.2f}% (z {c['z']:+.1f})" if c.get("n") else "n 0")
                a = rec["all"]
                print(f"| {nm} | " + " | ".join(cells) + f" | {a['won']}/6 | {100 * a['s26']:+.2f}% (z {a['z26']:+.1f}) |")
                res[label]["variants"][nm] = rec
            print("adaptive k as of the last week:", json.dumps(ks))
    (RC.WORK / "usage_grid.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
