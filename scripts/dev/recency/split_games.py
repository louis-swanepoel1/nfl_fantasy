"""Rule 1's share split as a function of the player's games this season (owner, 23 Dec 2026: "It must be derived
from data. I think the test groups are too massive"). reports/derivation_protocol.md, reports/research_share_games.md.

    RECENCY_OUT=<scratch> python3 scripts/dev/recency/split_games.py reg            # register (before any score)
    RECENCY_OUT=<scratch> python3 scripts/dev/recency/split_games.py share          # next-game share error
    RECENCY_OUT=<scratch> python3 scripts/dev/recency/split_games.py points i n     # Base refits, chunk i of n
    RECENCY_OUT=<scratch> python3 scripts/dev/recency/split_games.py ptable         # points and pick-right tables
    RECENCY_OUT=<scratch> python3 scripts/dev/recency/split_games.py confirm <json> # the derived forms, refitted

Offline, numpy; needs roles.json.gz (dump_roles.py) in RECENCY_OUT. Not read by any build.

Share = (1 - s(n)) x window + s(n) x season, s the SEASON weight, n the player's healthy games this season (the
count model.role's season share is built on); n = 0: the window alone, under every form. Window: model.role's own
(4 games, 4-3-2-1, noise weights, last season's fill). Four quantities, each on its own: WR targets, TE targets,
RB targets, RB carries. Forms:
  flat s              one weight from the first game (today: WR/TE targets 0.75, RB targets and carries 0)
  gate b from m       the window alone until m games, then b (14 Dec's registered form: 0.75 from 4)
  smooth smax, k      s(n) = smax x n / (n + k)   (k 0 is flat)                               PRIMARY, nested
  cells s1, s2, s3    games 1-3 / 4-7 / 8+ each with its own weight, each derived on its own
Three readings per form (the protocol's section 1): the nested walk-forward pick (season y takes the value best
on the seasons before it; the 2021-25 pick is 2026's), the pooled optimum with a bootstrap interval (team-games
resampled inside each season), the plateau centre (median of the grid values within 1 SE of the best).
"""
from __future__ import annotations

import json
import sys

import numpy as np

import rec_common as RC

sys.path.insert(0, str(RC.ROOT / "scripts"))
import pairwise  # noqa: E402
import protocol as P  # noqa: E402

T = list(range(2021, 2027))
QS = (("WR", "t"), ("TE", "t"), ("RB", "t"), ("RB", "c"))
QN = {("WR", "t"): "WR targets", ("TE", "t"): "TE targets", ("RB", "t"): "RB targets", ("RB", "c"): "RB carries"}
TODAY = {("WR", "t"): 0.75, ("TE", "t"): 0.75, ("RB", "t"): 0.0, ("RB", "c"): 0.0}
BANDS = (("games 1-3", 1, 3), ("games 4-7", 4, 7), ("games 8+", 8, 99))
FINE = ((1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 7), (8, 9), (10, 11), (12, 99))
FLAT = tuple(round(0.05 * i, 2) for i in range(21))
SMAX = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.9, 1.0)
KS = (0, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24, 32)
GATE_B = tuple(round(0.05 * i, 2) for i in range(1, 21))       # refined to half the first grid's step (protocol 3)
GATE_M = (2, 3, 4, 5, 6, 7, 8, 10)
# The smooth form's best smax sat on its bound (1) and the game-count curve showed a step, so the family is extended
# (registered before its scores, `reg2`): s(n) = smax x n^p / (n^p + k^p); p 1 is the smooth form, a large p a gate at k.
HILL = ((0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.9, 1.0), (1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 8, 12, 16, 24), (1, 2, 3, 4, 6, 10, 20))
PGRID = (0.0, 0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 1.0)        # points: each cell is a Base refit
PSMAX, PK = (0.5, 0.75, 1.0), (0.5, 1, 2, 4, 8)
TOPK = {"RB": 24, "WR": 36, "TE": 12}
REG = RC.ROOT / "reports" / "registry" / "share_games_20261223.jsonl"
BOOT = 300


def sw(desc, n, today):
    """The season weight s(n) of a form, vectorised over games played n (>= 1)."""
    n = np.asarray(n, float)
    k = desc[0]
    if k == "today":
        return np.broadcast_to(np.asarray(today, float), n.shape).copy()
    if k == "flat":
        return np.full(n.shape, float(desc[1]))
    if k == "gate":
        return np.where(n >= desc[2], float(desc[1]), 0.0)
    if k == "smooth":
        return desc[1] * n / np.maximum(n + desc[2], 1e-9)
    if k == "hill":
        return desc[1] / (1.0 + (desc[2] / n) ** desc[3])
    out = np.broadcast_to(np.asarray(today, float), n.shape).copy()
    if k == "cells":
        for (_, lo, hi), s in zip(BANDS, desc[1:]):
            out[(n >= lo) & (n <= hi)] = s
    elif k == "band":
        _, lo, hi = BANDS[desc[1]]
        out[(n >= lo) & (n <= hi)] = desc[2]
    else:
        raise ValueError(desc)
    return out


def nm(desc):
    k = desc[0]
    if k == "flat":
        return f"flat {desc[1]:g}"
    if k == "gate":
        return f"gate {desc[1]:g} from {desc[2]}"
    if k == "smooth":
        return f"smooth {desc[1]:g} k {desc[2]:g}"
    if k == "hill":
        return f"hill {desc[1]:g} k {desc[2]:g} p {desc[3]:g}"
    if k == "cells":
        return "cells " + "/".join(f"{x:g}" for x in desc[1:])
    return f"{BANDS[desc[1]][0]} at {desc[2]:g}"


def register():
    reg = P.Registry(REG)
    for level, obj in (("share", "MAE of the next healthy game's share"),
                       ("points", "Base model MAE on league points, rolling origin 2021-26, vol recomputed, refitted")):
        for q in QS:
            idea = f"{level} {QN[q]}"
            g = (f"smax {SMAX} x k {KS}" if level == "share" else f"smax {PSMAX} x k {PK} and flat {PGRID}")
            reg.register(idea, "smooth nested", f"{obj}; s(n) = smax n/(n+k), n = healthy games this season; {g}; "
                         f"picked on earlier seasons, scored 2022-26; sound path: pooled, 2026, games 1-3 z >= -1; "
                         f"today flat {TODAY[q]:g}", primary=True)
            reg.register(idea, "flat nested", f"{obj}; one weight; grid {FLAT if level == 'share' else PGRID}", primary=False)
            reg.register(idea, "gate 0.75 from 4", f"{obj}; the window alone until 4 games, then 0.75 (14 Dec form)",
                         primary=False)
            reg.register(idea, "cells nested", f"{obj}; games 1-3 / 4-7 / 8+ each its own flat weight, nested; a cell "
                         "keeps its own value only if its optimum is 2+ SE from the all-rows optimum", primary=False)
            if level == "share":
                reg.register(idea, "gate nested", f"{obj}; b {GATE_B} from m {GATE_M}", primary=False)
                reg.register(idea, "by game count", f"{obj}; flat optimum inside each of {FINE} (a curve, diagnostic)",
                             primary=False)
            reg.register(idea, "derived form", f"{obj}; the form the report proposes, scored as a fixed form "
                         "(a diagnostic: chosen after the tables)", primary=False)
    print(f"registered: {REG}")


def register2():
    """The extension, registered after the first share tables and before any Hill or refined-gate score."""
    reg = P.Registry(REG)
    for q in QS:
        idea = f"share {QN[q]} hill"
        reg.register(idea, "hill nested", "MAE of the next healthy game's share; s(n) = smax n^p/(n^p + k^p); "
                     f"smax, k, p in {HILL}; picked on earlier seasons, scored 2022-26; sound path: pooled, 2026 and "
                     "each games band z >= -1. Decision rule, fixed now: if the pick for 2026 has p >= 6 (a step), the "
                     "derived form is the gate at the refined grid's nested (b, m); otherwise the Hill at its pick. "
                     "Points and pick-right then confirm the derived form by a Base refit (not harmful: z >= -1).",
                     primary=True)
        reg.register(idea, "gate nested, refined", f"same objective; b {GATE_B} from m {GATE_M}", primary=False)
    print(f"registered: {REG}")


def register3():
    """Positions pooled (protocol 2: a cell keeps its own value only if it differs), registered before its scores."""
    reg = P.Registry(REG)
    idea = "share all targets (WR+TE+RB) gate"
    reg.register(idea, "gate nested, pooled", "MAE of the next healthy game's target share, WR, TE and RB rows pooled, "
                 f"against today's (0.75 / 0.75 / 0); b {GATE_B} from m {GATE_M}; nested, scored 2022-26. Decision rule, "
                 "fixed now: a position keeps its own (b, m) only if its pooled optimum is 2+ SE (bootstrap) from the "
                 "all-positions optimum on b or on m; otherwise the pooled nested pick for 2026 is the derived target "
                 "form at all three. RB carries are their own quantity. Sound path: pooled, 2026 and each games band "
                 "z >= -1 at each position, the form scored fixed; then a Base refit (points, pick-right) not harmful.",
                 primary=True)
    reg.register(idea, "hill nested, pooled", f"same rows; smax, k, p in {HILL}", primary=False)
    print(f"registered: {REG}")


def register4():
    """Points: the gate's grid (the share level's derived form), registered before its refits are scored."""
    reg = P.Registry(REG)
    for q in QS:
        reg.register(f"points {QN[q]}", "gate nested, cross grid", "Base MAE; gate b from m on a cross through the share "
                     f"level's pick: {PGATE['T' if q[1] == 't' else 'C']}; nested; a diagnostic (the registered primary "
                     "on points stays the smooth grid). The derived form itself is judged on points by one refit: not "
                     "harmful is pooled, 2026 and games 1-3 z >= -1, with pick-right reported.", primary=False)
    print(f"registered: {REG}")


# ---- statistics ----

class Frame:
    """Rows of one quantity: season, integer team-game cluster, and helpers for paired clustered comparisons."""

    def __init__(self, season, cl):
        self.season = np.asarray(season)
        _, self.cl = np.unique(np.asarray(cl), return_inverse=True)
        self.rng = np.random.default_rng(20261223)

    def _cm(self, d, cl):
        _, inv = np.unique(cl, return_inverse=True)
        G = inv.max() + 1
        s = np.bincount(inv, weights=d, minlength=G) - d.mean() * np.bincount(inv, minlength=G)
        return float(d.mean()), float(np.sqrt(G / max(G - 1, 1) * np.sum(s ** 2)) / len(d))

    def compare(self, ea, eb, mask=None, seasons=T):
        """Gain of b over a (+ = b better), paired, clustered by team-game, seasons pooled equally."""
        mask = np.ones(len(ea), bool) if mask is None else mask
        per = {}
        for s in seasons:
            k = mask & (self.season == s)
            if k.any():
                g, se = self._cm(ea[k] - eb[k], self.cl[k])
                per[s] = (g, se, float(ea[k].mean()), int(k.sum()))
        if not per:
            return None
        n = len(per)
        gain = sum(v[0] for v in per.values()) / n
        se = float(np.sqrt(sum(v[1] ** 2 for v in per.values())) / n)
        mae = sum(v[2] for v in per.values()) / n
        z = lambda v: v[0] / v[1] if v[1] else 0.0      # noqa: E731
        return {"n": sum(v[3] for v in per.values()), "pct": gain / mae, "z": gain / se if se else 0.0, "mae": mae,
                "won": sum(1 for v in per.values() if v[0] >= 0 or z(v) >= -1), "of": n,
                "s26": per[2026][0] / per[2026][2] if 2026 in per else None,
                "z26": z(per[2026]) if 2026 in per else None,
                "seasons": {s: v[0] / v[2] for s, v in per.items()}}

    def score(self, e, mask, seasons):
        return float(np.mean([e[mask & (self.season == y)].mean() for y in seasons if (mask & (self.season == y)).any()]))

    def nested(self, E, cands, mask):
        """(errors under the walk-forward pick, 2022-26; picks by season; the 2021-25 pick is 2026's)."""
        out = np.full(len(self.season), np.nan)
        picks = {}
        for s in T[1:]:
            best = min(cands, key=lambda c: round(self.score(E[c], mask, [y for y in T if y < s]), 12))
            picks[s] = best
            k = mask & (self.season == s)
            out[k] = E[best][k]
        return out, picks

    def optimum(self, E, cands, mask):
        return min(cands, key=lambda c: round(self.score(E[c], mask, T), 12))

    def boot(self, E, cands, mask, reps=BOOT):
        """Bootstrap argmins: team-games resampled inside each season, seasons pooled equally."""
        M = np.array([E[c] for c in cands])
        tot = np.zeros((reps, len(cands)))
        ns = 0
        for s in T:
            k = mask & (self.season == s)
            if not k.any():
                continue
            ns += 1
            _, inv = np.unique(self.cl[k], return_inverse=True)
            G = inv.max() + 1
            sums = np.zeros((len(cands), G))
            for j in range(len(cands)):
                sums[j] = np.bincount(inv, weights=M[j][k], minlength=G)
            cnt = np.bincount(inv, minlength=G).astype(float)
            draw = self.rng.integers(0, G, size=(reps, G))
            wt = np.zeros((reps, G))
            for r in range(reps):
                wt[r] = np.bincount(draw[r], minlength=G)
            tot += (wt @ sums.T) / (wt @ cnt)[:, None]
        return [cands[j] for j in np.argmin(tot, axis=1)]

    def plateau(self, E, cands, mask):
        best = self.optimum(E, cands, mask)
        keep = []
        for c in cands:
            r = self.compare(E[best], E[c], mask)
            if c == best or r["z"] >= -1:
                keep.append(c)
        return best, keep


def ci(vals):
    v = np.sort(np.asarray(vals, float))
    return float(np.quantile(v, 0.05)), float(np.quantile(v, 0.95))


def cell(c):
    return "n/a" if c is None else f"{100 * c['pct']:+.2f}% (z {c['z']:+.1f})"


def cell26(c):
    return "n/a" if c is None or c["s26"] is None else f"{100 * c['s26']:+.2f}% (z {c['z26']:+.1f})"


def readings(F, E, cands, mask, base, value, label, res, key):
    """Print and store the three readings of a one-number grid (value(c) -> the number)."""
    e, picks = F.nested(E, cands, mask)
    r = F.compare(base, np.where(np.isnan(e), base, e), mask, T[1:])
    opt = F.optimum(E, cands, mask)
    bs = [value(c) for c in F.boot(E, cands, mask)]
    lo, hi = ci(bs)
    _, plat = F.plateau(E, cands, mask)
    pv = sorted(value(c) for c in plat)
    ro = F.compare(base, E[opt], mask)
    edge = value(opt) in (min(value(c) for c in cands), max(value(c) for c in cands))
    print(f"| {label} | {int(mask.sum())} | " + ", ".join(f"{value(c):g}" for c in picks.values())
          + f" | {cell(r)}; 26 {cell26(r)} | {value(opt):g} [{lo:g}, {hi:g}]{' (grid edge)' if edge else ''} "
          f"{cell(ro)} | {float(np.median(pv)):g} ({pv[0]:g}-{pv[-1]:g}) |")
    res[key] = {"n": int(mask.sum()), "picks": {s: value(c) for s, c in picks.items()}, "nested": r, "opt": value(opt),
                "ci": [lo, hi], "opt_gain": ro, "plateau": [pv[0], float(np.median(pv)), pv[-1]], "boot": bs}
    return e, picks, opt, bs


def analyse(label, F, mask, n, err_of, today, masks, reg=None, idea=None, grids=None, fixed=None):
    """One quantity on one objective. err_of(desc) -> row errors (None when that form was not run)."""
    g = grids or {"flat": FLAT, "smax": SMAX, "k": KS, "gate_b": GATE_B, "gate_m": GATE_M, "hill": HILL}
    res = {"n": int(mask.sum())}
    cache = {}

    def E_of(descs):
        out = {}
        for d in descs:
            if d not in cache:
                cache[d] = err_of(d)
            if cache[d] is not None:
                out[d] = cache[d]
        return out

    base = err_of(("today",))
    res["mae"] = F.score(base, mask, T)
    print(f"\n### {label}: {res['n']} rows, today {today if isinstance(today, str) else f'flat {today:g}'}, error {res['mae']:.4f}")
    def rec(v, r):
        if reg is not None and (idea, v) not in reg._res:       # a re-run never records a result twice
            reg.record(idea, v, r)

    # 1. one weight, all rows and inside each games band (the protocol's "segment before pooling")
    print("\n| Rows | n | nested picks 2022..26 | nested v today 2022-26 | pooled optimum [5%, 95%] v today | plateau centre (range) |")
    print("|---|---|---|---|---|---|")
    flat = [("flat", s) for s in g["flat"]]
    Ef = E_of(flat)
    flat = [c for c in flat if c in Ef]
    val = lambda c: c[1]            # noqa: E731
    _, _, opt_all, bs_all = readings(F, Ef, flat, mask, base, val, "all games (one weight)", res, "flat")
    rec("flat nested", {k: res["flat"][k] for k in ("picks", "opt", "ci", "plateau")} | {
        "pct": res["flat"]["nested"]["pct"], "z": res["flat"]["nested"]["z"]})
    cells_e = np.full(len(base), np.nan)
    cell_picks, cell_opt, inter = {}, [], {}
    for bi, (bn, lo, hi) in enumerate(BANDS):
        bm = mask & (n >= lo) & (n <= hi)
        cands = [("band", bi, s) for s in g["flat"]]
        Eb = E_of(cands)
        cands = [c for c in cands if c in Eb]
        if len(cands) < 3:
            print(f"| {bn} | {int(bm.sum())} | not run on this objective | | | |")
            continue
        e, picks, opt, bs = readings(F, Eb, cands, bm, base, lambda c: c[2], bn, res, bn)
        k = bm & ~np.isnan(e)
        cells_e[k] = e[k]
        cell_picks[bn] = {s: c[2] for s, c in picks.items()}
        cell_opt.append(opt[2])
        # interaction: this band's optimum against the all-rows optimum, on the bootstrap's spread
        sd = float(np.sqrt(np.var(bs) + np.var(bs_all))) or 1e-9
        inter[bn] = {"opt": opt[2], "all": opt_all[1], "sd": sd, "z": (opt[2] - opt_all[1]) / sd,
                     "thin": int(bm.sum()) < 300}
    rest = mask & np.isnan(cells_e)
    cells_e[rest] = base[rest]
    res["interaction"] = inter
    print("\nInteraction (a band keeps its own weight only if its optimum is 2+ SE from the all-rows one): "
          + ("no band grid on this objective" if not inter else "")
          + "; ".join(f"{bn} {v['opt']:g} v {v['all']:g}, z {v['z']:+.1f}{' (thin)' if v['thin'] else ''}"
                      for bn, v in inter.items()))

    # 2. the curve by game count (share objective only: flat optimum inside each count)
    if g.get("fine", True):
        row = []
        for lo, hi in FINE:
            fm = mask & (n >= lo) & (n <= hi)
            if fm.sum() < 300:
                row.append(f"{lo}{'' if lo == hi else '+' if hi > 50 else '-' + str(hi)}: thin ({int(fm.sum())})")
                continue
            o = F.optimum(Ef, flat, fm)
            lo_, hi_ = ci([c[1] for c in F.boot(Ef, flat, fm, 200)])
            row.append(f"{lo}{'' if lo == hi else '+' if hi > 50 else '-' + str(hi)}: {o[1]:g} [{lo_:g}, {hi_:g}]")
            res.setdefault("fine", {})[f"{lo}-{hi}"] = {"n": int(fm.sum()), "opt": o[1], "ci": [lo_, hi_]}
        print("Best one weight by games played [5%, 95%]: " + "; ".join(row))
        rec("by game count", res.get("fine"))

    # 3. forms, head to head (every row against today's)
    forms = {}
    forms["flat (nested)"] = (None, F.nested(Ef, flat, mask))
    gate = [("gate", b, m) for m in g["gate_m"] for b in g["gate_b"]]
    Eg = E_of(gate)
    gate = [c for c in gate if c in Eg]
    if len(gate) > 1:
        forms["gate (nested)"] = (None, F.nested(Eg, gate, mask))
    sm = [("smooth", a, k) for k in g["k"] for a in g["smax"]] + [("smooth", s, 0) for s in g.get("smooth_flat", ())]
    Es = E_of(sm)
    for s in g.get("smooth_flat_alias", ()):          # points: flat s is the smooth form at k 0
        if ("flat", s) in Ef:
            Es[("smooth", s, 0)] = Ef[("flat", s)]
            sm.append(("smooth", s, 0))
    sm = [c for c in dict.fromkeys(sm) if c in Es]
    forms["smooth (nested, PRIMARY)"] = (None, F.nested(Es, sm, mask))
    hill, Eh = [], {}
    if g.get("hill"):
        hill = [("hill", a, k, p) for p in g["hill"][2] for k in g["hill"][1] for a in g["hill"][0]]
        Eh = E_of(hill)
        forms["hill (nested, extension's primary)"] = (None, F.nested(Eh, hill, mask))
    fixed_forms = [("gate", 0.75, 4)] + list(fixed or [])
    Ex = E_of(fixed_forms)
    print("\n| Form | value for 2026 (nested picks 2022..25 before it) | 2022-26 v today | won | 2026 | "
          + " | ".join([b[0] for b in BANDS] + list(masks)) + " |")
    print("|---|---|---|---|---|" + "---|" * (len(BANDS) + len(masks)))

    def line(name, e, picks_txt, seasons=T[1:]):
        r = F.compare(base, e, mask, seasons)
        sub = [F.compare(base, e, mask & (n >= lo) & (n <= hi), seasons) for _, lo, hi in BANDS]
        sub += [F.compare(base, e, mask & m, seasons) for m in masks.values()]
        print(f"| {name} | {picks_txt} | {cell(r)} | {r['won']}/{r['of']} | {cell26(r)} | " + " | ".join(cell(x) for x in sub) + " |")
        return {"all": r, "sub": dict(zip([b[0] for b in BANDS] + list(masks), sub))}

    res["forms"] = {}
    for name, (_, (e, picks)) in forms.items():
        pt = f"**{nm(picks[2026])}** (" + ", ".join(nm(picks[s]).split(" ", 1)[1] for s in T[1:-1]) + ")"
        res["forms"][name] = line(name, np.where(np.isnan(e), base, e), pt) | {"picks": {s: nm(c) for s, c in picks.items()}}
    if len(cell_picks) == len(BANDS):
        pt = "**" + "/".join(f"{cell_picks[b[0]][2026]:g}" for b in BANDS) + "** (" + ", ".join(
            "/".join(f"{cell_picks[b[0]][s]:g}" for b in BANDS) for s in T[1:-1]) + ")"
        res["forms"]["cells (nested)"] = line("cells 1-3/4-7/8+ (nested)", cells_e, pt) | {"picks": cell_picks}
    for d in fixed_forms:
        if d in Ex:
            res["forms"][nm(d)] = line(nm(d) + " (fixed)", Ex[d], "fixed")
    # each family's other two readings: the pooled optimum with its bootstrap interval, and the plateau
    at = lambda c, x: float(sw(c, [x], 0.0)[0])      # noqa: E731
    pts = (1, 2, 3, 4, 6, 8, 12)
    for fam, cands, Ec, pn in (("smooth", sm, Es, ("smax", "k")), ("gate", gate, Eg, ("b", "m")),
                               ("hill", hill, Eh, ("smax", "k", "p"))):
        if len(cands) < 2:
            continue
        opt = F.optimum(Ec, cands, mask)
        bs = F.boot(Ec, cands, mask)
        _, plat = F.plateau(Ec, cands, mask)
        pc = [float(np.median([c[j + 1] for c in plat])) for j in range(len(pn))]
        edge = [pn[j] for j in range(len(pn)) if opt[j + 1] in (min(c[j + 1] for c in cands), max(c[j + 1] for c in cands))]
        print(f"\n{fam}: pooled optimum {nm(opt)} ({cell(F.compare(base, Ec[opt], mask))} v today, 2021-26); [5%, 95%] "
              + ", ".join(f"{pn[j]} {ci([c[j + 1] for c in bs])}" for j in range(len(pn)))
              + f"; plateau {len(plat)} of {len(cands)} cells, centre " + ", ".join(f"{pn[j]} {pc[j]:g}" for j in range(len(pn)))
              + (f"; on the grid's edge: {', '.join(edge)}" if edge else "") + ".")
        print("  season weight by games played, optimum [5%, 95%] (plateau range): " + "; ".join(
            f"{x}: {at(opt, x):.2f} [{ci([at(c, x) for c in bs])[0]:.2f}, {ci([at(c, x) for c in bs])[1]:.2f}] "
            f"({min(at(c, x) for c in plat):.2f}-{max(at(c, x) for c in plat):.2f})" for x in pts))
        res[fam] = {"opt": nm(opt), "ci": {pn[j]: ci([c[j + 1] for c in bs]) for j in range(len(pn))}, "plateau_centre": pc,
                    "optv": list(opt[1:]), "sd": [float(np.std([c[j + 1] for c in bs])) for j in range(len(pn))],
                    "plateau_n": len(plat), "edge": edge,
                    "implied": {x: [at(opt, x), *ci([at(c, x) for c in bs]), min(at(c, x) for c in plat),
                                    max(at(c, x) for c in plat)] for x in pts}}
    opt = F.optimum(Es, sm, mask)
    f = res["forms"]
    rec("smooth nested", {"picks": f["smooth (nested, PRIMARY)"]["picks"], "pct": f["smooth (nested, PRIMARY)"]["all"]["pct"],
                          "z": f["smooth (nested, PRIMARY)"]["all"]["z"], "s26": f["smooth (nested, PRIMARY)"]["all"]["s26"],
                          "z26": f["smooth (nested, PRIMARY)"]["all"]["z26"],
                          "z_games_1_3": (f["smooth (nested, PRIMARY)"]["sub"]["games 1-3"] or {}).get("z"), "opt": nm(opt)})
    if "cells (nested)" in f:
        rec("cells nested", {"picks": cell_picks, "pct": f["cells (nested)"]["all"]["pct"], "z": f["cells (nested)"]["all"]["z"],
                             "interaction": {b: v["z"] for b, v in inter.items()}})
    if "gate 0.75 from 4" in f:
        rec("gate 0.75 from 4", {"pct": f["gate 0.75 from 4"]["all"]["pct"], "z": f["gate 0.75 from 4"]["all"]["z"],
                                 "s26": f["gate 0.75 from 4"]["all"]["s26"]})
    if "gate (nested)" in f and reg is not None and (idea, "gate nested, cross grid") in reg._reg:
        a = f["gate (nested)"]["all"]
        rec("gate nested, cross grid", {"picks": f["gate (nested)"]["picks"], "pct": a["pct"], "z": a["z"], "s26": a["s26"]})
    if "gate (nested)" in f and reg is not None and (idea + " hill", "gate nested, refined") in reg._reg:
        for nmf, var in (("hill (nested, extension's primary)", "hill nested"), ("gate (nested)", "gate nested, refined")):
            if (idea + " hill", var) in reg._res:
                continue
            a = f[nmf]["all"]
            reg.record(idea + " hill", var, {"picks": f[nmf]["picks"], "pct": a["pct"], "z": a["z"], "s26": a["s26"],
                                             "z26": a["z26"], "bands_z": {b[0]: (f[nmf]["sub"][b[0]] or {}).get("z")
                                                                          for b in BANDS}, "readings": res.get(nmf.split()[0])})
    return res


# ---- the share level ----

def starters():
    """Row indices in a week's top 24 RB / 36 WR / 12 TE by the served Base number (the previous job's walk)."""
    f = RC.WORK / "sg_meta.npz"
    if not f.exists():
        return None
    z = np.load(f, allow_pickle=False)
    return set(np.where(z["top"])[0].tolist())


def load_share():
    import own_model_eval as OE
    rows = OE.augmented_rows(lambda *a: None)
    roles = RC.load_roles()
    ids = OE.sleeper_to_gsis()
    gid = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "") or f"{r.get('name')}|{r['team']}"  # noqa: E731
    actual = {}
    for i, e in roles.items():
        for g in e["sea"]:
            actual[(rows[i]["season"], g[3], gid(rows[i]))] = (g[0], g[1])
    A = {k: [] for k in ("i", "pos", "season", "cl", "n", "yt", "yc", "R", "Rc", "S", "Sc", "live")}
    for i, e in sorted(roles.items()):
        r = rows[i]
        a = actual.get((r["season"], r["week"], gid(r)))
        if a is None or r["season"] not in T:
            continue
        R, Rc, S, Sc, n = RC.parts(e)
        if R is None:
            continue
        A["i"].append(i), A["pos"].append(r["pos"]), A["season"].append(r["season"]), A["n"].append(n)
        A["cl"].append(f"{r['season']}|{r['week']}|{r['team']}"), A["yt"].append(a[0]), A["yc"].append(a[1])
        A["R"].append(R), A["Rc"].append(Rc), A["S"].append(S if n else R), A["Sc"].append(Sc if n else Rc)
        A["live"].append(e.get("rpos") == r["pos"])      # model.role blends by nflverse's position
    return {k: np.array(v) for k, v in A.items()}


def share_level():
    reg = P.Registry(REG)
    A = load_share()
    top = starters()
    F = Frame(A["season"], A["cl"])
    n = A["n"]
    res = {}
    print(f"rows {len(n)} (a week's game the player was healthy in, 2021-26)")
    FIX = {("WR", "t"): [("gate", 0.7, 3), ("gate", 0.75, 3), ("gate", 0.8, 4), ("hill", 1.0, 5, 2)],
           ("TE", "t"): [("gate", 0.7, 3), ("gate", 0.75, 3), ("gate", 0.8, 4), ("hill", 1.0, 5, 2)],
           ("RB", "t"): [("gate", 0.7, 3), ("gate", 0.75, 3), ("gate", 0.8, 4), ("hill", 1.0, 5, 2)],
           ("RB", "c"): [("gate", 0.35, 6), ("gate", 0.4, 8), ("smooth", 1.0, 24)]}
    st = np.array([i in top for i in A["i"]]) if top is not None else None
    for q in QS + (("ALL", "t"),):
        pos, kind = q
        pm = np.isin(A["pos"], ("WR", "TE", "RB")) if pos == "ALL" else A["pos"] == pos
        m = pm & A["live"] & (n >= 1)
        R, S, y = (A["R"], A["S"], A["yt"]) if kind == "t" else (A["Rc"], A["Sc"], A["yc"])
        today = np.where(A["pos"] == "RB", 0.0, 0.75) if pos == "ALL" else TODAY[q]

        def err_of(d, R=R, S=S, y=y, today=today):
            s = sw(d, np.maximum(n, 1), today)
            return np.abs(np.where(n >= 1, (1 - s) * R + s * S, R) - y)
        masks = {}
        if st is not None:
            masks = {"a week's starters (top 24 RB / 36 WR / 12 TE)": st, "the rest": ~st}
        if pos == "ALL":
            masks.update({p: A["pos"] == p for p in ("WR", "TE", "RB")})
            g = {"flat": FLAT, "smax": SMAX, "k": KS, "gate_b": GATE_B, "gate_m": GATE_M, "hill": HILL, "fine": False}
            r = analyse("All targets (WR + TE + RB pooled): next-game share", F, m, n, err_of, "0.75 / 0.75 / 0", masks,
                        None, None, grids=g, fixed=[("gate", 0.7, 3), ("gate", 0.75, 3), ("gate", 0.8, 4), ("gate", 0.75, 5)])
            idea = "share all targets (WR+TE+RB) gate"
            for nmf, var in (("gate (nested)", "gate nested, pooled"), ("hill (nested, extension's primary)", "hill nested, pooled")):
                if (idea, var) in reg._reg and (idea, var) not in reg._res:
                    a = r["forms"][nmf]["all"]
                    reg.record(idea, var, {"picks": r["forms"][nmf]["picks"], "pct": a["pct"], "z": a["z"], "s26": a["s26"],
                                           "readings": r.get(nmf.split()[0])})
            print("\nInteraction, gate (b, m): each position's pooled optimum against the all-positions one, in bootstrap SEs: "
                  + "; ".join(f"{QN[k]} b {res[QN[k]]['gate']['optv'][0]:g} v {r['gate']['optv'][0]:g} (z "
                              f"{(res[QN[k]]['gate']['optv'][0] - r['gate']['optv'][0]) / max(np.hypot(res[QN[k]]['gate']['sd'][0], r['gate']['sd'][0]), 1e-9):+.1f}), "
                              f"m {res[QN[k]]['gate']['optv'][1]:g} v {r['gate']['optv'][1]:g} (z "
                              f"{(res[QN[k]]['gate']['optv'][1] - r['gate']['optv'][1]) / max(np.hypot(res[QN[k]]['gate']['sd'][1], r['gate']['sd'][1]), 1e-9):+.1f})"
                              for k in QS[:3]))
            res["all targets"] = r
            continue
        res[QN[q]] = analyse(f"{QN[q]}: next-game share", F, m, n, err_of, TODAY[q], masks, reg, f"share {QN[q]}",
                             fixed=FIX[q])
    (RC.WORK / "sg_share.json").write_text(json.dumps(res, indent=1, default=float))


# ---- the points level (Base refits) ----

PGATE = {"T": ([("gate", b, 3) for b in (0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 1.0)]
                + [("gate", 0.75, m) for m in (2, 4, 5, 6, 8)]),
         "C": ([("gate", b, 6) for b in (0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 1.0)]
               + [("gate", 0.35, m) for m in (2, 4, 8, 10)] + [("gate", 0.75, 4)])}


def runs():
    """[(name, ({pos or "RBc": desc}, positions))], most wanted first. A "T" run moves the target share at WR, TE and
    RB (three separate models, so each position's result stands alone); a "C" run moves an RB's carry share only.
    Order: the gate's cross grid, the registered smooth grid, one weight, then each games band's own weight."""
    sm = [("smooth", a, k) for a in PSMAX for k in PK]
    flat = [("flat", s) for s in PGRID]
    band = [("band", b, s) for s in PGRID for b in range(3)]
    out = []
    for ds in (PGATE, {"T": sm, "C": sm}, {"T": flat, "C": flat}, {"T": band, "C": band}):
        out += [("T|" + json.dumps(d), ({"WR": d, "TE": d, "RB": d}, ("RB", "WR", "TE"))) for d in ds["T"]]
        out += [("C|" + json.dumps(d), ({"RBc": d}, ("RB",))) for d in ds["C"]]
    return out


def vol_for(L, form):
    out = L.vol.copy()
    for i, e in L.roles.items():
        pos = L.rows[i]["pos"]
        nn = len(e["sea"])
        if np.isnan(out[i]) or not nn or e.get("rpos") != pos:
            continue
        ft, fc = form.get(pos), form.get(pos + "c")
        if ft is None and fc is None:
            continue
        R, Rc, S, Sc, _ = RC.parts(e)
        t0, c0 = RC.served(e, pos)
        ts, cs = t0, c0
        if ft is not None:
            s = float(sw(tuple(ft), [nn], TODAY[(pos, "t")])[0])
            ts = (1 - s) * R + s * S
        if fc is not None:
            s = float(sw(tuple(fc), [nn], TODAY[(pos, "c")])[0])
            cs = (1 - s) * Rc + s * Sc
        out[i] += RC.dvol(e, pos, ts, cs)
    return out


def lab_meta(L):
    D = L.R.D
    base = L.R.base
    top = np.zeros(len(L.rows), bool)
    groups = {}
    for i in np.where(D.graded & np.isin(D.pos, RC.SKILL) & ~np.isnan(base))[0]:
        groups.setdefault((int(D.season[i]), int(D.week[i]), str(D.pos[i])), []).append(i)
    for (s, w, p), g in groups.items():
        top[sorted(g, key=lambda j: (-base[j], j))[:TOPK[p]]] = True
    live = np.array([L.roles.get(i, {}).get("rpos") == L.rows[i]["pos"] for i in range(len(L.rows))])
    np.savez_compressed(RC.WORK / "sg_meta.npz", base=base, season=D.season, week=D.week, pos=D.pos.astype(str),
                        actual=D.actual, graded=D.graded, team=np.array([r["team"] for r in L.rows]), n=L.n, top=top,
                        live=live, **{"m_" + k.replace(" ", "_"): v for k, v in L.masks.items()})


def run_set(todo, tag, meta=False):
    import champ_grid as CG
    L = CG.Lab()
    if meta:
        lab_meta(L)
    f = RC.WORK / f"sg_preds_{tag}.npz"
    preds = dict(np.load(f)) if f.exists() else {}
    done = set(load_preds())
    for name, (form, positions) in todo:
        if name in preds or name in done:
            continue
        preds[name] = L.run(name, override={"vol": vol_for(L, form)}, positions=positions).astype(np.float32)
        np.savez_compressed(f, **preds)


def points_level(i, n):
    run_set([kv for j, kv in enumerate(runs()) if j % n == i], f"p{i}of{n}")


def confirm(spec):
    """spec: {name: {"WR": desc, "TE": desc, "RB": desc, "RBc": desc}}; the derived forms as one refit each."""
    forms = json.loads(spec)
    run_set([("X|" + k, ({p: tuple(d) for p, d in v.items()}, tuple(p for p in RC.SKILL if p in v or p + "c" in v)))
             for k, v in forms.items()], "confirm")


def load_preds():
    out = {}
    for f in sorted(RC.WORK.glob("sg_preds_*.npz")):
        z = np.load(f)
        out.update({k: z[k].astype(float) for k in z.files})
    return out


def pick_right(M, pred, pos):
    idx = np.where(M["top"] & (M["pos"] == pos))[0]
    rws = [((int(M["season"][i]), int(M["week"][i])), float(pred[i]), float(M["actual"][i])) for i in idx]
    h = pairwise.hit_rate(rws)
    return h["hit"], h["close_hit"], h["pairs"], h["close_pairs"]


def ptable(dry=False):
    reg = None if dry else P.Registry(REG)       # dry: a look at unfinished runs, nothing recorded
    M = dict(np.load(RC.WORK / "sg_meta.npz"))
    preds = load_preds()
    cl = np.array([f"{s}|{w}|{t}" for s, w, t in zip(M["season"], M["week"], M["team"])])
    F = Frame(M["season"], cl)
    n = M["n"]
    res = {}
    grids = {"flat": PGRID, "smax": PSMAX, "k": PK, "fine": False, "smooth_flat_alias": PGRID,
             "gate_b": sorted({d[1] for v in PGATE.values() for d in v}), "gate_m": sorted({d[2] for v in PGATE.values() for d in v})}
    conf = {k[2:]: v for k, v in preds.items() if k.startswith("X|")}
    for q in QS:
        pos, kind = q
        m = M["graded"] & (M["pos"] == pos) & ~np.isnan(M["base"]) & np.isin(M["season"], T)
        pre = "T|" if kind == "t" else "C|"

        def pred_of(d, pre=pre, q=q):
            if d in (("flat", TODAY[q]), ("today",)) or (d[0] == "band" and d[2] == TODAY[q]):
                return M["base"]
            return preds.get(pre + json.dumps(list(d)))

        def err_of(d):
            p = pred_of(d)
            return None if p is None else np.abs(p - M["actual"])
        masks = {f"top {TOPK[pos]}": M["top"], "the rest": ~M["top"], "QB change": M["m_QB_change"],
                 "teammate out": M["m_teammate_out"], "new team": M["m_new_team"]}
        ctl = preds.get(pre + json.dumps(["flat", TODAY[q]]))
        if ctl is not None:
            print(f"\ncontrol {QN[q]}: max |today's form refitted - Base as served| = "
                  f"{float(np.nanmax(np.abs(ctl[m] - M['base'][m]))):.6f} points")
        r = analyse(f"{QN[q]}: Base MAE (points)", F, m, n, err_of, TODAY[q], masks, reg, f"points {QN[q]}", grids=grids)
        # pick-right: the flat grid, the smooth grid and the gate, against today's
        h0 = pick_right(M, M["base"], pos)
        print(f"\npick-right, a week's top {TOPK[pos]} {pos} ({h0[2]} pairs, {h0[3]} close): today {100 * h0[0]:.2f}% / "
              f"close {100 * h0[1]:.2f}%; change in points of a per cent, all / close:")
        pr = {}
        for title, ds in (("flat", [("flat", s) for s in PGRID]),
                          *((b[0], [("band", bi, s) for s in PGRID]) for bi, b in enumerate(BANDS)),
                          ("smooth", [("smooth", a, k) for a in PSMAX for k in PK]), ("gate", PGATE["T" if kind == "t" else "C"])):
            out = []
            for d in ds:
                p = pred_of(d)
                if p is None or p is M["base"]:
                    continue
                h = pick_right(M, p, pos)
                pr[nm(d)] = [h[0] - h0[0], h[1] - h0[1]]
                lab = nm(d).replace(title + " at ", "").replace(title + " ", "")
                out.append(f"{lab} {100 * (h[0] - h0[0]):+.2f}/{100 * (h[1] - h0[1]):+.2f}")
            print(f"- {title}: " + "; ".join(out))
        r["pick_right"] = {"today": h0[:2], "pairs": h0[2:], "delta": pr}
        res[QN[q]] = r
    if conf:
        print("\n### The derived forms, each one refit (all positions' targets, and RB carries where named)")
        print("| Form | Position | Base MAE 2021-26 | won | 2026 | games 1-3 | games 4-7 | games 8+ | top K | QB change | "
              "pick-right all / close |\n|---|---|---|---|---|---|---|---|---|---|---|")
        res["confirm"] = {}
        for name, p in conf.items():
            for pos in RC.SKILL:
                m = M["graded"] & (M["pos"] == pos) & ~np.isnan(M["base"]) & np.isin(M["season"], T)
                if float(np.nanmax(np.abs(p[m] - M["base"][m]))) < 1e-4:        # the form does not name this position
                    continue
                eb, ev = np.abs(M["base"] - M["actual"]), np.abs(p - M["actual"])
                r = F.compare(eb, ev, m)
                sub = [F.compare(eb, ev, m & (n >= lo) & (n <= hi)) for _, lo, hi in BANDS]
                sub += [F.compare(eb, ev, m & M["top"]), F.compare(eb, ev, m & M["m_QB_change"])]
                h0, h = pick_right(M, M["base"], pos), pick_right(M, p, pos)
                print(f"| {name} | {pos} | {cell(r)} | {r['won']}/{r['of']} | {cell26(r)} | " + " | ".join(cell(x) for x in sub)
                      + f" | {100 * (h[0] - h0[0]):+.2f} / {100 * (h[1] - h0[1]):+.2f} |")
                res["confirm"][f"{name} {pos}"] = {"all": r, "sub": sub, "pick": [h[0] - h0[0], h[1] - h0[1]]}
    (RC.WORK / "sg_points.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "reg":
        register()
    elif a == "reg2":
        register2()
    elif a == "reg3":
        register3()
    elif a == "reg4":
        register4()
    elif a == "share":
        share_level()
    elif a == "points":
        points_level(int(sys.argv[2]), int(sys.argv[3]))
    elif a == "ptable":
        ptable(dry="dry" in sys.argv)
    elif a == "confirm":
        confirm(sys.argv[2])
