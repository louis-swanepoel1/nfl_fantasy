"""Defense vs a new starting QB, by tier (offline; numpy). Research queue, 28 Nov 2026.

    python scripts/def_newqb_eval.py          # writes reports/def_newqb.json (+ a table on stdout)

Question (owner): a defense facing a new starter may score more (sacks, INTs), but new QBs come in
levels: a high-pick rookie is closer to an established starter than a career backup.

Every DEF row of the decision matrix 2021-26 (graded: played, actual known), joined point-in-time to
the opponent's expected starter (the QB row with qb_start = 1 for the opponent that week, as
own_model.add_fields; nflverse weekly stats for his history, DynastyProcess / nflverse draft data):
  new       he started none of the opponent's last 6 games (most pass attempts; a relief
            appearance still counts as new)
  tier      for a new starter, by prior quality known before kickoff:
              vet   16+ career starts (any team) before this week
              r1    under 16 starts, drafted in round 1 (picks 1-32)
              mid   under 16 starts, picks 33-100 (rounds 2-3)
              late  under 16 starts, pick 101+ or undrafted (career backups)
  qb_good   the opponent receivers' expected-QB quality (qb_quality's index, shrunk toward a
            backup prior by draft round), the median over the opponent's skill rows that week
College production: no free player-level college source reachable from here (CFBD needs a key and
its host is blocked; sportsdataverse's cfbfastR play-by-play CSVs, ~450 MB a season, download but are
not aggregated by player); not used.

1. Effect sizes per tier: DEF points against our own projection (own_model, walk-forward), and sacks
   and INTs against the component model's point-in-time inputs (OLS of the count on the
   def_components log-ratio features + tier dummies; SEs clustered by game).
2. As own_model DEF inputs (the live DEF design), rolling origin 2021-26 on identical rows, under
   both adoption paths (own_model.adopt_verdict; targeted rows: games against a new starter).
"""
from __future__ import annotations

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
from sources import ROOT  # noqa: E402
from stats import cluster_mean  # noqa: E402

OUT = ROOT / "reports" / "def_newqb.json"
DEF_PKL = Path("/tmp/claude-0/-home-user-nfl-fantasy/49b152fd-9444-5709-ad69-3ddcc86b5199/scratchpad/def_comp_data.pkl")
TIERS = ("vet", "r1", "mid", "late")
X_KEYS = ("db", "att", "qb_sack", "qb_prs", "qb_int", "qb_bad", "off_sack", "off_int", "def_sack", "def_prs",
          "def_int", "spread")


tier_of = OM.qb_tier            # vet / r1 / mid / late (own_model, the live definition)


def is_new(hist, q: str, team: str, s: int, w: int, n: int = 6) -> bool:
    return hist.new_starter(q, team, s, w, n)


def expected_starters(rows: list[dict]) -> dict:
    """{(season, week, team): (gsis, p_play)}: the QB row with qb_start = 1 (highest p_play_roles)."""
    ids = E.sleeper_to_gsis()
    out = {}
    for r in rows:
        if r.get("pos") != "QB" or r.get("qb_start") != 1.0:
            continue
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        if not g:
            continue
        k = (r["season"], r["week"], r.get("team"))
        pp = float(r.get("p_play_roles", r.get("p_play")) or 1.0)   # the starter choice reads the roles field
        if k not in out or pp > out[k][1]:
            out[k] = (g, pp)
    return out


def team_qb_good(rows: list[dict]) -> dict:
    by = defaultdict(list)
    for r in rows:
        if r.get("pos") in OM.SKILL and r.get("qb_good") is not None:
            by[(r["season"], r["week"], r.get("team"))].append(float(r["qb_good"]))
    return {k: float(np.median(v)) for k, v in by.items()}


def ols(X, y, cl):
    """OLS with SEs clustered by `cl` (CR0)."""
    XtX = np.linalg.pinv(X.T @ X)
    b = XtX @ X.T @ y
    e = y - X @ b
    meat = np.zeros((X.shape[1], X.shape[1]))
    groups = defaultdict(list)
    for i, c in enumerate(cl):
        groups[c].append(i)
    for idx in groups.values():
        s = X[idx].T @ e[idx]
        meat += np.outer(s, s)
    V = XtX @ meat @ XtX
    return b, np.sqrt(np.maximum(np.diag(V), 0))


def effects(D, base, m, new, tier) -> dict:
    """DEF points against our own projection, per tier (mean residual, SE clustered by game), and
    each tier's difference from the rows that don't face a new starter."""
    res = D.actual - base
    eff = {}
    ref = m & (new == 0)
    for k in ("all_new",) + TIERS + ("not_new",):
        sel = m & ((new == 1) if k == "all_new" else (new == 0) if k == "not_new" else (tier == k))
        if sel.sum() < 5:
            continue
        c = cluster_mean(res[sel].tolist(), D.cluster[sel].tolist())
        eff[k] = {"n": int(sel.sum()), "resid": round(c["mean"], 2), "se": None if c["se"] is None else round(c["se"], 2),
                  "actual": round(float(D.actual[sel].mean()), 2), "proj": round(float(base[sel].mean()), 2),
                  "vs_not_new": round(c["mean"] - float(res[ref].mean()), 2),
                  "by_season": {int(Y): int((sel & (D.season == Y)).sum()) for Y in E.TARGETS}}
    return eff


def components(D, feats, tier) -> dict:
    """Sacks and INTs beyond the component model's point-in-time inputs: OLS of the count on the
    def_components log-ratio features + tier dummies (2020-26 rows with features; SEs by game)."""
    comp = {}
    Xr, Ys, Yi, cl, tr = [], [], [], [], []
    for i in np.where((D.pos == "DEF") & D.trainable)[0]:
        r = D.rows[i]
        fo = feats.get((r["season"], r["week"], r["team"]))
        if not fo:
            continue
        f, o = fo
        Xr.append([1.0] + [float(f["x"].get(k, 0.0)) for k in X_KEYS] + [float(tier[i] == k) for k in TIERS])
        Ys.append(o["sack"]); Yi.append(o["int"]); cl.append(D.cluster[i]); tr.append(tier[i])
    if not Xr:
        return comp
    Xa = np.array(Xr); tr = np.array(tr, dtype=object)
    k0 = 1 + len(X_KEYS)
    for name, y in (("sacks", np.array(Ys)), ("ints", np.array(Yi))):
        b, se = ols(Xa, y, cl)
        comp[name] = {"mean": round(float(y.mean()), 3), "n": len(y),
                      "tiers": {t: {"n": int((tr == t).sum()),
                                    "raw_mean": round(float(y[tr == t].mean()), 3) if (tr == t).any() else None,
                                    "effect": round(float(b[k0 + j]), 3), "se": round(float(se[k0 + j]), 3),
                                    "z": round(float(b[k0 + j] / se[k0 + j]), 2) if se[k0 + j] else None}
                                for j, t in enumerate(TIERS)}}
    return comp


def main():
    import own_model_exp2 as X2
    lab = X2.Lab(lambda *a: None)
    D, cols, live_base = lab.D, lab.cols, lab.R.base
    # the control: own_model without the new-starter fields (live_base is own_model as it is now)
    base = lab.walk(lambda p: [x for x in OM.FEATURES[p] if x not in OM._DEFQB], positions=("DEF",))
    hist = E.history_from_cache()
    starters = expected_starters(D.rows)
    qgood = team_qb_good(D.rows)
    import calibrate as C
    opp = C.opponents()
    feats = {}
    if DEF_PKL.exists():
        dd = pickle.loads(DEF_PKL.read_bytes())
        feats = {(f["season"], f["week"], f["team"]): (f, o) for f, o in dd["feats"]}
    n = D.n
    tier = np.array([""] * n, dtype=object)
    new = np.zeros(n)
    qg = np.full(n, np.nan)
    starts_arr = np.full(n, np.nan)
    for i, r in enumerate(D.rows):
        if r["pos"] != "DEF":
            continue
        s, w, t = r["season"], r["week"], r["team"]
        o = opp.get((s, w, t))
        st = starters.get((s, w, o))
        q = st[0] if st else ((feats.get((s, w, t)) or ({},))[0].get("starter"))
        qg[i] = qgood.get((s, w, o), np.nan)
        if not q or not o:
            continue
        idx = hist.qb_index(q, s, w)
        starts_arr[i] = idx["starts"]
        if is_new(hist, q, o, s, w):
            new[i] = 1.0
            d = hist.draft.get(q)
            pick = d[1] if d and d[1] else None
            tier[i] = tier_of(pick, int(idx["starts"]))
    m = D.graded & (D.pos == "DEF") & np.isin(D.season, E.TARGETS) & ~np.isnan(base)
    out = {"rows": int(m.sum()), "new_rows": int((m & (new == 1)).sum()),
           "tiers": {k: int((m & (tier == k)).sum()) for k in TIERS}}
    out["def_points_vs_own"] = effects(D, base, m, new, tier)
    out["components"] = components(D, feats, tier)
    # 1c. ex post (NOT point-in-time): the QB who actually started, new when he started none of the
    # opponent's last 6 games. How big the effect would be if we always knew; the depth chart and
    # Sleeper status catch only part of these before kickoff.
    tier_x = np.array([""] * n, dtype=object)
    new_x = np.zeros(n)
    for i, r in enumerate(D.rows):
        if r["pos"] != "DEF":
            continue
        s, w, t = r["season"], r["week"], r["team"]
        o = opp.get((s, w, t))
        q = hist.starter_of(o, s, w) if o else None
        if q and is_new(hist, q, o, s, w):
            new_x[i] = 1.0
            d = hist.draft.get(q)
            tier_x[i] = tier_of(d[1] if d and d[1] else None, int(hist.qb_index(q, s, w)["starts"]))
    out["ex_post"] = {"new_rows": int((m & (new_x == 1)).sum()),
                      "caught_before_kickoff": int((m & (new_x == 1) & (new == 1)).sum()),
                      "tiers": {k: int((m & (tier_x == k)).sum()) for k in TIERS},
                      "def_points_vs_own": effects(D, base, m, new_x, tier_x), "components": components(D, feats, tier_x)}
    # 2. as own_model DEF inputs, rolling origin
    cols_new = {"def_nq": new, "def_nq_r1": (tier == "r1").astype(float), "def_nq_mid": (tier == "mid").astype(float),
                "def_nq_late": (tier == "late").astype(float), "def_nq_vet": (tier == "vet").astype(float),
                "def_nq_weak": ((tier == "late") | (tier == "mid")).astype(float),
                "def_opp_qbq": np.nan_to_num(qg, nan=0.0), "def_opp_starts": np.log1p(np.nan_to_num(starts_arr, nan=0.0))}
    variants = {"new (flat)": ["def_nq"], "tiers r1/mid/late/vet": ["def_nq_r1", "def_nq_mid", "def_nq_late", "def_nq_vet"],
                "weak new (mid+late)": ["def_nq_weak"], "late only": ["def_nq_late"],
                "opp QB quality": ["def_opp_qbq"], "opp QB starts (log)": ["def_opp_starts"],
                "weak new + quality": ["def_nq_weak", "def_opp_qbq"]}
    sound = ("a defense facing a career backup making his first start for the team scores more; a high pick "
             "or a veteran less so (effect sizes above)")
    target = m & (new == 1)
    vres = {}
    for name, add in variants.items():
        pred = lab.walk(lambda p, add=add: [x for x in OM.FEATURES[p] if x not in OM._DEFQB] + (add if p == "DEF" else []),
                        override=cols_new, positions=("DEF",))
        tab = E.by_pos_season(D, base, pred, positions=("DEF",))
        sub = lab.subset_pos(base, pred, target, "DEF") if hasattr(lab, "subset_pos") else C.compare(D, base, pred, target)
        v = OM.adopt_verdict(tab["DEF"]["seasons"], sub, sound)
        vres[name] = {"adopt": v["adopt"], "path": v["path"], "reasons": v["reasons"] or v["two_se"],
                      "pooled": tab["DEF"]["pooled"], "seasons": {int(Y): {"pct": d.get("pct"), "z": P._z(d)}
                                                                   for Y, d in tab["DEF"]["seasons"].items()},
                      "targeted": sub}
        pl = tab["DEF"]["pooled"]
        print(f"{name:26s} pooled {100 * (pl['pct'] or 0):+.2f}% z {pl['z']} | 2026 "
              f"{100 * (vres[name]['seasons'].get(2026, {}).get('pct') or 0):+.2f}% | new-QB rows n {sub.get('n')} "
              f"{100 * (sub.get('pct') or 0):+.2f}% z {sub.get('z')} | {'ADOPT ' + v['path'] if v['adopt'] else 'no'}", flush=True)
    out["variants"] = vres
    # own_model as it is now (def_nq_late read from the rows, own_model.def_fields) against the control
    tab = E.by_pos_season(D, base, live_base, positions=("DEF",))
    sub = C.compare(D, base, live_base, target)
    v = OM.adopt_verdict(tab["DEF"]["seasons"], sub, sound)
    agree = float(np.mean(cols.col("def_nq_late")[m] == (tier[m] == "late")))
    out["own_model_now"] = {"adopt": v["adopt"], "path": v["path"], "pooled": tab["DEF"]["pooled"],
                            "seasons": {int(Y): {"pct": d.get("pct"), "z": P._z(d)} for Y, d in tab["DEF"]["seasons"].items()},
                            "targeted": sub, "row_field_agrees": round(agree, 4)}
    pl = tab["DEF"]["pooled"]
    print(f"{'own_model now (row field)':26s} pooled {100 * (pl['pct'] or 0):+.2f}% z {pl['z']} | targeted z {sub.get('z')} | "
          f"row field agrees {agree:.3f} | {'ADOPT ' + v['path'] if v['adopt'] else 'no'}")
    # live: this week's DEF rows facing a new starter
    cur = (D.season == P.CURRENT)
    wk = int(D.week[cur].max()) if cur.any() else None
    live = []
    for i in np.where(cur & (D.week == wk) & (D.pos == "DEF") & (new == 1))[0]:
        r = D.rows[i]
        o = opp.get((r["season"], r["week"], r["team"]))
        st = starters.get((r["season"], r["week"], o))
        live.append({"defense": r["team"], "opp": o, "qb": st[0] if st else None, "tier": tier[i],
                     "starts": None if np.isnan(starts_arr[i]) else int(starts_arr[i])})
    out["live"] = {"week": wk, "rows": live}
    OUT.write_text(json.dumps(E._clean(out), indent=1))
    print(json.dumps({k: out[k] for k in ("rows", "new_rows", "tiers")}))
    for label, blk in (("pre-kickoff", out), ("ex post", out["ex_post"])):
        for k, v in blk["def_points_vs_own"].items():
            print(f"[{label}] DEF pts {k:8s} n {v['n']:4d} actual {v['actual']:5.2f} proj {v['proj']:5.2f} "
                  f"resid {v['resid']:+.2f} ± {v['se']} (vs not new {v['vs_not_new']:+.2f})")
        for name, c in blk["components"].items():
            for t, d in c["tiers"].items():
                print(f"[{label}] {name} {t:5s} n {d['n']:4d} raw {d['raw_mean']} effect {d['effect']:+.3f} ± {d['se']} (z {d['z']})")
    print("ex post new rows", out["ex_post"]["new_rows"], "caught before kickoff", out["ex_post"]["caught_before_kickoff"])
    print("live", out["live"])
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
