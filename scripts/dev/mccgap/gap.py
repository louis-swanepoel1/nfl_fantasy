"""McConkey gap research (offline; numpy). reports/research_mcconkey_gap.md.

    python3 scripts/dev/mccgap/gap.py frame          # build the graded WR frame -> OUT/frame.npz + meta
    python3 scripts/dev/mccgap/gap.py bias           # bias tables by group (scored - served)
    python3 scripts/dev/mccgap/gap.py test           # the registered candidate, scored on the served number

The served WR number, rebuilt from the training job's keyed walk-forward file (origin/blend-train:wf/WR.json.gz:
L2, M1, E4, the rank recipe R3, the Base "champ") joined to the Base model's weekly rows
(.cache/matrix_rows_<season>_<week>.json: scored points, implied total, the lean's columns):
    raw    = max(E4 + walk-forward median shift, 0), or max(R3 + its shift, 0) where the rank member is served
    served = (1 - w) raw + w Base, w = blend_model.lean_weight_for (line, QB-change and return leans)
Targets and shares "as the owner reads them" come from nflverse's weekly stats (games before the week).
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS)]
CACHE = ROOT / ".cache"
OUT = Path(os.environ.get("MCCGAP_OUT", "/tmp/mccgap"))
TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)
SHIFT_MIN = 300
POS = "WR"


def wf_file():
    p = os.environ.get("MCCGAP_WF")
    if p:
        return json.load(gzip.open(p))
    raw = subprocess.run(["git", "-C", str(ROOT), "show", "origin/blend-train:wf/WR.json.gz"], capture_output=True,
                         check=True).stdout
    return json.load(gzip.open(io.BytesIO(raw)))


def stats():
    """{gsis: [(season, week, targets, team targets, pts_ppr)]} and snaps are in the rows already."""
    out = defaultdict(list)
    for s in range(2020, 2027):
        f = CACHE / f"stats_player_week_{s}.csv"
        team = defaultdict(float)
        rows = []
        with f.open() as fh:
            for r in csv.DictReader(fh):
                if r["season_type"] != "REG":
                    continue
                t = float(r["targets"] or 0)
                team[(int(r["week"]), r["team"])] += t
                rows.append((r["player_id"], int(r["week"]), r["team"], t, float(r.get("fantasy_points_ppr") or 0),
                             r["position"]))
        for pid, w, tm, t, pts, pos in rows:
            out[pid].append((s, w, t, team[(w, tm)], pts))
    for v in out.values():
        v.sort()
    return out


def frame():
    import blend_model as BM
    W = wf_file()
    S = W["series"]
    st = stats()
    recs, nofld = [], 0
    # the Base model's own fields (om_*) for seasons whose cached weekly rows predate them: .cache/own_model_rows
    om = {}
    with gzip.open(CACHE / "own_model_rows.json.gz") as fh:
        for r in json.load(fh)["rows"]:
            if r.get("pos") == POS:
                om[(r["season"], r["week"], str(r.get("sleeper_id")))] = r
    for s in TARGETS:
        for w in range(2, 19):
            f = CACHE / f"matrix_rows_{s}_{w:02d}.json"
            if not f.exists():
                continue
            for r in json.load(f.open()):
                if r.get("pos") != POS or r.get("actual") is None or not r.get("played"):
                    continue
                k = f"{s}|{w}|{r.get('gsis')}"
                if k not in S["E4"]:
                    continue
                if r.get("om_tsh") is None:
                    o = om.get((s, w, str(r.get("sleeper_id"))))
                    if o is None:
                        nofld += 1
                    else:
                        r = {**{a: b for a, b in o.items() if a.startswith(("om_", "qb_", "q_"))}, **r}
                g = [x for x in st.get(r["gsis"], ()) if (x[0], x[1]) < (s, w) and x[0] == s]
                l4 = g[-4:]
                sh = lambda q: (sum(x[2] for x in q) / max(sum(x[3] for x in q), 1.0)) if q else float("nan")
                recs.append(dict(
                    key=k, season=s, week=w, team=r.get("team"), name=r.get("name"), y=float(r["actual"]),
                    e4=S["E4"][k], l2=S["L2"][k], m1=S["M1"][k], r3=S["R3"].get(k, float("nan")),
                    r3m=S["R3m"].get(k, float("nan")), champ=S["champ"].get(k, float("nan")),
                    lw=BM.lean_weight_for(r.get("implied"), POS, r), lw_line=BM.lean_weight(r.get("implied"), POS),
                    implied=r.get("implied") or float("nan"), sleeper=r.get("sleeper") or float("nan"),
                    share=r.get("share") or 0.0, om_tsh=r.get("om_tsh_c", r.get("om_tsh")) or 0.0,
                    om_xtgt=r.get("om_xtgt_cq") or 0.0, exp_targets=r.get("exp_targets") or 0.0,
                    snap4=r.get("snap4") or 0.0, recent=r.get("recent") or 0.0, xfp=r.get("xfp") or 0.0,
                    om_ppg=r.get("om_ppg") or 0.0, om_g=r.get("om_g") or 0.0, om_shr=r.get("om_shr") or 0.0,
                    p_play=r.get("p_play") if r.get("p_play") is not None else 1.0,
                    n_games=len(g), l4_share=sh(l4), sea_share=sh(g), l4_tgt=(sum(x[2] for x in l4) / len(l4)) if l4 else float("nan"),
                    l4_n=len(l4)))
    recs.sort(key=lambda r: (r["season"], r["week"], r["key"]))
    A = {k: np.array([r[k] for r in recs]) for k in recs[0]}
    # walk-forward shifts (train_blend.shift_const): median(y - number) over every earlier graded row
    order = sorted(set(zip(A["season"].tolist(), A["week"].tolist())))
    sw = A["season"] * 100 + A["week"]
    use = ~np.isnan(A["r3"]) & (np.abs(A["r3"] - A["e4"]) > 1e-12)
    sh_e4, sh_r3 = np.zeros(len(sw)), np.zeros(len(sw))
    for s, w in order:
        te, tr = sw == s * 100 + w, sw < s * 100 + w
        if tr.sum() > SHIFT_MIN:
            sh_e4[te] = np.median((A["y"] - A["e4"])[tr])
            r3 = np.where(np.isnan(A["r3"]), A["e4"], A["r3"])
            sh_r3[te] = np.median((A["y"] - r3)[tr])
    raw = np.where(use, np.maximum(A["r3"] + sh_r3, 0.0), np.maximum(A["e4"] + sh_e4, 0.0))
    A["raw"], A["rank_served"], A["sh_e4"] = raw, use, sh_e4
    A["served"] = np.where(np.isnan(A["champ"]), raw, np.maximum((1 - A["lw"]) * raw + A["lw"] * A["champ"], 0.0))
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / "frame.npz", **A)
    print("rows without the Base fields", nofld)
    print("rows", len(sw), "rank served", int(use.sum()), "by season",
          {int(s): int((A["season"] == s).sum()) for s in TARGETS})
    for n in ("champ", "e4", "raw", "served", "sleeper"):
        k = ~np.isnan(A[n])
        print(f"MAE {n:8s} {np.abs(A[n][k] - A['y'][k]).mean():.4f}  n {int(k.sum())}")
    return A


def load():
    z = np.load(OUT / "frame.npz", allow_pickle=False)
    return {k: z[k] for k in z.files}


def clus(A):
    return np.array([f"{a}|{b}|{t}" for a, b, t in zip(A["season"], A["week"], A["team"])])


def bias_row(A, m, col="served"):
    """n, mean and median of (scored - number), share scored above it (+ z vs 50%, clustered by team-game)."""
    n = int(m.sum())
    if n < 30:
        return None
    d = (A["y"] - A[col])[m]
    above = (d > 0).astype(float)
    cl = clus(A)[m]
    u, inv = np.unique(cl, return_inverse=True)

    def cse(v):
        sums = np.bincount(inv, weights=v - v.mean())
        return math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
    return dict(n=n, mean=float(d.mean()), z_mean=float(d.mean() / cse(d)), median=float(np.median(d)),
                above=float(above.mean()), z_above=float((above.mean() - 0.5) / cse(above)),
                level=float(A[col][m].mean()), y=float(A["y"][m].mean()))


def table(A, groups, col="served"):
    print("| Rows | n | Served (avg) | Scored (avg) | Mean miss | z | Median miss | Scored above served | z vs 50% | 2026 above (n) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    out = {}
    for name, m in groups:
        b = bias_row(A, m, col)
        if b is None:
            print(f"| {name} | {int(m.sum())} | too few | | | | | | | |")
            continue
        m26 = m & (A["season"] == 2026)
        b26 = bias_row(A, m26, col)
        s26 = f"{100 * b26['above']:.0f}% ({b26['n']})" if b26 else f"n {int(m26.sum())}"
        print(f"| {name} | {b['n']} | {b['level']:.1f} | {b['y']:.1f} | {b['mean']:+.2f} | {b['z_mean']:+.1f} | "
              f"{b['median']:+.2f} | {100 * b['above']:.1f}% | {b['z_above']:+.1f} | {s26} |")
        out[name] = b
    return out


def top_mask(A, n, col="served"):
    out = np.zeros(len(A["y"]), bool)
    sw = A["season"] * 100 + A["week"]
    for q in np.unique(sw):
        i = np.where(sw == q)[0]
        out[i[np.argsort(-A[col][i], kind="stable")[:n]]] = True
    return out


def groups(A):
    l4, sea, tsh = A["l4_share"], A["sea_share"], A["om_tsh"]
    ok4 = A["l4_n"] >= 4
    G = {"A. level": [("all graded WR rows", np.ones(len(l4), bool))]}
    for lo, hi in ((0, 4), (4, 7), (7, 10), (10, 13), (13, 99)):
        G["A. level"].append((f"served {lo}-{hi if hi < 99 else '+'}", (A["served"] >= lo) & (A["served"] < hi)))
    G["A. level"] += [("top 24 by served", top_mask(A, 24)), ("top 12 by served", top_mask(A, 12))]
    G["B. last-4 target share (4 games this season)"] = [
        (f"{int(100 * lo)}-{int(100 * hi)}%" if hi < 1 else f"{int(100 * lo)}%+", ok4 & (l4 >= lo) & (l4 < hi))
        for lo, hi in ((0, .10), (.10, .15), (.15, .20), (.20, .25), (.25, .30), (.30, 9))]
    hi25 = ok4 & (l4 >= .25)
    G["B. last-4 target share (4 games this season)"] += [
        ("25%+ and top 24 by served (McConkey's group)", hi25 & top_mask(A, 24)),
        ("25%+, snaps 70%+", hi25 & (A["snap4"] >= .7))]
    d = l4 - sea
    G["C. role rising: last-4 share minus season share"] = [
        ("fell 5+ points", ok4 & (d <= -.05)), ("within 5", ok4 & (np.abs(d) < .05)),
        ("rose 5-8 points", ok4 & (d >= .05) & (d < .08)), ("rose 8+ points", ok4 & (d >= .08)),
        ("rose 5+, snaps 70%+", ok4 & (d >= .05) & (A["snap4"] >= .7)),
        ("rose 5+, snaps 70%+, last-4 share 20%+", ok4 & (d >= .05) & (A["snap4"] >= .7) & (l4 >= .20))]
    g = l4 - tsh
    G["D. the Blend's share input behind his last 4 (last-4 share minus om_tsh)"] = [
        ("input within 3 points", ok4 & (np.abs(g) < .03)), ("input 3-6 behind", ok4 & (g >= .03) & (g < .06)),
        ("input 6-9 behind", ok4 & (g >= .06) & (g < .09)), ("input 9+ behind", ok4 & (g >= .09)),
        ("input 9+ behind, snaps 70%+", ok4 & (g >= .09) & (A["snap4"] >= .7)),
        ("input 6+ behind, last-4 share 25%+", ok4 & (g >= .06) & (l4 >= .25)),
        ("input 3+ ahead", ok4 & (g <= -.03))]
    x = A["exp_targets"] - A["om_xtgt"]
    G["E. expected targets: volume model minus the Blend's input"] = [
        ("under 1", x < 1), ("1-2", (x >= 1) & (x < 2)), ("2-3", (x >= 2) & (x < 3)), ("3-4", (x >= 3) & (x < 4)),
        ("4+", x >= 4)]
    eff = np.where(A["xfp"] > 0, A["recent"] / np.maximum(A["xfp"], 1e-9), np.nan)
    vol = ok4 & (l4 >= .22)
    G["F. high volume (last-4 share 22%+) by recent efficiency (points / expected points)"] = [
        ("under 0.8 (weak)", vol & (eff < .8)), ("0.8-1.0", vol & (eff >= .8) & (eff < 1.0)),
        ("1.0-1.2", vol & (eff >= 1.0) & (eff < 1.2)), ("1.2+ (hot)", vol & (eff >= 1.2))]
    dm = A["champ"] - A["raw"]
    G["G. Base model minus the Blend's unleaned number"] = [
        ("Base 1.5+ lower", dm <= -1.5), ("within 1.5", np.abs(dm) < 1.5), ("Base 1.5-3 higher", (dm >= 1.5) & (dm < 3)),
        ("Base 3+ higher", dm >= 3)]
    ds = A["sleeper"] - A["served"]
    G["H. Sleeper minus served (benchmark only)"] = [
        ("Sleeper 2+ lower", ds <= -2), ("within 2", np.abs(ds) < 2), ("Sleeper 2-3 higher", (ds >= 2) & (ds < 3)),
        ("Sleeper 3+ higher", ds >= 3)]
    miss = (A["om_g"] >= 6) & ok4
    lowg = A["om_ppg"] - A["om_shr"]
    G["I. early games drag his season: last-4 points minus season points a game (xfp basis)"] = [
        ("recent 4+ over season, 6+ games", miss & (A["recent"] - A["om_ppg"] >= 4)),
        ("recent 2-4 over", miss & (A["recent"] - A["om_ppg"] >= 2) & (A["recent"] - A["om_ppg"] < 4)),
        ("within 2", miss & (np.abs(A["recent"] - A["om_ppg"]) < 2)),
        ("recent 2+ under", miss & (A["recent"] - A["om_ppg"] <= -2))]
    return G


def bias():
    A = load()
    for title, gs in groups(A).items():
        print(f"\n### {title}\n")
        table(A, gs)


# ---------------------------------------------------------------------------------------------- cut-short games
def snaps():
    """{(season, week, team, name): offence snap share} from nflverse snap counts (regular season)."""
    out = {}
    for s in range(2020, 2027):
        with (CACHE / f"snap_counts_{s}.csv").open() as fh:
            for r in csv.DictReader(fh):
                if r.get("game_type") == "REG":
                    out[(s, int(r["week"]), r["team"], r["player"])] = float(r["offense_pct"] or 0)
    return out


def cut_short(A):
    """Per row: his games this season before the week, cut-short ones (a snap share under half his median of the
    season's other games, median 50%+) in the last 6 and in the season, and his points a game with and without."""
    sn = snaps()
    names = {}
    for s in range(2020, 2027):
        with (CACHE / f"stats_player_week_{s}.csv").open() as fh:
            for r in csv.DictReader(fh):
                if r["season_type"] == "REG":
                    names[(s, int(r["week"]), r["player_id"])] = (r["team"], r["player_display_name"],
                                                                 float(r.get("fantasy_points_ppr") or 0))
    n6, nsea, gain, known = (np.zeros(len(A["y"])) for _ in range(4))
    for i, key in enumerate(A["key"]):
        s, w, pid = key.split("|")
        s, w = int(s), int(w)
        g = []
        for ww in range(1, w):
            q = names.get((s, ww, pid))
            if q and (s, ww, q[0], q[1]) in sn:
                g.append((ww, sn[(s, ww, q[0], q[1])], q[2]))
        if len(g) < 4:
            continue
        known[i] = 1
        flags = []
        for j, (_, pct, _) in enumerate(g):
            rest = sorted(x[1] for k, x in enumerate(g) if k != j)
            med = rest[len(rest) // 2]
            flags.append(med >= .5 and pct < .5 * med)
        n6[i], nsea[i] = sum(flags[-6:]), sum(flags)
        full = [x[2] for x, f in zip(g, flags) if not f]
        if full and nsea[i]:
            gain[i] = sum(full) / len(full) - sum(x[2] for x in g) / len(g)
    return known > 0, n6, nsea, gain


def bias2():
    A = load()
    known, n6, nsea, gain = cut_short(A)
    back = A["snap4"] >= .6
    top24 = top_mask(A, 24)
    print("\n### J. cut-short games (snap share under half his usual) in his history this season\n")
    table(A, [("4+ games with snap counts", known), ("none cut short", known & (nsea == 0)),
              ("1+ cut short this season", known & (nsea >= 1)),
              ("1+ in his last 6 games", known & (n6 >= 1)),
              ("1+ in his last 6, snaps back to 60%+", known & (n6 >= 1) & back),
              ("1+ this season, snaps back, served 7+", known & (nsea >= 1) & back & (A["served"] >= 7)),
              ("1+ this season, snaps back, last-4 share 20%+", known & (nsea >= 1) & back & (A["l4_share"] >= .20) & (A["l4_n"] >= 4)),
              ("full games average 1+ point over his season line, snaps back", known & (gain >= 1) & back),
              ("full games average 2+ over, snaps back", known & (gain >= 2) & back)])
    print("\n### K. starters (top 24 by served) by season: scored above the number\n")
    print("| Season | n | Served | Base | Sleeper | Served median miss | Base median miss | Sleeper median miss |\n|---|---|---|---|---|---|---|---|")
    for s in TARGETS:
        m = top24 & (A["season"] == s) & ~np.isnan(A["sleeper"])
        r = [bias_row(A, m, c) for c in ("served", "champ", "sleeper")]
        print(f"| {s} | {r[0]['n']} | " + " | ".join(f"{100 * x['above']:.1f}% (z {x['z_above']:+.1f})" for x in r) + " | "
              + " | ".join(f"{x['median']:+.2f}" for x in r) + " |")
    i = [j for j, k in enumerate(A["key"]) if k.endswith("00-0039915") and A["season"][j] == 2026]
    print("\nMcConkey 2026 rows: week, served, Base, Sleeper, scored, cut-short in last 6 / season, full-game gain")
    for j in i:
        print(f"| {A['week'][j]} | {A['served'][j]:.1f} | {A['champ'][j]:.1f} | {A['sleeper'][j]:.1f} | {A['y'][j]:.1f} | "
              f"{int(n6[j])} / {int(nsea[j])} | {gain[j]:+.1f} |")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "bias"
    if cmd == "frame":
        frame()
    elif cmd == "bias":
        bias()
    elif cmd == "bias2":
        bias2()
    else:
        import cand
        cand.main(sys.argv[2:])
