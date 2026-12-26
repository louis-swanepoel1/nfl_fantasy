"""Test B, step 2: the same-model own-game values for weeks +2..+5 on other line estimates (offline; numpy,
LightGBM). Idea line_estimate of reports/registry/future_next_week.jsonl. Scores nothing against actual points
(score_b.py does); it only makes the values. Nothing is written outside .cache/futurenext/b/.

The frame (scripts/dev/futuremodel/frame.py) stored week w0+h's own-game rows on today's estimated line (`est`) and
on the closing line (`cl`, as a diff). Between the two only a fixed set of columns differs, and every one is a
plain function of the game's (team spread, total):

  store      t_g_spread, t_g_implied, t_g_opp_implied, t_g_li, t_g_fav7, t_g_dog7 (fsg/game.py team_lines),
             g_total, g_spread_home, g_spread_abs, g_shootout (fsg/game.py lines); g_home_wp and t_g_wp read the
             moneylines, which an estimated line does not have (null on `est`, null here)
  champion   implied, li, spread, total (frame.game_legacy) and the history-x-implied products (review.IMP_PRODUCTS)
  formulas   none of the store's x_ formulas reads a line column or a champion column (checked in `rowcheck`)

so a third line version needs no store rebuild: the stored `est` row is re-gamed here (`regame`). The acceptance
tests of the path:
  rowcheck   E0 fed through `regame` gives the stored `est` rows, and the closing line gives the stored `cl` rows,
             column for column (no fit needed); with `rechamp` (every champion column re-taken from week w0's
             matrix row, as frame.rows does) the stored rows come back too, which is what lets RB be made on a
             version-20 matrix.
  score      variant `e0` must equal the stored P[h], and `cl` the stored PC[h] (max abs diff in the file's info).

RB on own_model FIELDS_VERSION 20 (the registration: an RB verdict on version-19 values cannot adopt): BLEND_TREE
is the version-20 arm of reports/rb_split_on.md as scripts/dev/futurenext/rb_v20.py uses it, the champion columns
of every future row are re-taken from ITS matrix (`rechamp`), and both sides of the primary (e0 and the pick) are
made here on that tree. WR and TE: the version-19 tree (no WR/TE field changed in 20).

    BLEND_TREE=<v19 tree> python scripts/dev/futurenext/frame_b.py rowcheck 2026
    BLEND_TREE=<v19 tree> python scripts/dev/futurenext/frame_b.py score WR 2026,2025,2024,2023,2022,2021
    V20=1 python scripts/dev/futurenext/frame_b.py score RB 2026,2025,2024,2023,2022,2021
"""
import datetime as _dt
import gzip
import json
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
V19 = Path(os.environ.get("V19_TREE", "/home/user/nfl_fantasy/.claude/worktrees/basecheap"))
V20 = Path(os.environ.get("V20_TREE", "/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/arms/HRB"))
IS20 = os.environ.get("V20") == "1"
if IS20:
    os.environ["BLEND_TREE"] = str(V20)
os.environ.setdefault("BLEND_TREE", str(V19))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "futuremodel"))
import frame as FR  # noqa: E402
import lines as LN  # noqa: E402
import numpy as np  # noqa: E402

OUT = ROOT / ".cache" / "futurenext" / "b"
ROWS = ROOT / ".cache" / "futuremodel" / "rows"
FEED = ROOT / ".cache" / "futurenext" / "lines_b.json.gz"
VARIANTS = tuple(os.environ.get("B_VARIANTS", "e0,cl,pick,pts,mkt,mix,pts0,mkt0,mix0,mkti").split(","))
WP = ("g_home_wp", "t_g_wp")
HS = FR.HS[1:]


def week_lines(F, feed, season, w0, h, variant):
    """{team: (team spread, total)} in the stored rows' team order (home, away per game). e0 / cl: the frame's own
    stored lines; the rest: lines.py's feed. A team the feed lacks keeps E0 (counted by the caller)."""
    st = F["h"][str(h)]["lines"]
    if variant == "e0":
        return {t: (v[0], v[1]) for t, v in st.items()}, 0
    if variant == "cl":
        return {t: (v[2], v[3]) for t, v in st.items()}, 0
    fd = feed.get(str(season), {}).get(str(w0), {}).get(str(h), {})
    out, miss = {}, 0
    for t, v in st.items():
        x = (fd.get(t) or {}).get(variant)
        miss += x is None
        out[t] = (x[0], x[1]) if x else (v[0], v[1])
    return out, miss


def regame(row, w, line, wk_champ, wk_store, home):
    """The stored est row with another line. w: week w0's matrix row (for the products); line: (team spread, total);
    wk_store: the mean implied points of the week's games whose line his row can see (fsg/game.py decision 1; a
    line is dated 90 minutes before its kickoff, fs_facts.LINES_LEAD). Store values pass the store's own rounding (_clean)."""
    import features_store as FST
    import review as RV
    r = dict(row)
    sp, tot = line
    if sp is None or tot is None:
        return r
    imp = (tot + sp) / 2.0
    g = {"implied": imp, "spread": sp, "total": tot - 44.0,
         "li": math.log(imp / wk_champ) if imp > 0 and wk_champ else None}
    for k, v in g.items():
        if k in w:
            r[k] = v
    i0 = w.get("implied")
    for k in RV.IMP_PRODUCTS:
        x = w.get(k)
        if x is not None:
            r[k] = x * imp / i0 if i0 and imp else x
    simp = tot / 2 + sp / 2
    hs = sp if home else -sp
    store = {"t_g_spread": sp, "t_g_implied": simp, "t_g_opp_implied": tot / 2 - sp / 2,
             "t_g_li": math.log(max(simp, 5.0) / wk_store) if wk_store else None,
             "t_g_fav7": int(sp >= 7), "t_g_dog7": int(sp <= -7), "g_total": tot, "g_spread_home": hs,
             "g_spread_abs": abs(hs), "g_shootout": int(tot >= 50 and abs(hs) <= 3.5)}
    for k, v in store.items():
        if k in r:
            r[k] = FST._clean(v, k)
    return r


LINES_LEAD = _dt.timedelta(minutes=90)          # = fs_facts.LINES_LEAD (asserted in rowcheck)


def _t(z):
    return _dt.datetime.fromisoformat(z.replace("Z", "+00:00"))


def week_means(lines, ko):
    """(the champion's week mean implied, {team: the store's week mean as his row sees it})."""
    imp = [(tot + sp) / 2.0 for sp, tot in lines.values() if sp is not None and tot is not None]
    store = {}
    for t in lines:
        simp = [tot / 2 + sp / 2 for u, (sp, tot) in lines.items()
                if sp is not None and tot is not None and ko.get(u) is not None and ko.get(t) is not None
                and _t(ko[u]) - LINES_LEAD <= _t(ko[t])]
        store[t] = sum(simp) / len(simp) if simp else None
    return (sum(imp) / len(imp) if imp else None), store


def kickoffs(F, h):
    return {r["team"]: r.get("kickoff_utc") for p in FR.POS for r in F["h"][str(h)]["est"][p]}


def rechamp(row, w, champ, gap, flags, o):
    """frame.rows' champion block on a stored row: every champion column from week w0's matrix row `w`."""
    r = dict(row)
    for k in champ:
        if k in r:
            r[k] = w.get(k)
    r.update(gap or {})
    for k in flags:
        if k in r:
            r[k] = None
    for k in ("short_rest", "wind", "cold"):          # the game's own, version-free: as stored
        if k in w:
            r[k] = row.get(k)
    if "opp_allowed" in w:
        r["opp_allowed"] = o[0] if o else 1.0
    return r


class Origin:
    """Week w0's matrix rows and the opponent's points allowed as of w0, as frame.rows reads them."""

    def __init__(self, I, pos, season, w0):
        import train_blend as TB
        M = I.M
        self.wrow, self.oa = {}, {}
        for back in (0, 1, 2):
            idx = np.where((M.season == season) & (M.week == w0 - back))[0]
            for i, d in zip(idx, TB.hist_rows(I, idx)):
                if back == 0:
                    self.wrow[d["pid"]] = d
                if d.get("opp_allowed") is not None:
                    self.oa.setdefault(str(M.opp[i]), (d["opp_allowed"], back))


def homes(G, season, week):
    return {g["home"] for g in G[season] if g["week"] == week}


def make_rows(F, O, feed, G, pos, season, w0, h, variant, champ=None, flags=()):
    est = F["h"][str(h)]["est"][pos]
    lines, miss = week_lines(F, feed, season, w0, h, variant)
    a, b = week_means(lines, kickoffs(F, h))
    hm = homes(G, season, w0 + h)
    gap = F.get("gap0", {}).get(pos, {})
    out = []
    for r in est:
        w = O.wrow[r["pid"]]
        if champ is not None:
            r = rechamp(r, w, champ, gap.get(r["pid"]), flags, O.oa.get(r.get("opp")))
        out.append(regame(r, w, lines.get(r["team"], (None, None)), a, b.get(r["team"]), r["team"] in hm))
    return out, miss


def _same(a, b):
    if a is None or b is None:
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return a == b


def rowcheck(season):
    """No fit: E0 and the closing line through `regame` (and through `rechamp`) against the stored rows."""
    import blend_live as BL  # noqa: F401
    import fs_live as L
    import train_blend as TB
    import fs_facts
    assert fs_facts.LINES_LEAD == LINES_LEAD
    reg = L.registry()
    champ = sorted({n for f in reg.by(table="pw") if "champ" in (f.sources or ()) for n in f.names})
    G, _c = LN.load()
    res = {"season": season, "rows": 0, "cells": 0, "differ": {}, "exact_bits_differ": 0}
    for pos in FR.POS:
        I = TB.Inputs(pos, FR.MAT)
        flags = list(getattr(I.M, "flag_names", ()))
        for w0 in range(FR.W0, FR.W1 + 1):
            F = FR._gz(ROWS / f"fut_{season}_{w0}.json.gz")
            O = Origin(I, pos, season, w0)
            for h in HS:
                if str(h) not in F["h"]:
                    continue
                est = F["h"][str(h)]["est"][pos]
                cl = [dict(r, **d) for r, d in zip(est, F["h"][str(h)]["cl"][pos])]
                for variant, want in (("e0", est), ("cl", cl)):
                    for ch in (None, champ):
                        got, _m = make_rows(F, O, {}, G, pos, season, w0, h, variant, ch, flags)
                        for a, b in zip(got, want):
                            res["rows"] += 1
                            for k in b:
                                if variant == "cl" and k in WP:
                                    continue
                                res["cells"] += 1
                                if not _same(a.get(k), b[k]):
                                    key = f"{pos}:{variant}:{'rechamp' if ch else 'regame'}:{k}"
                                    res["differ"][key] = res["differ"].get(key, 0) + 1
                                elif a.get(k) != b[k]:
                                    res["exact_bits_differ"] += 1
    print(json.dumps(res), flush=True)
    return res


def score(pos, seasons):
    import blend_live as BL
    import blend_model as BM
    import fs_live as L
    import own_model
    import review as RV
    import train_blend as TB
    assert own_model.FIELDS_VERSION == (20 if IS20 else 19), own_model.FIELDS_VERSION
    assert not IS20 or pos == "RB"
    OUT.mkdir(parents=True, exist_ok=True)
    reg = L.registry()
    champ = sorted({n for f in reg.by(table="pw") if "champ" in (f.sources or ()) for n in f.names}) if IS20 else None
    I = TB.Inputs(pos, FR.MAT)
    flags = list(getattr(I.M, "flag_names", ()))
    RV.LEGACY = tuple(I.M.legacy)
    stored = TB.picks
    TB.guards = lambda *a, **k: {}
    TB.picks = lambda p, season: stored(p, FR.FAMILY_SEASON)
    G, _c = LN.load()
    feed = json.loads(gzip.decompress(FEED.read_bytes()))
    tmp = OUT / f"export_{pos}_{seasons[0]}{'_v20' if IS20 else ''}.json.gz"
    for s in seasons:
        f_out = OUT / f"fb_{pos}_{s}.json"
        if f_out.exists():
            continue
        fm = json.loads((ROOT / ".cache" / "futuremodel" / f"fm_{pos}_{s}.json").read_text())["vals"]
        out, info = {}, {"version": own_model.FIELDS_VERSION, "variants": list(VARIANTS), "tree": str(FR.TREE)}
        for w0 in range(FR.W0, FR.W1 + 1):
            t = time.time()
            F = FR._gz(ROWS / f"fut_{s}_{w0}.json.gz")
            O = Origin(I, pos, s, w0)
            if not O.wrow:
                continue
            exp, _ = TB.fit(pos, s, w0, I=I)
            model = BM.load(TB.write(exp, tmp), build=(s, w0))
            tf = time.time() - t
            miss, d_e0, d_cl, n = 0, 0.0, 0.0, 0
            for h in HS:
                if str(h) not in F["h"]:
                    continue
                for v in VARIANTS:
                    rows, m = make_rows(F, O, feed, G, pos, s, w0, h, v, champ, flags)
                    miss += m if v == "pick" else 0
                    for pid, e in BL.healthy(model, rows, "this").items():
                        k = f"{s}|{w0}|{pid}"
                        out.setdefault(k, {}).setdefault(v, {})[h] = [e["median"], e["mean"]]
                        old = (fm.get(k) or {}).get({"e0": "P", "cl": "PC"}.get(v, "-"), {}).get(str(h))
                        if old is not None:
                            d = max(abs(e["median"] - old[0]), abs(e["mean"] - old[1]))
                            if v == "e0":
                                d_e0, n = max(d_e0, d), n + 1
                            else:
                                d_cl = max(d_cl, d)
            info[w0] = {"rows": len(O.wrow), "stored_compared": n, "e0_vs_stored_P_max_abs": d_e0,
                        "cl_vs_stored_PC_max_abs": d_cl, "pick_teams_without_feed": miss, "fit_s": round(tf, 1),
                        "s": round(time.time() - t, 1)}
            print(pos, s, w0, json.dumps(info[w0]), flush=True)
        FR._put(f_out, {"info": info, "vals": out})


if __name__ == "__main__":
    if sys.argv[1] == "rowcheck":
        rowcheck(int(sys.argv[2]))
    else:
        score(sys.argv[2], tuple(int(x) for x in sys.argv[3].split(",")))
