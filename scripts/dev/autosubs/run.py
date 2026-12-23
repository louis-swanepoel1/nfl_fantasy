"""Spare auto-subs: the replay (see reg.py for what was registered first). Research only (numpy); reads the shared
.cache, writes only to --out.

    OPENBLAS_NUM_THREADS=1 python scripts/dev/autosubs/run.py --cache <.cache> --out <scratch> [--frame frame_a.json] [--record]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "availcuts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import lineup as LU  # noqa: E402
import frame as FR  # noqa: E402  (availcuts' frame A)
import reg  # noqa: E402

_spec = importlib.util.spec_from_file_location("availcuts_run", ROOT / "scripts" / "dev" / "availcuts" / "run.py")
AR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(AR)

IN_BAR, SLIGHT, SOUND, MAX_SUBS = 0.95, 0.10, 0.5, 2
SHAPE = ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"]
REPL_N = {"QB": 12, "RB": 30, "WR": 30, "TE": 12}
MIN_CELL = 30


# ---------------------------------------------------------------------------------------------------------------
def kickoffs(cache: Path) -> dict:
    out = {}
    with (cache / "games.csv").open() as f:
        for g in csv.DictReader(f):
            if int(g["season"]) < 2021 or not g["gameday"]:
                continue
            d = dt.datetime.fromisoformat(g["gameday"] + "T" + (g["gametime"] or "13:00"))
            ko = d.timestamp() / 3600.0
            early = d.weekday() in (1, 2, 3, 4)          # Tue-Fri: before the Sunday teams' final reports
            for t in (g["home_team"], g["away_team"]):
                out[(int(g["season"]), int(g["week"]), t)] = (ko, early)
    return out


def reserve_fix(A, cache: Path) -> dict:
    """Registered AFTER the first scores (a frame defect they exposed): a player on a reserve list has no line on
    the injury report, so the frame served him 100% for the two weeks after his last game (McCaffrey, 2024 Week
    14: on IR, 'no line', his spare sub's 41.3 points were 31% of the league frame's gain). A live board reads
    Sleeper's status and never starts him. nflverse's weekly roster status for that week (RES, RET, CUT, DEV:
    not on the 53) marks him ruled out (p = 0) here. ACT and INA (a game-day inactive, unknown before) are kept."""
    st = {}
    for y in range(2021, 2027):
        f = cache / f"roster_weekly_{y}.csv"
        if not f.exists():
            continue
        with f.open() as fh:
            for r in csv.DictReader(fh):
                if r.get("sleeper_id") and r.get("game_type") == "REG":
                    st[(y, int(r["week"]), r["sleeper_id"])] = r["status"]
    n = hit = sat = 0
    for r in A:
        x = st.get((r["s"], r["w"], r["id"]))
        if x is not None and x not in ("ACT", "INA") and r["p"] > 0:
            hit += 1
            sat += 1 - r["y"]
            r["p"], r["res"] = 0.0, x
        n += x is not None
    return {"rows_with_a_roster_status": n, "set_to_ruled_out": hit, "of_which_did_not_play": sat}


def flagged(r, p=None) -> bool:
    p = r["p"] if p is None else p
    return bool(r["listed"] or 0 < p < IN_BAR)


def prepare(A, kos):
    miss = 0
    for r in A:
        k = kos.get((r["s"], r["w"], r["team"]))
        if k is None:
            miss += 1
            k = (0.0, False)
        r["ko"], r["early"] = k
        r["flag"] = flagged(r)
    return miss


def m0_tables(A):
    """Walk-forward miss rate of a no-line player (served 1, unlisted, active), by starter-level and by pos."""
    cnt = defaultdict(lambda: [0, 0])
    for r in A:
        if r["act"] and not r["listed"] and r["p"] >= 1:
            for key in (("st", r["st"]), ("pos", r["pos"], r["st"])):
                c = cnt[(r["s"],) + key]
                c[0] += 1
                c[1] += 1 - r["y"]
    out = {}
    for y in range(2021, 2027):
        src = [s for s in range(2021, y)] or [2021]
        t = {}
        for (s, *key), (n, m) in cnt.items():
            if s in src:
                a = t.setdefault(tuple(key), [0, 0])
                a[0] += n
                a[1] += m
        out[y] = {k: (m / n if n else 0.04) for k, (n, m) in t.items()}
    return out


def calibrate(A):
    """Each row's realised-calibrated chance `pc`: the play rate of his cell on the seasons before (2021: 2021)."""
    def cell(r):
        if r["p"] <= 0:
            return None
        if r["listed"]:
            return ("L", r["cat"], r["prac"])
        return ("U", FR.band(r["p"]), r["st"])
    cnt = defaultdict(lambda: [0, 0])
    for r in A:
        c = cell(r)
        if c is not None and r["act"]:
            a = cnt[(r["s"], c)]
            a[0] += 1
            a[1] += r["y"]
    tabs = {}
    for y in range(2021, 2027):
        src = [s for s in range(2021, y)] or [2021]
        t = defaultdict(lambda: [0, 0])
        for (s, c), (n, k) in cnt.items():
            if s in src:
                t[c][0] += n
                t[c][1] += k
        tabs[y] = t
    for r in A:
        c = cell(r)
        n, k = tabs[r["s"]].get(c, (0, 0)) if c is not None else (0, 0)
        r["pc"] = (k / n) if n >= MIN_CELL else r["p"]


def frame_s(A, slots_fn=None) -> list[dict]:
    """Synthetic 12-team leagues, every season-week 2021-26 (reg.py FRAME + the bench amendment)."""
    by = defaultdict(list)
    for r in A:
        if r["act"] and r["pos"] in REPL_N and r["p"] > 0:
            by[(r["s"], r["w"])].append(r)
    out = []
    for (s, w), rows in sorted(by.items()):
        pool = sorted(rows, key=lambda r: (-r["v"], r["id"]))
        repl = {}
        for pos, n in REPL_N.items():
            pv = [r["v"] for r in pool if r["pos"] == pos]
            repl[pos] = pv[n - 1] if len(pv) >= n else (pv[-1] if pv else 0.0)
        teams = [[] for _ in range(12)]
        taken = set()
        order0 = [(i + w) % 12 for i in range(12)]
        rounds = SHAPE + ["BN"] * 4
        for k, slot in enumerate(rounds):
            order = order0 if k % 2 == 0 else order0[::-1]
            if slot == "BN":
                cand = sorted((r for r in pool if r["id"] not in taken), key=lambda r: (-(r["v"] - repl[r["pos"]]), r["id"]))
            else:
                cand = [r for r in pool if r["id"] not in taken and LU.can_start(r["pos"], slot)]
            it = iter(cand)
            for t in order:
                r = next(it, None)
                if r is None:
                    break
                teams[t].append(r)
                taken.add(r["id"])
        for t, ps in enumerate(teams):
            left = sorted(ps, key=lambda r: (-r["p"] * r["v"], r["id"]))
            starters = []
            order = sorted(range(len(SHAPE)), key=lambda i: (len(LU.eligible(SHAPE[i])), i))
            for i in order:
                for r in left:
                    if LU.can_start(r["pos"], SHAPE[i]):
                        starters.append((SHAPE[i], r))
                        left.remove(r)
                        break
            ids = {r["id"] for _, r in starters}
            out.append({"s": s, "w": w, "rid": t + 1, "starters": starters, "bench": [r for r in ps if r["id"] not in ids]})
    return out


# ---------------------------------------------------------------------------------------------------------------
def simulate(tw, rule, m0, clock2=True, limit=MAX_SUBS, by_pos=False, sub_first=False, fkey="flag"):
    """The pairs a rule names. rule: control | guarded | unguarded. Returns [(starter, sub, slot, kind, stage)]."""
    starters, bench = tw["starters"], tw["bench"]
    pairs, used_s, used_b = [], set(), set()

    def sound(b, known=True):
        if not known:
            return b["p"] > 0
        return (not b["listed"]) and b["p"] >= SOUND and b["p"] > 0

    def m(s):
        if by_pos:
            return m0.get(("pos", s["pos"], s["st"]), m0.get(("st", s["st"]), 0.04))
        return m0.get(("st", s["st"]), 0.04)

    def doubt_round(ss, bs, stage, known_b=lambda b: True):
        cand = []
        for slot, s in ss:
            sl = (not s["listed"]) and (1 - s["p"]) < SLIGHT
            for b in bs:
                kb = known_b(b)
                if sound(b, kb) and LU.can_start(b["pos"], slot):
                    bv = (b["p"] if kb else 1.0) * b["v"]
                    cand.append(((sl, -(1 - s["p"]) * bv, s["id"], b["id"]), s, b, slot))
        take(cand, "doubt", stage)

    def spare_round(ss, bs, stage, known=lambda r: True, keep=lambda s, b: True):
        cand = []
        for slot, s in ss:
            ps = s["p"] if known(s) else 1.0
            for b in bs:
                kb = known(b)
                if sound(b, kb) and LU.can_start(b["pos"], slot):
                    g = max(1 - ps, m(s)) * (b["p"] if kb else 1.0) * b["v"]
                    key = (-round(g, 3), -s["ko"], b["ko"], s["id"], b["id"])
                    if sub_first:
                        key = (not (b["ko"] < s["ko"]),) + key
                    cand.append((key, s, b, slot))
        take(cand, "spare", stage, keep)

    def take(cand, kind, stage, keep=lambda s, b: True):
        us, ub, n = set(used_s), set(used_b), len(pairs)
        for _, s, b, slot in sorted(cand, key=lambda c: c[0]):
            if n >= limit:
                break
            if s["id"] in us or b["id"] in ub:
                continue
            us.add(s["id"])
            ub.add(b["id"])
            n += 1
            if keep(s, b):
                pairs.append((s, b, slot, kind, stage))
                used_s.add(s["id"])
                used_b.add(b["id"])

    two = clock2 and any(r["early"] for _, r in starters) or (clock2 and any(b["early"] for b in bench))
    if two:
        kn = lambda r: r["early"]  # noqa: E731
        doubt_round([(sl, s) for sl, s in starters if s["early"] and s[fkey] and s["p"] > 0], bench, "T", kn)
        if rule == "unguarded":
            spare_round([(sl, s) for sl, s in starters if s["id"] not in used_s and s["p"] > 0 and not (s["early"] and s[fkey])],
                        [b for b in bench if b["id"] not in used_b], "T", kn, keep=lambda s, b: s["early"] or b["early"])
        ss = [(sl, s) for sl, s in starters if not s["early"] and s["id"] not in used_s]
        bs = [b for b in bench if not b["early"] and b["id"] not in used_b]
    else:
        ss, bs = list(starters), list(bench)
    doubt_round([(sl, s) for sl, s in ss if s[fkey] and s["p"] > 0], bs, "F")
    if rule != "control":
        ok = (lambda s, b: not (s["early"] or b["early"])) if rule == "guarded" else (lambda s, b: True)
        spare_round([(sl, s) for sl, s in ss if not s[fkey] and s["p"] > 0 and s["id"] not in used_s],
                    [b for b in bs if b["id"] not in used_b and (rule != "guarded" or not b["early"])], "F", keep=ok)
    return pairs


def outcome(tw, pairs) -> dict:
    won = sum(b["a"] for s, b, *_ in pairs if not s["y"])
    spare = [(s, b) for s, b, _, kind, _ in pairs if kind == "spare"]
    o = {"won": won, "pairs": len(pairs), "spare": len(spare),
         "in": sum(1 for s, b, *_ in pairs if not s["y"]), "in_played": sum(1 for s, b, *_ in pairs if not s["y"] and b["y"]),
         "spare_in": sum(1 for s, b in spare if not s["y"]), "spare_won": sum(b["a"] for s, b in spare if not s["y"]),
         "neg": sum(1 for s, b in spare if not s["y"] and b["a"] < 0), "neg_pts": sum(b["a"] for s, b in spare if not s["y"] and b["a"] < 0)}
    # the attentive manager: by-hand swaps at each sat starter's kickoff, around the named pairs
    sub_of = {s["id"]: (b, kind, min(s["ko"], b["ko"])) for s, b, _, kind, _ in pairs}
    b_pair = {b["id"]: (s["id"], kind, min(s["ko"], b["ko"])) for s, b, _, kind, _ in pairs}
    alive, used, total, lock_n, lock_pts, manual = set(sub_of), set(), 0.0, 0, 0.0, 0
    pv = lambda b: (b["p"] * b["v"], b["id"])  # noqa: E731
    for slot, s in sorted(tw["starters"], key=lambda x: (x[1]["ko"], x[1]["id"])):
        if s["y"]:
            continue
        if s["id"] in alive:
            total += sub_of[s["id"]][0]["a"]
            used.add(sub_of[s["id"]][0]["id"])
            continue
        cands, blocked = [], []
        for b in tw["bench"]:
            if b["id"] in used or b["p"] <= 0 or b["ko"] < s["ko"] or not LU.can_start(b["pos"], slot):
                continue
            bp = b_pair.get(b["id"])
            if bp and bp[0] in alive:
                if bp[1] == "doubt":
                    continue
                if bp[2] < s["ko"]:
                    blocked.append(b)
                    continue
            cands.append(b)
        best = max(cands, key=pv) if cands else None
        if blocked:
            bb = max(blocked, key=pv)
            if best is None or pv(bb) > pv(best):
                lock_n += 1
                lock_pts += bb["a"] - (best["a"] if best else 0.0)
        if best is not None:
            total += best["a"]
            used.add(best["id"])
            manual += 1
            bp = b_pair.get(best["id"])
            if bp:
                alive.discard(bp[0])
    o.update(att=total, lock_n=lock_n, lock_pts=lock_pts, manual=manual)
    return o


KEYS = ("won", "pairs", "spare", "in", "in_played", "spare_in", "spare_won", "neg", "neg_pts", "att", "lock_n", "lock_pts", "manual")


def run_rule(B, M0, rule, **kw):
    out = np.zeros((len(B), len(KEYS)))
    for i, tw in enumerate(B):
        o = outcome(tw, simulate(tw, rule, M0[tw["s"]], **kw))
        out[i] = [o[k] for k in KEYS]
    return out


def zleg(d, cl, mask=None):
    if mask is not None:
        d, cl = d[mask], cl[mask]
    if not len(d) or not np.any(d):
        return 0.0, 0.0
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=d)
    c = len(u)
    if c < 2:
        return float(d.sum()), 0.0
    se = float(np.sqrt(c / (c - 1) * np.sum((sums - sums.mean()) ** 2)))
    return float(d.sum()), (float(d.sum()) / se if se > 0 else 0.0)


def compare(B, R, C, seasons=None) -> dict:
    seas = np.array([t["s"] for t in B])
    cl = np.array([t["s"] * 100 + t["w"] for t in B])
    keep = np.ones(len(B), bool) if seasons is None else np.isin(seas, seasons)
    n_ts = len({(t["s"], t["rid"]) for t, k in zip(B, keep) if k})
    k = {n: i for i, n in enumerate(KEYS)}
    d = (R[:, k["won"]] - C[:, k["won"]]) * keep
    da = (R[:, k["att"]] - C[:, k["att"]]) * keep
    ch = (R[:, k["spare"]] > 0) & keep
    tot, z = zleg(d, cl, keep)
    _, z26 = zleg(d, cl, keep & (seas == 2026))
    _, zch = zleg(d, cl, ch)
    atot, az = zleg(da, cl, keep)
    _, az26 = zleg(da, cl, keep & (seas == 2026))
    res = {"team_weeks": int(keep.sum()), "team_seasons": n_ts,
           "gain_per_team_season": round(tot / n_ts, 3), "z": round(z, 2), "z_2026": round(z26, 2), "z_changed": round(zch, 2),
           "changed_team_weeks": int(ch.sum()), "worse_team_weeks": int(((d < -1e-9) & keep).sum()),
           "worse_points_per_team_season": round(float(d[(d < 0) & keep].sum()) / n_ts, 3),
           "control_won_per_team_season": round(float(C[keep, k["won"]].sum()) / n_ts, 3),
           "rule_won_per_team_season": round(float(R[keep, k["won"]].sum()) / n_ts, 3),
           "pairs_per_team_week": {"control": round(float(C[keep, k["pairs"]].mean()), 3), "rule": round(float(R[keep, k["pairs"]].mean()), 3)},
           "spares_per_team_week": round(float(R[keep, k["spare"]].mean()), 3),
           "subs_came_in_per_team_season": {"control": round(float(C[keep, k["in"]].sum()) / n_ts, 3), "rule": round(float(R[keep, k["in"]].sum()) / n_ts, 3),
                                            "rule_sub_also_played": round(float(R[keep, k["in_played"]].sum()) / n_ts, 3)},
           "spare_came_in_rate": round(float(R[keep, k["spare_in"]].sum() / max(1.0, R[keep, k["spare"]].sum())), 4),
           "spare_points_when_in": round(float(R[keep, k["spare_won"]].sum() / max(1.0, R[keep, k["spare_in"]].sum())), 2),
           "harm_negative_sub": {"n": int(R[keep, k["neg"]].sum()), "points": round(float(R[keep, k["neg_pts"]].sum()), 1)},
           "attentive": {"gain_per_team_season": round(atot / n_ts, 3), "z": round(az, 2), "z_2026": round(az26, 2),
                         "control_per_team_season": round(float(C[keep, k["att"]].sum()) / n_ts, 3),
                         "manual_swaps_per_team_season": {"control": round(float(C[keep, k["manual"]].sum()) / n_ts, 2), "rule": round(float(R[keep, k["manual"]].sum()) / n_ts, 2)},
                         "lock_out": {"n": int(R[keep, k["lock_n"]].sum()), "points": round(float(R[keep, k["lock_pts"]].sum()), 1),
                                      "points_per_team_season": round(float(R[keep, k["lock_pts"]].sum()) / n_ts, 3)},
                         "worse_team_weeks": int(((da < -1e-9) & keep).sum())},
           "by_season": {}}
    for y in sorted(set(seas[keep].tolist())):
        mk = keep & (seas == y)
        t, zz = zleg(d, cl, mk)
        ny = len({t_["rid"] for t_, q in zip(B, mk) if q})
        res["by_season"][int(y)] = {"gain_per_team_season": round(t / ny, 3), "z": round(zz, 2), "spares": int(R[mk, k["spare"]].sum()),
                                    "came_in": int(R[mk, k["spare_in"]].sum())}
    return res


def variants(B, M0):
    C2 = run_rule(B, M0, "control")
    C1 = run_rule(B, M0, "control", clock2=False)
    out = {"spare_guarded": compare(B, run_rule(B, M0, "guarded"), C2),
           "spare_unguarded": compare(B, run_rule(B, M0, "unguarded"), C2),
           "spare_no_limit": compare(B, run_rule(B, M0, "guarded", limit=99), C2),
           "spare_by_pos": compare(B, run_rule(B, M0, "guarded", by_pos=True), C2),
           "spare_sub_first": compare(B, run_rule(B, M0, "guarded", sub_first=True), C2),
           "one_stage_guarded": compare(B, run_rule(B, M0, "guarded", clock2=False), C1),
           "one_stage_unguarded": compare(B, run_rule(B, M0, "unguarded", clock2=False), C1),
           "control_two_stage_vs_one_stage": compare(B, C2, C1)}
    # (c) undone: what stage-T spares of the unguarded rule cost against the guarded one
    G, U = run_rule(B, M0, "guarded"), run_rule(B, M0, "unguarded")
    d = U[:, 0] - G[:, 0]
    n_ts = len({(t["s"], t["rid"]) for t in B})
    out["undone"] = {"team_weeks_unguarded_below_guarded": int((d < -1e-9).sum()), "points": round(float(d[d < 0].sum()), 1),
                     "team_weeks_unguarded_below_control": int((U[:, 0] - C2[:, 0] < -1e-9).sum()),
                     "points_below_control": round(float((U[:, 0] - C2[:, 0])[U[:, 0] - C2[:, 0] < 0].sum()), 1),
                     "unguarded_minus_guarded_per_team_season": round(float(d.sum()) / n_ts, 3)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--frame")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--reserve-fix", action="store_true")
    a = ap.parse_args()
    cache, outp = Path(a.cache), Path(a.out)
    outp.mkdir(parents=True, exist_ok=True)
    A = json.loads(Path(a.frame).read_text()) if a.frame else FR.frame_a(cache)
    fix = reserve_fix(A, cache) if a.reserve_fix else None
    miss = prepare(A, kickoffs(cache))
    M0 = m0_tables(A)
    calibrate(A)
    res = {"reserve_fix": fix, "rows": len(A), "rows_without_kickoff": miss, "m0": {y: {"/".join(map(str, k)): round(v, 4) for k, v in t.items()} for y, t in M0.items()}}

    L = AR.frame_b(cache, A)
    res["league"] = variants(L, M0)
    res["league_2024_26"] = {"spare_guarded": compare(L, run_rule(L, M0, "guarded"), run_rule(L, M0, "control"), seasons=[2024, 2025, 2026])}
    S = frame_s(A)
    res["synthetic"] = variants(S, M0)

    # sensitivity: the realised-calibrated chance in the lineup, the orders and g
    Ac = [dict(r, ps=r["p"], p=r["pc"]) for r in A]
    for r in Ac:
        r["flagc"] = flagged(r)                         # flags on the calibrated chance
    M0c = m0_tables([dict(r, p=r["ps"]) for r in Ac])
    cal = {}
    for name, fr in (("league", AR.frame_b(cache, Ac)), ("synthetic", frame_s(Ac))):
        cal[name] = {"spare_calibrated": compare(fr, run_rule(fr, M0c, "guarded"), run_rule(fr, M0c, "control")),
                     "spare_calibrated_flags": compare(fr, run_rule(fr, M0c, "guarded", fkey="flagc"), run_rule(fr, M0c, "control", fkey="flagc")),
                     "flags_per_team_week": {"served": round(float(np.mean([sum(s["flag"] for _, s in t["starters"]) for t in fr])), 3),
                                             "calibrated": round(float(np.mean([sum(s["flagc"] for _, s in t["starters"]) for t in fr])), 3)}}
    res["calibrated"] = cal
    (outp / ("results_fix.json" if a.reserve_fix else "results.json")).write_text(json.dumps(res, indent=1))
    for fr in ("league", "synthetic"):
        print("==", fr)
        for k, v in res[fr].items():
            if "gain_per_team_season" in v:
                print(f"{k:32s} gain {v['gain_per_team_season']:+.2f} z {v['z']:+.1f} z26 {v['z_2026']:+.1f} zch {v['z_changed']:+.1f} spares/tw {v['spares_per_team_week']:.2f} "
                      f"in-rate {v['spare_came_in_rate']:.3f} worse {v['worse_team_weeks']} | att {v['attentive']['gain_per_team_season']:+.2f} z {v['attentive']['z']:+.1f} lock {v['attentive']['lock_out']}")
            else:
                print(k, v)
    print("== 2024-26", json.dumps(res["league_2024_26"]["spare_guarded"]["by_season"]), res["league_2024_26"]["spare_guarded"]["gain_per_team_season"], res["league_2024_26"]["spare_guarded"]["z"])
    for fr, v in cal.items():
        for k, x in v.items():
            if "gain_per_team_season" in x:
                print(f"cal {fr} {k:24s} gain {x['gain_per_team_season']:+.2f} z {x['z']:+.1f} z26 {x['z_2026']:+.1f} zch {x['z_changed']:+.1f} spares/tw {x['spares_per_team_week']:.2f} att {x['attentive']['gain_per_team_season']:+.2f}")
            else:
                print("cal", fr, k, x)
    if a.record and a.reserve_fix:
        R = reg.register()
        if (reg.IDEA, "frame_reserve_fix") not in R._reg:
            R.register(reg.IDEA, "frame_reserve_fix", primary=False, spec="REGISTERED AFTER THE FIRST SCORES. " + reserve_fix.__doc__)
        R.record(reg.IDEA, "frame_reserve_fix", {"fix": fix, "league": res["league"], "league_2024_26": res["league_2024_26"],
                                                 "synthetic": res["synthetic"], "calibrated": cal})
    elif a.record:
        R = reg.register()
        for k in ("spare_guarded", "spare_unguarded", "spare_no_limit", "spare_by_pos", "spare_sub_first"):
            R.record(reg.IDEA, k, {"league": res["league"][k], "synthetic": res["synthetic"][k]})
        for k in ("spare_calibrated", "spare_calibrated_flags"):
            R.record(reg.IDEA, k, {f: cal[f][k] for f in cal})
        R.record(reg.IDEA, "frame_s_bench_note", {"one_stage": {f: {k: res[f][k] for k in ("one_stage_guarded", "one_stage_unguarded")} for f in ("league", "synthetic")}})


if __name__ == "__main__":
    main()
