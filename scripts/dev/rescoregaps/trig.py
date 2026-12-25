"""Triggered recency re-scored season by season (offline; numpy). reports/season_rescore_gaps_t1.md;
registry reports/registry/season_rescore_gaps.jsonl (ideas <pos>_triggered_recency_rescore).

    PY scripts/dev/rescoregaps/trig.py prep        # scratch: the matrices (a link), the rank columns, the wf files
    PY scripts/dev/rescoregaps/trig.py register    # the diagnostics this tool adds, before any score
    PY scripts/dev/rescoregaps/trig.py score       # WR, RB, TE; the control; the diagnostics; results.json

A = the served this-week number with the trigger off; B = A x blend_model.trigger_recent's factor exactly as the
live scorer calls it (default arguments: TRIGGER_RECENT_POS, TRIGGER_RECENT_W, and DERIVED_R1's per-trigger weight
where main has one). Base: the walk-forward 'ship' series of a blend-train commit through the leans as served
(scripts/dev/trigrec/score.py base_served, imported; its main() is never called, so the 16 Dec registry is not
written). Rolling origin, graded this-week rows 2021-26, identical rows, paired, SE clustered by team-game.
Nothing is tuned. The matrices and walk-forward files are read from another worktree's cache and from git; every
file this tool writes is under SCRATCH. Not read by any build.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import common as G  # noqa: E402

np, P, ROOT = G.np, G.P, G.ROOT

SCRATCH = Path(os.environ.get("RESCORE_SCRATCH", "/tmp/claude-0/s/411218860976/scratchpad/rescore2/trig"))
SRC = Path(os.environ.get("RESCORE_BLEND_SRC", ROOT.parent / "tridirect" / ".cache" / "blend"))   # read only
WF_SERVED = "f70a1bd8"    # origin/blend-train's tip on 25 Dec 2026: the export a build on main takes today
WF_REBUILD = "c599230e"   # the FIELDS_VERSION 19 rebuild the matrices in SRC belong to (PR 131)
WF_16DEC = "d5ba8d2"      # the walk-forward the 16 Dec scores were made on
POSITIONS = ("WR", "RB", "TE")
IDEA = {p: f"{p.lower()}_triggered_recency_rescore" for p in POSITIONS}
PRIMARY = {p: f"{p.lower()}_w010_on_vs_off" for p in POSITIONS}
FLAT = "wr_w010_flat_no_r1"
EXTRA = {
    (IDEA["WR"], FLAT): (
        "Diagnostic, added by the T1 worker before any score. Main's blend_model.trigger_recent reads DERIVED_R1 "
        "(on since 23 Dec): at WR a row whose trigger is 'qb' takes weight 0.5, every other moved row 0.10. The "
        "primary scores the trigger as main serves it (the live function, default arguments). This line is the "
        "same comparison at a flat 0.10 on every moved WR row (trigger_recent(row, 'WR', w=0.10, on=('WR',)), the "
        "form the 16 Dec decision scored), same base, same rows. RB and TE have no per-trigger weight, so their "
        "primaries are already flat 0.10."),
}


def _trigrec():
    """scripts/dev/trigrec/score.py under another module name (bakeoff/score.py is also 'score')."""
    if "trigrec_score" not in sys.modules:
        spec = importlib.util.spec_from_file_location("trigrec_score", ROOT / "scripts" / "dev" / "trigrec" / "score.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["trigrec_score"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["trigrec_score"]


def wf_dir(commit):
    return SCRATCH / f"wf_{commit}"


def prep():
    (SCRATCH / "blend").mkdir(parents=True, exist_ok=True)
    mat = SCRATCH / "blend" / "mat"
    if not mat.exists():
        mat.symlink_to(SRC / "mat")                         # read only: Inputs loads mat_<pos>.npz
    if not (SCRATCH / "blend" / "ranks").exists():
        shutil.copytree(SRC / "ranks", SCRATCH / "blend" / "ranks")   # a copy: a rebuild would write here
    for c in (WF_SERVED, WF_REBUILD, WF_16DEC):
        d = wf_dir(c)
        d.mkdir(parents=True, exist_ok=True)
        for pos in POSITIONS:
            f = d / f"{pos}.json.gz"
            if not f.exists():
                f.write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", f"{c}:wf/{pos}.json.gz"], check=True,
                                             capture_output=True).stdout)
    print("scratch ready:", SCRATCH)


def register():
    reg = P.Registry(G.REG)
    for (idea, variant), spec in EXTRA.items():
        if reg.entry(idea, variant) is None:
            reg.register(idea, variant, spec, primary=False)
            print("registered", idea, variant)


def frame(pos, commit, r1=True):
    """(M, base, rows, k): the served this-week base with the trigger off, on the graded 2021-26 rows.
    r1 False: blend_model.DERIVED_R1 off while the leans are read (the leans as served on 16 Dec)."""
    import train_blend as TB
    S = _trigrec()
    BM = S.BM
    TB.WORK = SCRATCH / "blend"                     # the rank columns; never this checkout's or another's cache
    TB.RANKS = SCRATCH / "no_bakeoff_ranks"
    I = TB.Inputs(pos, root=SCRATCH / "blend" / "mat", wf_dir=wf_dir(commit))
    M = I.M
    N = TB.stored_numbers(I)
    raw, champ = np.asarray(N["ship"], float), np.asarray(N["champ"], float)
    rows = S.row_dicts(M)
    keep = BM.DERIVED_R1
    BM.DERIVED_R1 = keep and r1
    try:
        base = S.base_served(pos, M, raw, champ, rows, not (pos in BM.RANK_RET_POS))
    finally:
        BM.DERIVED_R1 = keep
    k = M.graded & np.isin(M.season, G.SEASONS) & ~np.isnan(base) & ~np.isnan(champ)
    return M, base, rows, k


def factors(pos, rows, flat=False):
    """(factor - 1 per row, {trigger: fired}): the live function. flat: w 0.10 on every moved row, no DERIVED_R1."""
    S = _trigrec()
    BM = S.BM
    d = np.zeros(len(rows))
    fired = {t: np.zeros(len(rows), bool) for t in S.TRIGS}
    for i, r in enumerate(rows):
        f, tr = (BM.trigger_recent(r, pos, w=BM.TRIGGER_RECENT_W[pos], on=(pos,)) if flat
                 else BM.trigger_recent(r, pos))
        for t in tr:
            fired[t][i] = True
        if f is not None:
            d[i] = f - 1.0
    return d, fired


def compare(pos, M, base, k, d, reg, idea, variant, source, extra=None):
    S = _trigrec()
    moved = d != 0
    cand = np.where(np.isnan(base), base, np.maximum(base * (1.0 + d), 0.0))     # blend_model.apply_trigger
    ctl = G.per_season(M, base, base, k)
    assert all(x["gain"] == 0.0 and x["se"] == 0.0 for x in ctl.values()) and len(ctl) == 6, "control is not 0"
    per = G.per_season(M, base, cand, k)
    assert sorted(per) == list(G.SEASONS) and all(x["z"] is not None for x in per.values())
    tper = G.per_season(M, base, cand, k & moved)
    targeted = dict(G.pooled(tper), seasons={s: {x: v.get(x) for x in ("gain", "se", "z", "n", "pct")}
                                             for s, v in tper.items()})
    v = P.verdict(per, subset=targeted, sound=S.SOUND, registry_entry=reg.entry(idea, variant))
    assert v["rule"] == "season-equal-r2-2026-12-24"
    idx = np.where(k)[0]
    picks = G.close_pairs([((int(M.season[i]), int(M.week[i])), float(M.y[i])) for i in idx],
                          base[idx].tolist(), cand[idx].tolist(), close=G.CLOSE)
    res = G.result(per, targeted, v, picks, float(np.abs(M.y[k] - base[k]).mean()), source, dict({
        "pos": pos, "rows": int(k.sum()), "moved": int((k & moved).sum()), "control": 0.0,
        "moved_up": int((k & (d > 0)).sum()), "moved_down": int((k & (d < 0)).sum())}, **(extra or {})))
    G.record(reg, idea, variant, res)
    p = res["pooled"]
    print(f"{pos} {variant}: rows {res['rows']} moved {res['moved']} base MAE {res['base_mae']:.4f}; pooled "
          f"{p['gain_exact']:+.5f} pts ({100 * p['pct_exact']:+.3f}%) z {p['z_exact']:+.2f}; seasons z "
          + " ".join(f"{s}:{x['z']:+.2f}" for s, x in res["seasons"].items())
          + f"; moved z {targeted['z']}; W/T {v['wins_or_ties']}; block {v['season_block']}; adopt {v['adopt']} "
          f"path {v['path']} reasons {v['reasons']}; pick-right A {picks['a_hit']:.4f} B {picks['b_hit']:.4f} "
          f"n {picks['pairs']} flipped {picks['flipped']} (A {picks['flipped_a_right']} B {picks['flipped_b_right']})")
    return res


def score():
    reg = P.Registry(G.REG)
    S = _trigrec()
    out_path = SCRATCH / "results.json"
    out = {"rule": P.RULE, "wf_served": WF_SERVED, "wf_rebuild": WF_REBUILD, "wf_16dec": WF_16DEC, "results": {}}
    control = {}
    for pos in POSITIONS:
        M, base, rows, k = frame(pos, WF_SERVED)
        d, fired = factors(pos, rows)
        src = {"wf": f"origin/blend-train {WF_SERVED} wf/{pos}.json.gz", "matrix": f"FIELDS_VERSION 19 store ({WF_REBUILD})",
               "leans": "as served on main (blend_model.lean_weight_for, DERIVED_R1 on)"}
        ex = {"fired": {t: int((k & m).sum()) for t, m in fired.items()},
              "triggered": int((k & np.any(list(fired.values()), axis=0)).sum())}
        out["results"][f"{IDEA[pos]}/{PRIMARY[pos]}"] = compare(pos, M, base, k, d, reg, IDEA[pos], PRIMARY[pos], src, ex)
        control[pos] = 0.0
        if pos == "WR":
            df, _ = factors(pos, rows, flat=True)
            ex2 = dict(ex, rows_weight_differs_from_primary=int((k & (df != d)).sum()))
            out["results"][f"{IDEA[pos]}/{FLAT}"] = compare(pos, M, base, k, df, reg, IDEA[pos], FLAT, src, ex2)
            # the tie-back: the 16 Dec walk-forward and leans, on today's matrix rows (a partial rebuild)
            try:
                M6, b6, r6, k6 = frame(pos, WF_16DEC, r1=False)
                d6, _ = factors(pos, r6, flat=True)
                src6 = {"wf": f"blend-train {WF_16DEC} wf/WR.json.gz (16 Dec)",
                        "matrix": f"FIELDS_VERSION 19 store ({WF_REBUILD}): NOT the 16 Dec matrix",
                        "leans": "DERIVED_R1 off (as on 16 Dec); other leans as on main today",
                        "recorded_16dec": {"rows": 13331, "moved": 3756, "pooled_pct": -0.0001, "pooled_z": -0.4,
                                           "z_2026": 2.05, "wins_or_ties": 3,
                                           "season_pct": [-0.0000, -0.0006, -0.0010, 0.0009, -0.0005, 0.0008]}}
                out["results"][f"{IDEA[pos]}/wr_w010_on_16dec_base"] = compare(
                    pos, M6, b6, k6, d6, reg, IDEA[pos], "wr_w010_on_16dec_base", src6,
                    {"rebuild": "partial: the 16 Dec walk-forward series, today's matrix rows and champion"})
            except Exception as e:      # noqa: BLE001
                G.record(reg, IDEA[pos], "wr_w010_on_16dec_base", {"status": "not rebuilt", "reason": repr(e)})
                print("16 Dec base not rebuilt:", repr(e))
        out_path.write_text(json.dumps(G.plain(out), indent=1))
    G.record(reg, "season_rescore_gaps", "control", {"task": "T1 triggered recency", "A_vs_A": control,
                                                     "exactly_zero": True})
    out["control"] = control
    out_path.write_text(json.dumps(G.plain(out), indent=1))
    print("wrote", out_path)


if __name__ == "__main__":
    {"prep": prep, "register": register, "score": score}[sys.argv[1] if len(sys.argv) > 1 else "score"]()
