"""Calib-season round 3, step 2b: ranges only (owner, 28 Dec 2026: "Ranges only (Recommended)"), scored as registered
(reports/registry/calib_season_r3_20261228.jsonl, idea range_only_refit, primary card_range_pinball_ranges_only).

  python scripts/dev/calibseason/range_r3.py ranges --work W   the card's range walk-forward, arms A, B, C (+ C_served)
  python scripts/dev/calibseason/range_r3.py league --work W   win odds: walk-forward on A's and B's pregame rows, and
                                                               the committed sim_params.json against the refit, fixed
  python scripts/dev/calibseason/range_r3.py files  --work W   the refit files (scratch): sim_params on/off, range_params A/B/C
  python scripts/dev/calibseason/range_r3.py score  --work W [--record]

W holds rowsA/ and rowsB/ (research_ranges ownrows at shrink 1 and at today's shrink), pgA/ and pgB/ (sim_fit proj
--refresh at shrink 1 and today's), spread.json (step 2's sim_step2.py derive: the plateau picks on the pair rows with
the 0.9 table, which is the card's table with the range part on). Arms of the card range:
  A  today's committed files as made: rowsA, today's season shares, the served data/range_spread.json
  B  one refit at today's shrink: rowsB, today's shares, the served spread
  C  B's rows with the range weights on (sim.fit(ranges=True), derived_calib "sim.RANGE_SEASON_SHARE"), the card spread
     re-derived nested (seasons before each scored season; 2022, the first scored season, reads today's spread)
Not read by any build."""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (str(ROOT / "scripts"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import derived_calib as DC  # noqa: E402
import protocol as P  # noqa: E402
import sim_step2 as S2  # noqa: E402

REG = ROOT / "reports" / "registry" / "calib_season_r3_20261228.jsonl"
IDEA, PRIMARY = "range_only_refit", "card_range_pinball_ranges_only"
SEASONS = tuple(range(2022, 2027))
POS = S2.POS
TOP_N = {"QB": 12, "K": 12, "DEF": 12, "RB": 24, "WR": 24, "TE": 24}     # side_fits.TOP_N (step 2's targeted rows)
SOUND = ("season weights read from the range's own loss (round 1 Part B) on the card range only, the card spread "
         "re-derived on the new fit, nested walk-forward; the odds keep today's shares (owner, 28 Dec 2026)")


def arm(on: bool):
    DC.ON = {**DC.ON, "sim.RANGE_SEASON_SHARE": bool(on)}


def served_card() -> dict:
    return json.loads((ROOT / "data" / "range_spread.json").read_text())


def card_of(values: dict) -> dict:
    return {"spread": {p: {"lo": float(v), "hi": float(v)} for p, v in values.items()}}


def nested_card(sp: dict, season: int) -> dict:
    """C's card spread for a scored season: the plateau picks on the seasons before it; the first scored season
    (2022) reads today's served spread, as registered."""
    if season <= SEASONS[0]:
        return served_card()
    return card_of(sp["on"]["nested"][str(season)])


SPREAD_IN = ROOT / "reports" / "research_range_r3_spread.json"


def spread_in(work: Path) -> dict:
    """Step 2's plateau picks (sim_step2.py derive): W/spread.json when the work folder has one, else the committed
    copy the registered run read, so the card arms re-run from committed inputs."""
    f = work / "spread.json"
    return json.loads((f if f.exists() else SPREAD_IN).read_text())


def own(work: Path, a: str) -> list:
    return json.loads(gzip.decompress((work / f"rows{a}" / "ownrows.json.gz").read_bytes()))


# ---------------------------------------------------------------------------
def ranges_cmd(work: Path):
    import sim
    sp = spread_in(work)
    served = served_card()
    file_card = card_of({p: v for p, v in sp["on"]["file"].items()})    # the re-derived file values
    file_card = {"spread": {p: (served["spread"][p] if sp["on"]["file"][p] == sp["off"]["file"][p] else file_card["spread"][p])
                            for p in POS}}                                # only where the plateau centre moved
    RA, RB = own(work, "A"), own(work, "B")
    key = lambda r: (r["season"], r["week"], r["pos"], r["actual"], r["played"])   # noqa: E731  (own rows carry no id)
    ok = lambda r: (r["season"] in SEASONS and r.get("proj") is not None and r.get("p_play", 0) > 0   # noqa: E731
                    and not r.get("reserve") and r.get("actual") is not None and r["pos"] in POS)
    assert len(RA) == len(RB) and all(key(a) == key(b) for a, b in zip(RA, RB))   # one walk, row for row
    keep = [(a, b) for a, b in zip(RA, RB) if ok(a) and ok(b)]              # identical rows in every arm
    weeks = defaultdict(list)
    for k, (ra, rb) in enumerate(keep):
        weeks[(ra["season"], ra["week"])].append(k)
    arms = ("A", "B", "C", "C_served", "C_file")
    q = {a: [None] * len(keep) for a in arms}
    try:
        for (s, w), ix in sorted(weeks.items()):
            arm(False)
            pa = sim.apply_range_spread(sim.fit(RA, s, w, ranges=True), served)
            pb_fit = sim.fit(RB, s, w, ranges=True)
            arm(True)
            pc_fit = sim.fit(RB, s, w, ranges=True)
            arm(False)
            params = {"A": pa, "B": sim.apply_range_spread(pb_fit, served),
                      "C": sim.apply_range_spread(pc_fit, nested_card(sp, s)),
                      "C_served": sim.apply_range_spread(pc_fit, served),
                      "C_file": sim.apply_range_spread(pc_fit, file_card)}
            for a in arms:
                for k in ix:
                    r = keep[k][0] if a == "A" else keep[k][1]
                    got = sim.player_quantiles(r["pos"], r["proj"], r["p_play"], params[a], S2.TAUS)
                    q[a][k] = None if got is None else [round(x, 4) for x in got["q"]]
            print("ranges", s, w, len(ix), flush=True)
    finally:
        arm(False)
    good = [k for k in range(len(keep)) if all(q[a][k] for a in arms)]
    top = set()
    groups = defaultdict(list)
    for k in good:
        r = keep[k][1]
        groups[(r["season"], r["week"], r["pos"])].append((-r["proj"], k))
    for g, xs in groups.items():
        top.update(k for _, k in sorted(xs)[:TOP_N[g[2]]])
    out = {"meta": {"season": [keep[k][0]["season"] for k in good], "pos": [keep[k][0]["pos"] for k in good],
                    "y": [keep[k][0]["actual"] for k in good], "pp": [keep[k][1]["p_play"] for k in good],
                    "top": [int(k in top) for k in good],
                    "proj_moved": sum(abs(keep[k][0]["proj"] - keep[k][1]["proj"]) > 1e-9 for k in good),
                    "cluster": [f"{keep[k][0]['season']}-{keep[k][0]['week']}-{keep[k][0].get('team')}" for k in good]},
           "q": {a: [q[a][k] for k in good] for a in arms}}
    (work / "ranges_q.json").write_text(json.dumps(out))
    print("ranges rows", len(good), "of", len(RA), "/", len(RB), "; projection moved A->B on", out["meta"]["proj_moved"])


# ---------------------------------------------------------------------------
def league_cmd(work: Path, only=None):
    """Matchup and median-game odds, this league 2023-26, served odds settings (data/sim_params_tuned.json) in every
    arm. wfA/wfB: walk-forward (sim.fit and corr_fit before each week) on the pregame rows at shrink 1 / today's.
    fixA/fixB: every week reads one fixed table, the committed data/sim_params.json / the refit (W/files/sim_params_off.json),
    on pgB's rows, so only the file differs."""
    import shutil
    import sim
    import sim_fit as SF
    import sim_tune as T
    tuned = json.loads((ROOT / "data" / "sim_params_tuned.json").read_text())
    cfg = {"x": {"spread": tuned["spread"], "corr": float(tuned["corr_scale"]), "dnp": float(tuned["lineup_dnp_factor"])}}
    # this league's matchup and league files as sim_tune fetched them (step 2's tune run; about 28 MB, not committed):
    # R3_TUNE_SRC names the folder, else the step-2 scratch folder the registered run read
    src = Path(os.environ.get("R3_TUNE_SRC") or "/tmp/claude-0/s/411218860976/scratchpad/calibon2/tune_off")
    if not any(src.glob("sim_matchups_*.json")):
        raise SystemExit(f"league: no sim_matchups_*.json in {src}; set R3_TUNE_SRC to a sim_tune work folder")
    T.PAIR = True
    T.patch()
    res = {}
    orig_fit, orig_corr = sim.fit, SF.corr_fit
    import subprocess
    # fixA is main's file (the tree's own copy is the refit once it is committed), so a re-run still compares with main
    main_file = subprocess.run(["git", "-C", str(ROOT), "show", os.environ.get("R3_BASE", "origin/main") + ":data/sim_params.json"],
                               capture_output=True, text=True, check=True).stdout
    fixed = {"fixA": json.loads(main_file),
             "fixB": json.loads((work / "files" / "sim_params_off.json").read_text()),
             "fixA0": json.loads((work / "files" / "sim_params_A.json").read_text())}   # refit at shrink 1 (pgA)
    old = json.loads((work / "league.json").read_text()) if (work / "league.json").exists() else {}
    res.update(old)
    for name, pg in (("wfA", "pgA"), ("wfB", "pgB"), ("fixA", "pgB"), ("fixB", "pgB"), ("fixA0", "pgB")):
        if only and name not in only:
            continue
        T.WORK = work / pg
        for f in list(src.glob("sim_matchups_*.json")) + list(src.glob("sim_league_*.json")):
            if not (T.WORK / f.name).exists():
                shutil.copy(f, T.WORK / f.name)
        rows = T.load()
        try:
            if name in fixed:
                fp = fixed[name]
                sim.fit = lambda rows, s, w, ranges=False, fp=fp: {k: v for k, v in fp.items() if k != "spread"}
                SF.corr_fit = lambda pr, s, w, fp=fp: dict(fp["corr"])
            T.league(rows, cfg, f"r3_{name}", procs=2)
        finally:
            sim.fit, SF.corr_fit = orig_fit, orig_corr
        res[name] = json.loads((T.WORK / f"tune_league_r3_{name}.json").read_text())["games"]["x"]
        print("league", name, len(res[name]), flush=True)
    (work / "league.json").write_text(json.dumps(res))


# ---------------------------------------------------------------------------
def files_cmd(work: Path):
    """The refit files, written to W/files (the tree's data files are not touched here): sim_params.json from pgB's
    rows with the range part off and on (the registered extra stop: byte for byte equal), range_params.json for A
    (rowsA, off), B (rowsB, off) and C (rowsB, on)."""
    import sim
    import research_ranges as RR
    import sim_fit as SF
    out = work / "files"
    out.mkdir(exist_ok=True)
    # the tune results (spread, lineup_dnp_factor, corr_scale) carry over from the committed file, as sim_fit.py params
    # carries them from the last full run's sim_results.json (absent here); live, data/sim_params_tuned.json overrides them
    com = json.loads((ROOT / "data" / "sim_params.json").read_text())
    (work / "pgB" / "sim_results.json").write_text(json.dumps({"tune": {
        "spread": com["spread"], "lineup_dnp_factor": com["lineup_dnp_factor"], "corr_scale": com["fitted"]["corr_scale"]}}))
    from unittest import mock
    orig_p, orig_r = sim.PARAMS_PATH, sim.RANGE_PATH
    stamp = mock.patch.object(SF.time, "strftime", lambda *a: "2026-12-28T00:00:00Z")   # the build stamp, frozen
    stamp.start()
    try:
        for on in (False, True):
            arm(on)
            tmp = ROOT / "data" / "_r3_sim_params.json"            # sim_fit prints the path relative to the tree
            sim.PARAMS_PATH = tmp
            sys.argv = ["sim_fit.py", "params", "--work", str(work / "pgB")]
            SF.main()
            tmp.replace(out / f"sim_params_{'on' if on else 'off'}.json")
        for name, rows, on in (("A", "rowsA", False), ("B", "rowsB", False), ("C", "rowsB", True)):
            arm(on)
            sim.RANGE_PATH = out / f"range_params_{name}.json"
            RR.write_params(work / rows)
    finally:
        arm(False)
        stamp.stop()
        sim.PARAMS_PATH, sim.RANGE_PATH = orig_p, orig_r
    a, b = (out / "sim_params_off.json").read_bytes(), (out / "sim_params_on.json").read_bytes()
    print("sim_params on == off byte for byte:", a == b)


# ---------------------------------------------------------------------------
def score(work: Path, record: bool):
    G = json.loads((work / "ranges_q.json").read_text())
    meta, Q = G["meta"], G["q"]
    n = len(meta["y"])
    fn = S2.loss_p1090
    zper, zpool = S2.compare(meta, Q["A"], Q["A"], fn, seasons=SEASONS)
    assert zpool["gain"] == 0 and all(d["gain"] == 0 for d in zper.values()), zpool   # the control scores exactly 0
    top = [bool(t) for t in meta["top"]]
    res = {"rows": n, "projection_moved_A_to_B": meta["proj_moved"], "control": zpool}

    def cmp(a, b, f=fn):
        per, pool = S2.compare(meta, Q[a], Q[b], f, seasons=SEASONS)
        tper, tpool = S2.compare(meta, Q[a], Q[b], f, top, seasons=SEASONS)
        bypos = {p: S2.compare(meta, Q[a], Q[b], f, [x == p for x in meta["pos"]], seasons=SEASONS)[1] for p in POS}
        eb = {lab: S2.compare(meta, Q[a], Q[b], f, [g(pp) for pp in meta["pp"]], seasons=SEASONS)[1]
              for lab, g in (("expected_to_play", lambda pp: pp >= 0.9), ("in_doubt", lambda pp: pp < 0.9))}
        return {"per": per, "pooled": pool, "targeted": tpool, "targeted_per": tper, "by_pos": bypos, "by_play": eb}

    res["C_vs_A"] = cmp("A", "C")
    res["C_vs_B"] = cmp("B", "C")
    res["B_vs_A"] = cmp("A", "B")
    res["Cserved_vs_A"] = cmp("A", "C_served")
    res["Cfile_vs_Cserved"] = cmp("C_served", "C_file")
    cov = {}
    for a in Q:
        c = {"pooled": S2.desc(meta, Q[a], [True] * n)}
        for p in POS:
            c[p] = S2.desc(meta, Q[a], [x == p for x in meta["pos"]])
        for s in SEASONS:
            c[str(s)] = S2.desc(meta, Q[a], [x == s for x in meta["season"]])
        for lab, g in (("expected_to_play", lambda pp: pp >= 0.9), ("in_doubt", lambda pp: pp < 0.9)):
            c[lab] = S2.desc(meta, Q[a], [g(pp) for pp in meta["pp"]])
        cov[a] = c
    crps = {k: S2.compare(meta, Q[a], Q[b], S2.loss_5, seasons=SEASONS) for k, (a, b) in
            (("C_vs_A", ("A", "C")), ("C_vs_B", ("B", "C")), ("B_vs_A", ("A", "B")))}
    res["coverage_crps"] = {"desc": cov, "crps5": {k: {"per": v[0], "pooled": v[1]} for k, v in crps.items()}}
    if (work / "league.json").exists():
        L = json.loads((work / "league.json").read_text())
        res["win_odds"] = {"refit_vs_committed": S2.brier_tables(L["fixA"], L["fixB"]),
                           "walk_forward_shrink": S2.brier_tables(L["wfA"], L["wfB"])}
        if "fixA0" in L:     # the refit at shrink 1 against the committed file: the data since 23 Dec alone
            res["win_odds"]["rebuild_only"] = S2.brier_tables(L["fixA"], L["fixA0"])
    sp = spread_in(work)
    res["spread"] = {"served_card": served_card()["spread"], "on_file": sp["on"]["file"], "off_file": sp["off"]["file"],
                     "nested": sp["on"]["nested"], "plateau_on": sp["on"]["plateau"], "edge": sp["on"]["edge"]}
    files = work / "files"
    if files.exists():
        res["sim_params_on_equals_off"] = (files / "sim_params_on.json").read_bytes() == (files / "sim_params_off.json").read_bytes()
    reg = P.Registry(REG)
    ent = reg.entry(IDEA, PRIMARY)
    per = {int(s): d for s, d in res["C_vs_A"]["per"].items()}
    v = P.verdict(per, subset=res["C_vs_A"]["targeted"], sound=SOUND, seasons=SEASONS, registry_entry=ent)
    blocks = P.season_check(per)
    ship = ("on" if v["adopt"] and not blocks else "on with guard" if v["adopt"] and len(blocks) == 1 else "off")
    if res.get("sim_params_on_equals_off") is False:
        ship = "off (extra stop: the odds moved)"
    bper = {int(s): d for s, d in res["B_vs_A"]["per"].items()}
    vb = P.verdict(bper, subset=res["B_vs_A"]["targeted"], sound="one refit at today's shrink", seasons=SEASONS)
    wz = ((res.get("win_odds", {}).get("refit_vs_committed", {}).get("both", {}) or {}).get("pooled") or {}).get("z")
    wper = res.get("win_odds", {}).get("refit_vs_committed", {}).get("both", {}).get("per", {})
    sim_ok = wz is not None and wz >= -1 and all(d["z"] >= -2 for d in wper.values() if d.get("z") is not None)
    res["verdict"] = {"verdict": v["verdict"], "path": v["path"], "adopt": v["adopt"], "reasons": v.get("reasons"),
                      "season_block": blocks, "wins_or_ties": v.get("wins_or_ties"),
                      "expected_realised": v.get("expected_realised"), "ship": ship,
                      "B_vs_A": {"verdict": vb["verdict"], "path": vb["path"], "adopt": vb["adopt"],
                                 "season_block": P.season_check(bper)},
                      "sim_params_refit_brier_z": wz, "sim_params_commit": bool(sim_ok),
                      "no_mae_or_pick_right": "a range has no MAE and no pick-right: projections do not move"}
    (work / "r3.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["verdict"], default=str))
    print("C vs A", res["C_vs_A"]["pooled"], "targeted", res["C_vs_A"]["targeted"])
    if record:
        assert ent and ent["primary"] and ent.get("result") is None, "primary already scored or not registered"
        reg.record(IDEA, PRIMARY, {"summary": res["verdict"], "primary": res["C_vs_A"], "rows": n,
                                   "diagnostic_C_served": res["Cserved_vs_A"]})
        reg.record(IDEA, "season_weights_at_todays_shrink", res["C_vs_B"])
        reg.record(IDEA, "refit_at_todays_shrink", {"card": res["B_vs_A"], "win_odds": res.get("win_odds"),
                                                    "sim_params_on_equals_off": res.get("sim_params_on_equals_off"),
                                                    "commit": bool(sim_ok)})
        reg.record(IDEA, "coverage_crps", res["coverage_crps"])
        reg.record(IDEA, "range_spread_rederived", res["spread"])
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["ranges", "league", "files", "score"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--only", help="league: comma-separated arms to (re)run")
    a = ap.parse_args()
    work = Path(a.work)
    {"ranges": lambda: ranges_cmd(work), "league": lambda: league_cmd(work, a.only.split(",") if a.only else None), "files": lambda: files_cmd(work),
     "score": lambda: score(work, a.record)}[a.cmd]()


if __name__ == "__main__":
    main()
