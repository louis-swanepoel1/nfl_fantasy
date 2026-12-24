"""Key-teammate cuts (spikes.KEY_SHARE): score the pre-registration. Research only; standard library.

Definitions are scripts/dev/keyshare/reg.py's docstring (binding); rows are rows.py's frozen pack.

    python3 scripts/dev/keyshare/score.py run [--record]   # reports/research_key_share.json (+ registry results)
    python3 scripts/dev/keyshare/score.py report           # reports/research_key_share.md from the json

Readings taken where the registration is silent (stated in the report):
  - the paired rows are the surfaced-type rows (top 3 by our number) of every event with a known-out share of
    0.05 or more: the rows some cut on the extended grid could surface. Rows of team-weeks with no absence are
    never in at any cut and would only add zeros.
  - a season's gain is the mean of d over those rows (net fantasy points per surfaced-type event row).
  - protocol.pooled needs mae_a / mae_b: there is no error base for a display cut, so both are 0 and "pct" is
    None (the strict 2-SE path, which needs a share of the error, is closed; small-win and sound stay open).
  - first_game_only: the event's largest known-out teammate played his team's previous game.
  - a group named thin (under 300 surfaced-type rows in events with s >= 0.10, 2020-26) gets no switch value:
    derivation_protocol.md s2 lets a thin cell only borrow a pooled value, and RB (carries) and REC (targets)
    have no common share to pool. Decided before the first score was printed.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as P  # noqa: E402

PACK = ROOT / "reports" / "research_key_share" / "rows.json.gz"
OUT_JSON = ROOT / "reports" / "research_key_share.json"
OUT_MD = ROOT / "reports" / "research_key_share.md"
REG = P.REGISTRY_DIR / "key_share.jsonl"
IDEA = "key_share_cut"
SOUND = ("A teammate's absence is a sign for his backups only at the share where free agents on his team in fact "
         "beat our number for them; the cut should be that share, read from 2021-26, not a judgment value.")

GRID = [round(0.10 + 0.025 * i, 3) for i in range(17)]          # 0.10 .. 0.50, the registered grid
DOWN = [0.05, 0.075]                                            # the extension below 0.10
UP = [round(0.55 + 0.05 * i, 2) for i in range(6)]              # the extension above 0.50, to 0.80
FULL = DOWN + GRID + UP
TODAY = {"RB": 0.40, "REC": 0.20}
SEASONS = tuple(P.ADOPT_SEASONS)                                # 2021-26, scored
ALL_SEASONS = (P.WARMUP,) + SEASONS
KNOWN = ("out_row", "no_row")
BASE_S = 0.10            # the baseline: no absent teammate of this share or more
MIN_S = 0.05             # an absent teammate's least share (the widest cut the data can replay)
KEEP = 3                 # spikes.KEY_PER_MATE
MIN_CELL = 30
THIN = 300
BOOT = 1000
SEED = 20261224
CLOSE = 3.0
EPS = 1e-9


# ---------------------------------------------------------------- rows

def load(path=PACK):
    raw = Path(path).read_bytes()
    return json.loads(gzip.decompress(raw)), hashlib.sha256(raw).hexdigest()


def view(rows, group, absent="known", below=2, first=False):
    """The candidate rows of one group under one definition, re-ranked by our number within the team-week.
    absent "known" (registered) or "any" (every did-not-play); below: the free-agent proxy's seat (top 2 or 3);
    first: an event only when its largest known-out teammate played the team's previous game."""
    by = defaultdict(list)
    for r in rows:
        if r["group"] != group:
            continue
        seat = r["share_rank_any"] if absent == "any" else r["share_rank"]
        if seat <= below:
            continue
        s = r["s_any"] if absent == "any" else r["s_known"]
        bs = s
        if first:
            known = [a for a in r["absent"] if a["cls"] in KNOWN]
            top = max(known, key=lambda a: a["share"]) if known else None
            s = s if top and top.get("first") else 0.0
        by[(r["season"], r["week"], r["team"])].append(
            {"season": r["season"], "week": r["week"], "team": r["team"], "pos": r["pos"], "gsis": r["gsis"],
             "s": s or 0.0, "bs": bs or 0.0, "our": r["our"], "actual": r["actual"],
             "lift": r["actual"] - r["our"], "hit": float(r["hit"])})
    out = []
    for k in sorted(by):
        for i, x in enumerate(sorted(by[k], key=lambda x: (-x["our"], x["gsis"])), 1):
            x["rank"] = i
            out.append(x)
    return out


def surfaced(rows, keep=KEEP):
    return [r for r in rows if r["rank"] <= keep]


# ---------------------------------------------------------------- pure helpers

def baseline(rows, seasons):
    """{"lift": {pos: mean lift}, "hit": {pos: hit rate}, "n": {pos: n}} of the surfaced-type rows given, in the
    seasons named, in team-weeks with no absent teammate of share >= BASE_S."""
    seasons = set(seasons)
    acc = defaultdict(lambda: [0.0, 0.0, 0])
    for r in rows:
        if r["season"] in seasons and r["bs"] < BASE_S - EPS:
            a = acc[r["pos"]]
            a[0] += r["lift"]
            a[1] += r["hit"]
            a[2] += 1
    return {"lift": {p: a[0] / a[2] for p, a in acc.items()}, "hit": {p: a[1] / a[2] for p, a in acc.items()},
            "n": {p: a[2] for p, a in acc.items()}}


def net(r, b, key="lift"):
    return r[key] - b[key].get(r["pos"], 0.0)


def utility(rows, cut, b, key="lift"):
    """U(c): the sum over surfaced rows of events with s >= c of (lift - baseline lift by position)."""
    return sum(net(r, b, key) for r in rows if r["s"] >= cut - EPS)


def tie_median(grid, us):
    """The best grid value; ties take the median of the tied values, the lower of two middles."""
    top = max(us)
    tied = [c for c, u in zip(grid, us) if u >= top - 1e-9]
    return tied[(len(tied) - 1) // 2]


def pick_from_curve(u, grid=None, down=None, up=None):
    """(cut, edge) from {cut: U}. The registered grid first; a pick on its lower edge extends down, on its upper
    edge up; edge is True when the pick is still on the extended edge (never an answer), or on an edge that has
    no extension (the row pack's floor). Defaults: the scheme in force (GRID, DOWN, UP)."""
    grid, down, up = GRID if grid is None else grid, DOWN if down is None else down, UP if up is None else up
    if not grid:
        raise ValueError("empty grid")
    p = tie_median(grid, [u[c] for c in grid])
    if p == grid[0] and not down and len(grid) > 1:
        return p, True
    if p == grid[-1] and not up and len(grid) > 1:
        return p, True
    if p == grid[0] and down:
        g = list(down) + list(grid)
        p = tie_median(g, [u[c] for c in g])
        return p, p == g[0]
    if p == grid[-1] and up:
        g = list(grid) + list(up)
        p = tie_median(g, [u[c] for c in g])
        return p, p == g[-1]
    return p, False


def curve(rows, b, key="lift", cuts=None):
    cuts = FULL if cuts is None else cuts
    return {c: utility(rows, c, b, key) for c in cuts}


def nested_pick(rows, grid=None, seasons=SEASONS, key="lift", down=None, up=None):
    """{season Y: {"cut", "edge", "b"}}: Y's cut is the argmax of U on the rows of seasons before Y, with the
    baseline from those seasons only. Y's own rows are never read."""
    grid, down, up = GRID if grid is None else grid, DOWN if down is None else down, UP if up is None else up
    out = {}
    for y in seasons:
        train = [r for r in rows if r["season"] < y]
        b = baseline(train, {r["season"] for r in train})
        cut, edge = pick_from_curve(curve(train, b, key, list(down) + list(grid) + list(up)), grid, down, up)
        out[y] = {"cut": cut, "edge": edge, "b": b}
    return out


def _clustered(ds):
    """ds: [(cluster, d)]. Mean and its SE clustered by team-game."""
    n = len(ds)
    if not n:
        return {"gain": 0.0, "se": None, "z": None, "n": 0}
    mean = sum(d for _, d in ds) / n
    cl = defaultdict(lambda: [0.0, 0])
    for k, d in ds:
        cl[k][0] += d
        cl[k][1] += 1
    g = len(cl)
    if g < 2:
        se = 0.0
    else:
        se = math.sqrt(g / (g - 1) * sum((s - m * mean) ** 2 for s, m in cl.values())) / n
    z = (0.0 if mean == 0 else None) if se == 0 else mean / se
    return {"gain": round(mean, 5), "se": round(se, 5), "z": None if z is None else round(z, 2), "n": n}


def _of(x, season):
    return x[season] if isinstance(x, dict) and season in x else x


def _diffs(rows, cut_a, cut_b, b, key="lift"):
    out = []
    for r in rows:
        y = r["season"]
        ia = r["s"] >= _of(cut_a, y) - EPS
        ib = r["s"] >= _of(cut_b, y) - EPS
        out.append((r, (int(ib) - int(ia)) * net(r, _of(b, y), key)))
    return out


def paired(rows, cut_a, cut_b, b, key="lift"):
    """{season: {gain, se, z, n, sum, n_diff, mae_a, mae_b}}: per row d = (in at cut_b - in at cut_a) x
    (lift - b(pos)); the mean of d, SE clustered by team-game (season, week, team). gain + = cut_b better.
    cut_a, cut_b: a share or {season: share}; b: a baseline or {season: baseline}."""
    by = defaultdict(list)
    for r, d in _diffs(rows, cut_a, cut_b, b, key):
        by[r["season"]].append(((r["season"], r["week"], r["team"]), d))
    out = {}
    for y in sorted(by):
        c = _clustered(by[y])
        c.update(sum=round(sum(d for _, d in by[y]), 3), n_diff=sum(1 for _, d in by[y] if d != 0),
                 mae_a=0.0, mae_b=0.0)
        out[y] = c
    return out


def subset(rows, cut_a, cut_b, b, key="lift", seasons=SEASONS):
    """The same comparison pooled over the rows whose in/out differs."""
    ds = [((r["season"], r["week"], r["team"]), d) for r, d in _diffs(rows, cut_a, cut_b, b, key)
          if r["season"] in seasons and (r["s"] >= _of(cut_a, r["season"]) - EPS) != (r["s"] >= _of(cut_b, r["season"]) - EPS)]
    return _clustered(ds)


def merge_cells(counts, min_n=MIN_CELL):
    """[(first, last)] index ranges: neighbours merged left to right until each holds min_n; a short tail joins
    the range before it."""
    out, start, acc = [], None, 0
    for i, n in enumerate(counts):
        if start is None:
            start = i
        acc += n
        if acc >= min_n:
            out.append((start, i))
            start, acc = None, 0
    if start is not None:
        if out:
            out[-1] = (out[-1][0], len(counts) - 1)
        else:
            out.append((start, len(counts) - 1))
    return out


def summary(rows, b=None):
    n = len(rows)
    if not n:
        return {"n": 0, "lift": None, "hit": None, "net": None}
    return {"n": n, "lift": round(sum(r["lift"] for r in rows) / n, 3), "hit": round(sum(r["hit"] for r in rows) / n, 4),
            "net": None if b is None else round(sum(net(r, _of(b, r["season"])) for r in rows) / n, 3)}


# ---------------------------------------------------------------- bootstrap (team-seasons)

def _unit_vectors(rows, positions, key="lift"):
    """Per team-season: [base sum, base n] per position (all seasons), then per cut of FULL [sum, n] per position
    (scored seasons only)."""
    np_ = len(positions)
    width = 2 * np_ * (1 + len(FULL))
    units = defaultdict(lambda: [0.0] * width)
    pi = {p: i for i, p in enumerate(positions)}
    for r in rows:
        v = units[(r["season"], r["team"])]
        j = pi[r["pos"]]
        if r["bs"] < BASE_S - EPS:
            v[2 * j] += r[key]
            v[2 * j + 1] += 1
        if r["season"] in SEASONS:
            for ci, c in enumerate(FULL):
                if r["s"] >= c - EPS:
                    o = 2 * np_ * (1 + ci) + 2 * j
                    v[o] += r[key]
                    v[o + 1] += 1
    return units


def _curves(tot, positions):
    """{pos or "all": {cut: U}} from a summed vector."""
    np_ = len(positions)
    out = {p: {} for p in positions}
    out["all"] = {}
    for ci, c in enumerate(FULL):
        t = 0.0
        for j, p in enumerate(positions):
            b = tot[2 * j] / tot[2 * j + 1] if tot[2 * j + 1] else 0.0
            o = 2 * np_ * (1 + ci) + 2 * j
            u = tot[o] - b * tot[o + 1]
            out[p][c] = u
            t += u
        out["all"][c] = t
    return out


def bootstrap(rows, positions, key="lift", n_boot=BOOT, seed=SEED):
    """Pooled 2021-26 optimum per key ("all" and each position), a team-season bootstrap interval, and the
    plateau (grid values whose U is within 1 bootstrap SE of the best's)."""
    units = _unit_vectors(rows, positions, key)
    keys = sorted(units)
    width = len(next(iter(units.values()))) if units else 0
    point = _curves([sum(units[k][i] for k in keys) for i in range(width)], positions)
    names = ["all"] + list(positions)
    best = {nm: pick_from_curve(point[nm]) for nm in names}
    rng = random.Random(seed)
    picks = {nm: [] for nm in names}
    gaps = {nm: {c: [] for c in FULL} for nm in names}
    for _ in range(n_boot):
        w = Counter(rng.randrange(len(keys)) for _ in keys)
        tot = [0.0] * width
        for i, m in w.items():
            v = units[keys[i]]
            for j in range(width):
                tot[j] += m * v[j]
        cs = _curves(tot, positions)
        for nm in names:
            picks[nm].append(pick_from_curve(cs[nm])[0])
            ub = cs[nm][best[nm][0]]
            for c in FULL:
                gaps[nm][c].append(ub - cs[nm][c])
    out = {}
    for nm in names:
        ps = sorted(picks[nm])
        opt, edge = best[nm]
        se = {c: _sd(gaps[nm][c]) for c in FULL}
        plateau = [c for c in FULL if point[nm][opt] - point[nm][c] <= se[c] + 1e-9]
        out[nm] = {"optimum": opt, "edge": edge, "u_best": round(point[nm][opt], 2),
                   "interval": [ps[int(0.025 * (len(ps) - 1))], ps[int(math.ceil(0.975 * (len(ps) - 1)))]],
                   "boot_sd": round(_sd(ps), 4), "plateau": plateau,
                   "plateau_centre": plateau[(len(plateau) - 1) // 2] if plateau else None,
                   "curve": {str(c): round(point[nm][c], 2) for c in FULL},
                   "gap_se": {str(c): round(se[c], 2) for c in FULL}, "picks": picks[nm]}
    return out


def _sd(xs):
    n = len(xs)
    if n < 2:
        return 0.0
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


# ---------------------------------------------------------------- pick-right

def pick_right(rows, cut, keep=KEEP, seasons=SEASONS, close=CLOSE):
    """pairwise.hit_rate of our number on each surfaced row against each non-surfaced same-position candidate of
    the same team-week, in events with s >= cut (a share or {season: share})."""
    import pairwise
    by = defaultdict(list)
    for r in rows:
        if r["season"] in seasons and r["s"] >= _of(cut, r["season"]) - EPS:
            by[(r["season"], r["week"], r["team"])].append(r)
    pairs = []
    for k in sorted(by):
        top = [r for r in by[k] if r["rank"] <= keep]
        rest = [r for r in by[k] if r["rank"] > keep]
        for a in top:
            for c in rest:
                if a["pos"] == c["pos"]:
                    g = k + (a["gsis"], c["gsis"])
                    pairs += [(g, a["our"], a["actual"]), (g, c["our"], c["actual"])]
    h = pairwise.hit_rate(pairs, close=close)
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in h.items()}


# ---------------------------------------------------------------- one group, one definition

def _const(cut):
    return {y: cut for y in SEASONS}


def score_variant(rows, group, key="lift", keep=KEEP, pos=None):
    """Nested picks and the paired comparison against today's cut for one view of one group."""
    sr = surfaced(rows, keep)
    if pos:
        sr = [r for r in sr if r["pos"] == pos]
    ev = [r for r in sr if r["s"] >= MIN_S - EPS]
    today = TODAY[group]
    nest = nested_pick(sr, key=key)
    cuts = {y: nest[y]["cut"] for y in SEASONS}
    bs = {y: nest[y]["b"] for y in SEASONS}
    scored = [r for r in ev if r["season"] in SEASONS]
    per = paired(scored, today, cuts, bs, key)
    for y in SEASONS:
        per.setdefault(y, {"gain": 0.0, "se": None, "z": None, "n": 0, "sum": 0.0, "n_diff": 0, "mae_a": 0.0, "mae_b": 0.0})
    per_lift = per if key == "lift" else paired(scored, today, cuts, bs, "lift")
    pooled = P.pooled(per)
    return {"today": today, "cuts": cuts, "edges": {y: nest[y]["edge"] for y in SEASONS},
            "proposed": cuts[P.CURRENT], "proposed_edge": nest[P.CURRENT]["edge"],
            "per_season": per, "pooled": pooled, "per_season_lift": per_lift, "pooled_lift": P.pooled(per_lift),
            "subset": subset(scored, today, cuts, bs, key),
            "blocks": P.season_check(per), "n_surfaced_s10": sum(1 for r in sr if r["s"] >= 0.10 - EPS),
            "objective": key, "_bs": bs}


def cell_table(sr, b, seasons=SEASONS):
    """Lift and hit by 0.025-wide share cell (the last one open-ended), neighbours under MIN_CELL merged."""
    edges = [round(MIN_S + 0.025 * i, 3) for i in range(int(round((0.80 - MIN_S) / 0.025)) + 1)]
    cells = [[] for _ in edges]
    for r in sr:
        if r["season"] in seasons and r["s"] >= MIN_S - EPS:
            cells[min(len(edges) - 1, int((r["s"] - MIN_S + EPS) / 0.025))].append(r)
    out = []
    for a, z in merge_cells([len(c) for c in cells]):
        rs = [r for c in cells[a:z + 1] for r in c]
        s = summary(rs, b)
        s.update(lo=edges[a], hi=None if z == len(edges) - 1 else round(edges[z] + 0.025, 3), merged=z > a)
        out.append(s)
    return out


def lead_table(sr, group, cuts, bs):
    """Hit rate and mean lift of the surfaced rows at today's cut and at the nested (walk-forward) cut, per
    season and pooled; seasons where either side holds under MIN_CELL rows are merged with their neighbours."""
    today = TODAY[group]
    at = lambda y, c: [r for r in sr if r["season"] == y and r["s"] >= c - EPS]  # noqa: E731
    a = {y: at(y, today) for y in SEASONS}
    d = {y: at(y, cuts[y]) for y in SEASONS}
    rows = []
    for i, j in merge_cells([min(len(a[y]), len(d[y])) for y in SEASONS]):
        ys = SEASONS[i:j + 1]
        ra = [r for y in ys for r in a[y]]
        rd = [r for y in ys for r in d[y]]
        rows.append({"seasons": [ys[0], ys[-1]], "cuts": sorted({cuts[y] for y in ys}),
                     "today": summary(ra, bs), "derived": summary(rd, bs)})
    ra = [r for y in SEASONS for r in a[y]]
    rd = [r for y in SEASONS for r in d[y]]
    return {"rows": rows, "pooled": {"today": summary(ra, bs), "derived": summary(rd, bs)},
            "per_season_n": {y: [len(a[y]), len(d[y])] for y in SEASONS}}


def cut_curve(sr, b, seasons=SEASONS):
    scored = [r for r in sr if r["season"] in seasons]
    out = []
    for c in FULL:
        s = summary([r for r in scored if r["s"] >= c - EPS], b)
        s["cut"] = c
        s["u"] = round(utility(scored, c, b), 2)
        out.append(s)
    return out


def decide(v, verdict, thin):
    """The registered rule, literally: replace only if better pooled and no season below z -2 (and the pick is
    not a grid edge); a thin group gets no value."""
    better = (v["pooled"]["gain"] or 0) > 0
    literal = bool(v["proposed"] != v["today"] and better and not v["blocks"] and not v["proposed_edge"]
                   and verdict["adopt"])
    if thin:
        label = "thin, not derivable for this group: today's cut stands"
    elif literal:
        label = "adopted behind a switch, off"
    elif v["proposed_edge"]:
        label = "measured, stands: the pick is the extended grid's edge, which is never an answer"
    else:
        label = "measured, stands"
    return {"replace": literal and not thin, "literal_rule_passes": literal, "label": label, "better_pooled": better}


def _strip(v):
    return {k: x for k, x in v.items() if not k.startswith("_")}


def run(record=False):
    pack, sha = load()
    rows = pack["rows"]
    reg = P.Registry(REG)
    out = {"input_sha256": sha, "rows": len(rows), "grid": GRID, "full_grid": FULL, "today": TODAY, "groups": {},
           "seasons": list(SEASONS), "boot": BOOT, "seed": SEED, "sound": SOUND}
    variants = defaultdict(dict)
    expect = {"RB": 39, "REC": 329}
    for group in ("RB", "REC"):
        base = view(rows, group)
        mism = sum(1 for r, x in zip(sorted((r for r in rows if r["group"] == group),
                                            key=lambda r: (r["season"], r["week"], r["team"], -r["our"], r["gsis"])), base)
                   if r["rank_by_our"] != x["rank"])
        sr = surfaced(base)
        n_today = sum(1 for r in sr if r["s"] >= TODAY[group] - EPS)
        assert n_today == expect[group], (group, n_today)       # the pack's count, from the row builder's report
        positions = sorted({r["pos"] for r in sr})
        b_all = baseline(sr, ALL_SEASONS)
        g = {"rank_mismatch": mism, "baseline_all": b_all,
             "baseline_by_season": {y: baseline(sr, [y]) for y in ALL_SEASONS}}

        # PRIMARY
        prim = score_variant(base, group)
        entry = reg.entry(IDEA, "nested_net_lift")
        ver = P.verdict(prim["per_season"], subset=prim["subset"], sound=SOUND, registry_entry=entry)
        thin = prim["n_surfaced_s10"] < THIN
        g["thin"] = thin
        g["n_surfaced_s10"] = prim["n_surfaced_s10"]
        dec = decide(prim, ver, thin)
        bs = prim["_bs"]
        g["lead"] = lead_table(sr, group, prim["cuts"], bs)
        g["cells"] = cell_table(sr, b_all)
        g["cells_all_seasons"] = cell_table(sr, b_all, ALL_SEASONS)
        g["cut_curve"] = cut_curve(sr, b_all)
        variants["nested_net_lift"][group] = dict(_strip(prim), verdict=ver, decision=dec,
                                                  nested_baselines={y: bs[y] for y in SEASONS})

        # control: today's cut against itself
        ctl = paired([r for r in sr if r["season"] in SEASONS and r["s"] >= MIN_S - EPS], TODAY[group], TODAY[group], b_all)
        pc = P.pooled(ctl)
        assert pc["gain"] == 0.0 and all(c["gain"] == 0.0 and c["sum"] == 0.0 for c in ctl.values()), "control not 0"
        variants["today"][group] = {"cut": TODAY[group], "per_season": ctl, "pooled": pc,
                                    "surfaced": summary([r for r in sr if r["season"] in SEASONS and r["s"] >= TODAY[group] - EPS], b_all)}

        # hit objective
        variants["nested_net_hit"][group] = _strip(score_variant(base, group, key="hit"))

        # pooled optimum, interval, plateau (and the per-position optima for the split)
        boot = bootstrap(sr, positions)
        po = dict(boot["all"])
        po.pop("picks")
        t = TODAY[group]
        po.update(today=t, today_in_interval=po["interval"][0] - EPS <= t <= po["interval"][1] + EPS,
                  today_on_plateau=t in po["plateau"], in_sample=True,
                  hit=_pooled_hit(sr, positions))
        variants["pooled_optimum"][group] = po

        if group == "REC":
            sp = {}
            for p in ("WR", "TE"):
                v = _strip(score_variant(base, group, pos=p))
                bp = dict(boot[p])
                bp.pop("picks")
                v["pooled"] = dict(v["pooled"])
                v["pooled_optimum"] = bp
                sp[p] = v
            diffs = [a - c for a, c in zip(boot["WR"]["picks"], boot["TE"]["picks"])]
            diff = boot["WR"]["optimum"] - boot["TE"]["optimum"]
            se = _sd(diffs)
            sp["interaction"] = {"diff": round(diff, 3), "se": round(se, 4), "z": None if not se else round(diff / se, 2),
                                 "separate": bool(se and abs(diff) > 2 * se)}
            variants["wr_te_split"][group] = sp
        else:
            variants["wr_te_split"][group] = {"note": "RB has one position; the split applies to REC only"}

        variants["absent_any_dnp"][group] = _strip(score_variant(view(rows, group, absent="any"), group))
        variants["fa_below_top3"][group] = _strip(score_variant(view(rows, group, below=3), group))
        variants["surfaced_top1"][group] = _strip(score_variant(base, group, keep=1))
        variants["first_game_only"][group] = _strip(score_variant(view(rows, group, first=True), group))
        variants["pick_right"][group] = {
            "today": pick_right(base, TODAY[group]), "nested": pick_right(base, prim["cuts"]),
            "proposed": pick_right(base, prim["proposed"]), "any_absence": pick_right(base, MIN_S),
            "no_sign": pick_right([dict(r, s=1.0) for r in base if r["bs"] < BASE_S - EPS], 0.5),
            "close": CLOSE, "cuts": {"today": TODAY[group], "proposed": prim["proposed"]}}
        out["groups"][group] = g
    out["variants"] = variants
    if record:
        for name, res in variants.items():
            reg.record(IDEA, name, _compact(res))
    if OUT_JSON.exists():
        kept = json.loads(OUT_JSON.read_text())
        for k in ("mate_share", "round2"):     # the other ideas' results (score.py mate, r2) are kept as they are
            if kept.get(k):
                out[k] = kept[k]
    OUT_JSON.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    return out


def _pooled_hit(sr, positions):
    b = bootstrap(sr, positions, key="hit", n_boot=200)["all"]
    return {"optimum": b["optimum"], "interval": b["interval"], "plateau_centre": b["plateau_centre"], "boots": 200}


def _compact(res):
    """What the registry keeps: cuts, pooled, per-season z, verdict (no curves)."""
    out = {}
    for g, v in res.items():
        c = {}
        for k in ("today", "cut", "cuts", "proposed", "proposed_edge", "pooled", "subset", "blocks", "optimum",
                  "interval", "plateau_centre", "today_in_interval", "today_on_plateau", "note", "interaction",
                  "nested", "proposed_cut", "any_absence", "no_sign"):
            if k in v:
                c[k] = v[k]
        if "per_season" in v:
            c["per_season"] = {y: {k: d.get(k) for k in ("gain", "se", "z", "n", "n_diff")} for y, d in v["per_season"].items()}
        if "verdict" in v:
            c["verdict"] = {k: v["verdict"].get(k) for k in ("adopt", "path", "reasons", "season_block", "registry", "rule")}
            c["decision"] = v["decision"]
        for p in ("WR", "TE"):
            if p in v:
                c[p] = {"proposed": v[p]["proposed"], "pooled": v[p]["pooled"], "optimum": v[p]["pooled_optimum"]["optimum"],
                        "interval": v[p]["pooled_optimum"]["interval"]}
        out[g] = c
    return out


# ---------------------------------------------------------------- the report's tables

def _f(x, nd=2, sign=False):
    if x is None:
        return "-"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def _pct(x):
    return "-" if x is None else f"{100 * x:.1f}%"


def _side(s):
    return f"{s['n']} | {_pct(s['hit'])} | {_f(s['lift'], 2, True)} | {_f(s['net'], 2, True)}"


def tables(out, what="surfaced players"):
    L = []
    V = out["variants"]
    for g in ("RB", "REC"):
        G = out["groups"][g]
        pv = V["nested_net_lift"][g]
        L += [f"### {g}: {what} at today's cut ({pv['today']}) and at the walk-forward cut", "",
              "| Seasons | Cut used | Today: n | hit | lift | net lift | Derived: n | hit | lift | net lift |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for r in G["lead"]["rows"]:
            ys = r["seasons"]
            nm = str(ys[0]) if ys[0] == ys[1] else f"{ys[0]}-{str(ys[1])[2:]} (merged)"
            L.append(f"| {nm} | {', '.join(str(c) for c in r['cuts'])} | {_side(r['today'])} | {_side(r['derived'])} |")
        p = G["lead"]["pooled"]
        L.append(f"| **2021-26** | walk-forward | {_side(p['today'])} | {_side(p['derived'])} |")
        L += ["", "Rows per season (today / derived): " +
              ", ".join(f"{y} {a}/{d}" for y, (a, d) in sorted(G["lead"]["per_season_n"].items())) + ".", ""]
    return "\n".join(L)


def _vline(name, g, v):
    ps = v["per_season"]
    ys = sorted(ps, key=int)
    return (f"| {name} | {g} | {' '.join(str(v['cuts'][y]) for y in sorted(v['cuts'], key=int))} | "
            f"{v['proposed']}{' (edge)' if v['proposed_edge'] else ''} | {_f(v['pooled']['gain'], 4, True)} | "
            f"{_f(v['pooled']['se'], 4)} | {_f(v['pooled']['z'], 2, True)} | "
            f"{' '.join(_f(ps[y]['z'], 1, True) for y in ys)} | {sum(ps[y]['n_diff'] for y in ys)} of {sum(ps[y]['n'] for y in ys)} |")


def variant_rows(out):
    L = ["| Variant | Group | Cuts 2021..26 | Proposed | Pooled gain | SE | z | Seasons z (2021..26) | Rows changed |",
         "|---|---|---|---|---|---|---|---|---|"]
    V = out["variants"]

    def line(name, g, v):
        L.append(_vline(name, g, v))

    def _unused(name, g, v):
        ps = v["per_season"]
        ys = sorted(ps, key=int)
        L.append(f"| {name} | {g} | {' '.join(str(v['cuts'][y]) for y in sorted(v['cuts'], key=int))} | "
                 f"{v['proposed']}{' (edge)' if v['proposed_edge'] else ''} | {_f(v['pooled']['gain'], 4, True)} | "
                 f"{_f(v['pooled']['se'], 4)} | {_f(v['pooled']['z'], 2, True)} | "
                 f"{' '.join(_f(ps[y]['z'], 1, True) for y in ys)} | {sum(ps[y]['n_diff'] for y in ys)} of {sum(ps[y]['n'] for y in ys)} |")
    for name in ("nested_net_lift", "nested_net_hit", "absent_any_dnp", "fa_below_top3", "surfaced_top1", "first_game_only"):
        for g in ("RB", "REC"):
            line(name, g, V[name][g])
    for p in ("WR", "TE"):
        line(f"wr_te_split ({p})", "REC", V["wr_te_split"]["REC"][p])
    return "\n".join(L)



def _cells_md(cells):
    L = ["| Largest known-out share | n | hit | lift | net lift |", "|---|---|---|---|---|"]
    for c in cells:
        nm = f"{c['lo']:.3f}+" if c["hi"] is None else f"{c['lo']:.3f}-{c['hi']:.3f}"
        L.append(f"| {nm}{' (merged)' if c['merged'] else ''} | {c['n']} | {_pct(c['hit'])} | {_f(c['lift'], 2, True)} | {_f(c['net'], 2, True)} |")
    return "\n".join(L)


def _curve_md(curve):
    L = ["| Cut | n | hit | lift | net lift | U (net points) |", "|---|---|---|---|---|---|"]
    for c in curve:
        if not c["n"]:
            continue
        thin = c["n"] < MIN_CELL
        L.append(f"| {c['cut']} | {c['n']} | " + ("under 30 rows | - | - | " if thin else
                 f"{_pct(c['hit'])} | {_f(c['lift'], 2, True)} | {_f(c['net'], 2, True)} | ") + f"{_f(c['u'], 1, True)} |")
    return "\n".join(L)


def _base_md(G):
    L = ["| Seasons | " + " | ".join(f"{p}: lift / hit / n" for p in sorted(G["baseline_all"]["n"])) + " |",
         "|---|" + "---|" * len(G["baseline_all"]["n"])]
    def cell(b, p):
        return f"{_f(b['lift'].get(p), 2, True)} / {_pct(b['hit'].get(p))} / {b['n'].get(p, 0)}"
    for y in sorted(G["baseline_by_season"], key=int):
        b = G["baseline_by_season"][y]
        L.append(f"| {y} | " + " | ".join(cell(b, p) for p in sorted(G["baseline_all"]["n"])) + " |")
    b = G["baseline_all"]
    L.append("| **2020-26** | " + " | ".join(cell(b, p) for p in sorted(b["n"])) + " |")
    return "\n".join(L)


def _pr_md(out):
    L = ["| Group | Events | Pairs | Pick-right | Close pairs | Pick-right, close |", "|---|---|---|---|---|---|"]
    names = (("today", "today's cut"), ("proposed", "the walk-forward pick"), ("no_sign", "no absence of 0.10+"))
    for g in ("RB", "REC"):
        pr = out["variants"]["pick_right"][g]
        for k, nm in names:
            h = pr[k]
            cut = f" ({pr['cuts'][k]})" if k in pr["cuts"] else ""
            L.append(f"| {g} | {nm}{cut} | {h['pairs']} | {_pct(h['hit'])} | {h['close_pairs']} | {_pct(h['close_hit'])} |")
    return "\n".join(L)


def report(out):
    V, G = out["variants"], out["groups"]
    rb, rec = V["nested_net_lift"]["RB"], V["nested_net_lift"]["REC"]
    prb, prec = V["pooled_optimum"]["RB"], V["pooled_optimum"]["REC"]
    sp = V["wr_te_split"]["REC"]
    hit_rb, hit_rec = V["nested_net_hit"]["RB"], V["nested_net_hit"]["REC"]

    def reading(g, v, po):
        return (f"- **{g}.** Walk-forward pick (2020-25, proposed for 2026 on): **{v['proposed']}**"
                f"{' (the extended edge)' if v['proposed_edge'] else ''}; season by season "
                f"{', '.join(str(v['cuts'][y]) for y in sorted(v['cuts'], key=int))}. Pooled optimum 2021-26: "
                f"**{po['optimum']}**{' (the extended edge)' if po['edge'] else ''}, team-season bootstrap interval "
                f"{po['interval'][0]} to {po['interval'][1]} ({out['boot']} resamples). Plateau centre: **{po['plateau_centre']}** "
                f"(grid values within 1 SE of the best: {po['plateau'][0]} to {po['plateau'][-1]}, {len(po['plateau'])} of {len(out['full_grid'])}). "
                f"Today's {po['today']} is {'inside' if po['today_in_interval'] else 'outside'} the interval and "
                f"{'on' if po['today_on_plateau'] else 'off'} the plateau.")

    def seasons(v):
        return ", ".join(f"{y} {_f(d['gain'], 3, True)} (z {_f(d['z'], 1, True)}, {d['n_diff']} of {d['n']} rows change)"
                         for y, d in sorted(v["per_season"].items(), key=lambda kv: int(kv[0])))

    md = f"""# Key-teammate cut (spikes.KEY_SHARE): derived from data

Research only. Nothing live changed, no switch added. Pre-registration: `reports/registry/key_share.jsonl`
(`scripts/dev/keyshare/reg.py`); rows: `reports/research_key_share/rows.json.gz` (sha256 `{out['input_sha256'][:16]}...`);
scoring: `scripts/dev/keyshare/score.py`; every number: `reports/research_key_share.json`.

**What is judged.** KEY_SHARE decides which out teammate makes Waivers surface up to 3 free agents from his group.
So the test is what those surfaced players did: how often they would have started in a 12-team PPR lineup (hit:
top-24 RB/WR, top-12 TE that week) and how far they beat our number for them (lift = actual minus our number, the
miss in fantasy points). "Net lift" takes off what the same kind of player does with no teammate out.

{tables(out)}
Columns: n = surfaced player-weeks. "Derived" is the cut each season would have been served walk-forward (picked on
the seasons before it). Seasons with under 30 rows on either side are merged with their neighbours; RB has so few
rows that all six seasons merge into one line.

## Verdict

- **RB (carry share): {rb['decision']['label']}.** {G['RB']['n_surfaced_s10']} surfaced rows in seven seasons at a
  share of 0.10 or more (the bar is about 300), 31 at today's 0.40. The walk-forward pick moved between
  0.05, 0.5 and 0.7 from season to season. Pooled gain against today's cut {_f(rb['pooled']['gain'], 3, True)} points a row
  (SE {_f(rb['pooled']['se'], 3)}, z {_f(rb['pooled']['z'], 2, True)}), nearly all of it from 2021, when the pick came from 2020 alone.
  The registered rule on its own would pass (better pooled, no season under z -2, `protocol.verdict` path
  "{rb['verdict']['path']}"), but a thin group gets no value of its own and carries and targets share no pooled value to
  borrow. Today's 0.40 stays. What would make it derivable: real weekly rosters (who was in fact a free agent), so
  the team's second back counts as a candidate; with the share-rank proxy he never does, and he is the player
  this sign is about.
- **REC (WR and TE, target share): {rec['decision']['label']}.** The data points
  lower than today's 0.20: pooled gain {_f(rec['pooled']['gain'], 3, True)} points a row (SE {_f(rec['pooled']['se'], 3)}, z {_f(rec['pooled']['z'], 2, True)}), no season
  under z -2, `protocol.verdict` path "{rec['verdict']['path']}". But every season's pick is 0.05, the floor of the row pack
  (an absent teammate needs a 0.05 share to be in it), so the curve never turns down inside the data. The
  registration says a grid edge is never the answer, so no value is adopted and no switch module is written.
  What would make it derivable: rebuild the pack with absent teammates under 0.05 (`rows.MIN_SHARE` to 0), register
  a new primary on a grid from 0.0, and score again. The useful reading meanwhile is the plateau: 0.05 to 0.125.

Season by season, gain in net points per row against today's cut (2026 is one season among six):
- RB: {seasons(rb)}.
- REC: {seasons(rec)}.

Rows the change targets (in at one cut, out at the other), pooled: RB {_f(rb['subset']['gain'], 2, True)} (z {_f(rb['subset']['z'], 2, True)}, n {rb['subset']['n']});
REC {_f(rec['subset']['gain'], 2, True)} (z {_f(rec['subset']['z'], 2, True)}, n {rec['subset']['n']}).

## Lift and hit by share cell (2021-26, surfaced rows)

Cells are 0.025 wide; neighbours under 30 rows are merged and marked. Net lift uses the 2020-26 baseline.

**RB**

{_cells_md(G['RB']['cells'])}

**REC**

{_cells_md(G['REC']['cells'])}

For REC the lift over the no-sign baseline is small from 0.05 to 0.125 (about +0.1 a row) and clear from 0.125 up
(+0.4 to +1.0), apart from one cell at 0.275. For RB no cell stands clear of zero.

### The same, cumulative (every event at or above the cut)

**RB**

{_curve_md(G['RB']['cut_curve'])}

**REC**

{_curve_md(G['REC']['cut_curve'])}

## The no-sign baseline

The same kind of player (top 3 free-agent proxies by our number) in team-weeks with no absent teammate of a 0.10
share or more. Our number is a median, so the mean lift is above zero even with no sign.

**RB**

{_base_md(G['RB'])}

**REC**

{_base_md(G['REC'])}

## The three readings

{reading('RB', rb, prb)}
{reading('REC', rec, prec)}

Today's value is the control and scores exactly 0 (asserted in the run).

## Every variant

Gain = net points per row against today's cut, paired on identical rows, SE clustered by team-game; for
nested_net_hit the gain is in hit rate.

{variant_rows(out)}

- **today (control):** exactly 0 in every season, both groups.
- **nested_net_hit:** on "would start" the sign does not help. Surfaced receivers hit {_pct(G['REC']['lead']['pooled']['today']['hit'])} at today's cut and
  {_pct(G['REC']['lead']['pooled']['derived']['hit'])} at 0.05, against a no-sign baseline of {_pct(G['REC']['baseline_all']['hit']['WR'])} (WR) and {_pct(G['REC']['baseline_all']['hit']['TE'])} (TE). The hit objective's
  proposed cut is {hit_rec['proposed']} for REC (no event reaches it: surface nobody) and {hit_rb['proposed']} for RB; RB has seasons under z -2
  on it ({', '.join(str(b['season']) for b in hit_rb['blocks'])}).
- **pooled_optimum:** in the three readings above. On the hit objective (200 resamples): RB {prb['hit']['optimum']}
  (interval {prb['hit']['interval'][0]} to {prb['hit']['interval'][1]}), REC {prec['hit']['optimum']} (interval {prec['hit']['interval'][0]} to {prec['hit']['interval'][1]}).
- **wr_te_split:** pooled optimum WR {sp['WR']['pooled_optimum']['optimum']} (interval {sp['WR']['pooled_optimum']['interval'][0]} to {sp['WR']['pooled_optimum']['interval'][1]}), TE {sp['TE']['pooled_optimum']['optimum']}
  (interval {sp['TE']['pooled_optimum']['interval'][0]} to {sp['TE']['pooled_optimum']['interval'][1]}). Difference {sp['interaction']['diff']}, SE {sp['interaction']['se']}, z {sp['interaction']['z']}: under 2 SE,
  so one value for WR and TE.
- **absent_any_dnp, fa_below_top3, surfaced_top1, first_game_only:** the same direction for REC under every
  definition (the pick stays on the floor, pooled z +2.0 to +5.3). RB picks move with the definition (0.15, 0.225,
  0.5, 0.45), which is what a thin group looks like.

## Pick-right on close pairs

Our number on each surfaced player against each non-surfaced free-agent proxy at his position in the same
team-week (`pairwise.hit_rate`, close = 3 points), 2021-26.

{_pr_md(out)}

RB has almost no pairs: few teams have a fourth candidate back who played. For REC our ordering is right on
close pairs about as often with the sign as without it; the higher rate at today's cut rests on 107 close pairs.

## Limits

- **Outcome rows are played rows only.** The walk-forward file has no number for a player who did not play, so
  a surfaced player who then sat is missing, from events and baseline alike.
- **2026 covers Weeks 2-12** (where the walk-forward numbers end).
- **The free-agent proxy is share rank, not real rosters.** A candidate is anyone below his team's top 2 by prior
  share. A second back who is on the wire in our league is not a candidate here; a deep-roster stash is.
- **Our number is own_model's walk-forward, not the served Blend.** The Blend's own handling of a teammate out
  could leave less lift on the table than this shows.
- The baseline is "no absent teammate of 0.10 or more", so events from 0.05 to 0.10 sit in the baseline too. Their
  net lift is close to zero partly for that reason.
- A known-out teammate is one whose matrix row says Out, Doubtful or a reserve status, or who has no row. Many
  reserve-list players have a clean row and do not count (the row builder's report); absent_any_dnp is the
  check on that. For REC it points the same way. For RB it does not leave the answer alone: see the review note
  at the end.
- The sum objective rewards volume: a lower cut that adds rows a little over the baseline wins on net points even
  if the page would then show a line on most team-weeks with any absence (2,004 rows against 290 in six seasons).
  Whether the page wants that many lines is a display call the numbers do not make.

## Wiring note (nothing wired)

No derived cut passed, so there is no `scripts/derived_keyshare.py`. If one is adopted later, the readers of
`spikes.KEY_SHARE` are `spikes.key_mates`, `spikes.key_doubts`, `with_without.TGT_KEY` / `CAR_KEY`, `good_stash`,
`go_for_it.KEY_SHARE` and `blend_model.TRIG_KEY_*`. The last is a Blend input pinned by a test: following it
would need a `FIELDS_VERSION` bump and a `blend-train` rebuild, which the owner approves.
"""
    md += mate_md(out)
    OUT_MD.write_text(report2(out) + R1_HEAD + md if "round2" in out else md)
    return md


# ---------------------------------------------------------------- MATE_SHARE (the second idea)

MATE_IDEA = "mate_share_cut"
ALL = 10 ** 6            # the unit is every free-agent-proxy candidate row, not the top 3
MATE = {"grid": [round(0.05 + 0.025 * i, 3) for i in range(15)],      # 0.05 .. 0.40, the registered grid
        "down": [],                                                    # the pack holds no absence under 0.05
        "up": [round(0.45 + 0.05 * i, 2) for i in range(8)],           # the extension above 0.40, to 0.80
        "today": {"RB": 0.30, "REC": 0.15}, "base_s": MIN_S}
MATE_DIAG = ("baseline_s10",
             "Diagnostic, registered before any mate_share_cut row was scored. The primary's method on every "
             "free-agent-proxy candidate row, with the baseline read literally as key_share_cut's: team-week-groups "
             "with no known-out teammate of share >= 0.10 (so the 0.05-0.10 events sit inside the baseline). The "
             "primary, by the task brief, reads the baseline as no known-out teammate of share >= 0.05, because "
             "this grid starts at 0.05 and a baseline holding scored events would be measured against itself.")


class scheme:
    """Run the same helpers under another idea's grid, today's cut and baseline bar; restores on exit."""
    NAMES = ("GRID", "DOWN", "UP", "FULL", "TODAY", "BASE_S")

    def __init__(self, grid, down, up, today, base_s):
        self.new = {"GRID": list(grid), "DOWN": list(down), "UP": list(up),
                    "FULL": list(down) + list(grid) + list(up), "TODAY": dict(today), "BASE_S": base_s}

    def __enter__(self):
        g = globals()
        self.old = {k: g[k] for k in self.NAMES}
        g.update(self.new)
        return self

    def __exit__(self, *a):
        globals().update(self.old)
        return False


def mate_scheme(base_s=None):
    return scheme(MATE["grid"], MATE["down"], MATE["up"], MATE["today"], MATE["base_s"] if base_s is None else base_s)


def mate_register():
    reg = P.Registry(REG)
    reg.register(MATE_IDEA, MATE_DIAG[0], MATE_DIAG[1], primary=False)
    print("registered", MATE_IDEA, MATE_DIAG[0], "| primary:", reg.primary(MATE_IDEA))


def mate_group(rows, group, entry=None, sound=SOUND):
    """One group under the scheme in force: ({tables}, {variant: result}). Every candidate row is a unit."""
    base = view(rows, group)
    sr = surfaced(base, ALL)
    positions = sorted({r["pos"] for r in sr})
    b_all = baseline(sr, ALL_SEASONS)
    prim = score_variant(base, group, keep=ALL)
    kw = {} if entry is None else {"registry_entry": entry}
    ver = P.verdict(prim["per_season"], subset=prim["subset"], sound=sound, **kw)
    thin = prim["n_surfaced_s10"] < THIN
    bs = prim["_bs"]
    g = {"baseline_all": b_all, "baseline_by_season": {y: baseline(sr, [y]) for y in ALL_SEASONS},
         "thin": thin, "n_rows_s10": prim["n_surfaced_s10"], "n_rows_events": sum(1 for r in sr if r["s"] >= MIN_S - EPS),
         "n_rows_all": len(sr), "lead": lead_table(sr, group, prim["cuts"], bs), "cells": cell_table(sr, b_all),
         "cut_curve": cut_curve(sr, b_all)}
    v = {"nested_net_lift": dict(_strip(prim), verdict=ver, decision=decide(prim, ver, thin),
                                 nested_baselines={y: bs[y] for y in SEASONS})}
    t = TODAY[group]
    scored = [r for r in sr if r["season"] in SEASONS and r["s"] >= MIN_S - EPS]
    ctl = paired(scored, t, t, b_all)
    pc = P.pooled(ctl)
    assert pc["gain"] == 0.0 and all(c["gain"] == 0.0 and c["sum"] == 0.0 for c in ctl.values()), "control not 0"
    v["today"] = {"cut": t, "per_season": ctl, "pooled": pc,
                  "surfaced": summary([r for r in scored if r["s"] >= t - EPS], b_all)}
    v["nested_net_hit"] = _strip(score_variant(base, group, key="hit", keep=ALL))
    po = dict(bootstrap(sr, positions)["all"])
    po.pop("picks")
    po.update(today=t, today_in_interval=po["interval"][0] - EPS <= t <= po["interval"][1] + EPS,
              today_on_plateau=t in po["plateau"], in_sample=True, hit=_pooled_hit(sr, positions))
    v["pooled_optimum"] = po
    return g, v


def mate(record=False):
    pack, sha = load()
    rows = pack["rows"]
    reg = P.Registry(REG)
    entry = reg.entry(MATE_IDEA, "nested_net_lift")
    assert reg.entry(MATE_IDEA, MATE_DIAG[0]), "register the baseline diagnostic first (score.py mate-register)"
    M = {"input_sha256": sha, "grid": MATE["grid"], "full_grid": MATE["down"] + MATE["grid"] + MATE["up"],
         "today": MATE["today"], "base_s": MATE["base_s"], "boot": BOOT, "seed": SEED, "groups": {},
         "unit": "every free-agent-proxy candidate row (below the team's top 2 of the group), any rank by our number"}
    variants = defaultdict(dict)
    with mate_scheme():
        for group in ("RB", "REC"):
            g, v = mate_group(rows, group, entry)
            M["groups"][group] = g
            for name, res in v.items():
                variants[name][group] = res
    with mate_scheme(base_s=0.10):
        for group in ("RB", "REC"):
            variants[MATE_DIAG[0]][group] = _strip(score_variant(view(rows, group), group, keep=ALL))
    M["variants"] = variants
    if record:
        for name, res in variants.items():
            reg.record(MATE_IDEA, name, _compact(res))
    out = json.loads(OUT_JSON.read_text())
    out["mate_share"] = json.loads(json.dumps(M, sort_keys=True, default=str))
    OUT_JSON.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    return out


# The reading of the numbers, written after the scores were recorded (the tables above and below are generated).
MATE_NOTES = """### What the numbers say

- **RB is thin and flat.** 172 candidate rows at a share of 0.10 or more in seven seasons (the bar is about 300)
  and 59 at today's cut in 2021-26. Every grid value is within 1 SE of the best (the plateau is the whole grid),
  the pooled optimum is the floor and the walk-forward pick moves from 0.05 to 0.375. The registered rule alone
  would pass on the sound path (z +1.54, worst season z -0.8), but nearly all of the gain is 2021, whose cut and
  baseline come from 2020 alone (the 2020 RB baseline is -1.47 against +0.7 to +1.4 in later seasons). As for
  KEY_SHARE, a thin group gets no value.
- **REC points below 0.15 but cannot say how far.** Every season's pick is 0.05, the row pack's floor, and an
  edge is never an answer. Per row, the net lift is +0.05 to +0.15 in the cells from 0.05 to 0.125 and +0.3 to
  +0.7 in the cells from 0.125 to 0.275 (cell table): the step in lift per row is at 0.125, one grid step under
  today's 0.15. The sum objective takes the lower cells because they are a little over the baseline and many
  (3,350 rows at 0.05 against 1,087 at 0.15 in six seasons).
- **The sign marks players who beat our number, not players who would start.** On the hit objective no cut
  gains for REC (z +0.40) and RB loses (z -1.13, with 2024 at z -7.3 on 24 rows). Candidates at today's REC cut
  start 8.6% of the time, about what the same players do with no teammate out (baseline table).
- **The baseline reading changes nothing.** With the first idea's 0.10 bar (`baseline_s10`) the picks are the
  same and the pooled z is +2.47 (REC) and +1.43 (RB).
- **Two baselines appear in the tables.** The lead tables net each season against its own nested baseline; the
  cell and cut tables use the pooled 2020-26 baseline. That is why RB at today's cut reads +0.64 net in the lead
  table and -0.12 in the cut table: the 2021 rows are netted against 2020's low baseline.
- **To make REC derivable:** rebuild the pack with absent shares under 0.05 (`rows.MIN_SHARE` to 0) and register
  a new primary on a grid from 0.0, for both cuts at once. A per-row objective with a minimum n would also answer
  the volume question the sum objective leaves open.
- **Nothing is wired.** No cut passed for either constant, so there is no `scripts/derived_keyshare.py`. The
  reader of `spikes.MATE_SHARE` is `spikes.triggers`' mates filter (the `mate_out` sign); `spikes.py` is unchanged.
"""


def mate_md(out):
    M = out.get("mate_share")
    if not M:
        return ""
    V, G = M["variants"], M["groups"]
    L = ["", "## MATE_SHARE", "",
         "`spikes.MATE_SHARE` (today RB 0.30 of carries, WR and TE 0.15 of targets) is the out teammate's share at "
         "which a candidate in Players to gamble on gets the \"teammate out\" sign (`spikes.triggers`' mates filter). "
         "Registered as `mate_share_cut` in the same commit as the first idea, before any row was built.", "",
         f"- **Unit:** {M['unit']}; s is the largest known-out same-group teammate share.",
         f"- **Grid:** {M['grid'][0]} to {M['grid'][-1]} step 0.025, extended up to {M['full_grid'][-1]}. There is no "
         "extension down: the row pack holds no absence under 0.05, so a pick of 0.05 is an edge and never an answer.",
         f"- **Baseline:** the same candidates in team-week-groups with no known-out teammate of share {M['base_s']} "
         "or more (the rows allow it: every absence in the pack is 0.05 or more, so these are the team-weeks with no "
         "known absence at all). The first idea's 0.10 bar would put this grid's 0.05 to 0.10 events inside their own "
         "baseline. The literal 0.10 reading is the diagnostic `baseline_s10`, registered before scoring.",
         "- **Scoring:** as the first idea: nested walk-forward pick (2020 warm-up), paired against today's cut on "
         "identical rows (every candidate row of an event with a known-out share of 0.05 or more), SE clustered by "
         "team-game, `protocol.verdict` with `protocol.season_check`.", "", "### Verdict", ""]
    for g in ("RB", "REC"):
        v, Gg = V["nested_net_lift"][g], G[g]
        ps = v["per_season"]
        ys = sorted(ps, key=int)
        sub = v.get("subset") or {}
        L.append(
            f"- **{g}: {v['decision']['label']}.** Today {v['today']}; walk-forward pick {v['proposed']}"
            f"{' (edge)' if v['proposed_edge'] else ''} (by season {', '.join(str(v['cuts'][y]) for y in sorted(v['cuts'], key=int))}). "
            f"Pooled gain {_f(v['pooled']['gain'], 3, True)} net points a row (SE {_f(v['pooled']['se'], 3)}, "
            f"z {_f(v['pooled']['z'], 2, True)}); season z {', '.join(_f(ps[y]['z'], 1, True) for y in ys)} "
            f"({sum(ps[y]['n_diff'] for y in ys)} of {sum(ps[y]['n'] for y in ys)} rows change). Rows that change: "
            f"{_f(sub.get('gain'), 2, True)} (z {_f(sub.get('z'), 2, True)}, n {sub.get('n', '-')}). "
            f"`protocol.verdict`: adopt {v['verdict'].get('adopt')}, path {v['verdict'].get('path')}; seasons below z -2: "
            f"{v['blocks'] or 'none'}. Candidate rows 2020-26: {Gg['n_rows_all']} in all, {Gg['n_rows_events']} in events, "
            f"{Gg['n_rows_s10']} at a share of 0.10 or more{' (thin: under 300)' if Gg['thin'] else ''}.")
    if MATE_NOTES:
        L += ["", MATE_NOTES.strip()]
    L += ["", "### Lead tables (candidate player-weeks 2021-26)", "",
          "hit = would start in a 12-team PPR lineup; lift = actual minus our number; net = lift minus the no-sign "
          "baseline. Seasons with under 30 rows on either side are merged.", "",
          tables(M, what="candidates"), "### The three readings", ""]
    for g in ("RB", "REC"):
        v, po = V["nested_net_lift"][g], V["pooled_optimum"][g]
        L.append(
            f"- **{g}.** Walk-forward pick **{v['proposed']}**{' (edge)' if v['proposed_edge'] else ''}. Pooled optimum "
            f"2021-26 **{po['optimum']}**{' (edge)' if po['edge'] else ''}, team-season bootstrap interval "
            f"{po['interval'][0]} to {po['interval'][1]} ({M['boot']} resamples). Plateau centre **{po['plateau_centre']}** "
            f"({po['plateau'][0]} to {po['plateau'][-1]}, {len(po['plateau'])} of {len(M['full_grid'])} grid values within "
            f"1 SE of the best). Today's {po['today']} is {'inside' if po['today_in_interval'] else 'outside'} the interval "
            f"and {'on' if po['today_on_plateau'] else 'off'} the plateau. On the hit objective the pooled optimum is "
            f"{po['hit']['optimum']} (interval {po['hit']['interval'][0]} to {po['hit']['interval'][1]}, {po['hit']['boots']} resamples).")
    L += ["", "### Every variant", "",
          "| Variant | Group | Cuts 2021..26 | Proposed | Pooled gain | SE | z | Seasons z (2021..26) | Rows changed |",
          "|---|---|---|---|---|---|---|---|---|"]
    for name in ("nested_net_lift", "nested_net_hit", "baseline_s10"):
        for g in ("RB", "REC"):
            L.append(_vline(name, g, V[name][g]))
    L += ["", "`today` (the control) scores exactly 0 in every season for both groups (asserted in the run). "
          "`nested_net_hit` gains are in hit-rate points a row; the others in net fantasy points a row. "
          "`pooled_optimum` is the three-readings list above.", ""]
    for g in ("RB", "REC"):
        L += [f"### {g}: by share cell (2021-26; neighbours under 30 rows merged)", "", _cells_md(G[g]["cells"]), "",
              f"### {g}: every candidate at or above each cut (2021-26)", "", _curve_md(G[g]["cut_curve"]), "",
              f"### {g}: the no-sign baseline (no known-out teammate of share {M['base_s']} or more)", "", _base_md(G[g]), ""]
    L += ["## Close-out: both cuts", "",
          "| Constant | Group | Today | Walk-forward pick | Pooled gain (net points a row) | z | Worst season z | Rows 0.10+ (2020-26) | Verdict |",
          "|---|---|---|---|---|---|---|---|---|"]
    for nm, VV, GG, nk in (("KEY_SHARE", out["variants"], out["groups"], "n_surfaced_s10"), ("MATE_SHARE", V, G, "n_rows_s10")):
        for g in ("RB", "REC"):
            v = VV["nested_net_lift"][g]
            zs = [d["z"] for d in v["per_season"].values() if d.get("z") is not None]
            L.append(f"| {nm} | {g} | {v['today']} | {v['proposed']}{' (edge)' if v['proposed_edge'] else ''} | "
                     f"{_f(v['pooled']['gain'], 3, True)} | {_f(v['pooled']['z'], 2, True)} | {_f(min(zs), 1, True)} | "
                     f"{GG[g][nk]} | {v['decision']['label']} |")
    L += ["", "Every variant registered in `reports/registry/key_share.jsonl` has a result line (15 registered: 10 for "
          "`key_share_cut`, 5 for `mate_share_cut`). Both controls score exactly 0. Today's four values stand.", ""]
    L += PM_REVIEW
    return "\n".join(L) + "\n"


# Project review, 24 Dec 2026: fixed text appended to the report (no number here is computed; each is quoted from
# the json this file writes and was checked against it at review).
PM_REVIEW = [
    "## Review note (project manager, 24 Dec 2026)", "",
    "Checked: the run reproduces `reports/research_key_share.json` and this report byte for byte from the frozen "
    "pack; 15 registrations and 15 results in the registry, one primary per idea; 29 tests pass with numpy hidden; "
    "`spikes.py` is unchanged and there is no switch module.", "",
    "- **What `protocol.verdict` says, and what was decided.** All four primaries return adopt True with no season "
    "below z -2 (KEY RB sound, KEY REC small win, MATE RB sound, MATE REC small win). None is adopted, on two rulings "
    "that sit beside the verdict: an edge of the data is never the answer (both REC cuts; in the registration), and "
    "a thin group gets no value (both RB cuts; the registration names a group thin, the no-value consequence was "
    "the scorer's ruling, written in `score.py` before scoring). The owner may overrule the second.",
    "- **The would-start test fails at every cut.** Surfaced receivers start 10.3% of the time at today's cut and "
    "13.9% at 0.05; the same kind of player with no teammate out starts 12.1% (WR) and 20.6% (TE). The sign finds "
    "players who beat our number by about half a point, not starters. Pick-right on close pairs is 69.6% at "
    "today's cut (107 pairs), 64.3% at 0.05 (700) and 62.9% with no sign (2,497).",
    "- **RB is thin partly because of the known-out rule.** Reserve-list players with a clean matrix row do not "
    "count as out (450 of 910 did-not-play absences of share 0.10 or more). Counting every did-not-play "
    "(`absent_any_dnp`) gives RB 393 surfaced rows at 0.10 or more, over the 300 bar, picks of 0.05 to 0.15 and a "
    "pooled gain of +1.056 a row (z +6.34, no season below +0.7). That reading is not point-in-time (gameday "
    "inactives are known 90 minutes before kickoff, healthy scratches not at all), so it is a diagnostic only, "
    "but it says today's RB 0.40 is more likely too high than right.",
    "- **Next run (one registration for both constants):** count a reserve-list roster status as known out, "
    "rebuild the pack with absent shares from 0, grid from 0.0, and a per-row objective with a minimum n beside "
    "the sum.", ""]


# ================================================================ round 2 (scripts/dev/keyshare/reg2.py, binding)
# Scores ideas key_share_cut_r2 and mate_share_cut_r2 on the round-2 pack (rows.py build2). Round-1 code above is
# unchanged; these functions only read its pure helpers (tie_median, net, _clustered, _sd, merge_cells, _of).

PACK2 = ROOT / "reports" / "research_key_share" / "rows_r2.json.gz"
GRID2 = [round(0.05 + 0.025 * i, 3) for i in range(19)]          # 0.05 .. 0.50, reg2.GRID
MIN_N2 = {"REC": 100, "RB": 60}                                  # reg2.MIN_N
NOSIGN2 = 0.05                                                   # no sign: no known-out teammate of 0.05+
KEY2, MATE2 = "key_share_cut_r2", "mate_share_cut_r2"
TODAY2 = {KEY2: {"RB": 0.40, "REC": 0.20}, MATE2: {"RB": 0.30, "REC": 0.15}}
KEEP2 = {KEY2: KEEP, MATE2: None}                                # KEY: top 3 by our number; MATE: every eligible row
RULES2 = {"r2": ("s_known", "share_rank"), "r1": ("s_known_r1", "share_rank_r1"), "any": ("s_any", "share_rank_any")}
R2_READINGS = [
    "Each season's comparison bootstraps the group's team-weeks (season, week, team: the team-game for one group) "
    "within the season, 1,000 resamples, seed 20261224 per comparison; a resample in which either set is empty is "
    "dropped (boot_used says how many were kept).",
    "A season whose derived cut equals today's cut scores gain 0, SE 0, z 0 (a tie, as the control).",
    "Pooled optimum: in-sample, 2020-26 cap and 2020-26 no-sign baseline held fixed; the curve and the minimum n "
    "read on 2021-26 surfaced rows; the bootstrap resamples team-seasons (season, team), the pick re-made with the "
    "minimum n in each resample (resamples with no eligible cut dropped); interval = 2.5th and 97.5th percentiles "
    "(nearest rank) of the picks; plateau = eligible grid values whose mean is within 1 SE of the best mean, SE = "
    "the bootstrap SD of the mean at the best cut; centre = their median, lower of two middles.",
    "Lead table: pooled = row-pooled over 2021-26, each season at its own served cut with its own nested cap and "
    "baseline. Net lift = lift minus that season's nested no-sign baseline by position.",
    "Pick-right (KEY): each surfaced row against each non-surfaced eligible row of the same position and team-week "
    "(rank 4+ by our number), events with s >= the cut; no sign: the same pairing in team-weeks with s < 0.05.",
    "Pick-right (MATE): every eligible row is surfaced, so each sign row (s >= the cut) is paired with each "
    "same-position no-sign eligible row (s < 0.05) of the same season and week on other teams; no sign = pairs of "
    "no-sign eligible rows of the same position and week from different teams.",
    "sum_objective and min_n_half_double are compared with today's cut by the primary's difference of means, so "
    "their gains read on the same scale; sum_objective has no minimum n (round 1's objective), same grid, same tie "
    "rule, no edge rule.",
    "wr_te_split: surfaced = the top 3 of all REC eligible rows (position not used in the ranking), then split by "
    "the surfaced player's position; each position's nested pick has the minimum n 100; separate only if the "
    "pooled optima differ by more than 2 SE of the paired bootstrap difference (same team-season draws).",
    "r1_absence and absent_any_dnp use the pack's s_known_r1 / share_rank_r1 and s_any / share_rank_any, with the "
    "same nested starters' cap (the cap does not depend on the absence rule).",
    "The verdict's 2-SE path is closed (protocol.pooled needs an error base; mae_a/mae_b are 0 for a display cut, "
    "as round 1); small-win and sound paths stay open.",
]


def load2(path=PACK2):
    raw = Path(path).read_bytes()
    return json.loads(gzip.decompress(raw)), hashlib.sha256(raw).hexdigest()


def r2_cap(tws, group, seasons):
    """CAP(group): the 75th percentile of the weekly starters' prior share in the seasons given (rows.py)."""
    import rows as R
    return R.cap75(R.starters_shares(tws, group, set(seasons)))


def r2_rows(tws, group, cap, rule="r2", keep=KEEP, seasons=None):
    """reg2's eligible rows of one group, one absence rule and one cap (a value or {season: cap}), ranked by our
    number within the team-week; "surf": KEY's top `keep`, or every row when keep is None (MATE)."""
    import rows as R
    sf, rf = RULES2[rule]
    out = []
    for t in tws:
        if t["group"] != group or (seasons is not None and t["season"] not in seasons):
            continue
        for i, p in enumerate(R.eligible2(t, _of(cap, t["season"]), rf), 1):
            out.append({"season": t["season"], "week": t["week"], "team": t["team"], "pos": p["pos"],
                        "gsis": p["gsis"], "s": t[sf] or 0.0, "our": p["our"], "actual": p["actual"],
                        "lift": p["actual"] - p["our"], "hit": float(p["hit"]), "rank": i,
                        "surf": keep is None or i <= keep})
    return out


def r2_baseline(sr):
    """b(pos), h(pos): mean lift and hit rate of the surfaced rows given in team-weeks with s < 0.05."""
    acc = defaultdict(lambda: [0.0, 0.0, 0])
    for r in sr:
        if r["s"] < NOSIGN2 - EPS:
            a = acc[r["pos"]]
            a[0] += r["lift"]
            a[1] += r["hit"]
            a[2] += 1
    return {"lift": {p: a[0] / a[2] for p, a in acc.items()}, "hit": {p: a[1] / a[2] for p, a in acc.items()},
            "n": {p: a[2] for p, a in acc.items()}}


def r2_curve(sr, b, grid=None):
    """{c: {n, m (mean net lift), sum, hit, lift}} over surfaced rows with s >= c."""
    out = {}
    for c in GRID2 if grid is None else grid:
        xs = [r for r in sr if r["s"] >= c - EPS]
        n = len(xs)
        ns = [net(r, b) for r in xs]
        out[c] = {"n": n, "sum": sum(ns), "m": sum(ns) / n if n else None,
                  "hit": sum(r["hit"] for r in xs) / n if n else None,
                  "lift": sum(r["lift"] for r in xs) / n if n else None}
    return out


def r2_pick(cv, min_n, objective="mean", grid=None):
    """The registered pick: argmax of the mean net lift among cuts with n >= min_n (objective "sum": round 1's
    summed net lift, no minimum n). Ties: median of the tied values, lower of two middles. None: no eligible cut."""
    grid = GRID2 if grid is None else grid
    if objective == "sum":
        elig = list(grid)
        vals = [cv[c]["sum"] for c in elig]
    else:
        elig = [c for c in grid if cv[c]["n"] and cv[c]["n"] >= min_n]
        vals = [cv[c]["m"] for c in elig]
    return tie_median(elig, vals) if elig else None


def r2_surf(tws, group, cap, rule, keep, seasons, pos=None):
    return [r for r in r2_rows(tws, group, cap, rule, keep, set(seasons)) if r["surf"] and (pos is None or r["pos"] == pos)]


def r2_nested(tws, group, keep, today, rule="r2", min_n=None, objective="mean", pos=None, seasons=SEASONS):
    """{Y: {cut, served_today, cap, b, n_at_cut}}: Y's cap, baseline and cut read on seasons < Y only."""
    min_n = MIN_N2[group] if min_n is None else min_n
    out = {}
    for y in seasons:
        train = [s for s in ALL_SEASONS if s < y]
        cap = r2_cap(tws, group, train)
        sr = r2_surf(tws, group, cap, rule, keep, train, pos)
        b = r2_baseline(sr)
        cv = r2_curve(sr, b)
        cut = r2_pick(cv, min_n, objective)
        out[y] = {"cut": today if cut is None else cut, "served_today": cut is None, "cap": cap, "b": b,
                  "n_at_cut": None if cut is None else cv[cut]["n"], "n_train": len(sr)}
    return out


def r2_compare(rows_y, cut_a, cut_b, b, n_boot=BOOT, seed=SEED):
    """One season: gain = mean net lift of rows with s >= cut_b minus the same with s >= cut_a; SE by bootstrap of
    team-weeks; n = rows in either set; n 0 when either set is empty. gain + = cut_b better."""
    A = [r for r in rows_y if r["s"] >= cut_a - EPS]
    B = [r for r in rows_y if r["s"] >= cut_b - EPS]
    n = sum(1 for r in rows_y if r["s"] >= min(cut_a, cut_b) - EPS)
    base = {"mae_a": 0.0, "mae_b": 0.0, "n_a": len(A), "n_b": len(B)}
    if not A or not B:
        return dict(base, gain=0.0, se=None, z=None, n=0, empty="today" if not A else "derived")
    if cut_a == cut_b:
        return dict(base, gain=0.0, se=0.0, z=0.0, n=n, boot_used=0)
    gain = sum(net(r, b) for r in B) / len(B) - sum(net(r, b) for r in A) / len(A)
    cl = defaultdict(lambda: [0.0, 0, 0.0, 0])
    for r in rows_y:
        k = (r["season"], r["week"], r["team"])
        d = net(r, b)
        if r["s"] >= cut_a - EPS:
            cl[k][0] += d
            cl[k][1] += 1
        if r["s"] >= cut_b - EPS:
            cl[k][2] += d
            cl[k][3] += 1
    keys = [cl[k] for k in sorted(cl)]
    rng, gs = random.Random(seed), []
    for _ in range(n_boot):
        sa = na = sb = nb = 0
        for _ in range(len(keys)):
            v = keys[rng.randrange(len(keys))]
            sa += v[0]; na += v[1]; sb += v[2]; nb += v[3]
        if na and nb:
            gs.append(sb / nb - sa / na)
    se = _sd(gs)
    z = (0.0 if gain == 0 else None) if se == 0 else gain / se
    return dict(base, gain=round(gain, 5), se=round(se, 5), z=None if z is None else round(z, 2), n=n,
                boot_used=len(gs))


def r2_targeted(rows, today, cuts, bs):
    """Rows in one set only, pooled over 2021-26: + net if the derived cut adds them, - net if it drops them;
    SE clustered by team-game (score._clustered)."""
    ds = []
    for r in rows:
        y = r["season"]
        ia, ib = r["s"] >= today - EPS, r["s"] >= cuts[y] - EPS
        if ia != ib:
            ds.append(((y, r["week"], r["team"]), (int(ib) - int(ia)) * net(r, bs[y])))
    return _clustered(ds)


def r2_score(tws, group, idea, rule="r2", min_n=None, objective="mean", pos=None, entry=None, sound=None):
    """Nested picks, per-season comparison with today's cut, pooled, targeted rows, verdict, the 2020-26 pick."""
    today, keep = TODAY2[idea][group], KEEP2[idea]
    nest = r2_nested(tws, group, keep, today, rule, min_n, objective, pos)
    per, scored = {}, []
    for y in SEASONS:
        sr = r2_surf(tws, group, nest[y]["cap"], rule, keep, [y], pos)
        scored += sr
        per[y] = r2_compare(sr, today, nest[y]["cut"], nest[y]["b"])
    cuts = {y: nest[y]["cut"] for y in SEASONS}
    bs = {y: nest[y]["b"] for y in SEASONS}
    targeted = r2_targeted(scored, today, cuts, bs)
    pooled = P.pooled(per)
    blocks = P.season_check(per)
    ver = P.verdict(per, subset=targeted, sound=sound, registry_entry=entry)
    all_n = r2_nested(tws, group, keep, today, rule, min_n, objective, pos, seasons=(P.CURRENT + 1,))[P.CURRENT + 1]
    proposed = cuts[P.CURRENT]
    adopt = bool(proposed != today and pooled["gain"] > 0 and ver["adopt"] and not blocks)
    return {"today": today, "cuts": cuts, "served_today": [y for y in SEASONS if nest[y]["served_today"]],
            "caps": {y: round(nest[y]["cap"], 4) for y in SEASONS},
            "n_at_cut": {y: nest[y]["n_at_cut"] for y in SEASONS}, "n_train": {y: nest[y]["n_train"] for y in SEASONS},
            "proposed": proposed, "pick_2020_26": all_n["cut"], "pick_2020_26_served_today": all_n["served_today"],
            "per_season": per, "pooled": pooled, "targeted": targeted, "blocks": blocks,
            "no_comparison": [y for y in SEASONS if not per[y]["n"]],
            "verdict": {k: ver.get(k) for k in ("adopt", "path", "two_se", "small_win", "reasons", "season_block",
                                                 "wins_or_ties", "seasons_needed", "registry", "rule", "watch")},
            "adopt": adopt, "min_n": MIN_N2[group] if min_n is None else min_n, "objective": objective, "rule": rule,
            "baselines": {y: {k: {p: round(v, 4) for p, v in d.items()} for k, d in bs[y].items()} for y in SEASONS},
            "_nest": nest}


def _rate(xs, key):
    return round(sum(r[key] for r in xs) / len(xs), 4) if xs else None


def _stats(xs, bs):
    return {"n": len(xs), "lift": None if not xs else round(sum(r["lift"] for r in xs) / len(xs), 3),
            "net": None if not xs else round(sum(net(r, _of(bs, r["season"])) for r in xs) / len(xs), 3),
            "hit": _rate(xs, "hit")}


def _pr(pairs):
    import pairwise
    h = pairwise.hit_rate(pairs, close=CLOSE)
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in h.items()}


def r2_pairs(rows_y, cut, idea, sign=True):
    """Pick-right pairs of one season's eligible rows (see R2_READINGS)."""
    pairs = []
    on = (lambda r: r["s"] >= cut - EPS) if sign else (lambda r: r["s"] < NOSIGN2 - EPS)
    if idea == KEY2:
        by = defaultdict(list)
        for r in rows_y:
            if on(r):
                by[(r["season"], r["week"], r["team"])].append(r)
        for k in sorted(by):
            top = [r for r in by[k] if r["surf"]]
            rest = [r for r in by[k] if not r["surf"]]
            for a in top:
                for c in rest:
                    if a["pos"] == c["pos"]:
                        g = k + (a["gsis"], c["gsis"])
                        pairs += [(g, a["our"], a["actual"]), (g, c["our"], c["actual"])]
        return pairs
    nos = defaultdict(list)
    for r in rows_y:
        if r["s"] < NOSIGN2 - EPS:
            nos[(r["season"], r["week"], r["pos"])].append(r)
    if sign:
        for a in rows_y:
            if a["s"] >= cut - EPS:
                for c in nos.get((a["season"], a["week"], a["pos"]), ()):
                    if c["team"] != a["team"]:
                        g = (a["season"], a["week"], a["team"], a["gsis"], c["team"], c["gsis"])
                        pairs += [(g, a["our"], a["actual"]), (g, c["our"], c["actual"])]
        return pairs
    for k in sorted(nos):
        xs = nos[k]
        for i in range(len(xs)):
            for j in range(i + 1, len(xs)):
                a, c = xs[i], xs[j]
                if a["team"] != c["team"]:
                    g = k + (a["team"], a["gsis"], c["team"], c["gsis"])
                    pairs += [(g, a["our"], a["actual"]), (g, c["our"], c["actual"])]
    return pairs


def r2_lead(tws, group, idea, prim):
    """Lead table: derived (served per season), today's cut, no sign; pooled 2021-26 and each season."""
    today, keep, nest = TODAY2[idea][group], KEEP2[idea], prim["_nest"]
    bs = {y: nest[y]["b"] for y in SEASONS}
    sets = {"derived": [], "today": [], "no_sign": []}
    pairs = {k: [] for k in sets}
    per = {k: {} for k in sets}
    for y in SEASONS:
        rows_y = r2_rows(tws, group, nest[y]["cap"], "r2", keep, {y})
        sr = [r for r in rows_y if r["surf"]]
        cy = {"derived": nest[y]["cut"], "today": today}
        for k in sets:
            xs = [r for r in sr if r["s"] < NOSIGN2 - EPS] if k == "no_sign" else [r for r in sr if r["s"] >= cy[k] - EPS]
            ps = r2_pairs(rows_y, cy.get(k, 0.0), idea, sign=k != "no_sign")
            sets[k] += xs
            pairs[k] += ps
            per[k][y] = dict(_stats(xs, bs), cut=cy.get(k), pick_right=_pr(ps))
    return {k: {"pooled": dict(_stats(sets[k], bs), pick_right=_pr(pairs[k])), "seasons": per[k]} for k in sets}


def r2_insample(tws, group, idea, rule="r2", pos=None):
    """2020-26 cap and baseline; the scored 2021-26 surfaced rows; and (all-season surfaced rows)."""
    keep = KEEP2[idea]
    cap = r2_cap(tws, group, ALL_SEASONS)
    sr_all = r2_surf(tws, group, cap, rule, keep, ALL_SEASONS, pos)
    b = r2_baseline(sr_all)
    return cap, b, [r for r in sr_all if r["season"] in SEASONS]


def r2_curve_table(sr, b):
    cv = r2_curve(sr, b)
    out = {}
    for c in GRID2:
        d = cv[c]
        out[c] = {"n": d["n"], "m": None if d["m"] is None else round(d["m"], 3), "sum": round(d["sum"], 2),
                  "hit": None if d["hit"] is None else round(d["hit"], 4),
                  "lift": None if d["lift"] is None else round(d["lift"], 3),
                  "n_by_season": {y: sum(1 for r in sr if r["season"] == y and r["s"] >= c - EPS) for y in SEASONS}}
    return out


def r2_cells(sr, b):
    """0.025-wide share cells [c, c + 0.025) from 0.05 (the last 0.50+), neighbours under 30 rows merged."""
    edges = GRID2 + [math.inf]
    cells = [[r for r in sr if edges[i] - EPS <= r["s"] < edges[i + 1] - EPS] for i in range(len(GRID2))]
    out = []
    for i, j in merge_cells([len(c) for c in cells]):
        xs = [r for c in cells[i:j + 1] for r in c]
        out.append(dict(_stats(xs, b), lo=edges[i], hi=None if edges[j + 1] == math.inf else edges[j + 1]))
    return out


def _units(sr, b):
    """{(season, team): [[sum net, n] per grid cut]}."""
    u = defaultdict(lambda: [[0.0, 0] for _ in GRID2])
    for r in sr:
        d = net(r, b)
        v = u[(r["season"], r["team"])]
        for i, c in enumerate(GRID2):
            if r["s"] >= c - EPS:
                v[i][0] += d
                v[i][1] += 1
    return u


def _opt_from(tot, min_n):
    cv = {c: {"n": tot[i][1], "m": tot[i][0] / tot[i][1] if tot[i][1] else None, "sum": tot[i][0]}
          for i, c in enumerate(GRID2)}
    return r2_pick(cv, min_n), cv


def _pct_rank(xs, q):
    xs = sorted(xs)
    return xs[max(0, min(len(xs) - 1, math.ceil(q * len(xs)) - 1))] if xs else None


def r2_pooled_opt(srs, b, min_n, n_boot=BOOT, seed=SEED):
    """srs: {name: rows}. In-sample optimum per name, team-season bootstrap with shared draws (paired)."""
    keys = sorted({(r["season"], r["team"]) for xs in srs.values() for r in xs})
    us = {k: _units(xs, b) for k, xs in srs.items()}
    out = {}
    for k in srs:
        tot = [[sum(us[k][u][i][0] for u in us[k]), sum(us[k][u][i][1] for u in us[k])] for i in range(len(GRID2))]
        best, cv = _opt_from(tot, min_n)
        out[k] = {"optimum": best, "m": {c: None if cv[c]["m"] is None else round(cv[c]["m"], 3) for c in GRID2},
                  "picks": [], "ms": []}
    rng = random.Random(seed)
    for _ in range(n_boot):
        draw = [keys[rng.randrange(len(keys))] for _ in keys]
        for k in srs:
            tot = [[0.0, 0] for _ in GRID2]
            for u in draw:
                v = us[k].get(u)
                if v:
                    for i in range(len(GRID2)):
                        tot[i][0] += v[i][0]
                        tot[i][1] += v[i][1]
            p, cv = _opt_from(tot, min_n)
            out[k]["picks"].append(p)
            best = out[k]["optimum"]
            out[k]["ms"].append(None if best is None else cv[best]["m"])
    for k, o in out.items():
        picks = [p for p in o["picks"] if p is not None]
        best = o["optimum"]
        se = _sd([m for m in o["ms"] if m is not None])
        o["interval"] = [_pct_rank(picks, 0.025), _pct_rank(picks, 0.975)]
        o["boot_used"] = len(picks)
        o["se_best"] = round(se, 4)
        if best is not None:
            tot = [[sum(us[k][u][i][0] for u in us[k]), sum(us[k][u][i][1] for u in us[k])] for i in range(len(GRID2))]
            elig = [c for i, c in enumerate(GRID2) if tot[i][1] and tot[i][1] >= min_n]
            mb = tot[GRID2.index(best)][0] / tot[GRID2.index(best)][1]
            plateau = [c for c in elig if tot[GRID2.index(c)][0] / tot[GRID2.index(c)][1] >= mb - se - 1e-12]
            o["plateau"] = plateau
            o["plateau_centre"] = plateau[(len(plateau) - 1) // 2]
            o["m_best"] = round(mb, 3)
        else:
            o["plateau"], o["plateau_centre"], o["m_best"] = [], None, None
    return out


def _pub(v):
    return {k: x for k, x in v.items() if not k.startswith("_")}


def r2_group(tws, group, idea, reg):
    """Every registered round-2 variant of one idea for one group."""
    import reg2
    sound = reg2.SOUND
    today = TODAY2[idea][group]
    V = {}
    prim = r2_score(tws, group, idea, entry=reg.entry(idea, "nested_mean_net_lift"), sound=sound)
    lead = r2_lead(tws, group, idea, prim)
    V["nested_mean_net_lift"] = dict(_pub(prim), lead=lead)
    # control: today against itself, exactly 0
    nest = prim["_nest"]
    ctl = {y: r2_compare(r2_surf(tws, group, nest[y]["cap"], "r2", KEEP2[idea], [y]), today, today, nest[y]["b"])
           for y in SEASONS}
    pc = P.pooled(ctl)
    assert pc["gain"] == 0.0 and all(c["gain"] == 0.0 for c in ctl.values()), "control not 0"
    V["today"] = {"cut": today, "per_season": ctl, "pooled": pc, "lead": lead["today"]}
    V["no_sign"] = {"lead": lead["no_sign"]}
    cap, b, sr = r2_insample(tws, group, idea)
    po = r2_pooled_opt({"all": sr}, b, MIN_N2[group])["all"]
    po.pop("picks"); po.pop("ms")
    po.update(today=today, today_in_interval=None if None in po["interval"] else po["interval"][0] - EPS <= today <= po["interval"][1] + EPS,
              today_on_plateau=today in po["plateau"], cap_2020_26=round(cap, 4), in_sample=True)
    V["pooled_optimum"] = po
    V["sum_objective"] = _pub(r2_score(tws, group, idea, objective="sum", entry=reg.entry(idea, "sum_objective"), sound=sound))
    extra = {"curve": r2_curve_table(sr, b), "cells": r2_cells(sr, b), "cap_2020_26": round(cap, 4),
             "baseline_2020_26": {k: {p: round(v, 4) for p, v in d.items()} for k, d in b.items()}}
    if idea == KEY2:
        V["r1_absence"] = _pub(r2_score(tws, group, idea, rule="r1", entry=reg.entry(idea, "r1_absence"), sound=sound))
        V["absent_any_dnp"] = _pub(r2_score(tws, group, idea, rule="any", entry=reg.entry(idea, "absent_any_dnp"), sound=sound))
        half, dbl = MIN_N2[group] // 2, MIN_N2[group] * 2
        V["min_n_half_double"] = {
            "half": _pub(r2_score(tws, group, idea, min_n=half, entry=reg.entry(idea, "min_n_half_double"), sound=sound)),
            "double": _pub(r2_score(tws, group, idea, min_n=dbl, entry=reg.entry(idea, "min_n_half_double"), sound=sound))}
        if group == "REC":
            sp = {p: _pub(r2_score(tws, group, idea, pos=p, entry=reg.entry(idea, "wr_te_split"), sound=sound))
                  for p in ("WR", "TE")}
            pos_opt = r2_pooled_opt({p: [r for r in sr if r["pos"] == p] for p in ("WR", "TE")}, b, MIN_N2[group])
            pw, pt = pos_opt["WR"]["picks"], pos_opt["TE"]["picks"]
            diffs = [a - c for a, c in zip(pw, pt) if a is not None and c is not None]
            ow, ot = pos_opt["WR"]["optimum"], pos_opt["TE"]["optimum"]
            diff = None if ow is None or ot is None else ow - ot
            se = _sd(diffs)
            for p in ("WR", "TE"):
                o = dict(pos_opt[p])
                o.pop("picks"); o.pop("ms")
                sp[p]["pooled_optimum"] = o
            sp["interaction"] = {"diff": None if diff is None else round(diff, 3), "se": round(se, 4),
                                 "z": None if not se or diff is None else round(diff / se, 2),
                                 "separate": bool(se and diff is not None and abs(diff) > 2 * se), "boot_pairs": len(diffs)}
            V["wr_te_split"] = sp
        else:
            V["wr_te_split"] = {"note": "RB has one position; the split applies to REC only"}
    return V, extra


def r2_compact(v):
    """What the registry keeps for one group's variant (no curves)."""
    c = {}
    for k in ("today", "cut", "cuts", "served_today", "caps", "proposed", "pick_2020_26", "pooled", "targeted",
              "blocks", "no_comparison", "adopt", "min_n", "objective", "rule", "optimum", "interval", "plateau",
              "plateau_centre", "se_best", "m_best", "today_in_interval", "today_on_plateau", "note", "interaction"):
        if k in v:
            c[k] = v[k]
    if "per_season" in v:
        c["per_season"] = {y: {k: d.get(k) for k in ("gain", "se", "z", "n")} for y, d in v["per_season"].items()}
    if "verdict" in v:
        c["verdict"] = {k: v["verdict"].get(k) for k in ("adopt", "path", "reasons", "season_block", "registry")}
    if "lead" in v:
        L = v["lead"]
        c["lead_pooled"] = {k: L[k]["pooled"] for k in ("derived", "today", "no_sign")} if "derived" in L else L["pooled"]
    for sub in ("half", "double", "WR", "TE"):
        if sub in v:
            c[sub] = r2_compact(v[sub])
    return c


def r2_run(record=False):
    pack, sha = load2()
    tws = pack["team_weeks"]
    reg = P.Registry(REG)
    out = {"input_sha256": sha, "team_weeks": len(tws), "grid": GRID2, "min_n": MIN_N2, "today": TODAY2,
           "seasons": list(SEASONS), "boot": BOOT, "seed": SEED, "close": CLOSE, "readings": R2_READINGS,
           "ideas": {}}
    results = {}
    for idea in (KEY2, MATE2):
        ideas = {"variants": defaultdict(dict), "groups": {}}
        for group in ("RB", "REC"):
            V, extra = r2_group(tws, group, idea, reg)
            for name, v in V.items():
                ideas["variants"][name][group] = v
            ideas["groups"][group] = extra
        out["ideas"][idea] = ideas
        results[idea] = ideas["variants"]
    out = json.loads(json.dumps(out, sort_keys=True, default=str))
    if record:
        for idea in (KEY2, MATE2):
            names = list(results[idea])
            names.sort(key=lambda n: n != "nested_mean_net_lift")          # primary first
            for name in names:
                reg.record(idea, name, json.loads(json.dumps({g: r2_compact(v) for g, v in results[idea][name].items()},
                                                             sort_keys=True, default=str)))
    full = json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else {}
    notes = full.get("round2", {}).get("report_notes")          # the report's own notes survive a re-score
    if notes is not None:
        out["report_notes"] = notes
    full["round2"] = out
    OUT_JSON.write_text(json.dumps(full, indent=1, sort_keys=True, default=str) + "\n")
    return out


def r2_tables(o):
    lines = []
    for idea, I in o["ideas"].items():
        for g in ("RB", "REC"):
            p = I["variants"]["nested_mean_net_lift"][g]
            lines.append(f"\n== {idea} {g}: today {p['today']} proposed {p['proposed']} (2020-26 pick {p['pick_2020_26']}) "
                         f"cuts {p['cuts']} served_today {p['served_today']} n_at_cut {p['n_at_cut']}")
            pp = p["pooled"]
            lines.append(f"  pooled gain {pp['gain']} se {pp['se']} z {pp['z']} n {pp['n']}; targeted {p['targeted']}; "
                         f"blocks {p['blocks']}; verdict {p['verdict']['adopt']} {p['verdict']['path']} "
                         f"{p['verdict']['reasons'] or p['verdict']['small_win']}; ADOPT {p['adopt']}")
            lines.append("  per season: " + "; ".join(f"{y} {d['gain']:+.3f}/{d['se']} z{d['z']} n{d['n']}"
                                                      for y, d in p["per_season"].items()))
            for k in ("derived", "today", "no_sign"):
                L = p["lead"][k]
                def f(d):
                    pr = d["pick_right"]
                    return f"n{d['n']} L{d['lift']} N{d['net']} H{d['hit']} PR{pr.get('close_hit')}({pr.get('close_pairs')})"
                lines.append(f"  {k:8s} pooled {f(L['pooled'])} | " + " | ".join(f"{y}: {f(d)}" for y, d in L["seasons"].items()))
            po = I["variants"]["pooled_optimum"][g]
            lines.append(f"  pooled_optimum {po['optimum']} interval {po['interval']} plateau {po['plateau']} centre "
                         f"{po['plateau_centre']} m_best {po['m_best']} se {po['se_best']}")
            for name in ("sum_objective", "r1_absence", "absent_any_dnp"):
                v = I["variants"].get(name, {}).get(g)
                if v:
                    lines.append(f"  {name}: proposed {v['proposed']} cuts {list(v['cuts'].values())} pooled "
                                 f"{v['pooled']['gain']} z {v['pooled']['z']} targeted z {v['targeted']['z']} blocks {len(v['blocks'])}")
            mh = I["variants"].get("min_n_half_double", {}).get(g)
            if mh:
                for h in ("half", "double"):
                    v = mh[h]
                    lines.append(f"  min_n {h} ({v['min_n']}): cuts {list(v['cuts'].values())} pooled {v['pooled']['gain']} z {v['pooled']['z']}")
            sp = I["variants"].get("wr_te_split", {}).get(g)
            if sp and "interaction" in sp:
                for q in ("WR", "TE"):
                    v = sp[q]
                    lines.append(f"  split {q}: cuts {list(v['cuts'].values())} pooled {v['pooled']['gain']} z {v['pooled']['z']} "
                                 f"opt {v['pooled_optimum']['optimum']} {v['pooled_optimum']['interval']}")
                lines.append(f"  interaction {sp['interaction']}")
            cv = I["groups"][g]["curve"]
            lines.append("  curve c:n/m/hit " + " ".join(f"{c}:{d['n']}/{d['m']}/{d['hit']}" for c, d in cv.items()))
    return "\n".join(lines)



# ---------------------------------------------------------------- round 2: the report (written from the json only)

R1_HEAD = "\n# Round 1 (superseded set-up, kept as run)\n\n"
R2_NAMES = {KEY2: "KEY_SHARE", MATE2: "MATE_SHARE"}
R2_UNIT = {KEY2: "the top 3 eligible players by our number per event", MATE2: "every eligible player"}


def _r2_merge(ds):
    """n-weighted merge of season lead cells (rates from the rounded season values; pick-right by close pairs)."""
    n = sum(d["n"] for d in ds)
    if not n:
        return {"n": 0, "lift": None, "net": None, "hit": None, "pr": None, "pairs": 0}
    w = lambda k: sum(d["n"] * d[k] for d in ds) / n
    cp = sum(d["pick_right"]["close_pairs"] for d in ds)
    pr = None if not cp else sum(d["pick_right"]["close_pairs"] * d["pick_right"]["close_hit"] for d in ds
                                 if d["pick_right"]["close_pairs"]) / cp
    return {"n": n, "lift": w("lift"), "net": w("net"), "hit": w("hit"), "pr": pr, "pairs": cp}


def _r2_spans(L, min_n=30):
    """Season groups so the derived and today rows each hold 30+ rows; a short tail joins the group before it."""
    ys = sorted(L["derived"]["seasons"], key=int)
    spans, cur = [], []
    for y in ys:
        cur.append(y)
        if min(sum(L[k]["seasons"][x]["n"] for x in cur) for k in ("derived", "today")) >= min_n:
            spans.append(cur)
            cur = []
    if cur:
        if spans:
            spans[-1] += cur
        else:
            spans.append(cur)
    return spans


def _r2_cell(c):
    pr = "-" if c["pr"] is None else f"{100 * c['pr']:.1f}% ({c['pairs']})"
    return f"{c['n']} | {_f(c['lift'], 2, True)} | {_f(c['net'], 2, True)} | {_pct(c['hit'])} | {pr}"


def r2_lead_md(L, today):
    rows = ["| Seasons | Row | Cut | n | Lift | Net lift | Would-start hit | Pick-right, close pairs (pairs) |",
            "|---|---|---|---|---|---|---|---|"]
    for k, nm in (("derived", "derived"), ("today", "today's"), ("no_sign", "no sign")):
        p = L[k]["pooled"]
        c = {"n": p["n"], "lift": p["lift"], "net": p["net"], "hit": p["hit"], "pr": p["pick_right"]["close_hit"],
             "pairs": p["pick_right"]["close_pairs"]}
        cut = {"derived": "walk-forward", "today": str(today), "no_sign": "s < 0.05"}[k]
        rows.append(f"| **2021-26** | {nm} | {cut} | {_r2_cell(c)} |")
    for span in _r2_spans(L):
        lab = span[0] if len(span) == 1 else f"{span[0]}-{span[-1]} (merged)"
        for k, nm in (("derived", "derived"), ("today", "today's"), ("no_sign", "no sign")):
            S = [L[k]["seasons"][y] for y in span]
            cut = (", ".join(sorted({str(d["cut"]) for d in S}, key=float)) if k == "derived"
                   else str(today) if k == "today" else "s < 0.05")
            rows.append(f"| {lab} | {nm} | {cut} | {_r2_cell(_r2_merge(S))} |")
    return rows


def _r2_label(v):
    return (f"adopted behind a switch (off): {v['proposed']}" if v["adopt"]
            else "measured, stands")


def _r2_ps(v):
    return ", ".join(f"{y} {_f(d['gain'], 2, True)} (z {_f(d['z'], 2, True)}, n {d['n']})"
                     for y, d in sorted(v["per_season"].items(), key=lambda kv: int(kv[0])))


def _r2_cuts(v):
    return " ".join(str(v["cuts"][y]) for y in sorted(v["cuts"], key=int))


def _r2_blocks(v):
    b = v.get("blocks") or []
    return "none" if not b else ", ".join(f"{d['season']} (z {_f(d['z'], 2, True)})" for d in b)


def r2_verdict_md(name, g, v, po):
    vd = v["verdict"]
    tg = v["targeted"]
    why = "; ".join(vd["reasons"] or vd["small_win"] or [])
    s = [f"- **{name} {g}: {_r2_label(v)}.** Pooled gain {_f(v['pooled']['gain'], 3, True)} net points a row "
         f"(SE {_f(v['pooled']['se'], 3)}, z {_f(v['pooled']['z'], 2, True)}, n {v['pooled']['n']}); targeted rows "
         f"(in one set only) {_f(tg['gain'], 2, True)} a row, z {_f(tg['z'], 2, True)} (n {tg['n']}). Season check: "
         f"won or tied {vd['wins_or_ties']} of {len(v['per_season'])}; seasons below z -2: {_r2_blocks(v)}. "
         f"protocol.verdict: {'adopts on the ' + vd['path'] + ' path' if vd['adopt'] else 'refuses'}"
         f"{' (' + why + ')' if why else ''}. Registered rule (cut differs, pooled gain above 0, verdict adopts): "
         f"{'adopt' if v['adopt'] else 'no'}.",
         f"  - By season (derived minus today's, mean net lift): {_r2_ps(v)}.",
         f"  - Three readings. Walk-forward picks 2021..26: {_r2_cuts(v)}; proposed (the pick on 2020-25): "
         f"**{v['proposed']}**; pick on 2020-26: {v['pick_2020_26']}. Pooled optimum (2021-26, in-sample): "
         f"**{po['optimum']}**, team-season bootstrap interval {po['interval'][0]} to {po['interval'][1]}. Plateau "
         f"(within 1 SE of the best mean {_f(po['m_best'], 2, True)}, SE {_f(po['se_best'], 2)}): {po['plateau'][0]} to "
         f"{po['plateau'][-1]}, centre **{po['plateau_centre']}**. Today's {v['today']} is "
         f"{'inside' if po['today_in_interval'] else 'outside'} the interval and {'on' if po['today_on_plateau'] else 'off'} "
         f"the plateau.",
         f"  - Rows at the picked cut in each training window (minimum {v['min_n']}): "
         + ", ".join(f"{y} {v['n_at_cut'][y]}" for y in sorted(v["n_at_cut"], key=int)) + "."]
    return s


def r2_rows_md(G, today):
    cv = G["curve"]
    ys = sorted(next(iter(cv.values()))["n_by_season"], key=int)
    rows = ["| Cut | 2021-26 | " + " | ".join(ys) + " | Mean net lift (2021-26) |",
            "|---|---|" + "---|" * len(ys) + "---|"]
    for c in sorted(cv, key=float):
        d = cv[c]
        mark = " (today)" if abs(float(c) - today) < 1e-9 else ""
        rows.append(f"| {c}{mark} | {d['n']} | " + " | ".join(str(d["n_by_season"].get(y, 0)) for y in ys)
                    + f" | {_f(d['m'], 2, True)} |")
    return rows


def r2_variant_md(I):
    V = I["variants"]
    rows = ["| Variant | Group | Cuts 2021..26 | Proposed | Pooled gain | SE | z | Targeted z | Seasons below z -2 |",
            "|---|---|---|---|---|---|---|---|---|"]

    def line(nm, g, v):
        rows.append(f"| {nm} | {g} | {_r2_cuts(v)} | {v['proposed']} | {_f(v['pooled']['gain'], 3, True)} | "
                    f"{_f(v['pooled']['se'], 3)} | {_f(v['pooled']['z'], 2, True)} | {_f(v['targeted']['z'], 2, True)} | "
                    f"{_r2_blocks(v)} |")
    for g in ("RB", "REC"):
        line("nested_mean_net_lift (primary)", g, V["nested_mean_net_lift"][g])
        for nm in ("sum_objective", "r1_absence", "absent_any_dnp"):
            if nm in V:
                line(nm + (" (not point in time)" if nm == "absent_any_dnp" else ""), g, V[nm][g])
        if "min_n_half_double" in V:
            for h in ("half", "double"):
                v = V["min_n_half_double"][g][h]
                line(f"min_n {h} ({v['min_n']})", g, v)
        sp = V.get("wr_te_split", {}).get(g, {})
        for q in ("WR", "TE"):
            if q in sp:
                line(f"wr_te_split ({q})", g, sp[q])
    return rows


def r2_key_mate_out_md(o):
    K = o["ideas"][KEY2]["variants"]["nested_mean_net_lift"]
    T = {g: K[g]["lead"]["today"]["pooled"] for g in ("RB", "REC")}
    D = {g: K[g]["lead"]["derived"]["pooled"] for g in ("RB", "REC")}
    N = {g: K[g]["lead"]["no_sign"]["pooled"] for g in ("RB", "REC")}
    pr = lambda d: f"{100 * d['pick_right']['close_hit']:.1f}% ({d['pick_right']['close_pairs']} pairs)"
    t, n_, d = T["REC"], N["REC"], D["REC"]
    tr, nr, dr = T["RB"], N["RB"], D["RB"]
    return ["## What should the key_mate_out list be for?", "",
            f"Recommendation: **a 'beats his number' list**, WR/TE first, kept folded, and not a start list or a stash "
            f"list. Round 2 repeats round 1 on starters. At today's WR/TE cut the surfaced players would have started "
            f"{_pct(t['hit'])} of the time (n {t['n']}), against {_pct(n_['hit'])} for the same kind of player with no "
            f"teammate out. At the derived cut it is {_pct(d['hit'])}. RB: {_pct(tr['hit'])} at today's cut (n {tr['n']}) "
            f"against {_pct(nr['hit'])}. So the list does not find starters. What holds is the miss. They beat our number "
            f"by {_f(t['lift'], 2, True)} points at today's WR/TE cut, against {_f(n_['lift'], 2, True)} with no sign, "
            f"which is {_f(t['lift'] - n_['lift'], 2, True)} a row. RB: {_f(tr['lift'], 2, True)} against "
            f"{_f(nr['lift'], 2, True)} ({_f(tr['lift'] - nr['lift'], 2, True)}, on only {tr['n']} rows). Round 1's rise "
            f"in pick-right (63% to 70%) does not come back under the new stand-in. At today's WR/TE cut pick-right is "
            f"{pr(t)}, against {pr(n_)} with no sign. The derived cut's {pr(d)} comes from the two seasons it served a "
            f"different cut (2021, 2025). RB has too few pairs to read. A stash list would need hit rates in later "
            f"weeks, which we did not measure, and this week's rate is already below no sign. Dropping it would throw "
            f"away a steady gap of about {_f(t['lift'] - n_['lift'], 1)} points a row. That gap also means our number "
            f"misses part of the teammate-out effect for these players. The standing rule is to improve our number, so "
            f"the gap is a model-input test (a backlog note for the chief of staff), and the list should say "
            f"'likely to beat his number', never 'start'. What would change my mind: if a model input closes the gap "
            f"(lift no better than no sign), drop the list. If later-week hit rates for these players beat no sign, "
            f"make it a stash list. This is a recommendation only; the chief of staff decides with the owner.", ""]


def report2(full):
    o = full["round2"]
    I = o["ideas"]
    nt = o.get("report_notes", {})
    L = ["# Key-teammate cuts (spikes.KEY_SHARE, spikes.MATE_SHARE): round 2", "",
         "Research only. Nothing live changed and no switch is on. Pre-registration: `reports/registry/key_share.jsonl` "
         "(`scripts/dev/keyshare/reg2.py`, ideas `key_share_cut_r2` and `mate_share_cut_r2`, one primary each: "
         "`nested_mean_net_lift`); rows: `reports/research_key_share/rows_r2.json.gz` "
         f"(sha256 `{o['input_sha256'][:16]}...`, {o['team_weeks']} team-week-groups); scoring: "
         "`scripts/dev/keyshare/score.py r2`; every number: `reports/research_key_share.json` key `round2`. This file "
         "is written by `python3 scripts/dev/keyshare/score.py report2`.", "",
         "**What is judged.** KEY_SHARE decides which out teammate makes Waivers surface up to 3 free agents from his "
         "group (key_mate_out) and adds the 'If X sits / plays' line. MATE_SHARE decides the 'teammate out' sign on a "
         "candidate. These are display triggers, so they are judged on what the flagged players did. Lift = actual "
         "fantasy points minus our number (the miss in points). Net lift = lift minus the no-sign baseline for the "
         "same position (players in team-weeks with no teammate out, s < 0.05), nested like the cut. Would-start hit = "
         "top-24 RB/WR or top-12 TE that week. Pick-right = share of close pairs (our numbers within "
         f"{o['close']} points) where the flagged player outscored the other one.", "",
         "## Verdict", "",
         "| Constant | Group | Today | Proposed | Pooled gain (net points a row) | SE | z | Targeted z | Seasons below z -2 | Path | Decision |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for idea in (KEY2, MATE2):
        for g in ("RB", "REC"):
            v = I[idea]["variants"]["nested_mean_net_lift"][g]
            L.append(f"| {R2_NAMES[idea]} | {g} | {v['today']} | {v['proposed']} | {_f(v['pooled']['gain'], 3, True)} | "
                     f"{_f(v['pooled']['se'], 3)} | {_f(v['pooled']['z'], 2, True)} | {_f(v['targeted']['z'], 2, True)} | "
                     f"{_r2_blocks(v)} | {v['verdict']['path'] or 'refused'} | {_r2_label(v)} |")
    L += ["", "Both RB cuts pass the registered rule on the sound path only: the pooled gains are near zero "
          "(z well under 1), the walk-forward picks climb every season towards the top of the grid as the 60-row "
          "floor becomes reachable, and the in-sample optimum is 0.40 with a plateau over almost the whole grid. "
          "They go behind a switch that is off (`scripts/derived_keyshare.py`); a switch changes only on the owner's "
          "word. Both WR/TE cuts stand. Both controls (today's cut against itself) score exactly 0.", ""]
    for idea in (KEY2, MATE2):
        V = I[idea]["variants"]
        L += [f"## {R2_NAMES[idea]}: the flagged players (unit: {R2_UNIT[idea]})", ""]
        for g in ("RB", "REC"):
            v = V["nested_mean_net_lift"][g]
            L += [f"### {g} ({'carries' if g == 'RB' else 'WR and TE targets'}): derived, today's {v['today']}, no sign", ""]
            L += r2_lead_md(v["lead"], v["today"])
            L += ["", "Seasons are 2021 to 2026; 2026 is one season among six. Merged rows hold seasons where the "
                  "derived or today's row had under 30 players (rates n-weighted from the season values).", ""]
        L += [f"### {R2_NAMES[idea]}: verdict per group", ""]
        for g in ("RB", "REC"):
            L += r2_verdict_md(R2_NAMES[idea], g, V["nested_mean_net_lift"][g], V["pooled_optimum"][g])
        L += [""]
        for g in ("RB", "REC"):
            v = V["nested_mean_net_lift"][g]
            L += [f"### {R2_NAMES[idea]} {g}: rows per grid cut (in-sample 2020-26 cap {I[idea]['groups'][g]['cap_2020_26']})", ""]
            L += r2_rows_md(I[idea]["groups"][g], v["today"])
            L += [""]
        L += [f"### {R2_NAMES[idea]}: every variant", "", "Pooled gain is each variant's walk-forward cut against "
              "today's, by the primary's difference of means. Only the primary can adopt.", ""]
        L += r2_variant_md(I[idea])
        sp = V.get("wr_te_split", {}).get("REC")
        if sp and "interaction" in sp:
            ia = sp["interaction"]
            L += ["", f"wr_te_split: WR pooled optimum {sp['WR']['pooled_optimum']['optimum']} "
                  f"(interval {sp['WR']['pooled_optimum']['interval'][0]} to {sp['WR']['pooled_optimum']['interval'][1]}), "
                  f"TE {sp['TE']['pooled_optimum']['optimum']} (interval {sp['TE']['pooled_optimum']['interval'][0]} to "
                  f"{sp['TE']['pooled_optimum']['interval'][1]}); difference {_f(ia['diff'], 3, True)}, SE {_f(ia['se'], 3)}, "
                  f"z {_f(ia['z'], 2, True)}: {'separate values' if ia['separate'] else 'no separate value'}."]
        L += ["", f"Controls: `today` scores exactly 0 in every season and pooled; `no_sign` rows are the lead tables' "
              f"no-sign rows; `pooled_optimum` is in the three readings above.", ""]
    A = nt.get("absences")
    if A:
        L += ["## Absences the reserve-list rule added", "",
              "Absent = matrix row expected out (Doubtful counts with Out), or no matrix row on the team (round 1), or "
              "the week's nflverse roster status RES, or the injury report's game status Out/Doubtful. Counts by class "
              "(team-week absences; first class that fires):", "",
              "| Group | Share | out_row | no_row | res_roster (added) | out_report (added) | dnp_row (not counted) |",
              "|---|---|---|---|---|---|---|"]
        for g in ("RB", "REC"):
            for k, lab in (("all", "all"), ("s10", ">= 0.10")):
                c = A[g][k]
                L.append(f"| {g} | {lab} | {c['out_row']} | {c['no_row']} | {c['res_roster']} | {c['out_report']} | {c['dnp_row']} |")
        L += ["", "Events (team-week-groups with an absent share s at or over the bar), round-1 rule then round-2 rule: " +
              "; ".join(f"{g} s >= 0.05: {A[g]['events_s05'][0]} to {A[g]['events_s05'][1]}, s >= 0.10: "
                        f"{A[g]['events_s10'][0]} to {A[g]['events_s10'][1]}" for g in ("RB", "REC")) +
              ". The roster RES rule adds 450 absences at share 0.10+ (RB 224, REC 226): exactly round 1's missed "
              "did-not-play absences on RES. The report leg adds none: every Out/Doubtful game status already sat on "
              "an expected-out matrix row. Did-not-play rows left uncounted at 0.10+ (gameday INA, DEV, CUT are not "
              "absences): " + "; ".join(f"{g} {A[g]['dnp_left_s10']}" for g in ("RB", "REC")) + ".", ""]
    K = I[KEY2]["variants"]["nested_mean_net_lift"]
    L += ["## The nested 75th-percentile caps", "",
          "A flagged player must not be his team's top-1 by prior-4 share among those present, and his prior share must "
          "be under the 75th percentile of weekly starters' prior share (top-24 RB/WR, top-12 TE) in the training "
          "seasons.", "", "| Group | " + " | ".join(sorted(K["RB"]["caps"], key=int)) + " | 2020-26 |",
          "|---|" + "---|" * (len(K["RB"]["caps"]) + 1)]
    for g in ("RB", "REC"):
        L.append(f"| {g} | " + " | ".join(str(K[g]["caps"][y]) for y in sorted(K[g]["caps"], key=int))
                 + f" | {I[KEY2]['groups'][g]['cap_2020_26']} |")
    L += [""]
    L += r2_key_mate_out_md(o)
    L += ["## What changed from round 1 and why", "",
          "- **Objective.** Round 1 summed the net lift, which rewards volume. Round 2 picks the cut with the best "
          "mean net lift per flagged row, with a minimum of 100 (WR/TE) or 60 (RB) flagged rows in the pooled training "
          "window at that cut. With a minimum n there is no edge rule: 0.05 or 0.50 could win.",
          "- **Absences.** A teammate on the week's roster as RES (reserve list) or with an injury-report game status "
          "Out/Doubtful now counts as out even when his matrix row is clean.",
          "- **Free-agent stand-in.** Round 1 took players below the team's top 2, which never counted the second back. "
          "Round 2 takes anyone not the team's top-1 present and under the starters' 75th-percentile share (nested).",
          "- **Grid** 0.05 to 0.50 by 0.025 (19 values); the no-sign baseline is now s < 0.05 (was 0.10).",
          "- **Comparison** is a difference of means (derived cut minus today's), not a per-row sum, because the "
          "objective is a mean.", "", "Readings the scorer took where the registration is silent:", ""]
    L += [f"- {r}" for r in o["readings"]]
    L += ["", "## Switch module (nothing switched on)", "",
          "`scripts/derived_keyshare.py` holds the passing values with `ON = frozenset()`: KEY_SHARE RB "
          f"{K['RB']['proposed']}, MATE_SHARE RB {I[MATE2]['variants']['nested_mean_net_lift']['RB']['proposed']}; "
          "WR and TE have no derived value. `key_share(pos)` and `mate_share(pos)` return spikes' own constant while "
          "ON is empty (`tests/test_derived_keyshare.py`). `scripts/spikes.py` is not wired to it. Pointing the reads "
          "of `spikes.KEY_SHARE` / `spikes.MATE_SHARE` at these helpers is the chief of staff's switch-on step, on the "
          "owner's word. Round 1's wiring note lists the other readers of KEY_SHARE (`with_without`, `good_stash`, "
          "`go_for_it`, and `blend_model.TRIG_KEY_*`, a Blend input that would need a `FIELDS_VERSION` bump and a "
          "`blend-train` rebuild); they are not covered by this module. The test should be added to `board.yml`'s "
          "OFFLINE_TESTS. Given z 0.05 and 0.49 and a "
          "plateau over almost the whole grid, the report's reading is that switching on buys nothing measurable.", "",
          "## Limits", "",
          "- Our number exists for played rows only, so lift and pick-right read players who played.",
          "- The free-agent stand-in is a share-rank proxy, not real league rosters.",
          "- RES is the week's roster status; gameday INA is not counted as an absence.",
          "- RB events are few: under 30 flagged rows in most seasons at the cuts near today's, and pick-right for "
          "KEY RB rests on a handful of pairs.",
          "- The verdict's 2-SE path is closed: a display cut has no error base.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "r2":
        r2_run(record="--record" in sys.argv)
        print(r2_tables(json.loads(OUT_JSON.read_text())["round2"]))
        sys.exit(0)
    if cmd == "report2":
        report(json.loads(OUT_JSON.read_text()))
        sys.exit(0)
    if cmd == "mate-register":
        mate_register()
        sys.exit(0)
    if cmd == "mate":
        mate(record="--record" in sys.argv)
        o = json.loads(OUT_JSON.read_text())
        with mate_scheme():
            print(mate_md(o))
        sys.exit(0)
    if cmd == "run":
        run(record="--record" in sys.argv)
    o = json.loads(OUT_JSON.read_text())
    if cmd == "report":
        report(o)
    else:
        print(tables(o))
        print(variant_rows(o))
