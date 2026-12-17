#!/usr/bin/env python3
"""score.py: the paired comparisons of reports/wr_fix.md (offline, numpy). + = the change is better.

    score.py base MAT_OFF MAT_ON                    # the Base model per position, share denominator off -> on
    score.py blend FRAME_OFF FRAME_ON               # the served WR number, walk-forward files rebuilt off and on
    score.py l2 FRAME L2_NPZ... [--record]          # registered L2 inputs and weights on the served number
    score.py shift FRAME [--record]                 # season_top_shift (primary) and mix_level (diagnostic)

Rolling origin 2021-26, identical rows, SEs clustered by team-game (research_ranks_back.compare); the verdict is
protocol.verdict with the registry entry (reports/registry/wr_fix_20261216.json)."""
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "bakeoff"), str(SCRIPTS / "dev" / "mccgap"), str(Path(__file__).parent)]
import protocol as P  # noqa: E402
import research_ranks_back as RB  # noqa: E402

REG = SCRIPTS.parent / "reports" / "registry" / "wr_fix_20261216.json"
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
OWNER_Z = -2.0      # owner, 16 Dec 2026: on unless clearly harmful (pooled and 2026 z >= -2)


def compare(y, a, b, season, clus, mask=None):
    """research_ranks_back.compare with the per-season rows protocol.verdict reads ("per")."""
    import math
    ok = ~np.isnan(a) & ~np.isnan(b) & ~np.isnan(y)
    if mask is not None:
        ok &= mask
    per = {}
    for s in SEASONS:
        k = ok & (season == s)
        n = int(k.sum())
        if n < 20:
            continue
        ea, eb = np.abs(a[k] - y[k]), np.abs(b[k] - y[k])
        d = ea - eb
        u, inv = np.unique(clus[k], return_inverse=True)
        sums = np.bincount(inv, weights=d - d.mean())
        se = math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
        per[s] = {"gain": float(d.mean()), "se": se, "mae_a": float(ea.mean()), "mae_b": float(eb.mean()), "n": n,
                  "pct": float(d.mean() / ea.mean()), "z": (float(d.mean() / se) if se else (0.0 if d.mean() == 0 else None))}
    c = RB.compare(y, a, b, season, clus, mask)
    if c is not None:
        c["per"] = per
    return c


def per_season(c):
    return c["per"]


def cell(c):
    return "n/a" if c is None else f"{100 * c['pct']:+.2f}% (z {c['z']:+.1f})"


def row(name, y, a, b, season, cl, target, sound=None, idea=None, variant=None, record=False):
    c = compare(y, a, b, season, cl)
    t = compare(y, a, b, season, cl, target) if target is not None else None
    s26 = c["seasons"].get(2026, (0.0, 0.0, 0))
    seas = " ".join(f"{100 * c['seasons'][s][0]:+.2f}" for s in SEASONS if s in c["seasons"])
    sub = None if t is None else {"gain": t["pct"] * t["mae_a"], "se": None, "z": t["z"], "n": t["n"]}
    reg = P.Registry(REG)
    kw = {"registry_entry": reg.entry(idea, variant)} if idea else {}
    v = P.verdict(per_season(c), subset=sub, sound=sound, **kw)
    owner = (c["z"] or 0) >= OWNER_Z and (s26[1] or 0) >= OWNER_Z
    t26 = "n/a" if t is None or 2026 not in t["seasons"] else f"{100 * t['seasons'][2026][0]:+.2f}% (z {t['seasons'][2026][1]:+.1f})"
    print(f"| {name} | {cell(c)} | {c['won']}/{c['of']} | {seas} | {100 * s26[0]:+.2f}% (z {s26[1]:+.1f}) | {cell(t)} | {t26} | "
          f"{c['mae_a']:.4f} -> {c['mae_b']:.4f} | {v['path'] or 'none'} | {'not clearly harmful' if owner else 'harmful'} |")
    if not v["path"]:
        print(f"|   no path: {'; '.join(v['reasons']) or v.get('registry') or 'see two_se'} | | | | | | | | | |")
    if record and idea:
        reg.record(idea, variant, {"pooled_pct": c["pct"], "z": c["z"], "won": c["won"], "seasons": {str(k): list(x) for k, x in c["seasons"].items()},
                                   "targeted": None if t is None else {"pct": t["pct"], "z": t["z"], "n": t["n"]},
                                   "path": v["path"], "owner_rule": owner})
    return c, t, v


HEAD = ("| Change | Pooled | Won/tied | 2021 .. 2026 (%) | 2026 | Targeted | Targeted 2026 | MAE | Path | Owner's rule |\n"
        "|---|---|---|---|---|---|---|---|---|---|")


def coin(y, p, m):
    d = (y - p)[m]
    return 100 * float(((d > 0) + 0.5 * (d == 0)).mean()), float(np.median(d)), float(np.abs(d).mean()), int(m.sum())


def coin_table(y, a, b, season, top):
    print("\n| Rows | n | Coin rate before -> after | Median miss | MAE |\n|---|---|---|---|---|")
    for nm, m in (("all, pooled", np.ones(len(y), bool)), ("all, 2026", season == 2026), ("top 24, pooled", top),
                  ("top 24, 2024", top & (season == 2024)), ("top 24, 2026", top & (season == 2026))):
        x, z = coin(y, a, m), coin(y, b, m)
        print(f"| {nm} | {x[3]} | {x[0]:.1f}% -> {z[0]:.1f}% | {x[1]:+.2f} -> {z[1]:+.2f} | {x[2]:.4f} -> {z[2]:.4f} |")


def base(off, on):
    import data as D
    print(HEAD)
    for pos in ("RB", "WR", "TE"):
        A, B = D.Mat(pos, root=off), D.Mat(pos, root=on)
        ka = {(s, w, p): i for i, (s, w, p) in enumerate(zip(A.season, A.week, A.pid))}
        ia, ib = zip(*[(ka[k], j) for j, k in enumerate(zip(B.season, B.week, B.pid)) if k in ka and B.graded[j]])
        ia, ib = np.array(ia), np.array(ib)
        share = "om_csh_c" if pos == "RB" else ("om_tsh_c" if pos == "WR" else "om_tsh")
        d = B.L[ib, B.legacy.index(share)] - A.L[ia, A.legacy.index(share)]
        ok = ~np.isnan(A.champ[ia]) & ~np.isnan(B.champ[ib])
        row(f"Base {pos} ({int(ok.sum())} rows; share +2 points on {int((d >= 0.02).sum())})", A.y[ia], A.champ[ia], B.champ[ib], A.season[ia],
            A.cluster[ia], d >= 0.02, sound="a share's denominator adds to what the team throws", idea="share_denominator" if pos == "WR" else None,
            variant="part_n4" if pos == "WR" else None)
        print(f"|   {pos}: mean share off {np.nanmean(A.L[ia, A.legacy.index(share)]):.4f} on {np.nanmean(B.L[ib, B.legacy.index(share)]):.4f}; "
              f"moved 0.5+ points on {int((np.abs(d) >= 0.005).sum())} rows | | | | | | | | | |")


def load(frame):
    return dict(np.load(Path(frame) / "frame.npz", allow_pickle=True))


def blend(off, on, record, ref=None, idea="share_denominator", variant="part_n4", name="share denominator",
          sound="a share's denominator adds to what the team throws"):
    """ref: a frame built before the fix reached the cached rows (its om_tsh is the old share input)."""
    import diag as G
    A, B = load(off), load(on)
    if ref:
        R = load(ref)
        old = dict(zip(R["key"], R["om_tsh"]))
        A["om_tsh"] = np.array([old.get(k, np.nan) for k in A["key"]])
    kb = {k: i for i, k in enumerate(B["key"])}
    ia = np.array([i for i, k in enumerate(A["key"]) if k in kb])
    ib = np.array([kb[A["key"][i]] for i in ia])
    A = {k: v[ia] for k, v in A.items()}
    B = {k: v[ib] for k, v in B.items()}
    cl = np.array([f"{s}-{w}-{t}" for s, w, t in zip(A["season"], A["week"], A["team"])])
    top = G.rank_in_week(A, A["served"]) <= 24
    up = ((B["om_tsh"] - A["om_tsh"]) >= 0.02) if idea == "share_denominator" else top
    print(f"rows {len(ia)}; targeted rows {int(up.sum())}\n\n" + HEAD)
    row(f"{name}: served WR", A["y"], A["served"], B["served"], A["season"], cl, up, sound=sound, idea=idea, variant=variant, record=record)
    for n, lab in (("l2", "median regression"), ("m1", "trees"), ("champ", "Base model (in the walk-forward file)")):
        row(f"  {lab}", A["y"], A[n], B[n], A["season"], cl, up)
    row("  served, top 24 as the targeted rows", A["y"], A["served"], B["served"], A["season"], cl, top)
    coin_table(A["y"], A["served"], B["served"], A["season"], top)


def l2(frame, files, record):
    import diag as G
    A = load(frame)
    cl = np.array([f"{s}-{w}-{t}" for s, w, t in zip(A["season"], A["week"], A["team"])])
    top = G.rank_in_week(A, A["served"]) <= 24
    V = {}
    for f in files:
        z = np.load(f, allow_pickle=True)
        ix = {k: i for i, k in enumerate(z["key"])}
        j = np.array([ix.get(k, -1) for k in A["key"]])
        for n in z.files:
            if n not in ("key", "top"):
                V[n] = np.where(j >= 0, z[n][j], np.nan)
    c0 = V.pop("control")
    # the member's weight in the served number: half of the plain recipe, (1 - w)/2 with the rank member (w 0.15), then the leans
    wt = np.where(A["rank_served"], 0.425, 0.5) * (1 - A["lw"])
    print(f"control L2 (4-weekly refits) MAE {np.nanmean(np.abs(c0 - A['y'])):.4f}; the weekly member's {np.abs(A['l2'] - A['y']).mean():.4f}\n\n" + HEAD)
    ideas = {"xtgt_l4": "wr_input_recent_targets", "vet_x_lvl": "wr_input_veteran", "ez_x_imp": "wr_input_end_zone", "starters_w2": "wr_weights"}
    why = {"xtgt_l4": "expected targets on his recent role", "vet_x_lvl": "age decline", "ez_x_imp": "touchdowns follow end-zone targets"}
    for n, v in V.items():
        ok = ~np.isnan(v) & ~np.isnan(c0)
        new = np.where(ok, np.maximum(A["served"] + wt * (v - c0), 0.0), np.nan)
        row(f"{n}: served", A["y"], np.where(ok, A["served"], np.nan), new, A["season"], cl, top, sound=why.get(n), idea=ideas.get(n), variant=n, record=record)
        row(f"  {n}: the member alone", A["y"], c0, v, A["season"], cl, top)


def shift(frame, record):
    import cand as C
    import diag as G
    A = load(frame)
    cl = np.array([f"{s}-{w}-{t}" for s, w, t in zip(A["season"], A["week"], A["team"])])
    top = G.rank_in_week(A, A["served"]) <= 24
    u, const, lvl = C.walk(A)
    raw = np.maximum(u + const, 0.0)
    today = C.lean(A, raw)
    raw_l = np.maximum(u + lvl, 0.0)                 # the level shift (on at WR since 16 Dec)
    with_l = C.lean(A, raw_l)
    print(HEAD)
    row("level shift (on today; reference)", A["y"], today, with_l, A["season"], cl, top)
    st = C.season_top(A, raw_l)
    new = C.lean(A, raw_l + st)
    row("season_top_shift on the level-shifted number", A["y"], with_l, new, A["season"], cl, top,
        sound="the starters' miss is a season level", idea="wr_weights", variant="season_top_shift", record=record)
    row("  the same on the constant-shifted number", A["y"], today, C.lean(A, raw + C.season_top(A, raw)), A["season"], cl, top)
    # diagnostic: the member mix at 10+
    sw = A["season"] * 100 + A["week"]
    hi = raw >= 10
    grid = np.arange(0.3, 0.71, 0.1)
    mix = A["e4"].copy()
    for q in np.unique(sw):
        te, tr = (sw == q) & hi, (sw < q) & hi & (A["season"] >= 2023)
        if tr.sum() < 300 or not te.any():
            continue
        best = min(grid, key=lambda g: np.abs(g * A["l2"][tr] + (1 - g) * A["m1"][tr] - A["y"][tr]).mean())
        mix[te] = best * A["l2"][te] + (1 - best) * A["m1"][te]
    um = np.where(A["rank_served"], u + 0.85 * (mix - A["e4"]), mix)
    row("mix_level (diagnostic)", A["y"], today, C.lean(A, np.maximum(um + const, 0.0)), A["season"], cl, top,
        idea="wr_weights", variant="mix_level", record=record)
    coin_table(A["y"], with_l, new, A["season"], top)
    k = (A["season"] == 2026) & (raw_l >= 10)
    print(f"\n2026 rows at 10+: {int(k.sum())}; the shift served in the latest week: {st[sw == sw.max()].max():+.2f}")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--record"]
    rec = "--record" in sys.argv
    {"base": lambda: base(a[1], a[2]), "blend": lambda: blend(a[1], a[2], rec, a[3] if len(a) > 3 else None),
     "vet": lambda: blend(a[1], a[2], rec, None, "wr_input_veteran", "vet_x_lvl", "veteran input (weekly refits, the job's own fit)", "age decline"), "l2": lambda: l2(a[1], a[2:], rec),
     "shift": lambda: shift(a[1], rec)}[a[0]]()
