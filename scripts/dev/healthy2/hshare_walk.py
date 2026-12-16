"""The walk and the case view of hshare.py (numpy)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))

from hshare import DIR, IDEA, OUT, POS3, PRIMARY, SHARE_UP, SOUND  # noqa: E402
from sources import ROOT  # noqa: E402

VARIANTS = {   # name: (registered text, field filter)
    PRIMARY: ("a player not listed hurt this week reads his fully healthy games (no game status and no limited or "
              "DNP injury line that week): model.role's shares shrunk by 2 games toward every game and its window "
              "(vol, xfp, rz, gl, snap4, recent) on the healthy games with 2+; own_model's usage behind om_tsh/om_csh "
              "the same way; listed now: every game. RB, WR, TE Base model", lambda f: True),
    "usage_only": ("diagnostic: only own_model's usage (the om_* fields) reads healthy games", lambda f: f.startswith("om_")),
    "window_only": ("diagnostic: only model.role (the matrix fields) reads healthy games", lambda f: not f.startswith("om_")),
}


def load_side(pattern="side_*.json"):
    by = {}
    for p in sorted(DIR.glob(pattern)):
        for k, v in json.loads(p.read_text()).items():
            s, w, g = k.split("|")
            by[(int(s), int(w), g)] = v
            if v["meta"][0]:
                by[(int(s), int(w), "sid:" + str(v["meta"][0]))] = v
            by[(int(s), int(w), v["meta"][1], v["meta"][2])] = v
    return by


def find(by, r):
    return (by.get((r["season"], r["week"], r.get("gsis"))) if r.get("gsis") else None) \
        or (by.get((r["season"], r["week"], "sid:" + str(r["sleeper_id"]))) if r.get("sleeper_id") else None) \
        or by.get((r["season"], r["week"], r.get("name"), r.get("team")))


ROUND2 = {   # registered 16 Dec 2026 after the primary's result, before these were scored; diagnostics only
    "healthy_k2_matched": ("diagnostic: the primary, a field moved only where the packed row matches the rebuilt "
                           "off value (2e-3 or 1%); a robustness check on the join", "side", lambda f: True),
    "hurt_now": ("diagnostic: a player listed hurt now reads own_model's usage over his played-hurt games (shrunk by "
                 "2 games toward every game); everyone else every game", "sideh", lambda f: f.startswith("om_")),
}


def walk2() -> None:
    import numpy as np
    import calibrate as C
    import healthy_share as HS
    import own_model as OM
    import own_model_eval as E
    import own_views as OV
    import protocol as P

    reg = P.Registry(ROOT / "reports" / "registry" / "healthy_share_20261216.json")
    for name, (text, _, _) in ROUND2.items():
        if reg.entry(IDEA, name) is None:
            reg.register(IDEA, name, text, primary=False)
    rows = E.augmented_rows()
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    opp = C.opponents()
    D = C.Data(rows, opp)
    a = np.load(DIR / "preds.npz")["base"]
    n_hurt, listed = np.zeros(len(rows), int), np.zeros(len(rows), bool)
    for i, r in enumerate(rows):
        if r["pos"] in POS3:
            g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
            past = [k for k, _ in hist.before(g, r["season"], r["week"]) if k[0] == r["season"]] if g else []
            n_hurt[i] = sum(1 for (s_, w_) in past if hist.played_hurt(g, s_, w_))
            rep = hist.news.report(r["season"], r["week"], g) if g else None
            listed[i] = HS.hurt_line(r.get("status"), r.get("practice"), rep[2] if rep else None)
    masks = {"targeted: healthy now, 2+ played-hurt games": ~listed & (n_hurt >= 2),
             "healthy now, 1+ played-hurt game": ~listed & (n_hurt >= 1),
             "listed now, 1+ played-hurt game": listed & (n_hurt >= 1),
             "listed now, 2+ played-hurt games": listed & (n_hurt >= 2)}
    la = [None if np.isnan(x) else float(x) for x in a]
    cl = list(D.cluster)
    out = json.loads(OUT.read_text())
    for name, (_, src, keep) in ROUND2.items():
        by = load_side("sideh_*.json" if src == "sideh" else "side_*.json")
        new, skipped, moved = [], 0, 0
        for r in rows:
            b = dict(r)
            v = find(by, r) if r["pos"] in POS3 else None
            for f, (x, y) in ((v or {}).get("d") or {}).items():
                if keep(f) and isinstance(r.get(f), (int, float)):
                    if abs(r[f] - x) <= max(2e-3, 0.01 * abs(x)):
                        b[f] = r[f] + (y - x)
                        moved += 1
                    else:
                        skipped += 1
            new.append(b)
        Dn = C.Data(new, opp)
        bp = E.walk(Dn, E.Cols(Dn), lambda p: OM.FEATURES[p], positions=POS3)
        lb = [None if np.isnan(x) else float(x) for x in bp]
        tab = E.by_pos_season(D, a, bp, positions=POS3)
        print(f"{name}: fields moved {moved}, skipped (no match) {skipped}")
        print(E.fmt(tab, name))
        res = {"table": tab, "subsets": {}, "moved": moved, "skipped": skipped}
        for pos in POS3:
            gm = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos)
            res["subsets"][pos] = {}
            for label, m in masks.items():
                ix = [i for i in range(len(rows)) if gm[i] and m[i]]
                s = OV.subset_compare([rows[i] for i in ix], [la[i] for i in ix], [lb[i] for i in ix], lambda r: True,
                                      [cl[i] for i in ix])
                res["subsets"][pos][label] = s
                print(f"{name:18s} {pos:3s} {label:44s} n {s.get('n', 0):6d} pct {s.get('pct')} z {s.get('z')}", flush=True)
        out["variants"][name] = res
        if reg.entry(IDEA, name)["result"] is None:
            reg.record(IDEA, name, {p: {"pooled": tab[p]["pooled"]} for p in tab})
    OUT.write_text(json.dumps(E._clean(out), indent=1, default=str))


def walk() -> None:
    import numpy as np
    import calibrate as C
    import healthy_share as HS
    import own_model as OM
    import own_model_eval as E
    import own_views as OV
    import protocol as P

    reg = P.Registry(ROOT / "reports" / "registry" / "healthy_share_20261216.json")
    if reg.entry(IDEA, PRIMARY) is None:
        for name, (text, _) in VARIANTS.items():
            reg.register(IDEA, name, text, primary=name == PRIMARY)
        reg.register(IDEA, "control", "the rows written through the same path with no change: must score exactly 0",
                     primary=False)
    by = load_side()
    rows = E.augmented_rows()
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    feats = {p: set(OM.FEATURES[p]) for p in POS3}
    stats = {"rows": 0, "joined": 0, "vol_matches": 0, "tsh_matches": 0, "input_changed": 0}
    sets = {n: [] for n in VARIANTS}
    control, info = [], []
    for r in rows:
        v = find(by, r) if r["pos"] in POS3 else None
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        rec = {"n_hurt": 0, "listed": False, "dsh": 0.0, "changed": False}
        if r["pos"] in POS3:
            stats["rows"] += 1
            past = [k for k, _ in hist.before(g, r["season"], r["week"]) if k[0] == r["season"]] if g else []
            rec["n_hurt"] = sum(1 for (s_, w_) in past if hist.played_hurt(g, s_, w_))
            rep = hist.news.report(r["season"], r["week"], g) if g else None
            rec["listed"] = HS.hurt_line(r.get("status"), r.get("practice"), rep[2] if rep else None)
        d = (v or {}).get("d") or {}
        if v:
            stats["joined"] += 1
            for f, key in (("vol", "vol_matches"), ("om_tsh", "tsh_matches")):
                stats[key] += f not in d or abs((r.get(f) or 0) - d[f][0]) < 2e-3
            k = "om_csh" if r["pos"] == "RB" else "om_tsh"
            rec["dsh"] = (d[k][1] - d[k][0]) if k in d else 0.0
            rec["changed"] = any(f in feats[r["pos"]] and abs(b - a) > 1e-6 for f, (a, b) in d.items())
            stats["input_changed"] += rec["changed"]
        info.append(rec)
        control.append(dict(r))
        for n, (_, keep) in VARIANTS.items():
            b = dict(r)
            for f, (a, c) in d.items():
                if keep(f) and isinstance(r.get(f), (int, float)):
                    b[f] = r[f] + (c - a)
            sets[n].append(b)
    print(stats, flush=True)
    opp = C.opponents()
    preds = {}
    for name, rs in [("base", rows), ("control", control)] + list(sets.items()):
        t = time.time()
        D = C.Data(rs, opp)
        preds[name] = E.walk(D, E.Cols(D), lambda p: OM.FEATURES[p], positions=POS3)
        print(f"{name} walked ({time.time() - t:.0f}s)", flush=True)
    np.savez(DIR / "preds.npz", **preds)
    D = C.Data(rows, opp)
    a = preds["base"]
    n_hurt = np.array([x["n_hurt"] for x in info])
    listed = np.array([x["listed"] for x in info])
    dsh = np.array([x["dsh"] for x in info])
    changed = np.array([x["changed"] for x in info])
    lvl = np.fmax(np.nan_to_num(D.base), np.nan_to_num(D.recent))
    ev = [OV.events(r) for r in rows]
    masks = {"targeted: healthy now, 2+ played-hurt games": ~listed & (n_hurt >= 2),
             "healthy now, 1+ played-hurt game": ~listed & (n_hurt >= 1),
             f"McConkey-like: share up {SHARE_UP:g}+": ~listed & (n_hurt >= 1) & (dsh >= SHARE_UP),
             f"share down {SHARE_UP:g}+": ~listed & (n_hurt >= 1) & (dsh <= -SHARE_UP),
             "listed now, 1+ played-hurt game": listed & (n_hurt >= 1),
             "any input changed": changed, "no input changed": ~changed, "starters (level 10+)": lvl >= 10,
             "targeted starters": ~listed & (n_hurt >= 2) & (lvl >= 10),
             **{f"event: {k}": np.array([e[k] for e in ev]) for k in ("qb_change", "teammate_out", "returner", "new_team")}}
    cl = list(D.cluster)
    la = [None if np.isnan(x) else float(x) for x in a]
    out = {"stats": stats, "variants": {}}
    for name in ["control"] + list(VARIANTS):
        b = preds[name]
        lb = [None if np.isnan(x) else float(x) for x in b]
        tab = E.by_pos_season(D, a, b, positions=POS3)
        print(E.fmt(tab, name))
        res = {"table": tab, "subsets": {}, "verdict": {}, "player_season": {}, "moves": {}}
        for pos in POS3:
            gm = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos)
            res["subsets"][pos] = {}
            mv = np.abs(b - a)[gm & ~np.isnan(a) & ~np.isnan(b)]
            res["moves"][pos] = {"mean": float(mv.mean()), "p99": float(np.percentile(mv, 99)), "max": float(mv.max()),
                                 "over_0.5": int((mv > 0.5).sum()), "n": int(mv.size)}
            if name == "control":
                continue
            for label, m in masks.items():
                ix = [i for i in range(len(rows)) if gm[i] and m[i]]
                s = OV.subset_compare([rows[i] for i in ix], [la[i] for i in ix], [lb[i] for i in ix], lambda r: True,
                                      [cl[i] for i in ix])
                res["subsets"][pos][label] = s
                print(f"{name:12s} {pos:3s} {label:44s} n {s.get('n', 0):6d} gain {s.get('gain')} pct {s.get('pct')} z {s.get('z')}")
            v = P.verdict(tab[pos]["seasons"], subset=res["subsets"][pos]["targeted: healthy now, 2+ played-hurt games"],
                          sound=SOUND, registry_entry=reg.entry(IDEA, name))
            res["verdict"][pos] = v
            print(f"{name} {pos}: adopt {v['adopt']} path {v['path']} two_se {v['two_se']} reasons {v['reasons']}", flush=True)
            items = [{"key": r.get("gsis") or r.get("sleeper_id") or r.get("name"), "season": r["season"],
                      "week": r["week"], "pos": r["pos"], "name": r.get("name"), "sleeper_id": r.get("sleeper_id"),
                      "gsis": r.get("gsis"), "team": r.get("team"), "actual": r["actual"], "old": la[i], "new": lb[i]}
                     for i, r in enumerate(rows) if gm[i] and la[i] is not None and lb[i] is not None]
            try:
                res["player_season"][pos] = OV.player_season_view(items, "old", "new")
            except Exception as e:  # noqa: BLE001
                res["player_season"][pos] = {"error": repr(e)}
            print(name, pos, "moves", res["moves"][pos], "player-season", json.dumps(res["player_season"][pos], default=str)[:500])
        out["variants"][name] = res
        if reg.entry(IDEA, name)["result"] is None:
            reg.record(IDEA, name, {p: {"pooled": tab[p]["pooled"], "adopt": res["verdict"].get(p, {}).get("adopt"),
                                        "path": res["verdict"].get(p, {}).get("path")} for p in tab})
    OUT.write_text(json.dumps(E._clean(out), indent=1, default=str))
    print(P.registry_table(reg.path))


def case(names) -> None:
    by = {}
    for p in sorted(DIR.glob("side_2026.json")):
        by.update(json.loads(p.read_text()))
    keys = ("share", "om_tsh", "om_csh", "exp_targets", "vol", "xfp", "snap4", "recent", "om_xtgt_cq", "om_xpts_cq")
    for k, v in sorted(by.items(), key=lambda kv: (kv[1]["meta"][1], int(kv[0].split("|")[1]))):
        if any(n.lower() in (v["meta"][1] or "").lower() for n in names):
            print(k.split("|")[1], v["meta"][1], v["meta"][4], v["meta"][5],
                  {f: [round(x, 3) for x in v["d"][f]] for f in keys if f in v["d"]})
