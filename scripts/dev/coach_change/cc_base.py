"""Play-caller change in the Base model (own_model): bias after a change and rolling-origin variants (offline; numpy).
reports/research_coach_change.md.

    python scripts/dev/coach_change/cc_base.py [--skip-reset]

Row state (cc_common.Regimes.state, played games before the row's week only): a change is on when the team's last
game's offensive play caller is not the one who called its first game this season; n_post = games under him.

Inputs built here (0 on rows with no change on; a player needs 1+ post-change game and 2+ pre-change games this
season with this team, else 0), each "post minus pre" shrunk by n / (n + K), n his post-change games:
  cc_dxtgt   his share of the team's RB/WR/TE targets, post minus pre, x the team's recent targets a game
  cc_dxcar   (RB) his share of the RB carries, post minus pre, x the team's recent RB carries a game
  cc_dpts    his league points a game, post minus pre
  cc_dsnap   his offensive snap share, post minus pre
  cc_on      1 on a change row;  cc_dpass (QB): the team's dropback share of plays, post minus pre
Variants, registered before any was scored (14 Dec 2026). PRIMARY per position: RB/WR/TE `share` (cc_dxtgt, RB also
cc_dxcar; K 2); QB `qb` (cc_dpts, cc_dpass; K 2). Everything else is a reference:
  on        cc_on alone (the level shift team_state.md already called noise)
  pts       cc_dpts;   all: every input;   share K1 / K4;   share_any: a change of caller OR head coach
  share_hc  the same inputs on a head-coach change
  placebo   the same post-minus-pre inputs on every team with no change, split at the same point of its season as a
            real change (last n games against the earlier ones, n cycling 1-6 by team-season): what plain recency adds
  reset     the regime reset itself: History re-read so a player's pre-change games this season count as last
            season's (half weight, out of the last-6 usage), every om_* field rebuilt (own_model_exp.refields' way)
Targeted rows: change rows (cc_on) of the position. Control: own_model as is, must be exactly 0.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE))

import cc_common as CC  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_model_exp as X  # noqa: E402
import own_views as V  # noqa: E402
import protocol as P  # noqa: E402

POS = ("QB", "RB", "WR", "TE")
OUT = CC.WORK / "base.json"


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def cc_cols(rows, hist, ids, R, kind="opc", K=2.0, placebo=False):
    """{name: array} over rows (see the module docstring). placebo: teams with no change on, split n games back."""
    names = ("cc_on", "cc_n", "cc_dxtgt", "cc_dxcar", "cc_dpts", "cc_dsnap", "cc_dpass", "cc_first", "cc_top")
    out = {n: np.zeros(len(rows)) for n in names}
    st_memo, top_memo = {}, {}
    for i, r in enumerate(rows):
        pos, team, s, w = r.get("pos"), r.get("team"), r["season"], r["week"]
        if pos not in POS or not team:
            continue
        key = (team, s, w)
        if key not in st_memo:
            st = R.state(team, s, w, kind)
            if placebo:
                if st["c"] is not None or st["n_post"] < 4:
                    st = None
                else:
                    n = 1 + ((sum(map(ord, team)) + s) % 6)
                    wk = st["weeks_post"]
                    n = min(n, len(wk) - 2)
                    st = {"c": wk[-n], "n_post": n, "n_pre": len(wk) - n, "weeks_post": wk[-n:], "weeks_pre": wk[:-n]}
            elif st["c"] is None:
                st = None
            st_memo[key] = (st, R.first(team, s, w, kind))
        st, first = st_memo[key]
        out["cc_first"][i] = float(first)
        if st is None:
            continue
        out["cc_on"][i] = 1.0
        out["cc_n"][i] = min(st["n_post"], 6)
        post_w, pre_w = set(st["weeks_post"]), set(st["weeks_pre"])
        tw = hist.team_week

        def tsum(ws, k):
            return sum(tw.get((team, s, x), {}).get(k, 0.0) for x in ws)
        if pos == "QB":
            def pr(ws):
                db, run = tsum(ws, "db"), tsum(ws, "rb_car") + tsum(ws, "qb_car")
                return db / (db + run) if db + run else None
            a, b = pr(post_w), pr(pre_w)
            if a is not None and b is not None and st["n_pre"] >= 2:
                out["cc_dpass"][i] = (a - b) * st["n_post"] / (st["n_post"] + K)
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        if not g:
            continue
        past = [(k, gm) for k, gm in hist.before(g, s, w) if k[0] == s and gm["team"] == team]
        po = [(k, gm) for k, gm in past if k[1] in post_w]
        pe = [(k, gm) for k, gm in past if k[1] in pre_w]
        # the team's top wide receiver before the change (pre-change targets a team game), for the bias table
        if pos == "WR":
            tk = (team, s, st["c"])
            if tk not in top_memo:
                tot = defaultdict(float)
                for x in pre_w:
                    for pid in hist.team_players.get((team, s, x), ()):
                        for k2, gm in hist.games[pid]:
                            if k2 == (s, x) and gm["team"] == team and gm["pos"] == "WR":
                                tot[pid] += gm["tgt"]
                top_memo[tk] = max(sorted(tot), key=lambda q: tot[q]) if tot else None
            out["cc_top"][i] = float(top_memo[tk] == g)
        if not po or len(pe) < 2:
            continue
        sh = len(po) / (len(po) + K)

        def share(gs, a, b):
            num, den = sum(gm[a] for _, gm in gs), sum(tw.get((team, s, k[1]), {}).get(b, 0.0) for k, _ in gs)
            return num / den if den else 0.0
        rec = hist.team_recent(team, s, w)
        if pos != "QB":
            out["cc_dxtgt"][i] = sh * (share(po, "tgt", "tgt") - share(pe, "tgt", "tgt")) * rec["tgt"]
        if pos == "RB":
            out["cc_dxcar"][i] = sh * (share(po, "car", "rb_car") - share(pe, "car", "rb_car")) * rec["rb_car"]
        out["cc_dpts"][i] = sh * (_mean([gm["pts"] for _, gm in po]) - _mean([gm["pts"] for _, gm in pe]))
        sa = [hist.extra.get((g, s, k[1]), {}).get("snap") for k, _ in po]
        sb = [hist.extra.get((g, s, k[1]), {}).get("snap") for k, _ in pe]
        sa, sb = [x for x in sa if x is not None], [x for x in sb if x is not None]
        if sa and sb:
            out["cc_dsnap"][i] = sh * (_mean(sa) - _mean(sb))
    return out


class _Alias:
    """A team or player table read through the reset's keys: (x, season - 1, 100 + week) is (x, season, week).
    Iteration is the table's own, so nothing that walks it (QB starts) sees a game twice."""

    def __init__(self, d):
        self.d = d

    @staticmethod
    def _k(k):
        return (k[0], k[1] + 1, k[2] - 100) if isinstance(k, tuple) and len(k) == 3 and k[2] >= 100 else k

    def get(self, k, default=None):
        return self.d.get(self._k(k), default)

    def __getitem__(self, k):
        return self.d[self._k(k)]

    def __contains__(self, k):
        return self._k(k) in self.d

    def __iter__(self):
        return iter(self.d)

    def __len__(self):
        return len(self.d)

    def __getattr__(self, k):
        return getattr(self.d, k)


class ResetHistory:
    """A view of an own_model.History in which, on a change row, a player's pre-change games of this season with his
    current team read as last season's: key (season - 1, 100 + week). The team tables answer those keys too."""

    def __init__(self, hist, R, kind="opc"):
        self.__dict__["h"], self.__dict__["R"], self.__dict__["kind"] = hist, R, kind
        for name in ("team_week", "team_players", "team_qbs", "extra"):
            self.__dict__[name] = _Alias(getattr(hist, name))

    def __getattr__(self, k):
        return getattr(self.h, k)

    def __setattr__(self, k, v):
        setattr(self.h, k, v)

    def before(self, gsis, season, week):
        past = self.h.before(gsis, season, week)
        if not past or past[-1][0][0] != season:
            return past
        team = past[-1][1]["team"]
        st = self.R.state(team, season, week, self.kind)
        if st["c"] is None:
            return past
        pre = set(st["weeks_pre"])
        if not any(k[0] == season and k[1] not in pre and gm["team"] == team for k, gm in past):
            return past        # no game under the new caller yet: nothing to reset to
        out = [(((k[0] - 1, 100 + k[1]) if k[0] == season and k[1] in pre and gm["team"] == team else k), gm)
               for k, gm in past]
        out.sort(key=lambda x: x[0])
        return out

    def features(self, *a, **k):
        return OM.History.features(self, *a, **k)

    def cond_usage(self, *a, **k):
        return OM.History.cond_usage(self, *a, **k)


def reset_fields(Rn, R, kind="opc", log=print):
    t = time.time()
    hist = ResetHistory(E.history_from_cache(), R, kind)
    ids = E.sleeper_to_gsis()
    rows = [dict(r) for r in Rn.rows]
    by = defaultdict(list)
    for r in rows:
        by[(r["season"], r["week"])].append(r)
    for rs in by.values():
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    names = list(dict.fromkeys(OM.NEW_FIELDS))
    clean = [OM.clean_row(r) for r in rows]
    log(f"reset fields: {time.time() - t:.0f}s")
    return {n: np.array([OM.value(r, n) for r in clean], float) for n in names}


def tab(D, a, b, positions, mask=None):
    t = E.by_pos_season(D, a, b, positions=positions, mask=mask)
    res = {}
    for p in positions:
        pl = t[p]["pooled"]
        v = P.adopt(t[p]["seasons"])
        res[p] = {"pct": pl.get("pct"), "z": pl.get("z"), "gain": pl.get("gain"),
                  "n": int(sum(d.get("n", 0) for d in t[p]["seasons"].values())),
                  "seasons": {int(Y): (d.get("pct"), P._z(d), d.get("n")) for Y, d in t[p]["seasons"].items()},
                  "wins_or_ties": v["wins_or_ties"], "adopt": bool(v["adopt"]) if mask is None else None}
    return res


def bias(D, pred, mask, pos):
    """mean(actual - number), its SE clustered by team-game, MAE, n on the rows of `mask` at `pos`."""
    m = D.graded & np.isin(D.season, E.TARGETS) & ~np.isnan(pred) & (D.pos == pos) & mask
    if not m.any():
        return {"n": 0}
    res = D.actual[m] - pred[m]
    cl = defaultdict(float)
    mu = res.mean()
    for c, x in zip(D.cluster[m], res):
        cl[c] += x - mu
    sums = np.array(list(cl.values()))
    n, G = int(m.sum()), len(sums)
    se = float(np.sqrt(G / max(G - 1, 1) * np.sum(sums ** 2)) / n)
    return {"n": n, "games": G, "bias": float(res.mean()), "se": se, "z": float(res.mean() / se) if se else None,
            "mae": float(np.abs(res).mean())}


def only_reset(Rn):
    """The reset against own_model as is, with the rebuilt-fields control (must be exactly 0) beside it."""
    D, R = Rn.D, CC.Regimes()
    c0 = cc_cols(Rn.rows, E.history_from_cache(), E.sleeper_to_gsis(), R, "opc", 2.0)
    on = c0["cc_on"] == 1
    res = json.loads(OUT.read_text())
    ctl = X.refields(Rn)
    pc, _ = Rn.run("rebuilt control", override=ctl, positions=("RB", "WR", "TE"))
    res["variants"]["rebuilt control"] = {"all": tab(D, Rn.base, pc, ("RB", "WR", "TE"))}
    for kind in ("opc", "any"):
        ov = reset_fields(Rn, R, kind)
        chg = np.zeros(D.n, bool)
        for n, v in ov.items():
            chg |= ~np.isclose(np.nan_to_num(v, nan=-99.0), np.nan_to_num(ctl[n], nan=-99.0))
        onk = on if kind == "opc" else cc_cols(Rn.rows, E.history_from_cache(), E.sleeper_to_gsis(), R, kind, 2.0)["cc_on"] == 1
        print(kind, "reset: rows whose fields moved", int(chg.sum()), "change rows", int(onk.sum()), "moved off change rows", int((chg & ~onk).sum()))
        name = "reset" if kind == "opc" else "reset_any"
        pred, _ = Rn.run(name, override=ov, positions=("RB", "WR", "TE"))
        np.save(CC.WORK / f"base_{name}.npy", pred)
        res["variants"][name] = {"all": tab(D, pc, pred, ("RB", "WR", "TE")),
                                 "change rows": tab(D, pc, pred, ("RB", "WR", "TE"), mask=onk),
                                 "rows moved": tab(D, pc, pred, ("RB", "WR", "TE"), mask=chg)}
        for view, t in res["variants"][name].items():
            print(f"{name:10s} {view:14s} " + " | ".join(
                f"{p} n {d['n']} {100 * (d['pct'] or 0):+.2f}% z {d['z']} w/t {d['wins_or_ties']}"
                f" 26 {100 * (d['seasons'].get(2026, (0,))[0] or 0):+.2f}% (z {d['seasons'].get(2026, (0, None))[1]})" for p, d in t.items()))
    OUT.write_text(json.dumps(res, indent=1, default=float))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-reset", action="store_true")
    ap.add_argument("--only-reset", action="store_true")
    a = ap.parse_args()
    Rn = X.Runner()
    D = Rn.D
    if a.only_reset:
        return only_reset(Rn)
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    R = CC.Regimes()
    res = {"variants": {}, "bias": {}, "subsets": {}}
    cols = {(kind, K): cc_cols(Rn.rows, hist, ids, R, kind, K) for kind, K in
            (("opc", 2.0), ("opc", 1.0), ("opc", 4.0), ("any", 2.0), ("hc", 2.0))}
    plc = cc_cols(Rn.rows, hist, ids, R, "opc", 2.0, placebo=True)
    c0 = cols[("opc", 2.0)]
    on = c0["cc_on"] == 1
    np.savez(CC.WORK / "base_cols.npz", **{f"{k}_{K:g}_{n}": v for (k, K), c in cols.items() for n, v in c.items()})
    # ---- bias of the Base model as it is
    base = Rn.base.copy()
    got = E.walk(D, Rn.cols, lambda p: OM.FEATURES[p], positions=("QB",))
    kq = (D.pos == "QB") & ~np.isnan(got)
    base[kq] = got[kq]
    Rn.base = base
    np.save(CC.WORK / "base_pred.npy", base)
    groups = {"no change on (rest)": ~on & (c0["cc_first"] == 0), "first game after (list, not point-in-time)": c0["cc_first"] == 1,
              "change on, game 2": on & (c0["cc_n"] == 1), "change on, games 3-4": on & (c0["cc_n"] >= 2) & (c0["cc_n"] <= 3),
              "change on, game 5+": on & (c0["cc_n"] >= 4), "change on, all": on,
              "HC change on, all": cols[("hc", 2.0)]["cc_on"] == 1}
    starters = np.zeros(D.n, bool)
    for p, n in (("QB", 12), ("RB", 24), ("WR", 36), ("TE", 12)):
        for s in E.TARGETS:
            for w in range(1, 19):
                idx = np.where((D.pos == p) & (D.season == s) & (D.week == w) & ~np.isnan(base))[0]
                starters[idx[np.argsort(-base[idx])[:n]]] = True
    for p in POS:
        res["bias"][p] = {g: bias(D, base, m, p) for g, m in groups.items()}
        res["bias"][p + " starters"] = {g: bias(D, base, m & starters, p) for g, m in groups.items()}
    res["bias"]["WR pre-change top WR"] = {g: bias(D, base, m & (c0["cc_top"] == 1), "WR") for g, m in groups.items() if g.startswith("change on")}
    res["bias"]["WR others"] = {g: bias(D, base, m & (c0["cc_top"] == 0), "WR") for g, m in groups.items() if g.startswith("change on")}
    for k, t in res["bias"].items():
        print("bias", k)
        for g, d in t.items():
            if d.get("n"):
                print(f"   {g:44s} n {d['n']:5d} bias {d['bias']:+.2f} +- {d['se']:.2f} (z {d['z']:+.1f}) MAE {d['mae']:.2f}")
    OUT.write_text(json.dumps(res, indent=1, default=float))

    # ---- variants
    SK = ("RB", "WR", "TE")

    def run(name, extra, c, positions, mask_on, override=None, names_fn=None):
        ov = dict(override or {})
        ov.update({n: c[n] for n in extra})
        fn = names_fn or (lambda p: OM.FEATURES[p] + ([n for n in extra if not (n == "cc_dxcar" and p != "RB")
                                                      and not (n == "cc_dpass" and p != "QB")
                                                      and not (n == "cc_dxtgt" and p == "QB")] if p in positions else []))
        pred, _ = Rn.run(name, fn, override=ov or None, positions=positions)
        out = {"all": tab(D, Rn.base, pred, positions), "change rows": tab(D, Rn.base, pred, positions, mask=mask_on),
               "change rows, starters": tab(D, Rn.base, pred, positions, mask=mask_on & starters)}
        res["variants"][name] = out
        np.save(CC.WORK / ("base_" + "".join(ch if ch.isalnum() else "_" for ch in name) + ".npy"), pred)
        OUT.write_text(json.dumps(res, indent=1, default=float))
        return pred

    ctl = run("control", [], c0, POS, on)
    assert all(res["variants"]["control"]["all"][p]["gain"] in (0, 0.0, None) for p in POS), "control is not 0"
    prim = run("share (PRIMARY RB/WR/TE)", ["cc_dxtgt", "cc_dxcar"], c0, SK, on)
    primq = run("qb (PRIMARY QB)", ["cc_dpts", "cc_dpass"], c0, ("QB",), on)
    run("on", ["cc_on"], c0, POS, on)
    run("pts", ["cc_dpts"], c0, SK, on)
    run("all", ["cc_on", "cc_dxtgt", "cc_dxcar", "cc_dpts", "cc_dsnap"], c0, SK, on)
    run("share K1", ["cc_dxtgt", "cc_dxcar"], cols[("opc", 1.0)], SK, on)
    run("share K4", ["cc_dxtgt", "cc_dxcar"], cols[("opc", 4.0)], SK, on)
    run("share_any", ["cc_dxtgt", "cc_dxcar"], cols[("any", 2.0)], SK, cols[("any", 2.0)]["cc_on"] == 1)
    run("share_hc", ["cc_dxtgt", "cc_dxcar"], cols[("hc", 2.0)], SK, cols[("hc", 2.0)]["cc_on"] == 1)
    run("placebo", ["cc_dxtgt", "cc_dxcar"], plc, SK, plc["cc_on"] == 1)
    run("placebo pts", ["cc_dpts"], plc, SK, plc["cc_on"] == 1)
    if not a.skip_reset:
        ov = reset_fields(Rn, R)
        chg = np.zeros(D.n, bool)
        for n, v in ov.items():
            chg |= ~np.isclose(np.nan_to_num(v, nan=-99.0), np.nan_to_num(Rn.cols.col(n), nan=-99.0))
        print("reset: rows whose fields moved", int(chg.sum()), "of change rows", int(on.sum()))
        run("reset", [], c0, POS, on, override=ov, names_fn=lambda p: OM.FEATURES[p])
        res["variants"]["reset"]["rows moved"] = tab(D, Rn.base, np.load(CC.WORK / "base_reset.npy"), POS, mask=chg)
    # ---- event subsets (own_views) for the primaries
    for name, pred, positions in (("share (PRIMARY RB/WR/TE)", prim, SK), ("qb (PRIMARY QB)", primq, ("QB",))):
        ev = [V.events(r) for r in D.rows]
        res["subsets"][name] = {}
        for e in ("qb_change", "teammate_out", "returner", "new_team"):
            m = np.array([x[e] for x in ev])
            res["subsets"][name][e] = tab(D, Rn.base, pred, positions, mask=m)
    OUT.write_text(json.dumps(res, indent=1, default=float))
    for name, out in res["variants"].items():
        for view, t in out.items():
            print(f"{name:28s} {view:22s} " + " | ".join(
                f"{p} n {d['n']} {100 * (d['pct'] or 0):+.2f}% z {d['z']} w/t {d['wins_or_ties']}"
                f" 26 {100 * (d['seasons'].get(2026, (0,))[0] or 0):+.2f}% (z {d['seasons'].get(2026, (0, None))[1]})" for p, d in t.items()))
    for name, t in res["subsets"].items():
        for e, d in t.items():
            print("subset", name, e, " | ".join(f"{p} n {x['n']} {100 * (x['pct'] or 0):+.2f}% z {x['z']}" for p, x in d.items()))


if __name__ == "__main__":
    main()
