"""Keeper prospect model: last-6 opportunity share in place of the last-4 share (WR, TE).
Offline research (numpy), owner 21 Dec 2026: "Start this now".

    python scripts/research_keeper_last6.py register   # the registration only (committed before scoring)
    python scripts/research_keeper_last6.py            # scores; reports/registry/keeper_last6.json(l)

Harness: scripts/research_keeper_recent_role.py (rows, fit and projection are keepers_fit's / keepers' own;
a variant only changes the feature list). The registered form and the reading: reports/research_keeper_last6.md.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import keepers as K  # noqa: E402
import keepers_fit as KF  # noqa: E402
import protocol as P  # noqa: E402
import research_keeper_recent_role as RR  # noqa: E402

IDEA = "keeper_last6"
REG = P.REGISTRY_DIR / "keeper_last6.jsonl"
OUT = P.REGISTRY_DIR / "keeper_last6.json"
TARGETS, POS = RR.TARGETS, RR.POS
BASE = list(K.PROSPECT_FEATURES)
DIFF = 0.20               # targeted rows: |last 6 - last 4| >= DIFF x the larger of the two
SOUND = ("a share over six games is the same measured role as over four, with less noise from one game "
         "(rule 3: one game is noise)")


def swap(n):
    return [k if k != "osh_l4" else f"osh_l{n}" for k in BASE]


# name: (window, cut week or None, spec, primary)
VARIANTS = {
    "l6_for_l4": (6, None, "last-6 opportunity share in place of the last-4 share, WR and TE, model otherwise unchanged", True),
    "cut14": (6, 14, "the primary with every input of season s cut at Week 14, vs today's model on the same cut", False),
    "cut10": (6, 10, "the primary with every input of season s cut at Week 10, vs today's model on the same cut", False),
    "l5_for_l4": (5, None, "last-5 share in place of last-4 (window neighbour)", False),
    "l8_for_l4": (8, None, "last-8 share in place of last-4 (window neighbour)", False),
}


def register():
    reg = P.Registry(REG)
    for name, (_n, _c, spec, prim) in VARIANTS.items():
        if reg.entry(IDEA, name) is None:
            reg.register(IDEA, name, spec, primary=prim)
    return reg


def add_windows(D, rows, cut=None):
    """osh_l5 / osh_l8 beside the harness's osh_l6 (same games, same cut)."""
    h, ids = D["hist"], D["ids"]
    for r in rows:
        gm = [(k, x) for k, x in (h.games.get(ids.get(r["pid"]) or "") or [])
              if k[0] == r["season"] and (cut is None or k[1] <= cut)]
        for n in (5, 8):
            r[f"osh_l{n}"] = RR._share(h, gm[-n:]) if gm else 0.0


def differs(r):
    a, b = r.get("osh_l6", 0.0), r.get("osh_l4", 0.0)
    return max(a, b) > 0 and abs(a - b) >= DIFF * max(a, b)


def clustered(rows, base, var, params, key="par", subset=None):
    """Pooled paired gain with the SE clustered by player (a player has a rookie and a second-year row)."""
    by = defaultdict(float)
    n = 0
    for i in base:
        if i in var and (subset is None or subset(rows[i])):
            by[rows[i]["pid"]] += RR.row_scores(rows[i], *base[i], params)[key] - RR.row_scores(rows[i], *var[i], params)[key]
            n += 1
    g = len(by)
    if g < 2:
        return {"n": n, "clusters": g, "gain": 0.0, "se": None, "z": None}
    m = sum(by.values()) / n
    cnt = defaultdict(int)
    for i in base:
        if i in var and (subset is None or subset(rows[i])):
            cnt[rows[i]["pid"]] += 1
    se = math.sqrt(g / (g - 1) * sum((by[c] - cnt[c] * m) ** 2 for c in by)) / n
    return {"n": n, "clusters": g, "gain": round(m, 4), "se": round(se, 4), "z": round(m / se, 2) if se else None}


def evaluate(rows, lst, params, base, entry):
    var = RR.predict(rows, lst)
    per, pool = RR.compare(rows, base, var, params)
    _, sub = RR.compare(rows, base, var, params, subset=differs)
    v = P.verdict(per, subset=sub, sound=SOUND, current=2026, seasons=tuple(TARGETS), registry_entry=entry)
    keys = ("adopt", "path", "two_se", "small_win", "reasons", "watch", "wins_or_ties", "registry", "expected_realised")
    return {"per_season": per, "pooled_rows": pool, "protocol_pooled": v["pooled"], "targeted": sub,
            "verdict": {k: v.get(k) for k in keys},
            "clustered": clustered(rows, base, var, params),
            "clustered_targeted": clustered(rows, base, var, params, subset=differs),
            "by_pos": {p: RR.compare(rows, base, var, params, pos=p)[1] for p in POS},
            "by_pos_season": {p: RR.compare(rows, base, var, params, pos=p)[0] for p in POS},
            "raw": RR.compare(rows, base, var, params, key="raw")[1],
            "brier": RR.compare(rows, base, var, params, key="brier")[1],
            "brier_season": RR.compare(rows, base, var, params, key="brier")[0],
            "brier_clustered": clustered(rows, base, var, params, key="brier"),
            "brier_targeted": RR.compare(rows, base, var, params, key="brier", subset=differs)[1]}, var


def live(D, rows, full, params):
    lr = RR.live_rows(D, full)
    out = {}
    for lab, before in (("fit_to_2025", 2026), ("fit_to_2026", 2027)):
        t = RR.live_table(rows, lr, swap(6), params, before)
        for r in lr:
            if r["pid"] in t:
                t[r["pid"]]["osh_l4"] = round(r["osh_l4"], 3)
        out[lab] = t
    return out


def wire():
    """Adds the last-6 fits to data/keepers_params.json (key keepers.L6_KEY) and nothing else: the fit the
    live recipe would make (target seasons before 2026), checked to reproduce today's served coefficients."""
    D = RR.load()
    rows, _ = RR.build_rows(D)
    params = json.loads(K.PARAMS_PATH.read_text())
    live = params["prospect"]
    today = KF.fit_prospect(rows, 2026, l6=False)
    for pos in POS:
        worst = max(abs(today[pos]["coef"][k] - v) for k, v in live[pos]["coef"].items())
        assert worst < 1e-3, (pos, worst, "these rows do not reproduce the served fit; nothing written")
    before = json.dumps({k: v for k, v in params.items() if k != K.L6_KEY}, sort_keys=True)
    params[K.L6_KEY] = KF.fit_l6(rows, 2026, live)
    assert before == json.dumps({k: v for k, v in params.items() if k != K.L6_KEY}, sort_keys=True)
    K.PARAMS_PATH.write_text(json.dumps(params, separators=(",", ":")))
    print(json.dumps(params[K.L6_KEY], indent=1))


def main():
    reg = register()
    if sys.argv[1:] == ["register"]:
        print(P.registry_table(REG))
        return
    if sys.argv[1:] == ["wire"]:
        return wire()
    params = K.load_params()
    D = RR.load()
    res = {"variants": {}}
    built = {}
    for cut in (None, 14, 10):
        rows, full = RR.build_rows(D, cut=cut)
        add_windows(D, rows, cut)
        built[cut] = (rows, RR.predict(rows, BASE), full)
    for name, (n, cut, _s, _p) in VARIANTS.items():
        rows, base, _ = built[cut]
        r, var = evaluate(rows, swap(n), params, base, reg.entry(IDEA, name))
        r["rows"], r["scored"] = len(rows), len(base)
        r["targeted_by_season"] = {t: sum(1 for i in base if differs(rows[i]) and rows[i]["target"] == t) for t in TARGETS}
        res["variants"][name] = r
        if name == "l6_for_l4":
            res["calibration"] = {"today": RR.calibration(rows, base, params), "on": RR.calibration(rows, var, params),
                                  "today_targeted": RR.calibration(rows, base, params, differs),
                                  "on_targeted": RR.calibration(rows, var, params, differs)}
        if reg.entry(IDEA, name)["result"] is None:
            reg.record(IDEA, name, {"summary": f"pooled {r['protocol_pooled']['gain']:+.3f} (z {r['protocol_pooled']['z']}), "
                                    f"player-clustered z {r['clustered']['z']}, 2026 z {r['per_season'][2026]['z']}, "
                                    f"targeted z {r['targeted']['z']} (n {r['targeted']['n']}), "
                                    f"adopt {r['verdict']['adopt']} ({r['verdict']['path']})"})
        print(name, json.dumps({k: r[k] for k in ("protocol_pooled", "clustered", "targeted", "verdict", "brier")}, default=str))
    rows, _b, full = built[None]
    res["live"] = live(D, rows, full, params)
    OUT.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
