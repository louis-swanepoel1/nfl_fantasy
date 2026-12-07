"""The case: why main's WR blend put Caleb Douglas over Ladd McConkey in Week 13 of 2026 (research; offline).

    .cache/venv/bin/python scripts/dev/wrwhy/case.py [--state .cache/blend_facts_2026_13.pkl]

Reads the blend step's saved state for 2026 Week 13 (the facts and this week's joined rows, saved by the build of
7 Dec 00:44 UTC; rows are point-in-time before each kickoff) and scores both players with main's exports
(data/models/blend_WR) through blend_model's own scorer, the champion number from the same build's copy
(blend_live_2026_13.json). Then:
  1. members, recipe, lean, served number;
  2. L2 (linear): each column's contribution beta * clip(z), summed by family (common.family), and the largest
     single-column differences;
  3. both members: family swaps. Douglas's row takes McConkey's values for one family at a time (and the reverse);
     the average of the two moves is that family's share of the gap (one-at-a-time, not additive by construction;
     the residual is reported).
Writes .cache/blend/wrwhy/case.json and prints markdown tables.
"""
from __future__ import annotations

import argparse
import json
import pickle

import common as C

SIDS = {"McConkey": "11635", "Douglas": "13296"}


def load_rows(state_path):
    import blend_live as BL
    import fs_live as L
    st = pickle.load(open(state_path, "rb"))
    reg = L.registry()
    rows = BL._kinds_from(st["prev"], reg, kinds=("this",))["this"]["WR"]
    return {n: dict(next(r for r in rows if str(r.get("sleeper_id")) == s)) for n, s in SIDS.items()}, st["build_id"]


def pregame_rows(path, later):
    """The pregame rows saved by the blend-lines round's live check (6 Dec 17:36 UTC, before both kickoffs; the same
    inputs the published 16:54 build had: Malik Washington on IR, Douglas's conditional share 0.27). They predate PR
    64's QB fields, which are filled from the later state (a team-level QB quality, unchanged by a WR's status) and the
    products recomputed as fsg.champ.DERIVED defines them."""
    rows = {str(r.get("sleeper_id")): r for r in pickle.load(open(path, "rb"))}
    out = {}
    for n, s in SIDS.items():
        r = dict(rows[s])
        for c in ("qb_good", "om_qvol", "om_newqb"):
            if r.get(c) is None:
                r[c] = later[n].get(c)
        g = r.get("qb_good")
        r["qbq_x_tsh"] = None if g is None or r.get("om_tsh_c") is None else g * r["om_tsh_c"]
        r["qbq_x_xtgt"] = None if g is None or r.get("om_xtgt_cq") is None else g * r["om_xtgt_cq"]
        out[n] = r
    return out


def main():
    import blend_model as BM
    import blend_live as BL
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=str(C.ROOT / ".cache" / "blend_facts_2026_13.pkl"))
    ap.add_argument("--copy", default=str(C.ROOT / ".cache" / "blend_live_2026_13.json"))
    ap.add_argument("--models", default=None, help="a folder holding blend_WR/ (default: main's data/models)")
    ap.add_argument("--tag", default="main")
    ap.add_argument("--pregame", default=str(C.ROOT / ".cache" / "blend_lines" / "live_WR.pkl"),
                    help="pregame rows (list of row dicts); '' to use the saved state's rows")
    ap.add_argument("--champ", default="9.44,6.49", help="champion medians McConkey,Douglas (pregame: ledger)")
    a = ap.parse_args()
    rows, build_id = load_rows(a.state)
    copy = json.load(open(a.copy))
    if a.pregame:
        rows, build_id = pregame_rows(a.pregame, rows), "pregame rows of 6 Dec 17:36 UTC"
    model = BM.load(BM.model_path("WR", a.models), build=None)
    for r in rows.values():
        BM.derive([r], "WR")
    champ = {n: (copy["this"][s]["m"]["champ"], None) for n, s in SIDS.items()}
    if a.pregame:
        cm, cd = (float(v) for v in a.champ.split(","))
        champ = {"McConkey": (cm, None), "Douglas": (cd, None)}
    out = {"build_id": build_id, "players": {}}

    def members(row, n):
        m, _ = model.member_numbers(row, champ[n], True)
        return m

    print(f"Rows from the saved state of {build_id}; main's WR export {model.exp.get('as_of')}\n")
    print("| Player | implied | L2 | M1 | E4+s (unleaned) | lean w | champion | served |\n|---|---|---|---|---|---|---|---|")
    for n, r in rows.items():
        m, cm = model.member_numbers(r, champ[n], True)
        x = {c: r.get(c) for c in BL.ROW_KEEP}
        f = BL.finish(model, m, cm, x, "this")
        out["players"][n] = {"members": m, "served": f["median"], "raw": f["median_raw"], "lean": f["lean"],
                             "implied": r.get(BM.LEAN_COL)}
        print(f"| {n} | {r.get(BM.LEAN_COL)} | {m['L2']:.2f} | {m['M1']:.2f} | {f['median_raw']:.2f} | "
              f"{f['lean']:.2f} | {m['champ']:.2f} | {f['median']:.2f} |")

    # L2 contributions
    L2 = model.members["L2"]
    contrib = {}
    for n, r in rows.items():
        x = dict(zip(model.store_cols, BM._f32([BM.derived_value(r, "WR", c) if c in (BM.DERIVED_X.get("WR") or {})
                                               else BM._num(r.get(c)) for c in model.store_cols])))
        d = {}
        for c, fill, mu, sd, beta in L2["cols"]:
            xv = x.get(c)
            z = ((fill if xv is None else xv) - mu) / sd
            z = max(-L2["clip"], min(L2["clip"], z))
            d[c] = (beta * z, xv, z)
        contrib[n] = d
    fam = {}
    for c in contrib["Douglas"]:
        f = C.family(c)
        fam.setdefault(f, [0.0, 0.0, 0])
        fam[f][0] += contrib["Douglas"][c][0]
        fam[f][1] += contrib["McConkey"][c][0]
        fam[f][2] += 1
    print("\n**L2 by family** (sum of beta x z; Douglas - McConkey > 0 means the family puts Douglas higher)\n")
    print("| Family | cols | Douglas | McConkey | D - M |\n|---|---|---|---|---|")
    for f, (dd, mm, k) in sorted(fam.items(), key=lambda kv: -abs(kv[1][0] - kv[1][1])):
        print(f"| {f} | {k} | {dd:+.2f} | {mm:+.2f} | {dd - mm:+.2f} |")
    diffs = sorted(contrib["Douglas"], key=lambda c: -abs(contrib["Douglas"][c][0] - contrib["McConkey"][c][0]))
    print("\n**L2, largest single-column differences**\n")
    print("| Column | family | Douglas value | McConkey value | D contrib | M contrib | D - M |\n|---|---|---|---|---|---|---|")
    for c in diffs[:30]:
        dv, mv = contrib["Douglas"][c], contrib["McConkey"][c]
        fv = lambda v: "null" if v is None else f"{v:.3g}"  # noqa: E731
        print(f"| {c} | {C.family(c)} | {fv(dv[1])} | {fv(mv[1])} | {dv[0]:+.2f} | {mv[0]:+.2f} | {dv[0] - mv[0]:+.2f} |")
    out["l2_family"] = {f: v[:2] for f, v in fam.items()}
    out["l2_cols"] = {c: [contrib["Douglas"][c][0], contrib["McConkey"][c][0]] for c in diffs[:80]}

    # family swaps (both members)
    cols = sorted(set(model.store_cols) | {f for c in (BM.DERIVED_X.get("WR") or {})
                                            for f in BM.derived_fields("WR", c)})
    fams = sorted({C.family(c) for c in cols})
    base = {n: members(rows[n], n) for n in rows}
    print("\n**Family swaps** (gap = Douglas - McConkey in each member; the move when Douglas takes McConkey's "
          "values for the family, and when McConkey takes Douglas's; share = mean of the two)\n")
    print("| Family | L2: D gets M's | M gets D's | share of L2 gap | M1: D gets M's | M gets D's | share of M1 gap | "
          "E4 share |\n|---|---|---|---|---|---|---|---|")
    gap = {k: base["Douglas"][k] - base["McConkey"][k] for k in ("L2", "M1")}
    sw = {}
    for f in fams:
        cs = [c for c in cols if C.family(c) == f]
        d2 = dict(rows["Douglas"], **{c: rows["McConkey"].get(c) for c in cs})
        m2 = dict(rows["McConkey"], **{c: rows["Douglas"].get(c) for c in cs})
        nd, nm = members(d2, "Douglas"), members(m2, "McConkey")
        res = {}
        for k in ("L2", "M1"):
            da = nd[k] - base["Douglas"][k]          # negative when the family made Douglas higher
            mb = nm[k] - base["McConkey"][k]         # positive when the family made Douglas higher
            res[k] = (da, mb, (mb - da) / 2)
        sw[f] = res
    tot = {k: sum(v[k][2] for v in sw.values()) for k in ("L2", "M1")}
    for f, res in sorted(sw.items(), key=lambda kv: -abs(kv[1]["L2"][2] + kv[1]["M1"][2])):
        e4 = (res["L2"][2] + res["M1"][2]) / 2
        if abs(res["L2"][2]) < 0.02 and abs(res["M1"][2]) < 0.02:
            continue
        print(f"| {f} | {res['L2'][0]:+.2f} | {res['L2'][1]:+.2f} | {res['L2'][2]:+.2f} | {res['M1'][0]:+.2f} | "
              f"{res['M1'][1]:+.2f} | {res['M1'][2]:+.2f} | {e4:+.2f} |")
    print(f"| gap (D - M) | | | {gap['L2']:+.2f} (sum of shares {tot['L2']:+.2f}) | | | {gap['M1']:+.2f} "
          f"(sum {tot['M1']:+.2f}) | {(gap['L2'] + gap['M1']) / 2:+.2f} |")
    out["swaps"] = sw
    # single columns inside the families that move M1 most
    top = sorted(sw, key=lambda f: -abs(sw[f]["M1"][2]))[:3]
    print("\n**M1, single-column swaps inside its largest families** (share of the M1 gap, mean of both directions)\n")
    print("| Family | Column | Douglas | McConkey | share of M1 gap |\n|---|---|---|---|---|")
    for f in top:
        one = []
        for c in [c for c in cols if C.family(c) == f]:
            if rows["Douglas"].get(c) == rows["McConkey"].get(c):
                continue
            nd = members(dict(rows["Douglas"], **{c: rows["McConkey"].get(c)}), "Douglas")["M1"] - base["Douglas"]["M1"]
            nm = members(dict(rows["McConkey"], **{c: rows["Douglas"].get(c)}), "McConkey")["M1"] - base["McConkey"]["M1"]
            one.append((c, (nm - nd) / 2))
        for c, v in sorted(one, key=lambda t: -abs(t[1]))[:6]:
            fv = lambda v: "null" if v is None else f"{v:.3g}"  # noqa: E731
            print(f"| {f} | {c} | {fv(rows['Douglas'].get(c))} | {fv(rows['McConkey'].get(c))} | {v:+.2f} |")
    out["gap"] = gap
    # the key raw inputs side by side
    keys = ["om_xtgt_cq", "om_xpts_cq", "om_xpts_imp_cq", "om_tsh_c", "om_lead", "om_g", "om_ppg", "om_ppg_prev",
            "om_shr", "om_pick", "om_yrs", "om_rookie", "qb_good", "qb_good_delta", "om_qvol", "om_newqb", "qbq_x_tsh",
            "qbq_x_xtgt", "implied", "spread", "total", "p_tgt_share_s", "p_tgt_share_l4", "p_tgt_share_c",
            "p_tgt_share_ps", "p_ep_rec_eff_c", "p_ep_rec_eff_s", "p_ep_rec_eff_ps", "p_catch_rate_c",
            "p_fantasy_points_ppr_c", "p_fantasy_points_ppr_ps", "p_fantasy_points_ppr_s", "p_fantasy_points_ppr_l4",
            "p_draft_pick", "p_age", "p_exp"]
    print("\n**Inputs**\n\n| Input | Douglas | McConkey |\n|---|---|---|")
    for k in keys:
        dv, mv = rows["Douglas"].get(k), rows["McConkey"].get(k)
        fv = lambda v: "null" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))  # noqa: E731
        print(f"| {k} | {fv(dv)} | {fv(mv)} |")
    out["inputs"] = {k: [rows["Douglas"].get(k), rows["McConkey"].get(k)] for k in keys}
    C.SCRATCH.mkdir(parents=True, exist_ok=True)
    (C.SCRATCH / f"case_{a.tag}.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
