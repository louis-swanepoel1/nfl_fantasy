"""The return lean exactly as wired (blend_model.RET_LEAN_*), switch off against on (offline; numpy).
reports/research_return_points.md, section 3.

    RP_MAT=... RP_WF=... python3 scripts/dev/returnpts/wired.py POS [--json OUT]

Both sides are served by the live functions (blend_model.lean_weight_for, lean) from the same unleaned number and
champion, the row's implied total, QB-change fields and om_ret (the champion's own column in the matrix's legacy
block: point-in-time, games strictly before the week). Off must equal the served number of rp_common.load exactly;
off against off is the control (exactly 0).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rp_common as RC  # noqa: E402
import rp_variants as V  # noqa: E402

C = RC.C


def served(pos, raw, champ, M, on):
    import blend_model as BM
    keep = BM.RET_LEAN_POS
    BM.RET_LEAN_POS = (pos,) if on else ()
    try:
        cols = {c: C.col(M, c) for c in BM.QB_LEAN_COLS if c in M.ci}
        leg = list(M.legacy)
        for c in (BM.RET_LEAN_COL,) + tuple(BM.QB_LEAN_COLS):
            if c not in cols and c in leg:
                cols[c] = M.L[:, leg.index(c)].astype(float)
        imp = M.L[:, leg.index("implied")].astype(float)
        out, w = raw.copy(), np.zeros(M.n)
        for i in range(M.n):
            if np.isnan(raw[i]) or np.isnan(champ[i]):
                continue
            r = {c: (None if np.isnan(v[i]) else float(v[i])) for c, v in cols.items()}
            w[i] = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), pos, r)
            out[i] = BM.lean(float(raw[i]), None, float(champ[i]), None, w[i])[0]
        return out, w, BM.RET_LEAN_COL in cols
    finally:
        BM.RET_LEAN_POS = keep


def main(pos):
    M, sv, raw, champ, k = RC.load(pos)
    off, w0, has = served(pos, raw, champ, M, False)
    if not has:
        raise SystemExit(f"{pos}: the matrix has no om_ret column (the champion reads it at WR only)")
    assert np.allclose(off[k], sv[k], atol=1e-12), "switch off differs from the served number"
    on, w1, _ = served(pos, raw, champ, M, True)
    ret = RC.L.ret_yards_s(M) >= 20
    ev = V.events(M)
    res = {}
    print(f"### {pos}: the wired return lean, rows {int(k.sum())}; switch off = the served number exactly "
          f"(max diff {float(np.max(np.abs(off[k] - sv[k]))):.1e}); rows whose weight rises {int((k & (w1 > w0)).sum())}\n")
    print("| Side | Pooled | W/T | 2021 .. 2026 % | 2026 | Returners | Returner starters | Top 12 | Top 24 | "
          + " | ".join(ev) + " | Player-seasons: over / under late gain (z) | Rows moved > 0.5 | 2-SE | Sound |")
    print("|---|---|---|---|---|---|---|---|---|" + "---|" * len(ev) + "---|---|---|---|")
    for n, cs in (("control (off vs off)", off), ("on vs off", on)):
        e = C.evaluate(M, pos, off, cs, k, ret)
        f = e["pooled"]
        s26 = f["seasons"].get(2026, {})
        if n.startswith("control"):
            assert f["gain"] == 0
        seas = " ".join(f"{100 * d['pct']:+.2f}" for d in f["seasons"].values())
        evc = [C.fmt(C.cmp(M, off, cs, k & m)) + f" (n {int((k & m).sum())})" for m in ev.values()]
        sv_ = V.season_view(M, k, off, cs)
        psv = " / ".join(f"{sv_[s]['late_gain']:+.2f} ({sv_[s]['late_z'] if sv_[s]['late_z'] is not None else 0:+.1f})"
                         for s in ("over", "under"))
        moved = int((k & (np.abs(cs - off) > 0.5)).sum())
        print(f"| {n} | {C.fmt(f)} | {f['won_or_tied']}/{len(f['seasons'])} | {seas} | {100 * s26.get('pct', 0):+.2f}% "
              f"(z {s26.get('z') or 0:+.1f}) | {C.fmt(e['targeted'])} (n {e['targeted'].get('n')}) | "
              f"{C.fmt(e['targeted_st'])} (n {e['targeted_st'].get('n')}) | {C.fmt(e['top12'])} | {C.fmt(e['top24'])} | "
              + " | ".join(evc) + f" | {psv} | {moved} | {'pass' if e['two_se'] else 'fail'} | "
              f"{'pass' if e['sound'] else 'fail'} |")
        res[n] = {"pct": f.get("pct"), "z": f.get("z"), "won_or_tied": f.get("won_or_tied"),
                  "mae": [f.get("mae_a"), f.get("mae_b")],
                  "seasons": {int(s): [d["pct"], d["z"]] for s, d in f["seasons"].items()},
                  "returners": [e["targeted"].get("pct"), e["targeted"].get("z"), e["targeted"].get("n")],
                  "returner_starters": [e["targeted_st"].get("pct"), e["targeted_st"].get("z"), e["targeted_st"].get("n")],
                  "events": dict(zip(ev, evc)), "player_seasons": sv_, "moved": moved, "two_se": e["two_se"],
                  "sound": e["sound"]}
    H = RC.hist(M, RC.scoring())
    print("\n| Return points a game before the row | Rows | Share over the number: off | on | Median miss: off | on |")
    print("|---|---|---|---|---|---|")
    for n, a, b in (("none", 0, 1e-9), ("under 1", 1e-9, 1.0), ("1 to 2.67", 1.0, 40 / 15), ("2.67+ (40+ yd)", 40 / 15, 1e9)):
        m = k & (H["s"] >= a) & (H["s"] < b)
        print(f"| {n} | {int(m.sum())} | {100 * np.mean(M.y[m] > off[m]):.1f}% | {100 * np.mean(M.y[m] > on[m]):.1f}% | "
              f"{np.median(M.y[m] - off[m]):+.2f} | {np.median(M.y[m] - on[m]):+.2f} |")
    d = (on - off)[k]
    print(f"\nChange in the served number: mean {d.mean():+.3f}, largest {d.max():+.2f} / {d.min():+.2f}; "
          f"rows moved over 1 point {int((np.abs(d) > 1).sum())}.")
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1])
