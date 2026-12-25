"""Season re-score gaps T3: the five derived Base priors that are live (own_model.R4_VALUES), each by season.

    PY scripts/dev/rescoregaps/r4_live.py register        # one idea per item, before any score
    R4_OUT=<scratch>/r4 PY scripts/dev/rescoregaps/r4_live.py walk
    R4_OUT=<scratch>/r4 PY scripts/dev/rescoregaps/r4_live.py score

Each item is one (constant, position) entry of R4_VALUES. B is own_model as main has it (DERIVED_R4 on, every entry
as committed). A is the same with that one entry removed in this process only, so the position reads the value the
entry replaced (own_model.r4's fallback: today's constant, or scale 1.0). Stage 11's machinery does the work (every
om_* field re-made, the Base model refitted each week on earlier weeks), as te_part_n.py; only the item's position is
walked and scored. Targeted rows: the cell the prior binds in (scripts/dev/r4/r4run.py BOUND; cells as
scripts/dev/r4/cells.py context()). Nothing is tuned. Offline, numpy; writes only under R4_OUT and the gaps
registry. Not read by any build.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "stage11"))
os.environ["STAGE11_OUT"] = os.environ.get("R4_OUT", "/tmp/r4/s11")

import numpy as np  # noqa: E402

import common as G  # noqa: E402
import run as S  # noqa: E402  (Stage 11)

OM, E, P = S.OM, S.E, G.P
STEM = "redo_r4_base_priors"
# (constant, position, the value it replaced, in words)
ITEMS = (("PREV_W", "RB", "0.5"), ("COND_K", "WR", "3"), ("PART_N", "WR", "4"), ("PPC_PPT", "RB", "x1.0"),
         ("COND_CORE", "WR", "x1.0"))
BOUND = {"PREV_W": "early", "PPC_PPT": "lowvol", "COND_K": "mate_out", "COND_CORE": "mate_out", "PART_N": "mate_out"}
SOUND = "a prior's strength is a quantity the data can measure where it binds"
COMMON = ("Re-score of a recorded decision, not a new variant hunt: nothing is tuned, so no nested walk. Rolling "
          "origin, graded this-week rows 2021-26, identical rows A vs B, paired, SE clustered by team-game, each "
          "season one comparison {gain,se,z,n} (gain + = B better), seasons pooled equally (protocol.POOLING), "
          "control (A vs A) exactly 0. Verdict: protocol.verdict(per_season, subset=targeted rows, sound=reason) "
          "under rule season-equal-r2-2026-12-24 (protocol.season_check: any season, 2026 included, blocks only "
          "below z -2; 2026 is one season). Reported first: MAE gain (points and %) and pick-right on close pairs "
          "(same position and week, A's two numbers within 1.0 point, scripts/pairwise.py; A and B on the same "
          "pairs). The result line saves gain, se, z, n for every season 2021-26. Nothing is switched.")


def idea(fam, pos):
    return f"{STEM}/{fam}/by_position.{pos}"


def variant(fam):
    return f"{fam}: derived per position, by cell"


def register():
    reg = P.Registry(G.REG)
    for fam, pos, was in ITEMS:
        if reg.entry(idea(fam, pos), variant(fam)) is None:
            reg.register(idea(fam, pos), variant(fam), (
                f"One of the 41 not re-checkable passes, live (rule: live_not_recheckable / per_item). {pos}, "
                f"own_model R4_VALUES['{fam}']['{pos}'] = {OM.R4_VALUES[fam][pos]}. A = own_model as main has it "
                f"with that one entry removed, so {pos} reads the value it replaced ({was}); B = as live today "
                f"(DERIVED_R4 on, R4_VALUES as committed). Every om_* field re-made, the Base model refitted each "
                f"week on earlier weeks (Stage 11 machinery, as te_part_n_rescore). Objective, as originally "
                f"registered: Base MAE on {pos} rows; the Blend's served number is not scored. Targeted rows: the "
                f"{BOUND[fam]} cell (r4run.BOUND; lowvol read on A's number). Sound reason: {SOUND}. " + COMMON),
                primary=True)
    print(len(reg.entries()), "entries")


def a_settings(fam, pos):
    vals = {k: dict(v) for k, v in OM.R4_VALUES.items()}
    del vals[fam][pos]
    return {"R4_VALUES": vals}


def _walk(arg):
    """B: the control's own columns at `pos`. A: the fields re-made with the one entry removed."""
    tag, pos, fam = arg
    t = time.time()
    R = S._R
    cols, info = R.cols, {}
    if fam:
        ov = S.refields(R, a_settings(fam, pos))
        moved = {}
        for p in OM.POSITIONS:
            m = R.D.pos == p
            ch = sorted(n for n in ov if not np.array_equal(np.nan_to_num(ov[n][m], nan=-9e9),
                                                            np.nan_to_num(R.cols.col(n)[m], nan=-9e9)))
            if ch:
                moved[p] = {"inputs": sorted(set(ch) & set(OM.FEATURES[p])), "fields": len(ch)}
        info = {"moved": moved}
        cols = E.Cols.__new__(E.Cols)
        cols.D, cols.clean, cols.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
        cols.cache.update(ov)
    pred = E.walk(R.D, cols, lambda p: OM.FEATURES[p], seasons=list(E.TARGETS), positions=(pos,))
    np.save(S.OUT / f"live_{tag}.npy", pred)
    info.update(tag=tag, seconds=round(time.time() - t))
    (S.OUT / f"live_{tag}.json").write_text(json.dumps(info, default=str))
    print(f"{tag}: walked {pos} ({time.time() - t:.0f}s)", flush=True)
    return tag


def walk():
    S.OUT.mkdir(parents=True, exist_ok=True)
    assert OM.DERIVED_R4
    before = json.dumps(OM.R4_VALUES, sort_keys=True)
    S._R = S.Ctx()
    for n in ("om_mate_out", "om_g"):
        S._R.cols.col(n)
    jobs = [("B_RB", "RB", None), ("B_WR", "WR", None)] + [(f"A_{f}_{p}", p, f) for f, p, _ in ITEMS]
    jobs = [j for j in jobs if not (S.OUT / f"live_{j[0]}.npy").exists()]
    with mp.get_context("fork").Pool(3) as pool:
        for _ in pool.imap_unordered(_walk, jobs):
            pass
    assert json.dumps(OM.R4_VALUES, sort_keys=True) == before


class Frame:
    def __init__(self, D):
        self.graded, self.season, self.week, self.y, self.cluster = D.graded, D.season, D.week, D.actual, D.cluster


def score():
    reg = P.Registry(G.REG)
    R = S.Ctx()
    D, M = R.D, Frame(R.D)
    col = lambda n: np.nan_to_num(R.cols.col(n), nan=0.0)  # noqa: E731
    hasg = ~np.isnan(R.cols.col("om_g"))
    out = {}
    for fam, pos, was in ITEMS:
        a, b = np.load(S.OUT / f"live_A_{fam}_{pos}.npy"), np.load(S.OUT / f"live_B_{pos}.npy")
        info = json.loads((S.OUT / f"live_A_{fam}_{pos}.json").read_text())
        k = D.graded & (D.pos == pos) & np.isin(D.season, G.SEASONS) & ~np.isnan(a) & ~np.isnan(b)
        cell = {"early": hasg & (col("om_g") < 4), "lowvol": np.nan_to_num(a, nan=99.0) < 6,
                "mate_out": col("om_mate_out") == 1}[BOUND[fam]]
        ctl = G.per_season(M, a, a, k)
        assert len(ctl) == 6 and all(x["gain"] == 0.0 and x["se"] == 0.0 for x in ctl.values()), "control is not 0"
        per = G.per_season(M, a, b, k)
        assert sorted(per) == list(G.SEASONS) and all(x["z"] is not None for x in per.values())
        tper = G.per_season(M, a, b, k & cell)
        targeted = dict(G.pooled(tper), cell=BOUND[fam], rows=int((k & cell).sum()),
                        seasons={s: {x: v.get(x) for x in ("gain", "se", "z", "n", "pct")} for s, v in tper.items()})
        v = P.verdict(per, subset=targeted, sound=SOUND, registry_entry=reg.entry(idea(fam, pos), variant(fam)))
        assert v["rule"] == "season-equal-r2-2026-12-24"
        idx = np.where(k)[0]
        picks = G.close_pairs([((int(D.season[i]), int(D.week[i])), float(D.actual[i])) for i in idx],
                              a[idx].tolist(), b[idx].tolist(), close=G.CLOSE)
        src = {"walk": "scripts/dev/stage11/run.py (refields, own_model_eval.walk), one position",
               "B": {"DERIVED_R4": OM.DERIVED_R4, "R4_VALUES": OM.R4_VALUES, "FIELDS_VERSION": OM.FIELDS_VERSION},
               "A": f"R4_VALUES['{fam}'] without '{pos}' in memory (reads {was})"}
        res = G.result(per, targeted, v, picks, float(np.abs(D.actual[k] - a[k]).mean()), src, {
            "pos": pos, "rows": int(k.sum()), "moved": int((k & (a != b)).sum()), "control": 0.0,
            "moved_fields": info.get("moved"), "objective": f"Base MAE on {pos} rows",
            "deviations": ["A and B hold today's other R4 values on (the original pass scored each value against "
                           "the all-off control)", "the Blend's served number is not scored (needs rebuilt stores)"]
                          + (["lowvol is read on A's Base number, not the original all-off Base"]
                             if BOUND[fam] == "lowvol" else [])})
        G.record(reg, idea(fam, pos), variant(fam), res)
        out[idea(fam, pos)] = G.plain(res)
        p = res["pooled"]
        print(f"{fam} {pos}: rows {res['rows']} moved {res['moved']} base MAE {res['base_mae']:.4f}; pooled "
              f"{p['gain_exact']:+.5f} ({100 * p['pct_exact']:+.3f}%) z {p['z_exact']:+.2f}; z "
              + " ".join(f"{x['z']:+.2f}" for x in res["seasons"].values())
              + f"; {BOUND[fam]} n {targeted['rows']} z {targeted['z']}; W/T {v['wins_or_ties']}; block "
              f"{v['season_block']}; adopt {v['adopt']} {v['path']} {v['reasons']}; picks A {picks['a_hit']:.4f} B "
              f"{picks['b_hit']:.4f} n {picks['pairs']} flipped {picks['flipped']} (A {picks['flipped_a_right']} B "
              f"{picks['flipped_b_right']}); moved fields {info.get('moved')}", flush=True)
    G.record(reg, "season_rescore_gaps", "control", {"task": "T3 live R4 values", "exactly_zero": True,
                                                     "A_vs_A": {i: 0.0 for i in out}})
    (S.OUT / "live_r4_results.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"register": register, "walk": walk, "score": score}[sys.argv[1]]()
