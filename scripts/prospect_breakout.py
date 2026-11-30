"""Breakout signals for the keeper prospect model (offline; numpy). Research queue, Dec 2026.

Owner, 27 Nov 2026: the prospect model leans on draft capital and misses late-round breakouts
like Puka Nacua (a 5th-round pick in 2023 who became a WR1). The 28 Nov run adopted opportunity
share (reports/research_2026_11_28.md); this tests what's left, on the same rows and harness
(scripts/prospect_eval.py: RB/WR/TE in their first or second season s -> Weeks 1-14 points in
s+1, held out by target season, graded on the error in expected points above replacement).

    python scripts/prospect_breakout.py [--dyn <dyn.json.gz>]   # reports/research_prospects_2026_12.json

Candidate groups (all known at the end of season s, keeper time):
  trend     usage growth inside the season: opportunity share over his last 6 games minus his
            first 6 (team games he played), snap share last 4 minus the season, target share last 6
  healthy   target share (targets over the team's RB/WR/TE targets) in healthy games only
            (20%+ of the snaps), and air-yards share / WOPR over his last 6 games
  eff       receiving yards per team dropback in his games (YPTPA, the free stand-in for yards per
            route run) and yards per target, shrunk toward the position
  dyn       FantasyPros dynasty rank within position (DynastyProcess's archive and the git history
            of its live file): the latest scrape dated on or before the last regular-season game of
            s (log rank, capped; not ranked), and its move from the preseason scrape
  dyn_now   the same, from the latest scrape on or before 1 Dec of s (as live in late November)
  rookie    the preseason rookie-page rank (rookies only)
  qb        his team's catch rate over his last 6 games (a stdlib stand-in for QB quality)
  offseason next season's context once rosters are known (Week 1 of s+1): the share of his team's
            season-s targets (an RB's: backs' targets + carries) held by players gone, same-position
            rookies drafted in the top 100, a team change
The off-season group isn't known in November (free agency is in March): live, those inputs read the
training mean until next season's rosters are set (keepers.set_prospect_offseason).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import pickle
import sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import keepers as K  # noqa: E402
import prospect_eval as PE  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_prospects_2026_12.json"
DYN_CAP = {"RB": 100, "WR": 140, "TE": 50}
ROOK_CAP = 80
LATE_PICK = PE.LATE_PICK
YPT_PRIOR = {"RB": 6.0, "WR": 8.5, "TE": 7.5}


# ---------------------------------------------------------------------------
# Season boundaries
# ---------------------------------------------------------------------------
def season_dates() -> dict:
    first, last = {}, {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("game_type") != "REG":
                continue
            s, d = int(r["season"]), r["gameday"]
            first[s] = min(first.get(s, d), d)
            last[s] = max(last.get(s, d), d)
    return {s: (first[s], last[s]) for s in first}


# ---------------------------------------------------------------------------
# Dynasty ranks
# ---------------------------------------------------------------------------
class Dynasty:
    """{date: {page: {fp_id: [ecr, pos, name]}}} -> ordinal rank within position page by date."""

    def __init__(self, packed: dict, fp2sl: dict):
        self.dates = {}
        self.rank = {}
        for d, pages in packed.items():
            for page, rows in pages.items():
                pg = page.replace("dynasty-", "")
                if pg not in ("rb", "wr", "te", "rookies"):
                    continue
                order = sorted(rows.items(), key=lambda kv: kv[1][0])
                rk = {}
                if pg == "rookies":   # the rookie page is overall: rank within position
                    cnt = defaultdict(int)
                    for fp, (e, pos, _n) in order:
                        p = (pos or "").upper()[:2]
                        cnt[p] += 1
                        if fp2sl.get(fp):
                            rk[fp2sl[fp]] = (p, cnt[p])
                else:
                    for i, (fp, _v) in enumerate(order, 1):
                        if fp2sl.get(fp):
                            rk[fp2sl[fp]] = i
                self.rank[(pg, d)] = rk
                self.dates.setdefault(pg, []).append(d)
        for v in self.dates.values():
            v.sort()

    def scrape(self, pg: str, on_or_before: str, max_age: int = 45) -> str | None:
        ds = self.dates.get(pg) or []
        i = bisect_right(ds, on_or_before)
        if not i:
            return None
        d = ds[i - 1]
        from datetime import date
        if (date.fromisoformat(on_or_before) - date.fromisoformat(d)).days > max_age:
            return None
        return d

    def get(self, pg: str, pid: str, on_or_before: str):
        d = self.scrape(pg, on_or_before)
        if d is None:
            return None, None
        return d, self.rank[(pg, d)].get(pid)


def fp_to_sleeper() -> dict:
    out = {}
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("fantasypros_id") not in (None, "", "NA") and r.get("sleeper_id") not in (None, "", "NA"):
                out[r["fantasypros_id"]] = r["sleeper_id"]
    return out


def dyn_features(D: Dynasty, pid: str, pos: str, s: int, sd: dict, rookie: bool) -> dict:
    cap = DYN_CAP[pos]
    pg = pos.lower()
    first, last = sd[s]
    out = {}
    for tag, day in (("", last), ("_now", f"{s}-12-01")):
        d, rk = D.get(pg, pid, day)
        d0, rk0 = D.get(pg, pid, first)   # last scrape before his season's first game
        if d is None:
            out.update({f"dyn{tag}_l": None, f"dyn{tag}_na": None, f"dyn{tag}_mv": None})
            continue
        lr = math.log(min(rk, cap)) if rk else math.log(cap)
        lr0 = math.log(min(rk0, cap)) if (d0 and rk0) else math.log(cap)
        out[f"dyn{tag}_l"] = lr
        out[f"dyn{tag}_na"] = 0.0 if rk else 1.0
        out[f"dyn{tag}_mv"] = (lr - lr0) if d0 else 0.0
    # rookie page before his first game (rookies only)
    if rookie:
        _d, v = D.get("rookies", pid, first)
        rk = v[1] if (v and v[0] == pos) else None
        out["rook_l"] = math.log(min(rk, ROOK_CAP)) if rk else math.log(ROOK_CAP)
        out["rook_na"] = 0.0 if rk else 1.0
    else:
        out["rook_l"], out["rook_na"] = 0.0, 0.0
    return out


# ---------------------------------------------------------------------------
# Usage, efficiency
# ---------------------------------------------------------------------------
def raw_receiving() -> dict:
    """(gsis, season, week) -> receiving yards, air yards share, wopr, target share (nflverse)."""
    out = {}
    for s in range(2020, 2027):
        p = CACHE / f"stats_player_week_{s}.csv"
        with p.open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("season_type") != "REG" or r.get("position") not in K.PROSPECT_POS:
                    continue
                out[(r["player_id"], s, int(r["week"]))] = {
                    "ryd": PE._f(r.get("receiving_yards")) or 0.0, "rsh": PE._f(r.get("rushing_yards")) or 0.0}
    return out


def usage_features(h, raw: dict, g: str | None, s: int, pos: str) -> dict:
    keys = ("osh_tr", "snap_tr", "tsh_l6", "tsh_h", "ays_l6", "wopr_l6", "yptd", "ypt")
    out = {k: 0.0 for k in keys}
    gm = [(k, x) for k, x in h.games.get(g or "", []) if k[0] == s]
    out["ypt"] = YPT_PRIOR[pos]
    if not gm:
        return out

    def tw(k, x):
        return h.team_week.get((x["team"], k[0], k[1])) or {}

    def snap(k):
        return (h.extra.get((g, k[0], k[1])) or {}).get("snap")

    def osh(rows):
        me = sum(x["tgt"] + x["car"] for _, x in rows)
        tm = sum(tw(k, x).get("tgt", 0.0) + tw(k, x).get("rb_car", 0.0) for k, x in rows)
        return me / tm if tm else 0.0

    def tsh(rows):
        me = sum(x["tgt"] for _, x in rows)
        tm = sum(tw(k, x).get("tgt", 0.0) for k, x in rows)
        return me / tm if tm else 0.0
    n = len(gm)
    m = min(6, n // 2) if n >= 4 else 0
    out["osh_tr"] = osh(gm[-m:]) - osh(gm[:m]) if m else 0.0
    sn = [v for v in (snap(k) for k, _ in gm) if v is not None]
    sl = [v for v in (snap(k) for k, _ in gm[-4:]) if v is not None]
    out["snap_tr"] = (sum(sl) / len(sl) - sum(sn) / len(sn)) if (sn and sl and n >= 5) else 0.0
    out["tsh_l6"] = tsh(gm[-6:])
    healthy = [(k, x) for k, x in gm if (snap(k) is None or snap(k) >= 0.2)]
    out["tsh_h"] = tsh(healthy) if healthy else 0.0
    out["ays_l6"] = sum(x.get("ays", 0.0) for _, x in gm[-6:]) / len(gm[-6:])
    out["wopr_l6"] = sum(x.get("wopr", 0.0) for _, x in gm[-6:]) / len(gm[-6:])
    ryd = sum((raw.get((g, k[0], k[1])) or {}).get("ryd", 0.0) for k, _ in gm)
    db = sum(tw(k, x).get("db", 0.0) for k, x in gm)
    out["yptd"] = ryd / db if db else 0.0
    tg = sum(x["tgt"] for _, x in gm)
    out["ypt"] = (ryd + 20 * YPT_PRIOR[pos]) / (tg + 20)
    return out


def qb_features(h, g: str | None, s: int) -> dict:
    """His team's catch rate (receptions per target, RB/WR/TE) over his last 6 games: a free, stdlib
    stand-in for the quality of his QBs."""
    gm = [(k, x) for k, x in h.games.get(g or "", []) if k[0] == s][-6:]
    if not gm:
        return {"qb_ppt": 0.0}
    pts = tg = 0.0
    for k, x in gm:
        t = h.team_week.get((x["team"], k[0], k[1])) or {}
        tg += t.get("tgt", 0.0)
        pts += t.get("recs", 0.0)
    return {"qb_ppt": pts / tg if tg else 0.0}


def offseason_features(rows: list[dict], sl2g: dict) -> None:
    """Off-season only (known by final cuts, after the keeper decision in-season): his team's
    season-s opportunities (targets + RB carries; WR/TE: targets) held by players not on that team's
    Week-1 roster in s+1 (vac), same-position rookies his team drafted in the top 100 picks of s+1
    (comp, weighted by exp(-pick/64)), and whether he changed teams (moved)."""
    import own_model_eval as E
    h = E.history_from_cache()
    wk1 = {}
    drafted = defaultdict(float)
    for t in range(2021, 2027):
        p = CACHE / f"roster_weekly_{t}.csv"
        with p.open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("week") != "1" or r.get("game_type", "REG") != "REG":
                    continue
                if r.get("status") in ("CUT", "RET") or not r.get("gsis_id"):
                    continue
                wk1[(r["gsis_id"], t)] = r["team"]
                if r.get("entry_year") == str(t) and r.get("draft_number") not in (None, "", "NA"):
                    pk = PE._f(r["draft_number"])
                    if pk and pk <= 100:
                        drafted[(r["team"], t, r.get("position"))] += math.exp(-pk / 64)
    # season-s opportunities by team and player
    opp = defaultdict(lambda: defaultdict(float))
    for g, gm in h.games.items():
        for (s, _w), x in gm:
            if x["pos"] not in K.PROSPECT_POS:
                continue
            opp[(x["team"], s, "all")][g] += x["tgt"] + (x["car"] if x["pos"] == "RB" else 0.0)
            opp[(x["team"], s, "tgt")][g] += x["tgt"]
            if x["pos"] == "RB":
                opp[(x["team"], s, "rb")][g] += x["car"] + x["tgt"]
    for r in rows:
        g, s = sl2g.get(r["pid"]), r["season"]
        gm = [x for k, x in h.games.get(g or "", []) if k[0] == s]
        r["vac"] = r["comp"] = r["moved"] = None
        if not gm or (s + 1) > 2026:
            continue
        team = gm[-1]["team"]
        nteam = wk1.get((g, s + 1))
        r["moved"] = 1.0 if (nteam and nteam != team) else 0.0
        t = nteam or team
        kind = "rb" if r["pos"] == "RB" else "tgt"
        tot = sum(opp[(t, s, kind)].values())
        gone = sum(v for q, v in opp[(t, s, kind)].items() if q != g and wk1.get((q, s + 1)) != t)
        r["vac"] = gone / tot if tot else 0.0
        r["comp"] = drafted.get((t, s + 1, r["pos"]), 0.0)


# ---------------------------------------------------------------------------
GROUPS = {
    "trend": ["osh_tr", "snap_tr", "tsh_l6"],
    "healthy": ["tsh_h", "ays_l6", "wopr_l6"],
    "eff": ["yptd", "ypt"],
    "dyn": ["dyn_l", "dyn_na", "dyn_mv"],
    "dyn_lvl": ["dyn_l", "dyn_na"],
    "dyn_now": ["dyn_now_l", "dyn_now_na", "dyn_now_mv"],
    "dyn_now_lvl": ["dyn_now_l", "dyn_now_na"],
    "dyn_shape": ["dyn_l", "dyn_na", "dyn_inv"],
    "rookie": ["rook_l", "rook_na"],
    "qb": ["qb_ppt"],
    "offseason": ["vac", "comp", "moved"],
}
# Signals with a measured mechanism (sound path): usage persists (own_model.md); market ranks carry
# role news our inputs lack (research_2026_11_29.md).
SOUND = {"+trend", "+healthy", "+dyn", "+dyn_lvl", "+dyn_now", "+dyn_now_lvl", "+dyn_shape", "+trend+dyn",
         "+healthy+dyn", "+trend+dyn_lvl", "+offseason", "+dyn_lvl+offseason"}


def build(dyn_path: Path, cache: Path) -> list[dict]:
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    rows = PE.build_rows()
    import own_model_eval as E
    h = E.history_from_cache()
    raw = raw_receiving()
    sl2g, _g2pfr, _names = PE.load_ids()
    sd = season_dates()
    D = Dynasty(json.loads(gzip.open(dyn_path, "rt").read()), fp_to_sleeper())
    for r in rows:
        g = sl2g.get(r["pid"])
        r.update(usage_features(h, raw, g, r["season"], r["pos"]))
        r.update(qb_features(h, g, r["season"]))
        r.update(dyn_features(D, r["pid"], r["pos"], r["season"], sd, bool(r["rookie"])))
    cache.write_bytes(pickle.dumps(rows))
    return rows


def fill_missing(rows: list[dict], feats: list[str]) -> None:
    """None (no scrape) -> the position-season mean of known values (flag via *_na when present)."""
    for f in feats:
        for pos in K.PROSPECT_POS:
            for s in {r["season"] for r in rows}:
                vals = [r[f] for r in rows if r["pos"] == pos and r["season"] == s and r.get(f) is not None]
                allv = [r[f] for r in rows if r["pos"] == pos and r.get(f) is not None]
                mu = (sum(vals) / len(vals)) if vals else ((sum(allv) / len(allv)) if allv else 0.0)
                for r in rows:
                    if r["pos"] == pos and r["season"] == s and r.get(f) is None:
                        r[f] = mu


def coverage(rows: list[dict]) -> dict:
    out = {}
    for s in sorted({r["season"] for r in rows}):
        rs = [r for r in rows if r["season"] == s]
        out[s] = {"rows": len(rs), "dyn_scrape": sum(1 for r in rs if r.get("dyn_l") is not None),
                  "dyn_ranked": sum(1 for r in rs if r.get("dyn_na") == 0.0),
                  "dyn_now_scrape": sum(1 for r in rs if r.get("dyn_now_l") is not None)}
    return out


def paired(rows, base_feats, feats, positions=("WR",), test_fill=None):
    """Held-out like prospect_eval.evaluate, base vs a candidate; test_fill(row, train_rows) -> the
    row as predicted (e.g. off-season inputs at the training mean, as live in-season)."""
    repl = K.load_params().get("replacement") or {}
    out = {}
    for pos in positions:
        d_all, d_late, d_26, by_t, err_b = [], [], [], defaultdict(list), []
        for t in PE.TARGETS + [2026]:
            mb, mc = PE.fit(rows, t, base_feats), PE.fit(rows, t, feats)
            train = [r for r in rows if r["pos"] == pos and r["target"] < t]
            for r in rows:
                if r["target"] != t or r["pos"] != pos or pos not in mb:
                    continue
                rc = test_fill(r, train) if test_fill else r
                rp = repl.get(pos, 0.0)
                y = max(r["y"] - rp, 0.0)
                pb, sb = PE.predict(mb[pos], r)
                pc, sc = PE.predict(mc[pos], rc)
                eb, ec = abs(K.expected_par(pb - rp, sb) - y), abs(K.expected_par(pc - rp, sc) - y)
                if t == 2026:
                    d_26.append(eb - ec)
                    continue
                d_all.append(eb - ec)
                err_b.append(eb)
                by_t[t].append(eb - ec)
                if r["pick"] is None or r["pick"] > LATE_PICK:
                    d_late.append(eb - ec)

        def st(d):
            d = np.array(d)
            se = d.std(ddof=1) / math.sqrt(len(d)) if len(d) > 1 else float("nan")
            return {"n": len(d), "gain": round(float(d.mean()), 3), "z": round(float(d.mean() / se), 2) if se else None,
                    "better": round(float((d > 1e-9).mean()), 3), "worse": round(float((d < -1e-9).mean()), 3)}
        a = st(d_all)
        a["pct"] = round(a["gain"] / float(np.mean(err_b)), 4)
        out[pos] = {"all": a, "late": st(d_late), "2026": st(d_26), "by_target": {t: st(v) for t, v in by_t.items()}}
    return out


def stage2(rows) -> dict:
    """WR on top of the chosen set (dynasty rank level + off-season context)."""
    cur = list(K.PROSPECT_FEATURES)
    chosen = cur + GROUPS["dyn_lvl"] + GROUPS["offseason"]
    res = {}
    for g in ("trend", "healthy", "eff", "qb"):
        res["chosen+" + g] = paired(rows, chosen, chosen + GROUPS[g])
    res["chosen vs dyn_lvl"] = paired(rows, cur + GROUPS["dyn_lvl"], chosen)

    def mean_fill(r, train):
        q = dict(r)
        for k in GROUPS["offseason"]:
            q[k] = sum(x[k] for x in train) / len(train)
        return q
    # in-season live: next season's rosters aren't known, so the off-season inputs sit at the mean
    res["chosen, off-season at the mean vs current"] = paired(rows, cur, chosen, test_fill=mean_fill)
    res["chosen, off-season at the mean vs dyn_lvl"] = paired(rows, cur + GROUPS["dyn_lvl"], chosen, test_fill=mean_fill)
    res["dyn_lvl vs current"] = paired(rows, cur, cur + GROUPS["dyn_lvl"])
    res["chosen vs current"] = paired(rows, cur, chosen)
    res["dyn_now_lvl+offseason vs current"] = paired(rows, cur, cur + GROUPS["dyn_now_lvl"] + GROUPS["offseason"])
    for k, v in res.items():
        w = v["WR"]
        print(f"{k:44s} WR {100 * w['all']['pct']:+.1f}% (z {w['all']['z']}, better {w['all']['better']}, worse "
              f"{w['all']['worse']}) | " + " ".join(f"{t}:{x['z']}" for t, x in w["by_target"].items())
              + f" | late z {w['late']['z']} | 2026 gain {w['2026']['gain']} (z {w['2026']['z']})")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dyn", default=str(CACHE / "dyn_hist.json.gz"))
    ap.add_argument("--rows", default=str(CACHE / "prospect_breakout_rows.pkl"))
    a = ap.parse_args()
    rows = build(Path(a.dyn), Path(a.rows))
    if "vac" not in rows[0]:
        sl2g, _g2pfr, _names = PE.load_ids()
        offseason_features(rows, sl2g)
        Path(a.rows).write_bytes(pickle.dumps(rows))
    cov = coverage(rows)
    for r in rows:   # 1/rank: points fall steeply at the top of a position (as ecr_hist's shape)
        r["dyn_inv"] = None if r.get("dyn_l") is None else (0.0 if r.get("dyn_na") else math.exp(-r["dyn_l"]))
    fill_missing(rows, [f for fs in GROUPS.values() for f in fs])
    cur = list(K.PROSPECT_FEATURES)
    cands = {"current": cur}
    for g, fs in GROUPS.items():
        cands[f"+{g}"] = cur + fs
    cands["+trend+dyn"] = cur + GROUPS["trend"] + GROUPS["dyn"]
    cands["+healthy+dyn"] = cur + GROUPS["healthy"] + GROUPS["dyn"]
    cands["+trend+dyn_lvl"] = cur + GROUPS["trend"] + GROUPS["dyn_lvl"]
    cands["+dyn_lvl+offseason"] = cur + GROUPS["dyn_lvl"] + GROUPS["offseason"]
    cands["+all"] = cur + sorted({f for g, fs in GROUPS.items() if g not in ("dyn_now", "dyn_lvl", "dyn_now_lvl", "dyn_shape", "offseason") for f in fs})
    res, preds = PE.evaluate(rows, cands)
    verdicts = {}
    print(f"{len(rows)} rows; coverage {cov}")
    print("variant        | pos | par err (current) | gain % (z) | by target z | late % (z) | late AUC | 2026 partial % (z) | path")
    for n, r in res.items():
        for pos in K.PROSPECT_POS:
            a_, l, c = r["all"].get(pos, {}), r["late"].get(pos, {}), r["2026 (partial)"].get(pos, {})
            v = PE.verdict(a_, l, c, n in SOUND) if n != "current" else {"adopt": False, "path": None}
            verdicts.setdefault(n, {})[pos] = v
            bt = " ".join(f"{t}:{x.get('z')}" for t, x in (a_.get("by_target") or {}).items())
            print(f"{n:14s} | {pos:3s} | {a_.get('par_err')} ({a_.get('par_err_current')}) | "
                  f"{100 * (a_.get('pct') or 0):+.1f}% ({a_.get('z')}) | {bt} | {100 * (l.get('pct') or 0):+.1f}% ({l.get('z')}) | "
                  f"{l.get('auc')} | {100 * (c.get('pct') or 0):+.1f}% ({c.get('z')}) | {v['path'] or 'no'}")
    # case studies: late-round and day-2 hits (next season above replacement), each variant's class rank
    repl = K.load_params().get("replacement") or {}
    cases = []
    for i, r in enumerate(rows):
        if r["target"] not in PE.TARGETS + [2026] or i not in preds["current"]:
            continue
        if not (r["pick"] is None or r["pick"] > 32) or r["y"] - repl.get(r["pos"], 0.0) <= 0:
            continue
        cls = [j for j in preds["current"] if rows[j]["target"] == r["target"] and rows[j]["pos"] == r["pos"]]
        c = {"name": r["name"], "pos": r["pos"], "season": r["season"], "pick": r["pick"], "y": round(r["y"], 1),
             "class": len(cls), "dyn_rank": None if r.get("dyn_na") else round(math.exp(r["dyn_l"])),
             "osh_tr": round(r["osh_tr"], 3), "vac": round(r["vac"], 3), "comp": round(r["comp"], 2),
             "moved": r["moved"]}
        for m in ("current", "+dyn_lvl", "+offseason", "+dyn_lvl+offseason", "+trend"):
            c[m] = {"proj": round(preds[m][i]["proj"], 1),
                    "rank": 1 + sum(1 for j in cls if preds[m][j]["proj"] > preds[m][i]["proj"])}
        cases.append(c)
    cases.sort(key=lambda c: -c["y"])
    out = {"rows": len(rows), "coverage": cov, "groups": GROUPS, "results": res, "verdicts": verdicts,
           "cases": cases, "stage2_wr": stage2(rows)}
    OUT.write_text(json.dumps(out, indent=1, default=float))
    for c in [c for c in cases if c["pos"] == "WR"][:30]:
        print(f"  {c['name']:24s} {c['pos']} {c['season']} pick {c['pick']}: next {c['y']} | dyn {c['dyn_rank']} | "
              + " ".join(f"{m} {c[m]['proj']} (#{c[m]['rank']})" for m in ("current", "+dyn_lvl", "+dyn_lvl+offseason"))
              + f" /{c['class']}")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
