#!/usr/bin/env python3
"""Stage 3 of reports/constants_inventory.md: the line lean's four values, searched (offline research; numpy).
reports/stage3_line_lean.md; registry reports/registry/stage3_line_lean.jsonl.

    lean.py register                       # the registration, before any score
    lean.py frame POS MAT_DIR WF_DIR OUT   # OUT/lean_POS.npz: per graded row, everything the lean is applied to
    lean.py score OUT [--record] [SVG]     # the grid, the nested choice, the curves, pick-right, the verdicts

The lean is applied at serve time to numbers already made (blend_model.lean_weight / lean), so nothing is refitted:
a row needs the unleaned number, the Base model's number, the implied total and what he scored.

This week's served number, as blend_model.Blend.from_members orders it: the recipe's unleaned number (the ranked
series on a fresh rank, else the rank-free one; its walk-forward shift, WR's by level) -> the lean toward the Base
model (the line lean, raised to QB_LEAN_W on a QB-change row at WR and TE; no return lean: WR's rank member reads
om_ret) -> triggered recency -> the high-line lift at RB and TE (g walk-forward, train_blend.hi_line_g, held at the
value today's lean gave it). Only the line lean's four values change; QB_LEAN_W stays 0.5 in every set.
Next week (a proxy, said in the report): the later recipe's rank-free number with its constant shift on the same
week's rows -> the line lean only -> the high-line lift. The point-in-time next-week rows of the first check
(scripts/dev/blendfix/next_lean.py) are no longer on disk.
"""
from __future__ import annotations

import itertools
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
for p in (SCRIPTS, SCRIPTS / "dev", BAKE, BAKE / "ranks", BAKE / "lines", BAKE / "audit", SCRIPTS / "dev" / "blendfix2"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import blend_model as BM  # noqa: E402
import protocol as P  # noqa: E402

REG = ROOT / "reports" / "registry" / "stage3_line_lean.jsonl"
IDEA = "line_lean_params"
POSS = ("RB", "WR", "TE")
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
TEST = SEASONS[1:]
GRID = {"centre": (20.0, 21.0, 22.0, 23.0, 24.0), "dead": (0.0, 1.5, 3.0, 4.5, 6.0),
        "span": (4.0, 6.0, 9.0, 12.0, 16.0), "max": (0.0, 0.25, 0.5, 0.75, 1.0)}
NAMES = tuple(GRID)
TODAY = (BM.LEAN_CENTRE, BM.LEAN_DEAD, BM.LEAN_SPAN, BM.LEAN_MAX)
SETS = [s for s in itertools.product(*GRID.values()) if s[3] > 0 or s[:3] == TODAY[:3]]   # MAX 0 is one set: no lean
OFF = TODAY[:3] + (0.0,)
QB_W = BM.QB_LEAN_W          # held at today's 0.5 in every set (flag only this stage)
QB_GRID = (0.0, 0.25, 0.5, 0.75, 1.0)
FLAT = (0.1, 0.2, 0.3, 0.4, 0.5)
SOUND = ("the Blend's own response to the betting lines is a quarter of what the data supports and the Base model "
         "prices them; how far and from where the served number leans to it is a quantity the data can pick")
SPEC = (
    "Stage 3 (owner, 22 Dec 2026: every number derived, not chosen). The line lean, served = (1 - w) x blend + w x "
    "Base, w = MAX x clip((|implied - CENTRE| - DEAD) / SPAN, 0, 1), searched on the grid CENTRE {20, 21, 22, 23, 24} "
    "x DEAD {0, 1.5, 3, 4.5, 6} x SPAN {4, 6, 9, 12, 16} x MAX {0, 0.25, 0.5, 0.75, 1} (MAX 0 = no lean, one set). "
    "PRIMARY nested_pooled: one set for RB, WR and TE. For each test season S in 2022-26 the set with the lowest "
    "summed absolute error of this week's served number over every RB, WR and TE row of the seasons before S (a tie "
    "goes to today's set, then grid order); S is scored at that set, 2021 at today's. Served number as "
    "blend_model.from_members orders it (unleaned recipe number with its walk-forward shift -> lean -> triggered "
    "recency -> high-line lift at RB/TE with g held at today's); the QB-change lean stays at 0.5 in every set. "
    "Rolling origin 2021-26, identical graded rows, paired SEs clustered by team-game, seasons at equal weight; "
    "today's set against itself scores exactly 0. Verdict: protocol.verdict on the three positions' rows together, "
    "targeted rows = the rows whose lean weight differs from today's; also reported per position, the 2021-25 "
    "choice confirmed on 2026 alone, and pick-right (scripts/pairwise.py: top-24 pairs, top-36 pairs, top-36 close "
    "calls within 3 points, by position). A new set is wired only behind a switch that is off; today's set within "
    "noise of the best counts as confirmed by the search. Sound reason: " + SOUND + ".")
SECONDARY = {
    "nested_per_pos": "Secondary: the same nested choice made for each position on its own rows (three sets). More "
                      "freedom, more risk of overfit; never adopted from this entry.",
    "nested_next_proxy": "Secondary: the same nested choice on next week's number by proxy (the later recipe's "
                         "rank-free number with its constant shift on the same week's rows, the line lean only, the "
                         "high-line lift), pooled and per position; and the this-week primary's sets scored on it. "
                         "A proxy: the point-in-time next-week rows are no longer on disk.",
    "curves": "Curve points: each of the four values moved alone over its grid in every season (2021-26), the other "
              "three at today's and at the 2021-25 choice. Diagnostics, never adopted.",
    "flat_weight": "Diagnostic, registered after the first score showed the search choosing no dead zone and a short "
                   "span (most so on the next-week proxy): is the gain about the line at all? A flat weight w in "
                   "{0.1, 0.2, 0.3, 0.4, 0.5} toward the Base model on every row with a line, whatever the line (the "
                   "QB-change lean unchanged), against today's set and against the horizon's 2021-25 choice. Never "
                   "adopted.",
    "qb_lean_weight": "Flag only: the QB-change lean's weight (QB_LEAN_W = LEAN_MAX today) over {0, 0.25, 0.5, "
                      "0.75, 1} at WR and TE with the line lean at today's set, pooled and on QB-change rows, and "
                      "its nested choice. Not changed in this stage.",
}


def register():
    reg = P.Registry(REG)
    if reg.entry(IDEA, "nested_pooled") is None:
        reg.register(IDEA, "nested_pooled", SPEC, primary=True)
    for v, spec in SECONDARY.items():
        if reg.entry(IDEA, v) is None:
            reg.register(IDEA, v, spec, primary=False)
    print(P.registry_table(REG))


# ------------------------------------------------------------------------------------------------------ frames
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
    raw, rawl, g = np.full(M.n, np.nan), np.full(M.n, np.nan), np.zeros(M.n)
    for s, w in sorted(set(zip(M.season[ok].tolist(), M.week[ok].tolist()))):
        wk = ok & (M.season == s) & (M.week == w)
        if pos == "WR":         # the level table (LEVEL_SHIFT_POS) sits on this week's recipes
            rec = TB.recipes(I, s, w)["this_week"]
            sr, su = rec["ranked"], rec["unranked"]
        else:
            sr, su = {"shift": TB.shift_const(I, "R3", s, w)[0]}, {"shift": TB.shift_const(I, alt, s, w)[0]}
        cl = TB.shift_const(I, later, s, w)[0]
        if pos in BM.HI_LINE_POS:
            g[wk] = TB.hi_line_g(I, s, w)["g"]
        for i in np.where(wk)[0]:
            spec, u = (sr, r3[i]) if ranked[i] else (su, a[i])
            raw[i] = max(float(u) + BM.spec_shift(spec, float(u), pos), 0.0)
            rawl[i] = max(float(lt[i]) + cl, 0.0)
        print(pos, s, w, int(wk.sum()), flush=True)
    rows = TR.row_dicts(M)
    ret = not (pos in BM.RANK_RET_POS)
    ix = np.where(ok)[0]
    qb = np.array([pos in BM.QB_LEAN_POS and bool(BM.qb_change(rows[i])) for i in ix])
    trig = np.ones(len(ix))
    ref = np.empty(len(ix))                      # the code path's own number: the control must reproduce it
    retw = np.zeros(len(ix))
    for j, i in enumerate(ix):
        iv = None if np.isnan(imp[i]) else float(imp[i])
        w_ = BM.lean_weight_for(iv, pos, rows[i], ret=ret)
        retw[j] = BM.ret_lean_weight(rows[i], pos) if ret else 0.0
        m = BM.lean(float(raw[i]), None, float(champ[i]), None, w_)[0]
        f, _ = BM.trigger_recent(rows[i], pos)
        if f is not None:
            trig[j] = f
        m = BM.apply_trigger(m, None, f)[0]
        gh = BM.hi_line_lift({"hi_line": {"g": float(g[i])}}, pos, iv)
        ref[j] = max(m * (1.0 + gh), 0.0) if gh else m
    assert not retw.any(), "a return lean fired: the frame does not model it"
    Path(out).mkdir(parents=True, exist_ok=True)
    np.savez(Path(out) / f"lean_{pos}.npz", y=M.y[ix], season=M.season[ix], week=M.week[ix], team=M.team[ix],
             pid=M.pid[ix], raw=raw[ix], raw_later=rawl[ix], champ=champ[ix], implied=imp[ix], qb=qb, trig=trig,
             g=g[ix], ranked=ranked[ix], ref=ref)
    print(pos, "rows", len(ix), "ranked", int(ranked[ix].sum()), "qb", int(qb.sum()), "triggered", int((trig != 1).sum()),
          "MAE served", round(float(np.abs(ref - M.y[ix]).mean()), 4))


# ------------------------------------------------------------------------------------------------------ serving
def weight(F, st, qbw=QB_W, qb=True):
    c, d, sp, mx = st
    t = np.clip((np.abs(F["implied"] - c) - d) / sp, 0.0, 1.0)
    w = np.where(np.isnan(F["implied"]), 0.0, mx * t)
    return np.where(F["qb"], np.maximum(w, qbw), w) if qb else w


def served(F, st, kind="this", qbw=QB_W):
    this = kind == "this"
    w = weight(F, st, qbw, qb=this)
    raw = F["raw"] if this else F["raw_later"]
    m = np.where(w > 0, np.maximum((1.0 - w) * raw + w * F["champ"], 0.0), raw)
    if this:
        m = np.where(F["trig"] != 1.0, np.maximum(m * F["trig"], 0.0), m)
    hi = (F["implied"] >= BM.HI_LINE_IMPLIED) & (F["g"] != 0)
    gg = np.clip(F["g"], -BM.HI_LINE_CLIP, BM.HI_LINE_CLIP)
    return np.where(hi, np.maximum(m * (1.0 + gg), 0.0), m)


def compare(y, a, b, season, clus, mask=None):
    """+ = b better. Seasons at equal weight, paired, SE clustered (research_ranks_back.compare's arithmetic)."""
    ok = np.ones(len(y), bool) if mask is None else mask
    per = {}
    for s in SEASONS:
        k = ok & (season == s)
        n = int(k.sum())
        if n < 20:
            continue
        ea, eb = np.abs(a[k] - y[k]), np.abs(b[k] - y[k])
        d = ea - eb
        u, inv = np.unique(clus[k], return_inverse=True)
        sums = np.bincount(inv, weights=d - d.mean())
        se = math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
        g = float(d.mean())
        per[s] = {"gain": g, "se": se, "mae_a": float(ea.mean()), "mae_b": float(eb.mean()), "n": n, "pct": g / float(ea.mean()),
                  "z": (g / se) if se else (0.0 if g == 0 else None)}
    if not per:
        return None
    ws = 1.0 / len(per)
    gain = sum(ws * v["gain"] for v in per.values())
    se = math.sqrt(sum((ws * v["se"]) ** 2 for v in per.values()))
    mae = sum(ws * v["mae_a"] for v in per.values())
    return {"pct": gain / mae, "gain": gain, "se": se, "pct_se": se / mae, "mae_a": mae,
            "z": (gain / se) if se else (0.0 if gain == 0 else None), "per": per, "n": sum(v["n"] for v in per.values())}


def cell(c):
    return "n/a" if c is None else f"{100 * c['pct']:+.3f}% (z {c['z'] if c['z'] is not None else 0:+.1f})"


def seas(c, ss=SEASONS):
    return " ".join(f"{100 * c['per'][s]['pct']:+.2f}" if s in c["per"] else "n/a" for s in ss)


def fmt(st):
    return f"{st[0]:g} / {st[1]:g} / {st[2]:g} / {st[3]:g}" if st[3] > 0 else "no lean (MAX 0)"


def stack(Fs, key):
    return np.concatenate([F[key] for F in Fs])


class View:
    """One scoring frame: a list of position frames (one, or all three) and a horizon."""

    def __init__(self, Fs, kind):
        self.Fs, self.kind = Fs, kind
        self.y, self.season = stack(Fs, "y"), stack(Fs, "season")
        self.cl = np.concatenate([np.array([f"{s}-{w}-{t}" for s, w, t in zip(F["season"], F["week"], F["team"])]) for F in Fs])
        self._num = {}
        self.err = np.array([[np.abs(self.num(st) - self.y)[self.season == s].sum() for s in SEASONS] for st in SETS])

    def num(self, st, qbw=QB_W):
        k = (st, qbw)
        if k not in self._num:
            self._num[k] = np.concatenate([served(F, st, self.kind, qbw) for F in self.Fs])
        return self._num[k]

    def w(self, st):
        return np.concatenate([weight(F, st, qb=self.kind == "this") for F in self.Fs])

    def pick(self, before):
        """The set with the lowest summed absolute error on the seasons before `before` (ties: today's, grid order)."""
        tot = self.err[:, [i for i, s in enumerate(SEASONS) if s < before]].sum(axis=1)
        best = float(tot.min())
        ti = SETS.index(TODAY)
        return TODAY if tot[ti] <= best + 1e-9 else SETS[int(np.argmin(tot))]

    def nested(self):
        picks = {s: self.pick(s) for s in TEST}
        out = self.num(TODAY).copy()
        for s, st in picks.items():
            k = self.season == s
            out[k] = self.num(st)[k]
        return picks, out

    def cmp(self, b, mask=None):
        return compare(self.y, self.num(TODAY), b, self.season, self.cl, mask)


def pick_right(F, before, after, pool, close=None, season=None):
    """(pairs, hit before, hit after, z by week): pairs of each week's top `pool` by the BEFORE number."""
    import pairwise as PW
    sw = F["season"] * 100 + F["week"]
    d, tot = [], [0, 0.0, 0.0]
    for k in np.unique(sw):
        if season is not None and k // 100 != season:
            continue
        ix = np.where(sw == k)[0]
        ix = ix[np.lexsort((F["pid"][ix], -before[ix]))][:pool]
        ix = ix[np.argsort(F["pid"][ix], kind="stable")]
        hb = ha = n = 0.0
        for i in range(len(ix)):
            for j in range(i + 1, len(ix)):
                a, b = ix[i], ix[j]
                if close is not None and abs(before[a] - before[b]) > close:
                    continue
                x = PW.hit(before[a], before[b], F["y"][a], F["y"][b])
                z = PW.hit(after[a], after[b], F["y"][a], F["y"][b])
                n += 1
                hb += 0.5 if x is None else x
                ha += 0.5 if z is None else z
        tot[0] += n; tot[1] += hb; tot[2] += ha
        d.append(ha - hb)
    d = np.array(d)
    se = math.sqrt(float((d ** 2).sum()))
    return int(tot[0]), tot[1] / max(tot[0], 1), tot[2] / max(tot[0], 1), (float(d.sum()) / se if se else 0.0)


def pr_cells(F, before, after, season=None):
    out = []
    for pool, close in ((24, None), (36, None), (36, 3.0)):
        n, hb, ha, z = pick_right(F, before, after, pool, close, season)
        out.append(f"{100 * hb:.2f}% → {100 * ha:.2f}% (z {z:+.1f}, {n})")
    return out


def svg(curves, path):
    """MAE % against today's set as MAX moves (others at today's): RB, WR, TE and all three; whiskers on 'all'."""
    W, H, L, R, T, B = 640, 340, 60, 96, 48, 44
    xs = list(GRID["max"])
    vals = [v for c in curves.values() for v, _ in c]
    se_all = [s for _, s in curves["All"]]
    lo = min(min(vals), min(v - s for (v, _), s in zip(curves["All"], se_all)))
    hi = max(max(vals), max(v + s for (v, _), s in zip(curves["All"], se_all)))
    pad = 0.08 * (hi - lo or 1)
    lo, hi = min(lo - pad, 0), max(hi + pad, 0)
    X = lambda a: L + (W - L - R) * a / max(xs)  # noqa: E731
    Y = lambda v: T + (H - T - B) * (hi - v) / (hi - lo)  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="system-ui,sans-serif" font-size="12">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="{L}" y="20" font-size="14" fill="#191919">Line lean: served error as LEAN_MAX moves (this week)</text>',
         f'<text x="{L}" y="36" fill="#666666">% of MAE against today\'s 0.5, + = better; whiskers ±1 SE on All; 2021-26</text>']
    rng = hi - lo
    step = 0.02 if rng < 0.15 else 0.05 if rng < 0.5 else 0.1 if rng < 1 else 0.25
    v = math.ceil(lo / step) * step
    while v <= hi + 1e-9:
        zero = abs(v) < 1e-9
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{"#666666" if zero else "#e6e6e6"}" stroke-width="1"/>')
        o.append(f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" fill="#666666">{v:+.2f}%</text>')
        v += step
    for a in xs:
        o.append(f'<text x="{X(a):.1f}" y="{H - B + 16}" text-anchor="middle" fill="#666666">{a:g}{" (today)" if a == TODAY[3] else ""}</text>')
    o.append(f'<text x="{(L + W - R) / 2:.0f}" y="{H - 8}" text-anchor="middle" fill="#666666">LEAN_MAX (0 = no lean)</text>')
    ends = []
    for name, col, wd in (("RB", "#257de0", 2), ("WR", "#f47230", 2), ("TE", "#00b894", 2), ("All", "#191919", 2.5)):
        c = curves[name]
        if name == "All":
            for a, (v, s) in zip(xs, c):
                o.append(f'<line x1="{X(a):.1f}" x2="{X(a):.1f}" y1="{Y(v - s):.1f}" y2="{Y(v + s):.1f}" stroke="{col}" stroke-width="1" opacity="0.5"/>')
        pts = " ".join(f"{X(a):.1f},{Y(v):.1f}" for a, (v, _) in zip(xs, c))
        o.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{wd}"/>')
        for a, (v, _) in zip(xs, c):
            o.append(f'<circle cx="{X(a):.1f}" cy="{Y(v):.1f}" r="4" fill="{col}" stroke="#ffffff" stroke-width="2"/>')
        ends.append([Y(c[-1][0]), name, col])
    ends.sort()
    for i in range(1, len(ends)):                       # end labels kept 14px apart
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 14)
    for yy, name, col in ends:
        o.append(f'<line x1="{W - R + 8}" x2="{W - R + 22}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{col}" stroke-width="2"/>')
        o.append(f'<text x="{W - R + 28}" y="{yy + 4:.1f}" fill="#191919">{name}</text>')
    o.append("</svg>")
    Path(path).write_text("\n".join(o) + "\n")


def score(out, record, svg_path):
    reg = P.Registry(REG)
    F = {p: dict(np.load(Path(out) / f"lean_{p}.npz", allow_pickle=True)) for p in POSS}
    res = {"sets": len(SETS)}
    print(f"grid: {len(SETS)} distinct sets; today's {fmt(TODAY)}\n")
    for p in POSS:                                    # the control: today's set reproduces the code path's number
        dv = float(np.abs(served(F[p], TODAY) - F[p]["ref"]).max())
        assert dv < 1e-9, (p, dv)
        print(f"- {p}: {len(F[p]['y'])} rows; vector path against blend_model's own, max difference {dv:.1e}; "
              f"leaned by the line today {int((weight(F[p], TODAY, qb=False) > 0).sum())}, QB-change rows {int(F[p]['qb'].sum())}, "
              f"served MAE {np.abs(F[p]['ref'] - F[p]['y']).mean():.4f}")
    V = {(n, k): View(fs, k) for k in ("this", "next") for n, fs in
         (("All", [F[p] for p in POSS]), *((p, [F[p]]) for p in POSS))}
    for key, v in V.items():
        c0 = v.cmp(v.num(TODAY).copy())
        assert c0["gain"] == 0.0, key
    print("- control (today's set against itself): exactly 0 in all 8 views\n")
    tosub = lambda x: None if x is None else {"gain": x["gain"], "se": x["se"], "z": x["z"], "n": x["n"]}  # noqa: E731
    path = lambda v: v["path"] or ("none: " + "; ".join(v["reasons"] or v["small_win"] or [str(v.get("registry"))]))  # noqa: E731

    def nested_block(name, kind, variant, primary=False):
        v = V[(name, kind)]
        picks, num = v.nested()
        moved = np.zeros(len(v.y), bool)
        for s, st in picks.items():
            moved |= (v.season == s) & (np.abs(v.w(st) - v.w(TODAY)) > 1e-12)
        c, t = v.cmp(num), v.cmp(num, moved) if moved.any() else None
        e = reg.entry(IDEA, variant)
        vd = P.verdict(c["per"], subset=tosub(t), sound=SOUND, registry_entry=e)
        r = {"picks": {s: list(st) for s, st in picks.items()}, "pooled": {k: c[k] for k in ("pct", "z", "n")},
             "seasons": {s: (d["pct"], d["z"]) for s, d in c["per"].items()}, "moved": tosub(t),
             "path": vd["path"], "adopt": vd["adopt"], "wins_or_ties": vd["wins_or_ties"]}
        print(f"| {name} | {kind} | " + " · ".join(f"{s}: {fmt(st)}" for s, st in picks.items()) + f" | {cell(c)} | {seas(c)} | "
              f"{100 * c['per'][2026]['pct']:+.3f}% (z {c['per'][2026]['z'] or 0:+.1f}) | {cell(t)} (n {t['n'] if t else 0}) | {path(vd)} |")
        return r, picks, num

    hdr = ("| Rows | Horizon | Set chosen for each test season (CENTRE / DEAD / SPAN / MAX) | Nested vs today | 2021 .. 2026 % | 2026 | Moved rows | Path |\n"
           "|---|---|---|---|---|---|---|---|")
    print("### Nested choice, this week\n\n" + hdr)
    res["nested_pooled"], picks_all, num_all = nested_block("All", "this", "nested_pooled")
    res["nested_per_pos"] = {}
    per_num = {}
    for p in POSS:
        res["nested_per_pos"][p], _, per_num[p] = nested_block(p, "this", "nested_per_pos")
    print("\n### The pooled choice scored on each position (this week)\n\n| Position | Nested pooled set vs today | 2021 .. 2026 % | 2026 |\n|---|---|---|---|")
    res["pooled_on_pos"] = {}
    for p in POSS:
        v = V[(p, "this")]
        num = v.num(TODAY).copy()
        for s, st in picks_all.items():
            k = v.season == s
            num[k] = v.num(st)[k]
        c = v.cmp(num)
        res["pooled_on_pos"][p] = {"pct": c["pct"], "z": c["z"], "y2026": (c["per"][2026]["pct"], c["per"][2026]["z"])}
        per_num[p + "|pooled"] = num
        print(f"| {p} | {cell(c)} | {seas(c)} | {100 * c['per'][2026]['pct']:+.3f}% (z {c['per'][2026]['z'] or 0:+.1f}) |")
    print("\n### Nested choice, next week (proxy)\n\n" + hdr)
    res["nested_next_proxy"] = {}
    for n in ("All",) + POSS:
        res["nested_next_proxy"][n], _, _ = nested_block(n, "next", "nested_next_proxy")
    v = V[("All", "next")]
    num = v.num(TODAY).copy()
    for s, st in picks_all.items():
        k = v.season == s
        num[k] = v.num(st)[k]
    c = v.cmp(num)
    res["this_picks_on_next"] = {"pct": c["pct"], "z": c["z"]}
    print(f"\nThis week's pooled choices scored on the next-week proxy: {cell(c)}, seasons {seas(c)}.")

    # the lean against none, the values going forward, the in-sample best
    print("\n### Fixed sets in every season (2021-26; the best is in-sample, so optimistic)\n\n"
          "| Rows | Horizon | No lean vs today | Chosen on 2021-25 | it vs today, 2026 alone | Chosen on 2021-26 | it vs today, in-sample | Sets within 1 SE of the best | Today's rank of " + str(len(SETS)) + " |\n|---|---|---|---|---|---|---|---|---|")
    res["fixed"] = {}
    for key, v in V.items():
        p25, p26 = v.pick(2026), v.pick(2027)
        tot = v.err.sum(axis=1)
        order = np.argsort(tot, kind="stable")
        rank = int(np.where(order == SETS.index(TODAY))[0][0]) + 1
        best = SETS[int(order[0])]
        cb = v.cmp(v.num(best))
        near = sum(1 for st in SETS if (lambda x: x["se"] == 0 or x["gain"] / x["se"] > -1)(compare(v.y, v.num(best), v.num(st), v.season, v.cl)))
        c25, c26, coff = v.cmp(v.num(p25)), v.cmp(v.num(p26)), v.cmp(v.num(OFF))
        y26 = c25["per"][2026]
        res["fixed"]["|".join(key)] = {"off": (coff["pct"], coff["z"]), "pick25": list(p25), "pick25_2026": (y26["pct"], y26["z"]),
                                        "pick26": list(p26), "pick26_insample": (c26["pct"], c26["z"]), "best": list(best),
                                        "best_insample": (cb["pct"], cb["z"]), "within_1se": near, "today_rank": rank}
        print(f"| {key[0]} | {key[1]} | {cell(coff)} | {fmt(p25)} | {100 * y26['pct']:+.3f}% (z {y26['z'] or 0:+.1f}) | {fmt(p26)} | {cell(c26)} | {near} | {rank} |")

    # curves
    res["curves"] = {}
    curves_svg = {}
    for kind in ("this", "next"):
        for base_name, base in (("today's", TODAY), ("the 2021-25 pooled choice", V[("All", kind)].pick(2026))):
            if base_name != "today's" and (base == TODAY or base[3] == 0):
                print(f"\n(Curves at the 2021-25 pooled choice, {kind}: the choice is {fmt(base)}, so they are "
                      f"{'the same as above' if base == TODAY else 'flat for CENTRE, DEAD and SPAN'}.)")
                continue
            for pi, pn in enumerate(NAMES):
                print(f"\n### Curve: {pn.upper()} moved alone, the others at {base_name} ({fmt(base)}), {kind} week{' (proxy)' if kind == 'next' else ''}\n\n"
                      f"| {pn.upper()} | RB | WR | TE | All |\n|---|---|---|---|---|")
                for val in GRID[pn]:
                    st = tuple(val if i == pi else b for i, b in enumerate(base))
                    if st[3] == 0:
                        st = OFF
                    cs = {n: V[(n, kind)].cmp(V[(n, kind)].num(st)) for n in POSS + ("All",)}
                    res["curves"][f"{kind}|{base_name}|{pn}|{val:g}"] = {n: (c["pct"], c["z"], c["pct_se"]) for n, c in cs.items()}
                    if kind == "this" and base == TODAY and pn == "max":
                        for n, c in cs.items():
                            curves_svg.setdefault(n, []).append((100 * c["pct"], 100 * c["pct_se"]))
                    mark = " (today)" if st == TODAY else ""
                    print(f"| {val:g}{mark} | " + " | ".join(cell(cs[n]) for n in POSS + ("All",)) + " |")
    if svg_path:
        svg(curves_svg, svg_path)

    # pick-right
    print("\n### Pick-right (scripts/pairwise.py; pairs of each week's top N by today's number; z clustered by week)\n\n"
          "| Position | Candidate | Top-24 pairs | Top-36 pairs | Top-36 close calls (within 3) | 2026: top 24 | 2026: top 36 | 2026: close |\n|---|---|---|---|---|---|---|---|")
    res["pick_right"] = {}
    for p in POSS:
        v = V[(p, "this")]
        before = v.num(TODAY)
        for name, after in (("nested pooled", per_num[p + "|pooled"]), ("nested per position", per_num[p]), ("no lean", v.num(OFF))):
            cells = pr_cells(F[p], before, after) + pr_cells(F[p], before, after, 2026)
            res["pick_right"][f"{p}|{name}"] = cells
            print(f"| {p} | {name} | " + " | ".join(cells) + " |")

    # a flat weight, whatever the line (diagnostic)
    print("\n### Flat weight toward the Base model on every row with a line (diagnostic)\n\n| Horizon | Candidate | RB | WR | TE | All | All: vs the horizon's 2021-25 choice |\n|---|---|---|---|---|---|---|")
    res["flat"] = {}
    for kind in ("this", "next"):
        p25 = V[("All", kind)].pick(2026)
        rowsf = [(f"flat {f:g}", (22.0, -1e9, 1.0, f)) for f in FLAT] + [("2021-25 choice " + fmt(p25), p25)]
        for name, st in rowsf:
            cs = {n: V[(n, kind)].cmp(V[(n, kind)].num(st)) for n in POSS + ("All",)}
            va = V[("All", kind)]
            cv = compare(va.y, va.num(p25), va.num(st), va.season, va.cl)
            res["flat"][f"{kind}|{name}"] = {**{n: (c["pct"], c["z"]) for n, c in cs.items()}, "vs_choice": (cv["pct"], cv["z"])}
            print(f"| {kind} | {name} | " + " | ".join(cell(cs[n]) for n in POSS + ("All",)) + f" | {cell(cv)} |")

    # the QB-change lean's weight (flag only)
    print("\n### QB-change lean weight (WR, TE; line lean at today's set; flag only)\n\n| Position | QB weight | All rows vs 0.5 | QB-change rows | 2026 QB-change rows | Nested choice by season |\n|---|---|---|---|---|---|")
    res["qb"] = {}
    for p in ("WR", "TE"):
        v = V[(p, "this")]
        qb = F[p]["qb"]
        errs = {q: np.abs(v.num(TODAY, q) - v.y) for q in QB_GRID}
        nest = {s: min(QB_GRID, key=lambda q: (round(float(errs[q][v.season < s].sum()), 9), abs(q - QB_W))) for s in TEST}
        for q in QB_GRID:
            c, t = v.cmp(v.num(TODAY, q)), v.cmp(v.num(TODAY, q), qb)
            t26 = t["per"].get(2026) if t else None
            res["qb"][f"{p}|{q:g}"] = {"pooled": (c["pct"], c["z"]), "qb_rows": (t["pct"], t["z"], t["n"]) if t else None}
            print(f"| {p} | {q:g}{' (today)' if q == QB_W else ''} | {cell(c)} | {cell(t)} (n {t['n'] if t else 0}) | "
                  + (f"{100 * t26['pct']:+.2f}% (z {t26['z'] or 0:+.1f}, n {t26['n']})" if t26 else "n/a")
                  + f" | {' '.join(f'{s}: {nest[s]:g}' for s in TEST) if q == QB_GRID[0] else ''} |")
        num = v.num(TODAY).copy()
        for s, q in nest.items():
            k = v.season == s
            num[k] = v.num(TODAY, q)[k]
        c, t = v.cmp(num), v.cmp(num, qb)
        res["qb"][p + "|nested"] = {"picks": nest, "pooled": (c["pct"], c["z"]), "qb_rows": (t["pct"], t["z"])}
        print(f"| {p} | nested | {cell(c)} | {cell(t)} | | |")
    (Path(out) / "score.json").write_text(json.dumps(res, indent=1, default=str))
    if record:
        for var in ("nested_pooled", "nested_per_pos", "nested_next_proxy"):
            reg.record(IDEA, var, res[var])
        reg.record(IDEA, "curves", res["curves"])
        reg.record(IDEA, "qb_lean_weight", res["qb"])
        reg.record(IDEA, "flat_weight", res["flat"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "register":
        register()
    elif a[0] == "frame":
        frame(a[1], a[2], a[3], a[4])
    elif a[0] == "score":
        score(a[1], "--record" in a, next((x for x in a[2:] if x.endswith(".svg")), None))
