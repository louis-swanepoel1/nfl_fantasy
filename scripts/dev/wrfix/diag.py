#!/usr/bin/env python3
"""diag.py FRAME_DIR MAT_DIR: where the served WR number misses (reports/wr_fix.md, section 1). Offline, numpy.

FRAME_DIR holds scripts/dev/mccgap/gap.py's frame.npz (the served number rebuilt from the walk-forward file, rolling
origin 2021-26); MAT_DIR the Blend's training matrix (mat_WR.npz, every input column). Miss = scored - served; a
calibrated median has half the rows above it ("Coin rate"). z of a share is against 50%, clustered by team-game."""
import math
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "bakeoff")]


def load(frame, mat):
    import data as D
    A = dict(np.load(Path(frame) / "frame.npz", allow_pickle=True))
    M = D.Mat("WR", root=mat)
    ix = {f"{s}|{w}|{p}": i for i, (s, w, p) in enumerate(zip(M.season, M.week, M.pid))}
    A["mi"] = np.array([ix.get(k, -1) for k in A["key"]])
    return A, M


def col(A, M, c):
    v = np.full(len(A["y"]), np.nan)
    ok = A["mi"] >= 0
    v[ok] = M.X[A["mi"][ok], M.ci[c]]
    return v


def rank_in_week(A, v):
    r = np.zeros(len(v), int)
    sw = A["season"] * 100 + A["week"]
    for k in np.unique(sw):
        m = np.where(sw == k)[0]
        r[m[np.argsort(-v[m], kind="stable")]] = np.arange(1, len(m) + 1)
    return r


def coin(A, m, served="served"):
    n = int(m.sum())
    if n < 30:
        return None
    d = (A["y"] - A[served])[m]
    up = (d > 0) + 0.5 * (d == 0)
    cl = np.array([f"{s}-{w}-{t}" for s, w, t in zip(A["season"][m], A["week"][m], A["team"][m])])
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=up - 0.5)
    se = math.sqrt(float((sums ** 2).sum())) / n
    return {"n": n, "above": float(up.mean()), "z": float((up.mean() - 0.5) / se) if se else 0.0,
            "median": float(np.median(d)), "mean": float(d.mean()), "mae": float(np.abs(d).mean())}


def line(name, A, m, served="served"):
    c, c26 = coin(A, m, served), coin(A, m & (A["season"] == 2026), served)
    if c is None:
        return
    s26 = "n/a" if c26 is None else f"{100 * c26['above']:.0f}% (z {c26['z']:+.1f}, n {c26['n']}, median {c26['median']:+.2f})"
    print(f"| {name} | {c['n']} | {100 * c['above']:.1f}% | {c['z']:+.1f} | {c['median']:+.2f} | {c['mean']:+.2f} | "
          f"{c['mae']:.2f} | {s26} |")


HEAD = "| Rows | n | Coin rate | z | Median miss | Mean miss | MAE | 2026 |\n|---|---|---|---|---|---|---|---|"
TIERS = (("top 12", 1, 12), ("13-24", 13, 24), ("25-36", 25, 36), ("37-60", 37, 60), ("61+", 61, 999))


def main(frame, mat):
    A, M = load(frame, mat)
    rk = rank_in_week(A, A["served"])
    print("### A. by our own rank that week\n\n" + HEAD)
    line("all graded rows", A, np.ones(len(rk), bool))
    for n, a, b in TIERS:
        line(n, A, (rk >= a) & (rk <= b))
    for s in (2021, 2022, 2023, 2024, 2025, 2026):
        c = coin(A, (rk <= 24) & (A["season"] == s))
        print(f"| top 24, {s} | {c['n']} | {100 * c['above']:.1f}% | {c['z']:+.1f} | {c['median']:+.2f} | {c['mean']:+.2f} | {c['mae']:.2f} | |")
    print("\n### B. which member (median miss / share above / MAE; each member with its own walk-forward median shift)\n")
    print("| Rows | " + " | ".join(f"{n}" for n in ("median regression", "trees", "mean of the two", "rank recipe", "Base", "served", "Sleeper")) + " |")
    print("|---|" + "---|" * 7)
    sw = A["season"] * 100 + A["week"]
    B = dict(A)
    for n in ("l2", "m1", "e4", "r3", "champ"):
        v = np.where(np.isnan(A[n]), A["e4"], A[n])
        sh = np.zeros(len(v))
        for k in np.unique(sw):
            tr = sw < k
            if tr.sum() > 300:
                sh[sw == k] = np.median((A["y"] - v)[tr])
        B[n + "_s"] = np.maximum(v + sh, 0.0)
    B["sl"] = np.where(np.isnan(A["sleeper"]), np.nan, A["sleeper"])
    for nm, m in [("all", np.ones(len(rk), bool))] + [(n, (rk >= a) & (rk <= b)) for n, a, b in TIERS] + \
            [("top 24, 2024", (rk <= 24) & (A["season"] == 2024)), ("top 24, 2026", (rk <= 24) & (A["season"] == 2026))]:
        cells = []
        for n in ("l2_s", "m1_s", "e4_s", "r3_s", "champ_s", "served", "sl"):
            mm = m & ~np.isnan(B[n])
            c = coin(B, mm, n)
            cells.append("n/a" if c is None else f"{c['median']:+.2f} / {100 * c['above']:.0f}% / {c['mae']:.2f}")
        print(f"| {nm} | " + " | ".join(cells) + " |")
    print("\n### C. by what he is and where he plays (rows in our top 60 that week; thirds of each stat)\n\n" + HEAD)
    top = rk <= 60
    feats = [("last-4 target share", A["l4_share"]), ("share input (om_tsh_c)", A["om_tsh"]),
             ("last 4 minus share input", A["l4_share"] - A["om_tsh"]), ("implied team total", A["implied"]),
             ("games this season", A["n_games"])]
    for label, c in (("aDOT, season", "p_pbp_adot_s"), ("aDOT, last 4", "p_adot_l4"), ("air-yards share, last 4", "p_air_yards_share_l4"),
                     ("WOPR, last 4", "p_wopr_l4"), ("targets per route run", "p_tprr"), ("route share", "p_rsh"),
                     ("end-zone target share, season", "p_tgt_ez_tsh_s"), ("inside-10 target share, season", "p_tgt_i10_tsh_s"),
                     ("deep target share, last 4", "p_tgt_deep_sh_l4"), ("expected points (xFP) share, last 4", "p_ep_xfp_share_l4"),
                     ("points over expected, last 4", "p_ep_rec_fantasy_points_diff_l4"), ("separation (NGS), season", "p_ngs_rec_avg_separation_s"),
                     ("catchable-target rate (FTN)", "p_ftn_catchable"), ("snap share, last 4", "p_snap_offense_pct_l4"),
                     ("QB quality (qb_good)", "qb_good"), ("team pass rate (om_t_pass_rate)", "om_t_pass_rate"),
                     ("spread (+ = underdog)", "spread"), ("game total", "total"), ("return points a game (om_ret)", "om_ret"),
                     ("age", "p_age"), ("seasons in the league (om_yrs)", "om_yrs"), ("draft pick (log)", "om_pick"),
                     ("last season's points a game", "p_fantasy_points_ppr_ps"), ("vacated targets", "vacated")):
        for cc in (c, c[:-2] if c.endswith(("_s",)) else c):
            if cc in M.ci:
                feats.append((label, col(A, M, cc)))
                break
            leg = dict(zip(M.legacy, range(len(M.legacy))))
            if cc in leg:
                v = np.full(len(rk), np.nan)
                ok = A["mi"] >= 0
                v[ok] = M.L[A["mi"][ok], leg[cc]]
                feats.append((label, v))
                break
        else:
            print(f"| {label}: not a column | | | | | | | |")
    for label, v in feats:
        ok = top & ~np.isnan(v)
        if ok.sum() < 300:
            print(f"| {label}: {int(ok.sum())} rows | | | | | | | |")
            continue
        q1, q2 = np.quantile(v[ok], [1 / 3, 2 / 3])
        if q1 == q2:
            line(f"{label}: = {q1:.3g}", A, ok & (v <= q1))
            line(f"{label}: above", A, ok & (v > q1))
            continue
        line(f"{label}: low (to {q1:.3g})", A, ok & (v <= q1))
        line(f"{label}: middle", A, ok & (v > q1) & (v <= q2))
        line(f"{label}: high (over {q2:.3g})", A, ok & (v > q2))
    print("\n### D. scan: every input column against the miss (top-60 rows; t of the rank correlation with the sign of the miss, and with the miss)\n")
    ok = top & (A["mi"] >= 0)
    X = M.X[A["mi"][ok]]
    d = (A["y"] - A["served"])[ok]
    sg = np.sign(d)
    out = []
    for j, c in enumerate(M.cols):
        x = X[:, j].astype(float)
        k = ~np.isnan(x)
        if k.sum() < 2000 or np.nanstd(x) == 0:
            continue
        r = np.argsort(np.argsort(x[k])).astype(float)
        n = int(k.sum())
        c1 = np.corrcoef(r, sg[k])[0, 1]
        c2 = np.corrcoef(r, np.clip(d[k], -15, 15))[0, 1]
        k26 = k & (A["season"][ok] == 2026)
        c26 = np.corrcoef(np.argsort(np.argsort(x[k26])).astype(float), sg[k26])[0, 1] if k26.sum() > 200 else float("nan")
        out.append((c1 * math.sqrt(n), c2 * math.sqrt(n), c26 * math.sqrt(max(k26.sum(), 1)), n, c, M.groups[j]))
    ts = np.array([o[0] for o in out])
    print(f"columns scanned {len(out)}; |t| over 2: {int((np.abs(ts) > 2).sum())} (expected by chance {0.0455 * len(out):.0f}); "
          f"over 3: {int((np.abs(ts) > 3).sum())} (chance {0.0027 * len(out):.0f}); over 4: {int((np.abs(ts) > 4).sum())}")
    print("\n| Column | group | t (sign) | t (miss) | t 2026 (sign) | n |\n|---|---|---|---|---|---|")
    for o in sorted(out, key=lambda o: -abs(o[0]))[:30]:
        print(f"| {o[4]} | {o[5]} | {o[0]:+.1f} | {o[1]:+.1f} | {o[2]:+.1f} | {o[3]} |")
    # Sleeper's gap: information we lack
    sl = A["sleeper"] - A["served"]
    print("\n### E. Sleeper against our number (benchmark only)\n\n" + HEAD)
    k = ~np.isnan(sl)
    for nm, m in (("Sleeper 3+ above us", k & (sl >= 3)), ("1 to 3 above", k & (sl >= 1) & (sl < 3)), ("within 1", k & (np.abs(sl) < 1)),
                  ("1 to 3 below", k & (sl <= -1) & (sl > -3)), ("3+ below", k & (sl <= -3)),
                  ("top 24 and Sleeper 3+ above", k & (sl >= 3) & (rk <= 24))):
        line(nm, A, m)


if __name__ == "__main__":
    main(*sys.argv[1:3])
