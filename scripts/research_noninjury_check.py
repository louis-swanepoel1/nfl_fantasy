"""Full check of the reason split in the chance-of-playing table (research_noninjury_reasons.py rows
must have run for both sides). Offline; numpy.

Rows rebuilt from raw data with matrix.week_rows on every week 2020-26, twice: base (the table as it
was, features.PlayProbability.SPLIT False) and new (the split). own_model's inputs are added again on
each side (own_model.add_fields, the cached history), the champion (own_model.FEATURES) is walked
rolling origin 2021-26 on each, and new is scored against base on identical graded rows (aligned by
season, week, position and player), paired, SEs clustered by team-game, seasons pooled with equal
weights (protocol). The control (base against itself) must score exactly 0.

Targeted rows (registered): every row of a team-week where a player had a non-injury DNP on the final
report (status.reason_class "ni", any status): the players themselves and their teammates, whose roles
read the chance (rule 3's out_now, own_model's availability-weighted shares).
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import features as F  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_views as V  # noqa: E402
import protocol as P  # noqa: E402
import research_noninjury_reasons as R  # noqa: E402
import status as AV  # noqa: E402

SOUND = ("A rest day or personal absence is not an injury: on the final report a no-status DNP plays 90% "
         "when the reason is rest or personal and 29% when injured; the chance table, and everything "
         "built on it, should read the reason (Brier better every season 2021-26).")


def log(*a):
    print(*a, flush=True)


def ident(r):
    return (r["season"], r["week"], r["pos"], r.get("gsis") or r.get("sleeper_id") or r.get("team"), r.get("name"))


def prepared(side, hist, ids):
    rows = R.load_side(side)
    by_sw = defaultdict(list)
    for r in rows:
        by_sw[(r["season"], r["week"])].append(r)
    for _, rs in sorted(by_sw.items()):
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    return rows


def lab_for(rows):
    E.augmented_rows = lambda log=print: rows
    import own_model_exp2 as X2
    return X2.Lab(lambda *x: None)


def targeted(U, D) -> np.ndarray:
    tw = set()
    for s in range(2020, P.CURRENT + 1):
        for r in U.raw[s]["injuries"]:
            if AV.practice(r["practice_status"]) == "dnp" and AV.reason_class(F.reason_of(r)) == "ni":
                tw.add((s, int(r["week"]), r["team"]))
    return np.array([(int(r["season"]), int(r["week"]), r.get("team")) in tw for r in D.rows])


def team_changed(D, pa, pb) -> np.ndarray:
    """Team-weeks where any row's chance of playing moved."""
    tw = {(r["season"], r["week"], r.get("team")) for r, a, b in zip(D.rows, pa, pb) if abs(a - b) > 1e-9}
    return np.array([(r["season"], r["week"], r.get("team")) in tw for r in D.rows])


def score(lab, a, b, pos, masks) -> dict:
    D = lab.D
    tab = E.by_pos_season(D, a, b, positions=(pos,))[pos]
    scored = D.graded & np.isin(D.season, E.TARGETS) & (D.pos == pos)
    sub = {k: C.compare(D, a, b, scored & m) for k, m in masks.items()}
    v = P.verdict(tab["seasons"], sub["targeted"], SOUND)
    ev = {k: C.compare(D, a, b, scored & m) for k, m in lab.ev.items()}
    ps = V.player_season_view(lab.items({"a": a, "b": b}, pos=(pos,)), "a", "b") if pos in OM.SKILL else None
    changed = scored & (np.abs(np.nan_to_num(a) - np.nan_to_num(b)) > 1e-9)
    return {"pos": pos, "pooled": tab["pooled"],
            "seasons": {int(Y): {k: d.get(k) for k in ("n", "gain", "se", "z", "pct", "mae_a", "mae_b")}
                        for Y, d in tab["seasons"].items()},
            "verdict": {k: v[k] for k in ("adopt", "path", "two_se", "reasons", "wins_or_ties")},
            "subsets": sub, "events": ev,
            "player_season": ({side: {k: ps[side].get(k) for k in ("late_gain", "late_se", "late_z")}
                               for side in ("over", "under")} if ps else None),
            "rows_changed": int(changed.sum()), "rows": int(scored.sum())}


def line(s):
    p = s["pooled"]
    ss = " ".join(f"{Y % 100}:{100 * (d['pct'] or 0):+.2f}({d['z']})" for Y, d in s["seasons"].items())
    sub = " ".join(f"{k}:{100 * (d.get('pct') or 0):+.2f}({d.get('z')},n{d.get('n')})" for k, d in s["subsets"].items())
    return (f"{s['pos']:4s} {100 * (p['pct'] or 0):+.3f}% z {p['z']} W/T {s['verdict']['wins_or_ties']} "
            f"path {s['verdict']['path']} changed {s['rows_changed']}/{s['rows']} | {ss} | {sub}")


def main():
    t0 = time.time()
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    base_rows = prepared("base", hist, ids)
    new_rows = prepared("new", hist, ids)
    bk = {ident(r): i for i, r in enumerate(base_rows)}
    nk = {ident(r): i for i, r in enumerate(new_rows)}
    common = sorted(set(bk) & set(nk), key=lambda k: bk[k])
    info = {"base_rows": len(base_rows), "new_rows": len(new_rows), "common": len(common),
            "dup_keys": len(base_rows) - len(bk)}
    log("rows", info)
    base_rows = [base_rows[bk[k]] for k in common]
    new_rows = [new_rows[nk[k]] for k in common]
    pchg = sum(1 for a, b in zip(base_rows, new_rows) if abs((a.get("p_play") or 1) - (b.get("p_play") or 1)) > 1e-9)
    info["p_play_changed"] = pchg
    fields = defaultdict(int)
    for a, b in zip(base_rows, new_rows):
        for k in set(a) | set(b):
            x, y = a.get(k), b.get(k)
            if x != y and not (isinstance(x, float) and isinstance(y, float) and abs(x - y) < 1e-9):
                fields[k] += 1
    info["fields_differing"] = dict(sorted(fields.items(), key=lambda kv: -kv[1])[:40])
    log("fields differing", json.dumps(info["fields_differing"])[:800])
    lab_b = lab_for(base_rows)
    log(f"base walked ({time.time() - t0:.0f}s)")
    lab_n = lab_for(new_rows)
    log(f"new walked ({time.time() - t0:.0f}s)")
    D = lab_b.D
    assert np.array_equal(D.actual[D.graded], lab_n.D.actual[lab_n.D.graded]) and np.array_equal(D.graded, lab_n.D.graded)
    a, b = lab_b.R.base, lab_n.R.base
    positions = tuple(p for p in OM.POSITIONS if (D.pos == p).any())
    ctl = E.by_pos_season(D, a, a.copy(), positions=positions)
    again = E.walk(D, lab_b.cols, lambda p: OM.FEATURES[p])
    info["control_zero"] = all(not (ctl[p]["pooled"].get("gain") or 0) for p in positions + ("ALL",))
    info["second_walk_identical"] = bool(np.array_equal(np.nan_to_num(again, nan=-9e9), np.nan_to_num(a, nan=-9e9)))
    log("control zero", info["control_zero"], "second walk identical", info["second_walk_identical"])
    U = R.universe()
    pa = np.array([float(r.get("p_play") if r.get("p_play") is not None else 1.0) for r in base_rows])
    pb = np.array([float(r.get("p_play") if r.get("p_play") is not None else 1.0) for r in new_rows])
    masks = {"targeted": targeted(U, D), "team_p_changed": team_changed(D, pa, pb),
             "own_p_changed": np.abs(pa - pb) > 1e-9}
    res = {"protocol": __doc__.strip().split("\n\n")[1], "info": info, "positions": {}}
    for pos in positions:
        res["positions"][pos] = score(lab_b, a, b, pos, masks)
        log(line(res["positions"][pos]))
    allp = tuple(p for p in positions if p in OM.SKILL + ("QB",))
    tab = E.by_pos_season(D, a, b, positions=allp)["ALL"]
    m_all = D.graded & np.isin(D.season, E.TARGETS) & np.isin(D.pos, allp)
    res["ALL_QB_RB_WR_TE"] = {"pooled": tab["pooled"], "seasons": {int(Y): d for Y, d in tab["seasons"].items()},
                              "subsets": {k: C.compare(D, a, b, m_all & m) for k, m in masks.items()}}
    log("ALL", json.dumps(E._clean(res["ALL_QB_RB_WR_TE"]["pooled"])),
        json.dumps(E._clean(res["ALL_QB_RB_WR_TE"]["subsets"]))[:400])
    old = json.loads(R.OUT.read_text()) if R.OUT.exists() else {}
    old["full_check"] = E._clean(res)
    R.OUT.write_text(json.dumps(old, indent=1, default=str))
    log(f"wrote {R.OUT} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
