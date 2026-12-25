"""Walk-forward check of the estimated routes against real participation (BACKLOG I1).

For each scored season S in 2021-25 the estimator is fitted on seasons < S only and scored on S,
both candidates and the snap-share baseline on identical player-games (WR/TE/RB snap-count rows
with offensive snaps whose team game is in the participation file).

    python scripts/dev/estroutes/validate.py            # tables -> .cache/estroutes/validate.json
    python scripts/dev/estroutes/validate.py --freeze   # + the pick file and the registry results
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import est as E  # noqa: E402

SCORED = range(2021, 2026)
CANDS = ("snap", "E0", "E1")
OUT = E.AGG_DIR / "validate.json"


class Acc:
    """Running correlation and mean absolute error of an estimate against the truth."""

    def __init__(self):
        self.n = self.sx = self.sy = self.sxx = self.syy = self.sxy = self.ae = self.be = 0.0

    def add(self, x: float, y: float):
        self.n += 1
        self.sx += x
        self.sy += y
        self.sxx += x * x
        self.syy += y * y
        self.sxy += x * y
        self.ae += abs(x - y)
        self.be += x - y

    def out(self) -> dict:
        if not self.n:
            return {"n": 0}
        vx, vy = self.sxx - self.sx ** 2 / self.n, self.syy - self.sy ** 2 / self.n
        cov = self.sxy - self.sx * self.sy / self.n
        r = cov / math.sqrt(vx * vy) if vx > 0 and vy > 0 else None
        return {"n": int(self.n), "r": None if r is None else round(r, 4), "mae": round(self.ae / self.n, 4),
                "bias": round(self.be / self.n, 4), "mean_real": round(self.sy / self.n, 4)}


def rows(aggs: dict, hists: dict) -> list:
    """One dict per scored player-game with every candidate's routes and the real ones."""
    out = []
    for s in SCORED:
        a, e = aggs[s], E.Estimator(aggs, s, hists)
        print(s, "k", e.k, "history", e.h.used, flush=True)
        for r in a["games"]:
            t = E.real_routes(a, r)
            if t is None or not r[E.DB]:
                continue
            est = {"snap": r[E.SN] / r[E.PL] * r[E.DB], "E0": e.routes(r, "E0"), "E1": e.routes(r, "E1")}
            out.append({"s": s, "w": r[E.W], "g": r[E.G], "pos": r[E.P], "snaps": r[E.SN], "db": r[E.DB],
                        "real": t[0], "real_db": t[1], "known": e.h.known(r[E.G]), "role": r[E.RO], "est": est,
                        "k": e.k, "coef": e.coef})
    return out


def tables(rs: list) -> dict:
    acc = {}

    def a(*key):
        return acc.setdefault(key, Acc())

    for x in rs:
        y_sh = E.share(x["real"], x["real_db"])
        views = ["all", "known" if x["known"] else "no_history"] + (["snaps15"] if x["snaps"] >= 15 else [])
        for c in CANDS:
            for pos in (x["pos"], "WR+TE") if x["pos"] != "RB" else (x["pos"],):
                for season in (x["s"], "pooled"):
                    for v in views:
                        a(c, pos, season, v, "routes").add(x["est"][c], x["real"])
                        a(c, pos, season, v, "share").add(E.share(x["est"][c], x["db"]), y_sh)
    return {"|".join(map(str, k)): v.out() for k, v in acc.items()}


def jumps(rs: list, aggs: dict, hists: dict) -> dict:
    """Last game minus the mean of the (up to) 3 before, this season and last: estimated against real.
    The games before a 2021 game include 2020, estimated from 2019 alone."""
    seq = {}
    e20, a20 = E.Estimator(aggs, 2020, hists), aggs[2020]
    for r in a20["games"]:
        t = E.real_routes(a20, r)
        if t is None or not r[E.DB]:
            continue
        est = {"snap": r[E.SN] / r[E.PL] * r[E.DB], "E0": e20.routes(r, "E0"), "E1": e20.routes(r, "E1")}
        seq.setdefault(r[E.G], []).append((2020, r[E.W], {c: E.share(est[c], r[E.DB]) for c in CANDS},
                                           E.share(t[0], t[1]), r[E.P]))
    for x in rs:
        seq.setdefault(x["g"], []).append((x["s"], x["w"], {c: E.share(x["est"][c], x["db"]) for c in CANDS},
                                           E.share(x["real"], x["real_db"]), x["pos"]))
    acc, hit = {}, {}
    for g, v in seq.items():
        v.sort(key=lambda e: (e[0], e[1]))
        for i, cur in enumerate(v):
            if cur[0] < 2021:
                continue
            pri = [p for p in v[max(0, i - 3):i] if p[0] >= cur[0] - 1]
            if not pri:
                continue
            real = cur[3] - sum(p[3] for p in pri) / len(pri)
            for c in CANDS:
                j = cur[2][c] - sum(p[2][c] for p in pri) / len(pri)
                for pos in (cur[4], "WR+TE") if cur[4] != "RB" else (cur[4],):
                    for season in (cur[0], "pooled"):
                        acc.setdefault((c, pos, season), Acc()).add(j, real)
                    if abs(real) >= 0.10:       # a real step of 10 points of route share: is it flagged, right sign?
                        h = hit.setdefault((c, pos), [0, 0, 0])
                        h[0] += 1
                        h[1] += 1 if abs(j) >= 0.10 and j * real > 0 else 0
                    if abs(j) >= 0.10:
                        h = hit.setdefault((c, pos, "flag"), [0, 0, 0])
                        h[0] += 1
                        h[1] += 1 if abs(real) >= 0.10 and j * real > 0 else 0
    out = {"|".join(map(str, k)): v.out() for k, v in acc.items()}
    out["hits"] = {"|".join(map(str, k)): {"n": v[0], "rate": round(v[1] / v[0], 4) if v[0] else None}
                   for k, v in hit.items()}
    return out


def main():
    aggs = E.load_aggs()
    hists = {s: E.History(aggs, s) for s in aggs}
    rs = rows(aggs, hists)
    res = {"tables": tables(rs), "jump": jumps(rs, aggs, hists),
           "k": {str(s): next(x["k"] for x in rs if x["s"] == s) for s in SCORED},
           "coef": {str(s): next(x["coef"] for x in rs if x["s"] == s) for s in SCORED},
           "cols": list(E.E1_COLS), "n_rows": len(rs),
           "coverage": {str(s): {"snap_rows": a["snap_rows"], "unmapped": a["unmapped"], "rows": len(a["games"])}
                        for s, a in aggs.items()}}
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True))
    t = res["tables"]
    print(f"{'cand':5}{'pos':7}{'season':8}{'n':>7}{'r rte':>8}{'MAE rte':>9}{'r shr':>8}{'MAE shr':>9}")
    for pos in ("WR", "TE", "RB", "WR+TE"):
        for season in list(SCORED) + ["pooled"]:
            for c in CANDS:
                a, b = t[f"{c}|{pos}|{season}|all|routes"], t[f"{c}|{pos}|{season}|all|share"]
                print(f"{c:5}{pos:7}{str(season):8}{a['n']:>7}{a['r']:>8.3f}{a['mae']:>9.2f}{b['r']:>8.3f}{b['mae']:>9.4f}")
    if "--freeze" in sys.argv:
        freeze(res)


def freeze(res: dict):
    import protocol
    t = res["tables"]
    m = {c: t[f"{c}|WR+TE|pooled|all|share"] for c in ("E0", "E1")}
    pick = "E1_game_adjusted" if m["E1"]["mae"] < m["E0"]["mae"] else "E0_trait_x_snaps"
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=E.ROOT).stdout.strip()
    E.PICK.write_text(json.dumps({
        "pick": pick, "rule": "lower pooled walk-forward MAE of route share, WR+TE player-games, 2021-25; ties E0",
        "mae_route_share": {"E0_trait_x_snaps": m["E0"]["mae"], "E1_game_adjusted": m["E1"]["mae"]},
        "n": m["E0"]["n"], "commit": commit, "k": res["k"], "e1_cols": res["cols"]}, indent=1, sort_keys=True) + "\n")
    reg = protocol.Registry(E.ROOT / "reports" / "registry" / "est_routes.jsonl")
    for c, name in (("E0", "E0_trait_x_snaps"), ("E1", "E1_game_adjusted")):
        reg.record("est_routes", name, {
            "picked": name == pick, "scored_seasons": list(SCORED), "k": res["k"],
            "pooled": {f"{pos}_{q}": t[f"{c}|{pos}|pooled|all|{q}"] for pos in ("WR", "TE", "RB", "WR+TE")
                       for q in ("routes", "share")},
            "by_season": {str(s): {f"{pos}_{q}": t[f"{c}|{pos}|{s}|all|{q}"] for pos in ("WR", "TE", "RB")
                                   for q in ("routes", "share")} for s in SCORED},
            "no_history": {f"{pos}_{q}": t.get(f"{c}|{pos}|pooled|no_history|{q}") for pos in ("WR", "TE", "RB")
                           for q in ("routes", "share")},
            "jump": {pos: res["jump"][f"{c}|{pos}|pooled"] for pos in ("WR", "TE", "RB", "WR+TE")}})
    print("pick", pick, m)


if __name__ == "__main__":
    main()
