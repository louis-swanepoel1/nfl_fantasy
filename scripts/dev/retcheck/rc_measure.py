"""Return lean, independent full check: the measurement on rebuilt rows (offline; numpy).
reports/return_lean_full_check.md, sections 1, 2, 4.

    RC_ROOT=<private tree> RC_MAT=<rebuilt mat> RC_WF=<blend-train wf> LEDGER_DIR=<ledger copy> \
        python scripts/dev/retcheck/rc_measure.py WR [--json OUT]

Off = the served number today (line lean, QB-change lean); on = the same with the return lean. Both are recomputed
here in numpy (rc_common.Rows.served) and must equal the live functions' numbers (live_served) on every row. Every
comparison is paired on identical graded rows of 2021-26, SE by team-game, seasons at equal weight; the control (off
against off) must be exactly 0, and so must every row the lean does not move.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rc_common as RC  # noqa: E402

T = RC.T
cmp, fmt = RC.cmp, RC.fmt


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    print()


def season_view(R, k, a, b):
    import own_views as OV
    M = R.M
    items = [{"key": str(M.pid[i]), "season": int(M.season[i]), "week": int(M.week[i]), "actual": float(M.y[i]),
              "a": float(a[i]), "b": float(b[i])} for i in np.where(k)[0]]
    return OV.player_season_view(items, "a", "b")


def later_weeks(R, out):
    """Section 4: the number known at an origin week w0, held, graded on the same player's later games (h weeks on,
    same team). Base: the rank-free unleaned Blend number at w0 (the recipe next and later weeks use). Candidate: it
    leaned toward the champion's w0 number by weight x clip(om_ret / 2.67), the return lean alone."""
    M = R.M
    idx = {(int(s), int(w), str(p)): i for i, (s, w, p) in enumerate(zip(M.season, M.week, M.pid))}
    base, champ = R.later, R.champ
    ok = np.isin(M.season, T) & ~np.isnan(base) & ~np.isnan(champ)
    rows = []
    res = {}
    for h in (1, 2, 3, 4, 5):
        oi, ti = [], []
        for i in np.where(ok)[0]:
            j = idx.get((int(M.season[i]), int(M.week[i]) + h, str(M.pid[i])))
            if j is not None and M.graded[j] and M.team[j] == M.team[i]:
                oi.append(i)
                ti.append(j)
        res[h] = (np.array(oi), np.array(ti))
    res[0] = (np.where(ok & M.graded)[0], np.where(ok & M.graded)[0])
    for label, hs in (("h = 0 (this week, the same method: a reference)", (0,)), ("h = 1 (next week)", (1,)), ("h = 2", (2,)), ("h = 3", (3,)), ("h = 4", (4,)), ("h = 5", (5,)),
                      ("h = 2-5 (later weeks)", (2, 3, 4, 5))):
        oi = np.concatenate([res[h][0] for h in hs])
        ti = np.concatenate([res[h][1] for h in hs])
        y, se, cl = M.y[ti], M.season[ti], M.cluster[ti]
        ret = R.om_ret[oi] >= 1.0
        line = [label, len(oi), int(ret.sum())]
        for wt in (0.25, 0.5, 0.75):
            w = R.w_ret(wt)[oi]
            cand = RC.Rows.lean(base[oi], champ[oi], w)
            ea, eb = np.abs(base[oi] - y), np.abs(cand - y)
            c = RC.paired(ea, eb, se, cl)
            cr = RC.paired(ea[ret], eb[ret], se[ret], cl[ret])
            s26 = c["seasons"].get(2026, {})
            line += [fmt(c), f"{c['won_or_tied']}/{len(c['seasons'])}", f"{100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f})",
                     fmt(cr)]
            out.setdefault("later", {})[f"{label}|{wt}"] = {"pct": c["pct"], "z": c["z"], "wt": c["won_or_tied"],
                                                            "s26": [s26.get("pct"), s26.get("z")],
                                                            "ret": [cr.get("pct"), cr.get("z"), cr.get("n")]}
        # control and share over the number on 40+ yard returners
        c0 = RC.paired(np.abs(base[oi] - y), np.abs(base[oi] - y), se, cl)
        assert c0["gain"] == 0
        big = R.om_ret[oi] >= RC.RET_FULL
        half = RC.Rows.lean(base[oi], champ[oi], R.w_ret(0.5)[oi])
        line += [f"{100 * np.mean(y[big] > base[oi][big]):.1f}% -> {100 * np.mean(y[big] > half[big]):.1f}% (n {int(big.sum())})"]
        rows.append(line)
    # next week as it is served: the line lean on next week's own implied total (the target row's), then the return
    # lean on top (max), both toward the champion's origin-week number
    oi, ti = res[1]
    wl = R.w_line()[ti]
    y, se, cl = M.y[ti], M.season[ti], M.cluster[ti]
    b0 = np.where(wl > 0, RC.Rows.lean(base[oi], champ[oi], wl), base[oi])
    line = ["h = 1 with next week's line lean under both sides", len(oi), int((R.om_ret[oi] >= 1).sum())]
    for wt in (0.25, 0.5, 0.75):
        w = np.maximum(wl, R.w_ret(wt)[oi])
        cand = np.where(w > 0, RC.Rows.lean(base[oi], champ[oi], w), base[oi])
        ea, eb = np.abs(b0 - y), np.abs(cand - y)
        c = RC.paired(ea, eb, se, cl)
        ret = R.om_ret[oi] >= 1.0
        cr = RC.paired(ea[ret], eb[ret], se[ret], cl[ret])
        s26 = c["seasons"].get(2026, {})
        line += [fmt(c), f"{c['won_or_tied']}/{len(c['seasons'])}", f"{100 * s26.get('pct', 0):+.2f}% (z {s26.get('z') or 0:+.1f})", fmt(cr)]
        out["later"][f"h1_line|{wt}"] = {"pct": c["pct"], "z": c["z"], "wt": c["won_or_tied"], "s26": [s26.get("pct"), s26.get("z")],
                                         "ret": [cr.get("pct"), cr.get("z"), cr.get("n")]}
    rows.append(line + [""])
    table(["Horizon", "Rows", "Returners (om_ret 1+)", "w 0.25: pooled", "W/T", "2026", "returners",
           "w 0.5: pooled", "W/T", "2026", "returners", "w 0.75: pooled", "W/T", "2026", "returners",
           "40+ yd returners over the number: unleaned -> w 0.5"], rows)


def main(pos):
    R = RC.Rows(pos)
    M, k = R.M, R.k
    out = {"pos": pos, "rows": int(k.sum())}
    off, w0 = R.served(False)
    on, w1 = R.served(True)
    loff, lw0 = R.live_served(False)
    lon, lw1 = R.live_served(True)
    d_off, d_on = float(np.nanmax(np.abs(off[k] - loff[k]))), float(np.nanmax(np.abs(on[k] - lon[k])))
    assert d_off < 1e-9 and d_on < 1e-9, (d_off, d_on)
    assert np.allclose(w0[k], lw0[k]) and np.allclose(w1[k], lw1[k])
    moved = k & (w1 > w0)
    wk13 = k & (M.season == 2026) & (M.week == 13)
    print(f"## {pos}: rows {int(k.sum())} (2026: {int((k & (M.season == 2026)).sum())}, weeks "
          f"{int(M.week[k & (M.season == 2026)].min())}-{int(M.week[k & (M.season == 2026)].max())}; week 13: {int(wk13.sum())}); "
          f"rows with a fresh rank served {int((k & R.has).sum())}; my lean = the live functions' (max diff off "
          f"{d_off:.1e}, on {d_on:.1e}); rows the return lean moves {int(moved.sum())}\n")
    out.update(moved=int(moved.sum()), live_diff=[d_off, d_on], rank_rows=int((k & R.has).sum()))

    # cross-check of the scorer: the shared score.compare against the one written here
    import score as SC
    a, b = SC.compare(M, off, on, k), cmp(R, off, on, k)
    assert abs(a["gain"] - b["gain"]) < 1e-12 and abs(a["se"] - b["se"]) < 1e-12, (a["gain"], b["gain"], a["se"], b["se"])

    # ---------------------------------------------------------------- 1. headline
    ret20 = (np.nan_to_num(R.col("p_kickoff_return_yards_s")) + np.nan_to_num(R.col("p_punt_return_yards_s"))) >= 20
    st = R.top_n(off, RC.STARTERS[pos]) | R.top_n(on, RC.STARTERS[pos])
    t12 = R.top_n(off, 12) | R.top_n(on, 12)
    t24 = R.top_n(off, 24) | R.top_n(on, 24)
    ctl = cmp(R, off, off, k)
    assert ctl["gain"] == 0 and ctl["mae_a"] == ctl["mae_b"]
    still = cmp(R, off, on, k & ~moved)
    assert still["gain"] == 0, "a row the lean does not move changed"
    full = cmp(R, off, on, k)
    tg = cmp(R, off, on, k & ret20)
    tgs = cmp(R, off, on, k & ret20 & st)
    mv = cmp(R, off, on, moved)
    two, sound = RC.verdicts(full, tg, (mv, tgs))
    s26 = full["seasons"][2026]
    print("### 1. The lean on rebuilt rows\n")
    table(["Comparison", "Rows", "MAE off -> on", "Pooled", "W/T", "2021 .. 2026 %", "2026", "2-SE path", "Sound path"],
          [["control (off vs off)", ctl["n"], f"{ctl['mae_a']:.4f} -> {ctl['mae_b']:.4f}", "0.00% exactly", "6/6", seasons0(), "0", "-", "-"],
           ["rows the lean does not move", still["n"], "", "0.00% exactly", "", "", "", "", ""],
           ["**return lean on vs off**", full["n"], f"{full['mae_a']:.4f} -> {full['mae_b']:.4f}", fmt(full),
            f"{full['won_or_tied']}/6", RC.seasons(full), f"{100 * s26['pct']:+.2f}% (z {s26['z']:+.1f})",
            "pass" if two else f"fail ({100 * full['pct']:.2f}% < 0.5%)" if full["pct"] < 0.005 else "fail",
            "pass" if sound else "fail"]])
    print("Per season (gain %, z, rows): " + "; ".join(
        f"{s} {100 * d['pct']:+.2f}% (z {d['z']:+.1f}, n {d['n']})" for s, d in full["seasons"].items()) + "\n")
    out["headline"] = {"pct": full["pct"], "z": full["z"], "wt": full["won_or_tied"], "mae": [full["mae_a"], full["mae_b"]],
                       "seasons": {s: [d["pct"], d["z"], d["n"]] for s, d in full["seasons"].items()},
                       "two_se": two, "sound": sound}

    # ---------------------------------------------------------------- targeted rows
    big = R.om_ret >= RC.RET_FULL
    tr = [["rows the lean moves (weight rises)", moved], ["returners: 20+ return yards a game this season (store)", k & ret20],
          ["returners who start (served top 24)", k & ret20 & st], ["om_ret 1+", k & (R.om_ret >= 1)],
          ["om_ret 2.67+ (40+ yards a game)", k & big], ["served top 12", t12], ["served top 24", t24],
          ["outside the top 24", k & ~t24]]
    rows = []
    for name, m in tr:
        c = cmp(R, off, on, m)
        c26 = cmp(R, off, on, m & (M.season == 2026))
        rows.append([name, c.get("n", 0), fmt(c), f"{c.get('won_or_tied', 0)}/{len(c.get('seasons', {}))}", RC.seasons(c) if c.get("n") else "",
                     fmt(c26, n=True)])
        out.setdefault("targeted", {})[name] = [c.get("pct"), c.get("z"), c.get("n"), c26.get("pct"), c26.get("z"), c26.get("n")]
    table(["Targeted rows", "Rows", "Gain (z)", "W/T", "2021 .. 2026 %", "2026 alone"], rows)

    # ---------------------------------------------------------------- events and the player-season view
    ev, missing = R.events()
    rows = []
    for e, m in ev.items():
        c = cmp(R, off, on, k & m)
        cm = cmp(R, off, on, moved & m)
        rows.append([e, int((k & m).sum()), fmt(c), int((moved & m).sum()), fmt(cm)])
        out.setdefault("events", {})[e] = [c.get("pct"), c.get("z"), c.get("n"), cm.get("pct"), cm.get("z"), cm.get("n")]
    print(f"Event subsets (own_views.events on the row's fields{'; fields not in the matrix: ' + ', '.join(missing) if missing else ''}):\n")
    table(["Event", "Rows", "Gain (z)", "Of them moved", "Gain on the moved (z)"], rows)
    v = season_view(R, k, off, on)
    rows = []
    for side in ("over", "under"):
        s = v[side]
        rows.append([f"{side}-performers (decile)", s["a"]["n"], s["a"]["late_resid"], s["b"]["late_resid"],
                     s["a"]["late_abs"], s["b"]["late_abs"], f"{s['late_gain']:+.3f} (z {s['late_z'] or 0:+.1f})",
                     f"{s['a']['halves_median']} / {s['b']['halves_median']}", f"{s['a']['never_halves']} / {s['b']['never_halves']}"])
    print(f"Player-season view (own_views.player_season_view; {v['player_seasons']} player-seasons of 8+ games):\n")
    table(["Side", "Player-seasons", "Late residual: off", "on", "Late abs residual: off", "on", "Late gain (z)",
           "Games to halve: off / on", "Never halves: off / on"], rows)
    out["player_seasons"] = {s: {"late_gain": v[s]["late_gain"], "late_z": v[s]["late_z"]} for s in ("over", "under")}

    # ---------------------------------------------------------------- 2026 by week
    rows = []
    for w in sorted(set(M.week[k & (M.season == 2026)].tolist())):
        m = k & (M.season == 2026) & (M.week == w)
        ea, eb = np.abs(off[m] - M.y[m]), np.abs(on[m] - M.y[m])
        g, se = RC.cluster_se(ea - eb, M.cluster[m])
        rows.append([w, int(m.sum()), int((m & moved).sum()), f"{ea.mean():.3f}", f"{eb.mean():.3f}",
                     f"{100 * g / ea.mean():+.2f}%", f"{(g / se) if se else 0:+.1f}"])
    print("2026 week by week:\n")
    table(["Week", "Rows", "Moved", "MAE off", "MAE on", "Gain", "z"], rows)
    out["weeks_2026"] = rows

    # ---------------------------------------------------------------- calibration by return history
    rows = []
    for name, lo, hi in (("om_ret 0", -1, 1e-12), ("0 to 1", 1e-12, 1.0), ("1 to 2.67", 1.0, RC.RET_FULL), ("2.67+", RC.RET_FULL, 1e9)):
        m = k & (np.nan_to_num(R.om_ret) >= lo) & (np.nan_to_num(R.om_ret) < hi)
        if not m.any():
            continue
        c = cmp(R, off, on, m)
        rows.append([name, int(m.sum()), int((m & moved).sum()), f"{100 * np.mean(M.y[m] > R.later[m]):.1f}%",
                     f"{100 * np.mean(M.y[m] > R.raw[m]):.1f}%",
                     f"{100 * np.mean(M.y[m] > off[m]):.1f}%", f"{100 * np.mean(M.y[m] > on[m]):.1f}%",
                     f"{100 * np.mean(M.y[m] > R.champ[m]):.1f}%", f"{np.median(M.y[m] - off[m]):+.2f}",
                     f"{np.median(M.y[m] - on[m]):+.2f}", f"{np.mean(on[m] - off[m]):+.3f}", fmt(c)])
    print("Calibration by return history (om_ret = the champion's return points a game before the row):\n")
    table(["Bucket", "Rows", "Moved", "Over the rank-free unleaned number", "Over the unleaned number (rank member where fresh)", "Over off", "Over on", "Over the champion",
           "Median miss off", "on", "Mean change", "Gain (z)"], rows)
    d = (on - off)[k]
    print(f"Change in the served number: mean {d.mean():+.3f}; rows moved over 0.5 points {int((np.abs(d) > 0.5).sum())}, "
          f"over 1 point {int((np.abs(d) > 1).sum())}; largest {d.max():+.2f} / {d.min():+.2f}.\n")
    out["moved_rows"] = [int((np.abs(d) > 0.5).sum()), int((np.abs(d) > 1).sum()), float(d.max()), float(d.min())]

    # ---------------------------------------------------------------- 2. interaction with the other leans and the rank member
    print("### 2. Interaction with the other leans and the rank member\n")
    wl, qb, wr = R.w_line(), R.qb_change() if pos in ("WR", "TE") else np.zeros(M.n, bool), R.w_ret()
    has_ret = k & (wr > 0)
    rows = [["rows with a return history (om_ret > 0)", int(has_ret.sum()), ""],
            ["... already at the full weight on a QB change (not moved)", int((has_ret & qb).sum()), ""],
            ["... line lean at or above the return weight (not moved)", int((has_ret & ~qb & (wl >= wr)).sum()), ""],
            ["... moved: no other lean (weight 0 -> return weight)", int((moved & (w0 == 0)).sum()), fmt(cmp(R, off, on, moved & (w0 == 0)))],
            ["... moved: on top of a smaller line lean", int((moved & (w0 > 0)).sum()), fmt(cmp(R, off, on, moved & (w0 > 0)))]]
    table(["Where the three leans meet (the served weight is the largest of them)", "Rows", "Gain (z)"], rows)
    assert int((has_ret & qb).sum()) + int((has_ret & ~qb & (wl >= wr)).sum()) + int(moved.sum()) == int(has_ret.sum())

    # the rank member: on rows with a fresh rank served and without; and against the rank-free recipe everywhere
    e4 = R.later
    off_e4, _ = R.served(False, raw=e4)
    on_e4, _ = R.served(True, raw=e4)
    rows = []
    for name, m in (("every row", k), ("fresh rank served", k & R.has), ("no fresh rank (rank-free recipe)", k & ~R.has),
                    ("2026", k & (M.season == 2026)), ("2026, fresh rank served", k & R.has & (M.season == 2026)),
                    ("2025-26 (the rank member's seasons), fresh rank", k & R.has & (M.season >= 2025)),
                    ("served top 24 (starters)", t24), ("served top 12", t12),
                    ("2026 starters (top 24)", t24 & (M.season == 2026)), ("2026 top 12", t12 & (M.season == 2026)),
                    ("2026 starters with a fresh rank", t24 & R.has & (M.season == 2026)),
                    ("2026 top 12 with a fresh rank", t12 & R.has & (M.season == 2026))):
        c = cmp(R, off, on, m)
        ce = cmp(R, off_e4, on_e4, m & ~np.isnan(e4))
        rk0 = cmp(R, off_e4, off, m & ~np.isnan(e4))
        rk1 = cmp(R, on_e4, on, m & ~np.isnan(e4))
        rows.append([name, c.get("n", 0), int((m & moved).sum()), fmt(c), fmt(ce), fmt(rk0), fmt(rk1)])
        out.setdefault("interaction", {})[name] = {"lean_with_rank": [c.get("pct"), c.get("z"), c.get("n")],
                                                   "lean_rank_free": [ce.get("pct"), ce.get("z")],
                                                   "rank_off": [rk0.get("pct"), rk0.get("z")], "rank_on": [rk1.get("pct"), rk1.get("z")]}
    table(["Rows", "n", "Moved", "Return lean, rank member served (today's WR number)", "Return lean, rank-free recipe everywhere",
           "Rank member's gain, lean off", "Rank member's gain, lean on"], rows)

    # other ways of joining the leans, and the weight's neighbourhood (robustness only: nothing here is a proposal)
    rows = []
    for name, cand in (("as wired: max(line, QB change, return)", on),
                       ("return lean alone (no line or QB lean) vs no lean at all", None),
                       ("added: min(0.5, other + return)", np.where(np.minimum(0.5, w0 + wr) > 0, RC.Rows.lean(R.raw, R.champ, np.minimum(0.5, w0 + wr)), R.raw)),
                       ("added, uncapped up to 1", np.where(np.minimum(1.0, w0 + wr) > 0, RC.Rows.lean(R.raw, R.champ, np.minimum(1.0, w0 + wr)), R.raw))):
        if cand is None:
            c = cmp(R, R.raw, RC.Rows.lean(R.raw, R.champ, wr), k)
            ct = cmp(R, R.raw, RC.Rows.lean(R.raw, R.champ, wr), k & ret20)
        else:
            c, ct = cmp(R, off, cand, k), cmp(R, off, cand, k & ret20)
        s2 = c["seasons"][2026]
        rows.append([name, fmt(c), f"{c['won_or_tied']}/6", f"{100 * s2['pct']:+.2f}% (z {s2['z']:+.1f})", fmt(ct)])
    for wt in (0.25, 0.75, 1.0):
        cand, _ = R.served(True, weight=wt)
        c, ct = cmp(R, off, cand, k), cmp(R, off, cand, k & ret20)
        s2 = c["seasons"][2026]
        rows.append([f"weight {wt} (wired 0.5), full at 40 yards", fmt(c), f"{c['won_or_tied']}/6", f"{100 * s2['pct']:+.2f}% (z {s2['z']:+.1f})", fmt(ct)])
    for yd in (20, 60):
        cand, _ = R.served(True, full=yd / 15.0)
        c, ct = cmp(R, off, cand, k), cmp(R, off, cand, k & ret20)
        s2 = c["seasons"][2026]
        rows.append([f"weight 0.5, full at {yd} yards (wired 40)", fmt(c), f"{c['won_or_tied']}/6", f"{100 * s2['pct']:+.2f}% (z {s2['z']:+.1f})", fmt(ct)])
    table(["Form", "Pooled", "W/T", "2026", "Returners (20+ yd)"], rows)
    out["forms"] = rows

    # ---------------------------------------------------------------- 4. later weeks
    print("### 4. Next week and later weeks (a separate question; not wired)\n")
    later_weeks(R, out)

    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1, default=float))


def seasons0():
    return " ".join("0" for _ in T)


if __name__ == "__main__":
    main(sys.argv[1])
