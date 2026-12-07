"""Non-injury reasons in the final-report chance-of-playing table (BACKLOG §3, "Catching news
mid-week", first open item; reports/research_noninjury_reasons.md). Offline; numpy for `check`.

    python scripts/research_noninjury_reasons.py repro          # Brier / log loss, rolling origin 2021-26
    python scripts/research_noninjury_reasons.py rows [--side base|new]   # rebuild matrix rows into scratch
    python scripts/research_noninjury_reasons.py check          # own_model full check on the rebuilt rows
    python scripts/research_noninjury_reasons.py own            # own chance only: zero-diff, points, chance gain

Registered forms (before results):
  base    features.PlayProbability keyed status|practice (today's table)
  split   the same, plus a reason class on the key: "ni" when the practice line's reason (nflverse
          practice_primary_injury, else report_primary_injury) is not an injury (matrix.non_injury:
          "Not injury related", rest, personal), "inj" for any other reason; no reason reads the
          pooled cell. A reason cell is shrunk to the pooled cell with K pseudo-rows (K = 20).
  raw     the split with no shrinkage (the earlier measurement, reports/research_midweek_practice.md).
Rolling origin: season Y's rows are predicted from a table fitted on 2020..Y-1 only (season weights as
the live table, model.season_share); 2026 only on weeks with published stats. Rows: every final-report
line (status or practice) the table is fitted on, one per player and week. Paired SEs clustered by
team-game.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import features as F  # noqa: E402
import protocol as P  # noqa: E402
import status as AV  # noqa: E402
from stats import game_cluster, paired_diff  # noqa: E402

SCRATCH = Path(os.environ.get("NI_SCRATCH") or "/tmp/ni_rows")
OUT = Path(__file__).resolve().parent.parent / "reports" / "research_noninjury_reasons.json"
SEASONS = range(2021, P.CURRENT + 1)


def universe():
    import matrix as MX
    import returns_fit as RF
    return MX.Universe(RF.CacheOnly(), P.CURRENT, RF.league())


def played_keys(U, s):
    """As matrix.Universe.pplay: stats that week, or offensive snaps under his report name."""
    snaps = {(r["player"], r["team"], int(r["week"])) for r in U.raw[s]["snaps"] if F.num(r["offense_pct"]) > 0}
    keys = {(r["player_id"], int(r["week"])) for r in U.raw[s]["player_weeks"]}
    for r in U.raw[s]["injuries"]:
        if (r["full_name"], r["team"], int(r["week"])) in snaps:
            keys.add((r["gsis_id"], int(r["week"])))
    return keys


def stat_weeks(U, s):
    return {int(r["week"]) for r in U.raw[s]["player_weeks"]}


def opponents(U):
    out = {}
    for g in U.schedule:
        if g.get("game_type", "REG") == "REG":
            s, w = int(g["season"]), int(g["week"])
            out[(s, w, g["home_team"])] = g["away_team"]
            out[(s, w, g["away_team"])] = g["home_team"]
    return out


def table(U, Y, split: bool, k: float | None):
    data = {s: (U.raw[s]["injuries"], played_keys(U, s)) for s in range(2020, Y)}
    old = F.PlayProbability.SHRINK, F.PlayProbability.SPLIT
    try:
        F.PlayProbability.SPLIT = split
        F.PlayProbability.SHRINK = k if k is not None else 0.0
        return F.PlayProbability(data, U.current)
    finally:
        F.PlayProbability.SHRINK, F.PlayProbability.SPLIT = old


def eval_rows(U, Y):
    played = played_keys(U, Y)
    weeks = stat_weeks(U, Y)
    seen, out = set(), []
    for r in U.raw[Y]["injuries"]:
        w = int(r["week"])
        key = (r["gsis_id"], r["week"])
        if w not in weeks or key in seen or not r["report_status"] and not r["practice_status"]:
            continue
        seen.add(key)
        out.append((r, 1.0 if (r["gsis_id"], w) in played else 0.0))
    return out


def ll(p, y):
    p = min(max(p, 1e-3), 1 - 1e-3)
    return -(y * math.log(p) + (1 - y) * math.log(1 - p))


def repro(U, ks=(None, 5, 10, 20, 40, 80)):
    opp = opponents(U)
    res = {"forms": {}}
    forms = {"base": (False, None)} | {("raw" if k is None else f"split_k{k}"): (True, k) for k in ks}
    per = {name: {} for name in forms}
    rows_by = {Y: eval_rows(U, Y) for Y in SEASONS}
    tabs = {(name, Y): table(U, Y, *f) for name, f in forms.items() for Y in SEASONS}
    for Y in SEASONS:
        rs = rows_by[Y]
        cl = [game_cluster(Y, int(r["week"]), r["team"], opp.get((Y, int(r["week"]), r["team"]))) for r, _ in rs]
        sub = [i for i, (r, _) in enumerate(rs) if not r["report_status"] and AV.practice(r["practice_status"]) == "dnp"]
        preds = {}
        for name in forms:
            t = tabs[(name, Y)]
            preds[name] = [t.p(r["report_status"] or None, r["practice_status"] or None, F.reason_of(r)) for r, _ in rs]
        y = [v for _, v in rs]
        b_base = [(p - v) ** 2 for p, v in zip(preds["base"], y)]
        l_base = [ll(p, v) for p, v in zip(preds["base"], y)]
        for name in forms:
            b = [(p - v) ** 2 for p, v in zip(preds[name], y)]
            lo = [ll(p, v) for p, v in zip(preds[name], y)]
            d = paired_diff(b_base, b, cl)      # + = name better
            dl = paired_diff(l_base, lo, cl)
            ds = paired_diff([b_base[i] for i in sub], [b[i] for i in sub], [cl[i] for i in sub])
            per[name][Y] = {"n": len(rs), "brier": sum(b) / len(b), "logloss": sum(lo) / len(lo),
                            "brier_gain": d.get("mean"), "brier_z": d.get("z"),
                            "ll_gain": dl.get("mean"), "ll_z": dl.get("z"),
                            "nostatus_dnp_n": len(sub), "nostatus_dnp_brier": sum(b[i] for i in sub) / max(len(sub), 1),
                            "nostatus_dnp_z": ds.get("z")}
    for name in forms:
        ss = per[name]
        allb = [ss[Y]["brier"] for Y in SEASONS]
        pooled_b = sum(ss[Y]["brier"] * ss[Y]["n"] for Y in SEASONS) / sum(ss[Y]["n"] for Y in SEASONS)
        pooled_l = sum(ss[Y]["logloss"] * ss[Y]["n"] for Y in SEASONS) / sum(ss[Y]["n"] for Y in SEASONS)
        res["forms"][name] = {"pooled_brier": pooled_b, "pooled_logloss": pooled_l,
                              "seasons_better_brier": sum(1 for Y in SEASONS if (ss[Y]["brier_gain"] or 0) > 0),
                              "seasons_better_ll": sum(1 for Y in SEASONS if (ss[Y]["ll_gain"] or 0) > 0),
                              "seasons": ss}
    # pooled paired z over all seasons
    for name in forms:
        A, B, LA, LB, CL = [], [], [], [], []
        for Y in SEASONS:
            rs = rows_by[Y]
            ta, tb = tabs[("base", Y)], tabs[(name, Y)]
            for r, v in rs:
                pa = ta.p(r["report_status"] or None, r["practice_status"] or None, F.reason_of(r))
                pb = tb.p(r["report_status"] or None, r["practice_status"] or None, F.reason_of(r))
                A.append((pa - v) ** 2); B.append((pb - v) ** 2)
                LA.append(ll(pa, v)); LB.append(ll(pb, v))
                CL.append(game_cluster(Y, int(r["week"]), r["team"], opp.get((Y, int(r["week"]), r["team"]))))
        d, dl = paired_diff(A, B, CL), paired_diff(LA, LB, CL)
        res["forms"][name]["pooled_brier_z"] = d.get("z")
        res["forms"][name]["pooled_ll_z"] = dl.get("z")
    # the fitted table as the live board reads it (2020-25)
    t = table(U, P.CURRENT, True, F.PlayProbability.SHRINK)
    res["table_2026"] = {k: [t.table[k], round(t.n.get(k, 0), 1)] for k in sorted(t.table)}
    return res


def print_repro(res):
    print(f"{'form':12s} {'brier':>8s} {'z':>6s} {'ll':>8s} {'z':>6s}  W(brier) W(ll)  per-season brier gain x1e4 (z)")
    for name, f in res["forms"].items():
        ss = " ".join(f"{Y % 100}:{1e4 * (d['brier_gain'] or 0):+.1f}({d['brier_z']})" for Y, d in f["seasons"].items())
        print(f"{name:12s} {f['pooled_brier']:.5f} {f['pooled_brier_z'] or 0:6.2f} {f['pooled_logloss']:.5f} "
              f"{f['pooled_ll_z'] or 0:6.2f}  {f['seasons_better_brier']}/6 {f['seasons_better_ll']}/6  {ss}")


# ---------------------------------------------------------------------------
# Rows rebuilt from raw data: matrix.week_rows on every week, base (no split) and new (split)
# ---------------------------------------------------------------------------
def last_week(U, s):
    return 18 if s < U.current else max(stat_weeks(U, s))


def build_rows(side: str, seasons=range(2020, P.CURRENT + 1)):
    import matrix as MX
    U = universe()
    # base: no split; new / own: the split on (since "Own chance only", teammates' roles read the
    # pooled cell in the code itself, so "own" is today's served form)
    F.PlayProbability.SPLIT = side != "base"
    out = SCRATCH / side
    out.mkdir(parents=True, exist_ok=True)
    for s in seasons:
        for w in range(2, last_week(U, s) + 1):
            p = out / f"rows_{s}_{w:02d}.json.gz"
            if p.exists():
                continue
            t = time.time()
            rows = MX.week_rows(U, s, w)
            p.write_bytes(gzip.compress(json.dumps(rows).encode(), 3))
            print(f"{side} {s} W{w}: {len(rows)} rows ({time.time() - t:.0f}s)", flush=True)


def load_side(side):
    rows = []
    for p in sorted((SCRATCH / side).glob("rows_*.json.gz")):
        rows.extend(json.loads(gzip.decompress(p.read_bytes())))
    return rows


def repack(seasons=range(2020, P.CURRENT)):
    """Carry the change into data/training (the live fit's past seasons) without importing unrelated
    drift: for each packed row, every PACK_KEYS field the rebuild moved (base -> new) moves by the same
    amount (a number: + new - base; p_play and anything else: the new value). Rows the rebuild doesn't
    have are left as they are."""
    import matrix as MX
    base = {(r["season"], r["week"], r["pos"], r.get("sleeper_id"), r.get("name")): r for r in load_side("base")}
    new = {(r["season"], r["week"], r["pos"], r.get("sleeper_id"), r.get("name")): r for r in load_side("new")}
    for y in seasons:
        path = MX.PACKED / f"rows_{y}.json.gz"
        rows = json.loads(gzip.decompress(path.read_bytes()))
        moved = defaultdict(int)
        for r in rows:
            k = (r["season"], r["week"], r["pos"], r.get("sleeper_id"), r.get("name"))
            b, n = base.get(k), new.get(k)
            if b is None or n is None:
                continue
            for f in MX.PACK_KEYS:
                x, z = b.get(f), n.get(f)
                if x == z or (isinstance(x, (int, float)) and isinstance(z, (int, float)) and abs(x - z) < 1e-9):
                    continue
                if f != "p_play" and isinstance(x, (int, float)) and isinstance(z, (int, float)) \
                        and isinstance(r.get(f), (int, float)) and not isinstance(r.get(f), bool):
                    v = r[f] + (z - x)
                else:
                    v = z
                if v is None:
                    r.pop(f, None)
                else:
                    r[f] = round(v, 3) if isinstance(v, float) else v
                moved[f] += 1
        path.write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), 9))
        print(f"repacked {y}: {len(rows)} rows; moved {dict(moved)}")


def repack_own(seasons=range(2020, P.CURRENT)):
    """Own chance only into data/training: on each packed row whose served chance moved in the rebuild
    (base p_play -> own p_play), p_play_roles keeps the packed p_play (what teammates' roles read, as
    before) and p_play takes the own value; qb_pfield follows p_play where it equalled it. A packed p_play
    that had drifted from the rebuild's base (more than 0.001) is left alone. Nothing else moves."""
    import matrix as MX

    def k(r):
        return (r["season"], r["week"], r["pos"], r.get("sleeper_id"), r.get("name"))
    base = {k(r): r for r in load_side("base")}
    own = {k(r): r for r in load_side("own")}
    out = {}
    for y in seasons:
        path = MX.PACKED / f"rows_{y}.json.gz"
        rows = json.loads(gzip.decompress(path.read_bytes()))
        n = {"rows": len(rows), "moved": 0, "drifted": 0}
        for r in rows:
            b, o = base.get(k(r)), own.get(k(r))
            if b is None or o is None or b.get("p_play") is None or o.get("p_play") is None:
                continue
            if abs(b["p_play"] - o["p_play"]) < 1e-9:
                continue
            if r.get("p_play") is None or abs(r["p_play"] - b["p_play"]) > 1e-3:
                n["drifted"] += 1
                continue
            old = r["p_play"]
            r["p_play_roles"] = old
            r["p_play"] = round(o["p_play"], 3)
            if r.get("qb_pfield") is not None and abs(r["qb_pfield"] - old) < 1e-9:
                r["qb_pfield"] = r["p_play"]
            n["moved"] += 1
        path.write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), 9))
        out[y] = n
        print(f"repacked {y}: {n}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("repro", "rows", "check", "own", "repack", "repack_own"))
    ap.add_argument("--side", default="both", help="base, new or own (own: rows with the code as served)")
    ap.add_argument("--seasons", default=None)
    a = ap.parse_args()
    if a.cmd == "repro":
        res = repro(universe())
        print_repro(res)
        old = json.loads(OUT.read_text()) if OUT.exists() else {}
        old["repro"] = res
        OUT.write_text(json.dumps(old, indent=1, default=str))
    elif a.cmd == "rows":
        seasons = range(2020, P.CURRENT + 1)
        if a.seasons:
            x, _, y = a.seasons.partition("-")
            seasons = range(int(x), int(y or x) + 1)
        for side in (("base", "new") if a.side == "both" else (a.side,)):
            build_rows(side, seasons)
    elif a.cmd == "repack":
        repack()
    elif a.cmd == "repack_own":
        res = repack_own()
        old = json.loads(OUT.read_text()) if OUT.exists() else {}
        old["repack_own"] = res
        OUT.write_text(json.dumps(old, indent=1, default=str))
    elif a.cmd == "own":     # own chance only: base against the rows as served (zero-diff, points, chance)
        import research_noninjury_check as CK
        CK.main(side="own", key="own_chance_only")
    else:
        import research_noninjury_check as CK
        CK.main()


if __name__ == "__main__":
    main()
