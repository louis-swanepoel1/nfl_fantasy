"""Research 1 Dec 2026: do players keep ramping up after an absence? (owner, on Etienne). Offline; numpy.
Writes reports/research_return_ramp.json.

    python scripts/research_return_ramp.py [--only describe test]

Owner, 1 Dec: "Etienne was out, and workload has been increasing since he's been back... he will
continue improving into full fitness. That might be something the model is missing."

own_model marks only the first game back (om_back, nw_r_inj): from the second game on, a returner is
an ordinary row, and his post-return games (often a lighter workload) drive his recent-form and trend
inputs (snap step, Kalman opportunities). Two questions, 2020-26, RB/WR/TE:

  describe  return episodes (an absence of 1+ team games inside a season, then games back): his snap
            share and his share (RB: of RB carries; WR/TE: of team targets) in return games 1-5 against
            his level in the 4 games before the absence; and own_model's walk-forward error (actual -
            projection) in those games against every other row (is he under-rated while he ramps?).
  test      a "return ramp" input for return games 2-5 (games 1 is om_back's): the pre-absence share
            gap (pre-absence level - level since return), for snaps and share, and divided by the
            games since return; walked rolling origin 2021-26 against own_model as is, on identical
            rows, own_model.adopt_verdict with the targeted rows (the return games 2-5).
Point-in-time: only games strictly before the row's week.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import protocol as P  # noqa: E402
import research_matchup as RM  # noqa: E402
import research_news as RN  # noqa: E402
from sources import ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_return_ramp.json"
log = RM.log
SKILL = ("RB", "WR", "TE")
PRE_N = 4          # games before the absence that set his level
MAX_SINCE = 4      # return games 2..5: 1..4 games played since he came back
SOUND = ("a player back from an absence is often eased in (snap counts, pitch counts) and returns to his "
         "pre-absence role over a few games; the trend inputs read that ramp as a decline")


def _share(hist, team, s, w, gm, pos):
    tw = hist.team_week.get((team, s, w), {})
    if pos == "RB":
        return gm["car"] / tw["rb_car"] if tw.get("rb_car") else None
    return gm["tgt"] / tw["tgt"] if tw.get("tgt") else None


def episode(hist, g, s, w, team, pos):
    """For a row (g, s, w): None, or {since, missed, pre_snap, pre_sh, ret_snap, ret_sh, ret_snaps, ret_shs}
    when he came back from an absence of 1+ team games this season and has played `since` games since
    (0 = this is his first game back). Only games before w."""
    if not g:
        return None
    tg = [x for x in hist.team_games.get((team, s), []) if x < w]
    played = {k[1]: gm for k, gm in hist.before(g, s, w) if k[0] == s and gm["team"] == team}
    if not tg or not played:
        return None
    i = len(tg) - 1
    since = 0
    while i >= 0 and tg[i] in played:
        since += 1
        i -= 1
    missed = 0
    while i >= 0 and tg[i] not in played:
        missed += 1
        i -= 1
    if missed == 0 or i < 0 or since > MAX_SINCE:
        return None   # no absence, or the absence was before his first game this season, or long ago
    pre_wk = [x for x in tg[:i + 1] if x in played][-PRE_N:]
    ret_wk = tg[len(tg) - since:] if since else []
    ex = hist.extra

    def lv(wks):
        sn = [ex.get((g, s, x), {}).get("snap") for x in wks]
        sn = [x for x in sn if x is not None]
        sh = [_share(hist, team, s, x, played[x], pos) for x in wks]
        sh = [x for x in sh if x is not None]
        return sn, sh
    psn, psh = lv(pre_wk)
    rsn, rsh = lv(ret_wk)
    if not psh:
        return None
    return {"since": since, "missed": missed, "pre_snap": statistics.mean(psn) if psn else None,
            "pre_sh": statistics.mean(psh), "ret_snap": statistics.mean(rsn) if rsn else None,
            "ret_sh": statistics.mean(rsh) if rsh else None, "ret_snaps": rsn, "ret_shs": rsh,
            "pre_pts": statistics.mean(played[x]["pts"] for x in pre_wk)}


def columns(ctx):
    D, hist = ctx.D, ctx.hist
    n = D.n
    out = {k: np.zeros(n) for k in ("rr_on", "rr_since", "rr_gsnap", "rr_gsh", "rr_gsnap_d", "rr_gsh_d",
                                    "rr_gpts", "rr_back1")}
    eps = [None] * n
    for i, r in enumerate(D.rows):
        if r["pos"] not in SKILL:
            continue
        e = episode(hist, ctx.lab.key[i], int(r["season"]), int(r["week"]), r["team"], r["pos"])
        eps[i] = e
        if not e:
            continue
        if e["since"] == 0:
            out["rr_back1"][i] = 1.0
            continue
        out["rr_on"][i] = 1.0
        out["rr_since"][i] = e["since"]
        if e["pre_snap"] is not None and e["ret_snap"] is not None:
            out["rr_gsnap"][i] = e["pre_snap"] - e["ret_snap"]
            out["rr_gsnap_d"][i] = out["rr_gsnap"][i] / e["since"]
        if e["ret_sh"] is not None:
            out["rr_gsh"][i] = e["pre_sh"] - e["ret_sh"]
            out["rr_gsh_d"][i] = out["rr_gsh"][i] / e["since"]
        # the points gap: pre-absence points a game minus his recent form (om_l2 stands in)
        out["rr_gpts"][i] = e["pre_pts"] - OM._num(r.get("om_l2") or 0.0)
    return out, eps


def describe(ctx, eps):
    """Usage in return games 1-5 against the pre-absence level, and own_model's error there."""
    D, a = ctx.D, ctx.a
    res = {}
    for pos in SKILL:
        by = defaultdict(lambda: {"snap": [], "sh": [], "err": [], "n_err": 0})
        for i, e in enumerate(eps):
            if not e or D.pos[i] != pos or e["missed"] < 1:
                continue
            k = e["since"] + 1      # this row is return game k
            # his usage IN this game (ex post, describing the ramp): snap and share
            g, s, w, team = ctx.lab.key[i], int(D.season[i]), int(D.week[i]), D.rows[i]["team"]
            gm = next((x for kk, x in ctx.hist.before(g, s, w + 1) if kk == (s, w)), None)
            if gm is not None and gm["team"] == team:
                sn = ctx.hist.extra.get((g, s, w), {}).get("snap")
                sh = _share(ctx.hist, team, s, w, gm, pos)
                if sn is not None and e["pre_snap"]:
                    by[k]["snap"].append(sn / e["pre_snap"])
                if sh is not None and e["pre_sh"]:
                    by[k]["sh"].append(sh / e["pre_sh"])
            if ctx.scored[i] and not np.isnan(a[i]):
                by[k]["err"].append(float(D.actual[i] - a[i]))
        allm = ctx.scored & (D.pos == pos) & ~np.isnan(a)
        bias_all = float(np.mean(D.actual[allm] - a[allm]))
        res[pos] = {"bias_all_rows": round(bias_all, 2), "by_return_game": {}}
        for k in sorted(by):
            b = by[k]
            res[pos]["by_return_game"][k] = {
                "n": len(b["err"]),
                "snap_vs_pre_median": round(statistics.median(b["snap"]), 3) if b["snap"] else None,
                "share_vs_pre_median": round(statistics.median(b["sh"]), 3) if b["sh"] else None,
                "snap_vs_pre_mean": round(statistics.mean(b["snap"]), 3) if b["snap"] else None,
                "share_vs_pre_mean": round(statistics.mean(b["sh"]), 3) if b["sh"] else None,
                "err_mean": round(statistics.mean(b["err"]), 2) if b["err"] else None,
                "err_se": round(statistics.pstdev(b["err"]) / len(b["err"]) ** 0.5, 2) if len(b["err"]) > 1 else None,
                "err_median": round(statistics.median(b["err"]), 2) if b["err"] else None,
            }
        log(pos, json.dumps(res[pos]))
    return res


def test(ctx, cols):
    D = ctx.D
    ov = {**ctx.cols_news, **cols}
    target = cols["rr_on"] == 1
    sets = {
        "ramp: share gap": ["rr_gsh"],
        "ramp: snap gap": ["rr_gsnap"],
        "ramp: share + snap gap": ["rr_gsh", "rr_gsnap"],
        "ramp: gaps / games since": ["rr_gsh_d", "rr_gsnap_d"],
        "ramp: gaps + / games since": ["rr_gsh", "rr_gsnap", "rr_gsh_d", "rr_gsnap_d"],
        "ramp: points gap": ["rr_gpts"],
        "ramp: flag + games since": ["rr_on", "rr_since"],
    }
    out = {}
    control = ctx.walk(RM.add_fn({}), SKILL, override=ov)
    same = np.allclose(np.nan_to_num(control), np.nan_to_num(ctx.a))
    log(f"control walk equals own_model as is: {same}")
    ctx.a = control   # identical rows and columns: the variants differ only by their inputs
    c = ctx.judge("control", control.copy(), SKILL, store=False, quiet=True)
    assert all(not (d["pooled"]["pct"] or 0) and not (d["pooled"]["z"] or 0) for d in c["positions"].values()), \
        "control must be 0 +- 0"
    out["control"] = "0 +- 0"
    for name, names in sets.items():
        pred = ctx.walk(RM.add_fn({p: names for p in SKILL}), SKILL, override=ov)
        res = ctx.judge(name, pred, SKILL, sound=SOUND, target=target)
        # the targeted rows' error by position (what it does where it acts)
        sub = {}
        for p in SKILL:
            mm = ctx.scored & target & (D.pos == p)
            cc = C.compare(D, ctx.a, pred, mm)
            sub[p] = {"n": int(mm.sum()), "pct": cc.get("pct"), "z": P._z(cc)}
        out[name] = {"verdict": res, "targeted": sub}
        log("    targeted: " + "; ".join(f"{p} n {v['n']} {100 * (v['pct'] or 0):+.2f}% z {v['z']}" for p, v in sub.items()))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args()
    t = time.time()
    ctx = RN.NCtx()
    cols, eps = columns(ctx)
    log(f"return columns ({time.time() - t:.0f}s): {int(cols['rr_on'].sum())} rows in return games 2-5, "
        f"{int(cols['rr_back1'].sum())} first games back")
    res = {}
    if not a.only or "describe" in a.only:
        res["describe"] = describe(ctx, eps)
    if not a.only or "test" in a.only:
        res["test"] = test(ctx, cols)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
