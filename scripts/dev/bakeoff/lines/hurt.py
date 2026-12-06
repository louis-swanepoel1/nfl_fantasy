"""Q8: "played hurt / left early" games and the usage level (offline; numpy).

A partial game (no hindsight about the week being predicted; computed from his games before it):
  - his snap share that game is under 60% of his healthy level: the median snap share of his earlier games this
    season with no listing (not on that week's report nor the next week's), at least 2 such games; and
  - he was listed (a_rep_on) on that week's report or the next week's.
  Variant 'strict': the listing must be on that week's own report (no next-week report, for a midweek build).
Levels per row (season to date, before the row's week):
  tsh_all    targets / team targets over his played games (team targets = every RB/WR/TE row of the team-week in
             the three matrices)
  tsh_clean  the same without partial games (= tsh_all when none)
  tsh_half   partial games at half weight (rule 3's treatment of inflated games)
  d_hurt     tsh_clean - tsh_all (the correction input)
Tests: (1) which level predicts the row's actual target share (MAE, paired, clustered by team-game), on rows with
1+ partial games; (2) the ship's and the champion's points error and bias on those rows; (3) a walk-forward
correction input (median regression of the residual on d_hurt x projected team targets, 4-week blocks) on the ship
and on the champion, adoption table.
    .cache/venv/bin/python scripts/dev/bakeoff/lines/hurt.py WR [--strict]
"""
from __future__ import annotations

import sys
from collections import defaultdict

import numpy as np

import adopt as A
import common as C
import run as R

FRAC = 0.6


def team_targets():
    tt = defaultdict(float)
    for p in ("RB", "WR", "TE"):
        _, M, _ = C.load(p)
        t = M.part("y_tgt")
        for s, w, tm, x, pl in zip(M.season, M.week, M.team, t, M.played):
            if pl == 1 and not np.isnan(x):
                tt[(int(s), int(w), str(tm))] += float(x)
    return tt


def levels(M, strict=False):
    tt = team_targets()
    snap, tgt, rep = M.part("y_snap_sh"), M.part("y_tgt"), C.col(M, "a_rep_on")
    out = {k: np.full(M.n, np.nan) for k in ("tsh_all", "tsh_clean", "tsh_half", "d_hurt", "n_partial", "n_games",
                                            "act_tsh")}
    by = defaultdict(list)
    for i in range(M.n):
        by[(M.pid[i], int(M.season[i]))].append(i)
    for (pid, s), idx in by.items():
        idx = sorted(idx, key=lambda i: M.week[i])
        wk = {int(M.week[i]): i for i in idx}
        games = []          # (week, snap, tgt, team tgt, listed)
        for i in idx:
            w = int(M.week[i])
            T = tt.get((s, w, str(M.team[i])), 0.0)
            if M.played[i] == 1 and T > 0 and not np.isnan(tgt[i]):
                out["act_tsh"][i] = tgt[i] / T
            # levels from earlier games
            if games:
                clean = [g for g in games if not g[4]]
                h = np.median([g[1] for g in clean if not np.isnan(g[1])]) if len([g for g in clean if not np.isnan(g[1])]) >= 2 else None
                part = [h is not None and g[4] and not np.isnan(g[1]) and g[1] < FRAC * h for g in games]
                st = sum(g[2] for g in games); sT = sum(g[3] for g in games)
                cg = [g for g, p in zip(games, part) if not p]
                ct = sum(g[2] for g in cg); cT = sum(g[3] for g in cg)
                wts = [0.5 if p else 1.0 for p in part]
                ht = sum(w_ * g[2] for w_, g in zip(wts, games)); hT = sum(w_ * g[3] for w_, g in zip(wts, games))
                out["tsh_all"][i] = st / sT
                out["tsh_clean"][i] = ct / cT if cT > 0 else st / sT
                out["tsh_half"][i] = ht / hT
                out["d_hurt"][i] = out["tsh_clean"][i] - out["tsh_all"][i]
                out["n_partial"][i] = sum(part)
                out["n_games"][i] = len(games)
            if M.played[i] == 1 and not np.isnan(tgt[i]):
                T = tt.get((s, w, str(M.team[i])), 0.0)
                if T > 0:
                    nxt = wk.get(w + 1)
                    listed = rep[i] == 1 or (not strict and nxt is not None and rep[nxt] == 1)
                    games.append((w, snap[i], float(tgt[i]), T, bool(listed)))
    return out


def corr(M, p, d, T, k):
    """Walk-forward median regression of (actual - p) on d x T (4-week blocks), applied, floored at 0."""
    from sklearn.linear_model import QuantileRegressor
    out = p.copy()
    x = np.nan_to_num(d) * T
    co = []
    for s in C.T:
        for fw, tw in R.blocks(M, s, "4w"):
            past = k & ((M.season < s) | ((M.season == s) & (M.week < fw)))
            rows = (M.season == s) & np.isin(M.week, tw) & ~np.isnan(p)
            if past.sum() < 300 or not rows.any():
                continue
            q = QuantileRegressor(quantile=0.5, alpha=0.0, solver="highs").fit(x[past][:, None], (M.y - p)[past])
            out[rows] = np.maximum(p[rows] + q.intercept_ + q.coef_[0] * x[rows], 0.0)
            co.append((s, fw, float(q.intercept_), float(q.coef_[0])))
    return out, co


def main(pos, strict=False):
    I, M, S = C.load(pos)
    L = levels(M, strict)
    k = C.base_mask(M, S, ["champ", "ship"])
    hp = k & (L["n_partial"] >= 1)
    print(f"### {pos}: partial games ({'this week report only' if strict else 'this or next week report'})\n")
    print(f"Graded rows with a level: {int((k & ~np.isnan(L['tsh_all'])).sum())}; with 1+ partial game this season: "
          f"{int(hp.sum())} ({100 * hp.sum() / k.sum():.1f}%)\n")
    # (1) target share
    a = L["act_tsh"]
    print("(1) Predicting the row's actual target share (MAE x 100; gain of the level over tsh_all, z):\n")
    print("| Rows | n | tsh_all | tsh_clean | tsh_half | clean gain | half gain |")
    print("|---|---|---|---|---|---|---|")
    snap = M.part("y_snap_sh")
    for lab, m in (("1+ partial games", hp & ~np.isnan(a)),
                   ("1+ partial, not on this week's report (point-in-time gate)", hp & ~np.isnan(a) & (C.col(M, "a_rep_on") == 0)),
                   ("1+ partial, on this week's report", hp & ~np.isnan(a) & (C.col(M, "a_rep_on") == 1)),
                   ("1+ partial, snap share 50%+ this game (hindsight; diagnostic)", hp & ~np.isnan(a) & (snap >= 0.5)),
                   ("no partial games (control: levels equal)", k & (L["n_partial"] == 0) & ~np.isnan(a))):
        if not m.any():
            continue
        e = {n: np.abs(L[n][m] - a[m]) for n in ("tsh_all", "tsh_clean", "tsh_half")}
        g1 = C.SC.cluster_mean(e["tsh_all"] - e["tsh_clean"], M.cluster[m])
        g2 = C.SC.cluster_mean(e["tsh_all"] - e["tsh_half"], M.cluster[m])
        z = lambda g: f"{100 * g[0]:+.3f} (z {g[0] / g[1]:+.1f})" if g[1] else f"{100 * g[0]:+.3f}"
        print(f"| {lab} | {int(m.sum())} | {100 * e['tsh_all'].mean():.3f} | {100 * e['tsh_clean'].mean():.3f} | "
              f"{100 * e['tsh_half'].mean():.3f} | {z(g1)} | {z(g2)} |")
    # (2) points error on those rows
    print("\n(2) Points on rows with 1+ partial games: ship vs champion, and each one's bias (mean number - actual) and "
          "share of results above the number:\n")
    print("| Rows | n | Champion MAE | ship gain | Champion bias | ship bias | above champ % | above ship % |")
    print("|---|---|---|---|---|---|---|---|")
    st = C.top_n(M, S["champ"], 24 if pos == "WR" else 12, k)
    for lab, m in (("1+ partial", hp), ("1+ partial, d_hurt >= 0.02", hp & (L["d_hurt"] >= 0.02)),
                   ("1+ partial, starters", hp & st), ("no partial", k & (L["n_partial"] == 0))):
        c = C.cmp(M, S["champ"], S["ship"], m)
        print(f"| {lab} | {int(m.sum())} | {np.mean(np.abs(S['champ'][m] - M.y[m])):.3f} | {C.fmt_c(c)} | "
              f"{C.bias(M, S['champ'], m):+.2f} | {C.bias(M, S['ship'], m):+.2f} | "
              f"{100 * np.mean(M.y[m] > S['champ'][m]):.1f} | {100 * np.mean(M.y[m] > S['ship'][m]):.1f} |")
    # (3) the correction input
    T = C.col(M, "om_xtgt_cq") / np.maximum(C.col(M, "om_tsh_c"), 0.02)
    print("\n(3) Walk-forward correction on d_hurt x projected team targets (targets the cleaned level adds), adoption "
          "table against the uncorrected number; targeted rows = 1+ partial games:\n")
    print(A.header(pos))
    gate = (C.col(M, "a_rep_on") == 0).astype(float)
    for base in ("ship", "champ"):
        for lab, d in (("", L["d_hurt"]), (" gated (not on this week's report)", L["d_hurt"] * gate)):
            p, co = corr(M, S[base], d, T, k)
            r = A.evaluate(M, pos, S[base], p, k)
            tgt = C.cmp(M, S[base], p, hp)
            print(A.row(f"{base} + correction{lab} (targeted rows {C.fmt_c(tgt)}; last coef {co[-1][3]:+.3f} pts/target)", r, pos))
    np.savez_compressed(C.CACHE / f"hurt_{pos}{'_strict' if strict else ''}.npz", **L)


if __name__ == "__main__":
    main(sys.argv[1], "--strict" in sys.argv)
