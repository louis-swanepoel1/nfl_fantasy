"""Stage 11 tables from the saved walks (scripts/dev/stage11/run.py table): the one-at-a-time sensitivity,
each family's curve, the nested pick (each test season at the value its earlier seasons chose) and QB pick-right."""
from __future__ import annotations

import json

import numpy as np

import calibrate as C
import own_model as OM
import own_model_eval as E
import pairwise
import protocol as P
import run as S

SEASONS = E.TARGETS


def load(out, name):
    p = out / f"pred_{S.fname(name)}.npy"
    return np.load(p) if p.exists() else None


def cell(d):
    return "–" if not d or d.get("pct") is None else f"{100 * d['pct']:+.2f}% (z {d['z']})"


def main(out):
    R = S.Ctx()
    D = R.D
    base = np.load(out / "base.npy")
    res = {"sensitivity": {}, "curves": {}, "nested": {}, "moved": {}}

    def tab(pred, pos):
        t = E.by_pos_season(D, base, pred, positions=(pos,))[pos]
        return t

    # ---- control and one-at-a-time sensitivity
    ctl = load(out, "control")
    assert ctl is not None and np.array_equal(np.nan_to_num(ctl), np.nan_to_num(base)), "control must be exactly 0"
    print("control vs base: exactly 0\n")
    print("## Sensitivity (pooled 2021-26 Base MAE change, + = better than today's value)")
    print("| Constant | value | RB | WR | TE | K | inputs moved |")
    print("|---|---|---|---|---|---|---|")
    infl = {}
    for name, (fam, st) in S.VARIANTS.items():
        pred = load(out, name)
        mp_ = out / f"moved_{S.fname(name)}.json"
        if pred is None or fam == "control":
            continue
        moved = json.loads(mp_.read_text())
        res["moved"][name] = moved
        row = {}
        for p in S.POS:
            row[p] = tab(pred, p)
        res["curves"][name] = {p: {"pooled": row[p]["pooled"],
                                   "seasons": {str(y): {k: d.get(k) for k in ("pct", "z", "gain", "se", "n")}
                                               for y, d in row[p]["seasons"].items()}} for p in S.POS}
        infl.setdefault(fam, []).append(max(abs(row[p]["pooled"].get("pct") or 0) for p in S.POS))
        mv = "; ".join(f"{p}: {len(m['inputs'])}" for p, m in moved.items() if m["inputs"]) or "none"
        print(f"| {fam} | {name} | " + " | ".join(cell(row[p]["pooled"]) for p in S.POS) + f" | {mv} |")
    rank = sorted(infl, key=lambda f: -max(infl[f]))
    print("\nInfluence rank (largest |pooled %| at any position, any value run): "
          + ", ".join(f"{f} {100 * max(infl[f]):.2f}%" for f in rank))
    res["rank"] = [(f, max(infl[f])) for f in rank]

    # ---- per family: curve by season, nested pick
    err = np.abs(base - D.actual)
    for fam, grid in S.GRIDS.items():
        preds = {}
        for v in grid:
            if v == S.TODAY[fam]:
                preds[v] = base
                continue
            name = next(n for n, (f, st) in S.VARIANTS.items() if f == fam and (
                n.endswith(f"={v:g}") or n.endswith(f"x{v:g}")))
            pr = load(out, name)
            if pr is not None:
                preds[v] = pr
        if len(preds) < 3:
            continue
        print(f"\n## {fam}: grid {sorted(preds)} (today {S.TODAY[fam]})")
        res["nested"][fam] = {}
        for p in S.POS:
            m0 = D.graded & (D.pos == p) & ~np.isnan(base)
            for pr in preds.values():
                m0 &= ~np.isnan(pr)
            mae = {v: {y: float(np.mean(np.abs(pr[m0 & (D.season == y)] - D.actual[m0 & (D.season == y)])))
                       for y in SEASONS if (m0 & (D.season == y)).any()} for v, pr in preds.items()}
            if all(abs(mae[v][y] - mae[S.TODAY[fam]][y]) < 1e-12 for v in mae for y in mae[v]):
                continue
            pooled = {v: float(np.mean(list(mae[v].values()))) for v in mae}
            print(f"{p}: pooled MAE by value: " + ", ".join(
                f"{v:g}: {pooled[v]:.4f} ({100 * (pooled[S.TODAY[fam]] - pooled[v]) / pooled[S.TODAY[fam]]:+.2f}%)"
                for v in sorted(pooled)))
            nested = np.array(base, float)
            picks = {}
            for y in SEASONS[1:]:
                prior = [s for s in SEASONS if s < y]
                best = min(sorted(preds), key=lambda v: (round(float(np.mean([mae[v][s] for s in prior])), 9),
                                                         abs(v - S.TODAY[fam])))
                picks[y] = best
                k = D.season == y
                nested[k] = preds[best][k]
            mask = m0 & np.isin(D.season, SEASONS[1:])
            per = C.by_season(D, base, nested, mask, SEASONS[1:])
            per = {y: d for y, d in per.items() if d.get("n")}
            pl = P.pooled(per)
            v = P.verdict(per, seasons=SEASONS[1:]) if hasattr(P, "verdict") else {}
            full = min(sorted(pooled), key=lambda x: (round(pooled[x], 9), abs(x - S.TODAY[fam])))
            print(f"   nested picks {picks} -> pooled 2022-26 {cell(pl)}; seasons "
                  + " ".join(f"{y} {cell(d)}" for y, d in per.items())
                  + f"; wins/ties {v.get('wins_or_ties')}; path {v.get('path')}; best on all seasons {full:g}")
            res["nested"][fam][p] = {"mae": {str(v): mae[v] for v in mae}, "picks": picks, "pooled": pl,
                                     "seasons": {str(y): d for y, d in per.items()}, "path": v.get("path"),
                                     "two_se": v.get("two_se"), "small_win": v.get("small_win"),
                                     "wins_or_ties": v.get("wins_or_ties"), "best_all": full}

    # ---- QB pick-right (the served position): no constant here is a QB input, so it cannot move
    m = D.graded & (D.pos == "QB") & ~np.isnan(base) & np.isin(D.season, SEASONS)
    rows = [((int(D.season[i]), int(D.week[i])), float(base[i]), float(D.actual[i])) for i in np.where(m)[0]]
    hr = pairwise.hit_rate(rows)
    print(f"\nQB pick-right (Base, 2021-26): {hr}")
    res["qb_pick_right"] = hr
    (out / "stage11_results.json").write_text(json.dumps(E._clean(res), indent=1, default=str))
