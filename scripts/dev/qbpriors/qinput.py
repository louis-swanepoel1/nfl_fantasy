"""The split QB rating as a model input (reports/derive_qb_priors.md, Part 3; owner's card of 23 Dec 2026:
"Test the rating as an input").

    QBP_OUT=<scratch> python scripts/dev/qbpriors/qinput.py register     # before any score
    QBP_OUT=<scratch> python scripts/dev/qbpriors/qinput.py walk         # fields, then every variant walked
    QBP_OUT=<scratch> python scripts/dev/qbpriors/qinput.py table [--record]

qb_context's quality index (derived priors: a new QB toward 0.70 of the league, a veteran 1.05) joined to every
own_model row point-in-time (the expected starter from the depth chart and report before kickoff, rated on games
before the week), added to the Base model's inputs and walked rolling-origin 2021-26 with Stage 11's machinery
(own_model_eval.walk). Offline, numpy, cache only. Not read by any build."""
from __future__ import annotations

import json
import multiprocessing as mp
import sys
import time

import numpy as np

import cells as CL
import qctx as QX

QR, S, P, OM, E, Q = CL.QR, CL.S, CL.P, CL.OM, CL.E, QX.Q
SKILL = ("RB", "WR", "TE")
FIELDS = S.OUT / "qc_fields.npz"
# name -> {position: extra input columns}
VARIANTS = {
    "qc_dvol": {p: ["qc_dvol"] for p in SKILL},                       # PRIMARY (RB, WR, TE)
    "qc_d": {p: ["qc_d"] for p in SKILL},
    "qc_d + qc_dvol": {p: ["qc_d", "qc_dvol"] for p in SKILL},
    "qc_dvol, old priors": {p: ["qc_dvol_old"] for p in SKILL},
    "qc_qvol": {p: ["qc_qvol"] for p in SKILL},
    "qc_dvol + qc_formvol": {p: ["qc_dvol", "qc_formvol"] for p in SKILL},
    "qc_qrec": {"QB": ["qc_qrec"]},                                   # PRIMARY (QB)
    "qc_qrec, old priors": {"QB": ["qc_qrec_old"]},
    "qc_qrec + qc_formrec": {"QB": ["qc_qrec", "qc_formrec"]},
    "qc_q": {"QB": ["qc_q"]},
}
PRIMARY = {"qc_input": "qc_dvol", "qc_input_QB": "qc_qrec"}
IDEA = lambda n: "qc_input_QB" if "QB" in VARIANTS[n] else "qc_input"  # noqa: E731
SPEC = {
    "qc_input": (
        "The split QB rating as a Base input at RB, WR and TE. PRIMARY qc_dvol = quality_delta x vol: the expected "
        "starter's quality ratio (qb_context, derived priors: SHRINK_DB 250, new QB 0.70, veteran 1.05) minus the "
        "dropback-weighted quality of the QBs in the team's last 4 games, times the row's own volume number (so the "
        "coefficient is points per unit of fractional QB change, scaled by his role). Added to own_model.FEATURES "
        "of each position; harness scripts/dev/stage11/run.py (own_model_eval.walk, rolling origin 2021-26, refit "
        "each week on earlier weeks), identical rows, paired, clustered by team-game, seasons at equal weight. "
        "Objective: Base MAE (the Blend serves RB/WR/TE; a served verdict needs rebuilt stores), pick-right beside "
        "it. Targeted rows for the sound path: QB-change weeks (om_qchg) or a new QB (expected starter under 8 "
        "starts, om_qstarts), each also reported alone. Verdict: protocol.verdict on RB+WR+TE together, sound "
        "path (pooled, 2026, targeted z >= -1), expected realised gain; each position reported. Diagnostics, never "
        "adopted: qc_d (the delta alone), both, the primary on the old single prior (0.85, 150 dropbacks), qc_qvol "
        "((quality - 1) x vol), the primary plus (qb_form - 1) x vol."),
    "qc_input_QB": (
        "The split QB rating as an input to the QB model (served by own_model). PRIMARY qc_qrec = (his own quality "
        "ratio - 1) x recent, added to own_model.FEATURES['QB']; same harness, rows = graded QB player-weeks. "
        "Targeted rows: his own record under 8 starts, or his team's expected starter is new this week "
        "(qb_context new_qb). Verdict: protocol.verdict, sound path; pick-right beside it. Diagnostics: the old "
        "single prior, plus (qb_form_pts - 1) x recent, the plain ratio qc_q."),
}


def register():
    reg = P.Registry(QR.REG)
    for idea, prim in PRIMARY.items():
        if reg.primary(idea) is None:
            reg.register(idea, prim, SPEC[idea], primary=True)
    for n in VARIANTS:
        if reg.entry(IDEA(n), n) is None:
            reg.register(IDEA(n), n, json.dumps(VARIANTS[n], sort_keys=True), primary=False)


def build_fields(R):
    """Every row's qb_context numbers, under the derived priors and the old ones (a fresh context each)."""
    ids = E.sleeper_to_gsis()
    vol, rec = np.nan_to_num(R.cols.col("vol")), np.nan_to_num(R.cols.col("recent"))
    out = {}
    for tag, on in (("", True), ("_old", False)):
        Q.DERIVED = on
        ctx = QX.context()
        tw = {}
        d, q, form, qq, fp, new, chg = (np.zeros(len(R.rows)) for _ in range(7))
        for i, r in enumerate(R.rows):
            key = (r["team"], int(r["season"]), int(r["week"]))
            if key not in tw:
                try:
                    tw[key] = ctx.team_week(*key) if (key[1], key[2], key[0]) in ctx.kickoffs else None
                except Exception:  # noqa: BLE001
                    tw[key] = None
            t = tw[key]
            if t and t.get("starter_gsis"):
                d[i], q[i], form[i], chg[i] = t["quality_delta"], t["qb_quality"] - 1.0, t["qb_form"] - 1.0, t["new_qb"]
            if r["pos"] == "QB":
                g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
                if g:
                    qq[i] = ctx.quality(g, key[1], key[2])[0] - 1.0
                    fp[i] = ctx.form(g, key[1], key[2])["qb_form_pts"] - 1.0
                    new[i] = 1.0 if ctx.is_new(g, key[1], key[2]) else 0.0
        out.update({f"qc_d{tag}": d, f"qc_dvol{tag}": d * vol, f"qc_qvol{tag}": q * vol, f"qc_formvol{tag}": form * vol,
                    f"qc_q{tag}": qq, f"qc_qrec{tag}": qq * rec, f"qc_formrec{tag}": fp * rec,
                    f"qc_new{tag}": new, f"qc_chg{tag}": chg})
    Q.DERIVED = True
    np.savez(FIELDS, **out)
    return out


_R = _F = None


def one(name):
    t = time.time()
    extra = VARIANTS[name]
    cols = E.Cols.__new__(E.Cols)
    cols.D, cols.clean, cols.cache = _R.cols.D, _R.cols.clean, dict(_R.cols.cache)
    cols.cache.update({k: v for k, v in _F.items()})
    pred = np.load(S.OUT / "base.npy").copy()
    got = E.walk(_R.D, cols, lambda p: OM.FEATURES[p] + extra.get(p, []), positions=tuple(extra))
    k = np.isin(_R.D.pos, tuple(extra)) & ~np.isnan(got)
    pred[k] = got[k]
    np.save(S.OUT / f"pred_{S.fname('qin ' + name)}.npy", pred)
    print(f"{name}: walked {tuple(extra)} ({time.time() - t:.0f}s)", flush=True)
    return name


def walk():
    global _R, _F
    register()
    _R = S.Ctx()
    t = time.time()
    _F = dict(np.load(FIELDS)) if FIELDS.exists() else build_fields(_R)
    print(f"fields ready ({time.time() - t:.0f}s)", flush=True)
    names = [n for n in VARIANTS if not (S.OUT / f"pred_{S.fname('qin ' + n)}.npy").exists()]
    with mp.get_context("fork").Pool(3) as p:
        for _ in p.imap_unordered(one, names):
            pass


def table():
    ctx = CL.context()
    D, base = ctx["D"], ctx["base"]
    F = dict(np.load(FIELDS))
    reg = P.Registry(QR.REG)
    c = ctx["cells"]
    isqb = D.pos == "QB"
    c["target"] = np.where(isqb, (F["qc_new"] == 1) | (F["qc_chg"] == 1), c["qbchg"] | c["newqb"])
    c["t_chg"] = np.where(isqb, F["qc_chg"] == 1, c["qbchg"])
    c["t_new"] = np.where(isqb, F["qc_new"] == 1, c["newqb"])
    CL.BOUND = "target"
    res = {}
    print("Field check (graded rows 2021-26): "
          + "; ".join(f"{k} nonzero {int((F[k][D.graded & np.isin(D.season, CL.SEASONS)] != 0).sum())}, sd "
                      f"{float(F[k][D.graded & np.isin(D.season, CL.SEASONS)].std()):.3f}" for k in ("qc_d", "qc_dvol", "qc_q", "qc_qrec")))
    print("\n| Variant | Rows | n | Pooled 21–26 | 2026 | Targeted (change or new QB) | QB-change rows | New-QB rows | By season | "
          "Pick-right before → after | Targeted pick-right | protocol.verdict | Expected realised |")
    print("|" + "---|" * 13)
    for name, extra in VARIANTS.items():
        f = S.OUT / f"pred_{S.fname('qin ' + name)}.npy"
        if not f.exists():
            continue
        j = np.load(f)
        L = np.vstack([np.abs(base - D.actual), np.abs(j - D.actual)])
        groups = [("RB+WR+TE", SKILL)] + [(p, (p,)) for p in SKILL] if "QB" not in extra else [("QB", ("QB",))]
        for gname, pos in groups:
            m = D.graded & np.isin(D.pos, pos) & np.isin(D.season, CL.SEASONS) & ~np.isnan(j) & ~np.isnan(base)
            g = {k: CL.gain(ctx, L, m & mk, 0, 1) for k, mk in (("all", m), ("target", c["target"]), ("chg", c["t_chg"]),
                                                                ("new", c["t_new"]))}
            g26 = CL.gain(ctx, L, m, 0, 1, [2026])
            ys = " ".join(f"{y}:{100 * CL.gain(ctx, L, m, 0, 1, [y])['pct']:+.2f}" for y in CL.SEASONS)
            v = CL.verdict(ctx, m, base, j)
            lead = gname in ("RB+WR+TE", "QB")
            pr = CL.pick_right(D, m, base, j) if lead else None
            prt = CL.pick_right(D, m & c["target"], base, j) if lead else None
            vs = "adopt, " + str(v["path"]) if v["adopt"] else "no: " + "; ".join(v["reasons"] or [])
            print(f"| {name} | {gname} | {int(m.sum())} | {CL.fz(g['all'])} | {CL.fz(g26)} | {CL.fz(g['target'])} (n {g['target']['n']}) | "
                  f"{CL.fz(g['chg'])} | {CL.fz(g['new'])} | {ys} | {CL.fpr(pr)} | {CL.fpr(prt)} | {vs} | {v['expected_realised']} |")
            res[f"{name}|{gname}"] = {"pooled": g["all"], "y2026": g26, "target": g["target"], "chg": g["chg"], "new": g["new"],
                                      "verdict": v, "pick_right": pr, "pick_right_target": prt,
                                      "mean_abs_move": float(np.abs(j - base)[m].mean()),
                                      "mean_abs_move_target": float(np.abs(j - base)[m & c["target"]].mean()),
                                      "moved_0.5": float((np.abs(j - base)[m] >= 0.5).mean()),
                                      "moved_0.5_target": float((np.abs(j - base)[m & c["target"]] >= 0.5).mean())}
            if lead:
                r_ = res[f"{name}|{gname}"]
                print(f"  - moves: mean |change| {r_['mean_abs_move']:.3f} pts (targeted {r_['mean_abs_move_target']:.3f}); rows "
                      f"moved 0.5+ {100 * r_['moved_0.5']:.1f}% (targeted {100 * r_['moved_0.5_target']:.1f}%)")
        if "--record" in sys.argv:
            lead = "QB" if "QB" in extra else "RB+WR+TE"
            r_ = res[f"{name}|{lead}"]
            reg.record(IDEA(name), name, {k: r_[k] for k in ("pooled", "y2026", "target", "chg", "new", "verdict")})
    (S.OUT / "qinput_results.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    {"register": register, "walk": walk, "table": table}[sys.argv[1]]()
