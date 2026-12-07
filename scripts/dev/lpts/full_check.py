"""League points history, phase 2: the FULL check of the build (offline; numpy). reports/league_points_build.md.

    python scripts/dev/lpts/full_check.py [--old-cache .cache/lpts/own_model_rows_v13.json.gz]

Rows rebuilt from raw data: the own_model row cache is dropped and own_model_eval.augmented_rows re-adds every om_*
field with the built History (own_model._game on the league's scoring at RB/WR, om_ret; FIELDS_VERSION 14). The
"before" side is the same rows with every om_* field re-added by a History with no scoring (nflverse PPR, no
om_ret: the code before the build) and WR's inputs without om_ret. Both are walked rolling origin 2021-26
(own_model_eval.walk, each week fitted on earlier weeks), compared on identical graded rows, paired, clustered by
team-game, seasons pooled equally.

Controls: before vs a second walk of before (exactly 0); before against the pre-build row cache (FIELDS_VERSION 13,
--old-cache, walked with the pre-build inputs) must be identical on every row: the PPR History reproduces the old
rows. QB, K and DEF must be identical (their inputs don't read the history's points).

Views (CLAUDE.md "How a change is adopted"): per position the verdict (own_model.adopt_verdict: 2-SE, sound),
targeted rows (returners: 20+ kick/punt return yards a game this season before the row; bonus-heavy: 0.25+ 40-yard
plays a game this season or last), event subsets and the player-season view (own_views via own_model_exp2.Lab), the
2026 week-by-week gain, WR's om_ret on top of the swap (A -> A+B), and own_model.switch_verdict against the
matrix's live design before and after. Writes reports/league_points_build/full_check.json.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, PLAYER_POSITIONS  # noqa: E402

OUT = ROOT / "reports" / "league_points_build" / "full_check.json"
SKILL = ("RB", "WR", "TE")
ALLP = ("QB", "RB", "WR", "TE", "K", "DEF")
SOUND = ("League scoring is the target: return yards and 40+/200-yard bonuses score in this league and the history "
         "left them out (phase 1, reports/research_league_points.md)")


def old_features(p):
    return [n for n in OM.FEATURES[p] if n not in OM._WR_IN]


def fields_of(rows, hist, ids):
    """{field: column} after own_model.add_fields with `hist` on copies of `rows` (every om_* field re-added)."""
    strip = set(OM.NEW_FIELDS) | {OM.FIELDS_VERSION_ROW, "om_opp_x_imp"}
    cp = [{k: v for k, v in r.items() if k not in strip} for r in rows]
    by = defaultdict(list)
    for r in cp:
        by[(r["season"], r["week"])].append(r)
    for rs in by.values():
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    clean = [OM.clean_row(r) for r in cp]
    names = list(dict.fromkeys(list(OM.NEW_FIELDS) + ["om_opp_x_imp"]))
    return {n: np.array([OM.value(r, n) for r in clean], float) for n in names}


def target_masks(rows, ids):
    """returners (20+ kick/punt return yards a game this season before the row) and bonus-heavy (0.25+ 40-yard plays
    a game this season or last), from the cached nflverse weekly files."""
    games = defaultdict(list)     # gsis -> [(season, week, return yards, 40+ plays)]
    for s in E.SEASONS:
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r["position"] not in PLAYER_POSITIONS or r.get("season_type", "REG") != "REG":
                    continue
                games[r["player_id"]].append((int(r["season"]), int(r["week"]),
                                              OM._num(r.get("kickoff_return_yards")) + OM._num(r.get("punt_return_yards")),
                                              OM._num(r.get("receiving_40")) + OM._num(r.get("rushing_40"))))
    ret, bon = np.zeros(len(rows), bool), np.zeros(len(rows), bool)
    for i, r in enumerate(rows):
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        if not g:
            continue
        s, w = r["season"], r["week"]
        cur = [x for x in games.get(g, ()) if x[0] == s and x[1] < w]
        prev = [x for x in games.get(g, ()) if x[0] == s - 1]
        if cur and sum(x[2] for x in cur) / len(cur) >= 20:
            ret[i] = True
        b = max(sum(x[3] for x in cur) / len(cur) if cur else 0.0, sum(x[3] for x in prev) / len(prev) if prev else 0.0)
        bon[i] = b >= 0.25
    return {"returners": ret, "bonus_heavy": bon}


def cell(d):
    d = d or {}
    return {"pct": d.get("pct"), "z": P._z(d) if "gain" in d else d.get("z"), "n": d.get("n"),
            "mae_a": d.get("mae_a"), "mae_b": d.get("mae_b")}


def compare(lab, a, b, masks, positions=ALLP, sound=SOUND):
    """Per position: verdict, pooled, seasons, 2026, targeted subsets."""
    tab = E.by_pos_season(lab.D, a, b, positions=positions)
    out = {}
    for p in positions + ("ALL",):
        seas = tab[p]["seasons"]
        subs = {k: cell(lab.subset(a, b, m, p)) if p in SKILL + ("ALL",) else None for k, m in masks.items()}
        ver = OM.adopt_verdict(seas, lab.subset(a, b, masks["returners"], p) if p in SKILL else None, sound)
        out[p] = {"pooled": cell(tab[p]["pooled"]), "seasons": {int(Y): cell(d) for Y, d in seas.items()},
                  "wins_or_ties": ver.get("wins_or_ties"), "adopt": ver["adopt"] if p != "ALL" else None,
                  "path": ver.get("path"), "reasons": ver.get("reasons"), "two_se": ver.get("two_se"),
                  "targeted": subs, "n": int(sum((d.get("n") or 0) for d in seas.values()))}
    return out


def identical(lab, a, b, positions):
    D = lab.D
    out = {}
    for p in positions:
        m = D.pos == p
        x, y = a[m], b[m]
        both = ~np.isnan(x) & ~np.isnan(y)
        out[p] = {"rows": int(m.sum()), "nan_mismatch": int((np.isnan(x) != np.isnan(y)).sum()),
                  "max_abs_diff": float(np.max(np.abs(x[both] - y[both]))) if both.any() else 0.0,
                  "rows_differ": int((np.abs(x[both] - y[both]) > 1e-9).sum())}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old-cache", default=str(CACHE / "lpts" / "own_model_rows_v13.json.gz"))
    a = ap.parse_args()
    t0 = time.time()
    log = lambda *x: print(f"[{time.time() - t0:6.0f}s]", *x, flush=True)  # noqa: E731
    cache = CACHE / "own_model_rows.json.gz"
    if cache.exists():
        got = json.loads(gzip.decompress(cache.read_bytes()))
        if not str(got.get("sig", "")).endswith(f"|{OM.FIELDS_VERSION}"):
            cache.unlink()
            log("row cache dropped: rows rebuilt from raw data")
    import own_model_exp2 as X2
    lab = X2.Lab(log)                       # lab.R.base: the built own_model on the rebuilt rows
    D, rows = lab.D, lab.R.rows
    assert all(r.get(OM.FIELDS_VERSION_ROW) == OM.FIELDS_VERSION for r in rows if r.get("pos") in OM.SKILL + ("QB",))
    new = lab.R.base
    ids = E.sleeper_to_gsis()
    masks = target_masks(rows, ids)
    log("masks", {k: int(v.sum()) for k, v in masks.items()})
    # before: every om_* field from a History with no scoring (nflverse PPR, no om_ret), WR without om_ret
    old_cols = fields_of(rows, E.history_from_cache(scoring=None), ids)
    log("old fields rebuilt")
    old = lab.walk(old_features, override=old_cols, positions=ALLP) if hasattr(lab, "walk") else None
    if old is None:
        raise SystemExit("own_model_exp2.Lab has no walk")
    old2 = lab.walk(old_features, override=old_cols, positions=ALLP)
    new2 = E.walk(D, lab.cols, lambda p: OM.FEATURES[p], positions=ALLP)
    log("walked old twice, new twice")
    res = {"rows": int(D.n), "masks": {k: int(v.sum()) for k, v in masks.items()},
           "control_old_twice": identical(lab, old, old2, ALLP), "control_new_twice": identical(lab, new, new2, ALLP)}
    # the pre-build row cache, walked as the code before the build did (FIELDS_VERSION 13 rows, inputs without om_ret)
    p = Path(a.old_cache)
    if p.exists():
        got = json.loads(gzip.decompress(p.read_bytes()))["rows"]
        if len(got) == len(rows) and all(x["season"] == y["season"] and x["week"] == y["week"]
                                         and x.get("sleeper_id") == y.get("sleeper_id") for x, y in zip(got, rows)):
            clean = [OM.clean_row(r) for r in got]
            v13 = {n: np.array([OM.value(r, n) for r in clean], float) for n in old_cols}
            pre = lab.walk(old_features, override=v13, positions=ALLP)
            res["control_pre_build_cache"] = identical(lab, pre, old, ALLP)
            res["fields_vs_pre_build_cache"] = {n: float(np.nanmax(np.abs(v13[n] - old_cols[n])))
                                               for n in old_cols if n != "om_ret"}
        else:
            res["control_pre_build_cache"] = "row order differs: not compared"
    log("controls", json.dumps({k: v for k, v in res.items() if k.startswith("control")})[:600])
    res["identical_QB_K_DEF"] = identical(lab, old, new, ("QB", "K", "DEF"))
    res["identical_TE"] = identical(lab, old, new, ("TE",))
    res["main"] = compare(lab, old, new, masks)
    log("main done")
    # WR: the swap alone (A) and om_ret on top (A -> A+B)
    swap = lab.walk(old_features, positions=("WR",))
    res["wr_swap_only"] = compare(lab, old, swap, masks, positions=("WR",))
    res["wr_ret_on_top"] = compare(lab, swap, new, masks, positions=("WR",))
    log("WR A / A+B done")
    ev, ps = lab.views(old, new, names=("before", "after"))
    res["events"] = {k: {pp: cell(d) for pp, d in v.items()} for k, v in ev.items()}
    res["player_season"] = ps
    import own_experiments as XP
    res["weeks_2026"] = XP.week_by_week(lab, old, new)
    log("views done")
    base = E.baselines(D)
    live = base["preds"]["live"]
    res["switch"] = {}
    for nm, pred in (("before", old), ("after", new)):
        tab = E.by_pos_season(D, live, pred)
        res["switch"][nm] = {pp: OM.switch_verdict(tab[pp]["seasons"]) for pp in ALLP}
    log("switch verdicts done")
    np.save(CACHE / "lpts" / "full_old.npy", old)
    np.save(CACHE / "lpts" / "full_new.npy", new)
    np.save(CACHE / "lpts" / "full_wr_swap.npy", swap)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x)))
    for p in ALLP:
        d = res["main"][p]
        print(p, "pooled", d["pooled"], "2026", d["seasons"].get(2026), "adopt", d["adopt"], d["path"], d["reasons"],
              "returners", d["targeted"].get("returners") if d["targeted"] else None)
    for nm in ("before", "after"):
        print("switch", nm, {pp: (v["switch"], round(100 * (v["pooled"].get("pct") or 0), 2), v["pooled"].get("z"))
                             for pp, v in res["switch"][nm].items()})
    log("wrote", OUT)


if __name__ == "__main__":
    main()
