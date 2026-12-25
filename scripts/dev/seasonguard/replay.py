#!/usr/bin/env python3
"""replay.py: the in-season trigger of reports/season_guard.md section 2, replayed week by week. Offline, numpy.

    replay.py selftest   # synthetic checks of the replay (no real data read)
    replay.py all        # every table of section 2, from the cache of frames.py (about a minute)
    replay.py record     # the same scores appended to the registry (Registry.record), primary first; run once
    replay.py registry   # every registered variant with its result line

The rule (reports/registry/season_guard_20261225.jsonl, fixed before any score): for season s and each graded week
w in order, d = |off - y| - |on - y| on season s rows with week <= w; z = mean(d) / SE clustered by team-game (the
formula of dev/rainx/rainx.paired). The first time z < Z with at least N distinct graded weeks seen, the change is
off for every week > w of that season and on again at the next season's start. Guarded number = the on arm's until
the fire, the off arm's after. A season total "in points" is the sum over the season's rows of the miss change (+ =
less miss)."""
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(HERE))

REG = SCRIPTS.parent / "reports" / "registry" / "season_guard_20261225.jsonl"
SIGNAL = Path(os.environ.get("SEASONGUARD_SIGNAL",
                             "/tmp/claude-0/s/411218860976/scratchpad/seasonguard/signal_rookie_share.json"))
IDEA = "season_guard"
PRIMARY = "monitor_z-2_N6_FG_seed1"
SEED = 20261225
DRAWS = 2000
N0, Z0 = 6, -2.0
GRID_N = (3, 4, 5, 6, 8, 10)
GRID_Z = (-1.5, -2.0, -2.5, -3.0)
BACK_Z = -1.0            # the reversible form: back on when season-to-date z is above this
VOL_MOVED = 0.05
MIN_ROWS = 20            # as rainx.paired: fewer rows give no z
SHOW_WEEKS = (7, 9, 11, 13, 15)
# name: (off arm, on arm, the arms whose `vol` shows which rows the split moved)
PAIRS = {"A->B seed 1": ("A", "B", "A", "B"), "F->G seed 1": ("F", "G", "F", "G"),
         "F->G seed 2": ("Fs2", "Gs2", "F", "G"), "F->G seed 3": ("Fs3", "Gs3", "F", "G")}
PLACEBO = ("F", "Fs2")
KNOWN_BAD = ("A->B seed 1", 2025)
POWER_PCT = (0.0, 0.1, 0.25, 0.5, 1.0, 2.0, 3.0)   # registered: a true extra miss, % of the error, every week
POWER_FINE = (0.025, 0.05, 0.075)                  # added after the first run: every registered value above 0 was near 100%
SOUND = ("an in-season guard: a change that is clearly worse so far this season (z below protocol.SEASON_BLOCK_Z) "
         "is switched off for the rest of that season")


# ------------------------------------------------------------------ the replay
def zstat(d, cl):
    """(mean, se, z, n) of a paired difference, SE clustered (rainx.paired's formula). z None under MIN_ROWS rows;
    0.0 when the SE is 0 (two identical arms)."""
    n = len(d)
    if n < MIN_ROWS:
        return (float(d.mean()) if n else 0.0), None, None, n
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=d - d.mean())
    se = math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
    return float(d.mean()), se, (float(d.mean() / se) if se else 0.0), n


def replay(y, off, on, season, week, cl, N=N0, Z=Z0, zmask=None, reversible=False, back_z=BACK_Z):
    """THE replay. Returns (per season {path {week: z}, fire (first fire week or None), fires, back (weeks it came
    back on), off_weeks, weeks}, guarded series). Only rows of weeks <= w are read at week w. zmask: the rows the z
    is computed on (default all). reversible: back on for the weeks after a week whose season-to-date z is above
    back_z (z still with-vs-without: both arms keep running)."""
    d = np.abs(off - y) - np.abs(on - y)
    zm = np.ones(len(y), bool) if zmask is None else zmask
    guarded = on.copy()
    out = {}
    for s in sorted(int(x) for x in np.unique(season)):
        ms = season == s
        weeks = sorted(int(w) for w in np.unique(week[ms]))
        path, is_on, fires, back, off_weeks = {}, True, [], [], []
        for i, w in enumerate(weeks):
            if not is_on:
                off_weeks.append(w)
                m = ms & (week == w)
                guarded[m] = off[m]
            m = ms & (week <= w) & zm
            z = zstat(d[m], cl[m])[2]
            path[w] = z
            if z is None:
                continue
            if is_on and i + 1 >= N and z < Z:
                is_on = False
                fires.append(w)
            elif not is_on and reversible and z > back_z:
                is_on = True
                back.append(w)
        out[s] = {"path": path, "fire": fires[0] if fires else None, "fires": fires, "back": back,
                  "off_weeks": off_weeks, "weeks": weeks}
    return out, guarded


def switch_after(off, on, season, week, fire_weeks):
    """A signal's guarded series: the off arm for every week > fire_weeks[season], else the on arm."""
    g = on.copy()
    for s, w in fire_weeks.items():
        m = (season == int(s)) & (week > w)
        g[m] = off[m]
    return g


def paired(y, a, b, season, cl, mask=None):
    """{season: {gain, se, z, n, mae_a, mae_b, pct}}, gain + = b has less miss (what protocol.verdict reads)."""
    per = {}
    for s in sorted(int(x) for x in np.unique(season)):
        m = season == s if mask is None else (season == s) & mask
        if not m.any():
            continue
        ea, eb = np.abs(a[m] - y[m]), np.abs(b[m] - y[m])
        mu, se, z, n = zstat(ea - eb, cl[m])
        per[s] = {"gain": mu, "se": se, "z": z, "n": n, "mae_a": float(ea.mean()), "mae_b": float(eb.mean()),
                  "pct": float(mu / ea.mean()) if ea.mean() else 0.0, "points": float((ea - eb).sum())}
    return per


def subset_of(y, a, b, cl, mask):
    if not mask.any():
        return {"gain": 0.0, "se": None, "z": None, "n": 0}
    mu, se, z, n = zstat(np.abs(a[mask] - y[mask]) - np.abs(b[mask] - y[mask]), cl[mask])
    return {"gain": mu, "se": se, "z": z, "n": n}


def after_mask(info, season, week):
    m = np.zeros(len(season), bool)
    for s, r in info.items():
        for w in r["off_weeks"]:
            m |= (season == s) & (week == w)
    return m


# ------------------------------------------------------------------ self-test (synthetic, no real data)
def synth(seed, effect=None, seasons=(2021, 2022), weeks=range(2, 19), games=14, per=3):
    """A level change by default: off and on miss by the same size on average. effect {season: extra miss of the on
    arm in points from the first week}."""
    rng = np.random.default_rng(seed)
    S, W, CL, Y, OFF, ON = [], [], [], [], [], []
    for s in seasons:
        for w in weeks:
            for g in range(games):
                for _ in range(per):
                    y = rng.gamma(2.0, 5.0)
                    e = rng.normal(0, 5.0)
                    off = y + e + rng.normal(0, 0.6)
                    on = y + e + rng.normal(0, 0.6) + math.copysign((effect or {}).get(s, 0.0), e)
                    S.append(s), W.append(w), CL.append(f"{s}_{w}_{g}"), Y.append(y), OFF.append(off), ON.append(on)
    return (np.array(Y), np.array(OFF), np.array(ON), np.array(S), np.array(W), np.array(CL))


def selftest():
    # 1. a season clearly worse from its first week fires at the Nth graded week; the level season beside it does not
    y, off, on, s, w, cl = synth(7, effect={2022: 1.5})
    info, g = replay(y, off, on, s, w, cl)
    weeks = info[2022]["weeks"]
    assert info[2022]["fire"] == weeks[N0 - 1], info[2022]
    assert info[2021]["fire"] is None, info[2021]
    after = (s == 2022) & (w > info[2022]["fire"])
    assert np.array_equal(g[after], off[after]) and np.array_equal(g[~after], on[~after])
    assert info[2022]["off_weeks"] == weeks[N0:]
    # N is respected at other settings too, and nothing fires before it
    for n in (3, 8, 10):
        assert replay(y, off, on, s, w, cl, N=n)[0][2022]["fire"] == weeks[n - 1]
    # 2. point-in-time: changing later weeks cannot move an earlier week's z
    on2 = on.copy()
    on2[(s == 2022) & (w > 9)] += 50.0
    p1, p2 = info[2022]["path"], replay(y, off, on2, s, w, cl)[0][2022]["path"]
    assert all(p1[k] == p2[k] for k in p1 if k <= 9)
    # 3. a level season with a fixed seed does not fire
    y, off, on, s, w, cl = synth(11)
    info, g = replay(y, off, on, s, w, cl)
    assert all(r["fire"] is None for r in info.values()), info
    assert np.array_equal(g, on)
    # 4. the control: off == on never fires at any grid cell and scores exactly 0
    for n in GRID_N:
        for z in GRID_Z:
            info, g = replay(y, off, off, s, w, cl, N=n, Z=z)
            assert all(r["fire"] is None for r in info.values())
            per = paired(y, off, g, s, cl)
            assert all(v["gain"] == 0.0 and v["se"] == 0.0 and v["z"] == 0.0 for v in per.values())
    # 5. reversible: comes back on once the season-to-date z recovers, and only then
    y, off, on, s, w, cl = synth(7, effect={2022: 1.5})
    late = (s == 2022) & (w > 8)
    on3 = on.copy()
    on3[late] = off[late] - np.sign(off[late] - y[late]) * np.minimum(np.abs(off[late] - y[late]), 4.0)   # then far better
    info, g = replay(y, off, on3, s, w, cl, reversible=True)
    r = info[2022]
    assert r["fire"] == r["weeks"][N0 - 1] and r["back"], r
    assert all(r["path"][b] > BACK_Z for b in r["back"])
    fixed = replay(y, off, on3, s, w, cl)[0][2022]
    assert len(fixed["off_weeks"]) > len(r["off_weeks"])
    # 6. the fast null paths equal the replay's z on the same data (no flips)
    y, off, on, s, w, cl = synth(3)
    m = s == 2021
    d = np.abs(off - y) - np.abs(on - y)
    S, n, wk, weeks = clusters(d[m], w[m], cl[m])
    zp = paths(S[None, :], n[None, :].astype(float), wk, weeks)[0]
    want = replay(y, off, on, s, w, cl)[0][2021]["path"]
    assert all(abs(zp[i] - want[wv]) < 1e-9 for i, wv in enumerate(weeks)), (zp, want)
    # 7. the z mask is used for the z only
    zm = np.zeros(len(y), bool)
    info, g = replay(y, off, on, s, w, cl, zmask=zm)
    assert all(v is None for r in info.values() for v in r["path"].values()) and np.array_equal(g, on)
    print("selftest: 7 checks passed")


# ------------------------------------------------------------------ fast paths for the draws
def clusters(d, week, cl):
    """Cluster sums of d, rows per cluster, each cluster's week (a team-game sits in one week), sorted by week."""
    u, inv = np.unique(cl, return_inverse=True)
    S = np.bincount(inv, weights=d)
    n = np.bincount(inv)
    wk = np.zeros(len(u), int)
    wk[inv] = week
    assert np.array_equal(wk[inv], week), "a cluster spans two weeks"
    o = np.argsort(wk, kind="stable")
    return S[o], n[o], wk[o], sorted(int(x) for x in np.unique(week))


def paths(S, n, wk, weeks):
    """Season-to-date z at each week for every draw. S, n: draws x clusters (cluster sums and rows), clusters sorted
    by week wk. The same formula as zstat."""
    ends = np.searchsorted(wk, weeks, side="right") - 1
    cS, cn = np.cumsum(S, 1)[:, ends], np.cumsum(n, 1)[:, ends]
    cSS, cSn, cnn = np.cumsum(S * S, 1)[:, ends], np.cumsum(S * n, 1)[:, ends], np.cumsum(n * n, 1)[:, ends]
    U = (ends + 1).astype(float)[None, :]
    mean = cS / cn
    ss = np.maximum(cSS - 2 * mean * cSn + mean * mean * cnn, 0.0)
    se = np.sqrt(ss) / cn * np.sqrt(U / np.maximum(U - 1, 1))
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.where(se > 0, mean / se, 0.0)
    z[cn < MIN_ROWS] = np.nan
    return z


def fire_week(zp, weeks, N, Z):
    """Per draw: index of the first week with z < Z and at least N weeks seen, -1 if none."""
    hit = (zp < Z) & (np.arange(len(weeks))[None, :] + 1 >= N)
    return np.where(hit.any(1), hit.argmax(1), -1)


def null_paths(d, week, cl, rng, shift=0.0):
    """Sign-flip draws: each team-game's d flipped at random (a level change), plus `shift` points a row."""
    S, n, wk, weeks = clusters(d, week, cl)
    sg = rng.choice((-1.0, 1.0), size=(DRAWS, len(S)))
    nn = np.broadcast_to(n.astype(float), sg.shape)
    return paths(sg * S[None, :] + shift * nn, nn, wk, weeks), weeks


def boot_paths(d, week, cl, rng):
    """Bootstrap draws that keep the weekly effect: team-games resampled with replacement within each week."""
    S, n, wk, weeks = clusters(d, week, cl)
    idx = np.empty((DRAWS, len(S)), int)
    for w in weeks:
        j = np.where(wk == w)[0]
        idx[:, j] = rng.choice(j, size=(DRAWS, len(j)))
    return paths(S[idx], n[idx].astype(float), wk, weeks), weeks


# ------------------------------------------------------------------ scoring and tables
def load():
    import frames as FR
    C = FR.load()
    C["sw"] = C["season"] * 100 + C["week"]
    return C


def seasons_of(C):
    return sorted(int(x) for x in np.unique(C["season"]))


def pick(C, pool_num, num, mask=None):
    """scripts/pairwise.py on the off arm's top 24 a week: (all %, close %, pairs, close pairs)."""
    import pairwise as PW
    rows = []
    for q in np.unique(C["sw"] if mask is None else C["sw"][mask]):
        m = np.where(C["sw"] == q)[0]
        for i in m[np.argsort(-pool_num[m], kind="stable")][:24]:
            rows.append((int(q), float(num[i]), float(C["y"][i])))
    h = PW.hit_rate(rows)
    return 100 * h["hit"], 100 * h["close_hit"], h["pairs"], h["close_pairs"]


def pooled(per):
    import protocol as P
    return P.pooled(per)


def fz(z):
    return "n/a" if z is None or (isinstance(z, float) and math.isnan(z)) else f"{z:+.2f}"


def summarise(C, off, on, g, info):
    """Everything one variant reports: per season and pooled."""
    y, se, cl = C["y"], C["season"], C["cluster"]
    S = seasons_of(C)
    vs_on, vs_off, on_off = paired(y, on, g, se, cl), paired(y, off, g, se, cl), paired(y, off, on, se, cl)
    out = {"seasons": {}, "fires": {}}
    for s in S:
        m = se == s
        r = info[s]
        left = [w for w in r["weeks"] if r["fire"] is not None and w > r["fire"]]
        po, pn, pg = pick(C, off, off, m), pick(C, off, on, m), pick(C, off, g, m)
        out["seasons"][s] = {
            "fire": r["fire"], "weeks_left": len(left), "off_weeks": len(r["off_weeks"]), "back": r.get("back", []),
            "rows_off": int(sum(((se == s) & (C["week"] == w)).sum() for w in r["off_weeks"])),
            "mae_off": on_off[s]["mae_a"], "mae_on": on_off[s]["mae_b"], "mae_guarded": vs_on[s]["mae_b"],
            "on_vs_off_pts": on_off[s]["points"], "on_vs_off_z": on_off[s]["z"],
            "g_vs_on_pts": vs_on[s]["points"], "g_vs_on_z": vs_on[s]["z"], "g_vs_on_pct": 100 * vs_on[s]["pct"],
            "g_vs_off_pts": vs_off[s]["points"], "g_vs_off_z": vs_off[s]["z"],
            "pick_off": po[:2], "pick_on": pn[:2], "pick_guarded": pg[:2], "path": r["path"]}
        if r["fire"] is not None:
            out["fires"][s] = r["fire"]
    po, pn, pg = pick(C, off, off), pick(C, off, on), pick(C, off, g)
    pv, pf, po2 = pooled(vs_on), pooled(vs_off), pooled(on_off)
    out["pooled"] = {"mae_off": float(np.abs(off - y).mean()), "mae_on": float(np.abs(on - y).mean()),
                     "mae_guarded": float(np.abs(g - y).mean()),
                     "g_vs_on_pts": float((np.abs(on - y) - np.abs(g - y)).sum()), "g_vs_on_z": pv["z"],
                     "g_vs_on_pct": 100 * float((np.abs(on - y) - np.abs(g - y)).sum() / np.abs(on - y).sum()),
                     "g_vs_off_pts": float((np.abs(off - y) - np.abs(g - y)).sum()), "g_vs_off_z": pf["z"],
                     "on_vs_off_pts": float((np.abs(off - y) - np.abs(on - y)).sum()), "on_vs_off_z": po2["z"],
                     "pick_off": po[:2], "pick_on": pn[:2], "pick_guarded": pg[:2], "pairs": po[2], "close_pairs": po[3]}
    out["per_vs_on"] = vs_on
    return out


def table(title, sm, note=""):
    S = sorted(sm["seasons"])
    P = sm["pooled"]
    print(f"\n### {title}\n")
    if note:
        print(note + "\n")
    print("| | " + " | ".join(str(s) for s in S) + " | 2021-26 |")
    print("|---|" + "---|" * (len(S) + 1))

    def row(label, fn, pooled_cell):
        print(f"| {label} | " + " | ".join(fn(sm["seasons"][s]) for s in S) + f" | {pooled_cell} |")

    def fire(r):
        if r["fire"] is None:
            return "none"
        back = f", back on after {'/'.join(str(b) for b in r['back'])}" if r["back"] else ""
        return f"week {r['fire']} ({r['off_weeks']} weeks off{back})"
    row("Fires after", fire, f"{len(sm['fires'])} of {len(S)} seasons")
    row("Rows served by the off arm", lambda r: str(r["rows_off"]), str(sum(r["rows_off"] for r in sm["seasons"].values())))
    row("Miss size (MAE), always off", lambda r: f"{r['mae_off']:.4f}", f"{P['mae_off']:.4f}")
    row("Miss size (MAE), always on", lambda r: f"{r['mae_on']:.4f}", f"{P['mae_on']:.4f}")
    row("Miss size (MAE), guarded", lambda r: f"{r['mae_guarded']:.4f}", f"{P['mae_guarded']:.4f}")
    row("Always on v always off, points (z)", lambda r: f"{r['on_vs_off_pts']:+.1f} ({fz(r['on_vs_off_z'])})",
        f"{P['on_vs_off_pts']:+.1f} ({fz(P['on_vs_off_z'])})")
    row("Guarded v always on, points (z)", lambda r: f"{r['g_vs_on_pts']:+.1f} ({fz(r['g_vs_on_z'])})",
        f"{P['g_vs_on_pts']:+.1f} ({fz(P['g_vs_on_z'])})")
    row("Guarded v always on, % of the error", lambda r: f"{r['g_vs_on_pct']:+.3f}",
        f"{P['g_vs_on_pct']:+.4f}")
    row("Guarded v always off, points (z)", lambda r: f"{r['g_vs_off_pts']:+.1f} ({fz(r['g_vs_off_z'])})",
        f"{P['g_vs_off_pts']:+.1f} ({fz(P['g_vs_off_z'])})")
    for k, lab in ((0, "Pick-right, all pairs %"), (1, "Pick-right, close pairs %")):
        row(lab + " (off / on / guarded)",
            lambda r, k=k: f"{r['pick_off'][k]:.2f} / {r['pick_on'][k]:.2f} / {r['pick_guarded'][k]:.2f}",
            f"{P['pick_off'][k]:.2f} / {P['pick_on'][k]:.2f} / {P['pick_guarded'][k]:.2f}")
    for w in SHOW_WEEKS:
        row(f"Season-to-date z after week {w}", lambda r, w=w: fz(r["path"].get(w)), "")
    row("Season-to-date z, season end", lambda r: fz(r["path"][max(r["path"])]), "")
    row("Lowest z from the 6th graded week (week)",
        lambda r: (lambda it: f"{it[1]:+.2f} ({it[0]})")(min(((w, z) for i, (w, z) in enumerate(sorted(r["path"].items()))
                                                             if i + 1 >= N0 and z is not None), key=lambda t: t[1])), "")


def show(title, sm, full=None):
    """A full table where the variant changes anything (or full=True), else its one line."""
    if sm["fires"] if full is None else full:
        table(title, sm, f"- {line(sm)}.")
    else:
        print(f"\n- {title}: {line(sm)}." + ("" if sm["fires"] else " Same as always on: no table."))


def line(sm, extra=""):
    P = sm["pooled"]
    fires = ", ".join(f"{s} after week {w}" for s, w in sorted(sm["fires"].items())) or "no fire"
    return (f"fires: {fires}; guarded v always on {P['g_vs_on_pts']:+.1f} points "
            f"({P['g_vs_on_pct']:+.4f}% of the error, z {fz(P['g_vs_on_z'])}); "
            f"MAE off / on / guarded {P['mae_off']:.4f} / {P['mae_on']:.4f} / {P['mae_guarded']:.4f}; pick-right all "
            f"{P['pick_off'][0]:.2f} / {P['pick_on'][0]:.2f} / {P['pick_guarded'][0]:.2f}, close "
            f"{P['pick_off'][1]:.2f} / {P['pick_on'][1]:.2f} / {P['pick_guarded'][1]:.2f}" + (f"; {extra}" if extra else ""))


def arms(C, name):
    a, b, va, vb = PAIRS[name]
    moved = np.nan_to_num(np.abs(C["vol_" + vb] - C["vol_" + va]), nan=0.0) >= VOL_MOVED
    return C["served_" + a], C["served_" + b], moved


def run(C, off, on, **kw):
    info, g = replay(C["y"], off, on, C["season"], C["week"], C["cluster"], **kw)
    return info, g, summarise(C, off, on, g, info)


def jsonable(x):
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if math.isnan(float(x)) else round(float(x), 5)
    if isinstance(x, np.integer):
        return int(x)
    return x


def compact(sm):
    keep = ("fire", "off_weeks", "rows_off", "mae_off", "mae_on", "mae_guarded", "g_vs_on_pts", "g_vs_on_z",
            "g_vs_off_pts", "on_vs_off_pts", "on_vs_off_z", "pick_off", "pick_on", "pick_guarded")
    return jsonable({"seasons": {s: {k: r[k] for k in keep} for s, r in sm["seasons"].items()}, "pooled": sm["pooled"]})


def primary(C, results):
    import protocol as P
    off, on, _ = arms(C, "F->G seed 1")
    info, g, sm = run(C, off, on)
    reg = P.Registry(REG)
    sub = subset_of(C["y"], on, g, C["cluster"], after_mask(info, C["season"], C["week"]))
    vd = P.verdict({s: {k: v for k, v in d.items() if k != "points"} for s, d in sm["per_vs_on"].items()},
                   subset=sub, sound=SOUND, registry_entry=reg.entry(IDEA, PRIMARY))
    nofire = not sm["fires"]
    words = "no fire on the candidate, no cost" if nofire else "fired"
    print("\n## PRIMARY `monitor_z-2_N6_FG_seed1` (off F, on G, tree seed 1, Z -2.0, N 6)\n")
    print(f"- **Result: {words}.** {line(sm)}.")
    print(f"- protocol.verdict (guarded v always on, season_check, 2026 one season of six): adopt {vd['adopt']}, path "
          f"{vd['path']}; pooled gain {vd['pooled']['gain']} (z {vd['pooled']['z']}); wins or ties "
          f"{vd['wins_or_ties']} of {len(vd['seasons'])}; season block {vd['season_block'] or 'none'}; "
          f"rows after a fire {sub['n']} (z {fz(sub['z'])}); sound-path reasons: {vd['reasons'] or 'none'}; "
          f"registry: {vd['registry'] or 'the registered primary'}.")
    table("Primary: F -> G seed 1, N 6, Z -2", sm)
    results[PRIMARY] = {"summary": f"{words}; {line(sm)}; verdict adopt {vd['adopt']} path {vd['path']} "
                                   f"(sound-path reasons: {'; '.join(vd['reasons']) or 'none'})",
                        "gain": 0.0 if nofire else vd["pooled"]["gain"], "verdict": jsonable(
                            {k: vd[k] for k in ("adopt", "path", "pooled", "wins_or_ties", "seasons_needed", "season_block",
                                                "reasons", "two_se", "small_win", "subset", "registry", "rule", "watch")}),
                        "detail": compact(sm)}
    return sm


def diag_pairs(C, results):
    print("\n## Diagnostics (registered, never adoptable)\n")
    for name, var in (("A->B seed 1", "monitor_z-2_N6_AB_seed1"), ("F->G seed 2", "monitor_z-2_N6_FG_seed2"),
                      ("F->G seed 3", "monitor_z-2_N6_FG_seed3")):
        off, on, _ = arms(C, name)
        info, g, sm = run(C, off, on)
        extra = ""
        if name == KNOWN_BAD[0]:
            r = sm["seasons"][KNOWN_BAD[1]]
            lost = -r["on_vs_off_pts"]
            extra = (f"2025: fires after week {r['fire']}, {r['off_weeks']} graded weeks left; the season's loss with the "
                     f"split always on is {lost:.1f} points, guarded {-r['g_vs_off_pts']:.1f}, so {r['g_vs_on_pts']:+.1f} "
                     f"points ({100 * r['g_vs_on_pts'] / lost if lost else 0:.0f}% of it, {r['g_vs_on_pct']:+.3f}% of the "
                     f"error) is avoided") if r["fire"] is not None else "2025 does not fire"
            false = {s: v for s, v in sm["seasons"].items() if s != KNOWN_BAD[1] and v["fire"] is not None}
            extra += "; false fires: " + (", ".join(f"{s} after week {v['fire']} (cost {v['g_vs_on_pts']:+.1f} points)"
                                                    for s, v in false.items()) or "none")
        table(f"`{var}`: {name}, N 6, Z -2", sm, f"- {line(sm, extra)}.")
        results[var] = {"summary": line(sm, extra), "detail": compact(sm)}

    # (d) z on the rows the split moved
    lines = []
    for name in PAIRS:
        off, on, moved = arms(C, name)
        info, g, sm = run(C, off, on, zmask=moved)
        share = 100 * moved.mean()
        show(f"`monitor_targeted_rows`: {name}, z on rows whose volume number moved 0.05+ ({share:.0f}% of rows)", sm)
        lines.append(f"{name}: {line(sm)}")
    results["monitor_targeted_rows"] = {"summary": " // ".join(lines)}

    # (f) reversible
    lines = []
    for name in PAIRS:
        off, on, _ = arms(C, name)
        info, g, sm = run(C, off, on, reversible=True)
        show(f"`monitor_reversible`: {name}, back on when season-to-date z is above -1", sm)
        lines.append(f"{name}: {line(sm)}")
    results["monitor_reversible"] = {"summary": " // ".join(lines)}

    # (g) placebo
    off, on = C["served_" + PLACEBO[0]], C["served_" + PLACEBO[1]]
    info, g, sm = run(C, off, on)
    n = len(sm["fires"])
    table("`seed_noise_placebo`: F seed 1 v F seed 2 (no change at all), N 6, Z -2", sm,
          f"- Any fire here is false. {line(sm)}.")
    low = min((z, s, w) for s, r in info.items() for i, (w, z) in enumerate(sorted(r["path"].items()))
              if i + 1 >= N0 and z is not None)
    high = max((z, s, w) for s, r in info.items() for i, (w, z) in enumerate(sorted(r["path"].items()))
               if i + 1 >= N0 and z is not None)
    print(f"- Season-to-date z from the 6th graded week ranges {low[0]:+.2f} ({low[1]} week {low[2]}) to "
          f"{high[0]:+.2f} ({high[1]} week {high[2]}) with nothing changed but the tree seed.")
    results["seed_noise_placebo"] = {"summary": f"{n} false fire(s) in 6 seasons; {line(sm)}; season-to-date z from "
                                                f"the 6th graded week ranges {low[0]:+.2f} to {high[0]:+.2f}"}


def grid(C, results):
    S = seasons_of(C)
    y, se, wk, cl = C["y"], C["season"], C["week"], C["cluster"]
    print("\n### `monitor_grid_N_Z`: N x Z on the four pairs\n")
    print("Each cell: fire seasons (week), then guarded v always on in points over 2021-26 (+ = less miss).\n")
    cells = {}
    for name in PAIRS:
        off, on, _ = arms(C, name)
        for n in GRID_N:
            for z in GRID_Z:
                info, g = replay(y, off, on, se, wk, cl, N=n, Z=z)
                pts = {s: float((np.abs(on - y) - np.abs(g - y))[se == s].sum()) for s in S}
                rows = {s: int((se == s).sum()) for s in S}
                cells[(name, n, z)] = {"fires": {s: r["fire"] for s, r in info.items() if r["fire"] is not None},
                                       "pts": pts, "mae": {s: pts[s] / rows[s] for s in S}, "g": g}
    for name in PAIRS:
        print(f"\n**{name}**\n")
        print("| N \\ Z | " + " | ".join(f"{z:g}" for z in GRID_Z) + " |")
        print("|---|" + "---|" * len(GRID_Z))
        for n in GRID_N:
            out = []
            for z in GRID_Z:
                c = cells[(name, n, z)]
                f = ", ".join(f"{s} ({w})" for s, w in sorted(c["fires"].items())) or "none"
                out.append(f"{f}: {sum(c['pts'].values()):+.1f}")
            print(f"| {n} | " + " | ".join(out) + " |")
    # the known-bad season-pair against the rest
    print("\n**Catches and false fires by cell** (catch = A->B 2025 fires; false = any other season-pair of the four "
          "pairs, 23 in all; net = points over the four pairs)\n")
    print("| N \\ Z | " + " | ".join(f"{z:g}" for z in GRID_Z) + " |")
    print("|---|" + "---|" * len(GRID_Z))
    best = None
    tally = {}
    for n in GRID_N:
        out = []
        for z in GRID_Z:
            catch = cells[(KNOWN_BAD[0], n, z)]["fires"].get(KNOWN_BAD[1])
            false = sum(1 for name in PAIRS for s in cells[(name, n, z)]["fires"] if (name, s) != KNOWN_BAD)
            net = sum(sum(cells[(name, n, z)]["pts"].values()) for name in PAIRS)
            tally[(n, z)] = (catch, false, net)
            out.append(f"{'week ' + str(catch) if catch else 'missed'}; {false} false; {net:+.1f}")
            if best is None or net > best[0]:
                best = (net, n, z)
        print(f"| {n} | " + " | ".join(out) + " |")
    edge = best[1] in (GRID_N[0], GRID_N[-1]) or best[2] in (GRID_Z[0], GRID_Z[-1])
    print(f"\n- Best cell on net points: N {best[1]}, Z {best[2]:g} ({best[0]:+.1f} points over four pairs and six "
          f"seasons){', a grid edge, so not an answer: the grid would have to be extended' if edge else ''}.")
    # nested walk-forward: each season at the cell best on the seasons before it (mean season MAE gain; ties: the
    # registered cell, then the cell nearest to it)
    print("\n**Nested walk-forward pick** (each season scored at the cell best on the seasons before it by mean "
          "season gain in MAE; 2021 and ties take the registered cell N 6 / Z -2, then the nearest cell to it)\n")
    print("| Pair | " + " | ".join(str(s) for s in S) + " | 2021-26 points (z) |")
    print("|---|" + "---|" * (len(S) + 1))
    order = sorted(((n, z) for n in GRID_N for z in GRID_Z),
                   key=lambda c: (abs(GRID_N.index(c[0]) - GRID_N.index(N0)) + abs(GRID_Z.index(c[1]) - GRID_Z.index(Z0))))
    wf_lines = []
    for name in PAIRS:
        off, on, _ = arms(C, name)
        g = on.copy()
        picks = {}
        for s in S:
            before = [t for t in S if t < s]
            pick_c = (N0, Z0)
            if before:
                score = {c: float(np.mean([cells[(name,) + c]["mae"][t] for t in before])) for c in order}
                top = max(score.values())
                pick_c = next(c for c in order if score[c] >= top - 1e-12)
            picks[s] = pick_c
            m = se == s
            g[m] = cells[(name,) + pick_c]["g"][m]
        per = paired(y, on, g, se, cl)
        pp = pooled(per)
        tot = sum(v["points"] for v in per.values())
        print(f"| {name} | " + " | ".join(f"N {picks[s][0]} Z {picks[s][1]:g}: {per[s]['points']:+.1f}" for s in S)
              + f" | {tot:+.1f} ({fz(pp['z'])}) |")
        wf_lines.append(f"{name} {tot:+.1f} points (z {fz(pp['z'])}), 2026 pick N {picks[S[-1]][0]} Z {picks[S[-1]][1]:g}")
    results["monitor_grid_N_Z"] = {
        "summary": f"best cell on net points N {best[1]} Z {best[2]:g} ({best[0]:+.1f} over four pairs"
                   f"{', a grid edge' if edge else ''}); registered cell N 6 Z -2: A->B 2025 "
                   f"{'caught after week ' + str(tally[(N0, Z0)][0]) if tally[(N0, Z0)][0] else 'missed'}, "
                   f"{tally[(N0, Z0)][1]} false of 23, net {tally[(N0, Z0)][2]:+.1f}; nested walk-forward: "
                   + "; ".join(wf_lines),
        "cells": {f"N{n}_Z{z:g}": {"catch_week": t[0], "false": t[1], "net_points": round(t[2], 2)}
                  for (n, z), t in tally.items()}}
    return tally


def null_and_power(C, results):
    S = seasons_of(C)
    y, se, wk, cl = C["y"], C["season"], C["week"], C["cluster"]
    rng = np.random.default_rng(SEED)
    print("\n### `monitor_null_false_alarm`: the false-alarm rate the weekly looks carry by construction\n")
    print(f"{DRAWS} draws per season-pair, each team-game's d sign-flipped at random (numpy seed {SEED}): the change "
          "is level by construction. Share of draws in which the N 6 / Z -2 monitor switches it off that season, %.\n")
    print("| Pair | " + " | ".join(str(s) for s in S) + " | mean |")
    print("|---|" + "---|" * (len(S) + 1))
    store = {}
    for name in PAIRS:
        off, on, _ = arms(C, name)
        d = np.abs(off - y) - np.abs(on - y)
        rates = []
        for s in S:
            m = se == s
            zp, weeks = null_paths(d[m], wk[m], cl[m], rng)
            store[(name, s)] = (zp, weeks)
            rates.append(100 * float((fire_week(zp, weeks, N0, Z0) >= 0).mean()))
        print(f"| {name} | " + " | ".join(f"{r:.1f}" for r in rates) + f" | {np.mean(rates):.1f} |")
    one_look = 100 * float(np.mean([(zp[:, -1] < Z0).mean() for zp, _ in store.values()]))
    base = float(np.mean([(fire_week(zp, weeks, N0, Z0) >= 0).mean() for zp, weeks in store.values()]))
    print(f"\n- One look at the season's end at z < -2 is wrong {one_look:.1f}% of the time on these draws (2.3% in "
          f"theory). The weekly looks from the 6th graded week make it **{100 * base:.1f}% a season**: a level change "
          f"is switched off in about 1 season in {1 / base:.0f}, and in {100 * (1 - (1 - base) ** 6):.0f}% of "
          "six-season stretches at least once.")
    print("\nBy grid cell, mean over the 24 season-pairs, % of level seasons switched off:\n")
    print("| N \\ Z | " + " | ".join(f"{z:g}" for z in GRID_Z) + " |")
    print("|---|" + "---|" * len(GRID_Z))
    null_cells = {}
    for n in GRID_N:
        out = []
        for z in GRID_Z:
            r = 100 * float(np.mean([(fire_week(zp, weeks, n, z) >= 0).mean() for zp, weeks in store.values()]))
            null_cells[f"N{n}_Z{z:g}"] = round(r, 2)
            out.append(f"{r:.1f}")
        print(f"| {n} | " + " | ".join(out) + " |")
    # power: 2025's A->B weekly effect is the truth
    name, s = KNOWN_BAD
    off, on, _ = arms(C, name)
    d = np.abs(off - y) - np.abs(on - y)
    m = se == s
    zp, weeks = boot_paths(d[m], wk[m], cl[m], rng)
    fw = fire_week(zp, weeks, N0, Z0)
    hit = fw >= 0
    med = int(np.median(np.array(weeks)[fw[hit]])) if hit.any() else None
    left = len(weeks) - 1 - int(np.median(fw[hit])) if hit.any() else None
    print(f"\n**Power.** If 2025's A->B weekly effect is the truth ({DRAWS} draws, team-games resampled with "
          f"replacement within each week): the N 6 / Z -2 monitor fires in **{100 * hit.mean():.0f}%** of draws, median "
          f"after week {med} ({left} graded weeks left). The season-end z is below -2 in "
          f"{100 * float((zp[:, -1] < Z0).mean()):.0f}% of draws.\n")
    print("| N \\ Z | " + " | ".join(f"{z:g}" for z in GRID_Z) + " |")
    print("|---|" + "---|" * len(GRID_Z))
    for n in GRID_N:
        out = []
        for z in GRID_Z:
            f = fire_week(zp, weeks, n, z)
            h = f >= 0
            out.append(f"{100 * h.mean():.0f}%" + (f" (week {int(np.median(np.array(weeks)[f[h]]))})" if h.any() else ""))
        print(f"| {n} | " + " | ".join(out) + " |")
    results["monitor_null_false_alarm"] = {
        "summary": f"a level change is switched off in {100 * base:.1f}% of seasons at N 6 / Z -2 (one season-end look "
                   f"{one_look:.1f}%); power when 2025's A->B weekly effect is the truth: fires in {100 * hit.mean():.0f}% "
                   f"of draws, median after week {med}",
        "null_pct_by_cell": null_cells}
    return base, float(hit.mean()), med


def power_curve(C, results):
    """What a monitor like this can detect: a level change (sign-flip draws) plus a constant extra miss a row."""
    S = seasons_of(C)
    y, se, wk, cl = C["y"], C["season"], C["week"], C["cluster"]
    rng = np.random.default_rng(SEED + 1)
    print("\n### `monitor_power_curve`: what size of harm the monitor can see\n")
    out_lines = []
    print("Sign-flip draws as above plus a true extra miss of X% of the error on every row of the season; share of "
          "seasons in which the N 6 / Z -2 monitor fires, mean of six seasons (median fire week).\n")
    grid_p = sorted(POWER_PCT + POWER_FINE)
    print(f"The registered sizes are {', '.join(f'{p:g}' for p in POWER_PCT)}; {', '.join(f'{p:g}' for p in POWER_FINE)} "
          "were added after the first run, because every registered size above 0 already fired in about nine seasons "
          "of ten.\n")
    print("| Pair | season SE of the miss change, % of the error | " + " | ".join(f"{p:g}%" for p in grid_p) + " |")
    print("|---|---|" + "---|" * len(grid_p))
    for name in PAIRS:
        off, on, _ = arms(C, name)
        d = np.abs(off - y) - np.abs(on - y)
        ses = [100 * zstat(d[se == s], cl[se == s])[1] / float(np.abs(off - y)[se == s].mean()) for s in S]
        cellsout = []
        for p in grid_p:
            rates, wks = [], []
            for s in S:
                m = se == s
                shift = -p / 100.0 * float(np.abs(off - y)[m].mean())
                zp, weeks = null_paths(d[m], wk[m], cl[m], rng, shift=shift)
                f = fire_week(zp, weeks, N0, Z0)
                rates.append(float((f >= 0).mean()))
                wks.extend(np.array(weeks)[f[f >= 0]].tolist())
            cellsout.append(f"{100 * np.mean(rates):.0f}%" + (f" ({int(np.median(wks))})" if wks else ""))
        print(f"| {name} | {np.mean(ses):.3f} | " + " | ".join(cellsout) + " |")
        out_lines.append(f"{name}: season SE {np.mean(ses):.3f}% of the error; fires "
                         + ", ".join(f"{c} at {p:g}%" for p, c in zip(grid_p, cellsout)))
    results["monitor_power_curve"] = {"summary": " // ".join(out_lines)}


def signals(C, results):
    wk6 = 6
    S = seasons_of(C)
    rk = np.nan_to_num(C["om_rookie"], nan=0.0) > 0
    R = {s: float(rk[(C["season"] == s) & (C["week"] <= wk6)].mean()) for s in S}
    fixed_bar = max(R[s] for s in S if s <= 2024)
    sig = {"fixed": {"fires": [s for s in S if s > 2024 and R[s] > fixed_bar]},
           "walk": {"fires": [s for i, s in enumerate(S) if i and R[s] > max(R[t] for t in S[:i])]}}
    if SIGNAL.exists():                       # worker 1's file, when it is still there: the same fire seasons
        w1 = json.loads(SIGNAL.read_text())
        assert all(sorted(w1["signal_rookie_share_w6_" + k]["fires"]) == sig[k]["fires"] for k in sig), (w1, sig)
    print("\n### The rookie-share signal (`signal_rookie_share_w6_fixed`, `signal_rookie_share_w6_walk`)\n")
    print("Found by looking at 2025, so 2025 is in-sample: these two cannot be read as a test of 2025. Off from the "
          f"week after week {wk6} in a season that fires; no performance is read.\n")
    print("R(s, 6): " + ", ".join(f"{s} {R[s]:.3f}" for s in S) + f"; fixed bar {fixed_bar:.3f}; fires fixed "
          f"{sig['fixed']['fires']}, walk-forward {sig['walk']['fires']}.\n")
    for var, key in (("signal_rookie_share_w6_fixed", "fixed"), ("signal_rookie_share_w6_walk", "walk")):
        fires = [int(s) for s in sig[key]["fires"]]
        lines = []
        for name in PAIRS:
            off, on, _ = arms(C, name)
            g = switch_after(off, on, C["season"], C["week"], {s: wk6 for s in fires})
            info = {}
            for s in seasons_of(C):
                weeks = sorted(int(w) for w in np.unique(C["week"][C["season"] == s]))
                path = replay(C["y"][C["season"] == s], off[C["season"] == s], on[C["season"] == s],
                              C["season"][C["season"] == s], C["week"][C["season"] == s], C["cluster"][C["season"] == s],
                              N=99)[0][s]["path"]
                info[s] = {"path": path, "fire": wk6 if s in fires else None, "fires": [wk6] if s in fires else [],
                           "back": [], "off_weeks": [w for w in weeks if w > wk6] if s in fires else [], "weeks": weeks}
            sm = summarise(C, off, on, g, info)
            show(f"`{var}`: {name}", sm, full=name in ("A->B seed 1", "F->G seed 1"))
            lines.append(f"{name}: {line(sm)}")
        results[var] = {"summary": "IN-SAMPLE (found on 2025). " + " // ".join(lines)}


def everything():
    C = load()
    import frames as FR
    FR.table(C)                               # asserts the registry's z values are reproduced
    # control: the monitor on off == on scores exactly 0
    info, g = replay(C["y"], C["served_F"], C["served_F"], C["season"], C["week"], C["cluster"])
    assert all(r["fire"] is None for r in info.values()) and np.array_equal(g, C["served_F"])
    assert all(v["gain"] == 0.0 for v in paired(C["y"], C["served_F"], g, C["season"], C["cluster"]).values())
    print("\ncontrol (off == on): no fire, scores exactly 0")
    results = {}
    primary(C, results)
    diag_pairs(C, results)
    grid(C, results)
    null_and_power(C, results)
    power_curve(C, results)
    signals(C, results)
    return results


def record(results):
    import protocol as P
    reg = P.Registry(REG)
    done = {e["variant"] for e in reg.entries() if e["result"] is not None}
    order = [PRIMARY] + [v for v in results if v != PRIMARY]
    for v in order:
        if v in done:
            print("already recorded:", v)
            continue
        reg.record(IDEA, v, results[v])
        print("recorded:", v)
    missing = [e["variant"] for e in P.Registry(REG).entries() if e["result"] is None]
    print("registered variants without a result:", missing or "none")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "selftest":
        selftest()
    elif cmd == "all":
        selftest()
        everything()
    elif cmd == "record":
        record(everything())
    elif cmd == "registry":
        import protocol as P
        print("| Variant | Role | Registered (UTC) | Result |\n|---|---|---|---|")
        for e in P.Registry(REG).entries():
            print(f"| `{e['variant']}` | {'PRIMARY' if e['primary'] else 'diagnostic'} | {e['registered_at'][:16]} | "
                  f"{P._result_cell(e['result'])} |")
    else:
        sys.exit(__doc__)
