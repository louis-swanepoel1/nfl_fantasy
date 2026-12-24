"""The Blend's point-in-time next-week and neutral-game numbers for every origin week (offline; numpy, LightGBM).

Re-check of later_weeks.DERIVED_NEXT / DERIVED_STACK on the values the board serves at RB, WR and TE
(reports/later_weeks_blend_recheck.md). The walk-forward files hold only each week's own row, so for every origin
(season s, build week w) the export is refitted as of (s, w) (train_blend.fit: every member and the recipes on graded
rows before week w, what the live build of week w loads) and scored through blend_live.healthy, the live function:
  next     week w's rows with week w + 1's game: the store columns from fs_live.next_week_rows on the facts cut at w
           plus w + 1's schedule (live_replay.next_facts), the champion's legacy columns from week w's row with
           w + 1's lines, rest and weather (review.regame). Recipe "later", with the line lean, no rain.
  neutral  fs_live.neutral on week w's row. Recipe "later", no lean.
  level    week w's own row, recipe "this_week" (the rank member where the row carries a rank). RB 2021-24: recipe
           "later" on his own row, because those seasons' this-week family has members the exporter can't fit.
The champion member is the export's own (the board passes own_model's live number; offline the export's champion on
the same row is its stand-in, as reports/foundation_wirein.md's later-weeks test did). median = the shifted blend;
mean = unshifted + champion mean - champion median, floored at 0 (the board's mean_pts).

BLEND_TREE names the checkout whose code AND .cache are used (the v19 tree: PR 131's code, its matrices and
walk-forward files); nothing is written outside it except this worktree's .cache/blend_recheck/.

    BLEND_TREE=... python scripts/dev/blendrecheck/frame.py next 2026      # next-week rows, one season
    BLEND_TREE=... python scripts/dev/blendrecheck/frame.py score TE       # refit + score every origin of a position
"""
import gzip
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
TREE = Path(os.environ["BLEND_TREE"]).resolve()
S = TREE / "scripts"
sys.path[:0] = [str(S), str(S / "dev" / "bakeoff"), str(S / "dev")]
OUT = HERE.parents[3] / ".cache" / "blend_recheck"
MAT = TREE / ".cache" / "blend" / "mat"
W0, W1 = 2, 15
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)


def next_rows(season):
    import blend_live as BL
    import data as D
    import live_replay as LR

    def legacy(pos):
        M = D.Mat(pos, MAT)
        return list(M.legacy) + list(getattr(M, "flag_names", ())) + list(BL.ROW_KEEP)
    LR.legacy_names = legacy
    LR.build_later([season], w0=W0, w1=W1)


def score(pos, seasons=SEASONS):
    import blend_live as BL
    import blend_model as BM
    import fs_live as L
    import review as RV
    import train_blend as TB
    OUT.mkdir(parents=True, exist_ok=True)
    reg = L.registry()
    I = TB.Inputs(pos, MAT)
    M = I.M
    RV.LEGACY = tuple(M.legacy)
    tmp = OUT / f"export_{pos}_{seasons[0]}.json.gz"
    stored = TB.picks

    def picks(p, season):                   # RB's this-week family (E3) of 2021-24 holds members no exporter fits
        fam = stored(p, season)             # (L5, A3, H3). The "later" recipe (E6: champion, L2, M1) never reads the
        return fam if all(n in TB.FITTERS for n in fam) else ["L2", "M1"]       # family, so N and neutral are exact;
    TB.picks = picks                        # only the level then comes from the "later" recipe (marked "lrec")
    TB.guards = lambda *a, **k: {}          # the live drift guards' profiles: 60% of a fit, not read by the scorer
    for s in seasons:
        f_out = OUT / f"vals_{pos}_{s}.json"
        if f_out.exists():
            continue
        out, info = {}, {}
        lrec = "later" if pos == "RB" and stored(pos, s) != picks(pos, s) else "this_week"
        last = RV.LATER / f"next_{s}_{W1}.json.gz"
        for _ in range(480):                 # the next-week rows of this season may still be building
            if last.exists():
                break
            time.sleep(30)
        for w in range(W0, W1 + 1):
            fn = RV.LATER / f"next_{s}_{w}.json.gz"
            idx = np.where((M.season == s) & (M.week == w))[0]
            if not len(idx) or not fn.exists():
                print("skip", pos, s, w, len(idx), fn.exists(), flush=True)
                continue
            t = time.time()
            try:
                exp, _ = TB.fit(pos, s, w, I=I)
            except TB.WalkForwardGap as e:      # week 2: no graded week 1 in the matrix, the Blend has no export
                info[w] = {"skip": str(e)[:160]}
                print("no export", pos, s, w, info[w]["skip"], flush=True)
                continue
            model = BM.load(TB.write(exp, tmp), build=(s, w))
            N = json.loads(gzip.decompress(fn.read_bytes()))
            wrow = {}
            for i, d in zip(idx, TB.hist_rows(I, idx)):
                d["opp"] = str(M.opp[i])
                wrow[d["pid"]] = d
            oa = {}
            for d in wrow.values():
                if d.get("opp_allowed") is not None:
                    oa.setdefault(d["opp"], d["opp_allowed"])
            nxt = {r["pid"]: r for r in N["rows"][pos]}
            both = [p for p in wrow if p in nxt]
            rg = [dict(RV.regame(nxt[p], wrow[p], oa.get(nxt[p].get("opp"))), pid=p, pos=pos) for p in both]
            ne = [dict(L.neutral(wrow[p], N["league"], reg), pid=p, pos=pos) for p in wrow]
            miss = BL.missing_cols(model, set().union(*(set(k for k, v in r.items() if v is not None) for r in rg))) if rg else []
            warn = []
            h1 = BL.healthy(model, BL.no_rain(rg, "next"), "next", warnings=warn)
            h0 = BL.healthy(model, BL.no_rain(ne, "neutral"), "neutral", warnings=warn)
            lv = model.score(list(wrow.values()), recipe=lrec, series=False)
            for p in wrow:
                a, b, c = h1.get(p), h0.get(p), lv.get(p)
                top = c.get(c.get("recipe") or "this_week") if c else None
                if b is None:
                    continue
                out[f"{s}|{w}|{p}"] = {
                    "N": [a["median"], a["mean"], a["median_raw"]] if a else None,
                    "neu": [b["median"], b["mean"]],
                    "L": [c.get("median"), c.get("mean")] if c else None,
                    "ch": [a["_m"].get("champ") if a else None, b["_m"].get("champ")],
                    "team1": nxt[p].get("team") if p in nxt else None, "rec": [a["recipe"] if a else None, b["recipe"]], "lrec": lrec}
            info[w] = {"rows": len(wrow), "next": len(h1), "neutral": len(h0), "no_next_row": len(wrow) - len(both),
                       "missing_cols": miss[:20], "warnings": sorted(set(warn))[:5], "s": round(time.time() - t, 1)}
            print(pos, s, w, json.dumps(info[w]), flush=True)
        f_out.write_text(json.dumps({"info": info, "vals": out}))


if __name__ == "__main__":
    if sys.argv[1] == "next":
        next_rows(int(sys.argv[2]))
    else:
        score(sys.argv[2], tuple(int(x) for x in sys.argv[3].split(",")) if len(sys.argv) > 3 else SEASONS)
