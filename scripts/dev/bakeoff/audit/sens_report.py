"""Sensitivity table from sens.py's refits (offline; numpy).

    .cache/venv/bin/python scripts/dev/bakeoff/audit/sens_report.py WR      # prints markdown; writes sens_<pos>.json

Per effect, on the affected graded rows (2021-26) and the affected starters:
  flag   Delta = number(as is) - number(event off), mean points;
  opp    slope of Delta(as is - neutral opponent) on (opp_allowed - 1) x 10: points per 0.1 of opp_allowed;
  game   (number(+d) - number(-d)) / the move: points per point of spread (total held) or of total (spread held).
Ship proxy: WR (L2 + M1) / 2 (the ship's members); TE (champion + L2 + M1) / 4 (the rank member is held);
RB (champion + L2 + M1) / 3 (the stack's members beyond these are not refitted here).
"Data" = the model's Delta + its leftover on the stored series (rows.py: actual on the exposure given the number),
for the champion and the ship: two estimates of the response the data supports.
"""
from __future__ import annotations

import json
import sys

import numpy as np

import acommon as A
import effects as EF

PER = {"spread": 6.0, "total": 10.0}       # the +d / -d move in points of spread / total


def proxy(pos, d):
    if pos == "WR":
        return 0.5 * (d["L2"] + d["M1"])
    if pos == "TE":
        return 0.25 * (d["champ"] + d["L2"] + d["M1"])
    return (d["champ"] + d["L2"] + d["M1"]) / 3.0


def main(pos):
    I, M, S = A.load(pos)
    V, _ = I.legacy()
    F = A.Frame(M, V)
    z = np.load(A.OUT / f"sens_{pos}.npz")
    rows = json.loads((A.OUT / f"rows_{pos}.json").read_text())
    k = A.base_mask(M, S, ["champ", "ship"]) & ~np.isnan(z["L2_base"])
    st = A.starters(M, S, pos, k)
    base = {m: z[f"{m}_base"] for m in ("L2", "M1", "champ")}
    ctrl = {m: (float(np.mean(np.abs(base[m][k] - M.y[k]))), float(np.mean(np.abs(S[m][k] - M.y[k]))))
            for m in ("L2", "M1", "champ") if m in S}
    out = {"pos": pos, "control_mae_refit_vs_stored": ctrl, "effects": {}}
    for e in EF.EFFECTS:
        nm = e["name"]
        aff = e["aff"](F) & k
        res = {"label": e["label"], "kind": e["kind"]}
        if e["kind"] == "flag":
            dl = {m: base[m] - z[f"{m}_{nm}"] for m in base}
        elif e["kind"] == "opp":
            dl = {m: base[m] - z[f"{m}_{nm}"] for m in base}
        else:
            dl = {m: (z[f"{m}_{nm}_p"] - z[f"{m}_{nm}_m"]) / PER[nm] for m in base}
        dl["ship"] = proxy(pos, dl)
        for lab, msk in (("all", aff), ("st", aff & st)):
            r = {"n": int(msk.sum())}
            if e["kind"] == "opp":
                ex = (F.get("opp_allowed") - 1.0) * 10.0
                kk = k if lab == "all" else st
                for m, v in dl.items():
                    ok = kk & ~np.isnan(v)
                    r[m] = float(np.polyfit(ex[ok], v[ok], 1)[0]) if ok.sum() > 30 else float("nan")
            else:
                for m, v in dl.items():
                    ok = msk & ~np.isnan(v)
                    r[m] = float(np.mean(v[ok])) if ok.any() else float("nan")
            ro = rows["effects"][nm]
            for n in ("champ", "ship"):
                left = ro[f"left_{lab}_{n}"][0]
                r[f"data_{n}"] = r[n] + left if left == left else float("nan")
            res[lab] = r
        out["effects"][nm] = res
    (A.OUT / f"sens_{pos}.json").write_text(json.dumps(out, indent=1))
    unit = {"flag": "pts", "opp": "pts / 0.1 opp_allowed", "game": "pts / point"}
    print(f"### {pos}: sensitivity (re-scored with the effect off, usage held)\n")
    print("Refit control (MAE, block refit vs stored series): "
          + ", ".join(f"{m} {a:.3f} vs {b:.3f}" for m, (a, b) in ctrl.items()) + "\n")
    print("| Effect | unit | rows | L2 | M1 | ship proxy | champion | data (champ + its leftover) | data (ship + its leftover) "
          "| starters: ship proxy | champion | data (champ) | data (ship) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for nm, r in out["effects"].items():
        a, s_ = r["all"], r["st"]
        print(f"| {r['label']} | {unit[r['kind']]} | {a['n']} / {s_['n']} | {a['L2']:+.3f} | {a['M1']:+.3f} | "
              f"{a['ship']:+.3f} | {a['champ']:+.3f} | {a['data_champ']:+.3f} | {a['data_ship']:+.3f} | "
              f"{s_['ship']:+.3f} | {s_['champ']:+.3f} | {s_['data_champ']:+.3f} | {s_['data_ship']:+.3f} |")


if __name__ == "__main__":
    main(sys.argv[1])
