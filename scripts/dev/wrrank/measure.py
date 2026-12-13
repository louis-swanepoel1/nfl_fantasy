"""WR rank member in the Blend: the measurement (offline research; numpy only). reports/wr_rank_member_build.md.

    LEDGER_DIR=<ledger copy> python3 scripts/dev/wrrank/measure.py walk  [--root MAT_DIR] [--wf WF_DIR]
    python3 scripts/dev/wrrank/measure.py score [--root MAT_DIR] [--wf WF_DIR] [--old-wf FILE] [--rows ROWS.pkl]
    python3 scripts/dev/wrrank/measure.py stored [--root MAT_DIR] [--wf WF_DIR]     # the wired series in the wf file

Step 2 of reports/research_ranks_back.md section 8, re-measured on today's code: the Base reads the ranks itself now
(own_model, FIELDS_VERSION 15), and WR's served number leans on it, so the member's gain could be counted twice.

Inputs: the training job's own WR matrix (dev/bakeoff/data.Mat, --root, default .cache/blend/mat) and keyed
walk-forward file (--wf, default .cache/blend/wf: L2, M1, E4 and the champion, the gated ranked Base), the rank
history through ranks/feats (history pack + the ledger's scrapes), read point-in-time.

walk    every graded week 2021 W2 on, from rows before it, with the training job's own functions:
        train_blend.fit_r3m (the rank member) scored by blend_model.score_rank, train_blend.rank_weight (form (c),
        the season-varying weight; (b) is a fixed quarter), train_blend.shift_const. Variants: the 3-day gate
        (own_model.rank_fresh through Inputs.fresh), no gate, and the midweek state (the rank a build before
        Friday's scrape reads). Writes .cache/wrrank/walk.npz.
score   identical graded rows, d = |today's miss| - |variant's miss|, SE clustered by team-game, seasons pooled with
        equal weights (research_ranks_back.compare); the control must score exactly 0. Today's number: the served WR
        recipe, max((L2 + M1)/2 + shift, 0), leaned to the Base as blend_model.lean_weight_for serves it. A variant
        row with a served rank: max(mix + the mixed series' shift, 0), leaned the same; every other row is today's
        number itself (the rank-free recipe and its own shift), as the export serves it.
stored  the same score read from the wired series in the walk-forward file (R3, written by backfill.py), to show
        the wired training path gives the measured numbers.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import pickle
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "bakeoff"), str(SCRIPTS / "dev" / "bakeoff" / "ranks")]

OUT = ROOT / ".cache" / "wrrank"
MAT = ROOT / ".cache" / "blend" / "mat"
WF = ROOT / ".cache" / "blend" / "wf"
POS = "WR"
TOP = {"starters (top 24)": 24, "top 12": 12}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def weeks_of(M, TB):
    k = M.graded & np.isin(M.season, TB.TARGETS)
    return sorted(set(zip(M.season[k].tolist(), M.week[k].tolist())))


def stale_ranks(I):
    """(R, cols) as a build before the week's Friday scrape reads them: a scrape dated at least 3 days before the
    game (ranks/feats.build min_age 3), written beside this job's own rank file."""
    import data as D
    import feats as F
    own = OUT / "ranks"
    f = own / f"rk_{POS}_age3.npz"
    if f.exists():
        z = np.load(f)
        if np.array_equal(z["pid"], I.M.pid) and F.AGE in [str(c) for c in z["cols"]]:
            return z["R"], [str(c) for c in z["cols"]]
    keep = F.OUT, D.OUT
    F.OUT, D.OUT = own, I.root
    try:
        return F.build(POS, 3)
    finally:
        F.OUT, D.OUT = keep


def walk(root, wf_dir):
    import blend_model as BM
    import feats as F
    import harness as H
    import own_model as OM
    import train_blend as TB
    I = TB.Inputs(POS, root, wf_dir)
    M = I.M
    Rr, cols = I.ranks()
    Rs, scols = stale_ranks(I)
    e4 = I.wf("E4")
    assert np.nanmax(np.abs(e4 - (I.wf("L2") + I.wf("M1")) / 2)) < 1e-9, "E4 is not (L2 + M1)/2"
    has = I.ranked()
    gate = I.fresh()
    sage = Rs[:, scols.index(F.AGE)]
    shas = ~np.isnan(Rs[:, scols.index("ecr_wk_l")])
    sgate = np.array([bool(h) and OM.rank_fresh({"pos": POS, OM.ECR_AGE: None if np.isnan(a) else float(a)})
                      for h, a in zip(shas, sage)], bool)
    want = ["ecr_wk_l", "ecr_wk_na"]
    r3m = np.full(M.n, np.nan)          # the member on the final-state rank
    r3s = np.full(M.n, np.nan)          # ... on the midweek-state rank (same fit)
    # variant -> (rows served the rank, weights); the unshifted mixed series of each is built as the walk goes
    names = ("c_gate", "b_gate", "c_open", "b_open")
    mixed = {n: np.full(M.n, np.nan) for n in names}
    wts = {n: np.full(M.n, np.nan) for n in names}
    shift = {n: np.zeros(M.n) for n in names + ("E4",)}
    recs = []
    I._wf["R3m"] = r3m
    t0 = time.time()
    for s, w in weeks_of(M, TB):
        te = M.test(s, w)
        m = TB.fit_r3m(I, s, w)
        for R_, c_, dst, ok in ((Rr, cols, r3m, has), (Rs, scols, r3s, shas)):
            j = [c_.index(c) for c in want]
            for i in np.where(te & ok)[0]:
                v = BM.score_rank(m, {c: (None if np.isnan(R_[i, k]) else float(R_[i, k])) for c, k in zip(want, j)})
                dst[i] = np.nan if v is None else v
        shift["E4"][te] = TB.shift_const(I, "E4", s, w)[0]
        rec = {"season": s, "week": w}
        for n in names:
            form, g = n.split("_")
            fresh = gate if g == "gate" else has
            keep_form, keep_fresh = TB.RANK_WEIGHT[POS]["form"], I.fresh
            TB.RANK_WEIGHT[POS]["form"] = "season" if form == "c" else "fixed"
            I.fresh = lambda fresh=fresh: fresh
            try:
                wt = TB.rank_weight(I, s, w)
            finally:
                TB.RANK_WEIGHT[POS]["form"], I.fresh = keep_form, keep_fresh
            rec[n] = wt
            I._wf["_mix"] = mixed[n]
            shift[n][te] = TB.shift_const(I, "_mix", s, w)[0]
            use = te & fresh & ~np.isnan(r3m)
            mixed[n][te] = e4[te]
            mixed[n][use] = (1 - wt["w"]) * e4[use] + wt["w"] * r3m[use]
            wts[n][te] = wt["w"]
        recs.append(rec)
        if w == 2:
            log(s, f"{time.time() - t0:.0f}s", json.dumps(rec["c_gate"]))
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "walk.npz", season=M.season, week=M.week, pid=M.pid, r3m=r3m, r3s=r3s, has=has,
                        gate=gate, shas=shas, sgate=sgate, age=I.rank_age(), sage=sage,
                        **{f"mix_{n}": v for n, v in mixed.items()}, **{f"w_{n}": v for n, v in wts.items()},
                        **{f"shift_{n}": v for n, v in shift.items()})
    (OUT / "weights.json").write_text(json.dumps(recs))
    log("saved", OUT / "walk.npz")


class Frame:
    """The graded WR rows of the target seasons with today's served number and what the views need."""

    def __init__(self, root, wf_dir, rows_pkl=None):
        import blend_model as BM
        import train_blend as TB
        self.TB, self.BM = TB, BM
        I = self.I = TB.Inputs(POS, root, wf_dir)
        M = self.M = I.M
        self.k = k = M.graded & np.isin(M.season, TB.TARGETS) & ~np.isnan(I.wf("E4"))
        self.season, self.week, self.y = M.season[k], M.week[k], M.y[k]
        self.clus = np.array([f"{a}|{b}|{t}" for a, b, t in zip(M.season[k], M.week[k], M.team[k])])
        self.champ = I.wf("champ")[k]
        col = lambda c: (M.X[:, M.ci[c]] if c in M.ci else M.L[:, M.legacy.index(c)]).astype(float)[k]
        self.col = col
        rows = [{"qb_good_delta": a, "q_swap": b, "om_newqb": c} for a, b, c in
                zip(col("qb_good_delta"), col("q_swap"), col("om_newqb"))]
        self.qb = np.array([BM.qb_change(r) for r in rows])
        self.lw = np.array([BM.lean_weight_for(v, POS, r) for v, r in zip(col("implied"), rows)])
        e4 = I.wf("E4")
        sh = np.zeros(M.n)
        for s, w in weeks_of(M, TB):
            sh[M.test(s, w)] = TB.shift_const(I, "E4", s, w)[0]
        self.e4, self.sh_e4 = e4[k], sh[k]
        self.today_raw = np.maximum(self.e4 + self.sh_e4, 0.0)
        self.today = self.lean(self.today_raw)
        extra = {}
        if rows_pkl and Path(rows_pkl).exists():
            with Path(rows_pkl).open("rb") as fh:
                for r in pickle.load(fh):
                    if r["pos"] == POS:
                        extra[f"{r['season']}|{r['week']}|{r.get('pid')}"] = (r.get("om_newteam"), r.get("om_mate_out"))
        keys = [f"{a}|{b}|{p}" for a, b, p in zip(M.season[k], M.week[k], M.pid[k])]
        self.keys = keys
        self.newteam = np.array([(extra.get(q) or (None, None))[0] == 1 for q in keys])
        self.mate_out = np.array([(extra.get(q) or (None, None))[1] == 1 for q in keys])
        self.extra_rows = sum(q in extra for q in keys)

    def lean(self, p, champ=None):
        champ = self.champ if champ is None else champ
        return np.where(np.isnan(champ), p, np.maximum((1 - self.lw) * p + self.lw * champ, 0.0))

    def top(self, n):
        out = np.zeros(len(self.y), bool)
        for s, w in sorted(set(zip(self.season.tolist(), self.week.tolist()))):
            i = np.where((self.season == s) & (self.week == w))[0]
            out[i[np.argsort(-self.today[i], kind="stable")[:n]]] = True
        return out

    def subsets(self):
        c = self.col
        out = {"QB change": self.qb, "teammate out": self.mate_out,
               "returners": (c("om_back") == 1) | (c("nw_r_inj") == 1), "new team": self.newteam,
               "backups": c("om_lead") < 0.5, "weeks 2-4": self.week <= 4}
        out.update({n: self.top(v) for n, v in TOP.items()})
        return out

    def served(self, mix, shift, use, champ=None):
        """A variant as the export serves it: the mixed number + its shift on the rows served the rank (`use`),
        today's rank-free number on every other row; then the lean."""
        raw = np.where(use, np.maximum(mix + shift, 0.0), self.today_raw)
        return self.lean(raw, champ)


def _fmt(c):
    if c is None:
        return "n/a"
    z = "n/a" if c["z"] is None else f"{c['z']:.1f}"
    return f"{100 * c['pct']:+.2f}% (z {z})"


def _season(c, s):
    v = (c or {}).get("seasons", {}).get(s)
    return "n/a" if v is None else f"{100 * v[0]:+.2f}% (z {v[1]:.1f})" if v[1] is not None else f"{100 * v[0]:+.2f}%"


def _row(name, c):
    if c is None:
        return f"| {name} | n/a | | | | | |"
    seas = " ".join(f"{100 * v[0]:+.2f}" for _, v in sorted(c["seasons"].items()))
    s26 = c["seasons"].get(2026, (0, 0, 0))
    sound = all((z or 0) >= -1 for z in (c["z"], s26[1]))
    return (f"| {name} | {_fmt(c)} | {c['won']}/{c['of']} | {seas} | {_season(c, 2025)} | {_season(c, 2026)} | "
            f"{c['n']} | {'pass' if sound else 'fail'} |")


HEAD = ("| Variant | Pooled | Won/tied | 2021 .. 2026 (%) | 2025 | 2026 | Rows | Pooled and 2026 z >= -1 |\n"
        "|---|---|---|---|---|---|---|---|")


def score(root, wf_dir, old_wf=None, rows_pkl=None):
    import research_ranks_back as RB
    F = Frame(root, wf_dir, rows_pkl)
    W = dict(np.load(OUT / "walk.npz"))
    k = F.k
    cmp_ = lambda b, mask=None, a=None: RB.compare(F.y, F.today if a is None else a, b, F.season, F.clus, mask)
    res, lines = {}, []
    r3m, r3s = W["r3m"][k], W["r3s"][k]
    gate, has, sgate, shas = W["gate"][k], W["has"][k], W["sgate"][k], W["shas"][k]
    res["rows"] = {"graded": int(k.sum()), "with a weekly scrape": int(has.sum()), "gate open": int(gate.sum()),
                   "gate open share by season": {int(s): float(gate[F.season == s].mean()) for s in F.TB.TARGETS},
                   "rows joined to the Base rows (new team, teammate out)": int(F.extra_rows)}
    V = {}
    for n in ("c_gate", "b_gate", "c_open", "b_open"):
        use = (gate if n.endswith("gate") else has) & ~np.isnan(r3m)
        V[n] = (F.served(W[f"mix_{n}"][k], W[f"shift_{n}"][k], use), use)
    tab = {"control (today vs today)": cmp_(F.today)}
    label = {"c_gate": "(c) season weight, 3-day gate", "b_gate": "(b) quarter weight, 3-day gate",
             "c_open": "(c) season weight, no gate", "b_open": "(b) quarter weight, no gate"}
    for n, (p, use) in V.items():
        tab[label[n]] = cmp_(p)
    lines += ["### All graded rows", "", HEAD] + [_row(n, c) for n, c in tab.items()]
    res["all"] = tab
    # gate-closed rows: today's number, to the last bit
    closed = ~V["c_gate"][1]
    res["gate-closed rows"] = {"rows": int(closed.sum()),
                               "max |variant - today|": float(np.max(np.abs(V["c_gate"][0][closed] - F.today[closed]))),
                               "(c)": cmp_(V["c_gate"][0], closed), "(b)": cmp_(V["b_gate"][0], closed)}
    subs = F.subsets()
    subs["gate open (served the rank)"] = V["c_gate"][1]
    age = W["age"][k]
    for d in (1, 2, 3):
        subs[f"scrape {d} day{'s' if d > 1 else ''} old"] = V["c_gate"][1] & (age == d)
    subs["gate closed (midweek rows)"] = closed
    st = {}
    lines += ["", "### Subsets, gated", "", "| Rows | (c) pooled | (c) 2025 | (c) 2026 | (b) pooled | (b) 2026 | n |",
              "|---|---|---|---|---|---|---|"]
    for sn, m in subs.items():
        c, b = cmp_(V["c_gate"][0], m), cmp_(V["b_gate"][0], m)
        st[sn] = {"c": c, "b": b}
        lines.append(f"| {sn} | {_fmt(c)} | {_season(c, 2025)} | {_season(c, 2026)} | {_fmt(b)} | {_season(b, 2026)} | "
                     f"{int(m.sum())} |")
    res["subsets"] = st
    # the midweek state: every row reads the rank a build before Friday's scrape has
    mid = {}
    for n in ("c", "b"):
        w_g, w_o = W[f"w_{n}_gate"][k], W[f"w_{n}_open"][k]
        use_g = sgate & ~np.isnan(r3s)
        use_o = shas & ~np.isnan(r3s)
        pg = F.served((1 - w_g) * F.e4 + w_g * np.nan_to_num(r3s), W[f"shift_{n}_gate"][k], use_g)
        po = F.served((1 - w_o) * F.e4 + w_o * np.nan_to_num(r3s), W[f"shift_{n}_open"][k], use_o)
        mid[f"({n}) gated, midweek state"] = cmp_(pg)
        mid[f"({n}) no gate, midweek state"] = cmp_(po)
        mid[f"({n}) gated: rows still served a rank midweek"] = int(use_g.sum())
        mid[f"({n}) gated: scrape ages of those rows"] = sorted(set(W["sage"][k][use_g].tolist()))
    lines += ["", "### Midweek state (the rank a build before Friday's scrape reads)", "", HEAD]
    lines += [_row(n, c) for n, c in mid.items() if isinstance(c, dict)]
    res["midweek"] = mid
    # double counting: the same member on the rank-free Base (the lean's target before the ranks went back)
    if old_wf and Path(old_wf).exists():
        old = json.loads(gzip.decompress(Path(old_wf).read_bytes()))["series"]["champ"]
        oc = np.array([np.nan if old.get(q) is None else old[q] for q in F.keys], float)
        both = ~np.isnan(oc) & ~np.isnan(F.champ)
        t_old = F.lean(F.today_raw, oc)
        dc = {"rows with both Bases": int(both.sum()),
              "ranked Base alone in today's number (vs the rank-free Base)": RB.compare(F.y, t_old, F.today, F.season, F.clus, both)}
        for n in ("c_gate", "b_gate"):
            use = V[n][1]
            p_old = F.served(W[f"mix_{n}"][k], W[f"shift_{n}"][k], use, oc)
            dc[f"{label[n]}, on the rank-free Base"] = RB.compare(F.y, t_old, p_old, F.season, F.clus, both)
            dc[f"{label[n]}, on the ranked Base"] = cmp_(V[n][0], both)
        lines += ["", "### Double counting: the member on the rank-free Base and on today's", "", HEAD]
        lines += [_row(n, c) for n, c in dc.items() if isinstance(c, dict)]
        res["double counting"] = dc
    wj = json.loads((OUT / "weights.json").read_text())
    res["weights (c) gated, by season"] = {
        int(s): {"first": [r["c_gate"]["w"] for r in wj if r["season"] == s][0],
                 "last": [r["c_gate"]["w"] for r in wj if r["season"] == s][-1],
                 "mean": float(np.mean([r["c_gate"]["w"] for r in wj if r["season"] == s]))} for s in F.TB.TARGETS}
    res["weights (c) gated, last"] = wj[-1]["c_gate"]
    (OUT / "score.json").write_text(json.dumps(res, indent=1, default=float))
    (OUT / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(json.dumps({q: res[q] for q in ("rows", "weights (c) gated, by season", "weights (c) gated, last")}, default=float))
    g = res["gate-closed rows"]
    print("gate-closed rows:", g["rows"], "max |variant - today|", g["max |variant - today|"])
    return res


def stored(root, wf_dir, rows_pkl=None):
    """The wired series from the walk-forward file (R3 and R3m, as backfill.py / train_blend.extend write them)."""
    import research_ranks_back as RB
    F = Frame(root, wf_dir, rows_pkl)
    I, M, k = F.I, F.M, F.k
    r3, r3m = I.wf("R3"), I.wf("R3m")
    sh = np.zeros(M.n)
    for s, w in weeks_of(M, F.TB):
        sh[M.test(s, w)] = F.TB.shift_const(I, "R3", s, w)[0]
    use = (I.fresh() & ~np.isnan(r3m))[k]
    p = F.served(r3[k], sh[k], use)
    out = {"control": RB.compare(F.y, F.today, F.today, F.season, F.clus),
           "wired series (R3 + its shift on gate-open rows)": RB.compare(F.y, F.today, p, F.season, F.clus)}
    print(HEAD)
    for n, c in out.items():
        print(_row(n, c))
    f = OUT / "walk.npz"
    if f.exists():
        W = dict(np.load(f))
        d = np.abs(W["mix_c_gate"][k] - r3[k])
        print("wired R3 vs the measured mix: max abs", float(np.nanmax(d)), "rows", int((~np.isnan(d)).sum()),
              "| R3m max abs", float(np.nanmax(np.abs(W["r3m"][k] - r3m[k]))))
    (OUT / "stored.json").write_text(json.dumps(out, indent=1, default=float))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["walk", "score", "stored"])
    ap.add_argument("--root", default=str(MAT))
    ap.add_argument("--wf", default=str(WF))
    ap.add_argument("--old-wf", default=str(ROOT / ".cache" / "ranksback" / "bt" / "WR.json.gz"))
    ap.add_argument("--rows", default=str(ROOT / ".cache" / "ranksback" / "rows.pkl"))
    x = ap.parse_args()
    if x.cmd == "walk":
        walk(x.root, x.wf)
    elif x.cmd == "score":
        score(x.root, x.wf, x.old_wf, x.rows)
    else:
        stored(x.root, x.wf, x.rows)
