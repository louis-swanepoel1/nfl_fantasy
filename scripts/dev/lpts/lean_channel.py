"""League points history: the Base model's change carried onto the Blend's served number through the champion lean
(offline; numpy). reports/research_league_points.md.

    .cache/venv/bin/python scripts/dev/lpts/lean_channel.py POS [BASE_VARIANT ...]

main serves lean(Blend, champion, w(implied)); the champion is the Base model (own_model). A Base variant's change on
the same row (base_exp.py's walk: variant - control, matched by season, week and gsis) is added to the stored champion
series and the row re-served with the unchanged Blend number. This is one channel only: the Blend members also read
the Base fields (om_*) as inputs, which a rebuilt matrix would move too (not measured here; the full check does).
Rows without a matched Base row keep their champion number.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "blendfix2"))
sys.path.insert(0, str(HERE))

import common2 as C  # noqa: E402
import lpts_common as L  # noqa: E402
import evaluate as EV  # noqa: E402


def base_delta(pos, variant, M):
    import calibrate
    import own_model_eval as E
    rows = calibrate.load_rows()
    ids = E.sleeper_to_gsis()
    ctl = np.load(ROOT / ".cache" / "lpts" / "base_control.npy")
    var = np.load(ROOT / ".cache" / "lpts" / f"base_{variant}.npy")
    assert len(rows) == len(ctl), "Base rows differ from the experiment's"
    d = {}
    for i, r in enumerate(rows):
        if r["pos"] != pos or np.isnan(ctl[i]) or np.isnan(var[i]):
            continue
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        if g:
            d[(int(r["season"]), int(r["week"]), g)] = (var[i] - ctl[i], ctl[i])
    out = np.zeros(M.n)
    ctl_m = np.full(M.n, np.nan)
    hit = 0
    for i in range(M.n):
        x = d.get((int(M.season[i]), int(M.week[i]), str(M.pid[i])))
        if x:
            out[i], ctl_m[i] = x
            hit += 1
    return out, ctl_m, hit


def main(pos, variants):
    I, M, S0, raw, sv = EV.base(pos)
    k = C.base_mask(M, S0) & ~np.isnan(sv)
    ret = L.ret_yards_s(M) >= 20
    bonus = L.bonus_plays(M) >= 0.25
    print(f"### {pos}: Base variant through the champion lean, rows {int(k.sum())}\n")
    print("| Base variant | matched rows | stored champion vs Base control (mean abs diff) | Pooled | W/T | "
          "2021 .. 2026 % | 2026 | Returners | Returner starters | Bonus-heavy | Top 12 | 2-SE | Sound |\n"
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for v in variants:
        d, ctl, hit = base_delta(pos, v, M)
        champ = np.asarray(S0["champ"], float) + d
        S1 = dict(S0, champ=champ)
        cs = EV.serve(pos, raw, S1, M)
        ra = C.evaluate(M, pos, sv, cs, k, ret)
        rb = C.evaluate(M, pos, sv, cs, k, bonus)
        f = ra["pooled"]
        s26 = f["seasons"].get(2026, {})
        seas = " ".join(f"{100 * x['pct']:+.2f}" for x in f["seasons"].values())
        z = lambda r: (r.get("z") or 0.0) if r.get("n") else 0.0  # noqa: E731
        sound = (f.get("z") is not None and f["z"] >= -1 and (s26.get("z") or 0) >= -1
                 and min(z(ra["targeted"]), z(rb["targeted"])) >= -1)
        mm = k & ~np.isnan(ctl)
        print(f"| {v} | {int((k & (d != 0)).sum())} of {int(k.sum())} ({hit} matrix rows) | "
              f"{np.mean(np.abs(np.asarray(S0['champ'])[mm] - ctl[mm])):.2f} | {C.fmt(f)} | {f['won_or_tied']}/6 | {seas} | "
              f"{100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f}) | {C.fmt(ra['targeted'])} | "
              f"{C.fmt(ra['targeted_st'])} | {C.fmt(rb['targeted'])} | {C.fmt(ra['top12'])} | "
              f"{'pass' if ra['two_se'] else 'fail'} | {'pass' if sound else 'fail'} |")
        r = L.ret_yards_s(M)
        cells = []
        for lo, hi in ((0, 0.01), (0.01, 20), (20, 40), (40, 1e9)):
            m = k & (r >= lo) & (r < hi)
            cells.append(f"{np.median(M.y[m] - sv[m]):+.2f} → {np.median(M.y[m] - cs[m]):+.2f}")
        print(f"|  median miss by return yd/g (none, <20, 20–40, 40+): {' · '.join(cells)} |")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["LA_league", "LB_ret", "LAB_both"])
