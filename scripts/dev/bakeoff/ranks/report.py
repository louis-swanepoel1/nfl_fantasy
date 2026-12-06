"""Ranks test tables (offline): .cache/bakeoff_ranks/tables.md and results.json from the units on disk.

    .cache/venv/bin/python scripts/dev/bakeoff/ranks/report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import data as D  # noqa: E402
import feats as F  # noqa: E402
import harness as H  # noqa: E402

MAIN = ["R1", "R1-0", "R2", "R3", "R4", "R4-0", "R3.age3", "R3.noesh"]
CHECKS = {"R4.wk": "R4-0", "R4.ros": "R4-0", "R4.pre": "R4-0", "R4.esh": "R4-0", "R4": "R4-0", "R4.age3": "R4-0",
          "R2s": "R4-0", "R3.age3": "R3", "R3.noesh": "R3", "R3s": "R4-0", "R1.wk": "R1-0", "R1": "R1-0", "R1.age3": "R1-0"}


def masks(pos, M):
    """Event views, cached (the champion's rows are slow to build)."""
    p = H.OUT / f"masks_{pos}.npz"
    if p.exists():
        z = np.load(p)
        return {k: z[k] for k in z.files}
    import views as V
    mk = V.masks(M)
    mk = {k: np.asarray(v, bool) for k, v in mk.items()}
    np.savez_compressed(p, **mk)
    return mk


def pc(c, z="z"):
    if not c.get("n"):
        return "n 0"
    zz = c.get(z)
    return f"{100 * c['pct']:+.2f}% (z {zz:+.1f})" if zz is not None else f"{100 * c['pct']:+.2f}%"


def main():
    res = {}
    lines = []
    for pos in ("RB", "TE"):
        M = D.Mat(pos)
        R, cols = F.load(pos)
        import run as RR
        win = RR.final_preds(H.WINNER[pos], pos, M)
        P = {n: H.preds(n, pos, M) for n in list(MAIN) + list(CHECKS) if H.have(n, pos)}
        for m in ("L2r", "M1r", "R3m"):
            if H.have(m, pos):
                P[m] = H.preds(m, pos, M)
        ranked = (R[:, cols.index("rk_wk_none")] == 0) & (R[:, cols.index("ecr_wk_na")] == 0)
        mk = masks(pos, M)
        r = res[pos] = {}
        lines += [f"## {pos} (winner {H.WINNER[pos]})", "",
                  "| Variant | vs winner | z by game | won or tied | 2026 | vs champion | rows with a weekly rank | rows without |",
                  "|---|---|---|---|---|---|---|---|"]
        for n in [x for x in MAIN if x in P]:
            c = H.compare(M, win, P[n])
            cg = H.compare(M, win, P[n], by="game")
            cc = H.compare(M, M.champ, P[n])
            cw, cn = H.compare(M, win, P[n], ranked), H.compare(M, win, P[n], ~ranked)
            s26 = c["seasons"].get(2026, {})
            r[n] = {"vs_winner": c, "vs_winner_game": cg, "vs_champ": cc, "ranked": cw, "unranked": cn}
            lines.append(f"| {n} | {pc(c)} | {cg['z']:+.1f} | {c['won_or_tied']}/6 | {100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f}) "
                         f"| {pc(cc)} | {pc(cw)} n {cw['n']} | {pc(cn)} n {cn['n']} |")
        cw = H.compare(M, M.champ, win)
        lines += ["", f"Winner vs champion: {pc(cw)}.", "", "Per season (vs winner, %):", "",
                  "| Variant | " + " | ".join(map(str, D.TARGETS)) + " |", "|---|" + "---|" * 6]
        for n in [x for x in MAIN if x in r]:
            se = r[n]["vs_winner"]["seasons"]
            lines.append(f"| {n} | " + " | ".join(f"{100 * se[s]['pct']:+.2f} ({se[s]['z']:+.1f})" for s in D.TARGETS) + " |")
        lines += ["", "Rank part alone (each against its reference):", "", "| Check | gain | z | won or tied | 2026 |", "|---|---|---|---|---|"]
        r["checks"] = {}
        for n, ref in CHECKS.items():
            if n in P and ref in P:
                c = H.compare(M, P[ref], P[n])
                s26 = c["seasons"].get(2026, {})
                r["checks"][n] = c
                lines.append(f"| {n} vs {ref} | {100 * c['pct']:+.2f}% | {c['z']:+.1f} | {c['won_or_tied']}/6 | {100 * s26.get('pct', 0):+.2f}% |")
        for m, base in (("L2r", "L2"), ("M1r", "M1")):
            if m in P:
                c = H.compare(M, RR.final_preds(base, pos, M), P[m])
                r["checks"][m] = c
                lines.append(f"| member {m} vs {base} | {100 * c['pct']:+.2f}% | {c['z']:+.1f} | {c['won_or_tied']}/6 | "
                             f"{100 * c['seasons'][2026]['pct']:+.2f}% |")
        views = ["not_lead", "returner", "teammate_out", "qb_change", "new_team"]
        lead = ~mk["not_lead"] if "not_lead" in mk else None
        names = [x for x in MAIN if x in P]
        lines += ["", "Views (vs winner):", "", "| View | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
        vm = {"lead (starters)": lead, **{v: mk[v] for v in views if v in mk}}
        r["views"] = {}
        for v, m in vm.items():
            if m is None:
                continue
            cs = {n: H.compare(M, win, P[n], m) for n in names}
            r["views"][v] = cs
            lines.append(f"| {v} (n {cs[names[0]]['n']}) | " + " | ".join(pc(cs[n]) for n in names) + " |")
        if pos == "RB":
            hasm = ~np.isnan(M.matrix)
            c0 = H.compare(M, M.matrix, win, hasm)
            lines += ["", f"Against the matrix (rows with one; + = better than the matrix): winner {pc(c0)}"]
            r["matrix"] = {"winner": c0}
            for n in names:
                c = H.compare(M, M.matrix, P[n], hasm)
                r["matrix"][n] = c
                lines.append(f"- {n}: {pc(c)}")
        lines.append("")
        cov = {}
        for s in D.TARGETS:
            k = M.graded & (M.season == s)
            cov[s] = {"scrape": float((R[k, cols.index("rk_wk_none")] == 0).mean()), "ranked_wk": float(ranked[k].mean()),
                      "ranked_ros": float(((R[k, cols.index("rk_ros_none")] == 0) & (R[k, cols.index("ecr_ros_na")] == 0)).mean()),
                      "ranked_pre": float(((R[k, cols.index("rk_pre_none")] == 0) & (R[k, cols.index("ecr_pre_na")] == 0)).mean())}
        r["coverage"] = cov
        lines += ["Coverage (share of graded rows):", "", "| Season | weekly scrape | weekly rank | ROS rank | preseason rank |",
                  "|---|---|---|---|---|"]
        lines += [f"| {s} | {v['scrape']:.1%} | {v['ranked_wk']:.1%} | {v['ranked_ros']:.1%} | {v['ranked_pre']:.1%} |" for s, v in cov.items()]
        lines.append("")
    (H.OUT / "tables.md").write_text("\n".join(lines))
    (H.OUT / "results.json").write_text(json.dumps(res, default=float))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
