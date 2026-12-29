"""qb_rush's six shrink strengths. NOTHING SERVED READS qb_rush (no build imports it; qb_proj carries its own
rushing): each constant is scored on its module's own error, as the registration allows.

Objective (named before scoring): MAE of RushModel.project(...)'s rushing league points (rush_yd, rush_td, rush_40p
x the league's scoring) against the expected starter's actual rushing league points on the same three stats (qb_rush's
own play-by-play aggregate), every team-week 2013-26 whose expected starter took 10+ dropbacks. No fit to refit: the
model's calibration reads earlier seasons only. 2021-26 from the 2020-26 Universe, 2013-20 from the 2012-20 one.

    python scripts/dev/qbstat/rush.py register
    python scripts/dev/qbstat/rush.py make six|wide      # predictions for every grid value -> QBSTAT_OUT/rush_<window>.json
    python scripts/dev/qbstat/rush.py score [CONST ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import grid as G  # noqa: E402
import walk as W  # noqa: E402

GRIDS = {
    "qb_rush.K_RUN_GAMES": [0.5, 1, 2, 3, 4, 6, 8, 12, 20],
    "qb_rush.K_SCR_DB": [25, 50, 75, 100, 150, 225, 300, 600, 1200],
    "qb_rush.K_YPC": [2.5, 5, 10, 15, 20, 30, 40, 80, 160],
    "qb_rush.K_GL_SHARE": [1, 2, 3, 4, 6, 9, 12, 24, 48],
    "qb_rush.K_TEAM_GL": [1, 2, 3, 4, 6, 9, 12, 24, 48],
    "qb_rush.K_40": [10, 20, 30, 45, 60, 90, 120, 240, 480, 960],
}
G.GRIDS.update(GRIDS)
KEYS = ("rush_yd", "rush_td", "rush_40p")
OBJ = ("module's own error: MAE of qb_rush.RushModel rushing league points (rush_yd, rush_td, rush_40p) against the "
       "expected starter's actual, team-weeks with 10+ dropbacks, 2013-26; no refit")
SCORED = {"six": range(2021, 2027), "wide": range(2013, 2021)}


def register():
    import protocol as P
    reg = P.Registry(W.REG)
    for c in GRIDS:
        if reg.primary(G.idea(c)) is None:
            reg.register(G.idea(c), "nested_wf", (
                f"{c}: today {W.TODAY[c]}, grid {GRIDS[c]} (today's the control; extended / refined as grid_round2). "
                "Nothing served reads qb_rush (no build module imports it; checked by grep before registering), so "
                "the objective is the " + OBJ + ". Paired by team-week, SE clustered by team-game, seasons at equal "
                "weight, 2021-26 each in the season check, 2013-20 pooled only. PRIMARY nested_wf as for qb_proj "
                "(season Y at the best value on earlier scored seasons; 2013 reads today's). Pick-right on close "
                "pairs is reported on rushing points (close 3.0) but it is not a lineup call; the verdict's "
                "pick-right bar is kept. A pass is a component result only: no served number would change."),
                primary=True)
        for d in G.DIAG:
            if reg.entry(G.idea(c), d) is None:
                reg.register(G.idea(c), d, "Diagnostic, never adoptable; raw_qb_own and predict_only do not apply "
                             "(no qb_own, no fit) and are recorded as such.", primary=False)


def make(window: str):
    import build_rows as BR
    import qb_context
    import qb_rush as QR
    Wd, first, upto = W.WINDOWS[window]
    U = BR.Builder(Wd, first, upto).U
    cdir = W.OUT / "rushpbp" / window
    cdir.mkdir(parents=True, exist_ok=True)
    stub = SimpleNamespace(cache_dir=cdir)
    pbp = {}
    for s in range(first, upto + 1):
        pbp[s] = QR.pbp_games(stub, s, 9999, local_dir=Wd)
        W.log("pbp", s)
    ctx = qb_context.context_for(U)
    starter = lambda t, s, w: ctx.expected_starter(t, s, w)[0]      # noqa: E731
    sc = U.scoring
    out_p = W.OUT / f"rush_{window}.json"
    out = json.loads(out_p.read_text()) if out_p.exists() else {"rows": None, "pred": {}}

    def run(over):
        saved = W.apply(over)
        try:
            rm = QR.RushModel(pbp, U.schedule, sc, starter=starter)
            rows, pred = [], []
            for (s, w, t) in sorted(rm.games):
                if s not in SCORED[window] or w < 2 or w > 17:
                    continue
                q = starter(t, s, w)
                a = rm.actual(q, s, w, t) if q else None
                if not a or a["db"] < 10:
                    continue
                v = rm.project(q, t, s, w)
                if not v:
                    continue
                rows.append({"season": s, "week": w, "team": t, "opp": rm.games[(s, w, t)][0], "gsis": q,
                             "actual": sum(a[k] * sc.get(k, 0.0) for k in KEYS)})
                pred.append(sum(v["stats"][k] * sc.get(k, 0.0) for k in KEYS))
            return rows, pred
        finally:
            W.restore(saved)
    rows, base = run({})
    out["rows"], out["pred"]["today"] = rows, base
    for c in GRIDS:
        for v in G.grid(c):
            if v != W.TODAY[c] and W.tag({c: v}) not in out["pred"]:
                r2, p = run({c: v})
                assert len(r2) == len(rows)
                out["pred"][W.tag({c: v})] = p
        W.log(window, c)
        out_p.write_text(json.dumps(out))


def frame():
    """A walk.Frame look-alike over the starter team-weeks (walk.score / nested read only these attributes)."""
    import numpy as np
    import calibrate as C
    d = {w: json.loads((W.OUT / f"rush_{w}.json").read_text()) for w in ("wide", "six")}
    rows = d["wide"]["rows"] + d["six"]["rows"]
    preds = {k: np.array(d["wide"]["pred"][k] + d["six"]["pred"][k], float) for k in d["six"]["pred"] if k in d["wide"]["pred"]}
    D = SimpleNamespace(rows=[{**r, "qb_start": 1.0} for r in rows], n=len(rows),
                        season=np.array([r["season"] for r in rows]), week=np.array([r["week"] for r in rows]),
                        actual=np.array([r["actual"] for r in rows], float),
                        cluster=np.array([C.game_cluster(r["season"], r["week"], r["team"], r["opp"]) for r in rows]))
    F = SimpleNamespace(D0=D, seasons=sorted(set(D.season.tolist())), scored=np.ones(D.n, bool))
    return F, preds


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "register":
        return register()
    if cmd == "make":
        return make(args[0])
    if cmd == "score":
        import protocol as P
        F, preds = frame()
        reg = P.Registry(W.REG)
        G.ORIGIN.update({c: "chosen: 'settings fixed in advance (no tuning)' (scripts/qb_rush_eval.py header; reports/qb_rushing.md)"
                         for c in GRIDS})
        for c in args or list(GRIDS):
            G.score_one(F, preds["today"], c, reg, serve=lambda c, v: preds[W.tag({c: v})], component=OBJ)


if __name__ == "__main__":
    main()
