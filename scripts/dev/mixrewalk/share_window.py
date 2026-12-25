"""Mix re-walk T1: the WR share window, 12 games (live) against 4, re-walked on the Base model.

    R4_OUT=<scratch>/r4 python3 scripts/dev/mixrewalk/share_window.py walk    # ~2 min, 2 processes
    R4_OUT=<scratch>/r4 python3 scripts/dev/mixrewalk/share_window.py score   # records two result lines
    R4_OUT=<scratch>/r4 python3 scripts/dev/mixrewalk/share_window.py check   # verdicts recomputed from the lines

B = own_model as main has it (R4_VALUES['PART_N']['WR'] = 12). A = the same with that entry removed in this process
only (WR reads 4). The walk is scripts/dev/rescoregaps/r4_live.py's (Stage 11 machinery: every om_* field re-made,
the Base model refitted each week on earlier weeks); only WR is walked. Registered before any score in
reports/registry/mix_rewalk.jsonl: idea wr_share_window_12_base, primary base_12_vs_4 and the diagnostic
base_12_vs_4_mate_out_by_season. Pick-right is saved on all close pairs (common.close_pairs, A's two numbers within
1.0) and on the close pairs with at least one teammate-out row (flag_pairs below, the same pairs rule).

Offline, numpy. Writes only under R4_OUT (scratch) and result lines in reports/registry/mix_rewalk.jsonl; it never
calls r4_live.register() and never opens season_rescore_gaps.jsonl. Not read by any build. Nothing is switched.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "rescoregaps"))
if not os.environ.get("R4_OUT"):
    sys.exit("set R4_OUT to a scratch folder")

import numpy as np  # noqa: E402

import r4_live as L  # noqa: E402  (sets STAGE11_OUT from R4_OUT)

G, S, P, OM = L.G, L.S, L.P, L.OM
REG = G.ROOT / "reports" / "registry" / "mix_rewalk.jsonl"
IDEA, PRIMARY, DIAG = "wr_share_window_12_base", "base_12_vs_4", "base_12_vs_4_mate_out_by_season"
FAM, POS = "PART_N", "WR"
KEYS = ("gain", "se", "z", "n", "pct")


def walk():
    S.OUT.mkdir(parents=True, exist_ok=True)
    assert OM.DERIVED_R4 and OM.R4_VALUES[FAM][POS] == 12
    before = json.dumps(OM.R4_VALUES, sort_keys=True)
    S._R = S.Ctx()
    for n in ("om_mate_out", "om_g"):
        S._R.cols.col(n)
    jobs = [j for j in (("B_WR", POS, None), (f"A_{FAM}_{POS}", POS, FAM))
            if not (S.OUT / f"live_{j[0]}.npy").exists()]
    with mp.get_context("fork").Pool(2) as pool:
        for _ in pool.imap_unordered(L._walk, jobs):
            pass
    assert json.dumps(OM.R4_VALUES, sort_keys=True) == before


def flag_pairs(rows, a, b, flag, close=G.CLOSE):
    """Pick-right of A and of B on A's close pairs that hold at least one flagged row. rows: (group, scored) per
    row. Pairs as pairwise.hit_rate counts them: same group, A's numbers differ, at most `close` apart, B orders
    them too."""
    groups = defaultdict(list)
    for (g, y), x, z, f in zip(rows, a, b, flag):
        if x == x and y == y and z == z:
            groups[g].append((float(x), float(y), float(z), bool(f)))
    n = 0
    ha = hb = 0.0
    for g in groups:
        rs = sorted(groups[g])
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                if rs[j][0] - rs[i][0] > close:
                    break
                if not (rs[i][3] or rs[j][3]):
                    continue
                h, ho = G.PW.hit(rs[i][0], rs[j][0], rs[i][1], rs[j][1]), G.PW.hit(rs[i][2], rs[j][2], rs[i][1], rs[j][1])
                if h is None or ho is None:
                    continue
                n += 1
                ha += h
                hb += ho
    return {"close": close, "pairs": n, "a_hit": ha / n if n else None, "b_hit": hb / n if n else None}


def frame():
    R = S.Ctx()
    D = R.D
    a, b = np.load(S.OUT / f"live_A_{FAM}_{POS}.npy"), np.load(S.OUT / "live_B_WR.npy")
    k = D.graded & (D.pos == POS) & np.isin(D.season, G.SEASONS) & ~np.isnan(a) & ~np.isnan(b)
    cell = np.nan_to_num(R.cols.col("om_mate_out"), nan=0.0) == 1
    return D, L.Frame(D), a, b, k, cell


def rows_of(D, idx):
    return [((int(D.season[i]), int(D.week[i])), float(D.actual[i])) for i in idx]


def score():
    reg = P.Registry(REG)
    assert reg.entry(IDEA, PRIMARY) and reg.entry(IDEA, PRIMARY)["primary"] and reg.entry(IDEA, DIAG)
    D, M, a, b, k, cell = frame()
    info = json.loads((S.OUT / f"live_A_{FAM}_{POS}.json").read_text())
    ctl = G.per_season(M, a, a, k)
    assert len(ctl) == 6 and all(x["gain"] == 0.0 and x["se"] == 0.0 for x in ctl.values()), "control is not 0"
    per = G.per_season(M, a, b, k)
    assert sorted(per) == list(G.SEASONS) and all(x["z"] is not None for x in per.values())
    tper = G.per_season(M, a, b, k & cell)
    targeted = dict(G.pooled(tper), cell="mate_out", rows=int((k & cell).sum()),
                    seasons={s: {x: v.get(x) for x in KEYS} for s, v in tper.items()})
    v = P.verdict(per, subset=targeted, sound=L.SOUND, registry_entry=reg.entry(IDEA, PRIMARY))
    assert v["rule"] == "season-equal-r2-2026-12-24"
    idx = np.where(k)[0]
    rows = rows_of(D, idx)
    picks = G.close_pairs(rows, a[idx].tolist(), b[idx].tolist(), close=G.CLOSE)
    picks_mate = flag_pairs(rows, a[idx].tolist(), b[idx].tolist(), cell[idx].tolist())
    src = {"walk": "scripts/dev/mixrewalk/share_window.py (r4_live._walk: Stage 11 refields, own_model_eval.walk), WR",
           "B": {"DERIVED_R4": OM.DERIVED_R4, "R4_VALUES": OM.R4_VALUES, "FIELDS_VERSION": OM.FIELDS_VERSION},
           "A": "R4_VALUES['PART_N'] without 'WR' in memory (reads 4)"}
    mae_a, mae_b = float(np.abs(D.actual[k] - a[k]).mean()), float(np.abs(D.actual[k] - b[k]).mean())
    res = G.result(per, targeted, v, picks, mae_a, src, {
        "pos": POS, "rows": int(k.sum()), "moved": int((k & (a != b)).sum()), "control": 0.0, "mae_a": mae_a,
        "mae_b": mae_b, "moved_fields": info.get("moved"), "objective": "Base MAE on WR rows",
        "pick_right_mate_out_pairs": picks_mate, "number": "Base model (own_model), not the served Blend number"})
    G.record(reg, IDEA, PRIMARY, res)
    # the diagnostic: teammate-out rows by season, pick-right on those rows' close pairs per season
    by = {}
    for s in G.SEASONS:
        ii = np.where(k & (D.season == s))[0]
        d = {x: tper[s].get(x) for x in KEYS + ("mae_a", "mae_b")} if s in tper else {}
        d["pick_right_mate_out_pairs"] = flag_pairs(rows_of(D, ii), a[ii].tolist(), b[ii].tolist(), cell[ii].tolist())
        by[int(s)] = d
    diag = {"cell": "mate_out", "seasons": by, "pooled": G.pooled(tper), "rows": int((k & cell).sum()),
            "season_check": P.season_check(tper), "pick_right_mate_out_pairs": picks_mate,
            "seasons_below_0": [int(s) for s, x in tper.items() if x["gain"] < 0], "adoptable": False}
    G.record(reg, IDEA, DIAG, diag)
    (S.OUT / "share_window_result.json").write_text(json.dumps(G.plain({"primary": res, "diag": diag}), indent=1))
    p = res["pooled"]
    print(f"WR rows {res['rows']} moved {res['moved']}; MAE A {mae_a:.4f} B {mae_b:.4f}; pooled {p['gain_exact']:+.5f} "
          f"({100 * p['pct_exact']:+.3f}%) z {p['z_exact']:+.2f}; z " + " ".join(f"{x['z']:+.2f}" for x in res["seasons"].values())
          + f"\nmate_out n {targeted['rows']} gain {targeted['gain_exact']:+.5f} z {targeted['z_exact']:+.2f}; by season "
          + " ".join(f"{s}:{x['z']:+.2f}(n{x['n']},{x['gain']:+.4f})" for s, x in tper.items())
          + f"\nW/T {v['wins_or_ties']}; block {v['season_block']}; adopt {v['adopt']} {v['path']} {v['reasons']}"
          + f"\npicks all: A {picks['a_hit']:.4f} B {picks['b_hit']:.4f} n {picks['pairs']} flipped {picks['flipped']} "
          f"(A {picks['flipped_a_right']} B {picks['flipped_b_right']}); mate-out pairs: A {picks_mate['a_hit']:.4f} B "
          f"{picks_mate['b_hit']:.4f} n {picks_mate['pairs']}\nmate-out pairs by season "
          + " ".join(f"{s}:{d['pick_right_mate_out_pairs']['a_hit']:.4f}->{d['pick_right_mate_out_pairs']['b_hit']:.4f}"
                     f"(n{d['pick_right_mate_out_pairs']['pairs']})" for s, d in by.items()), flush=True)


def check():
    """The recorded verdict equals protocol.verdict recomputed from the line's saved per-season numbers."""
    reg = P.Registry(REG)
    e = reg.entry(IDEA, PRIMARY)
    r = e["result"]
    # the line saves gain, se, z, n, pct per season; the MAE of A is gain / pct
    per = {int(s): dict(d, mae_a=d["gain"] / d["pct"], mae_b=d["gain"] / d["pct"] - d["gain"])
           for s, d in r["seasons"].items()}
    blank = dict(e, result=None, result_at=None)
    v = P.verdict(per, subset=r["targeted"], sound=L.SOUND, registry_entry=blank)
    got = {x: v.get(x) for x in ("adopt", "path", "reasons")}
    want = {x: r["verdict"].get(x) for x in ("adopt", "path", "reasons")}
    assert got == want, (got, want)
    print("verdict recomputed from the saved seasons equals the recorded one:", got)


if __name__ == "__main__":
    {"walk": walk, "score": score, "check": check}[sys.argv[1]]()
