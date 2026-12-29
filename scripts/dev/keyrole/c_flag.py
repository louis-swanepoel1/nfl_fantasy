"""Key role, group C: model.BIG_FAVOURITE, rule 2's flag (F2; research only; numpy).

    python3 scripts/dev/keyrole/c_flag.py counts | score [--record]

Candidates, flag and hit as fixed in families_C.json before any score: a graded WR ranked 3rd or later / TE ranked 2nd
or later on his team that week by stored vol, with a stored spread; flag = spread >= the cut; hit = actual points
below the control Base number. Loss per row = -flag x (hit - the position's candidate hit rate on earlier seasons).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "stage11"))
import a_common as A  # noqa: E402

os.environ["STAGE11_OUT"] = str(A.OUT / "s11")
import numpy as np  # noqa: E402
import run as S  # noqa: E402

G = json.loads((HERE.parent / "grid_C.json").read_text())["model.BIG_FAVOURITE"]
LIMIT = {"WR": 3, "TE": 2}


def frame():
    R = S.Ctx()
    D, base = R.D, np.load(S.OUT / "base.npy")
    rank = np.zeros(D.n, int)
    groups = {}
    for i, r in enumerate(D.rows):
        if r["pos"] in LIMIT and r.get("team"):
            groups.setdefault((r["season"], r["week"], r["team"], r["pos"]), []).append(i)
    for idx in groups.values():
        for k, i in enumerate(sorted(idx, key=lambda i: -(D.rows[i].get("vol") or 0.0))):
            rank[i] = k + 1
    spread = np.array([r["spread"] if isinstance(r.get("spread"), (int, float)) else np.nan for r in D.rows], float)
    lim = np.array([LIMIT.get(p, 99) for p in D.pos])
    cand = D.graded & np.isin(D.pos, list(LIMIT)) & (rank >= lim) & ~np.isnan(spread) & ~np.isnan(base)
    imp = np.array([(r.get("implied") or np.nan) - (r.get("opp_implied") or np.nan) for r in D.rows], float)
    ok = ~np.isnan(imp) & ~np.isnan(spread)
    sign = float(np.corrcoef(spread[ok], imp[ok])[0, 1])
    return D, base, cand, spread, sign


def counts():
    D, base, cand, spread, sign = frame()
    fam = json.loads((HERE.parent / "families_C.json").read_text())
    fam["model.BIG_FAVOURITE"]["rows"] = {
        "spread_sign_check": f"corr(stored spread, implied - opp_implied) = {sign:.3f} (positive: a positive spread is a favourite)",
        "candidates": {p: {str(s): int((cand & (D.pos == p) & (D.season == s)).sum()) for s in sorted(set(D.season[cand].tolist()))} for p in LIMIT},
        "flagged_at": {str(v): {p: int((cand & (D.pos == p) & (spread >= v) & np.isin(D.season, A.SEASONS)).sum()) for p in LIMIT} for v in G["grid"]}}
    (HERE.parent / "families_C.json").write_text(json.dumps(fam, indent=1))
    print(json.dumps(fam["model.BIG_FAVOURITE"]["rows"]))


def score(record=False):
    D, base, cand, spread, sign = frame()
    assert sign > 0.5, sign
    hit = (D.actual < base).astype(float)
    have = sorted(set(D.season[cand].tolist()))
    rate = np.zeros(D.n)
    rates = {}
    for p in LIMIT:
        for s in have:
            earlier = cand & (D.pos == p) & (D.season < s)
            ref = earlier if earlier.sum() >= 300 else (cand & (D.pos == p) & (D.season == s))
            rates[f"{p} {s}"] = [float(hit[ref].mean()), "earlier seasons" if earlier.sum() >= 300 else "the season itself (no earlier scored season)"]
            rate[cand & (D.pos == p) & (D.season == s)] = rates[f"{p} {s}"][0]
    out = {"idea": "key_role.model.BIG_FAVOURITE", "family": "F2", "base_rates": rates, "spread_sign_corr": sign}
    for cell, m in [("ALL", cand)] + [(p, cand & (D.pos == p)) for p in LIMIT]:
        m = m & np.isin(D.season, A.SEASONS)
        flag = {v: (spread[m] >= v) for v in G["grid"]}
        loss = {v: -(flag[v] * (hit[m] - rate[m])) for v in G["grid"]}
        mv = {v: flag[v] != flag[G["today"]] for v in G["grid"]}
        r = A.nested(loss, D.season[m], D.cluster[m], G["today"], moved=mv, sound="a measured cut of a display sign")
        r["rows"] = int(m.sum())
        r["flag_table"] = {str(v): {"flagged": int(flag[v].sum()), "hit_rate": round(float(hit[m][flag[v]].mean()), 4) if flag[v].any() else None,
                                    "unflagged_hit_rate": round(float(hit[m][~flag[v]].mean()), 4) if (~flag[v]).any() else None,
                                    "excess_per_row": round(float(-loss[v].mean()), 5),
                                    "by_season": {str(s): [int((flag[v] & (D.season[m] == s)).sum()),
                                                           round(float(hit[m][flag[v] & (D.season[m] == s)].mean()), 3) if (flag[v] & (D.season[m] == s)).any() else None]
                                                  for s in A.SEASONS}} for v in G["grid"]}
        r["candidate_hit_rate"] = round(float(hit[m].mean()), 4)
        if cell != "ALL":      # does the position want its own cut? its optimum against the all-candidates pick, inside the cell
            va, vo = out["ALL"]["value_2027"], r["pooled_optimum"]
            t = A.paired(loss[va], loss[vo], D.cluster[m])
            r["interaction"] = {"pooled_pick": va, "cell_optimum": vo, "gain": t.get("gain"), "z": t.get("z"),
                                "own_value": bool(vo != va and (t.get("z") or 0) > 2.0),
                                "note": "the cell's optimum is chosen on the same rows, so this z is biased upward"}
            print("    interaction", r["interaction"])
        r["thin"] = bool(r["flag_table"][str(r["value_2027"])]["flagged"] < 300)
        out[cell] = {k: v for k, v in r.items() if k != "curve_seasons"}
        print(f"{cell} n {r['rows']} cand hit {r['candidate_hit_rate']}: picks {r['picks']} 2027 {r['value_2027']} | pooled {r['pooled']} | tgt {r['targeted'].get('n')} z {r['targeted'].get('z')}"
              f" | {r['verdict']} ({r['path']}) guard {r.get('guard')} | opt {r['pooled_optimum']} {r['optimum_interval_90']} plat {r['plateau_centre']} thin {r['thin']}")
        print("   ", {v: (t["flagged"], t["hit_rate"], t["excess_per_row"]) for v, t in r["flag_table"].items()})
        print("    seasons", {Y: (d.get("gain"), d.get("z")) for Y, d in r["per_season"].items()})
    a = out["ALL"]
    out["outcome"] = ("PASSES its own primary (DERIVED; a display sign, no joint)" if a["adopt"] and a["value_2027"] != G["today"] and not a["thin"]
                      else "MEASURED-STANDS")
    out["natural_bound_pick"] = bool(a["value_2027"] <= 1.0)
    out["note"] = ("0 and 1 flag the same rows (no stored spread lies between), so the tie goes to 1, the value nearer today's; "
                   "1 = any favourite, the natural bound. The flagged hit rate is within about a point of the candidates' own at every cut.")
    A.save("c_flag_result.json", out)
    if record:
        A.record("key_role.model.BIG_FAVOURITE", "nested_pick", out)


if __name__ == "__main__":
    counts() if sys.argv[1] == "counts" else score("--record" in sys.argv)
