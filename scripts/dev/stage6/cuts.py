#!/usr/bin/env python3
"""Stage 6 of reports/constants_inventory.md: the Blend's cut points, searched (offline research; numpy).
reports/stage6_blend_cuts.md; registry reports/registry/stage6_blend_cuts.jsonl.

    cuts.py register                       # the registrations, before any score
    cuts.py frame POS MAT_DIR WF_DIR OUT   # OUT/cuts_POS.npz: per graded row, everything the three cuts touch
    cuts.py score OUT [--record]           # curves, nested choices, pick-right, verdicts

Three constants, each applied after the members are fitted, so no member is refitted:
  HI_LINE_IMPLIED   (RB, TE) the implied total from which the high-line lift is served; g is re-learned
                    walk-forward at each threshold by train_blend.hi_line_g itself (the constant patched).
  LEVEL_SHIFT_EDGES (WR) the bands of the median shift by level; the table is re-learned walk-forward for each band
                    scheme by blend_model.level_shift_table over the rows train_blend.shift_table reads.
  QB_LEAN_DELTA     (WR, TE lean; RB, WR, TE triggered recency's "qb" trigger) the QB-quality change that counts as
                    a QB change (blend_model.qb_change).
This week's served number as blend_model.Blend.from_members orders it (scripts/dev/stage3/lean.py's frame): the
recipe's unshifted number + its walk-forward shift -> the lean (line, QB change) -> triggered recency -> the
high-line lift. Each constant moves alone, the other two at today's.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
BAKE = SCRIPTS / "dev" / "bakeoff"
for p in (SCRIPTS, SCRIPTS / "dev", SCRIPTS / "dev" / "stage3", BAKE, BAKE / "ranks", BAKE / "lines", BAKE / "audit",
          SCRIPTS / "dev" / "blendfix2"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import blend_model as BM  # noqa: E402
import protocol as P  # noqa: E402
import lean as L3  # noqa: E402  (Stage 3's scorer: compare, pick_right, cell, seas)

REG = ROOT / "reports" / "registry" / "stage6_blend_cuts.jsonl"
POSS = ("RB", "WR", "TE")
SEASONS = L3.SEASONS
TEST = SEASONS[1:]
HI_GRID = (22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0)
HI_TODAY = 25.0
QD_GRID = (0.04, 0.06, 0.08, 0.10, 0.12, 0.16)
QD_TODAY = 0.08
LS_GRID = ("today", "q3", "q4", "q6", "q8")          # the registered choice set
LS_ALL = LS_GRID + ("q5", "const")                   # diagnostics: 5 equal-count bands; no table (the constant)
LS_TODAY = "today"
assert (BM.HI_LINE_IMPLIED, BM.QB_LEAN_DELTA, BM.LEVEL_SHIFT_EDGES) == (HI_TODAY, QD_TODAY, (0.0, 4.0, 7.0, 10.0, 13.0))

COMMON = ("Rolling origin 2021-26, identical graded rows, this week's served number as blend_model.from_members "
          "orders it, paired SEs clustered by team-game, seasons at equal weight; today's value against itself scores "
          "exactly 0. Nested: each test season S in 2022-26 is scored at the value with the lowest summed absolute "
          "error on the seasons before S (a tie goes to today's, then grid order), 2021 at today's; the 2021-25 "
          "choice is confirmed on 2026 alone. Verdict: protocol.verdict, targeted rows = the rows whose served "
          "number differs from today's; pick-right (scripts/pairwise.py: top-24 and top-36 pairs, top-36 close "
          "calls). A new value is wired only behind a switch that is off; today's value within noise of the best "
          "counts as confirmed by the search.")
IDEAS = {
    "hi_line_implied": {
        "sound": "rows of a team implied for a high total score above the served number more often than not; where "
                 "that starts is a quantity the data can place",
        "primary": ("nested_pooled", "Stage 6. HI_LINE_IMPLIED over {22, 23, 24, 25, 26, 27, 28}: RB and TE rows of "
                    "a team implied for the threshold or more are served x (1 + g), g re-learned walk-forward at "
                    "each threshold by train_blend.hi_line_g (100+ rows a side, clipped to +-0.3). PRIMARY "
                    "nested_pooled: one threshold for RB and TE, chosen on RB + TE rows together. " + COMMON),
        "secondary": {
            "nested_per_pos": "Secondary: the nested choice for RB and TE each on its own rows. Never adopted.",
            "curve": "Curve: each threshold in every season, and no lift at all, against today's 25; the share of "
                     "rows at the threshold or above scoring above the served number before and after the lift; "
                     "the largest |g| any week learned against the 0.3 clip (HI_LINE_CLIP) and the fewest rows a "
                     "side against HI_LINE_MIN_ROWS. Diagnostics.",
        }},
    "level_shift_edges": {
        "sound": "the median miss changes with the level of the number; how many bands the shift table reads it in "
                 "is a quantity the data can pick",
        "primary": ("nested_wr", "Stage 6. LEVEL_SHIFT_EDGES at WR: today's five fixed bands (0, 4, 7, 10, 13) "
                    "against 3, 4, 6 and 8 equal-count bands (edges = quantiles of the unshifted number over the "
                    "earlier rows, walk-forward, lowest edge 0), the table re-learned walk-forward each way by "
                    "blend_model.level_shift_table (200+ rows a band, the slope guard), ranked and rank-free series "
                    "each on its own rows as train_blend.recipes writes them. PRIMARY nested_wr: one scheme, chosen "
                    "on every WR row; top 24 of each week (by today's number) reported beside it. " + COMMON),
        "secondary": {
            "curve": "Curve: each scheme in every season against today's, all WRs and each week's top 24; plus two "
                     "diagnostics outside the choice set: 5 equal-count bands (count against placement) and no "
                     "table (the constant shift). The fewest rows in a band against LEVEL_SHIFT_BAND_MIN and how "
                     "often a table was refused. Diagnostics.",
        }},
    "qb_lean_delta": {
        "sound": "a change in the expected starter's quality index moves his receivers; how large a change counts "
                 "as a QB change is a quantity the data can place",
        "primary": ("nested_wr_te", "Stage 6. QB_LEAN_DELTA over {0.04, 0.06, 0.08, 0.10, 0.12, 0.16}: a row is a QB "
                    "change (blend_model.qb_change) when |qb_good_delta| is at least the value, or q_swap, or "
                    "om_newqb; it takes the QB-change lean (0.5 toward the Base model, WR and TE) and fires "
                    "triggered recency's QB trigger (RB, WR, TE). PRIMARY nested_wr_te: one value, chosen on WR + "
                    "TE rows together; QB-change rows (at any grid value) are the targeted view. The high-line g "
                    "is held at today's. " + COMMON),
        "secondary": {
            "nested_per_pos": "Secondary: the nested choice for WR and TE each on its own rows, and the WR + TE "
                              "choice scored on RB (triggered recency only). Never adopted.",
            "curve": "Curve: each value in every season against today's 0.08, all rows and the rows that are a QB "
                     "change at 0.04 (the widest set). Diagnostics.",
        }},
}


def register():
    reg = P.Registry(REG)
    for idea, d in IDEAS.items():
        v, spec = d["primary"]
        if reg.entry(idea, v) is None:
            reg.register(idea, v, spec + " Sound reason: " + d["sound"] + ".", primary=True)
        for v, spec in d["secondary"].items():
            if reg.entry(idea, v) is None:
                reg.register(idea, v, spec, primary=False)
    print(P.registry_table(REG))


# ------------------------------------------------------------------------------------------------------ frames
def q_edges(p, n):
    """n equal-count bands of the earlier rows' unshifted numbers: lowest edge 0, the rest quantiles (ascending,
    distinct)."""
    pp = p[p >= 0.0]
    qs = [float(x) for x in np.quantile(pp, [i / n for i in range(1, n)])]
    out = [0.0]
    for x in qs:
        if x > out[-1]:
            out.append(x)
    return tuple(out)


def frame(pos, mat, wf, out):
    import importlib.util
    import train_blend as TB
    sp = importlib.util.spec_from_file_location("trigrec_score", SCRIPTS / "dev" / "trigrec" / "score.py")
    TR = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(TR)
    I = TB.Inputs(pos, Path(mat), Path(wf))
    M = I.M
    alt = {"WR": "E4", "TE": "E6", "RB": "E3"}[pos]
    later = {"WR": "E4", "TE": "E6", "RB": "E6"}[pos]
    a, r3, champ, lt = I.wf(alt), I.wf("R3"), I.wf("champ"), I.wf(later)
    ok = M.graded & np.isin(M.season, TB.TARGETS) & ~np.isnan(a) & ~np.isnan(champ) & ~np.isnan(lt)
    ranked = ok & I.fresh() & ~np.isnan(r3)
    if pos == "WR":
        ranked &= ~np.isnan(I.wf("R3m"))
    leg = list(M.legacy)
    imp = (M.L[:, leg.index("implied")] if "implied" in leg else M.X[:, M.ci[BM.LEAN_COL]]).astype(float)
    u = np.where(ranked, r3, a)
    const = np.zeros(M.n)
    shifts = {k: np.zeros(M.n) for k in (LS_ALL if pos == "WR" else ())}
    g = {t: np.zeros(M.n) for t in (HI_GRID if pos in BM.HI_LINE_POS else ())}
    stats = {"g_abs_max": 0.0, "g_min_rows": None, "band_min": None, "refused": {k: 0 for k in shifts}, "tables": 0,
             "edges_last": {}}
    y = M.y
    for s, w in sorted(set(zip(M.season[ok].tolist(), M.week[ok].tolist()))):
        wk = ok & (M.season == s) & (M.week == w)
        for series, sel in (("R3", wk & ranked), (alt, wk & ~ranked)):
            c = TB.shift_const(I, series, s, w)[0]
            const[sel] = c
            if pos != "WR":
                continue
            p = I.wf(series)
            k = M.graded & np.isin(M.season, TB.TARGETS) & ~np.isnan(p) & M.before(s, w)
            enough = k.sum() > TB.SHIFT_MIN
            pk, yk = p[k], y[k]
            for name in LS_ALL:
                if name == "const" or not enough:
                    table = []
                elif name == "today":
                    table = TB.shift_table(I, series, s, w)
                else:
                    ed = q_edges(pk, int(name[1:]))
                    table = BM.level_shift_table(pk.tolist(), yk.tolist(), edges=ed)
                    stats["edges_last"][f"{series}|{name}"] = [round(x, 2) for x in ed]
                if enough and name != "const":
                    stats["tables"] += name == "today"
                    stats["refused"][name] += not table
                    if name == "today" and table:
                        cnt = [int(((pk >= lo) & (pk < hi)).sum()) for lo, hi in
                               zip(BM.LEVEL_SHIFT_EDGES, BM.LEVEL_SHIFT_EDGES[1:] + (float("inf"),))]
                        m = min(x for x in cnt if x >= BM.LEVEL_SHIFT_BAND_MIN)
                        stats["band_min"] = m if stats["band_min"] is None else min(stats["band_min"], m)
                for i in np.where(sel)[0]:
                    shifts[name][i] = BM.level_shift(table, float(u[i]), c) if table else c
        for t in g:
            BM.HI_LINE_IMPLIED = t
            try:
                h = TB.hi_line_g(I, s, w)
            finally:
                BM.HI_LINE_IMPLIED = HI_TODAY
            g[t][wk] = h["g"]
            if h["g"]:
                stats["g_abs_max"] = max(stats["g_abs_max"], abs(h["g"]))
                m = min(h["rows_hi"], h["rows_other"])
                stats["g_min_rows"] = m if stats["g_min_rows"] is None else min(stats["g_min_rows"], m)
        print(pos, s, w, int(wk.sum()), flush=True)
    rows = TR.row_dicts(M)
    ix = np.where(ok)[0]
    qcol = {c: np.array([np.nan if rows[i].get(c) is None else rows[i][c] for i in ix]) for c in BM.QB_LEAN_COLS}
    qb, trig = {}, {}
    for d in QD_GRID:
        BM.QB_LEAN_DELTA = d
        try:
            qb[d] = np.array([bool(BM.qb_change(rows[i])) for i in ix])
            tf = np.ones(len(ix))
            for j, i in enumerate(ix):
                f, _ = BM.trigger_recent(rows[i], pos)
                if f is not None:
                    tf[j] = f
            trig[d] = tf
        finally:
            BM.QB_LEAN_DELTA = QD_TODAY
    # the code path's own number at today's values: the control must reproduce it
    ref = np.empty(len(ix))
    ret = not (pos in BM.RANK_RET_POS)
    sh_today = shifts["today"] if pos == "WR" else const
    for j, i in enumerate(ix):
        iv = None if np.isnan(imp[i]) else float(imp[i])
        raw = max(float(u[i]) + float(sh_today[i]), 0.0)
        w_ = BM.lean_weight_for(iv, pos, rows[i], ret=ret)
        assert not (ret and BM.ret_lean_weight(rows[i], pos)), "a return lean fired: the frame does not model it"
        m = BM.lean(raw, None, float(champ[i]), None, w_)[0]
        f, _ = BM.trigger_recent(rows[i], pos)
        m = BM.apply_trigger(m, None, f)[0]
        gh = BM.hi_line_lift({"hi_line": {"g": float(g[HI_TODAY][i])}}, pos, iv) if g else 0.0
        ref[j] = max(m * (1.0 + gh), 0.0) if gh else m
    Path(out).mkdir(parents=True, exist_ok=True)
    arr = dict(y=y[ix], season=M.season[ix], week=M.week[ix], team=M.team[ix], pid=M.pid[ix], u=u[ix], const=const[ix],
               champ=champ[ix], implied=imp[ix], ranked=ranked[ix], ref=ref)
    arr.update({f"shift_{k}": v[ix] for k, v in shifts.items()})
    arr.update({f"g_{t:g}": v[ix] for t, v in g.items()})
    arr.update({f"qb_{d:g}": v for d, v in qb.items()})
    arr.update({f"trig_{d:g}": v for d, v in trig.items()})
    arr.update({f"q_{c}": v for c, v in qcol.items()})
    np.savez(Path(out) / f"cuts_{pos}.npz", **arr)
    (Path(out) / f"stats_{pos}.json").write_text(json.dumps(stats, indent=1))
    print(pos, "rows", len(ix), "ranked", int(ranked[ix].sum()), "qb today", int(qb[QD_TODAY].sum()),
          "MAE served", round(float(np.abs(ref - y[ix]).mean()), 4), json.dumps(stats))


# ------------------------------------------------------------------------------------------------------ serving
def served(F, pos, hi=HI_TODAY, ls=LS_TODAY, qd=QD_TODAY, lift=True):
    sh = F[f"shift_{ls}"] if pos == "WR" else F["const"]
    raw = np.maximum(F["u"] + sh, 0.0)
    c, d, sp, mx = BM.LEAN_CENTRE, BM.LEAN_DEAD, BM.LEAN_SPAN, BM.LEAN_MAX
    w = np.where(np.isnan(F["implied"]), 0.0, mx * np.clip((np.abs(F["implied"] - c) - d) / sp, 0.0, 1.0))
    if pos in BM.QB_LEAN_POS:
        w = np.where(F[f"qb_{qd:g}"], np.maximum(w, BM.QB_LEAN_W), w)
    m = np.where(w > 0, np.maximum((1.0 - w) * raw + w * F["champ"], 0.0), raw)
    t = F[f"trig_{qd:g}"]
    m = np.where(t != 1.0, np.maximum(m * t, 0.0), m)
    if pos in BM.HI_LINE_POS and lift:
        g = np.clip(F[f"g_{hi:g}"], -BM.HI_LINE_CLIP, BM.HI_LINE_CLIP)
        on = (F["implied"] >= hi) & (g != 0)
        m = np.where(on, np.maximum(m * (1.0 + g), 0.0), m)
    return m


class View:
    """Rows of one or more positions, one constant moved over its values."""

    def __init__(self, F, poss, name, values, today):
        self.F, self.poss, self.name, self.values, self.today = F, poss, name, tuple(values), today
        st = lambda k: np.concatenate([F[p][k] for p in poss])  # noqa: E731
        self.y, self.season = st("y"), st("season")
        self.cl = np.concatenate([np.array([f"{s}-{w}-{t}" for s, w, t in zip(F[p]["season"], F[p]["week"], F[p]["team"])]) for p in poss])
        self._n = {}

    def num(self, v, **kw):
        k = (v, tuple(sorted(kw.items())))
        if k not in self._n:
            self._n[k] = np.concatenate([served(self.F[p], p, **{self.name: v}, **kw) for p in self.poss])
        return self._n[k]

    def pick(self, before):
        tot = {v: float(np.abs(self.num(v) - self.y)[self.season < before].sum()) for v in self.values}
        best = min(tot.values())
        return self.today if tot[self.today] <= best + 1e-9 else min(self.values, key=lambda v: tot[v])

    def nested(self, picks=None):
        picks = picks or {s: self.pick(s) for s in TEST}
        out = self.num(self.today).copy()
        for s, v in picks.items():
            k = self.season == s
            out[k] = self.num(v)[k]
        return picks, out

    def cmp(self, b, mask=None, a=None):
        return L3.compare(self.y, self.num(self.today) if a is None else a, b, self.season, self.cl, mask)


def top_mask(F, pos, num, n):
    """Each week's top n at the position by `num`."""
    f = F[pos]
    sw = f["season"] * 100 + f["week"]
    out = np.zeros(len(sw), bool)
    for k in np.unique(sw):
        ix = np.where(sw == k)[0]
        out[ix[np.lexsort((f["pid"][ix], -num[ix]))][:n]] = True
    return out


def tosub(x):
    return None if x is None else {"gain": x["gain"], "se": x["se"], "z": x["z"], "n": x["n"]}


def vpath(v):
    return v["path"] or ("none: " + "; ".join(v["reasons"] or v["small_win"] or [str(v.get("registry"))]))


def y26(c):
    d = c["per"].get(2026)
    return "n/a" if d is None else f"{100 * d['pct']:+.3f}% (z {d['z'] or 0:+.1f})"


def nested_row(reg, idea, variant, label, v, fmt, res, picks=None, extra_mask=None):
    picks, num = v.nested(picks)
    moved = np.abs(num - v.num(v.today)) > 1e-12
    c = v.cmp(num)
    t = v.cmp(num, moved) if moved.any() else None
    vd = P.verdict(c["per"], subset=tosub(t), sound=IDEAS[idea]["sound"], registry_entry=reg.entry(idea, variant))
    p25 = v.pick(2026)
    c25 = v.cmp(v.num(p25))
    res[label] = {"picks": {s: fmt(x) for s, x in picks.items()}, "pooled": (c["pct"], c["z"], c["n"]),
                  "seasons": {s: (d["pct"], d["z"]) for s, d in c["per"].items()}, "moved": tosub(t), "path": vd["path"],
                  "adopt": vd["adopt"], "wins_or_ties": vd["wins_or_ties"], "pick_2021_25": fmt(p25),
                  "pick_2021_26": fmt(v.pick(2027))}
    print(f"| {label} | " + " · ".join(f"{s}: {fmt(x)}" for s, x in picks.items()) + f" | {L3.cell(c)} | {L3.seas(c)} | {y26(c)} | "
          f"{L3.cell(t)} (n {t['n'] if t else 0}) | {vd['wins_or_ties']} | {vpath(vd)} | {fmt(v.pick(2027))} |")
    return picks, num


NH = ("| Rows | Value chosen for each test season | Nested vs today | 2021 .. 2026 % | 2026 (the 2021-25 choice) | Moved rows | "
      "Seasons won or tied | Path | Chosen on 2021-26 |\n|---|---|---|---|---|---|---|---|---|")


def pr_line(F, pos, label, before, after):
    cells = L3.pr_cells(F[pos], before, after) + L3.pr_cells(F[pos], before, after, 2026)
    print(f"| {pos} | {label} | " + " | ".join(cells) + " |")
    return cells


PH = ("| Position | Candidate | Top-24 pairs | Top-36 pairs | Top-36 close calls (within 3) | 2026: top 24 | 2026: top 36 | 2026: close |\n"
      "|---|---|---|---|---|---|---|---|")


def score(out, record):
    reg = P.Registry(REG)
    F = {p: dict(np.load(Path(out) / f"cuts_{p}.npz", allow_pickle=True)) for p in POSS}
    stats = {p: json.loads((Path(out) / f"stats_{p}.json").read_text()) for p in POSS}
    res = {}
    for p in POSS:
        dv = float(np.abs(served(F[p], p) - F[p]["ref"]).max())
        assert dv < 1e-9, (p, dv)
        s3 = Path(out).parent / "stage3" / f"lean_{p}.npz"
        d3 = float(np.abs(np.load(s3)["ref"] - F[p]["ref"]).max()) if s3.exists() else None
        print(f"- {p}: {len(F[p]['y'])} rows; vector path against blend_model's own, max difference {dv:.1e}; against "
              f"Stage 3's frame {d3 if d3 is None else format(d3, '.1e')}; served MAE {np.abs(F[p]['ref'] - F[p]['y']).mean():.4f}")

    # ---------------------------------------------------------------------------------------- HI_LINE_IMPLIED
    print("\n## HI_LINE_IMPLIED\n")
    hf = lambda x: f"{x:g}"  # noqa: E731
    HV = {n: View(F, ps, "hi", HI_GRID, HI_TODAY) for n, ps in (("RB + TE", ("RB", "TE")), ("RB", ("RB",)), ("TE", ("TE",)))}
    for v in HV.values():
        assert v.cmp(v.num(HI_TODAY).copy())["gain"] == 0.0
    print("- control (25 against itself): exactly 0\n")
    r = res["hi_line_implied"] = {"stats": {p: stats[p] for p in ("RB", "TE")}}
    print("### Curve: each threshold in every season, against today's 25\n\n| Threshold | RB | TE | RB + TE | 2026 RB + TE | Rows at it or above (RB / TE) | "
          "Above the number, no lift → lifted: RB | TE | g at the last week: RB / TE | Starters there (top 24 RB / top 12 TE), above the number: RB | TE |\n|---|---|---|---|---|---|---|---|---|---|---|")
    r["curve"] = {}
    for t in HI_GRID + ("off",):
        cs = {}
        for n, v in HV.items():
            cs[n] = v.cmp(v.num(HI_TODAY, lift=False)) if t == "off" else v.cmp(v.num(t))
        cells = {}
        if t != "off":
            for p in ("RB", "TE"):
                f = F[p]
                k = (f["implied"] >= t) & (f[f"g_{t:g}"] != 0)
                a, b = served(f, p, lift=False), served(f, p, hi=t)
                last = (f["season"] == 2026) & (f["week"] == f["week"][f["season"] == 2026].max())
                k2 = k & top_mask(F, p, a, 24 if p == "RB" else 12)         # starters: each week's top 24 RB / top 12 TE
                cells[p] = (int(k.sum()), float((f["y"][k] > a[k]).mean()), float((f["y"][k] > b[k]).mean()), float(f[f"g_{t:g}"][last][0]),
                            int(k2.sum()), float((f["y"][k2] > a[k2]).mean()), float((f["y"][k2] > b[k2]).mean()))
        r["curve"][str(t)] = {**{n: (c["pct"], c["z"], c["pct_se"]) for n, c in cs.items()}, "rows": cells}
        print(f"| {t if t == 'off' else hf(t)}{' (today)' if t == HI_TODAY else ' (no lift)' if t == 'off' else ''} | {L3.cell(cs['RB'])} | {L3.cell(cs['TE'])} | "
              f"{L3.cell(cs['RB + TE'])} | {y26(cs['RB + TE'])} | "
              + (f"{cells['RB'][0]} / {cells['TE'][0]} | {100 * cells['RB'][1]:.1f}% → {100 * cells['RB'][2]:.1f}% | "
                 f"{100 * cells['TE'][1]:.1f}% → {100 * cells['TE'][2]:.1f}% | {cells['RB'][3]:.3f} / {cells['TE'][3]:.3f} | "
                 f"{100 * cells['RB'][5]:.1f}% → {100 * cells['RB'][6]:.1f}% ({cells['RB'][4]}) | {100 * cells['TE'][5]:.1f}% → {100 * cells['TE'][6]:.1f}% ({cells['TE'][4]}) |" if cells else " | | | | | |"))
    print(f"\nLargest |g| any week learned at any threshold: RB {stats['RB']['g_abs_max']:.3f}, TE {stats['TE']['g_abs_max']:.3f} "
          f"(the clip is {BM.HI_LINE_CLIP}); fewest rows on a side when a g was learned: RB {stats['RB']['g_min_rows']}, TE {stats['TE']['g_min_rows']} "
          f"(the floor is {BM.HI_LINE_MIN_ROWS}).")
    print("\n### Nested choice\n\n" + NH)
    picks, num = nested_row(reg, "hi_line_implied", "nested_pooled", "RB + TE", HV["RB + TE"], hf, r)
    per = {}
    for p in ("RB", "TE"):
        _, per[p] = nested_row(reg, "hi_line_implied", "nested_per_pos", p, HV[p], hf, r)
        _, per[p + "|pooled"] = HV[p].nested(picks)
        c = HV[p].cmp(per[p + "|pooled"])
        r[p + "|pooled_pick"] = (c["pct"], c["z"])
        print(f"| {p}, at the RB + TE choice | | {L3.cell(c)} | {L3.seas(c)} | {y26(c)} | | | | |")
    print("\n### Pick-right\n\n" + PH)
    r["pick_right"] = {}
    for p in ("RB", "TE"):
        before = HV[p].num(HI_TODAY)
        for lab, after in (("nested RB + TE choice", per[p + "|pooled"]), ("nested own choice", per[p]), ("no lift", HV[p].num(HI_TODAY, lift=False))):
            r["pick_right"][f"{p}|{lab}"] = pr_line(F, p, lab, before, after)

    # ---------------------------------------------------------------------------------------- LEVEL_SHIFT_EDGES
    print("\n## LEVEL_SHIFT_EDGES (WR)\n")
    sf = lambda x: {"today": "5 fixed (today)", "const": "no table"}.get(x, f"{x[1:]} equal-count")  # noqa: E731
    LV = View(F, ("WR",), "ls", LS_GRID, LS_TODAY)
    assert LV.cmp(LV.num(LS_TODAY).copy())["gain"] == 0.0
    print("- control (today's bands against themselves): exactly 0")
    st = stats["WR"]
    print(f"- week-series tables learned at today's edges: {st['tables']}; refused (the constant served): "
          + ", ".join(f"{sf(k)} {n}" for k, n in st["refused"].items() if k != "const")
          + f"; fewest rows in a qualifying band at today's edges: {st['band_min']} (the floor is {BM.LEVEL_SHIFT_BAND_MIN})")
    print("- equal-count edges at the last week (rank series): " + "; ".join(f"{k.split('|')[1]}: {v}" for k, v in st["edges_last"].items() if k.startswith("R3|")) + "\n")
    r = res["level_shift_edges"] = {"stats": st, "curve": {}}
    top24 = top_mask(F, "WR", LV.num(LS_TODAY), 24)
    top36 = top_mask(F, "WR", LV.num(LS_TODAY), 36)
    print("### Curve: each scheme in every season, against today's\n\n| Bands | All WRs | 2021 .. 2026 % | 2026 | Top 24 | Top 36 | 2026 top 24 | Top 24 above the number |\n|---|---|---|---|---|---|---|---|")
    for k in LS_ALL:
        n = LV.num(k)
        c, t24, t36 = LV.cmp(n), LV.cmp(n, top24), LV.cmp(n, top36)
        ab = float((LV.y[top24] > n[top24]).mean())
        r["curve"][k] = {"all": (c["pct"], c["z"], c["pct_se"]), "top24": (t24["pct"], t24["z"]), "top36": (t36["pct"], t36["z"]), "top24_above": ab}
        print(f"| {sf(k)}{'' if k in LS_GRID else ' (diagnostic)'} | {L3.cell(c)} | {L3.seas(c)} | {y26(c)} | {L3.cell(t24)} | {L3.cell(t36)} | {y26(t24)} | {100 * ab:.1f}% |")
    print("\n### Nested choice\n\n" + NH)
    picks, num = nested_row(reg, "level_shift_edges", "nested_wr", "WR", LV, sf, r)
    c24, c36 = LV.cmp(num, top24), LV.cmp(num, top36)
    r["nested_top24"], r["nested_top36"] = (c24["pct"], c24["z"]), (c36["pct"], c36["z"])
    print(f"\nThe nested choice on each week's top 24: {L3.cell(c24)}, 2026 {y26(c24)}; top 36: {L3.cell(c36)}, 2026 {y26(c36)}.")
    print("\n### Pick-right\n\n" + PH)
    r["pick_right"] = {}
    before = LV.num(LS_TODAY)
    for lab, after in [("nested choice", num)] + [(sf(k), LV.num(k)) for k in LS_ALL if k != LS_TODAY]:
        r["pick_right"][lab] = pr_line(F, "WR", lab, before, after)

    # ---------------------------------------------------------------------------------------- QB_LEAN_DELTA
    print("\n## QB_LEAN_DELTA\n")
    df = lambda x: f"{x:g}"  # noqa: E731
    QV = {n: View(F, ps, "qd", QD_GRID, QD_TODAY) for n, ps in (("WR + TE", ("WR", "TE")), ("WR", ("WR",)), ("TE", ("TE",)), ("RB", ("RB",)))}
    for v in QV.values():
        assert v.cmp(v.num(QD_TODAY).copy())["gain"] == 0.0
    print("- control (0.08 against itself): exactly 0")
    wide = {n: np.concatenate([F[p][f"qb_{QD_GRID[0]:g}"] for p in v.poss]) for n, v in QV.items()}
    r = res["qb_lean_delta"] = {"curve": {}, "rows": {}}
    for p in POSS:
        f = F[p]
        only = {d: int((f[f"qb_{d:g}"]).sum()) for d in QD_GRID}
        fixed = int(((f["q_q_swap"] == 1.0) | (f["q_om_newqb"] == 1.0)).sum())
        r["rows"][p] = {"by_delta": only, "swap_or_new": fixed}
        print(f"- {p}: QB-change rows by value " + ", ".join(f"{d:g}: {n}" for d, n in only.items()) + f"; of them a swapped or new QB whatever the value: {fixed}")
    print("\n### Curve: each value in every season, against today's 0.08\n\n| Value | WR | TE | WR + TE | 2026 WR + TE | Rows that are a QB change at 0.04: WR | TE | WR + TE | RB (triggered recency only) |\n|---|---|---|---|---|---|---|---|---|")
    for d in QD_GRID:
        cs = {n: v.cmp(v.num(d)) for n, v in QV.items()}
        ts = {n: v.cmp(v.num(d), wide[n]) for n, v in QV.items()}
        r["curve"][f"{d:g}"] = {n: (c["pct"], c["z"], c["pct_se"]) for n, c in cs.items()} | {n + "|qb": (t["pct"], t["z"], t["n"]) for n, t in ts.items()}
        print(f"| {d:g}{' (today)' if d == QD_TODAY else ''} | {L3.cell(cs['WR'])} | {L3.cell(cs['TE'])} | {L3.cell(cs['WR + TE'])} | {y26(cs['WR + TE'])} | "
              f"{L3.cell(ts['WR'])} | {L3.cell(ts['TE'])} | {L3.cell(ts['WR + TE'])} | {L3.cell(cs['RB'])} |")
    print("\n### Nested choice\n\n" + NH)
    picks, _ = nested_row(reg, "qb_lean_delta", "nested_wr_te", "WR + TE", QV["WR + TE"], df, r)
    per = {}
    for p in ("WR", "TE"):
        _, per[p] = nested_row(reg, "qb_lean_delta", "nested_per_pos", p, QV[p], df, r)
    for p in POSS:
        _, per[p + "|pooled"] = QV[p].nested(picks)
        c = QV[p].cmp(per[p + "|pooled"])
        r[p + "|pooled_pick"] = (c["pct"], c["z"])
        print(f"| {p}, at the WR + TE choice | | {L3.cell(c)} | {L3.seas(c)} | {y26(c)} | | | | |")
    print("\n### Pick-right\n\n" + PH)
    r["pick_right"] = {}
    for p in ("WR", "TE"):
        before = QV[p].num(QD_TODAY)
        for lab, after in (("nested WR + TE choice", per[p + "|pooled"]), ("nested own choice", per[p])):
            r["pick_right"][f"{p}|{lab}"] = pr_line(F, p, lab, before, after)

    (Path(out) / "score.json").write_text(json.dumps(res, indent=1, default=str))
    if record:
        for idea, prim, keys in (("hi_line_implied", "nested_pooled", ("RB + TE",)), ("level_shift_edges", "nested_wr", ("WR",)),
                                 ("qb_lean_delta", "nested_wr_te", ("WR + TE",))):
            reg.record(idea, prim, res[idea][keys[0]])
            reg.record(idea, "curve", res[idea]["curve"])
            if "nested_per_pos" in IDEAS[idea]["secondary"]:
                reg.record(idea, "nested_per_pos", {k: v for k, v in res[idea].items() if k in POSS})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "register":
        register()
    elif a[0] == "frame":
        frame(a[1], a[2], a[3], a[4])
    elif a[0] == "score":
        score(a[1], "--record" in a)
