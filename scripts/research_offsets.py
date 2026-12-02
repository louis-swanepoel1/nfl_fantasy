"""Monotone median calibration (code review OM-4): offline research (numpy).

    python scripts/research_offsets.py            # quick check on the cached rows
    python scripts/research_offsets.py --full     # full check: rows rebuilt from raw data into a
                                                  # private copy, every view, and a live replay

own_model's median calibration was a step function: the ridge value is cut into bins
(own_model.CALIB_EDGES) and each bin gets its own median offset. Where the offset falls from
one bin to the next, two players a hair apart on either side of the edge swap order. This
script
  1. counts those reversals on real rows: every pair of players in the same week and position
     whose calibrated order is the reverse of their ridge order (rolling origin 2021-26, the
     QB layer and the QB backup share left out, so only the calibration acts);
  2. scores the monotone modes (own_model.CALIB_MODES "interp" and "isotonic") against the
     step offsets, rolling origin 2021-26, row by row on identical rows: pooled, each season,
     2026, each position, paired SEs clustered by team-game, the no-change control exactly 0;
     the event subsets and player-season view (scripts/own_views.py); the share of results
     under the projection; and the reversals each removes;
  3. gives the verdict per position by own_model.adopt_verdict: "adopt" is the 2-SE path only
     (no sound-path reason has been accepted by the owner); "if_reason" is what the
     sound-and-not-harmful path would say with PROPOSED_REASON, the rows near a bin edge as
     the targeted rows. A reason the script writes for itself never adopts anything.
     `--verdicts` recomputes both from the stored comparisons without re-scoring.
Writes reports/research_offsets.json; the write-up is reports/research_offsets.md.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_views as V  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_offsets.json"
POS = OM.CALIB_POS
MODES = ("interp", "isotonic")
EDGE_BAND = 1.0    # targeted rows: ridge value within 1 point of a bin edge
# The sound-path reason put to the owner. It is NOT used for "adopt": the sound path opens only on
# a reason the owner has accepted (CLAUDE.md, "How a change is adopted"); until then ACCEPTED is None.
PROPOSED_REASON = ("the median must not fall as the projection rises (a monotone calibration models "
                   "how projection level maps to outcomes)")
ACCEPTED = PROPOSED_REASON   # owner, 2 Dec 2026: "Do the interp"


# ---------------------------------------------------------------------------
# Reversals
# ---------------------------------------------------------------------------
def reversals(D, raw, cal, keep) -> dict:
    """Pairs in the same season, week and position whose order by `cal` is the reverse of their
    order by `raw` (strictly both ways). Per position: pairs, reversed, share, players in one,
    mean and largest gap, and how many by more than 0.5 and 1 point."""
    out = {}
    for pos in POS + ("ALL",):
        pairs = rev = rows = n = 0
        sizes = []
        weeks_hit = weeks = 0
        for p in (POS if pos == "ALL" else (pos,)):
            m = keep & (D.pos == p) & ~np.isnan(raw) & ~np.isnan(cal)
            for s in E.TARGETS:
                for w in sorted(set(D.week[m & (D.season == s)].tolist())):
                    k = np.where(m & (D.season == s) & (D.week == w))[0]
                    if len(k) < 2:
                        continue
                    r, c = raw[k], cal[k]
                    dr = r[:, None] - r[None, :]
                    dc = c[:, None] - c[None, :]
                    bad = (dr < 0) & (dc > 0)          # i below j raw, above j calibrated
                    pairs += len(k) * (len(k) - 1) // 2
                    rev += int(bad.sum())
                    rows += int((bad | bad.T).any(1).sum())
                    n += len(k)
                    sizes.extend(dc[bad].tolist())
                    weeks += 1
                    weeks_hit += int(bad.any())
        sz = np.array(sizes) if sizes else np.zeros(0)
        out[pos] = {"rows": n, "pairs": pairs, "reversed": rev,
                    "per_1000_pairs": round(1000 * rev / pairs, 3) if pairs else None,
                    "players_in_one": rows, "share_players": round(rows / n, 4) if n else None,
                    "weeks_with_one": weeks_hit, "weeks": weeks,
                    "mean_gap": round(float(sz.mean()), 3) if len(sz) else 0.0,
                    "max_gap": round(float(sz.max()), 3) if len(sz) else 0.0,
                    "over_0_5": int((sz > 0.5).sum()), "over_1": int((sz > 1.0).sum())}
    return out


def edge_rows(raw) -> np.ndarray:
    e = np.array(OM.CALIB_EDGES, float)
    d = np.abs(np.nan_to_num(raw, nan=-99.0)[:, None] - e[None, :]).min(1)
    return d <= EDGE_BAND


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def subset(lab, a, b, mask, p):
    D = lab.D
    m = D.graded & np.isin(D.season, E.TARGETS) & mask & ((D.pos == p) if p != "ALL" else np.isin(D.pos, POS))
    return C.compare(D, a, b, m)


def verdict(p, seasons: dict, targeted: dict | None) -> dict:
    """The verdict fields for one position from its per-season comparisons and targeted rows:
    "adopt"/"path"/"reasons" under the accepted reason (ACCEPTED; None: the 2-SE path only), and
    "if_reason" under PROPOSED_REASON. "ALL" is a summary and never adopts."""
    seasons = {int(Y): d for Y, d in seasons.items()}
    v = OM.adopt_verdict(seasons, targeted, ACCEPTED)
    w = OM.adopt_verdict(seasons, targeted, PROPOSED_REASON)
    return {"adopt": v["adopt"] and p != "ALL", "path": v["path"], "reasons": v["reasons"], "sound": v["sound"],
            "two_se": v["two_se"], "wins_or_ties": v["wins_or_ties"],
            "if_reason": {"reason": PROPOSED_REASON, "adopt": w["adopt"] and p != "ALL", "path": w["path"],
                          "reasons": w["reasons"]}}


def score(lab, a, b, targeted) -> dict:
    tab = lab.tab(a, b, positions=POS)
    out = {}
    for p in POS + ("ALL",):
        sp = subset(lab, a, b, targeted, p)
        out[p] = {**verdict(p, tab[p]["seasons"], sp), "pooled": tab[p]["pooled"],
                  "seasons": {Y: {"pct": d.get("pct"), "z": P._z(d), "gain": d.get("gain"), "se": d.get("se"),
                                  "n": d.get("n"), "mae_a": d.get("mae_a"), "mae_b": d.get("mae_b")}
                              for Y, d in tab[p]["seasons"].items()},
                  "targeted": sp}
    return out


def reverdict(res: dict) -> dict:
    """Recompute every verdict from the stored comparisons (no re-scoring). A season stored without
    its MAEs (runs before 2 Dec 2026) takes the pooled ones: seasons are pooled with equal weights,
    so the pooled MAE, and with it the pooled %, is unchanged; gain, SE and z are the season's own."""
    for m in res.get("modes", {}).values():
        for p, d in m["score"].items():
            pool = d.get("pooled") or {}
            seasons = {Y: {"mae_a": pool.get("mae_a"), "mae_b": pool.get("mae_b"), **x}
                       for Y, x in d["seasons"].items()}
            d.update(verdict(p, seasons, d.get("targeted")))
    return res


def views(lab, a, b) -> dict:
    """Event subsets per position and the player-season view per position."""
    ev = {k: {p: subset(lab, a, b, mask, p) for p in POS + ("ALL",)} for k, mask in lab.ev.items()}
    ps = {}
    for p in POS:
        ps[p] = V.player_season_view(lab.items({"control": a, "variant": b}, pos=(p,)), "control", "variant")
    return {"events": ev, "player_season": ps}


def under(D, pred) -> dict:
    return E.under_share(D, pred)


def control_zero(lab) -> bool:
    a = lab.R.base
    tab = lab.tab(a, a.copy(), positions=POS)
    return all(not (tab[p]["pooled"].get("pct") or 0) and not (tab[p]["pooled"].get("z") or 0) for p in POS + ("ALL",))


# ---------------------------------------------------------------------------
# Live replay: the stdlib model (own_model.OwnModels) on the latest cached week's live rows
# ---------------------------------------------------------------------------
def live_replay(train_rows, log=print, top=30) -> dict:
    week = max((w for w in range(2, 19) if (CACHE / f"matrix_rows_{P.CURRENT}_{w:02d}.json").exists()), default=None)
    if week is None:
        return {}
    rows = json.loads((CACHE / f"matrix_rows_{P.CURRENT}_{week:02d}.json").read_text())
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    for r in rows:
        for k in [k for k in r if k.startswith("om_")]:
            del r[k]
    OM.add_fields(rows, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    train = [r for r in train_rows if r["season"] < P.CURRENT or r["week"] < week]
    import matrix as M
    M.use_numpy()
    out, vals = {}, {}
    saved = OM.CALIB_MODE
    try:
        for mode in ("step",) + MODES:
            OM.CALIB_MODE = mode
            om = OM.OwnModels(train, P.CURRENT)
            vals[mode] = {}
            for i, r in enumerate(rows):
                if r.get("pos") not in POS:
                    continue
                v, contrib = om.predict(r)
                if v is None:
                    continue
                raw = om.mean_value(r)
                # the model the row ran on (with or without the dated expert ranks): order is compared
                # only within one model, and a backup QB's share replaces the model's value
                grp = (id(om.model_for(r)), any(c["factor"] == "qb_backup" for c in contrib))
                vals[mode][i] = (v, raw, contrib, grp)
            log(f"live replay week {week}: {mode} {len(vals[mode])} rows")
    finally:
        OM.CALIB_MODE = saved
    for mode in MODES:
        moved = []
        for i, (v, raw, contrib, _) in vals[mode].items():
            if i not in vals["step"]:
                continue
            v0 = vals["step"][i][0]
            r = rows[i]
            cal = next((c["points"] for c in contrib if c["factor"] == "calib"), 0.0)
            cal0 = next((c["points"] for c in vals["step"][i][2] if c["factor"] == "calib"), 0.0)
            moved.append({"name": r.get("name"), "pos": r["pos"], "team": r.get("team"), "raw": round(raw, 2),
                          "step": round(v0, 2), "new": round(v, 2), "change": round(v - v0, 2),
                          "calib_step": round(cal0, 2), "calib_new": round(cal, 2),
                          "p_play": r.get("p_play")})
        moved.sort(key=lambda x: -abs(x["change"]))
        ch = np.array([m["change"] for m in moved]) if moved else np.zeros(0)
        # reversals in the live week (by position, among players with p_play > 0)
        rv = {}
        for p in POS:
            groups = defaultdict(list)
            for i in vals[mode]:
                if rows[i]["pos"] == p and i in vals["step"] and not vals[mode][i][3][1]:
                    groups[vals["step"][i][3][0]].append(i)
            for lab_, src in (("step", vals["step"]), (mode, vals[mode])):
                n = 0
                for ix in groups.values():
                    if len(ix) < 2:
                        continue
                    raw = np.array([vals["step"][i][1] for i in ix])
                    c = np.array([src[i][0] for i in ix])
                    dr, dc = raw[:, None] - raw[None, :], c[:, None] - c[None, :]
                    n += int(((dr < 0) & (dc > 0)).sum())
                rv.setdefault(p, {})[lab_] = n
        out[mode] = {"week": week, "rows": len(moved),
                     "rows_with_ranks": sum(1 for r in rows if r.get("pos") in OM.SKILL and r.get("ecr_wk_l") is not None), "mean_abs_change": round(float(np.abs(ch).mean()), 3) if len(ch) else 0,
                     "max_abs_change": round(float(np.abs(ch).max()), 3) if len(ch) else 0,
                     "top": moved[:top], "reversals": rv}
    return out


# ---------------------------------------------------------------------------
def rebuilt_rows(path: Path, log=print) -> list[dict]:
    """The full check's rows: matrix rows + om_* fields recomputed from raw data for every week,
    written to a private path (the shared cache is left alone)."""
    rows = C.load_rows()
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    by_sw = defaultdict(list)
    for r in rows:
        by_sw[(r["season"], r["week"])].append(r)
    t = time.time()
    for _, rs in sorted(by_sw.items()):
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    log(f"rows rebuilt from raw data ({time.time() - t:.0f}s), {len(rows)} rows")
    path.write_bytes(gzip.compress(json.dumps({"rows": rows}).encode(), 6))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="rows rebuilt from raw data, every view, live replay")
    ap.add_argument("--rows", default=None, help="full check: where to keep the rebuilt rows")
    ap.add_argument("--live-only", action="store_true", help="re-run only the live replay into the JSON")
    ap.add_argument("--verdicts", action="store_true", help="recompute the verdicts from the stored comparisons")
    a = ap.parse_args()
    if a.verdicts:
        res = reverdict(json.loads(OUT.read_text()))
        OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
        return
    if a.live_only:
        res = json.loads(OUT.read_text())
        res["live_replay"] = live_replay(E.augmented_rows(), print)
        OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
        return
    t0 = time.time()
    log = lambda *x: print(*x, flush=True)  # noqa: E731
    OM.CALIB_MODE = "step"     # the control is the step offsets (the live default before 1 Dec 2026)
    import own_model_exp2 as X2
    if a.full:
        path = Path(a.rows) if a.rows else CACHE / "research_offsets_rows.json.gz"
        rows = rebuilt_rows(path, log)
        E.augmented_rows = lambda log=print: rows     # the Lab reads these instead of the cache
    lab = X2.Lab(lambda *x: None)
    D = lab.D
    log(f"control walked ({time.time() - t0:.0f}s), {D.n} rows")
    res = {"protocol": ("rolling origin 2021-26; each week from a model fitted on earlier weeks only; identical "
                        "graded rows; paired SEs clustered by team-game; seasons pooled with equal weights"),
           "check": "full" if a.full else "quick", "control_zero": control_zero(lab)}
    a0 = lab.R.base
    # 1. the calibration's own reversals (no QB layer; QB backup rows left out)
    E.LAYER = False
    try:
        raw = E.walk(D, lab.cols, lambda p: OM.FEATURES[p], positions=POS, calib=False)
        cal = {m: E.walk(D, lab.cols, lambda p: OM.FEATURES[p], positions=POS, opts={"calib_mode": m})
               for m in ("step",) + MODES}
    finally:
        E.LAYER = True
    keep = D.graded & np.isin(D.season, E.TARGETS) & ~D.qb_backup
    res["reversals"] = {m: reversals(D, raw, cal[m], keep) for m in cal}
    log(f"reversals ({time.time() - t0:.0f}s): " + ", ".join(
        f"{m} {res['reversals'][m]['ALL']['reversed']}" for m in cal))
    targeted = edge_rows(raw)
    res["targeted_rows"] = {p: int((targeted & keep & (D.pos == p)).sum()) for p in POS}
    # 2. scoring (as published: QB layer on)
    step_again = lab.walk(positions=POS, opts={"calib_mode": "step"})
    res["step_equals_control"] = bool(np.allclose(np.nan_to_num(step_again), np.nan_to_num(a0), atol=1e-9))
    res["under"] = {"step": under(D, a0)}
    res["modes"] = {}
    for m in MODES:
        b = lab.walk(positions=POS, opts={"calib_mode": m})
        sc = score(lab, a0, b, targeted)
        res["modes"][m] = {"score": sc, "views": views(lab, a0, b)}
        res["under"][m] = under(D, b)
        log(f"{m}: " + " | ".join(f"{p} {100 * (d['pooled']['pct'] or 0):+.2f}% z {d['pooled']['z']}"
                                  f"{' ADOPT(' + str(d['path']) + ')' if d['adopt'] else ''}" for p, d in sc.items()))
    if a.full:
        res["live_replay"] = live_replay(lab.R.rows, log)
    OUT.write_text(json.dumps(E._clean(res), indent=1, default=str))
    log(f"wrote {OUT} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
