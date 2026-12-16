"""The case: Ladd McConkey's served WR number for 2026 Week 15 against his peers (research; offline, stdlib).

    python3 scripts/dev/mccgap/case15.py --models <folder holding blend_WR/> [--week 15]

Reads the blend step's saved state (.cache/blend_facts_2026_<week>.pkl: this week's joined rows), the same build's
champion numbers (.cache/blend_live_2026_<week>.json) and the Base rows (.cache/matrix_rows_2026_<week>.json), and
scores every WR through blend_model's own scorer. Peers: the top 24 WR by served number with 25%+ of their team's
targets over their last 4 games. Family swaps: McConkey's row takes each peer's values for one family of inputs at
a time (dev/wrwhy/common.family); the mean move over the peers is what that family costs him against them.
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "wrwhy"), str(HERE)]
ME = "11635"


def main():
    import blend_live as BL
    import blend_model as BM
    import common as C
    import fs_live as L
    import gap as G
    import own_model as OM
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=None)
    ap.add_argument("--week", type=int, default=15)
    a = ap.parse_args()
    wk = a.week
    st = pickle.load(open(ROOT / ".cache" / f"blend_facts_2026_{wk}.pkl", "rb"))
    rows = BL._kinds_from(st["prev"], L.registry(), kinds=("this",))["this"]["WR"]
    copy = json.load(open(ROOT / ".cache" / f"blend_live_2026_{wk}.json"))["this"]
    base = {str(r.get("sleeper_id")): r for r in json.load(open(ROOT / ".cache" / f"matrix_rows_2026_{wk:02d}.json"))
            if r.get("pos") == "WR"}
    model = BM.load(BM.model_path("WR", a.models), build=None)
    stats = G.stats()
    P = {}
    for r in rows:
        sid = str(r.get("sleeper_id"))
        if sid not in copy or sid not in base or copy[sid]["m"].get("champ") is None:
            continue
        BM.derive([r], "WR")
        b = base[sid]
        champ = (copy[sid]["m"]["champ"], None)
        m, cm = model.member_numbers(r, champ, True)
        f = BL.finish(model, m, cm, {c: r.get(c) for c in BL.ROW_KEEP}, "this")
        g = [x for x in stats.get(b.get("gsis"), ()) if x[0] == 2026 and x[1] < wk]
        l4 = g[-4:]
        rk = BM.score_rank(model.members["R3m"], b) if b.get("ecr_wk_l") is not None else None
        spec = model.exp["recipes"]["this_week"]["ranked"]
        ranked = None if rk is None or m.get("L2") is None else max(
            sum(w * v for w, v in zip(spec["weights"], (m["L2"], m["M1"], rk))) + spec["shift"], 0.0)
        P[sid] = dict(name=b["name"], team=b["team"], row=r, base=b, m=m, served=f["median"], raw=f["median_raw"],
                      lean=f["lean"], champ=champ[0], sleeper=b.get("sleeper"), recent=b.get("recent"),
                      l4=(sum(x[2] for x in l4) / max(sum(x[3] for x in l4), 1)) if len(l4) == 4 else None,
                      l4_tgt=sum(x[2] for x in l4) / 4 if len(l4) == 4 else None, rank_member=rk, ranked=ranked,
                      p_play=b.get("p_play"))
    order = sorted(P, key=lambda s: -(P[s]["served"] or 0))
    top24 = set(order[:24])
    peers = [s for s in order if s in top24 and s != ME and (P[s]["l4"] or 0) >= .25]
    print(f"Export {model.exp.get('as_of')}; WR rows {len(P)}; McConkey is WR{order.index(ME) + 1} by served number\n")
    print("| Player | Last-4 share | Targets a game | Last-4 points | Snaps | Share input (Blend) | Expected targets: "
          "volume model / Blend input | Median regression | Trees | Unleaned | Lean | Base | Served | With the rank "
          "member (Fri-Mon) | Sleeper | Served - last 4 | Sleeper - served |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    f1 = lambda v, d=1: "n/a" if v is None else f"{v:.{d}f}"
    for s in [ME] + peers:
        p, b = P[s], P[s]["base"]
        print(f"| {p['name']} ({p['team']}) | {100 * p['l4']:.1f}% | {f1(p['l4_tgt'])} | {f1(p['recent'])} | "
              f"{100 * (b.get('snap4') or 0):.0f}% | {100 * (b.get('om_tsh_c') or 0):.1f}% | "
              f"{f1(b.get('exp_targets'))} / {f1(b.get('om_xtgt_cq'))} | {p['m']['L2']:.2f} | {p['m']['M1']:.2f} | "
              f"{f1(p['raw'], 2)} | {p['lean']:.2f} | {p['champ']:.2f} | **{p['served']:.1f}** | {f1(p['ranked'])} | "
              f"{f1(p['sleeper'])} | {p['served'] - (p['recent'] or 0):+.1f} | {(p['sleeper'] or 0) - p['served']:+.1f} |")
    n = len(peers)
    avg = lambda fn: sum(fn(P[s]) for s in peers) / n
    print(f"| peers' mean ({n}) | {100 * avg(lambda p: p['l4']):.1f}% | {avg(lambda p: p['l4_tgt']):.1f} | "
          f"{avg(lambda p: p['recent']):.1f} | {100 * avg(lambda p: p['base'].get('snap4') or 0):.0f}% | "
          f"{100 * avg(lambda p: p['base'].get('om_tsh_c') or 0):.1f}% | {avg(lambda p: p['base'].get('exp_targets') or 0):.1f} / "
          f"{avg(lambda p: p['base'].get('om_xtgt_cq') or 0):.1f} | {avg(lambda p: p['m']['L2']):.2f} | "
          f"{avg(lambda p: p['m']['M1']):.2f} | {avg(lambda p: p['raw']):.2f} | {avg(lambda p: p['lean']):.2f} | "
          f"{avg(lambda p: p['champ']):.2f} | **{avg(lambda p: p['served']):.1f}** | | {avg(lambda p: p['sleeper'] or 0):.1f} | "
          f"{avg(lambda p: p['served'] - p['recent']):+.1f} | {avg(lambda p: (p['sleeper'] or 0) - p['served']):+.1f} |")

    # the Base model's inputs: beta x z for McConkey and the peers' mean
    ch = model.members["champ"]
    names, beta = ch["names"], ch["beta"]
    off = len(beta) - len(names)
    con = {}
    for s in [ME] + peers:
        b = P[s]["base"]
        con[s] = {nm: beta[i + off] * (OM.value(b, nm) - ch["mu"][i]) / ch["sd"][i] for i, nm in enumerate(names)}
    print("\n**The Base model's inputs** (points against an average WR row; before its calibration and QB layer)\n")
    print("| Input | McConkey's value | McConkey | Peers' mean | McConkey - peers |\n|---|---|---|---|---|")
    d = {nm: con[ME][nm] - sum(con[s][nm] for s in peers) / n for nm in names}
    keep = sorted(names, key=lambda nm: -abs(con[ME][nm]))[:10]
    keep += [nm for nm in sorted(names, key=lambda nm: -abs(d[nm]))[:8] if nm not in keep]
    for nm in keep:
        v = OM.value(P[ME]["base"], nm)
        print(f"| {nm} | {v:.3g} | {con[ME][nm]:+.2f} | {sum(con[s][nm] for s in peers) / n:+.2f} | {d[nm]:+.2f} |")
    print(f"| sum of every input | | {sum(con[ME].values()):+.2f} | "
          f"{sum(sum(con[s].values()) for s in peers) / n:+.2f} | {sum(d.values()):+.2f} |")

    # family swaps against each peer
    cols = sorted(set(model.store_cols) | {f for c in (BM.DERIVED_X.get("WR") or {})
                                            for f in BM.derived_fields("WR", c)})
    fams = sorted({C.family(c) for c in cols})
    me = P[ME]
    champ = (me["champ"], None)
    mv = {f: {"L2": [], "M1": []} for f in fams}
    for s in peers:
        for f in fams:
            r = dict(me["row"])
            for c in cols:
                if C.family(c) == f:
                    r[c] = P[s]["row"].get(c)
            BM.derive([r], "WR")
            m, _ = model.member_numbers(r, champ, True)
            for k in ("L2", "M1"):
                mv[f][k].append(m[k] - me["m"][k])
    print("\n**Family swaps**: McConkey's number when he takes a peer's values for one family (mean over the "
          f"{n} peers; + = the family costs him against them)\n")
    print("| Input family | Median regression | Trees | Blend (mean of the two) |\n|---|---|---|---|")
    tot = [0.0, 0.0]
    for f in sorted(fams, key=lambda f: -abs(sum(mv[f]["L2"]) + sum(mv[f]["M1"]))):
        a_, b_ = sum(mv[f]["L2"]) / n, sum(mv[f]["M1"]) / n
        tot[0] += a_
        tot[1] += b_
        print(f"| {f} | {a_:+.2f} | {b_:+.2f} | {(a_ + b_) / 2:+.2f} |")
    print(f"| sum of the swaps | {tot[0]:+.2f} | {tot[1]:+.2f} | {(tot[0] + tot[1]) / 2:+.2f} |")
    print(f"| peers' mean - McConkey | {avg(lambda p: p['m']['L2']) - me['m']['L2']:+.2f} | "
          f"{avg(lambda p: p['m']['M1']) - me['m']['M1']:+.2f} | "
          f"{avg(lambda p: (p['m']['L2'] + p['m']['M1']) / 2) - (me['m']['L2'] + me['m']['M1']) / 2:+.2f} |")
    # the usage columns the swaps moved most, for the usage families
    L2 = model.members["L2"]
    x_of = lambda r: dict(zip(model.store_cols, BM._f32([BM.derived_value(r, "WR", c) if c in (BM.DERIVED_X.get("WR") or {})
                                                        else BM._num(r.get(c)) for c in model.store_cols])))
    xm = x_of(me["row"])
    xp = [x_of(P[s]["row"]) for s in peers]
    out = []
    for c, fill, mu, sd, be in L2["cols"]:
        z = lambda v: max(-L2["clip"], min(L2["clip"], ((fill if v is None else v) - mu) / sd))
        cm = be * z(xm.get(c))
        cp = sum(be * z(x.get(c)) for x in xp) / n
        pv = [x.get(c) for x in xp if x.get(c) is not None]
        out.append((cp - cm, c, xm.get(c), sum(pv) / len(pv) if pv else None, cm, cp))
    print("\n**Median regression, largest single inputs against the peers** (+ = costs him)\n")
    print("| Column | family | McConkey | Peers' mean | His points | Peers' points | Peers - him |\n|---|---|---|---|---|---|---|")
    fv = lambda v: "null" if v is None else f"{v:.3g}"
    for dd, c, a_, b_, cm, cp in sorted(out, key=lambda t: -abs(t[0]))[:22]:
        print(f"| {c} | {C.family(c)} | {fv(a_)} | {fv(b_)} | {cm:+.2f} | {cp:+.2f} | {dd:+.2f} |")


if __name__ == "__main__":
    main()
