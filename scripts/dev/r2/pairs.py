"""Round 2 redo: KDEF_KEEP and the close-call ratio (see register.py).

    python3 scripts/dev/r2/pairs.py <scratchpad>      # reads Stage 5/6/7's scratch files; writes <scratchpad>/r2/pairs.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "stage7"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bars_score as B7  # noqa: E402
import derive as D  # noqa: E402
import pairwise  # noqa: E402

KEEP_GRID = [round(-2 + 0.125 * i, 3) for i in range(41)]            # -2 to 3
BANDS = {"w1_6": (1, 6), "w7_12": (7, 12), "w13_17": (13, 17)}
LOGIT55 = math.log(0.55 / 0.45)
RNG = np.random.default_rng(24)


def trim(grid, x, today, lo=2, hi=98):
    a, b = np.percentile(x, lo), np.percentile(x, hi)
    return [g for g in grid if (a <= g <= b) or g == today]


# ------------------------------------------------------------------ KDEF_KEEP
def keep(kd, prev, cur, out):
    t12 = B7.top12_pairs(kd)
    _, two = B7.kdef_moves(kd, prev, cur)
    res = {}
    stack = []
    for i, pos in enumerate(("K", "DEF")):
        t = t12[pos]
        m = np.vstack([np.c_[t[:, 0], t[:, 1], t[:, 2], t[:, 3]], np.c_[t[:, 0], t[:, 1], -t[:, 2], -t[:, 3]]])
        stack.append(np.c_[m, np.full(len(m), i)])
    S = np.vstack(stack)
    G = trim(KEEP_GRID, S[:, 2], 0.5)
    mk = lambda m: np.where(m[:, [2]] >= np.asarray(G)[None, :], m[:, [3]], 0.0)       # noqa: E731
    cl = S[:, 0] * 100 + S[:, 1]
    M = mk(S)
    res["pooled"] = D.readings(M, cl, S[:, 0], G, 0.5)
    res["pooled"]["cells"] = {"K": D.interaction(M, cl, S[:, 4] == 0, G), "DEF": D.interaction(M, cl, S[:, 4] == 1, G)}
    for name, (lo, hi) in BANDS.items():
        res["pooled"]["cells"][name] = D.interaction(M, cl, (S[:, 1] >= lo) & (S[:, 1] <= hi), G)
    print("KEEP pooled (top-12 pairs, both orientations)", D.brief(res["pooled"]))
    for k, v in res["pooled"]["cells"].items():
        print("   cell", k, v)
    for i, pos in enumerate(("K", "DEF")):
        k = S[:, 4] == i
        res[pos] = {"top12": D.readings(M[k], cl[k], S[k, 0], G, 0.5)}
        print("KEEP", pos, D.brief(res[pos]["top12"]))
        t = two[pos]
        res[pos]["league_pairs"] = int(len(t))
        if len(t) >= 30:
            Ml = np.where(t[:, [2]] >= np.asarray(G)[None, :], t[:, [3]], 0.0)
            res[pos]["league"] = D.readings(Ml, t[:, 0] * 100 + t[:, 1], t[:, 0], G, 0.5)
            print("   league", D.brief(res[pos]["league"]))
            # does Sleeper's starter carry information our number lacks? realised (other - starter) at our gap near 0
            near = np.abs(t[:, 2]) < 1.0
            res[pos]["league_near_tie"] = {"n": int(near.sum()), "other_minus_starter": round(float(t[near, 3].mean()), 2),
                                           "se": round(float(t[near, 3].std() / max(1, near.sum()) ** 0.5), 2)}
            print("   near tie", res[pos]["league_near_tie"])
    out["keep"] = res


# ------------------------------------------------------------------ CLOSE
def fit_b(x, y, w=None):
    """P(right) = 1 / (1 + exp(-b x)), x = 1 - ratio; weighted MLE of the one slope by Newton."""
    w = np.ones(len(x)) if w is None else w
    b = 3.0
    for _ in range(30):
        p = 1 / (1 + np.exp(-b * x))
        g = (w * (y - p) * x).sum()
        h = (w * p * (1 - p) * x * x).sum()
        if h <= 0:
            break
        step = g / h
        b += step
        if abs(step) < 1e-7:
            break
    return float(b)


def star(b):
    return float(1 - LOGIT55 / b) if b > 0 else float("nan")


def close_fit(ratio, hit, season, cl, w=None, boots=300):
    ok = ~np.isnan(ratio) & ~np.isnan(hit) & (ratio > 0) & (ratio <= 1)
    ratio, hit, season, cl = ratio[ok], hit[ok], season[ok], cl[ok]
    w = np.ones(len(ratio)) if w is None else w[ok]
    x = 1 - ratio
    b = fit_b(x, hit, w)
    ids, inv = np.unique(cl, return_inverse=True)
    bs = []
    for _ in range(boots):
        mult = np.bincount(RNG.integers(0, len(ids), len(ids)), minlength=len(ids))[inv]
        bs.append(star(fit_b(x, hit, w * mult)))
    bs = np.array(bs)
    seasons = sorted(set(season.tolist()))
    picks = {int(S): round(star(fit_b(x[season < S], hit[season < S], w[season < S])), 3) for S in seasons[1:]}
    bins = []
    for lo in [round(0.5 + 0.05 * i, 2) for i in range(10)]:
        k = (ratio >= lo) & (ratio < lo + 0.05)
        if k.sum():
            p = float((w[k] * hit[k]).sum() / w[k].sum())
            bins.append({"bin": lo, "n": int(k.sum()), "right": round(p, 3),
                         "fit": round(float(1 / (1 + math.exp(-b * (1 - lo - 0.025)))), 3)})
    return {"n": int(len(ratio)), "b": round(b, 3), "ratio_55": round(star(b), 3), "se": round(float(np.nanstd(bs)), 3),
            "ci68": [round(float(np.nanpercentile(bs, 16)), 3), round(float(np.nanpercentile(bs, 84)), 3)],
            "ci95": [round(float(np.nanpercentile(bs, 2.5)), 3), round(float(np.nanpercentile(bs, 97.5)), 3)],
            "nested_picks": picks, "proposed": picks.get(int(seasons[-1])), "bins": bins}


def generic_pos(skill):
    out, top = [], {"RB": 36, "WR": 48, "TE": 18}
    for (s, w), pool in sorted(skill.items()):
        if w > B7.last_week(s):
            continue
        for pi, (pos, n) in enumerate(top.items()):
            ps = sorted(((v, a, i) for i, (v, a, p) in pool.items() if p == pos), key=lambda x: (-x[0], x[2]))[:n]
            for i in range(len(ps)):
                for j in range(i + 1, len(ps)):
                    hi, lo = ps[i], ps[j]
                    if hi[0] > lo[0] > 0:
                        out.append((s, w, lo[0] / hi[0], pairwise.hit(hi[0], lo[0], hi[1], lo[1]), hi[0], pi))
    return np.array(out, float).reshape(-1, 6)


def flag_test(ratio, hit, cl, lo, hi):
    """Pick-right of the calls with lo <= ratio < hi, against 55%."""
    k = (ratio >= lo) & (ratio < hi) & ~np.isnan(hit)
    if k.sum() < 5:
        return {"n": int(k.sum())}
    t, se, _ = D.tot_se(hit[k] - 0.55, cl[k])
    return {"n": int(k.sum()), "right": round(float(hit[k].mean()), 3), "se": round(se / k.sum(), 3) if se else None,
            "z_vs_55": round(t / se, 2) if se else None}


def close(skill, prev, out):
    _, _, _, pairs, _ = B7.pickups(skill, prev)
    L = pairs[~np.isnan(pairs[:, 4]) & ~np.isnan(pairs[:, 5]) & (pairs[:, 4] > 0) & (pairs[:, 4] <= 1)]
    startv = L[:, 2] / np.maximum(1 - L[:, 4], 1e-9)                       # the starter's number
    startv = np.where(L[:, 4] >= 0.999, np.nan, startv)
    cl = L[:, 0] * 100 + L[:, 1]
    res = {"league": close_fit(L[:, 4], L[:, 5], L[:, 0], cl)}
    res["league"]["cumulative_rule"] = B7.close_curve(pairs[:, 4], pairs[:, 5], pairs[:, 0], pairs[:, 0] * 100 + pairs[:, 1])["derived"]
    res["league"]["starter_number_median"] = round(float(np.nanmedian(startv)), 2)
    res["league"]["share_flagged_today"] = round(float((L[:, 4] >= 0.9).mean()), 3)
    print("CLOSE league", {k: v for k, v in res["league"].items() if k != "bins"})
    print("   bins", [(b["bin"], b["n"], b["right"], b["fit"]) for b in res["league"]["bins"]])
    cells = {}
    for i, pos in enumerate(("RB", "WR", "TE")):
        k = L[:, 6] == i
        cells[pos] = close_fit(L[k, 4], L[k, 5], L[k, 0], cl[k], boots=200)
    for name, (lo, hi) in BANDS.items():
        k = (L[:, 1] >= lo) & (L[:, 1] <= hi)
        cells[name] = close_fit(L[k, 4], L[k, 5], L[k, 0], cl[k], boots=200)
    med = np.nanmedian(startv)
    for name, k in (("starter_under_median", startv < med), ("starter_over_median", startv >= med),
                    ("era_2023_24", L[:, 0] <= 2024), ("era_2025_26", L[:, 0] >= 2025)):
        cells[name] = close_fit(L[k, 4], L[k, 5], L[k, 0], cl[k], boots=200)
    pooled = res["league"]
    for k_, c in cells.items():
        c["z_vs_pooled"] = round((c["ratio_55"] - pooled["ratio_55"]) / max(1e-9, (c["se"] ** 2 + pooled["se"] ** 2) ** 0.5), 2)
        print("   cell", k_, {x: c[x] for x in ("n", "ratio_55", "se", "ci68", "z_vs_pooled")})
    res["league_cells"] = cells
    # the general population, and the same re-weighted to the league calls' mix
    Gp = generic_pos(skill)
    gcl = Gp[:, 0] * 100 + Gp[:, 1]
    res["generic"] = close_fit(Gp[:, 2], Gp[:, 3], Gp[:, 0], gcl, boots=100)
    print("CLOSE generic", {k: v for k, v in res["generic"].items() if k != "bins"})
    band = lambda v: np.clip(np.floor(v / 2), 0, 12)                                  # noqa: E731
    lk = L[:, 6] * 100 + band(np.nan_to_num(startv, nan=0.0))
    gk = Gp[:, 5] * 100 + band(Gp[:, 4])
    lshare = {k: (lk == k).mean() for k in np.unique(lk)}
    gshare = {k: (gk == k).mean() for k in np.unique(gk)}
    w = np.array([lshare.get(k, 0.0) / gshare[k] for k in gk])
    res["matched"] = close_fit(Gp[:, 2], Gp[:, 3], Gp[:, 0], gcl, w=w, boots=100)
    res["matched"]["weight_covered"] = round(float(sum(v for k, v in lshare.items() if k in gshare)), 3)
    print("CLOSE generic matched to the league calls", {k: v for k, v in res["matched"].items() if k != "bins"})
    res["generic_cells"] = {pos: close_fit(Gp[Gp[:, 5] == i, 2], Gp[Gp[:, 5] == i, 3], Gp[Gp[:, 5] == i, 0], gcl[Gp[:, 5] == i], boots=60)
                            for i, pos in enumerate(("RB", "WR", "TE"))}
    for k_, c in res["generic_cells"].items():
        print("   generic cell", k_, {x: c[x] for x in ("n", "ratio_55", "se", "ci68")})
    for lo, hi in ((0, 6), (6, 8), (8, 10), (10, 12), (12, 16), (16, 99)):
        k = (Gp[:, 4] >= lo) & (Gp[:, 4] < hi)
        c = close_fit(Gp[k, 2], Gp[k, 3], Gp[k, 0], gcl[k], boots=40)
        res.setdefault("generic_by_level", {})[f"{lo}_{hi}"] = {x: c[x] for x in ("n", "ratio_55", "se")}
        print("   generic by the higher number", lo, hi, res["generic_by_level"][f"{lo}_{hi}"])
    # the sound path for a display flag, at the league's proposed line and the matched one
    for tag, r in (("league_proposed", res["league"]["proposed"]), ("league_pooled", res["league"]["ratio_55"]),
                   ("matched_pooled", res["matched"]["ratio_55"]), ("swap_0.85_to_proposed", None)):
        if tag.startswith("swap"):
            r, today = res["league"]["proposed"], 0.85
        else:
            today = 0.9
        lo, hi = min(r, today), max(r, today)
        ch = flag_test(L[:, 4], L[:, 5], cl, lo, hi)
        ch26 = flag_test(L[L[:, 0] == 2026, 4], L[L[:, 0] == 2026, 5], cl[L[:, 0] == 2026], lo, hi)
        fl = flag_test(L[:, 4], L[:, 5], cl, r, 1.01)
        fl26 = flag_test(L[L[:, 0] == 2026, 4], L[L[:, 0] == 2026, 5], cl[L[:, 0] == 2026], r, 1.01)
        sign = 1 if r > today else -1               # a higher line drops flags: the dropped calls should be right 55%+
        res.setdefault("sound", {})[tag] = {"line": r, "today": today, "changed": ch, "changed_2026": ch26, "flagged": fl,
                                            "flagged_2026": fl26, "sign": sign}
        print("CLOSE sound", tag, res["sound"][tag])
    out["close"] = res


def main(pad: Path):
    skill, kd, prev, cur, nomap = B7.load(pad / "stage7")
    out = {}
    keep(kd, prev, cur, out)
    close(skill, prev, out)
    (pad / "r2" / "pairs.json").write_text(json.dumps(out, indent=1, default=float))
    print("wrote")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
