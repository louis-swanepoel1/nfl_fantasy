"""Calib-season round 5, task 2: variant qb_buckets_refit_r3_state (reports/registry/calib_season_r5_20261229.jsonl,
idea calib_r5_tables), on the chief of staff's word after task 1 (the registered primary passed by its letter on an
input that was not valid; the switch's whole move is 9.1 and 4.8 fit-noise SDs at QB bucket 0).

Rows at round 3's state with the switch on: round 3's rows (pmr3 rowsB, pgB) with every QB row taken from round 4's
switch-on walk (r4t1/w_on rowsB, pgB), the correction task 1 states (the registered r3 + (on - off) adds 0 in
2021-25, because round 4's off rows were switched on there). Non-QB rows stay round 3's, so only QB leaves can move.

  python scripts/dev/calibseason/r5_refit.py prep   --work W   rows (asserted row for row against round 3's)
  python scripts/dev/calibseason/r5_refit.py files  --work W   refit, then splice marginals.QB.buckets only
  python scripts/dev/calibseason/range_r3.py league --work W --only fixA,fixB   (R3_BASE=HEAD: the committed file)
  python scripts/dev/calibseason/r5_refit.py ranges --work W   card range p10/p90, walk-forward and fixed tables
  python scripts/dev/calibseason/r5_refit.py score  --work W [--record]

Not read by any build; writes nothing in data/ (the spliced files are in W/files)."""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (str(ROOT / "scripts"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import protocol as P  # noqa: E402
import range_r3 as R3  # noqa: E402
import sim_step2 as S2  # noqa: E402

SCR = Path("/tmp/claude-0/s/411218860976/scratchpad")
R3W, ONW = SCR / "pmr3", SCR / "r4t1" / "w_on"
REG = ROOT / "reports" / "registry" / "calib_season_r5_20261229.jsonl"
IDEA, VARIANT = "calib_r5_tables", "qb_buckets_refit_r3_state"
SEASONS = R3.SEASONS
KEY = lambda r: (r["season"], r["week"], r["pos"], r["actual"], r["played"])   # noqa: E731  (own rows carry no id)


def rows(d: Path) -> list:
    return json.loads(gzip.decompress((d / "ownrows.json.gz").read_bytes()))


def prep(work: Path):
    r3, on = rows(R3W / "rowsB"), rows(ONW / "rowsB")
    assert len(r3) == len(on) and all(KEY(a) == KEY(b) for a, b in zip(r3, on)), "not one walk row for row"
    mix = [b if a["pos"] == "QB" else a for a, b in zip(r3, on)]
    nq = sum(a["pos"] == "QB" for a in r3)
    moved = sum(a["pos"] == "QB" and a["proj"] != b["proj"] for a, b in zip(r3, on))
    for name, rs in (("rowsR", r3), ("rowsB", mix)):
        (work / name).mkdir(parents=True, exist_ok=True)
        (work / name / "ownrows.json.gz").write_bytes(gzip.compress(json.dumps(rs).encode(), 6))
    pg = work / "pgB"
    if pg.exists():
        shutil.rmtree(pg)
    shutil.copytree(R3W / "pgB", pg)
    for f in pg.glob("tune_league_*.json"):
        f.unlink()
    a = json.loads((R3W / "pgB" / "sim_proj_pregame.json").read_text())
    b = json.loads((ONW / "pgB" / "sim_proj_pregame.json").read_text())
    assert set(a["proj"]) == set(b["proj"])
    pq = [k for k in a["proj"] if k.split("|")[2] == "QB"]
    pmoved = sum(a["proj"][k] != b["proj"][k] for k in pq)
    a["proj"] = {k: (b["proj"][k] if k.split("|")[2] == "QB" else v) for k, v in a["proj"].items()}
    (pg / "sim_proj_pregame.json").write_text(json.dumps(a))
    out = {"own_rows": len(mix), "qb_rows": nq, "qb_proj_moved": moved, "pregame_rows": len(a["proj"]),
           "pregame_qb": len(pq), "pregame_qb_moved": pmoved}
    (work / "prep.json").write_text(json.dumps(out))
    print(out)


def strip_qb(d: dict) -> dict:
    d = json.loads(json.dumps(d))
    d["marginals"]["QB"].pop("buckets")
    return d


def files(work: Path):
    import research_ranges as RR
    import sim
    import sim_fit as SF
    from unittest import mock
    out = work / "files"
    out.mkdir(exist_ok=True)
    com_r = (ROOT / "data" / "range_params.json").read_text()
    com_s = (ROOT / "data" / "sim_params.json").read_text()
    cr, cs = json.loads(com_r), json.loads(com_s)
    C = (",", ":")
    assert json.dumps(cr, separators=C) == com_r and json.dumps(cs, separators=C) == com_s   # the writers' format
    (work / "pgB" / "sim_results.json").write_text(json.dumps({"tune": {
        "spread": cs["spread"], "lineup_dnp_factor": cs["lineup_dnp_factor"], "corr_scale": cs["fitted"]["corr_scale"]}}))
    orig_p, orig_r = sim.PARAMS_PATH, sim.RANGE_PATH
    stamp = mock.patch.object(SF.time, "strftime", lambda *a: "2026-12-28T00:00:00Z")
    stamp.start()
    try:
        R3.arm(False)                                    # odds: today's season shares (owner, 28 Dec 2026)
        tmp = ROOT / "data" / "_r5_sim_params.json"
        sim.PARAMS_PATH = tmp
        sys.argv = ["sim_fit.py", "params", "--work", str(work / "pgB")]
        SF.main()
        tmp.replace(out / "sim_params_refit.json")
        R3.arm(True)                                     # card range: the range weights on
        sim.RANGE_PATH = out / "range_params_refit.json"
        RR.write_params(work / "rowsB")
    finally:
        R3.arm(False)
        stamp.stop()
        sim.PARAMS_PATH, sim.RANGE_PATH = orig_p, orig_r
    res = {}
    for name, com in (("range_params", cr), ("sim_params", cs)):
        ref = json.loads((out / f"{name}_refit.json").read_text())
        spl = json.loads(json.dumps(com))
        spl["marginals"]["QB"]["buckets"] = ref["marginals"]["QB"]["buckets"]
        assert strip_qb(spl) == strip_qb(com)          # every other leaf is the committed one
        txt = json.dumps(spl, separators=C)
        (out / f"{name}_splice.json").write_text(txt)
        res[name] = {"non_qb_leaves_equal_refit": strip_qb(ref) == strip_qb(com),
                     "centres": {"committed": [b["center"] for b in com["marginals"]["QB"]["buckets"]],
                                 "splice": [b["center"] for b in spl["marginals"]["QB"]["buckets"]]}}
    shutil.copy(ROOT / "data" / "sim_params.json", out / "sim_params_A.json")   # range_r3 league reads it (fixA0)
    shutil.copy(out / "sim_params_splice.json", out / "sim_params_off.json")    # range_r3 league's fixB
    (work / "files.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


def ranges(work: Path):
    """The card's p10/p90 on the switch-on rows (rowsB), two ways: walk-forward (sim.fit before each week, range
    weights on, the card spread as round 3's C) on round 3's rows (R: the committed state) against the switch-on rows
    (S); and the fixed tables, committed range_params.json against the splice (in sample for the splice)."""
    import sim
    sp = R3.spread_in(work)
    RR_, RS = rows(work / "rowsR"), rows(work / "rowsB")
    ok = lambda r: (r["season"] in SEASONS and r.get("proj") is not None and r.get("p_play", 0) > 0   # noqa: E731
                    and not r.get("reserve") and r.get("actual") is not None and r["pos"] in R3.POS)
    keep = [r for r in RS if ok(r)]
    weeks = defaultdict(list)
    for k, r in enumerate(keep):
        weeks[(r["season"], r["week"])].append(k)
    served = R3.served_card()
    fixed = {"fixC": json.loads((ROOT / "data" / "range_params.json").read_text()),
             "fixS": json.loads((work / "files" / "range_params_splice.json").read_text())}
    fixed = {a: sim.apply_range_spread(v, served) for a, v in fixed.items()}
    arms = ("wfR", "wfS", "fixC", "fixS")
    q = {a: [None] * len(keep) for a in arms}
    try:
        R3.arm(True)
        for (s, w), ix in sorted(weeks.items()):
            card = R3.nested_card(sp, s)
            params = {"wfR": sim.apply_range_spread(sim.fit(RR_, s, w, ranges=True), card),
                      "wfS": sim.apply_range_spread(sim.fit(RS, s, w, ranges=True), card), **fixed}
            for a in arms:
                for k in ix:
                    r = keep[k]
                    got = sim.player_quantiles(r["pos"], r["proj"], r["p_play"], params[a], S2.TAUS)
                    q[a][k] = None if got is None else [round(x, 4) for x in got["q"]]
            print("ranges", s, w, len(ix), flush=True)
    finally:
        R3.arm(False)
    good = [k for k in range(len(keep)) if all(q[a][k] for a in arms)]
    out = {"meta": {"season": [keep[k]["season"] for k in good], "pos": [keep[k]["pos"] for k in good],
                    "y": [keep[k]["actual"] for k in good], "pp": [keep[k]["p_play"] for k in good],
                    "cluster": [f"{keep[k]['season']}-{keep[k]['week']}-{keep[k].get('team')}" for k in good]},
           "q": {a: [q[a][k] for k in good] for a in arms}}
    (work / "ranges_q.json").write_text(json.dumps(out))
    print("ranges rows", len(good), "of", len(keep))


def score(work: Path, record: bool):
    G = json.loads((work / "ranges_q.json").read_text())
    meta, Q = G["meta"], G["q"]
    fn = S2.loss_p1090
    per0, pool0 = S2.compare(meta, Q["wfR"], Q["wfR"], fn, seasons=SEASONS)
    assert pool0["gain"] == 0, pool0                                    # the control scores exactly 0
    qb = [p == "QB" for p in meta["pos"]]
    res = {"rows": len(meta["y"]), "qb_rows": sum(qb), "prep": json.loads((work / "prep.json").read_text()),
           "files": json.loads((work / "files.json").read_text()), "control": pool0}
    for name, (a, b) in (("walk_forward", ("wfR", "wfS")), ("fixed_tables", ("fixC", "fixS"))):
        per, pool = S2.compare(meta, Q[a], Q[b], fn, seasons=SEASONS)
        qper, qpool = S2.compare(meta, Q[a], Q[b], fn, qb, seasons=SEASONS)
        res[name] = {"all": {"pooled": pool, "per": per}, "qb": {"pooled": qpool, "per": qper}}
    L = json.loads((work / "league.json").read_text())
    res["win_odds"] = S2.brier_tables(L["fixA"], L["fixB"])           # committed sim_params against the splice
    zs = []
    for name in ("walk_forward", "fixed_tables"):
        for part in ("all", "qb"):
            d = res[name][part]
            zs.append((f"card {name} {part}", d["pooled"]["z"], {s: v["z"] for s, v in d["per"].items()}))
    both = res["win_odds"]["both"]
    zs.append(("win odds Brier (matchup + median)", both["pooled"]["z"], {s: v.get("z") for s, v in both["per"].items()}))
    fails = [f"{n}: pooled z {z:.2f}" for n, z, _ in zs if z is not None and z < -1]
    fails += [f"{n}: season {s} z {v:.2f}" for n, _, per in zs for s, v in per.items() if v is not None and v < -2]
    res["stop"] = {"zs": zs, "fails": fails, "commit": not fails,
                   "rule": "pooled z >= -1 on the card (all rows, QB rows) and the win-odds Brier, no season below z -2"}
    (work / "r5.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["stop"], default=str))
    if record:
        P.Registry(REG).record(IDEA, VARIANT, {"run": True, "correction": "QB rows = round 4's switch-on rows (task 1: "
                               "r3 + (on - off) adds 0 in 2021-25); non-QB rows round 3's", **{k: res[k] for k in (
                                   "rows", "qb_rows", "prep", "files", "walk_forward", "fixed_tables", "win_odds", "stop")}})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep", "files", "ranges", "score"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    w = Path(a.work)
    {"prep": lambda: prep(w), "files": lambda: files(w), "ranges": lambda: ranges(w),
     "score": lambda: score(w, a.record)}[a.cmd]()


if __name__ == "__main__":
    main()
