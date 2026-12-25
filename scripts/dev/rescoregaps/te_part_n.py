"""Season re-score gaps T2, part A: TE's share-denominator window (own_model PART_N 2 against today's 4), by season.

    R4_OUT=<scratch>/r4 PY scripts/dev/rescoregaps/te_part_n.py walk [--seasons 2021]   # A and B walked at TE
    R4_OUT=<scratch>/r4 PY scripts/dev/rescoregaps/te_part_n.py score                   # the registry result line

The registered line is te_part_n_rescore / te_part_n_2_vs_4 in reports/registry/season_rescore_gaps.jsonl. A is
own_model as main has it (DERIVED_R4 on, R4_VALUES as committed: TE reads PART_N 4). B is the same with
R4_VALUES["PART_N"]["TE"] = 2, changed in this process only. Stage 11's machinery (scripts/dev/stage11/run.py) does
the work: every om_* field re-made under the setting, the Base model refitted each week on earlier weeks. Only TE is
walked and only TE rows are scored. The value 2 is the recorded proposal (reports/redo_r4_base_priors.md); nothing is
tuned. Offline, numpy; writes only under R4_OUT and the gaps registry. Not read by any build.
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
POS, IDEA, VARIANT, VALUE = "TE", "te_part_n_rescore", "te_part_n_2_vs_4", 2
SOUND = "a prior's strength is a quantity the data can measure where it binds"


def b_settings():
    vals = {k: dict(v) for k, v in OM.R4_VALUES.items()}
    vals.setdefault("PART_N", {})[POS] = VALUE
    return {"R4_VALUES": vals}


def state():
    return {"DERIVED_R4": OM.DERIVED_R4, "R4_VALUES": OM.R4_VALUES, "PART_N": OM.PART_N,
            "te_reads_today": OM.r4("PART_N", POS), "FIELDS_VERSION": OM.FIELDS_VERSION}


def _walk(arg):
    """One side walked at TE over `seasons`. A: the control's own columns. B: the fields re-made under b_settings."""
    side, seasons = arg
    t = time.time()
    R = S._R
    cols, info = R.cols, {}
    if side == "B":
        ov = S.refields(R, b_settings())
        moved = {}
        for p in OM.POSITIONS:
            m = R.D.pos == p
            ch = sorted(n for n in ov if not np.array_equal(np.nan_to_num(ov[n][m], nan=-9e9),
                                                            np.nan_to_num(R.cols.col(n)[m], nan=-9e9)))
            moved[p] = {"inputs": sorted(set(ch) & set(OM.FEATURES[p])), "fields": ch}
        info = {"moved": moved, "refields_s": round(time.time() - t)}
        cols = E.Cols.__new__(E.Cols)
        cols.D, cols.clean, cols.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
        cols.cache.update(ov)
    pred = E.walk(R.D, cols, lambda p: OM.FEATURES[p], seasons=seasons, positions=(POS,))
    tag = "" if list(seasons) == list(E.TARGETS) else "_" + "_".join(map(str, seasons))
    np.save(S.OUT / f"te_{side}{tag}.npy", pred)
    info.update(side=side, seasons=list(seasons), seconds=round(time.time() - t), state=state())
    (S.OUT / f"te_{side}{tag}.json").write_text(json.dumps(info, default=str))
    print(f"{side}: walked {POS} {list(seasons)} ({time.time() - t:.0f}s)", flush=True)
    return side


def walk(seasons):
    S.OUT.mkdir(parents=True, exist_ok=True)
    assert OM.DERIVED_R4 and OM.r4("PART_N", POS) == OM.PART_N == 4, state()
    S._R = S.Ctx()
    S._R.cols.col("om_mate_out")
    with mp.get_context("fork").Pool(2) as pool:
        for _ in pool.imap_unordered(_walk, [("A", seasons), ("B", seasons)]):
            pass
    assert OM.r4("PART_N", POS) == 4        # the change lived only inside the worker


class Frame:
    def __init__(self, D):
        self.graded, self.season, self.week, self.y, self.cluster = D.graded, D.season, D.week, D.actual, D.cluster


def score():
    reg = P.Registry(G.REG)
    R = S.Ctx()
    D, M = R.D, Frame(R.D)
    a, b = np.load(S.OUT / "te_A.npy"), np.load(S.OUT / "te_B.npy")
    info = json.loads((S.OUT / "te_B.json").read_text())
    k = D.graded & (D.pos == POS) & np.isin(D.season, G.SEASONS) & ~np.isnan(a) & ~np.isnan(b)
    mate = np.nan_to_num(R.cols.col("om_mate_out"), nan=0.0) == 1
    ctl = G.per_season(M, a, a, k)
    assert len(ctl) == 6 and all(x["gain"] == 0.0 and x["se"] == 0.0 for x in ctl.values()), "control is not 0"
    per = G.per_season(M, a, b, k)
    assert sorted(per) == list(G.SEASONS) and all(x["z"] is not None for x in per.values())
    tper = G.per_season(M, a, b, k & mate)
    targeted = dict(G.pooled(tper), cell="mate_out", rows=int((k & mate).sum()),
                    seasons={s: {x: v.get(x) for x in ("gain", "se", "z", "n", "pct")} for s, v in tper.items()})
    v = P.verdict(per, subset=targeted, sound=SOUND, registry_entry=reg.entry(IDEA, VARIANT))
    assert v["rule"] == "season-equal-r2-2026-12-24"
    idx = np.where(k)[0]
    picks = G.close_pairs([((int(D.season[i]), int(D.week[i])), float(D.actual[i])) for i in idx],
                          a[idx].tolist(), b[idx].tolist(), close=G.CLOSE)
    src = {"walk": "scripts/dev/stage11/run.py (refields, own_model_eval.walk), TE only", "state_A": state(),
           "B": "R4_VALUES['PART_N']['TE'] = 2 in memory", "rows_sig": "own_model_rows.json.gz (rows_private)"}
    res = G.result(per, targeted, v, picks, float(np.abs(D.actual[k] - a[k]).mean()), src, {
        "pos": POS, "rows": int(k.sum()), "moved": int((k & (a != b)).sum()), "control": 0.0,
        "moved_fields": info.get("moved"), "objective": "Base MAE on TE rows",
        "deviations": ["A holds today's DERIVED_R4 state (on), not the original R4 control (off); TE's Base inputs "
                       "are the same either way unless a teammate's window reaches them (moved_fields)",
                       "the Blend's served TE number is not scored (needs rebuilt stores)"]})
    G.record(reg, IDEA, VARIANT, res)
    G.record(reg, "season_rescore_gaps", "control", {"task": "T2 TE PART_N", "A_vs_A": {POS: 0.0},
                                                     "exactly_zero": True})
    (S.OUT / "te_part_n_result.json").write_text(json.dumps(G.plain(res), indent=1))
    p = res["pooled"]
    print(f"TE PART_N 2 v 4: rows {res['rows']} moved {res['moved']} base MAE {res['base_mae']:.4f}; pooled "
          f"{p['gain_exact']:+.5f} pts ({100 * p['pct_exact']:+.3f}%) z {p['z_exact']:+.2f}; seasons "
          + " ".join(f"{s}:{100 * x['pct']:+.2f}%/z{x['z']:+.2f}" for s, x in res["seasons"].items())
          + f"; mate_out n {targeted['rows']} z {targeted['z']} seasons "
          + " ".join(f"{s}:{x['z']:+.2f}" for s, x in targeted["seasons"].items())
          + f"; W/T {v['wins_or_ties']}; block {v['season_block']}; adopt {v['adopt']} path {v['path']} reasons "
          f"{v['reasons']}; pick-right A {picks['a_hit']:.4f} B {picks['b_hit']:.4f} n {picks['pairs']} flipped "
          f"{picks['flipped']} (A {picks['flipped_a_right']} B {picks['flipped_b_right']})")


if __name__ == "__main__":
    if sys.argv[1] == "walk":
        ss = [int(x) for x in sys.argv[sys.argv.index("--seasons") + 1:]] if "--seasons" in sys.argv else list(E.TARGETS)
        walk(ss)
    else:
        score()
